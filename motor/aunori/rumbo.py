# SPDX-License-Identifier: GPL-3.0-or-later
"""Hacia dónde va cada proyecto y qué se debe, según «Aunori web» (12 §11.8). Parte de cada vuelta del enlace: sin servidor no existe.

Baja: el objetivo de cada proyecto, su meta de ahora, qué sigue, y si a una tarea le falta algo. Queda en ~/.local/state/aunori/rumbo.json,
que lee el Inicio (Rumbo.qml): si el servidor se apaga, se ve lo último.
Sube: los apuntes cortos que las IA dejan en `.aunori/conversaciones.jsonl` de cada carpeta copiada (carpetas.py), para la bitácora.
De aquí no sale nada más, y ni la comida ni el sueño ni la bitácora bajan a este equipo.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import enlace
from .base import escribir_json, state_dir

FECHA = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)
CLASES = ("tarea", "cosa", "meta", "examen")
TOPE = 4 * 1024 * 1024                                            # lo que se lee de una vez de unos apuntes


def ruta() -> Path:
    return state_dir() / "rumbo.json"


def olvidar() -> None:
    ruta().unlink(missing_ok=True)


def _t(x: Any, n: int = 200) -> str:
    return " ".join(x.split())[:n] if isinstance(x, str) else ""


def _f(x: Any) -> str:
    return x if isinstance(x, str) and FECHA.fullmatch(x) else ""


def _n(x: Any) -> int:
    return min(99, x) if type(x) is int and x > 0 else 0


def entender(d: dict[str, Any], m: enlace.Mapa) -> dict[str, Any]:
    """Lo de allá, dicho con los elementos de aquí. Lo que no se entiende se deja fuera."""
    cosas, proyectos = [], {}
    for x in d.get("cosas") if isinstance(d.get("cosas"), list) else []:
        if isinstance(x, dict) and x.get("clase") in CLASES and isinstance(x.get("id"), str) and enlace.ID.fullmatch(x["id"]) and _t(x.get("texto")):
            cosas.append({"id": x["id"], "clase": x["clase"], "texto": _t(x["texto"]), "fecha": _f(x.get("fecha")), "elemento": m.elemento.get(str(x.get("de") or ""), ""),
                          "falta": _t(x.get("falta"), 120), "lista": x.get("lista") is True})
    for k, x in (d["proyectos"].items() if isinstance(d.get("proyectos"), dict) else ()):
        if k in m.elemento and isinstance(x, dict):
            va = x["meta"] if isinstance(x.get("meta"), dict) and enlace.ID.fullmatch(str(x["meta"].get("id"))) else None
            proyectos[m.elemento[k]] = {"ficha": k, "objetivo": _t(x.get("objetivo")), "hechas": _n(x.get("hechas")), "total": _n(x.get("total")), "sigue": _t(x.get("sigue"), 170),
                                        "meta": {"id": va["id"], "texto": _t(va.get("texto")), "fecha": _f(va.get("fecha"))} if va else None}
    return {"version": 1, "cosas": cosas[:200], "proyectos": proyectos}


def traer(web: enlace.Remoto, st: dict[str, Any]) -> None:
    try:
        d = web.pedir("GET", "/api/escritorio")
    except enlace.Rechazo as ex:
        if ex.estado == 404:                                      # una web de antes: no lo sabe decir
            olvidar()
        return
    nuevo = entender(d, enlace.Mapa(st["base"]))
    if nuevo != enlace._leer(ruta()) and enlace.direccion():
        escribir_json(ruta(), nuevo)


# ── Los apuntes de las IA ────────────────────────────────────────────────────────────────

def _nuevos(p: Path, desde: int) -> tuple[list[dict[str, Any]], int]:
    """(los apuntes a partir de ahí, hasta dónde se leyó). Un renglón a medias se deja para la próxima."""
    if p.is_symlink() or not p.is_file():
        return [], desde
    if p.stat().st_size < desde:                                  # se rehízo: se manda todo otra vez y allá no se repite
        desde = 0
    with p.open("rb") as a:
        a.seek(desde)
        b = a.read(TOPE)
    corte = b.rfind(b"\n") + 1
    if not corte:
        return [], desde + (len(b) if len(b) == TOPE else 0)
    xs = []
    for r in b[:corte].splitlines():
        try:
            x = json.loads(r)
        except ValueError:
            continue
        if isinstance(x, dict) and isinstance(x.get("resumen"), str) and x["resumen"].strip() and isinstance(x.get("fecha"), str):
            xs.append({"cuando": x["fecha"][:40], "ia": _t(x.get("ia"), 24), "texto": x["resumen"].strip()[:1500]})
    return xs, desde + corte


def mandar_apuntes(web: enlace.Remoto, st: dict[str, Any]) -> int:
    from . import carpetas
    if not carpetas.activas():                                    # son de esas carpetas: si no se copian, tampoco esto
        return 0
    van, n = st.setdefault("apuntes", {}), 0
    for ficha, _, raiz, _ in carpetas._cuales():
        try:
            xs, hasta = _nuevos(raiz / ".aunori" / "conversaciones.jsonl", int(van.get(ficha, 0)))
            for i in range(0, len(xs), 200):
                n += _n(web.pedir("POST", "/api/bitacora/notas", {"notas": [{"ficha": ficha, **x} for x in xs[i:i + 200]]}).get("nuevas"))
        except enlace.Rechazo as ex:
            if ex.estado == 404:
                return n
            continue
        except enlace.SinRed:
            raise
        except OSError:
            continue
        van[ficha] = hasta
    return n
