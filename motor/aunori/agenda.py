# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «agenda» (07 §1.1, 05 §9): eventos locales en ~/.config/aunori/agenda.json.

Fuente única de la agenda; Google Calendar se concilia con ella en F13 (15). Cada cambio guarda
la lista anterior: Deshacer la devuelve (07 §2).

  aunori agenda agregar "<título>" <AAAA-MM-DD|hoy|mañana> [HH:MM] [HH:MM] [elemento]
  aunori agenda editar <evento> <titulo|fecha|hora|fin|elemento> <valor>   («-» lo deja vacío)
  aunori agenda borrar <evento>
  aunori agenda dia [AAAA-MM-DD]        (lectura: lo de ese día, con las clases de los horarios)
  aunori agenda proximo                 (lectura: lo que sigue hoy; lo muestra la pantalla de bloqueo)

Un evento se nombra por su id o por su título (13 §5.8).
"""

from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata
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


def cual(lista: list[dict[str, Any]], clave: str, dicho: str, no_hay: str) -> dict[str, Any]:
    """El de la lista que tiene ese id o ese texto. Si varios se parecen no adivina: los enlista."""
    x = next((x for x in lista if x.get("id") == dicho), None)
    if x:
        return x
    q = _plano(dicho)
    iguales = [x for x in lista if _plano(x[clave]) == q]
    dentro = iguales or [x for x in lista if q and all(p in _plano(x[clave]) for p in q.split())]
    if len(dentro) == 1:
        return dentro[0]
    if not dentro:
        raise ValueError(no_hay)
    raise ValueError(idioma.t("Hay varias que dicen «{que}»: {lista}. Di cuál.", que=dicho, lista="; ".join(
        " ".join(p for p in (x.get("id", ""), f"«{x[clave]}»", x.get("fecha", ""), x.get("hora", "")) if p) for x in dentro[:6])))


def _plano(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return " ".join(re.sub(r"[^\w\s]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).split())


def _agregar(args: list[str]) -> dict[str, Any]:
    import secrets
    if len(args) < 2 or not args[0].strip():
        raise ValueError(idioma.t('Uso: aunori agenda agregar "título" <fecha|hoy|mañana> [HH:MM] [HH:MM] [elemento].'))
    a = json.loads(json.dumps(_leer()))
    ev = {"id": secrets.token_hex(4), "titulo": args[0].strip()[:120], "fecha": _fecha(args[1]),
          "hora": _hora(args[2]) if len(args) > 2 else "", "fin": _hora(args[3]) if len(args) > 3 else ""}
    if len(args) > 4 and args[4]:
        from . import entornos                      # aquí: entornos también usa los eventos
        ev["elemento"] = entornos.elemento(entornos.foto(), " ".join(args[4:]))["id"]
    if ev["fin"] and ev["hora"] and ev["fin"] <= ev["hora"]:
        raise ValueError(idioma.t("La hora de fin va después de la de inicio."))
    a["eventos"].append(ev)
    a["_que"] = (idioma.t("«{titulo}» el {fecha} a las {hora}", titulo=ev["titulo"], fecha=ev["fecha"], hora=ev["hora"])
                 if ev["hora"] else idioma.t("«{titulo}» el {fecha}", titulo=ev["titulo"], fecha=ev["fecha"]))
    return a


CAMPOS = ("titulo", "fecha", "hora", "fin", "elemento")


def _minutos(h: str) -> int:
    return int(h[:2]) * 60 + int(h[3:])


def _editar(args: list[str]) -> dict[str, Any]:
    campo = _plano(args[1]) if len(args) > 1 else ""
    if len(args) < 3 or campo not in CAMPOS:
        raise ValueError(idioma.t("Uso: aunori agenda editar <evento> <{campos}> <valor>.", campos="|".join(CAMPOS)))
    a = json.loads(json.dumps(_leer()))
    ev = cual(a["eventos"], "titulo", args[0], idioma.t("No hay un evento «{id}».", id=args[0]))
    valor = " ".join(args[2:]).strip()
    valor = "" if valor == "-" else valor
    if campo == "titulo":
        if not valor:
            raise ValueError(idioma.t("Un evento necesita un título."))
        ev["titulo"] = valor[:120]
    elif campo == "fecha":
        ev["fecha"] = _fecha(valor)
    elif campo == "hora":
        nueva, vieja, fin = _hora(valor), ev.get("hora") or "", ev.get("fin") or ""
        if not nueva:
            ev["fin"] = ""
        elif vieja and fin:                         # dura lo mismo que duraba
            m = min(_minutos(fin) - _minutos(vieja) + _minutos(nueva), 23 * 60 + 59)
            ev["fin"] = f"{m // 60:02d}:{m % 60:02d}"
        ev["hora"] = nueva
    elif campo == "fin":
        ev["fin"] = _hora(valor)
    elif valor:
        from . import entornos                      # aquí: entornos también usa los eventos
        ev["elemento"] = entornos.elemento(entornos.foto(), valor)["id"]
    else:
        ev.pop("elemento", None)
    if ev.get("fin") and (not ev.get("hora") or ev["fin"] <= ev["hora"]):
        raise ValueError(idioma.t("La hora de fin va después de la de inicio."))
    a["_que"] = (idioma.t("«{titulo}» el {fecha} a las {hora}", titulo=ev["titulo"], fecha=ev["fecha"], hora=ev["hora"])
                 if ev.get("hora") else idioma.t("«{titulo}» el {fecha}", titulo=ev["titulo"], fecha=ev["fecha"]))
    return a


def _borrar(args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t("Di qué evento borrar."))
    a = json.loads(json.dumps(_leer()))
    ev = cual(a["eventos"], "titulo", args[0], idioma.t("No hay un evento «{id}».", id=args[0]))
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
accion(id="age.editar", area="agenda", orden="editar", resumen="Evento cambiado", uso="<evento> <titulo|fecha|hora|fin|elemento> <valor>",
       validar=_editar, leer=_leer, aplicar=_poner, verificar=_igual, describir=_que)
accion(id="age.borrar", area="agenda", orden="borrar", resumen="Evento", uso="<evento>",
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


def proximo(args: list[str]) -> Resultado:
    """Lo primero de hoy que aún no empieza, evento o clase."""
    d, ahora = dia([]).datos, dt.datetime.now().strftime("%H:%M")
    sig = next((e for e in sorted(d["eventos"] + d["clases"], key=lambda e: e.get("hora") or "") if (e.get("hora") or "") >= ahora), None)
    return Resultado(True, f"{sig['hora']} · {sig['titulo']}" if sig else idioma.t("Nada más por hoy"),
                     {"hora": sig["hora"], "titulo": sig["titulo"]} if sig else {})


LECTURAS = {"dia": dia, "proximo": proximo}
