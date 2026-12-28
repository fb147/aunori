#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Cuándo contestar y cuándo callarse (13 §10.11): los idiomas de la persona, las frases a medias, lo que no era con
él, y las respuestas que da sin IA. Sin micrófono, sin reconocedor y sin IA."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from falsos_voz import *  # noqa: E402, F401, F403
from falsos_voz import A, H, O, S, T, Fuente, OidoVarios, VozFalsa, ajustes, es, esperar, personal, silencio, simulado, terminar, voz  # noqa: E402
from aunori import atencion as Q, lenguas as L, palabra as P  # noqa: E402

ME = ["es", "en"]


def fallan(casos, f):
    """Los que no dan lo esperado, a la vista: con decir «falla» no se sabe cuál."""
    malos = [(x, f(x)) for x, y in casos.items() if f(x) != y]
    for x, y in malos:
        print("   ", repr(x), "→", y)
    return not malos


# ── En qué idiomas entiende ──
ajustes()
es("sin elegir, el de Aunori y el inglés", L.mios(A.ajustes()) == ME)
ajustes(oido={"idioma": "pt"})
es("el ajuste de antes, de un solo idioma, se respeta", L.mios(A.ajustes()) == ["pt"])
ajustes()
es("lo que quedó en otro idioma se nota; un nombre raro o una canción, no", fallan({
    "Открой окно": True, "十ick Probleme": True, "Abre a janela e coloca a música": True, "Mach das Fenster auf": True, "Hier estävin tänään": True,
    "abre la ventana": False, "open the window": False, "Pon a Beyoncé": False, "Björk": False, "Pon La vie en rose": False, "Pon Garota de Ipanema": False,
    "Quiero escuchar Con te partirò": False, "": False, "80 %": False}, lambda x: L.ajeno(x, ME)))
es("con el alemán entre los suyos, el alemán ya no es ajeno", not L.ajeno("Mach das Fenster auf", ["es", "de"]))
es("de un idioma del que no hay datos no se juzga nada", not L.ajeno("Открой окно", ["es", "xx"]))
(personal / "idiomas.json").write_text(json.dumps({"xx": {"nombre": "Equis", "comunes": "blip blop blup"}}), encoding="utf-8")
es("un idioma se agrega con un archivo propio", L.nombre("xx") == "Equis" and L.cual("blip blop", ["es", "xx"]) == "xx" and L.nombre("es") == "Español")
(personal / "idiomas.json").unlink()
es("una frase a medias se nota", fallan({
    "pon música de...": True, "puedes abrir una ventana de Zen y.": True, "open the": True, "quiero que": True, "turn the light on": False, "cambia la escala a 1.6": False,
    "qué hora es": False, "abre Zen": False, "¿de qué?": False, "de": False}, lambda x: L.a_medias(x, ME)))
es("solo valen las frases de sus idiomas", A.coincide("si", "sí") and A.coincide("si", "yes") and not A.coincide("si", "да")
   and A.es_despedida("thank you") and not A.es_despedida("grazie mille"))
ajustes(oido={"idiomas": ["es", "it"]})
es("y cambian con el ajuste", A.es_despedida("grazie mille") and not A.es_despedida("thank you"))
ajustes()
es("el inglés también se entiende sin IA", A.ordenes_locales("mute the sound", {}, A.ajustes()) or A.ordenes_locales("open the terminal", {}, A.ajustes()) or A.dato_local("what time is it", A.ajustes()))


# ── El reconocedor que adivina el idioma ──
class Terco(O.Transcriptor):
    def __init__(self, textos):
        self.motor, self.modelo, self.idiomas, self.idioma, self.ajeno = "parakeet", "x", ME, "es", ""
        self.propias, self.textos, self.prisas = [], dict(textos), []
        self._lock = O.threading.RLock()

    def _py(self, wav, vocab, corto=False, prisa=1.0):
        self.prisas.append(prisa)
        return self.textos.get(prisa, "")


t = Terco({1.06: "Abre la ventana", 0.94: "nada"})
es("si salió en otro idioma, lo intenta a otra velocidad", t._en_su_idioma("Открой окно", Path("x"), False) == "Abre la ventana" and t.prisas == [1.06] and not t.ajeno)
t = Terco({1.06: "Открой", 0.94: "Открой"})
es("si no hay modo, no inventa: se queda callado", t._en_su_idioma("Открой окно", Path("x"), False) == "" and t.prisas == [1.06, 0.94] and t.ajeno)
t = Terco({})
es("lo que ya está en su idioma no se repite", t._en_su_idioma("abre Zen", Path("x"), False) == "abre Zen" and not t.prisas)

# ── ¿Es con él? ──
ajustes(nombre="Nori")
aj = A.ajustes()
es("al pulsar la tecla, casi todo es con él", fallan({
    "abre Zen": "atiende", "Napoleólogo.": "atiende", "Nori.": "nombre", "Nolly.": "nombre", "oye Nori": "nombre", "No es contigo": "calla", "no te hablé a ti": "calla",
    "olvídalo": "calla", "espera un momento": "espera", "déjame pensar": "espera", "mmm": "ignora", "": "ignora", "Открой окно": "ignora", "wait a second": "espera",
    "never mind": "calla"}, lambda x: Q.juzga(x, aj)))
es("siguiendo la conversación, deja pasar lo que no pide nada", fallan({
    "registrado como": "ignora", "Napoleólogo.": "ignora", "Giles,": "ignora", "ajá": "calla", "ok": "calla", "cállate": "calla", "silencio": "calla",
    "ciérrala": "atiende", "sí, búscala": "atiende", "¿por qué?": "atiende", "la otra": "atiende", "modo ideas": "atiende", "repite": "atiende",
    "y cuánto cuesta el boleto": "atiende", "Nori, ajá": "atiende", "qué hora es": "atiende"}, lambda x: Q.juzga(x, aj, seguida=True)))
es("si él preguntó algo, una palabra es la respuesta", fallan({
    "Napoleólogo.": "atiende", "ok": "atiende", "sí": "atiende", "no sé": "atiende", "eh": "ignora"}, lambda x: Q.juzga(x, aj, True, True)))
ajustes(nombre="Nori", oido={"atencion": "nombre"})
es("«solo con su nombre»: lo demás no cuenta", [Q.juzga(x, A.ajustes(), True) for x in ("y cuánto cuesta el boleto", "Nori, cuánto cuesta el boleto", "cuánto cuesta, Nori")]
   == ["ignora", "atiende", "atiende"])
ajustes(nombre="Nori", oido={"atencion": "todo"})
es("«todo»: como antes", Q.juzga("registrado como", A.ajustes(), True) == "atiende")
COM = L.comunes(ME)
es("el nombre mal oído se quita del principio", fallan({
    "Mori Quiero que abras YouTube": "Quiero que abras YouTube", "Naughty. ¿Cómo estás?": "¿Cómo estás?", "Nuri, cámbiame el tema": "cámbiame el tema",
    "No, mejor mañana": "No, mejor mañana", "Muchas gracias": "Muchas gracias", "Abre Zen": "Abre Zen"}, lambda x: P.sin_nombre(x, "Nori", True, COM)))
es("y sin la seguridad del sonido, solo si casi es su nombre", P.sin_nombre("Naughty. ¿Cómo estás?", "Nori", False, COM) == "Naughty. ¿Cómo estás?")

# ── Sin IA ──
es("«baja el volumen 10 %» lo baja eso; «al 10 %», lo deja ahí", fallan({
    "baja el volumen 10%": ["aunori sonido vol -10"], "sube el volumen 5": ["aunori sonido vol +5"], "baja el volumen al 10%": ["aunori sonido vol 10"],
    "pon el volumen al 30": ["aunori sonido vol 30"], "baja el brillo 20": ["aunori pantalla brillo -20"], "turn down the volume by 10": ["aunori sonido vol -10"]},
    lambda x: A.ordenes_locales(x, {}, aj)))
es("una orden a medias no se cumple a medias", not A.es_completa("pon música de") and not A.es_completa("Pon música de...") and A.es_completa("baja el volumen..."))
(T / "config/user-dirs.dirs").write_text('XDG_DOWNLOAD_DIR="$HOME/Bajadas"\n', encoding="utf-8")
(H / "Bajadas").mkdir(exist_ok=True)
es("sus carpetas se abren al momento, se llamen como se llamen", all(A.ordenes_locales(x, {}, aj) == ["abrir " + str(H / "Bajadas")] for x in ("abre descargas", "Nori, abre la carpeta de descargas", "open my downloads folder")))
es("«abre Zen y pon música» no busca una app con ese nombre", not A.ordenes_locales("abre zen y pon música", {}, aj))
es("saluda y dice que oye sin preguntarle a nadie", "Dime" in A.dato_local("¿me oyes?", aj) and A.dato_local("Hola, Nori", aj).startswith("Hola"))
es("«repite» sin nada antes no inventa", A.dato_local("repite", aj) == "")
A.callado_en = "Y lo demás."
es("«sigue» dice lo que le faltó", A.dato_local("sigue", aj) == "Y lo demás.")
A.callado_en = ""


# ── En el servicio, de principio a fin ──
def conversa(textos, tabla, seguir=2.0, **oido):
    """Una orden y lo que siga, con lo que se oye en cada vuelta. Devuelve el servicio y lo que se le preguntó a la IA."""
    ajustes(nombre="Nori", oido={"seguir": seguir, "espera": 1.0, **oido})
    A.olvidar_hilo()
    simulado(tabla)
    s = S.Servicio(fuente_audio=lambda: Fuente(silencio(0.3) + voz(0.8) + silencio(2)))
    s.oido, s.voz, s.pedidas, s.avisos = OidoVarios(textos), VozFalsa(False), [], []
    _at, _pub = s._atender, s.publicar
    s._atender = lambda x, **k: (s.pedidas.append(x), _at(x, **k))[1]
    s.publicar = lambda **k: (s.avisos.append(k["aviso"]) if k.get("aviso") else None, _pub(**k))[1]
    s.empezar(lambda: s._escuchar("orden"))
    esperar(s, limite=25)
    return s


DIEZ = {"hora es en tokio": {"tipo": "respuesta", "decir": "Son las diez.", "acciones": [], "buscar": None, "delegar": None},
        "comimos": {"tipo": "silencio", "decir": "", "acciones": [], "buscar": None, "delegar": None}}
s = conversa(["qué hora es en Tokio", "registrado como", "ajá"], DIEZ)
es("lo que no era con él no se atiende, no avisa nada y la respuesta sigue a la vista",
   s.pedidas == ["qué hora es en Tokio"] and s.estado["decir"] == "Son las diez." and s.estado["texto"] == "qué hora es en Tokio" and not s.avisos)
s = conversa(["qué hora es en Tokio", "ayer comimos con mis tíos en el centro"], DIEZ)
es("si la IA dice que no era con ella, tampoco contesta", s.estado["decir"] == "Son las diez." and s.estado["texto"] == "qué hora es en Tokio" and s.callo)
es("y eso no queda en el hilo", len(A.leer_hilo(A.ajustes(), A._lugar_id(A.lugar()))["turnos"]) == 1)
s = conversa(["espera un momento", "qué hora es en Tokio"], DIEZ, seguir=0)
es("«espera un momento»: se queda oyendo, callado", s.pedidas == ["qué hora es en Tokio"] and not s.avisos)
s = conversa(["Nolly.", "qué hora es en Tokio"], DIEZ, seguir=0)
es("solo su nombre: espera la orden en vez de preguntarle a la IA", s.pedidas == ["qué hora es en Tokio"])
s = conversa(["olvídalo"], DIEZ)
es("«olvídalo» termina sin decir nada", not s.pedidas and s.estado["estado"] == "reposo" and not s.avisos)
A.como_llego = ""
simulado(DIEZ)
r = A.atender("ayer comimos con mis tíos en el centro")
es("escrito a mano nunca se queda sin respuesta", r["tipo"] == "pregunta" and r["decir"])

# ── La pausa de una frase a medias ──
d = O.Detector(pausa=0.4, minimo_umbral=O.UMBRAL_MINIMO)
pcm = silencio(0.5) + voz(1.0) + silencio(3)
for i in range(0, len(pcm) - O.BYTES_CUADRO + 1, O.BYTES_CUADRO):
    if d.silencio == 5 and d.hablo:
        d.a_medias(d.ultima_voz, 1.5)
    if d.cuadro(pcm[i:i + O.BYTES_CUADRO]):
        break
es("si quedó a medias, la espera más", 1.4 <= d.silencio * O.SEG_CUADRO <= 1.6)

# ── El nivel va aparte ──
s = S.Servicio(fuente_audio=lambda: Fuente(b""))
s.publicar(estado="escuchando", nivel=0.0)
antes = (S.carpeta() / "estado.json").stat().st_mtime_ns
s.publicar(nivel=0.5, cierre=0.25)
es("mover la onda no reescribe el estado", (S.carpeta() / "estado.json").stat().st_mtime_ns == antes and S.ruta_nivel().read_text().split() == ["0.50", "0.25"])
es("una voz bajita se ve, el ruido no", O.viveza(100, 150) == 0 and O.viveza(400, 150) > 0.3 and O.viveza(9000, 150) == 1.0)

terminar("cuándo contestar")
