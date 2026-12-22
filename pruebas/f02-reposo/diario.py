# SPDX-License-Identifier: GPL-3.0-or-later
"""El diario del reposo (08 §5.3 y §5.5): cómo se juntan los renglones de root en un descanso, qué se da
por malo y qué no. Con un diario inventado; no duerme el equipo ni lee el de verdad.
Uso: python3 -I pruebas/f02-reposo/diario.py
"""

import datetime as dt
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f02-"))
os.environ.update({"XDG_STATE_HOME": str(T / "state"), "XDG_CONFIG_HOME": str(T / "config"), "AUNORI_IDIOMA": "es", "AUNORI_SIN_SISTEMA": "1"})
sys.path.insert(0, str(REPO / "motor"))
from aunori import reposo  # noqa: E402

fallos = 0


def ver(nombre, cond):
    global fallos
    print(f"  {'OK   ' if cond else 'FALLA'} {nombre}")
    fallos += not cond


arranque = reposo.encendido()
antes = arranque - 100_000      # todo esto pasó antes de este encendido


def hora(s):
    return dt.datetime.fromtimestamp(s).astimezone().isoformat(timespec="seconds")


def linea(s, evento, **v):
    return json.dumps({"hora": hora(s), "evento": evento, **v}, ensure_ascii=False)


D = T / "reposo.jsonl"
STH = "suspend-then-hibernate"
D.write_text("\n".join([
    "esto no es json",
    linea(antes, "se duerme", tipo=STH, fase="suspend", motivo="tapa cerrada", bateria=80),
    linea(antes + 600, "vuelve", tipo=STH, fase="suspend", bateria=80),
    linea(antes + 610, "comprobación", ok=False, gpu="imagen trabada (Flip event timeout)", wifi="El Wi-Fi responde.", bluetooth="bien"),
    linea(antes + 1000, "se duerme", tipo=STH, fase="suspend", motivo="tapa cerrada", bateria=79, nucleo="7.9.9-1"),
    linea(antes + 1600, "vuelve", tipo=STH, fase="suspend", bateria=78),
    linea(antes + 1605, "se duerme", tipo=STH, fase="hibernate", motivo="orden, botón o inactividad", bateria=78, nucleo="7.9.9-1"),
    linea(antes + 9000, "vuelve", tipo=STH, fase="hibernate", bateria=78),
    linea(antes + 9010, "comprobación", ok=False, gpu="imagen trabada (Flip event timeout)", wifi="falla: x", bluetooth="no volvió"),
    linea(antes + 20000, "se duerme", tipo="hibernate", fase="hibernate", motivo="batería al 5 %", bateria=5, nucleo="7.9.9-1"),
]) + "\n", encoding="utf-8")
c = reposo.ciclos(8, D)
textos = [reposo.contar(x) for x in c]
ver("un renglón por descanso, el más nuevo primero", len(c) == 3 and c[0]["desde"] > c[1]["desde"] > c[2]["desde"])
ver("suspender y después hibernar es uno solo", textos[1]["titulo"] == "Suspendido 10 min y después hibernado 2 h 3 min")
ver("hibernó y el equipo encendió de cero: se dice", c[0]["perdido"] and textos[0]["titulo"] == "Hibernó y no pudo volver")
ver("y que fue con otro núcleo", "otro núcleo" in textos[0]["detalle"])
ver("lo que falló, con palabras", textos[1]["fallas"] == ["la imagen se quedó trabada", "el Wi-Fi no respondió", "Bluetooth no volvió"])
ver("los renglones viejos no dan por mala la GPU", textos[2]["bien"] and textos[2]["titulo"] == "Suspendido 10 min")
ver("sin diario no hay nada", reposo.ciclos(8, T / "no-existe") == [])
D.write_text(D.read_text() + "x" * 200_000 + "\n" + linea(antes + 30000, "se duerme", tipo="suspend", fase="suspend", motivo="tapa cerrada", bateria=50)
             + "\n" + linea(antes + 30030, "vuelve", tipo="suspend", fase="suspend", bateria=50) + "\n")
ver("un diario enorme se lee solo por el final", len(reposo.ciclos(8, D)) == 1 and reposo.contar(reposo.ciclos(1, D)[0])["titulo"] == "Suspendido 30 s")

# ── avisos ──
dados = []
reposo.avisar = lambda t, cuerpo="", **k: dados.append((t, cuerpo))
reposo.DIARIO = D
ahora = time.time()
reposo.al_entrar()
ver("si volvió, al entrar no se avisa nada", not dados)
D.write_text(linea(arranque - 3600, "se duerme", tipo="hibernate", fase="hibernate", motivo="batería al 5 %", bateria=5, nucleo="7.9.9-1") + "\n")
reposo.al_entrar()
reposo.al_entrar()
ver("la sesión hibernada que se perdió se avisa, una sola vez", len(dados) == 1 and "no se pudo recuperar" in dados[0][0])
dados.clear()
D.write_text(linea(ahora - 60, "se duerme", tipo="suspend", fase="suspend", motivo="tapa cerrada", bateria=50, nucleo="x") + "\n"
             + linea(ahora - 20, "vuelve", tipo="suspend", fase="suspend", bateria=50) + "\n")
ver("al volver espera a que root termine de comprobar", reposo.al_volver(ahora - 20) is False and not dados)
D.write_text(D.read_text() + linea(ahora - 5, "comprobación", ok=False, gpu="bien", wifi="falla: x", bluetooth="bien") + "\n")
ver("y entonces dice qué no volvió", reposo.al_volver(ahora - 20) is True and dados == [("Al volver, algo no quedó bien", "El Wi-Fi no respondió.")])

# ── el gancho de root, con el registro del núcleo inventado ──
cargador = importlib.machinery.SourceFileLoader("aunori_diario", str(REPO / "sistema" / "reposo" / "aunori-diario"))
spec = importlib.util.spec_from_loader("aunori_diario", cargador)
gd = importlib.util.module_from_spec(spec)
cargador.exec_module(gd)
reloj = {"t": ahora}
gd.time = type("Reloj", (), {"time": staticmethod(lambda: reloj["t"]), "sleep": staticmethod(lambda s: reloj.update(t=reloj["t"] + s))})
gd.subprocess.run = lambda *a, **k: type("R", (), {"returncode": 0, "stdout": "GPU 0", "stderr": ""})()
gd.Path = lambda *a: type("P", (), {"exists": lambda self: True})()
dice = {"t": lambda desde: ""}
gd._nucleo_dice = lambda desde: dice["t"](desde)
ver("GPU sin mensajes: bien", gd._gpu(ahora) == ("bien", True))
dice["t"] = lambda desde: "Flip event timeout on head 1" if desde <= ahora else ""
ver("un cuadro perdido al encender la pantalla no es un fallo", gd._gpu(ahora)[1] is True)
dice["t"] = lambda desde: "Flip event timeout on head 1"
ver("si no para, está trabada", gd._gpu(ahora) == ("imagen trabada (Flip event timeout)", False))
ver("el gancho nunca le pregunta a la GPU", "temperatura_cpu()" in (REPO / "sistema/reposo/aunori-diario").read_text() and "cr.temperatura()" not in (REPO / "sistema/reposo/aunori-diario").read_text())

print("  diario: todo bien" if fallos == 0 else f"  diario: {fallos} falla(s)")
sys.exit(1 if fallos else 0)
