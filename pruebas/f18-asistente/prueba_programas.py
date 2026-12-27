#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F18, instalar y quitar apps (13 §5.11).

Sin tocar el equipo: pacman, paru y las apps son falsos, y no se abre ninguna terminal. El guion de la terminal sí se corre
de verdad, con órdenes de mentira: el turno, el aviso al terminar y lo que pasa si se cierra a la mitad."""

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f18-programas-"))
H, bin_ = T / "home", T / "bin"
os.environ.update({"HOME": str(H), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"), "XDG_STATE_HOME": str(T / "state"),
                   "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"), "AUNORI_SIN_SISTEMA": "1", "AUNORI_IDIOMA": "es",
                   "PATH": f"{bin_}:/usr/bin:/bin"})
os.environ.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
apps = T / "sistema" / "applications"
for d in (H, bin_, T / "run", T / "config/aunori/personal/asistente", T / "state", T / "cache", T / "data", apps):
    d.mkdir(parents=True, exist_ok=True)

# El equipo de mentira: qué hay en los repositorios, en AUR e instalado
(T / "repos").write_text("chromium\nfirefox\ngnome-calculator\nhtop\nsteam\nobs-studio\nzen-browser-bin\nkrita\nkrusader\n")
(T / "aur").write_text("google-chrome 2377 gromit\nraro-app 3 None\ncursor-bin 97 alguien\n")
(T / "puestos").write_text("zen-browser-bin\nkitty\nhtop\nlibcosa\n")
(bin_ / "pacman").write_text(f"""#!/bin/sh
o=$1; for x; do ult=$x; done
case $o in
-Si) grep -qx -- "$ult" {T}/repos ;;
-Qq) grep -qx -- "$ult" {T}/puestos ;;
-Ssq) grep -- "$ult" {T}/repos ;;
-Qqo) case $ult in */zen.desktop) echo zen-browser-bin;; */kitty.desktop) echo kitty;; */cosa.desktop) echo libcosa;; */htop.desktop) echo htop;; *) exit 1;; esac ;;
-Qlq) case $ult in google-chrome) echo /usr/bin/google-chrome; echo /usr/share/applications/google-chrome.desktop;; esac ;;
-Rsp) case $ult in libcosa) echo "error: failed to prepare transaction (could not satisfy dependencies)" >&2
                    echo ":: removing libcosa breaks dependency 'libcosa' required by editor" >&2; exit 1;; htop) echo htop; echo jq;; *) echo "$ult"; echo dbus-glib;; esac ;;
esac
""")
(bin_ / "paru").write_text(f"""#!/bin/sh
for x; do ult=$x; done
l=$(grep -- "^$ult " {T}/aur) || exit 1
set -- $l
printf 'Repository : aur\\nName       : %s\\nMaintainer : %s\\nVotes      : %s\\n' "$1" "$3" "$2"
""")
for f in bin_.iterdir():
    f.chmod(0o755)


def app(id_, nombre, exec_, extra=""):
    (apps / f"{id_}.desktop").write_text(f"[Desktop Entry]\nType=Application\nName={nombre}\nExec={exec_}\n{extra}", encoding="utf-8")


app("zen", "Zen Browser", "/opt/zen/zen-bin %u", "MimeType=x-scheme-handler/http;x-scheme-handler/https;text/html;\n")
app("kitty", "kitty", "kitty")
app("cosa", "Cosa", "cosa")
app("htop", "Htop", "htop", "Terminal=true\n")
app("miatajo", "Mi atajo", "sh -c algo")
app("Saltarin", "Saltarín 2", "steam steam://rungameid/42")
(T / "config" / "mimeapps.list").write_text("[Default Applications]\nx-scheme-handler/http=zen.desktop\nx-scheme-handler/https=zen.desktop\n", encoding="utf-8")
sys.path.insert(0, str(REPO / "motor"))

from aunori import acciones, asistente as A, asistente_servicio as S, juegos, programas as P  # noqa: E402

P.accesos.carpetas = lambda: (apps,)
acciones.cargar_todo()
bien = total = 0


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


def error(f, *a):
    try:
        f(*a)
        return ""
    except ValueError as ex:
        return str(ex)


# ── Qué paquete es ──
c = P.buscar("Chrome")
es("«Chrome» es google-chrome, de AUR", (c["paquete"], c["via"], c["conocida"], c["nombre"]) == ("google-chrome", "paru", True, "Google Chrome"))
es("«el navegador Chrome» también", P.buscar("el navegador chrome")["paquete"] == "google-chrome")
es("mal oído («crome») también", P.buscar("crome")["paquete"] == "google-chrome")
es("Firefox sale de los repositorios", (P.buscar("firefox")["paquete"], P.buscar("firefox")["via"]) == ("firefox", "pacman"))
es("un paquete por su nombre hablado: «gnome calculator»", P.buscar("gnome calculator")["paquete"] == "gnome-calculator")
es("un paquete que existe no se confunde con una conocida que se le parece", P.buscar("krusader")["paquete"] == "krusader")
r = P.buscar("raro-app")
es("una de AUR que nadie conoce: con sus votos y sin quien la cuide", (r["conocida"], r["votos"], r["cuida"]) == (False, 3, False))
m = error(P.buscar, "gnome")
es("si no está, dice las que se parecen", "gnome-calculator" in m)
es("lo que no existe, no lo inventa", "No encuentro" in error(P.buscar, "zxqwv"))
es("nada de opciones ni rutas como nombre", all(error(P.buscar, x) for x in ("--root=/", "../x", "a;b", "$(x)", "")))
(T / "config/aunori/personal/programas.json").write_text(json.dumps({"programas": [{"nombre": "Mi editor", "dicen": ["editor"], "paquetes": ["krita"]}]}))
es("las propias mandan", P.buscar("mi editor")["paquete"] == "krita")
which = P.shutil.which
P.shutil.which = lambda x, *a, **k: None if x == "paru" else which(x, *a, **k)
es("sin paru lo explica", "falta paru" in error(P.buscar, "chrome"))
P.shutil.which = which
fabrica = json.loads((REPO / "plantillas/programas.json").read_text())["programas"]
nombres = [n for p in fabrica for n in P._nombres(p)]
es("en la lista de fábrica ningún nombre se repite entre apps", len([n for p in fabrica for n in set(P._nombres(p))]) == len(set(nombres) | {f"{n}·" for n in {"libreoffice"}}))
es("y todos los paquetes tienen un nombre válido", all(P.re.fullmatch(r"[a-z0-9][a-z0-9+._@-]*", x) for p in fabrica for x in p["paquetes"]))

# ── La acción ──
corr = acciones.buscar("apps", "instalar")
v = corr.validar(["chrome", "abrir"])
es("«abrir» al final la abre al terminar", v["abrir"] and not corr.validar(["chrome"])["abrir"])
es("de AUR conocida: avisa y no pregunta", "AUR" in corr.avisar(v, "asistente") and not corr.pedir_si(v))
rara = corr.validar(["raro-app"])
es("de AUR desconocida: pregunta, con sus votos", corr.pedir_si(rara) and "3 votos" in corr.avisar(rara, "asistente"))
es("lo que ya está no se vuelve a instalar", "ya está" in error(corr.validar, ["zen"]))
q = acciones.buscar("apps", "quitar")
z = q.validar(["zen"])
es("quitar Zen: su paquete y lo que ya nadie usa", (z["paquete"], z["tambien"], z["sola"]) == ("zen-browser-bin", ["dbus-glib"], False))
es("avisa si es el único navegador", "único navegador" in q.avisar(z, "asistente"))
es("lo que Aunori necesita no se quita", "Aunori necesita" in error(q.validar, ["kitty"]))
h = q.validar(["htop"])
es("si arrastraría algo de Aunori (jq), se quita solo ella", h["sola"] and h["tambien"] == [])
es("lo que otra app necesita no se quita, y dice cuál", "editor" in error(q.validar, ["cosa"]))
es("un acceso hecho a mano no es un paquete", "no vino de un paquete" in error(q.validar, ["mi atajo"]))
es("lo que no está, lo dice", "No encuentro" in error(q.validar, ["photoshop"]))

pedidas = []
P.abrir._sin_sistema, sin = (lambda: False), P.abrir._sin_sistema
P.lanzar = lambda orden, **k: pedidas.append(orden)
acciones.ejecutar(corr, ["chrome", "abrir"], "asistente")
acciones.ejecutar(q, ["zen"], "asistente")
acciones.ejecutar(corr, ["raro-app"], "cli")
P.abrir._sin_sistema = sin
es("Chrome: paru con el paquete exacto", pedidas[0][-6:] == ["paru", "-S", "--needed", "--skipreview", "--", "google-chrome"])
es("Zen: pacman -Rs", pedidas[1][-5:] == ["sudo", "pacman", "-Rs", "--", "zen-browser-bin"])
es("una desconocida conserva la revisión de su receta", "--skipreview" not in pedidas[2])
es("nunca se le quita a pacman su pregunta", not any("--noconfirm" in x for o in pedidas for x in o))

# ── Al terminar ──
dichos = []
S.enviar = lambda partes, arrancar=True, espera=5.0: dichos.append(partes) or {"ok": True}
abiertas = []
ab = acciones.buscar("apps", "abrir")
ab.aplicar = lambda x: abiertas.append(x["app"]["id"])


def trabajo(**x):
    f = P._carpeta() / "0a1b2c3d.json"
    f.write_text(json.dumps({"que": "instalar", "nombre": "Google Chrome", "paquete": "google-chrome", "abrir": True, "origen": "asistente", **x}))
    return P.terminado(["0a1b2c3d", "0"])


r = trabajo()
es("si no quedó, lo dice aunque la terminal diga que sí", not r.datos["quedo"] and "no se instaló" in dichos[-1][1] and not abiertas)
with (T / "puestos").open("a") as fh:
    fh.write("google-chrome\n")
app("google-chrome", "Google Chrome", "/usr/bin/google-chrome-stable %U", "MimeType=x-scheme-handler/http;x-scheme-handler/https;\n")
r = trabajo()
es("si quedó, la abre y el asistente lo dice", r.datos["quedo"] and abiertas == ["google-chrome.desktop"] and dichos[-1][0] == "terminado" and "te la abrí" in dichos[-1][1])
n = len(dichos)
r = trabajo(abrir=False, origen="shell")
es("sin pedir abrirla no se abre, y a quien no se lo pidió al asistente no le habla", len(abiertas) == 1 and len(dichos) == n)
r = trabajo(que="quitar", nombre="Zen Browser", paquete="zen-browser-bin", abrir=False, navegador=True, id="zen.desktop", via="pacman")
es("«no se quitó» si sigue ahí", "no se quitó" in dichos[-1][1])
(T / "puestos").write_text((T / "puestos").read_text().replace("zen-browser-bin\n", ""))
(apps / "zen.desktop").unlink()
P.accesos.abre_con = lambda tipo: "google-chrome.desktop"
r = trabajo(que="quitar", nombre="Zen Browser", paquete="zen-browser-bin", abrir=False, navegador=True, id="zen.desktop", via="pacman")
es("al quitar el navegador dice con cuál se abren los enlaces", "quité «Zen Browser»" in dichos[-1][1] and "Google Chrome" in dichos[-1][1])
es("un trabajo se cierra una sola vez", "ya terminó" in error(P.terminado, ["0a1b2c3d", "0"]))
app("zen", "Zen Browser", "/opt/zen/zen-bin %u", "MimeType=x-scheme-handler/http;\n")

# ── El guion de la terminal, con órdenes de mentira ──
llama = T / "aunori-falso"
llama.write_text(f"#!/bin/sh\necho \"$3 $4\" >> {T}/llamadas\n")
llama.chmod(0o755)


def guion(id_, *orden):
    return subprocess.Popen(["sh", "-c", P._GUION, "aunori", "Voy", "Espero", "Bien", "Mal", "Cierra", str(T / "turno"), str(llama), id_, *orden],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True,
                            preexec_fn=lambda: signal.signal(signal.SIGHUP, signal.SIG_DFL))     # con «nohup» llega ignorada


t0 = time.monotonic()
a = guion("aaaa", "sh", "-c", f"sleep 0.6; echo a >> {T}/orden")
time.sleep(0.25)
b = guion("bbbb", "sh", "-c", f"echo b >> {T}/orden")
f = guion("cccc", "sh", "-c", "exit 7")
sa, sb, sf = a.communicate(timeout=20)[0], b.communicate(timeout=20)[0], f.communicate(timeout=20)[0]
llamadas = (T / "llamadas").read_text().split("\n")
es("la segunda espera su turno, y lo dice", (T / "orden").read_text() == "a\nb\n" and "Espero" in sb and "Espero" not in sa)
es("al terminar avisa con su código", {"aaaa 0", "bbbb 0", "cccc 7"} <= set(llamadas) and "Bien" in sa and "Mal" in sf and "Bien" not in sf)
d = guion("dddd", "sh", "-c", f"touch {T}/empezo; exec sleep 20")
while not (T / "empezo").exists() and time.monotonic() - t0 < 30:      # ya andando: con el equipo ocupado, un rato fijo no bastaba
    time.sleep(0.05)
time.sleep(0.2)
os.killpg(d.pid, signal.SIGHUP)                     # se cerró la ventana a la mitad
d.communicate(timeout=10)
es("cerrar la terminal a la mitad también avisa", "dddd 129" in (T / "llamadas").read_text())

# ── Hablando ──
ctx = {"libre": True}
aj = {"nombre": "Nori"}
di = lambda t: A.ordenes_locales(t, ctx, aj)  # noqa: E731
(T / "puestos").write_text("zen-browser-bin\nkitty\nhtop\n")
INST, QUIT = "aunori apps instalar chrome abrir", "aunori apps quitar zen"
es("«instala Chrome»", di("instala Chrome") == [INST])
es("«Nori, ¿me puedes ayudar? Quiero instalar Chrome y borrar Zen»", di("Nori, ¿me puedes ayudar? Quiero instalar Chrome y borrar Zen") == [INST, QUIT])
es("«…y ábrelo», «…y avísame al terminar» son de la misma instalación",
   all(di(t) == [INST] for t in ("instala Chrome y ábrelo", "instala Chrome y cuando termine me avisas y lo abres", "instala Chrome y avísame cuando esté listo"))
   and di("instala Chrome, ábrelo y borra Zen") == [INST, QUIT] and di("instala Chrome y borra Zen y avísame al terminar") == [INST, QUIT])
es("pero «…y abre YouTube» es otra orden", len(di("instala Chrome y abre YouTube")) == 2)
es("«desinstala el navegador Zen de mi compu»", di("desinstala el navegador Zen de mi compu") == [QUIT])
es("«quita Zen de la computadora» la quita; «quita Zen» la cierra", di("quita Zen de la computadora") == [QUIT] and di("quita zen") != [QUIT])
es("«borra la nota de ayer» y «descarga las fotos del viaje» no son apps", not di("borra la nota de ayer") and not di("descarga las fotos del viaje"))
cat = {(f["orden"].split()[1], f["orden"].split()[2]): f for f in (a.ficha() for a in acciones.cargar_todo().values())}
es("el asistente tiene las dos órdenes, y ninguna pregunta de más", ("apps", "instalar") in cat and ("apps", "quitar") in cat and not cat[("apps", "quitar")].get("pedir"))

print(f"Instalar y quitar apps: {bien} de {total}.")
raise SystemExit(0 if bien == total else 1)
