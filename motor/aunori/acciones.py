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
import re
import time
from pathlib import Path
from dataclasses import dataclass
from typing import Any, Callable

from . import compartido, idioma, registro
from .base import ORIGENES, Resultado

# Módulos de área con acciones (07 §1.1).
AREAS = {"sonido": "sonido", "apariencia": "apariencia",
         "entorno": "entornos", "elemento": "entornos", "grupo": "entornos",
         "pantalla": "equipo", "avisos": "equipo", "red": "equipo", "bt": "equipo", "energia": "equipo", "sesion": "equipo",
         "agenda": "agenda", "captura": "captura", "tareas": "tareas", "clima": "clima", "atajos": "atajos", "cuentas": "cuentas", "enlace": "enlace", "respaldo": "respaldo", "juegos": "juegos",
         "recordatorios": "recordatorios", "asistente": "asistente_ajustes", "biografia": "biografia", "encargo": "encargos",
         "entrada": "preferencias", "fecha": "preferencias", "acc": "preferencias", "apps": "preferencias",
         "web": "abrir", "musica": "abrir", "correo": "correo", "notas": "notas", "misiones": "notas", "archivos": "archivos",
         "ventana": "ventanas", "escritorio": "ventanas", "panel": "paneles", "temporizador": "paneles",
         "alm": "preferencias", "priv": "preferencias", "sis": "preferencias", "ajustes": "preferencias"}
# Áreas con acciones en un segundo módulo (lo fino de Ajustes, 05 §16)
AREAS_EXTRA = {"apps": "programas", "red": "preferencias", "bt": "preferencias", "sonido": "preferencias", "energia": "preferencias",
               "avisos": "paneles", "alm": "memorias", "enlace": "carpetas"}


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
    leer_de: Callable[[Any], Any] | None = None   # estado actual de lo que toca el valor (una sección, un encargo)
    pedir: bool = False                       # se confirma aunque se pueda deshacer (cambios grandes, 02 §3)
    inocua: bool | Callable[[Any], bool] = False    # no se deshace, pero no se pierde nada (abrir una app): no se confirma; puede depender del valor
    pedir_si: Callable[[Any], bool] | None = None   # se confirma según el valor: cerrar una ventana no; cinco, sí
    avisar: Callable[[Any, str], str] | None = None   # (valor, origen) → lo que hay que saber además del resultado
    entero: bool = False                      # su valor es el archivo entero (tareas, agenda, entornos): se anota lo que cambió, y Deshacer toca solo eso
    cuadra: Callable[[Any, Any], bool] | None = None  # (lo que quedaría al deshacer, lo de hoy) → ¿nada queda suelto? (un elemento sin su entorno)
    nota: str = ""                            # aclara la orden a quien la lee en el catálogo («sí lo silencia»)
    persona: bool = False                     # solo la persona: no entra en el catálogo del asistente (apagarlo, quitarlo: 13 §13.1)

    def ficha(self) -> dict[str, Any]:
        f = {"id": self.id, "orden": f"aunori {self.area} {self.orden} {self.uso}".strip(),
             "resumen": idioma.t(self.resumen), "deshacible": self.deshacible}
        if self.persona:
            f["persona"] = True
        if self.pedir:
            f["pedir"] = True
        if self.inocua is True:
            f["inocua"] = True
        if self.pedir_si:
            f["pedir_si"] = True
        if self.nota:
            f["nota"] = self.nota
        return f

    def aviso(self, valor: Any, origen: str) -> str:
        try:
            return (self.avisar(valor, origen) or "") if self.avisar else ""
        except Exception:  # noqa: BLE001 — un aviso que falla no estropea lo que sí se hizo
            return ""


CATALOGO: dict[str, Accion] = {}


@dataclass
class Lectura:
    """Una lectura que hace algo sin cambiar el sistema (07 §1): una captura, abrir la terminal del lugar. Sale
    aparte en el catálogo, para que el asistente también la use (13 §5.10)."""
    area: str
    orden: str
    resumen: str
    uso: str = ""
    pedir: bool = False                       # se confirma
    mientras: str = ""                        # puede tardar o espera a la persona (elegir una zona): lo que se dice si sigue en marcha
    nota: str = ""

    def ficha(self) -> dict[str, Any]:
        return {"id": f"{self.area}.{self.orden}", "orden": f"aunori {self.area} {self.orden} {self.uso}".strip(),
                "resumen": idioma.t(self.resumen), "deshacible": False, "inocua": True,
                **({"pedir": True} if self.pedir else {}), **({"mientras": idioma.t(self.mientras)} if self.mientras else {}),
                **({"nota": self.nota} if self.nota else {})}


HACEN: dict[tuple[str, str], Lectura] = {}
# De las órdenes sin contrato, las que hacen algo: con --simular no se corren. Las demás solo leen
CON_EFECTO = {"al-entrar", "unirse", "vpn-elegir", "carpeta", "contexto", "app", "tarjeta", "elegir-carpeta", "archivos", "terminal",
              "editor", "terminado", "retomar", "descartar", "conservar", "regresar", "actualizar", "recuperar", "usar-clave", "sin-app"}
SOLO_LEEN = {"estado", "zonas", "impresoras", "videos", "medios", "aparatos", "brillos", "listar", "aqui", "dia", "proximo", "proximos",
             "choca", "versiones", "clave", "clave-guardada", "conectadas", "disponibles"}


def lectura(**kw: Any) -> Lectura:
    x = Lectura(**kw)
    HACEN[(x.area, x.orden)] = x
    return x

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


origen_de_ahora = "cli"        # quién pidió lo que se está haciendo: a quien se le avisa cuando algo termina después (13 §5.11)

# ── El contrato ────────────────────────────────────────────────────────────────────────

# Las que no esperan turno (compartido.py): solo mueven de lugar, o pueden tardar (la red, un aparato, la persona que
# contesta) y harían esperar a las demás. Lo que guarden se junta con lo que haya.
SIN_TURNO = {"grupo", "ventana", "escritorio", "panel", "temporizador", "bt", "red", "cuentas", "enlace", "clima", "respaldo", "sesion", "captura",
             "encargo", "asistente", "web", "musica", "correo"}


def ejecutar(a: Accion, args: list[str], origen: str = "cli", simular: bool = False,
             arrastre: bool = False,
             deshace: str = "", valor: Any = None, antes: str = "") -> Resultado:
    """Corre la acción con su contrato. «valor» ya validado se usa al deshacer; «antes», dónde estaba un deslizador
    que ya cambió las cosas mientras se arrastraba (07 §1)."""
    if simular or a.area in SIN_TURNO or a.id in NAVEGAR:
        return _ejecutar(a, args, origen, simular, arrastre, deshace, valor, antes)
    with compartido.turno():
        return _ejecutar(a, args, origen, simular, arrastre, deshace, valor, antes)


def _ejecutar(a: Accion, args: list[str], origen: str, simular: bool, arrastre: bool, deshace: str, valor: Any, antes: str = "") -> Resultado:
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
        anterior = a.leer_de(valor) if a.leer_de else a.leer()
    except Exception as e:  # noqa: BLE001 — un dispositivo que no responde se explica
        return Resultado(False, idioma.t("No pude leer el estado actual ({error}).", error=e), {"accion": a.id})
    if re.fullmatch(r"\d{1,3}", antes):   # lo leído ya es lo nuevo: vale lo que había al empezar a arrastrar
        anterior = {**anterior, "valor": int(antes)} if isinstance(anterior, dict) and "valor" in anterior else \
            int(antes) if type(anterior) is int else anterior

    res = idioma.t(a.resumen)
    res_min = res.lower()

    if simular:
        desc_v, aviso = a.describir(valor), a.aviso(valor, origen)
        antes = a.describir(anterior) if anterior is not None else ""
        valor, anterior = _para_anotar(a, valor, anterior)
        sin_valor = not desc_v   # acciones sin valor (sesión): «Haría: apagando.»
        mensaje = (idioma.t("Haría: {resumen}.", resumen=res_min) if sin_valor else
                   (idioma.t("Cambiaría {resumen}: {anterior} → {valor}.",
                             resumen=res_min, anterior=antes, valor=desc_v) if anterior is not None
                    else idioma.t("Haría: {resumen} ({valor}).", resumen=res_min, valor=desc_v)))
        return Resultado(True, f"{mensaje} {aviso}".strip(),
                         {"accion": a.id, "valor": _tapar(valor), "anterior": _tapar(anterior), "simulado": True, "texto": desc_v,
                          **({"pedir": True} if a.pedir_si and a.pedir_si(valor) else {}),
                          **({"inocua": True} if callable(a.inocua) and a.inocua(valor) else {}), **({"aviso": aviso} if aviso else {})})

    # 3 · aplicar  ·  4 · verificar
    global origen_de_ahora
    origen_de_ahora = origen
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
                       deshace, {"traza": __import__("traceback").format_exc(limit=6)})   # se carga solo si falla: 20 ms
    desc_v = a.describir(valor)
    mensaje = ((idioma.t("{resumen}: {valor}.", resumen=res, valor=desc_v) if desc_v else idioma.t("{resumen}.", resumen=res)) if ok else
               idioma.t("Pedí {resumen} {valor}, pero no quedó aplicado. Inténtalo de nuevo.", resumen=res_min, valor=desc_v))
    aviso = a.aviso(valor, origen) if ok else ""
    if aviso:
        mensaje += " " + aviso
    ms = round((time.monotonic() - t0) * 1000)

    # 5 · registrar (el arrastre continuo no se registra: solo su valor final, 07 §5)
    if arrastre:
        return Resultado(ok, mensaje, {"accion": a.id, "valor": valor, "anterior": anterior, "ms": ms})
    return _anotar(a, valor, anterior, origen, ok, mensaje, deshace, {"ms": ms, **({"aviso": aviso} if aviso else {})})


def _para_anotar(a: Accion, valor: Any, anterior: Any) -> tuple[Any, Any]:
    """Una agenda con 1800 eventos no se copia dos veces por cada cambio: solo lo que cambió, y su frase («_que»)."""
    if not a.entero or not isinstance(valor, dict) or not isinstance(anterior, dict):
        return valor, anterior
    antes, ahora = compartido.diferencia(anterior, {k: x for k, x in valor.items() if not k.startswith("_")})
    return {**ahora, **({"_que": valor["_que"]} if valor.get("_que") else {})}, antes


def _anotar(a: Accion, valor: Any, anterior: Any, origen: str, ok: bool, mensaje: str,
            deshace: str, extra: dict[str, Any] | None = None) -> Resultado:
    extra = extra or {}
    valor, anterior = _para_anotar(a, valor, anterior)
    linea = {"accion": a.id, "valor": _tapar(valor), "anterior": _tapar(anterior), "origen": origen, "ok": ok,
             "mensaje": mensaje, "deshacible": a.deshacible and ok and anterior is not None}
    if deshace:
        linea["deshace"] = deshace
    if "traza" in extra:
        linea["traza"] = extra.pop("traza")
    l = registro.anotar(linea)
    return Resultado(ok, mensaje, {"accion": a.id, "valor": _tapar(valor), "anterior": _tapar(anterior), "registro": l["id"], **extra})


NAVEGAR = {"entorno.entrar", "entorno.inicio", "grupo.ir", "grupo.nuevo", "grupo.cerrar", "grupo.mover"}   # no cambian datos
# Aquí cada acción guarda lo suyo: tocar la luz nocturna no impide deshacer la escala
SUELTAS = ("apa", "acc", "fecha", "energia", "apps", "priv", "pan", "bt", "red", "son", "ene", "not")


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
    }.get(pre, id_ if pre in SUELTAS else pre)


def _mismo_lugar(l: dict[str, Any], linea: dict[str, Any]) -> bool:
    """Las acciones sobre un archivo, un encargo o un aparato (biografía, ideas, encargos, pantallas, Bluetooth)
    solo chocan con las del mismo archivo y sección, o el mismo aparato; las demás, con todo su grupo de datos."""
    a, b = l.get("valor"), linea.get("valor")
    if isinstance(a, dict) and isinstance(b, dict):
        for k in ("ruta", "id"):
            if k in a and k in b:
                return a[k] == b[k] and a.get("seccion") == b.get("seccion")
    return True


def deshacer(id_: str = "", origen: str = "cli", simular: bool = False) -> Resultado:
    """Deshace la última acción que se pueda (o la del id dado), volviendo a su valor anterior.
    Con «simular» solo dice qué desharía (el asistente prueba así cada orden antes de hacerla, 13 §5.3)."""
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
    valor = linea["anterior"]
    if a.entero and isinstance(valor, dict) and isinstance(linea.get("valor"), dict):
        with compartido.turno():                    # solo lo que cambió esa línea; lo demás se queda como está ahora
            hoy, puesto = a.leer(), {k: x for k, x in linea["valor"].items() if not k.startswith("_")}
            if compartido.chocan(puesto, valor, hoy):
                return Resultado(False, _cambio_despues())
            queda = compartido.juntar(puesto, valor, hoy)
            if a.cuadra and not a.cuadra(queda, hoy):
                return Resultado(False, _cambio_despues())
            return _deshecho(ejecutar(a, [], origen=origen, simular=simular, deshace=linea["id"], valor=queda), simular)
    # Los demás datos que se guardan enteros (atajos, secciones de ajustes): si después de esa línea hubo otro
    # cambio de lo mismo, volver a su foto lo borraría. Primero lo más reciente.
    if isinstance(valor, dict):
        grupo = _grupo_datos(linea["accion"])
        for l in reversed(todas):
            if l.get("id") == linea["id"]:
                break
            if (l.get("ok") and l.get("deshacible") and not l.get("deshace") and l.get("accion") not in NAVEGAR
                    and _grupo_datos(l.get("accion", "")) == grupo and _mismo_lugar(l, linea)
                    and l.get("id") not in deshechas):
                return Resultado(False, _cambio_despues())
    return _deshecho(ejecutar(a, [], origen=origen, simular=simular, deshace=linea["id"], valor=valor), simular)


def _cambio_despues() -> str:
    return idioma.t("Eso ya cambió después. Deshaz primero lo más reciente (Ajustes › Sistema › Registro).")


def _deshecho(r: Resultado, simular: bool) -> Resultado:
    if r.ok and not simular:
        r.mensaje = idioma.t("Deshecho. {mensaje}", mensaje=r.mensaje)
    return r
