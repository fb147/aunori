# SPDX-License-Identifier: GPL-3.0-or-later
"""Rastro de la instalación (10 §7–§9): ~/.config/aunori/instalacion.json y antes-de-aunori/.

Lo usan `instalar`, `actualizar` y `desinstalar` por medio de `motor_aunori instalacion …`
(modulos/comun.sh), porque corren antes de que la orden `aunori` quede en ~/.local/bin:

  ver                          el registro tal como está
  modulos                      los módulos de esta cuenta que siguen puestos
  programas                    los grupos de programas elegidos (null: instalación de antes, con todos), los usos y lo ya dado
  respaldar <fecha> [--simular] --mover <rutas…> --copiar <rutas…>
                               guarda lo que se va a reemplazar en antes-de-aunori/<fecha>/
  gsettings-antes [--simular]  anota los valores de GNOME y de GTK (settings.ini) que el tema cambia (solo la primera vez)
  registrar [--simular] --version V --modulos a,b --sistema r1,r2 [--programas a,b] [--usos a,b] [--dados p1,p2] [--filter-chain-antes E]
                               «usos»: para qué es el equipo (paquetes/usos); «dados»: los paquetes de grupos y usos
                               que ya se pusieron una vez (si falta uno, la persona lo quitó y no se repone)
  deshacer [--simular]         lo de `desinstalar`: devuelve lo respaldado y manda a la
                               papelera lo que creó Aunori (nunca borra: `gio trash`)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from . import idioma
from .base import Resultado, ahora_iso, ruta_repo, xdg_dir

VERSION = 1
ENCABEZADO = "GENERADO por aunori"
# Lo que el tema cambiará en dconf: se anota antes para devolverlo al desinstalar.
GSETTINGS = [
    ("org.gnome.desktop.interface", "color-scheme"),
    ("org.gnome.desktop.interface", "gtk-theme"),
    ("org.gnome.desktop.interface", "icon-theme"),
    ("org.gnome.desktop.interface", "cursor-theme"),
    ("org.gnome.desktop.interface", "cursor-size"),
    ("org.gnome.desktop.interface", "font-name"),
]
# Y en los settings.ini de GTK, que son de la persona: solo estas claves (tema/generar_apps.py)
GTK_INI = ("gtk-3.0", "gtk-4.0")
GTK_CLAVES = ("gtk-theme-name", "gtk-application-prefer-dark-theme", "gtk-icon-theme-name")


def ruta_registro() -> Path:
    return xdg_dir("XDG_CONFIG_HOME", ".config") / "aunori" / "instalacion.json"


def dir_respaldos() -> Path:
    return xdg_dir("XDG_STATE_HOME", ".local/state") / "aunori" / "antes-de-aunori"


def cargar() -> dict[str, Any]:
    try:
        d = json.loads(ruta_registro().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def guardar(d: dict[str, Any]) -> None:
    p = ruta_registro()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def _relativa(p: Path) -> str:
    """Ruta relativa a la carpeta personal: así el registro no lleva el nombre de la cuenta."""
    try:
        return str(p.relative_to(Path.home()))
    except ValueError:
        return str(p)


def _absoluta(rel: str) -> Path:
    p = Path(rel)
    return p if p.is_absolute() else Path.home() / p


def es_de_aunori(p: Path) -> bool:
    """Un enlace a este repositorio o un archivo con el encabezado de los generadores."""
    repo = ruta_repo().resolve()
    if p.is_symlink():
        try:
            destino = p.resolve()
        except OSError:
            return False
        repos = [repo]
        viejo = cargar().get("ruta_anterior")
        if viejo:
            repos.append(_absoluta(viejo))
        return any(destino == r or r in destino.parents for r in repos)
    if p.is_file():
        try:
            cabeza = p.read_bytes()[:600].decode("utf-8", "replace")
        except OSError:
            return False
        return ENCABEZADO in cabeza
    return False


def _existe(p: Path) -> bool:
    return p.exists() or p.is_symlink()


def _a_la_papelera(p: Path, simular: bool) -> str:
    if simular:
        return idioma.t("[simular] gio trash ~/{ruta}", ruta=_relativa(p))
    r = subprocess.run(["gio", "trash", "--", str(p)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(idioma.t("No se pudo mandar a la papelera ~/{ruta}: {error}",
                                    ruta=_relativa(p), error=r.stderr.strip()))
    return idioma.t("a la papelera: ~/{ruta}", ruta=_relativa(p))


def _copiar(origen: Path, destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    if origen.is_dir() and not origen.is_symlink():
        shutil.copytree(origen, destino, symlinks=True)
    else:
        shutil.copy2(origen, destino, follow_symlinks=False)


# ── Respaldo ───────────────────────────────────────────────────────────────────────────

def respaldar(fecha: str, mover: list[str], copiar: list[str], simular: bool) -> Resultado:
    """10 §7 paso 3. «mover»: lo que se reemplaza por un enlace (siempre se aparta si no es
    de Aunori). «copiar»: lo que los generadores van a reescribir (una sola vez por ruta)."""
    d = cargar()
    respaldados: dict[str, str] = dict(d.get("respaldados") or {})
    creados: set[str] = set(d.get("creados") or [])
    destino_base = dir_respaldos() / fecha
    lineas: list[str] = []
    for modo, lista in (("mover", mover), ("copiar", copiar)):
        for ruta in lista:
            p = Path(ruta).expanduser()
            rel = _relativa(p)
            if not _existe(p):
                if rel not in respaldados:
                    creados.add(rel)
                continue
            if es_de_aunori(p):
                if rel not in respaldados:
                    creados.add(rel)   # lo puso Aunori: desinstalar lo quita
                continue
            if modo == "copiar" and (rel in respaldados or rel in creados):
                continue  # ya se respaldó o lo creó Aunori en una instalación anterior
            dest = destino_base / rel
            if simular:
                lineas.append(idioma.t("[simular] apartar ~/{ruta} → antes-de-aunori/{fecha}/", ruta=rel, fecha=fecha)
                              if modo == "mover"
                              else idioma.t("[simular] copiar ~/{ruta} → antes-de-aunori/{fecha}/", ruta=rel, fecha=fecha))
                continue
            if modo == "mover":
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(p), str(dest))
            else:
                _copiar(p, dest)
            respaldados.setdefault(rel, str(dest))
            creados.discard(rel)
            lineas.append(idioma.t("respaldado: ~/{ruta}", ruta=rel))
    if not simular:
        d["respaldados"] = respaldados
        d["creados"] = sorted(creados)
        guardar(d)
    if not lineas:
        lineas.append(idioma.t("Nada que respaldar: no había archivos propios en esos lugares."))
    return Resultado(True, "\n".join(lineas), {"respaldados": respaldados, "creados": sorted(creados)})


def _ini_gtk(v: str) -> Path:
    return xdg_dir("XDG_CONFIG_HOME", ".config") / v / "settings.ini"


def _renglones(p: Path) -> list[str] | None:
    try:
        return p.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None


def _gtk_antes() -> dict[str, dict[str, str] | None]:
    """Por versión de GTK, lo que decían esas claves; None si el archivo no existía."""
    antes: dict[str, dict[str, str] | None] = {}
    for v in GTK_INI:
        r = _renglones(_ini_gtk(v))
        antes[v] = None if r is None else {k.strip(): x.strip() for k, _, x in (l.partition("=") for l in r) if k.strip() in GTK_CLAVES}
    return antes


def _gtk_devolver(antes: dict[str, Any], simular: bool) -> list[str]:
    lineas = []
    for v, valores in antes.items():
        p = _ini_gtk(v)
        r = _renglones(p)
        if v not in GTK_INI or r is None:
            continue
        queda = [l for l in r if l.partition("=")[0].strip() not in GTK_CLAVES]
        if valores is None and not any("=" in l for l in queda):      # lo creó el tema y no tiene nada más
            lineas.append(_a_la_papelera(p, simular))
            continue
        nuevos = [f"{k}={x}" for k, x in (valores or {}).items() if k in GTK_CLAVES]
        i = next((n + 1 for n, l in enumerate(queda) if l.strip() == "[Settings]"), None)
        queda = ["[Settings]", *nuevos, *queda] if i is None else queda[:i] + nuevos + queda[i:]
        if simular:
            lineas.append(idioma.t("[simular] devolver ~/{ruta} como estaba", ruta=_relativa(p)))
        else:
            p.write_text("\n".join(queda) + "\n", encoding="utf-8")
            lineas.append(idioma.t("devuelto: ~/{ruta}", ruta=_relativa(p)))
    return lineas


def gsettings_antes(simular: bool) -> Resultado:
    d = cargar()
    if d.get("gsettings_antes") is not None:
        return Resultado(True, idioma.t("Los valores de GNOME de antes ya estaban anotados."), {"gsettings_antes": d["gsettings_antes"]})
    if not simular and "gtk_antes" not in d:
        d["gtk_antes"] = _gtk_antes()
        guardar(d)
    if not shutil.which("gsettings"):
        return Resultado(True, idioma.t("Sin gsettings: nada que anotar."), {})
    valores: dict[str, str] = {}
    for esquema, clave in GSETTINGS:
        r = subprocess.run(["gsettings", "get", esquema, clave], capture_output=True, text=True)
        if r.returncode == 0:
            valores[f"{esquema} {clave}"] = r.stdout.strip()
    if simular:
        return Resultado(True, idioma.n(len(valores), "[simular] anotar 1 valor de GNOME para devolverlo al desinstalar.",
                                        "[simular] anotar {n} valores de GNOME para devolverlos al desinstalar."), {})
    d["gsettings_antes"] = valores
    guardar(d)
    return Resultado(True, idioma.n(len(valores), "Anotado 1 valor de GNOME para devolverlo al desinstalar.",
                                    "Anotados {n} valores de GNOME para devolverlos al desinstalar."), {"gsettings_antes": valores})


# ── Registro ───────────────────────────────────────────────────────────────────────────

def registrar(version: str, modulos: list[str], sistema: list[str], filter_chain_antes: str, simular: bool,
              programas: list[str] | None = None, usos: list[str] | None = None, dados: list[str] | None = None) -> Resultado:
    d = cargar()
    ahora = ahora_iso()
    previos = [m for m in d.get("modulos") or [] if isinstance(m, str)]
    nuevos = previos + [m for m in modulos if m and m not in previos]
    # solo rutas: los registros viejos traían también su explicación, entre paréntesis
    sis = sorted({s.split(" (")[0] for s in d.get("archivos_sistema") or []} | {s for s in sistema if s})
    d.update({
        "version": VERSION,
        "aunori": version,
        "ruta": _relativa(ruta_repo()),
        "instalado": d.get("instalado") or ahora,
        "actualizado": ahora,
        "modulos": nuevos,
        "archivos_sistema": sis,
    })
    # se suman, como los módulos: decir que no después no quita lo instalado
    for clave, lista, viejos in (("programas", programas, ("kde", "navegador", "oficina")), ("usos", usos, ()), ("dados", dados, ())):
        if lista is not None:
            antes = [g for g in d.get(clave) or [] if isinstance(g, str) and g not in viejos]      # «viejos»: hoy son «basicas» y el uso «oficina»
            d[clave] = antes + [g for g in dict.fromkeys(lista) if g and g not in antes]
    if filter_chain_antes and "filter_chain_antes" not in d:
        d["filter_chain_antes"] = filter_chain_antes
    if simular:
        return Resultado(True, idioma.t("[simular] registrar módulos {lista}.",
                                        lista=", ".join(nuevos) or idioma.t("ninguno")), d)
    guardar(d)
    return Resultado(True, idioma.t("Registro al día ({ruta}): módulos {lista}.",
                                    ruta=_relativa(ruta_registro()), lista=", ".join(nuevos) or idioma.t("ninguno")), d)


# ── Desinstalar ────────────────────────────────────────────────────────────────────────

def deshacer(simular: bool) -> Resultado:
    """10 §9: lo creado por Aunori va a la papelera y lo respaldado vuelve a su lugar."""
    d = cargar()
    if not d:
        return Resultado(False, idioma.t("No hay instalacion.json: no se sabe qué instaló Aunori aquí."))
    lineas: list[str] = []
    respaldados: dict[str, str] = d.get("respaldados") or {}
    # Primero lo más profundo, para que un enlace de carpeta no se lleve lo de adentro.
    for rel in sorted(set(d.get("creados") or []) | set(respaldados), key=lambda r: -r.count("/")):
        p = _absoluta(rel)
        if _existe(p):
            lineas.append(_a_la_papelera(p, simular))
        resp = respaldados.get(rel)
        if resp and _existe(Path(resp)):
            if simular:
                lineas.append(idioma.t("[simular] devolver ~/{ruta} desde antes-de-aunori", ruta=rel))
            else:
                _copiar(Path(resp), p)
                lineas.append(idioma.t("devuelto: ~/{ruta}", ruta=rel))
    # Lo que creaba Aunori 0.1.0 para el respaldo programado: no está en «creados», pero es de Aunori
    for extra in ("aunori-respaldo.timer", "aunori-respaldo.service"):
        p = _absoluta(f".config/systemd/user/{extra}")
        if _existe(p):
            lineas.append(_a_la_papelera(p, simular))
    lineas += _gtk_devolver(d.get("gtk_antes") or {}, simular)      # instalado antes de que se anotaran: se quedan
    antes = d.get("gsettings_antes") or {}
    if antes and shutil.which("gsettings"):
        for clave_compuesta, valor in antes.items():
            esquema, clave = clave_compuesta.split(" ", 1)
            if simular:
                lineas.append(idioma.t("[simular] gsettings set {esquema} {clave} {valor}",
                                       esquema=esquema, clave=clave, valor=valor))
                continue
            # gsettings get devuelve el valor en formato GVariant; set lo acepta igual.
            subprocess.run(["gsettings", "set", esquema, clave, valor], capture_output=True, text=True)
        if not simular:
            lineas.append(idioma.t("Valores de GNOME devueltos ({n}).", n=len(antes)))
    lineas.append(_a_la_papelera(ruta_registro(), simular))
    return Resultado(True, "\n".join(lineas), {"filter_chain_antes": d.get("filter_chain_antes", "")})


def _tomar_lista(args: list[str], bandera: str) -> list[str]:
    if bandera not in args:
        return []
    i = args.index(bandera) + 1
    vals: list[str] = []
    while i < len(args) and not args[i].startswith("--"):
        vals.append(args[i])
        i += 1
    return vals


def _tomar_valor(args: list[str], bandera: str) -> str:
    vals = _tomar_lista(args, bandera)
    return vals[0] if vals else ""


def despachar(args: list[str], origen: str) -> Resultado:
    sub = args[0] if args else "ver"
    simular = "--simular" in args
    if sub == "ver":
        d = cargar()
        return Resultado(bool(d), idioma.t("Registro de la instalación.") if d else idioma.t("Aunori no está instalado aquí (no hay instalacion.json)."), d)
    if sub == "modulos":
        from . import modulos
        mods = modulos.para_actualizar([m for m in cargar().get("modulos") or [] if isinstance(m, str)])
        return Resultado(True, ", ".join(mods) or idioma.t("Sin módulos."), {"modulos": mods})
    if sub == "programas":
        d = cargar()
        g, usos, dados = ([x for x in d[k] if isinstance(x, str)] if isinstance(d.get(k), list) else None for k in ("programas", "usos", "dados"))
        return Resultado(True, ", ".join(g) if g else (idioma.t("Ninguno.") if g == [] else idioma.t("Sin registro (todos).")), {"programas": g, "usos": usos, "dados": dados or []})
    if sub == "respaldar" and len(args) >= 2:
        return respaldar(args[1], _tomar_lista(args, "--mover"), _tomar_lista(args, "--copiar"), simular)
    if sub == "gsettings-antes":
        return gsettings_antes(simular)
    if sub == "registrar":
        mods = [m.strip() for m in _tomar_valor(args, "--modulos").split(",") if m.strip()]
        sis = [s.strip() for s in _tomar_valor(args, "--sistema").split(",") if s.strip()]
        progs, usos, dados = ([g.strip() for g in _tomar_valor(args, b).split(",") if g.strip()] if b in args else None for b in ("--programas", "--usos", "--dados"))
        return registrar(_tomar_valor(args, "--version") or "desconocida", mods, sis,
                         _tomar_valor(args, "--filter-chain-antes"), simular, progs, usos, dados)
    if sub == "deshacer":
        return deshacer(simular)
    return Resultado(False, idioma.t("Uso: aunori instalacion ver | modulos | respaldar <fecha> --mover … --copiar … | "
                                     "gsettings-antes | programas | registrar --version V --modulos a,b --sistema r1,r2 [--programas a,b] | deshacer [--simular]"))
