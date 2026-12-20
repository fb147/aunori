#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Imágenes del tema de Plymouth (04 §6.1): el emblema (un sol sobre dos ondas de luz, en
degradado acento → acento2, 96 px), halo, barra de progreso con punta luminosa, campo de vidrio
y punto de la contraseña, más colores exportados del paisaje elegido (de día) o de los colores de la
sesión (aunori-raiz arranque-colores, con una copia de este archivo en /usr/lib/aunori/).

  python3 generar.py <carpeta> [paisaje]
  python3 generar.py <carpeta> --colores fondo,encabezado,acento,acento2,enlace,texto_fuerte,
                                         texto_secundario,vidrio,error,borde_vidrio,brillo_fin
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[3]


def hexa(h: str, a: int = 255) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a


def rgb_norm(h: str) -> tuple[float, float, float]:
    r, g, b, _ = hexa(h)
    return round(r / 255.0, 3), round(g / 255.0, 3), round(b / 255.0, 3)


def degradado(w: int, h: int, c1, c2) -> Image.Image:
    im = Image.new("RGBA", (w, h))
    for y in range(h):
        t = y / max(1, h - 1)
        im.paste(tuple(round(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + (255,), (0, y, w, y + 1))
    return im


def degradado_h(w: int, h: int, c1, c2) -> Image.Image:
    im = Image.new("RGBA", (w, h))
    for x in range(w):
        t = x / max(1, w - 1)
        im.paste(tuple(round(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + (255,), (x, 0, x + 1, h))
    return im


def emblema(lado: int, c1, c2) -> Image.Image:
    """El emblema: un sol sobre dos ondas de luz, como el fondo."""
    k = 4   # se dibuja al cuádruple y se reduce: bordes suaves
    L = lado * k
    m = Image.new("L", (L, L), 0)
    d = ImageDraw.Draw(m)
    g = 0.072 * L   # grosor del trazo
    r = 0.15 * L
    d.ellipse((0.5 * L - r, 0.355 * L - r, 0.5 * L + r, 0.355 * L + r), outline=255, width=round(g))
    for y0, amp, x0, x1 in ((0.675, 0.07, 0.10, 0.90), (0.84, 0.045, 0.21, 0.79)):
        for i in range(1601):   # el trazo, estampado punto a punto: liso y con las puntas redondas
            t = i / 1600
            x = (x0 + (x1 - x0) * t) * L
            y = (y0 - amp * math.sin(t * 2 * math.pi)) * L
            d.ellipse((x - g / 2, y - g / 2, x + g / 2, y + g / 2), fill=255)
    m = m.resize((lado, lado), Image.LANCZOS)
    fondo = degradado(lado, lado, c1, c2)
    fondo.putalpha(m)
    return fondo


def halo(lado: int, c1, c2) -> Image.Image:
    """La luz que respira detrás del emblema: un círculo del acento que se apaga hacia afuera."""
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    px = im.load()
    r0 = lado / 2
    for y in range(lado):
        for x in range(lado):
            d = math.hypot(x - r0 + 0.5, y - r0 + 0.5) / r0
            if d < 1:
                t = y / lado
                a = (1 - d) ** 2.2
                px[x, y] = tuple(round(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + (round(150 * a),)
    return im


def punta_luz(lado: int, c_acento, c_brillo) -> Image.Image:
    """Punta luminosa radial para el extremo de la barra de progreso."""
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    px = im.load()
    r0 = lado / 2
    for y in range(lado):
        for x in range(lado):
            d = math.hypot(x - r0 + 0.5, y - r0 + 0.5) / r0
            if d < 1:
                core = max(0.0, 1.0 - d / 0.45)
                glow = (1.0 - d) ** 2.4
                t = min(1.0, core * 0.85 + glow * 0.35)
                rgb = tuple(round(c_acento[i] + (c_brillo[i] - c_acento[i]) * t) for i in range(3))
                a = min(255, round(235 * glow + 90 * (core ** 2)))
                px[x, y] = rgb + (a,)
    return im


def redondo(w: int, h: int, color) -> Image.Image:
    k = 4
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius=h * k // 2, fill=color)
    return im.resize((w, h), Image.LANCZOS)


def campo_vidrio(w: int, h: int, c_vidrio, c_borde, c_acento2) -> Image.Image:
    """Campo de contraseña de vidrio: relleno translúcido, velo superior, borde y filo especular."""
    k = 4
    W, H = w * k, h * k
    R = H // 2
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # 1. Relleno translúcido
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=R, fill=c_vidrio[:3] + (216,))

    # 2. Velo de luz sutil en la mitad superior, recortado a la píldora
    velo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vpx = velo.load()
    top_rgb = c_borde[:3]
    limite_y = int(H * 0.46)
    for y in range(limite_y):
        a = round(22 * (1.0 - y / max(1, limite_y)))
        for x in range(W):
            vpx[x, y] = top_rgb + (a,)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, H - 1), radius=R, fill=255)
    velo.putalpha(Image.composite(velo.split()[3], Image.new("L", (W, H), 0), mask))
    im = Image.alpha_composite(im, velo)

    # 3. Borde translúcido de 1 px (4 px a 4x)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=R, outline=c_borde[:3] + (56,), width=k)

    # 3b. Como el vidrio de la sesión (03 §5.1): velo lechoso parejo y contorno de luz todo alrededor,
    # fuerte arriba, tenue a los lados y de nuevo abajo
    lechoso = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    lechoso.putalpha(Image.composite(Image.new("L", (W, H), 13), Image.new("L", (W, H), 0), mask))
    im = Image.alpha_composite(im, lechoso)
    contorno = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    aro = Image.new("L", (W, H), 0)
    ImageDraw.Draw(aro).rounded_rectangle((0, 0, W - 1, H - 1), radius=R, outline=255, width=k)
    cpx, apx = contorno.load(), aro.load()
    for y in range(H):
        v = y / max(1, H - 1)
        a = 0.46 - 0.38 * min(1.0, v / 0.5) if v < 0.5 else 0.08 + 0.18 * (v - 0.5) / 0.5
        for x in range(W):
            if apx[x, y]:
                cpx[x, y] = top_rgb + (round(255 * a * apx[x, y] / 255),)
    im = Image.alpha_composite(im, contorno)

    # 4. Filo especular superior (tramo recto) + reflejo inferior sutil
    filo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fpx = filo.load()
    x0, x1 = R, W - R
    span = max(1, x1 - x0)
    for x in range(x0, x1):
        u = (x - x0) / span
        campana = math.sin(u * math.pi) ** 1.4
        a_top = round(140 * campana)
        a_bot = round(50 * campana)
        for dy in range(k):
            fpx[x, dy] = top_rgb + (a_top,)
            fpx[x, H - 1 - dy] = c_acento2[:3] + (a_bot,)
    im = Image.alpha_composite(im, filo)
    return im.resize((w, h), Image.LANCZOS)


def particula_luz(lado: int, c_rgb) -> Image.Image:
    """Orbe suave pastel flotante para el arranque y cifrado de disco."""
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    px = im.load()
    r0 = lado / 2
    for y in range(lado):
        for x in range(lado):
            d = math.hypot(x - r0 + 0.5, y - r0 + 0.5) / r0
            if d < 1:
                core = max(0.0, 1.0 - d / 0.40) ** 1.6
                glow = (1.0 - d) ** 2.6
                a = min(255, round(155 * glow + 115 * core))
                px[x, y] = c_rgb[:3] + (a,)
    return im


CLAVES = ("fondo", "encabezado", "acento", "acento2", "enlace", "texto_fuerte", "texto_secundario",
          "vidrio", "error", "borde_vidrio", "brillo_fin")


def variables(dia: dict, nombre: str) -> list[str]:
    """Las cinco líneas de color del guion (aunori.script), ya escritas: el instalador y aunori-raiz las
    ponen tal cual en lugar de las que empiezan igual."""
    fr, fg, fb = rgb_norm(dia["fondo"])
    cr, cg, cb = rgb_norm(dia.get("encabezado", dia["fondo"]))
    cr, cg, cb = round((fr + cr) / 2, 3), round((fg + cg) / 2, 3), round((fb + cb) / 2, 3)
    tr, tg, tb = rgb_norm(dia["texto_fuerte"])
    sr, sg, sb = rgb_norm(dia.get("texto_secundario", dia["texto_fuerte"]))
    er, eg, eb = rgb_norm(dia["error"])
    return [f"FONDO_R = {fr}; FONDO_G = {fg}; FONDO_B = {fb};   # {nombre}",
            f"CIELO_R = {cr}; CIELO_G = {cg}; CIELO_B = {cb};   # {nombre}",
            f"TEXTO_R = {tr}; TEXTO_G = {tg}; TEXTO_B = {tb};   # {nombre}",
            f"SEC_R = {sr}; SEC_G = {sg}; SEC_B = {sb};         # {nombre}",
            f"ERROR_R = {er}; ERROR_G = {eg}; ERROR_B = {eb};   # {nombre}"]


def main() -> int:
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    if len(sys.argv) > 3 and sys.argv[2] == "--colores":
        valores = sys.argv[3].split(",")
        if len(valores) != len(CLAVES) or not all(len(v) == 7 and v[0] == "#" and all(c in "0123456789abcdef" for c in v[1:]) for v in valores):
            print("Uso: generar.py <carpeta> --colores " + ",".join(CLAVES) + " (11 colores #rrggbb).", file=sys.stderr)
            return 2
        paisaje, pal = "sesión", {}
        dia_sesion = dict(zip(CLAVES, valores))
    else:
        paisaje = sys.argv[2] if len(sys.argv) > 2 else "pradera"
        pal = json.loads((REPO / "tema/paletas/fuente.json").read_text()) if (REPO / "tema/paletas/fuente.json").exists() else {}
        dia_sesion = None
    dia = dia_sesion or ((pal.get("paisajes") or {}).get(paisaje) or {}).get("dia") or {
        "fondo": "#121329", "encabezado": "#3e2858", "acento": "#f06c96", "acento2": "#ffcf86",
        "enlace": "#56cbf5", "texto_fuerte": "#faf1f7", "texto_secundario": "#b8add0",
        "vidrio": "#171835", "error": "#f26b7a", "borde_vidrio": "#f3e6ff", "brillo_fin": "#ffe9c7",
    }
    a1, a2 = hexa(dia["acento"]), hexa(dia["acento2"])
    enlace = hexa(dia.get("enlace", dia["acento2"]))
    borde = hexa(dia.get("borde_vidrio", dia["texto_fuerte"]))
    brillo = hexa(dia.get("brillo_fin", dia["acento2"]))
    destino.mkdir(parents=True, exist_ok=True)

    emblema(96, a1, a2).save(destino / "emblema.png")
    halo(320, a1, enlace).save(destino / "halo.png")
    redondo(240, 5, hexa(dia["texto_fuerte"], 44)).save(destino / "pista.png")
    barra = degradado_h(240, 5, a1, a2)
    barra.putalpha(redondo(240, 5, (255, 255, 255, 255)).split()[3])
    barra.save(destino / "barra.png")
    punta_luz(28, a2, brillo).save(destino / "punta.png")
    campo_vidrio(320, 48, hexa(dia["vidrio"]), borde, enlace).save(destino / "campo.png")
    particula_luz(14, brillo).save(destino / "punto.png")
    particula_luz(22, enlace).save(destino / "mota_a.png")
    particula_luz(18, a2).save(destino / "mota_b.png")
    particula_luz(16, a1).save(destino / "mota_c.png")

    (destino / "colores.txt").write_text(
        f"{dia['fondo']}\n{dia['error']}\n{dia['texto_fuerte']}\n{dia.get('texto_secundario', dia['texto_fuerte'])}\n"
        f"{dia.get('encabezado', dia['fondo'])}\n",
        encoding="utf-8",
    )
    lineas = variables(dia, paisaje)
    (destino / "variables.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    (destino / "colores.sed").write_text(
        "".join(f"s/^{l.split(' = ')[0]} = .*/{l}/\n" for l in lineas), encoding="utf-8")
    print(f"Plymouth: imágenes de {paisaje} en {destino}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
