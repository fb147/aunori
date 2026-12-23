# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «tareas» (06 §8, 05 §7): pendientes y entregas en ~/.config/aunori/tareas.json.

Fuente única de los pendientes; Google Tasks se concilia con ella en F13 (15). Cada cambio guarda
la lista anterior: Deshacer la devuelve (07 §2).

  aunori tareas agregar "<texto>" [AAAA-MM-DD|hoy|mañana|-] [elemento]
  aunori tareas editar <tarea> <texto|fecha|elemento> <valor>   («-» lo deja vacío)
  aunori tareas hecha <tarea> [sí|no]
  aunori tareas borrar <tarea>

Una tarea se nombra por su id o por su texto (13 §5.8).
"""

from __future__ import annotations

import json
from typing import Any

from . import compartido, datos, idioma
from .acciones import accion
from .agenda import _fecha, _plano, cual


def _leer() -> dict[str, Any]:
    return datos.cargar("tareas")[0]


def _copia() -> dict[str, Any]:
    return json.loads(json.dumps(_leer()))


def _buscar(t: dict[str, Any], i: str) -> dict[str, Any]:
    no_hay = idioma.t("No hay una tarea «{id}».", id=i)
    pendientes = [x for x in t["tareas"] if not x.get("hecha")]     # por su texto, primero lo que falta por hacer
    try:
        return cual(pendientes, "texto", i, no_hay)
    except ValueError as ex:
        if str(ex) != no_hay:
            raise
    return cual(t["tareas"], "texto", i, no_hay)


def _agregar(args: list[str]) -> dict[str, Any]:
    import secrets
    if not args or not args[0].strip():
        raise ValueError(idioma.t('Uso: aunori tareas agregar "texto" [fecha|hoy|mañana|-] [elemento].'))
    t = _copia()
    x = {"id": secrets.token_hex(4), "texto": args[0].strip()[:200], "hecha": False,
         "fecha": _fecha(args[1]) if len(args) > 1 and args[1] not in ("", "-") else ""}
    if len(args) > 2 and args[2]:
        from . import entornos                      # por su id, su nombre o su sigla: guardado tal cual no salía en ningún lado
        x["elemento"] = entornos.elemento(entornos.foto(), " ".join(args[2:]))["id"]
    t["tareas"].append(x)
    t["_que"] = (idioma.t("«{texto}» para el {fecha}", texto=x["texto"], fecha=x["fecha"])
                 if x["fecha"] else f"«{x['texto']}»")
    return t


CAMPOS = ("texto", "fecha", "elemento")


def _editar(args: list[str]) -> dict[str, Any]:
    pares = [x.partition("=")[::2] for x in args[1:]]           # campo=valor…, o un campo y su valor
    if not pares or any(c not in CAMPOS for c, _ in pares):
        pares = [(_plano(args[1]), " ".join(args[2:]))] if len(args) > 2 else []
    if not pares or any(c not in CAMPOS for c, _ in pares):
        raise ValueError(idioma.t("Uso: aunori tareas editar <tarea> <{campos}> <valor>.", campos="|".join(CAMPOS)))
    t = _copia()
    x = _buscar(t, args[0])
    for campo, valor in pares:
        _cambiar(x, campo, "" if valor.strip() == "-" else valor.strip())
    t["_que"] = (idioma.t("«{texto}» para el {fecha}", texto=x["texto"], fecha=x["fecha"]) if x.get("fecha") else f"«{x['texto']}»")
    return t


def _cambiar(x: dict[str, Any], campo: str, valor: str) -> None:
    if campo == "texto":
        if not valor:
            raise ValueError(idioma.t("Una tarea necesita un texto."))
        x["texto"] = valor[:200]
    elif campo == "fecha":
        x["fecha"] = _fecha(valor) if valor else ""
    elif valor:
        from . import entornos
        x["elemento"] = entornos.elemento(entornos.foto(), valor)["id"]
    else:
        x.pop("elemento", None)


def _hecha(args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t("Di qué tarea marcar."))
    t = _copia()
    x = _buscar(t, args[0])
    x["hecha"] = (args[1].lower() if len(args) > 1 else "sí") in ("sí", "si", "true", "1", "yes", "y", "sim", "sì", "да", "д")
    t["_que"] = (idioma.t("«{texto}» hecha", texto=x["texto"]) if x["hecha"]
                 else idioma.t("«{texto}» pendiente", texto=x["texto"]))
    return t


def _borrar(args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t("Di qué tarea borrar."))
    t = _copia()
    x = _buscar(t, args[0])
    t["tareas"].remove(x)
    t["_que"] = idioma.t("«{texto}» borrada", texto=x["texto"])
    return t


def _poner(v: dict[str, Any]) -> None:
    antes = _leer()["tareas"]
    datos.guardar("tareas", {k: x for k, x in v.items() if not k.startswith("_")})
    compartido.anotar("tareas", antes, v["tareas"])


def _igual(v: dict[str, Any]) -> bool:
    return _leer() == {k: x for k, x in v.items() if not k.startswith("_")}


def _que(v: Any) -> str:
    return (v.get("_que") or idioma.t("como estaba")) if isinstance(v, dict) else str(v)


for _o, _f, _r, _u in (("agregar", _agregar, "Tarea nueva", '"texto" [fecha] [elemento]'),
                       ("editar", _editar, "Tarea cambiada", "<tarea> <texto|fecha|elemento> <valor>"),
                       ("hecha", _hecha, "Tarea", "<tarea> [sí|no]"), ("borrar", _borrar, "Tarea", "<tarea>")):
    accion(id=f"tar.{_o}", area="tareas", orden=_o, resumen=_r, uso=_u, validar=_f,
           leer=_leer, aplicar=_poner, verificar=_igual, describir=_que, entero=True)
