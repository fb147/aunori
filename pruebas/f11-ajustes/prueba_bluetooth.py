#!/usr/bin/python3 -I
# SPDX-License-Identifier: GPL-3.0-or-later
"""El agente Bluetooth (05 §4) contra un BlueZ de mentira: vincula, pregunta, falla con motivo y no acepta nada solo."""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[1]
if "AUNORI_BUS_PROPIO" not in os.environ:
    d = tempfile.mkdtemp(prefix="aunori-f11-bt-")
    env = {**os.environ, "AUNORI_BUS_PROPIO": "1", "HOME": d, "XDG_CONFIG_HOME": f"{d}/c", "XDG_STATE_HOME": f"{d}/s", "XDG_CACHE_HOME": f"{d}/k", "XDG_DATA_HOME": f"{d}/d",
           "XDG_RUNTIME_DIR": f"{d}/r", "AUNORI_SIN_SISTEMA": "1", "LANG": "es_MX.UTF-8", "LANGUAGE": "", "LC_ALL": ""}
    Path(f"{d}/r").mkdir(mode=0o700)
    sys.exit(subprocess.run(["dbus-run-session", f"--config-file={REPO / 'pruebas/bus_limpio.conf'}", "--", sys.executable, "-I", __file__, *sys.argv[1:]], env=env, timeout=110).returncode)

os.environ["DBUS_SYSTEM_BUS_ADDRESS"] = os.environ["DBUS_SESSION_BUS_ADDRESS"]
bien = total = 0


def es(que: str, cond: object, mas: object = "") -> None:
    global bien, total
    total += 1
    bien += bool(cond)
    print(f"  {'ok' if cond else 'falla'}: {que}" + (f" ({mas})" if not cond and mas != "" else ""))


falso = subprocess.Popen([sys.executable, "-IB", str(AQUI / "bluez_falso.py")], stdout=subprocess.PIPE, text=True)
assert falso.stdout and falso.stdout.readline().strip() == "listo"


def busctl(metodo: str, *args: str) -> str:
    r = subprocess.run(["busctl", "--system", "--json=short", "call", "org.bluez", "/org/bluez", "org.aunori.Prueba", metodo, *(["s" * len(args)] if args else []), *args],
                       capture_output=True, text=True, timeout=20)
    return json.loads(r.stdout)["data"][0] if r.stdout else r.stderr


def prop(n: int, cual: str, ruta: str = "") -> object:
    r = subprocess.run(["busctl", "--system", "--json=short", "get-property", "org.bluez", ruta or f"/org/bluez/hci0/dev_AA_BB_CC_00_00_{n:02X}",
                        "org.bluez.Adapter1" if ruta else "org.bluez.Device1", cual], capture_output=True, text=True, timeout=5)
    return json.loads(r.stdout)["data"] if r.stdout else None


class Shell:
    """Hace de shell: escribe órdenes y lee lo que dice el agente."""

    def __init__(self) -> None:
        self.p = subprocess.Popen([str(REPO / "motor/bin/aunori"), "bt", "agente"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.cola: queue.Queue[dict] = queue.Queue()
        self.visto: list[dict] = []
        threading.Thread(target=lambda: [self.cola.put(json.loads(x)) for x in self.p.stdout], daemon=True).start()

    def di(self, **o: object) -> None:
        self.p.stdin.write(json.dumps(o) + "\n")
        self.p.stdin.flush()

    def espera(self, que: str, t: float = 4, **con: object) -> dict:
        fin = time.time() + t
        while (falta := fin - time.time()) > 0:
            try:
                x = self.cola.get(timeout=falta)
            except queue.Empty:
                break
            self.visto.append(x)
            if x["que"] == que and all(x.get(k) == v for k, v in con.items()):
                return x
        return {}


MAC = lambda n: f"AA:BB:CC:00:00:{n:02X}"  # noqa: E731
HCI = "/org/bluez/hci0"
s = Shell()
t0 = time.time()
es("se registra y avisa que está listo", s.espera("listo"))
time.sleep(0.2)
es("con el agente puesto, nadie puede vincularse sin que se le abra la puerta", prop(0, "Pairable", HCI) is False)

s.di(orden="vincular", id=MAC(1))
es("unos audífonos: vincula, conecta y dice «hecho»", s.espera("fase", id=MAC(1), fase="vincular") and s.espera("fase", id=MAC(1), fase="conectar")
   and s.espera("hecho", id=MAC(1), orden="vincular"))
es("queda vinculado, de confianza y conectado", [prop(1, x) for x in ("Paired", "Trusted", "Connected")] == [True] * 3)
es("al terminar vuelve a cerrar la puerta", prop(0, "Pairable", HCI) is False)

s.di(orden="vincular", id=MAC(2))
p = s.espera("pide", clase="confirmar")
es("un teléfono: pide confirmar el número, con sus seis cifras", p.get("codigo") == "007305" and p.get("nombre") == "Teléfono de Ana" and p.get("propio") is True, p)
es("mientras no se contesta no es de confianza", prop(2, "Trusted") is False)
s.di(orden="responder", pide=p.get("pide"), valor=True)
es("al decir que sí, queda vinculado aunque no ofrezca nada a qué conectarse", s.espera("hecho", id=MAC(2), orden="vincular") and prop(2, "Paired") and prop(2, "Trusted"))

s.di(orden="vincular", id=MAC(3))
p = s.espera("pide", clase="mostrar")
es("un teclado: muestra qué escribir en él", p.get("codigo") == "654321" and p.get("escritas") == 0, p)
es("y cuenta las teclas", s.espera("pide", clase="mostrar", escritas=4).get("pide") == p.get("pide"))
es("al terminar de escribir se retira y queda", s.espera("ya", pide=p.get("pide")) and s.espera("hecho", id=MAC(3)))

s.di(orden="vincular", id=MAC(4))
p = s.espera("pide", clase="pin")
s.di(orden="responder", pide=p.get("pide"), valor="9999")
f = s.espera("fallo", id=MAC(4))
es("unos viejos que piden un código: con el equivocado, dice que fue el código", f.get("motivo") == "codigo" and prop(4, "Trusted") is False, f)
s.di(orden="vincular", id=MAC(4))
p = s.espera("pide", clase="pin")
s.di(orden="responder", pide=p.get("pide"), valor=" 0000 ")
es("y con el bueno, entra", s.espera("hecho", id=MAC(4)))

s.di(orden="vincular", id=MAC(5))
f = s.espera("fallo", id=MAC(5))
es("uno apagado: dice que no responde y qué hacer", f.get("motivo") == "no-responde" and "modo de vincular" in f.get("texto", ""), f)
s.di(orden="vincular", id=MAC(6))
f = s.espera("fallo", id=MAC(6))
es("uno que rechaza: lo dice con su nombre, y no queda de confianza", f.get("motivo") == "rechazo" and f.get("nombre") == "Reloj Pulso" and prop(6, "Trusted") is False, f)

s.di(orden="vincular", id=MAC(7))
s.espera("fase", id=MAC(7), fase="vincular")
time.sleep(0.2)
es("mientras se vincula, la puerta está abierta", prop(0, "Pairable", HCI) is True)
s.di(orden="cancelar", id=MAC(7))
es("cancelar uno que tarda", s.espera("fallo", id=MAC(7)).get("motivo") == "cancelado")

s.di(orden="conectar", id=MAC(8))
f = s.espera("fallo", id=MAC(8))
es("uno conocido que ya no nos reconoce: dice que hay que volver a vincularlo", f.get("motivo") == "olvidado" and "vuelve a vincularlo" in f.get("texto", ""), f)
s.di(orden="conectar", id=MAC(10))
f = s.espera("fallo", id=MAC(10))
es("uno conocido apagado: «enciéndelo y acércalo»", f.get("motivo") == "no-responde" and "enciéndelo" in f.get("texto", ""), f)
s.di(orden="desconectar", id=MAC(9))
es("desconectar", s.espera("hecho", id=MAC(9), orden="desconectar") and prop(9, "Connected") is False)
s.di(orden="olvidar", id=MAC(9))
es("olvidar", s.espera("hecho", id=MAC(9), orden="olvidar") and prop(9, "Address") is None)
s.di(orden="conectar", id=MAC(9), nombre="Ratón MX")
es("uno que ya no está", s.espera("fallo", id=MAC(9)).get("motivo") == "ya-no-esta")

# lo que empiezan otros
res: dict[str, str] = {}
hilo = threading.Thread(target=lambda: res.update(a=busctl("Entra", MAC(5), "confirmar")))
hilo.start()
p = s.espera("pide", clase="confirmar")
es("otro aparato que quiere vincularse: se pregunta, nunca se acepta solo", p.get("propio") is False and p.get("codigo") == "111222", p)
s.di(orden="responder", pide=p.get("pide"), valor=False)
hilo.join()
es("y al decir que no, se le rechaza", "Reject" in res["a"] and prop(5, "Trusted") is False, res)
hilo = threading.Thread(target=lambda: res.update(b=busctl("Entra", MAC(6), "permiso")))
hilo.start()
p = s.espera("pide", clase="permiso")
s.di(orden="responder", pide=p.get("pide"), valor=True)
hilo.join()
time.sleep(0.9)
es("al decir que sí, entra y queda de confianza cuando BlueZ lo da por hecho", res["b"] == "sí" and prop(6, "Trusted") is True and s.espera("hecho", id=MAC(6)), res)
hilo = threading.Thread(target=lambda: res.update(c=busctl("Entra", MAC(7), "servicio")))
hilo.start()
p = s.espera("pide", clase="servicio")
s.di(orden="cancelar", id=MAC(7))
hilo.join()
es("uno conocido que quiere entrar también pregunta", p and "Reject" in res["c"], (p, res))

s.di(orden="visible", valor=True)
time.sleep(0.3)
es("«visible» abre la puerta y pone el tiempo", prop(0, "Discoverable", HCI) is True and prop(0, "Pairable", HCI) is True)
s.di(orden="visible", valor=False)
time.sleep(0.3)
es("y se cierra al quitarlo", prop(0, "Discoverable", HCI) is False and prop(0, "Pairable", HCI) is False)
s.di(orden="nada")
s.p.stdin.write("esto no es json\n")
s.p.stdin.flush()
es("dice qué se ve, con su señal", any(x["que"] == "cerca" and x["senal"].get(MAC(1)) == -41 for x in s.visto) or s.espera("cerca"), [x for x in s.visto if x["que"] == "cerca"][:1])
es("una línea rota no lo tumba", s.p.poll() is None)
s.p.stdin.close()
es("si el shell se va, se despide de BlueZ y termina", s.p.wait(timeout=4) == 0 and "UnregisterAgent" in busctl("Dice"))

falso.terminate()
print(f"Bluetooth: {bien} de {total}. ({time.time() - t0:.0f} s)")
sys.exit(bien != total)
