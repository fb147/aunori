# SPDX-License-Identifier: GPL-3.0-or-later
"""Detección de hardware (10 §4): escribe ~/.config/aunori/hardware.json.

La corre el instalador y la vuelve a correr `aunori-sesion` al arrancar. Solo lee
/sys, /proc y las órdenes de consulta del sistema; no cambia nada del equipo.
Las pantallas van aparte, en pantallas.json (`aunori pantalla detectar`).
"""

from __future__ import annotations

import importlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from . import idioma
from .base import Resultado, ahora_iso, ejecutar, hay_nvidia, ruta_repo, xdg_dir

VERSION = 1
SYS = Path("/sys")


def ruta_hardware() -> Path:
    return xdg_dir("XDG_CONFIG_HOME", ".config") / "aunori" / "hardware.json"


def cargar_hardware() -> dict[str, Any]:
    try:
        d = json.loads(ruta_hardware().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _leer(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _gpus() -> list[dict[str, str]]:
    """lspci -nnk: clase VGA o 3D y el controlador en uso."""
    gpus: list[dict[str, str]] = []
    if not shutil.which("lspci"):
        return gpus
    r = ejecutar(["lspci", "-nnk"], timeout=5.0)
    actual: dict[str, str] | None = None
    for linea in r.stdout.splitlines():
        if linea and not linea[0].isspace():
            actual = None
            m = re.match(r"^(\S+)\s+(VGA compatible controller|3D controller|Display controller)\s+\[[0-9a-f]{4}\]:\s+(.*)$", linea)
            if m:
                desc = m.group(3)
                fab = "nvidia" if "NVIDIA" in desc else "amd" if re.search(r"AMD|ATI", desc) else "intel" if "Intel" in desc else "otra"
                actual = {"pci": m.group(1), "fabricante": fab, "nombre": desc, "controlador": ""}
                gpus.append(actual)
        elif actual is not None:
            m = re.match(r"^\s+Kernel driver in use:\s+(\S+)", linea)
            if m:
                actual["controlador"] = m.group(1)
    return gpus


def _portatil() -> dict[str, Any]:
    baterias = sorted(p.name for p in (SYS / "class" / "power_supply").glob("BAT*"))
    tapas = sorted(p.name for p in Path("/proc/acpi/button/lid").glob("*")) if Path("/proc/acpi/button/lid").is_dir() else []
    return {"es_portatil": bool(baterias), "baterias": baterias, "tapa": tapas[0] if tapas else ""}


def _retroiluminacion() -> dict[str, list[str]]:
    return {
        "pantalla": sorted(p.name for p in (SYS / "class" / "backlight").glob("*")),
        "teclado": sorted(p.name for p in (SYS / "class" / "leds").glob("*kbd_backlight*")),
    }


def _localectl() -> dict[str, str]:
    """localectl status: distribución del teclado e idioma del sistema."""
    datos: dict[str, str] = {}
    if not shutil.which("localectl"):
        return datos
    try:
        r = subprocess.run(["localectl", "status"], capture_output=True, text=True, timeout=5.0,
                           env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError):
        return datos
    for linea in r.stdout.splitlines():
        if ":" not in linea:
            continue
        clave, valor = (s.strip() for s in linea.split(":", 1))
        datos[clave] = valor
    return datos


def _teclado(loc: dict[str, str]) -> dict[str, str]:
    return {
        "layout": loc.get("X11 Layout", ""),
        "variante": loc.get("X11 Variant", ""),
        "modelo": loc.get("X11 Model", ""),
        "opciones": loc.get("X11 Options", ""),
    }


def _idioma(loc: dict[str, str]) -> str:
    m = re.search(r"\bLANG=(\S+)", loc.get("System Locale", ""))
    return m.group(1) if m else os.environ.get("LANG", "")


def _zona_horaria() -> str:
    if shutil.which("timedatectl"):
        r = ejecutar(["timedatectl", "show", "-p", "Timezone", "--value"], timeout=5.0)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    try:
        return str(Path("/etc/localtime").resolve()).split("/zoneinfo/", 1)[1]
    except (OSError, IndexError):
        return ""


def _touchpad() -> bool | None:
    """hyprctl devices -j, solo dentro de la sesión; fuera de ella queda sin saber (None)."""
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") or not shutil.which("hyprctl"):
        return None
    r = ejecutar(["hyprctl", "devices", "-j"], timeout=3.0)
    try:
        ratones = json.loads(r.stdout).get("mice", [])
    except ValueError:
        return None
    return any(x in str(m.get("name", "")).lower() for m in ratones for x in ("touchpad", "trackpad", "glidepoint", "bcm5974"))   # como 02-entrada.lua


def _teclado_rgb() -> dict[str, Any]:
    """Teclado RGB que sigue al tema (tema/teclado_rgb.py): si lo hay y si hay permiso para escribirle."""
    try:
        sys.dont_write_bytecode = True
        d = str(ruta_repo() / "tema")
        if d not in sys.path:
            sys.path.insert(0, d)
        return dict(importlib.import_module("teclado_rgb").estado())
    except Exception:  # noqa: BLE001 — sin el generador o sin /sys: como si no hubiera
        return {"hay": False, "tipo": "", "acceso": False}


def _memoria_gb() -> float:
    for linea in _leer(Path("/proc/meminfo")).splitlines():
        if linea.startswith("MemTotal:"):
            return round(int(linea.split()[1]) / 1048576, 1)
    return 0.0


def es_modesto(memoria_gb: float, hilos: int) -> bool:
    """Equipo modesto (03 §6.6): menos de 6 GB de memoria o 4 hilos o menos. Ahí Aunori empieza en
    Modo lite (sin animaciones ni efectos); se puede apagar en Ajustes › Apariencia."""
    return (0 < memoria_gb < 6) or (0 < hilos <= 4)


def _modo_lite_de_fabrica(modesto: bool) -> bool:
    """La primera vez que se ve el equipo (sin «lite» en ajustes.json), un equipo modesto lo
    empieza encendido. Después manda lo que se elija en Ajustes."""
    if not modesto:
        return False
    from . import datos
    a, _ = datos.cargar("ajustes")
    ap = a.setdefault("apariencia", {})
    if "lite" in ap:
        return False
    ap["lite"] = True
    datos.guardar("ajustes", a)
    return True


def detectar() -> dict[str, Any]:
    """Escribe hardware.json. Un dato que no se pudo leer conserva el que ya había."""
    anterior = cargar_hardware()
    loc = _localectl()
    teclado = _teclado(loc)
    if not teclado["layout"] and isinstance(anterior.get("teclado"), dict):
        teclado = anterior["teclado"]
    touchpad = _touchpad()
    if touchpad is None:
        touchpad = anterior.get("touchpad")
    d = {
        "version": VERSION,
        "detectado": ahora_iso(),
        "gpus": _gpus(),
        "nvidia": hay_nvidia(),
        "portatil": _portatil(),
        "retroiluminacion": _retroiluminacion(),
        "teclado": teclado,
        "teclado_rgb": _teclado_rgb(),
        "touchpad": touchpad,
        "fabricante": {
            "sys_vendor": _leer(SYS / "class" / "dmi" / "id" / "sys_vendor"),
            "product_name": _leer(SYS / "class" / "dmi" / "id" / "product_name"),
        },
        "zona_horaria": _zona_horaria() or str(anterior.get("zona_horaria", "")),
        "idioma": _idioma(loc) or str(anterior.get("idioma", "")),
        "memoria_gb": _memoria_gb(),
        "hilos": os.cpu_count() or 0,
    }
    d["modesto"] = es_modesto(d["memoria_gb"], d["hilos"])
    p = ruta_hardware()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    try:
        d["modo_lite_puesto"] = _modo_lite_de_fabrica(d["modesto"])
    except Exception:  # noqa: BLE001 — sin ajustes todavía: lo decide la próxima detección
        d["modo_lite_puesto"] = False
    return d


def despachar(args: list[str], origen: str) -> Resultado:
    sub = args[0] if args else "ver"
    if sub == "detectar":
        d = detectar()
        gpu = ", ".join(idioma.t("otra") if g["fabricante"] == "otra" else g["fabricante"] for g in d["gpus"]) or idioma.t("sin GPU detectada")
        tipo = idioma.t("portátil") if d["portatil"]["es_portatil"] else idioma.t("equipo de escritorio")
        texto = idioma.t("Hardware detectado: GPU {gpu}; {tipo}; teclado {teclado}.",
                         gpu=gpu, tipo=tipo, teclado=d["teclado"].get("layout") or idioma.t("sin dato"))
        if d.get("modo_lite_puesto"):
            texto += " " + idioma.t("Equipo modesto: Modo lite encendido (se apaga en Ajustes › Apariencia).")
        return Resultado(True, texto, d)
    if sub == "ver":
        d = cargar_hardware()
        if not d:
            return Resultado(False, idioma.t("Aún no hay hardware.json: corre «aunori hardware detectar»."))
        return Resultado(True, idioma.t("hardware.json del {fecha}.", fecha=d.get("detectado", "?")), d)
    return Resultado(False, idioma.t("Uso: aunori hardware <detectar|ver>"))
