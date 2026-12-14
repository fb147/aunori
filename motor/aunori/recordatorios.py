# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «recordatorios» (05 §9.4, 12 §3): un aviso antes de lo que viene, con el color de su
entorno y de su elemento, y «Abrir» que lleva a ese elemento.

- Eventos de la agenda con hora: a los minutos de su «recordar». Los de Google Calendar traen los
  suyos (los del evento, o los del calendario si usa los de siempre); los demás usan Ajustes.
- Clases de los horarios: unos minutos antes (Ajustes).
- Entregas (pendientes con fecha) y eventos de todo el día: ese día, a una hora (Ajustes).

Lo revisa aunori-sesion en cada vuelta. Lo ya avisado se anota en
~/.local/state/aunori/recordatorios.json: nunca se avisa dos veces lo mismo, y lo que pasó
mientras el equipo dormía solo se avisa si todavía no empieza.

  aunori recordatorios proximos              (lectura: lo que avisará en las próximas 24 h)
  aunori recordatorios activos <sí|no>
  aunori recordatorios eventos <minutos>     (los eventos que no traen los suyos)
  aunori recordatorios clases <minutos>
  aunori recordatorios entregas <HH:MM>
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from . import datos, idioma
from .acciones import accion
from .base import Resultado, escribir_json, state_dir

BASE = {"activos": True, "eventos": 30, "clases": 10, "entregas": "08:00"}
GUARDAR_DIAS = 3


def config() -> dict[str, Any]:
    return {**BASE, **(datos.cargar("ajustes")[0].get("recordatorios") or {})}


def _poner(v: dict[str, Any]) -> None:
    a = datos.cargar("ajustes")[0]
    a["recordatorios"] = {**config(), **v}
    datos.guardar("ajustes", a)


def _elementos() -> dict[str, dict[str, Any]]:
    from . import entornos
    f = entornos.foto()
    ents = {e["id"]: e for e in f["entornos"]["entornos"]}
    return {x["id"]: {**x, "entorno_nombre": ents.get(x.get("entorno"), {}).get("nombre", "")}
            for x in f["elementos"]["elementos"]}


def _minutos_google(ev: dict[str, Any], avisos_cal: dict[str, list[int]]) -> list[int] | None:
    """Los de un evento sin «recordar» propio: los de su calendario de Google, si se saben."""
    gid = ev.get("google", "")
    if not gid or gid.startswith("ical:"):
        return None
    cal = gid[3:].rsplit(":", 1)[0] if gid.startswith("ro:") else avisos_cal.get("_destino", "")
    m = avisos_cal.get(cal)
    return list(m) if isinstance(m, list) else None


def _texto_falta(minutos: int) -> str:
    if minutos <= 0:
        return idioma.t("Ahora")
    if minutos < 60:
        return idioma.t("En {n} min", n=minutos)
    h, m = divmod(minutos, 60)
    if h >= 24 and m == 0 and h % 24 == 0:
        return idioma.t("Mañana") if h == 24 else idioma.n(h // 24, "En 1 día", "En {n} días")
    return idioma.t("En {h} h {m} min", h=h, m=m) if m else idioma.t("En {h} h", h=h)


def calcular(ahora: dt.datetime, agenda: dict[str, Any], tareas: dict[str, Any], elementos: dict[str, dict[str, Any]],
             cfg: dict[str, Any], avisos_cal: dict[str, list[int]], horas: float = 24) -> list[dict[str, Any]]:
    """Todos los recordatorios cuyo momento cae entre hace un día y dentro de «horas». Pura (la prueba la usa).
    Cada uno: clave, cuando, inicio (o None), titulo, texto, elemento."""
    ahora = ahora.replace(tzinfo=None)
    fin = ahora + dt.timedelta(hours=horas)
    hoy = ahora.date()
    out: list[dict[str, Any]] = []
    hh, mm = map(int, str(cfg["entregas"]).split(":"))

    def nombre_de(eid: str) -> str:
        return elementos.get(eid, {}).get("nombre", "") if eid else ""

    def poner(clave, cuando, inicio, titulo, texto, eid):
        if ahora - dt.timedelta(days=1) <= cuando <= fin:
            out.append({"clave": clave, "cuando": cuando, "inicio": inicio, "titulo": titulo, "texto": texto,
                        "elemento": eid if eid in elementos else ""})

    for ev in agenda.get("eventos", []):
        try:
            dia = dt.date.fromisoformat(ev.get("fecha", ""))
        except ValueError:
            continue
        eid = ev.get("elemento", "")
        de = nombre_de(eid)
        if ev.get("hora"):
            inicio = dt.datetime.fromisoformat(f"{dia.isoformat()}T{ev['hora']}")
            mins = ev.get("recordar")
            if not isinstance(mins, list):
                mins = _minutos_google(ev, avisos_cal)
            if mins is None:
                mins = [int(cfg["eventos"])]
            for m in sorted(set(int(x) for x in mins if 0 <= int(x) <= 40320)):
                cuando = inicio - dt.timedelta(minutes=m)
                texto = f"{_texto_falta(m)} · {ev['hora']}" + (f" · {de}" if de else "")
                poner(f"ev:{ev.get('id')}:{dia}:{ev['hora']}:{m}", cuando, inicio, ev.get("titulo", ""), texto, eid)
        elif isinstance(ev.get("recordar"), list):   # de todo el día con los suyos (de Google): minutos antes de las 0:00
            for m in sorted(set(int(x) for x in ev["recordar"] if 0 <= int(x) <= 40320)):
                cuando = dt.datetime.combine(dia, dt.time()) - dt.timedelta(minutes=m)
                cuando_txt = (idioma.t("Hoy") if cuando.date() == dia
                              else (idioma.t("Mañana") if (dia - cuando.date()).days == 1
                                    else idioma.t("El {fecha}", fecha=idioma.fecha_corta(dia))))
                poner(f"dia:{ev.get('id')}:{dia}:{m}", cuando, None, ev.get("titulo", ""), cuando_txt + (f" · {de}" if de else ""), eid)
        elif not ev.get("google", "").startswith(("ro:", "ical:")):   # de todo el día, propio: esa mañana
            cuando = dt.datetime.combine(dia, dt.time(hh, mm))     # (los de calendarios ajenos, como festivos, no)
            poner(f"dia:{ev.get('id')}:{dia}", cuando, None, ev.get("titulo", ""), idioma.t("Hoy") + (f" · {de}" if de else ""), eid)

    for t in tareas.get("tareas", []):
        if t.get("hecha") or not t.get("fecha"):
            continue
        try:
            dia = dt.date.fromisoformat(t["fecha"])
        except ValueError:
            continue
        eid = t.get("elemento", "")
        de = nombre_de(eid)
        cuando = dt.datetime.combine(dia, dt.time(hh, mm))
        poner(f"ent:{t.get('id')}:{dia}", cuando, None, t.get("texto", ""), idioma.t("Se entrega hoy") + (f" · {de}" if de else ""), eid)

    m_clase = int(cfg["clases"])
    for d in range(-1, int(horas // 24) + 2):
        dia = hoy + dt.timedelta(days=d)
        for x in elementos.values():
            for h in x.get("horario", []) or []:
                if h.get("dia") != dia.isoweekday() or not h.get("inicio"):
                    continue
                inicio = dt.datetime.fromisoformat(f"{dia.isoformat()}T{h['inicio']}")
                cuando = inicio - dt.timedelta(minutes=m_clase)
                rango = h["inicio"] + (f"–{h['fin']}" if h.get("fin") else "")
                poner(f"cl:{x['id']}:{dia}:{h['inicio']}", cuando, inicio, x.get("nombre", ""),
                      idioma.t("Clase {falta} · {rango}", falta=_texto_falta(m_clase).lower(), rango=rango), x["id"])
    return sorted(out, key=lambda r: r["cuando"])


def _ruta() -> Path:
    return state_dir() / "recordatorios.json"


def _enviados() -> dict[str, str]:
    try:
        return json.loads(_ruta().read_text()).get("enviados", {})
    except (OSError, ValueError, AttributeError):
        return {}


def _avisos_cal() -> dict[str, list[int]]:
    try:
        from . import sincronizar
        return sincronizar.leer_estado().get("avisos_cal") or {}
    except Exception:  # noqa: BLE001
        return {}


def _todos(ahora: dt.datetime, horas: float = 24) -> list[dict[str, Any]]:
    return calcular(ahora, datos.cargar("agenda")[0], datos.cargar("tareas")[0], _elementos(), config(), _avisos_cal(), horas)


def toca(r: dict[str, Any], ahora: dt.datetime, enviados: dict[str, str]) -> bool:
    """Ya es su momento, no se avisó, y lo que recuerda no empezó (lo de todo el día: mientras sea el día del aviso)."""
    ahora = ahora.replace(tzinfo=None)
    if r["clave"] in enviados or r["cuando"] > ahora:
        return False
    if r["inicio"] is not None:
        return ahora < r["inicio"]
    return ahora.date() == r["cuando"].date()


def _de_que(r: dict[str, Any]) -> str:
    """Lo que recuerda, sin los minutos: varios avisos vencidos de lo mismo (tras suspender) dan uno."""
    return r["clave"].rsplit(":", 1)[0] if r["clave"].startswith(("ev:", "dia:")) and r["clave"].count(":") >= 3 else r["clave"]


def avisar(r: dict[str, Any]) -> None:
    """El aviso: lleva el elemento en una pista (el shell lo pinta con su color y el de su entorno)."""
    if not shutil.which("notify-send"):
        return
    base = ["notify-send", "-a", "Aunori", "-i", "appointment-soon", "-h", "string:x-aunori-tipo:recordatorio"]
    if r["elemento"]:
        base += ["-h", f"string:x-aunori-elemento:{r['elemento']}"]
    if not r["elemento"]:
        subprocess.Popen(base + [r["titulo"], r["texto"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return
    aunori = shutil.which("aunori") or str(Path(__file__).resolve().parents[1] / "bin" / "aunori")
    sh = 'r=$("$@"); [ "$r" = abrir ] && exec "$AUNORI" grupo ir "$ELEMENTO"'
    subprocess.Popen(["sh", "-c", sh, "sh", *base, "-A", f"abrir={idioma.t('Abrir')}", r["titulo"], r["texto"]],
                     env={**os.environ, "AUNORI": aunori, "ELEMENTO": r["elemento"]},
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def paso(ahora: dt.datetime) -> list[str]:
    """Una vuelta (la llama aunori-sesion): avisa lo que toca y lo anota. Devuelve las claves avisadas."""
    if not config().get("activos", True):
        return []
    enviados = _enviados()
    nuevos = []
    ultimo: dict[str, dict[str, Any]] = {}
    for r in _todos(ahora, horas=1):   # en orden: el último vencido de cada cosa es el que se avisa
        if toca(r, ahora, enviados):
            ultimo[_de_que(r)] = r
            enviados[r["clave"]] = ahora.isoformat(timespec="minutes")
            nuevos.append(r["clave"])
    for r in ultimo.values():
        avisar(r)
    limite = (ahora.replace(tzinfo=None) - dt.timedelta(days=GUARDAR_DIAS)).isoformat()
    viejos = [k for k, v in enviados.items() if v < limite]
    if nuevos or viejos:
        for k in viejos:
            enviados.pop(k, None)
        escribir_json(_ruta(), {"version": 1, "enviados": enviados})
    return nuevos


def proximos(args: list[str]) -> Resultado:
    ahora = dt.datetime.now()
    enviados = _enviados()
    rs = [r for r in _todos(ahora) if r["cuando"] >= ahora.replace(second=0, microsecond=0) or toca(r, ahora, enviados)]
    rs = [r for r in rs if r["clave"] not in enviados]
    texto = "\n".join(f"{idioma.fecha_corta(r['cuando'])} {r['cuando']:%H:%M}  {r['titulo']} — {r['texto']}" for r in rs) or idioma.t("Nada en las próximas 24 h.")
    if not config().get("activos", True):
        texto = idioma.t("Los recordatorios están apagados.") + "\n" + texto
    return Resultado(True, texto, {"recordatorios": [{**r, "cuando": r["cuando"].isoformat(timespec="minutes"),
                                                       "inicio": r["inicio"].isoformat(timespec="minutes") if r["inicio"] else ""}
                                                      for r in rs]})


LECTURAS = {"proximos": proximos}


# ── Ajustes ─────────────────────────────────────────────────────────────────────────────

def _validar_activos(args: list[str]) -> dict[str, Any]:
    a = (args[0] if args else "alternar").lower()
    if a in ("alternar", "cambiar"):
        return {"activos": not config()["activos"]}
    if a in ("sí", "si", "on", "encender", "yes", "y", "sim", "sì", "да", "д"):
        return {"activos": True}
    if a in ("no", "off", "apagar", "não", "nao", "нет", "н"):
        return {"activos": False}
    raise ValueError(idioma.t("Di «sí» o «no»."))


def _validar_minutos(clave: str, tope: int):
    def v(args: list[str]) -> dict[str, Any]:
        try:
            m = int(args[0])
        except (IndexError, ValueError):
            raise ValueError(idioma.t("Di cuántos minutos antes, por ejemplo: aunori recordatorios {clave} 15.", clave=clave)) from None
        if not 0 <= m <= tope:
            raise ValueError(idioma.t("Entre 0 y {tope} minutos.", tope=tope))
        return {clave: m}
    return v


def _validar_hora(args: list[str]) -> dict[str, Any]:
    from .agenda import _hora
    h = _hora(args[0] if args else "")
    if not h:
        raise ValueError(idioma.t("Di la hora, por ejemplo: aunori recordatorios entregas 08:00."))
    return {"entregas": h}


def _igual(v: dict[str, Any]) -> bool:
    c = config()
    return all(c.get(k) == x for k, x in v.items())


def _leer() -> dict[str, Any]:
    return config()


accion(id="rec.activos", area="recordatorios", orden="activos", resumen="Recordatorios", uso="<sí|no>",
       validar=_validar_activos, leer=_leer, aplicar=_poner, verificar=_igual,
       describir=lambda v: (idioma.t("encendidos") if v.get("activos") else idioma.t("apagados")) if "activos" in v else idioma.t("como estaban"))
accion(id="rec.eventos", area="recordatorios", orden="eventos", resumen="Recordatorio de eventos", uso="<minutos>",
       validar=_validar_minutos("eventos", 1440), leer=_leer, aplicar=_poner, verificar=_igual,
       describir=lambda v: idioma.t("{n} min antes", n=v.get("eventos")) if "eventos" in v else idioma.t("como estaba"))
accion(id="rec.clases", area="recordatorios", orden="clases", resumen="Recordatorio de clases", uso="<minutos>",
       validar=_validar_minutos("clases", 120), leer=_leer, aplicar=_poner, verificar=_igual,
       describir=lambda v: idioma.t("{n} min antes", n=v.get("clases")) if "clases" in v else idioma.t("como estaba"))
accion(id="rec.entregas", area="recordatorios", orden="entregas", resumen="Recordatorio de entregas", uso="<HH:MM>",
       validar=_validar_hora, leer=_leer, aplicar=_poner, verificar=_igual,
       describir=lambda v: idioma.t("a las {hora}", hora=v.get("entregas")) if "entregas" in v else idioma.t("como estaba"))
