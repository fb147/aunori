# SPDX-License-Identifier: GPL-3.0-or-later
"""Guardar y retomar las ventanas abiertas al cerrar sesión, reiniciar o apagar.

Al confirmar salir/reiniciar/apagar con «reabrir» activado, se fotografía qué apps estaban
abiertas y en qué escritorio (k, e, p, n) vivían, antes de pedirles cerrarse. Al volver a
entrar, «¿Qué haremos hoy?» ofrece una tarjeta para retomar esa sesión en los mismos grupos
y escritorios (o se retoma sola si la persona apagó «Elegir entorno al entrar»).
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
from pathlib import Path
from typing import Any

from . import datos, idioma
from .base import Resultado, ahora_iso, ejecutar, escribir_json, runtime_dir, state_dir

ARCHIVO = "sesion-guardada.json"
FRANJA_LIBRE = 199
K_LIBRE = 9

# Clases que nunca se reabren: diálogos, portales, overlays y juegos
_IGNORAR_EXACTO = {
    "org.quickshell", "polkit-gnome-authentication-agent-1",
    "org.kde.polkit-kde-authentication-agent-1", "polkit-kde-authentication-agent-1",
    "zenity", "kdialog", "org.kde.kdialog", "yad", "hyprpicker",
    "rofi", "wofi", "fuzzel", "nm-connection-editor",
    "pavucontrol", "org.pulseaudio.pavucontrol", "blueman-manager",
    "gamescope", "explorer.exe", "wine",
}
_IGNORAR_PREFIJO = (
    "steam_app_", "xdg-desktop-portal", "org.freedesktop.impl.portal",
    "pinentry", "lutris-",
)

# Terminales: se conserva la carpeta real del proceso hijo (fish/bash/opencode/etc.)
_TERMINALES: dict[str, tuple[str, list[str]]] = {
    "kitty": ("kitty", ["--directory"]),
    "alacritty": ("alacritty", ["--working-directory"]),
    "foot": ("foot", ["--working-directory"]),
    "wezterm": ("wezterm", ["start", "--cwd"]),
    "org.wezfurlong.wezterm": ("wezterm", ["start", "--cwd"]),
    "konsole": ("konsole", ["--workdir"]),
    "org.kde.konsole": ("konsole", ["--workdir"]),
    "ghostty": ("ghostty", ["--working-directory="]),
    "com.mitchellh.ghostty": ("ghostty", ["--working-directory="]),
}

# Gestores de archivos: reabren ventana nueva en la carpeta del elemento si la hay
_ARCHIVOS: dict[str, tuple[str, list[str]]] = {
    "org.kde.dolphin": ("dolphin", ["--new-window"]),
    "dolphin": ("dolphin", ["--new-window"]),
    "org.gnome.nautilus": ("nautilus", ["--new-window"]),
    "nautilus": ("nautilus", ["--new-window"]),
    "thunar": ("thunar", []),
    "nemo": ("nemo", []),
    "pcmanfm": ("pcmanfm", []),
    "pcmanfm-qt": ("pcmanfm-qt", []),
}

# Editores con soporte de --new-window y --profile
_EDITORES = {"code", "code-oss", "codium", "cursor"}

# Apps de una sola instancia: solo se lanza una vez aunque hubiera varias ventanas
_INSTANCIA_UNICA = {
    "zen", "zen-browser", "firefox", "librewolf", "chromium", "google-chrome",
    "brave-browser", "vivaldi-stable", "antigravity", "obsidian",
    "discord", "vesktop", "spotify", "slack", "telegram-desktop",
    "org.telegram.desktop", "steam", "heroic", "com.heroicgameslauncher.hgl",
    "com.epicgames.eglv2", "epic-games-launcher", "lutris",
}

_INTERPRETES = {
    "sh", "bash", "fish", "zsh", "dash", "python", "python3",
    "node", "electron", "ruby", "perl", "java", "env",
}

_RE_CAMPO_DESKTOP = re.compile(r"\s+%[fFuUdDnNickvm]")


def ruta() -> Path:
    return state_dir() / ARCHIVO


def preferencia() -> bool:
    """¿Estaba marcada la casilla de reabrir ventanas la última vez? De fábrica: sí."""
    try:
        aj = datos.cargar("ajustes")[0]
        return (aj.get("primer_uso") or {}).get("reabrir", True) is not False
    except Exception:  # noqa: BLE001
        return True


def guardar_preferencia(valor: bool) -> None:
    """Recuerda la elección de la casilla en ajustes.json › primer_uso.reabrir."""
    try:
        aj = datos.cargar("ajustes")[0]
        pu = dict(aj.get("primer_uso") or {})
        if pu.get("reabrir") is bool(valor):
            return
        pu["reabrir"] = bool(valor)
        aj["primer_uso"] = pu
        datos.guardar("ajustes", aj)
    except Exception:  # noqa: BLE001 — nunca impedir apagar si falla guardar una preferencia
        pass


# ── Mapa de escritorios (espejo de hypr/lua/06-escritorios.lua) ─────────────────────────

def decodificar_espacio(ws_id: int) -> dict[str, Any] | None:
    if not isinstance(ws_id, int) or ws_id < 1000:
        return None
    k = ws_id // 200000
    r = ws_id % 200000
    e, x = r // 1000, r % 1000
    if e < 1:
        return None
    if x == 1:
        return {"k": k, "e": e, "tipo": "inicio", "p": None, "n": 0}
    if 991 <= x <= 999:   # solo Libre usa 991–999 (franja K_LIBRE/FRANJA_LIBRE, común a todas las pantallas)
        return {"k": 0, "e": 0, "tipo": "libre", "p": 0, "n": x - 990}
    if 11 <= x <= 989 and x % 10 != 0:
        return {"k": k, "e": e, "tipo": "grupo", "p": x // 10, "n": x % 10}
    return None


def id_espacio(k: int, e: int, p: int | None, n: int, tipo: str) -> int:
    if tipo == "libre" or p == 0:
        return 200000 * K_LIBRE + 1000 * FRANJA_LIBRE + 990 + max(1, min(9, int(n or 1)))
    base = 200000 * max(0, int(k)) + 1000 * max(1, int(e))
    if tipo == "inicio" or p is None:
        return base + 1
    return base + 10 * int(p) + max(1, min(9, int(n or 1)))


# ── Inspección de procesos y entradas .desktop ──────────────────────────────────────────

def _es_ignorable(c: dict[str, Any]) -> bool:
    if not c.get("mapped", True) or c.get("hidden", False):
        return True
    ws = c.get("workspace") or {}
    ws_id = ws.get("id", 0)
    if not isinstance(ws_id, int) or ws_id <= 0:
        return True
    clase = (c.get("class") or c.get("initialClass") or "").strip().lower()
    if not clase:
        return True
    if clase in _IGNORAR_EXACTO or clase.endswith(".exe"):
        return True
    return any(clase.startswith(p) for p in _IGNORAR_PREFIJO)


def _hijos_de(pid: int) -> list[int]:
    hijos: list[int] = []
    tarea_dir = Path(f"/proc/{pid}/task")
    try:
        for t in tarea_dir.iterdir():
            ch = t / "children"
            if ch.exists():
                for tok in ch.read_text(encoding="utf-8", errors="ignore").split():
                    if tok.isdigit():
                        hijos.append(int(tok))
    except OSError:
        pass
    return hijos


def _cwd_proc(pid: int) -> str:
    try:
        p = os.readlink(f"/proc/{pid}/cwd")
        return p if p and Path(p).is_dir() else ""
    except OSError:
        return ""


def _cwd_terminal(pid: int) -> str:
    """Busca la carpeta actual del proceso más profundo dentro de la terminal (shell o herramienta)."""
    if pid <= 0:
        return ""
    actual = pid
    mejor = _cwd_proc(pid)
    for _ in range(4):
        hijos = _hijos_de(actual)
        if not hijos:
            break
        actual = hijos[-1]
        c = _cwd_proc(actual)
        if c:
            mejor = c
    return mejor


def _cmdline_proc(pid: int) -> list[str]:
    if pid <= 0:
        return []
    try:
        raw = Path(f"/proc/{pid}/cmdline").read_bytes()
        return [p.decode("utf-8", errors="ignore") for p in raw.split(b"\x00") if p]
    except OSError:
        return []


def _dirs_desktop() -> list[Path]:
    home = Path.home()
    return [
        home / ".local/share/applications",
        home / ".local/share/flatpak/exports/share/applications",
        Path("/usr/local/share/applications"),
        Path("/usr/share/applications"),
        Path("/var/lib/flatpak/exports/share/applications"),
    ]


def _parsear_desktop(p: Path) -> tuple[str, str, str]:
    """Devuelve (Exec limpio, Name, StartupWMClass) de la sección [Desktop Entry]."""
    en_entry = False
    exe, nombre, wm = "", "", ""
    try:
        for linea in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = linea.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("["):
                if en_entry:
                    break
                en_entry = s == "[Desktop Entry]"
                continue
            if not en_entry or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k, v = k.strip(), v.strip()
            if k == "Exec" and not exe:
                exe = _RE_CAMPO_DESKTOP.sub("", v).strip()
            elif k == "Name" and not nombre:
                nombre = v
            elif k == "StartupWMClass" and not wm:
                wm = v
    except OSError:
        return "", "", ""
    return exe, nombre, wm


def _buscar_desktop(clase: str) -> tuple[str, str]:
    """Busca el Exec y nombre legible para una clase de ventana en las entradas .desktop."""
    q = clase.strip().lower()
    if not q:
        return "", ""
    candidato_debil: tuple[str, str] | None = None
    for d in _dirs_desktop():
        if not d.is_dir():
            continue
        # 1) coincidencia directa por nombre de archivo
        for nombre_f in (f"{clase}.desktop", f"{q}.desktop"):
            f = d / nombre_f
            if f.is_file():
                exe, nom, _ = _parsear_desktop(f)
                if exe:
                    return exe, nom or clase
        # 2) búsqueda por StartupWMClass o basename del Exec
        try:
            for f in d.glob("*.desktop"):
                exe, nom, wm = _parsear_desktop(f)
                if not exe:
                    continue
                if wm and wm.lower() == q:
                    return exe, nom or clase
                stem = f.stem.lower()
                if stem == q or stem.endswith("." + q):
                    candidato_debil = candidato_debil or (exe, nom or clase)
                    continue
                try:
                    primero = Path(shlex.split(exe)[0]).name.lower()
                except (ValueError, IndexError):
                    primero = ""
                if primero == q:
                    candidato_debil = candidato_debil or (exe, nom or clase)
        except OSError:
            continue
    return candidato_debil or ("", "")


def _resolver_comando(c: dict[str, Any], elem: dict[str, Any] | None, ent: dict[str, Any] | None) -> tuple[str, str, str, bool]:
    """Devuelve (cmd, nombre_app, cwd, instancia_unica) para relanzar una ventana."""
    clase = (c.get("class") or c.get("initialClass") or "").strip()
    q = clase.lower()
    pid = int(c.get("pid") or 0)
    carp_elem = str(Path(elem["carpeta"]).expanduser()) if (elem and elem.get("carpeta")) else ""

    # 1) Terminales: conservan el cwd real del proceso activo
    if q in _TERMINALES:
        bin_, flags = _TERMINALES[q]
        cwd = _cwd_terminal(pid) or carp_elem
        if cwd:
            if flags and flags[-1].endswith("="):
                cmd = " ".join([shlex.quote(bin_), *[shlex.quote(f) for f in flags[:-1]], shlex.quote(flags[-1] + cwd)])
            else:
                cmd = " ".join([shlex.quote(bin_), *[shlex.quote(f) for f in flags], shlex.quote(cwd)])
        else:
            cmd = shlex.quote(bin_)
        return cmd, bin_, cwd, False

    # 2) Gestores de archivos
    if q in _ARCHIVOS:
        bin_, flags = _ARCHIVOS[q]
        partes = [bin_, *flags]
        if carp_elem:
            partes.append(carp_elem)
        return " ".join(shlex.quote(p) for p in partes), bin_, carp_elem, False

    # 3) Editores tipo VS Code / Cursor
    if q in _EDITORES:
        partes = [q, "--new-window"]
        from .entornos import perfil_editor
        perfil = perfil_editor(q, (ent or {}).get("nombre", ""))
        if perfil:   # solo si existe: con uno nuevo el editor abriría vacío, sin extensiones ni ajustes
            partes += ["--profile", perfil]
        if carp_elem:
            partes.append(carp_elem)
        return " ".join(shlex.quote(p) for p in partes), q, carp_elem, False

    unica = q in _INSTANCIA_UNICA

    # 4) Entrada .desktop
    exe, nom = _buscar_desktop(clase)
    if exe:
        return exe, nom or clase, carp_elem, unica

    # 5) Binario directo en PATH
    if shutil.which(q):
        return shlex.quote(q), clase, carp_elem, unica

    # 6) Ejecutable en /proc/<pid>/cmdline si no es un intérprete genérico
    argv = _cmdline_proc(pid)
    if argv:
        base = Path(argv[0]).name.lower()
        if base and base not in _INTERPRETES and (shutil.which(argv[0]) or Path(argv[0]).is_file()):
            return shlex.quote(argv[0]), clase, carp_elem, unica

    return "", "", "", unica


# ── Captura, guardado y descarte ────────────────────────────────────────────────────────

def _leer_clientes() -> list[dict[str, Any]]:
    r = ejecutar(["hyprctl", "clients", "-j"], timeout=3)
    try:
        return json.loads(r.stdout or "[]")
    except ValueError:
        return []


def _leer_escritorios() -> dict[str, Any]:
    try:
        return json.loads((runtime_dir() / "escritorios.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _foto_entornos() -> dict[str, Any]:
    try:
        return {"entornos": datos.cargar("entornos")[0], "elementos": datos.cargar("elementos")[0]}
    except Exception:  # noqa: BLE001
        return {"entornos": {"entornos": []}, "elementos": {"elementos": []}}


def preparar(clientes: list[dict[str, Any]] | None = None,
             escritorios: dict[str, Any] | None = None,
             foto: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Construye en memoria la fotografía de la sesión actual (sin tocar disco)."""
    clientes = _leer_clientes() if clientes is None else clientes
    escritorios = _leer_escritorios() if escritorios is None else escritorios
    foto = _foto_entornos() if foto is None else foto

    ents_por_num = {e["numero"]: e for e in foto.get("entornos", {}).get("entornos", []) if "numero" in e}
    elems_por_ep: dict[tuple[int, int], dict[str, Any]] = {}
    for x in foto.get("elementos", {}).get("elementos", []):
        ent_x = next((e for e in ents_por_num.values() if e["id"] == x.get("entorno")), None)
        if ent_x and "posicion" in x:
            elems_por_ep[(ent_x["numero"], x["posicion"])] = x

    ventanas: list[dict[str, Any]] = []
    vistas_unicas: set[str] = set()
    vistas_editor: set[tuple[str, str, int, int, int]] = set()
    grupos_mapa: dict[tuple[int, int, int], str] = {}
    siglas: list[str] = []
    tiene_libre = False

    # Orden estable por escritorio para que el foco y los grupos queden limpios
    ordenados = sorted(clientes, key=lambda c: ((c.get("workspace") or {}).get("id", 0), c.get("address", "")))
    for c in ordenados:
        if _es_ignorable(c):
            continue
        ws_id = (c.get("workspace") or {}).get("id", 0)
        d = decodificar_espacio(ws_id)
        if not d:
            continue
        if d["tipo"] == "inicio":
            # En Inicio no viven ventanas; si hubiera alguna, la tratamos como Libre 1
            d = {"k": 0, "e": 0, "tipo": "libre", "p": 0, "n": 1}

        ent = ents_por_num.get(d["e"]) if d["tipo"] == "grupo" else None
        elem = elems_por_ep.get((d["e"], d["p"])) if d["tipo"] == "grupo" else None

        cmd, app_nom, cwd, unica = _resolver_comando(c, elem, ent)
        if not cmd:
            continue

        clase_low = (c.get("class") or c.get("initialClass") or "").strip().lower()
        if unica:
            clave_u = clase_low or app_nom.lower()
            if clave_u in vistas_unicas:
                continue
            vistas_unicas.add(clave_u)
        elif clase_low in _EDITORES:
            clave_ed = (clase_low, cwd, d["k"], d["e"], d["p"] or 0)
            if clave_ed in vistas_editor:
                continue
            vistas_editor.add(clave_ed)

        sigla = (elem or {}).get("sigla", "")
        if d["tipo"] == "grupo":
            grupos_mapa[(d["k"], d["e"], d["p"])] = sigla
            if sigla and sigla not in siglas:
                siglas.append(sigla)
        elif d["tipo"] == "libre":
            tiene_libre = True

        ventanas.append({
            "app": app_nom,
            "clase": (c.get("class") or c.get("initialClass") or "").strip(),
            "cmd": cmd,
            "cwd": cwd,
            "k": d["k"],
            "e": d["e"],
            "tipo": d["tipo"],
            "p": d["p"],
            "n": d["n"],
            "sigla": sigla,
            "entorno_id": ent["id"] if ent else "",
            "elemento_id": elem["id"] if elem else "",
        })

    if not ventanas:
        return None

    # Pantallas y lugar con foco en el momento de salir
    pantallas: list[dict[str, Any]] = []
    foco: dict[str, Any] | None = None
    for p in escritorios.get("pantallas") or []:
        lug = p.get("lugar") or {}
        item = {
            "k": int(p.get("indice", 0)),
            "salida": str(p.get("nombre") or ""),
            "e": int(p.get("entorno", 1)),
            "tipo": lug.get("tipo", "inicio"),
            "p": lug.get("posicion"),
            "n": int(lug.get("escritorio", 1) or 1),
        }
        pantallas.append(item)
        if p.get("foco"):
            foco = item
    if foco is None:
        v0 = ventanas[0]
        foco = {"k": v0["k"], "e": v0["e"], "tipo": v0["tipo"], "p": v0["p"], "n": v0["n"]}

    grupos = [{"k": k, "e": e, "p": p, "sigla": s} for (k, e, p), s in sorted(grupos_mapa.items())]

    return {
        "version": 1,
        "fecha": ahora_iso(),
        "total": len(ventanas),
        "siglas": siglas,
        "libre": tiene_libre,
        "foco": foco,
        "pantallas": pantallas,
        "grupos": grupos,
        "ventanas": ventanas,
    }


def guardar_foto(snap: dict[str, Any] | None) -> None:
    p = ruta()
    if snap and snap.get("ventanas"):
        escribir_json(p, snap)
    else:
        p.unlink(missing_ok=True)


def descartar() -> Resultado:
    ruta().unlink(missing_ok=True)
    return Resultado(True, idioma.t("Sesión guardada descartada."))


# ── Retomar la sesión guardada ──────────────────────────────────────────────────────────

def _pantallas_ahora() -> tuple[dict[str, int], int]:
    """El número de cada pantalla encendida y el de la principal: los da Hyprland en escritorios.json."""
    try:
        ps = json.loads((runtime_dir() / "escritorios.json").read_text(encoding="utf-8")).get("pantallas") or []
    except (OSError, ValueError, AttributeError):
        ps = []
    numeros = {str(p.get("nombre") or ""): int(p.get("indice", 0)) for p in ps}
    return numeros or {"": 0}, next((int(p.get("indice", 0)) for p in ps if p.get("principal")), min(numeros.values(), default=0))


def _cmd_con_entorno(v: dict[str, Any], ent: dict[str, Any] | None, elem: dict[str, Any] | None) -> str:
    """Envuelve el comando con QT_QPA_PLATFORMTHEME=kde y variables AUNORI_* del contexto."""
    vars_env: list[str] = ["QT_QPA_PLATFORMTHEME=kde"]
    if v.get("tipo") == "libre" or not ent:
        vars_env.append("AUNORI_LIBRE=1")
    else:
        vars_env.append(f"AUNORI_ENTORNO={ent['nombre']}")
        vars_env.append(f"AUNORI_ENTORNO_ID={ent['id']}")
        if elem:
            vars_env.append(f"AUNORI_ELEMENTO={elem['nombre']}")
            vars_env.append(f"AUNORI_ELEMENTO_ID={elem['id']}")
        carp = v.get("cwd") or (str(Path(elem["carpeta"]).expanduser()) if elem and elem.get("carpeta") else "")
        if carp:
            vars_env.append(f"AUNORI_CARPETA={carp}")
    prefijo = "env " + " ".join(shlex.quote(x) for x in vars_env)
    return f"{prefijo} {v['cmd']}"


def construir_lua_retomar(snap: dict[str, Any], pantallas: tuple[dict[str, int], int], foto: dict[str, Any] | None = None) -> tuple[str, int]:
    """Construye el bloque Lua que prepara escritorios y relanza cada app en su lugar exacto.
    «pantallas»: el número de cada una y el de la principal, como los da _pantallas_ahora."""
    ahora, principal = pantallas
    salidas = {int(p.get("k", 0)): p.get("salida") for p in snap.get("pantallas") or []}

    def aqui(k: int) -> int:
        """El número que hoy tiene esa pantalla; si no está, el de la principal (en una sesión guardada sin nombres, vale el número)."""
        salida = salidas.get(k)
        return ahora.get(salida, principal) if salida else k if k in ahora.values() else principal

    foto = _foto_entornos() if foto is None else foto
    ents_por_num = {e["numero"]: e for e in foto.get("entornos", {}).get("entornos", []) if e.get("estado", "activo") == "activo"}
    elems_por_ep: dict[tuple[int, int], dict[str, Any]] = {}
    for x in foto.get("elementos", {}).get("elementos", []):
        ent_x = next((e for e in ents_por_num.values() if e["id"] == x.get("entorno")), None)
        if ent_x and "posicion" in x:
            elems_por_ep[(ent_x["numero"], x["posicion"])] = x

    lineas: list[str] = ["local E = AUNORI.escritorios"]

    # 1) Entorno de cada pantalla que hoy está
    for p in snap.get("pantallas") or []:
        k = int(p.get("k", 0))
        e = int(p.get("e", 1))
        esta = salidas[k] in ahora if salidas.get(k) else k in ahora.values()
        k = aqui(k)
        if esta and e in ents_por_num:
            lineas.append(f"do local m = AUNORI.pantallas.por_indice({k}); if m then E.entorno[m.name] = {e} end end")

    # 2) Grupos abiertos (los de una pantalla que falta, en la principal)
    asegurados: set[int] = set()
    for g in snap.get("grupos") or []:
        e, pos = int(g.get("e", 0)), int(g.get("p", 0))
        if (e, pos) not in elems_por_ep:
            continue
        k = aqui(int(g.get("k", 0)))
        sig = g.get("sigla") or elems_por_ep[(e, pos)].get("sigla", "")
        if sig:
            lineas.append(f"E.siglas[{e}] = E.siglas[{e}] or {{}}; E.siglas[{e}][{pos}] = {json.dumps(sig, ensure_ascii=False)}")
        lineas.append(f'E.abiertos["{k}:{e}:{pos}"] = true')
        ws1 = id_espacio(k, e, pos, 1, "grupo")
        if ws1 not in asegurados:
            asegurados.add(ws1)
            lineas.append(f"E.asegurar({ws1})")

    # 3) Plan de lanzamiento por ventana
    lanzamientos: list[tuple[int, str]] = []
    for v in snap.get("ventanas") or []:
        cmd = (v.get("cmd") or "").strip()
        if not cmd:
            continue
        tipo = v.get("tipo", "libre")
        k = aqui(int(v.get("k", 0)))
        e = int(v.get("e", 0))
        pos = v.get("p")
        n = int(v.get("n", 1) or 1)
        ent = ents_por_num.get(e) if tipo == "grupo" else None
        elem = elems_por_ep.get((e, pos)) if (tipo == "grupo" and isinstance(pos, int)) else None
        if tipo == "grupo" and not elem:
            # Si el elemento ya no existe, cae limpio en Libre 1
            tipo, k, e, pos, n = "libre", 0, 0, 0, 1
        ws_id = id_espacio(k, e, pos, n, tipo)
        if ws_id not in asegurados:
            asegurados.add(ws_id)
            lineas.append(f"E.asegurar({ws_id})")
        if tipo == "grupo":
            lineas.append(f'E.abiertos["{k}:{e}:{pos}"] = true')
        lanzamientos.append((ws_id, _cmd_con_entorno(v, ent, elem)))

    # 4) Llevar la vista al lugar con foco guardado
    foco = snap.get("foco") or {}
    fk = aqui(int(foco.get("k", 0)))
    ftipo = foco.get("tipo", "inicio")
    fe = int(foco.get("e", 0))
    fp = foco.get("p")
    fn = int(foco.get("n", 1) or 1)
    if ftipo == "grupo" and (fe, fp) not in elems_por_ep:
        ftipo = "libre" if lanzamientos else "inicio"
    if ftipo == "libre":
        ws_foco = id_espacio(0, 0, 0, fn, "libre")
        lineas.append(f"E.ir({ws_foco})")
    elif ftipo == "grupo" and fe in ents_por_num:
        ws_foco = id_espacio(fk, fe, fp, fn, "grupo")
        lineas.append(f"do local mf = AUNORI.pantallas.por_indice({fk}); if mf then E.entorno[mf.name] = {fe} end; E.ir({ws_foco}, mf) end")
    elif fe in ents_por_num:
        ws_foco = id_espacio(fk, fe, None, 0, "inicio")
        lineas.append(f"do local mf = AUNORI.pantallas.por_indice({fk}); if mf then E.entorno[mf.name] = {fe} end; E.ir({ws_foco}, mf) end")
    elif lanzamientos:
        lineas.append(f"E.ir({lanzamientos[0][0]})")

    lineas.append("E.recordar(); E.exportar()")

    # 5) Lanzar cada app escalonada (120 ms) con regla de escritorio silenciosa
    for i, (ws_id, cmd_env) in enumerate(lanzamientos):
        cmd_lua = json.dumps(cmd_env, ensure_ascii=False)
        regla = f'{{ workspace = "{ws_id} silent" }}'
        if i == 0:
            lineas.append(f"pcall(hl.exec_cmd, {cmd_lua}, {regla})")
        else:
            lineas.append(f"hl.timer(function() pcall(hl.exec_cmd, {cmd_lua}, {regla}) end, {{ timeout = {i * 120}, type = \"oneshot\" }})")

    return "; ".join(lineas), len(lanzamientos)


def retomar() -> Resultado:
    """Consume sesion-guardada.json y reabre las apps en sus grupos y escritorios."""
    p = ruta()
    if not p.exists():
        return Resultado(True, idioma.t("No había sesión guardada."))
    try:
        snap = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        p.unlink(missing_ok=True)
        return Resultado(False, idioma.t("La sesión guardada estaba dañada; se descartó."))

    # Consumir una sola vez para no entrar en bucle si algo falla
    p.unlink(missing_ok=True)

    ventanas = snap.get("ventanas") or []
    if not ventanas:
        return Resultado(True, idioma.t("No había ventanas guardadas para retomar."))

    codigo, total = construir_lua_retomar(snap, _pantallas_ahora())
    if total == 0:
        return Resultado(True, idioma.t("No había ventanas guardadas para retomar."))

    r = ejecutar(["hyprctl", "eval", codigo], timeout=5)
    if r.returncode != 0:
        return Resultado(False, idioma.t("No pude retomar la sesión: {error}", error=(r.stderr or r.stdout).strip()[:160]))
    return Resultado(True, idioma.n(total, "Retomando 1 ventana.", "Retomando {n} ventanas."), {"total": total})
