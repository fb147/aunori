#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Paletas de Aunori por paisaje, variante y hora (03 §3.2–§3.4).

La paleta de día de cada paisaje sale de tema/paletas/fuente.json (extraída de 03). La hora
la cambia según la altura del sol, siempre en OKLCH y sin tocar la luminosidad (03 §3.2.2):

  Día (sol > 6°)           la paleta de día, tal cual
  Amanecer y atardecer     acento y acento2 hasta un 35 % hacia ámbar y coral (matiz 50°);
  (sol entre −6° y 6°)     tinte, especular y borde_vidrio se entibian hacia el matiz 60°
  Noche (sol < −6°)        los neutros toman el matiz de Noche al 30 %; los acentos pierden
                           el 15 % de croma y se mezclan un 15 % hacia los de Noche
Entre fases la mezcla es continua (sigue a la altura del sol).

Uso:
  generar_paletas.py --revisar                   contraste en 5 paisajes × 3 variantes × 96 pasos
  generar_paletas.py --hora 18:40 [--paisaje P] [--variante N] [--lat L --lon L]
                                                 la paleta de ese momento, en JSON
  generar_paletas.py --prototipo CARPETA         una imagen por paisaje a varias horas
  generar_paletas.py --tablas [CARPETA]          tablas por altura del sol para Tema.qml
                                                 (de fábrica ~/.cache/aunori/paletas)

Tablas: la paleta depende solo del paisaje, la variante y la altura del sol, y fuera de
−7°…7° ya no cambia. Cada tabla guarda 29 pasos (de −7° a 7°, cada 0.5°); Tema.qml calcula
la altura del sol y toma el paso más cercano. Así el shell no repite la lógica del color.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import color as c  # noqa: E402
from textos import n  # noqa: E402

FUENTE = Path(__file__).resolve().parent / "paletas" / "fuente.json"

NEUTROS = ("fondo", "ventana", "boton", "boton_hover", "encabezado", "borde_sutil", "vidrio",
           "vidrio_elevado", "velo", "sombra", "isla", "chip_tablero")
ACENTOS = ("acento", "acento_hover", "acento_pulsado", "acento2")
CALIDOS = ("tinte", "especular", "borde_vidrio")

# Porcentajes de 03 §3.2.2 (se ajustan en el prototipo de color y se escriben en 03).
CREPUSCULO_ACENTOS = 0.35      # hasta 35 % hacia ámbar y coral
CREPUSCULO_MATIZ = 50.0
CREPUSCULO_GIRO = True         # gira el tono conservando el croma (no pasa por el gris)
CREPUSCULO_CALIDOS = 0.35      # cuánto se entibian tinte, especular y borde_vidrio
CALIDOS_MATIZ = 60.0
NOCHE_NEUTROS = 0.30           # matiz de Noche al 30 % (cada tema guarda su color de noche)
NOCHE_PERDIDA_CROMA = 0.15     # los acentos pierden el 15 % de croma
NOCHE_ACENTOS = 0.15           # y se mezclan un 15 % hacia los de Noche
BANDA = 6.0                    # grados: −6° a 6° es amanecer o atardecer

# 03 §3.4: (frente, fondo, mínimo)
PARES = [(t, f, 4.5) for t in ("texto",) for f in ("fondo", "ventana", "boton")] + [
    ("texto_secundario", "ventana", 4.5), ("texto_secundario", "boton", 3.0),
    ("texto_tenue", "ventana", 2.5),
    ("acento", "fondo", 3.0), ("acento", "ventana", 3.0),
    ("sobre_acento", "acento", 4.5), ("sobre_acento", "acento2", 4.5),
    ("enlace", "ventana", 4.5),
    ("exito", "ventana", 3.0), ("aviso", "ventana", 3.0), ("error", "ventana", 3.0),
    ("borde_sutil", "fondo", 1.4),
]
CIELO_MAS_CLARO = "#80b2d8"    # peor caso del vidrio (03 §3.4)
ALFA_BARRA = 0.54


def fuente() -> dict:
    return json.loads(FUENTE.read_text(encoding="utf-8"))


# ── El sol ─────────────────────────────────────────────────────────────────────────────

def altura_sol(momento: dt.datetime, lat: float | None = None, lon: float | None = None) -> float:
    """Grados sobre el horizonte. Sin ubicación: sale a las 7:00 y se pone a las 19:00."""
    if lat is None or lon is None:
        h = momento.hour + momento.minute / 60 + momento.second / 3600
        return 60.0 * math.sin(2 * math.pi * (h - 7) / 24)
    # Posición aproximada del sol (NOAA), suficiente para colores.
    utc = momento.astimezone(dt.timezone.utc)
    dia = utc.timetuple().tm_yday
    hora = utc.hour + utc.minute / 60 + utc.second / 3600
    g = 2 * math.pi / 365 * (dia - 1 + (hora - 12) / 24)
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    ecu = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    solar = hora * 60 + ecu + 4 * lon
    angulo = math.radians(solar / 4 - 180)
    la = math.radians(lat)
    cos_z = math.sin(la) * math.sin(decl) + math.cos(la) * math.cos(decl) * math.cos(angulo)
    return 90 - math.degrees(math.acos(max(-1.0, min(1.0, cos_z))))


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def fases(altura: float) -> tuple[float, float]:
    """(crepúsculo, noche), cada uno de 0 a 1. El crepúsculo es máximo con el sol en el
    horizonte; la noche crece desde 6° hasta −6° y queda completa por debajo."""
    crep = _suave(1 - abs(altura) / BANDA)
    noche = _suave((BANDA - altura) / (2 * BANDA))
    return crep, noche


# ── Mezclas (siempre con la luminosidad intacta) ───────────────────────────────────────

def _hacia(hex1: str, croma: float, matiz: float, t: float) -> str:
    """Mueve el color hacia (croma, matiz) en el plano ab de OKLab, sin tocar L."""
    L, C, H = c.a_oklch(hex1)
    a1, b1 = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    a2, b2 = croma * math.cos(math.radians(matiz)), croma * math.sin(math.radians(matiz))
    a, b = a1 + (a2 - a1) * t, b1 + (b2 - b1) * t
    return c.desde_oklch(L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360)


def _paleta_dia_imagen(datos: dict) -> dict[str, str] | None:
    ruta = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "aunori" / "paletas" / "imagen-0.json"
    try:
        pasos = json.loads(ruta.read_text(encoding="utf-8")).get("pasos") or []
        if pasos:
            return dict(pasos[-1])
    except (OSError, ValueError):
        pass
    return None


def paleta_dia(paisaje: str, variante: int = 0, datos: dict | None = None) -> dict[str, str]:
    """Paleta de día; la variante 1 o 2 cambia acento, sus estados y acento2 (03 §3.3)."""
    datos = datos or fuente()
    if paisaje == "imagen":
        im = _paleta_dia_imagen(datos)
        if im:
            return im
        paisaje = "tierra"
    p = dict(datos["paisajes"][paisaje]["dia"])
    if variante:
        v = datos["paisajes"][paisaje]["variantes"][variante - 1]
        La, Ca, Ha = c.a_oklch(p["acento"])
        nuevo = c.a_oklch(v["acento"])
        for estado in ("acento_hover", "acento_pulsado"):
            Le, Ce, He = c.a_oklch(p[estado])
            p[estado] = c.desde_oklch(min(0.98, nuevo[0] + Le - La), nuevo[1] * (Ce / Ca if Ca else 1),
                                      (nuevo[2] + He - Ha) % 360)
        p["acento"], p["acento2"] = v["acento"], v["acento2"]
    return p


def en_hora(dia: dict[str, str], noche: dict[str, str], altura: float) -> dict[str, str]:
    crep, n = fases(altura)
    p = dict(dia)
    for tok in NEUTROS:
        L, C, H = c.a_oklch(dia[tok])
        _, Cn, Hn = c.a_oklch(noche[tok])
        k = NOCHE_NEUTROS * n
        p[tok] = c.desde_oklch(L, C + (Cn - C) * k, c.mezclar_matiz(H, Hn, k) if C > 1e-4 else Hn)
    for tok in ACENTOS:
        L, C, H = c.a_oklch(dia[tok])
        x = c.desde_oklch(L, C * (1 - NOCHE_PERDIDA_CROMA * n), H)
        _, Cn, Hn = c.a_oklch(noche[tok])
        x = _hacia(x, Cn, Hn, NOCHE_ACENTOS * n)
        Lx, Cx, Hx = c.a_oklch(x)
        if CREPUSCULO_GIRO:
            p[tok] = c.desde_oklch(Lx, Cx, c.mezclar_matiz(Hx, CREPUSCULO_MATIZ, CREPUSCULO_ACENTOS * crep))
        else:
            p[tok] = _hacia(x, max(Cx, 0.12), CREPUSCULO_MATIZ, CREPUSCULO_ACENTOS * crep)
    for tok in CALIDOS:
        _, C, _ = c.a_oklch(dia[tok])
        p[tok] = _hacia(dia[tok], max(C, 0.035), CALIDOS_MATIZ, CREPUSCULO_CALIDOS * crep)
    p["sobre_acento"] = p["fondo"]
    return p


def paleta(paisaje: str, variante: int, momento: dt.datetime, lat=None, lon=None, datos=None) -> dict:
    datos = datos or fuente()
    alt = altura_sol(momento, lat, lon)
    crep, n = fases(alt)
    pal = en_hora(paleta_dia(paisaje, variante, datos), datos["paisajes"]["noche"]["dia"], alt)
    return {"paisaje": paisaje, "variante": variante, "momento": momento.isoformat(timespec="minutes"),
            "sol": round(alt, 1), "crepusculo": round(crep, 3), "noche": round(n, 3), "colores": pal}


# ── Revisión de contraste (03 §3.4) ────────────────────────────────────────────────────

def revisar(datos: dict | None = None) -> list[str]:
    datos = datos or fuente()
    fallos = []
    base = dt.datetime(2026, 1, 1)
    for paisaje in datos["orden"]:
        for variante in range(3):
            for paso in range(96):
                m = base + dt.timedelta(minutes=15 * paso)
                p = paleta(paisaje, variante, m, datos=datos)["colores"]
                pares = [(f, b, p[f], p[b], mn) for f, b, mn in PARES]
                barra = c.sobre(p["vidrio"], ALFA_BARRA, CIELO_MAS_CLARO)
                pares.append(("texto", "barra sobre el cielo", p["texto"], barra, 4.5))
                for f, b, cf, cb, mn in pares:
                    r = c.contraste(cf, cb)
                    if r < mn:
                        fallos.append(f"{paisaje} v{variante} {m:%H:%M}: {f} sobre {b} = {r:.2f} (mín. {mn})")
    return fallos


# ── Prototipo de color ─────────────────────────────────────────────────────────────────

HORAS_PROTOTIPO = ("07:00", "13:00", "18:40", "19:00", "23:00")


def prototipo(carpeta: Path, datos: dict | None = None) -> list[Path]:
    from PIL import Image, ImageDraw, ImageFont

    datos = datos or fuente()
    letra = "/usr/share/fonts/ttf-nunito/Nunito-{}.ttf"
    try:
        f_t = ImageFont.truetype(letra.format("Bold"), 26)
        f_n = ImageFont.truetype(letra.format("Regular"), 18)
        f_p = ImageFont.truetype(letra.format("SemiBold"), 15)
    except OSError:
        f_t = f_n = f_p = ImageFont.load_default()
    carpeta.mkdir(parents=True, exist_ok=True)
    hechas = []
    W, H = 330, 560
    for paisaje in datos["orden"]:
        info = datos["paisajes"][paisaje]
        img = Image.new("RGB", (W * len(HORAS_PROTOTIPO), H + 70), "#000000")
        d = ImageDraw.Draw(img)
        for i, hora in enumerate(HORAS_PROTOTIPO):
            hh, mm = map(int, hora.split(":"))
            r = paleta(paisaje, 0, dt.datetime(2026, 1, 1, hh, mm), datos=datos)
            p = r["colores"]
            x = i * W
            d.rectangle([x, 0, x + W, H + 70], fill=p["fondo"])
            # cielo con los cerros de su paisaje, para ver el vidrio encima
            for k, cerro in enumerate(info["cerros"]):
                y0 = 70 + k * 16
                d.rectangle([x, y0, x + W, 150], fill=cerro)
            d.rectangle([x, 0, x + W, 70], fill=CIELO_MAS_CLARO)
            # barra de vidrio sobre el cielo
            d.rounded_rectangle([x + 14, 14, x + W - 14, 54], 20, fill=c.sobre(p["vidrio"], ALFA_BARRA, CIELO_MAS_CLARO),
                                outline=c.sobre(p["borde_vidrio"], 0.14, p["vidrio"]))
            d.text((x + 30, 22), hora, font=f_n, fill=p["texto_vivo"])
            d.ellipse([x + W - 48, 26, x + W - 32, 42], fill=p["acento"])
            # tarjeta
            d.rounded_rectangle([x + 14, 166, x + W - 14, H - 14], 22, fill=p["ventana"], outline=p["borde_sutil"])
            d.text((x + 32, 182), info["nombre"], font=f_t, fill=p["texto_fuerte"])
            fase = "día" if r["noche"] < 0.05 and r["crepusculo"] < 0.05 else (
                "noche" if r["noche"] > 0.95 else ("amanecer" if hh < 12 else "atardecer"))
            d.text((x + 32, 218), f"sol {r['sol']:+.0f}° · {fase}", font=f_p, fill=p["texto_secundario"])
            d.text((x + 32, 250), "Texto normal sobre la ventana", font=f_n, fill=p["texto"])
            d.text((x + 32, 276), "Pista tenue", font=f_p, fill=p["texto_tenue"])
            d.text((x + 32, 300), "Un enlace", font=f_n, fill=p["enlace"])
            d.rounded_rectangle([x + 32, 336, x + 160, 376], 20, fill=p["acento"])
            d.text((x + 52, 345), "Aceptar", font=f_n, fill=p["sobre_acento"])
            d.rounded_rectangle([x + 172, 336, x + W - 32, 376], 20, fill=p["boton"])
            d.text((x + 190, 345), "Cancelar", font=f_n, fill=p["texto"])
            for j in range(W - 64):  # degradado acento → acento2
                t = j / (W - 65)
                d.line([x + 32 + j, 396, x + 32 + j, 408], fill=c.sobre(p["acento2"], t, p["acento"]))
            for j, tok in enumerate(("exito", "aviso", "error", "acento2")):
                d.ellipse([x + 32 + j * 34, 428, x + 56 + j * 34, 452], fill=p[tok])
            for j, tok in enumerate(("fondo", "ventana", "boton", "boton_hover", "encabezado", "borde_sutil", "vidrio_elevado")):
                d.rectangle([x + 32 + j * 38, 472, x + 64 + j * 38, 504], fill=p[tok], outline=p["borde_sutil"])
            d.text((x + 32, 512), "neutros", font=f_p, fill=p["texto_tenue"])
        d.text((14, H + 30), f"{info['nombre']}: {info['lema']}", font=f_p, fill="#cccccc")
        ruta = carpeta / f"{paisaje}.png"
        img.save(ruta)
        hechas.append(ruta)
    return hechas


SOL_MIN, SOL_MAX, SOL_PASO = -7.0, 7.0, 0.5


def tablas(carpeta: Path, datos: dict | None = None) -> list[Path]:
    datos = datos or fuente()
    carpeta.mkdir(parents=True, exist_ok=True)
    noche = datos["paisajes"]["noche"]["dia"]
    n = int(round((SOL_MAX - SOL_MIN) / SOL_PASO)) + 1
    hechas = []
    indice = {"version": 1, "sol": {"min": SOL_MIN, "max": SOL_MAX, "paso": SOL_PASO},
              "orden": datos["orden"], "paisajes": {}, "elementos": datos["elementos"]}
    for paisaje in datos["orden"]:
        info = datos["paisajes"][paisaje]
        indice["paisajes"][paisaje] = {"nombre": info["nombre"], "lema": info["lema"],
                                       "variantes": ["Base"] + [v["nombre"] for v in info["variantes"]]}
        for variante in range(3):
            dia = paleta_dia(paisaje, variante, datos)
            pasos = [en_hora(dia, noche, SOL_MIN + i * SOL_PASO) for i in range(n)]
            ruta = carpeta / f"{paisaje}-{variante}.json"
            ruta.write_text(json.dumps({"version": 1, "paisaje": paisaje, "variante": variante,
                                        "pasos": pasos}, separators=(",", ":")) + "\n", encoding="utf-8")
            hechas.append(ruta)
    ruta = carpeta / "indice.json"
    ruta.write_text(json.dumps(indice, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    hechas.append(ruta)
    return hechas


def main(argv: list[str]) -> int:
    opc = {"--paisaje": "tierra", "--variante": "0", "--lat": None, "--lon": None, "--hora": None, "--prototipo": None}
    revisar_ = False
    if argv and argv[0] == "--tablas":
        destino = Path(argv[1]) if len(argv) > 1 else Path(
            os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "aunori" / "paletas"
        hechas = tablas(destino)
        print(n(len(hechas), "1 archivo en {destino}", "{n} archivos en {destino}", destino=destino))
        return 0
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--revisar":
            revisar_ = True
            i += 1
        elif a in opc and i + 1 < len(argv):
            opc[a] = argv[i + 1]
            i += 2
        else:
            print(__doc__)
            return 0 if a in ("-h", "--ayuda", "--help") else 2
    datos = fuente()
    if revisar_:
        fallos = revisar(datos)
        for f in fallos[:40]:
            print("  " + f)
        print(f"Fallos de contraste: {len(fallos)} (5 paisajes × 3 variantes × 96 pasos)")
        return 1 if fallos else 0
    if opc["--prototipo"]:
        for r in prototipo(Path(opc["--prototipo"]), datos):
            print(r)
        return 0
    if opc["--hora"]:
        hh, mm = map(int, opc["--hora"].split(":"))
        m = dt.datetime.now().astimezone().replace(hour=hh, minute=mm, second=0, microsecond=0)
        lat = float(opc["--lat"]) if opc["--lat"] else None
        lon = float(opc["--lon"]) if opc["--lon"] else None
        print(json.dumps(paleta(opc["--paisaje"], int(opc["--variante"]), m, lat, lon, datos), ensure_ascii=False, indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
