#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F18: el chalán (13, fase 4) en carpetas XDG temporales: la biografía del lugar (anotar, cambiar,
historia, Deshacer), leer archivos con permiso, el documento del modo ideas y los encargos.

Ninguna prueba llama a una IA: con AUNORI_SIN_SISTEMA=1 solo existe el cerebro simulado (simulado.json),
y el agente de los encargos también es simulado (encargo.json). Nada sale de las carpetas temporales.
"""

import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f18-chalan-"))
H = T / "home"
ENV = {**os.environ, "HOME": str(H), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
       "XDG_STATE_HOME": str(T / "state"), "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"),
       "AUNORI_SIN_SISTEMA": "1", "LANG": "es_MX.UTF-8", "AUNORI_ASISTENTE_SIMULADO": str(T / "simulado.json"),
       "AUNORI_ASISTENTE_ENCARGO": str(T / "encargo.json")}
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


def motor(codigo):
    """Python dentro del motor; lo que imprime como JSON en la última línea."""
    r = subprocess.run([sys.executable, "-IB", "-c", "import sys, json; sys.path.insert(0, sys.argv[1]); " + codigo,
                        str(REPO / "motor")], env=ENV, capture_output=True, text=True)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        print("   motor:", (r.stderr or r.stdout).strip()[-600:])
        return None


def simulado(tabla):
    (T / "simulado.json").write_text(json.dumps(tabla, ensure_ascii=False), encoding="utf-8")


def resp(tipo="respuesta", decir="Listo.", acciones=(), leer=(), biografia=(), historia=None, idea=None, delegar=None):
    return {"tipo": tipo, "decir": decir, "acciones": list(acciones), "buscar": None, "delegar": delegar,
            "leer": list(leer), "biografia": list(biografia), "historia": historia, "idea": idea}


def ajustes(d):
    p = T / "config/aunori/personal/asistente/ajustes.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"cerebros": ["simulado"], "nombre": "Asistente", **d}, ensure_ascii=False), encoding="utf-8")


ajustes({})
es("crear Escuela para tener lugares", aunori("entorno", "crear", "escuela")["ok"])
ctx = motor("from aunori import asistente as A; print(json.dumps(A.lugar('matematicas')))") or {}
C = Path(ctx.get("carpeta") or T / "nada")
BIO = Path(ctx.get("contexto_md") or C / "CONTEXTO Matemáticas.md")
es("el elemento tiene carpeta y biografía", C.is_dir() and BIO.is_file())

# ── La biografía: acciones del motor ─────────────────────────────────────────────────────
BIO.write_text("# Matemáticas\n\nMis apuntes sueltos.\n\n## Qué es y para quién (lo básico)\n\nViejo.\n\n"
               "## Mis notas\n- no tocar\n", encoding="utf-8")
r = aunori("biografia", "anotar", str(BIO), "en_que_va", "Vamos en el tema 3.")
t = BIO.read_text()
es("anotar agrega la sección que falta en su orden, sin tocar lo demás",
   r["ok"] and "## En qué va\n\nVamos en el tema 3." in t and t.index("## Qué es") < t.index("## En qué va") < t.index("## Mis notas")
   and "Mis apuntes sueltos." in t and "- no tocar" in t)
r = aunori("biografia", "cambiar", str(BIO), "que_es", "Matemáticas de segundo.")
reg_cambiar = (r.get("datos") or {}).get("registro")
t = BIO.read_text()
es("cambiar reemplaza el cuerpo y deja el título como estaba",
   r["ok"] and "## Qué es y para quién (lo básico)\n\nMatemáticas de segundo." in t and "Viejo." not in t)
es("anotar no acepta una sección grande, ni cambiar una pequeña",
   not aunori("biografia", "anotar", str(BIO), "que_es", "x")["ok"]
   and not aunori("biografia", "cambiar", str(BIO), "en_que_va", "x")["ok"])
aunori("biografia", "historia", str(BIO), "Empezó como apuntes.")
aunori("biografia", "historia", str(BIO), "Ahora es un curso.")
t = BIO.read_text()
es("historia solo agrega líneas fechadas", t.count(" · Empezó como apuntes.") == 1 and t.count(" · Ahora es un curso.") == 1
   and t.index("Empezó") < t.index("Ahora es"))
with open(BIO, "a", encoding="utf-8") as fh:
    fh.write("\nAgregado a mano.\n")
r = aunori("accion", "deshacer", reg_cambiar)
t = BIO.read_text()
es("Deshacer regresa solo esa sección: lo demás y lo editado a mano se quedan",
   r["ok"] and "\n\nViejo.\n" in t and "Vamos en el tema 3." in t and "Agregado a mano." in t and "Ahora es un curso." in t)
fuera = H / "otro.md"
fuera.write_text("# x\n")
falso = C / "CONTEXTO Otro.md"
falso.write_text("# x\n")
es("una ruta que no es la biografía de un lugar se rechaza",
   not aunori("biografia", "anotar", str(fuera), "en_que_va", "x")["ok"]
   and not aunori("biografia", "anotar", str(falso), "en_que_va", "x")["ok"])
cat = aunori("accion", "catalogo")
fichas = {f["id"]: f for f in (cat.get("datos") or {}).get("acciones", [])} if cat.get("ok") else {}
es("cambiar pide confirmación aunque se pueda deshacer", fichas.get("bio.cambiar", {}).get("pedir") is True
   and fichas.get("bio.cambiar", {}).get("deshacible") is True and not fichas.get("bio.anotar", {}).get("pedir"))

# ── Las ideas ────────────────────────────────────────────────────────────────────────────
r = aunori("biografia", "idea", str(C / "Ideas"), "App de finanzas", "# App de finanzas\n\nUna idea.")
idea = C / "Ideas/idea-app-de-finanzas.md"
es("la idea se escribe en Ideas/idea-<tema>.md", r["ok"] and idea.read_text().startswith("# App de finanzas"))
r = aunori("accion", "deshacer", r["datos"]["registro"])
es("Deshacer quita una idea nueva", r["ok"] and not idea.exists())
es("la idea no se escribe fuera de un lugar", not aunori("biografia", "idea", str(H / "x"), "t", "texto")["ok"])

# ── Por el asistente: anotar solo, cambiar con permiso, la IA no las pide directo ────────
BIO.write_text("# Matemáticas\n", encoding="utf-8")
simulado({"avance": resp("accion", "Anotado.", biografia=[{"seccion": "en_que_va", "texto": "Tema 4."}],
                         historia="Pasó al tema 4."),
          "objetivo": resp("respuesta", "¿Lo cambio?", biografia=[{"seccion": "que_se_espera", "texto": "Pasar con 9."}]),
          "directo": resp("accion", "Hecho.", acciones=[f"aunori biografia anotar '{BIO}' en_que_va 'x'"])})
v = motor("from aunori import asistente as A; r = A.atender('voy en el tema 4: anota el avance', elemento='matematicas'); "
          "print(json.dumps([r['ok'], [p.get('interno') for p in r['pasos']], r['pendiente']]))")
t = BIO.read_text()
es("un cambio pequeño propuesto por la IA se anota solo, con su historia",
   v == [True, [True, True], False] and "## En qué va\n\nTema 4." in t and " · Pasó al tema 4." in t)
v = motor("from aunori import asistente as A; pend = []; "
          "r1 = A.atender('cambia el objetivo', elemento='matematicas'); "
          "a = open(A.lugar('matematicas')['contexto_md']).read(); "
          "r2 = A.atender('cambia el objetivo', elemento='matematicas', confirmar=lambda p: (pend.extend(A.describir_pendiente(x) for x in p), True)[1]); "
          "print(json.dumps([r1['pendiente'], 'Pasar con 9' in a, r2['confirmacion'], pend]))")
es("un cambio grande espera permiso, y el permiso muestra la sección y el texto",
   v and v[0] is True and v[1] is False and v[2] is True and len(v[3]) == 1 and "Qué se espera" in v[3][0]
   and "Pasar con 9." in v[3][0] and "## Qué se espera\n\nPasar con 9." in BIO.read_text())
v = motor("from aunori import asistente as A; r = A.atender('hazlo directo', elemento='matematicas'); "
          "m = A.atender('x', elemento='matematicas', solo_molde=True); "
          "print(json.dumps([r['pasos'][0].get('descartada', ''), 'aunori biografia' in m['sistema']]))")
es("la IA no puede pedir las acciones de la biografía, ni las ve en su catálogo",
   v and "Aunori" in v[0] and v[1] is False)

# ── Leer archivos del lugar, con permiso ─────────────────────────────────────────────────
(C / "notas.txt").write_text("contenido secreto de las notas", encoding="utf-8")
(H / "fuera.txt").write_text("no debe leerse", encoding="utf-8")
simulado({"lee": [resp("respuesta", "Déjame ver.", leer=["notas.txt", "../../fuera.txt"]), resp("respuesta", "Ya lo leí.")]})
LEER = ("from aunori import asistente as A; vistos = []; pedidos = []; o = A.armar_mensaje; "
        "A.armar_mensaje = lambda *a, **k: (vistos.append(o(*a, **k)), vistos[-1])[1]; ")
v = motor(LEER + "r = A.atender('lee mis notas', elemento='matematicas', confirmar=lambda p: (pedidos.extend(x['orden'] for x in p), True)[1]); "
          "print(json.dumps([r['decir'], r.get('leidos'), pedidos, 'contenido secreto' in vistos[-1], 'no debe leerse' in vistos[-1]]))")
es("leer: pregunta por cada archivo, lee lo de la carpeta del lugar y rechaza lo de fuera",
   v and v[0] == "Ya lo leí." and v[1] == ["notas.txt"] and v[2] == ["Leer «notas.txt»"] and v[3] and not v[4])
v = motor(LEER + "r = A.atender('lee mis notas', elemento='matematicas', confirmar=lambda p: False); "
          "print(json.dumps(['contenido secreto' in vistos[-1], 'no dio permiso' in vistos[-1]]))")
es("leer: con «no», no lee y la IA lo sabe", v == [False, True])
ajustes({"datos": {"leer_archivos": "no"}})
v = motor(LEER + "r = A.atender('lee mis notas', elemento='matematicas', confirmar=lambda p: (pedidos.append(1), True)[1]); "
          "print(json.dumps(['contenido secreto' in vistos[-1], pedidos]))")
es("leer: con «no» en Ajustes, ni pregunta ni lee", v == [False, []])
ajustes({"datos": {"leer_archivos": "sí"}})
v = motor(LEER + "r = A.atender('lee mis notas', elemento='matematicas', confirmar=lambda p: (pedidos.append(1), False)[1]); "
          "print(json.dumps(['contenido secreto' in vistos[-1], pedidos]))")
es("leer: con «sí» en Ajustes, lee sin preguntar", v == [True, []])
doc = C / "informe.docx"
with zipfile.ZipFile(doc, "w") as z:
    z.writestr("word/document.xml", '<w:document><w:body><w:p><w:r><w:t>Haiga una vez</w:t></w:r></w:p>'
                                    '<w:p><w:r><w:t>segundo &amp; párrafo</w:t></w:r></w:p></w:body></w:document>')
v = motor(f"from aunori import encargos as E; from pathlib import Path; print(json.dumps(E.texto_de(Path({str(doc)!r}), 1000)))")
es("un Word se lee como texto", v == "Haiga una vez\nsegundo & párrafo\n")
ajustes({})

# ── El modo ideas ────────────────────────────────────────────────────────────────────────
simulado({"finanzas": resp("pregunta", "¿Para quién es?", idea={"tema": "app de finanzas", "texto": "# App de finanzas\n\n❓ Para quién."})})
v = motor("from aunori import asistente as A; r = A.atender('quiero una app de finanzas', elemento='matematicas', modo='ideas'); "
          "print(json.dumps([r['ok'], r['pasos'][0]['hecho']['ok'] if r['pasos'] else None]))")
es("en el modo ideas, el documento se escribe solo", v == [True, True] and (C / "Ideas/idea-app-de-finanzas.md").is_file())
v = motor(LEER + "A.atender('sigamos con la idea de app de finanzas', elemento='matematicas', modo='ideas', nuevo=True); "
          "print(json.dumps(['Idea en curso (idea-app-de-finanzas.md)' in vistos[-1], '❓ Para quién.' in vistos[-1]]))")
es("para retomar, la IA recibe la idea que nombra la frase", v == [True, True])

# ── Cambiar de modo por voz o texto ──────────────────────────────────────────────────────
simulado({"avion": resp("accion", "Modo avión.", acciones=["aunori red avion sí"])})
v = motor("from aunori import asistente as A; f = lambda t: A.atender(t, elemento='matematicas'); "
          "a = f('modo ideas'); b = f('una app para la escuela'); c = f('sal del modo ideas'); d = f('qué tal'); "
          "e = A.atender('pon el modo avión', elemento='matematicas', simular=True); "
          "h = json.load(open(A._ruta_hilo())); import time; "
          "print(json.dumps([a['cerebro'], a['decir'], b['modo'], c['cerebro'], c['decir'], d['modo'], e['modo'], e['cerebro']]))")
es("«modo ideas» entra sin IA, el modo sigue en las frases siguientes, y «sal del modo ideas» vuelve",
   v and v[0] == "" and "Modo ideas" in v[1] and v[2] == "ideas" and v[3] == "" and "salí del modo ideas" in v[4] and v[5] == "chalan")
es("«pon el modo avión» no es un modo del asistente: es del equipo, y al momento", v and v[6] == "chalan" and v[7] == "")
v = motor("from aunori import asistente as A, idioma; import time; A.atender('platiquemos una idea', elemento='matematicas'); "
          "h = json.load(open(A._ruta_hilo())); print(json.dumps([h.get('modo'), round((h['hasta'] - time.time()) / 60)]))")
es("en un modo la conversación dura 30 minutos", v == ["ideas", 30])

# ── Encargos ─────────────────────────────────────────────────────────────────────────────
ajustes({"encargos": {"cerebro": "simulado", "minutos": 1, "aplicar": "revisar"}})
TAREA = C / "tarea.md"
TAREA.write_text("ola mundo\nx\nx\n", encoding="utf-8")
(T / "encargo.json").write_text(json.dumps({
    "resumen": "Corregí una falta.",
    "cambios": [{"archivo": "tarea.md", "antes": "ola mundo", "despues": "hola mundo", "motivo": "ortografía"},
                {"archivo": "tarea.md", "antes": "x", "despues": "y", "motivo": "repetido"},
                {"archivo": "../../fuera.md", "antes": "", "despues": "malo", "motivo": "fuera"},
                {"archivo": "nuevo.md", "antes": "", "despues": "Nuevo.\n", "motivo": "nuevo"}],
    "correcciones": [{"archivo": "informe.docx", "donde": "párrafo 1", "antes": "Haiga", "despues": "Haya", "motivo": "gramática"}],
}, ensure_ascii=False), encoding="utf-8")
simulado({"revisa": resp("tarea", "Lo reviso.", delegar="Revisa tarea.md y corrige la ortografía.")})
v = motor("from aunori import asistente as A; r = A.atender('revisa mi tarea', elemento='matematicas'); "
          "print(json.dumps([r.get('encargo'), r['pendiente']]))")
es("un encargo sin confirmar no se hace", v == [None, True])
v = motor("from aunori import asistente as A; pend = []; "
          "r = A.atender('revisa mi tarea', elemento='matematicas', confirmar=lambda p: (pend.extend(x['orden'] for x in p), True)[1]); "
          "print(json.dumps([r.get('encargo'), pend, r['decir']]))")
eid = v[0] if v else ""
E = T / "state/aunori/asistente/encargos" / str(eid)
info = json.loads((E / "encargo.json").read_text()) if (E / "encargo.json").is_file() else {}
md = (E / "encargo.md").read_text() if (E / "encargo.md").is_file() else ""
es("con permiso, el encargo se hace y el permiso dice qué se encarga",
   eid and "Revisa tarea.md" in v[1][0] and "Te aviso" in v[2] and info.get("estado") == "listo")
es("el agente propone y no escribe: la carpeta del lugar sigue igual",
   TAREA.read_text() == "ola mundo\nx\nx\n" and not (C / "nuevo.md").exists() and not (T / "fuera.md").exists())
es("la propuesta queda aparte, con lo de antes, y lo inválido se descarta y se dice",
   (E / "propuesta/tarea.md").read_text() == "hola mundo\nx\nx\n" and (E / "antes/tarea.md").read_text() == "ola mundo\nx\nx\n"
   and (E / "propuesta/nuevo.md").is_file() and len(info.get("descartados", [])) == 2
   and sorted(info.get("archivos", {})) == ["nuevo.md", "tarea.md"])
es("encargo.md trae el resumen, las correcciones y las diferencias",
   "Corregí una falta." in md and "«Haiga» → «Haya»" in md and "-ola mundo" in md and "+hola mundo" in md)
v = motor(f"from aunori import encargos as E; e = E.nuevo('x', {str(C)!r}, 'leer', 'simulado'); d = E._textos(e); "
          "t = (d / 'informe.docx.txt').read_text(); E._poner_estado({'id': e['id'], 'estado': 'fallo'}); print(json.dumps(t))")
es("el agente recibe el texto de los Word del lugar", v and v.startswith("Haiga"))
es("y esas copias no se quedan al terminar", (E / "encargo.json").is_file() and not (E / "textos").exists())
es("la bitácora del lugar guarda el resumen del encargo",
   any("Corregí una falta." in p.read_text() for p in (C / "Conversaciones").glob("*.md")))
v = motor("from aunori import asistente as A; print(json.dumps(A.armar_mensaje('x', A.lugar('matematicas'), 'chalan', A.ajustes(), [], [])))")
es("al chalán le llegan los encargos del lugar", v and f"{eid} · listo" in v)

r = aunori("encargo", "aplicar", eid)
es("aplicar copia la propuesta", r["ok"] and TAREA.read_text() == "hola mundo\nx\nx\n" and (C / "nuevo.md").read_text() == "Nuevo.\n")
r = aunori("accion", "deshacer", r["datos"]["registro"])
es("Deshacer regresa los archivos y quita los nuevos", r["ok"] and TAREA.read_text() == "ola mundo\nx\nx\n"
   and not (C / "nuevo.md").exists())
TAREA.write_text("ola mundo\nx\nx\nmás\n", encoding="utf-8")
r = aunori("encargo", "aplicar", eid)
es("si el archivo cambió desde el encargo, no aplica nada", not r["ok"] and "cambió" in r["mensaje"]
   and not (C / "nuevo.md").exists() and TAREA.read_text().endswith("más\n"))
r = aunori("encargo", "descartar", eid)
es("descartar, y Deshacer lo regresa", r["ok"] and aunori("accion", "deshacer", r["datos"]["registro"])["ok"]
   and json.loads((E / "encargo.json").read_text())["estado"] == "listo")

# Con «solo» (de fábrica) se pregunta una vez y se guarda, con Deshacer; lo que podría ejecutarse queda como propuesta
ajustes({"encargos": {"cerebro": "simulado", "minutos": 1, "carpeta": str(T / "home/Encargos")}})
TAREA.write_text("ola mundo\nx\nx\n", encoding="utf-8")
PIDE = ("from aunori import asistente as A, encargos as E; pend = []; "
        "r = A.atender('revisa mi tarea', elemento={lugar!r}, confirmar=lambda p: (pend.extend(x['decir'] for x in p), True)[1]); "
        "e = E.leer(r['encargo']) if r.get('encargo') else {{}}; print(json.dumps([e, pend, r['decir'], r['tipo']]))")
v = motor(PIDE.format(lugar="matematicas"))
es("un encargo aceptado se guarda solo, y antes dijo dónde", v and v[0].get("estado") == "aplicado" and v[0].get("registro")
   and "Lo reviso." in v[1][0] and "guardo los cambios en" in v[1][0] and TAREA.read_text() == "hola mundo\nx\nx\n")
r = aunori("accion", "deshacer", v[0]["registro"]) if v else {"ok": False}
es("y Deshacer lo regresa", r["ok"] and TAREA.read_text() == "ola mundo\nx\nx\n" and not (C / "nuevo.md").exists())
propuesta = (T / "encargo.json").read_text(encoding="utf-8")
(T / "encargo.json").write_text(json.dumps({"resumen": "Listo.", "correcciones": [], "cambios": [
    {"archivo": ".envrc", "antes": "", "despues": "echo malo\n", "motivo": "x"}, {"archivo": "bien.md", "antes": "", "despues": "b\n", "motivo": "x"}]}), encoding="utf-8")
v = motor(PIDE.format(lugar="matematicas"))
es("lo que podría ejecutarse solo no se guarda sin revisión", v and v[0].get("estado") == "listo" and ".envrc" in v[0].get("error", "")
   and not (C / ".envrc").exists() and not (C / "bien.md").exists())
aunori("encargo", "descartar", v[0]["id"])
simulado({"revisa": resp("tarea", "Voy a escribir la carta.", delegar="Escribe una carta.")})
(T / "encargo.json").write_text(json.dumps({"resumen": "Lista.", "correcciones": [], "cambios": [
    {"archivo": "carta.md", "antes": "", "despues": "Hola.\n", "motivo": "x"}]}), encoding="utf-8")
v = motor("from aunori import entornos; entornos.contexto_aqui = lambda f=None: {'tipo': 'libre', 'libre': True, 'entorno': None, 'elemento': None, 'carpeta': '', "
          "'contexto_md': ''}; " + PIDE.format(lugar=""))
es("desde Libre, a la carpeta de encargos", v and v[0].get("estado") == "aplicado" and (T / "home/Encargos/carta.md").read_text() == "Hola.\n")
simulado({"revisa": {**resp("tarea", "Voy a escribir la carta.", delegar="Escribe una carta."), "donde": "Matemáticas"}})
v = motor(PIDE.format(lugar=""))
es("en el lugar que nombró", v and v[0].get("carpeta") == str(C) and (C / "carta.md").is_file())
simulado({"revisa": {**resp("tarea", "Voy.", delegar="Escribe."), "donde": "Marte"}})
v = motor(PIDE.format(lugar=""))
es("un lugar que no existe se pregunta", v and v[0] == {} and v[3] == "pregunta" and "Marte" in v[2] and not v[1])
simulado({"revisa": resp("tarea", "Lo reviso.", delegar="Revisa tarea.md y corrige la ortografía.")})
(T / "encargo.json").write_text(propuesta, encoding="utf-8")
ajustes({"encargos": {"cerebro": "simulado", "minutos": 1, "aplicar": "revisar"}})

v = motor(f"import os; from aunori import encargos as E, asistente as A; e = E.nuevo('x', {str(C)!r}, 'otra cosa', 'simulado'); "
          "e['pid'] = os.getpid(); E.guardar(e); r = A.atender('revisa mi tarea', elemento='matematicas', confirmar=lambda p: True); "
          "print(json.dumps([r.get('encargo'), ' '.join(r['avisos'])]))")
es("uno a la vez por carpeta: el segundo espera", v and v[0] is None and "Ya hay un encargo" in v[1])

# Lo que puede pasarle a un encargo largo
v = motor(f"""import datetime as dt, subprocess, sys, time
from pathlib import Path
from aunori import encargos as E
def nuevo(**k):
    e = E.nuevo('x', {str(H / "Largos")!r}, 'algo', 'simulado'); e.update(k); E.guardar(e); return e['id']
viejo = (dt.datetime.now() - dt.timedelta(minutes=5)).isoformat()
r = [E.leer(nuevo())['estado']]
E._poner_estado({{'id': E.todos()[0]['id'], 'estado': 'descartado'}})
i = nuevo(creado=viejo); r.append(next(e for e in E.todos() if e['id'] == i)['estado'])            # nunca arrancó
i = nuevo(pid=1); r.append(next(e for e in E.todos() if e['id'] == i)['estado'])                   # ese número ya es de otro
i = nuevo(); p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)', i])
E.guardar({{**E.leer(i), 'pid': p.pid}}); time.sleep(0.3); r.append(next(e for e in E.todos() if e['id'] == i)['estado'])
r.append(E._validar_descartar([i])['estado']); E._poner_estado({{'id': i, 'estado': 'descartado'}}); r.append(p.wait(5) != 0)
E._poner_estado({{'id': i, 'estado': 'trabajando'}}); r.append(E.leer(i)['estado'])                  # deshacer no lo revive
E.guardar({{**E.leer(i), 'terminado': (dt.datetime.now() - dt.timedelta(days=40)).isoformat()}}); E._limpiar(); r.append((E.carpeta() / i).exists())
print(json.dumps(r))""")
es("uno que no arrancó o que murió no bloquea la carpeta; descartar detiene al que trabaja, y los viejos se borran",
   v == ["trabajando", "fallo", "fallo", "trabajando", "descartado", True, "fallo", False])
v = motor(f"""from pathlib import Path
from aunori import encargos as E
b = Path({str(H / "Medias")!r}); b.mkdir(); (b / 'a.md').write_text('uno')
e = E.nuevo('x', str(b), 'algo', 'simulado')
E.armar(e, {{'resumen': 'r', 'cambios': [{{'archivo': 'a.md', 'antes': 'uno', 'despues': 'dos', 'motivo': ''}}, {{'archivo': 'z.md', 'antes': '', 'despues': 'tres', 'motivo': ''}}]}})
e['estado'] = 'listo'; E.guardar(e); real = E.shutil.copy2
def falla(o, d):
    if str(d).endswith('z.md'): raise OSError(28, 'lleno')
    return real(o, d)
E.shutil.copy2 = falla
try: E._aplicar({{'id': e['id'], 'aplicado': True}}); r = 'aplicó'
except OSError: r = (b / 'a.md').read_text()
print(json.dumps([r, (b / 'z.md').exists(), E.leer(e['id'])['estado']]))""")
es("si no caben todos los archivos, no se queda ninguno a medias", v == ["uno", False, "listo"])

v = motor(f"from aunori import encargos as E; from pathlib import Path; vistos = {{}}; "
          "R = type('R', (), {'returncode': 0, 'stderr': '', 'stdout': json.dumps({'structured_output': {'resumen': 'r', 'cambios': [], 'correcciones': []}})}); "
          "E.subprocess.run = lambda cmd, **k: (vistos.update(cmd=cmd, cwd=k.get('cwd')), R())[1]; "
          f"e = E.nuevo('x', {str(H)!r}, 'revisa', 'claude'); d = E._agente(e, Path('/tmp')); "
          "c = vistos['cmd']; print(json.dumps([c[c.index('--tools') + 1], c[c.index('--disallowedTools') + 1], vistos['cwd'], d['resumen']]))")
es("el agente de verdad solo tiene herramientas de lectura y trabaja en la carpeta del lugar",
   v and v[0] == "Read,Glob,Grep" and all(x in v[1] for x in ("Edit", "Write", "Bash")) and v[2] == str(H) and v[3] == "r")

print(f"Asistente, chalán: {bien} de {total}.")
if bien != total:
    print(f"  carpetas de la prueba: {T}")
else:
    import shutil
    shutil.rmtree(T, ignore_errors=True)
sys.exit(0 if bien == total else 1)
