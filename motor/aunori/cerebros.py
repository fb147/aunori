# SPDX-License-Identifier: GPL-3.0-or-later
"""Cerebros del asistente (13 §4): los programas de IA que la persona ya tiene, con su propia cuenta.

Cada adaptador recibe las instrucciones y el mensaje, y devuelve el texto de la respuesta. Corren en
una carpeta vacía y sin herramientas, para que la IA solo conteste. Ninguno deja historial: Claude
Code no guarda la sesión; Antigravity y opencode borran la suya por id al terminar.

El servicio los deja abiertos entre preguntas (`mantener`): arrancarlos cada vez era casi toda la espera.
Si abierto falla, esa pregunta se hace arrancándolo, como siempre.

El cerebro «simulado» es para las pruebas: no llama a ninguna IA (13 §16).
"""

from __future__ import annotations

import base64
import json
import os
import queue
import re
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import idioma
from .base import escribir_atomico, runtime_dir, xdg_dir

NOMBRES = {"claude": "Claude Code", "agy": "Antigravity", "opencode": "opencode", "simulado": "Simulado"}
PROGRAMAS = {"claude": "claude", "agy": "agy", "opencode": "opencode"}
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


@dataclass
class Respuesta:
    cerebro: str
    texto: str
    segundos: float
    error: str = ""
    aviso: str = ""        # algo que no impidió responder (por ejemplo, no se pudo borrar la conversación)


VEN = ("claude", "agy")                             # sus modelos ven imágenes; opencode, según el que tenga


def nombre(c: str) -> str:
    return NOMBRES.get(c, c)


def solo_simulado() -> bool:
    """En las pruebas (AUNORI_SIN_SISTEMA=1) solo existe el cerebro simulado: ninguna prueba llama a una IA (13 §16)."""
    return os.environ.get("AUNORI_SIN_SISTEMA") == "1"


def instalado(c: str) -> bool:
    if c == "simulado":
        return True
    return not solo_simulado() and c in PROGRAMAS and shutil.which(PROGRAMAS[c]) is not None


def disponibles(orden: list[str]) -> list[str]:
    """Los cerebros de la lista que están instalados, en ese orden."""
    return [c for c in orden if instalado(c)]


def carpeta_vacia() -> Path:
    c = runtime_dir() / "asistente" / "vacia"
    c.mkdir(parents=True, exist_ok=True)
    return c


def preguntar(cerebro: str, sistema: str, mensaje: str, modelo: str = "", esfuerzo: str = "low",
              timeout: float = 120.0, esquema: dict[str, Any] | None = None, imagen: Path | None = None) -> Respuesta:
    """Una pregunta a un cerebro. Nunca lanza: si algo falla, lo dice en «error». Claude Code y
    Antigravity validan la respuesta contra «esquema»; a opencode se le pide en el texto (13 §5.2).
    «imagen» (13 §5.5) va en el mismo mensaje. Si no se pudo por la IA abierta, se manda arrancándola: Claude
    Code la recibe como imagen, opencode como adjunto y Antigravity la abre en su modo de solo lectura."""
    hacer = {"claude": _claude, "agy": _agy, "opencode": _opencode, "simulado": _simulado}.get(cerebro)
    t0 = time.monotonic()
    if hacer is None:
        return Respuesta(cerebro, "", 0.0, idioma.t("no es un cerebro conocido"))
    if not instalado(cerebro):
        return Respuesta(cerebro, "", 0.0, idioma.t("no está instalado"))
    if _ABIERTO_S > 0 and cerebro in _VIVIR:
        try:
            texto = _preguntar_abierto(cerebro, sistema, mensaje, modelo, esfuerzo, timeout, imagen)
        except TimeoutError:
            return Respuesta(cerebro, "", time.monotonic() - t0, idioma.t("tardó demasiado"))
        except _Cortada:
            return Respuesta(cerebro, "", time.monotonic() - t0, idioma.t("se canceló"))
        if texto:
            return Respuesta(cerebro, texto, time.monotonic() - t0)
        if _CANCELADO.is_set():
            return Respuesta(cerebro, "", time.monotonic() - t0, idioma.t("se canceló"))
    try:
        texto, aviso = hacer(sistema, mensaje, modelo, esfuerzo, timeout, esquema, imagen)
        return Respuesta(cerebro, texto, time.monotonic() - t0, aviso=aviso)
    except subprocess.TimeoutExpired:
        return Respuesta(cerebro, "", time.monotonic() - t0, idioma.t("tardó demasiado"))
    except (OSError, ValueError, RuntimeError) as ex:
        return Respuesta(cerebro, "", time.monotonic() - t0, str(ex).strip()[:300])


def _entorno() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("AUNORI_ASISTENTE_")}
    env["AUNORI_CEREBRO"] = "1"   # sus ganchos (13 §10.6) saben que esta respuesta es para Aunori
    return env


_EN_CURSO: set[subprocess.Popen[str]] = set()      # las preguntas que se pueden cortar (cancelar)
_CANCELADO = threading.Event()


def _correr(cmd: list[str], timeout: float, entrada: str | None = None, cortar: bool = True) -> subprocess.CompletedProcess[str]:
    with subprocess.Popen(cmd, stdin=subprocess.DEVNULL if entrada is None else subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, cwd=carpeta_vacia(), env=_entorno()) as p:
        if cortar:
            _EN_CURSO.add(p)
        try:
            sal, err = p.communicate(entrada, timeout=timeout)
        except BaseException:
            p.kill()
            raise
        finally:
            _EN_CURSO.discard(p)
        return subprocess.CompletedProcess(cmd, p.returncode, sal, err)


def cancelar() -> None:
    """Corta la pregunta en curso (13 §10.2: cerrar es cerrar). La IA abierta se queda para la siguiente; si
    no hace caso, se cierra."""
    _CANCELADO.set()
    for p in list(_EN_CURSO):
        try:
            p.kill()
        except OSError:
            pass
    for v in list(_VIVOS.values()):
        if v.ocupado:
            v.cortar()


def empezar_pregunta() -> None:
    """Una frase nueva: lo cancelado antes ya no cuenta."""
    _CANCELADO.clear()


# ── Abiertos entre preguntas (13 §4.1) ───────────────────────────────────────────────────

MAX_PREGUNTAS = 12          # después se empieza de nuevo: cada pregunta se suma a su conversación
CORTA_EN = 0.8              # segundos para que deje la pregunta que se cortó; si no, se cierra
ARRANQUE = 25.0             # segundos para quedar listo
_ABIERTO_S = 0.0            # segundos sin uso antes de cerrarlos; 0: no se quedan abiertos (así, en la terminal)
_VIVOS: dict[str, "_Vivo"] = {}
_CANDADO = threading.Lock()


class _Cerrado(RuntimeError):
    """El programa se cerró, o lo cerramos, a media pregunta."""


class _Cortada(RuntimeError):
    """La persona cortó esa pregunta; el programa sigue abierto y sirve para la que sigue."""


# ── El modelo y su nivel de esfuerzo (13 §4.3) ───────────────────────────────────────────

NIVELES = ("low", "medium", "high", "xhigh", "max")
_NIVEL = re.compile(r"-(low|medium|high|xhigh|max)$")
_VERSION = re.compile(r"\d+(?:\.\d+)*")


def cercano(quiero: str, hay: Any) -> str:
    """De los niveles que hay, el pedido; si no está, el más alto por debajo; si tampoco, el siguiente."""
    i = NIVELES.index(quiero) if quiero in NIVELES else 0
    return next((n for n in reversed(NIVELES[:i + 1]) if n in hay), "") or next((n for n in NIVELES[i:] if n in hay), "")


def con_nivel(modelo: str, esfuerzo: str, hay: list[str]) -> str:
    """En Antigravity el nivel es parte del nombre: «gemini-helium-low» con esfuerzo alto → «gemini-helium-high»."""
    base = _NIVEL.sub("", modelo)
    n = cercano(esfuerzo, [x[len(base) + 1:] for x in hay if x.startswith(base + "-")]) if modelo else ""
    if n:
        return f"{base}-{n}"
    if hay or base == modelo:
        return modelo
    return f"{base}-{esfuerzo if esfuerzo != 'max' else 'xhigh'}"


def modelos(cerebro: str) -> list[str]:
    """Los que ofrece el programa. Claude Code no da una lista: sus nombres cortos son siempre el más nuevo."""
    if cerebro == "claude":
        return ["haiku", "sonnet", "opus", "fable"]
    cmd = {"agy": ["agy", "models"], "opencode": ["opencode", "models", "--standalone"]}.get(cerebro)
    if not cmd or not instalado(cerebro):
        return []
    try:
        r = _correr(cmd, 30, cortar=False)
    except (OSError, subprocess.TimeoutExpired):
        return []
    palabras = [l.split()[0] for l in _ANSI.sub("", r.stdout).splitlines() if l.split()]
    return [p for p in palabras if re.fullmatch(r"[a-z0-9][\w.\-]*(?:/[\w.\-]+)*", p) and re.search(r"[-/]", p)]


def buscar_modelo(cerebro: str, dicho: str, esfuerzo: str = "low") -> str:
    """«helium» → «gemini-helium-high»; «deepseek» → la versión más nueva. ValueError si no hay, o si hay duda."""
    d = dicho.strip()
    if cerebro == "claude" and re.fullmatch(r"claude-[a-z0-9\-]+", d):
        return d
    hay = modelos(cerebro)
    if not hay:
        raise ValueError(idioma.t("{ia} no dio su lista de modelos. Inténtalo de nuevo.", ia=nombre(cerebro)))
    if d in hay:
        return d
    bases = list(dict.fromkeys(_NIVEL.sub("", m) for m in hay))

    def trozos(m: str) -> set[str]:
        return set(re.split(r"[\s/_\-]+", m.lower())) - {""}
    pedido = trozos(d) - {"gemini", "opencode"} or trozos(d)
    sirven = [b for b in bases if pedido <= trozos(b)]
    sin_version = {b: {t for t in trozos(b) if not re.fullmatch(r"v?\d+(?:\.\d+)*", t)} for b in sirven}
    justos = [b for b in sirven if sin_version[b] - {"gemini", "claude", "opencode"} == {t for t in pedido if not t[:1].isdigit()} - {"claude"}]
    sirven = justos or sirven
    if len({frozenset(sin_version[b]) for b in sirven}) == 1:     # la misma, en varias versiones: la más nueva
        sirven = [max(sirven, key=lambda b: [[int(x) for x in v.split(".")] for v in _VERSION.findall(b)])]
    if len(sirven) != 1:
        raise ValueError(idioma.t("No encuentro el modelo «{modelo}» de {ia}. Hay: {lista}.", modelo=d, ia=nombre(cerebro),
                                  lista=", ".join((sirven or bases)[:12])))
    return con_nivel(sirven[0], esfuerzo, hay) if cerebro == "agy" else sirven[0]


def _en_base64(imagen: Path) -> tuple[str, str]:
    """(tipo, contenido) de una captura, como la piden las IA."""
    return ("image/jpeg" if imagen.suffix.lower() in (".jpg", ".jpeg") else "image/png",
            base64.b64encode(imagen.read_bytes()).decode())


def _bloques_claude(mensaje: str, imagen: Path) -> list[dict[str, Any]]:
    tipo, datos = _en_base64(imagen)
    return [{"type": "image", "source": {"type": "base64", "media_type": tipo, "data": datos}}, {"type": "text", "text": mensaje}]


class _Vivo:
    """Un programa de IA abierto, con el que se habla por su entrada y su salida (una línea JSON por mensaje)."""
    cmd: list[str] = []
    ve = True                                      # si acepta imágenes

    def __init__(self, cerebro: str, sistema: str, modelo: str, esfuerzo: str):
        self.cerebro, self.sistema, self.modelo, self.esfuerzo = cerebro, sistema, modelo, esfuerzo
        self.hechas = 0
        self.ultimo = time.monotonic()
        self.ocupado = False
        self.cerrado = False
        self.cortada = False
        self.candado = threading.Lock()            # una pregunta a la vez
        self.pluma = threading.Lock()              # y un mensaje a la vez: cortar llega de otro hilo
        self.listo = threading.Event()
        self.error = ""
        self.linea: queue.Queue[dict[str, Any] | None] = queue.Queue()
        self.proc = subprocess.Popen(self.orden(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True, cwd=carpeta_vacia(), env={**_entorno(), **self.extra()})
        threading.Thread(target=self._leer, daemon=True).start()
        threading.Thread(target=self._preparar, daemon=True).start()

    def orden(self) -> list[str]:
        raise NotImplementedError

    def extra(self) -> dict[str, str]:
        return {}

    def abrir(self) -> None:
        """Lo que haga falta antes de la primera pregunta."""

    def hablar(self, mensaje: str, limite: float, imagen: Path | None = None) -> str:
        raise NotImplementedError

    def sirve(self, sistema: str, modelo: str, esfuerzo: str) -> bool:
        return not self.cerrado and self.proc.poll() is None and not self.error and self.hechas < MAX_PREGUNTAS \
            and (self.sistema, self.modelo, self.esfuerzo) == (sistema, modelo, esfuerzo)

    def _leer(self) -> None:
        try:
            for l in self.proc.stdout or ():
                try:
                    d = json.loads(l)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    self.linea.put(d)
        except (OSError, ValueError):
            pass
        self.linea.put(None)

    def _preparar(self) -> None:
        try:
            self.abrir()
        except Exception as ex:  # noqa: BLE001 — se pregunta de la otra manera
            self.error = str(ex)[:200] or type(ex).__name__
        self.listo.set()

    def mandar(self, d: dict[str, Any]) -> None:
        try:
            with self.pluma:
                self.proc.stdin.write(json.dumps(d, ensure_ascii=False) + "\n")   # type: ignore[union-attr]
                self.proc.stdin.flush()                                           # type: ignore[union-attr]
        except (OSError, ValueError):
            raise _Cerrado() from None

    def recibir(self, limite: float) -> dict[str, Any]:
        try:
            d = self.linea.get(timeout=max(0.05, limite - time.monotonic()))
        except queue.Empty:
            raise TimeoutError from None
        if d is None:
            self.linea.put(None)
            raise _Cerrado()
        return d

    def preguntar(self, mensaje: str, timeout: float, imagen: Path | None = None) -> str:
        limite = time.monotonic() + timeout
        with self.candado:
            self.ocupado, self.cortada = True, False
            try:
                if not self.listo.wait(min(ARRANQUE, timeout)) or self.error or self.cerrado:
                    raise _Cerrado(self.error)
                if imagen is not None and not self.ve:
                    raise RuntimeError("no recibe imágenes")
                self.hechas += 1
                texto = "" if self.cortada else self.hablar(mensaje, limite, imagen).strip()
                if self.cortada:
                    raise _Cortada()
                return texto
            except RuntimeError:
                if self.cortada and not self.cerrado:    # al cortarla, algunas contestan con un error
                    raise _Cortada() from None
                raise
            finally:
                self.ocupado, self.ultimo = False, time.monotonic()

    def avisar_corte(self) -> None:
        """Cómo se le dice al programa que deje esa pregunta."""
        raise NotImplementedError

    def cortar(self) -> None:
        """Deja la pregunta en curso sin cerrar el programa: abrirlo otra vez tarda más de un segundo."""
        self.cortada, cual = True, self.hechas
        try:
            self.avisar_corte()
        except (NotImplementedError, _Cerrado):
            self.cerrar()
            return

        def si_no() -> None:
            if self.ocupado and self.cortada and self.hechas == cual:
                self.cerrar()
        t = threading.Timer(CORTA_EN, si_no)
        t.daemon = True
        t.start()

    def cerrar(self) -> None:
        if self.cerrado:
            return
        self.cerrado = True
        self.proc.terminate()

        def esperar() -> None:
            try:
                self.proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                self.proc.kill()
            self.al_cerrar()
        threading.Thread(target=esperar, daemon=True).start()

    def al_cerrar(self) -> None:
        pass


class _ClaudeVivo(_Vivo):
    def orden(self) -> list[str]:
        return ["claude", "-p", "--no-session-persistence", "--tools", "", "--strict-mcp-config", "--disable-slash-commands",
                "--effort", self.esfuerzo, "--system-prompt", self.sistema, "--input-format", "stream-json",
                "--output-format", "stream-json", "--verbose", *(["--model", self.modelo] if self.modelo else [])]

    def hablar(self, mensaje: str, limite: float, imagen: Path | None = None) -> str:
        self.mandar({"type": "user", "message": {"role": "user", "content": _bloques_claude(mensaje, imagen) if imagen else mensaje}})
        while True:
            d = self.recibir(limite)
            if d.get("type") == "result":
                if d.get("is_error"):
                    raise RuntimeError(str(d.get("result") or d.get("subtype") or "error")[:300])
                return str(d.get("result") or "")


    def avisar_corte(self) -> None:
        self.mandar({"type": "control_request", "request_id": f"corte-{self.hechas}", "request": {"subtype": "interrupt"}})


class _AcpVivo(_Vivo):
    """Antigravity y opencode hablan ACP (JSON-RPC por su entrada y su salida)."""
    modo = ""
    sid = ""
    n = 0

    def pedir(self, metodo: str, params: dict[str, Any], limite: float) -> tuple[dict[str, Any], str]:
        self.n += 1
        mio, texto = self.n, ""
        self.mandar({"jsonrpc": "2.0", "id": mio, "method": metodo, "params": params})
        while True:
            d = self.recibir(limite)
            if d.get("id") == mio and "method" not in d:
                if d.get("error"):
                    raise RuntimeError(str((d["error"] or {}).get("message") or d["error"])[:300])
                return d.get("result") or {}, texto
            if d.get("method") == "session/update":
                u = (d.get("params") or {}).get("update") or {}
                if u.get("sessionUpdate") == "agent_message_chunk":
                    texto += str((u.get("content") or {}).get("text") or "")
            elif "id" in d and "method" in d:        # pide permiso, o leer o escribir algo: siempre no
                no = {"result": {"outcome": {"outcome": "cancelled"}}} if d["method"] == "session/request_permission" \
                    else {"error": {"code": -32601, "message": "no"}}
                self.mandar({"jsonrpc": "2.0", "id": d["id"], **no})

    def abrir(self) -> None:
        limite = time.monotonic() + ARRANQUE
        r, _ = self.pedir("initialize", {"protocolVersion": 1, "clientCapabilities": {
            "fs": {"readTextFile": False, "writeTextFile": False}, "terminal": False}}, limite)
        self.ve = ((r.get("agentCapabilities") or {}).get("promptCapabilities") or {}).get("image") is True
        r, _ = self.pedir("session/new", {"cwd": str(carpeta_vacia()), "mcpServers": []}, limite)
        self.sid = str(r.get("sessionId") or "")
        if not self.sid:
            raise RuntimeError("sin sesión")
        _por_borrar(self.cerebro, self.sid, True)
        if self.modo:
            self.pedir("session/set_mode", {"sessionId": self.sid, "modeId": self.modo}, limite)
        self.elegir(r, limite)

    def elegir(self, r: dict[str, Any], limite: float) -> None:
        """El modelo y el esfuerzo, de lo que la sesión ofrece."""

    def _intentar(self, metodo: str, params: dict[str, Any], limite: float) -> None:
        try:
            self.pedir(metodo, {"sessionId": self.sid, **params}, limite)
        except RuntimeError:
            pass                                     # ya no lo ofrece: contesta con lo que trae puesto

    def hablar(self, mensaje: str, limite: float, imagen: Path | None = None) -> str:
        if self.hechas == 1 and self.cerebro != "opencode":
            mensaje = self.sistema + "\n\n" + mensaje        # no tiene instrucciones de sistema aparte
        partes: list[dict[str, Any]] = [{"type": "text", "text": mensaje}]
        if imagen is not None:
            tipo, datos = _en_base64(imagen)
            partes.insert(0, {"type": "image", "mimeType": tipo, "data": datos})
        r, texto = self.pedir("session/prompt", {"sessionId": self.sid, "prompt": partes}, limite)
        return texto

    def avisar_corte(self) -> None:
        if self.sid:
            self.mandar({"jsonrpc": "2.0", "method": "session/cancel", "params": {"sessionId": self.sid}})

    def al_cerrar(self) -> None:
        if self.sid and _borrar_id(self.cerebro, self.sid):
            _por_borrar(self.cerebro, self.sid, False)


class _AgyVivo(_AcpVivo):
    modo = "plan"

    def orden(self) -> list[str]:
        return ["agy", "acp"]

    def elegir(self, r: dict[str, Any], limite: float) -> None:
        hay = [str(m.get("modelId") or m.get("id")) for m in ((r.get("models") or {}).get("availableModels") or []) if isinstance(m, dict)]
        m = con_nivel(self.modelo, self.esfuerzo, hay)
        if m and (not hay or m in hay):
            self._intentar("session/set_model", {"modelId": m}, limite)


class _OpencodeVivo(_AcpVivo):
    def orden(self) -> list[str]:
        return ["opencode", "acp"]

    def elegir(self, r: dict[str, Any], limite: float) -> None:
        for o in r.get("configOptions") or []:
            if isinstance(o, dict) and o.get("id") == "effort":
                n = cercano(self.esfuerzo, [str(x.get("value")) for x in o.get("options") or [] if isinstance(x, dict)])
                if n:
                    self._intentar("session/set_config_option", {"configId": "effort", "value": n}, limite)

    def extra(self) -> dict[str, str]:
        agente = {"mode": "primary", "prompt": self.sistema, "permission": {"*": "deny"}}
        cfg: dict[str, Any] = {"default_agent": "aunori", "agent": {"aunori": agente}}
        if self.modelo:
            cfg["model"] = self.modelo
        return {"OPENCODE_CONFIG_CONTENT": json.dumps(cfg, ensure_ascii=False)}


_VIVIR: dict[str, type[_Vivo]] = {"claude": _ClaudeVivo, "agy": _AgyVivo, "opencode": _OpencodeVivo}


def mantener(segundos: float) -> None:
    """Cuánto se quedan abiertos sin uso. Lo llama el servicio; sin esto, cada pregunta arranca el suyo."""
    global _ABIERTO_S
    _ABIERTO_S = max(0.0, segundos)
    if not _ABIERTO_S:
        cerrar_todos()


def _vivo(cerebro: str, sistema: str, modelo: str, esfuerzo: str) -> _Vivo:
    with _CANDADO:
        v = _VIVOS.get(cerebro)
        if v and v.sirve(sistema, modelo, esfuerzo):
            return v
        if v:
            v.cerrar()
        for otro in [x for x in _VIVOS if x != cerebro and not _VIVOS[x].ocupado]:   # uno solo abierto
            _VIVOS.pop(otro).cerrar()
        v = _VIVOS[cerebro] = _VIVIR[cerebro](cerebro, sistema, modelo, esfuerzo)
        return v


def calentar(cerebro: str, sistema: str, modelo: str = "", esfuerzo: str = "low") -> None:
    """Lo abre mientras la persona habla, para que ya esté listo al terminar."""
    if _ABIERTO_S > 0 and cerebro in _VIVIR and instalado(cerebro):
        try:
            _vivo(cerebro, sistema, modelo, esfuerzo).ultimo = time.monotonic()
        except OSError:
            pass


def _preguntar_abierto(cerebro: str, sistema: str, mensaje: str, modelo: str, esfuerzo: str, timeout: float,
                       imagen: Path | None = None) -> str:
    """La respuesta, o «» si abierto no se pudo (y entonces se pregunta arrancándolo). El que recibió una
    captura se cierra al contestar: su conversación se borra y la imagen no se queda en ella (13 §5.5)."""
    v = None
    try:
        v = _vivo(cerebro, sistema, modelo, esfuerzo)
        texto = v.preguntar(mensaje, timeout, imagen)
        if texto:
            if imagen is not None:
                v.cerrar()
            return texto
    except _Cortada:
        if v and imagen is not None:
            v.cerrar()                               # la captura no se queda en su conversación
        raise
    except TimeoutError:
        if v:
            v.cerrar()
        raise
    except (RuntimeError, OSError):
        pass
    if v:
        v.cerrar()
    return ""


def cuidar() -> None:
    """Cierra los que llevan un rato sin uso."""
    with _CANDADO:
        for c in [c for c, v in _VIVOS.items() if not v.ocupado and (v.cerrado or time.monotonic() - v.ultimo > _ABIERTO_S)]:
            _VIVOS.pop(c).cerrar()


def cerrar_todos(espera: float = 0.0) -> None:
    with _CANDADO:
        quienes = list(_VIVOS.values())
        _VIVOS.clear()
    for v in quienes:
        v.cerrar()
    fin = time.monotonic() + espera
    while quienes and time.monotonic() < fin and any(v.proc.poll() is None for v in quienes):
        time.sleep(0.05)


# Las conversaciones por borrar se anotan en disco: si el equipo se apaga a medias, se borran al arrancar.

def _ruta_por_borrar() -> Path:
    return xdg_dir("XDG_STATE_HOME", ".local/state") / "aunori" / "asistente" / "por-borrar.json"


_BORRAR_LOCK = threading.Lock()


def _leer_por_borrar() -> list[list[str]]:
    try:
        d = json.loads(_ruta_por_borrar().read_text(encoding="utf-8"))
        return [[str(x[0]), str(x[1])] for x in d if isinstance(x, list) and len(x) == 2] if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def _por_borrar(cerebro: str, cid: str, falta: bool) -> None:
    with _BORRAR_LOCK:
        lista = [x for x in _leer_por_borrar() if x != [cerebro, cid]] + ([[cerebro, cid]] if falta else [])
        _ruta_por_borrar().parent.mkdir(parents=True, exist_ok=True)
        escribir_atomico(_ruta_por_borrar(), json.dumps(lista), modo=0o600)


BORRAR = {"agy": lambda i: ["agy", "conversations", "clean", "-y", i],
          "opencode": lambda i: ["opencode", "session", "delete", i, "--standalone"]}


def _borrar_id(cerebro: str, cid: str) -> bool:
    return cerebro not in BORRAR or not _borrar(BORRAR[cerebro](cid), cid)


def borrar_pendientes() -> None:
    """Al arrancar el servicio: las conversaciones que un cierre brusco dejó sin borrar."""
    for cerebro, cid in _leer_por_borrar():
        if instalado(cerebro) and _borrar_id(cerebro, cid):
            _por_borrar(cerebro, cid, False)


# ── Claude Code ──────────────────────────────────────────────────────────────────────────

def _claude(sistema: str, mensaje: str, modelo: str, esfuerzo: str, timeout: float,
            esquema: dict[str, Any] | None, imagen: Path | None = None) -> tuple[str, str]:
    cmd = ["claude", "-p", "--no-session-persistence", "--tools", "", "--strict-mcp-config",
           "--disable-slash-commands", "--effort", esfuerzo, "--system-prompt", sistema]
    if esquema:
        cmd += ["--json-schema", json.dumps(esquema, ensure_ascii=False)]
    if modelo:
        cmd += ["--model", modelo]
    if imagen is None:
        r = _correr(cmd + ["--output-format", "json"], timeout, mensaje)
        salida = r.stdout
    else:
        # con imagen: el mensaje va como evento de stream-json, con la imagen dentro (sin herramientas)
        ev = {"type": "user", "message": {"role": "user", "content": _bloques_claude(mensaje, imagen)}}
        r = _correr(cmd + ["--input-format", "stream-json", "--output-format", "stream-json", "--verbose"],
                    timeout, json.dumps(ev) + "\n")
        salida = next((x for x in reversed(r.stdout.splitlines()) if '"type":"result"' in x.replace(" ", "")), "")
    try:
        d = json.loads(salida)
    except ValueError:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300] or f"código {r.returncode}") from None
    if d.get("is_error"):
        raise RuntimeError(str(d.get("result") or d.get("subtype") or "error")[:300])
    obj = d.get("structured_output")
    return (json.dumps(obj, ensure_ascii=False) if isinstance(obj, dict) else str(d.get("result") or "")), ""


def _borrar(cmd: list[str], cid: str) -> str:
    """Borra la conversación que dejó la pregunta. Si no se puede, la respuesta no se pierde: queda un aviso."""
    try:
        if _correr(cmd, 20, cortar=False).returncode == 0:
            return ""
    except (OSError, subprocess.TimeoutExpired):
        pass
    return idioma.t("no pude borrar su conversación {id}", id=cid)


# ── Antigravity (agy) ────────────────────────────────────────────────────────────────────

def _buscar_clave(d: Any, prueba) -> Any:
    """El primer valor cuya clave cumpla «prueba», buscando en profundidad."""
    if isinstance(d, dict):
        for k, v in d.items():
            if prueba(k) and isinstance(v, (str, int)) and v != "":
                return v
        for v in d.values():
            r = _buscar_clave(v, prueba)
            if r is not None:
                return r
    elif isinstance(d, list):
        for v in d:
            r = _buscar_clave(v, prueba)
            if r is not None:
                return r
    return None


def _texto_de(d: Any) -> str:
    v = _buscar_clave(d, lambda k: k.lower() in ("result", "response", "text", "output", "content", "message"))
    return str(v) if v is not None else ""


def _agy(sistema: str, mensaje: str, modelo: str, esfuerzo: str, timeout: float,
         esquema: dict[str, Any] | None, imagen: Path | None = None, nivel: bool = True) -> tuple[str, str]:
    # Las opciones van antes de la pregunta (agy usa el paquete flag de Go). No tiene instrucciones
    # de sistema aparte: van al principio del mensaje.
    # Sin «--disable-slash-commands»: con él, agy ignora «--mode plan» y podría escribir archivos.
    cmd = ["agy", "--output-format", "json", "--mode", "plan", "--print-timeout", f"{int(timeout)}s"]
    if esfuerzo:
        cmd += ["--effort", esfuerzo]
    con = con_nivel(modelo, esfuerzo, []) if nivel else modelo
    if con:
        cmd += ["--model", con]
    if esquema:
        cmd += ["--json-schema", json.dumps(esquema, ensure_ascii=False)]
    if imagen is not None:                          # no la recibe en el mensaje: la abre ella, y nada más puede leer
        cmd += ["--add-dir", str(imagen.parent)]
        mensaje += f"\n\nLa captura está en {imagen}: ábrela con read_file antes de contestar."
    r = _correr(cmd + ["--print=" + sistema + "\n\n" + mensaje], timeout)   # --print toma la pregunta pegada
    salida = _ANSI.sub("", r.stdout).strip()
    if r.returncode != 0 and not salida and modelo and not _CANCELADO.is_set():   # un nivel, o un modelo, que ya no ofrece
        return _agy(sistema, mensaje, modelo if con != modelo else "", esfuerzo, timeout, esquema, imagen, nivel=False)
    if r.returncode != 0 and not salida:
        raise RuntimeError(_ANSI.sub("", r.stderr).strip()[:300] or f"código {r.returncode}")
    try:
        d = json.loads(salida)
    except ValueError:
        return salida, idioma.t("no pude borrar su conversación: la respuesta no trae su id")
    texto = _texto_de(d) or salida
    cid = _buscar_clave(d, lambda k: "conversation" in k.lower() and "id" in k.lower()) \
        or _buscar_clave(d, lambda k: k.lower() in ("session_id", "sessionid"))
    if not cid:
        return texto, idioma.t("no pude borrar su conversación: la respuesta no trae su id")
    return texto, _borrar(["agy", "conversations", "clean", "-y", str(cid)], str(cid))


# ── opencode ─────────────────────────────────────────────────────────────────────────────

def _opencode(sistema: str, mensaje: str, modelo: str, esfuerzo: str, timeout: float,
              esquema: dict[str, Any] | None, imagen: Path | None = None, nivel: bool = True) -> tuple[str, str]:
    # --standalone: un servidor propio que se cierra al terminar, sin dejar el servicio de fondo de opencode
    cmd = ["opencode", "run", "--standalone", "--format", "json", "--archived", "--title", "aunori-asistente"]
    if modelo:
        cmd += ["--model", modelo + ("#" + esfuerzo if nivel and esfuerzo and "#" not in modelo else "")]
    if imagen is not None:
        cmd += ["--file", str(imagen)]
    r = _correr(cmd + [sistema + "\n\n" + mensaje], timeout)
    salida = _ANSI.sub("", r.stdout).strip()
    if r.returncode != 0 and not salida and modelo and nivel and not _CANCELADO.is_set():      # un nivel que ese modelo no tiene
        return _opencode(sistema, mensaje, modelo, esfuerzo, timeout, esquema, imagen, nivel=False)
    if r.returncode != 0 and not salida:
        raise RuntimeError(_ANSI.sub("", r.stderr).strip()[:300] or f"código {r.returncode}")
    partes, sid = [], None
    for linea in salida.splitlines():   # un evento JSON por línea
        try:
            ev = json.loads(linea)
        except ValueError:
            continue
        sid = sid or _buscar_clave(ev, lambda k: k in ("sessionID", "sessionId", "session_id"))
        parte = ev.get("part") if isinstance(ev, dict) and isinstance(ev.get("part"), dict) else ev
        if isinstance(parte, dict) and parte.get("type") == "text" and isinstance(parte.get("text"), str):
            partes.append(parte["text"])
    texto = "".join(partes).strip() or salida
    if not sid:
        return texto, idioma.t("no pude borrar su conversación: la respuesta no trae su id")
    return texto, _borrar(["opencode", "session", "delete", str(sid), "--standalone"], str(sid))


# ── Simulado (pruebas) ───────────────────────────────────────────────────────────────────

def _simulado(sistema: str, mensaje: str, modelo: str, esfuerzo: str, timeout: float,
              esquema: dict[str, Any] | None, imagen: Path | None = None) -> tuple[str, str]:
    """Respuestas fijas. AUNORI_ASISTENTE_SIMULADO apunta a un JSON {"<texto que aparece en la frase>":
    <respuesta>}; la primera clave que aparezca en la última frase del mensaje gana."""
    frase = mensaje.rsplit("«", 1)[-1].split("»", 1)[0].lower() if "«" in mensaje else mensaje.lower()
    ruta = os.environ.get("AUNORI_ASISTENTE_SIMULADO", "")
    tabla: dict[str, Any] = json.loads(Path(ruta).read_text(encoding="utf-8")) if ruta else {}
    for clave, resp in tabla.items():
        if clave.lower() in frase:
            if resp == "__error__":
                raise RuntimeError("fallo simulado")
            if isinstance(resp, list):   # varias vueltas: la n-ésima respuesta según cuántas «RESULTADO» hay
                resp = resp[min(mensaje.count("RESULTADO"), len(resp) - 1)]
            return (resp if isinstance(resp, str) else json.dumps(resp, ensure_ascii=False)), ""
    return json.dumps({"tipo": "respuesta", "decir": "Respuesta simulada.", "acciones": [],
                       "buscar": None, "delegar": None}, ensure_ascii=False), ""
