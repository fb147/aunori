# SPDX-License-Identifier: GPL-3.0-or-later
"""Guías paso a paso (13 §5.12): lo que solo la persona puede hacer, acompañado. «Conecta Google» → un paso, su página
abierta, y «listo» para el siguiente.

Una guía es un archivo (plantillas/guias/ y personal/guias/), no la IA: los pasos no se inventan y funcionan sin ella. Un
archivo solo puede decir textos, abrir direcciones https o una página de Ajustes: nunca correr nada."""

from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
from typing import Any

from . import idioma
from .base import config_dir, escribir_atomico, interfaz, ruta_repo, state_dir

SIGUE = 30 * 60        # tras esto sin tocarla, «listo» o «siguiente» vuelven a ser de otra cosa
OLVIDA = 24 * 3600     # y con «sigue con la guía» se retoma hasta un día después

# Lo que un secreto de Google parece: ni a una IA ni a la bitácora (13 §5.12)
_SECRETO = re.compile(r"GOCSPX-[\w-]{8,}|\b\d{6,}-\w{10,}\.apps\.googleusercontent\.com|calendar\.google\.com/calendar/ical/\S+/private-\S+", re.I)


def es_secreto(frase: str) -> bool:
    return bool(_SECRETO.search(frase))


# ── Lo que se puede comprobar ────────────────────────────────────────────────────────────

def _google() -> bool:
    from . import cuentas
    return bool(cuentas.estado_cuentas()["google"].get("conectada"))


def _cliente() -> bool:
    from . import cuentas
    return bool(cuentas.cliente()[0])


def _ical() -> bool:
    from . import cuentas
    return bool(cuentas.estado_cuentas().get("ical"))


COMPRUEBA = {"google": _google, "cliente": _cliente, "ical": _ical}


def _cumple(que: str) -> bool:
    try:
        return que in COMPRUEBA and COMPRUEBA[que]()
    except (OSError, ValueError, KeyError, RuntimeError):      # el llavero cerrado, por ejemplo
        return False


# ── Las guías y en cuál va ───────────────────────────────────────────────────────────────

def _sirve(g: Any) -> bool:
    try:
        return bool(g["id"] and g["nombre"] and g["dicen"] and g["caminos"]) and all(p["texto"] for c in g["caminos"] for p in c["pasos"]) and all(c["pasos"] for c in g["caminos"])
    except (KeyError, TypeError):
        return False


def todas() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for d in (ruta_repo() / "plantillas" / "guias", config_dir() / "personal" / "guias"):      # las propias mandan
        for f in sorted(d.glob("*.json")) if d.is_dir() else []:
            try:
                g = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if _sirve(g):
                out[str(g["id"])] = g
    return out


def _ruta() -> Path:
    return state_dir() / "asistente" / "guia.json"


def _leer(plazo: float = SIGUE) -> dict[str, Any]:
    try:
        e = json.loads(_ruta().read_text(encoding="utf-8"))
        return e if e["id"] in todas() and 0 <= time.time() - float(e["hora"]) < plazo else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def _guardar(e: dict[str, Any]) -> dict[str, Any]:
    e["hora"] = time.time()
    _ruta().parent.mkdir(parents=True, exist_ok=True)
    escribir_atomico(_ruta(), json.dumps(e, ensure_ascii=False), modo=0o600)
    return e


def salir() -> None:
    _ruta().unlink(missing_ok=True)


def _paso(e: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]] | None:
    """(guía, camino, paso) de ahora; None si aún no elige camino, o si el archivo cambió."""
    g = todas().get(e.get("id", ""))
    c = next((x for x in g["caminos"] if x.get("id") == e.get("camino")), None) if g else None
    n = int(e.get("paso") or 0)
    return (g, c, c["pasos"][n]) if g and c and 0 <= n < len(c["pasos"]) else None


def ahora() -> dict[str, Any]:
    """Lo que la tarjeta enseña mientras hay una guía en curso (05 §20); {} si no hay."""
    e = _leer()
    if not e:
        return {}
    g = todas()[e["id"]]
    x = _paso(e)
    if not x:
        return {"id": g["id"], "nombre": idioma.t(g["nombre"]), "opciones": [idioma.t(c["nombre"]) for c in g["caminos"]]}
    _, c, p = x
    return {"id": g["id"], "nombre": idioma.t(g["nombre"]), "camino": c["id"], "paso": e["paso"] + 1, "de": len(c["pasos"]), "texto": " ".join(idioma.t(x) for x in (p["texto"], p.get("di")) if x),
            "abre": "ajustes" if str(p.get("abre") or "").startswith("ajustes:") else "web" if p.get("abre") else "", "enlaces": [{"texto": idioma.t(str(k["texto"])), "url": k["url"]} for k in p.get("enlaces") or [] if _https(k.get("url"))],
            "copiar": [str(k) for k in p.get("copiar") or []]}


def privado() -> bool:
    """¿En este paso se ve un secreto en la pantalla?"""
    x = _paso(_leer())
    return bool(x and x[2].get("privado"))


def contexto() -> str:
    """Para la IA, si la persona pregunta algo a media guía."""
    e = _leer()
    x = _paso(e)
    if not x:
        return ""
    g, c, p = x
    return (f"GUÍA EN CURSO: «{g['nombre']}», paso {e['paso'] + 1} de {len(c['pasos'])}: {p['texto']}\nLa persona lo está haciendo en su navegador. Si pregunta, "
            "ayúdale solo con ese paso, en pocas frases, y no le pidas ni repitas claves. No digas que un paso quedó hecho: cuando termine, dirá «listo».")


# ── Hablando ─────────────────────────────────────────────────────────────────────────────

def _pide(dicen: list[str], p: str) -> bool:
    palabras = p.split()
    return any(all(any(w.startswith(x) for w in palabras) for x in str(d).split()) for d in dicen if str(d).split())


def _https(u: Any) -> bool:
    return isinstance(u, str) and re.match(r"^https://[^\s\"'<>\\]+$", u) is not None


def _abrir_pagina(url: str, avanza: bool = False) -> None:
    """La primera, en una ventana; las demás, en pestañas de esa misma, no una ventana por paso. Zen abre cada enlace de fuera
    en una ventanita aparte: al avanzar se cierra la del paso ya hecho. Solo esas, las que abrió la guía; ninguna otra."""
    from . import abrir, entornos
    try:
        app = abrir._app_navegador()
        suya, ventanas = _leer(OLVIDA).get("ventana"), abrir._clientes()
        antes = {c["address"] for c in ventanas}
        if any(c["address"] == suya and abrir._es_de(c, app) for c in ventanas):
            entornos._hypr(f'hl.dispatch(hl.dsp.focus({{ window = "address:{suya}" }}))')
            abrir._lanzar(abrir._orden_app(app, url).replace(" --new-window ", " --new-tab ", 1), app["clase"], None)
            chica = abrir._esperar_nueva(antes, app, abrir.ESPERA_VENTANA)
            if chica:
                for v in _leer(OLVIDA).get("chicas") or [] if avanza else []:
                    if v in antes:
                        entornos._hypr(f'hl.dispatch(hl.dsp.window.close({{ window = "address:{v}" }}))')
                _apuntar(chicas=[chica] if avanza else [*(_leer(OLVIDA).get("chicas") or []), chica])
            return
        abrir._lanzar(abrir._orden_app(app, url), app["clase"], None)
        nueva = abrir._esperar_nueva(antes, app, 3 * abrir.ESPERA_VENTANA)
        if nueva:
            _apuntar(ventana=nueva, chicas=[])
    except (OSError, ValueError):       # sin navegador o sin Hyprland: queda el botón «Abrir la página»
        pass


def _apuntar(**que: Any) -> None:
    """Las ventanas de la guía, sin contar como que se tocó."""
    e = _leer(OLVIDA)
    if e:
        escribir_atomico(_ruta(), json.dumps(e | que, ensure_ascii=False), modo=0o600)


def _abrir(p: dict[str, Any], avanza: bool = False) -> None:
    abre = str(p.get("abre") or "")
    if _https(abre):
        threading.Thread(target=_abrir_pagina, args=(abre, avanza)).start()      # el navegador tarda: el paso se lee ya
    elif abre.startswith("ajustes:"):
        pagina, _, fila = abre.removeprefix("ajustes:").partition(":")
        interfaz("shell", "ajustes", pagina, fila)


def _decir(e: dict[str, Any], simular: bool, abrir: bool = True, antes: str = "", avanza: bool = False) -> dict[str, Any]:
    g, c, p = _paso(e) or (None, None, None)
    if p is None:
        return {"decir": ""}
    if abrir and not simular:
        _abrir(p, avanza)
    partes = [antes, idioma.t("Paso {n} de {total}.", n=e["paso"] + 1, total=len(c["pasos"])), idioma.t(p["texto"]), idioma.t(p["di"]) if p.get("di") else ""]
    if e["paso"] == 0:
        partes.append(idioma.t("Te abrí la página. Cuando termines, dime «listo».") if p.get("abre") else idioma.t("Cuando termines, dime «listo»."))
    return {"decir": " ".join(x for x in partes if x), "abrio": bool(abrir and p.get("abre"))}


def _empezar(g: dict[str, Any], c: dict[str, Any], simular: bool) -> dict[str, Any]:
    # lo que ya está hecho no se repite: se empieza después del último paso cumplido
    hechos = [i for i, p in enumerate(c["pasos"]) if p.get("espera") and _cumple(p["espera"])]
    n = min(hechos[-1] + 1, len(c["pasos"]) - 1) if hechos else 0
    e = {"id": g["id"], "camino": c["id"], "paso": n}
    return _decir(e if simular else _guardar(e), simular, antes=idioma.t("Lo anterior ya está hecho.") if n else "")


def atender(frase: str, p: str, coincide: Any, simular: bool = False) -> dict[str, Any] | None:
    """La respuesta si la frase es de una guía: pedirla, elegir, avanzar, regresar, repetir o salir. None: no es suya.
    «p» es la frase ya en minúsculas y sin acentos; «coincide(lista, frase)» mira las listas de frases.json."""
    e = _leer()
    if e and coincide("guia_sale", frase):
        if not simular:
            salir()
        return {"decir": idioma.t("Dejé la guía. Para retomarla, pídemela otra vez.")}
    if not e and coincide("guia_retoma", frase):
        e = _leer(OLVIDA)
        if not e:
            return {"decir": idioma.t("No hay ninguna guía a medias.")}
        if _paso(e):
            return _decir(e if simular else _guardar(e), simular)
    x = _paso(e) if e else None
    if x:
        g, c, paso = x
        if coincide("guia_abre", frase) and paso.get("abre"):
            if not simular:
                _abrir(paso)
                _guardar(e)
            return {"decir": idioma.t("Te la abrí otra vez."), "hecho": True, "abrio": True}
        if coincide("guia_retoma", frase) or coincide("guia_repite", frase):
            return _decir(e if simular else _guardar(e), simular, abrir=False)
        if coincide("guia_atras", frase):
            e["paso"] = max(0, e["paso"] - 1)
            return _decir(e if simular else _guardar(e), simular)
        if coincide("guia_sigue", frase):
            if paso.get("espera") and not _cumple(paso["espera"]):
                if not simular:
                    _guardar(e)
                return {"decir": idioma.t(paso["falta"]) if paso.get("falta") else idioma.t("Ese paso aún no está hecho.")}
            if e["paso"] + 1 >= len(c["pasos"]):
                if not simular:
                    salir()
                return {"decir": idioma.t(c["fin"]) if c.get("fin") else idioma.t("Listo, terminaste la guía."), "termino": True}
            e["paso"] += 1
            return _decir(e if simular else _guardar(e), simular, avanza=not paso.get("privado"))      # la del secreto se queda
    elif e:                                         # preguntó cuál camino
        g = todas()[e["id"]]
        nombres = {_plano(idioma.t(c["nombre"])): c for c in g["caminos"]}
        numero = re.fullmatch(r"(?:el |la |opcion |option |number )?(\d)", p)
        elegido = nombres.get(p) or (g["caminos"][int(numero[1]) - 1] if numero and 0 < int(numero[1]) <= len(g["caminos"]) else None)
        if not elegido and len(p.split()) <= 8:
            de = [c for c in g["caminos"] if _pide(c.get("dicen") or [], p)]
            elegido = de[0] if len(de) == 1 else None
        if elegido:
            return _empezar(g, elegido, simular)
    palabras = p.split()
    if len(palabras) > 14 or {"no", "not", "don"} & set(palabras):
        return None
    for g in todas().values():
        if not _pide(g["dicen"], p):
            continue
        ya = g.get("ya") or {}
        if ya.get("si") and _cumple(ya["si"]):
            return {"decir": idioma.t(ya.get("texto") or "Listo.")}
        if len(g["caminos"]) == 1:
            return _empezar(g, g["caminos"][0], simular)
        if not simular:
            _guardar({"id": g["id"], "camino": "", "paso": 0})
        return {"decir": idioma.t(g.get("pregunta") or "¿Cuál quieres?"), "pregunta": True}
    return None


def _plano(s: str) -> str:
    from .abrir import plano
    return plano(s)
