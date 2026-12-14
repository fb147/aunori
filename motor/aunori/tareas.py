# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «tareas» (06 §8, 05 §7): pendientes y entregas en ~/.config/aunori/tareas.json.

Fuente única de los pendientes; Google Tasks se concilia con ella en F13 (15). Cada cambio guarda
la lista anterior: Deshacer la devuelve (07 §2).

  aunori tareas agregar "<texto>" [AAAA-MM-DD|hoy|mañana|-] [elemento]
  aunori tareas hecha <id> [sí|no]
  aunori tareas borrar <id>
"""

from __future__ import annotations

import json
import secrets
from typing import Any

from . import datos, idioma
from .acciones import accion
from .agenda import _fecha


def _leer() -> dict[str, Any]:
    return datos.cargar("tareas")[0]


def _copia() -> dict[str, Any]:
    return json.loads(json.dumps(_leer()))


def _buscar(t: dict[str, Any], i: str) -> dict[str, Any]:
    x = next((x for x in t["tareas"] if x["id"] == i), None)
    if not x:
        raise ValueError(idioma.t("No hay una tarea «{id}».", id=i))
    return x


def _agregar(args: list[str]) -> dict[str, Any]:
    if not args or not args[0].strip():
        raise ValueError(idioma.t('Uso: aunori tareas agregar "texto" [fecha|hoy|mañana|-] [elemento].'))
    t = _copia()
    x = {"id": secrets.token_hex(4), "texto": args[0].strip()[:200], "hecha": False,
         "fecha": _fecha(args[1]) if len(args) > 1 and args[1] not in ("", "-") else ""}
    if len(args) > 2 and args[2]:
        x["elemento"] = args[2]
    t["tareas"].append(x)
    t["_que"] = (idioma.t("«{texto}» para el {fecha}", texto=x["texto"], fecha=x["fecha"])
                 if x["fecha"] else f"«{x['texto']}»")
    return t


def _hecha(args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t("Di qué tarea marcar (su id)."))
    t = _copia()
    x = _buscar(t, args[0])
    x["hecha"] = (args[1].lower() if len(args) > 1 else "sí") in ("sí", "si", "true", "1", "yes", "y", "sim", "sì", "да", "д")
    t["_que"] = (idioma.t("«{texto}» hecha", texto=x["texto"]) if x["hecha"]
                 else idioma.t("«{texto}» pendiente", texto=x["texto"]))
    return t


def _borrar(args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t("Di qué tarea borrar (su id)."))
    t = _copia()
    x = _buscar(t, args[0])
    t["tareas"].remove(x)
    t["_que"] = idioma.t("«{texto}» borrada", texto=x["texto"])
    return t


def _poner(v: dict[str, Any]) -> None:
    datos.guardar("tareas", {k: x for k, x in v.items() if not k.startswith("_")})


def _igual(v: dict[str, Any]) -> bool:
    return _leer() == {k: x for k, x in v.items() if not k.startswith("_")}


def _que(v: Any) -> str:
    return (v.get("_que") or idioma.t("como estaba")) if isinstance(v, dict) else str(v)


for _o, _f, _r, _u in (("agregar", _agregar, "Tarea nueva", '"texto" [fecha] [elemento]'),
                       ("hecha", _hecha, "Tarea", "<id> [sí|no]"), ("borrar", _borrar, "Tarea", "<id>")):
    accion(id=f"tar.{_o}", area="tareas", orden=_o, resumen=_r, uso=_u, validar=_f,
           leer=_leer, aplicar=_poner, verificar=_igual, describir=_que)
