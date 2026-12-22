# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «juegos»: los juegos instalados, detectados solos, para la barra lateral del
entorno Juegos. No se agregan a mano: aparecen al instalarlos.

  aunori juegos listar      [{id, nombre, icono, lanzar, origen, ultimo, eac}]
  aunori juegos jugar <id>  abre el juego en los escritorios de su tienda (el elemento «Epic» o «Steam»)
  aunori juegos actualizar  busca otra vez tiendas y juegos y dice qué cambió
  aunori juegos sincronizar cada tienda con su elemento en Juegos y el widget Biblioteca
  aunori juegos instalar <tienda>  Steam, Epic, Heroic o Lutris en una terminal

Fuentes: la tienda de Epic (installations.jsonl), las bibliotecas de Steam (libraryfolders.vdf → appmanifest_*.acf) y las apps del sistema con
la categoría «Game» (Epic por Heroic, GOG, itch, Lutris, juegos nativos). Los lanzadores y herramientas
(Steam, Heroic, Lutris, GOverlay, MangoHud…) no son juegos y quedan fuera.
"""

from __future__ import annotations

import json
import re
import shlex
from pathlib import Path
from typing import Any

from . import idioma
from .base import Resultado

HOME = Path.home()
STEAM = [HOME / ".local/share/Steam", HOME / ".steam/steam", HOME / ".var/app/com.valvesoftware.Steam/.local/share/Steam"]
# lo que Steam instala que no es un juego
NO_JUEGO_STEAM = re.compile(r"(proton|steam linux runtime|steamworks|redistributable|steamvr|soundtrack)", re.I)
# lanzadores y herramientas con categoría Game
LANZADORES = re.compile(r"^(steam|com\.valvesoftware\.steam|heroic|com\.heroicgameslauncher\.hgl|lutris|net\.lutris\.lutris|"
                        r"epic-games-launcher|legendary|minigalaxy|itch|io\.itch\.itch|bottles|com\.usebottles\.bottles|"
                        r"io\.github\.benjamimgois\.goverlay|goverlay|mangojuice|protonup-qt|net\.davidotek\.pupgui2|"
                        r"protonplus|com\.vysp3r\.protonplus|gamescope|gamemode|steamtinkerlaunch|sc-controller)$", re.I)


def _vdf_valores(texto: str, clave: str) -> list[str]:
    return re.findall(r'"' + clave + r'"\s+"([^"]*)"', texto)


def _steam() -> list[dict[str, Any]]:
    juegos, vistos = [], set()
    for raiz in STEAM:
        lf = raiz / "steamapps" / "libraryfolders.vdf"
        rutas = [raiz]
        try:
            rutas += [Path(p) for p in _vdf_valores(lf.read_text(errors="replace"), "path")]
        except OSError:
            pass
        for r in rutas:
            for m in sorted((r / "steamapps").glob("appmanifest_*.acf")):
                try:
                    t = m.read_text(errors="replace")
                except OSError:
                    continue
                appid = (_vdf_valores(t, "appid") or [""])[0]
                nombre = (_vdf_valores(t, "name") or [""])[0]
                if not appid or not nombre or appid in vistos or NO_JUEGO_STEAM.search(nombre):
                    continue
                vistos.add(appid)
                ultimo = (_vdf_valores(t, "LastPlayed") or ["0"])[0]
                juegos.append({"id": "steam-" + appid, "nombre": nombre, "icono": "steam_icon_" + appid,
                               "lanzar": f"steam steam://rungameid/{appid}", "origen": "Steam",
                               "ultimo": int(ultimo) if ultimo.isdigit() else 0})   # para «Seguir jugando»
    return juegos


# Epic: su lanzador para Linux anota cada instalación en installations.jsonl (una línea
# por cambio: vale la última de cada una), el título en la caché del catálogo y la portada en
# shortcut-icons/<sha1("ns:item:artifact")[:16]>.png.
EPIC = HOME / ".local/share/com.epicgames.eglv2"


def _epic() -> list[dict[str, Any]]:
    import hashlib
    try:
        lineas = (EPIC / "installations.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    inst: dict[str, dict[str, Any]] = {}
    for l in lineas:
        try:
            d = json.loads(l)
        except ValueError:
            continue
        if d.get("installationId"):
            inst[d["installationId"]] = d
    def leer(rel: str) -> dict[str, Any]:
        try:
            return json.loads((EPIC / rel).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
    catalogo = leer("cache/prod/catalog-cache.json").get("items", {})
    jugados: dict[str, str] = {}
    for cuenta in leer("last-played.json").values():
        if isinstance(cuenta, dict):
            jugados.update(cuenta)
    juegos = []
    for d in inst.values():
        carpeta = Path(d.get("dir", ""))
        if not d.get("complete") or not d.get("launchExecutable") or not carpeta.is_dir():
            continue   # a medio instalar, desinstalado o no es un juego (complementos)
        clave = f"{d['namespace']}:{d['itemId']}:{d['artifactId']}"
        item = (catalogo.get(d["itemId"]) or {}).get("item") or {}
        icono = EPIC / "shortcut-icons" / (hashlib.sha1(clave.encode()).hexdigest()[:16] + ".png")
        ultimo = 0
        if jugados.get(clave):
            from datetime import datetime
            try:
                ultimo = int(datetime.fromisoformat(re.sub(r"(\.\d{6})\d+", r"\1", jugados[clave])).timestamp())
            except ValueError:
                pass
        juegos.append({"id": "epic-" + d["artifactId"].lower(), "nombre": item.get("title") or carpeta.name,
                       "icono": str(icono) if icono.is_file() else "epic-games-launcher",
                       "lanzar": "epic-games-launcher " + shlex.quote(f"com.epicgames.launcher://apps/{clave}?action=launch&silent=true"),
                       "origen": "Epic", "ultimo": ultimo,
                       # Easy Anti-Cheat: solo abre en el núcleo «-eac» (modo juegos)
                       "eac": any(carpeta.glob("*/Binaries/Win64/EasyAntiCheat")) or (carpeta / "EasyAntiCheat").is_dir()})
    return juegos


def _nombre_desktop(e: Any, respaldo: str) -> str:
    cod = idioma.activo()
    claves = ("Name[pt_BR]", "Name[pt]", "Name") if cod == "pt" else (("Name",) if cod == "en" else (f"Name[{cod}]", "Name"))
    for k in claves:
        if e.get(k):
            return e[k]
    return respaldo


def _escritorio() -> list[dict[str, Any]]:
    import configparser
    juegos = []
    dirs = [HOME / ".local/share/applications", Path("/usr/share/applications"), Path("/var/lib/flatpak/exports/share/applications"),
            HOME / ".local/share/flatpak/exports/share/applications"]
    vistos = set()
    for d in dirs:
        for f in sorted(d.glob("*.desktop")) if d.is_dir() else []:
            if f.stem in vistos or LANZADORES.match(f.stem):
                continue
            try:
                if not f.is_file() or "X-Epic-Games-Launcher-Link" in f.read_text(errors="replace"):
                    continue
            except OSError:
                continue
            c = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                c.read(f, encoding="utf-8")
                e = c["Desktop Entry"]
            except (configparser.Error, KeyError, UnicodeDecodeError):
                continue
            cats = e.get("Categories", "")
            if "Game" not in cats.split(";") or e.get("NoDisplay", "").lower() == "true" or e.get("Hidden", "").lower() == "true":
                continue
            exe = e.get("Exec", "")
            m = re.search(r"steam://rungameid/(\d+)", exe)
            vistos.add(f.stem)
            juegos.append({"id": ("steam-" + m.group(1)) if m else "app-" + f.stem, "nombre": _nombre_desktop(e, f.stem),
                           "icono": e.get("Icon", ""), "lanzar": re.sub(r"\s%[UuFfikc]", "", exe).strip(),
                           "origen": "Steam" if m else ("Heroic" if "heroic" in exe.lower() else "Sistema")})
    return juegos


def listar() -> list[dict[str, Any]]:
    por_id: dict[str, dict[str, Any]] = {}
    for j in _epic() + _steam() + _escritorio():   # un acceso directo de Steam no duplica el juego de su biblioteca
        por_id.setdefault(j["id"], j)
    return sorted(por_id.values(), key=lambda j: j["nombre"].lower())


# ── Tiendas ────────────────────────────────────────────────────────────────
# En Juegos los elementos son las tiendas. Steam y Epic están siempre (atenuadas y con «Instalar» si
# faltan); Heroic y Lutris aparecen solas al instalarlas. Una tienda se reconoce por su elemento:
# el que lleva su nombre. «clase»: la ventana del lanzador, para traerla en vez de abrir otra.
TIENDAS = [
    {"id": "steam", "nombre": "Steam", "sigla": "STM", "color": "Índigo", "siempre": True,
     "bin": "steam", "flatpak": "com.valvesoftware.Steam", "app": "steam", "paquete": "steam", "clase": r"^[Ss]team$",
     "texto": "La tienda de Valve. Sus juegos de Windows corren con Proton, sin configurar nada."},
    {"id": "epic", "nombre": "Epic", "sigla": "EPI", "color": "Ocre", "siempre": True,
     "bin": "epic-games-launcher", "flatpak": "", "app": "epic-games-launcher", "paquete": "epic-games-launcher-bin",
     "clase": r"^EpicGamesLauncher$",
     "texto": "El lanzador oficial de Epic Games para Linux (vista previa). Fortnite y los juegos con Easy Anti-Cheat piden el modo juegos."},
    {"id": "heroic", "nombre": "Heroic", "sigla": "HER", "color": "Ciruela", "siempre": False,
     "bin": "heroic", "flatpak": "com.heroicgameslauncher.hgl", "app": "heroic", "paquete": "heroic-games-launcher-bin",
     "clase": r"^[Hh]eroic$", "texto": "Juegos de Epic, GOG y Amazon con Wine o Proton."},
    {"id": "lutris", "nombre": "Lutris", "sigla": "LUT", "color": "Oliva", "siempre": False,
     "bin": "lutris", "flatpak": "net.lutris.Lutris", "app": "lutris", "paquete": "lutris",
     "clase": r"^(lutris|net\.lutris\.Lutris)$", "texto": "Juegos de muchas tiendas y emuladores en un solo lugar."},
]
_ORIGEN = {"steam": ("Steam",), "epic": ("Epic",), "heroic": ("Heroic",), "lutris": ()}


def _plano(t: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


# Ventanas que nunca son el juego aunque su título lo nombre («Hollow Knight Wiki — Zen»): igual que Jugando.qml
_NO_JUEGO = re.compile(r"^(org\.kde\.)?(zen(-browser)?|firefox|librewolf|chromium|google-chrome(-stable)?|brave(-browser)?"
                       r"|vivaldi[-a-z]*|opera|microsoft-edge[-a-z]*|kitty|alacritty|foot|konsole|org\.wezfurlong\.wezterm"
                       r"|com\.mitchellh\.ghostty|code|code-oss|cursor|zed|dolphin|okular|kate|obsidian|org\.telegram\.desktop"
                       r"|discord|vesktop|spotify|mpv|vlc|steam|heroic|com\.heroicgameslauncher\.hgl|lutris|net\.lutris\.lutris"
                       r"|org\.quickshell)$", re.I)


def de_ventana(clase: str, titulo: str, lista: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
    """El juego de una ventana (13 §7.5), con la misma regla que la barra (Jugando.qml): la clase
    steam_app_<id>, o el título de un juego de la biblioteca, nunca en un navegador ni en una terminal."""
    m = re.fullmatch(r"steam_app_(\d+)", clase or "")
    js = lista if lista is not None else listar()
    if m:
        jid = f"steam-{m.group(1)}"
        return next((j for j in js if j["id"] == jid), {"id": jid, "nombre": titulo or jid})
    if not titulo or _NO_JUEGO.match(clase or ""):
        return None
    t = re.sub(r"[^a-z0-9]+", " ", _plano(titulo)).strip()
    if len(t) < 4:
        return None
    for j in js:
        n = re.sub(r"[^a-z0-9]+", " ", _plano(j["nombre"])).strip()
        if len(n) >= 4 and (t == n or t.startswith(n + " ")):
            return j
    return None


def _flatpak(app: str) -> bool:
    return bool(app) and any((d / f"{app}.desktop").is_file() for d in (
        Path("/var/lib/flatpak/exports/share/applications"), HOME / ".local/share/flatpak/exports/share/applications"))


def tiendas(juegos: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    import shutil
    js = listar() if juegos is None else juegos
    out = []
    for t in TIENDAS:
        nativa = bool(shutil.which(t["bin"]))
        flat = not nativa and _flatpak(t["flatpak"])
        out.append({**t, "texto": idioma.t(t["texto"]), "instalada": nativa or flat,
                    "lanzar": t["bin"] if nativa else f"flatpak run {t['flatpak']}" if flat else "",
                    "app": t["app"] if nativa else t["flatpak"] if flat else t["app"],
                    "juegos": sum(1 for j in js if j.get("origen") in _ORIGEN[t["id"]])})
    return out


def de_elemento(x: dict[str, Any]) -> dict[str, Any] | None:
    """La tienda de un elemento de Juegos (por su nombre o su id), o None."""
    n = _plano(x.get("nombre", "")) + " " + x.get("id", "")
    return next((t for t in tiendas([]) if t["id"] in n), None)


def _entornos_juegos(f: dict[str, Any]) -> list[dict[str, Any]]:
    return [e for e in f["entornos"]["entornos"] if e.get("plantilla") == "juegos" and e.get("estado", "activo") == "activo"]


_ESTADO = HOME / ".local/state/aunori/juegos.json"


def _estado() -> dict[str, Any]:
    try:
        return json.loads(_ESTADO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _guardar_estado(d: dict[str, Any]) -> None:
    _ESTADO.parent.mkdir(parents=True, exist_ok=True)
    tmp = _ESTADO.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    tmp.replace(_ESTADO)


def _falta(f: dict[str, Any], ts: list[dict[str, Any]]) -> bool:
    """¿Hay que sincronizar? Una tienda sin su elemento o un entorno Juegos sin la biblioteca puesta."""
    from .entornos import de_entorno
    puestos = _estado().get("biblioteca", [])
    for e in _entornos_juegos(f):
        nombres = " ".join(_plano(x["nombre"]) + " " + x["id"] for x in de_entorno(f, e))
        if any((t["siempre"] or t["instalada"]) and t["id"] not in nombres for t in ts) or e["id"] not in puestos:
            return True
    return False


def _datos(js: list[dict[str, Any]]) -> dict[str, Any]:
    from .entornos import foto, de_entorno
    f = foto()
    ts = tiendas(js)
    for t in ts:
        t["elementos"] = [x["id"] for e in _entornos_juegos(f) for x in de_entorno(f, e)
                          if t["id"] in _plano(x["nombre"]) + " " + x["id"]]
    return {"juegos": js, "tiendas": ts, "pendiente": _falta(f, ts), "modo": modo()}


def l_listar(args: list[str]) -> Resultado:
    j = listar()
    return Resultado(True, idioma.n(len(j), "1 juego.", "{n} juegos.") if j else idioma.t("No hay juegos instalados todavía."), _datos(j))


def l_actualizar(args: list[str]) -> Resultado:
    """Busca otra vez tiendas y juegos y dice qué cambió desde la última vez (botón «Actualizar» y cada minuto)."""
    js = listar()
    est = _estado()
    antes = est.get("vistos")
    ahora = {j["id"]: j["nombre"] for j in js}
    nuevos = [ahora[i] for i in ahora if antes is not None and i not in antes]
    idos = [antes[i] for i in (antes or {}) if i not in ahora]
    if antes != ahora:
        est["vistos"] = ahora
        _guardar_estado(est)
    d = _datos(js)
    d.update({"nuevos": nuevos, "idos": idos})
    partes = []
    if nuevos:
        partes.append(idioma.n(len(nuevos), "Nuevo en el muelle: {lista}", "{n} juegos nuevos en el muelle: {lista}",
                               lista=", ".join(nuevos)))
    if idos:
        partes.append(idioma.t("Ya no está: {lista}", lista=", ".join(idos)))
    msg = (". ".join(partes) + "." if partes
           else (idioma.n(len(js), "Todo al día: 1 juego.", "Todo al día: {n} juegos.") if js
                 else idioma.t("Todo al día: aún no hay juegos instalados.")))
    return Resultado(True, msg, d)


def _sincronizar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    """Cada entorno Juegos con el elemento de cada tienda (las de siempre y las instaladas) y, una
    sola vez, el widget Biblioteca al frente (si luego lo quitas, no vuelve)."""
    from .entornos import de_entorno, _nuevo_elemento
    ts = tiendas([])
    est = _estado()
    puestos = est.get("biblioteca", [])
    hechos = []
    for e in _entornos_juegos(f):
        for t in ts:
            nombres = " ".join(_plano(x["nombre"]) + " " + x["id"] for x in de_entorno(f, e))
            if (t["siempre"] or t["instalada"]) and t["id"] not in nombres:
                _nuevo_elemento(f, e, t["nombre"], t["sigla"], t["color"])
                hechos.append(t["nombre"])
        if e["id"] not in puestos:
            if "biblioteca" not in [w.split(":")[0] for w in e.get("inicio", [])]:
                e["inicio"] = (["biblioteca"] + e.get("inicio", []))[:12]
                hechos.append(idioma.t("Biblioteca"))
            puestos.append(e["id"])
    if puestos != est.get("biblioteca"):
        est["biblioteca"] = puestos
        _guardar_estado(est)
    f["_que"] = idioma.t("Juegos: {lista}", lista=", ".join(hechos)) if hechos else idioma.t("Juegos al día")
    return f


# Instalar una tienda: pacman si está en tus repositorios; si no, el AUR con paru; si tampoco, cómo conseguirla
def _multilib() -> bool:
    import subprocess
    try:
        r = subprocess.run(["pacman-conf", "--repo-list"], capture_output=True, text=True, timeout=5)
        return "multilib" in r.stdout.split()
    except (OSError, subprocess.TimeoutExpired):
        return True


def _validar_instalar(args: list[str]) -> dict[str, Any]:
    import shutil, subprocess
    t = next((t for t in tiendas([]) if args and t["id"] == _plano(args[0])), None)
    if not t:
        raise ValueError(idioma.t("Uso: aunori juegos instalar <steam|epic|heroic|lutris>."))
    if t["instalada"]:
        raise ValueError(idioma.t("{tienda} ya está instalada.", tienda=t["nombre"]))
    if t["id"] == "steam" and not _multilib():
        raise ValueError(idioma.t("Steam está en el repositorio multilib, que no está activo. Corre «./instalar --modulos juegos» "
                                  "en la carpeta de Aunori: lo activa (pide tu contraseña) e instala Steam."))
    if subprocess.run(["pacman", "-Si", t["paquete"]], capture_output=True, timeout=20).returncode == 0:
        return {"id": t["id"], "nombre": t["nombre"], "paquete": t["paquete"], "via": "pacman"}
    if shutil.which("paru"):
        return {"id": t["id"], "nombre": t["nombre"], "paquete": t["paquete"], "via": "paru"}
    raise ValueError(idioma.t("No encuentro «{paquete}» en tus repositorios ni tienes paru para el AUR.", paquete=t["paquete"]))


def _instalar(v: dict[str, Any]) -> None:
    import subprocess
    orden = f"sudo pacman -S --needed -- '{v['paquete']}'" if v["via"] == "pacman" else f"paru -S --needed -- '{v['paquete']}'"
    titulo = idioma.t("Instalar {nombre}", nombre=v["nombre"])
    m1 = shlex.quote(idioma.t("Aunori: instalar {nombre} (pide tu contraseña).", nombre=v["nombre"]))
    m2 = shlex.quote(idioma.t("Al terminar aparece sola en Juegos."))
    m3 = shlex.quote(idioma.t("Intro para cerrar."))
    subprocess.Popen(["kitty", "--title", titulo, "sh", "-c",
                      f"echo {m1}; {orden}; echo; echo {m2}; read -r -p {m3} _"], start_new_session=True)


# ── Modo juegos ───────────────────────────────────────────────────────────
# Algunos juegos (Fortnite, con Easy Anti-Cheat) solo corren en el núcleo «-eac», que arranca por su
# propia entrada de la placa. Modo juegos = esa entrada arranca primero, y se queda así hasta quitarlo;
# modo trabajo = Limine primero (el núcleo normal, con hibernación y el menú de instantáneas).
# Cambiar de modo es cambiar el orden de arranque (aunori-raiz «arranque») y reiniciar.
# Las apps que lo ofrecen al abrirse: los lanzadores de juegos con Easy Anti-Cheat.
PIDEN_MODO = ("epic-games-launcher", "com.epicgames.eglv2", "com.heroicgameslauncher.hgl", "heroic")


def _efi() -> tuple[list[str], dict[str, str], str]:
    import subprocess
    try:
        out = subprocess.run(["efibootmgr"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return [], {}, ""
    m = re.search(r"^BootOrder:\s*([0-9A-Fa-f,]+)", out, re.M)
    actual = re.search(r"^BootCurrent:\s*([0-9A-Fa-f]{4})", out, re.M)
    nombres = {n: t.strip() for n, t in re.findall(r"^Boot([0-9A-Fa-f]{4})\*?\s+([^\t\n]+)", out, re.M)}
    return (m.group(1).split(",") if m else []), nombres, (actual.group(1) if actual else "")


def modo() -> dict[str, Any]:
    """disponible: hay entrada de EAC; activo: este arranque es el núcleo EAC; fijo: arranca primero."""
    import platform
    orden, nombres, _ = _efi()
    eac = next((n for n, t in nombres.items() if t == "CachyOS EAC"), "")
    return {"disponible": bool(eac), "activo": platform.release().endswith("-eac"),
            "fijo": bool(eac) and bool(orden) and orden[0] == eac}


def l_modo(args: list[str]) -> Resultado:
    m = modo()
    texto = (idioma.t("No hay núcleo de Easy Anti-Cheat (se instala con eac-setup).") if not m["disponible"]
             else idioma.t("Modo juegos: activo.") if m["activo"] else idioma.t("Modo trabajo."))
    return Resultado(True, texto, m)


def _validar_modo(args: list[str]) -> dict[str, Any]:
    if len(args) < 1 or args[0].lower() not in ("sí", "si", "no", "yes", "y", "sim", "sì", "да", "д", "não", "nao", "нет", "н"):
        raise ValueError(idioma.t("Uso: aunori juegos modo <sí|no> [sin-reiniciar]."))
    if not modo()["disponible"]:
        raise ValueError(idioma.t("Este equipo no tiene el núcleo de Easy Anti-Cheat: instálalo con eac-setup."))
    return {"juegos": args[0].lower() in ("sí", "si", "yes", "y", "sim", "sì", "да", "д"), "reiniciar": "sin-reiniciar" not in args[1:]}


def _poner_modo(v: dict[str, Any]) -> None:
    from .base import llamar_raiz
    r = llamar_raiz("arranque", "juegos" if v["juegos"] else "trabajo")
    if not r.ok:
        raise RuntimeError(r.mensaje)
    if v["reiniciar"]:
        from .equipo import SESION, _sesion
        try:   # cierra las apps con cuidado, como el menú de apagado; si una pide guardar, no reinicia
            _sesion("reiniciar", SESION["reiniciar"][0])
        except RuntimeError as e:
            raise RuntimeError(idioma.t("el modo queda listo para el próximo arranque, pero {error}", error=e)) from None


from .acciones import accion  # noqa: E402


# ── Jugar: cada juego en los escritorios de su tienda ──────────────────────────
# El entorno Juegos tiene un elemento por tienda («Epic», «Steam»); el juego se abre en su grupo
# (como cualquier app de un elemento) y, sin ese elemento, donde estés.
def _tienda(origen: str) -> dict[str, Any] | None:
    from .entornos import foto
    f = foto()
    for x in f["elementos"]["elementos"]:
        if origen and origen.lower() in x["nombre"].lower():
            e = next((e for e in f["entornos"]["entornos"] if e["id"] == x["entorno"]), None)
            if e and e.get("estado", "activo") == "activo":
                return {"e": e["numero"], "p": x["posicion"], "sigla": x["sigla"], "nombre": x["nombre"]}
    return None


def _validar_jugar(args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t("Uso: aunori juegos jugar <id>."))
    j = next((j for j in listar() if j["id"] == args[0] or j["nombre"].lower() == " ".join(args).lower()), None)
    if not j:
        raise ValueError(idioma.t("No encuentro el juego «{juego}».", juego=" ".join(args)))
    # Cada juego va al grupo de su propia tienda (Epic -> EPI, Steam -> STM...); si no existe, al de Steam
    tienda = _tienda(j.get("origen", "")) or _tienda("steam")
    return {"id": j["id"], "nombre": j["nombre"], "lanzar": j["lanzar"], "tienda": tienda}


def _jugar(v: dict[str, Any]) -> None:
    from .entornos import _hypr
    orden = json.dumps(v["lanzar"], ensure_ascii=False)
    t = v.get("tienda")
    if not t:
        _hypr(f"AUNORI.atajos.lanzar({orden})")
        return
    # su grupo: si estaba cerrado, el juego es su arranque (abre en el escritorio 1); si no, se lanza
    # fijado al escritorio del grupo para que no se escape aunque cambies a otro entorno mientras carga
    t_nom = json.dumps(t["nombre"].lower(), ensure_ascii=False)
    _hypr(f"local E = AUNORI.escritorios; local a = E.aqui(); local abierto = a and #E.escritorios(a.k, {int(t['e'])}, {int(t['p'])}) > 0; "
          f"E.abrir_grupo({int(t['e'])}, {int(t['p'])}, {json.dumps(t['sigla'], ensure_ascii=False)}, {{{orden}}}); "
          f"if abierto then local d = E.destino_juego(a and a.k, {t_nom}); local ws = d and d.id or (a and E.id(a.k, {int(t['e'])}, {int(t['p'])}, 1)); "
          f"if ws then E.asegurar(ws, a and a.m); hl.exec_cmd({orden}, {{ workspace = tostring(ws) .. ' silent' }}) else hl.exec_cmd({orden}) end end")


accion(id="juegos.jugar", area="juegos", orden="jugar", resumen="Jugar", uso="<id>",
       validar=_validar_jugar, leer=lambda: None, aplicar=_jugar, deshacible=False, inocua=True, verificar=lambda v: True,
       describir=lambda v: v.get("nombre", "") if isinstance(v, dict) else "")

def _desc_modo(v: Any) -> str:
    if isinstance(v, dict):
        if v["juegos"]:
            return idioma.t("modo juegos, reiniciando") if v["reiniciar"] else idioma.t("modo juegos, al próximo arranque")
        return idioma.t("modo trabajo, reiniciando") if v["reiniciar"] else idioma.t("modo trabajo, al próximo arranque")
    return idioma.t("modo juegos") if v else idioma.t("modo trabajo")


accion(id="juegos.modo", area="juegos", orden="modo", resumen="Modo juegos", uso="<sí|no> [sin-reiniciar]",
       validar=_validar_modo, leer=lambda: modo()["fijo"], aplicar=_poner_modo, deshacible=False, inocua=True, pedir=True,
       nota="reinicia la computadora, salvo con sin-reiniciar",
       verificar=lambda v: modo()["fijo"] == v["juegos"], describir=_desc_modo)

accion(id="juegos.instalar", area="juegos", orden="instalar", resumen="Instalar tienda", uso="<steam|epic|heroic|lutris>",
       validar=_validar_instalar, leer=lambda: None, aplicar=_instalar, deshacible=False, inocua=True, verificar=lambda v: True,
       describir=lambda v: idioma.t("{nombre} en una terminal", nombre=v["nombre"]) if isinstance(v, dict) else "")

from .entornos import _cambio  # noqa: E402
_cambio("juegos.sincronizar", "juegos", "sincronizar", "Tiendas de Juegos", "", _sincronizar)

LECTURAS = {"listar": l_listar, "estado": l_modo, "actualizar": l_actualizar}
