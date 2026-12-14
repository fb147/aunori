# SPDX-License-Identifier: GPL-3.0-or-later
"""Catálogo de acciones y su contrato (02 §3, 07 §2–5).

Cada acción declara juntos su identificador, su validación, cómo leer el estado,
cómo aplicarlo, cómo verificarlo y si se puede deshacer. No hay acción fuera del catálogo.

Contrato, en este orden:
  1. validar         la orden y sus valores; si no sirven, ok: false con qué hacer
  2. guardar         el estado anterior (para Deshacer)
  3. aplicar
  4. verificar       leyendo el estado real; nunca dice «hecho» sin comprobarlo
  5. registrar       en acciones.log (07 §5)
"""

from __future__ import annotations

import importlib
import time
import traceback
from pathlib import Path
from dataclasses import dataclass
from typing import Any, Callable

from . import idioma, registro
from .base import ORIGENES, Resultado

# Módulos de área con acciones (07 §1.1).
AREAS = {"sonido": "sonido", "apariencia": "apariencia",
         "entorno": "entornos", "elemento": "entornos", "grupo": "entornos",
         "pantalla": "equipo", "avisos": "equipo", "red": "equipo", "bt": "equipo", "energia": "equipo", "sesion": "equipo",
         "agenda": "agenda", "captura": "captura", "tareas": "tareas", "clima": "clima", "atajos": "atajos", "cuentas": "cuentas", "respaldo": "respaldo", "juegos": "juegos",
         "recordatorios": "recordatorios",
         "entrada": "preferencias", "fecha": "preferencias", "acc": "preferencias", "apps": "preferencias",
         "alm": "preferencias", "priv": "preferencias", "sis": "preferencias", "ajustes": "preferencias"}
# Áreas con acciones en un segundo módulo (lo fino de Ajustes, 05 §16)
AREAS_EXTRA = {"red": "preferencias", "bt": "preferencias", "sonido": "preferencias", "energia": "preferencias"}


@dataclass
class Accion:
    id: str                                   # «son.vol»
    area: str                                 # área de la orden: «sonido»
    orden: str                                # «vol» → aunori sonido vol 40
    resumen: str                              # una línea, para el catálogo y el registro
    uso: str                                  # «<0–100>»
    validar: Callable[[list[str]], Any]       # args → valor (lanza ValueError con qué hacer)
    leer: Callable[[], Any]                   # estado actual
    aplicar: Callable[[Any], None]
    verificar: Callable[[Any], bool]          # ¿quedó el valor pedido?
    deshacible: bool = True
    describir: Callable[[Any], str] = str     # valor → texto para el mensaje

    def ficha(self) -> dict[str, Any]:
        return {"id": self.id, "orden": f"aunori {self.area} {self.orden} {self.uso}".strip(),
                "resumen": idioma.t(self.resumen), "deshacible": self.deshacible}


CATALOGO: dict[str, Accion] = {}

# Secretos que nunca van al registro ni a un mensaje (contraseñas, secretos, direcciones privadas)
def _tapar(v: Any) -> Any:
    if isinstance(v, dict):
        return {k: ("•••" if k in ("clave", "secreto", "contraseña", "token") and x else _tapar(x)) for k, x in v.items()}
    if isinstance(v, list):
        return [_tapar(x) for x in v]
    if isinstance(v, str) and v.startswith("http") and ("/private-" in v or "ical" in v or "basic.ics" in v):
        return v.split("//")[0] + "//•••"
    return v


def accion(**kw: Any) -> Accion:
    a = Accion(**kw)
    if a.id in CATALOGO:
        raise ValueError(f"{a.id}: ya está en el catálogo")
    CATALOGO[a.id] = a
    return a


def cargar_area(area: str) -> None:
    if area in AREAS:
        importlib.import_module(f".{AREAS[area]}", __package__)
    if area in AREAS_EXTRA:
        importlib.import_module(f".{AREAS_EXTRA[area]}", __package__)


def cargar_todo() -> dict[str, Accion]:
    for area in AREAS:
        cargar_area(area)
    return CATALOGO


def buscar(area: str, orden: str) -> Accion | None:
    cargar_area(area)
    return next((a for a in CATALOGO.values() if a.area == area and a.orden == orden), None)


# ── El contrato ────────────────────────────────────────────────────────────────────────

def ejecutar(a: Accion, args: list[str], origen: str = "cli", simular: bool = False,
             arrastre: bool = False,
             deshace: str = "", valor: Any = None) -> Resultado:
    """Corre la acción con su contrato. «valor» ya validado se usa al deshacer."""
    t0 = time.monotonic()
    if origen not in ORIGENES:
        return Resultado(False, idioma.t("Origen «{origen}» desconocido. Usa uno de: {lista}.",
                                         origen=origen, lista=", ".join(ORIGENES)))


    # 1 · validar
    if valor is None:
        try:
            valor = a.validar(args)
        except (ValueError, RuntimeError) as e:
            return Resultado(False, str(e), {"accion": a.id, "uso": f"aunori {a.area} {a.orden} {a.uso}"})
        except FileNotFoundError as e:   # falta una herramienta del sistema
            return Resultado(False, idioma.t("Falta {herramienta} en el equipo.",
                                             herramienta=Path(e.filename or "").name or idioma.t("una herramienta")),
                             {"accion": a.id})
        except Exception as e:  # noqa: BLE001 — nunca una traza a la persona
            return Resultado(False, idioma.t("No pude entender eso ({error}).", error=type(e).__name__), {"accion": a.id})

    # 2 · guardar el estado anterior
    try:
        anterior = a.leer()
    except Exception as e:  # noqa: BLE001 — un dispositivo que no responde se explica
        return Resultado(False, idioma.t("No pude leer el estado actual ({error}).", error=e), {"accion": a.id})

    res = idioma.t(a.resumen)
    res_min = res.lower()

    if simular:
        desc_v = a.describir(valor)
        sin_valor = not desc_v   # acciones sin valor (sesión): «Haría: apagando.»
        return Resultado(True, idioma.t("Haría: {resumen}.", resumen=res_min) if sin_valor else
                         (idioma.t("Cambiaría {resumen}: {anterior} → {valor}.",
                                   resumen=res_min, anterior=a.describir(anterior), valor=desc_v) if anterior is not None
                          else idioma.t("Haría: {resumen} ({valor}).", resumen=res_min, valor=desc_v)),
                         {"accion": a.id, "valor": _tapar(valor), "anterior": _tapar(anterior), "simulado": True,
                          })

    # 3 · aplicar  ·  4 · verificar
    try:
        a.aplicar(valor)
        ok = a.verificar(valor)
    except (ValueError, RuntimeError) as e:   # mensajes escritos para la persona («la contraseña no es correcta»)
        return _anotar(a, valor, anterior, origen, False, str(e)[:300], deshace)
    except FileNotFoundError as e:
        return _anotar(a, valor, anterior, origen, False,
                       idioma.t("Falta {herramienta} en el equipo.",
                                herramienta=Path(e.filename or "").name or idioma.t("una herramienta")),
                       deshace)
    except Exception:  # noqa: BLE001 — error inesperado: completo al registro, corto a la persona
        return _anotar(a, valor, anterior, origen, False,
                       idioma.t("Algo falló al cambiar {resumen}. Detalle en Ajustes › Sistema › Registro.", resumen=res_min),
                       deshace, {"traza": traceback.format_exc(limit=6)})
    desc_v = a.describir(valor)
    mensaje = ((idioma.t("{resumen}: {valor}.", resumen=res, valor=desc_v) if desc_v else idioma.t("{resumen}.", resumen=res)) if ok else
               idioma.t("Pedí {resumen} {valor}, pero no quedó aplicado. Inténtalo de nuevo.", resumen=res_min, valor=desc_v))
    ms = round((time.monotonic() - t0) * 1000)

    # 5 · registrar (el arrastre continuo no se registra: solo su valor final, 07 §5)
    if arrastre:
        return Resultado(ok, mensaje, {"accion": a.id, "valor": valor, "anterior": anterior, "ms": ms})
    return _anotar(a, valor, anterior, origen, ok, mensaje, deshace, {"ms": ms})


def _anotar(a: Accion, valor: Any, anterior: Any, origen: str, ok: bool, mensaje: str,
            deshace: str, extra: dict[str, Any] | None = None) -> Resultado:
    extra = extra or {}
    linea = {"accion": a.id, "valor": _tapar(valor), "anterior": _tapar(anterior), "origen": origen, "ok": ok,
             "mensaje": mensaje, "deshacible": a.deshacible and ok and anterior is not None}
    if deshace:
        linea["deshace"] = deshace
    if "traza" in extra:
        linea["traza"] = extra.pop("traza")
    l = registro.anotar(linea)
    return Resultado(ok, mensaje, {"accion": a.id, "valor": _tapar(valor), "anterior": _tapar(anterior), "registro": l["id"], **extra})


NAVEGAR = {"entorno.entrar", "entorno.inicio", "grupo.ir", "grupo.nuevo", "grupo.cerrar", "grupo.mover"}   # no cambian datos


def _grupo_datos(id_: str) -> str:
    """Qué archivo de datos toca una acción, para saber si una línea posterior lo cambió."""
    if id_ == "aj.idioma":
        return "idioma"
    if id_.startswith("aj."):
        return "primer_uso"
    pre = id_.split(".")[0]
    return {
        "elemento": "entorno",
        "grupo": "entorno",
        "entrada": "entrada",
        "respaldo": "respaldo",
        "ajustes": "primer_uso",
    }.get(pre, id_ if pre in ("apa", "acc", "fecha", "energia", "apps", "priv") else pre)


def deshacer(id_: str = "", origen: str = "cli") -> Resultado:
    """Deshace la última acción que se pueda (o la del id dado), volviendo a su valor anterior."""
    todas = registro.leer()
    deshechas = registro.deshechas(todas)
    if id_:
        linea = next((l for l in reversed(todas) if l.get("id") == id_), None)
        if not linea:
            return Resultado(False, idioma.t("No encontré «{id}» en el registro.", id=id_))
    else:
        # sin id: lo último que hizo la persona, nunca lo que el sistema hizo solo (árbitro, paisaje diario)
        linea = next((l for l in reversed(todas)
                      if l.get("deshacible") and not l.get("deshace") and l.get("origen") != "sesion"
                      and l.get("id") not in deshechas), None)
        if not linea:
            return Resultado(False, idioma.t("No hay nada que deshacer."))
    if not linea.get("deshacible"):
        return Resultado(False, idioma.t("Esa acción no se puede deshacer."))
    if linea["id"] in deshechas:
        return Resultado(False, idioma.t("Esa acción ya se deshizo."))
    a = cargar_todo().get(linea["accion"])
    if not a:
        return Resultado(False, idioma.t("La acción «{accion}» ya no existe.", accion=linea["accion"]))
    # Los datos que se guardan enteros (entornos, tareas, agenda, atajos, secciones de ajustes): si después
    # de esa línea hubo otro cambio de los mismos datos, volver a su foto lo borraría. Primero lo más reciente.
    if isinstance(linea.get("anterior"), dict):
        grupo = _grupo_datos(linea["accion"])
        for l in reversed(todas):
            if l.get("id") == linea["id"]:
                break
            if (l.get("ok") and l.get("deshacible") and not l.get("deshace") and l.get("accion") not in NAVEGAR
                    and _grupo_datos(l.get("accion", "")) == grupo
                    and l.get("id") not in deshechas):
                return Resultado(False, idioma.t("Eso ya cambió después. Deshaz primero lo más reciente (Ajustes › Sistema › Registro)."))
    r = ejecutar(a, [], origen=origen, deshace=linea["id"], valor=linea["anterior"])
    if r.ok:
        r.mensaje = idioma.t("Deshecho. {mensaje}", mensaje=r.mensaje)
    return r
