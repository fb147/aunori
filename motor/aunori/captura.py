# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «captura» (05 §12, 09 §9): capturas, grabación, texto, QR y color.

Son lecturas (no cambian el sistema: no se deshacen). Cada captura va a Imágenes/Capturas y al
portapapeles, y avisa en la isla con «Abrir». La grabación va a Videos/Grabaciones; mientras
graba, la isla muestra «Grabando» con Detener.

  aunori captura zona | ventana | pantalla [esperar=N] [editar]
                                               imagen a archivo y portapapeles; con «esperar=3» cuenta
                                               antes (la zona se elige primero); «editar» la abre en Satty.
                                               Al terminar, la vista previa del shell
  aunori captura grabar [empezar|detener] [pantalla] [micro]
                                               empieza o detiene (zona elegida, o la pantalla); con el
                                               sonido del sistema y, con «micro», también el micrófono.
                                               Con gpu-screen-recorder graba con la GPU a 60 fps; si no
                                               está, con wf-recorder
  aunori captura texto                         QR o texto (OCR en el idioma de Aunori) de una zona, al portapapeles
  aunori captura qr                            lee un código QR de una zona
  aunori captura color                         el color bajo el puntero, en #rrggbb
  aunori captura editar [archivo]              abre una en Satty; sin decir cuál, la última
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import signal
import subprocess
import time
from pathlib import Path

from . import idioma
from .acciones import lectura
from .base import Resultado, ejecutar, state_dir

_TESS_LANG = {"es": "spa", "en": "eng", "pt": "por", "it": "ita", "ru": "rus"}


def _lang_tesseract() -> str:
    deseado = _TESS_LANG.get(idioma.activo(), "eng")
    r = ejecutar(["tesseract", "--list-langs"], timeout=3)
    disp = {l.strip() for l in (r.stdout or "").splitlines() if l.strip()}
    for cand in (deseado, "eng", "spa"):
        if cand in disp:
            return cand
    return deseado


def _carpeta(tipo: str, sub: str) -> Path:
    r = ejecutar(["xdg-user-dir", tipo], timeout=2)
    base = Path((r.stdout or "").strip() or Path.home())
    d = base / sub
    d.mkdir(parents=True, exist_ok=True)
    return d


def _nombre(ext: str) -> str:
    return dt.datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ext


def _colores_slurp() -> list[str]:
    """La zona se elige con los colores del paisaje: velo del fondo, borde de acento2, relleno tenue."""
    try:
        from . import apariencia
        ap = apariencia.ajustes()["apariencia"]
        pal = apariencia._tema("generar_paletas").paleta(ap["paisaje"], ap["variante"], dt.datetime.now().astimezone())["colores"]
        h = lambda c, a: "#" + c.lstrip("#")[:6] + a
        return ["-b", h(pal["fondo"], "66"), "-c", h(pal["acento2"], "ff"), "-s", h(pal["acento"], "22"), "-w", "2"]
    except Exception:  # noqa: BLE001 — sin colores, la de siempre
        return []


def _opcion_esperar(args: list[str]) -> int:
    for a in args:
        if a.startswith("esperar="):
            try:
                return max(0, min(30, int(a.split("=", 1)[1])))
            except ValueError:
                pass
    return 0


def _esperar(n: int) -> None:
    if n > 0:
        _shell("isla", "pildora", idioma.t("Captura en {n} s", n=n))
        time.sleep(n)


def _sin_vista() -> None:
    """La vista previa de la captura anterior no debe salir en esta."""
    if shutil.which("qs"):
        subprocess.run(["qs", "-c", "aunori", "ipc", "call", "captura", "ocultar"], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=3, check=False)
        time.sleep(0.18)


def _zona() -> str:
    # pulsar otra vez el atajo mientras se elige la zona la cancela, en vez de abrir otro selector
    if ejecutar(["pkill", "-x", "slurp"], timeout=2).returncode == 0:
        raise RuntimeError(idioma.t("cancelada"))
    r = ejecutar(["slurp", "-d"] + _colores_slurp(), timeout=120)
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError(idioma.t("cancelada"))
    return r.stdout.strip()


def _copiar(datos: bytes | str, tipo: str = "") -> None:
    b = datos.encode() if isinstance(datos, str) else datos
    subprocess.run(["wl-copy"] + (["--type", tipo] if tipo else []), input=b, timeout=5, check=False)


def _shell(*args: str) -> None:
    if shutil.which("qs"):
        subprocess.Popen(["qs", "-c", "aunori", "ipc", "call", *args], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)


def _terminar(f: Path, que: str, args: list[str]) -> Resultado:
    _copiar(f.read_bytes(), "image/png")
    if "editar" in args and shutil.which("satty"):
        editar([str(f)])
    else:
        _shell("captura", "lista", str(f))
    return Resultado(True, idioma.t("Captura de {que} copiada y guardada en {archivo}.", que=que, archivo=f), {"archivo": str(f)})


def _imagen(geometria: str | None, que: str, args: list[str] | None = None) -> Resultado:
    f = _carpeta("PICTURES", idioma.t("Capturas")) / _nombre(".png")
    r = ejecutar(["grim"] + (["-g", geometria] if geometria else []) + [str(f)], timeout=10)
    if r.returncode != 0:
        return Resultado(False, idioma.t("No pude capturar {que}: {error}", que=que, error=(r.stderr or "").strip()))
    return _terminar(f, que, args or [])


def editar(args: list[str]) -> Resultado:
    """Abre una captura en Satty para marcarla; al guardar, la reemplaza y la deja copiada."""
    if not args:
        hechas = sorted(_carpeta("PICTURES", idioma.t("Capturas")).glob("*.png"), key=lambda p: p.stat().st_mtime)
        if not hechas:
            return Resultado(False, idioma.t("Todavía no hay capturas."))
        args = [str(hechas[-1])]
    if not Path(args[0]).is_file():
        return Resultado(False, idioma.t("Uso: aunori captura editar <archivo>."))
    if not shutil.which("satty"):
        return Resultado(False, idioma.t("Falta Satty para editar capturas."))
    subprocess.Popen(["satty", "--filename", args[0], "--output-filename", args[0], "--copy-command", "wl-copy",
                      "--early-exit", "--init-tool", "arrow"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    return Resultado(True, idioma.t("Editando la captura."))


def zona(args: list[str]) -> Resultado:
    _sin_vista()
    try:
        g = _zona()
    except RuntimeError:
        return Resultado(True, idioma.t("Captura cancelada."))
    _esperar(_opcion_esperar(args))
    return _imagen(g, idioma.t("la zona"), args)


def ventana(args: list[str]) -> Resultado:
    _sin_vista()
    _esperar(_opcion_esperar(args))
    r = ejecutar(["hyprctl", "activewindow", "-j"], timeout=3)
    try:
        w = json.loads(r.stdout or "{}")
        g = f"{w['at'][0]},{w['at'][1]} {w['size'][0]}x{w['size'][1]}"
    except (ValueError, KeyError, IndexError):
        return Resultado(False, idioma.t("No hay una ventana activa."))
    return _imagen(g, idioma.t("la ventana"), args)


def pantalla(args: list[str]) -> Resultado:
    _sin_vista()
    _esperar(_opcion_esperar(args))
    r = ejecutar(["hyprctl", "monitors", "-j"], timeout=3)
    m = next((x for x in json.loads(r.stdout or "[]") if x.get("focused")), None)
    if not m:
        return _imagen(None, idioma.t("las pantallas"), args)
    return _salida(m["name"], args)


def _salida(nombre: str, args: list[str]) -> Resultado:
    f = _carpeta("PICTURES", idioma.t("Capturas")) / _nombre(".png")
    r = ejecutar(["grim", "-o", nombre, str(f)], timeout=10)
    if r.returncode != 0:
        return Resultado(False, idioma.t("No pude capturar la pantalla."))
    return _terminar(f, idioma.t("la pantalla"), args)


def _pid_grabacion() -> int:
    """El proceso de la grabación que empezó Aunori, si sigue vivo; si no, 0."""
    try:
        pid = int((state_dir() / "grabacion.pid").read_text().split()[0])
        os.kill(pid, 0)
        return pid
    except (OSError, ValueError, IndexError):
        return 0


def _detener(pid: int) -> None:
    os.kill(pid, signal.SIGINT)          # con SIGINT el archivo se cierra bien
    for _ in range(80):                  # hasta 8 s mientras termina de escribir
        try:
            os.kill(pid, 0)
        except OSError:
            break
        time.sleep(0.1)
    (state_dir() / "grabacion.pid").unlink(missing_ok=True)


def _monitor_enfocado() -> str:
    r = ejecutar(["hyprctl", "monitors", "-j"], timeout=3)
    m = next((x for x in json.loads(r.stdout or "[]") if x.get("focused")), None)
    return m["name"] if m else ""


def _audio_wf(micro: bool) -> str:
    """Para wf-recorder (un solo origen): el micrófono, o lo que suena (el «monitor» de la salida)."""
    if not shutil.which("pactl"):
        return ""
    r = ejecutar(["pactl", "get-default-source" if micro else "get-default-sink"], timeout=3)
    nombre = r.stdout.strip()
    return "" if not nombre else (nombre if micro else nombre + ".monitor")


def orden_grabar(archivo: Path, zona: str, micro: bool) -> list[str]:
    """La orden que graba: «zona» es «X,Y AxH» de slurp, o vacía para la pantalla enfocada."""
    if shutil.which("gpu-screen-recorder"):
        if zona:
            (x, y), (w, h) = (p.split(",") if "," in p else p.split("x") for p in zona.split())
            destino = ["-w", "region", "-region", f"{w}x{h}+{x}+{y}"]
        else:
            destino = ["-w", _monitor_enfocado() or "screen"]
        sonido = "default_output|default_input" if micro else "default_output"
        return ["gpu-screen-recorder", *destino, "-f", "60", "-q", "very_high", "-c", "mp4",
                "-a", sonido, "-ac", "aac", "-cursor", "yes", "-o", str(archivo)]
    a = _audio_wf(micro)
    return ["wf-recorder", "-f", str(archivo)] + (["-g", zona] if zona else []) + ([f"--audio={a}"] if a else [])


def grabar(args: list[str]) -> Resultado:
    pid = _pid_grabacion()
    graba = bool(pid) or ejecutar(["pgrep", "-x", "wf-recorder"], timeout=2).returncode == 0
    if graba and "empezar" in args:
        return Resultado(True, idioma.t("Ya se está grabando."))
    if not graba and "detener" in args:
        return Resultado(True, idioma.t("No se está grabando nada."))
    if graba:
        if pid:
            _detener(pid)
        else:                            # una que empezó el respaldo del atajo, sin el motor
            ejecutar(["pkill", "-INT", "-x", "wf-recorder"], timeout=2)
        _shell("captura", "grabando", "no")
        return Resultado(True, idioma.t("Grabación detenida; está en Videos/Grabaciones."))
    try:
        g = _zona() if "pantalla" not in args else ""
    except RuntimeError:
        return Resultado(True, idioma.t("Grabación cancelada."))
    f = _carpeta("VIDEOS", idioma.t("Grabaciones")) / _nombre(".mp4")
    orden = orden_grabar(f, g, "micro" in args)
    bitacora = state_dir() / "grabacion.log"
    bitacora.parent.mkdir(parents=True, exist_ok=True)
    with open(bitacora, "w", encoding="utf-8") as b:
        p = subprocess.Popen(orden, stdout=b, stderr=b, start_new_session=True)
    try:
        p.wait(timeout=1.0)              # si muere al empezar, se dice por qué
        detalle = bitacora.read_text(encoding="utf-8", errors="replace").strip().splitlines()
        return Resultado(False, idioma.t("No pude empezar a grabar: {detalle}", detalle=detalle[-1][:160])
                         if detalle else idioma.t("No pude empezar a grabar."))
    except subprocess.TimeoutExpired:
        pass
    (state_dir() / "grabacion.pid").write_text(str(p.pid), encoding="utf-8")
    _shell("captura", "grabando", "sí")
    con = idioma.t("con el micrófono") if "micro" in args else idioma.t("con el sonido del sistema")
    return Resultado(True, idioma.t("Grabando {con} en {archivo}. Detén con Super + Alt + X o desde la isla.",
                                    con=con, archivo=f),
                     {"archivo": str(f), "grabador": orden[0]})


def texto(args: list[str]) -> Resultado:
    try:
        g = _zona()
    except RuntimeError:
        return Resultado(True, idioma.t("Cancelado."))
    img = subprocess.run(["grim", "-g", g, "-"], capture_output=True, timeout=10).stdout
    q = subprocess.run(["zbarimg", "-q", "--raw", "-"], input=img, capture_output=True, timeout=10).stdout.decode(errors="replace").strip()
    if q:   # si la zona tiene un QR, eso es lo que se quería
        _copiar(q)
        _shell("isla", "pildora", idioma.t("QR copiado"))
        return Resultado(True, idioma.t("QR copiado: {texto}", texto=q), {"texto": q})
    if not shutil.which("tesseract"):   # es un programa opcional del instalador
        return Resultado(False, idioma.t("Para copiar el texto de una imagen falta Tesseract: «instalar --programas ocr»."))
    r = subprocess.run(["tesseract", "-", "-", "-l", _lang_tesseract()], input=img, capture_output=True, timeout=30)
    t = r.stdout.decode(errors="replace").strip()
    if not t:
        return Resultado(False, idioma.t("No encontré texto en esa zona."))
    _copiar(t)
    _shell("isla", "pildora", idioma.t("Texto copiado"))
    return Resultado(True, idioma.t("Texto copiado: {texto}", texto=(t[:80] + "…" if len(t) > 80 else t)), {"texto": t})


def qr(args: list[str]) -> Resultado:
    try:
        g = _zona()
    except RuntimeError:
        return Resultado(True, idioma.t("Cancelado."))
    img = subprocess.run(["grim", "-g", g, "-"], capture_output=True, timeout=10).stdout
    r = subprocess.run(["zbarimg", "-q", "--raw", "-"], input=img, capture_output=True, timeout=10)
    t = r.stdout.decode(errors="replace").strip()
    if not t:
        return Resultado(False, idioma.t("No encontré un código QR en esa zona."))
    _copiar(t)
    _shell("isla", "pildora", idioma.t("QR copiado"))
    return Resultado(True, idioma.t("QR copiado: {texto}", texto=t), {"texto": t})


def color(args: list[str]) -> Resultado:
    r = ejecutar(["hyprpicker", "-f", "hex", "-n"], timeout=120)
    c = (r.stdout or "").strip()
    if not c:
        return Resultado(True, idioma.t("Cancelado."))
    _copiar(c)
    _shell("isla", "pildora", idioma.t("{color} copiado", color=c))
    return Resultado(True, idioma.t("Color {color} copiado.", color=c), {"color": c})


lectura(area="captura", orden="pantalla", resumen="Capturar la pantalla", uso="[esperar=<segundos>] [editar]", mientras="Va la captura.")
lectura(area="captura", orden="ventana", resumen="Capturar la ventana", uso="[esperar=<segundos>] [editar]", mientras="Va la captura.")
lectura(area="captura", orden="zona", resumen="Capturar una zona", uso="[esperar=<segundos>] [editar]", mientras="Elige la zona.")
lectura(area="captura", orden="grabar", resumen="Grabar la pantalla", uso="<empezar|detener> [pantalla] [micro]", mientras="Elige la zona.",
        nota="sin «pantalla», la persona elige una zona; micro: también graba el micrófono")
lectura(area="captura", orden="texto", resumen="Copiar el texto de una zona", mientras="Elige la zona.")
lectura(area="captura", orden="qr", resumen="Leer un código QR", mientras="Elige la zona.")
lectura(area="captura", orden="color", resumen="Copiar un color de la pantalla", mientras="Toca el color.")
lectura(area="captura", orden="editar", resumen="Marcar la última captura")

LECTURAS = {"editar": editar, "zona": zona, "ventana": ventana, "pantalla": pantalla, "grabar": grabar, "texto": texto, "qr": qr, "color": color}
