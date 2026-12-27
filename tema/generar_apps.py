#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Colores de Aunori para kitty, GTK, Qt/KDE y el cursor (03 §3.6 y §11).

kitty sigue la hora; GTK, Qt/KDE y el cursor solo cambian con el paisaje (paleta de día).

Uso:
  generar_apps.py [--paisaje P] [--variante N] [--hora HH:MM] [--aplicar]

Sin --aplicar escribe todo en ~/.cache/aunori/apps/. Con --aplicar lo pone en su sitio:
  ~/.config/kitty/aunori-colores.conf      (y recarga cada kitty abierta)
  ~/.config/kitty/kitty.conf               (solo si no existe: incluye los colores)
  ~/.config/gtk-3.0/gtk.css, gtk-4.0/gtk.css
  ~/.local/share/color-schemes/Aunori.colors, ~/.config/kdeglobals     (apps de KDE)
  ~/.config/qt6ct/{colors/Aunori.conf,qt6ct.conf}                      (las demás de Qt; íconos y estilo de todas)
  cursor: gsettings, ~/.icons/default/index.theme y hyprctl setcursor
"""

from __future__ import annotations

import configparser
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import color as c  # noqa: E402
import generar_paletas as g  # noqa: E402
from textos import t as _t  # noqa: E402

HOME = Path.home()
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or HOME / ".cache") / "aunori" / "apps"
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
CALIDOS = ("tierra", "pradera")     # k = 0.10; el resto, fríos: k = 0.11 (03 §3.6)
CURSOR_PX = 24
MARCA = "GENERADO por aunori — no editar: lo escribe tema/generar_apps.py al cambiar de paisaje u hora."


# ── kitty (03 §3.6) ────────────────────────────────────────────────────────────────────

def ansi(paisaje: str) -> dict[int, str]:
    k = 0.10 if paisaje in CALIDOS else 0.11
    base = {1: (0.66, 0.15, 28), 2: (0.72, k + 0.01, 140), 3: (0.80, 0.13, 85),
            4: (0.70, k, 250), 5: (0.70, k, 330), 6: (0.75, 0.09, 195)}
    out = {}
    for n, (L, C, H) in base.items():
        out[n] = c.desde_oklch(L, C, H)
        out[n + 8] = c.desde_oklch(L + 0.08, C - 0.01, H)
    return out


def _cursor_px() -> int:
    """Tamaño del cursor de Ajustes › Accesibilidad (24, 32 o 48 px; de fábrica 24)."""
    try:
        a = json.loads((CONFIG / "aunori" / "ajustes.json").read_text(encoding="utf-8"))["accesibilidad"]
        px = int(a.get("cursor", CURSOR_PX))
        return px if px in (24, 32, 48) else CURSOR_PX
    except (OSError, ValueError, KeyError, TypeError):
        return CURSOR_PX


def _reloj_24h() -> bool:
    """Formato 24 h de Ajustes › Fecha e idioma (de fábrica True)."""
    try:
        a = json.loads((CONFIG / "aunori" / "ajustes.json").read_text(encoding="utf-8"))["fecha"]
        return bool(a.get("24h", True))
    except (OSError, ValueError, KeyError, TypeError):
        return True


def kitty(paisaje: str, p: dict) -> str:
    a = ansi(paisaje)
    # opaca por dentro: la transparencia de kitty la pone Hyprland, igual que en las demás apps
    # (la activa, un tercio de la inactiva); dos transparencias juntas se sumaban
    filas = [f"# {MARCA}", "background_opacity 1.00",
             f"background {p['fondo']}", f"foreground {p['texto']}",
             f"cursor {p['acento']}", f"cursor_text_color {p['fondo']}",
             f"selection_background {p['acento_pulsado']}", f"selection_foreground {p['texto_vivo']}",
             f"url_color {p['enlace']}",
             f"active_border_color {p['acento']}", f"inactive_border_color {p['encabezado']}",
             f"active_tab_background {p['boton_hover']}", f"active_tab_foreground {p['texto_fuerte']}",
             f"inactive_tab_background {p['ventana']}", f"inactive_tab_foreground {p['texto_secundario']}",
             f"tab_bar_background {p['fondo']}",
             f"color0 {p['ventana']}", f"color8 {p['borde_sutil']}",
             f"color7 {p['texto']}", f"color15 {p['texto_fuerte']}"]
    filas += [f"color{n} {a[n]}" for n in sorted(a)]
    return "\n".join(filas) + "\n"


KITTY_CONF = f"""# {MARCA}
# Configuración mínima de kitty; los colores van aparte.
font_family JetBrainsMono Nerd Font
font_size 11
background_opacity 1.0
window_padding_width 10
confirm_os_window_close 0
include aunori-colores.conf
"""


# ── GTK (adw-gtk3 y libadwaita leen los mismos nombres) ────────────────────────────────

def gtk(p: dict) -> str:
    def a(h, al):
        r, gg, b = (round(x * 255) for x in c.hex_a_rgb(h))
        return f"rgba({r},{gg},{b},{al})"
    colores = {
        "accent_color": p["acento_hover"], "accent_bg_color": p["acento"], "accent_fg_color": p["sobre_acento"],
        "destructive_color": p["error"], "destructive_bg_color": p["error"], "destructive_fg_color": p["sobre_acento"],
        "success_color": p["exito"], "success_bg_color": p["exito"], "success_fg_color": p["sobre_acento"],
        "warning_color": p["aviso"], "warning_bg_color": p["aviso"], "warning_fg_color": p["sobre_acento"],
        "error_color": p["error"], "error_bg_color": p["error"], "error_fg_color": p["sobre_acento"],
        "window_bg_color": p["fondo"], "window_fg_color": p["texto"],
        "view_bg_color": p["ventana"], "view_fg_color": p["texto"],
        "headerbar_bg_color": p["ventana"], "headerbar_fg_color": p["texto_fuerte"],
        "headerbar_backdrop_color": p["fondo"], "headerbar_border_color": p["borde_sutil"],
        "sidebar_bg_color": p["vidrio_elevado"], "sidebar_fg_color": p["texto"],
        "sidebar_backdrop_color": p["vidrio"], "secondary_sidebar_bg_color": p["vidrio"],
        "card_bg_color": p["boton"], "card_fg_color": p["texto"],
        "dialog_bg_color": p["ventana"], "dialog_fg_color": p["texto"],
        "popover_bg_color": p["vidrio_elevado"], "popover_fg_color": p["texto"],
        "thumbnail_bg_color": p["boton"], "thumbnail_fg_color": p["texto"],
    }
    filas = [f"/* {MARCA} */"] + [f"@define-color {k} {v};" for k, v in colores.items()]
    filas += [f"@define-color shade_color {a(p['sombra'], 0.36)};",
              f"@define-color scrollbar_outline_color {a(p['tinte'], 0.10)};",
              f"@define-color headerbar_shade_color {a(p['sombra'], 0.36)};",
              f"@define-color card_shade_color {a(p['sombra'], 0.36)};",
              f"@define-color borders {p['borde_sutil']};"]
    return "\n".join(filas) + "\n"


# ── Qt/KDE ─────────────────────────────────────────────────────────────────────────────

def kde(p: dict) -> str:
    def rgb(h):
        return ",".join(str(round(x * 255)) for x in c.hex_a_rgb(h))
    comun = {"ForegroundNormal": p["texto"], "ForegroundInactive": p["texto_secundario"],
             "ForegroundActive": p["acento_hover"], "ForegroundLink": p["enlace"],
             "ForegroundVisited": p["visitado"], "ForegroundNegative": p["error"],
             "ForegroundNeutral": p["aviso"], "ForegroundPositive": p["exito"],
             "DecorationFocus": p["acento"], "DecorationHover": p["acento_hover"]}
    grupos = {"View": (p["ventana"], p["fondo"]), "Window": (p["fondo"], p["ventana"]),
              "Button": (p["boton"], p["boton_hover"]), "Tooltip": (p["vidrio_elevado"], p["ventana"]),
              "Complementary": (p["velo"], p["fondo"]), "Header": (p["ventana"], p["fondo"])}
    out = [f"# {MARCA}", "[General]", "ColorScheme=Aunori", "Name=Aunori", ""]
    for nombre, (bg, alt) in grupos.items():
        out += [f"[Colors:{nombre}]", f"BackgroundNormal={rgb(bg)}", f"BackgroundAlternate={rgb(alt)}"]
        out += [f"{k}={rgb(v)}" for k, v in comun.items()] + [""]
    sel = dict(comun, ForegroundNormal=p["sobre_acento"], ForegroundInactive=p["sobre_acento"],
               ForegroundActive=p["sobre_acento"])
    out += ["[Colors:Selection]", f"BackgroundNormal={rgb(p['acento'])}", f"BackgroundAlternate={rgb(p['acento_pulsado'])}"]
    out += [f"{k}={rgb(v)}" for k, v in sel.items()] + [""]
    out += ["[WM]", f"activeBackground={rgb(p['ventana'])}", f"activeForeground={rgb(p['texto_fuerte'])}",
            f"inactiveBackground={rgb(p['fondo'])}", f"inactiveForeground={rgb(p['texto_secundario'])}", ""]
    return "\n".join(out)


def qt(p: dict) -> str:
    """La paleta para qt6ct, en el orden de QPalette. Los mismos colores que el esquema de KDE: una app de Qt y una de KDE
    se ven iguales. Lo apagado, a un tercio del texto (lo que hace KDE)."""
    def fila(texto: str, sobre_acento: str, resalte: str) -> str:
        roles = [texto, p["boton"], p["boton_hover"], p["boton_hover"], p["velo"], p["borde_sutil"], texto, p["texto_fuerte"],
                 texto, p["ventana"], p["fondo"], p["sombra"], resalte, sobre_acento, p["enlace"], p["visitado"], p["fondo"],
                 p["fondo"], p["vidrio_elevado"], p["texto"], p["texto_secundario"], resalte]
        return ", ".join("#ff" + x.lstrip("#")[:6] for x in roles)
    vivo = fila(p["texto"], p["sobre_acento"], p["acento"])
    apagado = fila(c.sobre(p["texto"], 1 / 3, p["fondo"]), p["texto_secundario"], p["boton_hover"])
    return f"# {MARCA}\n[ColorScheme]\nactive_colors={vivo}\ndisabled_colors={apagado}\ninactive_colors={vivo}\n"


# ── Aplicar ────────────────────────────────────────────────────────────────────────────

def _escribir(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(f"{ruta.name}.{os.getpid()}.tmp")      # dos a la vez (el paso de la hora y un cambio de paisaje) no se estorban
    tmp.write_text(texto, encoding="utf-8")
    os.replace(tmp, ruta)


def _recargar_kitty() -> int:
    if SIN_SISTEMA:
        return 0
    n = 0
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            if (d / "comm").read_text().strip() == "kitty" and d.stat().st_uid == os.getuid():
                os.kill(int(d.name), signal.SIGUSR1)   # kitty relee su configuración
                n += 1
        except (OSError, ProcessLookupError):
            pass
    return n


SIN_SISTEMA = os.environ.get("AUNORI_SIN_SISTEMA") == "1"   # pruebas: no tocar gsettings, Plasma, cursor ni kitty


def _correr(*orden: str) -> bool:
    if SIN_SISTEMA or not shutil.which(orden[0]):
        return False
    return subprocess.run(orden, capture_output=True).returncode == 0


def _rgba(h: str, a: float = 1.0) -> str:
    return f"rgba({h.lstrip('#')}{round(a * 255):02x})"


def hyprlock(p: dict) -> str:
    """El bloqueo de respaldo (08 §5.6): solo se ve si la pantalla de Aunori no pudo abrir. Quieto y sin depender de
    nada más que de hyprlock: el paisaje, la hora y el campo. Los tamaños valen para cualquier escala (hyprlock no la
    aplica): el campo es una parte de la pantalla y las letras, grandes."""
    fondo = Path(os.environ.get("XDG_CACHE_HOME") or HOME / ".cache") / "aunori" / "fondo-actual.png"
    return "\n".join([
        f"# {MARCA}", "# Bloqueo de respaldo de Aunori (08 §5.6): lo genera tema/generar_apps.py con el paisaje del día.", "",
        "general {", "    hide_cursor = true", "    ignore_empty_input = true", "    fail_timeout = 1500", "}", "",
        "animations {", "    enabled = false", "}", "",
        "background {", f"    path = {fondo}", f"    color = {_rgba(p['fondo'])}", "    blur_passes = 2", "    blur_size = 5", "    brightness = 0.80", "}", "",
        "label {", "    text = " + ("$TIME" if _reloj_24h() else "$TIME12"), f"    color = {_rgba(p.get('texto_vivo', p['texto_fuerte']))}",
        "    font_size = 96", "    font_family = Nunito Bold", "    position = 0, 12%", "    halign = center", "    valign = center", "}", "",
        "input-field {", "    size = 24%, 7%", "    outline_thickness = 3", "    rounding = -1",
        f"    outer_color = {_rgba(p['acento'])} {_rgba(p['acento2'])} 45deg", f"    inner_color = {_rgba(p['vidrio_elevado'], 0.92)}",
        f"    font_color = {_rgba(p['texto_fuerte'])}", f"    check_color = {_rgba(p['acento2'])} {_rgba(p['acento'])} 120deg",
        f"    fail_color = {_rgba(p['error'])}", f"    capslock_color = {_rgba(p['aviso'])}", "    fade_on_empty = false",
        "    dots_size = 0.24", "    dots_spacing = 0.32", "    dots_center = true",
        '    placeholder_text = <span foreground="##' + p["texto_secundario"].lstrip("#") + '">' + _t("Escribe tu contraseña") + "</span>",
        f'    fail_text = <b>{_t("Contraseña incorrecta")}</b> · {_t("intento")} $ATTEMPTS', "    font_family = Nunito",
        "    position = 0, -8%", "    halign = center", "    valign = center", "}", ""])


def _icono_oscuro() -> str:
    """Tema de íconos oscuro instalado (breeze-dark o Papirus-Dark) para que los botones se vean sobre fondo oscuro."""
    for nombre in ("breeze-dark", "Papirus-Dark"):
        if any((Path(base) / nombre).is_dir() for base in ("/usr/share/icons", str(HOME / ".local/share/icons"))):
            return nombre
    return ""


def _actualizar_ini(ruta: Path, actualizaciones: dict[str, dict[str, str]],
                    reemplazar_secciones: dict[str, dict[str, str]] | None = None) -> None:
    """Actualiza un archivo INI conservando las claves de la persona y respetando mayúsculas."""
    cp = configparser.RawConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    if ruta.is_file():
        try:
            cp.read_string(ruta.read_text(encoding="utf-8", errors="replace"))
        except configparser.Error:
            pass
    for sec, vals in (reemplazar_secciones or {}).items():
        if cp.has_section(sec):
            cp.remove_section(sec)
        cp.add_section(sec)
        for k, v in vals.items():
            cp.set(sec, k, v)
    for sec, vals in actualizaciones.items():
        if not cp.has_section(sec):
            cp.add_section(sec)
        for k, v in vals.items():
            cp.set(sec, k, v)
    buf = io.StringIO()
    cp.write(buf, space_around_delimiters=False)
    _escribir(ruta, buf.getvalue())


def _aplicar_kdeglobals(texto_esquema: str, icono: str) -> None:
    """Aplica Aunori.colors directo en ~/.config/kdeglobals: plasma-apply-colorscheme no re-aplica
    cuando ColorScheme ya se llama «Aunori» y al cambiar de paisaje quedaban los colores anteriores."""
    esquema = configparser.RawConfigParser(interpolation=None, strict=False)
    esquema.optionxform = str
    esquema.read_string(texto_esquema)
    reemplazar = {sec: dict(esquema.items(sec)) for sec in esquema.sections()
                  if sec.startswith("Colors:") or sec == "WM"}
    hueco_hash = hashlib.sha1(texto_esquema.encode("utf-8")).hexdigest()
    act: dict[str, dict[str, str]] = {
        "General": {"ColorScheme": "Aunori", "ColorSchemeHash": hueco_hash},
        "KDE": {"widgetStyle": "Breeze"},
    }
    if icono:
        act["Icons"] = {"Theme": icono}
    _actualizar_ini(CONFIG / "kdeglobals", act, reemplazar_secciones=reemplazar)


LETRA_QT = ",0" * 10 + ",1"      # los 16 datos de Qt 6: con menos, Qt lee el grosor en su escala vieja y 400 es negrita


def _aplicar_qt(colores: Path, icono: str) -> None:
    """qt6ct: los colores y los íconos, de Aunori. El estilo, la letra y quién abre archivos, solo si la persona no los
    eligió ya: la letra que tenga en Plasma, y «Abrir archivo» del portal, el mismo de las demás apps. Sin cambios no se
    reescribe: cada escritura hace que las apps abiertas lo relean."""
    ruta = CONFIG / "qt6ct" / "qt6ct.conf"
    ini = configparser.RawConfigParser(interpolation=None, strict=False)
    ini.optionxform = str
    try:
        ini.read([CONFIG / "kdeglobals", ruta], encoding="utf-8")
    except (configparser.Error, UnicodeDecodeError):
        pass
    def letra(clave: str, fabrica: str) -> str:
        return '"' + ini.get("General", clave, fallback=fabrica).strip('"') + '"'
    act = {"Appearance": {"color_scheme_path": str(colores), "custom_palette": "true"}, "Fonts": {}}
    if icono:
        act["Appearance"]["icon_theme"] = icono
    for sec, k, v in (("Appearance", "style", "Breeze"), ("Appearance", "standard_dialogs", "xdgdesktopportal"),
                      ("Fonts", "general", letra("font", "Noto Sans,10,-1,5,400" + LETRA_QT)),
                      ("Fonts", "fixed", letra("fixed", "JetBrainsMono Nerd Font,10,-1,5,400" + LETRA_QT))):
        if not ini.has_option(sec, k):
            act[sec][k] = v
    if any(ini.get(sec, k, fallback=None) != v for sec, vals in act.items() for k, v in vals.items()):
        _actualizar_ini(ruta, act)


def generar(paisaje: str, variante: int, momento: dt.datetime, aplicar: bool) -> list[str]:
    datos = g.fuente()
    dia = g.paleta_dia(paisaje, variante, datos)
    ahora = g.paleta(paisaje, variante, momento, datos=datos)["colores"]
    cursor = datos["paisajes"].get(paisaje, datos["paisajes"]["tierra"])["cursor"]
    archivos = {"kitty/aunori-colores.conf": kitty(paisaje, ahora), "gtk/gtk.css": gtk(dia),
                "kde/Aunori.colors": kde(dia), "qt/Aunori.conf": qt(dia), "cursor.txt": cursor + "\n"}
    for nombre, texto in archivos.items():
        _escribir(CACHE / nombre, texto)
    hecho = [_t("en caché: {ruta}", ruta=CACHE)]
    if not aplicar:
        return hecho
    _escribir(CONFIG / "kitty" / "aunori-colores.conf", archivos["kitty/aunori-colores.conf"])
    kc = CONFIG / "kitty" / "kitty.conf"
    try:
        actual = kc.read_text(encoding="utf-8") if kc.exists() else ""
    except OSError:
        actual = None
    # se escribe si falta o si es el nuestro y quedó de otra versión (uno propio de la persona no se toca)
    if actual == "" or (actual is not None and actual.startswith(f"# {MARCA}") and actual != KITTY_CONF):
        _escribir(kc, KITTY_CONF)
    hecho.append(_t("kitty: colores al día (ventanas abiertas: {n})", n=_recargar_kitty()))
    icono = _icono_oscuro()
    gtk_set = {"gtk-theme-name": "adw-gtk3-dark", "gtk-application-prefer-dark-theme": "1"}
    if icono:
        gtk_set["gtk-icon-theme-name"] = icono
    for v in ("gtk-3.0", "gtk-4.0"):
        _escribir(CONFIG / v / "gtk.css", archivos["gtk/gtk.css"])
        _actualizar_ini(CONFIG / v / "settings.ini", {"Settings": gtk_set})
    _correr("gsettings", "set", "org.gnome.desktop.interface", "gtk-theme", "adw-gtk3-dark")
    _correr("gsettings", "set", "org.gnome.desktop.interface", "color-scheme", "prefer-dark")
    if icono:
        _correr("gsettings", "set", "org.gnome.desktop.interface", "icon-theme", icono)
    hecho.append(_t("GTK: gtk.css escrito (las apps lo toman al volver a abrirse)"))
    datos_kde = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share") / "color-schemes" / "Aunori.colors"
    _escribir(datos_kde, archivos["kde/Aunori.colors"])
    colores_qt = CONFIG / "qt6ct" / "colors" / "Aunori.conf"
    _escribir(colores_qt, archivos["qt/Aunori.conf"])
    if not SIN_SISTEMA:
        _aplicar_kdeglobals(archivos["kde/Aunori.colors"], icono)
        _aplicar_qt(colores_qt, icono)
    hecho.append(_t("Qt/KDE: esquema escrito y aplicado") if not SIN_SISTEMA else _t("Qt/KDE: esquema escrito"))
    px = _cursor_px()
    _correr("gsettings", "set", "org.gnome.desktop.interface", "cursor-theme", cursor)
    _correr("gsettings", "set", "org.gnome.desktop.interface", "cursor-size", str(px))
    if not SIN_SISTEMA:
        _escribir(HOME / ".icons" / "default" / "index.theme", f"# {MARCA}\n[Icon Theme]\nInherits={cursor}\n")
    _correr("hyprctl", "setcursor", cursor, str(px))
    hecho.append(f"cursor: {cursor} ({px} px)")
    _escribir(CACHE.parent / "hyprlock.conf", hyprlock(dia))
    return hecho


def solo_kitty(paisaje: str, variante: int, momento: dt.datetime) -> list[str]:
    """Solo kitty, para el paso de la hora (cada 15 min): reescribe si cambió y recarga."""
    p = g.paleta(paisaje, variante, momento)["colores"]
    texto = kitty(paisaje, p)
    destino = CONFIG / "kitty" / "aunori-colores.conf"
    try:
        if destino.read_text(encoding="utf-8") == texto:
            return [_t("kitty: sin cambios")]
    except OSError:
        pass
    _escribir(destino, texto)
    return [_t("kitty: colores al día (ventanas abiertas: {n})", n=_recargar_kitty())]


def main(argv: list[str]) -> int:
    opc = {"--paisaje": "tierra", "--variante": "0", "--hora": None}
    aplicar = "--aplicar" in argv
    argv = [a for a in argv if a != "--aplicar"]
    for i in range(0, len(argv) - 1, 2):
        if argv[i] not in opc:
            print(__doc__)
            return 2
        opc[argv[i]] = argv[i + 1]
    if len(argv) % 2:
        print(__doc__)
        return 0 if argv[-1] in ("-h", "--ayuda") else 2
    momento = dt.datetime.now().astimezone()
    if opc["--hora"]:
        hh, mm = map(int, opc["--hora"].split(":"))
        momento = momento.replace(hour=hh, minute=mm)
    if opc["--paisaje"] not in g.fuente()["orden"]:
        print(f"No existe el paisaje «{opc['--paisaje']}».")
        return 2
    for linea in generar(opc["--paisaje"], int(opc["--variante"]), momento, aplicar):
        print(linea)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
