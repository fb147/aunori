# SPDX-License-Identifier: GPL-3.0-or-later
"""Registro de acciones (07 §5): ~/.local/state/aunori/acciones.log, una línea JSON por acción.

Cada línea: id, hora, accion, valor, anterior, origen, ok, mensaje, deshacible. Rota a los 5 MB y guarda 3 archivos viejos (acciones.log.1 … .3).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Iterator

from .base import ahora_iso, state_dir

LIMITE = 5 * 1024 * 1024
VIEJOS = 3


def ruta() -> Path:
    return state_dir() / "acciones.log"


def nuevo_id() -> str:
    import secrets
    return secrets.token_hex(4)


def _rotar(p: Path) -> None:
    try:
        if p.stat().st_size < LIMITE:
            return
    except FileNotFoundError:
        return
    for n in range(VIEJOS, 0, -1):
        viejo = p.with_name(f"{p.name}.{n}")
        anterior = p.with_name(f"{p.name}.{n - 1}") if n > 1 else p
        if anterior.exists():
            os.replace(anterior, viejo)


def anotar(linea: dict[str, Any]) -> dict[str, Any]:
    linea = {"id": linea.get("id") or nuevo_id(), "hora": ahora_iso(), **linea}
    p = ruta()
    p.parent.mkdir(parents=True, exist_ok=True)
    import fcntl
    # un candado para rotar y escribir: dos órdenes a la vez no rotan dos veces ni pierden una línea
    with open(p.with_name(p.name + ".lock"), "w") as candado:
        fcntl.flock(candado, fcntl.LOCK_EX)
        _rotar(p)
        fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)   # solo la persona lo lee
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps(linea, ensure_ascii=False) + "\n")
    return linea


def leer(n: int | None = None) -> list[dict[str, Any]]:
    """Las últimas n líneas (todas si n es None), de la más vieja a la más nueva."""
    lineas: list[dict[str, Any]] = []
    p = ruta()
    for archivo in [p.with_name(f"{p.name}.{k}") for k in range(VIEJOS, 0, -1)] + [p]:
        try:
            with archivo.open(encoding="utf-8") as f:
                for l in f:
                    try:
                        lineas.append(json.loads(l))
                    except json.JSONDecodeError:
                        continue
        except FileNotFoundError:
            continue
    return lineas[-n:] if n else lineas


def recientes() -> Iterator[dict[str, Any]]:
    return reversed(leer())


def buscar(id_: str) -> dict[str, Any] | None:
    return next((l for l in recientes() if l.get("id") == id_), None)


def deshechas(lineas: list[dict[str, Any]] | None = None) -> set[str]:
    """Conjunto de IDs ya deshechos (en O(N) leyendo una sola vez)."""
    items = leer() if lineas is None else lineas
    return {str(l["deshace"]) for l in items if l.get("deshace") and l.get("ok")}


def ya_deshecha(id_: str) -> bool:
    return id_ in deshechas()
