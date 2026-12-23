# SPDX-License-Identifier: GPL-3.0-or-later
"""Idiomas de Aunori (05 §16, 09 §6.1, 10 §7).

Los textos del código están en español (México), que es la base y las claves de
idiomas/<código>.json (al estilo de gettext). Los otros idiomas (en, pt, it, ru)
viven en un solo JSON por idioma en la raíz del repositorio.

Uso:
  t("Hola, {nombre}", nombre="Ana")
  n(count, "1 ventana", "{n} ventanas")
  fecha_larga(datetime.now())

Desde bash (instalador y módulos):
  python3 -I -B -m aunori.idioma t "Texto {x}" x=valor
  python3 -I -B -m aunori.idioma detectar
  python3 -I -B -m aunori.idioma meta sn
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

from .base import config_dir, ruta_repo

IDIOMAS = ("es", "en", "pt", "it", "ru")

NOMBRES_PROPIOS: dict[str, str] = {
    "es": "Español",
    "en": "English",
    "pt": "Português",
    "it": "Italiano",
    "ru": "Русский",
}

# Código → (LANG, LANGUAGE) para la sesión de Hyprland y las apps
LOCALES: dict[str, tuple[str, str]] = {
    "es": ("es_MX.UTF-8", "es_MX:es"),
    "en": ("en_US.UTF-8", "en_US:en"),
    "pt": ("pt_BR.UTF-8", "pt_BR:pt"),
    "it": ("it_IT.UTF-8", "it_IT:it"),
    "ru": ("ru_RU.UTF-8", "ru_RU:ru"),
}

_META_ES: dict[str, Any] = {
    "codigo": "es",
    "nombre": "Español",
    "locale": "es_MX.UTF-8",
    "language": "es_MX:es",
    "si": ["s", "si", "sí"],
    "no": ["n", "no"],
    "sn": "[S/n]",
    "sN": "[s/N]",
    "dias": ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"],
    "dias_cortos": ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"],
    "dias_inicial": ["L", "M", "X", "J", "V", "S", "D"],
    "meses": [
        "enero", "febrero", "marzo", "abril", "mayo", "junio",
        "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
    ],
    "meses_genitivo": [
        "enero", "febrero", "marzo", "abril", "mayo", "junio",
        "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
    ],
    "meses_cortos": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
    "fecha_larga": "{dia} {d} de {mes}",
    "fecha_corta": "{d}/{m}",
}

_CACHE_DIC: dict[str, dict[str, Any]] = {}
_CACHE_AJ: tuple[str, int, str] = ("", -1, "")
_RE_VAR = re.compile(r"\{([A-Za-z0-9_]+)\}")


def _lang_locale_conf() -> str:
    """LANG de /etc/locale.conf: el del sistema, no el de la sesión (que puede ser el que puso Aunori)."""
    try:
        for linea in Path("/etc/locale.conf").read_text(encoding="utf-8", errors="replace").splitlines():
            linea = linea.strip()
            if linea.startswith("LANG="):
                return linea.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def _lang_sistema() -> str:
    return os.environ.get("LANG") or os.environ.get("LC_MESSAGES") or _lang_locale_conf()


def _prefijo(lang: str) -> str:
    return lang.strip().lower().split(".", 1)[0].split("_", 1)[0].split("-", 1)[0]


def locale_de_sesion() -> tuple[str, str]:
    """LANG y LANGUAGE para la sesión de Hyprland (`10` §3).

    Si el sistema está en otro de los cinco idiomas, el elegido en Aunori pasa a las apps
    (es_MX y Aunori en ruso → ru_RU.UTF-8). Si no, el del sistema tal cual y LANGUAGE vacío: así se
    respeta la región (es_ES, pt_PT, en_GB), y con un idioma que Aunori no tiene las apps lo
    conservan (con de_DE, Aunori va en inglés y las apps siguen en alemán).
    """
    sistema = _lang_locale_conf() or os.environ.get("LANG", "")
    elegido = _codigo_ajustes()
    pref = _prefijo(sistema)
    if sistema and (not elegido or pref == elegido or pref not in IDIOMAS):
        return sistema, ""
    return LOCALES[elegido or detectar(sistema)]


def detectar(lang: str | None = None) -> str:
    """Detecta el idioma por defecto desde LANG: es/en/pt/it/ru, y cualquier otro → en."""
    pref = _prefijo(lang if lang is not None else _lang_sistema())
    return pref if pref in IDIOMAS else "en"


def _codigo_ajustes() -> str:
    """Lee idioma.codigo de ajustes.json sin cargar validadores, con caché por mtime."""
    global _CACHE_AJ
    ruta = config_dir() / "ajustes.json"
    clave = str(ruta)
    try:
        st = ruta.stat()
    except OSError:
        return ""
    if _CACHE_AJ[0] == clave and _CACHE_AJ[1] == st.st_mtime_ns:
        return _CACHE_AJ[2]
    cod = ""
    try:
        d = json.loads(ruta.read_text(encoding="utf-8"))
        c = ((d.get("idioma") or {}) if isinstance(d, dict) else {}).get("codigo", "")
        if c in IDIOMAS:
            cod = c
    except (OSError, ValueError, AttributeError):
        pass
    _CACHE_AJ = (clave, st.st_mtime_ns, cod)
    return cod


def activo() -> str:
    """Idioma activo: AUNORI_IDIOMA > ajustes.json > LANG.

    AUNORI_IDIOMA la ponen el instalador (antes de que exista ajustes.json) y las pruebas; nunca
    llega a la sesión (hypr.py solo pasa LANG y LANGUAGE), así que el cambio en Ajustes manda.
    """
    env = (os.environ.get("AUNORI_IDIOMA") or "").strip().lower()
    if env in IDIOMAS:
        return env
    return _codigo_ajustes() or detectar()


def catalogo(cod: str | None = None) -> dict[str, Any]:
    """Diccionario de traducciones del idioma (vacío para es, que es la base)."""
    c = cod or activo()
    if c == "es" or c not in IDIOMAS:
        return {}
    if c not in _CACHE_DIC:
        p = ruta_repo() / "idiomas" / f"{c}.json"
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            _CACHE_DIC[c] = d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            _CACHE_DIC[c] = {}
    return _CACHE_DIC[c]


def meta(cod: str | None = None) -> dict[str, Any]:
    """Metadatos del idioma (días, meses, respuestas sí/no, formato de fecha)."""
    c = cod or activo()
    if c == "es":
        return _META_ES
    m = catalogo(c).get("_meta")
    return {**_META_ES, **m} if isinstance(m, dict) else _META_ES


def _en_catalogo(clave: str) -> tuple[str, Any]:
    """La traducción y en qué idioma está: lo que le falte a un idioma sale en inglés, no en español."""
    c = activo()
    for cod in dict.fromkeys((c, "en")) if c != "es" else ():
        if clave in catalogo(cod):
            return cod, catalogo(cod)[clave]
    return c, None


def _sustituir(texto: str, vars_: dict[str, Any]) -> str:
    if not vars_:
        return texto
    return _RE_VAR.sub(lambda m: str(vars_[m.group(1)]) if m.group(1) in vars_ else m.group(0), texto)


def t(_texto: str, /, **vars_: Any) -> str:
    """Traduce un texto al idioma activo y sustituye variables con nombre ({x})."""
    val = _en_catalogo(_texto)[1]
    return _sustituir(val if isinstance(val, str) else _texto, vars_)


def indice_plural(cantidad: int | float, cod: str | None = None) -> int:
    """Índice de forma plural para el idioma (ru: 3 formas one/few/many; resto: 2)."""
    c = cod or activo()
    k = abs(int(cantidad))
    if c == "ru":
        m10, m100 = k % 10, k % 100
        if m10 == 1 and m100 != 11:
            return 0
        if 2 <= m10 <= 4 and not (12 <= m100 <= 14):
            return 1
        return 2
    return 0 if k == 1 else 1


def n(_cantidad: int, _singular: str, _plural: str, /, **vars_: Any) -> str:
    """Traduce un texto con plurales (clave en el JSON: la forma plural)."""
    c, val = _en_catalogo(_plural)
    idx = indice_plural(_cantidad, c)
    out = _singular if abs(int(_cantidad)) == 1 else _plural
    if isinstance(val, list) and idx < len(val) and isinstance(val[idx], str):
        out = val[idx]
    todos = {"n": _cantidad, **vars_}
    return _sustituir(out, todos)


def pct(x: Any) -> str:
    """«40 %» en español y ruso, «40%» en los demás."""
    return f"{x} %" if activo() in ("es", "ru") else f"{x}%"


def fecha_larga(d: dt.date | dt.datetime, cod: str | None = None) -> str:
    """Fecha legible sin depender del locale del sistema (p. ej. «Lunes 7 de diciembre»)."""
    m = meta(cod)
    dia = m["dias"][d.weekday()]
    mes = m["meses_genitivo"][d.month - 1]
    return _sustituir(m["fecha_larga"], {"dia": dia, "d": d.day, "mes": mes})


def fecha_corta(d: dt.date | dt.datetime, cod: str | None = None) -> str:
    """Día y mes en el orden del idioma: «14/12», «12/14» (inglés), «14.12» (ruso)."""
    return _sustituir(meta(cod).get("fecha_corta") or "{d}/{m}", {"d": f"{d.day:02}", "m": f"{d.month:02}"})


def limpiar_cache() -> None:
    """Limpia la caché en memoria (útil en pruebas al cambiar ajustes.json)."""
    global _CACHE_AJ
    _CACHE_DIC.clear()
    _CACHE_AJ = ("", -1, "")


def _cli(argv: list[str]) -> int:
    if not argv:
        return 2
    sub = argv[0]
    if sub == "detectar":
        print(detectar(argv[1] if len(argv) > 1 else None))
        return 0
    if sub == "activo":
        print(activo())
        return 0
    if sub == "meta" and len(argv) >= 2:
        v = meta().get(argv[1], "")
        print(" ".join(v) if isinstance(v, list) else str(v))
        return 0
    if sub == "t" and len(argv) >= 2:
        vars_ = {}
        for a in argv[2:]:
            if "=" in a:
                k, v = a.split("=", 1)
                vars_[k] = v
        print(t(argv[1], **vars_))
        return 0
    if sub == "n" and len(argv) >= 4:
        cant = int(argv[1])
        vars_ = {}
        for a in argv[4:]:
            if "=" in a:
                k, v = a.split("=", 1)
                vars_[k] = v
        print(n(cant, argv[2], argv[3], **vars_))
        return 0
    if sub == "es-si" and len(argv) >= 2:
        r = argv[1].strip().lower()
        return 0 if r in meta()["si"] else 1
    if sub == "es-no" and len(argv) >= 2:
        r = argv[1].strip().lower()
        return 0 if r in meta()["no"] else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(_cli(sys.argv[1:]))
