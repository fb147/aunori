# SPDX-License-Identifier: GPL-3.0-or-later
"""Conciliar lo de aquí con Google (12 §2.3 y §7): tareas con Tasks y agenda con Calendar. No habla por la red:
recibe el «remoto» (sincronizar.py trae los de verdad; las pruebas, uno en memoria).

Cada vuelta parte de la base: qué había en los dos lados al terminar la anterior. Tres reglas:

- En Google solo se borra lo que alguien borró aquí a propósito (compartido.borradas). Lo que falta por otra razón
  —un archivo dañado, un respaldo de hace un mes— vuelve de Google.
- A Google va solo lo que cambió: la descripción, el enlace de la reunión, las notas y todo lo que Aunori no maneja
  se quedan como estaban.
- Si algo falla a la mitad (AMedias), lo que sí se hizo se devuelve para guardarlo: la vuelta siguiente sigue desde
  ahí y no lo sube dos veces.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import secrets
from collections.abc import Callable, Collection
from typing import Any, Protocol

from . import idioma
from .base import state_dir

MARCA = re.compile(r"\s*\[aunori:([a-z0-9-]*)\]\s*$")
CAMPOS_T = ("texto", "fecha", "hecha", "elemento")
CAMPOS_E = ("titulo", "fecha", "hora", "fin", "elemento")
DIAS_ATRAS, DIAS_ADELANTE = 30, 365                 # lo que se pide a Google Calendar en una vuelta completa


class NoEsta(LookupError):
    """Google dice que eso ya no existe (404) o que caducó (410)."""


class AMedias(RuntimeError):
    """Se cortó a la mitad: «hecho» es lo que devolvería la conciliación con lo que sí alcanzó."""

    def __init__(self, causa: Exception, *hecho: Any):
        super().__init__(str(causa))
        self.hecho = hecho


def huella(x: dict[str, Any], campos: tuple[str, ...]) -> str:
    return hashlib.sha1(json.dumps([x.get(c, "") for c in campos], ensure_ascii=False).encode()).hexdigest()[:16]


def huella_e(x: dict[str, Any]) -> str:
    """La de un evento. «recordar» y «hasta» solo cuentan si los tiene: así los de antes no cambian de huella."""
    h = huella(x, CAMPOS_E)
    for c in ("recordar", "hasta"):
        if c in x:
            h = hashlib.sha1(json.dumps([h, x[c]]).encode()).hexdigest()[:16]
    return h


def conflicto(tipo: str, local: dict[str, Any]) -> None:
    """Lo de aquí que se reemplaza o se borra por lo de Google queda en una copia (Ajustes › Cuentas › Conflictos)."""
    d = state_dir() / "conflictos"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{dt.datetime.now():%Y%m%d-%H%M%S}-{tipo}-{local['id']}.json").write_text(json.dumps(local, ensure_ascii=False, indent=1))


def _informe() -> dict[str, int]:
    return {"subidas": 0, "bajadas": 0, "borradas": 0, "conflictos": 0, "pendientes_subir": 0, "devueltas": 0}


# ── Tasks ────────────────────────────────────────────────────────────────────────────────

class RemotoTareas(Protocol):
    def listas(self) -> dict[str, str]: ...                       # título → id
    def crear_lista(self, titulo: str) -> str: ...
    def renombrar_lista(self, lista: str, titulo: str) -> None: ...
    def tareas(self, lista: str) -> list[dict[str, Any]]: ...
    def crear(self, lista: str, cuerpo: dict[str, Any]) -> dict[str, Any]: ...
    def cambiar(self, lista: str, gid: str, cuerpo: dict[str, Any]) -> dict[str, Any]: ...
    def mover(self, lista: str, gid: str, a: str) -> dict[str, Any]: ...   # devuelve la tarea (puede traer otro id)
    def borrar(self, lista: str, gid: str) -> None: ...


def a_google_t(x: dict[str, Any]) -> dict[str, Any]:
    return {"title": x["texto"], "status": "completed" if x.get("hecha") else "needsAction",
            "due": f"{x['fecha']}T00:00:00.000Z" if x.get("fecha") else None}


def de_google_t(g: dict[str, Any], elemento: str = "") -> dict[str, Any]:
    x = {"texto": (g.get("title") or idioma.t("(sin título)"))[:200], "hecha": g.get("status") == "completed",
         "fecha": (g.get("due") or "")[:10]}
    if elemento:
        x["elemento"] = elemento
    return x


def _cambios_t(x: dict[str, Any], g: dict[str, Any]) -> dict[str, Any]:
    """Solo lo que hay que cambiar allá: así las notas de la tarea y un título largo no se pierden."""
    alla, aca = de_google_t(g), a_google_t(x)
    return {campo: aca[campo] for campo, k in (("title", "texto"), ("status", "hecha"), ("due", "fecha"))
            if (x.get(k) or "") != (alla[k] or "")}


def conciliar_tareas(local: dict[str, Any], base: dict[str, Any], r: RemotoTareas, nombres: dict[str, str],
                     subir_nuevas: bool = True, borradas: Collection[str] = ()) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Devuelve (tareas.json nuevo, base nueva, informe). nombres: id del elemento → nombre."""
    inf = _informe()
    listas = r.listas()
    general = "Aunori"
    tareas = [dict(x) for x in local["tareas"]]
    por_gid = {x["google"]: x for x in tareas if x.get("google")}
    nueva_base: dict[str, Any] = {}
    fuera: set[str] = set()                         # de la base, lo que ya no está en ningún lado

    # Un elemento que cambió de nombre: su lista de siempre cambia con él, y sus tareas siguen siendo suyas
    suya: dict[str, str] = {}
    for gid, x in por_gid.items():
        b = base.get(gid, {})
        if x.get("elemento") in nombres and b.get("l") in listas.values() and b.get("h") == huella(x, CAMPOS_T):
            suya.setdefault(x["elemento"], b["l"])
    ocupadas = {listas[n] for n in (general, *nombres.values()) if n in listas}
    for e, lid in suya.items():
        if nombres[e] not in listas and lid not in ocupadas:
            r.renombrar_lista(lid, nombres[e])
            listas = {**{t: i for t, i in listas.items() if i != lid}, nombres[e]: lid}
            ocupadas.add(lid)

    def lista_de(elem: str) -> str:
        t = nombres.get(elem, general) if elem else general
        if t not in listas:
            listas[t] = r.crear_lista(t)
        return listas[t]

    elem_de_lista = {listas[n]: e for e, n in nombres.items() if n in listas}
    if general in listas:
        elem_de_lista[listas[general]] = ""
    # también las listas que ya conoce la base: sus tareas no se dan por borradas aunque ya no sean de ningún elemento
    leer = set(elem_de_lista) | {b["l"] for b in base.values() if b.get("l") in listas.values()}
    remotas = {g["id"]: (lid, g) for lid in sorted(leer) for g in r.tareas(lid)}

    def crear(x: dict[str, Any]) -> None:
        if not subir_nuevas:
            inf["pendientes_subir"] += 1
            return
        lid = lista_de(x.get("elemento", ""))
        g = r.crear(lid, a_google_t(x))
        x["google"] = g["id"]
        nueva_base[g["id"]] = {"h": huella(x, CAMPOS_T), "u": g.get("updated", ""), "l": lid}
        inf["subidas"] += 1

    def una(x: dict[str, Any]) -> None:
        gid = x.get("google")
        if not gid:
            return crear(x)
        b = base.get(gid, {})
        lid, g = remotas.get(gid, (b.get("l", ""), None))
        if g is None or g.get("deleted"):
            if b and (g is not None or lid in leer):   # se borró en Google: se borra aquí (con copia)
                conflicto("tarea-borrada", x)
                tareas.remove(x)
                fuera.add(gid)
                inf["borradas"] += 1
            elif b:
                nueva_base[gid] = b                 # su lista no se leyó: no se sabe, se queda
            elif g is None:                         # de otra cuenta, o de antes de desconectar: aquí es nueva
                x.pop("google")
                crear(x)
            return None
        h = huella(x, CAMPOS_T)
        suyo = elem_de_lista.get(lid, x.get("elemento", ""))
        distinta = bool(_cambios_t(x, g)) or suyo != x.get("elemento", "")
        cambio_local, cambio_remoto = b.get("h") != h, b.get("u") != g.get("updated")
        if cambio_local and cambio_remoto and distinta:
            conflicto("tarea", x)
            inf["conflictos"] += 1
            cambio_local = False
        if cambio_local and distinta:
            if suyo != x.get("elemento", ""):       # pasó a otro elemento: a su lista
                a = lista_de(x.get("elemento", ""))
                if a != lid:
                    movida = r.mover(lid, gid, a)
                    fuera.add(gid)
                    g, gid, lid = {**g, **movida}, movida["id"], a
                    x["google"] = gid
                    nueva_base[gid] = {"h": b.get("h", ""), "u": g.get("updated", ""), "l": lid}
            cuerpo = _cambios_t(x, g)
            if cuerpo:
                g = r.cambiar(lid, gid, cuerpo)
            inf["subidas"] += 1
        elif cambio_remoto and distinta:
            x.update(de_google_t(g, suyo))
            if not suyo:
                x.pop("elemento", None)
            inf["bajadas"] += 1
        nueva_base[gid] = {"h": huella(x, CAMPOS_T), "u": g.get("updated", ""), "l": lid}
        return None

    try:
        for x in list(tareas):
            una(x)
        for gid, b in base.items():
            if gid in por_gid or gid not in remotas or remotas[gid][1].get("deleted"):
                if gid not in por_gid:
                    fuera.add(gid)
            elif gid in borradas:                   # borrada aquí, a propósito
                r.borrar(b["l"], gid)
                fuera.add(gid)
                inf["borradas"] += 1
        for gid, (lid, g) in remotas.items():       # nuevas en Google, y las que faltan aquí sin que nadie las borrara
            if gid in por_gid or gid in fuera or gid in nueva_base or g.get("deleted") or not g.get("title"):
                continue
            x = {"id": secrets.token_hex(4), **de_google_t(g, elem_de_lista.get(lid, "")), "google": gid}
            tareas.append(x)
            nueva_base[gid] = {"h": huella(x, CAMPOS_T), "u": g.get("updated", ""), "l": lid}
            inf["devueltas" if gid in base else "bajadas"] += 1
    except Exception as ex:  # noqa: BLE001 — se corta, pero no se olvida lo hecho
        queda = {k: v for k, v in base.items() if k not in fuera}
        raise AMedias(ex, {**local, "tareas": tareas}, {**queda, **nueva_base}, inf) from ex
    return {**local, "tareas": tareas}, nueva_base, inf


# ── Calendar ─────────────────────────────────────────────────────────────────────────────

class RemotoAgenda(Protocol):
    zona: str
    def eventos(self, cal: str, token: str) -> tuple[list[dict[str, Any]], str]: ...
    def uno(self, cal: str, gid: str) -> dict[str, Any] | None: ...
    def crear(self, cal: str, cuerpo: dict[str, Any]) -> dict[str, Any]: ...
    def cambiar(self, cal: str, gid: str, cuerpo: dict[str, Any]) -> dict[str, Any]: ...
    def borrar(self, cal: str, gid: str) -> None: ...


def _cuando(x: dict[str, Any], zona: str) -> dict[str, Any]:
    """start y end. Si termina antes de la hora en que empieza, es del día siguiente (22:00 a 02:00)."""
    if not x.get("hora"):
        ultimo = dt.date.fromisoformat(x.get("hasta") or x["fecha"])
        return {"start": {"date": x["fecha"]}, "end": {"date": (ultimo + dt.timedelta(days=1)).isoformat()}}
    ini = dt.datetime.fromisoformat(f"{x['fecha']}T{x['hora']}")
    if x.get("hasta"):
        fin = dt.datetime.fromisoformat(f"{x['hasta']}T{x.get('fin') or x['hora']}")
    elif x.get("fin"):
        fin = dt.datetime.fromisoformat(f"{x['fecha']}T{x['fin']}")
        fin += dt.timedelta(days=1 if fin <= ini else 0)
    else:
        fin = ini + dt.timedelta(hours=1)
    return {"start": {"dateTime": ini.isoformat(), "timeZone": zona}, "end": {"dateTime": fin.isoformat(), "timeZone": zona}}


def a_google_e(x: dict[str, Any], zona: str) -> dict[str, Any]:
    g = {"summary": x["titulo"], "description": f"[aunori:{x['elemento']}]" if x.get("elemento") else "", **_cuando(x, zona)}
    if isinstance(x.get("recordar"), list):         # sin «recordar», Google pone los del calendario
        g["reminders"] = {"useDefault": False, "overrides": [{"method": "popup", "minutes": int(m)} for m in x["recordar"][:5]]}
    return g


def recordar_de(g: dict[str, Any]) -> list[int] | None:
    """Los recordatorios de un evento de Google: sus minutos, o None si usa los de su calendario."""
    r = g.get("reminders")
    if not isinstance(r, dict) or r.get("useDefault", True):
        return None
    return sorted({int(o.get("minutes", 0)) for o in r.get("overrides") or [] if o.get("method", "popup") == "popup"})


def _limpio(x: dict[str, Any]) -> dict[str, Any]:
    for c in ("elemento", "hasta"):
        if not x.get(c):
            x.pop(c, None)
    if x.get("recordar", 0) is None:
        x.pop("recordar", None)
    return x


def de_google_e(g: dict[str, Any]) -> dict[str, Any]:
    """Un evento de Google como los de aquí. «hasta»: su último día, si dura más de uno."""
    s, e = g.get("start") or {}, g.get("end") or {}
    x: dict[str, Any] = {"titulo": (g.get("summary") or idioma.t("(sin título)"))[:120], "hora": "", "fin": "", "hasta": ""}
    if s.get("dateTime"):
        ini, fin = (dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone() for t in (s["dateTime"], e.get("dateTime") or s["dateTime"]))
        x.update(fecha=ini.date().isoformat(), hora=ini.strftime("%H:%M"), fin=fin.strftime("%H:%M") if fin > ini else "")
        if fin.replace(tzinfo=None) - ini.replace(tzinfo=None) >= dt.timedelta(days=1):
            x["hasta"] = fin.date().isoformat()
    else:
        x["fecha"] = (s.get("date") or "")[:10]
        try:
            ultimo = (dt.date.fromisoformat((e.get("date") or "")[:10]) - dt.timedelta(days=1)).isoformat()
            x["hasta"] = ultimo if ultimo > x["fecha"] else ""
        except ValueError:
            pass
    m = MARCA.search(g.get("description") or "")
    if m and m[1]:
        x["elemento"] = m[1]
    x["recordar"] = recordar_de(g)                  # None: los del calendario (_limpio lo quita)
    return x


def _cambios_e(x: dict[str, Any], g: dict[str, Any], zona: str) -> dict[str, Any]:
    """Solo lo que hay que cambiar allá: la descripción, el lugar y el enlace de la reunión son de la persona."""
    alla, c = de_google_e(g), {}
    if x["titulo"] != alla["titulo"]:
        c["summary"] = x["titulo"]
    if any((x.get(k) or "") != (alla.get(k) or "") for k in ("fecha", "hora", "fin", "hasta")):
        # Google une lo nuevo con lo que había: al pasar de «todo el día» a tener hora, la fecha vieja se quita a mano
        c.update({k: {"date": None, "dateTime": None, **v} for k, v in _cuando(x, zona).items()})
    if (x.get("elemento") or "") != (alla.get("elemento") or ""):
        c["description"] = (MARCA.sub("", g.get("description") or "").rstrip()
                            + (f"\n[aunori:{x['elemento']}]" if x.get("elemento") else "")).strip()
    if x.get("recordar") != alla["recordar"]:
        otros = [o for o in (g.get("reminders") or {}).get("overrides") or [] if o.get("method", "popup") != "popup"]
        c["reminders"] = ({"useDefault": True} if x.get("recordar") is None else
                          {"useDefault": False, "overrides": ([{"method": "popup", "minutes": int(m)} for m in x["recordar"]] + otros)[:5]})
    return c


def conciliar_agenda(local: dict[str, Any], base: dict[str, Any], r: RemotoAgenda, cal: str, token: str,
                     subir_nuevas: bool = True, borradas: Collection[str] = (),
                     hoy: Callable[[], dt.date] = dt.date.today) -> tuple[dict[str, Any], dict[str, Any], str, dict[str, Any]]:
    """Solo el calendario destino va en las dos direcciones. Devuelve (agenda, base, token, informe)."""
    inf = _informe()
    eventos = [dict(x) for x in local["eventos"]]
    por_gid = {x["google"]: x for x in eventos if x.get("google")}
    perdidas = {gid for gid in base if gid not in por_gid and gid not in borradas}
    if perdidas:                                    # faltan sin que nadie las borrara: se pide todo otra vez
        token = ""
    cambios, token2 = r.eventos(cal, token)
    remotos = {g["id"]: g for g in cambios}
    nueva = {k: v for k, v in base.items() if k not in perdidas}
    desde, hasta = (hoy() + dt.timedelta(days=d) for d in (1 - DIAS_ATRAS, DIAS_ADELANTE - 1))

    def crear(x: dict[str, Any]) -> None:
        if not subir_nuevas:
            inf["pendientes_subir"] += 1
            return
        g = r.crear(cal, a_google_e(x, r.zona))
        x["google"] = g["id"]
        nueva[g["id"]] = {"h": huella_e(x), "u": g.get("updated", "")}
        inf["subidas"] += 1

    def uno(x: dict[str, Any]) -> None:
        gid = x.get("google", "")
        if gid.startswith(("ro:", "ical:")):
            return None
        if not gid:
            return crear(x)
        b, g, h = base.get(gid, {}), remotos.get(gid), huella_e(x)
        cambio_local = b.get("h") != h
        if g is not None and g.get("status") == "cancelled":
            if b and cambio_local:
                conflicto("evento-borrado", x)
            eventos.remove(x)
            nueva.pop(gid, None)
            inf["borradas"] += 1
            return None
        if g is None and not b:                     # sin base: de otra cuenta, o de antes de desconectar
            if not token and desde.isoformat() <= x["fecha"] <= hasta.isoformat():
                x.pop("google")
                return crear(x)
            nueva[gid] = {"h": h, "u": ""}
            return None
        cambio_remoto = g is not None and b.get("u") != g.get("updated")
        if g is None and cambio_local:
            g = r.uno(cal, gid)
            if g is None or g.get("status") == "cancelled":   # lo cambió aquí y allá ya no está: vuelve a subir
                nueva.pop(gid, None)
                x.pop("google")
                return crear(x)
        cuerpo = _cambios_e(x, g, r.zona) if g is not None else {}
        if cuerpo and cambio_local and cambio_remoto:
            conflicto("evento", x)
            inf["conflictos"] += 1
            cambio_local = False
        if cuerpo and cambio_local:
            g = r.cambiar(cal, gid, cuerpo)
            inf["subidas"] += 1
        elif cuerpo:                                # cambió allá, o le faltaba algo que antes no se guardaba («hasta»)
            x.update({"elemento": x.get("elemento", ""), **de_google_e(g)})
            _limpio(x)
            inf["bajadas"] += cambio_remoto
        nueva[gid] = {"h": huella_e(x), "u": (g or {}).get("updated", b.get("u", ""))}
        return None

    try:
        for x in list(eventos):
            uno(x)
        for gid in list(base):
            if gid not in por_gid and gid not in perdidas:
                if remotos.get(gid, {}).get("status") != "cancelled":
                    r.borrar(cal, gid)
                    inf["borradas"] += 1
                nueva.pop(gid, None)
        for gid, g in remotos.items():
            if gid in por_gid or (gid in base and gid not in perdidas) or g.get("status") == "cancelled":
                continue
            x = _limpio({"id": secrets.token_hex(4), **de_google_e(g), "google": gid})
            eventos.append(x)
            nueva[gid] = {"h": huella_e(x), "u": g.get("updated", "")}
            inf["devueltas" if gid in perdidas else "bajadas"] += 1
    except Exception as ex:  # noqa: BLE001 — se corta, pero no se olvida lo hecho; el token de antes repite los cambios
        raise AMedias(ex, {**local, "eventos": eventos}, {**{k: base[k] for k in perdidas if k not in nueva}, **nueva}, token, inf) from ex
    return {**local, "eventos": eventos}, nueva, token2, inf


def calendarios_ajenos(local: dict[str, Any], cal: str, lista: list[dict[str, Any]], prefijo: str) -> dict[str, Any]:
    """Calendarios de solo lectura (otros de Google o iCal): se reemplazan enteros, nunca se suben."""
    eventos = [x for x in local["eventos"] if not x.get("google", "").startswith(f"{prefijo}{cal}:")]
    for g in lista:
        if g.get("status") == "cancelled":
            continue
        x = {"id": "r" + hashlib.sha1(f"{cal}{g['id']}".encode()).hexdigest()[:10], **de_google_e(g), "google": f"{prefijo}{cal}:{g['id']}"}
        x.pop("elemento", None)
        eventos.append(_limpio(x))
    return {**local, "eventos": eventos}


def solo_de(local: dict[str, Any], prefijo: str, cals: Collection[str]) -> dict[str, Any]:
    """Quita lo de los calendarios de solo lectura que ya no están elegidos."""
    quedan = tuple(f"{prefijo}{c}:" for c in cals)
    return {**local, "eventos": [x for x in local["eventos"] if not x.get("google", "").startswith(prefijo) or x["google"].startswith(quedan)]}
