# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «apariencia» (07 §1.1, 03 §11): paisaje, variante, hora, efectos y movimiento.

Cada cambio escribe ajustes.json → apariencia (el shell lo vigila) y, si toca colores,
regenera kitty, GTK, Qt/KDE y el cursor (tema/generar_apps.py --aplicar).
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import sys
from typing import Any

from . import datos, idioma
from .acciones import accion
from .base import Resultado, ruta_repo

PAISAJES = ("tierra", "pradera", "bosque", "mar", "montana")
NOMBRES = {"tierra": "Ámbar", "pradera": "Flor", "bosque": "Bosque", "mar": "Mar", "montana": "Cielo"}   # ids internos → nombres visibles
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
    fabrica = {"bloqueo": "clasico", "profundidad": True, "sonidos": True, "transparencia": 32,
               "botones": {"atajos": True, "apagado": True}}
    return lambda: ajustes()["apariencia"].get(clave, fabrica.get(clave))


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


def aplicar_colores(ap: dict[str, Any], solo_kitty: bool = False, momento: dt.datetime | None = None) -> list[str]:
    g = _tema("generar_apps")
    momento = momento or dt.datetime.now().astimezone()
    if not ap.get("sigue_hora", True):
        momento = momento.replace(hour=13, minute=0)   # sin seguir la hora: la paleta de día
    _hypr(momento)
    if solo_kitty:
        return g.solo_kitty(ap["paisaje"], ap["variante"], momento)
    return g.generar(ap["paisaje"], ap["variante"], momento, aplicar=True)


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
        vuelta = [p for p in ap.get("vuelta") or PAISAJES if p in PAISAJES] or list(PAISAJES)
        return vuelta[(vuelta.index(ap["paisaje"]) + 1) % len(vuelta)] if ap["paisaje"] in vuelta else vuelta[0]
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
       leer=_leer("bloqueo"), aplicar=_poner("bloqueo", True),
       verificar=lambda v: _leer("bloqueo")() == v,
       describir=lambda v: idioma.t({"clasico": "Clásico", "espacial": "Espacial", "minimo": "Mínimo"}.get(v, str(v))))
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
    fondo = g.paleta(ap["paisaje"], ap["variante"], momento)["colores"]["fondo"]
    try:
        texto = (xdg_dir("XDG_CONFIG_HOME", ".config") / "kitty" / "aunori-colores.conf").read_text()
    except OSError:
        return False
    return f"background {fondo}" in texto


def estado(args: list[str]) -> Resultado:
    ap = ajustes()["apariencia"]
    return Resultado(True, idioma.t("Paisaje {paisaje}, variante {variante}, efectos {efectos}.",
                                    paisaje=idioma.t(NOMBRES[ap["paisaje"]]), variante=ap["variante"],
                                    efectos=idioma.t(ap["efectos"])), ap)


LECTURAS = {"estado": estado}


for _c, _o, _r in (("profundidad", "profundidad", "Fondo vivo"),
                   ("sonidos", "sonidos", "Sonidos del sistema")):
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


MOSAICOS = ("wifi", "bt", "nm", "luz", "avion", "vpn", "microfono", "punto", "ecualizador", "perfil", "desechable", "despierto")
MOSAICOS_FABRICA = ["wifi", "bt", "nm", "luz"]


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
       describir=lambda v: ", ".join(v) if isinstance(v, list) else str(v))
