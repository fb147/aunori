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

from .base import escribir_atomico, state_dir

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
    # el orden es el de quien lo cambió; lo que agregó el otro va detrás de su vecino
    guia, otra = (s, m) if list(m) == [k for k in b if k in m] and list(s) != [k for k in b if k in s] else (m, s)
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
