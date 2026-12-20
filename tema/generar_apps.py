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
  ~/.local/share/color-schemes/Aunori.colors (y lo aplica si está plasma-apply-colorscheme)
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


# ── Aplicar ────────────────────────────────────────────────────────────────────────────

def _escribir(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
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


def _estilo_bloqueo() -> str:
    try:
        aj = json.loads((CONFIG / "aunori" / "ajustes.json").read_text())
        e = aj.get("apariencia", {}).get("bloqueo", "clasico")
    except (OSError, ValueError):
        e = "clasico"
    return e if e in ("clasico", "espacial", "minimo") else "clasico"


def avatar(p: dict) -> Path:
    """La foto de quien usa el equipo: ~/.face si existe; si no, un círculo en degradado del paisaje
    con su inicial (en caché)."""
    cara = HOME / ".face"
    if cara.is_file():
        return cara
    ruta = CACHE / "avatar.png"
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return ruta
    n = 256
    a, b = [tuple(int(h.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)) for h in (p["acento"], p["acento2"])]
    img = Image.new("RGBA", (n, n))
    px = img.load()
    for y in range(n):
        for x in range(n):
            t = (x + y) / (2 * n)
            px[x, y] = tuple(round(a[k] + (b[k] - a[k]) * t) for k in range(3)) + (255,)
    mascara = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mascara).ellipse((0, 0, n - 1, n - 1), fill=255)
    img.putalpha(mascara)
    nombre = (os.environ.get("USER") or "?")
    try:
        import pwd
        nombre = (pwd.getpwnam(nombre).pw_gecos.split(",")[0] or nombre)
    except (KeyError, ImportError):
        pass
    letra = nombre.strip()[:1].upper() or "?"
    fuente = None
    for f in ("/usr/share/fonts/ttf-nunito/Nunito-Bold.ttf", "/usr/share/fonts/TTF/Nunito-Bold.ttf"):
        if Path(f).exists():
            fuente = ImageFont.truetype(f, 120)
            break
    d = ImageDraw.Draw(img)
    d.text((n / 2, n / 2 + 4), letra, fill=(255, 255, 255, 240), anchor="mm", font=fuente or ImageFont.load_default())
    ruta.parent.mkdir(parents=True, exist_ok=True)
    img.save(ruta)
    return ruta


def hyprlock(p: dict, estilo: str) -> str:
    """Bloqueo (04 §6.3): el paisaje del momento apenas desenfocado y una sola
    columna al centro, con las letras del sistema (tema.json › letra): el reloj, una píldora de
    vidrio con la fecha y el clima, la tarjeta con la foto, el saludo, el campo y el teclado, y
    debajo lo próximo y la música. Batería y red, discretas, abajo a la derecha. Los estilos cambian
    solo el tamaño del reloj. Cada caja contiene textos de largo acotado (aunori-bloqueo los corta)."""
    fondo = Path(os.environ.get("XDG_CACHE_HOME") or HOME / ".cache") / "aunori" / "fondo-actual.png"
    dato = str(Path(__file__).resolve().parents[1] / "motor" / "bin" / "aunori-bloqueo")
    tema = json.loads((Path(__file__).resolve().parent / "tema.json").read_text(encoding="utf-8"))
    letra = tema["letra"]
    # los tiempos y curvas, del tema (hyprlock cuenta en décimas de segundo); los puntos de la contraseña
    # llegan con el rebote medido de Aunori (04 §1.5), como todo lo pequeño que llega
    ds = lambda ms: f"{ms / 100:.1f}".rstrip("0").rstrip(".")
    tms, dms = tema["tiempos_ms"], tema["detalles_ms"]
    cur = {**tema["curvas"], **tema.get("sereno_hypr", {}).get("curvas", {})}   # las mismas que las ventanas
    bez = lambda n: ", ".join(f"{v:.2f}" for v in cur[n])
    pesos = {400: "", 600: "SemiBold", 700: "Bold", 800: "ExtraBold"}
    reloj = round(letra["reloj_bloqueo"]["px"] * {"minimo": 0.8, "espacial": 1.3}.get(estilo, 1.0))
    saludo = f"cmd[update:60000] {dato} saludo"
    out = [f"# {MARCA}", "# Bloqueo de Aunori (04 §6.3): lo genera tema/generar_apps.py con el paisaje del día.", "",
           "general {", "    hide_cursor = true", "    ignore_empty_input = true", "    fail_timeout = 1500", "}", "",
           "animations {", "    enabled = true", f"    bezier = entra, {bez('entra')}", f"    bezier = sale, {bez('sale')}",
           f"    bezier = calma, {bez('calma')}", f"    bezier = rebote, {bez('rebote')}",
           f"    animation = fadeIn, 1, {ds(tms['bloquear'])}, entra", f"    animation = fadeOut, 1, {ds(tms['desbloquear'])}, sale",
           f"    animation = inputFieldDots, 1, {ds(dms['golpe'])}, rebote",
           f"    animation = inputFieldColors, 1, {ds(tms['bloquear'])}, calma", f"    animation = inputFieldFade, 1, {ds(tms['bloquear'])}, entra", "}", "",
           # el fondo respira: cada 6 s el siguiente cuadro, con un fundido largo
           "background {", f"    path = {fondo}", f"    color = {_rgba(p['fondo'])}",
           f"    reload_cmd = {dato} respira", "    reload_time = 6", "    crossfade_time = 5.5",
           "    blur_passes = 2", "    blur_size = 5",
           "    noise = 0.012", "    contrast = 1.0", "    brightness = 0.80", "    vibrancy = 0.22", "    vibrancy_darkness = 0.1", "}", ""]
    sombra = ["    shadow_passes = 2", "    shadow_size = 6", f"    shadow_color = {_rgba(p.get('sombra', p['fondo']), 0.5)}", "    shadow_boost = 1.0"]
    # el filo de luz del vidrio (03 §5.1): acento2 → brillo_fin → acento, en diagonal
    filo = f"{_rgba(p['acento2'], 0.34)} {_rgba(p.get('brillo_fin', p['acento2']), 0.46)} {_rgba(p['acento'], 0.30)} 45deg"

    def etiqueta(texto, estilo_letra, color, y, x=0, alinear=("center", "center"), con_sombra=False, px=None):
        l = letra[estilo_letra]
        return (["label {", f"    text = {texto}", f"    color = {color}", f"    font_size = {px or round(l['px'])}",
                 f"    font_family = Nunito {pesos.get(l['peso'], '')}".rstrip(), f"    position = {x}, {y}",
                 f"    halign = {alinear[0]}", f"    valign = {alinear[1]}", "    text_align = center"]
                + (sombra if con_sombra else []) + ["}", ""])

    def caja(w, h, y, alfa=0.44, radio=34, x=0, alinear=("center", "center")):
        return ["shape {", f"    size = {w}, {h}", f"    color = {_rgba(p['vidrio'], alfa)}", f"    rounding = {radio}",
                "    border_size = 1", f"    border_color = {filo}",
                f"    position = {x}, {y}", f"    halign = {alinear[0]}", f"    valign = {alinear[1]}",
                # sombra honda y amplia (03 §5.1): la tarjeta flota sobre el paisaje
                "    shadow_passes = 3", "    shadow_size = 16", f"    shadow_color = {_rgba(p.get('sombra', p['fondo']), 0.44)}", "}", ""]

    fuerte, sec, texto = _rgba(p["texto_fuerte"]), _rgba(p["texto_secundario"]), _rgba(p["texto"])
    # una columna centrada (y positiva = arriba del centro); el reloj se aleja según su tamaño
    y_reloj = 250 + round(reloj * 0.5)
    out += etiqueta("$TIME" if _reloj_24h() else "$TIME12", "reloj_bloqueo", _rgba(p.get("texto_vivo", p["texto_fuerte"])), y_reloj, con_sombra=True, px=reloj)
    out += etiqueta(f"cmd[update:60000] {dato} fecha", "titulo_panel", fuerte, 228, con_sombra=True)
    # la tarjeta de entrada
    out += caja(400, 266, 32)
    out += ["image {", f"    path = {avatar(p)}", "    size = 80", "    rounding = -1", "    border_size = 3",
            f"    border_color = {_rgba(p['acento'])} {_rgba(p['acento2'])} 45deg", "    position = 0, 112",
            "    halign = center", "    valign = center", "}", ""]
    out += etiqueta(saludo, "titulo_vacio", fuerte, 48)
    out += ["input-field {", "    size = 340, 52", "    outline_thickness = 2", "    rounding = 26",
            f"    outer_color = {_rgba(p['acento'])} {_rgba(p['acento2'])} 45deg", f"    inner_color = {_rgba(p['vidrio_elevado'], 0.92)}",
            f"    font_color = {_rgba(p['texto_fuerte'])}", f"    check_color = {_rgba(p['acento2'])} {_rgba(p['acento'])} 120deg",
            f"    fail_color = {_rgba(p['error'])}", f"    capslock_color = {_rgba(p['aviso'])}", "    fade_on_empty = false",
            "    dots_size = 0.24", "    dots_spacing = 0.32", "    dots_center = true",
            '    placeholder_text = <span foreground="##' + p["texto_secundario"].lstrip("#") + '">' + _t("Escribe tu contraseña") + '</span>',
            f'    fail_text = <b>{_t("Contraseña incorrecta")}</b> · {_t("intento")} $ATTEMPTS', "    font_family = Nunito",
            "    position = 0, -12", "    halign = center", "    valign = center", "}", ""]
    out += etiqueta(f"cmd[update:2000] {dato} teclado", "meta", texto, -66)
    # debajo: lo próximo y la música (siempre dicen algo)
    out += caja(400, 68, -152, radio=32)
    out += etiqueta(f"cmd[update:60000] {dato} proximo", "control", fuerte, -140, px=15)
    out += etiqueta(f"cmd[update:5000] {dato} musica", "meta", texto, -165)
    # abajo a la derecha, discreto: batería y red
    out += etiqueta(f"cmd[update:30000] {dato} bateria", "meta", fuerte, 58, -40, ("right", "bottom"), con_sombra=True, px=13)
    out += etiqueta(f"cmd[update:30000] {dato} red", "meta", texto, 36, -40, ("right", "bottom"), con_sombra=True)
    return "\n".join(out)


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


def generar(paisaje: str, variante: int, momento: dt.datetime, aplicar: bool) -> list[str]:
    datos = g.fuente()
    dia = g.paleta_dia(paisaje, variante, datos)
    ahora = g.paleta(paisaje, variante, momento, datos=datos)["colores"]
    cursor = datos["paisajes"].get(paisaje, datos["paisajes"]["tierra"])["cursor"]
    archivos = {"kitty/aunori-colores.conf": kitty(paisaje, ahora), "gtk/gtk.css": gtk(dia),
                "kde/Aunori.colors": kde(dia), "cursor.txt": cursor + "\n"}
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
    hecho.append(f"kitty: {_recargar_kitty()} ventanas recargadas")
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
    if not SIN_SISTEMA:
        _aplicar_kdeglobals(archivos["kde/Aunori.colors"], icono)
    hecho.append(_t("Qt/KDE: esquema escrito y aplicado") if not SIN_SISTEMA else _t("Qt/KDE: esquema escrito"))
    px = _cursor_px()
    _correr("gsettings", "set", "org.gnome.desktop.interface", "cursor-theme", cursor)
    _correr("gsettings", "set", "org.gnome.desktop.interface", "cursor-size", str(px))
    _escribir(HOME / ".icons" / "default" / "index.theme", f"# {MARCA}\n[Icon Theme]\nInherits={cursor}\n")
    _correr("hyprctl", "setcursor", cursor, str(px))
    hecho.append(f"cursor: {cursor} ({px} px)")
    estilo = _estilo_bloqueo()
    _escribir(CACHE.parent / "hyprlock.conf", hyprlock(dia, estilo))
    hecho.append(f"bloqueo: estilo {estilo}")
    return hecho


def solo_kitty(paisaje: str, variante: int, momento: dt.datetime) -> list[str]:
    """Solo kitty, para el paso de la hora (cada 15 min): reescribe si cambió y recarga."""
    p = g.paleta(paisaje, variante, momento)["colores"]
    texto = kitty(paisaje, p)
    destino = CONFIG / "kitty" / "aunori-colores.conf"
    try:
        if destino.read_text(encoding="utf-8") == texto:
            return ["kitty: sin cambios"]
    except OSError:
        pass
    _escribir(destino, texto)
    return [f"kitty: {_recargar_kitty()} ventanas recargadas"]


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
