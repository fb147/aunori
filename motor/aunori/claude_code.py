# SPDX-License-Identifier: GPL-3.0-or-later
"""Las respuestas de Claude Code en voz alta (13 §10.6).

Un gancho `Stop` en ~/.claude/settings.json llama a `aunori-asistente claude-code` cuando Claude Code
termina de responder. Aquí se decide si se dice (solo lo que responde en una terminal, nunca las
preguntas del propio asistente ni los encargos), se prepara el texto para oírse y se le pasa al servicio,
que lo dice con su voz. El gancho se agrega y se quita sin tocar lo demás del archivo.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import Any

from . import idioma
from .base import escribir_atomico, ruta_repo

MODOS = ("no", "siempre", "sin_verla")
MAXIMO = 500
# Las preguntas que Aunori le hace a `claude -p` (el cerebro, los encargos) llevan esta marca: su
# respuesta es un JSON para Aunori, no algo que decir.
MARCA_CEREBRO = "AUNORI_CEREBRO"


# ── El gancho en ~/.claude/settings.json ─────────────────────────────────────────────────

def ruta_settings() -> Path:
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(base).expanduser() if base else Path.home() / ".claude") / "settings.json"


def _orden() -> str:
    exe = shutil.which("aunori-asistente") or str(ruta_repo() / "motor" / "bin" / "aunori-asistente")
    return f"{shlex.quote(exe)} claude-code"


def _es_nuestro(h: Any) -> bool:
    c = str(h.get("command", "")) if isinstance(h, dict) else ""
    return "aunori-asistente" in c and c.rstrip().endswith(" claude-code")


def _leer_settings() -> dict[str, Any] | None:
    """El JSON de settings.json ({} si no existe). Si no es un JSON válido, lanza: no se toca."""
    p = ruta_settings()
    if not p.is_file():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8") or "{}")
    except ValueError:
        raise ValueError(idioma.t("{archivo} no es un JSON válido: no lo toqué.", archivo="~/.claude/settings.json")) from None
    if not isinstance(d, dict):
        raise ValueError(idioma.t("{archivo} no es un JSON válido: no lo toqué.", archivo="~/.claude/settings.json"))
    return d


def gancho_puesto() -> bool:
    try:
        d = _leer_settings() or {}
    except ValueError:
        return False
    stop = ((d.get("hooks") or {}).get("Stop") or []) if isinstance(d.get("hooks"), dict) else []
    return any(_es_nuestro(h) for g in stop if isinstance(g, dict) for h in (g.get("hooks") or []))


def poner_gancho(si: bool) -> None:
    """Agrega (o quita) el gancho de Aunori; lo demás del archivo queda igual."""
    d = _leer_settings()
    if d is None:
        if not si:
            return
        d = {}
    hooks = d.get("hooks") if isinstance(d.get("hooks"), dict) else {}
    stop = [g for g in (hooks.get("Stop") or []) if isinstance(g, dict)]
    for g in stop:
        g["hooks"] = [h for h in (g.get("hooks") or []) if not _es_nuestro(h)]
    stop = [g for g in stop if g.get("hooks")]
    if si:
        stop.append({"hooks": [{"type": "command", "command": _orden(), "timeout": 10}]})
    if stop:
        hooks["Stop"] = stop
    else:
        hooks.pop("Stop", None)
    if hooks:
        d["hooks"] = hooks
    else:
        d.pop("hooks", None)
    p = ruta_settings()
    p.parent.mkdir(parents=True, exist_ok=True)
    escribir_atomico(p, json.dumps(d, ensure_ascii=False, indent=2) + "\n")


# ── El texto, preparado para oírse ───────────────────────────────────────────────────────

# una ruta: empieza en ~/ o /, o termina en un archivo con extensión («y/o» no es ruta); se dice solo su archivo
_RUTA = re.compile(r"(?<![\w/~])(?:~/|\.{1,2}/|/)?(?:[\w.\-]+/)+([\w\-]+\.\w{1,6}|[\w.\-]+)(?::\d+(?::\d+)?)?(?![\w/])")


def _ruta_corta(m: re.Match[str]) -> str:
    todo, archivo = m.group(0), m.group(1)
    return archivo if todo.startswith(("~/", "/", "./", "../")) or re.search(r"\.\w{1,6}$", archivo) else todo


def para_oir(texto: str, maximo: int = MAXIMO) -> str:
    """Sin código, tablas, enlaces ni rutas largas; de «maximo» letras a lo más, cortado en una frase."""
    t = re.sub(r"```.*?(```|$)", " ", texto, flags=re.S)                 # bloques de código
    lineas = []
    for ln in t.splitlines():
        s = ln.strip()
        if not s or s.startswith("|") or re.fullmatch(r"[-=*_|: ]{3,}", s):   # tablas y separadores
            continue
        s = re.sub(r"^#{1,6}\s+", "", s)                                     # títulos
        s = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", s)                          # viñetas
        if s and s[-1] not in ".:;!?…":
            s += "."
        lineas.append(s)
    t = " ".join(lineas)
    t = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", t)                        # [texto](enlace)
    t = re.sub(r"https?://\S+", "", t)
    t = _RUTA.sub(_ruta_corta, t)                                            # rutas: solo el archivo
    t = re.sub(r"`([^`]{1,30})`", r"\1", t)                                  # código corto: se lee
    t = re.sub(r"`[^`]*`", "", t)                                            # código largo: no
    t = re.sub(r"(\*\*|__|\*|_)(\S(?:.*?\S)?)\1", r"\2", t)                  # negritas y cursivas
    t = re.sub(r"\s+([.,;:!?])", r"\1", re.sub(r"\s+", " ", t)).strip()
    t = re.sub(r"([.:;!?])\.+", r"\1", t)
    if len(t) <= maximo:
        return t
    corte = max(t.rfind(x, 0, maximo) for x in (". ", "? ", "! ", ": "))
    corte = corte + 1 if corte > maximo // 3 else (t.rfind(" ", 0, maximo) if t.rfind(" ", 0, maximo) > 0 else maximo)
    return t[:corte].rstrip(" ,;") + " " + idioma.t("El resto está en la terminal.")


# ── El gancho, cuando Claude Code termina ────────────────────────────────────────────────

def _padres(pid: int) -> list[int]:
    out = []
    while pid > 1 and len(out) < 64:
        out.append(pid)
        try:
            stat = Path(f"/proc/{pid}/stat").read_text()
            pid = int(stat.rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return out


def ventana_de_proceso() -> dict[str, Any] | None:
    """La ventana (la terminal) de la que cuelga este proceso, o None si no cuelga de ninguna
    (un agente en segundo plano, un servicio, un script)."""
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") or os.environ.get("AUNORI_SIN_SISTEMA") == "1":
        return None
    try:
        r = subprocess.run(["hyprctl", "clients", "-j"], capture_output=True, text=True, timeout=2)
        por_pid = {int(c.get("pid", -1)): c for c in json.loads(r.stdout or "[]")}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    return next((por_pid[p] for p in _padres(os.getppid()) if p in por_pid), None)


def ventana_activa() -> str:
    try:
        r = subprocess.run(["hyprctl", "activewindow", "-j"], capture_output=True, text=True, timeout=2)
        return str(json.loads(r.stdout or "{}").get("address", ""))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return ""


def _ultimo_de(transcript: str) -> str:
    """Respaldo, si el gancho no trae el texto: la última respuesta del historial de la sesión."""
    try:
        lineas = Path(transcript).read_text(encoding="utf-8").splitlines()
    except (OSError, TypeError):
        return ""
    for ln in reversed(lineas[-200:]):
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        m = d.get("message") if isinstance(d, dict) else None
        if isinstance(m, dict) and m.get("role") == "assistant":
            partes = [c.get("text", "") for c in (m.get("content") or []) if isinstance(c, dict) and c.get("type") == "text"]
            if any(partes):
                return "\n".join(partes)
    return ""


def que_decir(entrada: str, modo: str) -> str:
    """Lo que se dice de una respuesta de Claude Code, o «» si no va."""
    if modo not in ("siempre", "sin_verla") or os.environ.get(MARCA_CEREBRO) == "1":
        return ""
    try:
        d = json.loads(entrada or "{}")
    except ValueError:
        return ""
    if not isinstance(d, dict) or d.get("hook_event_name", "Stop") != "Stop":
        return ""
    v = ventana_de_proceso()
    if v is None:                                   # no responde en una terminal: un agente o un script
        return ""
    if modo == "sin_verla" and v.get("address") and v.get("address") == ventana_activa():
        return ""
    msg = d.get("last_assistant_message") or _ultimo_de(d.get("transcript_path", ""))
    return para_oir(str(msg or ""))


def atender_gancho(entrada: str) -> int:
    """`aunori-asistente claude-code`: nunca frena a Claude Code ni le devuelve un error."""
    try:
        from . import asistente, asistente_servicio
        modo = str((asistente.ajustes().get("voz") or {}).get("claude_code", "no"))
        texto = que_decir(entrada, modo)
        if texto:
            asistente_servicio.enviar(["decir-de", "claude-code", texto], arrancar=False, espera=2.0)
    except Exception:  # noqa: BLE001 — un gancho que falla no debe molestar a Claude Code
        pass
    return 0
