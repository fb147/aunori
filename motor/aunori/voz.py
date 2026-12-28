# SPDX-License-Identifier: GPL-3.0-or-later
"""La voz de salida del asistente (13 §10.4).

- «ninguna» (por omisión, hasta elegir): responde solo con la tarjeta.
- «natural»: Supertonic, en su propio entorno (natural.py): diez timbres que se bajan juntos.
- «piper»: la voz que se elija. Habla mientras sintetiza, frase por frase.
- «comando»: cualquier programa que lea el texto por su entrada (por ejemplo, otro sintetizador).
Las voces de piper se buscan en /usr/share/piper-voices y en la carpeta del asistente; algunas más se
pueden descargar para escucharlas antes de elegir.
"""

from __future__ import annotations

import functools
import json
import os
import re
import shlex
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable, Iterator

from . import idioma, lenguas, natural, natural_trabajador, pronunciar
from .base import cache_dir, xdg_dir

SISTEMA = Path("/usr/share/piper-voices")
BASE_DESCARGA = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
# Voces que se pueden bajar para escucharlas (código → carpeta en el repositorio de piper)
DESCARGABLES = {
    "es_MX-claude-high": "es/es_MX/claude/high",
    "es_MX-ald-medium": "es/es_MX/ald/medium",
    "es_AR-daniela-high": "es/es_AR/daniela/high",
    "es_ES-davefx-medium": "es/es_ES/davefx/medium",
    "es_ES-sharvard-medium": "es/es_ES/sharvard/medium",
    "es_ES-carlfm-x_low": "es/es_ES/carlfm/x_low",
    "en_US-amy-medium": "en/en_US/amy/medium",
    "en_US-lessac-medium": "en/en_US/lessac/medium",
    "pt_BR-faber-medium": "pt/pt_BR/faber/medium",
    "it_IT-paola-medium": "it/it_IT/paola/medium",
    "ru_RU-irina-medium": "ru/ru_RU/irina/medium",
}


def propias_dir() -> Path:
    return xdg_dir("XDG_DATA_HOME", ".local/share") / "aunori" / "asistente" / "voces"


def _info(onnx: Path, origen: str) -> dict[str, Any]:
    try:
        cfg = json.loads(Path(str(onnx) + ".json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    return {"voz": onnx.name[:-5], "ruta": str(onnx), "origen": origen,
            "frecuencia": int((cfg.get("audio") or {}).get("sample_rate", 22050)),
            "compuestos": any(len(k) > 1 for k in cfg.get("phoneme_id_map") or ()),
            "idioma": (cfg.get("language") or {}).get("code", onnx.name.split("-")[0])}


def hay_piper() -> bool:
    return shutil.which("piper-tts") is not None


def motor_de(voz: str) -> str:
    return "natural" if voz in natural.VOCES else "piper"


def voces() -> list[dict[str, Any]]:
    """Las voces instaladas: las naturales y las de piper (primero las propias, luego las del sistema)."""
    out: dict[str, dict[str, Any]] = {}
    if natural.hay_voz():
        out = {n: {"voz": n, "ruta": "", "origen": "natural", "frecuencia": natural.FRECUENCIA, "idioma": ""} for n in natural.VOCES}
    for base, origen in ((propias_dir(), "propia"), (SISTEMA, "sistema")):
        if base.is_dir():
            for p in sorted(base.rglob("*.onnx")):
                if Path(str(p) + ".json").is_file():
                    out.setdefault(p.name[:-5], _info(p, origen))
    return list(out.values())


def buscar(voz: str) -> dict[str, Any] | None:
    if voz.endswith(".onnx") and Path(voz).expanduser().is_file():
        return _info(Path(voz).expanduser(), "ruta")
    return next((v for v in voces() if v["voz"] == voz), None)


def por_bajar(instaladas: list[dict[str, Any]] | None = None) -> list[str]:
    """Las que se pueden bajar y no están: las naturales, y las de piper si está piper."""
    ya = {v["voz"] for v in (voces() if instaladas is None else instaladas)}
    return [v for v in [*natural.VOCES, *(DESCARGABLES if hay_piper() else ())] if v not in ya]


def descargar(voz: str) -> dict[str, Any]:
    """Baja una voz: una de piper (60 a 110 MB), o el motor de las naturales con todas (unos 550 MB)."""
    if voz in natural.VOCES:
        natural.bajar_voz()
        return buscar(voz) or {}
    if voz not in DESCARGABLES:
        raise ValueError(idioma.t("No conozco la voz «{voz}». Se pueden bajar: {lista}.", voz=voz, lista=", ".join(por_bajar())))
    d = propias_dir()
    d.mkdir(parents=True, exist_ok=True)
    for ext in (".onnx.json", ".onnx"):
        destino = d / f"{voz}{ext}"
        if destino.is_file() and destino.stat().st_size > 0:
            continue
        tmp = destino.with_suffix(destino.suffix + ".parcial")
        url = f"{BASE_DESCARGA}/{DESCARGABLES[voz]}/{voz}{ext}?download=true"
        try:
            with urllib.request.urlopen(url, timeout=60) as r, open(tmp, "wb") as f:  # noqa: S310 — dirección fija
                shutil.copyfileobj(r, f, 1 << 20)
                peso = int(r.headers.get("Content-Length") or 0)
            if peso and tmp.stat().st_size != peso:             # se cortó: Python no lo dice, y quedaría rota para siempre
                raise RuntimeError(idioma.t("No se pudo bajar: {motivo}", motivo=idioma.t("se cortó la conexión")))
            tmp.replace(destino)
        finally:
            tmp.unlink(missing_ok=True)
    return _info(d / f"{voz}.onnx", "propia")


@functools.lru_cache(maxsize=2)
def _piper_viejo(programa: str | None) -> bool:
    """El de C++ (hasta 1.2) se cae con los sonidos de dos letras que traen algunas voces nuevas (el «ai» del inglés)."""
    try:
        n = re.match(r"(\d+)\.(\d+)", subprocess.run([programa or "", "--version"], capture_output=True, text=True, timeout=5).stdout.strip())
        return bool(n) and (int(n[1]), int(n[2])) < (1, 3)
    except (OSError, subprocess.TimeoutExpired):
        return False


def _orden_piper(v: dict[str, Any]) -> list[str]:
    """La orden que dice algo con esa voz. Con un piper viejo, la voz va con una copia de su ficha sin esos sonidos."""
    orden = ["piper-tts", "-q", "-m", v["ruta"]]
    if v.get("compuestos") and _piper_viejo(shutil.which("piper-tts")):
        ficha, copia = Path(v["ruta"] + ".json"), cache_dir() / "voces" / f"{v['voz']}.json"
        if not copia.is_file() or copia.stat().st_mtime < ficha.stat().st_mtime:
            cfg = json.loads(ficha.read_text(encoding="utf-8"))
            cfg["phoneme_id_map"] = {k: x for k, x in cfg["phoneme_id_map"].items() if len(k) == 1}
            copia.parent.mkdir(parents=True, exist_ok=True)
            copia.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        orden += ["-c", str(copia)]
    return orden


def funciona(voz: str) -> tuple[bool, str]:
    """¿Esta voz suena en este equipo? Algunas voces nuevas no corren en piper viejos."""
    from .base import runtime_dir
    destino = runtime_dir() / "asistente" / "prueba-voz.wav"
    try:
        sintetizar_wav("Hola.", voz, destino)
        return True, ""
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as ex:
        motivo = (str(ex).strip().splitlines() or ["piper-tts"])[-1].strip().removeprefix("what():").strip()
        if motor_de(voz) == "natural":
            return False, idioma.t("La voz no funcionó: {motivo}", motivo=motivo[:160])
        return False, idioma.t("La voz «{voz}» no funciona con el piper instalado ({motivo}).", voz=voz, motivo=motivo[:120])
    finally:
        destino.unlink(missing_ok=True)


def sintetizar_wav(texto: str, voz: str, destino: Path) -> Path:
    """Para las pruebas y las muestras: el texto dicho por una voz, en un WAV."""
    v = buscar(voz)
    if not v:
        raise ValueError(idioma.t("No encuentro la voz «{voz}».", voz=voz))
    destino.parent.mkdir(parents=True, exist_ok=True)
    if motor_de(voz) == "natural":
        import wave
        with wave.open(str(destino), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(natural.FRECUENCIA)
            for pcm in _natural_pcm(texto, voz, 1.0, threading.Event()):
                w.writeframes(pcm)
        return destino
    r = subprocess.run([*_orden_piper(v), "-f", str(destino)], input=texto, text=True, capture_output=True, timeout=120)
    if r.returncode != 0 or not destino.is_file():
        raise RuntimeError((r.stderr or "").strip()[-300:] or "piper-tts")
    return destino


def _lengua(texto: str) -> str:
    """En qué idioma se lee: el de la frase, entre los que habla la persona (13 §10.11)."""
    from . import asistente
    return lenguas.cual(texto, list(dict.fromkeys((idioma.activo(), *lenguas.mios(asistente.ajustes())))))


def _natural_pcm(texto: str, voz: str, velocidad: float, parar: threading.Event) -> Iterator[bytes]:
    """El audio de una voz natural, frase por frase. «parar» lo corta y deja el proceso listo para otra."""
    timbre, tono = natural.VOCES[voz]
    p = natural.VOZ
    with p.lock:
        p.arrancar()
        p.mandar({"texto": pronunciar.para_voz(texto), "voz": timbre, "tono": tono, "velocidad": velocidad, "idioma": _lengua(texto)})
        entero = avisado = False
        try:
            while not entero:
                d = p.leer()
                if d.get("pcm"):
                    pcm = p.bytes(int(d["pcm"]))
                    if not parar.is_set():
                        yield pcm
                    elif not avisado:
                        avisado = True
                        p.mandar({"parar": True})
                    continue
                entero = bool(d.get("fin"))
                if "error" in d or not entero:
                    raise RuntimeError(d.get("error") or p.motivo())
        finally:
            if not entero:                  # quedó a medias: el siguiente empieza con un proceso limpio
                p.cerrar()


CAMPANITA = ((880.0, 0.09), (1320.0, 0.13))     # «te escucho»: lo despertó su nombre
SIGUE = ((1100.0, 0.10),)                       # «¿y luego?»: sigue la conversación
CIERRA = ((880.0, 0.06), (587.0, 0.10))          # «ya te oí»: dejó de escuchar (13 §10.10)
CAMARA = ((2093.0, 0.03), (0.0, 0.04), (1568.0, 0.05))   # «estoy mirando tu pantalla» (13 §5.5)
HECHO = ((660.0, 0.07), (990.0, 0.10))          # «listo»: se cumplió una orden (13 §10.7)


def campanita(notas: tuple[tuple[float, float], ...] = CAMPANITA) -> None:
    """Notas cortas y suaves (13 §10.2 y §10.5). No espera a que suenen."""
    if not shutil.which("pw-play"):
        return
    import array
    import math
    f = 24000
    muestras = array.array("h")
    for nota, dura in notas:
        n = int(f * dura)
        for i in range(n):
            env = min(1.0, i / (f * 0.01), (n - i) / (f * 0.04))      # sin chasquidos al empezar ni al acabar
            muestras.append(int(5000 * env * math.sin(2 * math.pi * nota * i / f)))
    try:
        play = subprocess.Popen(["pw-play", "--raw", "--rate", str(f), "--channels", "1", "--format", "s16", "-"],
                                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        play.stdin.write(muestras.tobytes())   # type: ignore[union-attr]
        play.stdin.close()                     # type: ignore[union-attr]
    except OSError:
        pass


def en_llamada() -> bool:
    """¿La salida es un audífono Bluetooth en modo de llamada? Ahí todo suena como de teléfono (13 §10.2)."""
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1" or not shutil.which("pw-dump"):
        return False
    try:
        foto = json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=2).stdout or "[]")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False
    salida, modos = "", {}
    for o in foto:
        if (o.get("props") or {}).get("metadata.name") == "default":
            salida = next((str((m.get("value") or {}).get("name", "")) for m in o.get("metadata") or []
                           if m.get("key") == "default.audio.sink" and isinstance(m.get("value"), dict)), salida)
        p = (o.get("info") or {}).get("props") or {}
        if p.get("media.class") == "Audio/Sink":
            modos[p.get("node.name", "")] = str(p.get("api.bluez5.profile", ""))
    return modos.get(salida, "").startswith("headset")


class Salida:
    """Qué está sonando en cada momento: su nivel, para no confundir su eco con la persona (13 §10.9) y para
    que se vea hablar (§10.10); y en qué frase va, para seguir desde ahí tras una falsa alarma."""
    PASO = 0.03
    TARDA = 0.06                    # de mandarlo a pw-play a que se oye, más o menos

    def __init__(self) -> None:
        self.trozos: list[tuple[float, list[float]]] = []      # cuándo empieza a sonar cada frase, y su nivel cada 30 ms
        self.fin = 0.0

    def limpiar(self) -> None:
        self.trozos, self.fin = [], 0.0

    def agregar(self, pcm: bytes, frecuencia: int) -> None:
        import array
        a = array.array("h")
        a.frombytes(pcm[:len(pcm) - len(pcm) % 2])
        n = max(1, int(frecuencia * self.PASO))
        env = []
        for i in range(0, len(a), n):
            x = a[i:i + n:4]                    # una muestra de cada 4 basta para el nivel
            env.append((sum(v * v for v in x) / len(x)) ** 0.5)
        ini = max(time.monotonic() + self.TARDA, self.fin)
        self.trozos.append((ini, env))
        self.fin = ini + len(a) / frecuencia

    def nivel(self, cuando: float) -> float:
        for ini, env in reversed(self.trozos):
            if cuando >= ini:
                i = int((cuando - ini) / self.PASO)
                return env[i] if i < len(env) else 0.0
        return 0.0

    def va_en(self, cuando: float) -> int:
        """La frase que suena (0, 1, 2…)."""
        return max(0, sum(1 for ini, _ in self.trozos if cuando >= ini) - 1)


class Voz:
    """Habla un texto con la voz elegida. «parar» lo corta al momento (por ejemplo, al pulsar la tecla)."""

    def __init__(self, aj: dict[str, Any]):
        v = aj.get("voz") or {}
        self.motor = v.get("motor", "ninguna")
        self.voz = v.get("voz", "")
        self.comando = v.get("comando", "")
        self.velocidad = float(v.get("velocidad", 1.0) or 1.0)
        self.hablando = threading.Event()
        self.error = ""
        self.salida = Salida()
        self.falta = ""                     # lo que quedó sin decir cuando la callaron, desde la frase que iba

    def activa(self) -> bool:
        return (self.motor == "piper" and bool(self.voz) and hay_piper()) or \
            (self.motor == "natural" and self.voz in natural.VOCES and natural.hay_voz()) or \
            (self.motor == "comando" and bool(self.comando))

    def se_sabe(self) -> bool:
        """¿Se sabe qué está sonando? Sin eso no se distingue su eco de la persona (un comando propio suena por su cuenta)."""
        return self.motor in ("natural", "piper")

    def _pasar(self, piper: subprocess.Popen[bytes], play: subprocess.Popen[bytes], frecuencia: int) -> None:
        """De piper a pw-play, anotando lo que suena."""
        resto = b""
        try:
            while datos := piper.stdout.read1(16384):       # type: ignore[union-attr]
                resto += datos
                par = resto[:len(resto) - len(resto) % 2]
                resto = resto[len(par):]
                if par:
                    self.salida.agregar(par, frecuencia)
                play.stdin.write(datos)                     # type: ignore[union-attr]
        except (OSError, ValueError):
            pass
        finally:
            for f in (play.stdin, piper.stdout):
                try:
                    f.close()                               # type: ignore[union-attr]
                except OSError:
                    pass

    def calentar(self) -> None:
        """Carga la voz natural mientras la persona habla, para que la respuesta no espere."""
        if self.motor == "natural" and self.activa():
            try:
                natural.VOZ.arrancar()
            except (RuntimeError, OSError):
                pass                        # al hablar se intenta de nuevo y ahí se ve el error

    def _hablar_natural(self, texto: str, parar: threading.Event, al_nivel: Callable[[float], None] | None = None) -> bool:
        """Un hilo pasa el audio a pw-play conforme sale; aquí se vigila «parar» para callarla al momento."""
        play: list[subprocess.Popen[bytes]] = []
        fallo: list[str] = []

        def pasar() -> None:
            try:
                for pcm in _natural_pcm(texto, self.voz, self.velocidad, parar):
                    if not play:
                        play.append(subprocess.Popen(["pw-play", "--raw", "--rate", str(natural.FRECUENCIA), "--channels", "1", "--format", "s16", "-"],
                                                     stdin=subprocess.PIPE, stderr=subprocess.DEVNULL))
                    self.salida.agregar(pcm, natural.FRECUENCIA)
                    try:
                        play[0].stdin.write(pcm)    # type: ignore[union-attr]
                        play[0].stdin.flush()       # type: ignore[union-attr]
                    except OSError:
                        if not parar.is_set():      # si la callaron, se sigue hasta que el proceso quede libre
                            fallo.append("pw-play")
                            break
            except (RuntimeError, OSError, ValueError) as ex:
                fallo.append(str(ex))
            finally:
                if play:
                    try:
                        play[0].stdin.close()       # type: ignore[union-attr]
                    except OSError:
                        pass

        hilo = threading.Thread(target=pasar, daemon=True)
        hilo.start()
        try:
            while hilo.is_alive() or (play and play[0].poll() is None):
                if parar.is_set():
                    break
                if al_nivel:
                    al_nivel(min(1.0, self.salida.nivel(time.monotonic()) / 6000))
                time.sleep(0.04)
        finally:
            if play and play[0].poll() is None:
                play[0].terminate()
        if parar.is_set():
            dichas = natural_trabajador.frases(pronunciar.para_voz(texto))
            self.falta = " ".join(dichas[self.salida.va_en(time.monotonic()):])
            return False                    # callada ya; el hilo termina de vaciar el proceso por su cuenta
        hilo.join(timeout=5)
        if fallo:
            self.error = idioma.t("La voz no funcionó: {motivo}", motivo=fallo[0][:160])
        return bool(play) and not fallo

    def hablar(self, texto: str, parar: threading.Event, al_nivel: Callable[[float], None] | None = None) -> bool:
        """«al_nivel» recibe, unas 25 veces por segundo, qué tan fuerte suena (0–1), si el motor lo deja saber."""
        texto = " ".join(texto.split())
        self.error = self.falta = ""
        self.salida.limpiar()
        if not texto or not self.activa():
            return False
        procesos: list[subprocess.Popen[bytes]] = []
        try:
            self.hablando.set()
            if self.motor == "natural":
                return self._hablar_natural(texto, parar, al_nivel)
            if self.motor == "piper":
                v = buscar(self.voz)
                if not v:
                    return False
                piper = subprocess.Popen([*_orden_piper(v), "--output_raw", "--length_scale", f"{1.0 / max(0.5, min(2.0, self.velocidad)):.2f}"],
                                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                play = subprocess.Popen(["pw-play", "--raw", "--rate", str(v["frecuencia"]), "--channels", "1", "--format", "s16", "-"],
                                        stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
                procesos = [piper, play]
                threading.Thread(target=self._pasar, args=(piper, play, int(v["frecuencia"])), daemon=True).start()
                assert piper.stdin
                piper.stdin.write(texto.encode("utf-8"))
                piper.stdin.close()
            else:
                cmd = subprocess.Popen(shlex.split(self.comando), stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
                procesos = [cmd]
                assert cmd.stdin
                cmd.stdin.write(texto.encode("utf-8"))
                cmd.stdin.close()
            while procesos[-1].poll() is None:
                if parar.is_set():
                    break
                if al_nivel:
                    al_nivel(min(1.0, self.salida.nivel(time.monotonic()) / 6000))
                time.sleep(0.04)
            if not parar.is_set():
                primero = procesos[0]
                try:
                    primero.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    pass
                if primero.returncode not in (0, None):
                    err = primero.stderr.read().decode("utf-8", "replace").strip() if primero.stderr else ""
                    self.error = idioma.t("La voz no funcionó: {motivo}", motivo=(err.splitlines() or [str(primero.returncode)])[-1][:160])
                    return False
            return not parar.is_set()
        except (OSError, ValueError, BrokenPipeError):
            return False
        finally:
            for p in procesos:
                if p.poll() is None:
                    p.terminate()
            self.hablando.clear()
