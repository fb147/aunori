# SPDX-License-Identifier: GPL-3.0-or-later
"""La orden `aunori` (07 §1).

  aunori <área> <orden> [argumentos] [--json] [--origen shell|atajo|sesion|cli] [--simular]
         [--confirmado] [--arrastre]

Salida: 0 si ok · 1 si la acción falló · 2 si la orden está mal escrita.
"""

from __future__ import annotations

import importlib
import json
import os
import sys

from . import acciones, idioma, registro
from .base import ORIGENES, Resultado, interfaz

SISTEMA = {"instalacion": "instalacion", "hardware": "hardware", "hypr": "hypr"}   # órdenes del instalador
AYUDA = __doc__.strip()


class MalEscrita(ValueError):
    pass


# Lecturas que cambian algo o muestran un secreto: respetan --simular y quedan en el registro
LECTURAS_ANOTADAS = {("respaldo", x) for x in ("clave", "usar-clave", "ahora", "recuperar")} | {("red", "unirse")}


def _opciones(argv: list[str]) -> tuple[list[str], dict]:
    o = {"json": False, "origen": "cli", "simular": False, "confirmado": False, "arrastre": False, "antes": ""}
    resto: list[str] = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--":
            resto.extend(argv[i + 1:])
            break
        if a in ("--json", "--simular", "--confirmado", "--arrastre"):
            o[a[2:]] = True
        elif a == "--origen":
            if i + 1 >= len(argv):
                raise MalEscrita(idioma.t("Falta el valor de {opcion}.", opcion=a))
            o[a[2:]] = argv[i + 1]
            i += 1
        elif a.startswith("--antes="):
            o["antes"] = a[8:]
        else:
            resto.append(a)
        i += 1
    if o["origen"] not in ORIGENES:
        raise MalEscrita(idioma.t("Origen «{origen}» desconocido: {lista}.",
                                  origen=o["origen"], lista=", ".join(ORIGENES)))
    return resto, o


def _area_accion(orden: str, args: list[str], o: dict) -> Resultado:
    if orden == "listar":
        n = int(args[0]) if args and args[0].isdigit() else 20
        todas = registro.leer()
        deshechas = registro.deshechas(todas)
        lineas = [{**l, "ya_deshecha": l.get("id") in deshechas, "deshace": l.get("deshace", "")}
                  for l in (todas[-n:] if n else todas)]
        texto = "\n".join(f"{l['id']}  {l['hora'][11:16]}  {l['accion']:<14} {'✓' if l['ok'] else '✗'}  {l['mensaje']}"
                          for l in lineas) or idioma.t("El registro está vacío.")
        return Resultado(True, texto, {"lineas": lineas})
    if orden == "deshacer":
        return acciones.deshacer(args[0] if args else "", o["origen"], o["simular"])
    if orden == "catalogo":
        fichas = [a.ficha() for a in sorted(acciones.cargar_todo().values(), key=lambda a: a.id)]
        lecturas = [x.ficha() for _, x in sorted(acciones.HACEN.items())]
        texto = "\n".join(f"{f['id']:<14} {f['orden']}" for f in fichas + lecturas)
        return Resultado(True, texto, {"acciones": fichas, "lecturas": lecturas})
    raise MalEscrita(idioma.t("Órdenes de «accion»: listar [n], deshacer [id], catalogo."))


def _correr_lectura(area: str, orden: str, f, args: list[str], o: dict) -> Resultado:
    hace = acciones.HACEN.get((area, orden))        # las que hacen algo se prueban sin hacerse (13 §5.10)
    hace_algo = orden in acciones.CON_EFECTO and (area, orden) != ("respaldo", "archivos")   # aquella abre una ventana; esta, lista
    if o["simular"] and hace_algo and not hace:
        return Resultado(True, idioma.t("Haría: {area} {orden}.", area=area, orden=orden), {"accion": f"{area}.{orden}", "simulado": True})
    if (area, orden) not in LECTURAS_ANOTADAS and not (hace and (o["simular"] or o["origen"] == "asistente")):
        return f(args)
    id_ = f"{area}.{orden}"
    # Sin secrets en el registro: respaldo.clave nunca anota su texto
    def anotar_lectura(ok: bool, msg: str, extra: dict | None = None) -> dict:
        linea = {"accion": id_, "valor": None, "anterior": None, "origen": o["origen"],
                 "ok": ok, "mensaje": msg, "deshacible": False}
        l = registro.anotar(linea)
        return {"accion": id_, "registro": l["id"], **(extra or {})}

    # la clave del respaldo no se muestra en una terminal sin --confirmado (en Ajustes, sí)
    if (area, orden) == ("respaldo", "clave") and o["origen"] != "shell" and not o["confirmado"]:
        return Resultado(True, idioma.t("Clave del respaldo: pasa --confirmado para mostrarla (o mírala en Ajustes › Respaldo)."),
                         {"accion": id_, "simulado": True, "necesita_confirmar": True})
    if o["simular"]:
        return Resultado(True, idioma.t("Haría: {resumen}.", resumen=idioma.t(hace.resumen).lower()) if hace else
                         idioma.t("Haría: {area} {orden}.", area=area, orden=orden), {"accion": id_, "simulado": True})
    r = f(args)
    msg_log = idioma.t("Clave del respaldo consultada.") if (area, orden) == ("respaldo", "clave") else r.mensaje
    if not r.datos.get("en_marcha"):                # sigue en su propia unidad: lo anota ella al terminar
        anotar_lectura(r.ok, msg_log)
    return r


def _correr(argv: list[str]) -> tuple[Resultado, int, dict]:
    o: dict = {"json": "--json" in argv, "origen": "cli"}
    try:
        resto, o = _opciones(argv)
        if len(resto) < 2:
            raise MalEscrita(idioma.t("Escribe un área y una orden, por ejemplo: aunori sonido vol 40."))
        area, orden, args = resto[0], resto[1], resto[2:]
        if area == "accion":
            r = _area_accion(orden, args, o)
        elif area in SISTEMA:
            r = importlib.import_module(f".{SISTEMA[area]}", __package__).despachar([orden, *args], o["origen"])
        else:
            a = acciones.buscar(area, orden)
            if a is None:
                lect: dict = {}
                for mod in (acciones.AREAS_EXTRA.get(area, ""), acciones.AREAS.get(area, "")):
                    if mod:
                        lect.update(getattr(sys.modules.get(f"{__package__}.{mod}"), "LECTURAS", {}))
                if orden in lect:
                    r = _correr_lectura(area, orden, lect[orden], args, o)
                elif area not in acciones.AREAS:
                    raise MalEscrita(idioma.t("No conozco el área «{area}». Áreas: {lista}, accion.",
                                              area=area, lista=", ".join(sorted(acciones.AREAS))))
                else:
                    raise MalEscrita(idioma.t("No conozco «{area} {orden}». Mira «aunori accion catalogo».",
                                              area=area, orden=orden))
            else:
                r = acciones.ejecutar(a, args, o["origen"], o["simular"], o["arrastre"], antes=o["antes"])
        return r, (0 if r.ok else 3 if r.datos.get("sin_reintento") else 1), o   # 3: falta algo de quien pide; reintentar no sirve
    except MalEscrita as e:
        return Resultado(False, str(e)), 2, o
    except (ValueError, RuntimeError) as e:   # una lectura que explica qué pasa
        return Resultado(False, str(e)[:300]), 1, o
    except Exception as e:  # noqa: BLE001 — nunca una traza a la persona; el detalle, con AUNORI_DEPURAR=1
        if os.environ.get("AUNORI_DEPURAR"):
            raise
        return Resultado(False, idioma.t("Algo falló ({tipo}: {detalle}).", tipo=type(e).__name__, detalle=str(e)[:160])), 1, o


def correr(argv: list[str]) -> tuple[Resultado, int]:
    r, codigo, _ = _correr(argv)
    return r, codigo


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--ayuda", "--help", "ayuda"):
        print(idioma.t(AYUDA))
        return 0
    r, codigo, o = _correr(argv)
    if o.get("json"):
        print(json.dumps(r.como_dict(), ensure_ascii=False))
    else:
        print(r.mensaje, file=sys.stdout if r.ok else sys.stderr)
    # desde un atajo nadie lee la salida: si falló, la persona lo ve en un aviso breve
    if codigo not in (0, 2) and o.get("origen") == "atajo" and r.mensaje:
        interfaz("avisos", "breve", r.mensaje)
    return codigo
