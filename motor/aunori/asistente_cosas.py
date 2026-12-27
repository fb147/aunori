# SPDX-License-Identifier: GPL-3.0-or-later
"""Lo que el asistente sabe de lo tuyo en Aunori (13 §5.8): lugares, agenda, tareas, notas, misiones y
sugerencias, con sus identificadores, para que pueda cambiarlo. Son datos para la IA, nunca órdenes."""

from __future__ import annotations

import datetime as dt
import json
from typing import Any

from . import agenda, base, datos, entornos, juegos, notas, tareas

DIAS, MAX_EVENTOS, MAX_TAREAS, MAX_MISIONES, MAX_NOTA = 14, 20, 20, 12, 600


def _limpio(t: Any, n: int = 120) -> str:
    return " ".join(str(t).split())[:n]


def _lugares(f: dict[str, Any]) -> str:
    lin = []
    for e in f["entornos"]["entornos"]:
        suyos = ", ".join(f"{x['id']} «{_limpio(x['nombre'], 60)}»" for x in entornos.de_entorno(f, e))
        estado = "" if e.get("estado", "activo") == "activo" else f" ({e['estado']})"
        lin.append(f"- {e['id']} «{_limpio(e['nombre'], 60)}»{estado} · widgets del Inicio: {', '.join(e.get('inicio') or []) or 'ninguno'}"
                   + (f" · les dice «{_limpio(e['palabras']['varios'], 24)}»" if e.get("palabras") else "") + (f" · elementos: {suyos}" if suyos else ""))
    return "Entornos y sus elementos (id «nombre»):\n" + "\n".join(lin)


def _eventos() -> str:
    hoy = dt.date.today()
    hasta = (hoy + dt.timedelta(days=DIAS)).isoformat()
    evs = sorted((e for e in agenda._leer()["eventos"] if hoy.isoformat() <= e["fecha"] <= hasta),
                 key=lambda e: (e["fecha"], e.get("hora") or ""))
    lin = [f"- {e['id']} · {e['fecha']}" + (f" {e['hora']}" if e.get("hora") else "") + (f"–{e['fin']}" if e.get("fin") else "")
           + f" · {_limpio(e['titulo'])}" + (f" · {e['elemento']}" if e.get("elemento") else "") for e in evs[:MAX_EVENTOS]]
    return f"Agenda, próximos {DIAS} días (id · cuándo · qué):\n" + ("\n".join(lin) or "- nada")


def _tareas() -> str:
    pend = sorted((t for t in tareas._leer()["tareas"] if not t.get("hecha")), key=lambda t: t.get("fecha") or "9999")
    lin = [f"- {t['id']} · {t.get('fecha') or 'sin fecha'} · {_limpio(t['texto'])}"
           + (f" · {t['elemento']}" if t.get("elemento") else "") for t in pend[:MAX_TAREAS]]
    mas = f"\n- … y {len(pend) - MAX_TAREAS} más" if len(pend) > MAX_TAREAS else ""
    return "Tareas pendientes (id · para cuándo · qué):\n" + ("\n".join(lin) or "- ninguna") + mas


def _notas(e: dict[str, Any] | None) -> str:
    t = notas.leer_nota(e["id"]).strip() if e else ""
    return f"Notas del Inicio de {e['nombre']}:\n<<<\n{t[:MAX_NOTA]}\n>>>" if t and e else ""


def _misiones() -> str:
    d = notas.leer_misiones()
    pend = [(k, m["texto"]) for k, v in d.items() for m in (v or {}).get("misiones") or [] if not m.get("hecha")]
    if not pend:
        return ""
    nombres = {j["id"]: j["nombre"] for j in juegos.listar()}
    return "Misiones pendientes (juego · misión):\n" + "\n".join(f"- {nombres.get(k, k)} · {_limpio(t)}" for k, t in pend[:MAX_MISIONES])


def _sugerencias(f: dict[str, Any], e: dict[str, Any] | None) -> str:
    if not e or "sugerencias" not in [w.split(":")[0] for w in e.get("inicio") or []]:
        return ""
    try:
        todas = json.loads((base.ruta_repo() / "plantillas" / "sugerencias.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    con, google = bool(entornos.de_entorno(f, e)), bool((datos.cargar("cuentas")[0].get("google") or {}).get("conectada"))
    lista = [s for s in todas.get(e.get("plantilla") or e["id"]) or []
             if s["id"] not in (e.get("descartadas") or []) and not (s.get("abrir") == "elemento-nuevo" and con)
             and s.get("si") != ("sin-google" if google else "con-google")]
    lin = [f"- {s['id']} · {s['texto']}" + (f" · la cumple: aunori {s['orden'].replace('{entorno}', e['id'])}" if s.get("orden") else "")
           for s in lista]
    return f"Sugerencias a la vista en {e['nombre']} (id · qué):\n" + "\n".join(lin) if lin else ""


def _descargas() -> str:
    """Lo último que se bajó: solo el nombre, para entender «mueve lo que acabo de descargar» (13 §5.9)."""
    c = next((p for p in base.carpetas_xdg() if p.name.lower() in ("descargas", "downloads", "scaricati", "загрузки")), None)
    if not c or not c.is_dir():
        return ""
    con = [(x.stat().st_mtime, x) for x in c.iterdir() if not x.name.startswith(".") and x.suffix.lower() not in (".part", ".crdownload", ".tmp")]
    return f"Lo más nuevo en {c}:\n" + "\n".join(f"- {_limpio(x.name)}" for _, x in sorted(con, reverse=True)[:8]) if con else ""


def resumen(ctx: dict[str, Any], areas: set[str] | None = None) -> list[str]:
    """Una sección por cosa; las que el modo no puede usar no van (13 §7.4)."""
    f = entornos.foto()
    actual = next((e for e in f["entornos"]["entornos"] if e["id"] == (ctx.get("entorno") or {}).get("id")), None)
    partes = (({"entorno", "elemento", "agenda", "tareas", "notas"}, lambda: _lugares(f)), ({"agenda"}, _eventos), ({"tareas"}, _tareas),
              ({"notas"}, lambda: _notas(actual)), ({"misiones"}, _misiones), ({"entorno"}, lambda: _sugerencias(f, actual)), ({"archivos"}, _descargas))
    out = []
    for suyas, hacer in partes:
        if areas is not None and not suyas & areas:
            continue
        try:
            out.append(hacer())
        except (OSError, ValueError, KeyError, TypeError):      # un archivo dañado no deja sin respuesta
            continue
    return [x for x in out if x]
