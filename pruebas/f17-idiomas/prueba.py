#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F17: sistema de idiomas y traducciones (en, pt, it, ru).

Comprueba:
1. Cada clave de cada JSON existe en el código o plantillas.
2. Cada t("…") y n(…, "…", "…") del código tiene traducción al inglés (pt, it y ru están en pausa).
3. Las variables con nombre {x} coinciden entre el español y cada traducción.
4. El número de formas plurales es correcto (2 en en/pt/it, 3 en ru) y las reglas de plural funcionan.
5. No hay textos visibles sin Idioma.t() en el QML, salvo la lista explícita de excepciones.
6. La acción «aunori ajustes idioma», su Deshacer, LANG/LANGUAGE en datos.lua, detección desde LANG,
   creación de entornos en el idioma elegido (incluyendo ruso) y que cambiar de idioma nunca renombra
   lo que la persona ya creó.
"""

from __future__ import annotations

import ast
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "motor"))

RE_VAR = re.compile(r"\{([A-Za-z0-9_]+)\}")
OTROS = ("en", "pt", "it", "ru")
AL_DIA = ("en",)      # los demás están en pausa: lo que tengan ha de estar bien escrito, y lo que les falte sale en inglés

# Excepciones explícitas de literales QML que no se traducen (marcas, símbolos, unidades, nombres propios)
EXCEPCIONES_QML = {
    "", " ", "·", "—", "–", "•", "×", "+", "-", "−", "✓", "✗", "▾", "▴", "‹", "›", "…",
    "→", "←", "↑", "↓", "?", "!", "/", ":", "%", "°", "°C", "Hz", "px", "MB", "GB", "KB",
    "W", "MHz", "GHz", "s", "ms", "min", "h",
    "Aunori", "Hyprland", "Quickshell", "CachyOS", "Arch Linux", "Plasma", "KDE", "GTK", "Qt",
    "Wayland", "X11", "Linux",
    "Wi-Fi", "Bluetooth", "VPN", "DNS", "IP", "MAC", "CPU", "GPU", "RAM", "SSD", "USB", "HDMI",
    "CUPS", "UFW", "LUKS", "NTP", "QR", "OCR", "HDR", "VRR", "DPI", "FPS", "EAC", "802.1X",
    "Google", "Calendar", "Tasks", "Drive", "Gmail", "Google Calendar", "Google Tasks",
    "Google Drive", "iCal",
    "Steam", "Epic", "Epic Games", "Heroic", "Lutris", "Bottles", "Proton", "Wine", "Easy Anti-Cheat",
    "Zen", "Dolphin", "Kate", "Okular", "Gwenview", "Ark", "Konsole", "Obsidian", "VS Code",
    "Spotify", "VLC", "Telegram", "Discord", "Firefox", "Kitty", "Satty", "Restic", "Rclone",
    "PipeWire", "Tesseract", "Solaar", "Btop",
    "Ko-fi", "YouTube", "GitHub", "GPL-3.0-or-later",
    "Libre", "Personal", "Super", "Alt", "Ctrl", "Shift", "Tab", "Esc", "Intro", "Enter",
    "English", "Español", "Português", "Italiano", "Русский",
    "Hello · Hola · Olá · Ciao · Привет",
    "Choose your language", "Selecciona tu idioma", "Escolha seu idioma", "Scegli la lingua", "Выберите язык",
    "HH:MM", "AAAA-MM-DD", "YYYY-MM-DD", "24h", "12h", "am/pm", "AM/PM",
    "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10", "F11", "F12",
    "LATAM", "US", "ES", "BR", "IT", "RU", "GB", "FR", "DE",
    "CONTEXTO.md", "ajustes.json", "/etc/locale.conf",
    "github.com/fb147/aunori", "ALG  1  2", "Li  1", "RAM 41%", "Ag",
    "okular, obsidian", "dolphin {carpeta}; obsidian",
    "A", "B", "C", "D", "E", "F", "L", "M", "X", "J", "V", "S",
    "90 %", "100 %", "115 %", "130 %", "24 px", "32 px", "48 px",
}

bien = total = 0


def es(nombre: str, cond: bool, detalle: str = "") -> None:
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print(f"  falla: {nombre}" + (f" ({detalle})" if detalle else ""))


def _unescape_js(s: str) -> str:
    return bytes(s, "utf-8").decode("unicode_escape") if "\\" in s else s


def _vars(s: str) -> set[str]:
    return set(RE_VAR.findall(s))


def _es_literal_traducible(val: str) -> bool:
    v = val.strip()
    if not v or v in EXCEPCIONES_QML:
        return False
    if not any(ch.isalpha() for ch in v):
        return False
    if v.startswith(("http://", "https://", "/", "~/", "$", "Super +", "Alt +", "Ctrl +", "Shift +")):
        return False
    if re.fullmatch(r"[0-9.,+\-–—×x°%\s]+(?:px|Hz|ms|s|min|MB|GB|KB|W|MHz|GHz|%|°C|°)?", v):
        return False
    return True


def _es_t(n: ast.AST) -> bool:
    return isinstance(n, ast.Call) and bool(n.args) and (
        n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id if isinstance(n.func, ast.Name) else "") in ("t", "_t")


def textos_indirectos(arbol: ast.Module) -> set[str]:
    """Los textos que llegan a t(…) sin estar escritos ahí: por un parámetro («_ok(r, "el brillo")», cuando la función
    traduce ese parámetro), por un diccionario del módulo («t(NOMBRES[x])») o por uno escrito en la propia llamada."""
    del_modulo = {n.targets[0].id: n.value for n in arbol.body
                  if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}

    def valores(n: ast.AST) -> list[str]:
        if isinstance(n, ast.Name) and n.id in del_modulo:
            return valores(del_modulo[n.id])
        partes = n.values if isinstance(n, ast.Dict) else n.elts if isinstance(n, (ast.Tuple, ast.List)) else []
        return [t for v in partes for t in textos(v)]

    def textos(n: ast.AST) -> list[str]:
        if isinstance(n, ast.Constant):
            return [n.value] if isinstance(n.value, str) else []
        if isinstance(n, ast.IfExp):
            return textos(n.body) + textos(n.orelse)
        if isinstance(n, ast.BoolOp):
            return [t for v in n.values for t in textos(v)]
        if isinstance(n, ast.Subscript):
            return valores(n.value)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get":
            return valores(n.func.value) + (textos(n.args[1]) if len(n.args) > 1 else [])
        return []

    claves: set[str] = set()
    recibe: dict[str, dict[str, int]] = {}      # función → { parámetro que traduce: su lugar }
    for f in ast.walk(arbol):
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            params = [a.arg for a in f.args.posonlyargs + f.args.args]
            for c in ast.walk(f):
                if _es_t(c) and isinstance(c.args[0], ast.Name) and c.args[0].id in params:
                    recibe.setdefault(f.name, {})[c.args[0].id] = params.index(c.args[0].id)
    for c in ast.walk(arbol):
        if _es_t(c):
            claves.update(textos(c.args[0]))
        if isinstance(c, ast.Call):
            fn = c.func.attr if isinstance(c.func, ast.Attribute) else c.func.id if isinstance(c.func, ast.Name) else ""
            for param, i in recibe.get(fn, {}).items():
                claves.update(textos(c.args[i]) if len(c.args) > i else [])
                claves.update(t for k in c.keywords if k.arg == param for t in textos(k.value))
    return claves - {""}


def extraer_claves(raiz: Path) -> tuple[set[str], set[str], list[str]]:
    sing: set[str] = set()
    plur: set[str] = set()
    sin_t: list[str] = []

    # 1. QML y JS del shell
    re_t = re.compile(r'\bIdioma\.t\(\s*(?:"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\')')
    re_n = re.compile(
        r'\bIdioma\.n\(\s*(?:[^,()]|\((?:[^()]|\([^()]*\))*\))+,\s*(?:"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\')\s*,\s*(?:"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\')'
    )
    re_prop = re.compile(
        r'\b(text|texto|titulo|detalle|pista|mensaje|etiqueta|explica|motivo|subtitulo|accion|ayuda)\s*:\s*"((?:[^"\\]|\\.)*)"'
    )
    for f in sorted((raiz / "shell").rglob("*")):
        if f.suffix not in (".qml", ".js") or f.name.startswith("zz-"):
            continue
        if f.name == "Idioma.qml" or f.name.startswith("galeria") or "galeria" in f.parts:
            continue
        txt = f.read_text(encoding="utf-8")
        for m in re_t.finditer(txt):
            sing.add(_unescape_js(m.group(1) if m.group(1) is not None else m.group(2)))
        for m in re_n.finditer(txt):
            plur.add(_unescape_js(m.group(3) if m.group(3) is not None else m.group(4)))
        if f.suffix == ".qml":
            rel = str(f.relative_to(raiz))
            for ln, line in enumerate(txt.splitlines(), 1):
                if line.strip().startswith("//"):
                    continue
                for m in re_prop.finditer(line):
                    val = _unescape_js(m.group(2))
                    if _es_literal_traducible(val):
                        sin_t.append(f"{rel}:{ln} {m.group(1)}={val!r}")

    idx_txt = (raiz / "shell/superficies/ajustes/indice.js").read_text(encoding="utf-8")
    for m in re.finditer(r'titulo:\s*"([^"]+)"', idx_txt):
        sing.add(m.group(1))
    for m in re.finditer(r'\["[a-z]+",\s*"([^"]+)",\s*"([^"]+)"\]', idx_txt):
        sing.add(m.group(1))
        sing.add(m.group(2))

    # 2. Motor Python y los generadores del tema
    archivos_py = list((raiz / "motor/aunori").glob("*.py")) + list((raiz / "tema").glob("generar_*.py"))
    for f in sorted(archivos_py):
        if f.name == "idioma.py":
            continue
        txt = f.read_text(encoding="utf-8")
        tree = ast.parse(txt, filename=str(f))
        sing |= textos_indirectos(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = node.func
                name = fn.attr if isinstance(fn, ast.Attribute) else (fn.id if isinstance(fn, ast.Name) else "")
                if name in ("t", "_t") and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    sing.add(node.args[0].value)
                elif name == "n" and len(node.args) >= 3 and isinstance(node.args[2], ast.Constant) and isinstance(node.args[2].value, str):
                    plur.add(node.args[2].value)
                elif name in ("accion", "lectura", "_cambio", "_cambio_seccion", "_ajuste", "_opcion"):
                    for kw in node.keywords:
                        if kw.arg in ("resumen", "mientras") and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                            sing.add(kw.value.value)
                    if name in ("_cambio", "_cambio_seccion") and len(node.args) >= 4 and isinstance(node.args[3], ast.Constant) and isinstance(node.args[3].value, str):
                        sing.add(node.args[3].value)
                    # _ajuste("equipo", …, "El asistente conoce…", …) y _opcion({…}, "Di «sí» o «no».")
                    donde = {"_ajuste": 2, "_opcion": 1}.get(name)
                    if donde and len(node.args) > donde and isinstance(node.args[donde], ast.Constant) and isinstance(node.args[donde].value, str):
                        sing.add(node.args[donde].value)
        if f.name == "preferencias.py":
            sing.update((
                "Español (México)", "Español (España)", "Español (Argentina)", "Español (Colombia)", "Español (Chile)",
                "Inglés (EE. UU.)", "Inglés (Reino Unido)", "Portugués (Brasil)", "Portugués",
                "Francés", "Alemán", "Italiano", "Ruso",
                "Sonido: salida", "Sonido: entrada", "miniaturas", "papelera",
            ))
            for m in re.finditer(r'_(?:correr|numero)\([^)]*,\s*"([^"]+)"', txt):
                sing.add(m.group(1))
        elif f.name == "equipo.py":
            for m in re.finditer(r'resumen\s*=\s*"([^"]+)"', txt):
                sing.add(m.group(1))
            for m in re.finditer(r'_interruptor\([^,]+,\s*[^,]+,\s*[^,]+,\s*"([^"]+)",\s*"([^"]+)",\s*"([^"]+)"', txt):
                sing.update(m.groups())
            for m in re.finditer(r'_(?:correr|ok)\([^,]+,\s*"([^"]+)"', txt):
                sing.add(m.group(1))
            for m in re.finditer(r'SESION\s*=\s*\{(.+?)\n\}', txt, re.S):
                sing.update(re.findall(r',\s*"([^"]+)"\)', m.group(1)))
            for m in re.finditer(r'MODOS\s*=\s*\{([^}]+)\}', txt):
                sing.update(re.findall(r':\s*"([^"]+)"', m.group(1)))
            sing.update(("izquierda", "derecha", "arriba", "abajo", "ahorro", "equilibrado", "rendimiento", "juego", "automático"))
        elif f.name == "apariencia.py":
            sing.update((
                "Ámbar", "Flor", "Bosque", "Mar", "Cielo", "fuerte", "equilibrado", "suave", "ninguno",
                "Clásico", "Espacial", "Mínimo", "paisaje", "variante", "efectos", "sigue la hora",
                "movimiento reducido", "sonidos", "profundidad", "transparencia", "bloqueo", "diario",
            ))
        elif f.name == "arbitro.py":
            sing.update(("Ahorro de batería", "Normal", "Máximo rendimiento", "Juego"))
        elif f.name == "clima.py":
            sing.update(("Despejado", "Nublado", "Lluvia", "Tormenta", "ninguno"))
        elif f.name == "entornos.py":
            sing.update((
                "nombre", "icono", "color", "epoca", "muelle", "inicio", "no molestar", "perfil", "descartar",
                "sigla", "carpeta", "apps", "en pausa", "activo otra vez", "archivado", "pausado", "activo",
                "agregado", "quitado", "con otro tamaño", "movido",
            ))
        elif f.name == "juegos.py":
            sing.update(re.findall(r'"texto"\s*:\s*"([^"]+)"', txt))
        elif f.name == "respaldo.py":
            sing.update(("diario", "semanal", "manual"))
        elif f.name == "orden.py":
            doc = ast.get_docstring(tree)
            if doc:
                sing.add(doc.strip())

    # y el nombre de cada acción, del catálogo ya armado: las que se declaran en un bucle no se ven leyendo el código
    import importlib
    import pkgutil
    import aunori
    for m in pkgutil.iter_modules(aunori.__path__):
        importlib.import_module(f"aunori.{m.name}")
    from aunori.acciones import CATALOGO
    sing.update(a.resumen for a in CATALOGO.values() if a.resumen)

    # 3. Instalador, actualizar, desinstalar y módulos bash
    archivos_sh = [raiz / "instalar", raiz / "actualizar", raiz / "desinstalar", raiz / "modulos/comun.sh"]
    for d in sorted((raiz / "modulos").iterdir()):
        if d.is_dir():
            for n_ in ("instalar", "quitar", "probar"):
                if (d / n_).exists():
                    archivos_sh.append(d / n_)
    re_sh_t = re.compile(r'(?<![A-Za-z0-9_-])t\s+"((?:[^"\\]|\\.)*)"')
    re_sh_ts = re.compile(r"(?<![A-Za-z0-9_-])t\s+'([^']*)'")
    re_sh_tn = re.compile(r'(?<![A-Za-z0-9_-])tn\s+\S+\s+"((?:[^"\\]|\\.)*)"\s+"((?:[^"\\]|\\.)*)"')
    for f in archivos_sh:
        txt = f.read_text(encoding="utf-8")
        for m in re_sh_t.finditer(txt):
            s = m.group(1).replace('\\"', '"').replace('\\\\', '\\').replace('\\$', '$')
            if not s.startswith("$"):   # «t "$texto"» traduce una variable, no es una clave
                sing.add(s)
        for m in re_sh_ts.finditer(txt):
            sing.add(m.group(1))
        for m in re_sh_tn.finditer(txt):
            plur.add(m.group(2).replace('\\"', '"').replace('\\\\', '\\'))
    for f in sorted((raiz / "modulos").glob("*/archivos")):      # «ruta # explicación»
        sing.update(l.split(" # ", 1)[1].strip() for l in f.read_text(encoding="utf-8").splitlines() if " # " in l)
    for f in sorted((raiz / "paquetes/programas").glob("*.txt")):
        for line in f.read_text(encoding="utf-8").splitlines():
            for que in ("# pregunta: ", "# corto: "):
                if line.startswith(que):
                    sing.add(line[len(que):].strip())
    for f in sorted((raiz / "paquetes/usos").glob("*.txt")):         # «¿Para qué la vas a usar?» (10 §7)
        sing.update(m.group(1).strip() for m in re.finditer(r"^# (?:nombre|trae): (.+)$", f.read_text(encoding="utf-8"), re.M))

    # 4. Datos de fábrica (plantillas, tema, 07-atajos.lua)
    mod = json.loads((raiz / "plantillas/modelos.json").read_text(encoding="utf-8"))
    sing.update(mod.get("colores", []))
    for p in (mod.get("plantillas") or {}).values():
        for k in ("nombre", "elemento", "elementos", "agregar", "tarea"):
            if p.get(k):
                sing.add(p[k])
        sing.update(p.get("carpetas", []))
        sing.update(x["nombre"] for x in p.get("iniciales", []) if x.get("nombre"))
        sing.update(p.get("propuestas", []))
    sug = json.loads((raiz / "plantillas/sugerencias.json").read_text(encoding="utf-8"))
    for lst in sug.values():
        if isinstance(lst, list):
            for it in lst:
                if it.get("texto"):
                    sing.add(it["texto"])
                if it.get("boton"):
                    sing.add(it["boton"])
    prog = json.loads((raiz / "plantillas/programas.json").read_text(encoding="utf-8"))
    sing.update(a["nota"] for a in prog["programas"] if a.get("nota"))
    sing.update(x["que"] for x in json.loads((raiz / "plantillas/tipos.json").read_text(encoding="utf-8"))["tipos"])
    for f in sorted((raiz / "plantillas/guias").glob("*.json")):      # las guías paso a paso (13 §5.12)
        g = json.loads(f.read_text(encoding="utf-8"))
        sing.update(x for x in (g["nombre"], g.get("pregunta"), (g.get("ya") or {}).get("texto")) if x)
        for c in g["caminos"]:
            sing.update(x for x in (c["nombre"], c.get("fin")) if x)
            for p in c["pasos"]:
                sing.update(p[k] for k in ("texto", "di", "falta") if p.get(k))
                sing.update(k["texto"] for k in p.get("enlaces") or [])
    ent = json.loads((raiz / "plantillas/entornos.json").read_text(encoding="utf-8"))
    sing.update(e["nombre"] for e in ent.get("entornos", []) if e.get("nombre"))
    fnt = json.loads((raiz / "tema/paletas/fuente.json").read_text(encoding="utf-8"))
    for p in (fnt.get("paisajes") or {}).values():
        for k in ("nombre", "lema", "detalle", "caracter", "descripcion"):
            if p.get(k):
                sing.add(p[k])
        for v in p.get("variantes") or []:
            if isinstance(v, dict) and v.get("nombre"):
                sing.add(v["nombre"])
    lua_txt = (raiz / "hypr/lua/07-atajos.lua").read_text(encoding="utf-8")
    sing.update((
        "Shell", "Capturas", "Ventanas", "Escritorios", "Elemento activo", "Sistema", "Propuestos", "Propios",
        "(sin app instalada)", "Recientes", "Todas", "Internet", "Multimedia", "Oficina", "Juegos", "Desarrollo", "Otras",
    ))
    tabla = lambda n: (re.search(r'local ' + n + r' = \{(.+?)\n\}', lua_txt, re.S) or [0, ""])[1]    # noqa: E731 — cada tabla por su nombre
    for m in re.finditer(r'\{\s*"[^"]+"\s*,\s*"([^"]+)"\s*,\s*(?:\{[^}]+\}|[^,]+)\s*,\s*(?:nil|"([^"]+)")\s*,\s*"([^"]+)"',
                         tabla("SISTEMA") + tabla("ASISTENTE") + tabla("RANGOS") + (re.search(r'local RANGO_APPS = .+', lua_txt) or [""])[0]):
        sing.add(m.group(1))
        if m.group(2) and any(w in m.group(2) for w in ("toque", "Impr", "clic", "rueda", "flechas", "Espacio")):
            sing.add(m.group(2))
        sing.add(m.group(3))
        corto = re.split(r"[;(]", m.group(3))[0].strip()
        if corto:
            sing.add(corto)
    sing.update(("Espacio", "Impr Pant"))       # NOMBRES: las teclas con nombre propio en cada idioma
    for m in re.finditer(r'primera and "([^"]+)" or nil', lua_txt):
        sing.add(m.group(1))
    fila = r'(?m)^\s*\{\s*"[^"]+"\s*,\s*"([^"]+)"'       # solo el nombre de cada fila: sus programas no se traducen
    for r in re.findall(fila, tabla("ROLES")):
        sing.update((r, "Rol " + r))
    sing.update(re.findall(fila, tabla("PROPUESTOS")))
    # Píldoras de Hyprland (B.pildora / B.pildora_n en hypr/lua): la frase en español es la clave
    for f in sorted((raiz / "hypr/lua").glob("*.lua")):
        txt = f.read_text(encoding="utf-8")
        sing.update(re.findall(r'\bB\.pildora\(\s*"((?:[^"\\]|\\.)*)"', txt))
        plur.update(m.group(1) for m in re.finditer(r'\bB\.pildora_n\(\s*[^,]+,\s*"(?:[^"\\]|\\.)*"\s*,\s*"((?:[^"\\]|\\.)*)"', txt))

    return sing - {""}, plur - {""}, sin_t


def main() -> int:
    sing, plur, sin_t = extraer_claves(REPO)
    esperadas = sing | plur
    es("0 textos visibles sin Idioma.t() en QML", not sin_t, "; ".join(sin_t[:5]))
    es("0 colisiones entre claves singulares y plurales", not (sing & plur), str(sorted(sing & plur)[:5]))

    # 1–4. Validar cada JSON de idioma
    for cod in OTROS:
        ruta = REPO / "idiomas" / f"{cod}.json"
        es(f"idiomas/{cod}.json existe", ruta.exists())
        if not ruta.exists():
            continue
        d = json.loads(ruta.read_text(encoding="utf-8"))
        es(f"{cod}: tiene _meta completo", isinstance(d.get("_meta"), dict) and len(d["_meta"].get("dias", [])) == 7 and len(d["_meta"].get("meses", [])) == 12)
        claves_json = set(d.keys()) - {"_meta"}
        faltan = sorted(esperadas - claves_json)
        sobran = sorted(claves_json - esperadas)
        if cod in AL_DIA:
            es(f"{cod}: 0 claves faltantes", not faltan, f"{len(faltan)}: {faltan[:5]}")
            es(f"{cod}: 0 claves sobrantes", not sobran, f"{len(sobran)}: {sobran[:5]}")
        mal_vars, mal_plur = [], []
        formas = 3 if cod == "ru" else 2
        for k in sing & claves_json:
            v = d[k]
            if not isinstance(v, str) or not v.strip():
                mal_vars.append(f"vacía:{k}")
            elif _vars(k) != _vars(v):
                mal_vars.append(f"{k} ({_vars(k)}!={_vars(v)})")
        for k in plur & claves_json:
            v = d[k]
            if not isinstance(v, list) or len(v) != formas or not all(isinstance(x, str) and x.strip() for x in v):
                mal_plur.append(f"formas:{k}")
                continue
            vk = _vars(k)
            for i, x in enumerate(v):
                vx = _vars(x)
                req = vk if (cod == "ru" or i > 0) else (vk - {"n"})
                if not req <= vx or not vx <= (vk | {"n"}):
                    mal_plur.append(f"vars[{i}]:{k}")
        es(f"{cod}: variables {{x}} coinciden", not mal_vars, "; ".join(mal_vars[:5]))
        es(f"{cod}: plurales válidos ({formas} formas)", not mal_plur, "; ".join(mal_plur[:5]))

    # 5. Reglas de idioma y plurales en Python
    from aunori import idioma  # noqa: E402
    es("detectar LANG", (
        idioma.detectar("es_MX.UTF-8") == "es"
        and idioma.detectar("en_GB.UTF-8") == "en"
        and idioma.detectar("pt_BR.UTF-8") == "pt"
        and idioma.detectar("it_IT.UTF-8") == "it"
        and idioma.detectar("ru_RU.UTF-8") == "ru"
        and idioma.detectar("fr_FR.UTF-8") == "en"
        and idioma.detectar("") == "en"
    ))
    es("plural ruso one/few/many", (
        [idioma.indice_plural(k, "ru") for k in (0, 1, 2, 3, 4, 5, 11, 12, 14, 21, 22, 25, 101, 111)]
        == [2, 0, 1, 1, 1, 2, 2, 2, 2, 0, 1, 2, 0, 2]
    ))

    # 5b. Lo que le falta a un idioma sale en inglés, con el plural inglés
    antes_ = (idioma.activo, idioma.catalogo)
    idioma.activo = lambda: "ru"
    idioma.catalogo = lambda cod=None: {"ru": {"Uno": "Один"}, "en": {"Uno": "One", "Dos": "Two", "{n} cosas": ["1 thing", "{n} things"]}}.get(cod or "ru", {})
    es("lo que falta en un idioma sale en inglés", (idioma.t("Uno"), idioma.t("Dos"), idioma.t("Tres")) == ("Один", "Two", "Tres")
       and [idioma.n(k, "1 cosa", "{n} cosas") for k in (1, 2, 5, 21)] == ["1 thing", "2 things", "5 things", "21 things"])
    idioma.activo, idioma.catalogo = antes_

    # 6. Motor en XDG temporales: acción ajustes idioma, Deshacer, datos.lua, entornos y bloqueo
    T = Path(tempfile.mkdtemp(prefix="aunori-f17-"))
    try:
        for k in ("config", "state", "cache", "run", "data", "home"):
            (T / k).mkdir()
        env = {
            **os.environ,
            "HOME": str(T / "home"),
            "XDG_CONFIG_HOME": str(T / "config"),
            "XDG_STATE_HOME": str(T / "state"),
            "XDG_CACHE_HOME": str(T / "cache"),
            "XDG_DATA_HOME": str(T / "data"),
            "XDG_RUNTIME_DIR": str(T / "run"),
            "AUNORI_SIN_SISTEMA": "1",
            "LANG": "es_MX.UTF-8",
        }
        env.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
        env.pop("AUNORI_IDIOMA", None)

        def aunori(*a: str) -> dict:
            r = subprocess.run([str(REPO / "motor/bin/aunori"), *a, "--json"], env=env, capture_output=True, text=True, timeout=30)
            try:
                return json.loads(r.stdout)
            except ValueError:
                return {"ok": False, "mensaje": (r.stdout + r.stderr).strip()}

        # El idioma del sistema es el de /etc/locale.conf: si coincide con el elegido, la sesión
        # conserva ese LANG (con su región) y LANGUAGE va vacío
        sys.path.insert(0, str(REPO / "motor"))
        from aunori import idioma as _idioma
        sis = _idioma._lang_locale_conf() or "es_MX.UTF-8"

        def lang_esperado(cod: str, d: str) -> bool:
            if _idioma._prefijo(sis) == cod:
                return f'"LANG", "{sis}"' in d and '"LANGUAGE", ""' in d
            lang, language = _idioma.LOCALES[cod]
            return f'"LANG", "{lang}"' in d and f'"LANGUAGE", "{language}"' in d

        r = aunori("ajustes", "idioma", "en")
        aj = json.loads((T / "config/aunori/ajustes.json").read_text(encoding="utf-8"))
        dlua = (T / "cache/aunori/hypr/datos.lua").read_text(encoding="utf-8")
        es("ajustes idioma en guarda y genera datos.lua",
           r.get("ok") and aj.get("idioma", {}).get("codigo") == "en"
           and lang_esperado("en", dlua))
        es("idioma inválido rechazado", not aunori("ajustes", "idioma", "xx").get("ok"))

        # Crear entorno Escuela en inglés: nace en inglés y no se renombra al cambiar a ruso
        es("crear escuela en inglés", aunori("entorno", "crear", "escuela").get("ok"))
        ents = json.loads((T / "config/aunori/entornos.json").read_text(encoding="utf-8"))["entornos"]
        eles = json.loads((T / "config/aunori/elementos.json").read_text(encoding="utf-8"))["elementos"]
        es("entorno e iniciales nacen en inglés",
           any(e["nombre"] == "School" for e in ents) and any(x["nombre"] == "Math" or x["nombre"] == "Mathematics" for x in eles))
        es("carpeta del entorno en inglés", (T / "home/School").is_dir())

        # Cambiar a ruso: no renombra School ni sus carpetas, pero un entorno nuevo nace en ruso
        es("cambiar idioma a ru", aunori("ajustes", "idioma", "ru").get("ok"))
        dlua_ru = (T / "cache/aunori/hypr/datos.lua").read_text(encoding="utf-8")
        es("datos.lua en ruso", lang_esperado("ru", dlua_ru))
        ents2 = json.loads((T / "config/aunori/entornos.json").read_text(encoding="utf-8"))["entornos"]
        es("cambiar idioma nunca renombra entornos existentes", any(e["nombre"] == "School" for e in ents2) and (T / "home/School").is_dir())
        es("crear trabajo en ruso", aunori("entorno", "crear", "trabajo").get("ok"))
        ents3 = json.loads((T / "config/aunori/entornos.json").read_text(encoding="utf-8"))["entornos"]
        es("entorno nuevo nace en ruso con id válido", any(e["nombre"] == "Работа" and re.fullmatch(r"[a-z0-9-]+", e["id"]) for e in ents3))

        # Deshacer vuelve al idioma anterior
        aunori("ajustes", "idioma", "it")
        es("deshacer idioma vuelve a ru", aunori("accion", "deshacer").get("ok")
           and json.loads((T / "config/aunori/ajustes.json").read_text(encoding="utf-8"))["idioma"]["codigo"] == "ru")

        # Elegir el idioma del sistema conserva su LANG (con su región) y deja LANGUAGE vacío
        cs = _idioma._prefijo(sis)
        if cs in _idioma.IDIOMAS:
            aunori("ajustes", "idioma", cs)
            d_s = (T / "cache/aunori/hypr/datos.lua").read_text(encoding="utf-8")
            es("el idioma del sistema conserva su LANG", f'"LANG", "{sis}"' in d_s and '"LANGUAGE", ""' in d_s)

        # Antes de terminar la bienvenida, «Personal» sigue al idioma; un nombre propio, no
        def personal() -> str:   # los otros entornos de esta prueba los nombró la persona
            return next(e["nombre"] for e in json.loads((T / "config/aunori/entornos.json").read_text(encoding="utf-8"))["entornos"]
                        if e["id"] in ("personal", "casa"))
        aunori("ajustes", "bienvenida", "pendiente")
        aunori("ajustes", "idioma", "pt")
        aunori("entorno", "editar", "personal", "color", "Jade")
        n_pt = personal()
        aunori("ajustes", "idioma", "ru")
        n_ru = personal()
        es("el entorno de fábrica sigue al idioma en la bienvenida", n_pt == "Pessoal" and n_ru == "Личное", f"{n_pt} {n_ru}")
        aunori("entorno", "editar", "personal", "nombre", "Casa")
        aunori("ajustes", "idioma", "it")
        n_propio = personal()
        aunori("entorno", "editar", "casa", "nombre", "Personal")
        aunori("ajustes", "bienvenida", "hecha")
        aunori("ajustes", "idioma", "en")
        aunori("ajustes", "idioma", "ru")
        es("un nombre propio o una bienvenida hecha no se renombran", n_propio == "Casa" and personal() == "Personal",
           f"{n_propio} {personal()}")

        # Fechas largas en los 5 idiomas
        d_f = dt.date(2026, 12, 14)
        fechas = {c: idioma.fecha_larga(d_f, c) for c in ("es", "en", "pt", "it", "ru")}
        es("fecha_larga en los 5 idiomas",
           "diciembre" in fechas["es"] and "December" in fechas["en"] and "dezembro" in fechas["pt"]
           and "dicembre" in fechas["it"] and "декабря" in fechas["ru"], str(fechas))

        # lo que sigue hoy (lo muestra la pantalla de bloqueo), en inglés
        r_b = subprocess.run([str(REPO / "motor/bin/aunori"), "agenda", "proximo"], env={**env, "AUNORI_IDIOMA": "en"},
                             capture_output=True, text=True, timeout=10)
        es("agenda proximo en inglés", r_b.returncode == 0 and "today" in r_b.stdout, r_b.stdout.strip())
    finally:
        shutil.rmtree(T, ignore_errors=True)

    # La regla de Hyprland de Ajustes reconoce su título en cada idioma (si no, la ventana sale atenuada)
    reglas = (REPO / "hypr/lua/08-reglas.lua").read_text(encoding="utf-8")
    m = re.search(r'name = "aunori-ajustes".*?title = "([^"]+)"', reglas, re.S)
    patron = re.compile(m.group(1).replace("\\\\", "\\")) if m else None
    titulos = ["Ajustes"] + [json.loads((REPO / "idiomas" / f"{c}.json").read_text(encoding="utf-8"))["Ajustes"] for c in OTROS]
    faltan = [x for x in titulos if not (patron and patron.match(x))]
    es("la regla de la ventana de Ajustes reconoce su título en los cinco idiomas", not faltan, ", ".join(faltan))

    print(f"F17: {bien} de {total} bien.")
    return 0 if bien == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
