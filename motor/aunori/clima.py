# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «clima» (05 §18): la ubicación elegida y el clima de Open-Meteo para el fondo.

Sin ubicación, el clima se apaga y el fondo solo sigue la hora. Sin red, se queda el último dato.
La ubicación también da la altura real del sol (03 §3.2.2) y el hemisferio de la temporada.

  aunori clima ubicar "<ciudad>"        busca la ciudad (Open-Meteo) y la guarda (se deshace)
  aunori clima olvidar                   quita la ubicación (se deshace)
  aunori clima actualizar                pide el clima de ahora, las próximas 24 horas y 5 días (aunori-sesion, cada hora)
  aunori clima estado                    lo último que se sabe
"""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.parse
from typing import Any

from . import datos, idioma
from .acciones import accion, lectura
from .base import Resultado, escribir_json, state_dir

AGENTE = "Aunori/0.1 (escritorio)"
# El cielo como lo diría una persona, y con cuál de los cuatro climas del fondo va
CIELOS = {"despejado": "Despejado", "parcial": "Algo nublado", "nublado": "Nublado", "niebla": "Niebla",
          "llovizna": "Llovizna", "lluvia": "Lluvia", "nieve": "Nieve", "tormenta": "Tormenta"}
_FONDO = {"despejado": "despejado", "parcial": "despejado", "llovizna": "lluvia", "lluvia": "lluvia", "tormenta": "tormenta"}


def cielo_de(codigo: int) -> str:
    """El código WMO de Open-Meteo → una clave de CIELOS."""
    if codigo >= 95:
        return "tormenta"
    if 71 <= codigo <= 77 or codigo in (85, 86):
        return "nieve"
    if codigo >= 61:
        return "lluvia"
    if codigo >= 51:
        return "llovizna"
    if codigo in (45, 48):
        return "niebla"
    return "nublado" if codigo >= 3 else "parcial" if codigo == 2 else "despejado"


def _clima_de(codigo: int) -> str:
    return _FONDO.get(cielo_de(codigo), "nublado")


def nombre(u: dict[str, Any]) -> str:
    """El cielo de un dato guardado, en el idioma de la persona («» si no hay)."""
    return idioma.t(CIELOS.get(u.get("cielo") or u.get("clima") or "", ""))


def en_grados(c: float) -> int:
    """Un dato guardado (siempre en °C), en los grados que la persona eligió."""
    from . import preferencias
    return round(c * 9 / 5 + 32 if preferencias.seccion("fecha").get("grados") == "f" else c)


def unidad() -> str:
    from . import preferencias
    return "°F" if preferencias.seccion("fecha").get("grados") == "f" else "°C"


def _pronostico(r: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Las horas y los días que vienen, como los muestra el widget. La hora lleva la zona de la ciudad."""
    desfase = dt.timezone(dt.timedelta(seconds=int(r.get("utc_offset_seconds") or 0)))
    h, d = r.get("hourly") or {}, r.get("daily") or {}

    def fila(de: dict[str, Any], i: int, *claves: str) -> list[Any]:
        return [(de.get(k) or [])[i] if i < len(de.get(k) or []) else None for k in claves]

    horas, dias = [], []
    for i, t in enumerate(h.get("time") or []):
        temp, codigo, lluvia, de_dia = fila(h, i, "temperature_2m", "weather_code", "precipitation_probability", "is_day")
        if temp is not None:
            horas.append({"hora": dt.datetime.fromisoformat(t).replace(tzinfo=desfase).isoformat(timespec="minutes"), "temperatura": temp,
                          "cielo": cielo_de(int(codigo or 0)), "lluvia": int(lluvia or 0), "dia": bool(de_dia)})
    for i, t in enumerate(d.get("time") or []):
        maxima, minima, codigo, lluvia = fila(d, i, "temperature_2m_max", "temperature_2m_min", "weather_code", "precipitation_probability_max")
        if maxima is not None and minima is not None:
            dias.append({"fecha": t, "maxima": maxima, "minima": minima, "cielo": cielo_de(int(codigo or 0)), "lluvia": int(lluvia or 0)})
    return {"horas": horas, "dias": dias}


def _pedir(url: str) -> Any:
    import urllib.request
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
        raise ValueError(idioma.t('Di la ciudad: aunori clima ubicar "Guadalajara".'))
    try:
        r = _pedir(f"https://geocoding-api.open-meteo.com/v1/search?count=1&language={idioma.activo()}&name=" + urllib.parse.quote(q))
    except OSError as e:
        raise RuntimeError(idioma.t("no pude buscar «{ciudad}» (¿hay red?): {error}", ciudad=q, error=e)) from None
    x = (r.get("results") or [None])[0]
    if not x:
        raise ValueError(idioma.t("No encontré «{ciudad}».", ciudad=q))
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
       describir=lambda v: v["nombre"] if v else idioma.t("sin ubicación"))
accion(id="cli.olvidar", area="clima", orden="olvidar", resumen="Ubicación", uso="",
       validar=lambda a: None, leer=_leer, aplicar=_poner, verificar=lambda v: ubicacion() == v,
       describir=lambda v: v["nombre"] if v else idioma.t("sin ubicación"))


def ultimo() -> dict[str, Any]:
    try:
        return json.loads((state_dir() / "clima.json").read_text())
    except (OSError, ValueError):
        return {}


def actualizar(args: list[str] | None = None) -> Resultado:
    u = ubicacion()
    if not u:
        return Resultado(True, idioma.t("Sin ubicación: el fondo solo sigue la hora."), {"clima": ""})
    try:
        r = _pedir(f"https://api.open-meteo.com/v1/forecast?latitude={u['lat']}&longitude={u['lon']}"
                   "&current=weather_code,temperature_2m,is_day&hourly=temperature_2m,weather_code,precipitation_probability,is_day&forecast_hours=24"
                   "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&forecast_days=5&timezone=auto")
    except OSError as e:
        u = ultimo()
        return Resultado(bool(u), idioma.t("Sin red: se queda el último clima ({clima}).", clima=nombre(u)), u) if u else \
            Resultado(False, idioma.t("No pude pedir el clima: {error}", error=e))
    c = r.get("current") or {}
    d = r.get("daily") or {}
    codigo = int(c.get("weather_code") or 0)
    v = {"version": 1, "clima": _clima_de(codigo), "cielo": cielo_de(codigo), "codigo": codigo,
         "temperatura": c.get("temperature_2m"), "hora": dt.datetime.now().astimezone().isoformat(timespec="minutes"),
         "maxima": (d.get("temperature_2m_max") or [None])[0], "minima": (d.get("temperature_2m_min") or [None])[0],
         "lugar": u["nombre"], **_pronostico(r)}
    escribir_json(state_dir() / "clima.json", v)
    return Resultado(True, idioma.t("{clima}, {temp} en {lugar}.", clima=nombre(v), temp=_dicho(v), lugar=u["nombre"]), v)


def _dicho(u: dict[str, Any]) -> str:
    return f"{en_grados(u['temperatura'])} {unidad()}" if u.get("temperatura") is not None else "—"


def estado(args: list[str]) -> Resultado:
    u = ultimo()
    return Resultado(True, (idioma.t("{clima}, {temp} ({hora})", clima=nombre(u), temp=_dicho(u), hora=u["hora"][11:16])
                            if u else idioma.t("Sin dato de clima.")), u)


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


lectura(area="clima", orden="actualizar", resumen="Actualizar el clima")
LECTURAS = {"actualizar": actualizar, "estado": estado}
