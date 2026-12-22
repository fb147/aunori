# SPDX-License-Identifier: GPL-3.0-or-later
"""Apps, sitios y música (13 §5.6 y §5.7): lo que hace falta para moverse por el sistema sin tocarlo.

  aunori apps abrir "<app>" [en <lugar>]      una app instalada, aquí o en otro lugar sin ir a él
  aunori apps ir "<app>"                      a su ventana
  aunori apps cerrar "<app>"                  le pide cerrarse
  aunori web abrir "<sitio>" [en <lugar>]     un sitio conocido, o una dirección
  aunori web buscar "<texto>" [en <lugar>]
  aunori musica poner "<qué>" [en <lugar>]    busca y pone; comprueba que suene
  aunori musica volumen <0–100|+N|-N>         solo la música: ni el general ni el del juego
  aunori musica control <pausa|sigue|siguiente|anterior>

Abrir en otro lugar no mueve a la persona ni le quita el foco: lo hace Hyprland con una regla que dura lo
que tarda la ventana (E.abrir_en, hypr/lua/06-escritorios.lua). Con un juego enfrente, lo que se abre sin
decir dónde va a Libre.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import time
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import quote, quote_plus, urlsplit

from . import entornos, idioma, juegos, preferencias
from .acciones import accion
from .base import ejecutar

SITIOS = {
    "youtube": "https://www.youtube.com", "youtube music": "https://music.youtube.com", "gmail": "https://mail.google.com",
    "google": "https://www.google.com", "google drive": "https://drive.google.com", "drive": "https://drive.google.com",
    "google maps": "https://www.google.com/maps", "maps": "https://www.google.com/maps",
    "google calendar": "https://calendar.google.com", "google docs": "https://docs.google.com",
    "google classroom": "https://classroom.google.com", "classroom": "https://classroom.google.com",
    "whatsapp": "https://web.whatsapp.com", "whatsapp web": "https://web.whatsapp.com", "telegram web": "https://web.telegram.org",
    "netflix": "https://www.netflix.com", "spotify": "https://open.spotify.com", "disney plus": "https://www.disneyplus.com",
    "prime video": "https://www.primevideo.com", "twitch": "https://www.twitch.tv", "wikipedia": "https://www.wikipedia.org",
    "github": "https://github.com", "chatgpt": "https://chatgpt.com", "claude": "https://claude.ai", "gemini": "https://gemini.google.com",
    "facebook": "https://www.facebook.com", "instagram": "https://www.instagram.com", "twitter": "https://x.com",
    "reddit": "https://www.reddit.com", "tiktok": "https://www.tiktok.com", "linkedin": "https://www.linkedin.com",
    "amazon": "https://www.amazon.com", "mercado libre": "https://www.mercadolibre.com", "notion": "https://www.notion.so",
    "outlook": "https://outlook.live.com", "duckduckgo": "https://duckduckgo.com",
}
# lo que la app es, no cómo se llama → tipo de app predeterminada (preferencias.CATEGORIAS) o rol de Aunori
OFICIOS = {
    "navegador": "navegador", "navegador web": "navegador", "internet": "navegador", "browser": "navegador", "web browser": "navegador",
    "navegador de internet": "navegador", "браузер": "navegador", "terminal": "terminal", "consola": "terminal", "терминал": "terminal",
    "archivos": "archivos", "explorador": "archivos", "explorador de archivos": "archivos", "gestor de archivos": "archivos",
    "files": "archivos", "file manager": "archivos", "arquivos": "archivos", "gerenciador de arquivos": "archivos", "файлы": "archivos",
    "correo": "correo", "email": "correo", "mail": "correo", "notas": "notas", "notes": "notas",
}
ENVOLTORIOS = {"sh", "bash", "env", "flatpak", "python", "python3", "gtk-launch", "xdg-open", "electron", "wine", "java"}
AJUSTES = {"ajustes", "ajustes de aunori", "configuracion", "settings", "configuracoes", "impostazioni", "настроики", "настройки"}
ESPERA_VENTANA = 3.0
ESPERA_MUSICA = 8.0


def _sin_sistema() -> bool:
    return os.environ.get("AUNORI_SIN_SISTEMA") == "1"


def _cfg() -> dict[str, Any]:
    from . import asistente
    return asistente.ajustes()


# ── Reconocer un nombre dicho ────────────────────────────────────────────────────────────

def plano(t: str) -> str:
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn" or c == "̆")
    return " ".join(re.sub(r"[^\w+]+", " ", unicodedata.normalize("NFC", t)).split())


def como_suena(t: str) -> str:
    """Letras que suenan igual, iguales: el oído escribe «cen» o «sen» por «zen», y «kiti» por «kitty»."""
    t = plano(t).replace(" ", "")
    for a, b in (("qu", "k"), ("ph", "f"), ("sh", "s"), ("ch", "x"), ("h", ""), ("ce", "se"), ("ci", "si"), ("z", "s"),
                 ("c", "k"), ("ll", "y"), ("v", "b"), ("w", "u"), ("y", "i"), ("gu", "g")):
        t = t.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", t)


def _parecido(a: str, b: str) -> float:
    import difflib
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def instaladas() -> list[dict[str, Any]]:
    """Las apps que se ven en el menú, con los nombres por los que se les puede llamar."""
    vistas, _ = preferencias._vistas_desktop()
    out = []
    for id_, c in vistas.items():
        if c.get("NoDisplay") == "true" or c.get("Hidden") == "true" or not c.get("Exec") or c.get("Type", "Application") != "Application":
            continue
        nombre = preferencias._nombre_desktop(c, id_.removesuffix(".desktop"))
        exe = _limpiar_exec(c["Exec"])
        try:
            base = Path(shlex.split(exe)[0]).name
        except (ValueError, IndexError):
            continue
        ids = id_.removesuffix(".desktop")
        propia = "://" not in exe and base not in ENVOLTORIOS       # «steam steam://…» es un juego, no Steam
        nombres = [nombre, c.get("Name", ""), ids.split(".")[-1], base if propia else ""]
        out.append({"id": id_, "nombre": nombre, "orden": exe, "terminal": c.get("Terminal") == "true",
                    "clase": (c.get("StartupWMClass") or ids).lower(), "base": base,
                    "navegador": "x-scheme-handler/http" in c.get("MimeType", ""),
                    "nombres": list(dict.fromkeys(plano(n) for n in nombres if n))})
    return out


def nombres_comunes() -> list[str]:
    """Para que el oído las escriba bien: las apps de cada oficio, los apodos y los sitios propios, y Libre."""
    out = [idioma.t("Libre")]
    aj = _cfg()
    out += [str(k) for k in (aj.get("apodos") or {})] + [str(k) for k in (aj.get("sitios") or {})]
    for oficio in ("navegador", "terminal", "archivos", "notas"):
        try:
            out.append(re.sub(r"\s+(?:browser|web browser)$", "", resolver_app(oficio)["nombre"], flags=re.I))
        except (ValueError, OSError):
            pass
    return list(dict.fromkeys(out))


def _limpiar_exec(e: str) -> str:
    return " ".join(re.sub(r"\s@@u?(?=\s|$)|\s%[a-zA-Z]", "", " " + e).split())


def _mejores(q: str, opciones: list[tuple[list[str], Any]]) -> tuple[Any | None, list[Any]]:
    """(la que es, []) si no hay duda; (None, las que se parecen) si la hay."""
    exactas = [x for ns, x in opciones if q in ns]
    if exactas:
        return exactas[0], []
    suena = como_suena(q)
    empiezan = [x for ns, x in opciones if len(q) >= 3 and any(n.startswith(q + " ") or q.startswith(n + " ") and len(n) >= 3 for n in ns)]
    if len(empiezan) == 1:
        return empiezan[0], []
    if empiezan:                                    # «steam»: la de nombre más corto, si es claramente la app misma
        return None, empiezan[:4]
    notas = sorted(((max((_parecido(suena, como_suena(n)) for ns_ in [ns] for n in ns_), default=0.0), i)
                    for i, (ns, _) in enumerate(opciones)), reverse=True)
    if notas and suena:
        n0, i0 = notas[0]
        n1 = notas[1][0] if len(notas) > 1 else 0.0
        if n0 >= 0.8 and n0 - n1 >= 0.05:
            return opciones[i0][1], []
        return None, [opciones[i][1] for n, i in notas[:3] if n >= 0.6]
    return None, []


def resolver_app(dicho: str) -> dict[str, Any]:
    """La app instalada (o el juego) que la persona nombró. ValueError si no hay, o si hay duda."""
    apodos = {plano(k): str(v) for k, v in (_cfg().get("apodos") or {}).items()}
    q = plano(dicho)
    q = q if q in apodos else re.sub(r"^(?:el|la|los|las|mi|mis|un|una|otra|otro|the|my|an|another|o|a|um|uma|il|lo)\s+", "", q)
    q = re.sub(r"^(?:app|aplicacion|programa|juego|application|game|program)\s+(?:de\s+)?", "", q) or q
    if q in AJUSTES:
        return {"id": "aunori-ajustes", "nombre": idioma.t("Ajustes"), "orden": "qs -c aunori ipc call shell abrir ajustes", "clase": "org.quickshell", "base": "qs"}
    apps = instaladas()
    if q in apodos:
        q = plano(apodos[q].removesuffix(".desktop"))
    oficio = OFICIOS.get(q)
    if oficio:
        id_ = preferencias.predeterminada(oficio) if oficio in preferencias.CATEGORIAS else ""
        x = next((a for a in apps if a["id"] == id_), None)
        if not x:
            rol = entornos._rol(oficio, "kitty" if oficio == "terminal" else "")
            x = next((a for a in apps if rol and a["base"] == Path(rol.split()[0]).name), None) if rol.split() else None
        if x:
            return x
    lista = [(a["nombres"], a) for a in apps]
    try:
        vistos = {n for ns, _ in lista for n in ns}
        lista += [([plano(j["nombre"])], {"id": j["id"], "nombre": j["nombre"], "juego": True, "clase": ""})
                  for j in juegos.listar() if plano(j["nombre"]) not in vistos]
    except (OSError, ValueError):
        pass
    if re.search(r"\s(?:en|in|em|no|na|nel|в)\s", q) and not any(q in ns for ns, _ in lista):
        raise ValueError(idioma.t("No encuentro la app «{app}».", app=dicho))    # «zen en marte» no es Zen: falta el lugar
    x, parecidas = _mejores(q, lista)
    if x:
        return x
    if parecidas:
        raise ValueError(idioma.t("No encuentro la app «{app}». Se parecen: {lista}.", app=dicho,
                                  lista=", ".join(p["nombre"] for p in parecidas)))
    raise ValueError(idioma.t("No encuentro la app «{app}».", app=dicho))


def sitios() -> dict[str, str]:
    propios = {plano(str(k)): str(v) for k, v in (_cfg().get("sitios") or {}).items() if re.match(r"^https?://\S+$", str(v))}
    return {**SITIOS, **propios}


def _host(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return ""


def _direccion(d: str) -> str:
    """«ejemplo.com», «192.168.1.20:8096» o «casa.local» → dirección completa; «» si no lo parece."""
    d = d.strip()
    if re.match(r"^https?://\S+$", d) and _host(d):
        return d
    if re.fullmatch(r"(?:(?:\d{1,3}\.){3}\d{1,3}(?::\d{2,5})?|localhost(?::\d{2,5})?|[a-z0-9][a-z0-9.\-]*(?:\.local(?::\d{2,5})?|:\d{2,5}))(?:/\S*)?", d.lower()):
        return "http://" + d                         # en la red de la casa casi nunca hay https
    return "https://" + d if re.match(r"^[a-z0-9][a-z0-9.\-]*\.[a-z]{2,}(/\S*)?$", d.lower()) else ""


def resolver_sitio(dicho: str) -> str:
    """La dirección de un sitio: por su nombre, o tal cual si ya lo es («ejemplo.com», «https://…»)."""
    d = dicho.strip()
    if re.match(r"^https?://\S+$", d) and _host(d):
        return d
    todos = sitios()
    q = plano(d)
    if q in todos:                                   # tal cual lo nombró: «mi cine»
        return todos[q]
    q = re.sub(r"^(?:el|la|mi|the|my)\s+", "", q)
    q = re.sub(r"^(?:sitio|pagina|web|website|site)\s+(?:de\s+|web\s+de\s+)?", "", q)
    if q in todos:
        return todos[q]
    if _direccion(d):
        return _direccion(d)
    x, _ = _mejores(q, [([k], v) for k, v in todos.items()])
    if x:
        return x
    raise ValueError(idioma.t("No sé la dirección de «{sitio}». Dímela una vez («{sitio} está en ejemplo.com») y la recuerdo.", sitio=dicho))


def es_de_confianza(url: str, frase: str = "") -> bool:
    """¿Se abre sin preguntar? Un sitio conocido, o uno que la persona dijo en su frase (13 §5.6)."""
    h = _host(url)
    if not h:
        return False
    conocidos = {_host(u) for u in sitios().values()} | {_host(_cfg().get("buscador") or "")}
    if h in conocidos:
        return True
    dicho = plano(frase.replace(" punto ", ".")).replace(" ", "")
    return bool(dicho) and plano(h).replace(" ", "") in dicho


# ── El lugar ─────────────────────────────────────────────────────────────────────────────

LIBRE = {"libre", "free", "livre", "libero", "свободныи", "свободный"}
AQUI = {"aqui", "aca", "here", "qui", "здесь", "este escritorio", "este lugar"}


def resolver_lugar(dicho: str) -> dict[str, Any] | None:
    """None: aquí. «Libre», un elemento, o un entorno (su último elemento usado; si no, el primero)."""
    q = re.sub(r"^(?:el|la|mi|un|una|otro|otra|the|my|a|an)\s+", "", plano(dicho))
    q = re.sub(r"^(?:nuev[oa]\s+)?(?:ventana|espacio|zona|parte|window|space)\s+(?:de\s+)?", "", q) or q
    q = re.sub(r"^(?:entorno|escritorio|elemento|proyecto|materia|environment|desktop|project)\s+(?:de\s+)?", "", q) or q
    if q in AQUI:
        return None
    if q in LIBRE:
        return {"tipo": "libre", "nombre": idioma.t("Libre")}
    f = entornos.foto()
    activos = {e["id"]: e for e in f["entornos"]["entornos"] if e.get("estado", "activo") == "activo"}
    xs = [x for x in f["elementos"]["elementos"] if x["entorno"] in activos]
    x, _ = _mejores(q, [([plano(y["nombre"]), plano(y.get("sigla", ""))], y) for y in xs])
    e, _ = _mejores(q, [([plano(y["nombre"])], y) for y in activos.values()])
    if e is not None and (x is None or plano(e["nombre"]) == q):
        suyos = entornos.de_entorno(f, e)
        if not suyos:
            raise ValueError(idioma.t("«{entorno}» no tiene elementos: di «Libre» o un elemento.", entorno=e["nombre"]))
        x = suyos[0]
    if x is None:
        raise ValueError(idioma.t("No encuentro el lugar «{lugar}».", lugar=dicho))
    return {"tipo": "grupo", "e": activos[x["entorno"]]["numero"], "p": x["posicion"], "nombre": x["nombre"]}


def _navegador(dicho: str) -> bool:
    try:
        return bool(resolver_app(dicho).get("navegador"))
    except ValueError:
        return False


def _partir(args: list[str], uso: str) -> tuple[str, dict[str, Any] | None, str]:
    """Lo pedido, su lugar y el programa: «<qué> [en <lugar>] [con <app>]»."""
    if not args or not " ".join(args).strip():
        raise ValueError(uso)
    con = ""
    if len(args) >= 3 and args[-2] == "con":
        args, con = args[:-2], args[-1]
    lug: dict[str, Any] | None = None
    dijo = False
    for i in range(len(args) - 1, 0, -1):
        if args[i] == "en":
            donde = " ".join(args[i + 1:])
            try:
                lug, dijo = resolver_lugar(donde), True
            except ValueError:
                if con or not _navegador(donde):
                    raise
                con = donde                          # «en Zen» es con qué abrirlo, no dónde
            args = args[:i]
            break
    if not dijo and _jugando():
        lug = {"tipo": "libre", "nombre": idioma.t("Libre")}    # nunca encima del juego
    return " ".join(args).strip(), lug, con


def _jugando() -> bool:
    if _sin_sistema():
        return os.environ.get("AUNORI_PRUEBA_JUGANDO") == "1"
    from . import palabra
    return palabra.jugando()


# ── Abrir ────────────────────────────────────────────────────────────────────────────────

def _clientes() -> list[dict[str, Any]]:
    if _sin_sistema():
        return []
    try:
        return json.loads(ejecutar(["hyprctl", "clients", "-j"], timeout=3).stdout or "[]")
    except (ValueError, OSError, subprocess.TimeoutExpired):
        return []


def _es_de(c: dict[str, Any], app: dict[str, Any]) -> bool:
    k = str(c.get("class") or "").lower()
    return bool(k) and k in {app.get("clase", ""), app.get("base", "").lower(), app["id"].removesuffix(".desktop").lower()}


def _lua(v: Any) -> str:
    return json.dumps(v, ensure_ascii=False)


def _lanzar(orden: str, clase: str, lug: dict[str, Any] | None) -> None:
    """La orden en un lugar. Aquí: con el foco; en otro: sin mover a la persona."""
    if _sin_sistema():
        return
    if lug is None:
        entornos._hypr(f"AUNORI.atajos.lanzar({_lua(orden)}, {_lua(clase)})")
        return
    d = '"libre"' if lug["tipo"] == "libre" else f"{{ e = {int(lug['e'])}, p = {int(lug['p'])} }}"
    entornos._hypr(f"AUNORI.escritorios.abrir_en({_lua(orden)}, {_lua(clase)}, {d})")


def _esperar_nueva(antes: set[str], app: dict[str, Any], segundos: float) -> str:
    """La dirección de la ventana nueva de esa app, o «»."""
    fin = time.monotonic() + segundos
    while time.monotonic() < fin and not _sin_sistema():
        c = next((c for c in _clientes() if c["address"] not in antes and _es_de(c, app)), None)
        if c:
            return str(c["address"])
        time.sleep(0.12)
    return ""


def _con_lugar(nombre: str, lug: dict[str, Any] | None) -> str:
    return idioma.t("{cosa} en {lugar}", cosa=nombre, lugar=lug["nombre"]) if lug else nombre


def _orden_app(app: dict[str, Any], url: str = "") -> str:
    o = app["orden"]
    if app.get("terminal"):
        o = f"{entornos._rol('terminal', 'kitty')} -e {o}"
    if app.get("navegador"):
        o += " --new-window"
    return o + (" " + shlex.quote(url) if url else "")


def _val_abrir(args: list[str]) -> dict[str, Any]:
    dicho, lug, _ = _partir(args, idioma.t("Uso: aunori apps abrir \"<app>\" [en <lugar>]."))
    return {"app": resolver_app(dicho), "lugar": lug}


CONTEXTUALES = {"dolphin", "nautilus", "thunar", "nemo", "pcmanfm", "pcmanfm-qt", "kitty", "alacritty", "foot", "wezterm",
                "ghostty", "konsole", "code", "codium", "code-oss", "cursor"}   # nacen en la carpeta del lugar (06 §4.7)


def _abrir(v: dict[str, Any]) -> None:
    app, lug = v["app"], v["lugar"]
    if app.get("juego"):
        juegos._jugar(juegos._validar_jugar([app["id"]]))
        return
    cs = _clientes()
    if lug is None:
        ws = json.loads(ejecutar(["hyprctl", "activeworkspace", "-j"], timeout=3).stdout or "{}").get("id") if not _sin_sistema() else None
        ya = next((c for c in cs if _es_de(c, app) and (c.get("workspace") or {}).get("id") == ws), None)
        if ya:                                       # ya tiene una ventana aquí: a ella
            entornos._hypr(f'hl.dispatch(hl.dsp.focus({{ window = "address:{ya["address"]}" }}))')
            return
        if app["base"] in CONTEXTUALES:
            if not _sin_sistema():
                entornos._hypr(f"AUNORI.atajos.nueva({_lua(app['base'])})")
            _esperar_nueva({c["address"] for c in cs}, app, ESPERA_VENTANA)
            return
    _lanzar(_orden_app(app), app["clase"], lug)
    _esperar_nueva({c["address"] for c in cs}, app, ESPERA_VENTANA)


accion(id="apps.abrir", area="apps", orden="abrir", resumen="Abrir", uso='"<app>" [en <lugar>]', validar=_val_abrir,
       leer=lambda: None, aplicar=_abrir, verificar=lambda v: True, deshacible=False, inocua=True,
       describir=lambda v: _con_lugar(v["app"]["nombre"], v["lugar"]) if isinstance(v, dict) else "")


def _val_ventana(args: list[str]) -> dict[str, Any]:
    app = resolver_app(" ".join(args))
    suyas = [c for c in _clientes() if _es_de(c, app)]
    if not suyas and not _sin_sistema():
        raise ValueError(idioma.t("{app} no está abierta.", app=app["nombre"]))
    suyas.sort(key=lambda c: c.get("focusHistoryID", 99))
    return {"app": app, "ventanas": [c["address"] for c in suyas]}


def _ir(v: dict[str, Any]) -> None:
    if v["ventanas"]:
        entornos._hypr(f"AUNORI.escritorios.ir_a_ventana({_lua(v['ventanas'][0])})")


def _cerrar(v: dict[str, Any]) -> None:
    from . import ventanas
    ventanas.cerrar(v["ventanas"], v["app"]["nombre"])


accion(id="apps.ir", area="apps", orden="ir", resumen="Ir a la ventana", uso='"<app>"', validar=_val_ventana, leer=lambda: None,
       aplicar=_ir, verificar=lambda v: True, deshacible=False, inocua=True,
       describir=lambda v: v["app"]["nombre"] if isinstance(v, dict) else "")
accion(id="apps.cerrar", area="apps", orden="cerrar", resumen="Cerrar la app", uso='"<app>"', validar=_val_ventana, leer=lambda: None,
       aplicar=_cerrar, verificar=lambda v: True, deshacible=False, inocua=True, nota="todas sus ventanas",
       pedir_si=lambda v: len(v["ventanas"]) > 1 or bool(v["app"].get("juego")),
       describir=lambda v: v["app"]["nombre"] if isinstance(v, dict) else "")


# ── La web ───────────────────────────────────────────────────────────────────────────────

def _app_navegador(con: str = "") -> dict[str, Any]:
    if con:
        app = resolver_app(con)
        if app.get("navegador"):
            return app
    try:
        return resolver_app("navegador")
    except ValueError:
        raise ValueError(idioma.t("No hay un navegador predeterminado: elígelo en Ajustes › Apps.")) from None


def _val_web(args: list[str]) -> dict[str, Any]:
    dicho, lug, con = _partir(args, idioma.t("Uso: aunori web abrir \"<sitio>\" [en <lugar>]."))
    url = resolver_sitio(dicho)
    return {"url": url, "lugar": lug, "app": _app_navegador(con), "ver": _host(url) if len(url) < 60 else url[:200]}


def _val_buscar(args: list[str]) -> dict[str, Any]:
    texto, lug, con = _partir(args, idioma.t("Uso: aunori web buscar \"<texto>\" [en <lugar>]."))
    plantilla = str(_cfg().get("buscador") or "")
    if "{texto}" not in plantilla or not re.match(r"^https?://", plantilla):
        plantilla = "https://duckduckgo.com/?q={texto}"
    return {"url": plantilla.replace("{texto}", quote_plus(texto[:300])), "lugar": lug, "app": _app_navegador(con), "ver": f"«{texto[:80]}»"}


def _abrir_web(v: dict[str, Any]) -> str:
    antes = {c["address"] for c in _clientes()}
    _lanzar(_orden_app(v["app"], v["url"]), v["app"]["clase"], v["lugar"])
    return _esperar_nueva(antes, v["app"], ESPERA_VENTANA)


def _desc_web(v: Any) -> str:
    return _con_lugar(v["ver"], v["lugar"]) if isinstance(v, dict) else ""


accion(id="web.abrir", area="web", orden="abrir", resumen="Abrir en el navegador", uso='"<sitio o dirección>" [en <lugar>]', validar=_val_web,
       leer=lambda: None, aplicar=_abrir_web, verificar=lambda v: True, deshacible=False, inocua=True, describir=_desc_web)
def _propios() -> dict[str, str]:
    return {str(k): str(v) for k, v in (_cfg().get("sitios") or {}).items()}


def _val_recordar(args: list[str]) -> dict[str, str]:
    url = _direccion(args[-1]) if len(args) >= 2 else ""
    n = " ".join(" ".join(args[:-1]).split())
    if not url or not n or len(n) > 40:
        raise ValueError(idioma.t("Di el nombre y la dirección: «Jellyfin» 192.168.1.20:8096."))
    return {**{k: v for k, v in _propios().items() if plano(k) != plano(n)}, n: url}


def _guardar_sitios(v: dict[str, str]) -> None:
    from . import asistente
    from .base import escribir_atomico
    archivo = asistente._personal() / "ajustes.json"
    personal = asistente._leer_json(archivo)
    personal.pop("sitios", None)
    if v:
        personal["sitios"] = v
    archivo.parent.mkdir(parents=True, exist_ok=True)
    escribir_atomico(archivo, json.dumps(personal, ensure_ascii=False, indent=2) + "\n")
    asistente._recargar_servicio()


accion(id="web.recordar", area="web", orden="recordar", resumen="Recordar la dirección de un sitio propio", uso='"<nombre>" <dirección>',
       validar=_val_recordar, leer=_propios, aplicar=_guardar_sitios, verificar=lambda v: _propios() == v, pedir=True,
       describir=lambda v: ", ".join(f"{k} ({u})" for k, u in v.items()) if isinstance(v, dict) else "")
accion(id="web.buscar", area="web", orden="buscar", resumen="Buscar en la web", uso='"<texto>" [en <lugar>]', validar=_val_buscar,
       leer=lambda: None, aplicar=_abrir_web, verificar=lambda v: True, deshacible=False, inocua=True, describir=_desc_web)


# ── La música ────────────────────────────────────────────────────────────────────────────

def _playerctl(*args: str) -> str:
    if _sin_sistema() or not shutil.which("playerctl"):
        return ""
    try:
        return subprocess.run(["playerctl", *args], capture_output=True, text=True, timeout=2).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _reproductores() -> dict[str, str]:
    lineas = _playerctl("-a", "status", "--format", "{{playerInstance}}\t{{status}}").splitlines()
    return dict(x.split("\t", 1) for x in lineas if "\t" in x)


def buscar_cancion(que: str) -> str:
    """El id de la primera canción que da YouTube Music (o YouTube), o «»."""
    if _sin_sistema():
        return os.environ.get("AUNORI_PRUEBA_CANCION", "")
    if not shutil.which("yt-dlp"):
        return ""
    base = ["yt-dlp", "--ignore-config", "--no-warnings", "--flat-playlist", "--playlist-items", "1", "--print", "id"]
    for donde in (f"https://music.youtube.com/search?q={quote(que)}#songs", f"ytsearch1:{que}"):
        try:
            r = subprocess.run([*base, "--", donde], capture_output=True, text=True, timeout=12)
        except (OSError, subprocess.TimeoutExpired):
            continue
        id_ = (r.stdout.strip().splitlines() or [""])[0].strip()
        if re.fullmatch(r"[\w\-]{6,20}", id_):
            return id_
    return ""


def _val_poner(args: list[str]) -> dict[str, Any]:
    que, lug, con = _partir(args, idioma.t("Uso: aunori musica poner \"<artista o canción>\" [en <lugar>]."))
    return {"que": que[:120], "lugar": lug, "app": _app_navegador(con)}


def _ya_abierta(que: str) -> bool:
    """Si un reproductor ya tiene eso y está en pausa, sigue ahí: otra pestaña sobra. False si no lo tiene, o si no sonó."""
    pide = set(re.findall(r"\w+", plano(que))) - {"de", "del", "la", "el", "los", "las", "musica", "cancion", "canciones", "the", "music", "song", "by"}
    for x in _playerctl("-a", "metadata", "--format", "{{playerInstance}}\t{{status}}\t{{artist}} {{title}}").splitlines() if pide else ():
        q, estado, tiene = (x.split("\t", 2) + ["", ""])[:3]
        if pide <= set(re.findall(r"\w+", plano(tiene))):
            if estado != "Playing":
                _playerctl("-p", q, "play")
            for _ in range(8):
                if _reproductores().get(q) == "Playing":
                    return True
                time.sleep(0.25)
    return False


def _poner(v: dict[str, Any]) -> None:
    if _ya_abierta(v["que"]):
        return
    id_ = buscar_cancion(v["que"])
    if not id_:
        _abrir_web({**v, "url": f"https://music.youtube.com/search?q={quote_plus(v['que'])}"})
        raise ValueError(idioma.t("Abrí la búsqueda de «{que}», pero no pude elegir una canción por ti{falta}.", que=v["que"],
                                  falta="" if shutil.which("yt-dlp") else " (" + idioma.t("falta yt-dlp") + ")"))
    plantilla = str((_cfg().get("musica") or {}).get("direccion") or "")
    if "{id}" not in plantilla or not re.match(r"^https?://", plantilla):
        plantilla = "https://music.youtube.com/watch?v={id}&list=RDAMVM{id}"
    for q, e in _reproductores().items():            # dos músicas a la vez, no
        if e == "Playing":
            _playerctl("-p", q, "pause")
    _abrir_web({**v, "url": plantilla.replace("{id}", id_)})
    if _sin_sistema() or not shutil.which("playerctl"):
        return
    fin = time.monotonic() + ESPERA_MUSICA
    while time.monotonic() < fin:
        if "Playing" in _reproductores().values():
            return
        time.sleep(0.25)
    raise ValueError(idioma.t("Abrí «{que}», pero {app} no la deja sonar sola: dale play ahí. Para que suene sola siempre, en los ajustes de {app}: Privacidad y seguridad › Permisos › Reproducción automática › Permitir audio y video.",
                              que=v["que"], app=v["app"]["nombre"]))


accion(id="musica.poner", area="musica", orden="poner", resumen="Poner música", uso='"<artista, canción o ambiente>" [en <lugar>] [con <navegador>]',
       validar=_val_poner, leer=lambda: None, aplicar=_poner, verificar=lambda v: True, deshacible=False, inocua=True,
       describir=lambda v: _con_lugar(v["que"], v["lugar"]) if isinstance(v, dict) else "")


def _familia(pid: int) -> set[int]:
    """El proceso y los que lo lanzaron, sin llegar a la sesión."""
    out: set[int] = set()
    while pid > 1 and pid not in out and len(out) < 6:
        out.add(pid)
        try:
            campos = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").rsplit(")", 1)[1].split()
            nombre = Path(f"/proc/{int(campos[1])}/comm").read_text(encoding="utf-8").strip()
            if nombre.lower() in ("hyprland", "systemd", "init", "kthreadd", "bash", "zsh", "fish", "sh", "kitty"):
                break
            pid = int(campos[1])
        except (OSError, ValueError, IndexError):
            break
    return out


def _sonidos() -> list[dict[str, Any]]:
    ruta = os.environ.get("AUNORI_PRUEBA_SONIDOS")
    if ruta:                                         # las pruebas ponen aquí los suyos
        return json.loads(Path(ruta).read_text(encoding="utf-8"))["sonidos"]
    if _sin_sistema():
        return []
    r = ejecutar(["pactl", "-f", "json", "list", "sink-inputs"], timeout=3)
    try:
        crudos = json.loads(r.stdout or "[]")
    except ValueError:
        return []
    out = []
    for s in crudos:
        p = s.get("properties") or {}
        vols = [int(str(c.get("value_percent", "0")).rstrip("%") or 0) for c in (s.get("volume") or {}).values()]
        pid = str(p.get("application.process.id") or "")
        out.append({"id": s.get("index"), "nombre": p.get("application.name") or p.get("node.name") or "", "pid": int(pid) if pid.isdigit() else 0,
                    "rol": str(p.get("media.role") or "").lower(), "vol": max(vols, default=0)})
    return out


def _pids_musica() -> set[int]:
    """Los procesos que ofrecen un reproductor (los que salen en playerctl)."""
    ruta = os.environ.get("AUNORI_PRUEBA_SONIDOS")
    if ruta:
        return set(json.loads(Path(ruta).read_text(encoding="utf-8")).get("reproductores", []))
    r = ejecutar(["busctl", "--user", "list", "--no-legend"], timeout=3)
    return {int(c[1]) for c in (l.split() for l in (r.stdout or "").splitlines())
            if len(c) > 1 and c[0].startswith("org.mpris.MediaPlayer2.") and c[1].isdigit()}


def _pid_juego() -> int:
    if os.environ.get("AUNORI_PRUEBA_SONIDOS"):
        return int(json.loads(Path(os.environ["AUNORI_PRUEBA_SONIDOS"]).read_text(encoding="utf-8")).get("juego", 0))
    if not _jugando():
        return 0
    try:
        return int(json.loads(ejecutar(["hyprctl", "activewindow", "-j"], timeout=2).stdout or "{}").get("pid") or 0)
    except (ValueError, OSError, subprocess.TimeoutExpired):
        return 0


def musica_sonando() -> list[dict[str, Any]]:
    """Los sonidos que son música o video: los de un reproductor; sin ninguno, lo que no sea el juego ni un aviso."""
    juego = _pid_juego()
    del_juego = _familia(juego) if juego else set()
    todos = [s for s in _sonidos() if s["pid"] and s["pid"] != os.getpid() and s["nombre"] not in ("Asistente", idioma.t("Asistente"), "pw-play", "pw-cat")
             and s["rol"] not in ("event", "notification", "game") and not (del_juego and (s["pid"] in del_juego or _familia(s["pid"]) & del_juego))]
    pids = _pids_musica()
    suyos = [s for s in todos if s["pid"] in pids or _familia(s["pid"]) & pids]
    return suyos or ([] if juego else todos)


def _val_volumen(args: list[str]) -> dict[str, Any]:
    a = "".join(args).replace("%", "").replace("−", "-")
    if not re.fullmatch(r"[+-]?\d{1,3}", a):
        raise ValueError(idioma.t("Di el volumen de la música de 0 a 100, o un cambio como +10 o -10."))
    hay = musica_sonando()
    if not hay:
        raise ValueError(idioma.t("No hay música sonando."))
    n = int(a)
    return {"sonidos": {str(s["id"]): max(0, min(100, s["vol"] + n if a[0] in "+-" else n)) for s in hay}}


def _leer_volumen(v: dict[str, Any]) -> dict[str, Any]:
    ahora = {str(s["id"]): s["vol"] for s in _sonidos()}
    return {"sonidos": {k: ahora[k] for k in v["sonidos"] if k in ahora}}


def _aplicar_volumen(v: dict[str, Any]) -> None:
    ruta = os.environ.get("AUNORI_PRUEBA_SONIDOS")
    if ruta:
        d = json.loads(Path(ruta).read_text(encoding="utf-8"))
        for s in d["sonidos"]:
            s["vol"] = v["sonidos"].get(str(s["id"]), s["vol"])
        Path(ruta).write_text(json.dumps(d), encoding="utf-8")
        return
    for k, n in v["sonidos"].items():
        ejecutar(["pactl", "set-sink-input-volume", str(int(k)), f"{int(n)}%"], timeout=3)


def _desc_volumen(v: Any) -> str:
    vols = list((v or {}).get("sonidos", {}).values()) if isinstance(v, dict) else []
    return f"{max(vols)} %" if vols else ""


accion(id="musica.volumen", area="musica", orden="volumen", resumen="Volumen de la música", uso="<0–100|+N|-N>", validar=_val_volumen,
       leer=lambda: None, leer_de=_leer_volumen, aplicar=_aplicar_volumen, describir=_desc_volumen,
       verificar=lambda v: all(abs(_leer_volumen(v)["sonidos"].get(k, n) - n) <= 2 for k, n in v["sonidos"].items()))

CONTROLES = {"pausa": "pause", "sigue": "play", "siguiente": "next", "anterior": "previous"}


def _val_control(args: list[str]) -> str:
    if len(args) != 1 or args[0] not in CONTROLES:
        raise ValueError(idioma.t("Uso: aunori musica control <pausa|sigue|siguiente|anterior>."))
    if not _sin_sistema():
        if not shutil.which("playerctl"):
            raise ValueError(idioma.t("Falta playerctl para controlar los medios."))
        if not _reproductores():
            raise ValueError(idioma.t("No hay nada reproduciéndose."))
    return args[0]


def _control(o: str) -> None:
    if _sin_sistema():
        return
    est = _reproductores()
    if o == "pausa":                                 # todo lo que suene; lo demás, al que suena o al último
        for q in [q for q, e in est.items() if e == "Playing"]:
            _playerctl("-p", q, "pause")
        return
    q = next((q for q, e in est.items() if e == "Playing"), "")
    _playerctl(*(["-p", q] if q else []), CONTROLES[o])


accion(id="musica.control", area="musica", orden="control", resumen="Música", uso="<pausa|sigue|siguiente|anterior>", validar=_val_control,
       leer=lambda: None, aplicar=_control, verificar=lambda v: True, deshacible=False, inocua=True,
       describir=lambda v: {"pausa": idioma.t("en pausa"), "sigue": idioma.t("sigue"), "siguiente": idioma.t("siguiente"),
                            "anterior": idioma.t("anterior")}.get(str(v), str(v)))

LECTURAS: dict[str, Any] = {}
