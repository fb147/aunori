# SPDX-License-Identifier: GPL-3.0-or-later
"""F9: sonidos, clima (temporada), bloqueo de tres estilos, Plymouth y la validación de
entrada-fondo, sin tocar la sesión ni el sistema (carpetas temporales; nada se reproduce)."""
import datetime as dt
import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "motor"))
sys.path.insert(0, str(REPO / "tema"))
T = Path(tempfile.mkdtemp(prefix="aunori-f9-"))
bien = total = 0


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


# Sonidos: WAV de 48 kHz, 16 bits, estéreo y cortos
subprocess.run([sys.executable, "-I", str(REPO / "tema/generar_sonidos.py"), str(T / "son")], capture_output=True)
wavs = sorted((T / "son/stereo").glob("*.wav"))
es("sonidos completos", len(wavs) == 14)
for w in wavs:
    with wave.open(str(w)) as f:
        es(f"{w.stem} 48 kHz estéreo 16 bits, < 1 s", f.getframerate() == 48000 and f.getnchannels() == 2
           and f.getsampwidth() == 2 and f.getnframes() / 48000 < 1.0)

# Temporada por mes y hemisferio
from aunori import clima  # noqa: E402
es("diciembre en el norte: invierno", clima.temporada(dt.datetime(2026, 12, 6), 40.0) == "invierno")
es("julio en Guadalajara: lluvias", clima.temporada(dt.datetime(2026, 7, 6), 20.7) == "lluvias")
es("octubre en el sur: primavera", clima.temporada(dt.datetime(2026, 10, 6), -34.6) == "primavera")
es("sin ubicación: algo válido", clima.temporada(dt.datetime(2026, 4, 1), None) in ("primavera", "verano", "otono", "invierno", "lluvias"))
# paletas e íconos de la caché: se rehacen cuando el repositorio trae algo nuevo, y solo entonces
from aunori import sesion as _ses  # noqa: E402
_c, _env = T / "cache/aunori", os.environ.get("XDG_CACHE_HOME")
_c.mkdir(parents=True)
os.environ["XDG_CACHE_HOME"] = str(T / "cache")
_ses._asegurar_cache()
_uno = _c / "iconos/tierra-0/nube.svg"
_antes = _uno.stat().st_mtime_ns
_ses._asegurar_cache()
_igual = _uno.stat().st_mtime_ns == _antes
(_c / ".iconos-de").write_text("de otra versión", encoding="utf-8")
_uno.unlink()
_ses._asegurar_cache()
es("la caché de íconos se rehace al cambiar el repositorio, no en cada arranque", _igual and _uno.exists() and (_c / "paletas").is_dir())
os.environ.pop("XDG_CACHE_HOME") if _env is None else os.environ.update(XDG_CACHE_HOME=_env)
es("códigos WMO", [clima._clima_de(c) for c in (0, 2, 3, 45, 51, 61, 73, 86, 95)]
   == ["despejado", "despejado", "nublado", "nublado", "lluvia", "lluvia", "nublado", "nublado", "tormenta"])
es("el cielo, con su nombre", [clima.cielo_de(c) for c in (0, 1, 2, 3, 48, 55, 65, 75, 82, 85, 99)]
   == ["despejado", "despejado", "parcial", "nublado", "niebla", "llovizna", "lluvia", "nieve", "lluvia", "nieve", "tormenta"])

# Bloqueo de respaldo (hyprlock): campo, fondo y Bloq Mayús, quieto y sin ninguna orden que pueda fallar
import generar_apps as ga  # noqa: E402
import generar_paletas as gp  # noqa: E402
p = gp.paleta_dia("tierra", 0, gp.fuente())
t = ga.hyprlock(p)
es("bloqueo de respaldo", "input-field" in t and "capslock_color" in t and "fondo-actual.png" in t and "Contraseña incorrecta" in t
   and "cmd[" not in t and "reload_cmd" not in t)

# El arranque (Plymouth): el generador, la tabla del ritmo y quién elige la paleta (04 §6.1)
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
from aunori import apariencia as _ap, arranque as _arr, sesion as _ses  # noqa: E402
GEN = REPO / "sistema/plymouth/aunori/generar.py"


def generar(nombre, config):
    (T / f"{nombre}.json").write_text(json.dumps(config), encoding="utf-8")
    return subprocess.run([sys.executable, "-I", str(GEN), str(T / nombre), "--config", str(T / f"{nombre}.json")], capture_output=True, text=True)


ap0 = {"paisaje": "mar", "variante": 0, "ritmo": "dia", "diario": True, "vuelta": ["tierra", "pradera", "bosque", "mar"], "estilo_fondo": "velo"}
hoy = dt.datetime(2026, 12, 22, 10, 0)
c1 = _arr.config(ap0, hoy)
r = generar("ply", c1)
es("Plymouth: la configuración del motor le sirve al generador", r.returncode == 0 and json.loads((T / "ply/config.json").read_text()) == c1)
es("Plymouth: emblema, barra y campo a cada escala, y las paletas que tocan", all((T / "ply" / f"p/{pl}/{n}-{e}.png").exists() for pl in ("mar", "bosque", "tierra", "pradera")
   for n in ("emblema", "barra", "campo", "pista") for e in (100, 125, 200, 300)))
malas = [{**c1, "idioma": "xx"}, {**c1, "teclado": '"; rm'}, {**c1, "paletas": {}}, {**c1, "paletas": {"../x": c1["paletas"]["mar"]}},
         {**c1, "paletas": {"mar": {**c1["paletas"]["mar"], "fondo": "#zz"}}}, {**c1, "filas": [["mar"] * 23]}, {**c1, "filas": [["nada"] * 24]}, {**c1, "base": -1}, []]
es("Plymouth: lo que no es válido se rechaza sin escribir nada", all(generar(f"mala{n}", m).returncode == 2 and not (T / f"mala{n}").exists() for n, m in enumerate(malas)))
espec_g = importlib.util.spec_from_file_location("generar_plymouth", GEN)
gen = importlib.util.module_from_spec(espec_g)
espec_g.loader.exec_module(gen)
es("Plymouth: el motor y el generador hablan de los mismos colores e idiomas", tuple(gen.CLAVES) == _arr.CLAVES and set(gen.IDIOMAS) == {"es", "en", "pt", "it", "ru"})

# La tabla dice lo mismo que hará la sesión, día tras día, con cada ritmo
def de_la_tabla(h, m):
    return h["filas"][(_ap.dias(m, h["inicio"]) - h["base"]) % len(h["filas"])][m.hour]


vale = True
for ritmo in ("dia", "hora"):
    h = _arr.horario({**ap0, "ritmo": ritmo}, hoy)
    vale = vale and all(de_la_tabla(h, m) == _ap.objetivo_ritmo({"ritmo": ritmo}, m)[0] for m in (hoy + dt.timedelta(hours=k) for k in range(24 * 9)))
es("arranque: la tabla coincide con «Ciclo del día» y «Cada hora»", vale)
_ajustes, _marca, _ejecutar = {"apariencia": {**ap0, "ritmo": "manual", "paisaje": "pradera"}}, [_ap.dias(hoy, 4)], _ses.acciones.ejecutar
_viejos = (_ap.ajustes, _ap.dia_del_paisaje, _ap.anotar_dia_del_paisaje)
_ap.ajustes, _ap.dia_del_paisaje, _ap.anotar_dia_del_paisaje = lambda: _ajustes, lambda: _marca[0], lambda d: _marca.__setitem__(0, d)
def _poner(_a, args, origen=""):
    _ajustes["apariencia"]["paisaje"] = args[0]
    return type("R", (), {"ok": True})
_ses.acciones.ejecutar = _poner
h0 = _arr.horario(_ajustes["apariencia"], hoy)
vale, iguales = True, True
for salto in (1, 1, 5, 24, 3, 49, 100, 1, 200):      # horas entre un paso y otro: también días enteros apagado
    hoy += dt.timedelta(hours=salto)
    _ses.cambio_diario(hoy)
    vale = vale and de_la_tabla(h0, hoy) == _ajustes["apariencia"]["paisaje"]
    iguales = iguales and _arr.horario(_ajustes["apariencia"], hoy) == h0
_ap.ajustes, _ap.dia_del_paisaje, _ap.anotar_dia_del_paisaje = _viejos
_ses.acciones.ejecutar = _ejecutar
es("arranque: la tabla acierta el paisaje de cada día, aunque el equipo pase días apagado", vale)
es("arranque: cambiar de día no cambia la configuración (no hay nada que rehacer)", iguales)
es("arranque: un paisaje fijo es una sola fila", _arr.horario({**ap0, "ritmo": "manual", "diario": False}, hoy)["filas"] == [["mar"] * 24])

# «momento», dentro del initramfs: elige la misma paleta que la tabla, sin depender de nada del escritorio
(T / "bin").mkdir()
(T / "bin/date").write_text('#!/bin/sh\nexec /usr/bin/date -d "@$FALSA" "$1"\n')
(T / "bin/date").chmod(0o755)
from zoneinfo import ZoneInfo  # noqa: E402
vale = True
for zona, horas in (("America/Mexico_City", (3, 9, 12, 16, 19, 23)), ("Asia/Kolkata", (0, 5, 14)), ("America/St_Johns", (2, 11, 20))):
    for k in horas:
        m = dt.datetime(2026, 12, 24, k, 20, tzinfo=ZoneInfo(zona))
        subprocess.run(["sh", str(REPO / "sistema/arranque/momento"), str(T / "ply")],
                       env={"PATH": f"{T}/bin:/usr/bin", "FALSA": str(int(m.timestamp())), "TZ": zona})
        vale = vale and re.search(r'^PALETA = "(\w+)"', (T / "ply/aunori.script").read_text(), re.M)[1] == de_la_tabla(c1, m.replace(tzinfo=None))
es("arranque: «momento» pone la paleta de la hora en cualquier huso", vale)

# «reintento», tras tres contraseñas del disco malas: agrega a la orden de systemd, sin tocar lo demás
(T / "bin/systemctl").write_text('#!/bin/sh\necho "$@" >> "$AUNORI_SYSTEMD/ordenes"\n')
(T / "bin/keyctl").write_text("#!/bin/sh\n")
for f in ("systemctl", "keyctl"):
    (T / "bin" / f).chmod(0o755)
(T / "sd/generator").mkdir(parents=True)
def _reintento(unidad, orden, resultado="exit-code"):
    (T / "sd/generator" / unidad).write_text(f"[Service]\nType=oneshot\nExecStart={orden}\nExecStop=/usr/bin/x detach 'r'\n")
    r = subprocess.run(["sh", str(REPO / "sistema/arranque/reintento"), unidad],
                       env={"PATH": f"{T}/bin:/usr/bin", "AUNORI_SYSTEMD": str(T / "sd"), "SERVICE_RESULT": resultado})
    puesto = T / f"sd/system/{unidad}.d/reintento.conf"
    return r.returncode == 0 and (puesto.read_text().splitlines()[1:] if puesto.exists() else None)
_u = "systemd-cryptsetup@luks\\x2d2c\\x2d11.service"
es("arranque: tras tres contraseñas malas no se prueban otra vez las guardadas, con opciones o sin ellas",
   _reintento(_u, "/usr/bin/systemd-cryptsetup attach 'luks-2c-11' '/dev/disk/by-uuid/2c-11' '' ''")
   == ["ExecStart=", "ExecStart=/usr/bin/systemd-cryptsetup attach 'luks-2c-11' '/dev/disk/by-uuid/2c-11' '' 'tries=0,password-cache=no'"]
   and _reintento("b.service", "/usr/bin/systemd-cryptsetup attach 'b' '/dev/b' '-' 'discard'")
   == ["ExecStart=", "ExecStart=/usr/bin/systemd-cryptsetup attach 'b' '/dev/b' '-' 'discard,tries=0,password-cache=no'"]
   and (T / "sd/ordenes").read_text() == "daemon-reload\n" * 2)
es("arranque: si abrió bien, o no se entiende la orden, no toca nada",
   _reintento("c.service", "/usr/bin/systemd-cryptsetup attach 'c' '/dev/c' '' ''", "success") is None
   and _reintento("d.service", "/usr/bin/otra cosa") is None)
# «hibernada»: al volver de hibernar, los 2 minutos se cuentan desde que el disco se abre, no desde que enciende
# Se corre con lo que hay en el initramfs: su intérprete (busybox) y «mkdir», nada más. Con los programas del equipo
# pasaba una versión que allá fallaba, porque no está «tr».
(T / "ramfs").mkdir()
(T / "ramfs/mkdir").symlink_to("/usr/bin/mkdir")
_BUSYBOX = Path("/usr/lib/initcpio/busybox")
def _hibernada(nombre, texto):
    efi, sale = T / f"efi-{nombre}", T / f"gen-{nombre}"
    efi.mkdir(); sale.mkdir()
    if texto is not None:
        (efi / "HibernateLocation-8cf2644b-4b0b-428f-9387-6d876050dc67").write_bytes(b"\x07\0\0\0" + (texto + "\0").encode("utf-16-le"))
    r = subprocess.run([*([_BUSYBOX, "sh"] if _BUSYBOX.exists() else ["/bin/sh"]), str(REPO / "sistema/arranque/hibernada"), str(sale), str(sale), str(sale)],
                       env={"PATH": str(T / "ramfs"), "AUNORI_EFIVARS": str(efi)}, capture_output=True, text=True)
    return (r.returncode, r.stderr, {str(f.relative_to(sale)): f.read_text() for f in sale.rglob("*") if f.is_file()})
_uuid = "0a1b2c3d-1111-2222-3333-444455556666"
es("arranque: al volver de hibernar no corre el reloj mientras se escribe la contraseña del disco",
   _hibernada("si", f'{{"uuid":"{_uuid}","offset":0,"kernelVersion":"7.4.0"}}')
   == (0, "", {"dev-disk-by\\x2duuid-0a1b2c3d\\x2d1111\\x2d2222\\x2d3333\\x2d444455556666.device.d/90-aunori.conf":
               "[Unit]\nAfter=cryptsetup.target\nJobTimeoutSec=infinity\nJobRunningTimeoutSec=2min\n"}))
es("arranque: sin sesión hibernada, o si no se entiende dónde está, no toca nada",
   _hibernada("no", None) == (0, "", {}) and _hibernada("raro", '{"offset":12}') == (0, "", {})
   and _hibernada("malo", '{"uuid":"../../x"}') == (0, "", {}))
from aunori.base import con_corriente  # noqa: E402
def _equipo(nombre, **aparatos):
    for a, vals in aparatos.items():
        (T / nombre / a).mkdir(parents=True)
        for k, v in vals.items():
            (T / nombre / a / k).write_text(v + "\n")
    (T / nombre).mkdir(exist_ok=True)
    return con_corriente(T / nombre)
raton = {"type": "Battery", "scope": "Device", "online": "1"}
es("con corriente: enchufada, por USB-C o de escritorio; no con la pila de un ratón",
   _equipo("e1", ac={"type": "Mains", "online": "1"}, bat={"type": "Battery"}) and _equipo("e2", c={"type": "USB", "online": "1"}, bat={"type": "Battery"})
   and _equipo("e3", raton=raton) and not _equipo("e4", ac={"type": "Mains", "online": "0"}, bat={"type": "Battery"}, raton=raton))

# aunori-raiz entrada-fondo rechaza lo que no es válido (sin ser root: falla antes de escribir)
cargador = importlib.machinery.SourceFileLoader("aunori_raiz", str(REPO / "sistema/aunori-raiz"))
espec = importlib.util.spec_from_loader("aunori_raiz", cargador)
rr = importlib.util.module_from_spec(espec)
cargador.exec_module(rr)
try:
    rr.entrada_fondo(["#zzzzzz"])
    es("colores malos rechazados", False)
except rr.Rechazo:
    es("colores malos rechazados", True)
from aunori.base import validar_accion_raiz  # noqa: E402
es("motor y raiz coinciden", validar_accion_raiz("entrada-fondo", [",".join(["#18130f"] * 8)])[0]
   and not validar_accion_raiz("entrada-fondo", ["../etc"])[0])
# aunori-raiz arranque-tema: solo datos válidos; escribe lo que cambió, quita lo viejo y no rehace de más
from aunori.base import ACCIONES_RAIZ_PERMITIDAS  # noqa: E402
import io  # noqa: E402
es("motor y raiz tienen las mismas acciones", set(ACCIONES_RAIZ_PERMITIDAS) == set(rr.ACCIONES))
es("arranque-tema: motor y raiz coinciden", validar_accion_raiz("arranque-tema", [])[0] and not validar_accion_raiz("arranque-tema", ["x"])[0])
rr.TEMA, rr.PENDIENTE, rr.HACIENDO, rr.CANDADO = T / "instalado", T / "pendiente", T / "haciendo", T / "candado"
(T / "plantillas").mkdir()
for f in ("generar.py", "aunori.script", "aunori.plymouth"):
    (T / "plantillas" / f).write_bytes((REPO / "sistema/plymouth/aunori" / f).read_bytes())
rr.PLANTILLAS = T / "plantillas"
rehechos = []
rr._rehacer_initramfs = lambda: rehechos.append(1)
rr._escribir_bytes_atomico = lambda ruta, datos, modo=0o644: ruta.write_bytes(datos)      # sin chown: la prueba no es root
def mandar(texto):
    viejo, sys.stdin = sys.stdin, type("E", (), {"buffer": io.BytesIO(texto)})
    try:
        return rr.arranque_tema([])
    except rr.Rechazo as e:
        return f"rechazo: {e}"
    finally:
        sys.stdin = viejo
bueno = json.dumps(c1).encode()
es("arranque-tema: sin tema instalado no hace nada", "nada que cambiar" in mandar(bueno) and not rehechos)
(T / "instalado").mkdir()
for f in ("aunori.script", "halo.png", "colores.txt"):      # un tema de la versión anterior
    (T / "instalado" / f).write_text("viejo")
mandar(bueno)
es("arranque-tema: reemplaza el tema de antes y quita lo que sobra", rehechos == [1] and not (T / "instalado/colores.txt").exists()
   and (T / "instalado/p/mar/halo.png").exists() and json.loads((T / "instalado/config.json").read_text()) == c1)
guion = T / "instalado/aunori.script"
guion.write_text(re.sub(r"^PALETA = .*$", 'PALETA = "tierra";   # momento: las 16 h', guion.read_text(), flags=re.M))
es("arranque-tema: la paleta de la hora no cuenta como cambio", "ya estaba" in mandar(bueno) and rehechos == [1])
rr.PENDIENTE.touch()
es("arranque-tema: si la vez anterior no se pudo, lo rehace", "al día con la sesión" in mandar(bueno) and rehechos == [1, 1])
rr.PENDIENTE.unlink()
rr.HACIENDO.touch()
import fcntl  # noqa: E402
with open(rr.CANDADO, "w") as c:
    fcntl.flock(c, fcntl.LOCK_EX)
    ocupado = "ya estaba" in mandar(bueno)
es("arranque-tema: si se cortó a la mitad lo rehace, y si se está haciendo no lo pide otra vez", ocupado and "al día con la sesión" in mandar(bueno) and rehechos == [1] * 3)
rr.HACIENDO.unlink()
es("arranque-tema: rechaza lo que no sirve", all(mandar(m).startswith("rechazo") for m in (b"", b"{", b"[]", b"x" * 40000, json.dumps({**c1, "teclado": "a b"}).encode()))
   and json.loads((T / "instalado/config.json").read_text()) == c1)
es("arranque: cambiar solo el idioma o el teclado", rr._tema_cambiar(idioma="ru", teclado="us") and 'Пароль' in guion.read_text() and not rr._tema_cambiar(idioma="ru"))

# Jugando, la sesión solo hace lo ligero: lo pesado espera y se pone al día al cerrar el juego (08 §3.2)
import json as _json  # noqa: E402
import os as _os  # noqa: E402
_env = {**_os.environ, "HOME": str(T / "jh"), "XDG_CONFIG_HOME": str(T / "jh/config"), "XDG_CACHE_HOME": str(T / "jh/cache"),
        "XDG_STATE_HOME": str(T / "jh/state"), "XDG_RUNTIME_DIR": str(T / "jh/run"), "AUNORI_SIN_SISTEMA": "1"}
(T / "jh/run/aunori").mkdir(parents=True)
(T / "jh/run/aunori/energia.json").write_text('{"perfil": "juego", "juego": "Granja estelar"}', encoding="utf-8")
_guion = """
import datetime as dt, json, sys
sys.path.insert(0, %r)
from aunori import sesion, apariencia, clima
hecho = []
for nombre in ("entrada", "arranque"):
    setattr(sesion, nombre, lambda *a, n=nombre, **k: hecho.append(n))
sesion.cambio_ritmo = lambda *a, **k: hecho.append("ritmo") or ""
sesion.cambio_diario = lambda *a, **k: hecho.append("diario") or ""
apariencia.aplicar_colores = lambda *a, **k: hecho.append("colores")
clima.actualizar = lambda *a, **k: hecho.append("clima")
uno = sesion.juego_abierto()
sesion.paso(dt.datetime(2026, 12, 20, 21, 0).astimezone(), jugando=True)
jugando = list(hecho); hecho.clear()
sesion.paso(dt.datetime(2026, 12, 20, 21, 30).astimezone(), al_dia=True)
despues = sorted(set(hecho)); cuartos = []
for hay in (True, False):
    sesion.FONDO_ENTRADA = sesion.Path("/" if hay else "/no/hay"); hecho.clear()
    sesion.paso(dt.datetime(2026, 12, 20, 21, 45).astimezone()); cuartos.append([x for x in hecho if x in ("entrada", "arranque")])
print(json.dumps([uno, jugando, despues, (sesion.runtime_dir() / "sesion.json").exists(), cuartos]))
""" % str(REPO / "motor")
_r = subprocess.run([sys.executable, "-I", "-c", _guion], env=_env, capture_output=True, text=True)
try:
    _uno, _jugando, _despues, _sesion, _cuartos = _json.loads(_r.stdout.strip().splitlines()[-1])
except (ValueError, IndexError):
    _uno, _jugando, _despues, _sesion, _cuartos = None, None, [], False, None
    print(_r.stderr[-600:])
es("jugando: la sesión ve el juego abierto y solo escribe la hora (nada pesado)", _uno is True and _jugando == [] and _sesion)
es("al cerrar el juego se pone al día: clima, colores, entrada y arranque",
   {"clima", "colores", "entrada", "arranque"} <= set(_despues))
es("el fondo va a la pantalla de entrada cada hora; si le falta (recién instalada), al siguiente cuarto", _cuartos == [[], ["entrada"]])

# El azar de cada celda, idéntico para todas sus vecinas: lo que se le suma, en octavos (shaders/comun.glsl)
_sombras = REPO / "shell/superficies/fondo/shaders"
_sumas = {}
for _f in ("luz.frag", "chispas.frag"):
    _s = re.sub(r"//.*", "", (_sombras / _f).read_text(encoding="utf-8"))
    _sumas[_f] = [n for x in re.findall(r"\b(?:hash|h4)\(c((?: *\+ *[\w.]+(?: \* [\w.]+)?)+)\)", _s) for n in re.findall(r"\d+\.\d+", x)]
    _sumas[_f] += re.findall(r"= (?:particulasPastel|brillos)\(.*?, ([\d.]+)\);", _s)
_sumas["LuzViva.qml"] = re.findall(r"real semilla: \(semillaDia % \d+\) \* ([\d.]+)", (_sombras.parent / "LuzViva.qml").read_text(encoding="utf-8"))
_malas = {f: [n for n in v if float(n) * 8 % 1] for f, v in _sumas.items()}
if any(_malas.values()):
    print("   ", _malas)
es("las luces del fondo no se parten en el borde de su celda: sus semillas van en octavos",
   len(_sumas["luz.frag"]) >= 25 and len(_sumas["chispas.frag"]) >= 8 and len(_sumas["LuzViva.qml"]) == 1 and not any(_malas.values()))

print(f"F9: {bien} de {total} bien.")
raise SystemExit(0 if bien == total else 1)
