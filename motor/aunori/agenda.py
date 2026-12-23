# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «agenda» (07 §1.1, 05 §9): eventos locales en ~/.config/aunori/agenda.json.

Fuente única de la agenda; Google Calendar se concilia con ella en F13 (15). Cada cambio guarda
la lista anterior: Deshacer la devuelve (07 §2).

  aunori agenda agregar "<título>" <AAAA-MM-DD|hoy|mañana> [HH:MM] [HH:MM] [elemento]
  aunori agenda editar <evento> <titulo|fecha|hora|fin|elemento> <valor>   («-» lo deja vacío)
  aunori agenda editar <evento> titulo=… fecha=… hora=… fin=… elemento=…   (varios de una vez)
  aunori agenda borrar <evento>
  aunori agenda dia [AAAA-MM-DD]        (lectura: lo de ese día, con las clases de los horarios)
  aunori agenda proximo                 (lectura: lo que sigue hoy; lo muestra la pantalla de bloqueo)

Un evento se nombra por su id o por su título (13 §5.8). Las fechas y las horas, como se dicen: «viernes», «25 dic»,
«25/12», «8 pm», «18:30». Si el fin es antes que el inicio, termina al día siguiente (22:00 a 02:00).
"""

from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata
from typing import Any

from . import compartido, datos, idioma
from .acciones import accion
from .base import Resultado


def _leer() -> dict[str, Any]:
    return datos.cargar("agenda")[0]


DIAS = {n: i % 7 + 1 for i, n in enumerate(
    "lunes martes miercoles jueves viernes sabado domingo monday tuesday wednesday thursday friday saturday sunday".split())}


def dia_de(palabra: str) -> int:
    """«lunes», «mié», «Fri»… → 1 (lunes) a 7; 0 si no es un día."""
    p = _plano(palabra)
    return next((n for d, n in DIAS.items() if len(p) >= 3 and d.startswith(p)), 0)


def _fecha(t: str) -> str:
    hoy = dt.date.today()
    dicho, t = t, " ".join(t.lower().split())
    if t in ("hoy", "today", "hoje", "oggi", "сегодня"):
        return hoy.isoformat()
    if t in ("mañana", "manana", "tomorrow", "amanhã", "amanha", "domani", "завтра"):
        return (hoy + dt.timedelta(days=1)).isoformat()
    if _plano(t) in ("pasado manana", "day after tomorrow", "the day after tomorrow"):
        return (hoy + dt.timedelta(days=2)).isoformat()
    try:
        return dt.date.fromisoformat(t).isoformat()
    except ValueError:
        pass
    dia = dia_de(re.sub(r"^(?:el|este|pr[oó]ximo|el pr[oó]ximo|on|this|next)\s+", "", t))
    if dia:                                         # el que viene; si hoy es ese día, dentro de una semana
        return (hoy + dt.timedelta(days=(dia - hoy.isoweekday() - 1) % 7 + 1)).isoformat()
    from . import copiado
    en = idioma.activo() == "en"
    if m := re.fullmatch(r"(?:el\s+|d[ií]a\s+|the\s+)*(\d{1,2})(?:st|nd|rd|th)?", t):            # «25»: el próximo 25
        for n in range(62):
            d = hoy + dt.timedelta(days=n)
            if d.day == int(m[1]):
                return d.isoformat()
    elif m := re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})", t):
        a, b = int(m[1]), int(m[2])
        d = copiado._anio(None, *((a, b) if en and a <= 12 or b > 12 else (b, a)), hoy)
        if d:
            return d.isoformat()
    elif h := copiado._fecha(dicho.strip().capitalize(), hoy, en):      # «jan 11» también: aquí sí es una fecha
        return h[0].isoformat()
    raise ValueError(idioma.t("No entendí la fecha «{fecha}». Escribe por ejemplo «viernes», «25 dic» o «mañana».", fecha=dicho)) from None


def _hora(t: str) -> str:
    """«8», «8:30», «830», «8 pm», «8:30 p. m.», «18h» → «HH:MM» (lo mismo que shell/comun/horas.js)."""
    if not t.strip():
        return ""
    m = re.fullmatch(r"(\d{1,2})(?:[:.h]?([0-5]\d))?\s*(?:([ap])\.?\s?m?\.?|h|hrs?)?", t.strip().lower())
    h = int(m[1]) if m else 24
    if m and m[3]:
        h = h % 12 + (12 if m[3] == "p" else 0) if 1 <= h <= 12 else 24
    if not m or h > 23:
        raise ValueError(idioma.t("No entendí la hora «{hora}». Escribe por ejemplo 18:30 o 6:30 pm.", hora=t))
    return f"{h:02d}:{m[2] or '00'}"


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
    _revisar_horas(ev)
    a["eventos"].append(ev)
    a["_que"] = (idioma.t("«{titulo}» el {fecha} a las {hora}", titulo=ev["titulo"], fecha=ev["fecha"], hora=ev["hora"])
                 if ev["hora"] else idioma.t("«{titulo}» el {fecha}", titulo=ev["titulo"], fecha=ev["fecha"]))
    return a


CAMPOS = ("titulo", "fecha", "hora", "fin", "elemento")


def _minutos(h: str) -> int:
    return int(h[:2]) * 60 + int(h[3:])


def _revisar_horas(ev: dict[str, Any]) -> None:
    """Sin inicio no hay fin, y no dura cero. Un fin anterior al inicio es del día siguiente."""
    if ev.get("fin") and (not ev.get("hora") or ev["fin"] == ev["hora"] and not ev.get("hasta")):
        raise ValueError(idioma.t("La hora de fin va después de la de inicio."))


def _editar(args: list[str]) -> dict[str, Any]:
    pares = [x.partition("=")[::2] for x in args[1:]]
    if not pares or any(c not in CAMPOS for c, _ in pares):
        pares = [(_plano(args[1]), " ".join(args[2:]))] if len(args) > 2 else []
    if not pares or any(c not in CAMPOS for c, _ in pares):
        raise ValueError(idioma.t("Uso: aunori agenda editar <evento> <{campos}> <valor>.", campos="|".join(CAMPOS)))
    a = json.loads(json.dumps(_leer()))
    ev = _suyo(cual(a["eventos"], "titulo", args[0], idioma.t("No hay un evento «{id}».", id=args[0])))
    for campo, valor in sorted(pares, key=lambda x: CAMPOS.index(x[0])):   # la hora antes que el fin: lo mueve con ella
        _cambiar(ev, campo, "" if valor.strip() == "-" else valor.strip())
    _revisar_horas(ev)
    a["_que"] = (idioma.t("«{titulo}» el {fecha} a las {hora}", titulo=ev["titulo"], fecha=ev["fecha"], hora=ev["hora"])
                 if ev.get("hora") else idioma.t("«{titulo}» el {fecha}", titulo=ev["titulo"], fecha=ev["fecha"]))
    return a


def _cambiar(ev: dict[str, Any], campo: str, valor: str) -> None:
    if campo == "titulo":
        if not valor:
            raise ValueError(idioma.t("Un evento necesita un título."))
        ev["titulo"] = valor[:120]
    elif campo == "fecha":
        nueva = _fecha(valor)
        if ev.get("hasta"):                         # dura los mismos días
            ev["hasta"] = (dt.date.fromisoformat(ev["hasta"]) + (dt.date.fromisoformat(nueva) - dt.date.fromisoformat(ev["fecha"]))).isoformat()
        ev["fecha"] = nueva
    elif campo == "hora":
        nueva, vieja, fin = _hora(valor), ev.get("hora") or "", ev.get("fin") or ""
        if not nueva:
            ev["fin"] = ""
            if vieja:
                ev.pop("hasta", None)
        elif vieja and fin and not ev.get("hasta"): # dura lo mismo que duraba
            m = (_minutos(fin) - _minutos(vieja) + _minutos(nueva)) % (24 * 60)
            ev["fin"] = f"{m // 60:02d}:{m % 60:02d}"
        ev["hora"] = nueva
    elif campo == "fin":
        ev["fin"] = _hora(valor)
    elif valor:
        from . import entornos                      # aquí: entornos también usa los eventos
        ev["elemento"] = entornos.elemento(entornos.foto(), valor)["id"]
    else:
        ev.pop("elemento", None)


def _suyo(ev: dict[str, Any]) -> dict[str, Any]:
    if ev.get("google", "").startswith(("ro:", "ical:")):
        raise ValueError(idioma.t("«{titulo}» es de un calendario de solo lectura: se cambia donde se creó.", titulo=ev["titulo"]))
    return ev


def _borrar(args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t("Di qué evento borrar."))
    a = json.loads(json.dumps(_leer()))
    ev = _suyo(cual(a["eventos"], "titulo", args[0], idioma.t("No hay un evento «{id}».", id=args[0])))
    a["eventos"].remove(ev)
    a["_que"] = idioma.t("«{titulo}» borrado", titulo=ev["titulo"])
    return a


def _poner(v: dict[str, Any]) -> None:
    antes = _leer()["eventos"]
    datos.guardar("agenda", {k: x for k, x in v.items() if not k.startswith("_")})
    compartido.anotar("agenda", antes, v["eventos"])


def _igual(v: dict[str, Any]) -> bool:
    return _leer() == {k: x for k, x in v.items() if not k.startswith("_")}


def _que(v: Any) -> str:
    return (v.get("_que") or idioma.t("como estaba")) if isinstance(v, dict) else str(v)


accion(id="age.agregar", area="agenda", orden="agregar", resumen="Evento nuevo",
       uso='"título" <fecha> [HH:MM] [HH:MM] [elemento]', validar=_agregar, leer=_leer, aplicar=_poner,
       verificar=_igual, describir=_que, entero=True)
accion(id="age.editar", area="agenda", orden="editar", resumen="Evento cambiado", uso="<evento> <titulo|fecha|hora|fin|elemento> <valor>",
       validar=_editar, leer=_leer, aplicar=_poner, verificar=_igual, describir=_que, entero=True)
accion(id="age.borrar", area="agenda", orden="borrar", resumen="Evento", uso="<evento>",
       validar=_borrar, leer=_leer, aplicar=_poner, verificar=_igual, describir=_que, entero=True)


def dia(args: list[str]) -> Resultado:
    f = _fecha(args[0]) if args else dt.date.today().isoformat()
    evs = sorted((e for e in _leer()["eventos"] if e["fecha"] <= f <= (e.get("hasta") or e["fecha"])), key=lambda e: e.get("hora") or "")
    from . import entornos
    fecha, foto = dt.date.fromisoformat(f), entornos.foto()
    d, epoca = fecha.isoweekday(), {e["id"]: e.get("epoca", "") for e in foto["entornos"]["entornos"]}
    clases = [{"titulo": x["nombre"], "hora": h["inicio"], "fin": h["fin"], "elemento": x["id"]}
              for x in entornos.en_uso(foto) if entornos.con_clases(epoca.get(x["entorno"], ""), fecha)
              for h in x.get("horario", []) if h["dia"] == d]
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
