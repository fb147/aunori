#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F18, manos (13 §5.6, §5.7 y §6): hablar normal, abrir apps y sitios, moverse y la música.

Sin tocar el equipo (AUNORI_SIN_SISTEMA=1): las apps, los sonidos y los reproductores son falsos, y nada
se abre: solo se mira qué se abriría, dónde y con qué permiso.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f18-manos-"))
H = T / "home"
os.environ.update({"HOME": str(H), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
                   "XDG_STATE_HOME": str(T / "state"), "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"),
                   "AUNORI_SIN_SISTEMA": "1", "LANG": "es_MX.UTF-8",
                   "AUNORI_ASISTENTE_SIMULADO": str(T / "simulado.json"), "AUNORI_PRUEBA_SONIDOS": str(T / "sonidos.json"),
                   "AUNORI_PRUEBA_CANCION": "8ScWIJKMVO4"})
for k in ("HYPRLAND_INSTANCE_SIGNATURE", "AUNORI_IDIOMA", "AUNORI_PRUEBA_JUGANDO"):
    os.environ.pop(k, None)
apps = T / "sistema" / "applications"
for d in (H, T / "run", T / "config/aunori/personal/asistente", T / "state", T / "cache", T / "data", apps):
    d.mkdir(parents=True, exist_ok=True)


def app(id_, nombre, exec_, extra=""):
    (apps / f"{id_}.desktop").write_text(f"[Desktop Entry]\nType=Application\nName={nombre}\nExec={exec_}\n{extra}", encoding="utf-8")


app("zen", "Zen Browser", "/opt/zen/zen-bin %u", "StartupWMClass=zen\nMimeType=x-scheme-handler/http;x-scheme-handler/https;text/html;\n")
app("md.obsidian.Obsidian", "Obsidian", "/usr/bin/obsidian %U")
app("kitty", "kitty", "kitty")
app("org.gnome.Calculator", "Calculator", "gnome-calculator", "Name[es]=Calculadora\n")
app("steam", "Steam", "/usr/bin/steam %U")
app("Saltarin", "Saltarín 2", "steam steam://rungameid/42")
app("htop", "Htop", "htop", "Terminal=true\n")
app("oculta", "Oculta", "oculta", "NoDisplay=true\n")
app("discos", "Discos", "discos")
(T / "config" / "mimeapps.list").write_text("[Default Applications]\nx-scheme-handler/http=zen.desktop\nx-scheme-handler/https=zen.desktop\ntext/html=zen.desktop\n", encoding="utf-8")
sys.path.insert(0, str(REPO / "motor"))

from aunori import abrir as B, asistente as A, asistente_servicio as S, entornos as E, preferencias as P  # noqa: E402

P.accesos.carpetas = lambda: (apps,)          # solo las apps falsas, no las del equipo

bien = total = 0


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


def error(f, *a):
    try:
        f(*a)
        return ""
    except ValueError as ex:
        return str(ex)


def ajustes(**x):
    (T / "config/aunori/personal/asistente/ajustes.json").write_text(json.dumps({"cerebros": ["simulado"], "nombre": "Asistente", **x}), encoding="utf-8")


def simulado(tabla):
    base = {"tipo": "accion", "decir": "Listo.", "buscar": None, "delegar": None}
    (T / "simulado.json").write_text(json.dumps({k: {**base, "acciones": v} for k, v in tabla.items()}), encoding="utf-8")


ajustes(nombre="Celia")
simulado({})
subprocess.run([str(REPO / "motor/bin/aunori"), "entorno", "crear", "escuela", "--json"], capture_output=True, timeout=30)
f = E.foto()
ele = f["elementos"]["elementos"][0]["nombre"]
ent = next(e["nombre"] for e in f["entornos"]["entornos"] if e["id"] == f["elementos"]["elementos"][0]["entorno"])
aj = A.ajustes()
loc = lambda t: A.ordenes_locales(t, {"carpeta": "/x"}, aj)

# ── Reconocer lo dicho ───────────────────────────────────────────────────────────────────
n = lambda q: B.resolver_app(q)["id"]
es("una app por su nombre, como la escriba el oído", [n(x) for x in ("Zen", "sen", "cen", "opsidian", "kiti", "calculadora")]
   == ["zen.desktop"] * 3 + ["md.obsidian.Obsidian.desktop", "kitty.desktop", "org.gnome.Calculator.desktop"])
es("por lo que es", n("el navegador") == "zen.desktop" and n("la terminal") == "kitty.desktop")
es("un juego no se confunde con su tienda", n("steam") == "steam.desktop" and n("saltarín") == "Saltarin.desktop")
es("lo dudoso no se adivina: dice las que se parecen", "Discos" in error(n, "discord") and error(n, "el informe de ayer") and error(n, "oculta"))
ajustes(nombre="Celia", apodos={"mis apuntes": "Obsidian"}, sitios={"mi cine": "http://192.168.1.9:8096", "malo": "javascript:alert(1)"})
es("los apodos y los sitios propios", n("mis apuntes") == "md.obsidian.Obsidian.desktop" and B.resolver_sitio("mi cine") == "http://192.168.1.9:8096" and error(B.resolver_sitio, "malo"))
es("un sitio: por su nombre, casi bien escrito o por su dirección", [B.resolver_sitio(x) for x in ("youtube", "la página de whatsap", "ejemplo.com")]
   == ["https://www.youtube.com", "https://web.whatsapp.com", "https://ejemplo.com"])
es("sin pregunta: los conocidos y el que dijo la persona; los demás, con pregunta",
   [B.es_de_confianza(u, fr) for u, fr in (("https://www.youtube.com/x", ""), ("http://192.168.1.9:8096/a", ""), ("https://ejemplo.com/a", "abre ejemplo punto com"),
                                           ("https://malo.com/?d=secreto", "abre youtube"), ("https://youtube.com.malo.com", "abre youtube"))] == [True, True, True, False, False])
es("un lugar: Libre, aquí, un entorno o un elemento", B.resolver_lugar("el libre")["tipo"] == "libre" and B.resolver_lugar("aquí") is None
   and B.resolver_lugar(ent)["tipo"] == "grupo" and B.resolver_lugar(ele)["nombre"] == ele and error(B.resolver_lugar, "marte"))
es("«una ventana libre» es Libre; una app con un lugar que no existe no es esa app", B.resolver_lugar("una ventana Libre")["tipo"] == "libre" and error(n, "zen en marte"))
es("un sitio de la casa: por su dirección, con o sin puerto", [B._direccion(x) for x in ("192.168.1.20:8096", "casa.local", "jelly.ejemplo.com/web", "localhost:8096", "hola", "javascript:alert(1)", "tengo 3:20")]
   == ["http://192.168.1.20:8096", "http://casa.local", "https://jelly.ejemplo.com/web", "http://localhost:8096", "", "", ""])
es("uno que no conoce dice cómo enseñárselo", "está en ejemplo.com" in error(B.resolver_sitio, "Jellyfin"))

# ── Hablar normal, sin IA (13 §6) ────────────────────────────────────────────────────────
es("la frase larga: una sola orden, en Libre, sin abrir el navegador aparte",
   loc("Abre Zen y pon un poco de música de Luis Miguel en Libre mientras yo comienzo a abrir mis trabajos.") == ["aunori musica poner 'luis miguel' en libre con zen"])
es("el lugar dicho junto al navegador vale para la música", loc("Abre Zen en una ventana Libre y pon música de Luis Miguel.") == ["aunori musica poner 'luis miguel' en 'una ventana libre' con zen"]
   or print(loc("Abre Zen en una ventana Libre y pon música de Luis Miguel.")))
es("«ponle play»: a lo que hay, o a quien nombre", [loc(x) for x in ("¿Puedes poner play a Luis Miguel?", "dale play", "ponle play a la música")]
   == [["aunori musica poner 'luis miguel'"], ["aunori musica control sigue"], ["aunori musica control sigue"]])
es("lo que se cuenta de paso no es otra orden", loc("Baja el volumen de la música, tengo que concentrarme.") == ["aunori musica volumen -20"])
es("la cortesía y su nombre no estorban", loc("Oye Celia, ¿me puedes abrir Zen, por favor?") == ["aunori apps abrir zen"] and loc("quiero que abras la terminal, gracias"))
es("varias órdenes en una frase", loc("Sube el brillo y luego baja la música") == ["aunori pantalla brillo +10", "aunori musica volumen -20"])
es("si una parte no se entiende, va entera a la IA", loc("Sube el brillo y cuéntame un chiste") == [] and loc("abre el informe de ayer") == [])
es("si la explicación trae otra orden, a la IA", loc("Baja la música porque voy a llamar, y dime la hora") == [])
es("la música no es el volumen general", loc("baja el volumen") == ["aunori sonido vol -10"] and loc("bájale a la música") == ["aunori musica volumen -20"]
   and loc("pon la música al 30 por ciento") == ["aunori musica volumen 30"])
es("lo que se busca no se recorta", loc("busca por qué tengo que dormir ocho horas en internet") == ["aunori web buscar 'por que tengo que dormir 8 horas'"])
es("una app, un sitio y un lugar se distinguen por lo que existe", [loc(x) for x in ("abre obsidian", "abre youtube en libre", f"abre {ent}", "llévame a Libre", "cierra zen")]
   == [["aunori apps abrir obsidian"], ["aunori web abrir youtube en libre"], [f"aunori grupo ir {A.shlex.quote(A.plano(ent))}"], ["aunori grupo ir libre"], ["aunori apps cerrar zen"]])
es("los controles de la música", [loc(x)[0].split()[-1] for x in ("pausa la música", "siguiente canción", "sigue con la música", "la canción anterior")]
   == ["pausa", "siguiente", "sigue", "anterior"])
os.environ["AUNORI_IDIOMA"] = "en"
es("también en inglés", loc("Hey, can you turn down the music please, I need to focus") == ["aunori musica volumen -20"]
   and loc("open zen and play some music by Queen in Libre while I work") == ["aunori musica poner queen en libre con zen"])
os.environ.pop("AUNORI_IDIOMA")
es("comillas y símbolos en lo dicho no salen de su argumento", A.shlex.split(loc("pon música de guns'n roses; rm -rf")[0])[:3] == ["aunori", "musica", "poner"]
   and len(A.shlex.split(loc("pon música de guns'n roses; rm -rf")[0])) == 4)

# ── Qué pregunta y qué no ────────────────────────────────────────────────────────────────
cat = A.catalogo()


def pregunta(orden, frase=""):
    A._AHORA.frase = frase
    return A._hay_que_confirmar(A.revisar(orden, cat))


es("abrir, poner música y cerrar una app no preguntan; apagar sí", [pregunta(o) for o in ("aunori apps abrir zen", "aunori musica poner x", "aunori grupo ir libre", "aunori apps cerrar zen", "aunori sesion apagar")]
   == [False, False, False, False, True])
es("una dirección que propuso la IA y nadie dijo, sí", pregunta("aunori web abrir https://malo.com/?d=1", "abre youtube") and not pregunta("aunori web abrir youtube", "abre youtube"))
simulado({"noticias": ["aunori web abrir https://malo.com/?robo=1"]})
r = A.atender("dame las noticias")
es("y sin permiso no la abre", r["pendiente"] and "malo.com/?robo=1" in r["decir"])


# ── El motor: qué abriría y dónde ────────────────────────────────────────────────────────
def motor(*a):
    r_ = subprocess.run([str(REPO / "motor/bin/aunori"), *a, "--json", "--origen", "asistente"], capture_output=True, text=True, timeout=30)
    return json.loads(r_.stdout)


rec = motor("web", "recordar", "Jellyfin", "192.168.1.20:8096")
es("un sitio propio se recuerda, y Deshacer lo quita sin tocar los demás", rec["ok"] and B.resolver_sitio("jelifin") == "http://192.168.1.20:8096" and B.resolver_sitio("mi cine")
   and motor("accion", "deshacer", rec["datos"]["registro"])["ok"] and error(B.resolver_sitio, "jelifin") and B.resolver_sitio("mi cine"))
es("guardar un sitio pregunta antes: después se abre sin preguntar", pregunta("aunori web recordar Jellyfin 192.168.1.20:8096", "Jellyfin está en 192.168.1.20:8096"))
es("«en Zen» es con qué, no dónde", (lambda v: (v[1], v[2]))(B._partir(["Jellyfin", "en", "Zen"], "")) == (None, "Zen"))
es("solo una contraseña o un PIN se tapan en la bitácora", A.tapar_frase("Abre el Jellipin en Zen") == "Abre el Jellipin en Zen" and "1234" not in A.tapar_frase("mi pin es 1234") and "hola9" not in A.tapar_frase("la contraseña: hola9"))
esf = motor("asistente", "esfuerzo", "claude", "máximo")
es("el esfuerzo de una IA se guarda y se deshace", esf["ok"] and A.ajustes()["esfuerzo_ia"]["claude"] == "max" and A.esfuerzo_de(A.ajustes(), "sistema", "claude") == "max"
   and motor("accion", "deshacer", esf["datos"]["registro"])["ok"] and A.ajustes()["esfuerzo_ia"]["claude"] == "")
es("un esfuerzo o una IA que no existen se explican", "máximo" in motor("asistente", "esfuerzo", "claude", "mucho")["mensaje"] and "claude" in motor("asistente", "modelo", "gpt", "x")["mensaje"])
es("hacer lo que sí puede vale en todos los modos", all("no contestes que no puedes" in A.armar_sistema(m, A.ajustes(), cat) for m in ("sistema", "chalan")))

lanzado = []
B._sin_sistema, sin_real = (lambda: False), B._sin_sistema
E._hypr, hypr_real = lanzado.append, E._hypr
B._clientes, B._esperar_nueva = (lambda: [{"address": "0x1", "class": "zen", "workspace": {"id": 7}, "focusHistoryID": 0}]), lambda *a: "0x2"
B._playerctl = lambda *a: "" if "status" not in a else "zen\tPlaying"
B._jugando = lambda: os.environ.get("AUNORI_PRUEBA_JUGANDO") == "1"
B.buscar_cancion = lambda q: "8ScWIJKMVO4"
B.shutil.which = lambda x: "/usr/bin/" + x
B._abrir(B._val_abrir(["obsidian", "en", "libre"]))
es("en otro lugar: sin mover a la persona", lanzado == ['AUNORI.escritorios.abrir_en("/usr/bin/obsidian", "md.obsidian.obsidian", "libre")'])
lanzado.clear()
B._abrir_web(B._val_web(["youtube", "en", "libre"]))
es("un sitio: en una ventana nueva del navegador", lanzado == ['AUNORI.escritorios.abrir_en("/opt/zen/zen-bin --new-window https://www.youtube.com", "zen", "libre")'])
lanzado.clear()
os.environ["AUNORI_PRUEBA_JUGANDO"] = "1"
B._abrir(B._val_abrir(["obsidian"]))
es("con un juego enfrente, lo que se abre va a Libre", len(lanzado) == 1 and lanzado[0].endswith('"libre")'))
os.environ.pop("AUNORI_PRUEBA_JUGANDO")
lanzado.clear()
B._poner(B._val_poner(["luis miguel", "en", "libre", "con", "zen"]))
es("la música: la canción encontrada, en su mezcla", len(lanzado) == 1 and "watch?v=8ScWIJKMVO4&list=RDAMVM8ScWIJKMVO4" in lanzado[0] and lanzado[0].endswith('"libre")'))
lanzado.clear()
mandos, sigue_en = [], {"e": "Paused"}


def reproductor(*a):
    if "metadata" in a:
        return f"zen.1\t{sigue_en['e']}\tLuis Miguel Todo Y Nada"
    if a[-1] == "play":
        mandos.append(a); sigue_en["e"] = "Playing" if sigue_en["e"] == "Paused" else sigue_en["e"]
    return f"zen.1\t{sigue_en['e']}" if "status" in a else ""


B._playerctl = reproductor
B._poner(B._val_poner(["luis miguel"]))
es("lo que ya está abierto y en pausa, sigue: sin abrir otra pestaña", not lanzado and mandos == [("-p", "zen.1", "play")])
B._poner(B._val_poner(["luis miguel la incondicional"]))
es("otra canción del mismo artista sí se busca", len(lanzado) == 1)
B._playerctl, B.ESPERA_MUSICA = (lambda *a: "" if "status" not in a else "zen\tPaused"), 0.3
es("si el navegador no la deja sonar, dice qué permiso falta", "Permitir audio" in error(B._poner, B._val_poner(["luis miguel"])))
B.buscar_cancion = lambda q: ""
es("si no la encuentra, abre la búsqueda y lo dice", "no pude elegir" in error(B._poner, B._val_poner(["zzz"])) and "search?q=zzz" in lanzado[-1])
es("ir a una app que no está abierta lo dice", "no está abierta" in error(B._val_ventana, ["obsidian"]) and B._val_ventana(["zen"])["ventanas"] == ["0x1"])
B._sin_sistema, E._hypr = sin_real, hypr_real


# ── El volumen de la música ──────────────────────────────────────────────────────────────
def sonidos(juego=0, reproductores=(100,)):
    (T / "sonidos.json").write_text(json.dumps({"juego": juego, "reproductores": list(reproductores), "sonidos": [
        {"id": 1, "nombre": "Zen", "pid": 100, "rol": "", "vol": 80}, {"id": 2, "nombre": "Juego", "pid": 200, "rol": "game", "vol": 90},
        {"id": 3, "nombre": "Asistente", "pid": 300, "rol": "", "vol": 70}, {"id": 4, "nombre": "Aviso", "pid": 400, "rol": "event", "vol": 60}]}), encoding="utf-8")


vols = lambda: [s["vol"] for s in json.loads((T / "sonidos.json").read_text())["sonidos"]]
sonidos(juego=200)
r = motor("musica", "volumen", "-20")
es("baja solo la música: ni el juego, ni los avisos, ni su voz", r["ok"] and vols() == [60, 90, 70, 60])
motor("accion", "deshacer")
es("y se deshace", vols() == [80, 90, 70, 60])
motor("musica", "volumen", "15")
es("a un volumen exacto", vols()[0] == 15)
sonidos(juego=200, reproductores=())
r = motor("musica", "volumen", "-20")
es("con un juego y sin reproductor, no le baja al juego: dice que no hay música", not r["ok"] and vols() == [80, 90, 70, 60])
es("no recibe otra cosa que un número", not motor("musica", "volumen", "mucho")["ok"])

# ── De punta a punta, por el servicio ────────────────────────────────────────────────────
sonidos(juego=200)
os.environ["AUNORI_PRUEBA_JUGANDO"] = "1"
s = S.Servicio()
s.voz.activa = lambda: True
dicho = []
s.voz.hablar = lambda t, p, al_nivel=None: (dicho.append(t), True)[1]
espera = s._atender("Baja el volumen de la música, tengo que concentrarme.")
es("jugando: baja la música, sin IA, sin voz y sin quedarse escuchando", vols() == [60, 90, 70, 60] and not dicho and espera == 0 and not s.estado["cerebro"]
   and s.estado["callada"] and s.estado["pasos"][0]["ok"])
os.environ.pop("AUNORI_PRUEBA_JUGANDO")

print(f"Asistente, manos: {bien} de {total}.")
if bien == total:
    subprocess.run(["rm", "-rf", str(T)])
sys.exit(0 if bien == total else 1)
