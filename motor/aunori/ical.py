# SPDX-License-Identifier: GPL-3.0-or-later
"""Leer un calendario iCal (.ics) de solo lectura (12 §2.4) sin dependencias: los eventos con su zona horaria, sus
repeticiones (RRULE, con sus excepciones y sus fechas movidas) y varios días, en la forma en que los da Google Calendar.
Lo de otras zonas o reglas raras que no se entienden se muestra una vez, no se inventa."""

from __future__ import annotations

import datetime as dt
import hashlib
import re
from typing import Any
from zoneinfo import ZoneInfo

from . import idioma

DIAS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
TOPE = 20000                                        # vueltas de una repetición: una regla rota no se queda aquí para siempre


def _campos(bloque: str) -> list[tuple[str, dict[str, str], str]]:
    out = []
    for linea in bloque.splitlines():
        m = re.match(r'([A-Za-z-]+)((?:;[^:;="]+=(?:"[^"]*"|[^:;"]*))*):(.*)', linea)
        if m:
            out.append((m[1].upper(), {k.upper(): v.strip('"') for k, _, v in (p.partition("=") for p in m[2].split(";")[1:])}, m[3].strip()))
    return out


def _texto(v: str) -> str:
    return re.sub(r"\\([\\;,nN])", lambda m: " " if m[1] in "nN" else m[1], v).strip()


def _momento(v: str, par: dict[str, str]) -> dt.date | dt.datetime | None:
    m = re.fullmatch(r"(\d{8})(?:T(\d{4})(\d{2})?(Z)?)?", v.strip())
    if not m:
        return None
    try:
        dia = dt.datetime.strptime(m[1], "%Y%m%d").date()
        if not m[2] or par.get("VALUE") == "DATE":
            return dia
        t = dt.datetime.combine(dia, dt.time(int(m[2][:2]), int(m[2][2:]), int(m[3] or 0)))
    except ValueError:
        return None
    if m[4]:
        return t.replace(tzinfo=dt.timezone.utc)
    try:
        return t.replace(tzinfo=ZoneInfo(par["TZID"]))
    except (KeyError, ValueError, OSError):         # sin zona, o con un nombre que no es de aquí: la hora local
        return t


def _dura(v: str) -> dt.timedelta | None:
    m = re.fullmatch(r"P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", v.strip())
    return dt.timedelta(**{k: int(x or 0) for k, x in zip(("weeks", "days", "hours", "minutes", "seconds"), m.groups())}) if m else None


def _dia(t: dt.date | dt.datetime) -> dt.date:
    return t.date() if isinstance(t, dt.datetime) else t


def _comparable(t: dt.date | dt.datetime) -> dt.datetime:
    return (t if isinstance(t, dt.datetime) else dt.datetime.combine(t, dt.time())).astimezone()


def _del_mes(anio: int, mes: int, regla: dict[str, str], dia: int) -> list[dt.date]:
    """Los días de un mes que dice la regla: por número (15, -1), por día de la semana (MO, 2TU, -1FR) o el de siempre."""
    primero = dt.date(anio, mes, 1)
    n = ((primero.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - primero).days
    todos = [primero + dt.timedelta(days=i) for i in range(n)]
    if "BYMONTHDAY" in regla:
        nums = {int(x) for x in regla["BYMONTHDAY"].split(",")}
        todos = [d for d in todos if d.day in nums or d.day - n - 1 in nums]
        if "BYDAY" in regla:
            todos = [d for d in todos if d.weekday() in {DIAS[x[-2:]] for x in regla["BYDAY"].split(",")}]
    elif "BYDAY" in regla:
        elegidos = set()
        for x in regla["BYDAY"].split(","):
            suyos = [d for d in todos if d.weekday() == DIAS[x[-2:]]]
            i = int(x[:-2] or 0)
            elegidos |= set(suyos if not i else suyos[i - 1:i] if i > 0 else suyos[i:][:1] if -i <= len(suyos) else [])
        todos = sorted(elegidos)
    else:
        todos = [d for d in todos if d.day == dia]
    if "BYSETPOS" in regla:
        todos = sorted({todos[p - 1 if p > 0 else p] for p in map(int, regla["BYSETPOS"].split(",")) if p and abs(p) <= len(todos)})
    return todos


def _fechas(ini: dt.date | dt.datetime, regla: dict[str, str], hasta: dt.date) -> list[dt.date]:
    """Los días en que se repite, desde el primero hasta «hasta»."""
    cada, cuantas = max(1, int(regla.get("INTERVAL", 1))), int(regla.get("COUNT", 0))
    limite = _momento(regla.get("UNTIL", ""), {})
    d0, frec = _dia(ini), regla.get("FREQ", "")
    meses = [int(x) for x in regla["BYMONTH"].split(",")] if "BYMONTH" in regla else None
    out: list[dt.date] = []
    for i in range(TOPE):
        if frec == "DAILY":
            tanda = [d0 + dt.timedelta(days=i * cada)]
            if "BYDAY" in regla:
                tanda = [d for d in tanda if d.weekday() in {DIAS[x[-2:]] for x in regla["BYDAY"].split(",")}]
            orilla = d0 + dt.timedelta(days=i * cada)
        elif frec == "WEEKLY":
            lunes = d0 - dt.timedelta(days=(d0.weekday() - DIAS.get(regla.get("WKST", "MO"), 0)) % 7) + dt.timedelta(weeks=i * cada)
            cuales = {DIAS[x[-2:]] for x in regla["BYDAY"].split(",")} if "BYDAY" in regla else {d0.weekday()}
            tanda = [d for d in (lunes + dt.timedelta(days=k) for k in range(7)) if d.weekday() in cuales]
            orilla = lunes
        elif frec in ("MONTHLY", "YEARLY"):
            m = d0.month - 1 + (i * cada if frec == "MONTHLY" else 0)
            anio = d0.year + (m // 12 if frec == "MONTHLY" else i * cada)
            tanda = [d for k in ([m % 12 + 1] if frec == "MONTHLY" else meses or [d0.month]) for d in _del_mes(anio, k, regla, d0.day)]
            orilla = dt.date(anio, m % 12 + 1 if frec == "MONTHLY" else 1, 1)
        else:
            return [d0]
        if orilla > hasta:
            break
        for d in tanda:
            if d < d0 or meses and d.month not in meses:
                continue
            t = dt.datetime.combine(d, ini.timetz()) if isinstance(ini, dt.datetime) else d
            if d > hasta or limite and (_comparable(t) > _comparable(limite) if isinstance(limite, dt.datetime) else d > limite):
                return out
            out.append(d)
            if cuantas and len(out) >= cuantas:
                return out
    return out


def entero(texto: str) -> str:
    """El mismo texto, si es un calendario completo. Una descarga cortada, o la página de «inicia sesión» que algunos
    servidores dan en su lugar, no lo es: tomarla por buena quitaría de la agenda los eventos que faltan."""
    if not re.search(r"^BEGIN:VCALENDAR\s*$", texto, re.M):
        raise ValueError(idioma.t("la dirección no da un calendario"))
    if not re.search(r"^END:VCALENDAR\s*\Z", texto, re.M):
        raise ValueError(idioma.t("el calendario llegó incompleto"))
    return texto


def leer(texto: str, atras: int = 30, adelante: int = 365, hoy: dt.date | None = None) -> list[dict[str, Any]]:
    """Los eventos de un .ics entre hace «atras» días y dentro de «adelante», en la forma de Google."""
    hoy = hoy or dt.date.today()
    desde, hasta = hoy - dt.timedelta(days=atras), hoy + dt.timedelta(days=adelante)
    texto = re.sub(r"\r?\n[ \t]", "", texto)
    crudos, movidos = [], set()                     # «movidos»: la fecha de una repetición que tiene su propio evento
    for bloque in re.findall(r"BEGIN:VEVENT\r?\n(.*?)END:VEVENT", texto, re.S):
        campos = _campos(re.sub(r"BEGIN:VALARM.*?END:VALARM", "", bloque, flags=re.S))
        c = {k: (p, v) for k, p, v in reversed(campos)}
        ini = _momento(*reversed(c["DTSTART"])) if "DTSTART" in c else None
        if ini is None:
            continue
        uid = c.get("UID", ({}, c["DTSTART"][1] + c.get("SUMMARY", ({}, ""))[1]))[1]
        if "RECURRENCE-ID" in c:
            t = _momento(*reversed(c["RECURRENCE-ID"]))
            if t:
                movidos.add((uid, _comparable(t)))
        if c.get("STATUS", ({}, ""))[1].upper() != "CANCELLED":
            crudos.append((uid, ini, c, campos))
    out = []
    for uid, ini, c, campos in crudos:
        con_hora = isinstance(ini, dt.datetime)
        fin = _momento(*reversed(c["DTEND"])) if "DTEND" in c else None
        dura = (_comparable(fin) - _comparable(ini)) if fin else _dura(c.get("DURATION", ({}, ""))[1]) or dt.timedelta(days=0 if con_hora else 1)
        dias = max(1, round(dura / dt.timedelta(days=1)))
        fechas = [_dia(ini)]
        if "RRULE" in c and "RECURRENCE-ID" not in c:
            try:
                regla = dict(p.split("=", 1) for p in c["RRULE"][1].upper().split(";") if "=" in p)
                fechas = _fechas(ini, regla, hasta)
            except (ValueError, KeyError, IndexError):
                pass
        momentos = [dt.datetime.combine(d, ini.timetz()) if con_hora else d for d in fechas]
        for _, p, v in (x for x in campos if x[0] == "RDATE"):
            momentos += [m for m in (_momento(y.split("/")[0], p) for y in v.split(",")) if m is not None and isinstance(m, dt.datetime) == con_hora]
        quitados = {_comparable(m) for _, p, v in (x for x in campos if x[0] == "EXDATE") for y in v.split(",") if (m := _momento(y, p)) is not None}
        for t in momentos:
            clave = _comparable(t)
            if clave in quitados or "RECURRENCE-ID" not in c and (uid, clave) in movidos:
                continue
            fin_t = t + dura if con_hora else t + dt.timedelta(days=dias)
            if _dia(fin_t) < desde or _dia(t) > hasta:
                continue
            g: dict[str, Any] = {"id": hashlib.sha1(f"{uid}{'' if len(momentos) == 1 and 'RECURRENCE-ID' not in c else clave.isoformat()}".encode()).hexdigest()[:12],
                                 "summary": _texto(c.get("SUMMARY", ({}, ""))[1])}
            k = "dateTime" if con_hora else "date"
            g["start"], g["end"] = ({k: (_comparable(m) if con_hora else m).isoformat()} for m in (t, fin_t))
            out.append(g)
    return out
