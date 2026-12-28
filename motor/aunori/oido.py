# SPDX-License-Identifier: GPL-3.0-or-later
"""El oído del asistente (13 §10.1): voz → texto, en el equipo. El audio nunca sale.

- Graba del micrófono con PipeWire (`pw-record`), 16 kHz, mono.
- Un detector de voz por energía corta la escucha tras una pausa, y la descarta si nadie habló.
- Transcribe con Parakeet (parakeet.py), con whisper-cpp (`whisper-cli`) o con openai-whisper,
  que corre aparte, en un proceso que se queda con el modelo cargado y se cierra tras un rato sin uso.
- Descarta las frases fantasma que Whisper inventa con silencio o ruido.
"""

from __future__ import annotations

import array
import difflib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import wave
from collections import deque
from pathlib import Path
from typing import Any, Callable

from . import entornos, idioma, lenguas, parakeet
from .base import carpetas_xdg, con_corriente, xdg_dir

FRECUENCIA = 16000
MUESTRAS_CUADRO = 480            # 30 ms
BYTES_CUADRO = MUESTRAS_CUADRO * 2
SEG_CUADRO = MUESTRAS_CUADRO / FRECUENCIA

FANTASMAS_FABRICA = [
    "gracias por ver el video", "gracias por ver", "gracias por su atencion", "gracias", "suscribete",
    "suscribete al canal", "subtitulos realizados por la comunidad de amara org", "subtitulos por la comunidad de amara org",
    "subtitulado por", "subtitulos realizados por", "musica", "aplausos", "risas", "thank you for watching",
    "thanks for watching", "you", "silencio", "hasta la proxima", "nos vemos en el proximo video",
]


def modelos_dir() -> Path:
    return xdg_dir("XDG_DATA_HOME", ".local/share") / "aunori" / "asistente" / "modelos"


# ── El detector de voz ───────────────────────────────────────────────────────────────────

def rms(cuadro: bytes) -> float:
    """Qué tan fuerte suena. Sin el desfase constante de algunos micrófonos internos: no es sonido, y contarlo
    como ruido de fondo pedía una voz casi tres veces más fuerte (medido el 22 de diciembre de 2026)."""
    a = array.array("h")
    a.frombytes(cuadro[: len(cuadro) - len(cuadro) % 2])
    if not a:
        return 0.0
    media = sum(a) / len(a)
    return math.sqrt(max(0.0, _CUADRADOS(a, a) / len(a) - media * media))


_CUADRADOS = getattr(math, "sumprod", lambda a, b: sum(x * y for x, y in zip(a, b)))     # de Python 3.12 en adelante


def viveza(e: float, umbral: float) -> float:
    """De 0 a 1, para dibujarla: en escala de oído, así una voz bajita también se ve moverse y el ruido no."""
    return min(1.0, max(0.0, math.log2(max(e, 1.0) / (0.8 * max(umbral, 1.0))) / 4))


class Umbral:
    """Qué tan fuerte debe sonar algo para ser voz, según lo que se va oyendo.

    El ruido de fondo es lo más bajo de los últimos 4 s (entre sílabas siempre hay huecos, así que sirve
    aunque se empiece a hablar de inmediato); hay voz al triplicarlo. Ya hablando, lo que suena mucho más
    bajo que la persona (otra gente al fondo) cuenta como silencio. El cero exacto no es ruido: es un
    micrófono que aún no entrega."""

    def __init__(self, minimo: float):
        self.minimo = minimo
        self.ultimos: deque[float] = deque(maxlen=int(4 / SEG_CUADRO))
        self.medidos = 0
        self.fuerte = 0.0          # qué tan fuerte habla la persona

    def agregar(self, e: float) -> bool:
        """Suma un cuadro; False mientras aún se mide el fondo (0,25 s)."""
        if e > 0:
            self.ultimos.append(e)
        self.medidos += 1
        return self.medidos > 8

    @property
    def piso(self) -> float:
        return sorted(self.ultimos)[len(self.ultimos) // 10] if self.ultimos else 0.0

    @property
    def valor(self) -> float:
        return max(self.piso * 3.0, self.minimo, self.fuerte * 0.15)

    def es_voz(self, e: float) -> bool:
        alto = e > self.valor
        if alto:
            self.fuerte = max(e * 0.9, self.fuerte * 0.98)
        return alto


UMBRAL_MINIMO = 110.0       # por debajo, ni una voz bajita


class Detector:
    """Decide, cuadro a cuadro (30 ms), si ya empezó a hablar y si ya terminó.

    Hay voz cuando 3 cuadros seguidos pasan el umbral; termina tras «pausa» segundos de silencio.
    Si en «espera» segundos nadie habló, termina sin voz. Durante los primeros «sordo» segundos no
    decide nada: es lo que dura la nota que avisa que ya escucha."""

    def __init__(self, pausa: float = 0.9, espera: float = 6.0, maximo: float = 30.0, minimo_umbral: float = UMBRAL_MINIMO,
                 sordo: float = 0.0):
        self.pausa, self.espera, self.maximo, self.sordo = pausa, espera, maximo, sordo
        self.oye = Umbral(minimo_umbral)
        self.seguidos = 0
        self.silencio = 0
        self.cuadros = 0
        self.ultima_voz = 0    # el cuadro en que sonó por última vez: si cambia, siguió hablando
        self.hablo = False
        self.terminado = False
        self.nivel = 0.0       # 0–1, para que el orbe se mueva con la voz
        self._medias = (-1, 0.0)    # tras qué voz se quedó a media frase, y cuánto esperarla

    @property
    def umbral(self) -> float:
        return self.oye.valor

    @property
    def cierre(self) -> float:
        """De 0 a 1, cuánto lleva la pausa que termina la escucha: para que se vea venir (13 §10.10)."""
        callado = self.silencio * SEG_CUADRO - 0.25          # entre palabras siempre hay huecos cortos
        return min(1.0, max(0.0, callado / max(0.1, self.pausa_ahora - 0.25))) if self.hablo else 0.0

    @property
    def pausa_ahora(self) -> float:
        """La pausa que termina la escucha; más larga si la frase quedó a medias («pon música de…», 13 §10.11)."""
        return max(self.pausa, self._medias[1]) if self._medias[0] == self.ultima_voz else self.pausa

    def a_medias(self, marca: int, segundos: float) -> None:
        """Lo que dijo hasta esa voz quedó a medias: se le espera más, solo en ese silencio."""
        self._medias = (marca, segundos)

    def tapar(self, segundos: float) -> None:
        """No decide nada en estos segundos (suena una nota), salvo que la persona ya esté hablando."""
        if not self.hablo:
            self.sordo = self.cuadros * SEG_CUADRO + segundos

    def esperar_mas(self, segundos: float) -> None:
        """La espera empieza de nuevo desde ahora."""
        self.espera = self.cuadros * SEG_CUADRO + segundos
        self.maximo = max(self.maximo, self.espera)

    def cuadro(self, datos: bytes) -> bool:
        """Agrega un cuadro; devuelve True cuando la escucha debe terminar."""
        self.cuadros += 1
        if self.cuadros * SEG_CUADRO <= self.sordo:
            return False
        e = rms(datos)
        midiendo = not self.oye.agregar(e)
        self.nivel = viveza(e, self.umbral)
        if midiendo:
            return False
        if self.oye.es_voz(e):
            self.seguidos += 1
            self.silencio = 0
            self.ultima_voz = self.cuadros
            if self.seguidos >= 3:
                self.hablo = True
        else:
            self.seguidos = 0
            self.silencio += 1
        t = self.cuadros * SEG_CUADRO
        if self.hablo and self.silencio * SEG_CUADRO >= self.pausa_ahora:
            self.terminado = True
        elif not self.hablo and t >= self.espera:
            self.terminado = True
        elif t >= self.maximo:
            self.terminado = True
        return self.terminado


class Encima(Detector):
    """¿Le hablan encima? (13 §10.9) Oye mientras suena la voz del asistente y, cuando es la persona quien
    habla, avisa con «al_hablar» y sigue como un Detector normal hasta que termine su frase.

    Para no confundirse con su propio eco compara lo que oye con lo que está sonando («salida», su nivel en
    un momento dado): si ambos suben y bajan igual, con algún retraso, es eco, y así aprende qué tan fuerte
    llega. Voz de la persona es lo que pasa del ruido de fondo y del doble de ese eco."""

    RETRASOS = range(0, 14)         # cuadros (30 ms) que puede tardar en llegar lo que suena: hasta 0,4 s
    MEMORIA = 100                   # cuadros con los que se compara: 3 s
    APRENDE = 30                    # cuadros sonando antes de decidir, si aún no se sabe cuánto eco hay
    IGUAL, DISTINTO = 0.75, 0.5     # desde qué parecido es eco, y hasta cuál seguro que no
    SUENA = 150.0                   # por debajo, no está sonando nada
    MARGEN = 1.5                    # cuánto más fuerte que su eco debe sonar la persona
    SEGUIDOS, DE = 8, 12            # cuadros con voz, de los últimos, para callarse: 0,24 s

    def __init__(self, salida: Callable[[float], float], al_hablar: Callable[[], None], eco: float | None = None, **kw: Any):
        super().__init__(**kw)
        self.salida, self.al_hablar, self.eco = salida, al_hablar, eco
        self.fondo = Umbral(self.oye.minimo)
        self.oido: deque[float] = deque(maxlen=self.MEMORIA)
        self.sonado: deque[float] = deque(maxlen=self.MEMORIA + len(self.RETRASOS))
        self.altos: deque[bool] = deque(maxlen=self.DE)
        self.sonando = 0            # cuadros que lleva sonando
        self.fuertes = self.mudos = 0       # cuadros en que sonó fuerte, y en cuántos de esos no llegó nada
        self.retraso, self.parecido = 3, 1.0
        self.encima = False
        self.corte = 0              # bytes: dónde empieza lo que dijo la persona

    @staticmethod
    def _suave(v: list[float]) -> list[float]:
        """Cada cuadro con sus vecinos: así un retraso que no cae justo en un cuadro no lo cambia."""
        return [sum(v[max(0, i - 1):i + 2]) / len(v[max(0, i - 1):i + 2]) for i in range(len(v))]

    def _aprender(self) -> None:
        """Busca el retraso con el que lo oído más se parece a lo que suena; si es eco, qué tan fuerte llega."""
        n = len(self.oido)
        if self.sonando < self.APRENDE or n < 20:
            return                                      # con el puro arranque, cualquier cosa se parece
        e, s = self._suave(list(self.oido)), self._suave(list(self.sonado))
        n = max(20, min(n, len(s) - len(self.RETRASOS)))    # que quepan todos los retrasos
        e = e[-n:]
        me = sum(e) / n
        de = [x - me for x in e]
        ve = sum(x * x for x in de)
        mejor, suyo = 0.0, (0.0, self.retraso)
        for r in self.RETRASOS:
            fin = len(s) - r
            if fin < n:
                break
            y = s[fin - n:fin]
            my = sum(y) / n
            vy = sum((v - my) ** 2 for v in y)
            if vy <= 0 or ve <= 0:
                continue
            cov = sum(a * (v - my) for a, v in zip(de, y))
            c = cov / math.sqrt(ve * vy)
            if c > mejor:
                mejor, suyo = c, (cov / vy, r)
        self.parecido = mejor
        if mejor >= self.IGUAL:
            self.eco, self.retraso = suyo

    def eco_sabido(self) -> float | None:
        """Lo aprendido, para la próxima respuesta: cuánto eco hay, 0 si no llega nada, o None si no se supo."""
        return self.eco

    def cuadro(self, datos: bytes) -> bool:
        if self.encima:
            return super().cuadro(datos)
        self.cuadros += 1
        e, s = rms(datos), self.salida(time.monotonic())
        self.oido.append(e)
        self.sonado.append(s)
        self.nivel = min(1.0, s / 6000)                 # el orbe sigue la voz que suena
        # lo que ahora puede estar llegando: lo que sonó hace «retraso», y la cola del cuarto
        llega = max(list(self.sonado)[-(self.retraso + 7):][:9])
        if llega > self.SUENA:
            self.sonando += 1
        else:
            self.fondo.agregar(e)
        if self.cuadros % 3 == 0 and (self.eco is None or sum(self.altos) < 3):
            self._aprender()
        limite = max(self.fondo.piso * 3.0, self.oye.minimo * 1.5)
        if llega > 3 * self.SUENA:
            self.fuertes, self.mudos = self.fuertes + 1, self.mudos + (e <= limite)
            if self.eco is None and self.mudos >= 20 and self.mudos > 0.7 * self.fuertes:
                self.eco = 0.0                          # suena y no llega nada: hay audífonos
        if self.eco is not None:
            limite = max(limite, self.MARGEN * self.eco * llega)
        elif llega > self.SUENA and (self.sonando < self.APRENDE + 6 or self.parecido > self.DISTINTO):
            limite = max(limite, 1.5 * llega)           # aún no se sabe si es eco: que suene más que ella
        self.altos.append(e > limite)
        if sum(self.altos) < self.SEGUIDOS:
            return False
        self.encima = True
        self.corte = max(0, self.cuadros - len(self.altos) - round(0.35 / SEG_CUADRO)) * BYTES_CUADRO
        self.al_hablar()
        # desde aquí, un detector normal que ya la oyó hablar; el ruido de fondo es el que había sin su voz
        self.hablo, self.seguidos, self.silencio = True, 3, 0
        self.maximo += self.cuadros * SEG_CUADRO
        self.ultima_voz = self.cuadros
        if self.fondo.ultimos:
            self.oye = self.fondo
        self.oye.medidos = 99
        self.nivel = viveza(e, self.umbral)
        return False


class Segmentador:
    """Para la palabra clave (13 §10.5): corta lo que se oye en trozos de voz, de hasta «maximo» s,
    separados por «pausa» s de silencio. Guarda un poco de antes (no se pierde la primera sílaba) y
    descarta lo que dura menos de «minimo» s (un golpe): un nombre corto dura poco más."""

    def __init__(self, pausa: float = 0.6, maximo: float = 6.0, minimo: float = 0.2, minimo_umbral: float = UMBRAL_MINIMO,
                 antes: float = 0.5):
        self.pausa, self.maximo, self.minimo, self.antes = pausa, maximo, minimo, antes
        self.n_antes = max(1, round(antes / SEG_CUADRO))
        self.oye = Umbral(minimo_umbral)
        self.previos: list[bytes] = []
        self.trozo: list[bytes] = []
        self.seguidos = self.silencio = self.con_voz = 0
        self.valio = False                          # ¿el trozo que va, o el que acaba de cerrar, trae voz de verdad?

    @property
    def umbral(self) -> float:
        return self.oye.valor

    def cuadro(self, datos: bytes) -> bytes | None:
        """Agrega un cuadro de 30 ms; devuelve el trozo de voz (pcm) cuando termina, si no None."""
        e = rms(datos)
        midiendo = not self.oye.agregar(e)
        if not self.trozo:
            self.previos = (self.previos + [datos])[-self.n_antes - 3:]
        if midiendo:
            return None
        if not self.trozo:
            self.oye.fuerte = 0.0                   # cada trozo mide a quien habla
        alto = self.oye.es_voz(e)
        if not self.trozo:
            self.seguidos = self.seguidos + 1 if alto else 0
            if self.seguidos >= 3:                  # empezó a hablar: el trozo arranca con lo de antes
                self.trozo, self.previos = list(self.previos), []
                self.silencio, self.con_voz = 0, self.seguidos
                self.valio = self.con_voz * SEG_CUADRO >= self.minimo
            return None
        self.trozo.append(datos)
        if alto:
            self.silencio, self.con_voz = 0, self.con_voz + 1
            self.valio = self.con_voz * SEG_CUADRO >= self.minimo
        else:
            self.silencio += 1
        dura = len(self.trozo) * SEG_CUADRO
        if self.silencio * SEG_CUADRO >= self.pausa or dura >= self.maximo:
            pcm, voz = b"".join(self.trozo), self.con_voz * SEG_CUADRO
            # la pausa que lo cerró es el «antes» del que sigue
            self.previos = self.trozo[len(self.trozo) - self.silencio:][-self.n_antes - 3:]
            self.trozo, self.seguidos, self.silencio, self.con_voz = [], 0, 0, 0
            return pcm if voz >= self.minimo else None
        return None


# ── Grabar ───────────────────────────────────────────────────────────────────────────────

class SinMicrofono(RuntimeError):
    """pw-record se cerró sin entregar audio: no hay una entrada disponible (13 §10.1)."""

    def __init__(self, motivo: str = "") -> None:
        super().__init__(motivo or idioma.t("No hay un micrófono disponible: conecta uno o revisa Ajustes › Sonido."))


def entrada_sin_anunciar(foto: list[dict[str, Any]] | None = None) -> str:
    """El nombre de la entrada que hay que pedir a mano, o «» si la de siempre sirve (13 §10.1).

    En algunas portátiles la clavija avisa que hay audífonos, pero no que traen micrófono, y WirePlumber
    descarta esa entrada. Solo se usa si no hay ninguna otra y hay audífonos en ese mismo dispositivo."""
    if foto is None:
        if os.environ.get("AUNORI_SIN_SISTEMA") == "1" or not shutil.which("pw-dump"):
            return ""
        try:
            foto = json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=2).stdout or "[]")
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return ""
    rutas: dict[Any, list[dict[str, Any]]] = {}
    entradas: list[tuple[str, Any]] = []
    for o in foto or []:
        i = o.get("info") or {}
        p = i.get("props") or {}
        if p.get("media.class") == "Audio/Device":
            rutas[o.get("id")] = (i.get("params") or {}).get("EnumRoute") or []
        elif str(p.get("media.class", "")).startswith("Audio/Source"):
            entradas.append((p.get("node.name", ""), p.get("device.id")))
    respaldo = ""
    for nombre, disp in entradas:
        de_entrada = [r for r in rutas.get(disp, []) if r.get("direction") == "Input"]
        if not de_entrada or any(r.get("available") != "no" for r in de_entrada):
            return ""                                # hay una disponible: que elija el sistema
        if not respaldo and any(r.get("direction") == "Output" and r.get("available") == "yes"
                                and {"headphones", "headset"} & {str(x) for x in r.get("info") or []}
                                for r in rutas.get(disp, [])):
            respaldo = nombre
    return respaldo


def abrir_microfono(que: str = "", destino: str | None = None, uso: str = "") -> subprocess.Popen[bytes]:
    """pw-record a 16 kHz mono; con nombre, para que el indicador de micrófono de la barra diga quién escucha.
    «uso»: «nombre» si solo espera que lo llamen, para que la barra no lo confunda con alguien grabando.
    `--raw`: sin él, por la salida estándar llega en formato .snd, con los bytes al revés."""
    destino = entrada_sin_anunciar() if destino is None else destino
    props = {"application.name": idioma.t("Asistente"), "media.name": que or idioma.t("Escuchando"), **({"aunori.uso": uso} if uso else {})}
    return subprocess.Popen(["pw-record", "--raw", *(["--target", destino] if destino else []), "--rate", str(FRECUENCIA), "--channels", "1", "--format", "s16",
                             "-P", json.dumps(props, ensure_ascii=False), "-"],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


CEROS_MAXIMO = int(2.5 / SEG_CUADRO)
VIVO = 0.3                       # segundos entre una mirada y otra a lo que se va diciendo
VIVO_MAXIMO = 0.7                # si una frase tarda más que esto, no alcanza para mostrarla en vivo
CADA_NIVEL = 0.045               # segundos entre un nivel y otro: unas 20 veces por segundo, para que la onda siga la voz
CALLO = 0.36                     # segundos de silencio para empezar a transcribir sin esperar toda la pausa


def grabar(parar: threading.Event, detector: Detector | None, al_nivel: Callable[[float], None] | None = None,
           entrada: Callable[[], Any] | None = None, al_abrir: Callable[[], None] | None = None,
           al_tardar: Callable[[], None] | None = None,
           al_callar: Callable[[bytes], None] | None = None, al_seguir: Callable[[bytes], None] | None = None, viene: "Viene | None" = None) -> tuple[bytes, bool]:
    """Graba hasta que «parar» se active o el detector diga que terminó. Devuelve (pcm, hubo_voz).
    «al_abrir» avisa cuando llega audio de verdad: un micrófono Bluetooth entrega ceros cerca de un segundo
    mientras cambia de modo; eso no se cuenta, y si pasa de 0,3 s se avisa con «al_tardar».
    «al_callar» recibe lo grabado a los CALLO segundos de silencio, para ir adelantando la transcripción.
    «al_seguir» recibe lo que va mientras la persona habla, cada VIVO segundos, para mostrarlo.
    «entrada» abre otra fuente de audio (para las pruebas); si no, `pw-record`.
    «viene»: el micrófono ya estaba abierto (dijo su nombre, 13 §10.5); se sigue de ahí, sin cortar, y al
    final se cierra. Lo que ya se oyó, el detector ya lo vio."""
    proc, destino = None, ""
    if viene is not None:
        proc, fuente = viene.proc, viene.fuente
    elif entrada is None:
        if not shutil.which("pw-record"):
            raise RuntimeError(idioma.t("Falta {herramienta} en el equipo.", herramienta="pw-record"))
        destino = entrada_sin_anunciar()
        proc = abrir_microfono(destino=destino)
        fuente = proc.stdout
    else:
        fuente = entrada()
    trozos: list[bytes] = list(viene.cuadros) if viene is not None else []
    resto = b""
    ultimo_nivel = 0.0
    abierto, ceros = viene is not None, 0
    callo = round(CALLO / SEG_CUADRO)
    visto = 0.0                                     # cuándo se avisó por última vez con «al_seguir»
    avisada = -1                                    # la última voz de la que ya se avisó con «al_callar»
    try:
        while not parar.is_set() and not (detector and detector.terminado):
            datos = fuente.read(BYTES_CUADRO)
            if not datos:
                break
            resto += datos
            while len(resto) >= BYTES_CUADRO:
                c, resto = resto[:BYTES_CUADRO], resto[BYTES_CUADRO:]
                if not abierto:
                    if ceros < CEROS_MAXIMO and not c.strip(b"\0"):
                        ceros += 1
                        if ceros == 10 and al_tardar:
                            al_tardar()
                        continue
                    abierto = True
                    if al_abrir:
                        al_abrir()
                trozos.append(c)
                if detector and detector.cuadro(c):
                    parar.set()
                    break
                if al_callar and detector and detector.hablo and detector.silencio >= callo and detector.ultima_voz != avisada:
                    avisada = detector.ultima_voz
                    al_callar(b"".join(trozos))
            if al_seguir and detector and detector.hablo and detector.silencio < callo and time.monotonic() - visto > VIVO and not parar.is_set():
                visto = time.monotonic()
                al_seguir(b"".join(trozos))
            if detector and al_nivel and time.monotonic() - ultimo_nivel > CADA_NIVEL:
                ultimo_nivel = time.monotonic()
                al_nivel(detector.nivel)
    finally:
        if proc:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
    if proc and not trozos and not ceros and not parar.is_set():   # se cerró solo, sin un solo cuadro
        raise SinMicrofono()
    if destino and detector and detector.terminado and not detector.hablo:
        raise SinMicrofono(idioma.t("No te oí por los audífonos: puede que no traigan micrófono."))
    pcm = b"".join(trozos)
    hablo = detector.hablo if detector else voz_en(pcm)
    return pcm, hablo


class Viene:
    """Una grabación que ya va: el micrófono abierto, lo que se lleva oído y hasta dónde se miró para reconocer
    el nombre. «mas»: en eso que se miró ya venía algo de la orden; «callado», los cuadros en silencio al final."""

    def __init__(self, cuadros: list[bytes], corte: int, proc: Any, fuente: Any, oye: Umbral, mas: bool = False, callado: int = 0):
        self.cuadros, self.corte, self.proc, self.fuente, self.oye = cuadros, corte, proc, fuente, oye
        self.mas, self.callado = mas, callado

    def cerrar(self) -> None:
        if self.proc:
            self.proc.terminate()


def voz_en(pcm: bytes) -> bool:
    """¿Hay voz en un audio ya grabado? (para la escucha mantenida, que no usa el detector para cortar)"""
    d = Detector(pausa=1e9, espera=1e9, maximo=1e9)
    for i in range(0, len(pcm) - BYTES_CUADRO + 1, BYTES_CUADRO):
        d.cuadro(pcm[i:i + BYTES_CUADRO])
    return d.hablo


def guardar_wav(pcm: bytes, ruta: Path) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FRECUENCIA)
        w.writeframes(pcm)
    os.chmod(ruta, 0o600)
    return ruta


def quitar_eco(texto: str, dicho: str) -> str:
    """Lo que dijo la persona, sin lo que el asistente estaba diciendo («dicho») y se coló (13 §10.9)."""
    from .asistente import plano            # aquí: asistente también usa este módulo
    palabras = texto.split()
    a, b = [plano(x) for x in palabras], plano(dicho).split()
    if len(a) < 3 or not b:
        return texto
    m = difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
    if m.size >= max(3, 0.7 * len(a)):
        return ""
    if m.size >= 3 and m.a <= 1:            # empezó por su eco: lo demás es de la persona
        return " ".join(palabras[m.a + m.size:])
    return texto


# ── Vocabulario y fantasmas ──────────────────────────────────────────────────────────────

def vocabulario(nombre: str = "Asistente", propias: list[str] | None = None) -> str:
    """Lo que Whisper debe escribir bien: Aunori, el asistente, palabras de órdenes comunes, las propias
    (oido.vocabulario), entornos, elementos y siglas. Va como «initial prompt»: lo inclina, no lo obliga."""
    palabras = ["Aunori", nombre]
    comunes = idioma.t("Abre la carpeta, sube el brillo, baja el volumen.") + " " + idioma.t("Pon música en Libre.")
    palabras += [str(x) for x in (propias or []) if str(x).strip()]
    try:
        from . import abrir                       # las apps que más se nombran, y los apodos y sitios propios
        palabras += abrir.nombres_comunes()
    except Exception:  # noqa: BLE001
        pass
    try:
        f = entornos.foto()
        palabras += [e["nombre"] for e in f["entornos"]["entornos"]]
        for x in f["elementos"]["elementos"]:
            palabras += [x["nombre"], x.get("sigla", "")]
    except Exception:  # noqa: BLE001 — sin datos, sin vocabulario
        pass
    palabras += [p.name for p in carpetas_xdg()]
    vistos: list[str] = []
    for p in palabras:
        if p and p not in vistos:
            vistos.append(p)
    return (", ".join(vistos[:2]) + ". " + comunes + " " + ", ".join(vistos[2:]))[:600].rstrip(" ,") + "."


def vocabulario_nombre(nombre: str) -> str:
    """Para reconocer solo el principio, su nombre: sin leer nada del disco, que ahí cada décima se nota."""
    return f"Aunori, {nombre}. " + idioma.t("Abre la carpeta, sube el brillo, baja el volumen.")


def _plano(s: str) -> str:
    import unicodedata
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^\w\s]", " ", s).split())


def es_fantasma(texto: str, propias: list[str] | None = None) -> bool:
    p = _plano(texto)
    if not p or len(p) < 2:
        return True
    return p in {_plano(f) for f in FANTASMAS_FABRICA + (propias or [])}


def limpiar(texto: str) -> str:
    t = " ".join(texto.replace("\n", " ").split())
    t = re.sub(r"^\[[^\]]*\]\s*|\s*\[[^\]]*\]$", "", t)   # [Música], [BLANK_AUDIO]
    return t.strip()


# ── Transcribir ──────────────────────────────────────────────────────────────────────────

def motor_disponible(preferido: str = "") -> str:
    """El motor de transcripción a usar: el elegido si está; si no, el primero que haya."""
    hay = motores()
    return preferido if preferido in hay else next(iter(hay), "")


def motores() -> list[str]:
    """Los que están instalados, en el orden en que se eligen solos."""
    return [m for m, esta in (("whisper-cpp", shutil.which("whisper-cli") is not None), ("openai-whisper", _hay_openai_whisper()),
                              ("parakeet", parakeet.hay())) if esta]


_PY_WHISPER: bool | None = None


def _hay_openai_whisper() -> bool:
    global _PY_WHISPER
    if _PY_WHISPER is None:
        r = subprocess.run(["python3", "-c", "import importlib.util as u, sys; sys.exit(0 if u.find_spec('whisper') else 1)"],
                           capture_output=True)
        _PY_WHISPER = r.returncode == 0
    return _PY_WHISPER


def modelo_cpp(modelo: str) -> Path:
    return modelos_dir() / f"ggml-{modelo}.bin"


MEMORIA_GRAFICA = 2500           # MB libres que hacen falta: el modelo «small» usa 1,6 GB


def grafica_libre(ya: bool = False) -> bool:
    """¿Se puede usar la NVIDIA sin estorbar? «ya»: el modelo está ahí, y su memoria no cuenta en contra."""
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1" or not shutil.which("nvidia-smi") or not con_corriente():
        return False
    from . import palabra
    if palabra.jugando():
        return False
    if ya:
        return True
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=4)
        return max((int(x) for x in r.stdout.split() if x.isdigit()), default=0) >= MEMORIA_GRAFICA
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False


def arreglar(texto: str, palabras: list[str]) -> str:
    """Las palabras propias, como se escriben: «Aún Ari» → «Aunori». Solo si suena casi igual y mide casi lo mismo:
    es peor cambiar una palabra bien dicha que dejar una mal escrita (13 §10.1)."""
    trozos = re.findall(r"\w+|\W+", texto)
    for buena in palabras:
        meta = _plano(buena).replace(" ", "")
        if len(meta) < 5:
            continue
        i = 0
        while i < len(trozos):
            for n in (5, 3, 1):                      # tres, dos o una palabra, con sus espacios
                v = trozos[i:i + n]
                if len(v) < n or not v[0][0].isalnum() or any(x.strip() for x in v[1::2]):
                    continue
                va = _plano("".join(v)).replace(" ", "")
                if abs(len(va) - len(meta)) <= 1 and difflib.SequenceMatcher(None, va, meta).ratio() >= 0.8:
                    trozos[i:i + n] = [buena]
                    break
            i += 1
    return "".join(trozos)


# lo que Parakeet escribe con ruido o un sonido muy corto. En inglés no: ahí alguien puede decirlo
FANTASMAS_PARAKEET = ["yeah", "mm", "mm-hmm", "mhm", "uh", "uh-huh", "um"]
PRISAS = (1.06, 0.94)                        # con Parakeet, a qué velocidades se intenta si salió en otro idioma
APARTE = ("openai-whisper", "parakeet")      # los que corren en un proceso que se queda con el modelo cargado
ATORADO = 120                                # s para una frase: si tarda más, el reconocedor se colgó
NOMBRES = {"whisper-cpp": "Whisper", "openai-whisper": "Whisper", "parakeet": "Parakeet"}
FALTA_PIEZA = r"([\w.+-]+\.so[\w.]*): cannot open shared"


class Transcriptor:
    """Convierte un WAV en texto. Con openai-whisper o Parakeet mantiene un proceso con el modelo cargado
    («siempre») o lo cierra tras «inactivo» segundos sin uso («al usar»)."""

    def __init__(self, aj: dict[str, Any], solo: bool = False):
        """«solo»: ese motor y ninguno más, para compararlos."""
        o = aj.get("oido") or {}
        self.solo = solo
        self.modelo = o.get("modelo", "small")
        self.elegido = self.motor = motor_disponible(o.get("motor", ""))
        if self.motor == "whisper-cpp" and not solo and not modelo_cpp(self.modelo).is_file():   # sin su modelo no sirve
            self.motor = next((m for m in motores() if m != self.motor), self.motor)
        self.no_arrancan: dict[str, str] = {}    # los que no arrancaron y por qué: mientras, sigue otro (13 §10.1)
        self.aceleracion = o.get("aceleracion", "auto")
        self.idiomas = lenguas.mios(aj)
        self.idioma = self.idiomas[0]            # el que se le dice a Whisper, que no adivina
        self.ajeno = ""                          # lo último que salió en otro idioma, y por eso no contó (13 §10.11)
        self.siempre = o.get("cargado", "al usar") == "siempre"
        self.inactivo = float(o.get("descargar_tras", 300))
        self.fantasmas = list(o.get("fantasmas") or [])
        self.propias = ["Aunori", str(aj.get("nombre") or ""), *(str(x) for x in o.get("vocabulario") or [])]
        self._proc: subprocess.Popen[str] | None = None
        self._disp = ""                          # con qué corre el que está abierto
        self._sin_cuda = False                   # la gráfica no pudo: no se intenta en cada frase
        self.falla = ""                          # por qué no arrancó el reconocedor, en corto; «» si arrancó (13 §10.5)
        self._ultimo = 0.0
        self._pedido = 0.0                       # desde cuándo espera el texto de una frase; 0 si no espera
        self.en_vivo = str(o.get("en_vivo", "auto"))
        self.tarda: dict[str, float] = {}        # lo que tardó la última frase, con cada dispositivo
        self._lock = threading.Lock()

    def listo(self) -> tuple[bool, str]:
        if not self.motor:
            return False, idioma.t("No hay con qué reconocer la voz: baja Parakeet en Ajustes › Asistente.")
        if self.motor == "whisper-cpp" and not modelo_cpp(self.modelo).is_file():
            return False, idioma.t("Falta el modelo de voz «{modelo}»: baja Parakeet en Ajustes › Asistente.", modelo=self.modelo)
        return True, ""

    def transcribir(self, wav: Path, vocab: str = "", corto: bool = False) -> str:
        """«corto»: solo el principio, para saber si es su nombre (13 §10.5); con whisper-cpp no hace falta."""
        ok, msg = self.listo()
        if not ok:
            raise RuntimeError(msg)
        with self._lock:
            ini = self._ultimo = time.monotonic()
            abierto = self.motor == "whisper-cpp" or self._vivo()
            while True:
                try:
                    texto = self._cpp(wav, vocab) if self.motor == "whisper-cpp" else self._py(wav, vocab, corto)
                    break
                except RuntimeError:
                    if not self.falla or not self._relevar():      # falló la frase, o no queda con qué
                        raise
                    abierto = False
            if abierto and not corto:                # cargar el modelo no cuenta
                self.tarda[self._disp] = time.monotonic() - ini
        texto, self.ajeno = limpiar(texto), ""
        if self.motor == "parakeet":                 # a Whisper se le pasan antes, como vocabulario
            texto = arreglar(self._en_su_idioma(texto, wav, corto), self.propias)
            if self.idioma != "en" and es_fantasma(texto, FANTASMAS_PARAKEET):
                return ""
        return "" if es_fantasma(texto, self.fantasmas) else texto

    def _en_su_idioma(self, texto: str, wav: Path, corto: bool) -> str:
        """Parakeet adivina el idioma entre 25. Si quedó en uno que la persona no habla, se intenta un poco más
        rápido y un poco más lento, que suele bastar; si no, no dijo nada que se entienda."""
        if corto or not lenguas.ajeno(texto, self.idiomas):
            return texto
        for prisa in PRISAS:
            with self._lock:
                try:
                    otro = limpiar(self._py(wav, "", prisa=prisa))
                except (RuntimeError, OSError, ValueError):
                    break
            if otro and not lenguas.ajeno(otro, self.idiomas):
                return otro
        self.ajeno = texto
        return ""

    def rapido(self) -> bool:
        """¿Se muestra lo que la persona dice mientras lo dice? En «auto», si el equipo alcanza (13 §10.1)."""
        if self.en_vivo != "auto":
            return self.en_vivo == "sí" and (self.motor not in APARTE or self._vivo())
        if self.motor in APARTE and not self._vivo():
            return False                             # aún carga: que no estorbe a la frase de verdad
        return self.tarda.get(self._disp, 0.0 if self._disp == "cuda" or self.motor in ("whisper-cpp", "parakeet") else 9.0) <= VIVO_MAXIMO

    def _cpp(self, wav: Path, vocab: str) -> str:
        cmd = ["-m", str(modelo_cpp(self.modelo)), "-f", str(wav), "-l", self.idioma, "-nt", "-np"]
        if vocab:
            cmd += ["--prompt", vocab]
        if self.dispositivo() == "cpu":
            cmd += ["-ng"]
        return self._corre_cpp(*cmd)

    def _corre_cpp(self, *args: str) -> str:
        """whisper-cpp no se queda abierto. Si no llega a arrancar, «falla» dice qué le falta."""
        try:
            r = subprocess.run(["whisper-cli", *args], capture_output=True, text=True, timeout=ATORADO)
        except FileNotFoundError as ex:
            self.falla = idioma.t("falta {pieza}", pieza="whisper-cli")
            raise RuntimeError(str(ex)) from ex
        except subprocess.TimeoutExpired as ex:
            raise RuntimeError(str(ex)) from ex
        falta = re.search(FALTA_PIEZA, r.stderr or "")
        self.falla = idioma.t("falta {pieza}", pieza=falta[1]) if falta else "whisper-cli" if r.returncode == 127 else ""
        if r.returncode != 0:
            raise RuntimeError((r.stderr or "").strip()[-300:] or f"whisper-cli: {r.returncode}")
        return r.stdout

    # Whisper procesa siempre 30 s, aunque la frase dure 2. «rapida» le da solo lo que dura la frase y un poco
    # más: la mitad del tiempo con el mismo texto (13 §10.1). Si sale dudosa devuelve None y va la normal.
    _TRABAJADOR = r"""
import json, sys, types, warnings, wave
warnings.filterwarnings("ignore")
import numpy as np, torch, whisper
modelo, disp = sys.argv[1], sys.argv[2]
if disp == "cpu":
    torch.set_num_threads(max(1, min(8, torch.get_num_threads())))   # más hilos no lo aceleran, y estorban a un juego
m = whisper.load_model(modelo, device=disp)
gpu = disp == "cuda"

def oir(self, x):
    gelu = torch.nn.functional.gelu
    x = gelu(self.conv2(gelu(self.conv1(x)))).permute(0, 2, 1)
    x = (x + self.positional_embedding[:x.shape[1]]).to(x.dtype)
    for b in self.blocks:
        x = b(x)
    return self.ln_post(x)
m.encoder.forward = types.MethodType(oir, m.encoder)

def rapida(p):
    with wave.open(p["wav"]) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    dura = len(a) / 16000
    if dura > 26 or not p["idioma"]:
        return None
    ventana = 6 if p["corto"] and dura < 5 else max(8, dura + 2)
    tope = 10 if p["corto"] else int(dura * 8 + 16)
    mel = whisper.log_mel_spectrogram(whisper.pad_or_trim(a, int(ventana * 16000)), m.dims.n_mels, device=m.device)
    r = whisper.decode(m, mel.half() if gpu else mel, whisper.DecodingOptions(
        language=p["idioma"], prompt=p["vocab"] or None, fp16=gpu, sample_len=tope, without_timestamps=p["corto"]))
    if r.no_speech_prob > 0.6 and r.avg_logprob < -1:
        return ""
    if p["corto"]:
        return r.text
    return None if r.compression_ratio > 2.4 or r.avg_logprob < -1 or len(r.tokens) >= tope else r.text

if gpu:                       # la primera vuelta en la gráfica tarda casi 1 s: que no le toque a la persona
    try:
        whisper.decode(m, whisper.log_mel_spectrogram(np.zeros(8 * 16000, np.float32), m.dims.n_mels, device=m.device).half(),
                       whisper.DecodingOptions(language="es", fp16=True, sample_len=8))
    except Exception:
        pass
print(json.dumps({"listo": True}), flush=True)
for linea in sys.stdin:
    p = json.loads(linea)
    try:
        t = rapida(p)
        if t is None:
            t = m.transcribe(p["wav"], language=p["idioma"], initial_prompt=p["vocab"] or None, fp16=gpu,
                             condition_on_previous_text=False, no_speech_threshold=0.6).get("text", "")
        print(json.dumps({"texto": t}), flush=True)
    except Exception as ex:
        print(json.dumps({"error": str(ex)[:300]}), flush=True)
"""

    def dispositivo(self) -> str:
        """«cpu», o la gráfica. En «auto»: con corriente, memoria libre y sin un juego enfrente (13 §10.1)."""
        if self.motor == "parakeet":
            return "cpu"
        if self.aceleracion != "auto":
            return "cpu" if self._sin_cuda else self.aceleracion
        if self.motor != "openai-whisper":       # whisper-cpp ya es rápido en el procesador
            return "cpu"
        return "cuda" if not self._sin_cuda and grafica_libre(ya=self._disp == "cuda" and self._vivo()) else "cpu"

    def _vivo(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def _arrancar(self, disp: str = "") -> None:
        if self._vivo() and disp in ("", self._disp):
            return
        disp = disp or self.dispositivo()
        if self._vivo():
            self.cerrar()
        try:
            self._abrir("cuda" if disp == "cuda" else "cpu")
        except RuntimeError:
            if disp != "cuda":
                raise
            self._abrir("cpu")                       # si tampoco puede, no era la gráfica: ahí lanza
            self._sin_cuda = True

    def _abrir(self, disp: str) -> None:
        env = dict(os.environ)
        if disp == "cpu":
            env["CUDA_VISIBLE_DEVICES"] = ""   # sin tocar la NVIDIA: en la portátil puede seguir dormida
        try:
            cmd = parakeet.orden() if self.motor == "parakeet" else ["python3", "-c", self._TRABAJADOR, self.modelo, disp]
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as ex:      # el entorno no se pudo rehacer (sin red, por ejemplo)
            self.falla = str(ex)[:90]
            raise RuntimeError(str(ex)) from ex
        with tempfile.TemporaryFile("w+", errors="replace") as quejas:
            self._proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                                          stdout=subprocess.PIPE, stderr=quejas, text=True, env=env)
            linea = self._proc.stdout.readline() if self._proc.stdout else ""
            if not linea:
                self._proc = None
                quejas.seek(0)                       # la causa: tras actualizar el sistema, a PyTorch puede faltarle una biblioteca
                causa = next((x.strip() for x in reversed(quejas.read()[-4000:].splitlines()) if x.strip()), "")[:200]
                falta = re.search(FALTA_PIEZA, causa)
                nueva = idioma.t("falta {pieza}", pieza=falta[1]) if falta else causa[:90] or self.motor
                if nueva != self.falla:              # se intenta cada tanto: se anota una vez
                    print(f"asistente: {self.motor} no arrancó: {causa}", file=sys.stderr, flush=True)
                self.falla = nueva
                raise RuntimeError(idioma.t("{motor} no pudo cargar su modelo.", motor=self.motor) + (f" {causa}" if causa else ""))
        self._disp, self.falla = disp, ""
        self._ultimo = time.monotonic()

    def _relevar(self) -> bool:
        """El que toca no arranca (tras actualizar el sistema puede faltarle una biblioteca): sigue otro de los
        instalados. Si no queda ninguno, se vuelve al elegido y se intenta desde el principio la próxima vez."""
        if self.solo:
            return False
        self.no_arrancan[self.motor] = self.falla
        otro = next((m for m in motores() if m not in self.no_arrancan
                     and (m != "whisper-cpp" or modelo_cpp(self.modelo).is_file())), "")
        if not otro:
            self.motor, self.falla = self.elegido, self.no_arrancan.get(self.elegido, self.falla)
            self.no_arrancan.clear()
            return False
        print(f"asistente: sigue {otro}", file=sys.stderr, flush=True)
        self.motor, self.falla, self._disp, self._sin_cuda = otro, "", "", False
        return True

    def relevo(self) -> str:
        """Lo que se le dice a la persona si no reconoce con el que eligió; «» si va con el suyo."""
        causa = self.no_arrancan.get(self.elegido, "")
        return idioma.t("{motor} no arranca ({causa}). Mientras, te entiendo con {otro}", motor=NOMBRES.get(self.elegido, self.elegido),
                        causa=causa, otro=NOMBRES.get(self.motor, self.motor)) if causa else ""

    def calentar(self) -> None:
        """Carga el modelo mientras la persona habla (tarda de uno a cuatro segundos)."""
        if not self.listo()[0] or self.motor not in APARTE and not self.falla:
            return
        disp = self.dispositivo()
        with self._lock:
            while True:
                try:
                    if self.motor in APARTE:
                        self._arrancar(disp)
                    elif self.falla:                 # whisper-cpp no carga nada: solo se mira si ya arranca
                        self._corre_cpp("-h")
                    return
                except (RuntimeError, OSError):
                    if not self.falla or not self._relevar():
                        return                   # al transcribir se intenta de nuevo y ahí se ve el error
                    disp = ""

    def _py(self, wav: Path, vocab: str, corto: bool = False, prisa: float = 1.0) -> str:
        self._arrancar()
        assert self._proc and self._proc.stdin and self._proc.stdout
        self._pedido = time.monotonic()
        try:
            self._proc.stdin.write(json.dumps({"wav": str(wav), "idioma": self.idioma, "vocab": vocab, "corto": corto, **({"prisa": prisa} if prisa != 1 else {})}) + "\n")
            self._proc.stdin.flush()
            d = json.loads(self._proc.stdout.readline() or "{}")
        finally:
            self._pedido = 0.0
        if "texto" not in d and self._disp == "cuda":   # la gráfica se llenó a media frase: con el procesador
            self._sin_cuda = True
            self._arrancar("cpu")
            return self._py(wav, vocab, corto, prisa)
        if "error" in d or "texto" not in d:
            raise RuntimeError(d.get("error") or self.motor)
        return d["texto"]

    def cuidar(self) -> None:
        """Cierra el proceso del modelo tras un rato sin uso, salvo que deba quedarse cargado. Si se quedó
        colgado con una frase, también: si no, nadie más podría hablar hasta reiniciar el servicio."""
        if self._proc and self._pedido and time.monotonic() - self._pedido > ATORADO:
            self.cerrar()
        elif self._proc and not self.siempre and time.monotonic() - self._ultimo > self.inactivo:
            self.cerrar()
        elif self._vivo() and self._disp == "cuda" and self.dispositivo() != "cuda":   # empezó un juego: la gráfica es suya
            with self._lock:
                self.cerrar()
            self.precargar()

    def precargar(self) -> None:
        if self.siempre:
            self.calentar()

    def cerrar(self) -> None:
        if self._proc:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=3)
            except (OSError, subprocess.TimeoutExpired):
                self._proc.kill()
            self._proc = None
