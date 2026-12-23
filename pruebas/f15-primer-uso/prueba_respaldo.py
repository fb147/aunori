# SPDX-License-Identifier: GPL-3.0-or-later
"""F15: el respaldo (08 §9) con restic de verdad, en carpetas temporales y con un llavero y una red de mentira
(ejecutables en un PATH propio): nunca toca el llavero ni los archivos de la persona.

Copiar, nombres raros, lo que falta o no se puede leer, detener, cortar a media copia, morir a la mala, dos a la vez, otro
equipo con la misma clave, el disco que se va, el que no es, uno dañado, Drive (rclone hacia una carpeta) y cuándo toca.
"""
import contextlib
import datetime as dt
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if not shutil.which("restic"):
    print("F15 respaldo: restic no está instalado; se salta.")
    sys.exit(0)
T = Path(tempfile.mkdtemp(prefix="aunori-f15r-"))
BIN = T / "bin"
BIN.mkdir()
HERRAMIENTAS = {
    # un archivo por clave en $LLAVERO; con «roto» no contesta; con «cerrado» no encuentra nada
    "secret-tool": """import os, sys
d = os.environ["LLAVERO"]; a = sys.argv; f = os.path.join(d, a[a.index("clave") + 1])
if os.path.exists(os.path.join(d, "roto")): sys.exit("secret-tool: No se pudo conectar")
if a[1] == "store": open(f, "w").write(sys.stdin.read()); sys.exit(0)
if os.path.exists(os.path.join(d, "cerrado")) or not os.path.exists(f): sys.exit(1)
sys.stdout.write(open(f).read())""",
    "busctl": """import os; print("b true" if os.path.exists(os.path.join(os.environ["LLAVERO"], "cerrado")) else "b false")""",
    "nmcli": """import os, sys; print(os.environ.get("RED", "full") if "CONNECTIVITY" in sys.argv else os.environ.get("MEDIDA", "no"))""",
    # el de verdad; con LENTO, despacio: da tiempo de detenerlo o matarlo a media copia con un archivo pequeño
    # con el archivo LLENO, no cabe nada hasta que se limpie
    "restic": f"""import os, sys
ll = os.environ.get("LLENO", ""); a = sys.argv
if ll and os.path.exists(ll):
    if "backup" in a: sys.exit('{{"message_type":"exit_error","code":1,"message":"Fatal: unable to save snapshot: write: no space left on device"}}')
    if "prune" in a and "--max-repack-size" in a and not os.path.exists(ll + ".firme"): os.unlink(ll)
os.execv({shutil.which("restic")!r}, ["restic", *(["--limit-upload", "15000"] if os.environ.get("LENTO") else []), *sys.argv[1:]])""",
}
for nombre, codigo in HERRAMIENTAS.items():
    (BIN / nombre).write_text(f"#!/usr/bin/env python3\n{codigo}\n")
    (BIN / nombre).chmod(0o755)


def equipo(nombre: str) -> Path:
    """Un equipo aparte: su carpeta personal, sus ajustes y su llavero. Devuelve su carpeta personal."""
    d = T / nombre
    for k in ("config", "state", "cache", "run", "data", "casa", "llavero"):
        (d / k).mkdir(parents=True, exist_ok=True)
    os.environ.update({"XDG_CONFIG_HOME": str(d / "config"), "XDG_STATE_HOME": str(d / "state"), "XDG_CACHE_HOME": str(d / "cache"),
                       "XDG_RUNTIME_DIR": str(d / "run"), "XDG_DATA_HOME": str(d / "data"), "HOME": str(d / "casa"), "LLAVERO": str(d / "llavero")})
    return d / "casa"


os.environ.update({"PATH": f"{BIN}:{os.environ['PATH']}", "AUNORI_IDIOMA": "es", "AUNORI_SIN_SISTEMA": "1"})
casa = equipo("uno")
sys.path.insert(0, str(REPO / "motor"))
from aunori import acciones, base, cuentas, preferencias, respaldo, restic  # noqa: E402

bien = total = 0


def es(nombre, cond, extra=""):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre, str(extra)[:900])


def correr(orden, *args):
    return acciones.ejecutar(acciones.buscar("respaldo", orden), list(args), origen="shell", simular=False)


def con_clave(texto, f=respaldo.usar_clave):
    antes, sys.stdin = sys.stdin, open(os.memfd_create("clave"), "r+", encoding="utf-8")
    try:
        sys.stdin.write(texto + "\n"); sys.stdin.seek(0)
        return f([])
    finally:
        sys.stdin.close(); sys.stdin = antes


def copiar(*a):
    return respaldo.ahora(["--aqui", *a])


def aparte(*a):
    """La copia en otro proceso, como la lanza systemd."""
    return subprocess.Popen([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv.pop(1)); from aunori.orden import main; sys.exit(main())",
                             str(REPO / "motor"), "respaldo", *a, "--aqui", "--json"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def hasta(cond, limite=20.0):
    fin = time.monotonic() + limite
    while time.monotonic() < fin:
        if cond():
            return True
        time.sleep(0.03)
    return False


def candados(disco):
    return len(list((disco / "aunori-respaldo" / "locks").glob("*")))


dichos = []
respaldo.interfaz = lambda *a: dichos.append(a)
respaldo.avisar = lambda t, c, **k: dichos.append(("aviso", c))
docs, disco = casa / "Documentos", T / "disco"
docs.mkdir(); disco.mkdir()
RAROS = ["Tarea [final] *.txt", "¿qué? \\ barra.txt", "Costos $2024 ${HOME}.txt", "-rf", "ñandú 🌙.txt", "a?b", "a[0-9]b", "a5b"]
for i, n in enumerate(RAROS):
    (docs / n).write_text(f"contenido {i}\n")
(docs / "sub [1]").mkdir(); (docs / "sub [1]" / "dentro.txt").write_text("dentro\n"); (docs / "vacía").mkdir()
(docs / "enlace").symlink_to("/no/existe")
(docs / ".cache").mkdir(); (docs / ".cache" / "basura").write_text("x")

# 1 · elegir, validar, activar
es("elegir carpetas", correr("carpetas", f"{docs},aunori,{docs}").ok and respaldo.conf()["carpetas"] == [str(docs), "aunori"])
es("elegir destino: ahí aún no hay nada", correr("destino", str(disco)).ok and not respaldo.estado([]).datos["pide_clave"] and not list(disco.iterdir()))
es("sin activar no se copia", not copiar().ok)
os.environ["AUNORI_ELEGIDA"] = str(docs)
es("con el selector: el destino no puede ir dentro", not respaldo.elegir(["destino"]).ok and respaldo.conf()["destino"] == str(disco))
es("con el selector: una que ya estaba no se repite", respaldo.elegir(["carpeta"]).ok and respaldo.conf()["carpetas"] == [str(docs), "aunori"])
os.environ["AUNORI_ELEGIDA"] = str(casa / "nueva"); (casa / "nueva").mkdir()
es("con el selector: se suma", respaldo.elegir(["carpeta"]).ok and respaldo.conf()["carpetas"] == [str(docs), "aunori", str(casa / "nueva")])
correr("carpetas", f"{docs},aunori"); (casa / "nueva").rmdir()
os.environ["AUNORI_ELEGIDA"] = ""
es("cerrarlo sin elegir no cambia nada", respaldo.elegir(["destino"]).ok and respaldo.conf()["destino"] == str(disco))
(T / "uno/llavero/roto").touch()
r = correr("activar", "sí")
es("si el llavero no contesta, no se activa ni se inventa otra clave", not r.ok and "llavero" in r.mensaje and not respaldo.conf()["activo"] and not (disco / "aunori-respaldo").exists(), r.mensaje)
(T / "uno/llavero/roto").unlink(); (T / "uno/llavero/cerrado").touch()
r = correr("activar", "sí")
es("ni si está cerrado", not r.ok and "llavero" in r.mensaje and not (T / "uno/llavero/respaldo").exists(), r.mensaje)
(T / "uno/llavero/cerrado").unlink()
r = correr("activar", "sí")
clave = cuentas.llave("respaldo")
es("activar crea el respaldo y su clave", r.ok and (disco / "aunori-respaldo/config").exists() and len(clave) == 29 and clave.count("-") == 5, r.mensaje)
e = respaldo.estado([]).datos
es("recién activado: abierto, falta guardar la clave, y toca ya", e["abierto"] and not e["clave_guardada"] and e["toca"] and e["conectado"] and e["libre"] > 0 and e["mismo_disco"], e)
es("anotar que se guardó", respaldo.clave_guardada([]).ok and respaldo.estado([]).datos["clave_guardada"])

# 2 · copiar y mirar
r = copiar()
e = respaldo.estado([]).datos
es("la primera copia", r.ok and e["ultimo_ok"] and not e["ultimo_error"] and e["archivos"] >= len(RAROS) and not e["toca"] and not e["en_marcha"], (r.mensaje, e))
es("al terminar, el archivo que mira la página lo dice", (a := json.loads(restic.archivo_avance().read_text()))["fase"] == "" and a["ok"] and a["mensaje"] == r.mensaje)
es("a mano, se avisa al terminar", dichos[-1] == ("avisos", "breve", r.mensaje), dichos)
v = respaldo.versiones([]).datos["versiones"]
es("una versión con sus carpetas", len(v) == 1 and v[0]["rutas"] == sorted([str(docs), str(base.config_dir())]), v)
raiz = respaldo.archivos([v[0]["id"]]).datos["entradas"]
es("la raíz son las carpetas elegidas, con su nombre", {x["nombre"] for x in raiz} == {"Documentos", "Datos de Aunori"}, raiz)
dentro = respaldo.archivos([v[0]["id"], str(docs)]).datos["entradas"]
es("dentro, todo menos las cachés; las carpetas primero", {x["nombre"] for x in dentro} == {*RAROS, "sub [1]", "vacía", "enlace"} and [x["tipo"] for x in dentro[:2]] == ["dir", "dir"]
   and next(x for x in dentro if x["nombre"] == "a5b")["bytes"] == 12, dentro)
es("la clave no quedó escrita en ninguna parte", not any(clave.encode() in f.read_bytes() for k in ("config", "state", "cache", "run") for f in (T / "uno" / k).rglob("*") if f.is_file()))

# 3 · recuperar: cada nombre, tal cual, y solo ese
for i, n in enumerate(RAROS):
    (docs / n).write_text("cambiado después\n")
    r = respaldo.recuperar([v[0]["id"], str(docs / n)])
    c = Path(r.datos.get("carpeta") or "/nada")
    es(f"recuperar «{n}»", r.ok and [x.name for x in c.iterdir()] == [n] and (c / n).read_text() == f"contenido {i}\n" and (docs / n).read_text() == "cambiado después\n", r.mensaje)
    shutil.rmtree(casa / "Recuperado")
r = respaldo.recuperar([v[0]["id"], str(docs)])
c = Path(r.datos.get("carpeta") or "/nada") / "Documentos"
es("recuperar una carpeta entera", r.ok and (c / "sub [1]/dentro.txt").read_text() == "dentro\n" and (c / "vacía").is_dir() and (c / "enlace").is_symlink(), r.mensaje)
es("y ofrece abrirla", dichos[-1][:2] == ("avisos", "conCarpeta") and dichos[-1][3] == r.datos["carpeta"], dichos[-1])
shutil.rmtree(casa / "Recuperado")
r = respaldo.recuperar([v[0]["id"], str(docs / "no-está.txt")])
es("lo que no está se dice, y no deja carpetas vacías", not r.ok and "no está" in r.mensaje and not list(casa.glob("Recuperado/*")), r.mensaje)
libre, shutil.disk_usage = shutil.disk_usage, lambda p: type("U", (), {"free": 100})()
r = respaldo.recuperar([v[0]["id"], str(docs)])
shutil.disk_usage = libre
es("si no cabe, no empieza", not r.ok and "No cabe" in r.mensaje, r.mensaje)

# 4 · lo que falta y lo que no se deja leer
fotos = casa / "Fotos"; fotos.mkdir(); (fotos / "a.jpg").write_text("a"); otra = casa / "Otra" / "Documentos"; otra.mkdir(parents=True)
es("sumar carpetas con el respaldo activo", correr("carpetas", f"{docs},aunori,{fotos},{otra}").ok)
es("dos que se llaman igual dicen dónde están", set(respaldo.estado([]).datos["nombres"].values()) >= {"Documentos · casa", "Documentos · Otra", "Fotos", "Datos de Aunori"}, respaldo.estado([]).datos["nombres"])
fotos.rename(casa / "Fotos-fuera"); (docs / "secreto").write_text("x"); (docs / "secreto").chmod(0)
dichos.clear()
r = copiar("--programado"); e = respaldo.estado([]).datos
es("copia hecha, pero dice qué faltó", r.ok and "Fotos" in r.mensaje and "1 archivo no se pudo leer" in r.mensaje and len(e["peros"]) == 2 and e["no_leidos"] == [str(docs / "secreto")]
   and e["faltan"] == [str(fotos)], (r.mensaje, e["peros"], e["no_leidos"]))
copiar("--programado")
es("y lo avisa una sola vez", len(dichos) == 1 and dichos[0][1] == "conPagina" and "Fotos" in dichos[0][2], dichos)
(docs / "secreto").chmod(0o600); (docs / "secreto").unlink(); (casa / "Fotos-fuera").rename(fotos)

# 5 · detener, cortar, morir, dos a la vez
grande = docs / "grande.bin"
with grande.open("wb") as f:
    for _ in range(15):
        f.write(os.urandom(10_000_000))
os.environ["LENTO"] = "1"
antes = len(respaldo.versiones([]).datos["versiones"])


def en_copia():
    return bool(restic._leer_avance().get("pid")) and candados(disco) > 0


p = aparte("ahora"); es("empieza en otro proceso", hasta(en_copia))
r = copiar()
es("dos a la vez no", not r.ok and "ya está trabajando" in r.mensaje, r.mensaje)
es("mientras, se ve cómo va", respaldo.estado([]).datos["en_marcha"].get("fase") in ("copiando", "contando"), restic._leer_avance())
es("y se pueden mirar las versiones", len(respaldo.versiones([]).datos["versiones"]) == antes)
es("detener", respaldo.detener([]).ok)
t0 = time.monotonic(); fuera, _ = p.communicate(timeout=30); r = json.loads(fuera)
es("se detiene en menos de 5 s, lo dice y suelta su candado", not r["ok"] and r["mensaje"] == "Detenido." and time.monotonic() - t0 < 5 and candados(disco) == 0 and not restic.avance(), r)
es("detener no es un error", not respaldo.estado([]).datos["ultimo_error"] and restic._leer_avance()["detenido"])
es("detener sin nada en marcha", not respaldo.detener([]).ok)

p = aparte("ahora", "--programado"); es("la programada empieza", hasta(en_copia), restic._leer_avance())
hijo = restic._leer_avance()["pid"]
p.send_signal(signal.SIGINT); fuera, _ = p.communicate(timeout=30)      # lo que hace systemd al cerrar la sesión
es("al cerrar la sesión, restic termina bien", json.loads(fuera)["mensaje"] == "Detenido." and candados(disco) == 0 and not Path(f"/proc/{hijo}").exists(), fuera)

p = aparte("ahora"); hasta(en_copia)
hijo = restic._leer_avance()["pid"]
os.kill(p.pid, signal.SIGKILL); os.kill(hijo, signal.SIGKILL); p.wait(); hasta(lambda: not Path(f"/proc/{hijo}").exists())
es("muere a la mala: queda su candado", candados(disco) > 0 and restic._leer_avance().get("fase"))
es("y la página no se queda diciendo que sigue", not respaldo.estado([]).datos["en_marcha"] and restic._leer_avance() == {"fase": ""})
del os.environ["LENTO"]
e = respaldo._leer_estado(); respaldo.escribir_json(respaldo._estado_ruta(), {**e, "limpio": "2020-01-01T00:00:00+00:00"})
r = copiar()                                                             # la copia convive con ese candado; limpiar, no
es("la siguiente quita el candado abandonado y limpia", r.ok and candados(disco) == 0 and respaldo._hace(respaldo._leer_estado(), "limpio") < dt.timedelta(minutes=5), (r.mensaje, candados(disco)))
sobra = subprocess.run(["restic", "-r", str(disco / "aunori-respaldo"), "check"], env={**os.environ, "RESTIC_PASSWORD": clave}, capture_output=True, text=True).stdout
es("no quedan restos de las copias cortadas", "no errors were found" in sobra and "additional files" not in sobra, sobra[-300:])
grande.unlink()
os.environ["LLENO"] = str(T / "lleno"); (T / "lleno").touch(); (T / "lleno.firme").touch()
r = copiar()
es("disco lleno sin nada que quitar: se dice", not r.ok and "No queda espacio" in r.mensaje and respaldo._leer_estado()["error_hora"], r.mensaje)
(T / "lleno.firme").unlink()
r = copiar()
es("disco lleno por restos: los quita y copia", r.ok and not (T / "lleno").exists() and respaldo._leer_estado()["ultimo_error"] == "", r.mensaje)
del os.environ["LLENO"]

# 6 · el disco que se va, el que no es, y volver
disco.rename(T / "disco-fuera")
r = copiar(); e = respaldo.estado([]).datos
es("sin el disco", not r.ok and "no está conectado" in r.mensaje and not e["conectado"] and "no está conectado" in respaldo.versiones([]).mensaje, r.mensaje)
disco.mkdir()
r = copiar()
es("otro disco en su lugar: no se crea nada ahí", not r.ok and "¿es el mismo disco?" in r.mensaje and not list(disco.iterdir()), r.mensaje)
disco.rmdir(); (T / "disco-fuera").rename(disco)
es("al volver, sigue", copiar().ok and not respaldo.estado([]).datos["ultimo_error"])

# 7 · otro equipo con el mismo disco
casa2 = equipo("dos"); (casa2 / "Documentos").mkdir(); (casa2 / "Documentos/nuevo.txt").write_text("nuevo\n")
correr("carpetas", str(casa2 / "Documentos"))
r = correr("destino", str(disco / "aunori-respaldo")); e = respaldo.estado([]).datos
es("elegir la carpeta del respaldo vale igual, y pide su clave", r.ok and e["destino"] == str(disco) and e["pide_clave"] and not e["abierto"], (r.mensaje, e["destino"]))
r = correr("activar", "sí")
es("sin la clave no se activa", not r.ok and "otra clave" in r.mensaje and not respaldo.conf()["activo"], r.mensaje)
es("una clave mala no se guarda", not con_clave("mala").ok and not (T / "dos/llavero/respaldo").exists())
(T / "dos/llavero/respaldo").write_text("la-de-antes")
r = con_clave(clave.upper().replace("-", " - "))
es("la buena, aunque venga con espacios y mayúsculas", r.ok and r.datos["cuantas"] >= 3 and cuentas.llave("respaldo") == clave, r.mensaje)
es("la que había no se pierde", [f.read_text() for f in (T / "dos/llavero").glob("respaldo-antes-*")] == ["la-de-antes"])
es("sin guiones, o con los del teléfono, también vale", con_clave(clave.replace("-", "")).ok and con_clave(clave.replace("-", "–")).ok and cuentas.llave("respaldo") == clave)
v = respaldo.versiones([]).datos["versiones"]
r = respaldo.recuperar([v[-1]["id"], str(docs / "a5b")])
es("recuperar lo del otro equipo, sin activarlo", not respaldo.conf()["activo"] and r.ok and (Path(r.datos["carpeta"]) / "a5b").read_text() == "contenido 7\n", r.mensaje)
es("y activarlo aquí", correr("activar", "sí").ok and copiar().ok and len(respaldo.versiones([]).datos["versiones"]) == len(v) + 1)
es("la clave por la orden no", not respaldo.usar_clave(["abc"]).ok)

# 8 · dañado: lo dice, y sin conexión no se confunde
casa = equipo("uno")
e = respaldo._leer_estado(); respaldo.escribir_json(respaldo._estado_ruta(), {**e, "revisado": "2020-01-01T00:00:00+00:00"})
dichos.clear(); r = copiar()
es("cada mes se comprueba, y está bien", r.ok and not respaldo.estado([]).datos["danado"] and respaldo._hace(respaldo._leer_estado(), "revisado") < dt.timedelta(minutes=5), r.mensaje)
for f in sorted((disco / "aunori-respaldo/data").rglob("*"), key=lambda x: -x.stat().st_size if x.is_file() else 0)[:1]:
    f.chmod(0o600); d = bytearray(f.read_bytes()); d[len(d) // 3] ^= 0xFF; f.write_bytes(d)
    dañado = (f.name[:10], len(d))
e = respaldo._leer_estado(); respaldo.escribir_json(respaldo._estado_ruta(), {**e, "revisado": "2020-01-01T00:00:00+00:00"})
r = copiar()
es("un solo byte cambiado se nota, y se avisa", r.ok and respaldo.estado([]).datos["danado"] and any(x[0] == "aviso" for x in dichos),
   (r.mensaje, {k: respaldo._leer_estado().get(k) for k in ("danado", "revisado", "limpio", "ultimo_ok")}, dañado, subprocess.run(["restic", "-r", str(disco / "aunori-respaldo"), "--no-cache", "check", "--read-data"],
    env={**os.environ, "RESTIC_PASSWORD": clave}, capture_output=True, text=True).stdout[-600:]))

# 9 · Drive: rclone de verdad hacia una carpeta
if shutil.which("rclone"):
    casa = equipo("tres"); nube = T / "nube"; nube.mkdir(); (casa / "Documentos").mkdir(); (casa / "Documentos/x.txt").write_text("x\n")
    base.config_dir().mkdir(parents=True, exist_ok=True)
    (base.config_dir() / "rclone.conf").write_text(f"[aunori]\ntype = alias\nremote = {nube}\n")
    correr("carpetas", str(casa / "Documentos"))
    r = correr("destino", "drive"); r2 = correr("activar", "sí"); r3 = copiar()
    es("Drive: elegir, activar y copiar", r.ok and r2.ok and r3.ok and (nube / "Aunori-Respaldo/config").exists(), (r.mensaje, r2.mensaje, r3.mensaje))
    v = respaldo.versiones([]).datos.get("versiones") or [{"id": "x"}]
    r = respaldo.recuperar([v[0]["id"], str(casa / "Documentos/x.txt")])
    es("Drive: recuperar", r.ok and (Path(r.datos["carpeta"]) / "x.txt").read_text() == "x\n", r.mensaje)
    respaldo.con_corriente = lambda: True
    c = respaldo.conf()
    for red, medida, falta in (("full", "no", ""), ("full", "yes (guessed)", "datos"), ("limited", "no", "red"), ("unknown", "no", "")):
        os.environ.update(RED=red, MEDIDA=medida)
        es(f"Drive con la red {red}, medida {medida}", respaldo._espera(c) == falta, respaldo._espera(c))

# 10 · cuándo toca, sin reloj de verdad
casa = equipo("uno"); c = respaldo.conf(); ahora = dt.datetime.now().astimezone()
hace = lambda **k: (ahora - dt.timedelta(**k)).isoformat(timespec="seconds")
for cuando, e, toca in (("diario", {}, True), ("diario", {"ultimo_ok": hace(hours=19)}, False), ("diario", {"ultimo_ok": hace(hours=21)}, True),
                        ("diario", {"ultimo_ok": hace(days=3), "ultimo_intento": hace(minutes=20)}, False), ("diario", {"ultimo_ok": hace(days=3), "ultimo_intento": hace(minutes=70)}, True),
                        ("semanal", {"ultimo_ok": hace(days=6)}, False), ("semanal", {"ultimo_ok": hace(days=7)}, True), ("manual", {}, False),
                        ("diario", {"ultimo_ok": hace(days=-400)}, True), ("diario", {"ultimo_ok": "no es una fecha"}, True)):
    es(f"{cuando} con {e or 'nada'}", respaldo._toca({**c, "cuando": cuando}, e) == toca)
es("apagado nunca", not respaldo._toca({**c, "activo": False}, {}))
lanzadas = []
respaldo._aparte = lambda *a, **k: (lanzadas.append(a), base.Resultado(True, ""))[1]
corriente = [True]; respaldo.con_corriente = lambda: corriente[0]
poner = lambda **k: respaldo.escribir_json(respaldo._estado_ruta(), k)
poner(ultimo_ok=hace(days=2)); dichos.clear()
es("recién entrada la sesión, no", not respaldo.al_paso() and not lanzadas)
respaldo._NACIO = time.monotonic() - 10_000
es("jugando, no", not respaldo.al_paso(jugando=True) and not lanzadas)
corriente[0] = False
es("con batería espera, sin quejarse", not respaldo.al_paso() and not lanzadas and not dichos)
poner(ultimo_ok=hace(days=9)); respaldo.al_paso(); respaldo.al_paso()
es("a los 7 días lo dice, una vez al día y con lo que falta", len(dichos) == 1 and dichos[0][3] == "respaldo" and dichos[0][2] == "9 días sin respaldo. Enchufa el equipo y empieza solo.", dichos)
poner(desde=hace(minutes=5)); dichos.clear(); respaldo.al_paso()
es("recién activado no dice que lleva días", not dichos)
corriente[0] = True; poner(ultimo_ok=hace(days=2))
es("enchufado, empieza", respaldo.al_paso() and lanzadas == [("ahora", "--programado")], lanzadas)
(T / "uno/llavero/cerrado").touch(); lanzadas.clear()
es("con el llavero cerrado no abre ventanas de contraseña: espera", not respaldo.al_paso() and not lanzadas)
(T / "uno/llavero/cerrado").unlink()

# 11 · lo que dice restic, en palabras
for codigo, texto, dice, pasa in ((1, "Fatal: write x: no space left on device", "No queda espacio", False), (1, "write: read-only file system", "solo deja leer", False),
                                  (1, "read x: input/output error", "puede estar fallando", False), (1, "dial tcp: lookup www.googleapis.com: no such host", "No hay conexión", True),
                                  (1, "googleapi: Error 403: storageQuotaExceeded", "No queda espacio", False), (1, "oauth2: \"invalid_grant\" \"Token has been expired or revoked.\"", "conectar otra vez", False),
                                  (11, "repository is already locked", "Otro equipo", True), (12, "wrong password", "clave guardada", False), (1, "Resolving password failed: secret-tool", "llavero", False),
                                  (10, "repository does not exist", "¿es el mismo disco?", False), (1, "", "restic falló", False)):
    f = restic.falla(codigo, json.dumps({"message_type": "exit_error", "code": codigo, "message": texto}) if texto else "")
    es(f"dice «{dice}»", dice in str(f) and f.pasajera == pasa, f)

# 12 · apagar no borra nada
es("apagar conserva las copias y la clave", correr("activar", "no").ok and (disco / "aunori-respaldo/config").exists() and cuentas.llave("respaldo") == clave)

for d in T.rglob("*"):
    with contextlib.suppress(OSError):
        d.chmod(0o700) if d.is_dir() and not d.is_symlink() else None
shutil.rmtree(T, ignore_errors=True)
print(f"F15 respaldo: {bien} de {total}")
sys.exit(0 if bien == total else 1)
