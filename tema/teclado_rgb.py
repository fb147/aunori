#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Iluminación RGB del teclado sincronizada con el tema de Aunori.

Soporta teclados MSI MysticLight vía /dev/hidraw (incluyendo MS-1603 con máscara
ancha de 4 bytes) y LEDs multicolor estándar en /sys/class/leds/*kbd_backlight*.
Si el equipo no tiene teclado RGB compatible o faltan permisos udev, no falla.

Uso directo:
  python3 -IB tema/teclado_rgb.py [--brillo 12] [--color #rrggbb] [--forzar]
  python3 -IB tema/teclado_rgb.py --detectar   (JSON; sale con 0 si hay teclado compatible)

Los teclados MSI necesitan la regla udev del módulo «teclado-rgb» (./instalar --modulos teclado-rgb).
"""

from __future__ import annotations

import colorsys
import datetime as dt
import fcntl
import glob
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True

BRILLO_MINIMO = 10   # % por defecto: brillo suave mínimo donde el color del tema se distingue

# MSI MysticLight (hidraw, reportes de función de 64 bytes)
_VENDORS_MSI = ("1462", "0DB0")
_PIDS_MSI = {
    "1462:1562", "1462:1563", "1462:1564", "1462:1570", "1462:1572",
    "1462:1601", "1462:1603", "1462:1605",
    "0DB0:1605", "0DB0:1606", "0DB0:1801",
}
_MASCARA_ANCHA = {"1462:1603": 4}

_HIDIOCSFEATURE_64 = 0xC0404806
_HIDIOCGFEATURE_64 = 0xC0404807
_REP_LEER = 0x01
_REP_ESCRIBIR = 0x02
_CMD_ZONA = 0x01
_CMD_EFECTO = 0x02
_CMD_GUARDAR = 0xA0
_MODO_APAGADO = 0x00
_MODO_FIJO = 0x01


def _runtime_cache() -> Path:
    base = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp") / "aunori"
    return base / "teclado-rgb"


def _ruta_guardado() -> Path:
    """El último color grabado en la memoria del teclado (sobrevive a reinicios, como esa memoria)."""
    base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "aunori"
    return base / "teclado-rgb-guardado"


def _leer_marca(ruta: Path) -> str:
    try:
        return ruta.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _escribir_marca(ruta: Path, marca: str) -> None:
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(marca + "\n", encoding="utf-8")
    except OSError:
        pass


def _hex_rgb01(color_hex: str) -> tuple[float, float, float]:
    h = color_hex.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def color_a_rgb(color_hex: str, brillo: int = BRILLO_MINIMO) -> tuple[int, int, int]:
    """Escala un color #rrggbb al brillo pedido (0–100) manteniendo su matiz saturado en LEDs RGB."""
    brillo = max(0, min(100, int(brillo)))
    if brillo == 0:
        return (0, 0, 0)
    r, g, b = _hex_rgb01(color_hex)
    tono, sat, _ = colorsys.rgb_to_hsv(r, g, b)
    # Saturación pura para que en LEDs RGB a brillo bajo el color sea vivo y nunca se lave
    sat_led = 1.0 if sat > 0.08 else sat
    lr, lg, lb = colorsys.hsv_to_rgb(tono, sat_led, 1.0)
    # Compensación de LEDs SMD: verde y azul dominan al rojo a PWM bajo
    lr, lg, lb = lr * 1.0, lg * 0.58, lb * 0.72
    # Curva perceptual: a brillo 10 % da tope ~7 (tenue pero con suficiente resolución de color)
    tope = max(2, round(255 * ((brillo / 100.0) ** 1.56)))
    out = tuple(min(255, round(c * tope)) for c in (lr, lg, lb))
    if max(out) == 0:
        idx = (lr, lg, lb).index(max(lr, lg, lb))
        l = [0, 0, 0]
        l[idx] = 1
        return (l[0], l[1], l[2])
    return out


def detectar_msi() -> list[tuple[str, str]]:
    """Devuelve [(ruta_hidraw, 'VID:PID')] de controladores MSI MysticLight presentes."""
    hallados: list[tuple[str, str]] = []
    for ruta in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        try:
            uevent = Path(ruta, "device", "uevent").read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        ident, nombre = "", ""
        for linea in uevent.splitlines():
            if linea.startswith("HID_ID="):
                partes = linea.split("=", 1)[1].split(":")
                if len(partes) == 3:
                    ident = f"{partes[1][-4:].upper()}:{partes[2][-4:].upper()}"
            elif linea.startswith("HID_NAME="):
                nombre = linea.split("=", 1)[1].strip().upper()
        vid = ident.split(":")[0] if ":" in ident else ""
        es_mystic = vid in _VENDORS_MSI and "MYSTICLIGHT" in nombre.replace(" ", "")
        if not (es_mystic or ident in _PIDS_MSI):
            continue
        nodo = "/dev/" + os.path.basename(ruta)
        if os.path.exists(nodo):
            hallados.append((nodo, ident))
    return hallados


def estado() -> dict[str, object]:
    """¿Hay teclado RGB compatible y se puede escribir en él? (hardware.json y Ajustes › Teclado)."""
    devs = detectar_msi()
    if devs:
        return {"hay": True, "tipo": "msi", "acceso": os.access(devs[0][0], os.R_OK | os.W_OK)}
    for led in sorted(Path("/sys/class/leds").glob("*kbd_backlight*")):
        multi = led / "multi_intensity"
        if multi.is_file():
            return {"hay": True, "tipo": "sysfs", "acceso": os.access(multi, os.W_OK)}
    return {"hay": False, "tipo": "", "acceso": False}


def _enviar_paquete(fd: int, datos: bytes) -> None:
    buf = bytearray(datos.ljust(64, b"\x00")[:64])
    fcntl.ioctl(fd, _HIDIOCSFEATURE_64, buf)
    # Algunos firmwares esperan leer el reporte 1 de acuse; si no responde, se ignora
    try:
        ack = bytearray(64)
        ack[0] = _REP_LEER
        fcntl.ioctl(fd, _HIDIOCGFEATURE_64, ack)
    except OSError:
        pass


def _aplicar_msi(nodo: str, ident: str, rgb: tuple[int, int, int], guardar: bool) -> None:
    r, g, b = rgb
    n_bytes = _MASCARA_ANCHA.get(ident, 1)
    mascara = bytes([0xFF] * n_bytes)
    modo = _MODO_APAGADO if (r, g, b) == (0, 0, 0) else _MODO_FIJO

    efecto = bytearray(64)
    efecto[0], efecto[1], efecto[2] = _REP_ESCRIBIR, _CMD_EFECTO, modo
    efecto[3], efecto[4] = 100, 0        # ciclo de 1 s (100 centésimas)
    efecto[7], efecto[8] = 0x0F, 0x01    # constantes del protocolo MSI
    efecto[9] = 0x01
    efecto[10:14] = bytes([0, r, g, b])
    efecto[14:18] = bytes([100, r, g, b])

    fd = os.open(nodo, os.O_RDWR)
    try:
        _enviar_paquete(fd, bytes([_REP_ESCRIBIR, _CMD_ZONA]) + mascara)
        _enviar_paquete(fd, bytes(efecto))
        if guardar:
            _enviar_paquete(fd, bytes([_REP_ESCRIBIR, _CMD_GUARDAR]))
    finally:
        os.close(fd)


def _aplicar_sysfs(rgb: tuple[int, int, int], brillo: int) -> bool:
    """Respaldo para portátiles con LED multicolor estándar en /sys/class/leds/*kbd_backlight*."""
    aplicado = False
    for led in sorted(Path("/sys/class/leds").glob("*kbd_backlight*")):
        multi = led / "multi_intensity"
        br = led / "brightness"
        mx = led / "max_brightness"
        if not (multi.is_file() and br.is_file() and mx.is_file()):
            continue
        try:
            max_b = int(mx.read_text().strip())
            if brillo <= 0 or rgb == (0, 0, 0):
                br.write_text("0\n")
            else:
                multi.write_text(f"{rgb[0]} {rgb[1]} {rgb[2]}\n")
                br.write_text(f"{max(1, round(max_b * brillo / 100))}\n")
            aplicado = True
        except OSError:
            continue
    return aplicado


def aplicar_rgb(rgb: tuple[int, int, int], brillo: int = BRILLO_MINIMO,
                guardar: bool = False, forzar: bool = False) -> str:
    """Aplica un color RGB al teclado. Devuelve un resumen corto; nunca lanza error por hardware ausente."""
    marca = f"{rgb[0]},{rgb[1]},{rgb[2]}"
    cache = _runtime_cache()
    # La memoria del teclado aguanta un número limitado de escrituras: solo se graba si el color
    # cambió desde la última vez que se grabó (no en cada cambio de tema con el mismo color)
    guardar = guardar and _leer_marca(_ruta_guardado()) != marca
    if not forzar and not guardar and _leer_marca(cache) == marca:
        return "teclado: sin cambios"

    devs = detectar_msi()
    if devs:
        nodo, ident = devs[0]
        try:
            _aplicar_msi(nodo, ident, rgb, guardar=guardar)
        except PermissionError:
            return f"teclado: sin permisos en {nodo} (instala la regla udev)"
        except OSError as ex:
            return f"teclado: error en {nodo} ({ex})"
        _escribir_marca(cache, marca)
        if guardar:
            _escribir_marca(_ruta_guardado(), marca)
        return f"teclado: #{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x} ({ident})"

    if _aplicar_sysfs(rgb, brillo):
        return f"teclado: #{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x} (sysfs)"
    return "teclado: no detectado"


def _color_tema(paisaje: str, colores: dict[str, str]) -> str:
    """Color base de la paleta para el teclado (en Ámbar mezcla acento y acento2 hacia naranja vivo)."""
    if paisaje == "tierra" and "acento2" in colores:
        a1, a2 = _hex_rgb01(colores["acento"]), _hex_rgb01(colores["acento2"])
        m = tuple(round((a1[i] * 0.30 + a2[i] * 0.70) * 255) for i in range(3))
        return f"#{m[0]:02x}{m[1]:02x}{m[2]:02x}"
    return colores["acento"]


def aplicar(paisaje: str, variante: int, momento: dt.datetime | None = None,
            brillo: int = BRILLO_MINIMO, guardar: bool = False, forzar: bool = False) -> str:
    """Toma el color representativo de la paleta activa y lo aplica al teclado."""
    d = str(Path(__file__).resolve().parent)
    if d not in sys.path:
        sys.path.insert(0, d)
    import generar_paletas as gp
    momento = momento or dt.datetime.now().astimezone()
    colores = gp.paleta(paisaje, variante, momento)["colores"]
    return aplicar_rgb(color_a_rgb(_color_tema(paisaje, colores), brillo), brillo=brillo, guardar=guardar, forzar=forzar)


def main(argv: list[str]) -> int:
    brillo = None
    color = None
    forzar = False
    guardar = True
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--brillo" and i + 1 < len(argv):
            brillo = int(argv[i + 1])
            i += 2
        elif a == "--color" and i + 1 < len(argv):
            color = argv[i + 1]
            i += 2
        elif a == "--forzar":
            forzar = True
            i += 1
        elif a == "--sin-guardar":
            guardar = False
            i += 1
        elif a == "--detectar":
            import json
            e = estado()
            print(json.dumps(e))
            return 0 if e["hay"] else 1
        else:
            print(__doc__)
            return 2

    if color:
        b = BRILLO_MINIMO if brillo is None else brillo
        print(aplicar_rgb(color_a_rgb(color, b), brillo=b, guardar=guardar, forzar=True))
        return 0

    import json
    cfg = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "aunori" / "ajustes.json"
    ap = {}
    try:
        ap = json.loads(cfg.read_text(encoding="utf-8")).get("apariencia", {})
    except (OSError, ValueError):
        pass
    paisaje = ap.get("paisaje", "tierra")
    variante = int(ap.get("variante", 0))
    b = int(ap.get("teclado_brillo", BRILLO_MINIMO)) if brillo is None else brillo
    momento = dt.datetime.now().astimezone()
    if not ap.get("sigue_hora", True):
        momento = momento.replace(hour=13, minute=0)
    print(aplicar(paisaje, variante, momento, brillo=b, guardar=guardar, forzar=forzar or True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
