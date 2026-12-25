# SPDX-License-Identifier: GPL-3.0-or-later
"""Los encargos que se dejan en Aunori web, hechos aquí (12 §11.7).

La web no toca archivos: guarda lo que se le pidió. Cuando esta computadora está encendida y tiene esa carpeta
(«También tus carpetas»), lo hace un encargo de siempre (encargos.py): un agente que solo lee y propone. La propuesta
se manda a la web para revisarla desde el teléfono; al aprobarla, se aplica aquí, con Deshacer.

- Nunca se guarda solo, aunque Ajustes diga que los encargos se guarden solos: quien lo pidió no está enfrente.
- Lo que podría ejecutarse (oculto o con permiso de ejecución) no se aplica desde lejos: se revisa aquí.
- El agente no lee fuera de la carpeta ni lo que suele guardar claves.
"""

from __future__ import annotations

import difflib
import sys
import threading
import time
from pathlib import Path
from typing import Any

from . import asistente, carpetas, cerebros, compartido, encargos, enlace, idioma
from .base import escribir_json, state_dir

CADA, TOPE_DIF, TOPE_ARCHIVOS = 900, 20_000, 20


def _ruta_mapa() -> Path:
    return state_dir() / "encargos-web.json"           # {encargo de la web: {"id": el de aquí, "dicho": lo último que se le contó}}


def _mapa() -> dict[str, dict[str, str]]:
    d = enlace._leer(_ruta_mapa())
    return {k: v for k, v in d.items() if isinstance(v, dict) and isinstance(v.get("id"), str)} if isinstance(d, dict) else {}


def hay() -> bool:
    return any(x.get("dicho") in ("trabajando", "listo") for x in _mapa().values())


def _lee(p: Path) -> list[str]:
    try:
        return p.read_text(encoding="utf-8", errors="replace").expandtabs(4).splitlines()
    except OSError:
        return []


def _cambios(e: dict[str, Any]) -> tuple[list[dict[str, str]], int]:
    dir_, sale, total = encargos._ruta(e["id"]), [], 0
    for rel in e["archivos"]:
        dif = "\n".join(list(difflib.unified_diff(_lee(dir_ / "antes" / rel), _lee(dir_ / "propuesta" / rel), lineterm="", n=2))[2:])[:TOPE_DIF]
        if len(sale) == TOPE_ARCHIVOS or total + len(dif) > 150_000 or len(rel) > 300:
            continue
        total += len(dif)
        sale.append({"archivo": rel, "dif": dif})
    return sale, len(e["archivos"]) - len(sale)


def contar(e: dict[str, Any]) -> dict[str, Any]:
    """Un encargo de aquí, como lo entiende la web."""
    d: dict[str, Any] = {"estado": e["estado"], "resumen": e.get("resumen", "")[:2000], "error": (e.get("error") or "")[:400]}
    if e["estado"] == "listo":
        d["cambios"], d["quedan"] = _cambios(e)
        d["correcciones"] = [{"archivo": c["archivo"][:300], "donde": c["donde"][:200], "antes": c["antes"][:1500], "despues": c["despues"][:1500], "motivo": c["motivo"][:400]} for c in e.get("correcciones", [])[:20]]
        if e.get("descartados"):
            d["resumen"] = "\n".join([d["resumen"], *e["descartados"]])[:2000]
        if malo := encargos.de_cuidado(e):
            d["aqui"] = idioma.t("«{archivo}» puede ejecutarse solo: revísalo y aplícalo en tu computadora.", archivo=malo)[:400]
    return d


def _empezar(x: dict[str, Any], nombre: str, raiz: Path) -> dict[str, Any]:
    aj = asistente.ajustes()
    cfg = aj.get("encargos") or {}
    c = cfg.get("cerebro") or "claude"
    if not cerebros.instalado(c):
        raise RuntimeError(idioma.t("Los encargos necesitan {ia}, y no está instalado.", ia=cerebros.nombre(c)))
    e = encargos.nuevo(nombre, str(raiz), x["texto"], c, int(cfg.get("minutos") or 20), aj.get("nombre") or "Asistente", False)
    e["web"] = x["id"]
    encargos.guardar(e)
    return e


def _pedir(orden: str, id_: str) -> str:
    """Aplicar o descartar, como cualquier acción: con su registro y Deshacer. Regresa por qué no se pudo."""
    r = asistente._aunori(["encargo", orden, id_], simular=False)
    return "" if r["ok"] else r["mensaje"] or idioma.t("No se pudo.")


def vuelta(web: enlace.Web | None = None) -> int:
    """Una pasada: empieza lo que espera, cuenta cómo va y hace lo que se decidió. Regresa cuántos archivos cambió."""
    if not carpetas.activas():
        return 0
    with compartido.cerrado("encargos-web.lock", 0) as mia:
        if not mia:
            return 0
        web, mapa, cambio = web or enlace.Web(enlace.direccion()), _mapa(), 0
        xs = web.pedir("GET", "/api/encargos").get("encargos") or []
        cuales = {ficha: (nombre, raiz) for ficha, nombre, raiz, _ in carpetas._cuales() if raiz.is_dir()}
        encargos.todos()                               # uno que se detuvo sin terminar pasa a «falló»
        for x in xs:
            if x.get("ficha") not in cuales:
                continue
            suyo, dice = mapa.get(x["id"]), None
            try:
                if suyo is None:
                    if x["estado"] == "espera":
                        try:
                            e = _empezar(x, *cuales[x["ficha"]])
                        except ValueError:             # otro encargo trabaja en esa carpeta: este espera su turno
                            continue
                        mapa[x["id"]] = suyo = {"id": e["id"], "dicho": ""}
                        escribir_json(_ruta_mapa(), mapa)
                        encargos.lanzar(e)
                    elif x.get("pide") == "descartar":  # ya no lo tengo: que no se quede esperando
                        dice = {"estado": "descartado"}
                    else:
                        continue
                if dice is None:
                    e = encargos.leer(suyo["id"])
                    atendido, mal = bool(x.get("pide")), ""
                    if x.get("pide") == "aplicar" and e["estado"] == "listo" and not encargos.de_cuidado(e):
                        mal = _pedir("aplicar", e["id"])
                    elif x.get("pide") == "descartar" and e["estado"] in ("trabajando", "listo", "fallo"):
                        mal = _pedir("descartar", e["id"])
                    e = encargos.leer(suyo["id"])
                    if x.get("pide") == "aplicar" and e["estado"] == "aplicado" and not mal:
                        cambio += len(e["archivos"])
                    if not atendido and suyo["dicho"] == e["estado"]:
                        continue
                    dice = {**contar(e), **({"atendido": True} if atendido else {}), **({"error": mal[:400]} if mal else {})}
            except RuntimeError as ex:                 # sin el programa que los hace
                dice = {"estado": "fallo", "error": str(ex)[:400]}
            except (ValueError, OSError):              # se borró aquí
                dice = {"estado": "fallo", "error": idioma.t("Se perdió en tu computadora. Pídelo otra vez.")}
            try:
                web.pedir("POST", "/api/encargos/va", {"id": x["id"], **dice})
            except enlace.Rechazo as ex:
                if ex.estado not in (404, 409):         # se quitó de la lista, o es de otra computadora
                    raise
            if suyo:
                suyo["dicho"] = dice["estado"]
        vivos = {x["id"] for x in xs}
        escribir_json(_ruta_mapa(), {k: v for k, v in mapa.items() if k in vivos})
        return cambio


class Vigia:
    """Decide cuándo toca: la web avisó, uno de aquí cambió, o pasó un rato."""

    def __init__(self, despues: Any = None) -> None:
        self.avisada = threading.Event()
        self.despues = despues                         # lo que se avisa al aplicar: que las carpetas se copien ya
        self.hilo: threading.Thread | None = None
        self.ultima = self.no_antes = 0.0
        self.fallos = 0

    @staticmethod
    def _cambio_aqui() -> bool:
        for x in _mapa().values():
            if x.get("dicho") in ("trabajando", "listo"):
                try:
                    e = encargos.leer(x["id"])
                except ValueError:
                    return True
                if e["estado"] != x["dicho"] or e["estado"] == "trabajando" and not encargos._vivo(e):
                    return True
        return False

    def paso(self, hay_red: bool, vuelta_: Any = vuelta) -> None:
        ahora = time.time()
        if not hay_red or ahora < self.no_antes or self.hilo and self.hilo.is_alive() or not carpetas.activas():
            return
        if not self.avisada.is_set() and ahora - self.ultima < CADA and not self._cambio_aqui():
            return

        def f() -> None:
            self.avisada.clear()
            try:
                if vuelta_() and self.despues:
                    self.despues.set()
                self.ultima, self.fallos, self.no_antes = time.time(), 0, time.time() + 2
            except Exception as ex:  # noqa: BLE001 — el servicio sigue
                self.fallos += 1
                self.no_antes = time.time() + min(CADA, 15 * 2 ** self.fallos)
                if not isinstance(ex, enlace.SinRed):
                    print(f"encargos de la web: {ex}", file=sys.stderr, flush=True)
        self.hilo = threading.Thread(target=f, daemon=True)
        self.hilo.start()
