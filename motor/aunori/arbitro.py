# SPDX-License-Identifier: GPL-3.0-or-later
"""El árbitro de energía (08 §3.2): un solo lugar decide el perfil, con esta prioridad:

  1. Seguridad térmica: CPU ≥ 95 °C o GPU ≥ 87 °C → baja a Equilibrado (o a Ahorro si ya lo era).
  2. Elección manual o juego activo: gana el más reciente.
  3. Entorno: su perfil de techo (reglas.perfil de entornos.json, 06 §2).
  4. Fuente: con batería, Ahorro; enchufado, Equilibrado.

Lo corre aunori-sesion cada 10 s (paso()). Deja el resultado y su motivo en
$XDG_RUNTIME_DIR/aunori/energia.json («Rendimiento: lo pidió Steam», «Ahorro: batería al 18 %»)
y guarda lo manual y el juego en $XDG_STATE_HOME/aunori/arbitro.json. «Juego» es el perfil
Rendimiento con la GPU al máximo, visible solo con un juego abierto (08 §11). No toca No molestar:
los avisos y recordatorios llegan aunque estés jugando (el juego va a pantalla completa y el banner va encima).

Batería (08 §3.3): aviso al 20 % con «Perfil Ahorro», crítico al 10 %; hibernar al 5 % lo hace
UPower (módulo «reposo»). Con 20 % o menos y sin cargador, los efectos van a «ninguno».
"""

from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import time
import subprocess
from pathlib import Path
from typing import Any

from . import idioma
from .base import ejecutar, escribir_json, runtime_dir, state_dir

LIMITE_CPU = 95.0
LIMITE_GPU = 87.0
NOMBRES = {"ahorro": "Ahorro", "equilibrado": "Equilibrado", "rendimiento": "Rendimiento", "juego": "Juego"}
RE_JUEGO = re.compile(r"^(steam_app_\d+|gamescope|minecraft.*|retroarch|heroic.*game|lutris-game.*)$", re.I)


def _ruta() -> Path:
    return state_dir() / "arbitro.json"


def memoria() -> dict[str, Any]:
    try:
        return json.loads(_ruta().read_text())
    except (OSError, ValueError):
        return {}


def _guardar(m: dict[str, Any]) -> None:
    escribir_json(_ruta(), m)


def _ahora() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def elegir_manual(perfil: str | None) -> None:
    """Lo llama «aunori energia perfil»: la persona eligió (None = Automático)."""
    m = memoria()
    m["manual"] = {"perfil": perfil, "hora": _ahora()} if perfil else None
    _guardar(m)


# ── Lecturas del equipo ──────────────────────────────────────────────────────────────────

def temp_cpu() -> float | None:
    for h in Path("/sys/class/hwmon").glob("hwmon*"):
        try:
            if (h / "name").read_text().strip() in ("k10temp", "coretemp", "zenpower"):
                vals = [int(f.read_text()) / 1000 for f in h.glob("temp*_input")]
                return max(vals) if vals else None
        except (OSError, ValueError):
            continue
    return None


_GPU: dict[str, Any] = {"t": 0.0, "v": None}


def _gpu_dormida() -> bool:
    """La NVIDIA en reposo (runtime PM): preguntarle la despertaría y gastaría batería."""
    for d in Path("/sys/bus/pci/devices").glob("*"):
        try:
            if (d / "vendor").read_text().strip() == "0x10de" and (d / "class").read_text().startswith("0x03"):
                return (d / "power" / "runtime_status").read_text().strip() == "suspended"
        except OSError:
            continue
    return False


def _temp_gpu_hwmon() -> float | None:
    """Temperatura de GPU AMD/Radeon vía sysfs hwmon."""
    mejor: float | None = None
    for h in Path("/sys/class/hwmon").glob("hwmon*"):
        try:
            if (h / "name").read_text().strip() not in ("amdgpu", "radeon"):
                continue
            vals = [int(f.read_text()) / 1000 for f in h.glob("temp*_input")]
            if vals:
                t = max(vals)
                mejor = t if mejor is None else max(mejor, t)
        except (OSError, ValueError):
            continue
    return mejor


def temp_gpu() -> float | None:
    amd = _temp_gpu_hwmon()
    if not shutil.which("nvidia-smi") or _gpu_dormida():
        return amd
    if time.monotonic() - _GPU["t"] < 30:   # nvidia-smi cuesta; la temperatura no cambia tan rápido
        nv = _GPU["v"]
    else:
        _GPU["t"] = time.monotonic()
        _GPU["v"] = _temp_gpu()
        nv = _GPU["v"]
    vals = [t for t in (nv, amd) if t is not None]
    return max(vals) if vals else None


def _temp_gpu() -> float | None:
    try:
        r = ejecutar(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"], timeout=3)
        return float(r.stdout.split()[0]) if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return None


def bateria() -> dict[str, Any] | None:
    for b in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        try:
            return {"carga": int((b / "capacity").read_text()), "con_bateria": (b / "status").read_text().strip() == "Discharging"}
        except (OSError, ValueError):
            continue
    return None


# Por título: un juego nativo de Linux tiene su propia clase («hollow_knight.x86_64»), que la
# expresión de arriba no conoce; su título sí es el nombre del juego instalado. Nunca cuentan los navegadores,
# las terminales ni los editores («Hollow Knight Wiki — Zen» no es el juego). Los nombres se guardan 5 min.
RE_NO_JUEGO = re.compile(r"^(org\.kde\.)?(zen|firefox|librewolf|chromium|google-chrome|brave-browser|vivaldi[-a-z]*|opera|"
                         r"microsoft-edge[-a-z]*|kitty|alacritty|foot|konsole|org\.wezfurlong\.wezterm|com\.mitchellh\.ghostty|"
                         r"code|code-oss|cursor|zed|dev\.zed\.zed|dolphin|okular|kate|obsidian|"
                         r"vlc|mpv|spotify|celluloid|io\.github\.celluloid_player\.celluloid|"
                         r"org\.telegram\.desktop|discord|vesktop|org\.quickshell|steam)$", re.I)
_NOMBRES: dict[str, Any] = {"hora": 0.0, "lista": []}


def _plano(t: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFD", t or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def _nombres_de_juegos() -> list[str]:
    if time.monotonic() - _NOMBRES["hora"] > 300:
        try:
            from . import juegos
            _NOMBRES["lista"] = [n for n in (_plano(j.get("nombre", "")) for j in juegos.listar()) if len(n) >= 4]
        except Exception:  # noqa: BLE001 — sin bibliotecas legibles: solo por la clase
            _NOMBRES["lista"] = []
        _NOMBRES["hora"] = time.monotonic()
    return _NOMBRES["lista"]


def es_juego(clase: str, titulo: str) -> bool:
    if RE_JUEGO.match(clase or ""):
        return True
    if RE_NO_JUEGO.match(clase or ""):
        return False
    t = _plano(titulo)
    return len(t) >= 4 and any(t == n or t.startswith(n + " ") for n in _nombres_de_juegos())


def juego() -> str:
    """El juego abierto (por la clase de su ventana o, si no, por su título), o «»."""
    try:
        r = ejecutar(["hyprctl", "clients", "-j"], timeout=3)
        for c in json.loads(r.stdout or "[]"):
            clase = c.get("class") or c.get("initialClass") or ""
            if es_juego(clase, c.get("title") or ""):
                return c.get("title") or clase
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return ""


# Sin regla («») deja decidir a la fuente: pide más que «ahorro» y menos que lo demás
_EXIGENCIA = {"ahorro": 1, "": 2, "equilibrado": 3, "rendimiento": 4, "juego": 5}


def _entornos_a_la_vista() -> list[int]:
    """Los entornos que muestran las pantallas (cada una tiene el suyo)."""
    try:
        d = json.loads((runtime_dir() / "escritorios.json").read_text(encoding="utf-8"))
        ns = [int(p["entorno"]) for p in d.get("pantallas") or [] if p.get("entorno") is not None]
        if ns:
            return ns
    except (OSError, ValueError, TypeError, KeyError):
        pass
    try:
        return [int((state_dir() / "entorno").read_text().strip())]
    except (OSError, ValueError):
        return []


def techo_entorno() -> tuple[str, str]:
    """El perfil del entorno más exigente a la vista: jugar en una pantalla y escribir en
    la otra no deja el juego con el perfil de ahorro del entorno de trabajo."""
    from . import entornos
    try:
        por_numero = {x["numero"]: x for x in entornos.foto()["entornos"]["entornos"]}
    except Exception:  # noqa: BLE001 — sin datos: sin techo
        return "", ""
    vistos = [((e.get("reglas") or {}).get("perfil") or "", e["nombre"])
              for e in (por_numero.get(n) for n in _entornos_a_la_vista()) if e]
    return max(vistos, key=lambda v: _EXIGENCIA.get(v[0], 2), default=("", ""))


# ── La decisión (pura: se prueba sin equipo) ─────────────────────────────────────────────

def decidir(m: dict[str, Any], *, cpu: float | None, gpu: float | None, bat: dict[str, Any] | None,
            juego_abierto: str, techo: str, entorno: str) -> tuple[str, str]:
    manual = m.get("manual") or None
    jg = m.get("juego") or None
    # 2. manual o juego: el más reciente
    pedido, motivo = None, ""
    if juego_abierto and jg and (not manual or jg["hora"] >= manual["hora"]):
        pedido, motivo = "juego", idioma.t("lo pidió {juego}", juego=juego_abierto)
    elif manual:
        pedido, motivo = manual["perfil"], idioma.t("lo elegiste tú")
    elif techo:   # 3. entorno
        pedido, motivo = techo, idioma.t("entorno {entorno}", entorno=entorno)
    else:         # 4. fuente
        if bat and bat["con_bateria"]:
            pedido, motivo = "ahorro", idioma.t("con batería al {carga} %", carga=bat["carga"])
        else:
            pedido, motivo = "equilibrado", idioma.t("enchufado") if bat else idioma.t("automático")
    # 1. seguridad térmica, por encima de todo
    caliente = (cpu is not None and cpu >= LIMITE_CPU) or (gpu is not None and gpu >= LIMITE_GPU)
    if caliente:
        cual = (idioma.t("la CPU llegó a {t} °C", t=f"{cpu:.0f}") if cpu is not None and cpu >= LIMITE_CPU
                else idioma.t("la GPU llegó a {t} °C", t=f"{gpu:.0f}"))
        if pedido in ("rendimiento", "juego"):
            return "equilibrado", cual
        if pedido == "equilibrado":
            return "ahorro", cual
    return pedido, motivo


def _powerprofile(perfil: str) -> str:
    return {"ahorro": "power-saver", "equilibrado": "balanced", "rendimiento": "performance", "juego": "performance"}[perfil]


def _aviso(titulo: str, cuerpo: str, urgencia: str = "normal", accion: str = "") -> None:
    cmd = ["notify-send", "-a", "Aunori", "-u", urgencia, "-i", "battery-low", titulo, cuerpo]
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


_PERFIL: dict[str, Any] = {"puesto": "", "t": 0.0}


def paso() -> dict[str, Any]:
    """Una vuelta del árbitro: decide, aplica si cambió y escribe el motivo."""
    m = memoria()
    j = juego()
    antes_juego = bool(m.get("juego"))
    if j and not m.get("juego"):
        m["juego"] = {"app": j, "hora": _ahora()}
    elif not j and m.get("juego"):
        m["juego"] = None
    bat = bateria()
    techo, nombre_ent = techo_entorno()
    perfil, motivo = decidir(m, cpu=temp_cpu(), gpu=temp_gpu(), bat=bat, juego_abierto=j, techo=techo, entorno=nombre_ent)

    # Jugando, los avisos siguen llegando: el perfil Juego no toca No molestar. Si una versión anterior
    # lo encendió por un juego, se devuelve como estaba
    if m.get("nm_por_juego"):
        ejecutar(["aunori", "avisos", "no-molestar", "no", "--origen", "sesion"], timeout=10)
        m["nm_por_juego"] = False

    # Aplicar si powerprofilesctl dice otra cosa
    # (se pregunta al cambiar lo decidido y una vez por minuto; no en cada vuelta de 10 s)
    if shutil.which("powerprofilesctl") and (_PERFIL["puesto"] != _powerprofile(perfil) or time.monotonic() - _PERFIL["t"] >= 60):
        _PERFIL["t"] = time.monotonic()
        actual = ejecutar(["powerprofilesctl", "get"], timeout=3).stdout.strip()
        if actual and actual != _powerprofile(perfil):
            ejecutar(["powerprofilesctl", "set", _powerprofile(perfil)], timeout=5)
        _PERFIL["puesto"] = _powerprofile(perfil)

    # Batería: avisos una vez por bajada
    efectos_bajos = False
    if bat:
        efectos_bajos = bat["con_bateria"] and bat["carga"] <= 20
        nivel = 10 if bat["carga"] <= 10 else 20 if bat["carga"] <= 20 else 0
        if not bat["con_bateria"]:
            m["avisado"] = 0
        elif nivel and m.get("avisado", 0) != nivel and bat["con_bateria"]:
            if nivel == 20:
                _aviso(idioma.t("Batería al {carga} %", carga=bat["carga"]),
                       idioma.t("Conecta el cargador. Los efectos se apagan para durar más."))
            else:
                _aviso(idioma.t("Batería muy baja: {carga} %", carga=bat["carga"]),
                       idioma.t("Al 5 % el equipo hiberna para no perder nada."), "critical")
            m["avisado"] = nivel
    _guardar(m)
    nombre_p = idioma.t(NOMBRES[perfil])
    salida = {"perfil": perfil, "nombre": nombre_p, "motivo": motivo, "texto": f"{nombre_p}: {motivo}",
              "juego": j, "efectos_bajos": efectos_bajos, "manual": bool(m.get("manual")), "hora": _ahora()}
    escribir_json(runtime_dir() / "energia.json", salida)
    if j and not antes_juego:
        _aviso(idioma.t("Perfil Juego"),
               idioma.t("{juego}: toda la potencia hasta que lo cierres. Tus avisos siguen llegando.", juego=j))
    return salida
