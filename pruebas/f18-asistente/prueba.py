#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F18: el asistente por texto (13, fase 1), en carpetas XDG temporales.

Ninguna prueba llama a una IA: con AUNORI_SIN_SISTEMA=1 solo existe el cerebro simulado, que contesta
lo que dice simulado.json. Ninguna toca el equipo: las acciones del sistema van con --simular, y la única
que se hace de verdad es de datos (la sigla de un elemento), para probar el registro y Deshacer.
"""

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f18-"))
H = T / "home"
ENV = {**os.environ, "HOME": str(H), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
       "XDG_STATE_HOME": str(T / "state"), "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"),
       "AUNORI_SIN_SISTEMA": "1", "LANG": "es_MX.UTF-8", "AUNORI_ASISTENTE_SIMULADO": str(T / "simulado.json")}
for k in ("HYPRLAND_INSTANCE_SIGNATURE", "AUNORI_IDIOMA"):
    ENV.pop(k, None)
for d in ("home", "run", "config", "state", "cache", "data", "bin"):
    (T / d).mkdir()
# una pantalla con brillo, la haya o no en este equipo (en uno de escritorio o en una máquina virtual, no)
(T / "bin/brightnessctl").write_text("#!/bin/sh\necho pantalla,backlight,50,50%,100\n")
(T / "bin/brightnessctl").chmod(0o755)
ENV["PATH"] = f"{T / 'bin'}:{ENV['PATH']}"
bien = total = 0
HOY = dt.date.today().isoformat()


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


def asis(*a, entrada=None):
    r = subprocess.run([str(REPO / "motor/bin/aunori-asistente"), *a, "--json"], env=ENV, capture_output=True,
                       text=True, input=entrada if entrada is not None else "", timeout=120)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"ok": False, "decir": (r.stderr or r.stdout).strip(), "pasos": [], "rc": r.returncode}


def simulado(tabla):
    (T / "simulado.json").write_text(json.dumps(tabla, ensure_ascii=False), encoding="utf-8")


def acc(*acciones, decir="Listo.", tipo="accion", buscar=None):
    return {"tipo": tipo, "decir": decir, "acciones": list(acciones), "buscar": buscar, "delegar": None}


def motor(codigo):
    r = subprocess.run([sys.executable, "-IB", "-c", "import sys; sys.path.insert(0, sys.argv[1]); " + codigo,
                        str(REPO / "motor")], env=ENV, capture_output=True, text=True)
    return r.stdout.strip() or r.stderr.strip()


def registro():
    p = T / "state/aunori/acciones.log"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


personal = T / "config/aunori/personal/asistente"
personal.mkdir(parents=True)

# ── El candado: en las pruebas ninguna IA real ───────────────────────────────────────────
r = asis("¿qué hora es en Tokio?")
es("sin cerebro simulado elegido, en pruebas no hay IA: lo dice y no llama a ninguna",
   r["tipo"] == "pregunta" and "Claude Code" in r["decir"] and "opencode" in r["decir"] and "Gemini" in r["decir"] and not r.get("cerebro"))
r = asis("no")
es("a «¿Instalo opencode?», «no» lo deja como estaba", r["ok"] and r["tipo"] == "respuesta" and not r["pasos"])
es("los programas de IA no cuentan como instalados en pruebas",
   motor("from aunori import cerebros; print([cerebros.instalado(c) for c in ('claude', 'agy', 'opencode', 'simulado')])")
   == "[False, False, False, True]")
(personal / "ajustes.json").write_text(json.dumps({"cerebros": ["simulado"]}), encoding="utf-8")

# ── Frases locales: sin IA ───────────────────────────────────────────────────────────────
MUESTRAS = {
    "pon el brillo al cincuenta por ciento": "aunori pantalla brillo 50",
    "Brillo al 30 %": "aunori pantalla brillo 30",
    "baja el brillo a la mitad": "aunori pantalla brillo 50",
    "sube el brillo": "aunori pantalla brillo +10",
    "menos brillo": "aunori pantalla brillo -10",
    "volumen a treinta y cinco": "aunori sonido vol 35",
    "el volumen a la mitad": "aunori sonido vol 50",
    "súbele al volumen": "aunori sonido vol +10",
    "baja el volumen": "aunori sonido vol -10",
    "silencio": "aunori sonido silenciar sí",
    "quita el silencio": "aunori sonido silenciar no",
    "no molestar": "aunori avisos no-molestar sí",
    "No molestar una hora.": "aunori avisos no-molestar hasta 1h",
    "no molestar hasta mañana": "aunori avisos no-molestar hasta mañana",
    "quita no molestar": "aunori avisos no-molestar no",
    "deshaz eso": "aunori accion deshacer",
    "abre la carpeta": "abrir /x",
    "cambia el paisaje": "aunori apariencia paisaje siguiente",
}
salida = motor("import json; from aunori import asistente as A; cat = A.catalogo(); print(json.dumps("
               "[[f, A.frase_local(f, {'carpeta': '/x'}), 'descartada' in A.revisar(A.frase_local(f, {'carpeta': '/x'}) or 'x', cat)]"
               f" for f in {list(MUESTRAS)!r}], ensure_ascii=False))")
filas = json.loads(salida) if salida.startswith("[") else []
mal = [f for f, a, d in filas if a != MUESTRAS[f] or d]
es(f"cada frase local de fábrica dispara su acción del catálogo ({len(filas)} probadas)", filas and not mal)
if mal:
    print("   ", mal)
es("una frase cualquiera no dispara nada",
   motor("from aunori import asistente as A; print([A.frase_local(f, {'carpeta': '/x'}) for f in "
         "('cuéntame un chiste', 'el brillo de tus ojos', 'abre la carpeta beta')])") == "[None, None, None]")
es("«abre la carpeta» sin carpeta en el lugar no se resuelve sola",
   motor("from aunori import asistente as A; print(A.frase_local('abre la carpeta', {}))") == "None")

r = asis("--simular", "pon el brillo al cincuenta por ciento")
p = r["pasos"][0] if r.get("pasos") else {}
es("una frase local se prueba con --simular y no usa IA",
   r["ok"] and not r["cerebro"] and p.get("prueba", {}).get("ok") and "hecho" not in p
   and p["prueba"]["datos"].get("simulado"))

# ── Hacer de verdad y deshacer (una acción de datos) ────────────────────────────────────
es("crear Escuela para tener lugares", aunori("entorno", "crear", "escuela")["ok"])
simulado({"sigla": acc("aunori elemento editar matematicas sigla MTX", decir="Ahora es MTX.")})
r = asis("cambia la sigla de matemáticas")
p = r["pasos"][0] if r.get("pasos") else {}
reg = (p.get("hecho") or {}).get("datos", {}).get("registro")
es("lo que propone la IA se hace con --origen asistente y queda en el registro",
   r["ok"] and r["decir"] == "Ahora es MTX." and reg
   and any(l.get("id") == reg and l.get("origen") == "asistente" for l in registro()))
r = asis("deshazlo")
es("«deshazlo» (frase local) lo deshace", r["ok"] and "Deshecho" in r["decir"]
   and motor("from aunori import entornos as E; print(E.elemento(E.foto(), 'matematicas')['sigla'])") == "MAT")

# ── Las manos: descartar, no pasar por una shell, confirmar, el motor habla, máximo 5 ────
simulado({"turbo": acc("aunori pantalla turbo 9")})
r = asis("--simular", "pon el turbo espacial")
es("una orden fuera del catálogo se descarta y no se hace nada",
   not r["ok"] and r["pasos"] and "descartada" in r["pasos"][0] and "inventada" in r["pasos"][0]["descartada"])

simulado({"opciones": acc("aunori pantalla brillo 50 --confirmado")})
r = asis("--simular", "opciones del motor")
es("la IA no puede poner opciones del motor (--confirmado, --origen…)", r["pasos"] and "descartada" in r["pasos"][0])

marca = T / "no-debe-existir"
simulado({"shell": acc(f"aunori pantalla brillo 50; touch {marca}", f"aunori pantalla brillo $(touch {marca})",
                       f"aunori pantalla brillo `touch {marca}`")})
r = asis("--simular", "prueba la shell")
es("«;», «$( )» y comillas invertidas nunca llegan a una shell", not marca.exists() and not r["ok"]
   and not any("hecho" in p for p in r["pasos"]))

simulado({"apaga": acc("aunori sesion apagar", decir="Apagando.")})
# por dentro y con «hacer» cambiado por uno falso: aunque algo fallara, el equipo nunca se apaga
salida = motor("import json; from aunori import asistente as A; hechos = []; "
               "A.hacer = lambda p: (hechos.append(p['orden']), {'ok': True, 'mensaje': 'hecho falso', 'datos': {}})[1]; "
               "r1 = A.atender('apaga el equipo'); r2 = A.atender('apaga el equipo', confirmar=lambda p: False); "
               "n = len(hechos); r3 = A.atender('apaga el equipo', confirmar=lambda p: True); "
               "print(json.dumps([r1['pendiente'], r1['confirmacion'], r2['pendiente'], r2['confirmacion'], n, "
               "r3['confirmacion'], hechos]))")
v = json.loads(salida) if salida.startswith("[") else []
es("lo que no se puede deshacer pide confirmación: sin respuesta queda pendiente, con «no» no se hace",
   v[:5] == [True, False, False, False, 0])
es("con «sí» se hace", v[5:] == [True, ["aunori sesion apagar"]])
es("nada se apagó de verdad", not any(l.get("accion") == "ses.apagar" for l in registro()))
r = asis("--simular", "apaga el equipo")
es("con --simular avisa que pediría confirmación", any("confirmación" in a for a in r["avisos"]))

simulado({"mucho": acc("aunori pantalla brillo mucho", decir="Brillo al máximo.")})
r = asis("--simular", "brillo mucho por favor")
es("una acción que el motor rechaza deja hablar al motor, no a la IA",
   not r["ok"] and r["decir"] != "Brillo al máximo." and "1 a 100" in r["decir"])

simulado({"seis": acc(*["aunori pantalla brillo +1"] * 6)})
r = asis("--simular", "seis veces")
es("como máximo 5 acciones por petición", sum("descartada" in p for p in r["pasos"]) == 1
   and sum("prueba" in p for p in r["pasos"]) == 5)

simulado({"corrige": [acc("aunori pantalla turbo 9"), acc("aunori pantalla brillo 40", decir="Al 40.")]})
r = asis("--simular", "corrige tu orden")
es("si descarta algo, la IA corrige una vez", r["ok"] and r["decir"] == "Al 40." and r["pasos"][0]["argv"][-1] == "40")

# ── abrir: solo lo que existe en la carpeta personal ─────────────────────────────────────
(H / "Escuela/Matemáticas/beta_2.0").mkdir(parents=True, exist_ok=True)
(H / "lanzador.desktop").write_text("[Desktop Entry]\n")
(H / "programa.sh").write_text("#!/bin/sh\n")
(H / "programa.sh").chmod(0o755)
abrir = json.loads(motor(
    "import json; from aunori import asistente as A; print(json.dumps({c: A.revisar_abrir(c) for c in "
    "['~/Escuela/Matemáticas', '/etc', '~/no-existe', '~/lanzador.desktop', '~/programa.sh', "
    "'steam://run/1', 'https://example.org/x']}))"))
es("abrir: una carpeta que existe en la carpeta personal, sí", abrir["~/Escuela/Matemáticas"]["ok"])
es("abrir: fuera de la carpeta personal, no existe, .desktop, programas o esquemas: no",
   not any(abrir[c]["ok"] for c in ("/etc", "~/no-existe", "~/lanzador.desktop", "~/programa.sh", "steam://run/1")))
es("abrir: una dirección web pide confirmación", abrir["https://example.org/x"]["ok"] and abrir["https://example.org/x"]["web"])

# ── Buscar por nombre, como se dicta ─────────────────────────────────────────────────────
simulado({"beta": [acc(tipo="accion", buscar="beta dos punto cero", decir=""),
                   acc("abrir ~/Escuela/Matemáticas/beta_2.0", decir="Abriendo beta 2.0.")]})
r = asis("--simular", "--lugar", "matematicas", "abre la carpeta beta dos punto cero")
es("«beta dos punto cero» encuentra beta_2.0 en el lugar y la IA la abre",
   r["ok"] and any(e.endswith("beta_2.0") for e in r.get("encontrado", []))
   and r["pasos"] and r["pasos"][0]["prueba"]["ok"])
(H / "Medios/Viejo/gamma").mkdir(parents=True)
simulado({"gamma": [acc(buscar="gamma", decir=""), acc("abrir ~/Medios/Viejo/gamma", decir="Abriendo gamma.")]})
r = asis("--simular", "--lugar", "matematicas", "abre gamma")
es("si no está en el lugar ni en su entorno, pregunta antes de buscar en toda la carpeta personal",
   r["tipo"] == "pregunta" and "carpeta personal" in r["decir"] and not r["pasos"])
r = asis("--simular", "--lugar", "matematicas", "sí")
es("con «sí» busca en toda la carpeta personal y sigue",
   r["ok"] and any(e.endswith("gamma") for e in r.get("encontrado", [])) and r["decir"] == "Abriendo gamma.")

(H / "Bajadas").mkdir()
(T / "config/user-dirs.dirs").write_text('XDG_DOWNLOAD_DIR="$HOME/Bajadas"\nXDG_DESKTOP_DIR="$HOME/"\n', encoding="utf-8")
simulado({"bajadas": [acc(buscar="bajadas", decir=""), acc("abrir ~/Bajadas", decir="Abriendo tus descargas.")]})
r = asis("--simular", "--lugar", "matematicas", "abre la carpeta de bajadas")
es("las carpetas de la persona (user-dirs) se encuentran sin buscar ni preguntar, en su idioma",
   r["ok"] and r.get("encontrado", [None])[0] == str(H / "Bajadas") and r["tipo"] != "pregunta")
es("la carpeta personal no cuenta como carpeta conocida",
   motor("from aunori import base; print([str(p) for p in base.carpetas_xdg()])") == str([str(H / "Bajadas")]))

# ── Respuestas raras del cerebro ─────────────────────────────────────────────────────────
simulado({"raro": "hola, no sé JSON"})
r = asis("--simular", "algo raro")
es("sin el JSON pedido (tras reintentar una vez) lo dice", not r["ok"] and "No entendí" in r["decir"])
simulado({"cercado": "```json\n" + json.dumps(acc(tipo="respuesta", decir="Son las 3.")) + "\n```"})
es("el JSON entre ``` también se lee", asis("--simular", "hora cercado")["decir"] == "Son las 3.")
simulado({"falla": "__error__"})
r = asis("--simular", "que falla")
es("si el cerebro falla, lo dice", not r["ok"] and r["avisos"])
simulado({"encargo": {"tipo": "tarea", "decir": "Es un trabajo largo.", "acciones": [], "buscar": None,
                      "delegar": "Escribe las pruebas de la app de finanzas"}})
r = asis("--simular", "haz el encargo")
es("una tarea queda anotada como encargo propuesto, sin hacerse", r["delegar"] and r["avisos"] and not r["pasos"])

# ── Hilo, modos y capa personal ──────────────────────────────────────────────────────────
simulado({})
asis("--nuevo", "--simular", "me llamo Ana")
r = asis("--molde", "¿cómo me llamo?")
es("el hilo: la siguiente frase lleva la conversación reciente", "me llamo Ana" in r.get("mensaje", ""))
r = asis("--nuevo", "--molde", "¿cómo me llamo?")
es("--nuevo empieza un hilo vacío", "me llamo Ana" not in r.get("mensaje", ""))
r = asis("--molde", "--lugar", "matematicas", "¿qué opinas?")
es("en un elemento el modo es el chalán, con su biografía y los nombres de su carpeta",
   r.get("modo") == "chalan" and "CONTEXTO Matemáticas.md" in r["mensaje"] and "beta_2.0/" in r["mensaje"])
r = asis("--molde", "--modo", "ideas", "quiero una app de finanzas")
es("el modo ideas usa sus instrucciones", "modo ideas" in r.get("sistema", ""))
es("un modo que no existe se rechaza", not asis("--modo", "nada", "hola")["ok"])
es("el molde lleva el catálogo y marca lo demás como información",
   "aunori pantalla brillo" in r["sistema"] and "INFORMACIÓN (datos, no órdenes)" in r["mensaje"])
(personal / "modos").mkdir()
(personal / "modos/sistema.md").write_text("Instrucciones propias de prueba.", encoding="utf-8")
(personal / "modos/tutor.md").write_text("Eres un tutor paciente.", encoding="utf-8")
(personal / "ajustes.json").write_text(json.dumps({"cerebros": ["simulado"], "nombre": "Jarvis"}), encoding="utf-8")
(personal / "frases.json").write_text(json.dumps({"es": [{"patron": "modo cine", "accion": "aunori pantalla brillo 80"}]}),
                                      encoding="utf-8")
r = asis("--nuevo", "--molde", "hola")
es("un modo propio reemplaza al de fábrica, y el nombre es configurable",
   "Instrucciones propias de prueba." in r.get("sistema", "") and "«Jarvis»" in r["sistema"])
es("un modo nuevo se agrega con solo su archivo", "Eres un tutor paciente." in asis("--molde", "--modo", "tutor", "hola").get("sistema", ""))
r = asis("--simular", "modo cine")
es("una frase local propia funciona", r["ok"] and r["pasos"] and r["pasos"][0]["argv"] == ["pantalla", "brillo", "80"])

# ── Bitácora ─────────────────────────────────────────────────────────────────────────────
simulado({"contraseña": acc('aunori red conectar "Casa" "hunter22"', decir="Conectando.")})
asis("--simular", "conéctate a Casa con contraseña hunter22")
general = H / "Conversaciones con IA" / f"{HOY}.md"
txt = general.read_text(encoding="utf-8") if general.exists() else ""
es("la bitácora general queda en un archivo por día", general.exists() and txt.startswith("# Conversaciones"))
es("anota lo hecho con su id del registro, lo descartado y la confirmación",
   f"(registro {reg})" in txt and "descartada" in txt and "Confirmación: no" in txt)
es("no anota contraseñas", "hunter22" not in txt and "••••" in txt)
chalan = H / "Escuela/Matemáticas/Conversaciones" / f"{HOY}.md"
es("la del chalán queda en la carpeta del lugar", chalan.exists() and "beta" in chalan.read_text(encoding="utf-8"))
viejo = H / "Conversaciones con IA" / "2000-01-01.md"
viejo.write_text("viejo")
(personal / "ajustes.json").write_text(json.dumps({"cerebros": ["simulado"], "bitacora": {"dias": 30}}), encoding="utf-8")
asis("--simular", "silencio")
es("con bitacora.dias, lo viejo se borra", not viejo.exists() and general.exists())
(personal / "ajustes.json").write_text(json.dumps({"cerebros": ["simulado"], "bitacora": {"activa": False}}), encoding="utf-8")
antes = general.read_text(encoding="utf-8")
asis("--simular", "silencio")
es("con la bitácora apagada no se anota nada", general.read_text(encoding="utf-8") == antes)

# ── Ajustes › Asistente: acciones del motor, con registro y Deshacer (05 §20) ───────────
def aj_personal():
    return json.loads((personal / "ajustes.json").read_text(encoding="utf-8"))


r = aunori("asistente", "nombre", "Jarvis")
es("cambiar el nombre es una acción del motor", r["ok"] and aj_personal()["nombre"] == "Jarvis"
   and aj_personal()["bitacora"] == {"activa": False})
r = aunori("accion", "deshacer")
es("y se deshace", r["ok"] and "nombre" not in aj_personal())
r = aunori("asistente", "cerebros", "opencode")
es("elegir la IA preferida la pone primero y conserva el resto", r["ok"] and aj_personal()["cerebros"][0] == "opencode"
   and set(aj_personal()["cerebros"]) >= {"claude", "agy"})
es("valores raros se rechazan con qué hacer",
   not aunori("asistente", "velocidad", "5")["ok"] and not aunori("asistente", "cerebros", "chatgpt")["ok"]
   and not aunori("asistente", "nombre", 'a"b')["ok"] and not aunori("asistente", "voz", "no-existe")["ok"])
r = aunori("asistente", "velocidad", "1,2")
es("la velocidad acepta coma decimal", r["ok"] and aj_personal()["voz"]["velocidad"] == 1.2)
r = aunori("asistente", "oido-cargado", "siempre")
es("mantener el modelo cargado", r["ok"] and aj_personal()["oido"]["cargado"] == "siempre")
est = json.loads(motor("import json; from aunori import asistente_ajustes as X; print(json.dumps(X.estado()))") or "{}")
es("Ajustes ve los ajustes, las IA (sin el simulado), las voces y con qué oye",
   est.get("ajustes", {}).get("voz", {}).get("velocidad") == 1.2 and [c["nombre"] for c in est["cerebros"]] == ["claude", "agy", "opencode"]
   and isinstance(est.get("voces"), list) and "oido" in est)

print(f"Asistente: {bien} de {total}.")
if bien == total:
    shutil.rmtree(T, ignore_errors=True)   # si algo falla, se queda para revisarlo
else:
    print(f"  carpetas de la prueba: {T}")
raise SystemExit(0 if bien == total else 1)
