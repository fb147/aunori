# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «clima» (05 §18): la ubicación elegida y el clima de Open-Meteo para el fondo.

Sin ubicación, el clima se apaga y el fondo solo sigue la hora. Sin red, se queda el último dato.
La ubicación también da la altura real del sol (03 §3.2.2) y el hemisferio de la temporada.

  aunori clima ubicar "<ciudad>"        busca la ciudad (Open-Meteo) y la guarda (se deshace)
  aunori clima olvidar                   quita la ubicación (se deshace)
  aunori clima actualizar                pide el clima de ahora (lo hace aunori-sesion cada hora)
  aunori clima estado                    lo último que se sabe
"""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.parse
import urllib.request
from typing import Any

from . import datos
from .acciones import accion
from .base import Resultado, escribir_json, state_dir

AGENTE = "Aunori/0.1 (escritorio)"
# Códigos WMO → los cuatro climas del fondo
def _clima_de(codigo: int) -> str:
    if codigo >= 95:
        return "tormenta"
    if codigo >= 51:
        return "lluvia"
    if codigo >= 2:
        return "nublado"
    return "despejado"


def _pedir(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=8) as r:   # noqa: S310 — solo https de Open-Meteo
        return json.loads(r.read().decode())


def ubicacion() -> dict[str, Any] | None:
    return datos.cargar("ajustes")[0].get("ubicacion") or None


def _leer() -> dict[str, Any] | None:
    return ubicacion()


def _buscar(args: list[str]) -> dict[str, Any] | None:
    q = " ".join(args).strip()
    if not q:
        raise ValueError('Di la ciudad: aunori clima ubicar "Guadalajara".')
    try:
        r = _pedir("https://geocoding-api.open-meteo.com/v1/search?count=1&language=es&name=" + urllib.parse.quote(q))
    except OSError as e:
        raise RuntimeError(f"no pude buscar «{q}» (¿hay red?): {e}") from None
    x = (r.get("results") or [None])[0]
    if not x:
        raise ValueError(f"No encontré «{q}».")
    nombre = ", ".join(v for v in (x.get("name"), x.get("admin1"), x.get("country")) if v)
    return {"nombre": nombre, "lat": round(x["latitude"], 3), "lon": round(x["longitude"], 3)}


def _poner(v: dict[str, Any] | None) -> None:
    a, _ = datos.cargar("ajustes")
    if v:
        a["ubicacion"] = v
    else:
        a.pop("ubicacion", None)
    datos.guardar("ajustes", a)
    (state_dir() / "clima.json").unlink(missing_ok=True)
    if v and not os.environ.get("AUNORI_SIN_SISTEMA"):
        try:
            actualizar()
        except Exception:  # noqa: BLE001 — nunca rompe ubicar si falla el clima
            pass


accion(id="cli.ubicar", area="clima", orden="ubicar", resumen="Ubicación", uso='"<ciudad>"',
       validar=_buscar, leer=_leer, aplicar=_poner, verificar=lambda v: ubicacion() == v,
       describir=lambda v: v["nombre"] if v else "sin ubicación")
accion(id="cli.olvidar", area="clima", orden="olvidar", resumen="Ubicación", uso="",
       validar=lambda a: None, leer=_leer, aplicar=_poner, verificar=lambda v: ubicacion() == v,
       describir=lambda v: v["nombre"] if v else "sin ubicación")


def ultimo() -> dict[str, Any]:
    try:
        return json.loads((state_dir() / "clima.json").read_text())
    except (OSError, ValueError):
        return {}


def actualizar(args: list[str] | None = None) -> Resultado:
    u = ubicacion()
    if not u:
        return Resultado(True, "Sin ubicación: el fondo solo sigue la hora.", {"clima": ""})
    try:
        r = _pedir(f"https://api.open-meteo.com/v1/forecast?latitude={u['lat']}&longitude={u['lon']}"
                   "&current=weather_code,temperature_2m,is_day&daily=temperature_2m_max,temperature_2m_min&forecast_days=1&timezone=auto")
    except OSError as e:
        u = ultimo()
        return Resultado(bool(u), f"Sin red: se queda el último clima ({u.get('clima', 'ninguno')}).", u) if u else \
            Resultado(False, f"No pude pedir el clima: {e}")
    c = r.get("current") or {}
    d = r.get("daily") or {}
    v = {"version": 1, "clima": _clima_de(int(c.get("weather_code", 0))), "codigo": c.get("weather_code"),
         "temperatura": c.get("temperature_2m"), "hora": dt.datetime.now().astimezone().isoformat(timespec="minutes"),
         "maxima": (d.get("temperature_2m_max") or [None])[0], "minima": (d.get("temperature_2m_min") or [None])[0],
         "lugar": u["nombre"]}
    escribir_json(state_dir() / "clima.json", v)
    return Resultado(True, f"{v['clima'].capitalize()}, {v['temperatura']} °C en {u['nombre']}.", v)


def estado(args: list[str]) -> Resultado:
    u = ultimo()
    return Resultado(True, (f"{u['clima'].capitalize()}, {u.get('temperatura')} °C ({u['hora'][11:16]})" if u else "Sin dato de clima."), u)


def temporada(momento: dt.datetime, lat: float | None) -> str:
    """Estación por mes y hemisferio (05 §18). En el trópico de México: lluvias de junio a septiembre."""
    m = momento.month
    sur = lat is not None and lat < 0
    if sur:
        m = (m + 5) % 12 + 1
    if lat is not None and abs(lat) < 23.5 and not sur:
        return "lluvias" if 6 <= m <= 9 else ("primavera" if 3 <= m <= 5 else ("otono" if m in (10, 11) else "invierno"))
    return {12: "invierno", 1: "invierno", 2: "invierno", 3: "primavera", 4: "primavera", 5: "primavera",
            6: "verano", 7: "verano", 8: "verano"}.get(m, "otono")


LECTURAS = {"actualizar": actualizar, "estado": estado}
