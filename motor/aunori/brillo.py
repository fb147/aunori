# SPDX-License-Identifier: GPL-3.0-or-later
"""El brillo de cada pantalla (05 §4): el de la laptop, por el núcleo (brightnessctl); el de un monitor, por su propio
cable (DDC/CI, con ddcutil), si lo deja. El que no contesta se cambia con sus botones.

Buscar el canal de un monitor tarda medio segundo: se hace una vez y se recuerda mientras siga conectado el mismo
(por su EDID). Después, leer o cambiar son ~0.1 s; al arrastrar lo hace la interfaz (Brillo.qml) con el mismo canal.
Muchos contestan y no obedecen (por su modo de imagen, o con DDC/CI apagado en su menú): la primera vez se mueve 1 %, se
lee y se regresa. Solo se ofrece el que obedece; con los demás se dice qué revisar, y Ajustes lo vuelve a probar.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from . import idioma
from .base import ejecutar, escribir_json, runtime_dir, state_dir

DRM = Path("/sys/class/drm")
DDC = ["ddcutil", "--noverify", "--skip-ddc-checks"]


def _luz() -> int | None:
    """El de la laptop, de 0 a 100. Solo pantallas: sin «-c», en un equipo sin luz regulable brightnessctl elige lo
    primero que haya (el LED de Bloq Num)."""
    r = ejecutar(["brightnessctl", "-m", "-c", "backlight"], timeout=2)
    m = re.search(r",(\d+)%,", r.stdout or "")
    return int(m.group(1)) if r.returncode == 0 and m else None


def _conector(salida: str) -> Path | None:
    for d in sorted(DRM.glob(f"card*-{salida}")):
        try:
            if (d / "status").read_text().strip() == "connected":
                return d
        except OSError:
            continue
    return None


def _apuntes() -> dict[str, dict]:
    try:
        v = json.loads((runtime_dir() / "brillo.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def _apuntar(salida: str, dato: dict) -> None:
    escribir_json(runtime_dir() / "brillo.json", {**_apuntes(), salida: dato})


def _canal(d: Path) -> int | None:
    """El número de /dev/i2c-N de ese conector. DisplayPort lo tiene dentro y HDMI lo enlaza; NVIDIA no lo dice, y solo
    entonces se pregunta a ddcutil (recorre todos los canales y despertaría una gráfica dormida)."""
    dentro = next((x.name for x in sorted(d.glob("i2c-*"))), "") or ((d / "ddc").resolve().name if (d / "ddc").exists() else "")
    if m := re.fullmatch(r"i2c-(\d+)", dentro):
        return int(m[1])
    for bloque in re.split(r"\n\s*\n", ejecutar(["ddcutil", "detect", "--brief"], timeout=20).stdout or ""):
        if re.search(rf"DRM connector:\s+{re.escape(d.name)}\s*$", bloque, re.M) and (m := re.search(r"/dev/i2c-(\d+)", bloque)):
            return int(m[1])
    return None


def _preguntar(canal: int) -> tuple[int, int] | None:
    """(ahora, el más alto) según el monitor. Recién cambiado puede tardar en volver a contestar."""
    for i in range(4):
        if i:
            time.sleep(0.25)
        m = re.search(r"VCP 10 C (\d+) (\d+)", ejecutar([*DDC, "--bus", str(canal), "--brief", "getvcp", "10"], timeout=6).stdout or "")
        if m and int(m[2]) > 0:
            return int(m[1]), int(m[2])
    return None


def _mandar(canal: int, crudo: int) -> subprocess.CompletedProcess[str]:
    return ejecutar([*DDC, "--bus", str(canal), "setvcp", "10", str(crudo)], timeout=6)


def _obedece(canal: int, ahora: int, tope: int) -> bool:
    """Lo mueve apenas, mira si cambió y lo deja como estaba."""
    prueba = ahora - max(1, tope // 100) if ahora > tope / 2 else ahora + max(1, tope // 100)
    if _mandar(canal, prueba).returncode != 0:
        return False
    time.sleep(0.3)
    r = _preguntar(canal)
    _mandar(canal, ahora)
    return bool(r and r[0] != ahora)


def _probados() -> dict[str, bool]:
    """Por EDID, si obedece: se recuerda entre sesiones."""
    try:
        v = json.loads((state_dir() / "monitores.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def monitor(salida: str, leer: bool = True, probar: bool = False) -> dict[str, Any] | None:
    """{canal, tope, valor, obedece} de un monitor que contesta. Con leer=False, lo último que se supo; con probar=True, se
    vuelve a mirar si obedece (quizá ya lo cambiaron en su menú)."""
    d = _conector(salida)
    if not d or not shutil.which("ddcutil"):
        return None
    try:
        huella = hashlib.md5((d / "edid").read_bytes(), usedforsecurity=False).hexdigest()
    except OSError:
        return None
    sabido = _apuntes().get(salida) or {}
    suyo = sabido if sabido.get("huella") == huella else {}
    if not leer:
        return suyo or None
    try:
        canal = suyo.get("canal") or _canal(d)
        r = _preguntar(canal) if canal else None
    except (OSError, subprocess.TimeoutExpired):
        r = None
    if not r:
        return None
    obedece = _probados().get(huella)
    if obedece is None or probar and not obedece:
        obedece = _obedece(canal, *r)
        escribir_json(state_dir() / "monitores.json", {**_probados(), huella: obedece})
    dato = {"huella": huella, "canal": canal, "tope": r[1], "valor": round(r[0] * 100 / r[1]), "obedece": obedece}
    if dato != suyo:
        _apuntar(salida, dato)
    return dato


def todas(leer: bool = True, probar: bool = False, tercos: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Las encendidas cuyo brillo se puede cambiar: {pantalla, nombre, foco, valor, canal, tope} (canal None: la de la laptop).
    En «tercos» quedan los monitores que contestan pero no se dejan."""
    from . import dispositivos
    hay = [p for p in dispositivos.pantallas() if not p["apagada"]]
    luz = _luz()
    con_interna = any(p["interna"] for p in hay)
    out = []
    for p in hay:
        x = {"pantalla": p["id"], "nombre": p["nombre"], "foco": p["foco"]}
        m = None if p["interna"] else monitor(p["id"], leer, probar)
        if m and not m.get("obedece"):
            if tercos is not None:
                tercos.append({"pantalla": p["id"], "nombre": p["nombre"]})
        elif m:
            out.append({**x, "valor": m["valor"], "canal": m["canal"], "tope": m["tope"]})
        elif luz is not None and (p["interna"] or not con_interna and p is hay[0]):      # en una todo en uno no se llama «eDP»
            out.append({**x, "valor": luz, "canal": None, "tope": 100})
    if not out and luz is not None and not dispositivos.pantallas():      # el escritorio no contesta: queda la de la laptop
        out.append({"pantalla": "", "nombre": idioma.t("Laptop"), "foco": True, "valor": luz, "canal": None, "tope": 100})
    return out


def cual(dicho: str = "") -> dict[str, Any]:
    """La que se nombró; sin nombrarla, la que tiene el foco o, si esa no se deja, la de la laptop."""
    from . import dispositivos
    if dicho.strip():
        p = dispositivos.pantalla(dicho)
        tercos: list[dict[str, Any]] = []
        x = next((x for x in todas(tercos=tercos) if x["pantalla"] == p["id"]), None)
        if not x and any(y["pantalla"] == p["id"] for y in tercos):
            raise ValueError(idioma.t("{nombre} contesta, pero no deja cambiar su brillo: revisa en su menú si DDC/CI está encendido y si el modo de imagen lo bloquea.", nombre=p["nombre"]))
        if not x:
            raise ValueError(idioma.t("El brillo de {nombre} se cambia con sus propios botones.", nombre=p["nombre"]))
        return x
    hay = todas()
    x = next((x for x in hay if x["foco"]), None) or next((x for x in hay if x["canal"] is None), None)
    if not x:
        raise ValueError(idioma.t("esta pantalla no se regula desde aquí; usa sus propios botones"))
    return x


def leer(salida: str) -> int:
    m = None if not salida else monitor(salida)
    v = m["valor"] if m else _luz()
    if v is None:
        raise RuntimeError(idioma.t("esta pantalla no se regula desde aquí; usa sus propios botones"))
    return v


def poner(salida: str, v: int) -> subprocess.CompletedProcess[str]:
    """«salida» vacía: la de la laptop."""
    m = None if not salida else monitor(salida, leer=False) or monitor(salida)
    if not m:
        return ejecutar(["brightnessctl", "-q", "-c", "backlight", "set", f"{v}%"], timeout=2)
    r = _mandar(m["canal"], max(1, round(v * m["tope"] / 100)))
    if r.returncode == 0:
        _apuntar(salida, {**m, "valor": v})
    return r
