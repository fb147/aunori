#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F18, guías paso a paso (13 §5.12): el archivo no puede correr nada, los pasos se siguen con «listo», lo que se puede comprobar se
comprueba, y un secreto no llega ni a la IA ni a la bitácora."""

import importlib
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from falsos_voz import *  # noqa: E402, F401, F403 — antes que nada: prepara las carpetas de mentira
from aunori import abrir, entornos, guias as G  # noqa: E402

abiertos, hecho = [], set()
de_verdad = G._abrir
G._abrir = lambda p, avanza=False: abiertos.append(p.get("abre"))
G.COMPRUEBA.update({k: (lambda k=k: k in hecho) for k in ("google", "cliente", "ical")})


def di(frase, **k):
    abiertos.clear()
    return A.atender(frase, **k)


def en():
    return G.ahora()


# ── El archivo ──
g = json.loads((REPO / "plantillas/guias/google.json").read_text(encoding="utf-8"))
pasos = [p for c in g["caminos"] for p in c["pasos"]]
es("la guía de Google está completa: textos, y cada «espera» se puede comprobar",
   G._sirve(g) and all(p["texto"].strip() for p in pasos) and all(p["espera"] in G.COMPRUEBA and p.get("falta") for p in pasos if p.get("espera")))
es("solo abre páginas de Google por https o Ajustes", all(str(p.get("abre", "")).startswith(("https://console.cloud.google.com/", "https://calendar.google.com/", "ajustes:cuentas:")) for p in pasos)
   and all(G._https(k["url"]) for p in pasos for k in p.get("enlaces", [])))
es("el paso donde se ve el secreto y el de pegarlo son privados", all(p.get("privado") for p in pasos if p.get("espera") in ("cliente", "ical")) and sum(bool(p.get("privado")) for p in pasos) == 3)

# ── Pedirla y elegir ──
es("sin guía, «listo» no es de una guía", G.atender("listo", "listo", A.coincide) is None)
es("«no conectes google» tampoco, ni una frase larga que lo menciona",
   G.atender("no conectes google", "no conectes google", A.coincide) is None
   and G.atender("x", "ayer en la junta dijeron que hay que conectar google con el sistema de la oficina antes del lunes", A.coincide) is None)
r = di("Nori, ¿me ayudas a conectar mi Google?")
es("pedirla pregunta cuál camino, sin IA y sin abrir nada", r["tipo"] == "guia" and len(r["guia"]["opciones"]) == 2 and not abiertos and not r["cerebro"])
r = di("solo ver mi calendario")
es("el botón con el nombre del camino lo elige y abre su página", en()["camino"] == "calendario" and en()["paso"] == 1 and abiertos == ["https://calendar.google.com/calendar/r/settings"] and r["suelta"] is True)
di("sal de la guía")
es("«sal de la guía» la deja", not en())
for frase in ("2", "el segundo", "completo", "conectarlo completo", "full"):
    di("connect google"), di(frase)
    es(f"«{frase}» elige el completo", en().get("camino") == "completo" and en()["de"] == 7)
    G.salir()

# ── Avanzar, regresar, repetir ──
di("conecta google"), di("el completo")
r = di("listo")
es("«listo» pasa al siguiente y abre su página", en()["paso"] == 2 and len(abiertos) == 1 and "Paso 2 de 7" in r["decir"])
es("el paso trae sus enlaces", len(en()["enlaces"]) == 4 and en()["abre"] == "web")
r = di("¿en qué paso voy?")
es("preguntar en cuál va lo repite sin abrir nada", en()["paso"] == 2 and not abiertos and r["suelta"] is False)
r = di("abre la página")
es("«abre la página» la abre otra vez y no avanza", en()["paso"] == 2 and len(abiertos) == 1)
di("atrás")
es("«atrás» regresa", en()["paso"] == 1)
for frase in ("ya está", "siguiente", "done", "ya lo hice"):
    di(frase)
es("«ya está», «siguiente», «done» y «ya lo hice» avanzan; no son una despedida", en()["paso"] == 5)
es("en el paso del secreto no se mira la pantalla", G.privado())
di("listo")
es("el paso de pegar el ID abre Ajustes en su renglón", abiertos == ["ajustes:cuentas:google"] and en()["abre"] == "ajustes")
r = di("listo")
es("si el cliente no está guardado, «listo» no avanza y dice qué falta", en()["paso"] == 6 and "Aún no veo" in r["decir"] and not abiertos)
hecho.add("cliente")
di("listo")
es("guardado, sí avanza", en()["paso"] == 7)
hecho.add("google")
r = di("ya quedó")
es("conectado, la guía termina", not en() and "conectado" in r["decir"])
r = di("conecta google")
es("si ya está conectado, lo dice y no empieza", not en() and "ya está" in r["decir"])
hecho.discard("google")
di("conecta google"), di("completo")
es("con el cliente ya guardado empieza en conectar, no desde cero", en()["paso"] == 7)
hecho.clear()
G.salir()

# ── A media guía ──
di("conecta google"), di("completo")
m = A.armar_mensaje("¿qué pulso?", A.lugar(""), "sistema", A.ajustes(), [], [G.contexto()])
es("si pregunta otra cosa, la IA sabe en qué paso va y que no pida claves", "paso 1 de 7" in m and "no le pidas ni repitas claves" in m)
es("una pregunta cualquiera no la toma la guía", G.atender("qué hora es en Tokio", "que hora es en tokio", A.coincide) is None and en()["paso"] == 1)
e = json.loads(G._ruta().read_text())
G._ruta().write_text(json.dumps(e | {"hora": time.time() - G.SIGUE - 5}))
es("tras un rato sin tocarla, «listo» vuelve a ser de otra cosa", not en() and G.atender("listo", "listo", A.coincide) is None)
r = di("sigue con la guía")
es("y «sigue con la guía» la retoma donde iba", en().get("paso") == 1 and abiertos)
G.salir()
r = di("sigue con la guía")
es("sin guía a medias, lo dice", "ninguna" in r["decir"])
r = di("conecta google", simular=True)
es("simulada no guarda nada", r["decir"] and not G._ruta().exists())

# ── El secreto ── (armados por partes: aquí no hay ninguno de verdad)
falso, largo = "GOC" + "SPX-" + "a1B2" * 7, "1234567890-" + "abcdefghij" * 3 + ".apps.googleusercontent" + ".com"
for clave in (falso, "el secreto es " + falso, largo, "https://calendar.google.com/calendar/ical/x%40example.com/private-" + "0a" * 16 + "/basic.ics"):
    r = di(clave)
    es("un secreto escrito aquí no va a la IA ni se repite", not r["cerebro"] and clave not in json.dumps(r, ensure_ascii=False) and "Ajustes" in r["decir"])
es("ni queda en ningún archivo", not any(falso in f.read_text(errors="ignore") or largo in f.read_text(errors="ignore") for f in T.rglob("*") if f.is_file()))

# ── Una guía propia ──
propias = Path(G.config_dir()) / "personal" / "guias"
propias.mkdir(parents=True, exist_ok=True)
lanzados = []
G._abrir = de_verdad
G._abrir_pagina = lambda u, avanza=False: lanzados.append(u)
G.interfaz = lambda *a, **k: lanzados.append(a)
malos = ["javascript:alert(1)", "file:///etc/passwd", "rm -rf ~", "http://sin-cifrar.example", "https://a.example/'; ls", "aunori sesion apagar"]
(propias / "vpn.json").write_text(json.dumps({"id": "vpn", "nombre": "La VPN", "dicen": ["configur vpn"], "caminos": [{"id": "u", "nombre": "u", "pasos": [{"texto": f"Paso {i}", "abre": m} for i, m in enumerate(malos)] + [{"texto": "fin", "abre": "https://vpn.example/x"}]}]}))
(propias / "rota.json").write_text("{no es json")
di("configura la vpn")
es("una guía propia se usa igual, y con un solo camino no pregunta", en()["id"] == "vpn" and en()["paso"] == 1)
for _ in malos:
    di("listo")
time.sleep(0.1)
es("un archivo solo puede abrir https: lo demás no hace nada", lanzados == ["https://vpn.example/x"])
G.salir()

# ── Las páginas, en una sola ventana ──
importlib.reload(G)
lanz = []
ventanas = [{"address": "0x1", "class": "kitty"}]
abrir._clientes = lambda: list(ventanas)
abrir._app_navegador = lambda con="": {"id": "nave.desktop", "orden": "nave", "clase": "nave", "base": "nave", "navegador": True}
abrir._lanzar = lambda orden, clase, lug: (lanz.append(orden), ventanas.append({"address": "0x2", "class": "nave"}) if "new-window" in orden else None)
entornos._hypr = lambda lua: lanz.append(("cierra " if "close" in lua else "foco ") + lua[lua.index("0x"):][:3])
abrir.ESPERA_VENTANA = 0.2
G._guardar({"id": "google", "camino": "completo", "paso": 0})
es_sin = abrir._sin_sistema
abrir._sin_sistema = lambda: False
G._abrir_pagina("https://a.example/1")
G._abrir_pagina("https://a.example/2")
sola = list(lanz)
# Zen: cada enlace de fuera, en su ventanita
abrir._lanzar = lambda orden, clase, lug: ventanas.append({"address": f"0x{len(ventanas) + 1}", "class": "nave"})
for avanza in (True, True, False, True):
    lanz.clear()
    G._abrir_pagina("https://a.example/3", avanza)
    es(f"en un navegador de ventanitas, {'avanzar cierra las de los pasos hechos' if avanza else 'abrirla otra vez no cierra nada'}",
       lanz == {3: ["foco 0x2"], 4: ["foco 0x2", "cierra 0x3"], 5: ["foco 0x2"], 6: ["foco 0x2", "cierra 0x4", "cierra 0x5"]}[len(ventanas)])
abrir._sin_sistema = es_sin
lanz = sola
es("la primera página abre ventana y las demás van a esa misma", lanz == ["nave --new-window https://a.example/1", "foco 0x2", "nave --new-tab https://a.example/2"])
G.salir()

terminar("guías")
