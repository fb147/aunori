# SPDX-License-Identifier: GPL-3.0-or-later
"""Lo escrito, como se dice (13 §10.4): las voces naturales leen mal las cifras («595,3», «7 %», «12:05»).

En español los números van en letras. En otros idiomas solo se cambian los signos y las unidades, y las
cifras las lee la voz. La tarjeta muestra siempre el texto original.
"""

from __future__ import annotations

import re
import unicodedata

from . import idioma

_UNO = ("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete "
        "dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete "
        "veintiocho veintinueve").split()
_DIEZ = "treinta cuarenta cincuenta sesenta setenta ochenta noventa".split()
_CIEN = "ciento doscientos trescientos cuatrocientos quinientos seiscientos setecientos ochocientos novecientos".split()


def en_letras(n: int) -> str:
    """Un entero en español: 595 → «quinientos noventa y cinco»."""
    if n < 30:
        return _UNO[n]
    if n < 100:
        return _DIEZ[n // 10 - 3] + (f" y {_UNO[n % 10]}" if n % 10 else "")
    if n == 100:
        return "cien"
    if n < 1000:
        return _CIEN[n // 100 - 1] + (f" {en_letras(n % 100)}" if n % 100 else "")
    for tope, uno, varios in ((10 ** 6, "mil", "mil"), (10 ** 12, "un millón", "millones")):
        if n < tope:
            base = 1000 if tope == 10 ** 6 else 10 ** 6
            k, resto = divmod(n, base)
            # «veintiún mil», «treinta y un millones»: uno pierde la «o» antes de mil y de millones
            antes = re.sub(r"veintiuno$", "veintiún", en_letras(k))
            cabeza = uno if k == 1 else f"{re.sub(r'uno$', 'un', antes)} {varios}"
            return cabeza + (f" {en_letras(resto)}" if resto else "")
    return str(n)


def _hora(m: re.Match[str]) -> str:
    h, mi = int(m[1]), int(m[2])
    if h > 23 or mi > 59:
        return m[0]
    if idioma.activo() != "es":
        return m[0]
    hora = re.sub(r"uno$", "una", en_letras(h))
    if mi == 0:
        return f"{hora} en punto"
    return f"{hora} {'y ' if mi <= 30 else ''}{en_letras(mi)}"


def _numero(m: re.Match[str]) -> str:
    """«1.250» y «1,250» son miles (grupos de tres); «595,3» y «595.3», decimales."""
    t = m[0]
    if re.fullmatch(r"[1-9]\d{0,2}([.,]\d{3})+", t):
        entero, dec = re.sub(r"[.,]", "", t), ""
    else:
        partes = re.fullmatch(r"(\d{1,3}(?:[.,]\d{3})+|\d+)(?:[.,](\d+))?", t)
        if not partes:
            return t
        entero, dec = re.sub(r"[.,]", "", partes[1]), partes[2] or ""
    coma = idioma.t("coma")
    if idioma.activo() != "es" or len(entero) > 12:
        return f"{entero} {coma} {dec}" if dec else entero
    if entero == "1" and not dec:
        return "1"                              # «1 hora», «1 archivo»: la voz elige una o un
    if len(entero) > 1 and entero[0] == "0":    # un código o un teléfono: cifra por cifra
        return " ".join(_UNO[int(c)] for c in entero)
    dicho = en_letras(int(entero))
    if dec:
        ceros = len(dec) - len(dec.lstrip("0"))
        cola = ["cero"] * ceros + ([en_letras(int(dec))] if dec.strip("0") and len(dec) <= 3 else
                                   [_UNO[int(c)] for c in dec[ceros:]])
        dicho += f" {coma} " + " ".join(cola)
    return dicho


def para_voz(texto: str) -> str:
    t = re.sub(r"\.md\b", "", texto)
    t = "".join(c for c in t if c.isspace() or c in "›→⇒|•·+%$€°=" or unicodedata.category(c)[0] in "LNPM")   # sin dibujos ni símbolos
    t = re.sub(r"\s*[›→⇒|•·]+\s*(?=\S)", ", ", re.sub(r"[«»“”„]", "", t))          # «Ajustes › Apps» se dice con una pausa
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\b[^\W\d_]{5,}\b", lambda m: m[0].capitalize() if m[0].isupper() else m[0], t)   # CONTEXTO: palabra, no siglas
    unidades = {"KB": idioma.t("kilobytes"), "MB": idioma.t("megas"), "GB": idioma.t("gigas"), "TB": idioma.t("teras"),
                "°C": idioma.t("grados"), "%": idioma.t("por ciento")}
    t = re.sub(r"(?<=\d)\s*(KB|MB|GB|TB|°C|%)(?!\w)", lambda m: " " + unidades[m[1]], t)
    t = re.sub(r"\b(\d{1,2}):(\d{2})\b(?!:)(?:\s*h\b)?", _hora, t)
    return re.sub(r"(?<![\w.,])\d+(?:[.,]\d+)*(?![\w])", _numero, t)
