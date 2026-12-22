# SPDX-License-Identifier: GPL-3.0-or-later
"""Qué app tiene abierta la cámara (05 §2.3).

Las que la piden por PipeWire, la barra las ve sin ayuda; las demás (Chrome, Zoom, OBS…) abren /dev/video*
por su cuenta y nadie se enteraba. El núcleo avisa cada vez que alguien la abre o la cierra (inotify), y solo
entonces se mira en /proc de quién es: entre un aviso y otro el hilo duerme. Lo que se sabe queda en
$XDG_RUNTIME_DIR/aunori/camara.json: {"version": 1, "usan": [{"nombre", "orden", "pid"}]}.
"""

from __future__ import annotations

import ctypes
import os
import select
import struct
import sys
import threading
from pathlib import Path
from typing import Any

from . import idioma
from .base import escribir_json, runtime_dir

ABRE, CIERRA_ESCRITURA, CIERRA, CREA, BORRA, PERMISOS, DESBORDE = 0x20, 0x8, 0x10, 0x100, 0x200, 0x4, 0x4000
CIERRES = CIERRA | CIERRA_ESCRITURA
ASIENTA = 0.8          # segundos: al buscar cámaras, una app las abre y las suelta enseguida; eso no es usarla
# abren la cámara en nombre de otros: quién la usa de verdad lo dice PipeWire
PUENTES = {"pipewire", "wireplumber", "pipewire-pulse", "pipewire-media-", "v4l2-relayd"}
INTERPRETES = ("python", "electron", "node", "java", "perl", "ruby", "bash", "sh", "wine", "gjs")


def _orden(pid: int) -> tuple[str, str]:
    """(orden, nombre) del programa: con la orden, el shell encuentra su ícono y su nombre."""
    proc = Path(f"/proc/{pid}")
    try:   # en Flatpak, su id
        for l in (proc / "root/.flatpak-info").read_text().splitlines():
            if l.startswith("name="):
                return l[5:].strip(), l[5:].strip().rsplit(".", 1)[-1]
    except OSError:
        pass
    try:
        exe = os.path.basename(os.readlink(proc / "exe").removesuffix(" (deleted)"))
    except OSError:
        exe = ""
    try:
        args = [a for a in (proc / "cmdline").read_bytes().decode(errors="replace").split("\0") if a]
    except OSError:
        args = []
    if exe.startswith(INTERPRETES):      # el programa es lo que corre, no el intérprete
        exe = next((os.path.basename(a) for a in args[1:] if not a.startswith("-")), exe)
        return exe, Path(exe).stem
    try:
        comm = (proc / "comm").read_text().strip()
    except OSError:
        comm = ""
    exe = exe or (os.path.basename(args[0]) if args else comm)
    return exe, (comm or exe)


def quienes(aparatos: set[str]) -> tuple[list[dict[str, Any]], dict[str, dict[int, int]]]:
    """Los programas con una cámara abierta (sin los puentes) y, por cámara, cuántas veces la tiene cada proceso."""
    usan: list[dict[str, Any]] = []
    veces: dict[str, dict[int, int]] = {}
    for d in os.scandir("/proc"):
        if not d.name.isdigit():
            continue
        try:
            tiene = [r for f in os.scandir(f"/proc/{d.name}/fd") if (r := os.readlink(f.path)) in aparatos]
        except OSError:                  # de otra persona, o ya terminó
            continue
        if not tiene:
            continue
        for ruta in tiene:
            de = veces.setdefault(ruta, {})
            de[int(d.name)] = de.get(int(d.name), 0) + 1
        try:
            comm = Path(f"/proc/{d.name}/comm").read_text().strip()
        except OSError:
            continue
        if comm in PUENTES:
            continue
        orden, nombre = _orden(int(d.name))
        if not any(u["orden"] == orden for u in usan):
            usan.append({"nombre": nombre, "orden": orden, "pid": int(d.name)})
    return sorted(usan, key=lambda u: u["pid"]), veces


class Vigia:
    """Escucha al núcleo y mantiene camara.json al día. «donde»: la carpeta de los aparatos (para las pruebas).

    A un programa del sistema no se le puede mirar: se sabe de él porque alguien abrió la cámara y no aparece. No basta
    con restar cierres a aperturas: el núcleo junta en uno los avisos iguales que llegan seguidos (dos cierres a la vez
    parecen uno) y la cuenta se quedaría arriba para siempre. Por eso solo una apertura que nadie explica suma."""

    def __init__(self, donde: str = "/dev", salida: Path | None = None) -> None:
        self.donde, self.salida = donde, salida or runtime_dir() / "camara.json"
        self.libc = ctypes.CDLL(None, use_errno=True)
        self.fd = self.libc.inotify_init1(os.O_CLOEXEC | os.O_NONBLOCK)
        if self.fd < 0:
            raise OSError(ctypes.get_errno(), "inotify")
        self.aparatos: dict[int, str] = {}      # vigilancia → ruta
        self.avisos: dict[int, list[int]] = {}  # aperturas y cierres desde la última mirada
        self.vistas: dict[str, dict[int, int]] = {}     # lo que se vio en la última mirada
        self.ocultas: dict[str, int] = {}       # aperturas que siguen puestas y no se sabe de quién son
        self.dicho: list[dict[str, Any]] | None = None
        self.carpeta = self._vigilar(donde, CREA | BORRA | PERMISOS)
        self.poner()

    def _vigilar(self, ruta: str, que: int) -> int:
        return self.libc.inotify_add_watch(self.fd, os.fsencode(ruta), que)

    def poner(self) -> None:
        """Vigila cada cámara conectada; la que aún no deja leer se intenta al cambiar sus permisos."""
        for n in sorted(os.listdir(self.donde)):
            ruta = os.path.join(self.donde, n)
            if n.startswith("video") and n[5:].isdigit() and ruta not in self.aparatos.values():
                w = self._vigilar(ruta, ABRE | CIERRES)
                if w >= 0:
                    self.aparatos[w], self.avisos[w] = ruta, [0, 0]

    def leer(self) -> bool:
        """Lee lo que avisó el núcleo. ¿Cambió quién la tiene abierta?"""
        try:
            datos = os.read(self.fd, 65536)
        except BlockingIOError:
            return False
        i, cambio = 0, False
        while i + 16 <= len(datos):
            w, que, _, largo = struct.unpack_from("iIII", datos, i)
            nombre = datos[i + 16:i + 16 + largo].split(b"\0", 1)[0].decode(errors="replace")
            i += 16 + largo
            if que & DESBORDE:
                self.avisos, self.ocultas = {k: [0, 0] for k in self.aparatos}, {}
                cambio = True
            elif w == self.carpeta:
                if nombre.startswith("video"):
                    if que & BORRA:              # se desconectó
                        for k in [k for k, r in self.aparatos.items() if os.path.basename(r) == nombre]:
                            self.ocultas.pop(self.aparatos.pop(k), None)
                            del self.avisos[k]
                    self.poner()
                    cambio = True
            elif w in self.aparatos:
                self.avisos[w][0 if que & ABRE else 1] += 1
                cambio = True
        return cambio

    def mirar(self) -> list[dict[str, Any]]:
        """Quién la usa ahora; se escribe solo si cambió."""
        usan, vistas = quienes(set(self.aparatos.values()))
        for w, ruta in self.aparatos.items():
            (abre, cierra), self.avisos[w] = self.avisos[w], [0, 0]
            antes, ahora, habia = self.vistas.get(ruta, {}), vistas.get(ruta, {}), self.ocultas.get(ruta, 0)
            sin_dueno = max(0, abre - sum(max(0, n - antes.get(p, 0)) for p, n in ahora.items()))
            quedan = habia + abre - cierra - (sum(ahora.values()) - sum(antes.values()))
            self.ocultas[ruta] = max(0, min(quedan, habia + sin_dueno))
        self.vistas = vistas
        if any(self.ocultas.values()):           # abierta por un programa que no se deja mirar (del sistema)
            usan.append({"nombre": idioma.t("Otro programa"), "orden": "", "pid": 0})
        if usan != self.dicho:
            self.dicho = usan
            self.salida.parent.mkdir(parents=True, exist_ok=True)
            escribir_json(self.salida, {"version": 1, "usan": usan})
        return usan

    def vigilar(self, parar: threading.Event | None = None) -> None:
        self.mirar()
        while not (parar and parar.is_set()):
            if not select.select([self.fd], [], [], 0.5 if parar else None)[0] or not self.leer():
                continue
            while select.select([self.fd], [], [], ASIENTA)[0]:   # hasta que deje de abrir y cerrar
                self.leer()
            self.mirar()


def en_segundo_plano() -> None:
    """La vigilancia de aunori-sesion: si el equipo no la permite, se dice una vez y la sesión sigue."""
    def correr() -> None:
        try:
            Vigia().vigilar()
        except Exception as ex:  # noqa: BLE001
            print(f"cámara: {ex}", file=sys.stderr, flush=True)
    threading.Thread(target=correr, name="camara", daemon=True).start()
