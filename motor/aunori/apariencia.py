# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «apariencia» (07 §1.1, 03 §11): paisaje, variante, hora, efectos y movimiento.

Cada cambio escribe ajustes.json → apariencia (el shell lo vigila) y, si toca colores,
regenera kitty, GTK, Qt/KDE y el cursor (tema/generar_apps.py --aplicar).
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from . import datos, idioma
from .acciones import accion, lectura
from .base import Resultado, ruta_repo

# Cielo («montana») ya no se ofrece (03 §3): sigue en fuente.json y en el esquema para que quien ya
# lo tenía elegido lo conserve hasta que cambie de tema
PAISAJES = ("tierra", "pradera", "bosque", "mar")
NOMBRES = {"tierra": "Ámbar", "pradera": "Flor", "bosque": "Bosque", "mar": "Mar"}   # ids internos → nombres visibles
ESTILOS_VIVOS = ("seda", "velo", "flujo", "bruma")
ESTILOS_FONDO = ("seda", "velo", "flujo", "bruma", "imagen")
NOMBRES_ESTILO = {"seda": "Seda", "velo": "Velo", "flujo": "Flujo", "bruma": "Bruma", "imagen": "Imagen propia"}
CLIMAS_FONDO = ("auto", "ninguno", "despejado", "nublado", "lluvia")
NOMBRES_CLIMA = {"auto": "Automático", "ninguno": "Sin reactividad", "despejado": "Soleado", "nublado": "Nublado", "lluvia": "Lluvioso"}
RITMOS = ("manual", "dia", "hora")
NOMBRES_RITMO = {"manual": "Manual", "dia": "Ciclo del día", "hora": "Cada hora"}
EFECTOS = ("fuerte", "equilibrado", "suave", "ninguno")


def _tema(modulo: str):
    """Importa un generador de tema/ sin escribir bytecode."""
    sys.dont_write_bytecode = True
    d = str(ruta_repo() / "tema")
    if d not in sys.path:
        sys.path.insert(0, d)
    return importlib.import_module(modulo)


def ajustes() -> dict[str, Any]:
    return datos.cargar("ajustes")[0]


def _leer(clave: str):
    fabrica = {"bloqueo": "clasico", "profundidad": True, "sonidos": True, "sugerencias": True, "transparencia": 32,
               "estilo_fondo": "seda", "fondo_imagen": "", "imagen_paleta": True, "atmosfera_entorno": True,
               "clima_fondo": "auto", "ritmo": "manual", "botones": {"atajos": True, "apagado": True},
               "lite": False}
    return lambda: ajustes()["apariencia"].get(clave, fabrica.get(clave))


def dias(momento: dt.datetime, inicio: int = 0) -> int:
    """El día de «momento», contado desde 1970; empieza a la hora «inicio» (los paisajes, a las 4:00)."""
    return (momento - dt.timedelta(hours=inicio)).date().toordinal() - dt.date(1970, 1, 1).toordinal()


def vuelta(ap: dict[str, Any]) -> list[str]:
    """Los paisajes que se turnan cada día (03 §3.2.1)."""
    return [p for p in ap.get("vuelta") or PAISAJES if p in PAISAJES] or ["tierra"]


def dia_del_paisaje() -> int | None:
    """El día en que se puso el paisaje de la vuelta, como dias(), o None si aún no se sabe."""
    from .base import state_dir
    try:
        texto = (state_dir() / "paisaje-dia").read_text().strip()
        return dt.date.fromisoformat(texto).toordinal() - dt.date(1970, 1, 1).toordinal()
    except (OSError, ValueError):
        return None


def anotar_dia_del_paisaje(dia: int) -> None:
    from .base import escribir_atomico, state_dir
    state_dir().mkdir(parents=True, exist_ok=True)
    escribir_atomico(state_dir() / "paisaje-dia", (dt.date(1970, 1, 1) + dt.timedelta(days=dia)).isoformat() + "\n")


def objetivo_ritmo(ap: dict[str, Any], momento: dt.datetime) -> tuple[str, str, str, str] | None:
    """Devuelve (paisaje, estilo, marca, etiqueta) según el modo automático («dia» o «hora»).

    Ciclo del día:
      - Mañana fría (6–10 h): Mar + Velo
      - Día verde (11–14 h): Bosque + Flujo
      - Tarde calurosa (15–17 h): Ámbar + Seda
      - Atardecer rosa (18–20 h): Flor + Seda
      - Noche oscura (21–5 h): Mar (nocturno) + Bruma
    """
    ritmo = ap.get("ritmo", "manual")
    h = momento.hour
    if ritmo == "dia":
        if 6 <= h < 11:
            return ("mar", "velo", f"{momento.date().isoformat()}-manana", "Mañana fría")
        if 11 <= h < 15:
            return ("bosque", "flujo", f"{momento.date().isoformat()}-dia", "Día verde")
        if 15 <= h < 18:
            return ("tierra", "seda", f"{momento.date().isoformat()}-tarde", "Tarde calurosa")
        if 18 <= h < 21:
            return ("pradera", "seda", f"{momento.date().isoformat()}-atardecer", "Atardecer rosa")
        dia_noche = (momento - dt.timedelta(hours=6)).date().isoformat()
        return ("mar", "bruma", f"{dia_noche}-noche", "Noche oscura")
    if ritmo == "hora":
        est = ESTILOS_VIVOS[h % len(ESTILOS_VIVOS)]
        pais = ("mar", "bosque", "tierra", "pradera")[(h + dias(momento)) % 4]
        return (pais, est, momento.strftime("%Y-%m-%d-%H"), "Cada hora")
    return None


def _paisaje_efectivo(ap: dict[str, Any]) -> str:
    """Si hay imagen propia con paleta automática activa y su tabla existe, usa «imagen»."""
    if ap.get("estilo_fondo") == "imagen" and ap.get("imagen_paleta", True) and ap.get("fondo_imagen"):
        if Path(ap["fondo_imagen"]).expanduser().is_file():
            try:
                pi = _tema("paleta_imagen")
                if not pi.ruta_tabla().is_file():
                    pi.generar_tabla(Path(ap["fondo_imagen"]).expanduser())
                return "imagen"
            except Exception:  # noqa: BLE001
                pass
    return ap["paisaje"]


def _poner(clave: str, colores: bool, solo_kitty: bool = False):
    def aplicar(v: Any) -> None:
        a = ajustes()
        a["apariencia"][clave] = v
        datos.guardar("ajustes", a)
        if colores:
            aplicar_colores(a["apariencia"], solo_kitty=solo_kitty)
        else:
            _hypr()
    return aplicar


def _hypr(momento: dt.datetime | None = None) -> None:
    """Hyprland sigue a la apariencia: bordes, sombras y animaciones."""
    from . import hypr
    hypr.generar(aplicar=True, momento=momento)


def _teclado_rgb(ap: dict[str, Any], momento: dt.datetime, guardar: bool = False, forzar: bool = False) -> None:
    """Sincroniza el color del teclado RGB (si existe y tiene permisos) con la paleta activa."""
    try:
        t = _tema("teclado_rgb")
        brillo = int(ap.get("teclado_brillo", t.BRILLO_MINIMO))
        p_ef = _paisaje_efectivo(ap)
        var_ef = 0 if p_ef == "imagen" else ap["variante"]
        t.aplicar(p_ef, var_ef, momento, brillo=brillo, guardar=guardar, forzar=forzar)
    except Exception:  # noqa: BLE001 — sin teclado RGB o sin permisos udev nunca rompe el tema
        pass


def aplicar_colores(ap: dict[str, Any], solo_kitty: bool = False, momento: dt.datetime | None = None) -> list[str]:
    g = _tema("generar_apps")
    momento = momento or dt.datetime.now().astimezone()
    if not ap.get("sigue_hora", True):
        momento = momento.replace(hour=13, minute=0)   # sin seguir la hora: la paleta de día
    p_ef = _paisaje_efectivo(ap)
    var_ef = 0 if p_ef == "imagen" else ap["variante"]
    _hypr(momento)
    _teclado_rgb(ap, momento, guardar=not solo_kitty)
    if solo_kitty:
        return g.solo_kitty(p_ef, var_ef, momento)
    return g.generar(p_ef, var_ef, momento, aplicar=True)


def _uno_de(opciones: tuple[str, ...], que: str):
    def v(args: list[str]) -> str:
        if len(args) != 1 or args[0] not in opciones:
            raise ValueError(idioma.t("Elige {que}: {opciones}.", que=idioma.t(que), opciones=", ".join(opciones)))
        return args[0]
    return v


def _si_no(args: list[str]) -> bool:
    if len(args) != 1 or args[0].lower() not in ("si", "sí", "no", "on", "off", "yes", "y", "sim", "sì", "да", "д", "não", "nao", "нет", "н"):
        raise ValueError(idioma.t("Di «sí» o «no»."))
    return args[0].lower() in ("si", "sí", "on", "yes", "y", "sim", "sì", "да", "д")


def _variante(args: list[str]) -> int:
    if len(args) != 1 or args[0] not in ("0", "1", "2"):
        raise ValueError(idioma.t("La variante es 0 (base), 1 o 2."))
    return int(args[0])


def _paisaje(args: list[str]) -> str:
    """Un paisaje, o «siguiente»: el que sigue en la vuelta (atajo «Siguiente paisaje», 09 §5.4)."""
    if args == ["siguiente"]:
        ap = ajustes()["apariencia"]
        v = vuelta(ap)
        return v[(v.index(ap["paisaje"]) + 1) % len(v)] if ap["paisaje"] in v else v[0]
    return _uno_de(PAISAJES, "un paisaje")(args)


accion(id="apa.paisaje", area="apariencia", orden="paisaje", resumen="Paisaje",
       uso="<" + "|".join(PAISAJES) + "|siguiente>", validar=_paisaje,
       leer=_leer("paisaje"), aplicar=_poner("paisaje", True),
       verificar=lambda v: _leer("paisaje")() == v and _kitty_al_dia(), describir=lambda v: idioma.t(NOMBRES.get(v, v)))
accion(id="apa.variante", area="apariencia", orden="variante", resumen="Variante de acento",
       uso="<0|1|2>", validar=_variante, leer=_leer("variante"), aplicar=_poner("variante", True),
       verificar=lambda v: _leer("variante")() == v and _kitty_al_dia(), describir=str)
accion(id="apa.hora", area="apariencia", orden="hora", resumen="Los colores siguen la hora",
       uso="<sí|no>", validar=_si_no, leer=_leer("sigue_hora"), aplicar=_poner("sigue_hora", True),
       verificar=lambda v: _leer("sigue_hora")() == v, describir=lambda v: idioma.t("sí") if v else idioma.t("no"))
accion(id="apa.diario", area="apariencia", orden="diario", resumen="Paisaje distinto cada día",
       uso="<sí|no>", validar=_si_no, leer=_leer("diario"), aplicar=_poner("diario", False),
       verificar=lambda v: _leer("diario")() == v, describir=lambda v: idioma.t("sí") if v else idioma.t("no"))
accion(id="apa.luz", area="apariencia", orden="luz", resumen="Luz y movimiento",
       uso="<" + "|".join(EFECTOS) + ">", validar=_uno_de(EFECTOS, "un nivel"),
       leer=_leer("efectos"), aplicar=_poner("efectos", False),
       verificar=lambda v: _leer("efectos")() == v, describir=lambda v: idioma.t(str(v)))
accion(id="apa.bloqueo", area="apariencia", orden="bloqueo", resumen="Estilo del bloqueo",
       uso="<clasico|espacial|minimo>", validar=_uno_de(("clasico", "espacial", "minimo"), "un estilo"),
       leer=_leer("bloqueo"), aplicar=_poner("bloqueo", False),   # la pantalla de bloqueo lo lee al abrirse
       verificar=lambda v: _leer("bloqueo")() == v,
       describir=lambda v: idioma.t({"clasico": "Clásico", "espacial": "Espacial", "minimo": "Mínimo"}.get(v, str(v))))
accion(id="apa.lite", area="apariencia", orden="lite", resumen="Modo lite",
       uso="<sí|no>", validar=_si_no, leer=_leer("lite"), aplicar=_poner("lite", False),
       verificar=lambda v: _leer("lite")() == v, describir=lambda v: idioma.t("sí") if v else idioma.t("no"))
accion(id="apa.mov", area="apariencia", orden="reducido", resumen="Movimiento reducido",
       uso="<sí|no>", validar=_si_no, leer=_leer("movimiento_reducido"), aplicar=_poner("movimiento_reducido", False),
       verificar=lambda v: _leer("movimiento_reducido")() == v, describir=lambda v: idioma.t("sí") if v else idioma.t("no"))


def _kitty_al_dia() -> bool:
    """kitty tiene el fondo de la paleta pedida (03 §12: ningún color de otro tema)."""
    from .base import xdg_dir
    ap = ajustes()["apariencia"]
    g = _tema("generar_paletas")
    momento = dt.datetime.now().astimezone()
    if not ap.get("sigue_hora", True):
        momento = momento.replace(hour=13, minute=0)
    fondo = g.paleta(_paisaje_efectivo(ap), 0 if _paisaje_efectivo(ap) == "imagen" else ap["variante"], momento)["colores"]["fondo"]
    try:
        texto = (xdg_dir("XDG_CONFIG_HOME", ".config") / "kitty" / "aunori-colores.conf").read_text()
    except OSError:
        return False
    return f"background {fondo}" in texto


def _validar_imagen(args: list[str]) -> str:
    if not args:
        raise ValueError(idioma.t("Indica una imagen o «quitar»."))
    bruto = " ".join(args).strip()
    if bruto.lower() in ("quitar", "ninguna", "borrar"):
        return ""
    p = Path(bruto).expanduser().resolve()
    if not p.is_file():
        raise ValueError(idioma.t("No encuentro la imagen «{ruta}».", ruta=bruto))
    pi = _tema("paleta_imagen")
    if p.suffix.lower() not in pi.EXTENSIONES:
        raise ValueError(idioma.t("Usa una imagen PNG, JPG, WebP o BMP."))
    return str(p)


def _poner_imagen(ruta: str) -> None:
    a = ajustes()
    ap = a["apariencia"]
    ap["fondo_imagen"] = ruta
    if ruta:
        ap["estilo_fondo"] = "imagen"
        if ap.get("imagen_paleta", True):
            _tema("paleta_imagen").generar_tabla(Path(ruta))
    elif ap.get("estilo_fondo") == "imagen":
        ap["estilo_fondo"] = "seda"
    datos.guardar("ajustes", a)
    aplicar_colores(ap)


def _poner_estilo(v: str) -> None:
    a = ajustes()
    ap = a["apariencia"]
    ap["estilo_fondo"] = v
    if v == "imagen" and ap.get("fondo_imagen") and Path(ap["fondo_imagen"]).expanduser().is_file() and ap.get("imagen_paleta", True):
        _tema("paleta_imagen").generar_tabla(Path(ap["fondo_imagen"]).expanduser())
    datos.guardar("ajustes", a)
    aplicar_colores(ap)


def _elegir_imagen(args: list[str]) -> Resultado:
    """Abre un selector nativo de archivos para elegir una imagen de fondo."""
    if not shutil.which("zenity"):
        return Resultado(False, idioma.t("Instala zenity o usa «aunori apariencia imagen <ruta>»."), {"sin_reintento": True})
    inicio = next((d for d in (Path.home() / "Imágenes", Path.home() / "Pictures", Path.home()) if d.is_dir()), Path.home())
    env = dict(os.environ)
    env.setdefault("QT_QPA_PLATFORMTHEME", "kde")
    r = subprocess.run(
        ["zenity", "--file-selection", f"--title={idioma.t('Elegir imagen de fondo')}",
         f"--filename={inicio}/",
         "--file-filter=Imágenes | *.png *.jpg *.jpeg *.webp *.bmp *.PNG *.JPG *.JPEG *.WEBP"],
        capture_output=True, text=True, env=env, timeout=300,
    )
    ruta = (r.stdout or "").strip()
    if r.returncode != 0 or not ruta:
        return Resultado(True, idioma.t("Sin cambios."))
    try:
        v = _validar_imagen([ruta])
        _poner_imagen(v)
    except Exception as e:  # noqa: BLE001
        return Resultado(False, str(e))
    return Resultado(True, idioma.t("Imagen de fondo: {nombre}.", nombre=Path(v).name), {"imagen": v})


accion(id="apa.fondo", area="apariencia", orden="fondo", resumen="Estilo del fondo",
       uso="<" + "|".join(ESTILOS_FONDO) + ">", validar=_uno_de(ESTILOS_FONDO, "un estilo de fondo"),
       leer=_leer("estilo_fondo"), aplicar=_poner_estilo,
       verificar=lambda v: _leer("estilo_fondo")() == v,
       describir=lambda v: idioma.t(NOMBRES_ESTILO.get(v, str(v))))
accion(id="apa.imagen", area="apariencia", orden="imagen", resumen="Imagen de fondo",
       uso="<ruta|quitar>", validar=_validar_imagen, leer=_leer("fondo_imagen"), aplicar=_poner_imagen,
       verificar=lambda v: _leer("fondo_imagen")() == v,
       describir=lambda v: Path(v).name if v else idioma.t("ninguna"))
accion(id="apa.imagen_paleta", area="apariencia", orden="imagen-paleta", resumen="Colores de la imagen",
       uso="<sí|no>", validar=_si_no, leer=_leer("imagen_paleta"), aplicar=_poner("imagen_paleta", True),
       verificar=lambda v: _leer("imagen_paleta")() == v,
       describir=lambda v: idioma.t("sí") if v else idioma.t("no"))
accion(id="apa.atmosfera", area="apariencia", orden="atmosfera", resumen="Atmósfera por entorno",
       uso="<sí|no>", validar=_si_no, leer=_leer("atmosfera_entorno"), aplicar=_poner("atmosfera_entorno", False),
       verificar=lambda v: _leer("atmosfera_entorno")() == v,
       describir=lambda v: idioma.t("sí") if v else idioma.t("no"))
def _poner_ritmo(v: str) -> None:
    from .base import state_dir
    a = ajustes()
    ap = a["apariencia"]
    ap["ritmo"] = v
    momento = dt.datetime.now().astimezone()
    obj = objetivo_ritmo(ap, momento)
    if obj:
        pais, est, marca, _ = obj
        ap["paisaje"] = pais
        if ap.get("estilo_fondo") != "imagen":
            ap["estilo_fondo"] = est
        if v == "dia":
            ap["sigue_hora"] = True
        state_dir().mkdir(parents=True, exist_ok=True)
        (state_dir() / "ritmo-marca").write_text(marca + "\n")
    datos.guardar("ajustes", a)
    if obj:
        aplicar_colores(ap, momento=momento)
    else:
        _hypr()


accion(id="apa.clima_fondo", area="apariencia", orden="clima", resumen="Clima del fondo",
       uso="<" + "|".join(CLIMAS_FONDO) + ">", validar=_uno_de(CLIMAS_FONDO, "un clima"),
       leer=_leer("clima_fondo"), aplicar=_poner("clima_fondo", False),
       verificar=lambda v: _leer("clima_fondo")() == v,
       describir=lambda v: idioma.t(NOMBRES_CLIMA.get(v, str(v))))
accion(id="apa.ritmo", area="apariencia", orden="ritmo", resumen="Cambio automático de fondo y tema",
       uso="<" + "|".join(RITMOS) + ">", validar=_uno_de(RITMOS, "un modo"),
       leer=_leer("ritmo"), aplicar=_poner_ritmo,
       verificar=lambda v: _leer("ritmo")() == v,
       describir=lambda v: idioma.t(NOMBRES_RITMO.get(v, str(v))))


def estado(args: list[str]) -> Resultado:
    ap = ajustes()["apariencia"]
    return Resultado(True, idioma.t("Paisaje {paisaje}, variante {variante}, efectos {efectos}.",
                                    paisaje=idioma.t(NOMBRES[ap["paisaje"]]), variante=ap["variante"],
                                    efectos=idioma.t(ap["efectos"])), ap)


lectura(area="apariencia", orden="elegir-imagen", resumen="Elegir una imagen de fondo", mientras="Elige la imagen en la ventana.")
LECTURAS = {"estado": estado, "elegir-imagen": _elegir_imagen}


for _c, _o, _r in (("profundidad", "profundidad", "Fondo vivo"),
                   ("sonidos", "sonidos", "Sonidos del sistema"),
                   ("sugerencias", "sugerencias", "Sugerencias al copiar")):
    accion(id=f"apa.{_o}", area="apariencia", orden=_o, resumen=_r, uso="<sí|no>", validar=_si_no,
           leer=_leer(_c), aplicar=_poner(_c, False), verificar=(lambda c: lambda v: _leer(c)() == v)(_c),
           describir=lambda v: idioma.t("sí") if v else idioma.t("no"))


def _transparencia(args: list[str]) -> int:
    if len(args) != 1 or not args[0].lstrip("-").isdigit() or not 0 <= int(args[0]) <= 40:
        raise ValueError(idioma.t("Di la transparencia: 0 a 40 (%)."))
    return int(args[0])


accion(id="apa.transparencia", area="apariencia", orden="transparencia", resumen="Transparencia de ventanas, menús y paneles",
       uso="<0–40>", validar=_transparencia, leer=lambda: ajustes()["apariencia"].get("transparencia", 32),
       aplicar=_poner("transparencia", True, solo_kitty=True),
       verificar=lambda v: ajustes()["apariencia"].get("transparencia", 32) == v,
       describir=lambda v: f"{v} %")


def _boton(args: list[str]) -> dict[str, bool]:
    """Botones opcionales de la barra (09 §3.3): Rendimiento, Atajos, Portapapeles y Apagado."""
    if len(args) != 2 or args[0] not in ("rendimiento", "atajos", "apagado", "portapapeles"):
        raise ValueError(idioma.t("Uso: aunori apariencia boton <rendimiento|atajos|apagado|portapapeles> <sí|no>."))
    b = dict(_leer("botones")())
    b[args[0]] = _si_no(args[1:])
    return b


accion(id="apa.boton", area="apariencia", orden="boton", resumen="Botones de la barra",
       uso="<rendimiento|atajos|apagado|portapapeles> <sí|no>", validar=_boton, leer=_leer("botones"), aplicar=_poner("botones", False),
       verificar=lambda v: _leer("botones")() == v,
       describir=lambda v: ", ".join(k for k, x in v.items() if x) or idioma.t("ninguno") if isinstance(v, dict) else str(v))


MOSAICOS = ("wifi", "bt", "nm", "luz", "avion", "vpn", "microfono", "perfil", "despierto", "lite")
MOSAICOS_FABRICA = ["wifi", "bt", "nm", "luz"]


def _teclado_brillo(args: list[str]) -> int:
    if len(args) != 1 or not args[0].lstrip("-").isdigit() or not 0 <= int(args[0]) <= 100:
        raise ValueError(idioma.t("Di el brillo del teclado: 0 (apagado) a 100 (%)."))
    return int(args[0])


def _poner_teclado_brillo(v: int) -> None:
    a = ajustes()
    a["apariencia"]["teclado_brillo"] = v
    datos.guardar("ajustes", a)
    momento = dt.datetime.now().astimezone()
    if not a["apariencia"].get("sigue_hora", True):
        momento = momento.replace(hour=13, minute=0)
    _teclado_rgb(a["apariencia"], momento, guardar=True, forzar=True)


accion(id="apa.teclado_brillo", area="apariencia", orden="teclado_brillo", resumen="Brillo del teclado RGB",
       uso="<0–100>", validar=_teclado_brillo,
       leer=lambda: ajustes()["apariencia"].get("teclado_brillo", 10),
       aplicar=_poner_teclado_brillo,
       verificar=lambda v: ajustes()["apariencia"].get("teclado_brillo", 10) == v,
       describir=lambda v: idioma.t("apagado") if v == 0 else f"{v} %")


def _mosaicos(args: list[str]) -> list[str]:
    """Mosaicos visibles del Centro de control, en orden (09 §3.4); «fabrica» los restaura."""
    if args == ["fabrica"]:
        return list(MOSAICOS_FABRICA)
    if len(args) != 1:
        raise ValueError(idioma.t("Uso: aunori apariencia mosaicos <id,id,…|fabrica>."))
    l = [x.strip() for x in args[0].split(",") if x.strip()]
    malos = [x for x in l if x not in MOSAICOS]
    if malos or not l or len(set(l)) != len(l):
        raise ValueError(idioma.t("Mosaicos: {lista} (al menos uno, sin repetir).", lista=", ".join(MOSAICOS)))
    return l


accion(id="apa.mosaicos", area="apariencia", orden="mosaicos", resumen="Centro de control",
       uso="<id,id,…|fabrica>", validar=_mosaicos,
       leer=lambda: ajustes()["apariencia"].get("mosaicos", list(MOSAICOS_FABRICA)),
       aplicar=_poner("mosaicos", False), verificar=lambda v: ajustes()["apariencia"].get("mosaicos") == v,
       describir=lambda v: ", ".join(v) if isinstance(v, list) else str(v),
       nota="qué mosaicos se ven y en qué orden: " + ", ".join(MOSAICOS))
