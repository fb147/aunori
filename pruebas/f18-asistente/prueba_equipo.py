#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F18, el equipo y todo el menú (13 §5.10, §6 y §16): lo que tiene el menú se puede pedir, por su nombre.

Con un equipo de mentira (equipo_falso.py) como único PATH: ni la pantalla, ni la red, ni un apagado de verdad."""

import datetime as dt
import importlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f18-equipo-"))
H, EQUIPO = T / "home", T / "equipo.json"
apps = T / "sistema/applications"
for d in (H, T / "run", T / "config/aunori/personal/asistente", T / "state", T / "cache/aunori", T / "data", apps):
    d.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(REPO / "motor"), str(Path(__file__).resolve().parent)]
import equipo_falso  # noqa: E402

equipo_falso.instalar(T / "bin", EQUIPO)
for k in [k for k in os.environ if k.startswith(("AUNORI_", "XDG_", "HYPRLAND", "WAYLAND", "DBUS_", "DISPLAY"))]:
    os.environ.pop(k)
os.environ.update({"HOME": str(H), "PATH": str(T / "bin"), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
                   "XDG_STATE_HOME": str(T / "state"), "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"),
                   "DBUS_SESSION_BUS_ADDRESS": f"unix:path={T}/no-hay", "AUNORI_SIN_SISTEMA": "1", "AUNORI_PRUEBA_EQUIPO": "1", "LANG": "es_MX.UTF-8",
                   "AUNORI_ASISTENTE_SIMULADO": str(T / "simulado.json")})


def app(id_, nombre, exec_, extra=""):
    (apps / f"{id_}.desktop").write_text(f"[Desktop Entry]\nType=Application\nName={nombre}\nExec={exec_}\n{extra}", encoding="utf-8")


app("zen", "Zen Browser", "/opt/zen/zen-bin %u", "StartupWMClass=zen\n")
app("kitty", "kitty", "kitty")
from aunori import (abrir as B, acciones, asistente as A, asistente_equipo as Q, atajos, dispositivos as D, idioma, paneles, preferencias as P)  # noqa: E402

P.accesos.carpetas = lambda: (apps,)
bien = total = 0


def es(nombre, cond, detalle=""):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre, f"({detalle})" if detalle != "" else "")


def equipo(**cambios):
    e = json.loads(EQUIPO.read_text(encoding="utf-8"))
    if cambios:
        e.update(cambios)
        EQUIPO.write_text(json.dumps(e), encoding="utf-8")
    return e


def fabrica(**cambios):
    EQUIPO.write_text(json.dumps({**equipo_falso.DE_FABRICA, **cambios}), encoding="utf-8")


def error(f, *a):
    try:
        f(*a)
        return ""
    except ValueError as ex:
        return str(ex)


def ajustes(**x):
    (T / "config/aunori/personal/asistente/ajustes.json").write_text(json.dumps({"cerebros": ["simulado"], "nombre": "Nori", **x}), encoding="utf-8")


def simulado(tabla):
    base = {"tipo": "accion", "decir": "Listo.", "buscar": None, "delegar": None}
    (T / "simulado.json").write_text(json.dumps({k: {**base, "acciones": v} for k, v in tabla.items()}), encoding="utf-8")


def hace(area, orden, *args, simular=False, origen="asistente"):
    return acciones.ejecutar(acciones.buscar(area, orden), list(args), origen=origen, simular=simular)


ajustes()
simulado({})
cat = A.catalogo()

# ── Todo lo del menú se le puede pedir ───────────────────────────────────────────────────
MOSAICO = {"wifi": ("red", "wifi"), "bt": ("bt", "encendido"), "nm": ("avisos", "no-molestar"), "luz": ("pantalla", "luz-nocturna"), "avion": ("red", "avion"),
           "vpn": ("red", "vpn"), "microfono": ("sonido", "microfono"), "perfil": ("energia", "perfil"), "despierto": ("energia", "no-dormir"), "lite": ("apariencia", "lite")}
from aunori import apariencia  # noqa: E402
centro = (REPO / "shell/superficies/paneles/CentroControl.qml").read_text(encoding="utf-8")
proximos = re.findall(r'disponible: false; motivo: Idioma.t\("Próximamente"\)', centro)
sin = [m for m in apariencia.MOSAICOS if m not in proximos and MOSAICO.get(m) not in cat]
es("cada mosaico del Centro de control se le puede pedir, y ninguno dice «Próximamente»", not sin and not proximos, (sin, proximos))

# orden del shell que no está en su catálogo → por qué no hace falta
NO_HACE_FALTA = {("accion", "deshacer"): "«deshazlo» es una frase local", ("agenda", "hoy"): "su agenda ya va con la frase",
                 ("apps", "carpeta"): "la ventana de elegir carpeta de un formulario",
                 ("respaldo", "archivos"): "recuperar un respaldo lo hace la persona", ("respaldo", "versiones"): "ídem", ("respaldo", "recuperar"): "ídem",
                 ("respaldo", "estado"): "lo que muestra su página", ("cuentas", "estado"): "ídem", ("enlace", "conectar"): "pide una dirección larga: se escribe en Ajustes › Cuentas", ("enlace", "desconectar"): "se decide a mano, en Ajustes",
                 ("enlace", "carpetas"): "copia carpetas enteras a otro equipo: se decide a mano, en Ajustes", ("enlace", "faltantes"): "quita o regresa muchos archivos: lo decide la persona viéndolos", ("ajustes", "estado"): "ídem", ("ajustes", "impresoras"): "ídem",
                 ("accion", "listar"): "el registro que muestra Ajustes",
                 ("respaldo", "usar-clave"): "la clave no se dice en voz alta", ("respaldo", "clave-guardada"): "lo confirma la persona",
                 ("red", "unirse"): "su contraseña solo la escribe la persona", ("alm", "conectadas"): "lo que ofrece la isla; «alm abrir» ya dice cuáles hay",
                 ("red", "vpn-elegir"): "abre una ventana para elegir", ("elemento", "elegir-carpeta"): "ídem",
                 ("respaldo", "clave"): "la clave no se dice en voz alta",
                 ("asistente", "encendido"): "apagarlo entero lo decide la persona (13 §13.1): después no habría a quién pedirle que vuelva", ("sis", "quitar"): "ídem"}
areas, usa = {a for a, _ in cat} | {a.area for a in acciones.CATALOGO.values()}, {}
for f in sorted((REPO / "shell").rglob("*.qml")):
    if not f.name.startswith(("galeria", "zz-")):
        for m in re.finditer(r'\[\s*"([a-z][a-z-]*)",\s*"([a-z][a-z-]*)"', f.read_text(encoding="utf-8")):
            if m[1] in areas or m[1] == "accion":
                usa.setdefault((m[1], m[2]), f.name)
es("cada orden que usa el escritorio está en su catálogo, o en la lista corta con su motivo", len(usa) > 150 and set(usa) - set(cat) == set(NO_HACE_FALTA),
   sorted(set(usa) - set(cat) ^ set(NO_HACE_FALTA)))
SOLO_LEEN = {"estado", "zonas", "impresoras", "videos", "listar", "aqui", "dia", "proximo", "proximos", "choca", "versiones", "archivos", "recuperar", "clave", "clave-guardada", "usar-clave",
             "vpn-elegir", "elegir-imagen",      # abren una ventana para la persona
             "al-entrar",     # la llama Hyprland, una vez por sesión
             "terminado",     # la llama la terminal de una instalación al acabar
             "conectadas",    # las memorias sin abrir: «alm abrir» ya dice cuáles hay
             "sin-app",       # el doble clic en un archivo que ninguna app abre
             "disponibles",   # lo que ofrece el buscador al escribir: «apps instalar» ya lo busca
             "unirse",        # con una contraseña que solo la persona escribe
             "medios",        # «música control» hace lo mismo, con cualquier reproductor
             "aparatos",      # por dónde puede sonar: el asistente ya lo recibe en el resumen del equipo
             "descartar",     # cierra la oferta de volver a abrir: esa tarjeta se cierra con su ×
             "elegir-carpeta", "actualizar"}    # la ventana la abre el formulario; la lista de juegos se actualiza sola
fuera = set()
for area in {**acciones.AREAS, **acciones.AREAS_EXTRA}:
    for tabla in (acciones.AREAS, acciones.AREAS_EXTRA):
        if area in tabla:
            for orden in getattr(importlib.import_module("aunori." + tabla[area]), "LECTURAS", {}):
                if not any(o == orden for _, o in cat) and orden not in SOLO_LEEN:
                    fuera.add(orden)
es("cada lectura que hace algo está en su catálogo; las demás solo leen", not fuera, fuera)

lua = (REPO / "hypr/lua/07-atajos.lua").read_text(encoding="utf-8")
FILA = re.compile(r'^\s*(?:local RANGO_APPS = )?\{ "([a-z0-9-]+)", "([^"]+)", (?:S \.\. "[^"]*"|"[^"]*"|\{[^}]*\}), (?:nil|"[^"]*"), "([^"]+)",', re.M)
ids = [(m[1], m[2], m[3]) for m in FILA.finditer(lua)]                 # id, grupo y nombre, como los exporta
(T / "cache/aunori/atajos.json").write_text(json.dumps({"atajos": [{"id": i, "categoria": c, "nombre": n, "activo": True} for i, c, n in ids]}), encoding="utf-8")
libres = {f["id"] for f in atajos.usables()}
CON_LA_MANO = {"asistente", "dictado", "escribirle", "alt-tab", "redimensionar", "arrastrar", "redimensionar-raton"}      # se mantienen pulsados, son del ratón, o son hablarle o escribirle
CON_NUMERO = {"escritorio": ("escritorio", "ir"), "llevar": ("ventana", "mover"), "enviar": ("ventana", "mover"), "elemento-app": ("elemento", "app")}
no = {i for i, *_ in ids if i not in libres}
es("cada atajo se puede usar por su nombre, menos los que se mantienen pulsados, los del ratón y los de número, que tienen su orden",
   len(ids) > 60 and no == CON_LA_MANO | {"lateral-arriba", "entorno-arriba"} | set(CON_NUMERO) and all(o in cat for o in CON_NUMERO.values()), sorted(no ^ CON_LA_MANO))
es("un atajo, por su nombre o por su id", atajos._usar(["maximizar"])["id"] == "maximizar" and atajos._usar(["captura zona"])["id"] == "captura-zona")
es("dos que se llaman igual se distinguen por su grupo", "Pantalla completa (Capturas), Pantalla completa (Ventanas)" in error(atajos._usar, ["pantalla completa"]), error(atajos._usar, ["pantalla completa"]))

for cod in ("es", "en"):
    os.environ["AUNORI_IDIOMA"] = cod
    pags, filas = paneles.indice()
    mal = [t for _, t in pags if error(paneles.pagina, idioma.t(t))]
    for f in filas:                                             # si una fila se llama como una página, abre la página
        x = paneles.pagina(idioma.t(f[1]))
        if (x["pagina"], x["fila"]) not in [(g[0], g[1]) for g in filas if idioma.t(g[1]) == idioma.t(f[1])] and idioma.t(f[1]) not in [idioma.t(t) for _, t in pags]:
            mal.append(f[1])
    es(f"cada página y cada fila de Ajustes se abre por su nombre ({cod})", len(filas) > 140 and not mal, mal[:4])
os.environ.pop("AUNORI_IDIOMA")
es("y con palabras sueltas: «bluetooth», «fondo», «tamaño del texto»", paneles.pagina("bluetooth")["pagina"] == "bt" and paneles.pagina("tamaño del texto")["pagina"] == "accesibilidad"
   and "No hay nada de «xyz»" in error(paneles.pagina, "xyz"))
es("las cuentas y sus contraseñas las escribe la persona", "aunori panel ajustes cuentas" in A.revisar("aunori cuentas conectar google", cat)["descartada"])

# ── Por su nombre ────────────────────────────────────────────────────────────────────────
fabrica()
p = lambda d: D.pantalla(d)["id"]  # noqa: E731
es("pantallas: «laptop», «la otra», «monitor», la marca, el lado y sin nombrarla", [p(x) for x in ("mi laptop", "la otra", "el monitor", "acme", "la de la izquierda", "la derecha", "", "esta pantalla", "HDMI-A-9", "la pantalla de la laptop")]
   == ["eDP-9", "HDMI-A-9", "HDMI-A-9", "HDMI-A-9", "eDP-9", "HDMI-A-9", "eDP-9", "eDP-9", "HDMI-A-9", "eDP-9"])
es("una que no hay dice las que sí", "Hay: Laptop, Acme A27V5" in error(D.pantalla, "la Dell de arriba"), error(D.pantalla, "la Dell de arriba"))
bt = lambda d, para="conectar": D.aparato_bt(d, para)["nombre"]  # noqa: E731
es("Bluetooth: «mis audífonos», «los sonora», «aire uno», «el mouse», «el control»", [bt(x) for x in ("mis audífonos", "los Sonora", "aire uno", "el mouse", "mi control", "AA:BB:CC:00:00:02")]
   == ["Sonora Aire Uno X3"] * 3 + ["MX Master 3", "Xbox Wireless Controller", "MX Master 3"])
es("uno sin emparejar no se conecta, y lo dice", "Hay: Sonora Aire Uno X3" in error(D.aparato_bt, "la bocina", "conectar"))
es("desconectar sin nada conectado lo dice", "ningún aparato" in error(D.aparato_bt, "mis audífonos", "desconectar"))
dos = json.loads(json.dumps(equipo_falso.DE_FABRICA["aparatos"]))
dos["AA:BB:CC:00:00:04"] = {**dos["AA:BB:CC:00:00:01"], "nombre": "AirPods de Ana"}
fabrica(aparatos=dos)
es("dos parecidos se enlistan: nunca adivina", "Sonora Aire Uno X3, AirPods de Ana" in error(D.aparato_bt, "mis audífonos", "conectar"))
dos["AA:BB:CC:00:00:04"]["conectado"] = True
fabrica(aparatos=dos, bt=True)
es("pero si uno ya está conectado, es el otro", bt("mis audífonos") == "Sonora Aire Uno X3" and bt("mis audífonos", "desconectar") == "AirPods de Ana")
fabrica()
s = lambda d, t="salida": D.sonido(t, d)["nombre"]  # noqa: E731
es("sonido: «las bocinas», «el monitor», «mis audífonos», su nombre y su número", [s(x) for x in ("las bocinas", "el monitor", "mis audífonos", "altavoces de la laptop")]
   == ["Bocinas del equipo", "A27V5", "Audífonos USB", "Bocinas del equipo"] and D.sonido("salida", "52")["id"] == "52" and s("la cámara", "entrada") == "Cámara C920")
es("redes: por su nombre, sin acentos; las guardadas primero", [D.red(x)["nombre"] for x in ("casa rio", "la red Escuela", "cafeteria")] == ["Casa Río", "Escuela", "Cafetería"])
m = error(D.red, "la del vecino feliz")
es("una red que no hay no enseña las de los vecinos", "Las tuyas: Casa Río, Escuela, Oficina" in m and "VECINO" not in m, m)
es("conectarse a una con contraseña desconocida manda a Ajustes; una guardada que no está a la vista, lo dice",
   "conéctate la primera vez" in hace("red", "conectar", "VECINO-5G", simular=True).mensaje and "no está a la vista" in hace("red", "conectar", "oficina", simular=True).mensaje)
es("olvidar una red quita lo guardado de esa red, aunque se llame distinto («perfil de Escuela»)",
   hace("red", "olvidar", "escuela").ok and "Escuela" not in D.redes_guardadas() and "Oficina" in D.redes_guardadas())
fabrica()
es("VPN y memorias, igual", D.vpn("trabajo")["nombre"] == "Trabajo" and D.memoria("la usb")["id"] == "/dev/sdb1" and D.memoria("fotos")["id"] == "/dev/sdb1" and "externos" in error(D.memoria, "/dev/sda1"))

# ── La escala ────────────────────────────────────────────────────────────────────────────
fabrica()
v = lambda *a: acciones.buscar("pantalla", "ajustar").validar(list(a))  # noqa: E731
es("en número, en %, con coma, «1 25», más y menos", [v("laptop", "escala", x)["valor"] for x in ("1.6", "160%", "160 %", "1,6", "1 25", "menos")] == ["1.6"] * 4 + ["1.25", "1.666667"])
r = hace("pantalla", "ajustar", "laptop", "escala", "150%", simular=True)
es("la que no se divide parejo pone la más cercana y lo dice", r.ok and r.datos["valor"]["valor"] == "1.6" and "puse 160 %" in r.mensaje, r.mensaje)
es("fuera de rango explica; en el tope, también", "de 1 a 2" in error(v, "laptop", "escala", "5") and "ya está en la escala más grande" in error(v, "laptop", "escala", "mas"))
r = hace("pantalla", "ajustar", "laptop", "escala", "1.6")
es("se hace, sin tocar la resolución ni la otra pantalla", r.ok and [(m["scale"], m["width"], m["refreshRate"]) for m in equipo()["monitores"]] == [(1.6, 2560, 240.0), (1.0, 1920, 60.0)], r.mensaje)
hace("pantalla", "luz-nocturna", "sí")
d = acciones.deshacer(r.datos["registro"])
es("Deshacer la regresa aunque después se haya tocado la luz nocturna", d.ok and equipo()["monitores"][0]["scale"] == 2.0 and equipo()["luz"], d.mensaje)
es("«la laptop a la izquierda» es la otra a la derecha", (v("laptop", "lado", "izquierda")["id"], v("laptop", "lado", "izquierda")["valor"]) == ("HDMI-A-9", "derecha"))
es("Hz: el que hay más cerca, con aviso", (v("la otra", "hz", "120")["valor"], "144" in v("la otra", "hz", "120")["aviso"]) == ("1920x1080@144.00", True))
es("una resolución que no tiene enlista las suyas", "1920 × 1080, 1280 × 720" in error(v, "la otra", "resolucion", "4k"))

# ── «¿La dejo así?» ──────────────────────────────────────────────────────────────────────
fabrica()
r = A.atender("cambia la resolución de la otra a 720p", nuevo=True)
otra = lambda: (equipo()["monitores"][1]["width"], bool(equipo()["unidades"]))  # noqa: E731
es("un cambio que puede dejarla negra se hace, pregunta si se queda y deja lista la vuelta", r["ok"] and r["tipo"] == "pregunta" and r["decir"].endswith("¿La dejo así?") and otra() == (1280, True), r["decir"])
es("con más tiempo que en pantalla: hay que oír la pregunta", "--on-active" not in str(equipo()["unidades"]) and A.SEGUNDOS_PANTALLA == 25)
r = A.atender("se ve bien")
es("«se ve bien» la conserva, sin IA", r["ok"] and not r["cerebro"] and otra() == (1280, False), r["decir"])
A.atender("cambia la resolución de la otra a 1080p")
r = A.atender("no, regrésala")
es("«regrésala» la regresa en el acto", r["ok"] and not r["cerebro"] and otra() == (1280, False), (r["decir"], otra()))
A.atender("cambia la resolución de la otra a 1080p")
r = A.atender("sube el volumen")
es("otra frase no contesta la pregunta: la vuelta sigue lista", r["ok"] and otra() == (1920, True))
fabrica()

# ── Qué pregunta y qué no ────────────────────────────────────────────────────────────────


def permiso(orden, frase=""):
    """«» se hace · «sí» lo pregunta y basta la voz · «Enter» no se puede deshacer."""
    A._AHORA.frase = frase
    paso = A.revisar(orden, cat)
    if paso["tipo"] == "rechazada":
        return "rechazada"
    A.probar(paso)
    return "" if not (paso.get("confirmar") or A._hay_que_confirmar(paso)) else "Enter" if A.irreversible(paso) else "sí"


esperado = {"": ["pantalla luz-nocturna sí", "pantalla ajustar laptop escala 1.6", "bt conectar 'mis audifonos'", "bt encendido sí", "red wifi no", "red conectar Escuela", "energia perfil rendimiento",
                 "sonido salida 'las bocinas'", "captura pantalla", "panel abrir centro", "panel ajustes red", "temporizador poner 10min", "avisos borrar", "ventana cerrar", "apps cerrar zen",
                 "escritorio ir 2", "sesion bloquear", "sesion suspender", "alm limpiar miniaturas", "energia no-dormir 3h", "red vpn trabajo sí"],
            "sí": ["sesion apagar", "sesion reiniciar", "sesion hibernar", "sesion salir", "escritorio cerrar-todo", "atajos usar cerrar-todo"],
            "Enter": ["red olvidar Escuela", "bt olvidar 'mis audifonos'", "alm limpiar papelera", "red vpn-quitar trabajo", "priv recientes"]}
(T / "home/.local/share/Trash/files").mkdir(parents=True)
for que, ordenes in esperado.items():
    mal = [(o, permiso("aunori " + o)) for o in ordenes if permiso("aunori " + o) != que]
    es({"": "lo que se nota o se deshace no pregunta", "sí": "apagar y cerrar todo preguntan, y basta un «sí» hablado",
        "Enter": "lo que se pierde pide Enter"}[que], not mal, mal)
from aunori import ventanas as V  # noqa: E402
tres = [{"address": f"0x{i}", "class": "zen", "title": f"v{i}", "mapped": True, "monitor": 0} for i in range(3)]
de_verdad, B._clientes = B._clientes, lambda: tres
accion_cerrar = acciones.buscar("apps", "cerrar")
es("cerrar una app con varias ventanas sí pregunta", accion_cerrar.pedir_si(accion_cerrar.validar(["zen"])))
v = V._val_mover(["el monitor", "zen"])
es("una ventana se lleva a una pantalla por su nombre; si ya está ahí, lo dice y no la mueve", (v["a"], v["en"], v["pantalla"]) == ("otra-pantalla", "Acme A27V5", "")
   and "ya estaba en Laptop" in hace("ventana", "mover", "laptop", "zen", simular=True).mensaje and "Hay: Laptop" in hace("ventana", "mover", "la Dell", "zen", simular=True).mensaje, v)
pedidas, suyas = [], (V._sin_sistema, V._hypr, V._al_frente)
V._sin_sistema, V._hypr, V._al_frente = lambda: False, pedidas.append, lambda d: None
V._mover(V._val_mover(["otra-pantalla", "zen"]))
es("«a la otra pantalla» sirve desde cualquiera: no dice hacia qué lado", pedidas == ["AUNORI.escritorios.ventana_otra_pantalla()"], pedidas)
es("y si la ventana no se movió, no dice que sí", not V._movida(V._val_mover(["otra-pantalla", "zen"])))
V._sin_sistema, V._hypr, V._al_frente = suyas
B._clientes = de_verdad
r = A.atender("apaga la compu", nuevo=True)
es("«apaga la compu» pregunta antes y no apaga nada", r["pendiente"] and "Voy a apagar la computadora" in A.pregunta(r["pasos"]) and not [x for x in equipo()["log"] if "poweroff" in x], r["decir"])

# ── Lo que hay que saber se dice ─────────────────────────────────────────────────────────
r = A.atender("silencia el micrófono", nuevo=True)
es("apagar el micrófono avisa que así no lo oye", r["ok"] and r.get("hablar") and "no puedo oírte" in r["decir"], r["decir"])
es("desde el Centro de control no hace falta decirlo", "oírte" not in hace("sonido", "microfono", "sí", origen="shell", simular=True).mensaje)
r = A.atender("apaga el wifi")
es("y apagar el Wi-Fi, que sin internet solo quedan las órdenes de siempre", r["ok"] and "órdenes de siempre" in r["decir"] and not equipo()["wifi"], r["decir"])
simulado({"mi carpeta": ["abrir ~"]})
r = A.atender("ábreme mi carpeta personal", nuevo=True)
es("una acción que no trae datos no rompe nada", r["ok"] and r["pasos"][0]["hecho"]["ok"], r["decir"])
simulado({})
r = A.atender("conecta mis audífonos", nuevo=True)
e = equipo()
es("«conecta mis audífonos» enciende el Bluetooth y los conecta, al momento y sin IA", r["ok"] and not r["cerebro"] and e["bt"] and e["aparatos"]["AA:BB:CC:00:00:01"]["conectado"], r["decir"])
r = A.atender("deshazlo")
es("y Deshacer los suelta y lo apaga otra vez", r["ok"] and not equipo()["bt"] and not equipo()["aparatos"]["AA:BB:CC:00:00:01"]["conectado"], r["decir"])
es("si no hay audífonos nuevos cerca, emparejar lo dice sin adivinar", "Bocina nueva" in hace("bt", "emparejar", "mis audífonos").mensaje)

# ── Lo que sabe del equipo ───────────────────────────────────────────────────────────────
fabrica(bt=True)
(T / "cache/aunori/clima.json").write_text("{}", encoding="utf-8")
B._clientes = lambda: [{"address": "0x1", "class": "zen", "title": "Banco: saldo 1234", "mapped": True}, {"address": "0x2", "class": "kitty", "title": "claude", "mapped": True}]
t = "\n".join(Q.resumen(None, "hola"))
es("trae los nombres: pantallas, sonido, Bluetooth, redes suyas, VPN y apps", all(x in t for x in (
    "«Laptop» 2560×1600 a 240 Hz, escala 200 %", "«Acme A27V5»", "a la derecha", "modo extender", "suena por «Bocinas del equipo»", "«Audífonos USB»", "«Sonora Aire Uno X3» (audífonos)",
    "conectado a «Casa Río»", "guardadas a la vista: «Escuela»", "«Trabajo» desconectada", "Zen Browser", "perfil equilibrado", "brillo 50 %")), t)
es("no trae títulos de ventanas, redes ajenas ni aparatos sin emparejar", not any(x in t for x in ("Banco", "claude", "VECINO", "Cafetería", "Bocina nueva")))
es("lo que más trabaja, solo si se pregunta por eso", "lo que más trabaja" not in t and "lo que más trabaja" in "\n".join(Q.resumen({"sis"}, "¿por qué está lenta la compu?")))
es("en un modo con áreas limitadas, solo lo suyo", "Sonido:" in "\n".join(Q.resumen({"sonido"})) and "Bluetooth" not in "\n".join(Q.resumen({"sonido"})))
equipo(tarda={"bluetoothctl": 3})
t0 = dt.datetime.now()
t = "\n".join(Q.resumen(None, ""))
es("si un programa no responde, lo demás llega igual y a tiempo", "Pantallas:" in t and "Bluetooth:" not in t and (dt.datetime.now() - t0).total_seconds() < 1.6)
equipo(tarda={})
ctx = {"libre": True, "carpeta": ""}
molde = lambda: A.atender("cuéntame algo del equipo", solo_molde=True, nuevo=True)  # noqa: E731
simulado({"cuéntame": []})
con = json.dumps(molde(), ensure_ascii=False, default=str)
ajustes(datos={"equipo": False})
sin_ = json.dumps(molde(), ensure_ascii=False, default=str)
es("con «datos.equipo» apagado no va", "El equipo ahora (" in con and "El equipo ahora (" not in sin_)
ajustes()
B._clientes = de_verdad

# ── Las frases del Centro de control, sin IA ─────────────────────────────────────────────
FRASES = {"es": {
    "Activa la luz cálida": "pantalla luz-nocturna sí", "¿me puedes activar la luz cálida, por favor?": "pantalla luz-nocturna sí", "Nori, quita la luz nocturna": "pantalla luz-nocturna no",
    "pon la luz nocturna una hora": "pantalla luz-nocturna hasta 1h", "más cálida": "pantalla luz-intensidad mas", "pon el brillo al máximo": "pantalla brillo 100",
    "sube un poco el volumen": "sonido vol +5", "súbele": "sonido vol +10", "bájale tantito": "sonido vol -5", "silencia el micrófono": "sonido microfono sí", "activa el micrófono": "sonido microfono no",
    "cambia el sonido a las bocinas": "sonido salida 'las bocinas'", "enciende el bluetooth": "bt encendido sí", "apaga el Bluetooth": "bt encendido no", "conecta mis audífonos": "bt conectar 'mis audifonos'",
    "empareja mis audífonos nuevos": "bt emparejar 'mis audifonos'", "apaga el wifi": "red wifi no", "activa el Wi-Fi": "red wifi sí", "conéctate a la red Escuela": "red conectar escuela",
    "pon el modo avión": "red avion sí", "sal del modo avión": "red avion no", "activa la VPN": "red vpn sí", "activa el modo de máximo rendimiento": "energia perfil rendimiento",
    "activa el ahorro de batería": "energia perfil ahorro", "modo equilibrado": "energia perfil equilibrado", "no te duermas por 3 horas": "energia no-dormir 3h", "ya puedes dormir": "energia no-dormir no",
    "quiero escuchar por mis audífonos en vez de las bocinas": "sonido salida 'mis audifonos'", "que suene por el monitor": "sonido salida 'el monitor'",
    "quiero oírlo en los Sonora": "bt conectar 'los sonora'", "pon el sonido en los Sonora": "bt conectar 'los sonora'",
    "pon el monitor al máximo de Hz": "pantalla ajustar 'el monitor' hz maximo", "sube la frecuencia del monitor al máximo": "pantalla ajustar monitor hz maximo", "pon zen en el monitor": "ventana mover 'el monitor' zen",
    "Cambia la escala de mi laptop a 1.6.": "pantalla ajustar 'mi laptop' escala 1.6", "cambia la escala a 160%": "pantalla ajustar escala 160", "haz todo más grande": "pantalla ajustar escala mas",
    "todo más chico": "pantalla ajustar escala menos", "letras más grandes": "acc ajustar texto mas", "cambia la resolución de la otra a 1080p": "pantalla ajustar 'la otra' resolucion 1080p",
    "pon la laptop a 60 Hz": "pantalla ajustar 'la laptop' hz 60", "usa solo la laptop": "pantalla modo interna", "duplica la pantalla": "pantalla modo duplicar", "toma una captura": "captura pantalla",
    "captura de pantalla": "captura pantalla", "toma una captura de la ventana": "captura ventana", "recorta la pantalla": "captura zona", "graba la pantalla": "captura grabar empezar pantalla",
    "deja de grabar": "captura grabar detener", "copia el texto de la pantalla": "captura texto", "lee el código QR": "captura qr", "pon un temporizador de 10 minutos": "temporizador poner '10 minutos'",
    "avísame en 5 minutos que saque la ropa": "temporizador poner '5 minutos' 'saque la ropa'", "cancela el temporizador": "temporizador quitar", "borra las notificaciones": "avisos borrar",
    "no molestar por 2 horas": "avisos no-molestar hasta 2h", "cierra la ventana": "ventana cerrar", "cierra todo": "escritorio cerrar-todo", "pantalla completa": "ventana completa",
    "manda la ventana al escritorio 3": "ventana mover 3 'la ventana'", "ve al escritorio 2": "escritorio ir 2", "siguiente escritorio": "escritorio ir siguiente", "escritorio nuevo": "escritorio ir nuevo",
    "bloquea la pantalla": "sesion bloquear", "apaga la computadora": "sesion apagar", "reinicia la laptop": "sesion reiniciar", "suspende la compu": "sesion suspender", "cierra mi sesión": "sesion salir",
    "activa el modo lite": "apariencia lite sí", "abre los ajustes de red": "panel ajustes red", "abre el centro de control": "panel abrir 'el centro de control'", "abre las notificaciones": "panel abrir 'las notificaciones'",
    "abre ajustes": "panel abrir ajustes", "cierra el centro de control": "panel cerrar 'el centro de control'", "abre la terminal aquí": "entorno terminal", "respalda ahora": "respaldo ahora",
    "activa la luz cálida y baja el brillo": "pantalla luz-nocturna sí; pantalla brillo -10", "baja el volumen porque voy a grabar un video": "sonido vol -10"},
  "en": {
    "turn on the night light": "pantalla luz-nocturna sí", "turn the warm light on": "pantalla luz-nocturna sí", "make it warmer": "pantalla luz-intensidad mas", "turn on bluetooth": "bt encendido sí",
    "connect my headphones": "bt conectar 'my headphones'", "turn off wi-fi": "red wifi no", "airplane mode": "red avion sí", "maximum performance": "energia perfil rendimiento", "battery saver": "energia perfil ahorro",
    "stay awake for 3 hours": "energia no-dormir 3h", "set the scale to 160%": "pantalla ajustar escala 160", "set my laptop scale to 1.6": "pantalla ajustar 'my laptop' escala 1.6",
    "listen through my headphones": "sonido salida 'my headphones'", "play it on the Sonora": "bt conectar 'the sonora'", "set the monitor to 144 hz": "pantalla ajustar 'the monitor' hz 144",
    "set the refresh rate of the monitor to maximum": "pantalla ajustar 'the monitor' hz maximum", "put zen on the monitor": "ventana mover 'the monitor' zen",
    "make everything bigger": "pantalla ajustar escala mas", "take a screenshot": "captura pantalla", "record my screen": "captura grabar empezar pantalla", "stop recording": "captura grabar detener",
    "set a timer for 10 minutes": "temporizador poner '10 minutes'", "remind me in 5 minutes to call mom": "temporizador poner '5 minutes' 'call mom'", "clear notifications": "avisos borrar",
    "close this window": "ventana cerrar", "fullscreen": "ventana completa", "go to workspace 2": "escritorio ir 2", "lock the screen": "sesion bloquear", "shut down the computer": "sesion apagar",
    "open wifi settings": "panel ajustes wifi", "open the control center": "panel abrir 'the control center'", "mute the microphone": "sonido microfono sí", "louder": "sonido vol +10"}}
fabrica()
ZEN = {"address": "0x1", "class": "zen", "title": "Música para estudiar - YouTube", "mapped": True, "focusHistoryID": 0, "monitor": 0}
B._clientes = lambda: [ZEN]
for cod, tabla in FRASES.items():
    os.environ["AUNORI_IDIOMA"] = cod
    mal = [(f, o) for f, q in tabla.items() for o in ["; ".join(x.removeprefix("aunori ") for x in A.ordenes_locales(f, ctx, {"nombre": "Nori"}))] if o != q or A.cambio_de_modo(f)]
    es(f"cada frase del Centro de control da su orden ({cod}: {len(tabla)})", not mal, mal[:4])
    malas = [(f, q) for f, q in tabla.items() for x in q.split("; ") if A.revisar("aunori " + x, cat)["tipo"] == "rechazada"]
    es(f"y esa orden existe en su catálogo ({cod})", not malas, malas[:3])
os.environ.pop("AUNORI_IDIOMA")
NO_SON = ("abre el informe de ayer", "conecta la idea con el proyecto", "usa un tono más formal", "cierra el trato con el cliente", "pon la mesa a 60", "toma nota de esto", "¿cómo activo la luz cálida?",
          "no quiero que apagues el wifi", "avísame cuando termine", "pasa la voz", "enséñame a hacer un presupuesto", "¿a qué hora es mi clase?", "haz un resumen de la escala musical",
          "quiero escuchar tu opinión sobre mi proyecto", "quiero escuchar lo que piensas", "pon a cargar el control", "pon la mesa en la terraza", "pon atención en la clase", "pon música en el monitor")
mal = [(f, A.ordenes_locales(f, ctx, {"nombre": "Nori"}), A.dato_local(f, {"nombre": "Nori"})) for f in NO_SON]
es("una frase parecida que no es una orden va a la IA", not any(o or d_ for _, o, d_ in mal), [x for x in mal if x[1] or x[2]])
ok = json.loads((REPO / "plantillas/asistente/frases.json").read_text(encoding="utf-8"))
rotas = []
for cod in ("es", "en"):
    for fr in ok[cod]:
        patron = A._con_piezas(fr["patron"], ok["piezas"][cod])
        try:
            grupos = set(re.compile(patron).groupindex)
        except re.error as ex:
            rotas.append((fr["patron"][:40], str(ex)))
            continue
        datos = {x for x in re.findall(r"\{(\w+)\}", fr.get("accion", "")) if x != "carpeta" and not x.startswith("xdg_")}
        if "{{" in patron or not datos <= grupos or not set(fr.get("comprueba", ())) <= grupos:
            rotas.append(fr["patron"][:60])
es("los patrones de fábrica compilan, sin piezas ni grupos sueltos", not rotas, rotas[:3])
(T / "config/aunori/personal/asistente/frases.json").write_text(json.dumps({"piezas": {"es": {"on": "(?:dale|arranca)"}}, "es": [{"patron": "a dormir", "accion": "aunori sesion suspender"}]}), encoding="utf-8")
es("la persona puede cambiar una pieza y agregar frases", A.ordenes_locales("dale al bluetooth", ctx, {}) == [] and A.ordenes_locales("arranca el bluetooth", ctx, {}) == ["aunori bt encendido sí"]
   and A.ordenes_locales("a dormir", ctx, {}) == ["aunori sesion suspender"])
(T / "config/aunori/personal/asistente/frases.json").unlink()

# ── Un dato que ya se tiene ──────────────────────────────────────────────────────────────
r = A.atender("¿Qué hora es?", nuevo=True)
es("«¿qué hora es?» se contesta al momento, sin IA", r["ok"] and r["tipo"] == "respuesta" and not r["cerebro"] and re.fullmatch(r"Son las \d\d:\d\d\.", r["decir"]), r["decir"])
es("la fecha y la red, igual; lo que no sabe se lo deja a la IA", re.match(r"Hoy es [a-záéó]+ \d+ de ", A.dato_local("Nori, ¿qué día es hoy?", {"nombre": "Nori"})) and A.dato_local("¿tengo internet?", {}) == "Estás en la red Casa Río."
   and A.dato_local("¿qué canción está sonando?", {}) == "" and A.dato_local("¿cómo está el clima?", {}) == "")
os.environ["AUNORI_IDIOMA"] = "en"
es("en inglés, el día sigue con mayúscula", re.match(r"Today is [A-Z][a-z]+, ", A.dato_local("what day is it?", {})), A.dato_local("what day is it?", {}))
os.environ.pop("AUNORI_IDIOMA")
fabrica(conectada="", internet="none")
es("sin red, lo dice", A.dato_local("¿tengo internet?", {}) == "No hay internet.")
fabrica()
from aunori.base import state_dir  # noqa: E402
import datetime as _dt  # noqa: E402
_cielos = {}
for _c in ("despejado", "parcial", "nublado", "niebla", "llovizna", "lluvia", "nieve", "tormenta"):
    state_dir().mkdir(parents=True, exist_ok=True)
    (state_dir() / "clima.json").write_text(json.dumps({"clima": "tormenta" if _c == "tormenta" else "nublado", "cielo": _c, "temperatura": 18.4, "maxima": 22, "minima": 9,
                                                        "hora": _dt.datetime.now().astimezone().isoformat(timespec="minutes")}), encoding="utf-8")
    _cielos[_c] = A.dato_local("¿cómo está el clima?", {})
es("el clima se dice con cualquier cielo, también con tormenta", all("con 18 grados" in x for x in _cielos.values()) and _cielos["tormenta"].startswith("Hay tormenta")
   and len(set(_cielos.values())) == 8, _cielos)
(state_dir() / "clima.json").unlink()

# ── Un equipo sin el perfil de máximo rendimiento ────────────────────────────────────────
from aunori import arbitro as _arb, equipo as _eq  # noqa: E402
_antes_p = _arb.perfiles_equipo
_arb.perfiles_equipo = lambda: ("balanced", ["power-saver", "balanced"])
try:
    _eq._validar_perfil(["rendimiento"]); _dijo = ""
except ValueError as _ex:
    _dijo = str(_ex)
es("sin «Máximo rendimiento», la tecla lo salta y pedirlo dice por qué no", _eq._validar_perfil(["siguiente"]) == "ahorro" and "no tiene el perfil «Máximo rendimiento»" in _dijo, _dijo)
_arb.perfiles_equipo = _antes_p

# ── Pantallas: de qué lado está cada una, y una PC de escritorio (06 §5) ─────────────────
def pan(nombre):
    return next(m for m in equipo()["monitores"] if m["name"] == nombre)


def tercera(**x):
    return {**equipo_falso.OTRA, "id": 2, "name": "DP-9", "model": "B24", "x": 3200, **x}


fabrica()
r = hace("pantalla", "ajustar", "laptop", "escala", "1.6")
es("al agrandar la laptop, la otra se aparta: ni hueco ni encimadas", r.ok and pan("eDP-9")["scale"] == 1.6 and pan("HDMI-A-9")["x"] == 1600, (r.mensaje, pan("HDMI-A-9")["x"]))
r = hace("pantalla", "ajustar", "laptop", "escala", "2")
es("… y al achicarla, se acerca", r.ok and pan("HDMI-A-9")["x"] == 1280, pan("HDMI-A-9")["x"])
fabrica(monitores=[equipo_falso.LAPTOP, equipo_falso.OTRA, tercera(x=-1920)])
r = hace("pantalla", "ajustar", "DP-9", "lado", "derecha")
es("dos del mismo lado: la segunda va después de la primera", r.ok and pan("DP-9")["x"] == 1280 + 1920 and pan("HDMI-A-9")["x"] == 1280, (r.mensaje, pan("DP-9")["x"]))
r = hace("pantalla", "ajustar", "laptop", "escala", "1.6")
es("… y siguen en fila cuando cambia la laptop", r.ok and (pan("HDMI-A-9")["x"], pan("DP-9")["x"]) == (1600, 3520), (pan("HDMI-A-9")["x"], pan("DP-9")["x"]))
es("dos monitores iguales se distinguen", [x["nombre"] for x in D.pantallas([{**equipo_falso.OTRA, "name": n, "x": i} for i, n in enumerate(("DP-8", "DP-9"))])]
   == ["Acme A27V5 (DP-8)", "Acme A27V5 (DP-9)"])
(T / "run/aunori").mkdir(exist_ok=True)
(T / "run/aunori/escritorios.json").write_text(json.dumps({"version": 1, "base": "DP-9", "pantallas": []}), encoding="utf-8")
fabrica(monitores=[{**equipo_falso.OTRA, "x": 0, "focused": True}, tercera(x=1920)], base="DP-9")
r = hace("pantalla", "modo", "interna", "sin-confirmar")
es("PC de escritorio: «solo la principal» apaga la otra", r.ok and "Solo la principal" in r.mensaje and pan("HDMI-A-9")["disabled"] and not pan("DP-9")["disabled"], r.mensaje)
r = hace("pantalla", "modo", "duplicar", "sin-confirmar")
es("… y se puede duplicar", r.ok and pan("HDMI-A-9")["mirrorOf"] == "DP-9", r.mensaje)
r = hace("pantalla", "modo", "extender", "sin-confirmar")
r = hace("pantalla", "ajustar", "HDMI-A-9", "lado", "derecha")
es("… y acomodar la otra a su lado", r.ok and pan("HDMI-A-9")["x"] == 1920 * 2 and pan("DP-9")["x"] == 1920, (r.mensaje, pan("HDMI-A-9")["x"]))
fabrica(monitores=[equipo_falso.LAPTOP])
es("con una sola no hay lado que elegir", "Con una sola pantalla" in hace("pantalla", "ajustar", "laptop", "lado", "derecha").mensaje)
fabrica()

print(f"Asistente, el equipo: {bien} de {total}.")
if bien != total:
    print("  carpetas de la prueba:", T)
else:
    import shutil
    shutil.rmtree(T, ignore_errors=True)
sys.exit(0 if bien == total else 1)
