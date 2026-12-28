# SPDX-License-Identifier: GPL-3.0-or-later
"""El servicio del asistente (13 §10 y §11): escucha con la tecla, atiende y habla.

Corre como servicio de usuario (`aunori-asistente servicio`). Recibe órdenes por un socket en
$XDG_RUNTIME_DIR/aunori/asistente/socket (una línea JSON por orden) y publica lo que pasa en
estado.json, que lee el shell para el orbe y la tarjeta.

Tecla: un toque escucha hasta la pausa; mantenerla escucha mientras está pulsada (con una pausa larga
de respaldo, `oido.pausa_mantener`, por si el soltar no llega); otro toque termina antes. Mientras escucha, Esc cancela. Al confirmar, Enter dice que sí y Esc que no; nunca
se confirma solo con la voz. Mientras habla, el micrófono no escucha. Al terminar de responder vuelve a
escuchar un rato (`oido.seguir`), para seguir la conversación sin tecla ni nombre.

Terminar vale en cualquier momento (13 §10.2): el trabajo en curso queda «huérfano» y no puede publicar,
hablar ni hacer nada más; lo siguiente empieza limpio, sin esperarlo.
"""

from __future__ import annotations

import json
import os
import re
import signal
import socket
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from . import asistente, atencion, cerebros, dictado, idioma, lenguas, natural, oido, palabra, sonando, voz
from .base import escribir_atomico, interfaz, runtime_dir

MANTENER = 0.35        # segundos: soltar antes es un toque; después, era mantener
ESPERA_CONFIRMAR = 60
ESPERA_MICROFONO = 15  # la palabra clave sin micrófono: cada cuánto lo intenta de nuevo
ESPERA_OIDO = 30             # y para abrir el reconocedor que no arrancó
AGREGAR = 3            # veces que se puede agregar algo a una pregunta mientras piensa
VUELTAS = 20           # frases seguidas sin tecla ni nombre: un ruido de fondo no debe gastar la IA
SALIR_LLAMADA = 5.0    # lo que tarda un audífono Bluetooth en dejar el modo de llamada al soltar el micrófono
APRENDER_ESPERA = 25   # al aprender el nombre: segundos sin oír nada antes de dejarlo
OTRAS = 6              # veces que deja pasar algo que no era para él y sigue oyendo (13 §10.11)
LEJOS = 0.25           # lo que suena a menos de esta parte de la voz de la persona es alguien más, o la tele
ESPERA_LARGA = 25.0    # tras «espera» o «déjame pensar»: cuánto la aguarda, callado
NOTA = 0.45            # lo que dura la nota que avisa que escucha: no debe contar como voz


def carpeta() -> Path:
    d = runtime_dir() / "asistente"
    d.mkdir(parents=True, exist_ok=True)
    return d


def ruta_socket() -> Path:
    return carpeta() / "socket"


def ruta_estado() -> Path:
    return carpeta() / "estado.json"


def ruta_nivel() -> Path:
    """La voz, unas 20 veces por segundo, aparte del estado: así la onda la sigue sin releer lo demás (13 §10.10)."""
    return carpeta() / "nivel"


def teclas_hypr(modo: str) -> None:
    """Esc (y Enter al confirmar) solo mientras hacen falta (hypr/lua/07-atajos.lua)."""
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") or os.environ.get("AUNORI_SIN_SISTEMA") == "1":
        return
    try:
        subprocess.run(["hyprctl", "eval", f'AUNORI.atajos.asistente_teclas("{modo}")'], capture_output=True, timeout=3)
    except (OSError, subprocess.TimeoutExpired):
        pass


class Huerfano(Exception):
    """Este trabajo ya no es el actual: la persona cerró la conversación. No le queda nada por hacer."""


class Llamado:
    """¿Esta voz empieza con su nombre? Se pregunta mientras la persona sigue hablando (13 §10.5): al primer
    respiro o al segundo de voz, lo que llegue antes, y una vez más a los 1,9 s si aún no era."""
    RESPIRO, PRONTO, TARDE = 0.2, 1.0, 1.9

    def __init__(self, es_nombre):
        self.es_nombre = es_nombre
        self.cuadros: list[bytes] = []
        self.hilo: threading.Thread | None = None
        self.nuevo()

    def nuevo(self) -> None:
        self.cuadros, self.hilo, self.corte, self.si, self.callado = [], None, 0, "", 0

    def cuadro(self, seg: oido.Segmentador, datos: bytes) -> bool:
        """Un cuadro más, ya visto por el segmentador. True: es su nombre."""
        if self.cuadros:
            self.cuadros.append(datos)
        elif seg.trozo:
            self.cuadros = list(seg.trozo)
        else:
            return False
        if self.hilo:
            if self.hilo.is_alive():
                return False
            self.hilo = None
            if self.si:
                return True
        sigue = bool(seg.trozo)                              # vacío: ya se calló
        lleva = len(self.cuadros) * oido.SEG_CUADRO - seg.antes
        toca = not sigue or seg.silencio * oido.SEG_CUADRO >= self.RESPIRO or lleva >= (self.TARDE if self.corte else self.PRONTO)
        otra = not self.corte or (len(self.cuadros) - self.corte) * oido.SEG_CUADRO > 0.5 and self.corte * oido.SEG_CUADRO - seg.antes < self.TARDE - 0.1
        if toca and otra and seg.valio:
            self.corte, self.callado = len(self.cuadros), seg.silencio if sigue else round(seg.pausa / oido.SEG_CUADRO)
            habla = (self.corte - self.callado) * oido.SEG_CUADRO - seg.antes
            self.hilo = threading.Thread(target=self._mirar, args=(b"".join(self.cuadros), habla), daemon=True)
            self.hilo.start()
        elif not sigue:
            self.nuevo()                                     # no era: lo que siga es otra frase
        return False

    def esperar(self) -> bool:
        """El audio se acabó (en las pruebas): lo que falte por decidir se decide ya."""
        if self.hilo:
            self.hilo.join(timeout=60)
        return bool(self.si)

    def _mirar(self, pcm: bytes, habla: float) -> None:
        self.si = self.es_nombre(pcm, habla)


class Adelanto:
    """Transcribe en cuanto hay un silencio corto, sin esperar a que termine la pausa (13 §10.1). Si la
    persona siguió hablando, no sirve; si lo que dijo ya se entiende entero, termina la escucha ahí.
    «mirar» transcribe lo que va mientras sigue hablando, solo para que se vea: no decide nada."""

    def __init__(self, transcribir, det: oido.Detector, parar: threading.Event, completa=None, al_saber=None, rapido=None, medias=None):
        self.transcribir, self.det, self.parar, self.completa, self.al_saber = transcribir, det, parar, completa, al_saber
        self.rapido = rapido or (lambda: False)
        self.medias = medias                         # cuánto más esperar si lo que va quedó a media frase, o 0
        self.hilo: threading.Thread | None = None
        self.mirada: threading.Thread | None = None
        self.descansa = 0.0                          # hasta cuándo no volver a mirar
        self.turno = self.visto = 0                  # una mirada vieja nunca tapa a una más nueva
        self.va: list[str] = []                      # lo último que se mostró, y lo anterior
        self.candado = threading.Lock()
        self.marca = -1
        self.dicho = ""
        self.espera = b""

    def callar(self, pcm: bytes) -> None:
        if self.hilo and self.hilo.is_alive():
            self.espera = pcm                        # una a la vez: al terminar esa, sigue con esta
            return
        self.espera = b""
        self.marca, self.dicho = self.det.ultima_voz, ""
        self.hilo = threading.Thread(target=self._oir, args=(pcm, self.marca), daemon=True)
        self.hilo.start()

    def mirar(self, pcm: bytes) -> None:
        if not self.al_saber or time.monotonic() < self.descansa or not self.rapido() \
                or any(h and h.is_alive() for h in (self.hilo, self.mirada)):
            return
        self.turno += 1
        self.mirada = threading.Thread(target=self._mirar, args=(pcm, self.turno), daemon=True)
        self.mirada.start()

    def _mirar(self, pcm: bytes, turno: int) -> None:
        ini = time.monotonic()
        try:
            t = re.sub(r"[\s.…]+$", "", self.transcribir(pcm))   # aún no termina: el punto lo inventa Whisper
        except Exception:  # noqa: BLE001 — es solo para verlo
            t = ""
        self.descansa = time.monotonic() + max(0.1, time.monotonic() - ini)
        if t and not self.parar.is_set():
            # con las dos últimas: una palabra que baila una vez no apaga todo lo que ya estaba firme
            self._mostrar(t, turno, max((igual_hasta(x, t) for x in self.va), default=0))

    def _mostrar(self, t: str, turno: int, seguro: int) -> None:
        with self.candado:
            if turno < self.visto:
                return
            self.visto, self.va = turno, [t, *self.va[:1]]
            self.al_saber(t, seguro)

    def _oir(self, pcm: bytes, marca: int) -> None:
        try:
            self.turno += 1
            turno = self.turno
            self.dicho = self.transcribir(pcm)
            if self.espera and marca != self.det.ultima_voz:   # siguió hablando y ya se calló: eso es lo que vale
                pcm, self.espera = self.espera, b""
                marca = self.marca = self.det.ultima_voz
                self.dicho = ""
                self.turno += 1
                turno = self.turno
                self.dicho = self.transcribir(pcm)
            if self.dicho and self.al_saber and not self.parar.is_set():
                self._mostrar(self.dicho, turno, len(self.dicho))   # se ve lo que va entendiendo
            if self.dicho and self.completa and marca == self.det.ultima_voz and self.completa(self.dicho) \
                    and marca == self.det.ultima_voz:
                self.parar.set()
            elif self.dicho and self.medias:
                self.det.a_medias(marca, self.medias(self.dicho))
        except Exception:  # noqa: BLE001 — se transcribe al final, como siempre, y ahí se ve el error
            self.dicho = ""

    def texto(self) -> str:
        """Lo transcrito, si después nadie dijo nada más."""
        if not self.hilo or self.marca != self.det.ultima_voz:
            return ""
        self.hilo.join(timeout=60)
        return self.dicho


def igual_hasta(antes: str, ahora: str) -> int:
    """Cuántas letras de «ahora» ya estaban igual en «antes», por palabras completas: lo que ya no va a cambiar."""
    a, b = antes.split(), ahora.split()
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if asistente.plano(x) != asistente.plano(y)), min(len(a), len(b)))
    return len(" ".join(b[:n]))


class Mientras:
    """El micrófono mientras la IA piensa (13 §10.9): lo que la persona agregue se suma a lo que pidió, en
    vez de perderse. Se cierra antes de hacer algo: lo que se diga desde ahí ya es otra frase."""
    VECES = 3                                        # ruidos seguidos: a la tercera, ya no oye en esa pregunta

    def __init__(self, s: "Servicio", texto: str):
        self.s, self.texto, self.yo = s, texto, threading.current_thread()
        self.fin = s.parar_escucha                   # la misma que cierran la tecla y «terminar»
        self.dijo, self.hablando, self.cerrado = "", False, False
        self.hilo: threading.Thread | None = None

    def _va(self) -> bool:
        return not self.cerrado and self.yo not in self.s.huerfanos

    def _publicar(self, **cambios: Any) -> bool:
        with self.s.lock:
            if self._va():
                self.s.publicar(**cambios)
            return self._va()

    def empezar(self) -> None:
        """Al mandar la pregunta a la IA: una orden que no pasa por ella no abre el micrófono."""
        if self.hilo is None and self._va():
            self.fin.clear()
            self._publicar(oye=True)
            self.hilo = threading.Thread(target=self._oir, daemon=True)
            self.hilo.start()

    def sigue(self) -> bool | str:
        """Antes de preguntar y de cada paso. Si la persona está hablando, espera a que termine."""
        while self.hablando and self._va():
            time.sleep(0.03)
        return self.s._vivo() and ("mas" if self.dijo else True)

    def cerrar(self) -> str:
        """Ya no oye. Devuelve lo que la persona alcanzó a agregar."""
        while self.hablando and self._va():
            time.sleep(0.03)
        self.cerrado = True
        self.fin.set()
        if self.hilo:
            self.hilo.join(timeout=5)
        return self.dijo

    def _habla(self, det: oido.Encima) -> None:
        self.hablando = True
        if not self._publicar(estado="escuchando", modo="orden", sigue=True, abriendo=False, oyendo=True, oigo=True, cierre=0.0,
                              aviso="", texto=self.texto):
            return
        self.s.detector = det
        if self.s.anuncio:
            self.s.parar_voz.set()                   # «Miro tu pantalla»: la persona va primero
        self.s._sonar(voz.SIGUE)
        teclas_hypr("escuchar")

    def _oir(self) -> None:
        try:
            for _ in range(self.VECES):
                if not self._una():
                    return
                self.fin.clear()
                if not self._va():                   # se cerró justo ahora: esa señal no se borra
                    self.fin.set()
                    return
        except (RuntimeError, OSError) as ex:        # sin micrófono: contesta igual
            print(f"asistente: no oigo mientras pienso: {ex}", file=sys.stderr, flush=True)
        finally:
            self.s.t_escucho = time.monotonic()
            self.hablando = False

    def _una(self) -> bool:
        """Oye hasta que alguien hable y termine, o hasta cerrarse. True: fue un ruido, hay que seguir oyendo."""
        s, o = self.s, self.s.aj.get("oido") or {}
        det: oido.Encima = oido.Encima(s.voz.salida.nivel, lambda: self._habla(det), eco=s.eco, pausa=float(o.get("pausa", 0.7)),
                                       espera=1e9, maximo=float(o.get("maximo", 30.0)), minimo_umbral=s.cerca())
        crudo = s._transcriptor()

        def oir(pcm: bytes) -> str:
            return crudo(pcm[det.corte:]).strip()

        def ver(t: str, seguro: int) -> None:
            antes = self.texto.rstrip() + " "
            if s.estado["estado"] == "escuchando":
                self._publicar(texto=antes + t, seguro=len(antes) + seguro)
        ade = Adelanto(oir, det, self.fin, completa=asistente.es_completa, al_saber=ver, rapido=s.oido.rapido, medias=s.a_medias)
        pcm, _ = oido.grabar(self.fin, det, entrada=s.fuente_encima, al_callar=ade.callar, al_seguir=ade.mirar,
                             al_nivel=lambda n: det.encima and self._publicar(nivel=round(n, 2), cierre=round(det.cierre, 2)))
        if not det.encima or not self._va():
            return False
        s.detector = None
        s._sonar(voz.CIERRA, al_cerrar=True)
        self._publicar(estado="transcribiendo", oyendo=False)
        dijo = ade.texto() or oir(pcm)
        teclas_hypr("")
        repite = asistente.plano(dijo) in asistente.plano(self.texto)          # lo mismo otra vez: no agrega nada
        if not dijo or repite or asistente.coincide("asiente", dijo) or atencion.juzga(dijo, s.aj, True, True) in ("ignora", "nombre"):
            self._publicar(estado="pensando", texto=self.texto, oye=True)
            self.hablando = False
            return True
        self.dijo = dijo
        self.hablando = False
        if self._va():
            cerebros.cancelar()                      # lo que contestaría ya no es lo que se pide
        return False


class Servicio:
    def __init__(self, fuente_audio=None, fuente_vigilia=None, fuente_encima=None):
        self.aj = asistente.ajustes()
        self.fuente_encima = fuente_encima     # para las pruebas: lo que se oye mientras habla
        self.fuente_vigilia = fuente_vigilia   # para las pruebas: lo que «oye» la palabra clave
        self.parar_vigilia = threading.Event()
        self.vigilia: threading.Thread | None = None
        self.oido = oido.Transcriptor(self.aj)
        self.voz = voz.Voz(self.aj)
        self.fuente_audio = fuente_audio       # para las pruebas: otra fuente en vez del micrófono
        self.lock = threading.RLock()
        self.parar_escucha = threading.Event()
        self.parar_voz = threading.Event()
        self.cancelado = False
        self.trabajo: threading.Thread | None = None
        self.huerfanos: set[threading.Thread] = set()
        self.t_abajo = 0.0
        self.mantenida = False
        self.soltada = True
        self.detector: oido.Detector | None = None
        self.confirmacion: dict[str, Any] | None = None
        self.escritor: dictado.Escritor | None = None
        self.pausados: list[str] = []          # lo que sonaba y se pausó para escuchar o hablar
        self.callada = False                   # la última respuesta fue una orden cumplida: no se dijo
        self.t_escucho = -1e9                  # cuándo se soltó el micrófono por última vez
        self.mientras: Mientras | None = None  # lo que oye mientras la IA piensa (13 §10.9)
        self.anuncio: threading.Thread | None = None       # «Miro tu pantalla», mientras la IA la ve (13 §5.5)
        self.escrita = False                   # se le escribió: contesta en la tarjeta, sin voz ni micrófono (13 §11.1)
        self.siguiente = ""                    # lo que la persona dijo encima, o en vez de «sí» o «no»: se atiende enseguida
        self.eco: float | None = None          # cuánto de su voz llega al micrófono (13 §10.9)
        self.sordo = False                     # el micrófono falló mientras hablaba: esa vez, sin oír
        self.fuerte = self.fuerte_oida = 0.0   # qué tan fuerte habla la persona, y lo último que se oyó (13 §10.11)
        self.seguida = False                   # la frase que va siguió la conversación, sin tecla ni nombre
        self.antes = ""                        # la frase de la respuesta que estaba a la vista, por si lo que sigue no era con él
        self.callo = False                     # lo último no era para él: no contestó
        self._nivel = os.open(ruta_nivel(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        self.pausas_dichas: set[str] = set()   # por qué no escucha su nombre: cada causa se dice una vez
        self.sonadas: list[Any] = []           # para las pruebas: las señales que habrían sonado
        self.no_sale = -1e9                    # hasta cuándo no esperar a que la salida deje el modo de llamada
        self.estado: dict[str, Any] = {"estado": "reposo", "modo": "", "texto": "", "decir": "", "pasos": [],
                                       "nivel": 0.0, "pendiente": [], "aviso": "", "cerebro": "", "segundos": 0.0,
                                       "nombre": self.aj.get("nombre") or "Asistente", "voz": self.voz.activa(),
                                       "oido": self.oido.motor, "vez": 0, "sigue": False, "abriendo": False, "callada": False, "suelta": False, "pausa": "", "motivo": "", "oigo": False, "seguro": 0,
                                       "oye": False, "oyendo": False, "cierre": 0.0, "ventana": 0.0, "mirando": "", "vio": "", "guia": {}, "firme": False, "luz": self.aj.get("luz", True) is not False}
        cerebros.mantener(float(self.aj.get("cerebro_abierto") or 0))
        self.publicar()

    # ── estado ──
    def publicar(self, **cambios: Any) -> None:
        with self.lock:
            self._sigo()
            if "nivel" in cambios or "cierre" in cambios:
                n, c = (float(cambios.get(x, self.estado[x]) or 0) for x in ("nivel", "cierre"))
                os.pwrite(self._nivel, b"%.2f %.2f\n" % (n, c), 0)
                if cambios.keys() <= {"nivel", "cierre"}:       # lo demás sigue igual: no se escribe otra vez
                    self.estado.update(cambios)
                    return
            if "estado" in cambios:
                cambios.setdefault("ventana", 0.0)
                cambios.setdefault("suelta", False)      # vale una vez: si no, lo siguiente le quitaría el teclado a quien ya escribe otra cosa
            if cambios.get("estado") and cambios["estado"] != self.estado.get("estado"):
                cambios.setdefault("nivel", 0.0)
                cambios.setdefault("callada", False)
                cambios.setdefault("oye", False)
                cambios.setdefault("mirando", "")
                cambios.setdefault("oigo", False)
            if "texto" in cambios:
                cambios.setdefault("seguro", len(cambios["texto"]))
            self.estado.update(cambios)
            self.estado["hora"] = time.time()
            self.estado["relevo"] = getattr(self.oido, "relevo", str)()      # con qué oye si el elegido no arranca (13 §10.1)
            self.estado["vez"] = int(self.estado.get("vez", 0)) + (1 if "estado" in cambios else 0)
            escribir_atomico(ruta_estado(), json.dumps(self.estado, ensure_ascii=False), modo=0o600)

    def ocupado(self) -> bool:
        return self.trabajo is not None and self.trabajo.is_alive()

    def _vivo(self) -> bool:
        """¿El trabajo de este hilo sigue siendo el actual?"""
        return threading.current_thread() not in self.huerfanos

    def _sigo(self) -> None:
        if not self._vivo():
            raise Huerfano()

    # ── órdenes ──
    def orden(self, partes: list[str]) -> dict[str, Any]:
        if not partes:
            return {"ok": False, "mensaje": "orden vacía"}
        o, args = partes[0], partes[1:]
        if o == "tecla":
            return self.tecla(args[0] if args else "abajo", args[1] if len(args) > 1 else "orden")
        if o == "cancelar":
            return self.cancelar()
        if o == "terminar":
            return self.terminar()
        if o == "confirmar":
            return self.confirmar(bool(args) and args[0] in ("si", "sí", "yes"))
        if o == "nuevo":                            # conversación nueva: lo de antes no cuenta
            asistente.olvidar_hilo()
            return self.terminar()
        if o == "leer":                             # lo último que contestó, en voz alta
            if not self.estado["decir"] or not self.voz.activa():
                return {"ok": False, "mensaje": "nada que leer"}
            return self.empezar(lambda: self._decir(str(self.estado["decir"]), al_final="respuesta"))
        if o == "frase":
            return self.empezar(lambda: self._una(" ".join(args)))
        if o == "escrito":
            return self.escrito(" ".join(args).strip()[:4000])
        if o == "decir":
            return self.empezar(lambda: self._decir(" ".join(args)))
        if o == "decir-de":                         # lo que respondió otra IA (13 §10.6): con voz, o nada
            if len(args) < 2 or not self.voz.activa():
                return {"ok": False, "mensaje": "sin voz"}
            de, texto = args[0], " ".join(args[1:])[:2000]
            return self.empezar(lambda: (self.publicar(estado="respuesta", origen=de, texto="", decir=texto, pasos=[],
                                                       pendiente=[], aviso="", cerebro="", papel=""),
                                         self._decir(texto, al_final="respuesta")))
        if o == "terminado":                        # lo que se instaló o se quitó en su terminal (13 §5.11)
            texto = " ".join(args)[:400]
            if self.estado["estado"] not in ("reposo", "respuesta"):
                return {"ok": False, "mensaje": "ocupado"}
            self.publicar(texto="", pasos=[], pendiente=[], aviso="", cerebro="", origen="", papel="", vio="", decir=texto)
            return self.empezar(lambda: self.publicar(estado="respuesta", callada=True) if self._jugando() else self._decir(texto, al_final="respuesta"))
        if o == "aprender":                         # el nombre, con la voz de la persona (13 §10.5)
            if not natural.hay_nombre():
                return {"ok": False, "mensaje": idioma.t("Falta el modelo que compara la voz: «aunori-asistente aprender» lo baja.")}
            return self.empezar(self._aprender)
        if o == "estado":
            return {"ok": True, **self.estado}
        if o == "recargar":
            self.aj = asistente.ajustes()
            self.oido.cerrar()
            self.oido = oido.Transcriptor(self.aj)
            self.voz = voz.Voz(self.aj)
            cerebros.mantener(float(self.aj.get("cerebro_abierto") or 0))
            asistente.callado_en = ""
            self.publicar(nombre=self.aj.get("nombre") or "Asistente", voz=self.voz.activa(), oido=self.oido.motor,
                          luz=self.aj.get("luz", True) is not False)
            self.vigilar()
            return {"ok": True}
        return {"ok": False, "mensaje": f"orden desconocida: {o}"}

    def escrito(self, texto: str) -> dict[str, Any]:
        """Lo que se escribe en la tarjeta (13 §11.1). Vacío: se abrió el cuadro; deja de escuchar y lo dicho sigue a la vista."""
        with self.lock:
            e, c = self.estado["estado"], self.confirmacion
            if e == "confirmando" and c:
                self.escrita = True
                teclas_hypr("")                     # el Enter ya es del cuadro
                v = asistente.si_o_no(texto) if texto else None
                if v is not None and len(texto.split()) <= 3:
                    return self.confirmar(v)
                self.parar_voz.set()                # ya leyó la pregunta y va a escribir: ni la sigue diciendo ni escucha
                self.parar_escucha.set()
            if not texto:
                if e in ("escuchando", "transcribiendo", "aprendiendo"):
                    self._soltar()
                    teclas_hypr("")
                    self.publicar(estado="respuesta" if self.estado["decir"] else "reposo", sigue=False, abriendo=False, aviso="", van=0, de=0)
                    self._seguir_medios()
                return {"ok": True}
            if self.ocupado():
                self._soltar()
                teclas_hypr("")
                self._seguir_medios()
            self.publicar(modo="orden")
            return self.empezar(lambda: self._una(texto, escrita=True))

    def empezar(self, fn) -> dict[str, Any]:
        with self.lock:
            if self.ocupado():
                return {"ok": False, "mensaje": "ocupado"}
            self.escrita = False
            self.trabajo = threading.Thread(target=self._proteger, args=(fn,), daemon=True)
            self.trabajo.start()
        return {"ok": True}

    def _proteger(self, fn) -> None:
        yo = threading.current_thread()
        try:
            fn()
        except (Huerfano, asistente.Abandonada):
            pass
        except Exception as ex:  # noqa: BLE001 — el servicio sigue; el error se ve en la tarjeta
            if self._vivo():
                self.publicar(estado="reposo", aviso=str(ex)[:300], sigue=False, abriendo=False)
                print(f"asistente: {ex!r}", file=sys.stderr, flush=True)
        finally:
            with self.lock:
                mio = self._vivo()
                self.huerfanos.discard(yo)
                if mio:
                    teclas_hypr("")
            if mio:
                self._seguir_medios()

    def tecla(self, accion: str, modo: str) -> dict[str, Any]:
        e = self.estado["estado"]
        if accion == "arriba":
            self.soltada = True
            if e == "escuchando" and (self.mantenida or time.monotonic() - self.t_abajo >= MANTENER):
                self.mantenida = True
                self.parar_escucha.set()           # se mantuvo: al soltar, termina
            return {"ok": True}
        if e == "hablando":
            self.parar_voz.set()                    # la tecla calla la voz y escucha
            if self.trabajo:
                self.trabajo.join(timeout=2)
        elif e == "escuchando" and self.estado.get("sigue") and not (self.detector and self.detector.hablo):
            if modo != "dictado":                   # la conversación seguía: es un toque normal, con toda la espera
                self.t_abajo, self.mantenida, self.soltada = time.monotonic(), False, False
                if self.detector:
                    self.detector.esperar_mas(float((self.aj.get("oido") or {}).get("espera", 6.0)))
                threading.Timer(MANTENER, self._si_mantiene).start()
                return {"ok": True}
            self.cancelado = True
            self.parar_escucha.set()
            if self.trabajo:
                self.trabajo.join(timeout=3)
        elif e == "escuchando":
            self.parar_escucha.set()                # otro toque: termina ya
            return {"ok": True}
        elif e == "confirmando":
            return {"ok": False, "mensaje": "confirmando"}
        elif e == "pensando" and self.ocupado():    # otra cosa: esa pregunta se deja y se escucha la nueva
            self._soltar()
        elif self.ocupado():
            return {"ok": False, "mensaje": "ocupado"}
        listo, msg = self.oido.listo() if self.fuente_audio is None else (True, "")
        if not listo:
            self.publicar(estado="reposo", aviso=msg)
            _avisar(msg)
            return {"ok": False, "mensaje": msg}
        self.t_abajo = time.monotonic()
        self.mantenida = False
        self.soltada = False
        self.cancelado = False
        self.parar_escucha.clear()
        threading.Timer(MANTENER, self._si_mantiene).start()
        if modo == "dictado":
            d = self.aj.get("dictado") or {}
            self.escritor = dictado.Escritor(dictado.ventana_activa(), d.get("terminales"), d.get("signos_hablados", True) is not False)
            if self.escritor.juego:                 # 13 §7.5: nunca se toca la entrada de un juego
                msg = idioma.t("El dictado no escribe en un juego.")
                self.publicar(estado="reposo", modo="dictado", aviso=msg)
                return {"ok": False, "mensaje": msg}
        return self.empezar(lambda: self._escuchar(modo))

    def _si_mantiene(self) -> None:
        """A los MANTENER segundos con la tecla aún abajo: escucha hasta soltarla, no hasta la pausa."""
        if not self.soltada and self.estado["estado"] in ("reposo", "escuchando"):
            self.mantenida = True
            self._alargar()

    def _alargar(self) -> None:
        d = self.detector
        if d and self.mantenida:
            o = self.aj.get("oido") or {}
            d.pausa = max(d.pausa, float(o.get("pausa_mantener", 3.0)))
            d.espera = d.maximo

    def cancelar(self) -> dict[str, Any]:
        """Esc: al confirmar es «no»; en lo demás, terminar."""
        if self.estado["estado"] == "confirmando" and self.confirmacion:
            return self.confirmar(False)
        return self.terminar()

    def _soltar(self) -> None:
        """Deja el trabajo en curso: calla, deja de escuchar, corta la pregunta y no hace lo que faltaba."""
        with self.lock:
            t, c = self.trabajo, self.confirmacion
            self.huerfanos = {h for h in self.huerfanos if h.is_alive()}
            if t is not None and t.is_alive() and t is not threading.current_thread():
                self.huerfanos.add(t)
            self.trabajo = None
            self.cancelado = True
            self.parar_escucha.set()
            self.parar_voz.set()
            self.parar_escucha, self.parar_voz = threading.Event(), threading.Event()   # lo que sigue, con las suyas
            self.confirmacion = self.detector = None
        if c:
            c["respuesta"] = False
            c["evento"].set()
        cerebros.cancelar()

    def terminar(self) -> dict[str, Any]:
        """Cerrar es cerrar (13 §2, regla 10): vale en cualquier estado, y al momento."""
        self._soltar()
        teclas_hypr("")
        self.publicar(estado="reposo", texto="", decir="", pasos=[], pendiente=[], aviso="", cerebro="", origen="", papel="", guia={},
                      sigue=False, abriendo=False, van=0, de=0)
        self._seguir_medios()
        return {"ok": True}

    def confirmar(self, si: bool) -> dict[str, Any]:
        c = self.confirmacion
        if not c:
            return {"ok": False, "mensaje": "no hay nada que confirmar"}
        c["respuesta"] = si
        c["evento"].set()
        self.parar_voz.set()                        # si aún lo estaba preguntando, ya no hace falta
        self.parar_escucha.set()
        return {"ok": True}

    # ── señales (13 §10.10) ──
    def _sonar(self, nota: Any, al_cerrar: bool = False) -> bool:
        """Una nota que dice qué hace. Con un juego enfrente, solo la de empezar a escuchar."""
        cuales = str((self.aj.get("voz") or {}).get("senales") or "todas")
        if cuales == "no" or al_cerrar and (cuales != "todas" or self._jugando()):
            return False
        if self.fuente_audio is not None or os.environ.get("AUNORI_SIN_SISTEMA") == "1":
            self.sonadas.append(nota)
            return False
        voz.campanita(nota)
        return True

    # ── lo que suena (13 §10.2) ──
    def _pausar_medios(self) -> None:
        self._sigo()
        if (self.aj.get("oido") or {}).get("pausar_medios", True) is not False:
            self.pausados += [q for q in sonando.pausar() if q not in self.pausados]

    def _seguir_medios(self) -> None:
        quienes, self.pausados = self.pausados, []
        sonando.reanudar(quienes)

    def _antes_de_hacer(self, paso: dict[str, Any], probando: bool = False) -> None:
        """«Pausa el video» debe encontrar el video como la persona lo tenía, no ya pausado por escuchar."""
        if not probando:
            self._ya_no_oye()
        argv = paso.get("argv", [])[:2] if paso.get("tipo") == "aunori" else []
        if not self.pausados or argv[:1] != ["musica"] and argv != ["sonido", "medios"]:
            return
        if argv == ["musica", "poner"]:             # lo que sonaba no vuelve: lo reemplaza lo nuevo
            if not probando:
                self.pausados = []
            return
        self._seguir_medios()
        time.sleep(0.2)                             # que el reproductor alcance a decir que ya suena

    def _ya_no_oye(self) -> None:
        """Va a hacer algo o a pedir permiso: lo que se agregó justo antes todavía cuenta (13 §10.9)."""
        if self.mientras and not self.mientras.cerrado and self.mientras.cerrar():
            raise asistente.Abandonada("mas")

    def _al_mirar(self, que: str, dicho: str) -> None:
        """Va a mirar la pantalla, o a leer un archivo: se ve, suena y se dice, antes de que lo haga (13 §5.5)."""
        if self.mientras and self.mientras.hablando:
            return                                  # está agregando algo: se volverá a preguntar
        self.publicar(estado="pensando", mirando=que, pendiente=[], oye=self.estado.get("oye", False))
        if not dicho:
            return
        if self.fuente_audio is None and os.environ.get("AUNORI_SIN_SISTEMA") != "1":
            voz.campanita(voz.CAMARA)               # también escribiendo: mirar la pantalla siempre se oye
        if self.voz.activa() and not self._jugando() and not self._callado():
            self._pausar_medios()

            def decir() -> None:
                self._esperar_salida()
                self.voz.hablar(dicho, self.parar_voz)
            self.anuncio = threading.Thread(target=decir, daemon=True)
            self.anuncio.start()                    # lo dice mientras la IA ya la está viendo

    def _fin_del_anuncio(self) -> None:
        a, self.anuncio = self.anuncio, None
        if a:
            a.join(timeout=8)

    # ── el trabajo ──
    def _escuchar(self, modo: str, nota: Any = None, viene: oido.Viene | None = None) -> None:
        if modo == "dictado":
            texto = self._oir(modo, nota=nota, viene=viene)
            if texto is not None:
                self._dictar(texto)
            return
        texto = self._oir_a_mi(nota=nota, viene=viene)
        if texto is not None:
            self._conversar(texto)

    def _conversar(self, texto: str) -> None:
        """Atiende y, al terminar de responder, escucha otra vez (13 §10.2)."""
        ajenas = 0                                  # seguidas que no eran para él: a la segunda, ya no es una conversación
        for _ in range(VUELTAS):
            espera = self._atender(texto, oyendo=True)
            if self.siguiente:                      # habló encima: eso ya es lo que sigue
                texto, self.siguiente, self.seguida = self.siguiente, "", False
                continue
            ajenas = ajenas + 1 if self.callo else 0
            if espera <= 0 or ajenas > 1:
                return
            sigue = self._oir_a_mi(sigue=espera, nota=None if self.callo else voz.SIGUE)
            if sigue is None:
                return
            texto = sigue

    def cerca(self) -> float:
        """Desde qué tan fuerte puede ser la persona: lo que suena mucho más bajo que ella es otra cosa (13 §10.11)."""
        return max(oido.UMBRAL_MINIMO, LEJOS * self.fuerte)

    def a_medias(self, texto: str) -> float:
        """Cuántos segundos esperarla si su frase quedó a medias; 0 si se entiende completa."""
        return float((self.aj.get("oido") or {}).get("pausa_a_medias", 1.8) or 0) if lenguas.a_medias(texto, lenguas.mios(self.aj)) else 0.0

    def _oir_a_mi(self, sigue: float = 0.0, nota: Any = None, viene: oido.Viene | None = None) -> str | None:
        """Lo que se oyó, si era para él (13 §10.11). Lo que no, pasa sin contestarlo y sigue oyendo lo que quede del
        rato. None: no hay nada que atender. «sigue»: tras contestar, cuántos segundos espera otra frase."""
        self.seguida, por_nombre = sigue > 0, viene is not None
        antes, decir = self.antes, _ = (self.estado["texto"], str(self.estado["decir"]).rstrip()) if sigue else ("", "")
        pregunto = self.seguida and (decir.endswith("?") or bool(self.estado.get("guia")))
        pal, comunes = palabra.la_palabra(self.aj), lenguas.comunes(lenguas.mios(self.aj))
        hasta = time.monotonic() + sigue
        for vez in range(OTRAS):
            texto = self._oir("orden", sigue=sigue, nota=nota, viene=viene, callada=sigue > 0 and nota is None, por_nombre=por_nombre, antes=antes)
            if texto is None:
                return None
            v = atencion.juzga(texto, self.aj, self.seguida, pregunto)
            if v == "atiende":
                if not self.seguida:
                    self.fuerte = self.fuerte_oida
                return palabra.sin_nombre(texto, pal, False, comunes)
            espera = float((self.aj.get("oido") or {}).get("espera", 6.0))
            viene, nota, ya = None, None, time.monotonic()
            if v == "calla" or vez and v == "nombre" and not self.seguida:
                break
            if v == "nombre":                       # solo lo llamó: que diga qué quiere
                self.seguida, nota, hasta = False, voz.SIGUE, ya + espera
            elif v == "espera":
                pregunto, hasta = True, ya + ESPERA_LARGA
            elif not self.seguida:
                hasta = max(hasta, ya + espera)
            sigue = hasta - ya
            if sigue < 1.0:
                break
        self._en_silencio(antes)
        return None

    def _en_silencio(self, texto: str = "", callada: bool | None = True) -> None:
        """No hay nada que contestar: sin aviso ni sonido. Si había una respuesta, se queda un momento a la vista."""
        self.publicar(estado="respuesta" if self.estado["decir"] else "reposo", texto=texto if self.estado["decir"] else "",
                      aviso="", sigue=False, abriendo=False, callada=callada)

    def _callado(self) -> bool:
        """¿Se le escribió, y lo escrito se contesta solo en la tarjeta? (13 §11.1)"""
        return self.escrita and (self.aj.get("voz") or {}).get("escritas") != "voz"

    def _una(self, texto: str, escrita: bool = False) -> None:
        """Una frase escrita: se atiende y ahí termina, salvo que la persona conteste hablando encima."""
        self.escrita = escrita
        self._atender(texto)
        self._si_hablo()

    def _decir(self, texto: str, al_final: str = "reposo") -> None:
        self.siguiente = self._hablar(texto, al_final) or ""
        self._si_hablo()

    def _si_hablo(self) -> None:
        texto, self.siguiente = self.siguiente, ""
        if texto:
            self._conversar(texto)

    def _transcriptor(self) -> Any:
        """La función que pasa a texto lo grabado. El vocabulario se arma aparte: el micrófono no espera por él."""
        vocab: list[str] = []
        arma = threading.Thread(target=lambda: vocab.append(
            oido.vocabulario(self.estado["nombre"], (self.aj.get("oido") or {}).get("vocabulario"))), daemon=True)
        arma.start()

        def oir(pcm: bytes) -> str:
            arma.join(timeout=3)
            wav = oido.guardar_wav(pcm, carpeta() / f"oido-{threading.get_ident()}.wav")
            try:
                return self.oido.transcribir(wav, vocab[0] if vocab else "")
            finally:
                wav.unlink(missing_ok=True)         # el audio no se guarda
        return oir

    def _oir(self, modo: str, sigue: float = 0.0, nota: Any = None, viene: oido.Viene | None = None, callada: bool = False,
             por_nombre: bool = False, antes: str | None = None) -> str | None:
        """Escucha y transcribe. None: no hay nada que atender, y ya se dijo por qué. Con «sigue», la
        respuesta anterior queda a la vista y el silencio termina la conversación sin avisos; si se oyó algo que
        no se entiende, «». Con «viene», dijo su nombre: el micrófono ya oye, y lo que siga al nombre es la orden
        (13 §10.5). «callada»: sigue oyendo sin otra nota. «por_nombre»: si no dijo nada más, quizá ni lo llamaron."""
        o = self.aj.get("oido") or {}
        antes = (self.estado["texto"] if sigue else "") if antes is None else antes
        if sigue:
            self.mantenida, self.soltada, self.cancelado = False, True, False
            self.parar_escucha.clear()
            self.publicar(estado="escuchando", modo=modo, sigue=True, abriendo=False, aviso="", nivel=0.0, cierre=0.0, oyendo=False,
                          ventana=round(sigue, 1), texto=antes, oigo=False)
        else:
            self.publicar(estado="escuchando", modo=modo, texto="", decir="", pasos=[], pendiente=[], aviso="", cerebro="",
                          origen="", papel="", sigue=False, abriendo=False, nivel=0.0, cierre=0.0, oyendo=viene is not None)
        if viene is not None:
            self._sonar(nota or voz.CAMPANITA)          # la señal, antes que nada: la persona sigue hablando
        teclas_hypr("escuchar")
        self._pausar_medios()
        nota = nota or voz.CAMPANITA
        suena = self.fuente_audio is None and (self.aj.get("voz") or {}).get("senales") != "no" and not callada
        det = oido.Detector(minimo_umbral=self.cerca() if sigue else oido.UMBRAL_MINIMO, pausa=float(o.get("pausa_dictado", 0.9) if modo == "dictado" else o.get("pausa", 0.7)), espera=sigue or float(o.get("espera", 6.0)),
                            maximo=float(o.get("maximo", 30.0)), sordo=NOTA if suena and viene is None else 0.0)
        if viene is not None:
            det.oye = viene.oye                         # el ruido de fondo ya estaba medido
            det.hablo, det.silencio = viene.mas, viene.callado   # «Celia, ¿qué hora es?» de corrido: la orden ya está ahí
            for c in viene.cuadros[viene.corte:]:       # lo que dijo tras el nombre, mientras se reconocía
                if det.cuadro(c):
                    break
            if suena:
                det.tapar(NOTA)
        self.detector = det
        self._alargar()                             # si ya se sabe que la tecla se mantiene

        def abierto() -> None:
            self.publicar(abriendo=False, oyendo=True)
            if not callada:
                self._sonar(nota)
        for calentar in (self.calentar_oido, self.voz.calentar) + ((_preparar_ia,) if modo != "dictado" else ()):
            threading.Thread(target=calentar, daemon=True).start()
        crudo, pal, yo = self._transcriptor(), palabra.la_palabra(self.aj), threading.current_thread()

        # si tras su nombre hubo un respiro, el nombre ni se transcribe: el oído lo escribe mal («Naughty.») y parecería un pedido
        corta = (viene.corte - viene.callado + 3) * oido.BYTES_CUADRO if viene is not None and not viene.mas and viene.callado >= 5 else 0
        comunes = lenguas.comunes(lenguas.mios(self.aj))

        def oir(pcm: bytes) -> str:
            t = crudo(pcm[corta:])
            if viene is None:
                return t
            si, resto = palabra.coincide(t, pal, hasta=2)
            return resto if si else palabra.sin_nombre(t, pal, True, comunes)      # a veces se come el nombre y deja la orden
        parar = self.parar_escucha
        # con la tecla mantenida se escucha hasta soltarla: ahí una frase completa no la termina
        ade = Adelanto(oir, det, parar, completa=None if modo == "dictado" else
                       lambda t: not self.mantenida and self.soltada and asistente.es_completa(t),
                       al_saber=self._mostrar_a(yo), rapido=self.oido.rapido, medias=None if modo == "dictado" else self.a_medias)

        def nivel(n: float) -> None:
            oigo = det.hablo and not self.estado.get("oigo")          # la primera voz: se nota ya, aún sin texto
            self.publicar(nivel=round(n, 2), cierre=round(det.cierre, 2), **({"oigo": True, "texto": ""} if oigo else {}))
        try:
            pcm, hablo = oido.grabar(parar, det, al_nivel=nivel, al_seguir=ade.mirar,
                                     entrada=self.fuente_audio, al_abrir=abierto,
                                     al_tardar=lambda: self.publicar(abriendo=True), al_callar=ade.callar, viene=viene)
        finally:
            if self._vivo():
                self.detector = None
                self.t_escucho, self.fuerte_oida = time.monotonic(), det.oye.fuerte
                teclas_hypr("")
                if not self.voz.activa() or modo == "dictado":
                    self._seguir_medios()           # sin voz que oír, no hay por qué esperar la respuesta
        self._sigo()
        if self.cancelado:
            self.publicar(estado="reposo", aviso="", sigue=False, abriendo=False)
            return None
        if not hablo:
            if sigue or por_nombre:                 # nadie dijo más: la respuesta se queda y se va sola
                self._en_silencio(antes, self.callada)
            else:
                self.publicar(estado="reposo", aviso=idioma.t("No escuché nada."), abriendo=False)
            return None
        if not sigue:                               # siguiendo la conversación, primero se ve si era para él
            self._sonar(voz.CIERRA, al_cerrar=True)
        self.publicar(estado="transcribiendo", abriendo=False, oyendo=False, nivel=0.0, cierre=0.0)
        texto = ade.texto() or oir(pcm)
        self._sigo()
        if texto:
            self.publicar(texto=texto)
        self._sigo()
        if not texto and viene is not None:            # solo se alcanzó a oír el nombre: que diga qué quiere
            self.parar_escucha.clear()
            return self._oir(modo, nota=voz.SIGUE, por_nombre=True)
        if not texto and sigue:
            return ""
        if not texto:
            self.publicar(estado="reposo", aviso="" if por_nombre else idioma.t("No entendí lo que dijiste."))
            return None
        return texto

    def _dictar(self, texto: str) -> None:
        if not self.escritor:
            return
        ok, motivo = self.escritor.escribir(texto)
        self.publicar(estado="reposo", modo="dictado", texto=texto, aviso="" if ok else motivo)

    def _confirmar(self, pasos: list[dict[str, Any]]) -> bool:
        """Lo importante (13 §10.8): dice qué va a hacer y espera «sí» o «no», hablado o con Enter y Esc."""
        self._sigo()
        self._ya_no_oye()
        c = self.confirmacion = {"evento": threading.Event(), "respuesta": False}
        firme = any(asistente.irreversible(p) for p in pasos)
        self.publicar(estado="confirmando", firme=firme, pendiente=[asistente.describir_pendiente(p) for p in pasos])
        if not self.escrita:                        # escribiendo, Enter y Esc son del cuadro: el de una frase a medias no es un «sí»
            teclas_hypr("confirmar")
        limite = time.monotonic() + ESPERA_CONFIRMAR
        try:
            if self.voz.activa() and not self._jugando() and not self.escrita:
                self._preguntar(c, asistente.pregunta(pasos), firme)
            c["evento"].wait(timeout=max(0.0, limite - time.monotonic()))
            self._sigo()
            self.parar_voz.clear()
            return bool(c["respuesta"])
        finally:
            if self._vivo():
                teclas_hypr("")
                self.confirmacion = self.detector = None

    def _preguntar(self, c: dict[str, Any], texto: str, firme: bool) -> None:
        self._fin_del_anuncio()
        self.parar_voz.clear()
        self._pausar_medios()
        dijo: str | None = None
        if self._puede_encima():
            dijo = self._decir_oyendo(texto, lambda: self.publicar(oye=True))
        else:
            self._esperar_salida()
            self._sigo()
            self.voz.hablar(texto, self.parar_voz, al_nivel=lambda n: self.publicar(nivel=round(n, 2)))
        for _ in range(3):
            self._sigo()
            if c["evento"].is_set() or dijo and self._responde(c, dijo, firme):
                return
            dijo = None if self.escrita else self._oir_respuesta(c)
            if dijo is None:                        # nadie contestó: quedan Enter y Esc
                return
        if dijo:
            self._responde(c, dijo, firme)

    def _responde(self, c: dict[str, Any], dijo: str, firme: bool) -> bool:
        """¿Contestó? Lo que no se puede deshacer no se acepta con la voz; el «no», siempre."""
        v = asistente.si_o_no(dijo)
        if v is True:
            if firme:
                return False
            c["respuesta"] = True
        elif v is None and len(dijo.split()) < 3:
            return False
        elif v is None or len(dijo.split()) > 3:    # «no, mejor en la otra carpeta»: un pedido nuevo
            self.siguiente = dijo
        c["evento"].set()
        return True

    def _oir_respuesta(self, c: dict[str, Any]) -> str | None:
        """Escucha un «sí» o un «no», sin dejar de preguntar en la tarjeta. None: nadie habló o no hay micrófono."""
        fin = self.parar_escucha
        fin.clear()
        if c["evento"].is_set() or self.fuente_audio is None and not self.oido.listo()[0]:
            return None
        o = self.aj.get("oido") or {}
        suena = self.fuente_audio is None and (self.aj.get("voz") or {}).get("senales") != "no"
        det = oido.Detector(pausa=min(0.7, float(o.get("pausa", 0.7))), espera=20.0, maximo=float(o.get("maximo", 30.0)),
                            sordo=NOTA if suena else 0.0)
        oir = self._transcriptor()

        def abierto() -> None:
            self._sonar(voz.SIGUE)
            self.publicar(oye=True)
        try:
            pcm, hablo = oido.grabar(fin, det, al_nivel=lambda n: self.publicar(nivel=round(n, 2)), entrada=self.fuente_audio,
                                     al_abrir=abierto)
        except (RuntimeError, OSError):
            return None
        finally:
            self.t_escucho = time.monotonic()
        self._sigo()
        self.publicar(oye=False, nivel=0.0)
        if c["evento"].is_set() or not hablo:
            return None
        return oir(pcm)

    def _mostrar_a(self, yo: threading.Thread) -> Any:
        """Publica lo que se va entendiendo, si ese trabajo sigue escuchando."""
        def ver(t: str, seguro: int) -> None:
            with self.lock:
                if self.estado["estado"] == "escuchando" and yo not in self.huerfanos:
                    self.publicar(texto=t, seguro=seguro)
        return ver

    def _pensar(self, texto: str, oyendo: bool) -> dict[str, Any] | None:
        """La respuesta. Si la persona agrega algo mientras tanto, pregunta de nuevo con todo (13 §10.9).
        None: dijo «espera», y hay que escucharla."""
        for vez in range(AGREGAR + 1):
            m = self.mientras = Mientras(self, texto) if oyendo and vez < AGREGAR and self._puede_encima(pensando=True) else None
            try:
                r = asistente.atender(texto, confirmar=self._confirmar, sigue=m.sigue if m else self._vivo,
                                     **({"al_preguntar": m.empezar} if m else {}))
                self.siguiente = self.siguiente or (m.cerrar() if m else "")
                return r
            except asistente.Abandonada:
                if not m or not m.dijo or not self._vivo():
                    raise
                if self.anuncio:
                    self._fin_del_anuncio()
                self.parar_voz.clear()
                if asistente.coincide("no_contigo", m.dijo):      # «olvídalo», «no es contigo»: ahí termina
                    self.callo = True
                    return None
                if asistente.coincide("calla", m.dijo) or asistente.coincide("espera", m.dijo):
                    return None
                texto = m.dijo if asistente.es_despedida(m.dijo) else f"{texto.rstrip()} {m.dijo}"
                self.publicar(estado="pensando", texto=texto, decir="", pasos=[], aviso="", sigue=False)
            finally:
                if m:
                    m.cerrar()
                self.mientras = None
        return None

    def _atender(self, texto: str, oyendo: bool = False) -> float:
        """Atiende una frase y dice la respuesta. Devuelve cuántos segundos esperar otra (0: ahí termina).
        «oyendo»: vino de la voz, así que mientras piensa se le puede agregar algo."""
        self._sigo()
        parar, self.callo = self.parar_voz, False
        previo = {"texto": self.antes, **{k: self.estado[k] for k in ("decir", "pasos", "cerebro", "segundos")}} if oyendo and self.seguida else {}
        self._fin_del_anuncio()                     # si quedó uno de lo que se cerró: ya se le pidió callar
        parar.clear()
        self.siguiente = ""
        self.publicar(estado="pensando", texto=texto, decir="", pasos=[], aviso="", origen="", sigue=False, vio="", mirando="")
        asistente.antes_de_hacer, asistente.al_mirar = self._antes_de_hacer, self._al_mirar
        asistente.como_llego = "" if not oyendo else "se oyó por el micrófono" + (
            ", siguiendo la conversación: nadie te llamó" if self.seguida else ", tras pulsar tu tecla o decir tu nombre")
        r = self._pensar(texto, oyendo)
        if r is None and self.callo or r and r.get("tipo") == "silencio":      # no era para él (13 §10.11)
            self.callo = True
            self.publicar(**(previo or {"texto": "", "decir": "", "pasos": []}))
            self._en_silencio(self.estado["texto"])
            return float((self.aj.get("oido") or {}).get("seguir", 8) or 0) / 2 if r and previo.get("decir") else 0.0
        if r is None:                               # «espera»: se queda para escucharla
            return float((self.aj.get("oido") or {}).get("espera", 6) or 6)
        jugando = self._jugando()
        como = self.como_responde(r, jugando)
        sola = como != "voz"                        # una orden cumplida: no hay nada que leer
        if self._callado():
            como = "nada"
        pasos = [{"orden": asistente.tapar_orden(p),
                  "ok": bool((p.get("hecho") or p.get("prueba") or {}).get("ok")) and "descartada" not in p,
                  "mensaje": p.get("descartada") or (p.get("hecho") or p.get("prueba") or {}).get("mensaje", ""),
                  "registro": ((p.get("hecho") or {}).get("datos") or {}).get("registro", ""),
                  "deshacible": p.get("tipo") == "aunori" and bool((p.get("ficha") or {}).get("deshacible"))}
                 for p in r.get("pasos", [])]
        self.callada = sola
        self.publicar(estado="respuesta", callada=self.callada, suelta=bool(r.get("suelta")), decir=r.get("decir", ""), pasos=pasos, cerebro=r.get("cerebro", ""),
                      segundos=round(r.get("segundos", 0.0), 1), pendiente=[],
                      aviso=" · ".join(r.get("avisos", []))[:400], tipo=r.get("tipo", ""), vio=r.get("vio_corto", ""), guia=r.get("guia") or {},
                      papel="" if r.get("modo") in ("sistema", "chalan", None) else r["modo"])
        if self.siguiente:                          # en vez de «sí» o «no», pidió otra cosa: va eso
            return 0.0
        if como == "voz":
            self.siguiente = self._hablar(r.get("decir", ""), al_final="respuesta") or ""
        elif como == "tono" and self.voz.activa() and self.fuente_audio is None and os.environ.get("AUNORI_SIN_SISTEMA") != "1":
            voz.campanita(voz.HECHO)
        seguir = float((self.aj.get("oido") or {}).get("seguir", 8) or 0)
        medios = any(p.get("tipo") == "aunori" and (p.get("argv", [])[:2] == ["sonido", "medios"] or p.get("argv", [])[:1] == ["musica"])
                     for p in r.get("pasos", []))
        if not r.get("ok") or r.get("fin") or medios or jugando or parar.is_set():
            return 0.0
        return seguir / 2 if r.get("pasos") and not r.get("cerebro") else seguir   # una orden corta: menos espera

    @staticmethod
    def _jugando() -> bool:
        if os.environ.get("AUNORI_SIN_SISTEMA") == "1":
            return os.environ.get("AUNORI_PRUEBA_JUGANDO") == "1"
        try:
            return palabra.jugando()
        except Exception:  # noqa: BLE001 — sin saberlo, como siempre
            return False

    def como_responde(self, r: dict[str, Any], jugando: bool) -> str:
        """«voz», «tono» o «nada» (13 §10.7): una orden cumplida se nota sola; una pregunta se contesta."""
        if r.get("fin"):
            return "nada"
        orden = r.get("tipo") == "accion"
        if jugando:
            return "nada" if orden or not r.get("ok") else "voz"
        if not orden or not r.get("ok") or r.get("hablar") or r.get("confirmacion") is False:
            return "voz"
        if any(p.get("argv", [])[:1] == ["archivos"] for p in r.get("pasos", [])):
            return "voz"                            # un archivo creado o movido no se nota solo: lo dice (13 §5.9)
        o = str((self.aj.get("voz") or {}).get("ordenes") or "tono")
        return o if o in ("tono", "voz", "nada") else "tono"

    def _hablar(self, texto: str, al_final: str = "reposo") -> str | None:
        """Lo dice. Si la persona habla encima, se calla y devuelve lo que dijo (13 §10.9)."""
        parar = self.parar_voz
        self._fin_del_anuncio()
        asistente.callado_en, pregunta = "", texto.rstrip().endswith("?")
        if texto and self.voz.activa():
            parar.clear()
            self._pausar_medios()
            if sonando.muda():                      # se vería «Contestando…» sin oírse nada: se dice por qué
                self.publicar(aviso=" · ".join(x for x in (self.estado.get("aviso"), idioma.t("No me vas a oír: el volumen está en 0 o silenciado.")) if x))
            falsas, self.sordo, frase = 0, False, self.estado["texto"]
            for _ in range(8):
                oye = falsas < 2 and not self.escrita and self._puede_encima()
                self.publicar(estado="hablando", oye=oye, sigue=False, texto=frase)
                if not oye:
                    self._esperar_salida()
                    self._sigo()
                    self.voz.hablar(texto, parar, al_nivel=lambda n: self.publicar(nivel=round(n, 2)))
                    dijo = None
                else:
                    dijo = self._decir_oyendo(texto, self._se_calla)
                if self.voz.error:
                    self.publicar(aviso=self.voz.error)
                asistente.callado_en = self.voz.falta
                if dijo is None:
                    break
                v = atencion.juzga(dijo, self.aj, True, pregunta)
                if asistente.coincide("calla", dijo) or v in ("espera", "nombre") or v == "calla" and not asistente.coincide("asiente", dijo):
                    parar.clear()                   # «espera»: se calla y se queda escuchando
                    break
                if v == "atiende" and not asistente.coincide("asiente", dijo):
                    self.seguida = False            # le habló encima a él
                    return dijo
                falsas += not dijo                  # una tos, un ruido, «ajá», o alguien que platica: sigue desde la frase en que iba
                texto = self.voz.falta
                parar.clear()
                if not texto:
                    break
        self.publicar(estado=al_final)
        return None

    def _se_calla(self) -> None:
        self.publicar(estado="escuchando", modo="orden", sigue=True, abriendo=False, oyendo=True, oigo=True, texto="", cierre=0.0, aviso="")
        self._sonar(voz.SIGUE)                      # «te oigo»: callarse no basta para saberlo (13 §10.10)
        teclas_hypr("escuchar")

    def _puede_encima(self, pensando: bool = False) -> bool:
        """¿Se oye a la persona mientras el asistente habla, o piensa? (13 §10.9)"""
        v = (self.aj.get("oido") or {}).get("interrumpir", "sí")
        v = {True: "sí", False: "no"}.get(v, v) if isinstance(v, bool) else str(v).lower()
        se_sabe = self.voz.se_sabe() or pensando and not self.voz.activa()      # sin voz no hay eco que distinguir
        if v == "no" or self.sordo and not pensando or not se_sabe or self._jugando():
            return False
        if self.fuente_encima is not None:
            return True
        if self.fuente_audio is not None or os.environ.get("AUNORI_SIN_SISTEMA") == "1" or not self.oido.listo()[0]:
            return False
        return v != "sin-bluetooth" or not palabra.microfono_bluetooth()

    def _decir_oyendo(self, texto: str, al_callar: Any) -> str | None:
        """Lo dice con el micrófono abierto. None: lo dijo entero, o lo calló la tecla. Si le hablaron
        encima, lo que dijo la persona («»: nada que se entienda)."""
        parar, fin = self.parar_voz, self.parar_escucha
        fin.clear()
        self.cancelado = False
        o = self.aj.get("oido") or {}

        def encima() -> None:                       # en este hilo, en cuanto oye a la persona
            parar.set()
            self.detector = det
            al_callar()
        det = oido.Encima(self.voz.salida.nivel, encima, eco=self.eco, pausa=float(o.get("pausa", 0.7)), espera=1e9,
                          maximo=float(o.get("maximo", 30.0)), minimo_umbral=self.cerca())

        def decir() -> None:
            try:
                self.voz.hablar(texto, parar)
            finally:
                if not det.encima:
                    fin.set()                       # lo dijo todo: se cierra el micrófono
        habla = threading.Thread(target=decir, daemon=True)
        crudo = self._transcriptor()

        def oir(x: bytes) -> str:
            return oido.quitar_eco(crudo(x[det.corte:]).strip(), texto)
        ade = Adelanto(oir, det, fin, completa=asistente.es_completa, al_saber=self._mostrar_a(threading.current_thread()), rapido=self.oido.rapido, medias=self.a_medias)
        pcm = b""
        habla.start()
        try:
            pcm, _ = oido.grabar(fin, det, al_nivel=lambda n: self.publicar(nivel=round(n, 2), cierre=round(det.cierre, 2) if det.encima else 0.0),
                                 entrada=self.fuente_encima, al_callar=ade.callar, al_seguir=ade.mirar)
        except (RuntimeError, OSError) as ex:       # sin micrófono: termina de decirlo
            self.sordo = True
            print(f"asistente: no oigo mientras hablo: {ex}", file=sys.stderr, flush=True)
        except Huerfano:
            parar.set()
            raise
        finally:
            self.t_escucho = time.monotonic()
        habla.join()
        self._sigo()
        self.detector = None
        if not det.encima:
            self.eco = det.eco_sabido()
            return None
        if self.cancelado:
            return None
        self._sonar(voz.CIERRA, al_cerrar=True)
        if self.estado["estado"] == "escuchando":
            self.publicar(estado="transcribiendo", abriendo=False)
        teclas_hypr("confirmar" if self.confirmacion else "")
        dijo = ade.texto() or oir(pcm)
        self._sigo()
        if not dijo:
            self.eco = None                         # se equivocó: que vuelva a medir su eco
        return dijo

    def _esperar_salida(self) -> None:
        """Un audífono Bluetooth sigue unos segundos en modo de llamada tras soltar su micrófono (13 §10.2)."""
        if time.monotonic() < self.no_sale:
            return
        limite = self.t_escucho + SALIR_LLAMADA
        while voz.en_llamada():
            if time.monotonic() >= limite:          # no sale (otra app usa el micrófono): no esperar cada vez
                self.no_sale = time.monotonic() + 600
                return
            if self.parar_voz.wait(0.2):
                return

    # ── aprender el nombre (13 §10.5) ──
    def _aprender(self) -> None:
        """Pide el nombre varias veces y guarda los rasgos de cada una. El audio no se guarda."""
        pal = palabra.la_palabra(self.aj)
        self.parar_escucha.clear()
        self.cancelado = False
        muestras: list[Any] = []
        duras: list[float] = []
        malas = 0

        def pide(aviso: str = "") -> None:
            n = len(muestras)
            que = idioma.t("Di «{nombre}» con tu voz normal.", nombre=pal) if n < 3 else idioma.t("Ahora di «{nombre}» más bajito.", nombre=pal)
            self.publicar(estado="aprendiendo", modo="orden", texto="", decir=que, pasos=[], pendiente=[], cerebro="", origen="",
                          papel="", sigue=False, van=n, de=palabra.MUESTRAS, aviso=aviso, nivel=0.0)

        pide()
        teclas_hypr("escuchar")
        self._pausar_medios()
        natural.NOMBRE.arrancar()
        proc = None if self.fuente_audio else oido.abrir_microfono(idioma.t("Aprende su nombre"))
        fuente = self.fuente_audio() if self.fuente_audio else proc.stdout    # type: ignore[union-attr]
        seg = oido.Segmentador(minimo=0.12)
        callado = llego = 0
        t_nivel = 0.0
        try:
            while len(muestras) < palabra.MUESTRAS and not self.parar_escucha.is_set():
                datos = fuente.read(oido.BYTES_CUADRO)
                if len(datos) < oido.BYTES_CUADRO:
                    if not llego:
                        raise oido.SinMicrofono()
                    break
                llego += 1
                callado += 1
                if callado * oido.SEG_CUADRO > APRENDER_ESPERA:
                    break
                if time.monotonic() - t_nivel > oido.CADA_NIVEL:
                    t_nivel = time.monotonic()
                    self.publicar(nivel=round(oido.viveza(oido.rms(datos), seg.umbral), 2))
                trozo = seg.cuadro(datos)
                if trozo is None:
                    continue
                callado = 0
                dura = len(trozo) / 2 / oido.FRECUENCIA - seg.antes - seg.pausa
                if dura > 1.8:
                    pide(idioma.t("Muy largo: di solo «{nombre}».", nombre=pal))
                    continue
                pcm = palabra.como_muestra(trozo, seg.pausa)
                if muestras and min(natural.distancias(pcm, muestras)) > palabra.NO_SE_PARECE:
                    malas += 1
                    if malas >= 2 and len(muestras) == 1:    # quizá la mala era la primera: desde cero
                        muestras, duras, malas = [], [], 0
                    pide(idioma.t("Sonó distinto a las otras: dilo otra vez."))
                    continue
                malas = 0
                muestras.append(natural.rasgos(pcm))
                duras.append(dura)
                if len(muestras) < palabra.MUESTRAS:
                    pide()
        finally:
            if proc:
                proc.terminate()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()
            self.t_escucho = time.monotonic()
            teclas_hypr("")
        if self.cancelado:
            self.publicar(estado="reposo", aviso="")
            return
        if len(muestras) < palabra.MUESTRAS:
            self.publicar(estado="reposo", decir="", aviso=idioma.t("No te oí lo suficiente: no guardé nada. Acércate al micrófono e inténtalo otra vez."))
            return
        palabra.guardar_aprendido(pal, muestras, max(duras))
        activa = (self.aj.get("palabra") or {}).get("activa") is True
        en_pausa = palabra.motivo(palabra.pausada(self.aj, con_nombre=True)) if activa and not self.fuente_audio else ""
        listo = idioma.t("Listo, ya sé cómo me llamas.") + " " + en_pausa if en_pausa else \
            idioma.t("Listo, ya sé cómo me llamas. Cuando me calle, pruébalo.") if activa else \
            idioma.t("Listo, ya sé cómo me llamas. Enciende «Despertar con su nombre» para usarlo.")
        self.publicar(estado="respuesta", decir=listo, van=0, de=0, aviso="", nivel=0.0)
        self._decir(listo, al_final="respuesta")

    # ── la palabra clave (13 §10.5) ──
    def vigilar(self) -> None:
        """Arranca o detiene la escucha de la palabra clave según los ajustes."""
        activa = (self.aj.get("palabra") or {}).get("activa") is True
        self._oido_a_mano(activa, palabra.aprendido(self.aj) if activa else None)
        corre = self.vigilia is not None and self.vigilia.is_alive()
        if activa and not corre:
            self.parar_vigilia.clear()
            self.vigilia = threading.Thread(target=self._vigilia, daemon=True)
            self.vigilia.start()
        elif not activa and corre:
            self.parar_vigilia.set()
        self.publicar(vigilia=activa, **({} if activa else {"pausa": "", "motivo": ""}))

    def _oido_a_mano(self, activa: bool, sabe: dict[str, Any] | None) -> None:
        """¿El modelo del oído se queda en memoria (más de 1 GB)? Sin el nombre aprendido hace falta para cada frase;
        con él lo despierta un modelo pequeño, y el grande carga en poco más de un segundo, mientras la persona habla."""
        antes, self.oido.siempre = self.oido.siempre, (self.aj.get("oido") or {}).get("cargado") == "siempre" or activa and sabe is None
        if self.oido.siempre and not antes:
            threading.Thread(target=self.calentar_oido, daemon=True).start()

    def _motivo(self, pausa: str) -> str:
        if pausa == "oido":
            return idioma.t("Ahora no puedo entender tu voz: el reconocedor no arrancó ({causa}). Suele pasar tras actualizar el sistema. Lo sigo intentando.",
                            causa=self.oido.falla)
        return palabra.motivo(pausa)

    def _sin_oido(self, probado: list[float]) -> str:
        """«oido» si el reconocedor no arranca: despertar sin entender la orden confunde. Se intenta cada tanto."""
        if getattr(self.oido, "falla", "") and time.monotonic() - probado[0] > ESPERA_OIDO:
            self.oido.calentar()
            probado[0] = time.monotonic()
        return "oido" if getattr(self.oido, "falla", "") else ""

    def _en_pausa(self, pausa: str) -> None:
        """La escucha de su nombre se detuvo o siguió: se publica y, si no se nota sola, se dice una vez (13 §10.5)."""
        antes = self.estado.get("pausa")
        if pausa != antes:
            self.publicar(pausa=pausa, motivo=self._motivo(pausa))
        with self.lock:                             # que no tape una escucha que empieza justo ahora
            if antes == "oido" and not pausa and self.estado["estado"] == "reposo" and not self.ocupado():
                self.pausas_dichas.discard("oido")
                self.publicar(estado="reposo", aviso=idioma.t("Ya puedo entender tu voz otra vez."))
            if pausa in ("ahorro", "bluetooth", "oido") and pausa not in self.pausas_dichas and self.estado["estado"] == "reposo" and not self.ocupado():
                self.pausas_dichas.add(pausa)
                self.publicar(estado="reposo", aviso=self._motivo(pausa))

    def _libre(self) -> bool:
        return self.estado["estado"] in ("reposo", "respuesta") and not self.ocupado() and not self.confirmacion

    def _vigilia(self) -> None:
        proc, fuente, seg = None, None, None
        revisado, pausa = 0.0, ""
        probado = [0.0]                              # la última vez que se intentó abrir el reconocedor
        sabe: dict[str, Any] | None = None           # el nombre aprendido, si lo hay
        oyo, avisado = False, False                  # ¿llegó audio?, ¿ya se dijo que no hay micrófono?
        llamado = Llamado(lambda pcm, habla: self._es_nombre(pcm, habla, sabe))

        def cerrar() -> None:
            nonlocal proc, fuente
            if proc:
                self.t_escucho = time.monotonic()
                proc.terminate()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()
            proc = fuente = None

        try:
            while not self.parar_vigilia.is_set():
                if time.monotonic() - revisado > 3:  # las pausas se revisan cada 3 s, no a cada cuadro
                    revisado = time.monotonic()
                    sabe = palabra.aprendido(self.aj)
                    self._oido_a_mano(True, sabe)
                    pausa = "" if self.fuente_vigilia else palabra.pausada(self.aj, con_nombre=sabe is not None)
                    pausa = pausa or self._sin_oido(probado)
                    self._en_pausa(pausa)
                if pausa or not self._libre():
                    cerrar()                         # el micrófono no queda abierto mientras está en pausa
                    self.parar_vigilia.wait(0.5)
                    continue
                if fuente is None:
                    if self.fuente_vigilia:
                        fuente = self.fuente_vigilia()
                    else:
                        proc = oido.abrir_microfono(idioma.t("Espera su nombre"), uso="nombre")
                        fuente = proc.stdout
                    seg, oyo = oido.Segmentador(minimo=0.12 if sabe else 0.2), False
                    llamado.nuevo()
                datos = fuente.read(oido.BYTES_CUADRO) if fuente else b""
                es_el = False
                if not datos:
                    if self.fuente_vigilia:          # en las pruebas, lo grabado se acabó
                        es_el = llamado.esperar()
                        if not es_el:
                            cerrar()
                            return
                    else:
                        cerrar()
                        if oyo:                      # se cortó (cambió el dispositivo): se abre de nuevo
                            self.parar_vigilia.wait(1.0)
                            continue
                        if not avisado and self.estado["estado"] == "reposo":
                            avisado = True
                            self.publicar(estado="reposo", aviso=str(oido.SinMicrofono()))
                        self.parar_vigilia.wait(ESPERA_MICROFONO)
                        continue
                elif len(datos) == oido.BYTES_CUADRO:  # llegó audio de verdad
                    oyo, avisado = True, False
                    self.t_escucho = time.monotonic()
                    seg.cuadro(datos)
                    es_el = llamado.cuadro(seg, datos)
                if not es_el:
                    continue
                # su nombre: el micrófono pasa como está a quien escucha la orden, sin cortar
                viene = oido.Viene(llamado.cuadros, llamado.corte, proc, fuente, seg.oye, llamado.si == "sigue", llamado.callado)
                proc = fuente = None
                self._escuchar_por_palabra(viene)
                if self.fuente_vigilia:              # en las pruebas, lo grabado se oye una sola vez
                    return
        finally:
            cerrar()

    def _es_nombre(self, pcm: bytes, habla: float = 0.0, sabe: dict[str, Any] | None = None) -> str:
        """¿Lo que va de la frase («habla» segundos de voz) empieza con su nombre? «»: no. «nombre»: sí, y nada
        más. «sigue»: sí, y ya venía la orden. Con el nombre aprendido se compara el sonido y Whisper solo
        desempata; sin él, se transcribe el principio. Nada de esto se guarda ni se anota."""
        pal = palabra.la_palabra(self.aj)
        pcm = palabra.principio(pcm)

        def dicho() -> str:
            wav = oido.guardar_wav(pcm, carpeta() / f"vigilia-{threading.get_ident()}.wav")
            try:
                return self.oido.transcribir(wav, oido.vocabulario_nombre(pal), corto=True)
            except (RuntimeError, OSError):
                return ""
            finally:
                wav.unlink(missing_ok=True)      # el audio no se guarda

        if sabe:
            try:
                se_parece = palabra.parecido(natural.distancias(pcm, sabe["muestras"]), self.aj)
            except (RuntimeError, OSError, ValueError) as ex:
                print(f"asistente: el nombre aprendido no se pudo comparar ({ex}); sigue con Whisper", file=sys.stderr, flush=True)
            else:
                if se_parece == "sí" or se_parece == "quizá" and palabra.coincide(dicho(), pal, hasta=2)[0]:
                    return "sigue" if habla > float(sabe.get("dura") or 0.6) + 0.35 else "nombre"
                return ""
        si, resto = palabra.coincide(dicho(), pal)
        while si and resto and palabra.coincide(resto, pal)[0]:      # «Celia. Celia. Celia.»: Whisper repite lo corto
            resto = palabra.coincide(resto, pal)[1]
        return ("sigue" if resto else "nombre") if si else ""

    def _escuchar_por_palabra(self, viene: oido.Viene) -> None:
        """Como un toque de la tecla: escucha hasta la pausa, con un aviso que suena."""
        self.t_abajo = time.monotonic()
        self.mantenida, self.soltada, self.cancelado = False, True, False
        self.parar_escucha.clear()
        if not self.empezar(lambda: self._escuchar("orden", nota=voz.CAMPANITA, viene=viene))["ok"]:
            viene.cerrar()

    def calentar_oido(self) -> None:
        self.oido.calentar()
        if self.estado.get("relevo") != getattr(self.oido, "relevo", str)():
            self.publicar(oido=self.oido.motor)

    def cuidar(self) -> None:
        while True:
            time.sleep(30)
            try:
                cerebros.cuidar()
                self.oido.cuidar()
                natural.VOZ.cuidar(self.oido.inactivo)
                if (self.aj.get("palabra") or {}).get("activa") is not True:
                    natural.NOMBRE.cuidar(self.oido.inactivo)
            except Exception:  # noqa: BLE001
                pass


def _preparar_ia() -> None:
    try:
        asistente.preparar()
    except Exception as ex:  # noqa: BLE001 — solo adelanta trabajo: al preguntar se ve el error
        print(f"asistente: no pude abrir la IA antes ({ex!r})", file=sys.stderr, flush=True)


def _avisar(msg: str) -> None:
    """Un aviso corto cuando aún no hay tarjeta que lo muestre (por ejemplo, falta el módulo), con el camino a su página."""
    interfaz("avisos", "conPagina", msg, "asistente")


class _Manejador(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        try:
            pedido = json.loads(self.rfile.readline().decode("utf-8") or "{}")
            r = self.server.servicio.orden([str(x) for x in pedido.get("orden", [])])  # type: ignore[attr-defined]
        except Exception as ex:  # noqa: BLE001
            r = {"ok": False, "mensaje": str(ex)[:200]}
        self.wfile.write((json.dumps(r, ensure_ascii=False) + "\n").encode("utf-8"))


class _Servidor(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


def servir(fuente_audio=None) -> int:
    s = Servicio(fuente_audio)
    sock = ruta_socket()
    sock.unlink(missing_ok=True)
    srv = _Servidor(str(sock), _Manejador)
    os.chmod(sock, 0o600)
    srv.servicio = s  # type: ignore[attr-defined]
    # systemd detiene con SIGTERM: se cierra en orden (socket, modelo cargado, estado «apagado»)
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=srv.shutdown, daemon=True).start())
    threading.Thread(target=s.cuidar, daemon=True).start()
    threading.Thread(target=cerebros.borrar_pendientes, daemon=True).start()
    s.vigilar()
    if s.oido.siempre or (s.aj.get("palabra") or {}).get("activa") is True:      # aunque luego se suelte: así se sabe si arranca
        threading.Thread(target=s.calentar_oido, daemon=True).start()
    print(f"asistente: escuchando órdenes en {sock} (oído: {s.oido.motor or 'ninguno'}; voz: "
          f"{s.voz.motor if s.voz.activa() else 'ninguna'})", flush=True)
    try:
        srv.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        s.parar_escucha.set()
        s.parar_voz.set()
        s.parar_vigilia.set()
        s.oido.cerrar()
        cerebros.cerrar_todos(espera=3)
        natural.VOZ.cerrar()
        natural.NOMBRE.cerrar()
        sock.unlink(missing_ok=True)
        s.publicar(estado="apagado")
    return 0


def enviar(partes: list[str], arrancar: bool = True, espera: float = 5.0) -> dict[str, Any]:
    """Manda una orden al servicio; si no está corriendo, lo arranca (si su unidad existe)."""
    fin = time.monotonic() + espera
    arrancado = False
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1":
        arrancar = False                     # en las pruebas no se arranca la unidad real
    while True:
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
                c.settimeout(10)
                c.connect(str(ruta_socket()))
                c.sendall((json.dumps({"orden": partes}, ensure_ascii=False) + "\n").encode("utf-8"))
                datos = b""
                while not datos.endswith(b"\n"):
                    trozo = c.recv(65536)
                    if not trozo:
                        break
                    datos += trozo
                return json.loads(datos.decode("utf-8") or "{}")
        except (OSError, ValueError):
            from .modulos import apagado, puesto
            if apagado("asistente"):         # la persona lo apagó: nada lo despierta (13 §13.1)
                return {"ok": False, "sin_servicio": True, "mensaje": asistente.apagado_txt()}
            if not arrancar or time.monotonic() > fin:
                return {"ok": False, "sin_servicio": True, "mensaje":
                        idioma.t("El asistente no arrancó. Prueba otra vez en un momento.") if puesto("asistente")
                        else idioma.t("El asistente aún no está instalado. Se pone desde su página de Ajustes.")}
            if not arrancado:
                arrancado = True
                r = subprocess.run(["systemctl", "--user", "start", "aunori-asistente.service"], capture_output=True, timeout=10)
                if r.returncode == 5:        # no hay tal unidad: el módulo no está puesto, no vale la pena esperar
                    arrancar = False
            time.sleep(0.2)
