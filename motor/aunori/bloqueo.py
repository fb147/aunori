# SPDX-License-Identifier: GPL-3.0-or-later
"""Datos de la pantalla de bloqueo (04 §6.3): una línea corta por dato, para las
etiquetas de hyprlock («cmd[update:…] aunori-bloqueo <dato>»). Nada sale de la sesión; si un dato
no está, se dice en positivo («Nada más por hoy») en vez de dejar un hueco."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from . import idioma
from .base import runtime_dir

CLIMA = {"despejado": "☀", "parcial": "☁", "nublado": "☁", "niebla": "☁", "llovizna": "☂", "lluvia": "☂", "nieve": "❄", "tormenta": "⚡"}
TECLADOS = {"Spanish (Latin American)": "Español (Latinoamérica)", "Spanish": "Español (España)",
            "English (US)": "Inglés (EE. UU.)", "English (US, intl., with dead keys)": "Inglés internacional",
            "English (UK)": "Inglés (Reino Unido)", "Portuguese (Brazil)": "Portugués (Brasil)", "French": "Francés",
            "German": "Alemán", "Italian": "Italiano", "Russian": "Ruso"}


def _corto(t: str, n: int) -> str:
    t = " ".join(t.split())
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def _correr(*orden: str) -> str:
    if not shutil.which(orden[0]):
        return ""
    try:
        return subprocess.run(orden, capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def clima() -> str:
    from .clima import nombre as nombre_de
    try:
        s = json.loads((runtime_dir() / "sesion.json").read_text())
    except (OSError, ValueError):
        return ""
    cual = s.get("cielo") or s.get("clima")
    if cual not in CLIMA:          # sin ciudad o sin dato no se inventa un cielo
        return ""
    ic, nombre = "☾" if cual == "despejado" and (s.get("noche") or 0) > 0.5 else CLIMA[cual], nombre_de(s)
    t_val = s.get("temperatura")
    return f"{ic}  {round(t_val)}° · {nombre}" if isinstance(t_val, (int, float)) else f"{ic}  {nombre}"


def proximo(ahora: dt.datetime | None = None) -> str:
    ahora = ahora or dt.datetime.now()
    try:
        from . import agenda
        d = agenda.dia([]).datos
    except Exception:   # la agenda nunca debe tumbar el bloqueo
        return idioma.t("Nada más por hoy")
    hm = ahora.strftime("%H:%M")
    todo = sorted(d.get("eventos", []) + d.get("clases", []), key=lambda e: e.get("hora") or "")
    sig = next((e for e in todo if (e.get("hora") or "") >= hm), None)
    return f"{sig['hora']} · {_corto(sig['titulo'], 24)}" if sig else idioma.t("Nada más por hoy")


def musica() -> str:
    for linea in _correr("playerctl", "-a", "metadata", "--format", "{{status}}\t{{title}}\t{{artist}}").splitlines():
        partes = linea.split("\t")
        if len(partes) == 3 and partes[0] == "Playing" and partes[1]:
            return "♪  " + _corto(partes[1] + (" — " + partes[2] if partes[2] else ""), 32)
    return "♪  " + idioma.t("Sin música")


def red() -> str:
    for linea in _correr("nmcli", "-t", "-f", "TYPE,STATE,CONNECTION", "device").splitlines():
        tipo, estado, con = (linea.split(":") + ["", "", ""])[:3]
        if estado == "connected" and tipo in ("wifi", "ethernet"):
            return ("Wi-Fi · " + _corto(con, 22)) if tipo == "wifi" else idioma.t("Cable")
    return idioma.t("Sin red")


def bateria() -> str:
    for b in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        try:
            c = int((b / "capacity").read_text())
            st = (b / "status").read_text().strip()
        except (OSError, ValueError):
            continue
        return idioma.t("{c} % · cargando", c=c) if st in ("Charging", "Full") else f"{c} %"
    return ""


def teclado() -> str:
    try:
        d = json.loads(_correr("hyprctl", "devices", "-j") or "{}")
        k = next((x for x in d.get("keyboards", []) if x.get("main")), None) or (d.get("keyboards") or [{}])[0]
        nombre = k.get("active_keymap", "")
        varias = "," in (k.get("layout") or "")
    except (ValueError, IndexError):
        return ""
    if not nombre:
        return ""
    etq = idioma.t(TECLADOS.get(nombre, nombre))
    return idioma.t("Teclado: {nombre} · Alt + Shift lo cambia", nombre=etq) if varias else idioma.t("Teclado: {nombre}", nombre=etq)


def usuario() -> str:
    n = _correr("sh", "-c", 'getent passwd "$USER" | cut -d: -f5 | cut -d, -f1') or os.environ.get("USER", "")
    n = n.split()[0] if n else ""
    return n[:1].upper() + n[1:].lower() if n else ""


def saludo(ahora: dt.datetime | None = None) -> str:
    ahora = ahora or dt.datetime.now()
    h = ahora.hour
    base = "Buenas noches" if (h < 5 or h >= 19) else ("Buenos días" if h < 12 else "Buenas tardes")
    n = usuario()
    return idioma.t(base + ", {nombre}", nombre=n) if n else idioma.t(base)


# distribuciones XKB por su código (Ajustes, el arranque y el bloqueo las nombran igual)
XKB = {"latam": "Español (Latinoamérica)", "es": "Español (España)", "us": "Inglés (EE. UU.)", "gb": "Inglés (Reino Unido)",
       "br": "Portugués (Brasil)", "pt": "Portugués", "fr": "Francés", "de": "Alemán", "it": "Italiano", "ru": "Ruso"}


def nombre_xkb(layout: str) -> str:
    primero = (layout or "us").split(",")[0]
    return idioma.t(XKB.get(primero, primero))


def fecha(ahora: dt.datetime | None = None) -> str:
    """«Lunes 7 de diciembre  ·  ☀  16°»: la fecha y, si se sabe, el clima corto, en una línea."""
    ahora = ahora or dt.datetime.now()
    f = idioma.fecha_larga(ahora)
    c = clima().split(" · ")[0].strip()
    return f + ("   ·   " + c if c else "")


# ── Un fondo que respira ────────────────────────────────────────────────────
# hyprlock no anima su fondo, pero lo recarga con fundido (reload_cmd + crossfade_time): se preparan
# CUADROS versiones del paisaje con la luz que sube y baja y el color que se corre muy despacio, y
# cada RITMO segundos se pide el siguiente. Una vuelta entera dura CUADROS × RITMO (≈ 1 min).
CUADROS, RITMO = 10, 6


def _cache() -> Path:
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "aunori"


def preparar_respira() -> bool:
    """Los cuadros, desde fondo-actual.png (lo guarda el shell). Se rehacen si el paisaje cambió."""
    import math
    try:
        from PIL import Image, ImageEnhance
    except ImportError:
        return False
    fondo, dir_ = _cache() / "fondo-actual.png", _cache() / "bloqueo"
    if not fondo.exists():
        return False
    ultimo = dir_ / f"respira-{CUADROS - 1}.jpg"
    if ultimo.exists() and ultimo.stat().st_mtime >= fondo.stat().st_mtime:
        return True
    dir_.mkdir(parents=True, exist_ok=True)
    base = Image.open(fondo).convert("RGB")
    base.thumbnail((1600, 1600))   # hyprlock lo desenfoca: no hace falta el tamaño completo
    h, s_, v = base.convert("HSV").split()
    for i in range(CUADROS):
        fase = 2 * math.pi * i / CUADROS
        corrido = int(round(7 * math.sin(fase)))             # el tono se corre ±10° (de 255)
        hh = h.point(lambda x, c=corrido: (x + c) % 256)
        im = Image.merge("HSV", (hh, s_, v)).convert("RGB")
        im = ImageEnhance.Brightness(im).enhance(1 + 0.07 * math.sin(fase + math.pi / 2))   # la respiración
        im = ImageEnhance.Color(im).enhance(1 + 0.10 * math.sin(fase))
        tmp = dir_ / f".respira-{i}.jpg"
        im.save(tmp, quality=88)
        tmp.replace(dir_ / f"respira-{i}.jpg")
    return True


def respira() -> str:
    """El cuadro que toca ahora (o el fondo quieto, si no hay cuadros)."""
    dir_ = _cache() / "bloqueo"
    i = int(time.time() // RITMO) % CUADROS
    f = dir_ / f"respira-{i}.jpg"
    if not preparar_respira() or not f.exists():
        return str(_cache() / "fondo-actual.png")
    return str(f)


DATOS = {"respira": respira, "fecha": fecha, "clima": clima, "proximo": proximo, "musica": musica, "red": red, "bateria": bateria, "teclado": teclado, "usuario": usuario, "saludo": saludo}


def main(argv: list[str]) -> int:
    f = DATOS.get(argv[0] if argv else "")
    if not f:
        print("Uso: aunori-bloqueo " + "|".join(DATOS))
        return 2
    try:
        print(f())
    except Exception:   # una etiqueta vacía, nunca una traza en el bloqueo
        print("")
    return 0
