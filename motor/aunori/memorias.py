# SPDX-License-Identifier: GPL-3.0-or-later
"""Las memorias y los discos externos que se conectan (05 §2.2 y §16): cuáles hay sin abrir, y abrirlos.

  aunori alm conectadas         (lectura) las que están conectadas y sin abrir
  aunori alm abrir "<memoria>"  la monta y enseña lo que tiene; si está cifrada, pide su contraseña en una terminal

Nada se monta solo: un disco se abre cuando alguien lo pide. Expulsar está en preferencias.py.
"""

from __future__ import annotations

import re
import time
from typing import Any

from . import idioma
from .acciones import accion
from .base import Resultado, abrir as _abrir_cosa, ejecutar

# Lo que tiene un disco y no es para abrirse: intercambio, piezas de otro volumen
NO_SE_ABRE = {"swap", "LVM2_member", "linux_raid_member", "zfs_member", "bcache", "squashfs"}


def _tam(n: int) -> str:
    """32 GB, como viene en la caja: de mil en mil."""
    return f"{n / 1e12:.1f}".removesuffix(".0") + " TB" if n >= 1e12 else f"{round(n / 1e9)} GB" if n >= 1e9 else f"{max(1, round(n / 1e6))} MB"


def sin_abrir() -> list[dict[str, Any]]:
    from .preferencias import _arbol, _del_sistema, _montajes
    out: list[dict[str, Any]] = []

    def mirar(n: dict[str, Any], externo: bool) -> None:
        externo = externo or bool(n.get("rm") or n.get("hotplug") or n.get("tran") == "usb")
        tipo, dentro = n.get("fstype") or "", n.get("children") or []
        cifrada = tipo == "crypto_LUKS"
        if externo and tipo and tipo not in NO_SE_ABRE and not _montajes(n) and not dentro and "EFI" not in (n.get("parttypename") or ""):
            tam = _tam(int(n.get("size") or 0))
            out.append({"ruta": n["path"], "nombre": n.get("label") or (idioma.t("Disco cifrado de {tam}", tam=tam) if cifrada else idioma.t("Disco de {tam}", tam=tam)),
                        "tam": tam, "cifrada": cifrada})
        for h in dentro:
            mirar(h, externo)
    for d in _arbol():
        if d.get("type") in ("disk", "rom") and not _del_sistema(d):
            mirar(d, False)
    return out


def conectadas(args: list[str]) -> Resultado:
    hay = sin_abrir()
    return Resultado(True, idioma.t("Sin abrir: {lista}.", lista=", ".join(x["nombre"] for x in hay)) if hay else idioma.t("No hay memorias sin abrir."),
                     {"memorias": hay})


def _validar(args: list[str]) -> dict[str, Any]:
    from . import dispositivos
    from .preferencias import discos
    dicho = " ".join(args).strip()
    hay = [{**x, "id": x["ruta"], "nombres": list(dispositivos.MEMORIA)} for x in sin_abrir()]
    ya = [{"id": x["ruta"], "ruta": x["ruta"], "nombre": x["etiqueta"] or x["montado"].rsplit("/", 1)[-1], "montado": x["montado"], "cifrada": False,
           "nombres": list(dispositivos.MEMORIA)} for x in discos() if x["quitable"]]
    todas = hay + ya
    if not todas:
        raise ValueError(idioma.t("No hay ninguna memoria ni disco externo conectado."))
    if not dispositivos.limpio(dicho) and len(hay or ya) == 1:
        x = (hay or ya)[0]
    else:
        x = next((x for x in todas if x["id"] == dicho), None) or dispositivos.elegir(
            dicho, todas, lambda d: idioma.t("No hay una memoria «{nombre}». Hay: {lista}.", nombre=d, lista=", ".join(y["nombre"] for y in todas)))
    return {k: x.get(k) for k in ("ruta", "nombre", "cifrada", "montado")}


def _aplicar(v: dict[str, Any]) -> None:
    if v["cifrada"]:                                   # la contraseña se escribe ahí; luego se abre el disco de dentro
        from . import modulos
        modulos.en_terminal(idioma.t("Abrir «{nombre}»", nombre=v["nombre"]), idioma.t("«{nombre}» está cifrado: escribe su contraseña.", nombre=v["nombre"]),
                            ["sh", "-c", 'udisksctl unlock -b "$1" && udevadm settle -t 5; d=$(lsblk -nrpo NAME "$1" | tail -n 1); [ "$d" != "$1" ] && aunori alm abrir "$d"',
                             "_", v["ruta"]])
        return
    donde = v.get("montado")
    if not donde:
        r = ejecutar(["udisksctl", "mount", "-b", v["ruta"]], timeout=40)
        if r.returncode != 0 and not re.search(r"AlreadyMounted", r.stderr or ""):
            error = (r.stderr or r.stdout).strip()
            if re.search(r"dirty|unclean|wrong fs type|bad superblock|structure needs cleaning", error, re.I):
                raise RuntimeError(idioma.t("«{nombre}» tiene errores: no se expulsó bien la última vez. Repárala en el equipo donde la usaste.", nombre=v["nombre"]))
            raise RuntimeError(idioma.t("No se pudo abrir «{nombre}»: {error}", nombre=v["nombre"], error=re.sub(r"^.*?GDBus\.Error:[\w.]+: ", "", error)[:200]))
        donde = _donde(v["ruta"])
    if donde:
        _abrir_cosa(donde)


def _donde(ruta: str) -> str:
    from .preferencias import discos
    for _ in range(10):
        if x := next((x for x in discos() if x["ruta"] == ruta), None):
            return x["montado"]
        time.sleep(0.1)
    return ""


accion(id="alm.abrir", area="alm", orden="abrir", resumen="Abierto", uso='["<memoria o disco externo>"]', validar=_validar, leer=lambda: None,
       aplicar=_aplicar, deshacible=False, inocua=True, verificar=lambda v: v["cifrada"] or bool(v["montado"] or _donde(v["ruta"])),
       describir=lambda v: v["nombre"] if v else "")

LECTURAS = {"conectadas": conectadas}
