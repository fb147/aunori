# SPDX-License-Identifier: GPL-3.0-or-later
"""Datos de la persona (02 §4.3, 07 §6): ~/.config/aunori/<nombre>.json.

- Un archivo por tipo, con «version». Solo el motor escribe, siempre de forma atómica, y sin pisar lo que otro proceso
  guardó entre leer y guardar (compartido.py).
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
import re
import shutil
import time
from pathlib import Path
from typing import Any, Callable

from . import compartido, idioma
from .base import avisar, cache_dir, config_dir, escribir_json, ruta_repo, state_dir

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


_leido: dict[str, str] = {}                               # lo último que este proceso leyó o guardó de cada tipo
GUARDA_COPIAS = 5                                        # de cada tipo, en copias/
A_MEDIAS = re.compile(r"\.[\w-]+(\.[\w-]+)*\.(json|conf|lua|ini|css|txt)\.[a-z0-9_]{8}")   # los de base.escribir_atomico
COPIA = re.compile(r"([\w-]+\.)(\d{8}-\d{6})(\.(?:danado|antes-de-migrar)\.json)")          # las de _copia
DE_FECHA = re.compile(r"\d{4}-\d\d-\d\d_\d{6}")                                         # las del instalador (10 §8)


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


def limpiar() -> list[str]:
    """Al entrar a la sesión: lo que solo ocupa sitio. Los archivos a medio escribir de Aunori con más de una hora (un apagón
    justo entre escribir y renombrar) y, en copias/, lo que pase de las GUARDA_COPIAS más nuevas de cada tipo."""
    quitados: list[str] = []
    for d in {state_dir(), state_dir() / "asistente", config_dir(), config_dir() / "personal", cache_dir()}:
        for f in d.glob(".*") if d.is_dir() else ():
            try:
                if A_MEDIAS.fullmatch(f.name) and f.is_file() and not f.is_symlink() and time.time() - f.stat().st_mtime > 3600:
                    f.unlink()
                    quitados.append(f.name)
            except OSError:
                continue
    grupos: dict[str, list[Path]] = {}
    for f in dir_copias().iterdir() if dir_copias().is_dir() else ():
        tipo = "" if DE_FECHA.fullmatch(f.name) and f.is_dir() else m[1] + m[3] if (m := COPIA.fullmatch(f.name)) else None
        if tipo is not None and not f.is_symlink():
            grupos.setdefault(tipo, []).append(f)
    for fs in grupos.values():
        for f in sorted(fs, key=lambda x: re.sub(r"\D", "", x.name))[:-GUARDA_COPIAS]:
            shutil.rmtree(f, ignore_errors=True) if f.is_dir() else f.unlink(missing_ok=True)
            quitados.append(f.name)
    return quitados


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
    compartido.mi_turno()
    p = ruta(nombre)
    base = fabrica(nombre)
    if not p.exists():
        nuevo = _completar({}, base)
        if nombre == "entornos":
            for e in nuevo.get("entornos", []):
                if isinstance(e, dict) and isinstance(e.get("nombre"), str):
                    e["nombre"] = idioma.t(e["nombre"])
        _leido[nombre] = json.dumps(nuevo, ensure_ascii=False)       # si otro lo crea entre tanto, se juntan
        return compartido.con_texto(nuevo, _leido[nombre]), "nuevo"
    try:
        texto = p.read_text(encoding="utf-8")
        v = json.loads(texto)
        if not isinstance(v, dict):
            raise DatosInvalidos(idioma.t("no es un objeto"))
        v, migrado = _migrar(nombre, v)
        v = _completar(v, base)
        errores = validar(v, esquema(nombre))
        if errores:
            raise DatosInvalidos("; ".join(errores[:5]))
        if migrado:
            _copia(nombre, "antes-de-migrar")
            _leido.pop(nombre, None)
            guardar(nombre, v)
            return compartido.con_texto(v, _leido[nombre]), "migrado"
        _leido[nombre] = texto
        return compartido.con_texto(v, texto), ""
    except VersionNueva:
        raise   # mejor no arrancar esa parte que pisar datos de una versión más nueva
    except (OSError, json.JSONDecodeError, DatosInvalidos) as e:
        _apartar_danado(nombre, str(e))
        _leido.pop(nombre, None)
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
    avisar(idioma.t("{nombre}.json estaba dañado", nombre=nombre),
           idioma.t("Usé la última copia buena. El dañado quedó en {dir} ({detalle}).", dir=d, detalle=por[:120]), icono="dialog-warning")


def guardar(nombre: str, v: dict[str, Any]) -> None:
    errores = validar(v, esquema(nombre))
    if errores:
        raise DatosInvalidos("; ".join(errores[:5]))
    base, e = fabrica(nombre), esquema(nombre)
    final = compartido.guardar(ruta(nombre), v, _leido.get(nombre), completar=lambda x: _completar(_migrar(nombre, x)[0], base),
                               sirve=lambda x: not validar(x, e))
    _leido[nombre] = json.dumps(v, ensure_ascii=False, indent=1) + "\n"
    escribir_json(dir_copias() / f"{nombre}.bueno.json", final)


def reparar(nombre: str) -> str:
    """Si el archivo está dañado, aparta el dañado y escribe lo restaurado. Devuelve el aviso."""
    v, aviso = cargar(nombre)
    if aviso == "restaurado":
        _copia(nombre, "danado")
        guardar(nombre, v)
    return aviso
