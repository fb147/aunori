# SPDX-License-Identifier: GPL-3.0-or-later
"""Qué es lo que se acaba de copiar (05 §2.2): un enlace, una fecha o una dirección. La isla ofrece
entonces, unos segundos, la acción que toca: abrirlo, agendarla o verla en el mapa.

Solo mira textos cortos, no guarda nada y nada sale del equipo hasta que alguien pulsa la oferta."""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from functools import lru_cache
from typing import Any

from .base import interfaz, ruta_repo

LARGO = 200                                       # más que esto no es una dirección ni una fecha suelta
_MESES_ES = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
             "ene feb mar abr may jun jul ago sep oct nov dic".split())
_CALLE = (r"calle|c\.|av\.?|avenida|blvd\.?|boulevard|bulevar|calz\.?|calzada|carretera|carr\.|privada|priv\.|andador|callej[oó]n|"
          r"paseo|plaza|prolongaci[oó]n|prol\.|circuito|cerrada|rua|r\.|travessa|pra[çc]a|alameda|rodovia|estrada|"
          r"via|viale|corso|piazza|largo|vicolo|ул\.?|улица|проспект|пр-т|пр\.|пер\.|переулок|площадь|пл\.|шоссе|наб\.|набережная|бульвар")
_STREET = r"street|st|avenue|ave|road|rd|boulevard|blvd|drive|dr|lane|ln|way|court|ct|square|sq|highway|hwy|parkway|pkwy"
# «Av. Universidad 3000», «Calle 5 de Mayo #12», «Via Roma, 10»
_RE_CALLE = re.compile(rf"(?:^|[\n,;]\s*)(?:{_CALLE})\s+[^\n,;:]{{2,45}}?[\s,]*(?:#|n[úu]m\.?|n[º°o]\.?|д\.?)?\s*\d{{1,5}}\b", re.IGNORECASE)
# «221B Baker Street», «1600 Pennsylvania Ave»
_RE_STREET = re.compile(rf"(?:^|[\n,;]\s*)\d{{1,5}}[A-Za-z]?\s+(?:[\w.'’-]+\s+){{1,4}}?(?:{_STREET})\b\.?", re.IGNORECASE)
_RE_COORDENADAS = re.compile(r"^-?\d{1,2}\.\d{3,}\s*,\s*-?\d{1,3}\.\d{3,}$")
_RE_ENLACE = re.compile(r"^(?:https?://|www\.)[^\s<>\"]+\.[^\s<>\"]+$", re.IGNORECASE)
_RE_HORA = re.compile(r"\b(?:(?:a|às|alle|at|в)\s+(?:las?\s+)?)?(\d{1,2})(?:[:.h](\d{2}))?\s*(a\.?\s?m\.?|p\.?\s?m\.?)?(?:\s*(?:hrs?|h|ч)\b\.?)?(?=$|[^\w:]|:\s)",
                      re.IGNORECASE)


@lru_cache(maxsize=1)
def _meses() -> dict[str, int]:
    """«marzo», «mar», «march», «março», «марта»… → 3, en los cinco idiomas."""
    m: dict[str, int] = {}
    listas = list(_MESES_ES)
    for f in sorted((ruta_repo() / "idiomas").glob("*.json")):
        try:
            meta = json.loads(f.read_text(encoding="utf-8")).get("_meta", {})
        except (OSError, ValueError):
            continue
        listas += [meta.get(k, []) for k in ("meses", "meses_genitivo", "meses_cortos")]
    for lista in listas:
        for i, x in enumerate(lista, 1):
            m.setdefault(x.lower().rstrip("."), i)
    return m


def _anio(a: str | None, mes: int, dia: int, hoy: dt.date) -> dt.date | None:
    try:
        if a:
            return dt.date(int(a) + (2000 if len(a) == 2 else 0), mes, dia)
        d = dt.date(hoy.year, mes, dia)
        return d if d >= hoy else dt.date(hoy.year + 1, mes, dia)      # sin año: la próxima
    except ValueError:
        return None


def _fecha(t: str, hoy: dt.date, mes_primero: bool) -> tuple[dt.date, tuple[int, int]] | None:
    """La fecha que dice el texto y de dónde a dónde va. None si no hay, o si hay más de una."""
    nombres = "|".join(sorted(map(re.escape, _meses()), key=len, reverse=True))
    halladas: list[tuple[dt.date | None, tuple[int, int]]] = []
    for m in re.finditer(r"\b(\d{4})-(\d{2})-(\d{2})\b", t):
        halladas.append((_anio(m[1], int(m[2]), int(m[3]), hoy), m.span()))
    for m in re.finditer(r"(?<![\d./-])(\d{1,2})([/.-])(\d{1,2})\2(\d{4}|\d{2})(?![\d./-])", t):
        a, b = int(m[1]), int(m[3])
        dia, mes = (b, a) if (mes_primero and a <= 12) or b > 12 else (a, b)
        halladas.append((_anio(m[4], mes, dia, hoy), m.span()))
    for m in re.finditer(rf"\b(\d{{1,2}})(?:º|\.|st|nd|rd|th)?\s+(?:de\s+|di\s+|of\s+)?({nombres})\b\.?(?:\s*,?\s*(?:de\s+|del\s+|di\s+)?(20\d\d)\b)?", t, re.IGNORECASE):
        halladas.append((_anio(m[3], _meses()[m[2].lower()], int(m[1]), hoy), m.span()))
    if not halladas:
        for m in re.finditer(rf"\b({nombres})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?!\s*:)(?:\s*,?\s*(20\d\d)\b)?", t, re.IGNORECASE):
            if m[1][0].isupper():                  # «May 3», no «may 3 people come in»
                halladas.append((_anio(m[3], _meses()[m[1].lower()], int(m[2]), hoy), m.span()))
    if len(halladas) != 1 or halladas[0][0] is None:
        return None
    return halladas[0]      # type: ignore[return-value]


def _hora(t: str) -> tuple[str, tuple[int, int] | None]:
    for m in _RE_HORA.finditer(t):
        h, minuto, mitad = int(m[1]), m[2], (m[3] or "").lower()
        if not minuto and not mitad and not re.match(r"(?:a\s+las?|às|alle|at|в)\s", m[0], re.IGNORECASE):
            continue                               # un número suelto no es una hora
        if mitad and not 1 <= h <= 12:
            continue
        h = h % 12 + (12 if mitad.startswith("p") else 0) if mitad else h
        if h < 24 and int(minuto or 0) < 60:
            return f"{h:02d}:{int(minuto or 0):02d}", m.span()
    return "", None


def _titulo(t: str) -> str:
    """Lo que queda al quitar la fecha y la hora, si parece un título: «Examen de Álgebra»."""
    t = re.sub(r"\s+", " ", re.sub(r"[()\[\]«»\"“”]", " ", t))
    orilla = r"(?:el|la|los|las|a|al|de|del|en|on|at|the|in|il|alle|dia|día|o|às|no|na|para|hrs?|h|lunes|martes|mi[ée]rcoles|jueves|viernes|s[áa]bado|domingo|" \
             r"monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
    antes = None
    while antes != t:
        antes = t
        t = re.sub(rf"^(?:{orilla}\b|[\s,.;:·|–—-])+|(?:[\s,.;:·|–—-]|\b{orilla})+$", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s+([,.;:])", r"\1", t)
    return t if 3 <= len(t) <= 60 and re.search(r"[^\W\d_]{3}", t) else ""


def que_es(texto: str, hoy: dt.date | None = None, mes_primero: bool = False) -> dict[str, Any] | None:
    hoy = hoy or dt.date.today()
    t = texto.strip()
    if _RE_ENLACE.match(t) and len(t) <= 2000:
        url = t if "://" in t else "https://" + t
        sitio = re.sub(r"^www\.", "", url.split("://", 1)[1].split("/", 1)[0].split("?", 1)[0].rsplit("@", 1)[-1])
        return {"tipo": "enlace", "dato": url, "sitio": sitio}
    if not 4 <= len(t) <= LARGO or t.count("\n") > 3:
        return None
    if _RE_COORDENADAS.match(t):
        return {"tipo": "lugar", "dato": re.sub(r"\s+", "", t)}
    f = _fecha(t, hoy, mes_primero)
    calle = _RE_CALLE.search(t) or _RE_STREET.search(t)
    if f and (calle and calle.start() <= f[1][0] and f[1][1] <= calle.end() or re.search(rf"(?:^|[\n,;]\s*)(?:{_CALLE})\s*$", t[:f[1][0]], re.IGNORECASE)):
        calle, f = True, None                      # la fecha es el nombre de la calle: «5 de Mayo #12»
    if f and f[0] >= hoy:
        resto = t[:f[1][0]] + " " + t[f[1][1]:]
        hora, donde = _hora(resto)
        if donde:
            resto = resto[:donde[0]] + " " + resto[donde[1]:]
        return {"tipo": "fecha", "dato": f[0].isoformat(), "hora": hora, "titulo": _titulo(resto)}
    if not f and calle:
        return {"tipo": "lugar", "dato": re.sub(r"\s*\n\s*", ", ", t)}
    return None


def al_copiar() -> int:
    """Lo corre «wl-paste --watch» con cada cosa copiada (aunori-portapapeles): primero se guarda en el historial
    (cliphist se salta lo que una app marcó como contraseña) y después, si es un texto corto, se mira qué es."""
    copia = sys.stdin.buffer.read()
    try:
        subprocess.run(["cliphist", "-max-items", "500", "store"], input=copia, timeout=20, check=False)
    except (OSError, subprocess.SubprocessError) as e:
        print(f"cliphist: {e}", file=sys.stderr)
    if os.environ.get("CLIPBOARD_STATE", "data") == "data" and 3 < len(copia) <= 2000:
        try:
            ofrecer(copia.decode("utf-8"))
        except UnicodeDecodeError:
            pass
    return 0


def ofrecer(texto: str) -> None:
    """A la isla, si está pedido (Ajustes › Apariencia › Sugerencias al copiar)."""
    from . import datos, idioma
    ap = datos.cargar("ajustes")[0].get("apariencia") or {}
    if ap.get("sugerencias") is False:
        return
    x = que_es(texto, mes_primero=idioma.activo() == "en")
    if x:
        interfaz("isla", "ofrecer", json.dumps(x, ensure_ascii=False))
