# SPDX-License-Identifier: GPL-3.0-or-later
"""Áreas «ventana» y «escritorio» (13 §5.10): lo mismo que sus atajos, también con una ventana por su nombre.

  aunori ventana cerrar|ir|completa|maximizar|flotar|division|especial ["<cuál>"]
  aunori ventana mover <1–9|siguiente|anterior|libre|otra-pantalla> ["<cuál>"]
  aunori escritorio ir <1–9|siguiente|anterior|ultimo|nuevo|inicio|especial>
  aunori escritorio pasar                    el entorno, a la otra pantalla
  aunori escritorio cerrar-todo              todas las ventanas (pregunta)

«Cuál» es la app o parte del título; sin decirla, la de enfrente. Lo hace la parte Lua del escritorio
(AUNORI.atajos y AUNORI.escritorios): queda igual que con el teclado.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from typing import Any

from . import abrir, idioma
from .acciones import accion
from .base import ejecutar
from .entornos import _esperar, _hypr

ENFRENTE = {"", "esta", "ventana", "esta ventana", "actual", "activa", "enfrente", "de enfrente", "this", "window", "this window", "current", "janela",
            "esta janela", "finestra", "questa finestra", "окно", "это окно"}
# orden → (atajo de hypr/lua/07-atajos.lua)
ATAJO = {"completa": "completa", "maximizar": "maximizar", "flotar": "flotante", "division": "division", "especial": "al-especial"}


def _sin_sistema() -> bool:
    return os.environ.get("AUNORI_SIN_SISTEMA") == "1"


def _activa() -> dict[str, Any]:
    if _sin_sistema():
        return {}
    try:
        v = json.loads(ejecutar(["hyprctl", "activewindow", "-j"], timeout=3).stdout or "{}")
        return v if v.get("address") else {}
    except (ValueError, OSError, subprocess.TimeoutExpired):
        return {}


def _nombre(c: dict[str, Any]) -> str:
    """Cómo se le dice a una ventana: el nombre de su app."""
    app = next((a for a in abrir.instaladas() if abrir._es_de(c, a)), None) if c.get("class") else None
    return app["nombre"] if app else str(c.get("class") or c.get("title") or idioma.t("la ventana"))


def _es_juego(c: dict[str, Any]) -> bool:
    from . import juegos
    try:
        return juegos.de_ventana(str(c.get("class") or ""), str(c.get("title") or ""), juegos.listar()) is not None
    except (OSError, ValueError):
        return False


def _cual(dicho: str) -> str:
    """Lo que se nombró, sin «la ventana de»."""
    q = re.sub(r"^(?:el|la|las|los|the|my|mi|a|o)\s+", "", abrir.plano(dicho))
    q = re.sub(r"^(?:ventanas?|pestana|windows?|janela|finestra|app)\s+(?:de\s+|del\s+|of\s+|do\s+|di\s+)?(?:la\s+|el\s+|the\s+)?(?=\S)", "", q)
    return re.sub(r"\s+windows?$", "", q)


def es_ventana(dicho: str) -> bool:
    """¿Se nombró una ventana? «la ventana» siempre lo es: si no hay ninguna, lo dice el motor al momento."""
    return _cual(dicho) in ENFRENTE or bool(buscar(dicho))


def buscar(dicho: str) -> list[dict[str, Any]]:
    """Las ventanas que se nombraron, de la más reciente a la más vieja; sin nombre, la de enfrente."""
    q = _cual(dicho)
    if q in ENFRENTE:
        v = _activa()
        if not v and not _sin_sistema():
            raise ValueError(idioma.t("No hay una ventana enfrente."))
        return [v] if v else []
    cs = sorted((c for c in abrir._clientes() if c.get("mapped", True)), key=lambda c: c.get("focusHistoryID", 99))
    titulo = lambda c: abrir.plano(str(c.get("title") or ""))  # noqa: E731
    suyas = [c for c in cs if f" {q} " in f" {titulo(c)} "] if len(q) >= 3 else []      # «YouTube Music», aunque esté en Zen
    if not suyas:
        try:
            app = abrir.resolver_app(q)
            suyas = [c for c in cs if abrir._es_de(c, app)]
        except ValueError:
            suyas = [c for c in cs if q in (abrir.plano(str(c.get("class") or "")),)]
    if not suyas and not _sin_sistema():
        raise ValueError(idioma.t("No hay una ventana de «{cual}».", cual=dicho))
    return suyas


def _val(orden: str):
    def v(args: list[str]) -> dict[str, Any]:
        cs = buscar(" ".join(args))
        if orden != "cerrar":
            cs = cs[:1]                                  # de varias, la última que se usó
        elif len(cs) > 1:
            raise ValueError(idioma.t("Hay {n} ventanas de «{cual}»: ve a la que quieras cerrar, o cierra la app entera.",
                                      n=len(cs), cual=" ".join(args)))
        return {"ventana": cs[0]["address"] if cs else "", "nombre": _nombre(cs[0]) if cs else idioma.t("la ventana"),
                "juego": bool(cs) and _es_juego(cs[0])}
    return v


def _al_frente(direccion: str) -> None:
    """Los atajos actúan sobre la ventana con el foco: si se nombró otra, primero se va a ella."""
    if direccion and _activa().get("address") != direccion:
        _hypr(f'AUNORI.escritorios.ir_a_ventana("{direccion}")')
        _esperar(lambda: _activa().get("address") == direccion, 1.5)


def cerrar(direcciones: list[str], nombre: str) -> None:
    """Le pide cerrarse a cada una, como con su ×; si alguna se queda (quiere guardar algo), lo dice."""
    if _sin_sistema() or not direcciones:
        return
    for d in direcciones:
        _hypr(f'hl.dispatch(hl.dsp.window.close({{ window = "address:{d}" }}))')
    if not _esperar(lambda: not {c.get("address") for c in abrir._clientes()} & set(direcciones), 3):
        raise ValueError(idioma.t("{app} sigue abierta: quizá quiere que guardes algo.", app=nombre))


def _hacer(orden: str):
    def h(v: dict[str, Any]) -> None:
        if _sin_sistema():
            return
        if orden == "cerrar":
            cerrar([v["ventana"]], v["nombre"])
            return
        if orden == "ir":
            _hypr(f'AUNORI.escritorios.ir_a_ventana("{v["ventana"]}")')
            return
        _al_frente(v["ventana"])
        _hypr(f'AUNORI.atajos.correr("{ATAJO[orden]}")')
    return h


_DESC = lambda v: v["nombre"] if isinstance(v, dict) else ""  # noqa: E731

accion(id="ventana.cerrar", area="ventana", orden="cerrar", resumen="Cerrar la ventana", uso='["<app o título>"]', validar=_val("cerrar"),
       leer=lambda: None, aplicar=_hacer("cerrar"), verificar=lambda v: True, deshacible=False, inocua=True,
       pedir_si=lambda v: v["juego"], describir=_DESC)
accion(id="ventana.ir", area="ventana", orden="ir", resumen="Ir a esa ventana", uso='"<app o título>"', validar=_val("ir"),
       leer=lambda: None, aplicar=_hacer("ir"), verificar=lambda v: True, deshacible=False, inocua=True, describir=_DESC)
accion(id="ventana.completa", area="ventana", orden="completa", resumen="Poner o quitar la pantalla completa", uso='["<app o título>"]',
       validar=_val("completa"), leer=lambda: None, aplicar=_hacer("completa"), verificar=lambda v: True, deshacible=False, inocua=True,
       describir=_DESC)
accion(id="ventana.maximizar", area="ventana", orden="maximizar", resumen="Maximizar o devolver a su tamaño", uso='["<app o título>"]',
       validar=_val("maximizar"), leer=lambda: None, aplicar=_hacer("maximizar"), verificar=lambda v: True, deshacible=False, inocua=True,
       describir=_DESC)
accion(id="ventana.flotar", area="ventana", orden="flotar", resumen="Hacerla flotante o devolverla al mosaico", uso='["<app o título>"]',
       validar=_val("flotar"), leer=lambda: None, aplicar=_hacer("flotar"), verificar=lambda v: True, deshacible=False, inocua=True,
       describir=_DESC)
accion(id="ventana.division", area="ventana", orden="division", resumen="Cambiar cómo se dividen las ventanas", uso="",
       validar=_val("division"), leer=lambda: None, aplicar=_hacer("division"), verificar=lambda v: True, deshacible=False, inocua=True,
       describir=_DESC)
accion(id="ventana.especial", area="ventana", orden="especial", resumen="Mandarla al escritorio especial", uso='["<app o título>"]',
       validar=_val("especial"), leer=lambda: None, aplicar=_hacer("especial"), verificar=lambda v: True, deshacible=False, inocua=True,
       describir=_DESC)


# ── Mover, y los escritorios ─────────────────────────────────────────────────────────────

def _pantallas_activas() -> int:
    from . import equipo
    return len([m for m in equipo._monitores() if not m.get("disabled")])


def _pide_dos() -> None:
    if not _sin_sistema() and _pantallas_activas() < 2:
        raise ValueError(idioma.t("Solo hay una pantalla conectada."))


def _monitor_de(direccion: str) -> Any:
    return next((c.get("monitor") for c in abrir._clientes() if c.get("address") == direccion), None)


def _val_mover(args: list[str]) -> dict[str, Any]:
    a = args[0].lower() if args else ""
    if not a:
        raise ValueError(idioma.t("Uso: aunori ventana mover <1–9|siguiente|anterior|libre|otra-pantalla> [\"<cuál>\"]."))
    if a in ("siguiente", "anterior", "libre") or re.fullmatch(r"[1-9]", a):
        return {**_val("mover")(args[1:]), "a": a}
    if a == "otra-pantalla":
        _pide_dos()
        v = _val("mover")(args[1:])
        return {**v, "a": a, "desde": _monitor_de(v["ventana"])}
    from . import dispositivos                                   # el nombre de una pantalla: «mover monitor "Zen"»
    x, v = dispositivos.pantalla(args[0]), _val("mover")(args[1:])
    desde = _monitor_de(v["ventana"])
    ya = desde is not None and desde == x["m"].get("id")
    return {**v, "a": "ahi" if ya else "otra-pantalla", "desde": desde, "en": x["nombre"], "pantalla": x["id"] if _pantallas_activas() > 2 else ""}


def _mover(v: dict[str, Any]) -> None:
    if _sin_sistema() or v["a"] == "ahi":
        return
    if v["a"] == "libre":
        _hypr(f'AUNORI.escritorios.a_libre("{v["ventana"]}")')
        return
    _al_frente(v["ventana"])
    # sin lado va a la que sigue, esté en la que esté; con tres o más, a la que se nombró
    cual = json.dumps(v["pantalla"]) if v.get("pantalla") else ""
    _hypr({"siguiente": "AUNORI.escritorios.mover_lado(1)", "anterior": "AUNORI.escritorios.mover_lado(-1)",
           "otra-pantalla": f"AUNORI.escritorios.ventana_otra_pantalla({cual})"}.get(v["a"], f"AUNORI.escritorios.mover({v['a']}, true)"))


def _movida(v: dict[str, Any]) -> bool:
    if _sin_sistema() or v.get("a") != "otra-pantalla" or v.get("desde") is None:
        return True
    return _esperar(lambda: _monitor_de(v["ventana"]) != v["desde"], 1.5)


def _donde(v: dict[str, Any]) -> str:
    if v.get("en"):
        return idioma.t("ya estaba en {pantalla}", pantalla=v["en"]) if v["a"] == "ahi" else idioma.t("a {pantalla}", pantalla=v["en"])
    return {"siguiente": idioma.t("al escritorio siguiente"), "anterior": idioma.t("al escritorio anterior"), "libre": idioma.t("a Libre"),
            "otra-pantalla": idioma.t("a la otra pantalla")}.get(v["a"]) or idioma.t("al escritorio {n}", n=v["a"])


accion(id="ventana.mover", area="ventana", orden="mover", resumen="Llevar la ventana", uso='<1–9|siguiente|anterior|libre|otra-pantalla|"<pantalla>"> ["<app o título>"]',
       validar=_val_mover, leer=lambda: None, aplicar=_mover, verificar=_movida, deshacible=False, inocua=True,
       describir=lambda v: f"{v['nombre']}, {_donde(v)}" if isinstance(v, dict) else "")

IR = {"siguiente": "AUNORI.escritorios.paso(1)", "anterior": "AUNORI.escritorios.paso(-1)", "ultimo": "AUNORI.escritorios.volver()",
      "nuevo": "AUNORI.escritorios.nuevo()", "inicio": "AUNORI.escritorios.inicio()", "especial": "AUNORI.escritorios.especial()"}


def _val_ir(args: list[str]) -> str:
    a = args[0].lower() if len(args) == 1 else ""
    if a not in IR and not re.fullmatch(r"[1-9]", a):
        raise ValueError(idioma.t("Uso: aunori escritorio ir <1–9|siguiente|anterior|ultimo|nuevo|inicio|especial>."))
    return a


def _que_escritorio(a: Any) -> str:
    return {"siguiente": idioma.t("el siguiente"), "anterior": idioma.t("el anterior"), "ultimo": idioma.t("el último en que estabas"),
            "nuevo": idioma.t("uno nuevo"), "inicio": idioma.t("Inicio"), "especial": idioma.t("el especial")}.get(str(a), str(a))


accion(id="escritorio.ir", area="escritorio", orden="ir", resumen="Escritorio", uso="<1–9|siguiente|anterior|ultimo|nuevo|inicio|especial>",
       validar=_val_ir, leer=lambda: None, aplicar=lambda a: None if _sin_sistema() else _hypr(IR.get(a) or f"AUNORI.escritorios.escritorio({a})"),
       verificar=lambda v: True, deshacible=False, inocua=True, describir=_que_escritorio)
accion(id="escritorio.pasar", area="escritorio", orden="pasar", resumen="Pasar el entorno a la otra pantalla", uso="",
       validar=lambda a: (_pide_dos(), True)[1], leer=lambda: None,
       aplicar=lambda v: None if _sin_sistema() else _hypr("AUNORI.escritorios.pasar_entorno()"),
       verificar=lambda v: True, deshacible=False, inocua=True, describir=lambda v: "")


def _val_todo(args: list[str]) -> dict[str, Any]:
    return {"ventanas": len(abrir._clientes())}


accion(id="escritorio.cerrar_todo", area="escritorio", orden="cerrar-todo", resumen="Cerrar todas las ventanas", uso="",
       validar=_val_todo, leer=lambda: None, aplicar=lambda v: None if _sin_sistema() else _hypr("AUNORI.escritorios.cerrar_todo(true)"),
       verificar=lambda v: True, deshacible=False, inocua=True, pedir=True,
       describir=lambda v: idioma.n(v["ventanas"], "1 ventana", "{n} ventanas") if isinstance(v, dict) else "")

LECTURAS: dict[str, Any] = {}
