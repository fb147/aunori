# SPDX-License-Identifier: GPL-3.0-or-later
"""F13: un encargo dejado en Aunori web (12 §11.2), de ida y vuelta, contra una web falsa y con un agente simulado."""
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-encargos-web-"))
os.environ.update({"HOME": str(T / "casa"), "XDG_STATE_HOME": str(T / "state"), "XDG_CONFIG_HOME": str(T / "config"), "XDG_RUNTIME_DIR": str(T / "run"),
                   "XDG_DATA_HOME": str(T / "data"), "XDG_CACHE_HOME": str(T / "cache"), "AUNORI_SIN_SISTEMA": "1", "LANG": "es_MX.UTF-8", "LANGUAGE": "es", "TZ": "America/Mexico_City",
                   "AUNORI_ASISTENTE_ENCARGO": str(T / "respuesta.json")})
raiz = T / "casa/Trabajo/Huerto"
for c in (raiz, T / "run", T / "config/aunori", T / "state/aunori"):
    c.mkdir(parents=True)
sys.path.insert(0, str(REPO / "motor"))
from aunori import asistente, carpetas, cerebros, encargos, encargos_web, enlace  # noqa: E402

bien = total = 0


def es(nombre, cond, mas=""):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre, mas)


class FalsaWeb:
    def __init__(self):
        self.xs, self.dicho, self.falla = [], [], 0

    def nuevo(self, id_, texto="Agrega el riego", ficha="pro-1", **mas):
        self.xs.append({"id": id_, "ficha": ficha, "texto": texto, "estado": "espera", "pide": "", **mas})
        return self.xs[-1]

    def pedir(self, metodo, ruta, datos=None, /, **q):
        if metodo == "GET":
            return {"encargos": json.loads(json.dumps(self.xs))}
        if self.falla:
            raise enlace.Rechazo(self.falla, "x", "no")
        d = json.loads(json.dumps(datos))
        self.dicho.append(d)
        x = next(x for x in self.xs if x["id"] == d["id"])
        x.update({k: v for k, v in d.items() if k != "atendido"})
        if x["estado"] != "listo" or d.get("atendido"):
            x["pide"] = ""
        return x


def responde(cambios, resumen="Hecho.", correcciones=()):
    (T / "respuesta.json").write_text(json.dumps({"resumen": resumen, "cambios": cambios, "correcciones": list(correcciones)}))


carpetas._cuales = lambda: [("pro-1", "Huerto", raiz, True)]
prendidas = [True]
carpetas.activas = lambda: prendidas[0]
cerebros.instalado = lambda c: True
asistente.ajustes = lambda: {"encargos": {"cerebro": "simulado", "aplicar": "solo"}, "nombre": "Nori"}
lanzados = []
encargos.lanzar = lambda e: lanzados.append(e["id"])
W = FalsaWeb()
plan = raiz / "plan.md"
plan.write_text("# Plan\n\nMacetas grandes.\n")

# lo que espera se empieza; lo de otra carpeta, no
x = W.nuevo("w1")
W.nuevo("w2", ficha="pro-ajeno")
encargos_web.vuelta(W)
es("empieza el suyo", len(lanzados) == 1 and x["estado"] == "trabajando", W.dicho)
es("el ajeno sigue esperando", W.xs[1]["estado"] == "espera")
e = encargos.leer(lanzados[0])
es("nunca se guarda solo, aunque así esté en Ajustes", e["solo"] is False and e["web"] == "w1" and e["carpeta"] == str(raiz))
n = len(W.dicho)
encargos_web.vuelta(W)
es("sin novedades no dice nada", len(W.dicho) == n)
y = W.nuevo("w3", "Otra cosa")
encargos_web.vuelta(W)
es("uno a la vez por carpeta", len(lanzados) == 1 and y["estado"] == "espera")

# termina: la propuesta se cuenta, y aquí no cambió nada
responde([{"archivo": "plan.md", "antes": "Macetas grandes.", "despues": "Macetas grandes.\nRiego por goteo.", "motivo": "lo pidió"}, {"archivo": "../fuera.txt", "antes": "", "despues": "x", "motivo": ""}])
es("se da cuenta de que hay algo que contar", not encargos_web.Vigia._cambio_aqui())
encargos.correr(lanzados[0])
es("y cuando termina, también", encargos_web.Vigia._cambio_aqui())
encargos_web.vuelta(W)
es("queda listo", x["estado"] == "listo" and [c["archivo"] for c in x["cambios"]] == ["plan.md"], x)
es("con sus diferencias", "+Riego por goteo." in x["cambios"][0]["dif"] and "---" not in x["cambios"][0]["dif"], x["cambios"])
es("dice lo que no pudo", "fuera" in x["resumen"], x["resumen"])
es("el archivo sigue igual", plan.read_text() == "# Plan\n\nMacetas grandes.\n" and not (raiz.parent / "fuera.txt").exists())

# se aprueba en el teléfono: se aplica aquí
x["pide"] = "aplicar"
es("dice cuántos cambió", encargos_web.vuelta(W) == 1)
es("aplicado", x["estado"] == "aplicado" and x["pide"] == "" and plan.read_text().endswith("Riego por goteo.\n"), (x, plan.read_text()))

# el que esperaba su turno; el archivo cambia antes de aplicar
responde([{"archivo": "plan.md", "antes": "# Plan", "despues": "# El plan", "motivo": ""}])
encargos_web.vuelta(W)
es("le toca al siguiente", len(lanzados) == 2 and y["estado"] == "trabajando")
encargos.correr(lanzados[1])
encargos_web.vuelta(W)
plan.write_text("Lo cambié a mano.\n")
y["pide"] = "aplicar"
encargos_web.vuelta(W)
es("si el archivo cambió, no se aplica y lo dice", y["estado"] == "listo" and y["pide"] == "" and "cambió" in y["error"] and plan.read_text() == "Lo cambié a mano.\n", y)
y["pide"] = "descartar"
encargos_web.vuelta(W)
es("descartado", y["estado"] == "descartado" and encargos.leer(lanzados[1])["estado"] == "descartado")

# lo que podría ejecutarse (incluso sin +x: scripts y archivos de compilación) no se aplica desde lejos
(raiz / "riega.sh").write_text("#!/bin/sh\necho uno\n")
(raiz / "riega.sh").chmod(0o755)
z = W.nuevo("w4")
responde([{"archivo": "riega.sh", "antes": "echo uno", "despues": "echo dos", "motivo": ""}])
encargos_web.vuelta(W)
encargos.correr(lanzados[2])
encargos_web.vuelta(W)
es("avisa que se revisa aquí", "riega.sh" in z.get("aqui", ""), z)
z["pide"] = "aplicar"
encargos_web.vuelta(W)
es("y no lo aplica aunque lo pidan", z["estado"] == "listo" and "uno" in (raiz / "riega.sh").read_text(), z)
es("scripts sin +x y Makefile también son de cuidado",
   encargos.de_cuidado({"carpeta": str(raiz), "archivos": {"auto.py": {}}}) == "auto.py"
   and encargos.de_cuidado({"carpeta": str(raiz), "archivos": {"Makefile": {}}}) == "Makefile"
   and encargos.de_cuidado({"carpeta": str(raiz), "archivos": {"notas.md": {}}}) == "")

# enlaces simbólicos no entran a _recorrer ni se pueden aplicar
secreto = T / "secreto.txt"
secreto.write_text("no-leer\n")
(raiz / "trampa.txt").symlink_to(secreto)
es("_recorrer omite enlaces simbólicos", (raiz / "trampa.txt") not in list(encargos._recorrer(raiz)))
e_sym = encargos.nuevo("Huerto", str(raiz), "x", "simulado")
encargos.armar(e_sym, {"resumen": "ok", "cambios": [{"archivo": "trampa.txt", "antes": "", "despues": "pwn", "motivo": ""}], "correcciones": []})
es("armar descarta enlaces simbólicos", "trampa.txt" not in e_sym["archivos"] and any("trampa.txt" in x for x in e_sym["descartados"]))
e_sym["estado"] = "listo"
e_sym["archivos"] = {"trampa.txt": {"antes": None, "propuesta": "x"}}
encargos.guardar(e_sym)
bloqueo_sym = False
try:
    encargos._aplicar({"id": e_sym["id"], "aplicado": True})
except ValueError:
    bloqueo_sym = True
es("_aplicar bloquea enlaces simbólicos", bloqueo_sym and secreto.read_text() == "no-leer\n")
encargos._poner_estado({"id": e_sym["id"], "estado": "descartado"})
(raiz / "trampa.txt").unlink()

# se detuvo, se perdió, o no hay con qué
v = W.nuevo("w5")
z["pide"] = "descartar"
encargos_web.vuelta(W)
encargos_web.vuelta(W)
shutil.rmtree(encargos._ruta(lanzados[3]))
encargos_web.vuelta(W)
es("si aquí se perdió, lo dice", v["estado"] == "fallo" and v["error"], v)
cerebros.instalado = lambda c: False
u = W.nuevo("w6")
encargos_web.vuelta(W)
es("sin el agente instalado, lo dice", u["estado"] == "fallo" and "instalado" in u["error"], u)
cerebros.instalado = lambda c: True
h = W.nuevo("w7", estado="listo", pide="descartar")
encargos_web.vuelta(W)
es("uno que ya no conozco se puede soltar", h["estado"] == "descartado")
W.falla = 409
W.nuevo("w8")
encargos_web.vuelta(W)
es("si es de otra computadora, no se atora", True)
W.falla = 0

# el agente de verdad: sin permisos personales, sin claves (Read/Grep/Glob) y con bwrap si existe
visto, envs = [], []
real_subprocess = encargos.subprocess
encargos.subprocess = type("S", (), {"run": staticmethod(lambda cmd, **k: (visto.append(cmd), envs.append(k.get("env") or {})) and type("R", (), {"stdout": json.dumps({"structured_output": {"resumen": "", "cambios": [], "correcciones": []}}), "stderr": "", "returncode": 0})()), "TimeoutExpired": TimeoutError})
os.environ["SSH_AUTH_SOCK"] = "/tmp/falso-ssh.sock"
encargos._agente({"id": "0" * 8, "cerebro": "claude", "instruccion": "x", "carpeta": str(raiz), "web": "w9"}, T)
encargos._agente({"id": "0" * 8, "cerebro": "claude", "instruccion": "x", "carpeta": str(raiz)}, T)
encargos.subprocess = real_subprocess
os.environ.pop("SSH_AUTH_SOCK", None)
ajustes = json.loads(visto[0][visto[0].index("--settings") + 1])
deny = ajustes["permissions"]["deny"]
es("con las claves cerradas en Read, Grep y Glob",
   all(f"{h}(**/.*)" in deny for h in ("Read", "Grep", "Glob")) and visto[0][visto[0].index("--setting-sources") + 1] == "")
es("sin SSH_AUTH_SOCK ni sockets de sesión en el entorno web", "SSH_AUTH_SOCK" not in envs[0])
es("los de aquí siguen como estaban", "--settings" not in visto[1] and visto[1][0] == "claude")
if shutil.which("bwrap"):
    es("web usa bwrap en solo lectura", os.path.basename(visto[0][0]) == "bwrap" and "--ro-bind" in visto[0] and "--tmpfs" in visto[0])
    (T / "casa/.ssh").mkdir(exist_ok=True)
    (T / "casa/.ssh/id_ed25519").write_text("SECRETO")
    textos_bw = T / "state/textos-bw"
    textos_bw.mkdir(parents=True, exist_ok=True)
    prueba_cmd = encargos._envolver_bwrap(["sh", "-c", f"test ! -e \"$HOME/.ssh/id_ed25519\" && test -r {json.dumps(str(plan))} && ! touch {json.dumps(str(raiz / 'no-debe'))} 2>/dev/null"], raiz, textos_bw)
    r_bw = real_subprocess.run(prueba_cmd, capture_output=True, text=True, timeout=15)
    es("bwrap aísla $HOME y monta la carpeta en solo lectura", r_bw.returncode == 0, r_bw.stderr)

# apagado no hace nada, y el vigía solo pregunta cuando toca
prendidas[0] = False
W.nuevo("w10")
n = len(lanzados)
es("apagado, nada", encargos_web.vuelta(W) == 0 and len(lanzados) == n)
prendidas[0] = True
veces = []
g = encargos_web.Vigia()
encargos_web.Vigia._cambio_aqui = staticmethod(lambda: False)
for _ in range(3):
    g.paso(True, lambda: veces.append(1) or 0)
    g.hilo and g.hilo.join(5)
    g.no_antes = 0
es("sin aviso pregunta una vez y se calla", len(veces) == 1, veces)
g.avisada.set()
g.paso(True, lambda: veces.append(1) or 0)
g.hilo.join(5)
es("si la web avisa, va", len(veces) == 2)
time.sleep(0)
shutil.rmtree(T, ignore_errors=True)
print(f"F13 encargos de la web: {bien} de {total} bien.")
sys.exit(bien != total)
