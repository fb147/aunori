# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «atajos» (09 §5): los atajos que cambia la persona, en ~/.config/aunori/personal/atajos.json.

Cada cambio escribe también personal/atajos.lua (una tabla sin código) y pide a Hyprland
AUNORI.atajos.recargar(): funciona al instante. Deshacer vuelve a la lista anterior.

  aunori atajos agregar <app|carpeta|web|accion> "<valor>" "<tecla>" "<nombre>" [reemplazar]
  aunori atajos tecla <id> "<tecla>" [reemplazar]     cambia la tecla de un rol, propuesto o propio
  aunori atajos activar <id> <sí|no>                  roles y propuestos
  aunori atajos quitar <propio-N>
  aunori atajos restaurar                             vuelve a los de fábrica (confirma)
  aunori atajos choca "<tecla>"                       (lectura) qué atajo usa esa tecla

Las teclas se escriben como en Hyprland: «SUPER + SHIFT + M», «SUPER + F7», «ALT + period».
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import datos, idioma
from .acciones import accion
from .base import Resultado, cache_dir, config_dir, ejecutar

MODS = ("SUPER", "SHIFT", "CTRL", "ALT")
RESERVADAS = {"SUPER + L", "SUPER + Q", "SUPER + SHIFT + Q", "SUPER + Escape", "SUPER + Tab", "ALT + Tab", "CTRL + ALT + Delete"}
ACCIONES = ("portapapeles", "captura", "centro", "calendario", "no-molestar", "luz-nocturna", "editar-inicio",
            "siguiente-paisaje", "ajustes", "bloquear")
NOMBRE = "personal/atajos"
_ALIAS_TECLA = {
    "espacio": "space", "space": "space",
    "esc": "escape", "escape": "escape",
    "impr pant": "print", "print": "print",
    "supr": "delete", "delete": "delete", "del": "delete",
    "intro": "return", "enter": "return", "return": "return",
    "retroceso": "backspace", "backspace": "backspace",
    "tab": "tab", "backtab": "tab",
    "ins": "insert", "insert": "insert",
    "←": "left", "left": "left",
    "→": "right", "right": "right",
    "↑": "up", "up": "up",
    "↓": "down", "down": "down",
}
_ALIAS_MOD = {"super": "super", "shift": "shift", "ctrl": "ctrl", "control": "ctrl", "alt": "alt"}


def _canon_tecla(k: str) -> str:
    b = k.strip().lower()
    return _ALIAS_TECLA.get(b, b)


def _canon_combo(t: str) -> str:
    partes = [p.strip() for p in re.split(r"\s*\+\s*", t.strip()) if p.strip()]
    if not partes:
        return ""
    mods = sorted({_ALIAS_MOD.get(p.lower(), p.lower()) for p in partes[:-1]})
    return "+".join([*mods, _canon_tecla(partes[-1])])


_RESERVADAS_CANON = {_canon_combo(r) for r in RESERVADAS}


def normal(t: str) -> str:
    """«super+shift + m» → «SUPER + SHIFT + M»; la última parte es la tecla (se respeta «period», «F7»…)."""
    partes = [p.strip() for p in re.split(r"\s*\+\s*", t.strip()) if p.strip()]
    if not partes:
        return ""
    mods = [p.upper() for p in partes[:-1]]
    mods = ["CTRL" if m == "CONTROL" else m for m in mods]
    tecla = partes[-1]
    tecla = tecla.upper() if len(tecla) == 1 else tecla
    orden = [m for m in MODS if m in mods]
    return " + ".join(orden + [tecla])


def _validar_tecla(t: str) -> str:
    n = normal(t)
    partes = n.split(" + ")
    if len(partes) < 2 or not all(p in MODS for p in partes[:-1]) or partes[-1].upper() in MODS:
        raise ValueError(idioma.t("La combinación lleva al menos un modificador (Super, Shift, Ctrl o Alt) y una tecla."))
    if _canon_combo(n) in _RESERVADAS_CANON:
        raise ValueError(idioma.t("«{tecla}» está reservada por el sistema.", tecla=n))
    return n


def exportados() -> list[dict[str, Any]]:
    try:
        return json.loads((cache_dir() / "atajos.json").read_text()).get("atajos", [])
    except (OSError, ValueError):
        return []


def _expandir_display(t: str) -> list[str]:
    partes = [p.strip() for p in re.split(r"\s*\+\s*", t.strip()) if p.strip()]
    if not partes:
        return []
    pref = " + ".join(partes[:-1])
    ultima = partes[-1]
    b = ultima.lower()
    if b == "flechas":
        claves = ["left", "right", "up", "down"]
    elif "/" in ultima and len(ultima) > 1:
        claves = [x.strip() for x in ultima.split("/") if x.strip()]
    elif m := re.fullmatch(r"(\d)[…\.]{1,3}(\d)", ultima):
        claves = [str(k) for k in range(int(m.group(1)), int(m.group(2)) + 1)]
    else:
        claves = [ultima]
    return [f"{pref} + {c}" if pref else c for c in claves]


def _combos_de(f: dict[str, Any]) -> set[str]:
    out = {_canon_combo(r) for r in (f.get("raw") or []) if r}
    for t in (f.get("teclas") or "").split(" · "):
        if t:
            for exp in _expandir_display(t):
                out.add(_canon_combo(exp))
    return out


def quien_usa(tecla: str, salvo: str = "") -> dict[str, Any] | None:
    obj = _canon_combo(normal(tecla))
    for f in exportados():
        if f.get("id") == salvo or not f.get("activo", True):
            continue
        if obj in _combos_de(f):
            return f
    return None


def _leer() -> dict[str, Any]:
    return datos.cargar(NOMBRE)[0]


def _copia() -> dict[str, Any]:
    return json.loads(json.dumps(_leer()))


def _quitar_tecla(a: dict[str, Any], f: dict[str, Any]) -> None:
    """«Reemplazar»: el que tenía la tecla se queda sin ella."""
    i = f.get("id", "")
    if i.startswith("rol-"):
        a["roles"].setdefault(i[4:], {})["activo"] = False
    elif i.startswith("propio-"):
        k = int(i[7:]) - 1
        if 0 <= k < len(a["propios"]):
            a["propios"].pop(k)
    elif f.get("origen") == "propuesto":
        a["propuestos"].setdefault(i, {})["activo"] = False
    else:
        raise ValueError(idioma.t("«{tecla}» es de «{nombre}», del sistema: elige otra.",
                                  tecla=normal(f.get("teclas", "")), nombre=f.get("nombre")))


def _choque(a: dict[str, Any], tecla: str, reemplazar: bool, salvo: str = "") -> None:
    f = quien_usa(tecla, salvo)
    if f:
        if not reemplazar:
            raise ValueError(idioma.t("«{tecla}» ya la usa «{nombre}». Elige otra o pide reemplazar.",
                                      tecla=tecla, nombre=f.get("nombre")))
        _quitar_tecla(a, f)


def _agregar(args: list[str]) -> dict[str, Any]:
    if len(args) < 4:
        raise ValueError(idioma.t('Uso: aunori atajos agregar <app|carpeta|web|accion> "valor" "tecla" "nombre" [reemplazar].'))
    tipo, valor, tecla, nombre = args[0], args[1].strip(), _validar_tecla(args[2]), args[3].strip()[:48]
    if tipo not in ("app", "carpeta", "web", "accion"):
        raise ValueError(idioma.t("El tipo es app, carpeta, web o accion."))
    if tipo == "carpeta" and not Path(valor).expanduser().is_dir():
        raise ValueError(idioma.t("Esa carpeta no existe."))
    if tipo == "web":
        if not re.match(r"https?://", valor):                  # «youtube.com»: como en el navegador
            valor = "https://" + valor
        if not re.fullmatch(r"https?://[^\s/]+\.?[^\s]*", valor):
            raise ValueError(idioma.t("Escribe la dirección de la página, por ejemplo wikipedia.org."))
    if tipo == "accion" and valor not in ACCIONES:
        raise ValueError(idioma.t("Acciones: {lista}.", lista=", ".join(ACCIONES)))
    if not valor or not nombre:
        raise ValueError(idioma.t("Falta el valor o el nombre."))
    a = _copia()
    _choque(a, tecla, len(args) > 4 and args[4] == "reemplazar")
    a["propios"].insert(0, {"tipo": tipo, "valor": str(Path(valor).expanduser()) if tipo == "carpeta" else valor,
                            "tecla": tecla, "nombre": nombre})
    a["_que"] = idioma.t("«{nombre}» con {tecla}", nombre=nombre, tecla=tecla)
    return a


def _tecla(args: list[str]) -> dict[str, Any]:
    if len(args) < 2:
        raise ValueError(idioma.t('Uso: aunori atajos tecla <id> "tecla" [reemplazar].'))
    i, t = args[0], _validar_tecla(args[1])
    a = _copia()
    propio = a["propios"][_lugar(a, i)] if i.startswith("propio-") else None      # antes de quitar otro: se recorren
    _choque(a, t, len(args) > 2 and args[2] == "reemplazar", salvo=i)
    if i.startswith("rol-"):
        a["roles"].setdefault(i[4:], {})["tecla"] = t
    elif propio is not None:
        propio["tecla"] = t
    else:
        if not any(f.get("id") == i and f.get("origen") == "propuesto" for f in exportados()):
            raise ValueError(idioma.t("«{id}» no es un atajo que se pueda cambiar (los del sistema no se cambian).", id=i))
        a["propuestos"].setdefault(i, {})["tecla"] = t
    a["_que"] = idioma.t("{id} con {tecla}", id=i, tecla=t)
    return a


def _activar(args: list[str]) -> dict[str, Any]:
    if len(args) != 2 or args[1].lower() not in ("sí", "si", "no", "yes", "y", "sim", "sì", "да", "д", "não", "nao", "нет", "н"):
        raise ValueError(idioma.t("Uso: aunori atajos activar <id> <sí|no>."))
    i, si = args[0], args[1].lower() in ("sí", "si", "yes", "y", "sim", "sì", "да", "д")
    a = _copia()
    if i.startswith("rol-"):
        a["roles"].setdefault(i[4:], {})["activo"] = si
    else:
        a["propuestos"].setdefault(i, {})["activo"] = si
    a["_que"] = idioma.t("{id} activo", id=i) if si else idioma.t("{id} desactivado", id=i)
    return a


def _lugar(a: dict[str, Any], id_: str) -> int:
    """El lugar de «propio-N» en la lista."""
    n = id_.removeprefix("propio-")
    if not n.isdecimal() or not 1 <= int(n) <= len(a["propios"]):
        raise ValueError(idioma.t("No hay un atajo «{id}».", id=id_))
    return int(n) - 1


def _quitar(args: list[str]) -> dict[str, Any]:
    if len(args) != 1 or not args[0].startswith("propio-"):
        raise ValueError(idioma.t("Di qué atajo propio quitar: propio-N."))
    a = _copia()
    x = a["propios"].pop(_lugar(a, args[0]))
    a["_que"] = idioma.t("«{nombre}» quitado", nombre=x["nombre"])
    return a


def _restaurar(args: list[str]) -> dict[str, Any]:
    a = datos.fabrica(NOMBRE)
    a["_que"] = idioma.t("los de fábrica")
    return a


def escribir_lua(a: dict[str, Any]) -> Path:
    from .hypr import a_lua
    p = config_dir() / "personal" / "atajos.lua"
    p.parent.mkdir(parents=True, exist_ok=True)
    limpio = {k: v for k, v in a.items() if k in ("roles", "propuestos", "propios")}
    p.write_text("-- GENERADO por aunori (atajos): una tabla de datos, sin código (09 §5.3).\nreturn " + a_lua(limpio) + "\n",
                 encoding="utf-8")
    return p


def _poner(v: dict[str, Any]) -> None:
    limpio = {k: x for k, x in v.items() if not k.startswith("_")}
    datos.guardar(NOMBRE, limpio)
    escribir_lua(limpio)
    ejecutar(["hyprctl", "eval", "AUNORI.atajos.recargar()"], timeout=5)


def _igual(v: dict[str, Any]) -> bool:
    return _leer() == {k: x for k, x in v.items() if not k.startswith("_")}


def _que(v: Any) -> str:
    return (v.get("_que") or idioma.t("como estaba")) if isinstance(v, dict) else str(v)


for _o, _f, _u in (("agregar", _agregar, '<tipo> "valor" "tecla" "nombre" [reemplazar]'),
                   ("tecla", _tecla, '<id> "tecla" [reemplazar]'),
                   ("activar", _activar, "<id> <sí|no>"), ("quitar", _quitar, "<propio-N>"),
                   ("restaurar", _restaurar, "")):
    accion(id=f"ata.{_o}", area="atajos", orden=_o, resumen="Atajos", uso=_u, validar=_f,
           leer=_leer, aplicar=_poner, verificar=_igual, describir=_que)


def choca(args: list[str]) -> Resultado:
    try:
        t = _validar_tecla(" ".join(args))
    except ValueError as e:
        return Resultado(False, str(e), {"valida": False})
    f = quien_usa(t)
    return Resultado(True, idioma.t("«{tecla}» la usa «{nombre}».", tecla=t, nombre=f["nombre"]) if f else idioma.t("«{tecla}» está libre.", tecla=t),
                     {"valida": True, "tecla": t, "libre": f is None, "de": f, "sistema": bool(f) and f.get("origen") == "sistema"})


# ── Usar un atajo por su nombre (13 §5.10): lo que no tiene otra orden, y los que agregó la persona ──

# Estos necesitan las teclas o el ratón sostenidos, son hablarle al asistente, o llevan un número («Super + 3»):
# para esos ya hay «escritorio ir», «ventana mover» y «elemento app»
_SOLO_TECLAS = re.compile(r"alt-tab|redimensionar|arrastrar|lateral-|entorno-(?:arriba|abajo)$|asistente$|dictado$|escribirle$|vista-atras$"
                          r"|(?:escritorio|llevar|enviar|elemento-app)$")
_PREGUNTAN = ("cerrar-todo", "cerrar-grupo", "salir")


def usables() -> list[dict[str, Any]]:
    return [f for f in exportados() if f.get("activo", True) and f.get("id") and not _SOLO_TECLAS.match(f["id"])]


def _usar(args: list[str]) -> dict[str, str]:
    from . import dispositivos
    dicho, hay = " ".join(args), usables()
    nombre = lambda f: idioma.t(f.get("nombre") or f["id"])  # noqa: E731
    repetido = {n for n in map(nombre, hay) if sum(nombre(f) == n for f in hay) > 1}      # dos se llaman igual: con su grupo
    x = dispositivos.elegir(dicho, [{"id": f["id"], "nombre": f"{nombre(f)} ({idioma.t(f['categoria'])})" if nombre(f) in repetido and f.get("categoria") else nombre(f),
                                     "nombres": [dispositivos.plano(nombre(f)), dispositivos.plano(f.get("nombre") or ""), f["id"].replace("-", " ")]} for f in hay],
                            lambda q: idioma.t("No hay un atajo «{atajo}».", atajo=q))
    return {"id": x["id"], "nombre": x["nombre"]}


def _correr(v: dict[str, str]) -> None:
    from .entornos import _hypr
    _hypr(f"AUNORI.atajos.correr({json.dumps(v['id'])})")


accion(id="ata.usar", area="atajos", orden="usar", resumen="Atajo", uso='"<nombre del atajo>"', validar=_usar, leer=lambda: None, aplicar=_correr,
       verificar=lambda v: True, deshacible=False, inocua=True, pedir_si=lambda v: v["id"] in _PREGUNTAN, describir=lambda v: v["nombre"],
       nota="lo que hace una combinación de teclas, si no hay otra orden para eso")

LECTURAS = {"choca": choca}
