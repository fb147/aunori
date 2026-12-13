# SPDX-License-Identifier: GPL-3.0-or-later
"""Acciones de reposo de aunori-raiz (08 §2): valores cerrados y archivos que escriben.

Corre sin root: carga sistema/aunori-raiz como módulo, cambia /etc por una carpeta temporal
y reemplaza la recarga de logind. Uso: python3 -I pruebas/f02-reposo/raiz_reposo.py
"""

import importlib.machinery
import importlib.util
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
cargador = importlib.machinery.SourceFileLoader("aunori_raiz", str(REPO / "sistema" / "aunori-raiz"))
spec = importlib.util.spec_from_loader("aunori_raiz", cargador)
rr = importlib.util.module_from_spec(spec)
cargador.exec_module(rr)

fallos = 0


def ver(nombre: str, cond: bool) -> None:
    global fallos
    print(f"  {'OK   ' if cond else 'FALLA'} {nombre}")
    fallos += not cond


def rechaza(accion, args) -> bool:
    try:
        accion(args)
    except rr.Rechazo:
        return True
    return False


with tempfile.TemporaryDirectory() as d:
    rr.LOGIND = Path(d) / "logind.conf.d" / "90-aunori.conf"
    rr.SLEEP = Path(d) / "sleep.conf.d" / "90-aunori.conf"
    recargas = []
    rr.correr = lambda cmd, timeout=30.0: recargas.append(cmd) or ""

    rr.logind_tapa(["suspender"])
    v = rr._valores_ini(rr.LOGIND)
    ver("logind-tapa suspender escribe HandleLidSwitch=suspend", v.get("HandleLidSwitch") == "suspend")
    ver("con batería y enchufado, igual", v.get("HandleLidSwitchExternalPower") == "suspend")
    ver("con pantalla externa sigue trabajando", v.get("HandleLidSwitchDocked") == "ignore")
    ver("el botón queda en hibernar (de fábrica)", v.get("HandlePowerKey") == "hibernate")
    rr.logind_boton(["apagar"])
    v = rr._valores_ini(rr.LOGIND)
    ver("logind-boton apagar conserva la tapa", v.get("HandlePowerKey") == "poweroff" and v.get("HandleLidSwitch") == "suspend")
    ver("la pulsación larga siempre apaga", v.get("HandlePowerKeyLongPress") == "poweroff")
    ver("logind se recarga (no se reinicia)", all(c[:2] == ["systemctl", "reload"] for c in recargas) and len(recargas) == 2)
    rr.logind_tapa(["suspender-hibernar"])
    v = rr._valores_ini(rr.LOGIND)
    ver("suspender-hibernar usa «sleep»", v.get("HandleLidSwitch") == "sleep" and v.get("HandleLidSwitchExternalPower") == "sleep")
    ver("sin hibernación cae a suspender", v.get("SleepOperation") == "suspend-then-hibernate suspend")
    ver("y conserva el botón", v.get("HandlePowerKey") == "poweroff")
    recargas.clear()
    rr.reposo_config(["shutdown", "30"])
    v = rr._valores_ini(rr.SLEEP)
    ver("reposo-config shutdown 30", v.get("HibernateMode") == "shutdown" and v.get("HibernateDelaySec") == "30min")
    ver("archivos 0644", oct(rr.LOGIND.stat().st_mode & 0o777) == "0o644")

    ver("tapa fuera de la lista se rechaza", rechaza(rr.logind_tapa, ["dormir"]))
    ver("botón con dos valores se rechaza", rechaza(rr.logind_boton, ["hibernar", "apagar"]))
    ver("minutos fuera de la lista se rechazan", rechaza(rr.reposo_config, ["shutdown", "7"]))
    ver("modo desconocido se rechaza", rechaza(rr.reposo_config, ["suspend", "10"]))
    ver("inyección en el valor se rechaza", rechaza(rr.logind_tapa, ["nada\nHandlePowerKey=ignore"]))

print("  raiz (reposo): todo bien" if fallos == 0 else f"  raiz (reposo): {fallos} falla(s)")
sys.exit(1 if fallos else 0)
