#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Extrae una paleta oscura armónica en OKLCH a partir de una imagen de fondo propia.

Conserva las luminosidades y contrastes accesibles de Aunori (siempre modo oscuro) y gira
los matices de fondo, acento, acento2 y brillo para acompañar los colores dominantes de la imagen.
Escribe ~/.cache/aunori/paletas/imagen-0.json en el mismo formato de 29 pasos solares que Tema.qml.
"""

from __future__ import annotations

import json
import math
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import color as c  # noqa: E402
import generar_paletas as g  # noqa: E402

EXTENSIONES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".avif"}


def cache_paletas() -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "aunori" / "paletas"


def ruta_tabla() -> Path:
    return cache_paletas() / "imagen-0.json"


def _dist_matiz(h1: float, h2: float) -> float:
    d = abs(h1 - h2) % 360.0
    return 360.0 - d if d > 180.0 else d


def extraer_matices(ruta_imagen: str | Path) -> tuple[float, float, float]:
    """Devuelve (H_acento1, H_acento2, H_base) en grados OKLCH a partir de la imagen."""
    from PIL import Image

    with Image.open(ruta_imagen) as im:
        im = im.convert("RGB")
        im.thumbnail((96, 96))
        pix = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())

    bins = [0.0] * 24           # 15° por cubeta para acentos vivos
    bins_base = [0.0] * 24      # 15° por cubeta para el tono base oscuro
    sum_cos = [0.0] * 24
    sum_sin = [0.0] * 24

    for r, gr, b in pix:
        hex_c = f"#{r:02x}{gr:02x}{b:02x}"
        L, C, H = c.a_oklch(hex_c)
        idx = int(H // 15.0) % 24
        rad = math.radians(H)
        if C >= 0.045 and 0.18 <= L <= 0.90:
            peso = (C ** 1.35) * (1.0 - abs(L - 0.56) * 0.85)
            bins[idx] += peso
            sum_cos[idx] += math.cos(rad) * peso
            sum_sin[idx] += math.sin(rad) * peso
        if C >= 0.015 and L <= 0.65:
            bins_base[idx] += C * (1.0 - L * 0.6)

    def _matiz_bin(i: int) -> float:
        if bins[i] > 1e-6:
            return math.degrees(math.atan2(sum_sin[i], sum_cos[i])) % 360.0
        return (i * 15.0 + 7.5) % 360.0

    orden = sorted(range(24), key=lambda i: bins[i], reverse=True)
    if bins[orden[0]] <= 1e-5:
        # Imagen casi monocroma / blanco y negro: ámbar suave sereno
        return 52.0, 210.0, 235.0

    h1 = _matiz_bin(orden[0])
    h2 = (h1 + 36.0) % 360.0
    for idx in orden[1:]:
        if bins[idx] < bins[orden[0]] * 0.14:
            break
        cand = _matiz_bin(idx)
        if _dist_matiz(h1, cand) >= 34.0:
            h2 = cand
            break

    base_idx = max(range(24), key=lambda i: bins_base[i])
    h_base = (base_idx * 15.0 + 7.5) % 360.0 if bins_base[base_idx] > 1e-5 else h1
    return h1, h2, h_base


def construir_paleta_dia(ruta_imagen: str | Path, datos: dict[str, Any] | None = None) -> dict[str, str]:
    """Construye los 33 tokens de día (modo oscuro garantizado) para la imagen dada."""
    datos = datos or g.fuente()
    h1, h2, h_base = extraer_matices(ruta_imagen)
    # Elegimos base cálida (tierra) o fría (mar) para preservar los niveles de contraste
    es_calido = h1 < 95.0 or h1 > 315.0
    base = dict(datos["paisajes"]["tierra" if es_calido else "mar"]["dia"])
    out = dict(base)

    for tok in g.NEUTROS:
        L, C, _ = c.a_oklch(base[tok])
        out[tok] = c.desde_oklch(L, min(C, 0.026), h_base)

    for tok in ("acento", "acento_hover", "acento_pulsado", "osd_inicio"):
        L, C, _ = c.a_oklch(base[tok])
        out[tok] = c.desde_oklch(L, max(0.08, min(0.16, C)), h1)

    for tok in ("acento2", "brillo_fin", "osd_fin", "enlace"):
        L, C, _ = c.a_oklch(base[tok])
        out[tok] = c.desde_oklch(L, max(0.07, min(0.15, C)), h2)

    for tok in g.CALIDOS:
        L, C, _ = c.a_oklch(base[tok])
        out[tok] = c.desde_oklch(L, min(C, 0.03), h1)

    out["sobre_acento"] = out["fondo"]
    return out


def _escribir_atomico(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="." + ruta.name + ".", dir=ruta.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(texto)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, ruta)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def generar_tabla(ruta_imagen: str | Path, destino: Path | None = None) -> dict[str, str]:
    """Genera ~/.cache/aunori/paletas/imagen-0.json (29 pasos solares) y devuelve la paleta de día."""
    datos = g.fuente()
    dia = construir_paleta_dia(ruta_imagen, datos)
    noche = datos["paisajes"]["noche"]["dia"]
    pasos = [g.en_hora(dia, noche, -7.0 + i * 0.5) for i in range(29)]
    tabla = {"paisaje": "imagen", "variante": 0, "imagen": str(ruta_imagen), "pasos": pasos}
    dest = destino or ruta_tabla()
    _escribir_atomico(dest, json.dumps(tabla, ensure_ascii=False, separators=(",", ":")) + "\n")
    return dia
