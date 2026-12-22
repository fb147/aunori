# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «sonido» (07 §1.1). El volumen de la salida."""

from __future__ import annotations

import re

from . import idioma
from .acciones import accion
from .base import Resultado, ejecutar

SALIDA = "@DEFAULT_AUDIO_SINK@"


def _leer_vol() -> int:
    r = ejecutar(["wpctl", "get-volume", SALIDA], timeout=2)
    m = re.search(r"Volume:\s*([\d.]+)", r.stdout or "")
    if r.returncode != 0 or not m:
        raise RuntimeError(idioma.t("PipeWire no respondió"))
    return round(float(m.group(1)) * 100)


def _validar_vol(args: list[str]) -> int:
    if len(args) != 1 or not re.fullmatch(r"[+-]?\d{1,3}", args[0]):
        raise ValueError(idioma.t("Di el volumen de 0 a 100, o un cambio como +5 o −5."))
    v = int(args[0])
    if args[0][0] in "+-":
        v = _leer_vol() + v
    return max(0, min(100, v))


def _aplicar_vol(v: int) -> None:
    r = ejecutar(["wpctl", "set-volume", "-l", "1.0", SALIDA, f"{v / 100:.2f}"], timeout=2)
    if r.returncode != 0:
        raise ValueError(idioma.t("No hay una salida de sonido activa. Conecta audífonos o elige una salida."))


ENTRADA = "@DEFAULT_AUDIO_SOURCE@"


def _leer_vol_entrada() -> int:
    from .equipo import _resolver   # sin entrada elegida en WirePlumber, la primera
    r = ejecutar(["wpctl", "get-volume", _resolver(ENTRADA)], timeout=2)
    m = re.search(r"Volume:\s*([\d.]+)", r.stdout or "")
    if r.returncode != 0 or not m:
        raise RuntimeError(idioma.t("no hay micrófono"))
    return round(float(m.group(1)) * 100)


def _validar_vol_entrada(args: list[str]) -> int:
    if len(args) != 1 or not re.fullmatch(r"\d{1,3}", args[0]):
        raise ValueError(idioma.t("Di el volumen del micrófono de 0 a 150."))
    return max(0, min(150, int(args[0])))


def _aplicar_vol_entrada(v: int) -> None:
    from .equipo import _resolver
    r = ejecutar(["wpctl", "set-volume", "-l", "1.5", _resolver(ENTRADA), f"{v / 100:.2f}"], timeout=2)
    if r.returncode != 0:
        raise ValueError(idioma.t("No hay un micrófono activo."))


accion(id="son.vol_entrada", area="sonido", orden="vol-entrada", resumen="Volumen del micrófono", uso="<0–150>",
       validar=_validar_vol_entrada, leer=_leer_vol_entrada, aplicar=_aplicar_vol_entrada,
       verificar=lambda v: abs(_leer_vol_entrada() - v) <= 1, describir=lambda v: f"{v} %")
accion(id="son.vol", area="sonido", orden="vol", resumen="Volumen", uso="<0–100|+N|-N>",
       validar=_validar_vol, leer=_leer_vol, aplicar=_aplicar_vol,
       verificar=lambda v: abs(_leer_vol() - v) <= 1, describir=lambda v: f"{v} %")


def estado(args: list[str]) -> Resultado:
    try:
        v = _leer_vol()
        return Resultado(True, idioma.t("Volumen: {v} %.", v=v), {"volumen": v})
    except RuntimeError as e:
        return Resultado(False, idioma.t("No pude leer el sonido: {error}.", error=e))


def aparatos(args: list[str]) -> Resultado:
    """Por dónde puede sonar y escuchar el equipo, con el nombre que le daría una persona (05 §4)."""
    from . import dispositivos
    datos = {que: [{k: x[k] for k in ("id", "nodo", "nombre", "elegida", "clase")} for x in dispositivos.sonidos(tipo)]
             for que, tipo in (("salidas", "salida"), ("entradas", "entrada"))}
    return Resultado(True, "\n".join(("• " if x["elegida"] else "  ") + x["nombre"] for l in datos.values() for x in l), datos)


# Silenciar, micrófono y medios viven en equipo.py; se cargan con el área
from . import equipo  # noqa: E402

LECTURAS = {"estado": estado, "medios": equipo.medios, "aparatos": aparatos}
