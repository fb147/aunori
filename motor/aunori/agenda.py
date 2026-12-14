# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «agenda» (07 §1.1, 05 §9): eventos locales en ~/.config/aunori/agenda.json.

Fuente única de la agenda; Google Calendar se concilia con ella en F13 (15). Cada cambio guarda
la lista anterior: Deshacer la devuelve (07 §2).

  aunori agenda agregar "<título>" <AAAA-MM-DD|hoy|mañana> [HH:MM] [HH:MM] [elemento]
  aunori agenda borrar <id>
  aunori agenda dia [AAAA-MM-DD]        (lectura: lo de ese día, con las clases de los horarios)
"""

from __future__ import annotations

import datetime as dt
import json
import re
import secrets
from typing import Any

from . import datos, idioma
from .acciones import accion
from .base import Resultado


def _leer() -> dict[str, Any]:
    return datos.cargar("agenda")[0]


def _fecha(t: str) -> str:
    hoy = dt.date.today()
    t = t.lower()
    if t in ("hoy", "today", "hoje", "oggi", "сегодня"):
        return hoy.isoformat()
    if t in ("mañana", "manana", "tomorrow", "amanhã", "amanha", "domani", "завтра"):
        return (hoy + dt.timedelta(days=1)).isoformat()
    try:
        return dt.date.fromisoformat(t).isoformat()
    except ValueError:
        raise ValueError(idioma.t("No entendí la fecha «{fecha}». Escribe AAAA-MM-DD, «hoy» o «mañana».", fecha=t)) from None


def _hora(t: str) -> str:
    if not t:
        return ""
    m = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", t.strip())
    if not m:
        raise ValueError(idioma.t("No entendí la hora «{hora}». Escribe HH:MM, por ejemplo 08:30.", hora=t))
    return f"{int(m.group(1)):02d}:{m.group(2)}"


def _agregar(args: list[str]) -> dict[str, Any]:
    if len(args) < 2 or not args[0].strip():
        raise ValueError(idioma.t('Uso: aunori agenda agregar "título" <fecha|hoy|mañana> [HH:MM] [HH:MM] [elemento].'))
    a = json.loads(json.dumps(_leer()))
    ev = {"id": secrets.token_hex(4), "titulo": args[0].strip()[:120], "fecha": _fecha(args[1]),
          "hora": _hora(args[2]) if len(args) > 2 else "", "fin": _hora(args[3]) if len(args) > 3 else ""}
    if len(args) > 4 and args[4]:
        ev["elemento"] = args[4]
    if ev["fin"] and ev["hora"] and ev["fin"] <= ev["hora"]:
        raise ValueError(idioma.t("La hora de fin va después de la de inicio."))
    a["eventos"].append(ev)
    a["_que"] = (idioma.t("«{titulo}» el {fecha} a las {hora}", titulo=ev["titulo"], fecha=ev["fecha"], hora=ev["hora"])
                 if ev["hora"] else idioma.t("«{titulo}» el {fecha}", titulo=ev["titulo"], fecha=ev["fecha"]))
    return a


def _borrar(args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t("Di qué evento borrar (su id)."))
    a = json.loads(json.dumps(_leer()))
    ev = next((e for e in a["eventos"] if e["id"] == args[0]), None)
    if not ev:
        raise ValueError(idioma.t("No hay un evento «{id}».", id=args[0]))
    a["eventos"].remove(ev)
    a["_que"] = idioma.t("«{titulo}» borrado", titulo=ev["titulo"])
    return a


def _poner(v: dict[str, Any]) -> None:
    datos.guardar("agenda", {k: x for k, x in v.items() if not k.startswith("_")})


def _igual(v: dict[str, Any]) -> bool:
    return _leer() == {k: x for k, x in v.items() if not k.startswith("_")}


def _que(v: Any) -> str:
    return (v.get("_que") or idioma.t("como estaba")) if isinstance(v, dict) else str(v)


accion(id="age.agregar", area="agenda", orden="agregar", resumen="Evento nuevo",
       uso='"título" <fecha> [HH:MM] [HH:MM] [elemento]', validar=_agregar, leer=_leer, aplicar=_poner,
       verificar=_igual, describir=_que)
accion(id="age.borrar", area="agenda", orden="borrar", resumen="Evento", uso="<id>",
       validar=_borrar, leer=_leer, aplicar=_poner, verificar=_igual, describir=_que)


def dia(args: list[str]) -> Resultado:
    f = _fecha(args[0]) if args else dt.date.today().isoformat()
    evs = sorted((e for e in _leer()["eventos"] if e["fecha"] == f), key=lambda e: e.get("hora") or "")
    from . import entornos
    d = dt.date.fromisoformat(f).isoweekday()
    clases = [{"titulo": x["nombre"], "hora": h["inicio"], "fin": h["fin"], "elemento": x["id"]}
              for x in entornos.foto()["elementos"]["elementos"] for h in x.get("horario", []) if h["dia"] == d]
    todo = sorted(evs + clases, key=lambda e: e.get("hora") or "")
    texto = "\n".join(f"{e.get('hora') or '—':>5}  {e['titulo']}" for e in todo) or idioma.t("Nada ese día.")
    return Resultado(True, texto, {"fecha": f, "eventos": evs, "clases": clases})


LECTURAS = {"dia": dia}
