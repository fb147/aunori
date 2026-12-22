# SPDX-License-Identifier: GPL-3.0-or-later
"""Áreas «panel» y «temporizador», y vaciar los avisos (13 §5.10): lo que vive en el shell, por su IPC.

  aunori panel abrir|cerrar <panel>          centro, avisos, calendario… o como se le diga («centro de control»)
  aunori panel ajustes ["<página o fila>"]   Ajustes, justo en lo que se nombró («wifi», «luz nocturna»)
  aunori temporizador poner <10min|1h30|45s> ["<título>"]
  aunori temporizador quitar
  aunori avisos borrar                       vacía el centro de avisos (con su Deshacer)
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from typing import Any

from . import idioma
from .abrir import _mejores, plano
from .acciones import accion
from .base import ruta_repo

# panel de Estado.paneles → cómo se le dice
PANELES: dict[str, tuple[str, ...]] = {
    "centro": ("centro de control", "control center", "ajustes rapidos", "quick settings", "central de controle", "centro di controllo", "центр управления"),
    "avisos": ("notificaciones", "centro de avisos", "centro de notificaciones", "notifications", "notificacoes", "notifiche", "уведомления"),
    "calendario": ("calendar", "agenda", "календарь"),
    "medios": ("reproductor", "reproductor de musica", "musica", "player", "media", "media player", "плеер"),
    "apagado": ("menu de apagado", "power menu", "menu de energia", "menu desligar", "menu di spegnimento", "меню питания"),
    "apps": ("aplicaciones", "menu", "menu de apps", "menu de aplicaciones", "buscador", "lanzador", "launcher", "app menu", "aplicativos", "приложения"),
    "portapapeles": ("clipboard", "area de transferencia", "appunti", "буфер обмена"),
    "pantallas": ("modos de pantalla", "display modes", "telas", "schermi", "экраны"),
    "captura": ("barra de captura", "capture", "capturas", "screenshot", "cattura", "снимок"),
    "atajos": ("atajos de teclado", "panel de atajos", "shortcuts", "keyboard shortcuts", "atalhos", "scorciatoie", "горячие клавиши"),
    "ajustes": ("configuracion", "settings", "preferencias", "configuracoes", "impostazioni", "настройки"),
    "elemento": ("tarjeta", "tarjeta del elemento", "ficha", "element card"),
    "juegos": ("biblioteca de juegos", "biblioteca", "games", "game library", "jogos", "giochi", "игры"),
    "misiones": ("missions", "missoes", "missioni", "миссии"),
    "microfono": ("panel del microfono", "microphone", "mic", "microfone", "микрофон"),
    "bluetooth": ("aparatos bluetooth", "dispositivos bluetooth", "bluetooth devices", "dispositivos", "dispositivi bluetooth", "блютуз"),
    "rendimiento": ("monitor de rendimiento", "monitor del sistema", "administrador de tareas", "recursos", "performance", "system monitor", "task manager",
                    "desempenho", "prestazioni", "производительность"),
}


def nombre_panel(p: str) -> str:
    return {"centro": idioma.t("Centro de control"), "avisos": idioma.t("Avisos"), "calendario": idioma.t("Calendario"), "medios": idioma.t("Reproductor"),
            "apagado": idioma.t("Menú de apagado"), "apps": idioma.t("Apps"), "portapapeles": idioma.t("Portapapeles"), "pantallas": idioma.t("Pantallas"),
            "captura": idioma.t("Captura"), "atajos": idioma.t("Atajos"), "ajustes": idioma.t("Ajustes"), "elemento": idioma.t("Tarjeta del elemento"),
            "juegos": idioma.t("Juegos"), "misiones": idioma.t("Misiones"), "microfono": idioma.t("Micrófono"), "bluetooth": "Bluetooth", "rendimiento": idioma.t("Rendimiento")}.get(p, p)


def shell(*args: str) -> None:
    """Se lo pide al shell; si no está, lo dice."""
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1":
        return
    if not shutil.which("qs"):
        raise ValueError(idioma.t("El escritorio no respondió."))
    try:
        r = subprocess.run(["qs", "-c", "aunori", "ipc", "call", *args], capture_output=True, text=True, timeout=4)
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError(idioma.t("El escritorio no respondió.")) from None
    if r.returncode != 0:
        raise ValueError(idioma.t("El escritorio no respondió."))


def pregunta(*args: str) -> str | None:
    """Lo mismo, con lo que conteste. None: no hay shell (o es uno de antes, sin esa llamada)."""
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1" or not shutil.which("qs"):
        return None
    try:
        r = subprocess.run(["qs", "-c", "aunori", "ipc", "call", *args], capture_output=True, text=True, timeout=4)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def _sin_articulo(t: str) -> str:
    q = plano(t)
    return re.sub(r"^(?:el|la|los|las|mi|mis|the|my|o|a|os|as|il|lo|i|gli|le)\s+", "", q)


def cual(dicho: str) -> str:
    """El panel que se nombró."""
    q = re.sub(r"^(?:panel|panel de|panel del)\s+(?=\S)", "", _sin_articulo(dicho))
    q = _sin_articulo(q)
    if q in PANELES:
        return q
    x, _ = _mejores(q, [([p, plano(nombre_panel(p)), *ns], p) for p, ns in PANELES.items()]) if q else (None, [])
    if not x:
        raise ValueError(idioma.t("No hay un panel «{panel}». Hay: {lista}.", panel=dicho, lista=", ".join(PANELES)))
    return x


def nombrado(dicho: str) -> str | None:
    """El panel, solo si se dijo justo su nombre y no hay una app ni un lugar que se llame así («música», «agenda»)."""
    from . import abrir
    q = _sin_articulo(dicho)
    p = next((p for p, ns in PANELES.items() if q == p or q in ns or q == plano(nombre_panel(p))), None)
    if p is None or p == "ajustes" and q != "ajustes":
        return p
    try:
        ocupado = any(q in a["nombres"] for a in abrir.instaladas()) or abrir.resolver_lugar(dicho) is not None
    except (ValueError, OSError):
        ocupado = False
    return None if ocupado and p != "ajustes" else p


def _val_cerrar(args: list[str]) -> str:
    q = _sin_articulo(" ".join(args))
    return "" if q in ("", "panel", "paneles", "todo", "todos", "eso", "all", "everything", "tudo", "tutto", "все") else cual(q)


accion(id="panel.abrir", area="panel", orden="abrir", resumen="Abrir", uso="<centro|avisos|calendario|medios|apagado|apps|portapapeles|"
       "pantallas|captura|atajos|ajustes|elemento|juegos|misiones|microfono|bluetooth|rendimiento>",
       validar=lambda a: cual(" ".join(a)), leer=lambda: None, aplicar=lambda p: shell("shell", "abrir", p), verificar=lambda p: True,
       deshacible=False, inocua=True, describir=nombre_panel)
accion(id="panel.cerrar", area="panel", orden="cerrar", resumen="Cerrar", uso="[panel]", validar=_val_cerrar, leer=lambda: None,
       aplicar=lambda p: shell("shell", "cerrar", p), verificar=lambda p: True, deshacible=False, inocua=True,
       describir=lambda p: nombre_panel(p) if p else idioma.t("los paneles"))


# ── Ajustes, en la página o la fila que se nombró ─────────────────────────────────────────

def indice() -> tuple[list[tuple[str, str]], list[tuple[str, str, str]]]:
    """Las páginas (id, título) y las filas (página, título, sinónimos) del buscador de Ajustes."""
    t = (ruta_repo() / "shell" / "superficies" / "ajustes" / "indice.js").read_text(encoding="utf-8")
    return (re.findall(r'\{\s*id:\s*"([^"]+)",\s*titulo:\s*"([^"]+)"', t), re.findall(r'\["([a-z]+)",\s*"([^"]+)",\s*"([^"]+)"\]', t))


def pagina(dicho: str) -> dict[str, str]:
    """{pagina, fila, nombre} de lo que se nombró; vacío: Ajustes como estaba."""
    q = _sin_articulo(dicho)
    q = re.sub(r"^(?:ajustes?|configuracion|preferencias|opciones|pagina|settings|options|configuracoes|impostazioni|настройки)(?:\s+|$)", "", q)
    q = re.sub(r"^(?:de|del|para|for|of|di|do|da)\s+", "", q)
    q = _sin_articulo(re.sub(r"\s+settings$", "", q))
    if not q:
        return {"pagina": "", "fila": "", "nombre": idioma.t("Ajustes")}
    pags, filas = indice()
    titulos = {id_: idioma.t(t) for id_, t in pags}
    de_pagina = lambda id_: {"pagina": id_, "fila": "", "nombre": titulos[id_]}  # noqa: E731
    de_fila = lambda f: {"pagina": f[0], "fila": f[1], "nombre": f"{titulos.get(f[0], '')} › {idioma.t(f[1])}"}  # noqa: E731
    nombres = lambda t: {plano(t), plano(idioma.t(t))}  # noqa: E731
    for id_, t in pags:
        if q == id_ or q in nombres(t):
            return de_pagina(id_)
    justas = [f for f in filas if q in nombres(f[1])]
    if justas:
        return de_fila(justas[0])
    pide = set(q.split()) - {"de", "del", "la", "el", "los", "las", "y", "the", "of", "and"}
    con = [f for f in filas if pide and pide <= set(plano(f"{f[1]} {idioma.t(f[1])} {f[2]} {idioma.t(f[2])}").split())]
    if con:
        en_titulo = [f for f in con if pide <= set(plano(f"{f[1]} {idioma.t(f[1])}").split())]
        con = en_titulo or con
        return de_fila(con[0]) if len(con) == 1 or len({f[0] for f in con}) > 1 else de_pagina(con[0][0])
    x, _ = _mejores(q, [(sorted(nombres(t)), ("p", id_)) for id_, t in pags] + [(sorted(nombres(f[1])), ("f", f)) for f in filas])
    if not x:
        raise ValueError(idioma.t("No hay nada de «{que}» en Ajustes. Páginas: {lista}.", que=dicho, lista=", ".join(titulos.values())))
    return de_pagina(x[1]) if x[0] == "p" else de_fila(x[1])


accion(id="panel.ajustes", area="panel", orden="ajustes", resumen="Abrir en Ajustes", uso='["<página o ajuste>"]',
       validar=lambda a: pagina(" ".join(a)), leer=lambda: None, aplicar=lambda v: shell("shell", "ajustes", v["pagina"], v["fila"]),
       verificar=lambda v: True, deshacible=False, inocua=True, describir=lambda v: v["nombre"] if isinstance(v, dict) else "")


# ── El temporizador de la isla ───────────────────────────────────────────────────────────

_DICHAS = {"media hora": 1800, "un cuarto de hora": 900, "cuarto de hora": 900, "una hora y media": 5400, "hora y media": 5400, "una hora": 3600,
           "un minuto": 60, "half an hour": 1800, "half hour": 1800, "an hour": 3600, "an hour and a half": 5400, "a minute": 60,
           "meia hora": 1800, "uma hora": 3600, "um minuto": 60, "mezz ora": 1800, "mezzora": 1800, "un ora": 3600, "полчаса": 1800, "час": 3600}
_RE_DURA = re.compile(r"(?:(\d{1,2})\s*(?:h|horas?|hours?|hrs?|ora|ore|ч|час\w*)\s*)?(?:(?:y|e|and|и)\s+)?(?:(\d{1,3})\s*(?:m|min|mins|minutos?|minutes?|minuti|minuto|мин\w*)?\s*)?"
                      r"(?:(?:y|e|and|и)\s+)?(?:(\d{1,5})\s*(?:s|seg|segundos?|secs?|seconds?|secondi|secondo|сек\w*))?")


def segundos(dicho: str) -> int:
    """«10min», «1h30», «media hora», «90 segundos»; un número solo son minutos. 0 si no se entiende."""
    q = plano(dicho)
    if q in _DICHAS:
        return _DICHAS[q]
    m = _RE_DURA.fullmatch(q)
    if not q or not m or not any(m.groups()):
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def dura(s: int) -> str:
    partes = [f"{s // 3600} h" if s >= 3600 else "", f"{s % 3600 // 60} min" if s % 3600 >= 60 else "", f"{s % 60} s" if s % 60 else ""]
    return " ".join(p for p in partes if p)


def _val_temporizador(args: list[str]) -> dict[str, Any]:
    for i in range(min(len(args), 6), 0, -1):              # «10 min pasta»: lo más largo que sea una duración, y el resto el título
        s = segundos(" ".join(args[:i]))
        if s:
            if s > 86400:
                raise ValueError(idioma.t("El temporizador llega hasta 24 horas."))
            return {"segundos": s, "titulo": " ".join(args[i:])[:60]}
    raise ValueError(idioma.t("Uso: aunori temporizador poner <10min|1h30|45s> [\"<título>\"]."))


accion(id="temporizador.poner", area="temporizador", orden="poner", resumen="Temporizador", uso='<10min|1h30|45s> ["<título>"]',
       validar=_val_temporizador, leer=lambda: None, aplicar=lambda v: shell("shell", "temporizador", str(v["segundos"]), v["titulo"]),
       verificar=lambda v: True, deshacible=False, inocua=True,
       describir=lambda v: dura(v["segundos"]) + (f" · {v['titulo']}" if v["titulo"] else "") if isinstance(v, dict) else "")
accion(id="temporizador.quitar", area="temporizador", orden="quitar", resumen="Temporizador quitado", uso="", validar=lambda a: True,
       leer=lambda: None, aplicar=lambda v: shell("shell", "temporizador", "0", ""), verificar=lambda v: True, deshacible=False, inocua=True,
       describir=lambda v: "")
accion(id="avisos.borrar", area="avisos", orden="borrar", resumen="Avisos borrados", uso="", validar=lambda a: True, leer=lambda: None,
       aplicar=lambda v: shell("avisos", "borrarTodo"), verificar=lambda v: True, deshacible=False, inocua=True, describir=lambda v: "")

LECTURAS: dict[str, Any] = {}
