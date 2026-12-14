# SPDX-License-Identifier: GPL-3.0-or-later
"""Datos de la persona (02 §4.3, 07 §6): ~/.config/aunori/<nombre>.json.

- Un archivo por tipo, con «version». Solo el motor escribe, siempre de forma atómica.
- Cada archivo tiene su esquema en plantillas/esquemas/<nombre>.json (un subconjunto de JSON
  Schema: type, const, properties, required, additionalProperties, items, enum, minimum, maximum,
  minLength, maxLength, pattern, default).
- Lo que falta se completa con los valores de fábrica (plantillas/<nombre>.json).
- Al leer una versión anterior se migra, dejando copia en ~/.local/state/aunori/copias/.
- Cada escritura buena deja «<nombre>.bueno.json» en copias/. Un archivo dañado no rompe nada:
  se usa la última copia buena y la respuesta lo dice («restaurado»).
"""

from __future__ import annotations

import copy
import datetime as dt
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any, Callable

from . import idioma
from .base import config_dir, escribir_json, ruta_repo, state_dir

# nombre → {versión de origen: función que la lleva a la siguiente}
MIGRACIONES: dict[str, dict[int, Callable[[dict[str, Any]], dict[str, Any]]]] = {}

# Todo muelle nace con archivos, navegador y terminal
MUELLE_BASE = ("archivos", "navegador", "terminal")
# Lo que traían de fábrica los muelles de las plantillas en versiones previas: se quita al migrar;
# lo que la persona fijó por su cuenta se queda
_MUELLE_VIEJO = {"archivos", "navegador", "terminal", "mensajes", "musica", "pdf", "notas", "codigo",
                 "video", "imagenes", "juegos"}


def con_muelle_base(muelle: list[str]) -> list[str]:
    return [a for a in MUELLE_BASE if a not in muelle] + list(muelle)


def _entornos_1(v: dict[str, Any]) -> dict[str, Any]:
    for e in v.get("entornos", []):
        e["muelle"] = con_muelle_base(e.get("muelle") or [])
    return v


def _entornos_2(v: dict[str, Any]) -> dict[str, Any]:
    for e in v.get("entornos", []):
        e["muelle"] = list(MUELLE_BASE) + [a for a in e.get("muelle") or [] if a not in _MUELLE_VIEJO]
    return v


MIGRACIONES["entornos"] = {1: _entornos_1, 2: _entornos_2}


class DatosInvalidos(ValueError):
    pass


def ruta(nombre: str) -> Path:
    return config_dir() / f"{nombre}.json"


def dir_copias() -> Path:
    return state_dir() / "copias"


def esquema(nombre: str) -> dict[str, Any]:
    return json.loads((ruta_repo() / "plantillas" / "esquemas" / f"{nombre}.json").read_text(encoding="utf-8"))


def fabrica(nombre: str) -> dict[str, Any]:
    p = ruta_repo() / "plantillas" / f"{nombre}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


# ── Validación ─────────────────────────────────────────────────────────────────────────

_TIPOS = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _tipo_ok(v: Any, t: str) -> bool:
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, _TIPOS[t])


def validar(v: Any, e: dict[str, Any], donde: str = "") -> list[str]:
    errores: list[str] = []
    t = e.get("type")
    if t:
        tipos = t if isinstance(t, list) else [t]
        if not any(_tipo_ok(v, x) for x in tipos):
            return [idioma.t("{donde}: se esperaba {tipos}", donde=donde or idioma.t("raíz"), tipos=" o ".join(tipos))]
    if "const" in e and v != e["const"]:
        errores.append(idioma.t("{donde}: debe ser {valor}", donde=donde, valor=e["const"]))
    if "enum" in e and v not in e["enum"]:
        errores.append(idioma.t("{donde}: «{valor}» no es uno de {lista}", donde=donde, valor=v, lista=e["enum"]))
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if "minimum" in e and v < e["minimum"]:
            errores.append(idioma.t("{donde}: menor que {minimo}", donde=donde, minimo=e["minimum"]))
        if "maximum" in e and v > e["maximum"]:
            errores.append(idioma.t("{donde}: mayor que {maximo}", donde=donde, maximo=e["maximum"]))
    if isinstance(v, str):
        if len(v) < e.get("minLength", 0) or len(v) > e.get("maxLength", 1 << 30):
            errores.append(idioma.t("{donde}: largo fuera de lo permitido", donde=donde))
        if "pattern" in e and not re.search(e["pattern"], v):
            errores.append(idioma.t("{donde}: formato no válido", donde=donde))
    if isinstance(v, dict):
        props = e.get("properties", {})
        for k in e.get("required", []):
            if k not in v:
                errores.append(idioma.t("{donde}.{clave}: falta", donde=donde, clave=k))
        for k, x in v.items():
            if k in props:
                errores += validar(x, props[k], f"{donde}.{k}")
            elif e.get("additionalProperties") is False:
                errores.append(idioma.t("{donde}.{clave}: no se conoce", donde=donde, clave=k))
            elif isinstance(e.get("additionalProperties"), dict):
                errores += validar(x, e["additionalProperties"], f"{donde}.{k}")
    if isinstance(v, list) and "items" in e:
        for i, x in enumerate(v):
            errores += validar(x, e["items"], f"{donde}[{i}]")
    return errores


def _completar(v: dict[str, Any], base: dict[str, Any]) -> dict[str, Any]:
    """Agrega lo que falta con los valores de fábrica, sin tocar lo que hay."""
    out = copy.deepcopy(v)
    for k, x in base.items():
        if k not in out:
            out[k] = copy.deepcopy(x)
        elif isinstance(x, dict) and isinstance(out[k], dict):
            out[k] = _completar(out[k], x)
    return out


# ── Leer y guardar ─────────────────────────────────────────────────────────────────────

def _copia(nombre: str, motivo: str) -> Path | None:
    p = ruta(nombre)
    if not p.exists():
        return None
    d = dir_copias()
    d.mkdir(parents=True, exist_ok=True)
    dest = d / f"{nombre}.{dt.datetime.now():%Y%m%d-%H%M%S}.{motivo}.json"
    shutil.copy2(p, dest)
    return dest


class VersionNueva(DatosInvalidos):
    """Datos escritos por un Aunori más nuevo: no se tocan ni se reemplazan (06 §9)."""


def _migrar(nombre: str, v: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    actual = esquema(nombre).get("properties", {}).get("version", {}).get("const")
    actual = actual or fabrica(nombre).get("version", 1)
    ver = v.get("version", 1)
    if ver == actual:
        return v, False
    if ver > actual:
        raise VersionNueva(idioma.t("{nombre}.json es de una versión más nueva ({ver}) que este Aunori ({actual}).",
                                    nombre=nombre, ver=ver, actual=actual))
    pasos = MIGRACIONES.get(nombre, {})
    while ver < actual:
        if ver not in pasos:
            raise DatosInvalidos(idioma.t("No hay migración de {nombre}.json desde la versión {ver}.",
                                          nombre=nombre, ver=ver))
        v = pasos[ver](copy.deepcopy(v))
        ver += 1
        v["version"] = ver
    return v, True


def cargar(nombre: str) -> tuple[dict[str, Any], str]:
    """(datos, aviso). aviso: "" · "nuevo" · "migrado" · "restaurado" (se usó la última copia buena)."""
    p = ruta(nombre)
    base = fabrica(nombre)
    if not p.exists():
        nuevo = _completar({}, base)
        if nombre == "entornos":
            for e in nuevo.get("entornos", []):
                if isinstance(e, dict) and isinstance(e.get("nombre"), str):
                    e["nombre"] = idioma.t(e["nombre"])
        return nuevo, "nuevo"
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(v, dict):
            raise DatosInvalidos(idioma.t("no es un objeto"))
        v, migrado = _migrar(nombre, v)
        v = _completar(v, base)
        errores = validar(v, esquema(nombre))
        if errores:
            raise DatosInvalidos("; ".join(errores[:5]))
        if migrado:
            _copia(nombre, "antes-de-migrar")
            guardar(nombre, v)
            return v, "migrado"
        return v, ""
    except VersionNueva:
        raise   # mejor no arrancar esa parte que pisar datos de una versión más nueva
    except (OSError, json.JSONDecodeError, DatosInvalidos) as e:
        _apartar_danado(nombre, str(e))
        bueno = dir_copias() / f"{nombre}.bueno.json"
        if bueno.exists():
            try:
                v = _completar(json.loads(bueno.read_text(encoding="utf-8")), base)
                if not validar(v, esquema(nombre)):
                    return v, "restaurado"
            except (OSError, json.JSONDecodeError):
                pass
        return _completar({}, base), "restaurado"


def _apartar_danado(nombre: str, por: str) -> None:
    """Antes de que alguien guarde encima, una copia del archivo dañado y un aviso (una vez por archivo dañado)."""
    p = ruta(nombre)
    try:
        marca = f"{p.stat().st_mtime_ns}"
    except OSError:
        return
    d = dir_copias()
    hecho = d / f"{nombre}.danado-visto"
    try:
        if hecho.exists() and hecho.read_text() == marca:
            return
        _copia(nombre, "danado")
        d.mkdir(parents=True, exist_ok=True)
        hecho.write_text(marca)
    except OSError:
        return
    import shutil as _sh
    import subprocess
    if _sh.which("notify-send") and not os.environ.get("AUNORI_SIN_SISTEMA"):
        subprocess.Popen(["notify-send", "-a", "Aunori", idioma.t("{nombre}.json estaba dañado", nombre=nombre),
                          idioma.t("Usé la última copia buena. El dañado quedó en {dir} ({detalle}).", dir=d, detalle=por[:120])],
                         start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def guardar(nombre: str, v: dict[str, Any]) -> None:
    errores = validar(v, esquema(nombre))
    if errores:
        raise DatosInvalidos("; ".join(errores[:5]))
    escribir_json(ruta(nombre), v)
    escribir_json(dir_copias() / f"{nombre}.bueno.json", v)


def reparar(nombre: str) -> str:
    """Si el archivo está dañado, aparta el dañado y escribe lo restaurado. Devuelve el aviso."""
    v, aviso = cargar(nombre)
    if aviso == "restaurado":
        _copia(nombre, "danado")
        guardar(nombre, v)
    return aviso
