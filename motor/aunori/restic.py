# SPDX-License-Identifier: GPL-3.0-or-later
"""restic para el respaldo (08 §9): su entorno, uno a la vez, cómo va y qué falló, en palabras.

La clave nunca pasa por la línea de órdenes ni por un archivo: restic la pide al llavero (RESTIC_PASSWORD_COMMAND) o la
lee de su entrada. «Cómo va» se escribe en $XDG_RUNTIME_DIR/aunori/respaldo.json; lo mira Ajustes › Respaldo."""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from . import idioma
from .base import ahora_iso, escribir_json, runtime_dir

CLAVE_CMD = "secret-tool lookup servicio aunori clave respaldo"
A_MEDIAS, SIN_REPO, OCUPADO, CLAVE_MALA, DETENIDO = 3, 10, 11, 12, 130     # códigos de salida de restic (0.17 o más nuevo)


class Falla(RuntimeError):
    """Lo que falló, ya dicho para la persona. «pasajera»: se arregla sola (sin red, ocupado) y no hay que avisar."""

    def __init__(self, codigo: int, texto: str, pasajera: bool = False) -> None:
        super().__init__(texto)
        self.codigo, self.pasajera = codigo, pasajera


def hay() -> bool:
    return shutil.which("restic") is not None


def lugar(destino: str) -> str:
    return "rclone:aunori:Aunori-Respaldo" if destino == "drive" else str(Path(destino).expanduser() / "aunori-respaldo")


def _entorno(destino: str, clave: str | None = None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("RESTIC_")}
    env.update(RESTIC_REPOSITORY=lugar(destino), RESTIC_PROGRESS_FPS="1", LC_ALL="C.UTF-8")
    if clave is None:
        env["RESTIC_PASSWORD_COMMAND"] = CLAVE_CMD
    if destino == "drive":
        from . import sincronizar
        env.update({k: v for k, v in sincronizar._rclone_env().items() if k.startswith("RCLONE_")})
    return env


# ── Qué dijo y qué falló, en palabras ────────────────────────────────────────────────────

def mensajes(salida: str) -> list[dict[str, Any]]:
    """Las líneas JSON de restic; lo que no lo es (rclone escribe texto) queda como mensaje suelto."""
    out: list[dict[str, Any]] = []
    for linea in salida.splitlines():
        if linea.strip():
            try:
                m = json.loads(linea)
            except ValueError:
                m = linea.strip()
            out.append(m if isinstance(m, dict) else {"message": str(m)})
    return out


LLENO = r"no space left|disk quota|storagequotaexceeded|quota has been exceeded"


def lleno(errores: str) -> bool:
    return re.search(LLENO, errores, re.I) is not None


def falla(codigo: int, errores: str) -> Falla:
    """El porqué, para la persona. Lo que no se conoce se dice como lo dijo restic, sin adornos."""
    crudo = [str(m.get("message") or (m.get("error") or {}).get("message") or "") for m in mensajes(errores)]
    todo = "\n".join(crudo).lower()
    if codigo == DETENIDO:
        return Falla(codigo, idioma.t("Detenido."), True)
    if codigo == OCUPADO:
        return Falla(codigo, idioma.t("Otro equipo está usando ese respaldo: espera a que termine."), True)
    if codigo == CLAVE_MALA:
        return Falla(codigo, idioma.t("La clave guardada no abre ese respaldo."))
    for patron, pasajera, texto in (
            (r"no such host|dial tcp|network is unreachable|i/o timeout|connection (refused|reset)|name resolution|tls handshake", True,
             idioma.t("No hay conexión con el destino.")),
            (LLENO, False, idioma.t("No queda espacio en el destino.")),
            (r"read-only file system", False, idioma.t("El disco del destino solo deja leer.")),
            (r"input/output error", False, idioma.t("El disco del destino da errores al leer o escribir: puede estar fallando.")),
            (r"invalid_grant|token.*(expired|revoked)|unauthorized", False, idioma.t("Google pide conectar otra vez la cuenta: Ajustes › Cuentas.")),
            (r"secret-tool|resolving password", False, idioma.t("El llavero no entregó la clave: ¿está desbloqueado?")),
            (r"permission denied", False, idioma.t("No hay permiso para escribir en el destino."))):
        if re.search(patron, todo):
            return Falla(codigo, texto, pasajera)
    if codigo == SIN_REPO:
        return Falla(codigo, idioma.t("Ahí ya no está el respaldo: ¿es el mismo disco?"))
    ultimo = next((x.strip() for x in reversed(crudo) if x.strip()), "")
    return Falla(codigo, re.sub(r"^(fatal: )+", "", ultimo.splitlines()[0], flags=re.I)[:200] if ultimo else idioma.t("restic falló"))


# ── Cómo va ──────────────────────────────────────────────────────────────────────────────

def archivo_avance() -> Path:
    return runtime_dir() / "respaldo.json"


def decir(**datos: Any) -> None:
    with contextlib.suppress(OSError):
        escribir_json(archivo_avance(), datos)


def _leer_avance() -> dict[str, Any]:
    try:
        d = json.loads(archivo_avance().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def avance() -> dict[str, Any]:
    """Cómo va lo que esté en marcha; {} si no hay nada. Si algo se cayó a media copia, su último «cómo va» se borra."""
    with turno() as libre:
        d = _leer_avance()
        if libre:
            if d.get("fase") or not d:
                decir(fase="")            # la página lo vigila: que exista y que no diga que sigue
            return {}
    return d or {"fase": "empezando"}


@contextlib.contextmanager
def turno(espera: float = 0.0) -> Iterator[bool]:
    """Una copia (o una recuperación) a la vez en este equipo. False si ya hay otra: el candado se suelta solo si su
    proceso muere. «espera» deja pasar a quien solo miraba."""
    ruta, hasta = runtime_dir() / "respaldo.candado", time.monotonic() + espera
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a") as f:
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= hasta:
                    yield False
                    return
                time.sleep(0.05)
        yield True


# ── Correr ───────────────────────────────────────────────────────────────────────────────

def correr(destino: str, *args: str, limite: int = 300, clave: str | None = None) -> str:
    """Una orden corta: lo que dijo, o Falla con el porqué. Con «clave», esa en vez de la del llavero."""
    if not hay():
        raise Falla(1, idioma.t("Falta restic: instálalo desde Ajustes › Respaldo."))
    try:
        r = subprocess.run(["restic", "--json", *args], env=_entorno(destino, clave), capture_output=True, text=True, errors="replace",
                           timeout=limite, input=(clave or "") + "\n")
    except subprocess.TimeoutExpired:
        raise Falla(1, idioma.t("El destino tardó demasiado en contestar."), True) from None
    if r.returncode != 0:
        raise falla(r.returncode, r.stderr or r.stdout)
    return r.stdout


def con_avance(destino: str, *args: str, fase: str) -> tuple[int, dict[str, Any], str]:
    """Una orden larga, sin límite de tiempo: dice cómo va y se puede detener. Su código, su resumen y sus errores."""
    desde = ahora_iso()
    decir(fase=fase, desde=desde)
    p = subprocess.Popen(["restic", "--json", *args], env=_entorno(destino), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, errors="replace")
    errores: list[str] = []
    hilo = threading.Thread(target=lambda: errores.extend(p.stderr or ()), daemon=True)
    hilo.start()
    resumen: dict[str, Any] = {}
    dicho, contado, total = -1.0, fase != "copiando", None
    try:
        decir(fase=fase, desde=desde, pid=p.pid)      # ya dentro: un corte justo aquí también tiene que detener a restic
        for linea in p.stdout or ():
            for m in mensajes(linea):
                if m.get("message_type") == "summary":
                    resumen = m
                elif m.get("message_type") == "status" and time.monotonic() - dicho >= 0.9:
                    dicho = time.monotonic()
                    # mientras cuenta los archivos el total crece y el porciento miente: ya contó cuando deja de crecer
                    antes, total = total, (m.get("total_files"), m.get("total_bytes"))
                    contado = contado or total == antes
                    decir(fase=fase if contado else "contando", parte=round(float(m.get("percent_done") or 0), 4) if contado else 0,
                          faltan=int(m.get("seconds_remaining") or 0), hechos=int(m.get("bytes_done") or m.get("bytes_restored") or 0),
                          total=int(m.get("total_bytes") or 0), archivos=int(m.get("total_files") or 0), desde=desde, pid=p.pid)
        codigo = p.wait()
    except KeyboardInterrupt:                 # al cerrar la sesión: restic suelta su candado antes de irse
        p.send_signal(signal.SIGINT)
        try:
            p.wait(15)
        except (KeyboardInterrupt, subprocess.TimeoutExpired):
            p.kill()
        codigo = DETENIDO
    hilo.join(timeout=5)
    return (DETENIDO if codigo in (-signal.SIGINT, -signal.SIGTERM) else codigo), resumen, "".join(errores)


def detener() -> bool:
    """Corta bien lo que esté en marcha: restic cierra lo que tenga abierto y suelta su candado."""
    try:
        pid = int(avance().get("pid") or 0)
        if pid and Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")[0].endswith(b"restic"):
            os.kill(pid, signal.SIGINT)
            return True
    except (OSError, ValueError):
        pass
    return False


def escapar(nombre: str) -> str:
    """El nombre tal cual en un patrón de restic: sin esto, «Tarea [final].pdf» no se encuentra a sí mismo."""
    return re.sub(r"([\\*?\[\]])", r"\\\1", nombre)
