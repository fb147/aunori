#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Extrae de los documentos los datos del tema, para que nunca se desfasen de ellos.

  docs/03 §3.2, §3.3, §3.5, §3.6  →  tema/paletas/fuente.json   (paletas de día, variantes, fondo)
  docs/03 §4, §5.2, §6, §7         →  tema/tema.json             (letra, efectos, transparencia, luz, formas)
  docs/04 §2, §3, §7.1             →  tema/tema.json             (curvas, tiempos, esperas, llegada,
                                                                Hyprland sereno, partículas)

Uso: extraer.py              escribe los dos JSON
     extraer.py --comprobar  falla si alguno no coincide con los documentos
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DOC03 = RAIZ / "docs" / "03-SISTEMA-DE-DISENO.md"
DOC04 = RAIZ / "docs" / "04-MOVIMIENTO.md"
FUENTE = RAIZ / "tema" / "paletas" / "fuente.json"
TEMA = RAIZ / "tema" / "tema.json"

PAISAJES = ["tierra", "pradera", "bosque", "noche", "mar", "montana"]


def tabla(doc: str, cabecera: str) -> list[list[str]]:
    """Filas de la tabla que empieza con «cabecera» (la primera fila es la cabecera)."""
    i = doc.index(cabecera)
    filas = []
    for linea in doc[i:].split("\n"):
        if not linea.startswith("|"):
            break
        f = [x.strip() for x in linea.strip().strip("|").split("|")]
        if all(set(x) <= set("-: ") for x in f):
            continue
        filas.append(f)
    return filas


def limpio(x: str) -> str:
    return re.sub(r"\s*\(nuevo[^)]*\)", "", x).replace("`", "").replace("**", "").strip()


def numero(x: str) -> float | int:
    x = x.replace(" ", "").replace(",", "")
    v = float(x)
    return int(v) if v.is_integer() else v


# ── 03: paletas ────────────────────────────────────────────────────────────────────────

def fuente(doc: str) -> dict:
    pal = {k: {} for k in PAISAJES}
    for f in tabla(doc, "| Token | Ámbar | Flor | Bosque | Noche (fase) | Mar | Cielo |")[1:]:
        for k, v in zip(PAISAJES, f[1:]):
            pal[k][f[0].strip("`")] = v.strip("`")
    var = {k: [] for k in PAISAJES}
    for f in tabla(doc, "| Variante | Ámbar |")[1:]:
        for k, v in zip(PAISAJES, f[1:]):
            nombre, a, b = re.match(r"(\S+) `(#\w+) → (#\w+)`", v).groups()
            var[k].append({"nombre": nombre, "acento": a, "acento2": b})
    lemas = {}
    # por orden: los ids (tierra, pradera…) quedan aunque cambie el nombre que se muestra
    for k, f in zip(["tierra", "pradera", "bosque", "mar", "montana"], tabla(doc, "| Paisaje | Lema")[1:]):
        lemas[k] = {"nombre": f[0].strip("*"), "lema": f[1], "detalle": f[2]}
    t = tabla(doc, "| Arcilla | Ocre |")
    elementos = dict(zip(t[0], [x.strip("`") for x in t[1]]))
    extra = {k: {} for k in PAISAJES}
    for f in tabla(doc, "| | Ámbar | Flor | Bosque | Noche (fase) | Mar | Cielo |")[1:]:
        for k, v in zip(PAISAJES, f[1:]):
            if f[0].startswith("Cinco tonos"):
                extra[k]["cerros"] = re.findall(r"#\w{6}", v)
            elif f[0].startswith("Tinte"):
                col, fz = re.match(r"`(#\w+)` \(([\d.]+)\)", v).groups()
                extra[k]["tinte_cielo"] = {"color": col, "fuerza": float(fz)}
            elif f[0].startswith("Cursor"):
                extra[k]["cursor"] = v if v.startswith("Bibata") else "Bibata-Modern-" + v
            elif f[0].startswith("Carpetas"):
                extra[k]["carpetas"] = v.strip("`")
    return {"_": "Extraído de docs/03 (§3.2, §3.3, §3.5 y §3.6) por tema/extraer.py. No se edita a mano: se cambia 03.",
            "orden": ["tierra", "pradera", "bosque", "mar", "montana"],
            "paisajes": {k: {**lemas.get(k, {"nombre": "Noche", "lema": "", "detalle": ""}),
                             "dia": pal[k], "variantes": var[k], **extra[k]} for k in PAISAJES},
            "elementos": elementos}


# ── 03 y 04: tema ──────────────────────────────────────────────────────────────────────

def tema(d3: str, d4: str) -> dict:
    curvas = {}
    for f in tabla(d4, "| Curva | Bézier |")[1:]:
        curvas[f[0].strip("`").replace("aunori-", "")] = [float(x) for x in re.findall(r"[\d.]+", f[1])]

    tiempos, curva_de = {}, {}
    for f in tabla(d4, "| Clave | ms | Curva |")[1:]:
        claves = [k.strip(" `") for k in f[0].split("·")]
        ms = [numero(m) for m in f[1].split("·")]
        cur = [c.strip() for c in f[2].split("·")]
        for i, k in enumerate(claves):
            tiempos[k] = ms[min(i, len(ms) - 1)]
            curva_de[k] = cur[min(i, len(cur) - 1)]
    esperas = {}
    for f in tabla(d4, "| Clave | ms | Qué |")[1:]:
        for k, ms in zip(f[0].split("·"), f[1].split("·")):
            esperas[k.strip(" `")] = numero(ms)
    detalles = {}
    i = d4.index("(`detalles_ms`)")
    for f in tabla(d4[i:], "| Clave | ms | Qué |")[1:]:
        for k, ms in zip(f[0].split("·"), f[1].split("·")):
            detalles[k.strip(" `")] = numero(ms)
    llegada = {}
    i = d4.index("(`llegada_ms`)")
    for f in tabla(d4[i:], "| Clave | ms | Qué |")[1:]:
        for k, ms in zip(f[0].split("·"), f[1].split("·")):
            llegada[k.strip(" `")] = numero(ms)
    sereno = {"curvas": {f[0].strip("`"): [float(x) for x in re.findall(r"[\d.]+", f[1])]
                         for f in tabla(d4, "| Curva serena | Bézier |")[1:]},
              "tiempos_ms": {}}
    for f in tabla(d4, "| Clave serena | ms |")[1:]:
        for k, ms in zip(f[0].split("·"), f[1].split("·")):
            sereno["tiempos_ms"][k.strip(" `")] = numero(ms)

    letra = {}
    nombres = {"Reloj del bloqueo": "reloj_bloqueo", "Saludo de Inicio": "saludo",
               "Título de estado vacío": "titulo_vacio", "Título de panel": "titulo_panel",
               "Texto de lista y controles": "control", "Texto base (11 pt)": "base",
               "Metadatos": "meta", "Teclas dibujadas": "tecla",
               "Pregunta de llegada («¿Qué haremos hoy?»)": "llegada"}
    for f in tabla(d3, "| Uso | Fuente | Tamaño")[1:]:
        uso = limpio(f[0])
        if uso in nombres:
            letra[nombres[uso]] = {"px": numero(f[2]), "peso": int(re.match(r"\d+", f[3]).group())}
        else:
            letra["mono"] = limpio(f[1])
    letra["familia"] = "Nunito"

    niveles = {}
    for f in tabla(d3, "| Nivel | `alfaVidrio` |")[1:]:
        n = f[0].strip("`")
        niveles[n] = dict(zip(["alfaVidrio", "alfaElevado", "halo", "brillo", "bordeVidrio", "luz"],
                              [numero(x) for x in f[1:7]]))

    papeles = {"Ventana activa": "activa", "Ventanas inactivas": "inactiva", "Menús, paneles, avisos y Ajustes": "flotante",
               "Barra lateral y tarjetas de Inicio": "lateral", "Barra superior y muelle": "barra"}
    transparencia = {papeles[limpio(f[0])]: numero(f[1]) for f in tabla(d3, "| Papel | Transparencia de fábrica |")[1:]}

    formas = {}
    for f in tabla(d3, "| Qué | Valor |")[1:]:
        formas[limpio(f[0])] = limpio(f[1])
    radios = {"panel": int(re.search(r"\d+", formas["Paneles"]).group()),
              "editor": int(re.search(r"\d+", formas["Editor de Inicio"]).group()),
              "ventana": int(re.search(r"Radio (\d+)", formas["Ventanas de Hyprland"]).group(1))}
    alto = re.findall(r"\d+", formas["Botones"])
    botones = {"alto": int(alto[0]), "alto_mini": int(alto[1])}
    mas = re.findall(r"\d+", formas["(+) transparente"])

    halo = {}
    for f in tabla(d3, "| Parte | Forma | Color | Movimiento |")[1:]:
        r = re.search(r"(\d+) px", f[1])
        halo[limpio(f[0])] = int(r.group(1)) if r else None
    particulas = []
    for f in tabla(d4, "| Cuándo | Cuántas | Hacia dónde |")[1:]:
        particulas.append({"cuando": limpio(f[0]), "cuantas": int(f[1])})

    # 03 §5.3: desenfoque de Hyprland (bloque lua) y §7: ventanas
    bloque = re.search(r"```lua\s*\nblur = \{(.*?)\}\s*\n```", d3, re.S).group(1)
    desenfoque = {}
    for k, v in re.findall(r"(\w+)\s*=\s*([\w.]+)", bloque):
        desenfoque[k] = True if v == "true" else False if v == "false" else numero(v)
    vent = formas["Ventanas de Hyprland"]
    ventanas = {"radio": int(re.search(r"Radio (\d+)", vent).group(1)),
                "rounding_power": float(re.search(r"rounding_power\s+([\d.]+)", vent).group(1)),
                "borde": int(re.search(r"borde (\d+) px", vent).group(1)),
                "angulo_borde": int(re.search(r"a (\d+)°", vent).group(1)),
                "hueco_dentro": int(re.search(r"huecos (\d+) \(dentro\)", vent).group(1)),
                "hueco_fuera": int(re.search(r"y (\d+) \(fuera\)", vent).group(1)),
                "sombra_alfa": re.search(r"alfa (\w{2})", vent).group(1),
                "sombra_alcance": int(re.search(r"alcance (\d+)", vent).group(1)),
                "sombra_potencia": int(re.search(r"potencia (\d+)", vent).group(1))}

    claves = {"Desde la barra": "barra", "Banners de la barra": "banner", "Centradas": "centrada",
              "Desde el muelle": "muelle", "Desde la barra lateral": "lateral", "Desde una ficha": "ficha",
              "Desde el puntero": "puntero"}
    familias = {}
    for f in tabla(d4, "| Familia | `escala_min` |")[1:]:
        if f[0] in claves:
            d = re.match(r"([+−-]?\d+)", f[2].replace("−", "-"))
            familias[claves[f[0]]] = {"escala_min": float(f[1]), "desplazamiento": int(d.group(1)) if d else 0,
                                      "origen": f[3]}

    return {
        "_": "Extraído de docs/03 y docs/04 por tema/extraer.py. No se edita a mano: se cambian los documentos.",
        "curvas": curvas,
        "tiempos_ms": tiempos,
        "curva_de": curva_de,
        "esperas_ms": esperas,
        "detalles_ms": detalles,
        "llegada_ms": llegada,
        "sereno_hypr": sereno,
        "letra": letra,
        "efectos": niveles,
        "efectos_fabrica": "fuerte",
        "transparencia": transparencia,
        "radios": radios,
        "botones": botones,
        "mas": {"caja": int(mas[0]), "radio_pct": int(mas[1])},
        "cuadricula": 4,
        "halo": {"interior_px": halo.get("Halo interior"), "filo_px": halo.get("Filo encendido"), "estela_puntos": 6},
        "particulas": particulas,
        "familias": familias,
        "desenfoque": desenfoque,
        "ventanas": ventanas,
    }


def main(argv: list[str]) -> int:
    d3 = DOC03.read_text(encoding="utf-8")
    d4 = DOC04.read_text(encoding="utf-8")
    salidas = {FUENTE: fuente(d3), TEMA: tema(d3, d4)}
    if "--comprobar" in argv:
        mal = [p for p, datos in salidas.items()
               if not p.exists() or json.loads(p.read_text(encoding="utf-8")) != datos]
        for p in mal:
            print(f"  {p.relative_to(RAIZ)} no coincide con los documentos: corre tema/extraer.py")
        print("Tema y documentos: " + ("desfasados." if mal else "coinciden."))
        return 1 if mal else 0
    for p, datos in salidas.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(p.relative_to(RAIZ))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
