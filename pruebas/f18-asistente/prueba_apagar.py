#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F18, apagarlo y quitarlo (13 §13.1): apagado está apagado, y quitarlo borra lo suyo y nada más.

En carpetas temporales y con un «systemctl» de mentira que hace con los enlaces lo mismo que el de verdad (también que
«disable» borre la unidad enlazada). Su PATH solo tiene programas que no tocan el equipo."""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f18-apagar-"))
H, BIN, U = T / "home", T / "bin", T / "config/systemd/user"
DATOS, ENCARGOS = T / "data/aunori/asistente", T / "state/aunori/asistente/encargos"
UNIDAD, ARRANCA = U / "aunori-asistente.service", U / "hyprland-session.target.wants/aunori-asistente.service"
PERSONAL, SETTINGS = T / "config/aunori/personal/asistente/ajustes.json", H / ".claude/settings.json"
for d in (H, BIN, T / "run", U, DATOS, ENCARGOS, PERSONAL.parent, SETTINGS.parent, T / "cache"):
    d.mkdir(parents=True, exist_ok=True)
for x in "bash sh env python3 du cut numfmt sed rm ln mkdir readlink dirname basename grep touch cat cmp mv sleep".split():
    (BIN / x).symlink_to(f"/usr/bin/{x}")
FALSOS = {
    "systemctl": f'''echo "$*" >>"{T}/systemctl.log"; U="{U}"; W="$U/hyprland-session.target.wants"; A=aunori-asistente.service
case " $* " in *" aunori-asistente.service "*) ;; *) exit 0 ;; esac
case " $* " in
  *" is-active "*) [ -e "{T}/activo" ] ;;
  *" enable "*) mkdir -p "$W"; ln -sfn "$(readlink "$U/$A")" "$W/$A"; case " $* " in *" --now "*) touch "{T}/activo" ;; esac ;;
  *" disable "*) rm -f "$W/$A" "$U/$A" ;;
  *" stop "*) rm -f "{T}/activo" ;;
  *" start "* | *" restart "*) touch "{T}/activo" ;;
esac''',
    "pacman": "exit 1", "whisper-cli": "exit 0",
    "curl": f'echo "$*" >>"{T}/curl.log"; exit 1', "sudo": f'echo "$*" >>"{T}/sudo.log"',
}
for nombre, guion in FALSOS.items():
    (BIN / nombre).write_text(f"#!/usr/bin/bash\n{guion}\n", encoding="utf-8")
    (BIN / nombre).chmod(0o755)
ENV = {"HOME": str(H), "PATH": str(BIN), "LANG": "es_MX.UTF-8", "AUNORI_IDIOMA": "es", "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
       "XDG_STATE_HOME": str(T / "state"), "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"), "DBUS_SESSION_BUS_ADDRESS": f"unix:path={T}/no-hay"}
bien = total = 0


def es(nombre, cond, detalle=""):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre, f"({detalle})" if detalle != "" else "")


def corre(*a, entrada="", **env):
    return subprocess.run([str(x) for x in a], env={**ENV, **env}, input=entrada, capture_output=True, text=True, timeout=60)


def aunori(*a):
    r = corre(REPO / "motor/bin/aunori", *a, "--json")
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"ok": False, "mensaje": r.stderr.strip()}


def motor(codigo):
    r = corre(BIN / "python3", "-IB", "-c", "import json, sys; sys.path.insert(0, sys.argv[1]); " + codigo, REPO / "motor")
    return r.stdout.strip() or r.stderr.strip()


def pedidos():
    p = T / "systemctl.log"
    r = p.read_text().splitlines() if p.exists() else []
    p.unlink(missing_ok=True)
    return r


def teclas():
    """Lo que Hyprland lee: ¿pone las teclas del asistente?"""
    m = re.search(r"\n asistente = (\w+)", (T / "cache/aunori/hypr/datos.lua").read_text(encoding="utf-8"))
    return m[1] if m else None


def modulo(que, entrada="", **env):
    return corre(REPO / "modulos/asistente" / que, entrada=entrada, **env)


corriendo = (T / "activo").exists
r = aunori("asistente", "encendido", "sí")
es("sin instalar, no hay nada que encender, y lo dice", not r["ok"] and "aún no está instalado" in r["mensaje"], r)
aunori("hypr", "generar")
es("sin instalar, tampoco tiene teclas", teclas() == "false")

# ── Instalarlo ──
(DATOS / "modelos").mkdir()
(DATOS / "modelos/ggml-small.bin").write_text("modelo")
r = modulo("instalar")
es("instalado: corre, arranca con la sesión y tiene sus teclas", r.returncode == 0 and corriendo() and ARRANCA.is_symlink() and teclas() == "true", r.stdout + r.stderr)

# ── Apagarlo, con el gancho de Claude Code puesto y un encargo a medias ──
PERSONAL.write_text(json.dumps({"nombre": "Nori", "voz": {"claude_code": "siempre"}}), encoding="utf-8")
AJENO = {"hooks": [{"type": "command", "command": "mi-aviso"}]}
SETTINGS.write_text(json.dumps({"model": "x", "hooks": {"Stop": [AJENO]}}), encoding="utf-8")
motor("from aunori import claude_code as C; C.poner_gancho(True)")
gancho = lambda: "aunori-asistente" in SETTINGS.read_text(encoding="utf-8")  # noqa: E731
con_gancho = gancho()
ID = "abcd1234"
agente = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(50)", ID], stdout=subprocess.DEVNULL)
(ENCARGOS / ID / "textos").mkdir(parents=True)
(ENCARGOS / ID / "encargo.json").write_text(json.dumps({"id": ID, "lugar": "x", "carpeta": str(H), "instruccion": "algo", "estado": "trabajando", "solo": True,
                                                       "creado": "2026-01-01T00:00:00", "pid": agente.pid, "archivos": {}, "nombre": "Nori"}), encoding="utf-8")
pedidos()
r = aunori("asistente", "encendido", "no")
p = pedidos()
es("apagado: lo dice y se puede deshacer", r["ok"] and r["mensaje"].startswith("Asistente: apagado") and r["datos"].get("registro"), r)
es("apagado: se detuvo y no vuelve con la sesión", not corriendo() and not ARRANCA.is_symlink())
es("apagado: sigue instalado (sin «disable», que borraría la unidad)", UNIDAD.is_symlink() and not any("disable" in x for x in p), p)
es("apagado: systemd se entera de que ya no arranca", any("daemon-reload" in x for x in p), p)
es("apagado: sus teclas quedan libres", teclas() == "false")
es("apagado: el gancho de Claude Code se va, y el de la persona se queda", con_gancho and not gancho() and "mi-aviso" in SETTINGS.read_text(encoding="utf-8"))
try:
    fin = agente.wait(5)
except subprocess.TimeoutExpired:
    fin = None
    agente.kill()
e = json.loads((ENCARGOS / ID / "encargo.json").read_text(encoding="utf-8"))
es("apagado: el encargo a medias se detiene, y dice por qué", fin is not None and e["estado"] == "fallo" and "apagar" in e["error"] and not (ENCARGOS / ID / "textos").exists(), e)

# ── Nada lo despierta ──
ASIS = REPO / "motor/bin/aunori-asistente"
t0 = time.monotonic()
r = corre(ASIS, "tecla", "abajo")
es("apagado: una tecla que lo llame no lo arranca, y contesta al momento", r.returncode == 1 and "apagado" in r.stderr and not any(" start " in f" {x} " for x in pedidos()) and time.monotonic() - t0 < 2, r.stderr)
for a in (["hola"], ["decir", "hola"], ["charla"], ["aprender"], ["voces", "probar", "x"], ["oido", "bajar"]):
    r = corre(ASIS, *a)
    es(f"apagado: «aunori-asistente {a[0]}» dice que está apagado", r.returncode == 1 and "está apagado" in r.stderr and not r.stdout, (r.stdout, r.stderr))
es("apagado: los encargos terminados sí se pueden ver", ID in corre(ASIS, "encargos").stdout)
r = modulo("instalar")
p = pedidos()
es("apagado: actualizar no lo enciende ni baja nada", r.returncode == 0 and "así se queda" in r.stdout and not corriendo() and not ARRANCA.is_symlink() and UNIDAD.is_symlink()
   and not any(w in x.split() for x in p for w in ("enable", "start", "restart")) and not (T / "curl.log").exists(), (r.stdout, p))
es("apagado: su prueba dice que está como debe", modulo("probar").returncode == 0)
aunori("apariencia", "luz", "suave")
es("apagado: un cambio de aspecto no le devuelve las teclas", teclas() == "false")
est = json.loads(motor("from aunori import asistente_ajustes as X; print(json.dumps(X.estado()))"))
es("Ajustes sabe que está apagado y cuánto ocupa", est["apagado"] is True and est["ocupa"] > 0, est.get("ocupa"))

# ── Encenderlo, y Deshacer ──
r = aunori("asistente", "encendido", "sí")
es("encendido: corre, vuelve con la sesión, con sus teclas y su gancho", r["ok"] and corriendo() and ARRANCA.is_symlink() and teclas() == "true" and gancho(), r)
r = aunori("accion", "deshacer", r["datos"]["registro"])
es("Deshacer lo regresa a apagado", r["ok"] and not corriendo() and teclas() == "false", r)
aunori("asistente", "encendido", "sí")
SETTINGS.write_text("{esto no es json", encoding="utf-8")
r = aunori("asistente", "encendido", "no")
es("con un settings.json roto se apaga igual, sin tocarlo", r["ok"] and not corriendo() and SETTINGS.read_text(encoding="utf-8") == "{esto no es json", r)
SETTINGS.unlink()
aunori("asistente", "encendido", "sí")

# ── Solo la persona ──
cat = motor("from aunori import asistente as A; print(json.dumps([list(k) for k in A.catalogo()]))")
es("la IA no puede apagarlo ni quitarlo: no está en su catálogo", len(json.loads(cat)) > 100 and not {("asistente", "encendido"), ("sis", "quitar")} & {tuple(x) for x in json.loads(cat)})

# ── Quitarlo ──
(DATOS / "natural").mkdir()
(DATOS / "natural/pesado").write_bytes(b"x" * 3_000_000)
(DATOS / "nombre.json").write_text("{}")
charla = H / "Documentos/Conversaciones con IA/hoy.md"
charla.parent.mkdir(parents=True)
charla.write_text("hola")
r = modulo("quitar", entrada="\n")
es("quitar pregunta antes, y con Enter no toca nada", r.returncode == 0 and "No se quitó nada" in r.stdout and "2.9 MB" in r.stdout and UNIDAD.is_symlink() and corriendo() and (DATOS / "nombre.json").exists(), r.stdout + r.stderr)
r = modulo("quitar", entrada="s\n")
es("quitar: se va el servicio y lo que bajó, y dice cuánto liberó", r.returncode == 0 and "Se liberaron 2.9 MB" in r.stdout and not UNIDAD.is_symlink() and not ARRANCA.is_symlink() and not corriendo() and not DATOS.exists(), r.stdout + r.stderr)
es("quitar: se quedan sus ajustes, las conversaciones y los encargos", PERSONAL.exists() and charla.exists() and (ENCARGOS / ID / "encargo.json").exists())
es("quitar: ya no tiene teclas", teclas() == "false")
r = aunori("sis", "quitar", "asistente")
es("ya quitado, no hay qué quitar", not r["ok"] and "no está instalado" in r["mensaje"], r)
(DATOS / "modelos").mkdir(parents=True)
(DATOS / "modelos/ggml-small.bin").write_text("modelo")
r_inst = modulo("instalar")
es("sin IA instalada en PATH, el módulo avisa y menciona opencode, Antigravity o Claude Code",
   r_inst.returncode == 0 and "ninguna IA instalada" in (r_inst.stdout + r_inst.stderr) and "opencode" in (r_inst.stdout + r_inst.stderr), r_inst.stdout + r_inst.stderr)
r = modulo("quitar", entrada="n\n", AUNORI_DESINSTALAR="1")
es("al desinstalar Aunori el servicio se va siempre; los modelos, si se dice que sí", not UNIDAD.is_symlink() and not corriendo() and (DATOS / "modelos").exists(), r.stdout + r.stderr)

# ── El instalador: «no» de fábrica (10 §7) ──
t = (REPO / "instalar").read_text(encoding="utf-8")
ofrecer = re.search(r"(?ms)^    ofrecer\(\) \{.*?^    \}\n", t)[0]
fila = lambda m: f[0] if (f := re.search(rf"(?m)^ *ofrecer {m} .*$", t)) else f'ofrecer {m} "¿{m}?"'  # noqa: E731


def elige(m, tecla):
    r = corre(BIN / "bash", "-c", f'. "{REPO}/modulos/comun.sh"; en_lista() {{ local x="$1" y; shift; for y in "$@"; do [ "$x" = "$y" ] && return 0; done; return 1; }}\n'
              f'MOD_DISPONIBLES=({m}); MOD_ELEGIDOS=()\n{ofrecer}\n{fila(m)}\necho "eligió: ${{MOD_ELEGIDOS[*]}}"', entrada=tecla, AUNORI_DIR=str(REPO))
    return r.stdout.rsplit("eligió:", 1)[-1].strip()


es("el instalador solo lo pone si la persona dice que sí", elige("asistente", "\n") == "" and elige("asistente", "s\n") == "asistente" and elige("raiz", "\n") == "raiz")


# ── Para qué se va a usar (10 §7) ──
usos = re.search(r"(?ms)^preguntar_usos\(\) \{.*?^\}\n", t)[0]
titulo = re.search(r"(?m)^titulo\(\) .*$", t)[0]
dice = re.search(r"(?m)^uso_dice\(\) .*$", t)[0]


def elige_usos(tecla):
    r = corre(BIN / "bash", "-c", f'. "{REPO}/modulos/comun.sh"; en_lista() {{ local x="$1" y; shift; for y in "$@"; do [ "$x" = "$y" ] && return 0; done; return 1; }}\n'
              f'USOS_DISPONIBLES=(estudiar oficina programar jugar foto); USOS_ELEGIDOS=(); elegir_uso() {{ USOS_ELEGIDOS+=("$1"); }}\n{titulo}\n{dice}\n{usos}\npreguntar_usos\n'
              f'echo "eligió: ${{USOS_ELEGIDOS[*]}}"', entrada=tecla, AUNORI_DIR=str(REPO))
    return r.stdout.rsplit("eligió:", 1)[-1].strip()


es("para qué se usa: Enter es «nada más lo de siempre», valen varios números, y uno que no existe se vuelve a preguntar",
   elige_usos("\n") == "" and elige_usos("1 4\n") == "estudiar jugar" and elige_usos("4,1\n") == "jugar estudiar" and elige_usos("9\n2\n") == "oficina" and elige_usos("hola\n\n") == "",
   [elige_usos(x) for x in ("\n", "1 4\n", "4,1\n", "9\n2\n", "hola\n\n")])


def elige_prog(g, tecla):
    r = corre(BIN / "bash", "-c", f'. "{REPO}/modulos/comun.sh"; \n'
              f'_preg_txt="$(sed -n "s/^# pregunta: //p" "{REPO}/paquetes/programas/{g}.txt")"\n'
              f'if preguntar_sn "$(t "¿{{pregunta}}?" pregunta="$(t "$_preg_txt")")"; then echo "eligió: {g}"; else echo "eligió: "; fi',
              entrada=tecla, AUNORI_DIR=str(REPO))
    return r.stdout.rsplit("eligió:", 1)[-1].strip()


es("lo recomendado, uno por uno: Enter es «sí»", elige_prog("ocr", "\n") == "ocr" and elige_prog("ocr", "n\n") == "")

# ── La política de privacidad nombra cada interruptor de lo que se envía (13 §13.1) ──
privacidad = (REPO / "PRIVACY.md").read_text(encoding="utf-8")
ingles = json.loads((REPO / "idiomas/en.json").read_text(encoding="utf-8"))
pagina = (REPO / "shell/superficies/ajustes/PagAsistente.qml").read_text(encoding="utf-8")
es("PagAsistente guía cuando no hay IA y oculta Modelo y esfuerzo vacío",
   "Cómo conectar una IA" in pagina and "visible: p.listo && p.hayIa" in pagina)
interruptores = {c: m[1] if (m := re.search(rf'clave: "ast-{c}"; titulo: Idioma\.t\("([^"]+)"\)', pagina)) else "" for c in ("cosas", "equipo", "ventana", "leer", "capturas", "bitacora")}
es("PRIVACY.md dice cómo se apaga cada dato, en los dos idiomas",
   all(t and f"**{t}**" in privacidad and f"**{ingles[t]}**" in privacidad for t in interruptores.values()), interruptores)
de_fabrica = json.loads((REPO / "plantillas/asistente/ajustes.json").read_text(encoding="utf-8"))["datos"]
es("no hay un dato nuevo sin su interruptor ahí", set(de_fabrica) == {"ventana_activa", "aunori", "equipo", "leer_archivos", "capturas", "capturas_nunca"}, sorted(de_fabrica))

print(f"Asistente, apagarlo y quitarlo: {bien} de {total}.")
if bien != total:
    print(f"  carpetas de la prueba: {T}")
sys.exit(bien != total)
