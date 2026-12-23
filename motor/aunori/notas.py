# SPDX-License-Identifier: GPL-3.0-or-later
"""Áreas «notas» y «misiones» (13 §5.8, 09 §2.4): lo que se escribe a mano en el Inicio, también por orden.

  aunori notas agregar <entorno> "<texto>"      una línea al final de su libreta
  aunori notas cambiar <entorno> "<texto>"      la libreta entera (vacío: la borra)
  aunori misiones agregar|borrar "<juego>" "<misión>"
  aunori misiones hecha "<juego>" "<misión>" [sí|no]
  aunori misiones nota "<juego>" "<texto>"      los apuntes de ese juego

Son los mismos archivos que usan sus widgets: ~/.config/aunori/notas/<entorno>.md y juegos/misiones.json.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import compartido, datos, entornos, idioma, juegos
from .acciones import accion
from .agenda import cual
from .base import escribir_atomico

MAX_NOTA = 20000
SI = ("sí", "si", "true", "1", "yes", "y", "sim", "sì", "да", "д")


def _carpeta() -> Path:
    return datos.ruta("agenda").parent


# ── La libreta de un entorno ─────────────────────────────────────────────────────────────

def ruta_nota(entorno: str) -> Path:
    return _carpeta() / "notas" / f"{entorno}.md"


def leer_nota(entorno: str) -> str:
    try:
        return ruta_nota(entorno).read_text(encoding="utf-8")
    except OSError:
        return ""


def _val_nota(args: list[str], agregar: bool) -> dict[str, Any]:
    texto = " ".join(args[1:]).replace("\\n", "\n").strip()     # en una orden, los renglones se escriben «\n»
    if not args or agregar and not texto:
        raise ValueError(idioma.t('Uso: aunori notas <agregar|cambiar> <entorno> "<texto>".'))
    e = entornos.entorno(entornos.foto(), args[0])
    if agregar:
        antes = leer_nota(e["id"]).rstrip("\n")
        texto = f"{antes}\n{texto}" if antes else texto
    if len(texto) > MAX_NOTA:
        raise ValueError(idioma.t("La libreta de {entorno} ya no cabe: borra algo antes.", entorno=e["nombre"]))
    return {"entorno": e["id"], "nombre": e["nombre"], "texto": texto}


def _leer_nota(v: dict[str, Any]) -> dict[str, Any]:
    return {**v, "texto": leer_nota(v["entorno"])}


def _poner_nota(v: dict[str, Any]) -> None:
    p = ruta_nota(v["entorno"])
    if v["texto"]:
        p.parent.mkdir(parents=True, exist_ok=True)
        escribir_atomico(p, v["texto"])
    else:
        p.unlink(missing_ok=True)


for _o, _r in (("agregar", "Nota agregada en el Inicio"), ("cambiar", "Notas del Inicio cambiadas")):
    accion(id=f"nota.{_o}", area="notas", orden=_o, resumen=_r, uso='<entorno> "<texto>"',
           validar=lambda a, agregar=_o == "agregar": _val_nota(a, agregar), leer=lambda: None, leer_de=_leer_nota,
           aplicar=_poner_nota, verificar=lambda v: leer_nota(v["entorno"]) == v["texto"],
           describir=lambda v: idioma.t("notas de {entorno}", entorno=v["nombre"]) if isinstance(v, dict) else "")


# ── Las misiones de cada juego ───────────────────────────────────────────────────────────

def _ruta_misiones() -> Path:
    return _carpeta() / "juegos" / "misiones.json"


def leer_misiones() -> dict[str, Any]:
    compartido.mi_turno()
    try:
        d = json.loads(_ruta_misiones().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _juego(dicho: str) -> dict[str, Any]:
    from . import abrir                 # aquí: solo hace falta para reconocer el nombre
    lista = juegos.listar()
    x = next((j for j in lista if j["id"] == dicho), None)
    if not x:
        x, parecidos = abrir._mejores(abrir.plano(dicho), [([abrir.plano(j["nombre"])], j) for j in lista])
        if not x:
            raise ValueError(idioma.t("No encuentro el juego «{juego}». Se parecen: {lista}.", juego=dicho,
                                      lista=", ".join(p["nombre"] for p in parecidos)) if parecidos
                             else idioma.t("No encuentro el juego «{juego}».", juego=dicho))
    return x


def _mision(orden: str, args: list[str]) -> dict[str, Any]:
    if len(args) < 2 or not args[1].strip() and orden != "nota":
        raise ValueError(idioma.t('Uso: aunori misiones <agregar|hecha|borrar|nota> "<juego>" "<texto>".'))
    j = _juego(args[0])
    todo = json.loads(json.dumps(leer_misiones()))
    suyo = {"misiones": [], "nota": "", **(todo.get(j["id"]) or {})}
    texto = args[1].strip()
    if orden == "agregar":
        suyo["misiones"].append({"texto": texto[:200], "hecha": False})
        que = idioma.t("«{texto}» en {juego}", texto=texto[:200], juego=j["nombre"])
    elif orden == "nota":
        suyo["nota"] = texto.replace("\\n", "\n")[:MAX_NOTA]
        que = idioma.t("apuntes de {juego}", juego=j["nombre"])
    else:
        m = cual(suyo["misiones"], "texto", texto, idioma.t("No hay una misión «{que}» en {juego}.", que=texto, juego=j["nombre"]))
        if orden == "borrar":
            suyo["misiones"].remove(m)
            que = idioma.t("«{texto}» borrada", texto=m["texto"])
        else:
            m["hecha"] = (args[2].lower() if len(args) > 2 else "sí") in SI
            que = idioma.t("«{texto}» hecha", texto=m["texto"]) if m["hecha"] else idioma.t("«{texto}» pendiente", texto=m["texto"])
    return {"todo": {**todo, j["id"]: suyo}, "_que": que}


def _poner_misiones(v: dict[str, Any]) -> None:
    _ruta_misiones().parent.mkdir(parents=True, exist_ok=True)
    escribir_atomico(_ruta_misiones(), json.dumps(v["todo"], ensure_ascii=False, indent=1))


for _o, _r, _u in (("agregar", "Misión nueva", '"<juego>" "<misión>"'), ("hecha", "Misión", '"<juego>" "<misión>" [sí|no]'),
                   ("borrar", "Misión", '"<juego>" "<misión>"'), ("nota", "Apuntes del juego", '"<juego>" "<texto>"')):
    accion(id=f"mis.{_o}", area="misiones", orden=_o, resumen=_r, uso=_u, validar=lambda a, o=_o: _mision(o, a),
           leer=lambda: {"todo": leer_misiones()}, aplicar=_poner_misiones, verificar=lambda v: leer_misiones() == v["todo"],
           describir=lambda v: (v.get("_que") or idioma.t("como estaba")) if isinstance(v, dict) else "")
