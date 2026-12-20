# SPDX-License-Identifier: GPL-3.0-or-later
"""F12: el árbitro de energía (08 §3.2–§3.3), sin tocar el equipo: decidir() es pura.

Orden: térmica > (manual o juego, el más reciente) > entorno > fuente. Más la memoria de lo
manual en XDG temporales, y que «Juego» solo aparece con un juego abierto.
"""
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f12-"))
os.environ.update({"XDG_STATE_HOME": str(T / "state"), "XDG_RUNTIME_DIR": str(T / "run"), "XDG_CONFIG_HOME": str(T / "config"), "AUNORI_IDIOMA": "es"})
(T / "run").mkdir()
sys.path.insert(0, str(REPO / "motor"))
from aunori import arbitro as a  # noqa: E402

bien = total = 0


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


frio = dict(cpu=55.0, gpu=45.0)
enchufado = {"carga": 80, "con_bateria": False}
con_bat = {"carga": 18, "con_bateria": True}
M = lambda h: {"perfil": "ahorro", "hora": h}
J = lambda h: {"app": "Hades", "hora": h}

d = a.decidir({}, **frio, bat=enchufado, juego_abierto="", techo="", entorno="")
es("enchufado: Equilibrado", d == ("equilibrado", "enchufado"))
d = a.decidir({}, **frio, bat=con_bat, juego_abierto="", techo="", entorno="")
es("con batería: Ahorro con su motivo", d == ("ahorro", "con batería al 18 %"))
d = a.decidir({}, **frio, bat=con_bat, juego_abierto="", techo="rendimiento", entorno="Trabajo")
es("el entorno gana a la fuente", d == ("rendimiento", "entorno Trabajo"))
d = a.decidir({"manual": M("2026-12-07T10:00")}, **frio, bat=enchufado, juego_abierto="", techo="rendimiento", entorno="Trabajo")
es("lo manual gana al entorno", d == ("ahorro", "lo elegiste tú"))
d = a.decidir({"manual": M("2026-12-07T10:00"), "juego": J("2026-12-07T11:00")}, **frio, bat=enchufado, juego_abierto="Hades", techo="", entorno="")
es("juego más reciente que lo manual", d == ("juego", "lo pidió Hades"))
d = a.decidir({"manual": M("2026-12-07T12:00"), "juego": J("2026-12-07T11:00")}, **frio, bat=enchufado, juego_abierto="Hades", techo="", entorno="")
es("manual más reciente que el juego", d[0] == "ahorro")
d = a.decidir({"juego": J("2026-12-07T11:00")}, **frio, bat=enchufado, juego_abierto="", techo="", entorno="")
es("sin juego abierto no hay Juego", d[0] == "equilibrado")
d = a.decidir({"juego": J("2026-12-07T11:00")}, cpu=97.0, gpu=50.0, bat=enchufado, juego_abierto="Hades", techo="", entorno="")
es("la térmica baja el juego", d == ("equilibrado", "la CPU llegó a 97 °C"))
d = a.decidir({}, cpu=50.0, gpu=90.0, bat=enchufado, juego_abierto="", techo="rendimiento", entorno="X")
es("GPU caliente también", d[0] == "equilibrado" and "GPU" in d[1])
d = a.decidir({}, cpu=99.0, gpu=None, bat=con_bat, juego_abierto="", techo="", entorno="")
es("Ahorro no sube por la térmica", d[0] == "ahorro")
es("juegos por su clase", all(a.RE_JUEGO.match(c) for c in ("steam_app_1145360", "gamescope", "retroarch"))
   and not a.RE_JUEGO.match("firefox") and not a.RE_JUEGO.match("steam")
   and not a.RE_JUEGO.match("setup.exe") and not a.RE_JUEGO.match("notepad.exe"))
# un juego nativo o Wine por su título; nunca un navegador, reproductor o terminal con ese título
a._NOMBRES.update(hora=__import__("time").monotonic(), lista=["hollow knight", "granja estelar 2", "hades"])
es("juego por su título", a.es_juego("hollow_knight.x86_64", "Hollow Knight") and a.es_juego("Hades.exe", "Hades")
   and a.es_juego("x", "Granja Estelar 2 (Vulkan)") and not a.es_juego("zen", "Hollow Knight Wiki — Zen")
   and not a.es_juego("kitty", "Hollow Knight") and not a.es_juego("vlc", "Hollow Knight")
   and not a.es_juego("mpv", "Hollow Knight") and not a.es_juego("spotify", "Hollow Knight")
   and not a.es_juego("x", "Hollow"))

# con dos pantallas manda el entorno más exigente a la vista
import json  # noqa: E402
from aunori import entornos  # noqa: E402
_ents = [{"numero": 1, "nombre": "Trabajo", "reglas": {"perfil": "ahorro"}},
         {"numero": 2, "nombre": "Juegos", "reglas": {"perfil": "rendimiento"}},
         {"numero": 3, "nombre": "Libre", "reglas": {}}]
entornos.foto = lambda: {"entornos": {"entornos": _ents}}
def _pantallas(*ns):
    (T / "run" / "aunori").mkdir(exist_ok=True)
    (T / "run" / "aunori" / "escritorios.json").write_text(json.dumps({"pantallas": [{"entorno": n} for n in ns]}))
_pantallas(1, 2)
es("juego en una pantalla, trabajo en la otra: rendimiento", a.techo_entorno() == ("rendimiento", "Juegos"))
_pantallas(1, 3)
es("sin regla pesa más que ahorro", a.techo_entorno() == ("", "Libre"))
_pantallas(1)
es("una pantalla: su entorno", a.techo_entorno() == ("ahorro", "Trabajo"))

# luz nocturna con horario
import datetime as _dt  # noqa: E402
from aunori import equipo as _eq  # noqa: E402
_f = {"horario": "fijo", "desde": "21:00", "hasta": "07:00"}
es("horario que cruza la medianoche", [_eq.noche_toca(_f, _dt.datetime(2026, 1, 1, h), None) for h in (20, 22, 3, 8)] == [False, True, True, False])
es("con el sol", _eq.noche_toca({"horario": "sol"}, _dt.datetime.now(), -4) and not _eq.noche_toca({"horario": "sol"}, _dt.datetime.now(), 20))
es("a mano no decide", _eq.noche_toca({"horario": "manual"}, _dt.datetime.now(), -4) is None)
# la luz nocturna vuelve como quedó al entrar (sin lanzar hyprsunset: se simula)
_viva = {"si": False}
_eq._luz_nocturna = lambda: _viva["si"]
_popen_real, _ejecutar_real = _eq.subprocess.Popen, _eq.ejecutar
_eq.subprocess.Popen = lambda *a, **k: _viva.update(si=True)
_eq.ejecutar = lambda cmd, **k: _viva.update(si=_viva["si"] and cmd[:1] != ["pkill"]) or _eq.subprocess.CompletedProcess(cmd, 0, "", "")
_eq._poner_luz(True)
es("encenderla se recuerda", _eq._noche()["encendida"] is True)
_viva["si"] = False   # fin de la sesión: hyprsunset se va sin pasar por _poner_luz
_eq._NOCHE.update(previo=None, repuesta=False)
_eq.luz_paso(None)
es("al entrar, a mano, vuelve encendida", _viva["si"])
_eq._poner_luz(False)
_eq._NOCHE.update(previo=None, repuesta=False)
_eq.luz_paso(None)
es("apagada se queda apagada", not _viva["si"] and _eq._noche()["encendida"] is False)
_eq._poner_luz(True, apagar="2000-01-01T00:00")   # «hasta…» que venció con el equipo apagado
_viva["si"] = False
_eq._NOCHE.update(previo=None, repuesta=False)
_eq.luz_paso(None)
es("su «hasta…» vencido no la vuelve a encender", not _viva["si"] and _eq._noche()["encendida"] is False)
_eq._poner_luz(True)
_viva["si"] = False
_eq._guardar_noche(horario="fijo", desde="21:00", hasta="07:00")
_eq._NOCHE.update(previo=None, repuesta=False)
_eq.luz_paso(None)
es("con horario manda el horario", _viva["si"] == _eq.noche_toca(_eq._noche(), _dt.datetime.now(), None))
_eq._guardar_noche(horario="manual")
_eq.subprocess.Popen, _eq.ejecutar = _popen_real, _ejecutar_real
# horario de No molestar
es("No molestar: su final es hoy o mañana", _eq.nm_fin("07:00", _dt.datetime(2026, 1, 1, 23, 30)) == _dt.datetime(2026, 1, 2, 7, 0)
   and _eq.nm_fin("23:00", _dt.datetime(2026, 1, 1, 22, 0)) == _dt.datetime(2026, 1, 1, 23, 0))
es("No molestar: horario válido o «no»", _eq._validar_nm_horario(["23:00-07:00"]) == {"horario": "23:00-07:00"}
   and _eq._validar_nm_horario(["no"]) == {"horario": ""})
try:
    _eq._validar_nm_horario(["25:00-07:00"]); es("No molestar: hora imposible rechazada", False)
except ValueError:
    es("No molestar: hora imposible rechazada", True)
es("intensidad → kelvin", (_eq.temperatura(10), _eq.temperatura(100)) == (5700, 2800))

a.elegir_manual("rendimiento")
es("se guarda lo manual", a.memoria()["manual"]["perfil"] == "rendimiento")
a.elegir_manual(None)
es("Automático lo olvida", a.memoria()["manual"] is None)

# modos reales de hardware, histéresis térmica y detección de juegos actualizada
es("ahorro apaga turbo y powerd",
   a.plan_hardware("ahorro", con_bateria=True) == {
       "powerprofile": "power-saver", "perfil_raiz": "ahorro", "cpu_turbo": "off",
       "cpu_max": False, "powerd": "off", "gpu_relojes": "libre", "modo_juego_hypr": False,
   })
es("equilibrado con batería apaga powerd; enchufado lo prende",
   a.plan_hardware("equilibrado", con_bateria=True)["powerd"] == "off"
   and a.plan_hardware("equilibrado", con_bateria=False)["powerd"] == "on"
   and a.plan_hardware("equilibrado")["cpu_turbo"] == "on"
   and a.plan_hardware("equilibrado")["modo_juego_hypr"] is False)
es("rendimiento activa potencia sin modo juego Hyprland",
   a.plan_hardware("rendimiento")["powerprofile"] == "performance"
   and a.plan_hardware("rendimiento")["powerd"] == "on"
   and a.plan_hardware("rendimiento")["modo_juego_hypr"] is False)
es("juego activa toda la potencia y modo juego Hyprland",
   a.plan_hardware("juego") == {
       "powerprofile": "performance", "perfil_raiz": "alto", "cpu_turbo": "on",
       "cpu_max": True, "powerd": "on", "gpu_relojes": "libre", "modo_juego_hypr": True,
   })
es("juego aguanta 96 °C en CPU sin recorte prematuro",
   a.decidir({"juego": J("2026-12-07T11:00")}, cpu=96.0, gpu=70.0, bat=enchufado, juego_abierto="Hades", techo="", entorno="")[0] == "juego")
es("histéresis térmica mantiene enfriamiento hasta bajar de 88 °C",
   a.decidir({"juego": J("2026-12-07T11:00"), "termica": {"activa": True}}, cpu=91.0, gpu=60.0, bat=enchufado, juego_abierto="Hades", techo="", entorno="")[0] == "equilibrado")
es("al enfriar por debajo de 88/80 °C vuelve a juego",
   a.decidir({"juego": J("2026-12-07T11:00"), "termica": {"activa": True}}, cpu=84.0, gpu=75.0, bat=enchufado, juego_abierto="Hades", techo="", entorno="")[0] == "juego")
a._NOMBRES.update(hora=__import__("time").monotonic(), lista=["fortnite", "hollow knight", "granja estelar 2"])
es("Fortnite y GranjaEstelar2 detectados; Antigravity y lanzador Epic ignorados",
   a.es_juego("fortniteclient-win64-shipping.exe", "Fortnite  ")
   and a.es_juego("granjaestelar2.exe", "GranjaEstelar2")
   and not a.es_juego("antigravity", "Fortnite Connection Troub...")
   and not a.es_juego("com.epicgames.eglv2", "Fortnite"))

# Modo rendimiento automático (03 §6.6): batería al 20 % o menos, o el perfil Ahorro
es("modo rendimiento: solo con batería baja o en Ahorro",
   a.modo_rendimiento_auto(True, "equilibrado") and a.modo_rendimiento_auto(False, "ahorro")
   and not a.modo_rendimiento_auto(False, "equilibrado") and not a.modo_rendimiento_auto(False, "juego"))

print(f"F12: {bien} de {total} bien.")
raise SystemExit(0 if bien == total else 1)
