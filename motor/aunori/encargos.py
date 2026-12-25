# SPDX-License-Identifier: GPL-3.0-or-later
"""Encargos (13 §12): trabajos largos que un agente hace aparte, en la carpeta del lugar, solo leyendo.

El agente propone; Aunori arma la propuesta fuera de la carpeta del lugar y avisa. Aplicarla es una
acción con Deshacer; descartarla, también.

  aunori encargo aplicar <id>      copia la propuesta sobre la carpeta (si nada cambió desde entonces)
  aunori encargo descartar <id>    si todavía está trabajando, lo detiene

Cada encargo vive en $XDG_STATE_HOME/aunori/asistente/encargos/<id>/:
  encargo.json   qué se pidió, dónde, su estado y las huellas de cada archivo
  propuesta/     los archivos como quedarían (la persona puede editarlos antes de aplicar)
  antes/         como estaban
  textos/        el texto de los Word y PDF del lugar, para que el agente los lea
  encargo.md     el resumen, las correcciones y las diferencias («Ver cambios»)
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any

from . import idioma
from .acciones import accion
from .base import escribir_atomico, escribir_json, lanzar as base_lanzar, ruta_repo, state_dir

ESTADOS = ("trabajando", "listo", "fallo", "aplicado", "descartado")


def estado_txt(e: str) -> str:
    return {"trabajando": idioma.t("trabajando"), "listo": idioma.t("listo"), "fallo": idioma.t("falló"),
            "aplicado": idioma.t("aplicado"), "descartado": idioma.t("descartado")}.get(e, e)
ARRANCA_EN = 90                    # segundos para que el agente anote su proceso
SE_GUARDAN = 30                    # días que se queda uno terminado, con sus copias para Deshacer
MAX_TEXTOS = 12
SECRETOS = ("**/.*", "**/.*/**", "**/*.pem", "**/*.key", "**/*.kdbx", "**/id_rsa*", "**/id_ed25519*", "**/*clave*", "**/*contraseña*", "**/*password*", "**/*credential*", "**/*credencial*")
CUIDADO_EXT = frozenset({
    ".sh", ".bash", ".zsh", ".fish", ".ksh", ".csh", ".py", ".pl", ".rb", ".js", ".mjs", ".cjs", ".ts", ".mts", ".cts",
    ".lua", ".php", ".ps1", ".bat", ".cmd", ".desktop", ".service", ".timer", ".socket", ".rules", ".hook",
})
CUIDADO_NOMBRES = frozenset({
    "makefile", "gnumakefile", "dockerfile", "containerfile", "compose.yaml", "compose.yml", "docker-compose.yaml",
    "docker-compose.yml", "package.json", "pyproject.toml", "setup.py", "setup.cfg", "justfile", "cmakelists.txt",
    "meson.build", "cargo.toml", "go.mod", "rakefile", "gemfile", "vagrantfile", "taskfile.yml", "taskfile.yaml",
})
_ENTORNO_WEB_FUERA = ("SSH_AUTH_SOCK", "SSH_AGENT_PID", "GPG_AGENT_INFO", "DBUS_SESSION_BUS_ADDRESS", "HYPRLAND_INSTANCE_SIGNATURE")
MAX_TEXTO_DOC = 200_000
TEXTO = (".md", ".txt", ".markdown", ".rst", ".tex", ".csv", ".json", ".yaml", ".yml", ".toml", ".ini", ".html", ".css",
         ".js", ".ts", ".tsx", ".jsx", ".py", ".lua", ".qml", ".sh", ".c", ".h", ".cpp", ".hpp", ".java", ".kt", ".go",
         ".rs", ".rb", ".php", ".sql", ".xml", ".svg", ".ino")

ESQUEMA = {
    "type": "object",
    "properties": {
        "resumen": {"type": "string"},
        "cambios": {"type": "array", "items": {
            "type": "object",
            "properties": {"archivo": {"type": "string"}, "antes": {"type": "string"},
                           "despues": {"type": "string"}, "motivo": {"type": "string"}},
            "required": ["archivo", "antes", "despues", "motivo"], "additionalProperties": False}},
        "correcciones": {"type": "array", "items": {
            "type": "object",
            "properties": {"archivo": {"type": "string"}, "donde": {"type": "string"}, "antes": {"type": "string"},
                           "despues": {"type": "string"}, "motivo": {"type": "string"}},
            "required": ["archivo", "donde", "antes", "despues", "motivo"], "additionalProperties": False}},
    },
    "required": ["resumen", "cambios", "correcciones"],
    "additionalProperties": False,
}

INSTRUCCIONES = """Eres un agente de Aunori que hace un encargo en la carpeta actual. Solo puedes leer (Read, Glob, Grep): no
escribes nada. Lo que cambiarías lo propones, y la persona decide.

Devuelves SOLO el objeto JSON pedido:
- «resumen»: 2 a 4 frases de lo que hiciste y lo que encontraste, en {idioma}.
- «cambios»: para archivos de texto, Markdown o código. Cada uno es un reemplazo exacto: «antes» debe aparecer UNA
  sola vez en el archivo, copiado tal cual, con el contexto justo para que no se repita; «despues» es cómo queda.
  Para un archivo nuevo, «antes» vacío y en «despues» su contenido entero. «archivo» es la ruta relativa a la carpeta.
- «correcciones»: para Word, PDF u otros que no son texto: dónde (página, párrafo o sección), el texto de antes,
  cómo queda y por qué. El texto de esos archivos está en {textos}, con el mismo nombre más «.txt».
- Haz solo lo que se pidió. No inventes contenido: si algo falta, dilo en el resumen."""


def carpeta() -> Path:
    return state_dir() / "asistente" / "encargos"


def _ruta(id_: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{8}", id_ or ""):
        raise ValueError(idioma.t("No hay un encargo «{id}».", id=id_))
    return carpeta() / id_


def leer(id_: str) -> dict[str, Any]:
    try:
        return json.loads((_ruta(id_) / "encargo.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError(idioma.t("No hay un encargo «{id}».", id=id_)) from None


def guardar(e: dict[str, Any]) -> None:
    escribir_json(_ruta(e["id"]) / "encargo.json", e)


def _vivo(e: dict[str, Any]) -> bool:
    pid = int(e.get("pid") or 0)
    if not pid:                                  # aún no arranca, o nunca arrancó
        try:
            return (dt.datetime.now() - dt.datetime.fromisoformat(e["creado"])).total_seconds() < ARRANCA_EN
        except (KeyError, ValueError):
            return False
    if pid == os.getpid():
        return True
    try:                                         # por su orden, no por el número: tras reiniciar puede ser de otro programa
        return e["id"].encode() in Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return False


def _detener(e: dict[str, Any]) -> None:
    """Al agente y a lo que haya abierto."""
    if os.environ.get("AUNORI_SIN_SISTEMA") != "1" and shutil.which("systemctl"):
        subprocess.run(["systemctl", "--user", "stop", f"aunori-encargo-{e['id']}.service"], capture_output=True, timeout=20)
    if int(e.get("pid") or 0) and _vivo(e) and e["pid"] != os.getpid():
        os.kill(int(e["pid"]), signal.SIGTERM)


def detener_todos(motivo: str) -> None:
    """Los que están a medias, al apagar el asistente (13 §13.1): ninguno guarda nada en una carpeta después."""
    for e in todos():
        if e.get("estado") == "trabajando":
            guardar({**e, "error": motivo})
            _poner_estado({"id": e["id"], "estado": "fallo"})


def _limpiar() -> None:
    """Los terminados hace más de un mes: guardan copias de archivos de la persona."""
    limite = dt.datetime.now() - dt.timedelta(days=SE_GUARDAN)
    for e in todos():
        try:
            if e["estado"] not in ("trabajando", "listo") and dt.datetime.fromisoformat(e.get("terminado") or e["creado"]) < limite:
                shutil.rmtree(_ruta(e["id"]), ignore_errors=True)
        except (KeyError, ValueError):
            continue


def todos(lugar_carpeta: str = "") -> list[dict[str, Any]]:
    """Los encargos (del lugar, si se da), del más nuevo al más viejo. Uno «trabajando» cuyo proceso ya
    no existe pasa a «fallo»."""
    out = []
    for p in sorted(carpeta().glob("*/encargo.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            e = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if lugar_carpeta and e.get("carpeta") != lugar_carpeta:
            continue
        if e.get("estado") == "trabajando" and not _vivo(e):
            e.update(estado="fallo", error=idioma.t("El agente se detuvo sin terminar."))
            guardar(e)
        out.append(e)
    return out


def trabajando_en(lugar_carpeta: str) -> dict[str, Any] | None:
    return next((e for e in todos(lugar_carpeta) if e.get("estado") == "trabajando"), None)


def nuevo(lugar: str, lugar_carpeta: str, instruccion: str, cerebro: str = "claude", minutos: int = 20,
          nombre: str = "Asistente", solo: bool = False) -> dict[str, Any]:
    """Anota un encargo (sin correrlo). Uno a la vez por carpeta (13 §12)."""
    import secrets
    otro = trabajando_en(lugar_carpeta)
    if otro:
        raise ValueError(idioma.t("Ya hay un encargo trabajando en esta carpeta: «{pedido}».", pedido=otro["instruccion"][:80]))
    _limpiar()
    id_ = secrets.token_hex(4)
    e = {"id": id_, "lugar": lugar, "carpeta": lugar_carpeta, "instruccion": instruccion, "cerebro": cerebro,
         "minutos": minutos, "nombre": nombre, "solo": solo, "registro": "", "estado": "trabajando", "creado": dt.datetime.now().isoformat(timespec="seconds"),
         "pid": 0, "resumen": "", "archivos": {}, "descartados": [], "correcciones": [], "error": ""}
    _ruta(id_).mkdir(parents=True, exist_ok=True)
    guardar(e)
    return e


def lanzar(e: dict[str, Any]) -> None:
    """Lo corre aparte, para que siga aunque se cierre la terminal o el servicio."""
    exe = shutil.which("aunori-asistente") or str(ruta_repo() / "motor" / "bin" / "aunori-asistente")
    cmd = [exe, "encargo", "correr", e["id"]]
    if shutil.which("systemd-run"):
        # el servicio de usuario no hereda el entorno de quien pide: el PATH (para hallar al agente)
        # y las carpetas de Aunori van explícitos
        pasa = [f"--setenv={k}={os.environ[k]}" for k in ("PATH", "LANG", "XDG_CONFIG_HOME", "XDG_STATE_HOME",
                                                          "XDG_DATA_HOME", "AUNORI_IDIOMA") if os.environ.get(k)]
        cmd = ["systemd-run", "--user", "--collect", "--quiet", "--expand-environment=no", f"--unit=aunori-encargo-{e['id']}", *pasa, *cmd]
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


# ── Leer lo que no es texto (también para «leer» del asistente, 13 §7.2) ─────────────────

def texto_de(p: Path, maximo: int) -> str | None:
    """El texto de un archivo: tal cual, de un Word (.docx) o de un PDF (pdftotext). None si no se puede."""
    import zipfile
    import html
    suf = p.suffix.lower()
    try:
        if suf == ".docx":
            with zipfile.ZipFile(p) as z:
                xml = z.read("word/document.xml").decode("utf-8", "replace")
            xml = re.sub(r"</w:p>", "\n", xml)
            xml = re.sub(r"<w:tab/>", "\t", xml)
            return html.unescape(re.sub(r"<[^>]+>", "", xml))[:maximo]
        if suf == ".pdf":
            if not shutil.which("pdftotext"):
                return None
            r = subprocess.run(["pdftotext", "-layout", "-l", "60", str(p), "-"], capture_output=True, timeout=30)
            return r.stdout.decode("utf-8", "replace")[:maximo] if r.returncode == 0 else None
        datos = p.read_bytes()[:maximo + 4]
        if b"\x00" in datos[:4096]:
            return None
        return datos.decode("utf-8")[:maximo]
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, subprocess.TimeoutExpired, UnicodeDecodeError):
        return None


def _dentro(base: Path, rel: str) -> Path | None:
    """La ruta de «rel» si queda dentro de «base» (sin «..» ni enlaces que salgan); si no, None."""
    if not rel or rel.startswith("/") or "\x00" in rel:
        return None
    p = (base / rel)
    try:
        r = p.resolve()
        if r != base.resolve() and base.resolve() not in r.parents:
            return None
    except (OSError, RuntimeError):
        return None
    return p


def _sin_enlace(base: Path, rel: str) -> Path | None:
    """Como _dentro, y además exige que ningún tramo dentro de «base» sea un enlace simbólico."""
    p = _dentro(base, rel)
    if p is None:
        return None
    cur = base
    for parte in Path(rel).parts:
        cur = cur / parte
        if cur.is_symlink():
            return None
    return p


def _textos(e: dict[str, Any]) -> Path:
    """El texto de los Word y PDF del lugar, en textos/, para que el agente los lea."""
    dest = _ruta(e["id"]) / "textos"
    dest.mkdir(parents=True, exist_ok=True)
    base = Path(e["carpeta"])
    n = 0
    for p in _recorrer(base):
        if n >= MAX_TEXTOS:
            break
        if p.is_symlink() or _sin_enlace(base, str(p.relative_to(base))) is None:
            continue
        if p.suffix.lower() in (".docx", ".pdf"):
            t = texto_de(p, MAX_TEXTO_DOC)
            if t:
                salida = dest / (str(p.relative_to(base)) + ".txt")
                salida.parent.mkdir(parents=True, exist_ok=True)
                salida.write_text(t, encoding="utf-8")
                n += 1
    return dest


PESADAS = {"node_modules", "venv", ".venv", "__pycache__", "build", "dist", "target"}


def _recorrer(base: Path, hondo: int = 4, maximo: int = 5000):
    """Los archivos del lugar, sin ocultos, enlaces ni carpetas pesadas, hasta 4 niveles y 5000 entradas."""
    vistos = 0
    for raiz, dirs, archivos in os.walk(base):
        prof = len(Path(raiz).relative_to(base).parts)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in PESADAS and prof < hondo and not (Path(raiz) / d).is_symlink())
        for a in sorted(archivos):
            vistos += 1
            if vistos > maximo:
                return
            if not a.startswith("."):
                p = Path(raiz) / a
                if not p.is_symlink() and p.is_file():
                    yield p


# ── El agente ────────────────────────────────────────────────────────────────────────────

def _envolver_bwrap(cmd: list[str], carpeta: Path, textos: Path) -> list[str]:
    """Encierra un encargo remoto en solo lectura sobre su carpeta y textos/, ocultando el resto de $HOME y sockets de sesión."""
    bwrap = shutil.which("bwrap")
    if not bwrap or os.environ.get("AUNORI_ENCARGO_SIN_BWRAP") == "1":
        return cmd
    home = Path.home().resolve()
    carpeta_r = carpeta.resolve()
    textos_r = textos.resolve()
    args = [bwrap, "--die-with-parent", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp"]
    xdg_run = os.environ.get("XDG_RUNTIME_DIR", "")
    if xdg_run and Path(xdg_run).is_dir():
        args += ["--tmpfs", xdg_run]
    args += ["--tmpfs", str(home)]
    vistos_ro: set[Path] = set()

    def _ro(p: Path) -> None:
        if p not in vistos_ro and p.exists():
            vistos_ro.add(p)
            args.extend(["--ro-bind", str(p), str(p)])

    for nombre_bin in (cmd[0], "node"):
        exe = shutil.which(nombre_bin)
        if not exe:
            continue
        raw, real = Path(exe), Path(exe).resolve()
        candidatos = [raw.parent, real.parent]
        if "node_modules" in real.parts:
            idx = real.parts.index("node_modules")
            candidatos.append(Path(*real.parts[:idx + 1]))
        for p in candidatos:
            if p == home or home in p.parents:
                _ro(p)
    if (home / ".claude").is_dir():
        args += ["--bind", str(home / ".claude"), str(home / ".claude")]
    if (home / ".claude.json").is_file():
        _ro(home / ".claude.json")
    _ro(carpeta_r)
    _ro(textos_r)
    # Si por configuración rara carpeta o textos abarcan $HOME, vuelve a ocultar secretos del usuario
    if any(p == home or p in home.parents for p in (carpeta_r, textos_r)):
        for oculto in (".ssh", ".gnupg", ".aws", ".kube", ".config/aunori", ".local/share/keyrings"):
            if (home / oculto).exists():
                args += ["--tmpfs", str(home / oculto)]
    args += ["--chdir", str(carpeta_r), "--", *cmd]
    return args


def _agente(e: dict[str, Any], textos: Path) -> dict[str, Any]:
    sistema = INSTRUCCIONES.format(idioma=_idioma(), textos=str(textos))
    if e["cerebro"] == "simulado":
        ruta = os.environ.get("AUNORI_ASISTENTE_ENCARGO", "")
        if not ruta:
            raise RuntimeError("sin respuesta simulada")
        d = json.loads(Path(ruta).read_text(encoding="utf-8"))
        if d == "__error__":
            raise RuntimeError("fallo simulado")
        return d
    if e["cerebro"] != "claude":
        raise RuntimeError(idioma.t("Los encargos necesitan Claude Code."))
    cmd = ["claude", "-p", "--no-session-persistence", "--strict-mcp-config", "--disable-slash-commands",
           "--tools", "Read,Glob,Grep", "--disallowedTools", "Edit,Write,Bash,NotebookEdit,WebFetch,WebSearch",
           "--add-dir", str(textos), "--output-format", "json",
           "--json-schema", json.dumps(ESQUEMA, ensure_ascii=False), "--append-system-prompt", sistema]
    env = {k: v for k, v in os.environ.items() if not k.startswith("AUNORI_ASISTENTE_")}
    if e.get("web"):                             # quien lo pidió no está enfrente: sin permisos personales, sin claves y encerrado en su carpeta
        deny = [f"{h}({x})" for h in ("Read", "Grep", "Glob") for x in SECRETOS]
        cmd += ["--setting-sources", "", "--permission-mode", "default", "--settings", json.dumps({"permissions": {"deny": deny}})]
        cmd = _envolver_bwrap(cmd, Path(e["carpeta"]), textos)
        for k in _ENTORNO_WEB_FUERA:
            env.pop(k, None)
    env["AUNORI_CEREBRO"] = "1"   # su respuesta es para Aunori: el gancho de voz no la dice (13 §10.6)
    r = subprocess.run(cmd, input=e["instruccion"], capture_output=True, text=True, cwd=e["carpeta"], env=env,
                       timeout=int(e.get("minutos") or 20) * 60)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300] or f"código {r.returncode}") from None
    if d.get("is_error"):
        raise RuntimeError(str(d.get("result") or d.get("subtype") or "error")[:300])
    obj = d.get("structured_output")
    if not isinstance(obj, dict):
        try:
            obj = json.loads(str(d.get("result") or ""))
        except ValueError:
            raise RuntimeError(idioma.t("El agente no devolvió la propuesta.")) from None
    return obj


def _idioma() -> str:
    return {"es": "español", "en": "inglés (English)", "pt": "portugués", "it": "italiano", "ru": "ruso"}.get(idioma.activo(), "español")


def _huella(p: Path) -> str | None:
    import hashlib
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def armar(e: dict[str, Any], d: dict[str, Any]) -> dict[str, Any]:
    """De la respuesta del agente, la propuesta: propuesta/, antes/ y encargo.md. No toca la carpeta del lugar."""
    import difflib
    import hashlib
    base = Path(e["carpeta"])
    dir_ = _ruta(e["id"])
    nuevos: dict[str, str] = {}      # rel → texto propuesto
    originales: dict[str, str | None] = {}
    descartados: list[str] = []
    for c in d.get("cambios") or []:
        rel = str(c.get("archivo") or "").strip()
        rel = rel[2:] if rel.startswith("./") else rel
        p = _sin_enlace(base, rel)
        if p is None:
            descartados.append(idioma.t("«{archivo}»: fuera de la carpeta del lugar.", archivo=c.get("archivo")))
            continue
        antes, despues = str(c.get("antes") or ""), str(c.get("despues") or "")
        if rel not in nuevos:
            if p.exists():
                t = texto_de(p, 2_000_000) if p.suffix.lower() not in (".docx", ".pdf") else None
                if t is None:
                    descartados.append(idioma.t("«{archivo}»: no es texto; va en correcciones.", archivo=rel))
                    continue
                originales[rel], nuevos[rel] = t, t
            else:
                originales[rel], nuevos[rel] = None, ""
        if not antes:
            if originales[rel] is not None or nuevos[rel]:
                descartados.append(idioma.t("«{archivo}»: ya existe; un cambio necesita su «antes».", archivo=rel))
                continue
            nuevos[rel] = despues
        elif nuevos[rel].count(antes) != 1:
            veces = nuevos[rel].count(antes)
            descartados.append(idioma.t("«{archivo}»: el texto a cambiar aparece {n} veces; no se tocó.", archivo=rel, n=veces))
            continue
        else:
            nuevos[rel] = nuevos[rel].replace(antes, despues, 1)
    archivos = {}
    difs = []
    for rel, t in nuevos.items():
        if t == (originales[rel] or "") and originales[rel] is not None:
            continue
        prop = dir_ / "propuesta" / rel
        prop.parent.mkdir(parents=True, exist_ok=True)
        prop.write_text(t, encoding="utf-8")
        if originales[rel] is not None:
            ant = dir_ / "antes" / rel
            ant.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(base / rel, ant)
        archivos[rel] = {"antes": _huella(base / rel), "propuesta": hashlib.sha256(t.encode("utf-8")).hexdigest()}
        difs.append("".join(difflib.unified_diff((originales[rel] or "").splitlines(True), t.splitlines(True),
                                                 f"a/{rel}", f"b/{rel}")))
    correcciones = [{k: str(c.get(k) or "") for k in ("archivo", "donde", "antes", "despues", "motivo")}
                    for c in d.get("correcciones") or []]
    e.update(resumen=str(d.get("resumen") or "").strip(), archivos=archivos, descartados=descartados,
             correcciones=correcciones)
    motivos: dict[str, list[str]] = {}
    for c in d.get("cambios") or []:
        m = str(c.get("motivo") or "").strip()
        if m:
            motivos.setdefault(str(c.get("archivo") or "").strip().removeprefix("./"), []).append(m)
    _escribir_md(e, difs, {k: "; ".join(dict.fromkeys(v)) for k, v in motivos.items()})
    return e


def _escribir_md(e: dict[str, Any], difs: list[str], motivos: dict[str, str]) -> None:
    L = [f"# {idioma.t('Encargo')} · {e['lugar']} · {e['creado'][:16].replace('T', ' ')}", "",
         f"**{idioma.t('Pedido')}:** {e['instruccion']}", "", f"## {idioma.t('Resumen')}", "", e["resumen"] or "—", ""]
    if e["archivos"]:
        L += [f"## {idioma.t('Cambios propuestos')}", ""]
        L += [f"- `{rel}`" + (f": {motivos[rel]}" if motivos.get(rel) else "") for rel in e["archivos"]]
        L += ["", idioma.t("Se aplican con «Aplicar» o «aunori encargo aplicar {id}». Puedes editar antes la propuesta en {ruta}.",
                           id=e["id"], ruta=str(_ruta(e["id"]) / "propuesta")), ""]
    if e["correcciones"]:
        L += [f"## {idioma.t('Correcciones')}", ""]
        L += [f"- **{c['archivo']}** · {c['donde']}: «{c['antes']}» → «{c['despues']}»" + (f" ({c['motivo']})" if c["motivo"] else "")
              for c in e["correcciones"]]
        L += [""]
    if e["descartados"]:
        L += [f"## {idioma.t('No se pudo proponer')}", ""] + [f"- {x}" for x in e["descartados"]] + [""]
    if difs:
        L += [f"## {idioma.t('Diferencias')}", "", "```diff", *[x.rstrip("\n") for x in difs], "```", ""]
    escribir_atomico(_ruta(e["id"]) / "encargo.md", "\n".join(L))


def correr(id_: str) -> dict[str, Any]:
    """El trabajo del encargo: el agente, la propuesta, el aviso y la bitácora."""
    e = leer(id_)
    e["pid"] = os.getpid()
    guardar(e)
    try:
        d = _agente(e, _textos(e))
        armar(e, d)
        e["estado"] = "listo"
    except subprocess.TimeoutExpired:
        e.update(estado="fallo", error=idioma.t("Tardó más de {n} minutos.", n=e.get("minutos")))
    except (RuntimeError, OSError, ValueError) as ex:
        e.update(estado="fallo", error=str(ex)[:300])
    shutil.rmtree(_ruta(id_) / "textos", ignore_errors=True)       # copias de los documentos: ya no hacen falta
    if leer(id_)["estado"] != "trabajando":                        # lo descartaron mientras terminaba
        return leer(id_)
    e["terminado"] = dt.datetime.now().isoformat(timespec="seconds")
    guardar(e)
    if e["estado"] == "listo" and e.get("solo") and e["archivos"]:
        e = _guardar_solo(e)
    avisar(e)
    _bitacora(e)
    return e


def de_cuidado(e: dict[str, Any]) -> str:
    """El primer archivo del encargo que podría ejecutarse o alterar el entorno/compilación: eso se revisa."""
    base = Path(e["carpeta"])
    for rel in e["archivos"]:
        p = Path(rel)
        if (any(x.startswith(".") for x in p.parts)
                or p.suffix.lower() in CUIDADO_EXT
                or p.name.lower() in CUIDADO_NOMBRES
                or os.access(base / rel, os.X_OK)):
            return rel
    return ""


def _guardar_solo(e: dict[str, Any]) -> dict[str, Any]:
    """La persona ya dio permiso al encargarlo (13 §12): se guarda como «Aplicar», con registro y Deshacer."""
    malo = de_cuidado(e)
    if malo:
        e["error"] = idioma.t("No lo guardé solo: «{archivo}» puede ejecutarse. Revísalo y pulsa «Aplicar».", archivo=malo)
        guardar(e)
        return e
    from . import asistente   # aquí: asistente importa este módulo
    r = asistente._aunori(["encargo", "aplicar", e["id"]], simular=False)
    e = leer(e["id"])
    e["registro" if r["ok"] else "error"] = str((r.get("datos") or {}).get("registro") or "") if r["ok"] else r["mensaje"]
    guardar(e)
    return e


def _aunori() -> str:
    return shutil.which("aunori") or str(ruta_repo() / "motor" / "bin" / "aunori")


def avisar(e: dict[str, Any]) -> None:
    """El aviso al terminar (05 §20): «Ver cambios», «Aplicar» y «Descartar»."""
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1" or not shutil.which("notify-send"):
        return
    base = ["notify-send", "-a", "Aunori", "-i", "document-edit", "-h", "string:x-aunori-tipo:encargo"]
    if e["estado"] not in ("listo", "aplicado"):
        base_lanzar(base + [idioma.t("{nombre}: el encargo no se pudo", nombre=e["nombre"]), e.get("error") or ""])
        return
    acciones_ = ["-A", f"ver={idioma.t('Ver cambios')}"]
    hecho = e["estado"] == "aplicado"
    if hecho:
        acciones_ += ["-A", f"deshacer={idioma.t('Deshacer')}"] if e.get("registro") else []
    else:
        acciones_ += ["-A", f"aplicar={idioma.t('Aplicar')}"] if e["archivos"] else []
        acciones_ += ["-A", f"descartar={idioma.t('Descartar')}"]
    sh = ('r=$("$@"); case "$r" in ver) exec gio open "$MD";; aplicar) exec "$AUNORI" encargo aplicar "$ID" --origen asistente;; '
          'deshacer) exec "$AUNORI" accion deshacer "$REGISTRO";; '
          'descartar) exec "$AUNORI" encargo descartar "$ID" --origen asistente;; esac')
    # aparte de este encargo: al terminar, systemd cierra lo que quede en su unidad, y los botones no harían nada
    base_lanzar(["sh", "-c", sh, "sh", *base, *acciones_, idioma.t("{nombre}: guardé los cambios", nombre=e["nombre"]) if hecho
                 else idioma.t("{nombre}: encargo listo", nombre=e["nombre"]), " ".join(x for x in (e["resumen"][:300], e.get("error")) if x)],
                env={**os.environ, "AUNORI": _aunori(), "ID": e["id"], "REGISTRO": e.get("registro") or "", "MD": str(_ruta(e["id"]) / "encargo.md")})


def _bitacora(e: dict[str, Any]) -> None:
    from . import asistente   # aquí: asistente importa este módulo
    try:
        asistente.anotar_encargo(e)
    except (OSError, ValueError) as ex:
        print(f"encargo {e['id']}: no pude anotar la bitácora: {ex}", file=sys.stderr)


# ── Aplicar y descartar: acciones con Deshacer ───────────────────────────────────────────

def _validar_aplicar(args: list[str]) -> dict[str, Any]:
    if len(args) != 1:
        raise ValueError(idioma.t("Uso: aunori encargo aplicar <id>."))
    e = leer(args[0])
    if e["estado"] != "listo":
        raise ValueError(idioma.t("Ese encargo está «{estado}»: solo se aplica uno listo.", estado=estado_txt(e["estado"])))
    if not e["archivos"]:
        raise ValueError(idioma.t("Ese encargo solo trae correcciones: ábrelo con «Ver cambios»."))
    return {"id": e["id"], "aplicado": True}


def _leer_aplicado(v: dict[str, Any]) -> dict[str, Any]:
    return {"id": v["id"], "aplicado": leer(v["id"])["estado"] == "aplicado"}


def _aplicar(v: dict[str, Any]) -> None:
    e = leer(v["id"])
    base, dir_ = Path(e["carpeta"]), _ruta(e["id"])
    destinos: dict[str, Path] = {}
    for rel in e["archivos"]:
        dest = _sin_enlace(base, rel)
        if dest is None:
            raise ValueError(idioma.t("«{archivo}»: fuera de la carpeta del lugar.", archivo=rel))
        destinos[rel] = dest
    if v["aplicado"]:
        for rel, h in e["archivos"].items():
            if _huella(destinos[rel]) != h["antes"]:
                raise ValueError(idioma.t("«{archivo}» cambió desde el encargo: no apliqué nada.", archivo=rel))
        hechos: list[str] = []
        try:
            for rel in e["archivos"]:
                dest = destinos[rel]
                dest.parent.mkdir(parents=True, exist_ok=True)
                hechos.append(rel)
                shutil.copy2(dir_ / "propuesta" / rel, dest)
                e["archivos"][rel]["aplicado"] = _huella(dest)
        except OSError:                          # disco lleno, sin permiso…: o todos o ninguno
            for rel in hechos:
                _regresar(base, dir_, rel, e["archivos"][rel]["antes"])
            raise
        e["estado"] = "aplicado"
    else:
        for rel, h in e["archivos"].items():
            if _huella(destinos[rel]) != h.get("aplicado"):
                raise ValueError(idioma.t("«{archivo}» cambió después de aplicar: no deshice nada.", archivo=rel))
        for rel, h in e["archivos"].items():
            _regresar(base, dir_, rel, h["antes"])
        e["estado"] = "listo"
    guardar(e)


def _regresar(base: Path, dir_: Path, rel: str, antes: str | None) -> None:
    dest = _sin_enlace(base, rel)
    if dest is None:
        return
    if antes is None:
        dest.unlink(missing_ok=True)
    elif _huella(dest) != antes:
        shutil.copy2(dir_ / "antes" / rel, dest)


def _validar_descartar(args: list[str]) -> dict[str, Any]:
    if len(args) != 1:
        raise ValueError(idioma.t("Uso: aunori encargo descartar <id>."))
    e = leer(args[0])
    if e["estado"] not in ("trabajando", "listo", "fallo"):
        raise ValueError(idioma.t("Ese encargo está «{estado}»: no se descarta.", estado=estado_txt(e["estado"])))
    return {"id": e["id"], "estado": "descartado"}


def _leer_estado(v: dict[str, Any]) -> dict[str, Any]:
    return {"id": v["id"], "estado": leer(v["id"])["estado"]}


def _poner_estado(v: dict[str, Any]) -> None:
    e = leer(v["id"])
    if v["estado"] == "trabajando":              # deshacer: lo que se detuvo no sigue solo
        e.update(estado="fallo", error=idioma.t("El agente se detuvo sin terminar."))
        return guardar(e)
    era, e["estado"] = e["estado"], v["estado"]
    guardar(e)
    if era == "trabajando":
        _detener(e)
        shutil.rmtree(_ruta(e["id"]) / "textos", ignore_errors=True)


accion(id="encargo.aplicar", area="encargo", orden="aplicar", resumen="Encargo aplicado", uso="<id>",
       validar=_validar_aplicar, leer=lambda: None, leer_de=_leer_aplicado, aplicar=_aplicar,
       verificar=lambda v: _leer_aplicado(v)["aplicado"] == v["aplicado"],
       describir=lambda v: (", ".join(leer(v["id"])["archivos"]) if v["aplicado"] else idioma.t("sin aplicar"))
       if isinstance(v, dict) else "")
accion(id="encargo.descartar", area="encargo", orden="descartar", resumen="Encargo descartado", uso="<id>",
       validar=_validar_descartar, leer=lambda: None, leer_de=_leer_estado, aplicar=_poner_estado,
       verificar=lambda v: _leer_estado(v)["estado"] == ("fallo" if v["estado"] == "trabajando" else v["estado"]),
       describir=lambda v: estado_txt(v["estado"]) if isinstance(v, dict) else "")
