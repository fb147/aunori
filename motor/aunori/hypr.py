# SPDX-License-Identifier: GPL-3.0-or-later
"""Datos de Hyprland (10 §3–4). Órdenes del sistema, fuera del catálogo:

  aunori hypr generar      escribe ~/.cache/aunori/hypr/datos.lua (y lo aplica en caliente)
  aunori hypr pantallas    detecta las pantallas y escribe ~/.config/aunori/pantallas.json

datos.lua es una tabla de datos sin código (como personal/atajos.lua, 09 §5.3): variables de la
sesión (las del repositorio y las de los módulos instalados), teclado, pantallas, curvas, tiempos,
desenfoque, medidas de las ventanas y los colores de la hora. hypr/lua/ la carga con un entorno
vacío y vuelve a leerla con AUNORI.recargar().
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from . import datos, idioma
from .base import state_dir, Resultado, cache_dir, config_dir, ejecutar, escribir_atomico, ruta_repo, runtime_dir

RE_INTERNA = re.compile(r"^(eDP|LVDS|DSI)(-|$)")


def _json(nombre: str) -> dict[str, Any]:
    """hardware.json e instalacion.json los escribe el instalador (sin esquema): lectura simple."""
    try:
        return json.loads((config_dir() / f"{nombre}.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def ruta_datos() -> Path:
    return cache_dir() / "hypr" / "datos.lua"


# ── Serializar a Lua (solo datos) ──────────────────────────────────────────────────────

def a_lua(v: Any, sangria: str = "") -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "nil"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)   # las comillas de JSON valen en Lua
    s2 = sangria + " "
    if isinstance(v, (list, tuple)):
        return "{" + ", ".join(a_lua(x, s2) for x in v) + "}"
    if isinstance(v, dict):
        partes = []
        for k, x in v.items():
            clave = k if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k) else f"[{json.dumps(k)}]"
            partes.append(f"\n{s2}{clave} = {a_lua(x, s2)}")
        return "{" + ",".join(partes) + f"\n{sangria}}}"
    raise TypeError(type(v))


# ── Variables de la sesión (10 §3, 08 §7) ──────────────────────────────────────────────

def _leer_env(p: Path) -> list[list[str]]:
    pares = []
    for linea in p.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#") and "=" in linea:
            k, v = linea.split("=", 1)
            pares.append([k.strip(), v.strip()])
    return pares


def variables(cursor: str, tamano: int = 24) -> list[list[str]]:
    repo = ruta_repo()
    pares = []
    for p in sorted((repo / "hypr" / "environment.d").glob("*.conf")):
        pares += _leer_env(p)
    modulos = _json("instalacion").get("modulos", [])
    for m in modulos:
        for p in sorted((repo / "modulos" / m / "environment.d").glob("*.conf")):
            pares += _leer_env(p)
    for par in pares:   # el cursor sigue al paisaje (03 §3.6) y su tamaño a Accesibilidad
        if par[0] in ("XCURSOR_THEME", "HYPRCURSOR_THEME"):
            par[1] = cursor
        elif par[0] in ("XCURSOR_SIZE", "HYPRCURSOR_SIZE"):
            par[1] = str(tamano)
    # Idioma de la sesión de Hyprland (solo aquí, nunca en ~/.config/environment.d: 10 §3). Van
    # siempre, aunque sea el del sistema, para que 09-arranque.lua las ponga y las quite al salir.
    from . import idioma
    lang, language = idioma.locale_de_sesion()
    pares = [par for par in pares if par[0] not in ("LANG", "LANGUAGE")]
    pares.append(["LANG", lang])
    pares.append(["LANGUAGE", language])
    return pares


# ── Pantallas (10 §4) ──────────────────────────────────────────────────────────────────

def la_de_hoy(nombre: str, conectadas: list[str]) -> str:
    """Cómo se llama hoy esa pantalla. El conector de la de la laptop cambia de número según qué gráfica cargue
    primero; las demás se quedan como están."""
    if nombre in conectadas or not RE_INTERNA.match(nombre):
        return nombre
    internas = [n for n in conectadas if RE_INTERNA.match(n)]
    return internas[0] if len(internas) == 1 else nombre


def _una_por_pantalla(guardadas: list[dict[str, Any]], conectadas: list[str]) -> dict[str, dict[str, Any]]:
    """Lo guardado, por el nombre de hoy. Si la de la laptop quedó dos veces, vale la del nombre que está en uso."""
    out: dict[str, dict[str, Any]] = {}
    for p in sorted(guardadas, key=lambda p: p["nombre"] not in conectadas):      # primero, las de nombre exacto
        n = la_de_hoy(p["nombre"], conectadas)
        antes = out.get(n)
        out[n] = {**p, **(antes or {}), "nombre": n}
        if antes and p.get("principal"):
            out[n]["principal"] = True
    return out


def pantallas_detectar() -> Resultado:
    lista: list[dict[str, Any]] = []
    conectadas: list[str] = []
    monitores = None
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and shutil.which("hyprctl"):
        try:
            monitores = json.loads(ejecutar(["hyprctl", "monitors", "all", "-j"], timeout=3).stdout or "[]")
        except (ValueError, subprocess.TimeoutExpired):
            pass       # la firma es de una sesión que ya se cerró: una terminal vieja, o reparando desde la de respaldo
    if monitores is not None:
        for m in monitores:
            conectadas.append(m["name"])
            if m.get("disabled") or (m.get("mirrorOf") or "none") != "none":
                continue
            # la frecuencia más alta en la resolución de ahora: Hyprland arranca con «preferred», que en
            # muchos paneles es 60 Hz aunque den 120–240 (con eso todo se siente menos fluido)
            hz = m["refreshRate"]
            for modo in m.get("availableModes") or []:
                r = re.match(r"^(\d+)x(\d+)@([\d.]+)Hz$", modo)
                if r and int(r.group(1)) == m["width"] and int(r.group(2)) == m["height"]:
                    hz = max(hz, float(r.group(3)))
            lista.append({"nombre": m["name"], "modo": f"{m['width']}x{m['height']}@{round(hz, 2)}",
                          "escala": round(m["scale"], 4), "posicion": f"{m['x']}x{m['y']}",
                          "interna": bool(RE_INTERNA.match(m["name"]))})
    else:   # fuera de la sesión: lo conectado en /sys/class/drm, con modo y escala automáticos
        for d in sorted(Path("/sys/class/drm").glob("card*-*")):
            try:
                if (d / "status").read_text().strip() != "connected":
                    continue
            except OSError:
                continue
            nombre = d.name.split("-", 1)[1]
            conectadas.append(nombre)
            lista.append({"nombre": nombre, "modo": "highrr" if RE_INTERNA.match(nombre) else "preferred", "escala": "auto", "posicion": "auto",
                          "interna": bool(RE_INTERNA.match(nombre))})
    if not lista:
        return Resultado(False, idioma.t("No encontré pantallas conectadas."))
    lista.sort(key=lambda p: (not p["interna"], p["posicion"]))
    v, _ = datos.cargar("pantallas")
    conocidas = _una_por_pantalla(v.get("pantallas", []), conectadas)
    for p in lista:   # lo que ya se eligió en Ajustes se respeta: modo, escala, giro, lado y cuál es la principal
        conocidas[p["nombre"]] = {**p, **conocidas.get(p["nombre"], {}), "interna": p["interna"]}
    v["pantallas"] = list(conocidas.values())
    principales = [p["nombre"] for p in v["pantallas"] if p.get("principal")]   # una sola: la elegida en Ajustes o, si no hay, la de la laptop
    for p in v["pantallas"]:
        p["principal"] = p["nombre"] == (principales[0] if len(principales) == 1 else lista[0]["nombre"])
    datos.guardar("pantallas", v)
    return Resultado(True, idioma.t("Pantallas: {lista}.", lista=", ".join(f"{p['nombre']} {p['modo']}" for p in lista)),
                     {"pantallas": lista})


# ── El archivo de datos ────────────────────────────────────────────────────────────────

def _rgba(h: str, alfa: str = "ff") -> str:
    return f"rgba({h.lstrip('#')}{alfa})"


def armar(momento: dt.datetime | None = None) -> dict[str, Any]:
    from . import apariencia, modulos
    ap = apariencia.ajustes()["apariencia"]
    g = apariencia._tema("generar_paletas")
    momento = momento or dt.datetime.now().astimezone()
    if not ap.get("sigue_hora", True):
        momento = momento.replace(hour=13, minute=0)
    pal = g.paleta(apariencia._paisaje_efectivo(ap), ap["variante"], momento)["colores"]
    tema = json.loads((ruta_repo() / "tema" / "tema.json").read_text(encoding="utf-8"))
    fuente = g.fuente()
    cursor = fuente["paisajes"][ap["paisaje"]]["cursor"]
    hw = _json("hardware")
    from . import preferencias as pref
    pant = datos.cargar("pantallas")[0].get("pantallas", []) if (config_dir() / "pantallas.json").exists() else []
    v = dict(tema["ventanas"])
    curvas = dict(tema["curvas"])
    tiempos = dict(tema["tiempos_ms"])
    reducido = bool(ap.get("movimiento_reducido"))
    if not reducido:   # modo sereno: curvas y tiempos propios de Hyprland (tema.json «sereno_hypr»)
        sereno = tema.get("sereno_hypr", {})
        curvas.update(sereno.get("curvas", {}))
        tiempos.update(sereno.get("tiempos_ms", {}))
    acc = pref.seccion("accesibilidad")
    cursor_tamano = int(24 if acc.get("cursor") is None else acc["cursor"])
    efectos = ap.get("efectos")
    if efectos not in ("fuerte", "equilibrado", "suave", "ninguno"):
        efectos = "fuerte"
    if ap.get("simple") is True and efectos != "ninguno":   # Modo simple (03 §6.7)
        efectos = "suave"
    # Modo lite (03 §6.6): el de Ajustes o el del árbitro (batería baja, perfil Ahorro de batería: 08 §3.3)
    try:
        auto = bool(json.loads((runtime_dir() / "energia.json").read_text(encoding="utf-8")).get("modo_lite"))
    except (OSError, ValueError, AttributeError):
        auto = False
    lite = ap.get("lite") is True or auto
    papeles = tema["transparencia"]   # 03 §5.2: la de fábrica de cada papel
    transparencia = papeles["inactiva"] if ap.get("transparencia") is None else ap["transparencia"]
    return {
        "version": 1,
        "generado": momento.isoformat(timespec="minutes"),
        "entorno": variables(cursor, cursor_tamano),
        "cursor": {"tema": cursor, "tamano": cursor_tamano},
        "teclado": {**(hw.get("teclado") or {"layout": "us", "variante": "", "modelo": "", "opciones": ""}),
                    **(pref.seccion("entrada")["teclado"] or {})},
        "entrada": {k: x for k, x in pref.seccion("entrada").items() if k != "teclado"},
        "zoom": acc["zoom"],
        "touchpad": bool(hw.get("touchpad", False)),
        "pantallas": pant,
        "tapa": f"/proc/acpi/button/lid/{tapa}/state" if (tapa := (hw.get("portatil") or {}).get("tapa")) else "",
        "curvas": curvas,
        "tiempos": tiempos,
        "curva_de": tema["curva_de"],
        "asistente": modulos.activo("asistente"),   # apagado o sin instalar, sus teclas quedan libres (13 §13.1)
        "reducido": reducido,
        "efectos": efectos,
        "lite": lite,
        "desenfoque": tema["desenfoque"],
        "ventanas": v,
        "transparencia": max(0, min(40, int(transparencia))),
        "proporcion_activa": round(papeles["activa"] / papeles["inactiva"], 6),
        "mapa": mapa(pal, fuente),
        # lo que Hyprland dice por su cuenta cuando la interfaz no está (07-atajos)
        "textos": {"sin_respuesta": idioma.t("Aunori no respondió. Intenta otra vez en unos segundos.")},
        "colores": {
            "borde_activo": [_rgba(pal["acento"]), _rgba(pal["acento2"])],
            "borde_inactivo": _rgba(pal["encabezado"]),
            "sombra": _rgba(pal["fondo"], v["sombra_alfa"]),
            "acento": _rgba(pal["acento"]),
            "fondo": _rgba(pal["fondo"]),
        },
    }


def _mezcla(a: str, b: str) -> str:
    """Mitad y mitad (06 §6.2: el color del elemento al 50 % con el acento)."""
    x = [(int(a[i:i + 2], 16) + int(b[i:i + 2], 16)) // 2 for i in (1, 3, 5)]
    return "#" + "".join(f"{v:02x}" for v in x)


def mapa(pal: dict[str, str], fuente: dict[str, Any]) -> dict[str, Any]:
    """Entornos y elementos para el mapa de escritorios (06 §3.1) y la inmersión (§6.2)."""
    from . import entornos
    try:
        f = entornos.foto()
    except Exception:  # noqa: BLE001 — sin datos todavía: el mapa mínimo
        return {"entornos": [{"numero": 1, "nombre": idioma.t("Personal"), "activo": True}], "grupos": [], "ultimo": 1}
    colores = fuente.get("elementos", {})
    es = f["entornos"]["entornos"]
    por_id = {e["id"]: e for e in es}
    grupos = []
    for x in f["elementos"]["elementos"]:
        e = por_id.get(x["entorno"])
        if not e:
            continue
        c = colores.get(x["color"], pal["acento"])
        grupos.append({"e": e["numero"], "p": x["posicion"], "sigla": x["sigla"], "nombre": x["nombre"],
                       "orden": x.get("orden", x["posicion"]),
                       "borde": [_rgba(_mezcla(c, pal["acento"])), _rgba(_mezcla(c, pal["acento2"]))]})
    ultimo = por_id.get(f["entornos"].get("ultimo", ""), es[0] if es else {"numero": 1})
    try:   # el último que se usó en la sesión (lo escribe Hyprland al cambiar, 06 §6.1)
        n = int((state_dir() / "entorno").read_text().strip())
        ultimo = next((e for e in es if e["numero"] == n and e["estado"] == "activo"), ultimo)
    except (OSError, ValueError):
        pass
    return {"entornos": [{"numero": e["numero"], "nombre": e["nombre"], "plantilla": e.get("plantilla", ""),
                          "activo": e["estado"] == "activo"} for e in es],
            "grupos": grupos, "ultimo": ultimo["numero"]}


def generar(aplicar: bool = True, momento: dt.datetime | None = None) -> Resultado:
    d = armar(momento)
    escribir_atomico(ruta_datos(), "-- GENERADO por aunori — no editar: lo escribe motor/aunori/hypr.py.\n"
                                   "return " + a_lua(d) + "\n")
    hecho = idioma.t("Datos de Hyprland escritos.")
    if aplicar and os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and shutil.which("hyprctl") \
            and os.environ.get("AUNORI_SIN_SISTEMA") != "1":
        r = ejecutar(["hyprctl", "eval", "if AUNORI and AUNORI.recargar then AUNORI.recargar() end"], timeout=3)
        if r.returncode == 0:
            hecho = idioma.t("Datos de Hyprland escritos. Aplicados en caliente.")
    return Resultado(True, hecho, {"ruta": str(ruta_datos())})


def despachar(args: list[str], origen: str) -> Resultado:
    sub = args[0] if args else ""
    if sub == "generar":
        return generar(aplicar="--sin-aplicar" not in args)
    if sub == "pantallas":
        return pantallas_detectar()
    return Resultado(False, idioma.t("Uso: aunori hypr generar [--sin-aplicar] | pantallas"))
