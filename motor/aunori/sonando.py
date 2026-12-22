# SPDX-License-Identifier: GPL-3.0-or-later
"""Lo que suena mientras el asistente escucha o habla (13 §10.2): se pausa y luego sigue.

Solo se pausa lo que estaba sonando, y solo eso se reanuda: lo que la persona ya tenía en pausa se queda así.
También dice si lo que suena sale por audífonos: entonces el micrófono no lo oye (13 §10.5).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from typing import Any, Callable


def _playerctl(*args: str) -> str:
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1" or not shutil.which("playerctl"):
        return ""
    try:
        return subprocess.run(["playerctl", *args], capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def estados(pedir: Callable[..., str] | None = None) -> dict[str, str]:
    """Cada reproductor y cómo está: Playing, Paused o Stopped."""
    lineas = (pedir or _playerctl)("-a", "status", "--format", "{{playerInstance}}\t{{status}}").splitlines()
    return dict(x.split("\t", 1) for x in lineas if "\t" in x)


MANDOS = {"alternar": "play-pause", "sigue": "play", "siguiente": "next", "anterior": "previous"}


def mandar(orden: str, pedir: Callable[..., str] | None = None) -> bool:
    """A quien suena; si nadie, al que está en pausa. «pausa» calla a todos. (playerctl a secas toma al primero de su
    lista, suene o no: con un video en pausa y música, «alternar» ponía el video.) False si no hay a quién."""
    pedir = pedir or _playerctl
    est = estados(pedir)
    if not est:
        return False
    if orden == "pausa":
        for q in [q for q, e in est.items() if e == "Playing"]:
            pedir("-p", q, "pause")
        return True
    quien = next((q for como in ("Playing", "Paused") for q, e in est.items() if e == como), next(iter(est)))
    pedir("-p", quien, MANDOS[orden])
    return True


_PAUSADOS: list[str] = []         # lo que se pausó para escuchar: para la persona, sigue siendo lo que suena


def pausar() -> list[str]:
    """Pausa todo lo que suena y dice qué fue, para reanudarlo."""
    quienes = [q for q, e in estados().items() if e == "Playing"]
    for q in quienes:
        _playerctl("-p", q, "pause")
    _PAUSADOS[:] = [q for q in _PAUSADOS if q not in quienes] + quienes
    return quienes


def que_suena() -> str:
    """«Canción — Artista (Álbum)» de lo que está sonando, o de lo que se pausó para escuchar a la persona; o «»."""
    sal = []
    for l in _playerctl("-a", "metadata", "--format", "{{playerInstance}}\t{{status}}\t{{title}}\t{{artist}}\t{{album}}").splitlines():
        q, estado, titulo, artista, album = ([x.strip() for x in l.split("\t")] + [""] * 5)[:5]
        if titulo and (estado == "Playing" or estado == "Paused" and q in _PAUSADOS):
            sal.append(titulo[:120] + (f" — {artista[:80]}" if artista else "") + (f" ({album[:80]})" if album and album != titulo else ""))
    return "; ".join(dict.fromkeys(sal))


def reanudar(quienes: list[str]) -> None:
    """Sigue lo que se pausó, si aún está en pausa y no se cerró."""
    ahora = estados() if quienes else {}
    for q in quienes:
        if ahora.get(q) == "Paused":
            _playerctl("-p", q, "play")
    _PAUSADOS[:] = [q for q in _PAUSADOS if q not in quienes]


# ── Por dónde sale (13 §10.5) ────────────────────────────────────────────────────────────
OREJA = {"headphones", "headset", "earpiece", "handset"}            # tipos de puerto que van en los oídos
AL_AIRE = {"speaker", "hdmi", "tv", "line", "spdif", "handsfree", "car", "hifi", "portable"}
NOMBRES = re.compile(r"ear ?pods|air ?pods|ear ?buds|\bbuds\b|head ?(phone|set)|earphone|aud[ií]fono|auricular|cuffie|\bfones?\b|наушник", re.I)


def es_audifono(salida: dict[str, Any]) -> bool:
    """¿Esta salida de audio va en los oídos? Lo dice su puerto; si no, la forma del aparato; si no, su nombre."""
    p = salida.get("properties") or {}
    puerto = next((x for x in salida.get("ports") or [] if x.get("name") == salida.get("active_port")), {})
    for dice in (str(puerto.get("type") or "").lower(), str(p.get("device.form_factor") or "").lower().rstrip("s")):
        if dice in OREJA or dice + "s" in OREJA:
            return True
        if dice in AL_AIRE:
            return False
    return bool(NOMBRES.search(" ".join(str(x or "") for x in (salida.get("description"), p.get("device.product.name"), p.get("device.description")))))


def _salidas() -> tuple[list[dict[str, Any]], str]:
    """Las salidas de audio y cuál está elegida. En inglés: en otros idiomas pactl escribe «0,00» y rompe su JSON."""
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1" or not shutil.which("pactl"):
        return [], ""
    en = {**os.environ, "LC_ALL": "C.UTF-8"}
    pedir = lambda *a: subprocess.run(["pactl", *a], capture_output=True, text=True, errors="replace", timeout=2, env=en).stdout  # noqa: E731
    try:
        return json.loads(pedir("-f", "json", "list", "sinks") or "[]"), pedir("get-default-sink").strip()
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return [], ""


def muda(salidas: list[dict[str, Any]] | None = None, normal: str = "") -> bool:
    """¿Lo que se diga no se va a oír, porque la salida elegida está silenciada o en 0? Si no se sabe, no."""
    if salidas is None:
        salidas, normal = _salidas()
    s = next((x for x in salidas if x.get("name") == normal), None)
    if s is None:
        return False
    canales = [c.get("value", 65536) for c in (s.get("volume") or {}).values() if isinstance(c, dict)]
    return bool(s.get("mute")) or bool(canales) and max(canales) < 65536 * 0.02


def con_audifonos(salidas: list[dict[str, Any]] | None = None, normal: str = "") -> bool:
    """¿Todo lo que suena ahora sale por audífonos? Si algo sale también por una bocina, o no se sabe, no."""
    if salidas is None:
        salidas, normal = _salidas()
    reales = [s for s in salidas if (s.get("properties") or {}).get("device.api")]      # un ecualizador es una salida de paso
    suenan = [s for s in reales if s.get("state") == "RUNNING" and not s.get("mute")] or [s for s in reales if s.get("name") == normal]
    return bool(suenan) and all(es_audifono(s) for s in suenan)
