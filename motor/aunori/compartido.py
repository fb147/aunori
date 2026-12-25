# SPDX-License-Identifier: GPL-3.0-or-later
"""Archivos que varios escriben a la vez (02 §4.3, 07 §6): la interfaz, un atajo, el asistente, la sesión y la
sincronización con Google cambian los mismos datos, cada quien en su proceso. Dos cuidados, para que nadie borre lo que
otro acaba de guardar:

  turno()     una orden que toca datos espera a que termine la anterior (hasta ESPERA segundos)
  guardar()   si el archivo cambió desde que se leyó, se juntan las tres versiones (la leída, la mía y la de ahora)
              en vez de pisar: cubre lo que tarda (una vuelta con Google) y lo que corre fuera de una orden
"""

from __future__ import annotations

import contextlib
import json
import threading
import time
from pathlib import Path
from typing import Any, Callable, Iterator

from .base import config_dir, escribir_atomico, state_dir

ESPERA = 2.5
_hilo = threading.local()
_NADA: Any = object()        # «no está»


class Leido(dict):
    """Lo leído de un archivo, con el texto de donde salió (y con él, qué cambió cada quien)."""
    texto: str | None = None


def con_texto(v: dict[str, Any], texto: str) -> Leido:
    x = Leido(v)
    x.texto = texto
    return x


# ── El turno ───────────────────────────────────────────────────────────────────────────

@contextlib.contextmanager
def cerrado(nombre: str, espera: float) -> Iterator[bool]:
    """Un candado entre procesos. Si no llega a tiempo, sigue sin él: mejor juntar versiones que dejar a alguien esperando."""
    import fcntl
    f = None
    try:
        state_dir().mkdir(parents=True, exist_ok=True)
        f = open(state_dir() / nombre, "w", encoding="utf-8")
        hasta, pausa = time.monotonic() + espera, 0.002
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                yield True
                return
            except BlockingIOError:
                if time.monotonic() >= hasta:
                    yield False
                    return
            time.sleep(pausa)
            pausa = min(0.02, pausa * 1.5)
    finally:
        if f:
            f.close()


@contextlib.contextmanager
def turno() -> Iterator[None]:
    """Lo que dura una orden. El turno se toma hasta que de verdad se lee algo compartido (mi_turno): una orden que solo
    sube el volumen no espera a nadie."""
    if getattr(_hilo, "dentro", False):      # una orden dentro de otra: el mismo turno
        yield
        return
    _hilo.dentro, _hilo.tomado = True, None
    try:
        yield
    finally:
        tomado, _hilo.dentro, _hilo.tomado = _hilo.tomado, False, None
        if tomado:
            tomado.__exit__(None, None, None)


def mi_turno() -> None:
    if getattr(_hilo, "dentro", False) and _hilo.tomado is None:
        _hilo.tomado = cerrado("turno.lock", ESPERA)
        _hilo.tomado.__enter__()


# ── Juntar ─────────────────────────────────────────────────────────────────────────────

def _clave(x: Any) -> Any:
    return x["id"] if isinstance(x, dict) and isinstance(x.get("id"), str) else json.dumps(x, sort_keys=True, ensure_ascii=False)


def juntar(base: Any, mio: Any, suyo: Any) -> Any:
    """Lo que cambié yo y lo que cambió el otro desde «base». Lo mismo cambiado de dos maneras: gana lo mío."""
    if mio == suyo or suyo == base:
        return mio
    if mio == base:
        return suyo
    if isinstance(mio, dict) and isinstance(suyo, dict):
        b = base if isinstance(base, dict) else {}
        out = {}
        for k in [*mio, *(k for k in suyo if k not in mio)]:
            v = juntar(b.get(k, _NADA), mio.get(k, _NADA), suyo.get(k, _NADA))
            if v is not _NADA:
                out[k] = v
        return out
    if isinstance(mio, list) and isinstance(suyo, list):
        return _listas(base if isinstance(base, list) else [], mio, suyo)
    return mio


def _listas(base: list[Any], mio: list[Any], suyo: list[Any]) -> list[Any]:
    b, m, s = ({_clave(x): x for x in l} for l in (base, mio, suyo))
    if len(m) != len(mio) or len(s) != len(suyo):        # con repetidos no hay cómo saber cuál es cuál
        return mio
    # el orden es el de quien lo cambió (si nadie, el que hay ahora); lo que agregó el otro va detrás de su vecino
    guia, otra = (s, m) if [k for k in m if k in b] == [k for k in b if k in m] else (m, s)
    orden = list(guia)
    antes = None
    for k in otra:
        if k not in guia:
            orden.insert(orden.index(antes) + 1 if antes in orden else (0 if antes is None and orden and k == next(iter(otra)) else len(orden)), k)
        antes = k
    out = []
    for k in orden:
        v = juntar(b.get(k, _NADA), m.get(k, _NADA), s.get(k, _NADA))
        if v is not _NADA:
            out.append(v)
    return out


def chocan(base: Any, mio: Any, suyo: Any) -> bool:
    """¿Los dos cambiaron lo mismo, y de otra manera?"""
    if mio == suyo or suyo == base or mio == base:
        return False
    if isinstance(mio, dict) and isinstance(suyo, dict) and isinstance(base, dict):
        return any(chocan(base.get(k, _NADA), mio.get(k, _NADA), suyo.get(k, _NADA)) for k in {**mio, **suyo, **base})
    if isinstance(mio, list) and isinstance(suyo, list) and isinstance(base, list):
        b, m, s = ({_clave(x): x for x in l} for l in (base, mio, suyo))
        return len(m) != len(mio) or len(s) != len(suyo) or any(chocan(b.get(k, _NADA), m.get(k, _NADA), s.get(k, _NADA)) for k in {**m, **s, **b})
    return True


def diferencia(antes: Any, ahora: Any) -> tuple[Any, Any]:
    """Lo que cambió, y nada más: «juntar(ahora', antes', lo de hoy)» lo deshace sin tocar lo demás. De una lista con
    «id», los que cambiaron, y el vecino de atrás de los que aparecen o se van (dice dónde iban)."""
    if isinstance(antes, dict) and isinstance(ahora, dict):
        a, b = {}, {}
        for k in {**antes, **ahora}:
            if antes.get(k, _NADA) != ahora.get(k, _NADA):
                x, y = diferencia(antes.get(k, _NADA), ahora.get(k, _NADA))
                a.update({k: x} if x is not _NADA else {})
                b.update({k: y} if y is not _NADA else {})
        return a, b
    if isinstance(antes, list) and isinstance(ahora, list):
        a, b = {_clave(x): x for x in antes}, {_clave(x): x for x in ahora}
        if len(a) == len(antes) and len(b) == len(ahora) and [k for k in a if k in b] == [k for k in b if k in a]:
            van = {k for k in {**a, **b} if a.get(k, _NADA) != b.get(k, _NADA)}
            for l, o in ((a, b), (b, a)):
                atras = None
                for k in l:
                    if k not in o and atras is not None:
                        van.add(atras)
                    atras = k
            return [x for k, x in a.items() if k in van], [x for k, x in b.items() if k in van]
    return antes, ahora


# ── Guardar ────────────────────────────────────────────────────────────────────────────

def _texto(ruta: Path) -> str | None:
    try:
        return ruta.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def guardar(ruta: Path, v: dict[str, Any], leido: str | None = None, *, completar: Callable[[dict[str, Any]], dict[str, Any]] = dict,
            sirve: Callable[[dict[str, Any]], bool] = lambda _: True, sangria: int = 1, modo: int = 0o644) -> dict[str, Any]:
    """Escribe «v». «leido»: el texto del que salió, si no lo trae puesto (Leido). «completar» deja un texto como lo deja
    quien lo lee (valores de fábrica); si lo juntado no «sirve», queda lo mío. Devuelve lo que quedó escrito."""
    leido = v.texto if isinstance(v, Leido) and v.texto is not None else leido
    mio = json.dumps(v, ensure_ascii=False, indent=sangria) + "\n"
    with cerrado("guardar.lock", ESPERA):
        ahora = _texto(ruta)
        final, texto = v, mio
        if leido is not None and ahora is not None and ahora != leido:
            try:
                junto = juntar(completar(json.loads(leido)), v, completar(json.loads(ahora)))
                if sirve(junto):
                    final, texto = junto, json.dumps(junto, ensure_ascii=False, indent=sangria) + "\n"
            except (ValueError, TypeError, AttributeError):      # uno de los dos no era legible: queda lo mío
                pass
        escribir_atomico(ruta, texto, modo)
    if isinstance(v, Leido):
        v.texto = mio                  # si lo sigue cambiando, lo suyo parte de aquí (no de lo que agregó el otro)
    return final


# ── Lo que la persona borró ────────────────────────────────────────────────────────────
# La sincronización solo borra en Google lo que está en esta lista: que algo falte en el archivo no basta (puede estar
# dañado, o venir de un respaldo viejo).

def _lista_borradas() -> dict[str, list[str]]:
    try:
        d = json.loads((state_dir() / "borradas.json").read_text(encoding="utf-8"))
        return {k: [str(x) for x in v] for k, v in d.items() if isinstance(v, list)}
    except (OSError, ValueError, AttributeError):
        return {}


def borradas(nombre: str) -> list[str]:
    return _lista_borradas().get(nombre, [])


def anotar(nombre: str, antes: list[dict[str, Any]], ahora: list[dict[str, Any]]) -> None:
    """Después de una orden: lo que estaba en Google (o en Aunori web) y ya no está aquí se anota; lo que volvió (Deshacer) se tacha."""
    anotar_google(nombre, antes, ahora)
    anotar_enlace(nombre, antes, ahora)


def anotar_google(nombre: str, antes: list[dict[str, Any]], ahora: list[dict[str, Any]]) -> None:
    _anotar(nombre, "google", antes, ahora)


def anotar_enlace(nombre: str, antes: list[dict[str, Any]], ahora: list[dict[str, Any]]) -> None:
    """Para Aunori web (enlace.py), donde cada cosa se llama igual que aquí. Sin ella no se anota nada."""
    if (config_dir() / "enlace.json").exists():
        _anotar("enlace-" + nombre, "id", antes, ahora)


def _anotar(nombre: str, clave: str, antes: list[dict[str, Any]], ahora: list[dict[str, Any]]) -> None:
    a, b = ({x[clave] for x in l if x.get(clave)} for l in (antes, ahora))
    if a != b:
        _cambiar_borradas(nombre, a - b, b - a)


def olvidar_todas(prefijo: str) -> None:
    """Al desconectar: las de Google son las que no empiezan por «enlace-»."""
    with cerrado("borradas.lock", ESPERA):
        d = _lista_borradas()
        queda = {k: v for k, v in d.items() if k.startswith("enlace-") != (prefijo == "enlace-")}
        if queda != d:
            escribir_atomico(state_dir() / "borradas.json", json.dumps(queda) + "\n")


def olvidar_borradas(nombre: str, gids: list[str]) -> None:
    if gids:
        _cambiar_borradas(nombre, set(), set(gids))


def _cambiar_borradas(nombre: str, mas: set[str], menos: set[str]) -> None:
    with cerrado("borradas.lock", ESPERA):
        d = _lista_borradas()
        l = [x for x in d.get(nombre, []) if x not in menos and x not in mas] + sorted(mas)
        if l != d.get(nombre, []):
            escribir_atomico(state_dir() / "borradas.json", json.dumps({**d, nombre: l[-2000:]}) + "\n")
