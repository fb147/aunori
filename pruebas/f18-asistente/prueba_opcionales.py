#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F18: los opcionales del asistente (13, fase 5) en carpetas XDG temporales: ver la pantalla (§5.5),
el modo juego (§7.5), la palabra clave (§10.5) y las respuestas de Claude Code en voz alta (§10.6).

Ninguna prueba llama a una IA, toma una captura de verdad ni abre el micrófono: el cerebro es el simulado,
y la ventana, la captura y el texto que se lee en ella se cambian por falsos dentro del motor.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f18-opcionales-"))
H = T / "home"
ENV = {**os.environ, "HOME": str(H), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
       "XDG_STATE_HOME": str(T / "state"), "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"),
       "AUNORI_SIN_SISTEMA": "1", "LANG": "es_MX.UTF-8", "AUNORI_ASISTENTE_SIMULADO": str(T / "simulado.json")}
for k in ("HYPRLAND_INSTANCE_SIGNATURE", "AUNORI_IDIOMA"):
    ENV.pop(k, None)
for d in ("home", "run", "config", "state", "cache", "data"):
    (T / d).mkdir()
bien = total = 0


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


def aunori(*a):
    r = subprocess.run([str(REPO / "motor/bin/aunori"), *a, "--json"], env=ENV, capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"ok": False, "mensaje": r.stderr.strip()}


def motor(codigo, entrada=None):
    """Python dentro del motor; lo que imprime como JSON en la última línea."""
    r = subprocess.run([sys.executable, "-IB", "-c", "import sys, json; sys.path.insert(0, sys.argv[1]); " + codigo,
                        str(REPO / "motor")], env=ENV, capture_output=True, text=True, input=entrada)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        print("   motor:", (r.stderr or r.stdout).strip()[-600:])
        return None


def simulado(tabla):
    (T / "simulado.json").write_text(json.dumps(tabla, ensure_ascii=False), encoding="utf-8")


def resp(tipo="respuesta", decir="Listo.", acciones=(), ver=False):
    return {"tipo": tipo, "decir": decir, "acciones": list(acciones), "buscar": None, "delegar": None,
            "leer": [], "biografia": [], "historia": None, "idea": None, "ver": ver}


def ajustes(d):
    p = T / "config/aunori/personal/asistente/ajustes.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"cerebros": ["simulado"], "nombre": "Asistente", **d}, ensure_ascii=False), encoding="utf-8")


# Dentro del motor: una ventana, una captura y un texto falsos, y lo que recibe la IA queda anotado
FALSOS = """
from aunori import asistente as A, cerebros as C
VENT = {"titulo": "Terminal — error", "clase": CLASE, "id": "1", "x": 0, "y": 0, "w": 800, "h": 600}
A.ventana_info = lambda: VENT
tomadas = []
orden = []
def tomar(v, aj):
    p = A.carpeta_vista() / ("falsa%d.png" % len(tomadas)); p.write_bytes(b"png"); tomadas.append(p); orden.append("toma"); return p
MON = [{"nombre": "A", "x": 0, "y": 0, "w": 100, "h": 50, "foco": True, "espacios": [1, 0]}, {"nombre": "B", "x": 100, "y": 0, "w": 100, "h": 50, "foco": False, "espacios": [2, 0]}]
A.pantallas_info = lambda: MON
A.tomar_pantallas = lambda cuales, aj: (orden.append([m["nombre"] for m in cuales]), tomar(None, aj))[1]
A.al_mirar = lambda que, dicho: orden.append((que, dicho))
A.tomar_vista = tomar
A.texto_de_imagen = lambda p: "Error 42: disco lleno"
recibido = []
_orig = C.preguntar
def preguntar(*a, **k):
    recibido.append({"imagen": str(k.get("imagen") or ""), "mensaje": a[2]})
    return _orig(*a, **k)
C.preguntar = preguntar
"""


def con_falsos(clase, codigo):
    return motor(f"CLASE = {clase!r}\n" + FALSOS + codigo)


# ── Ver la pantalla (13 §5.5) ────────────────────────────────────────────────────────────
simulado({"error": [resp(decir="", ver=True), resp(decir="Se llenó el disco.")]})
DESPUES = ("print(json.dumps({'vio': r.get('vio'), 'avisos': r['avisos'], 'decir': r['decir'], "
           "'tomadas': [str(p) for p in tomadas], 'quedan': [p.name for p in A.carpeta_vista().iterdir()], "
           "'recibido': recibido, 'orden': orden}))")

ajustes({"datos": {"capturas": "no"}})
v = con_falsos("kitty", "r = A.atender('me sale un error', confirmar=lambda p: True)\n" + DESPUES)
es("con capturas en no, «ver» no toma nada y la IA responde sin verla",
   v and not v["tomadas"] and not v["vio"] and any("No veo la pantalla" in a for a in v["avisos"])
   and v["decir"] == "Se llenó el disco." and "no permite ver" in v["recibido"][-1]["mensaje"])
es("con capturas en no, a la IA no se le ofrece ver", v and "Puedes ver la pantalla" not in v["recibido"][0]["mensaje"])

NO_PREGUNTA = "confirmar=lambda p: orden.append('PREGUNTA')"
ajustes({})
v = con_falsos("kitty", f"r = A.atender('me sale un error', {NO_PREGUNTA})\n" + DESPUES)
es("de fábrica mira sin pedir permiso, y avisa antes de tomarla",
   v and v["orden"] == [["Mirando la ventana «Terminal — error»…", "Miro la ventana."], "toma"] and v["decir"] == "Se llenó el disco.")
simulado({"escritorio": [resp(decir="Falta el informe.")], "pantallas": [resp(decir="Dos.")], "monitor": [resp(decir="", ver="pantalla"), resp(decir="Bien.")]})
v = con_falsos("kitty", f"r = A.atender('mira mi escritorio y dime qué falta', {NO_PREGUNTA})\n" + DESPUES)
es("«mira mi escritorio»: ve todo el monitor desde la primera pregunta, sin una vuelta de más",
   v and v["orden"] == [["Mirando tu pantalla…", "Miro tu pantalla."], ["A"], "toma"] and len(v["recibido"]) == 1
   and v["recibido"][0]["imagen"] == v["tomadas"][0] and v["vio"] == "Vio tu pantalla" and v["quedan"] == [])
v = con_falsos("kitty", f"r = A.atender('mira mis dos pantallas', {NO_PREGUNTA})\n" + DESPUES)
es("«mis dos pantallas»: los dos monitores en una imagen", v and v["orden"][1:] == [["A", "B"], "toma"] and v["vio"] == "Vio tus pantallas")
v = con_falsos("kitty", f"r = A.atender('mi monitor se siente raro', {NO_PREGUNTA})\n" + DESPUES)
es("si la frase no lo dice, la IA lo pide y también se avisa", v and v["orden"][:2] == [["Mirando tu pantalla…", "Miro tu pantalla."], ["A"]] and len(v["recibido"]) == 2)
v = con_falsos("kitty", f"A.bloqueada = lambda: True\nr = A.atender('mira mi escritorio', {NO_PREGUNTA})\n" + DESPUES)
es("con la pantalla bloqueada no mira", v and v["orden"] == [] and "bloqueada" in v["recibido"][0]["mensaje"])
v = motor("""
from aunori import asistente as A
from pathlib import Path
from PIL import Image
aj = A.ajustes()
CL = [{"at": [120, 10], "size": [20, 20], "mapped": True, "hidden": False, "class": "org.keepassxc.KeePassXC", "workspace": {"id": 2}},
      {"at": [10, 10], "size": [20, 20], "mapped": True, "hidden": False, "class": "KeePassXC", "workspace": {"id": 9}},
      {"at": [60, 10], "size": [20, 20], "mapped": True, "hidden": False, "class": "kitty", "workspace": {"id": 1}}]
MO = [{"name": "A", "x": 0, "y": 0, "width": 200, "height": 100, "scale": 2, "focused": True, "activeWorkspace": {"id": 1}, "specialWorkspace": {"id": 0}},
      {"name": "B", "x": 100, "y": 0, "width": 50, "height": 100, "scale": 1, "transform": 1, "activeWorkspace": {"id": 2}, "specialWorkspace": {"id": 0}}]
A._hypr = lambda q: {"clients": CL, "monitors": MO}.get(q)
def foto(ops):
    p = A.carpeta_vista() / "real.jpg"; Image.new("RGB", (400, 100), (255, 255, 255)).save(p); return p
A._tomar = foto
p = A.tomar_pantallas(A.pantallas_info(), aj)
im = Image.open(p); oscuro = lambda x, y: im.getpixel((x, y))[0] < 40
sal = {"mon": [(m["nombre"], m["w"], m["h"]) for m in A.pantallas_info()], "tapa": oscuro(260, 40), "otras": oscuro(140, 40) or oscuro(40, 40)}
A._hypr = lambda q: None if q == "clients" else MO
sal["sin_saber"] = A.tomar_pantallas(A.pantallas_info(), aj) is None and not (A.carpeta_vista() / "real.jpg").exists()
print(json.dumps(sal))""")
es("en la pantalla completa, el gestor de contraseñas a la vista sale tapado y lo demás no",
   v and v["mon"] == [["A", 100, 50], ["B", 100, 50]] and v["tapa"] and not v["otras"])
es("si no se puede saber qué tapar, no se toma", v and v["sin_saber"])
v = motor(r"""
from aunori import sonando as M
M._playerctl = lambda *a: "zen\tPaused\tLuna\tAna\tNoche\nvlc\tPaused\tVieja\t\t\nmpv\tPlaying\tMar\t\tMar\n"
antes = M.que_suena(); M._PAUSADOS[:] = ["zen"]; print(json.dumps([antes, M.que_suena()]))""")
es("sabe qué canción suena, aunque ella la haya pausado para escuchar; lo que ya estaba en pausa, no",
   v == ["Mar", "Luna — Ana (Noche); Mar"])
v = motor("from aunori import palabra as P; print(json.dumps([bool(P.coincide(t, 'Nori')[0]) for t in ('Nori.', 'Nory, abre Zen', 'Oya, Nori', 'Norri', 'No, ríete', 'No oí', 'Novia', 'Noria', 'Lori')]))")
es("«Nori» se reconoce como se escriba, y lo parecido no", v == [True] * 4 + [False] * 5)
v = motor("from aunori import asistente as A; print(json.dumps([A.quiere_mirar(f) for f in ('¿Qué ves?', 'mira la pantalla', "
          "'look at my screens', 'no mires mi pantalla', 'mira la carpeta del escritorio', 'cierra la ventana', 'baja el brillo de la pantalla', 'ayúdame con esto')]))")
es("se nota cuándo pide mirar, y cuándo no", v == ["ventana", "pantalla", "todas", "", "", "", "", ""])
simulado({"error": [resp(decir="", ver=True), resp(decir="Se llenó el disco.")]})

ajustes({"datos": {"capturas": "preguntar"}})
v = con_falsos("kitty", "pedidos = []\nr = A.atender('me sale un error', confirmar=lambda p: (pedidos.extend(x['orden'] for x in p), False)[1])\n"
               + DESPUES.replace("'recibido': recibido", "'recibido': recibido, 'pedidos': pedidos"))
es("con «preguntar», pide permiso nombrando la ventana", v and v["pedidos"] == ["Ver la ventana «Terminal — error»"])
es("sin permiso no toma la captura", v and not v["tomadas"] and "no dio permiso" in v["recibido"][-1]["mensaje"])
es("con capturas, a la IA se le ofrece ver", v and "Puedes ver la pantalla" in v["recibido"][0]["mensaje"])

v = con_falsos("kitty", "r = A.atender('me sale un error', confirmar=lambda p: True)\n" + DESPUES)
es("con permiso, toma solo la ventana activa y se la manda a la IA con su texto",
   v and len(v["tomadas"]) == 1 and v["recibido"][-1]["imagen"] == v["tomadas"][0]
   and "Error 42: disco lleno" in v["recibido"][-1]["mensaje"] and v["vio"] == "Vio la ventana «Terminal — error»")
es("la captura no queda en disco", v and v["quedan"] == [])
es("la primera pregunta no lleva imagen", v and v["recibido"][0]["imagen"] == "")
bit = [p for p in H.rglob("*.md") if "Vio la ventana «Terminal — error»" in p.read_text(encoding="utf-8")]
es("la bitácora anota que vio la ventana, sin su texto",
   bit and "Error 42" not in bit[0].read_text(encoding="utf-8"))

ajustes({"datos": {"capturas": "sí"}})
v = con_falsos("org.keepassxc.KeePassXC", "r = A.atender('qué dice este error', confirmar=lambda p: True)\n" + DESPUES)
es("un gestor de contraseñas nunca se mira, aunque se permita", v and not v["tomadas"]
   and any("no se mira" in a for a in v["avisos"]))
ajustes({"datos": {"capturas": "sí", "capturas_nunca": ["kitty"]}})
v = con_falsos("kitty", "r = A.atender('qué dice este error', confirmar=lambda p: True)\n" + DESPUES)
es("datos.capturas_nunca se suma a las de fábrica", v and not v["tomadas"])
ajustes({"datos": {"capturas": "sí"}})
v = con_falsos("kitty", "r = A.atender('qué dice este error', simular=True)\n" + DESPUES)
es("con --simular no toma la captura", v and not v["tomadas"] and any("Miraría: Ver la ventana" in a for a in v["avisos"]))

# ── Modo juego (13 §7.5) ─────────────────────────────────────────────────────────────────
JUEGO = "A.juego_enfrente = lambda: {'id': 'steam-367520', 'nombre': 'Hollow Knight'}\n"
v = motor("from aunori import asistente as A; cat = A.catalogo(); s = A.armar_sistema('juego', A.ajustes(), "
          "{k: x for k, x in cat.items() if k[0] in A.areas_modo('juego')}); "
          "print(json.dumps([sorted(A.areas_modo('juego')), A.areas_modo('sistema'), 'aunori sonido vol' in s, "
          "'aunori entorno' in s, '<!--' in s, 'abrir <ruta' in s]))")
es("el modo juego solo puede usar sonido, música, pantalla, avisos, capturas, temporizador y abrir",
   v and v[0] == ["abrir", "avisos", "captura", "musica", "pantalla", "sonido", "temporizador"] and v[1] is None)
es("su catálogo no trae entornos, y la línea de acciones no le llega a la IA", v and v[2] and not v[3] and not v[4] and v[5])

simulado({"jefe": resp("accion", "Listo.", acciones=["aunori sonido vol 40", "aunori entorno crear escuela",
                                                     "abrir https://hollowknight.wiki"])})
ajustes({"juego": {"activo": True}})
v = con_falsos("steam_app_367520", JUEGO + "r = A.atender('cómo venzo al jefe', simular=True)\n"
               "print(json.dumps({'modo': r['modo'], 'msg': recibido[0]['mensaje'], "
               "'pasos': [(p['orden'], p.get('descartada', ''), p.get('confirmar', False)) for p in r['pasos']]}))")
es("con un juego enfrente y el modo juego encendido, el turno va en modo juego", v and v["modo"] == "juego")
es("la IA sabe a qué se juega", v and "Jugando: Hollow Knight" in v["msg"])
es("en modo juego, sonido pasa, un entorno se descarta y una web pide confirmación",
   v and v["pasos"][0][1] == "" and "catálogo" in v["pasos"][1][1] and v["pasos"][2][1] == "" and v["pasos"][2][2])
ajustes({})
v = con_falsos("steam_app_367520", JUEGO + "r = A.atender('cómo venzo al jefe', simular=True)\nprint(json.dumps(r['modo']))")
es("apagado (de fábrica), con un juego enfrente es el asistente del sistema", v == "sistema")
ajustes({"juego": {"activo": True}})
v = con_falsos("steam_app_367520", JUEGO + "A.atender('modo ideas')\nr = A.atender('cómo venzo al jefe', simular=True)\n"
               "print(json.dumps(r['modo']))")
es("si la persona entró a otro modo, manda ese", v == "ideas")

v = motor("from aunori import dictado as D, juegos as J; J.listar = lambda: [{'id': 'epic-x', 'nombre': 'Rancho de Prueba 2'}]; "
          "a = D.Escritor({'class': 'steam_app_367520', 'title': 'Hollow Knight'}); "
          "b = D.Escritor({'class': 'x', 'title': 'Rancho de Prueba 2'}); c = D.Escritor({'class': 'zen', 'title': 'Rancho de Prueba 2 — wiki'}); "
          "print(json.dumps([a.juego, a.escribir('hola'), b.juego, c.juego]))")
es("el dictado no escribe en la ventana de un juego, y una wiki del juego no cuenta como juego",
   v and v[0] and v[1] == [False, "El dictado no escribe en un juego."] and v[2] and not v[3])

# ── Ajustes › Asistente ──────────────────────────────────────────────────────────────────
ajustes({})
a = aunori("asistente", "capturas", "preguntar")
b = aunori("asistente", "juego", "sí")
v = motor("from aunori import asistente as A; aj = A.ajustes(); print(json.dumps([aj['datos']['capturas'], aj['juego']['activo']]))")
es("Ajustes cambia «Ver la pantalla» y «Modo juego»", a.get("ok") and b.get("ok") and v == ["preguntar", True])
d = aunori("accion", "deshacer", (a.get("datos") or {}).get("registro", ""))
v = motor("from aunori import asistente as A; print(json.dumps(A.ajustes()['datos']['capturas']))")
es("Deshacer regresa las capturas a como venían de fábrica", d.get("ok") and v == "sí")
es("un valor que no existe se rechaza", not aunori("asistente", "capturas", "a-veces").get("ok"))

# ── Las respuestas de Claude Code en voz alta (13 §10.6) ──────────────────────────────────
SET = H / ".claude/settings.json"
SET.parent.mkdir(parents=True, exist_ok=True)
AJENO = {"model": "opus", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "notify-send listo"}]}],
                                    "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "revisar.sh"}]}]}}
SET.write_text(json.dumps(AJENO), encoding="utf-8")
VOZ = "from aunori import voz as V; V.Voz.activa = lambda self: True\n"
v = motor(VOZ + "from aunori import asistente_ajustes, acciones as X; r = X.ejecutar(X.buscar('asistente', 'claude-code'), ['siempre'], origen='cli'); "
          "print(json.dumps({'ok': r.ok, 'msg': r.mensaje, 'reg': (r.datos or {}).get('registro', '')}))")
d = json.loads(SET.read_text(encoding="utf-8"))
nuestros = [h for g in d["hooks"]["Stop"] for h in g["hooks"] if h["command"].endswith(" claude-code")]
es("encenderlo agrega el gancho Stop de Aunori", v and v["ok"] and len(nuestros) == 1)
es("y deja igual lo demás de settings.json", d["model"] == "opus" and d["hooks"]["PreToolUse"] == AJENO["hooks"]["PreToolUse"]
   and {"type": "command", "command": "notify-send listo"} in [h for g in d["hooks"]["Stop"] for h in g["hooks"]])
v2 = motor(VOZ + "from aunori import asistente_ajustes, acciones as X; r = X.ejecutar(X.buscar('asistente', 'claude-code'), ['sin-verla'], origen='cli'); "
           "print(json.dumps(r.ok))")
d = json.loads(SET.read_text(encoding="utf-8"))
v4 = motor(VOZ + "from aunori import asistente_ajustes, acciones as X; r = X.deshacer(origen='cli'); "
           "from aunori import asistente as A, claude_code as C; print(json.dumps([r.ok, A.ajustes()['voz'].get('claude_code'), C.gancho_puesto()]))")
es("Deshacer regresa la opción anterior con su gancho", v4 == [True, "siempre", True])
es("cambiar de opción no duplica el gancho", v2 and sum(h["command"].endswith(" claude-code") for g in d["hooks"]["Stop"] for h in g["hooks"]) == 1)
v3 = motor(VOZ + "from aunori import asistente_ajustes, acciones as X; r = X.ejecutar(X.buscar('asistente', 'claude-code'), ['no'], origen='cli'); "
           "print(json.dumps(r.ok))")
es("apagarlo quita solo el suyo", v3 and json.loads(SET.read_text(encoding="utf-8")) == AJENO)
SET.write_text("{ esto no es json", encoding="utf-8")
v = motor(VOZ + "from aunori import asistente_ajustes, acciones as X; r = X.ejecutar(X.buscar('asistente', 'claude-code'), ['siempre'], origen='cli'); "
          "print(json.dumps([r.ok, r.mensaje]))")
es("con un settings.json roto no escribe nada", v and not v[0] and SET.read_text(encoding="utf-8") == "{ esto no es json")
SET.unlink()
v = motor("from aunori import voz as V; V.Voz.activa = lambda self: False\nfrom aunori import asistente_ajustes, acciones as X; "
          "r = X.ejecutar(X.buscar('asistente', 'claude-code'), ['siempre'], origen='cli'); print(json.dumps([r.ok, r.mensaje]))")
es("sin una voz elegida no se enciende", v and not v[0] and "voz" in v[1] and not SET.exists())

ENTRADA = json.dumps({"hook_event_name": "Stop", "last_assistant_message": "Listo: cambié `a/b/c.py`.\n```\ncódigo\n```"})
v = motor("from aunori import claude_code as C; C.ventana_de_proceso = lambda: {'address': '0x1'}; C.ventana_activa = lambda: '0x2'; "
          "e = sys.stdin.read(); print(json.dumps([C.que_decir(e, 'siempre'), C.que_decir(e, 'no')]))", entrada=ENTRADA)
es("dice la respuesta sin el código, y apagado no dice nada", v == ["Listo: cambié c.py.", ""])
v = motor("from aunori import claude_code as C; C.ventana_de_proceso = lambda: {'address': '0x1'}; C.ventana_activa = lambda: '0x1'; "
          "e = sys.stdin.read(); print(json.dumps(C.que_decir(e, 'sin_verla')))", entrada=ENTRADA)
es("«si no la veo»: con la terminal enfrente, calla", v == "")
v = motor("from aunori import claude_code as C; C.ventana_de_proceso = lambda: None; "
          "e = sys.stdin.read(); print(json.dumps(C.que_decir(e, 'siempre')))", entrada=ENTRADA)
es("lo que no responde en una terminal (un encargo, un script) no se dice", v == "")
v = motor("import os; os.environ['AUNORI_CEREBRO'] = '1'\nfrom aunori import claude_code as C; C.ventana_de_proceso = lambda: {'address': '0x1'}; "
          "e = sys.stdin.read(); print(json.dumps(C.que_decir(e, 'siempre')))", entrada=ENTRADA)
es("las preguntas del propio asistente a claude -p nunca se dicen", v == "")
v = motor("from aunori import cerebros as C; import subprocess; vistos = []; "
          "real = subprocess.Popen; subprocess.Popen = lambda *a, **k: (vistos.append(k['env'].get('AUNORI_CEREBRO')), real(*a, **k))[1]; "
          "C._correr(['true'], 5); print(json.dumps(vistos))")
es("el cerebro marca sus llamadas para que el gancho las ignore", v == ["1"])
r = subprocess.run([str(REPO / "motor/bin/aunori-asistente"), "claude-code"], input="no es json", env=ENV,
                   capture_output=True, text=True, timeout=20)
es("el gancho con una entrada rota regresa 0, sin salida", r.returncode == 0 and not r.stdout.strip())
largo = "Una frase con varias palabras. " * 40
v = motor("from aunori import claude_code as C; t = C.para_oir(sys.stdin.read()); print(json.dumps([len(t), t[-40:]]))", entrada=largo)
es("lo largo se corta en una frase y avisa que sigue en la terminal",
   v and v[0] <= 540 and v[1].endswith("El resto está en la terminal."))

# ── La palabra clave (13 §10.5) ──────────────────────────────────────────────────────────
v = motor("from aunori import palabra as P\n"
          "c = [P.coincide(t, 'Asistente') for t in ['Asistente.', 'asistenta', 'Asistir a clase', 'Oye, asistente, baja el volumen', "
          "'Asistente, ¿qué hora es?', 'el asistente dijo', 'hola']]\n"
          "print(json.dumps([c, P.coincide('Hey Jarvis abre Descargas', 'hey jarvis'), P.la_palabra({'nombre': 'Viernes'}), "
          "P.la_palabra({'nombre': 'Viernes', 'palabra': {'palabra': 'Computadora'}})]))")
es("«Asistente» y «Asistenta» despiertan; «asistir» no; la palabra debe ir al principio (tras un saludo)",
   v and [x[0] for x in v[0]] == [True, True, False, True, True, False, False])
es("con la orden detrás, la orden pasa sin el nombre", v and v[0][3][1] == "baja el volumen" and v[0][4][1] == "¿qué hora es?")
es("la palabra puede ser de varias, y vacía es su nombre", v and v[1] == [True, "abre Descargas"] and v[2] == "Viernes" and v[3] == "Computadora")
v = motor("from aunori import palabra as P\nsi = lambda: True; no = lambda: False\n"
          "print(json.dumps([P.pausada({}, {'medios': si, 'ahorro': no, 'juego': si}), P.pausada({}, {'medios': no, 'ahorro': no, 'juego': si}), "
          "P.pausada({'palabra': {'pausas': ['juego']}}, {'medios': si, 'ahorro': si, 'juego': si}), "
          "P.pausada({'palabra': {'pausas': []}}, {'medios': si, 'ahorro': si, 'juego': si})]))")
es("se pausa si algo suena o en ahorro (de fábrica), el juego se puede agregar, y sin pausas escucha siempre",
   v == ["medios", "", "juego", ""])

SEGMENTOS = """
import math, random, array, io, time
from aunori import oido as O
R = random.Random(3); F = O.FRECUENCIA
pcm = lambda xs: array.array('h', (max(-32768, min(32767, int(x))) for x in xs)).tobytes()
silencio = lambda seg: pcm(R.uniform(-40, 40) for _ in range(int(seg * F)))
voz = lambda seg: pcm(4000 * (0.6 + 0.4 * math.sin(2 * math.pi * 4 * i / F)) * math.sin(2 * math.pi * 180 * i / F) for i in range(int(seg * F)))
golpe = lambda: pcm(9000 * math.sin(2 * math.pi * 300 * i / F) for i in range(int(0.12 * F)))
def trozos(audio, **kw):
    s = O.Segmentador(**kw); out = []
    for i in range(0, len(audio) - O.BYTES_CUADRO + 1, O.BYTES_CUADRO):
        t = s.cuadro(audio[i:i + O.BYTES_CUADRO])
        if t: out.append(round(len(t) / 2 / F, 2))
    return out
"""
v = motor(SEGMENTOS + "print(json.dumps([trozos(silencio(0.5) + voz(0.27) + silencio(1.0))]))")
es("un nombre corto (0,27 s) sí es un trozo", v and len(v[0]) == 1)
v = motor(SEGMENTOS + "print(json.dumps([trozos(silencio(0.5) + voz(1.0) + silencio(1.0) + voz(0.8) + silencio(1.0)), "
          "trozos(silencio(0.5) + golpe() + silencio(1.0)), trozos(silencio(0.5) + voz(9) + silencio(1)), trozos(silencio(5))]))")
es("el segmentador corta dos frases en dos trozos, con un poco de antes", v and len(v[0]) == 2 and 1.9 < v[0][0] < 2.4)
es("un golpe corto no es un trozo; el silencio tampoco", v and v[1] == [] and v[3] == [])
es("nadie habla más de 6 s seguidos en un trozo", v and v[2] and max(v[2]) <= 6.05)

# El servicio que escucha su nombre: prueba_nombre.py
ajustes({})
a = aunori("asistente", "palabra", "sí")
v = motor("from aunori import asistente as A; print(json.dumps(A.ajustes()['palabra']))")
es("Ajustes la enciende", a.get("ok") and v and v["activa"] is True and v["pausas"] == ["medios", "ahorro", "bluetooth"] and v["con_musica"] == "audifonos")
aunori("accion", "deshacer", (a.get("datos") or {}).get("registro", ""))
v = motor("from aunori import asistente as A; print(json.dumps(A.ajustes()['palabra']['activa']))")
es("y Deshacer la apaga (de fábrica)", v is False)

# La tarjeta vigila lo que publica el servicio; si la carpeta no está cuando abre la interfaz, un asistente instalado a
# media sesión no se ve hasta reiniciar: la deja lista la unidad de la interfaz
publica = motor("from aunori import asistente_servicio as S; print(json.dumps(str(S.ruta_estado())))")
vigila = (REPO / "shell/comun/Asistente.qml").read_text(encoding="utf-8")
unidad = (REPO / "systemd/aunori-shell.service").read_text(encoding="utf-8")
relativa = str(Path(publica or "/").relative_to(T / "run")) if publica else "?"
es("la interfaz vigila el archivo que publica el servicio, y su carpeta está desde antes",
   f'"/{relativa}"' in vigila and f"ExecStartPre=/usr/bin/mkdir -p %t/{Path(relativa).parent}\n" in unidad)

print(f"Asistente, opcionales: {bien} de {total}.")
sys.exit(0 if bien == total else 1)
