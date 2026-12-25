# SPDX-License-Identifier: GPL-3.0-or-later
"""F13: el enlace con Aunori web (12 §11) contra una web falsa en memoria, con las mismas reglas que la de verdad:
versiones, campo por campo gana lo más reciente, y lo borrado se queda borrado."""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-enlace-"))
os.environ.update({"HOME": str(T / "casa"), "XDG_STATE_HOME": str(T / "state"), "XDG_CONFIG_HOME": str(T / "config"), "XDG_RUNTIME_DIR": str(T / "run"),
                   "XDG_DATA_HOME": str(T / "data"), "XDG_CACHE_HOME": str(T / "cache"), "AUNORI_SIN_SISTEMA": "1", "LANG": "es_MX.UTF-8", "LANGUAGE": "es", "TZ": "America/Mexico_City"})
for c in ("casa", "run", "config/aunori", "state/aunori"):
    (T / c).mkdir(parents=True)
sys.path.insert(0, str(REPO / "motor"))
from aunori import agenda, compartido, datos, enlace, entornos, sincronizar, tareas  # noqa: E402

entornos._reflejar = entornos.lugares_sincronizar = lambda *a: None
avisos: list[tuple] = []
sincronizar._avisar = lambda *a, **k: avisos.append(a)
bien = total = 0


def es(nombre, cond, mas=""):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre, mas)


def ya(minutos=0):
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=minutos)).isoformat()


def dia(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


FABRICA = {"materia": {"nombre": "", "sigla": "", "color": "Cielo", "horario": [], "temas": [], "estado": "activa", "aunori": ""},
           "proyecto": {"nombre": "", "sigla": "", "color": "Jade", "estado": "activo", "aunori": ""},
           "pendiente": {"texto": "", "de": "", "fecha": "", "hora": "", "hecho": False},
           "examen": {"titulo": "", "materia": "", "fecha": "", "hora": "", "temas": []}}


class FalsaWeb:
    def __init__(self):
        self.f, self.sec, self.estado, self.cae, self.pedidas, self.ordenes, self.epoca, self.durante = {}, 0, "aprobado", None, [], {}, "una", None

    def pedir(self, metodo, ruta, datos=None, **q):
        self.pedidas.append((metodo, ruta))
        if self.cae and self.cae(metodo, ruta):
            raise enlace.SinRed("cortado")
        if ruta == "/api/yo":
            return {"estado": self.estado, "version": "x", **({"codigo": "123456"} if self.estado == "espera" else {})}
        if self.estado != "aprobado":
            raise enlace.Rechazo(401, "permiso", "no")
        if ruta == "/api/escritorio":                   # una web de antes no lo sabe (rumbo.py): la vuelta sale bien igual
            raise enlace.Rechazo(404, "no", "no")
        if metodo == "GET":
            fs = [x for x in self.f.values() if x["sec"] > q["desde"] and (q["desde"] or not x.get("borrada"))]
            return {"sec": self.sec, "mas": False, "epoca": self.epoca, "fichas": json.loads(json.dumps(fs))}
        if self.durante:                                # la persona hace algo mientras tanto
            self.durante, f = None, self.durante
            f()
        return {"resultados": [self.uno(c) for c in json.loads(json.dumps(datos))["cambios"]]}

    def uno(self, c):
        if c["orden"] in self.ordenes:
            return self.ordenes[c["orden"]]
        f = self.f.get(c["id"])
        self.sec += 1
        if c.get("borrar"):
            if f:
                f.update(borrada=True, version=f["version"] + 1, sec=self.sec)
                f["era"] = f.pop("datos", None)
            r = {"ok": True}
        elif c.get("recuperar"):
            f.update(version=f["version"] + 1, sec=self.sec, datos=f["era"], cambiada=c["hecho"])
            f.pop("borrada")
            r = {"ok": True, "ficha": self.sale(f)}
        elif f and f.get("borrada"):
            return {"ok": False, "que": "borrada", "mensaje": "Eso ya se había borrado en otro aparato."}
        else:
            if not f:
                f = self.f[c["id"]] = {"id": c["id"], "tipo": c["tipo"], "version": 0, "datos": json.loads(json.dumps(FABRICA[c["tipo"]])), "cuando": {}}
            for k, v in c["campos"].items():
                assert k in f["datos"], k
                if not (c.get("base", f["version"]) < f["version"] and f["cuando"].get(k, "") > c["hecho"]):
                    f["datos"][k] = v
                    f["cuando"][k] = c["hecho"]
            f.update(version=f["version"] + 1, sec=self.sec, cambiada=ya())
            r = {"ok": True, "ficha": self.sale(f)}
        self.ordenes[c["orden"]] = r
        return r

    @staticmethod
    def sale(f):
        return json.loads(json.dumps({k: f[k] for k in ("id", "tipo", "version", "sec", "cambiada", "datos")}))

    def otro(self, id_, tipo="", minutos=0, borrar=False, **campos):
        """Un cambio hecho en el teléfono."""
        return self.uno({"orden": os.urandom(8).hex(), "id": id_, "hecho": ya(minutos), **({"borrar": True} if borrar else {"tipo": tipo, "campos": campos})})


def lista(n="tareas", k="tareas"):
    return {x["id"]: x for x in datos.cargar(n)[0][k]}


def orden(mod, nombre, *args):
    """Como «aunori tareas …»: valida y guarda."""
    mod._poner(getattr(mod, nombre)(list(args)))


def quita_estado():
    (T / "state/aunori/enlace.json").unlink()


W = FalsaWeb()
gira = lambda: enlace.vuelta(W)  # noqa: E731
es("sin dirección, no hace nada", not gira().ok and not W.pedidas)
datos.guardar("entornos", {**datos.cargar("entornos")[0], "entornos": []})
entornos._poner(entornos._crear(json.loads(json.dumps(entornos.foto())), ["escuela", "Escuela"]))
entornos._poner(entornos._crear(json.loads(json.dumps(entornos.foto())), ["trabajo", "Trabajo"]))
entornos._poner(entornos._agregar(json.loads(json.dumps(entornos.foto())), ["Escuela", "Física II", "FIS", "Jade"]))
entornos._poner(entornos._horario(json.loads(json.dumps(entornos.foto())), ["Física II", "mar 08:00-10:00, jue 08:00-10:00"]))
entornos._poner(entornos._agregar(json.loads(json.dumps(entornos.foto())), ["Trabajo", "Huerto"]))
orden(tareas, "_agregar", "Reporte de laboratorio", dia(3), "Física II")
orden(tareas, "_agregar", "Comprar cuaderno")
orden(tareas, "_agregar", "Vieja")
orden(tareas, "_hecha", "Vieja")
orden(agenda, "_agregar", "Segundo parcial", dia(12), "08:00", "10:00", "Física II")
orden(agenda, "_agregar", "Ir al cine", dia(2))
(T / "config/aunori/enlace.json").write_text(json.dumps({"version": 1, "direccion": "https://aunori.ejemplo.ts.net"}))
W.otro("mat-calculo", "materia", nombre="Cálculo diferencial", sigla="CAL", color="Ocre", horario=[{"dia": 1, "inicio": "10:00", "fin": "12:00", "lugar": "204"}])
W.otro("mat-fisica", "materia", nombre="Física II", sigla="", color="Turquesa", horario=[])
W.otro("pen-leer", "pendiente", texto="Leer el capítulo 4", fecha=dia(1), de="mat-calculo")
W.otro("pen-hecho", "pendiente", texto="De hace meses", hecho=True)
W.otro("ex-uno", "examen", titulo="Temas 1, 3 y 5", materia="mat-calculo", fecha=dia(20), hora="10:00", temas=[1, 3, 5])
W.otro("ex-viejo", "examen", titulo="Parcial pasado", materia="mat-calculo", fecha=dia(-20))

r = gira()
es("primera vuelta", r.ok, r.mensaje)
el = lista("elementos", "elementos")
cal = next((x for x in el.values() if x["nombre"] == "Cálculo diferencial"), {})
es("la materia de la web nace aquí, con su horario y su carpeta", cal and cal["horario"] == [{"dia": 1, "inicio": "10:00", "fin": "12:00"}] and cal["sigla"] == "CAL" and Path(cal["carpeta"]).is_dir(), cal)
fis = next(x for x in el.values() if x["nombre"] == "Física II")
es("la que ya estaba en los dos lados es una sola", sum(x["nombre"] == "Física II" for x in el.values()) == 1 and sum(f["tipo"] == "materia" for f in W.f.values()) == 2)
es("se junta sin vaciar lo de aquí", fis["color"] == "Turquesa" and len(fis["horario"]) == 2 and fis["sigla"] == "FIS", fis)
es("los de ejemplo sin usar no suben", not any(f.get("datos", {}).get("nombre") in ("Matemáticas", "Clientes") for f in W.f.values()))
es("el proyecto sube", W.f["au-huerto"]["tipo"] == "proyecto" and W.f["au-huerto"]["datos"]["aunori"] == "huerto")
es("primera vez: sin avisar de cada materia", not avisos, avisos)
t = lista()
rep = next(x for x in t.values() if x["texto"].startswith("Reporte"))
es("los pendientes de aquí suben con su materia", W.f[rep["id"]]["datos"]["de"] == "mat-fisica" and sum(f["tipo"] == "pendiente" for f in W.f.values()) == 4)
es("los de allá bajan con su elemento; lo ya hecho no", t["pen-leer"]["elemento"] == cal["id"] and t["pen-leer"]["fecha"] == dia(1) and "pen-hecho" not in t)
a = lista("agenda", "eventos")
es("el examen de allá se ve como examen", a["ex-uno"]["titulo"] == "Examen: Temas 1, 3 y 5" and a["ex-uno"]["hora"] == "10:00" and a["ex-uno"]["elemento"] == cal["id"] and "ex-viejo" not in a, a.get("ex-uno"))
par = next(x for x in a.values() if x["titulo"] == "Segundo parcial")
es("el de aquí sube; una salida al cine no", W.f[par["id"]]["datos"]["materia"] == "mat-fisica" and sum(f["tipo"] == "examen" for f in W.f.values()) == 3)

antes = (json.dumps(datos.cargar("tareas")[0]), json.dumps(datos.cargar("agenda")[0]), W.sec)
gira()
W.pedidas.clear()
gira()
es("vuelta tranquila: nada cambia ni se envía", (json.dumps(datos.cargar("tareas")[0]), json.dumps(datos.cargar("agenda")[0]), W.sec) == antes and not any(m == "POST" for m, _ in W.pedidas), W.pedidas)

orden(tareas, "_hecha", "Leer el capítulo 4")
gira()
es("hecho aquí, hecho allá", W.f["pen-leer"]["datos"]["hecho"] is True)
W.otro("pen-leer", hecho=False, texto="Leer el capítulo 4 y 5")
gira()
es("lo que cambia en el teléfono llega", lista()["pen-leer"]["hecha"] is False and lista()["pen-leer"]["texto"].endswith("4 y 5"))
orden(agenda, "_editar", "ex-uno", "fecha", dia(21))
gira()
es("mover el examen aquí lo mueve allá, sin tocar su título ni sus temas", W.f["ex-uno"]["datos"]["fecha"] == dia(21) and W.f["ex-uno"]["datos"]["titulo"] == "Temas 1, 3 y 5" and W.f["ex-uno"]["datos"]["temas"] == [1, 3, 5])
W.otro(par["id"], hora="09:00")
gira()
es("la hora se mueve con su fin", (lista("agenda", "eventos")[par["id"]]["hora"], lista("agenda", "eventos")[par["id"]]["fin"]) == ("09:00", "11:00"))

# los dos cambian campos distintos: se juntan
orden(tareas, "_editar", "Comprar cuaderno", "fecha", dia(5))
cua = next(x["id"] for x in lista().values() if x["texto"] == "Comprar cuaderno")
W.otro(cua, texto="Comprar cuaderno cuadriculado")
gira()
es("campos distintos se juntan", (W.f[cua]["datos"]["texto"], W.f[cua]["datos"]["fecha"], lista()[cua]["texto"], lista()[cua]["fecha"]) == ("Comprar cuaderno cuadriculado", dia(5)) * 2, lista()[cua])
# el mismo campo, sin conexión: gana lo más reciente aunque llegue antes
orden(tareas, "_editar", cua, "texto", "lo escribí primero, sin red")
enlace.mirar()
visto = enlace.leer_estado()["vistos"][cua]["texto"]
es("se anota cuándo se vio cambiar", visto[0] == "lo escribí primero, sin red")
time.sleep(0.02)
W.otro(cua, texto="lo cambié después en el teléfono")
gira()
es("gana lo más reciente", lista()[cua]["texto"] == W.f[cua]["datos"]["texto"] == "lo cambié después en el teléfono", lista()[cua])
es("y no queda nada por enviar", not enlace.leer_estado()["vistos"])

# borrar
orden(tareas, "_borrar", cua)
gira()
es("borrado aquí, borrado allá", W.f[cua].get("borrada") and cua not in lista() and not compartido.borradas("enlace-tareas"))
W.otro("ex-uno", borrar=True)
gira()
es("borrado allá, borrado aquí y con copia", "ex-uno" not in lista("agenda", "eventos") and any("ex-uno" in p.name for p in (T / "state/aunori/conflictos").iterdir()))
d = datos.cargar("tareas")[0]
d["tareas"] = [x for x in d["tareas"] if x["id"] != "pen-leer"]      # falta sin que nadie lo borrara (un respaldo viejo)
datos.guardar("tareas", d)
gira()
es("lo que falta sin haberse borrado vuelve", "pen-leer" in lista() and not W.f["pen-leer"].get("borrada"))
orden(tareas, "_editar", "pen-leer", "texto", "cambiado aquí")
W.otro("pen-leer", borrar=True)
gira()
es("cambiado aquí y borrado allá: se va, con copia", "pen-leer" not in lista() and any("pen-leer" in p.name for p in (T / "state/aunori/conflictos").iterdir()))

# se corta a la mitad
for n in range(130):
    orden(tareas, "_agregar", f"Cosa {n}")
cuenta = [0]
def corta(metodo, ruta):
    cuenta[0] += metodo == "POST"
    return cuenta[0] >= 2
W.cae = corta
r = gira()
subidas = sum(1 for f in W.f.values() if str(f.get("datos", {}).get("texto", "")).startswith("Cosa"))
es("se corta: lo dice y conserva lo que sí llegó", not r.ok and subidas == 100, (r.mensaje, subidas))
W.cae = None
gira()
es("la siguiente vuelta sigue donde iba, sin repetir", sum(1 for f in W.f.values() if str(f.get("datos", {}).get("texto", "")).startswith("Cosa")) == 130 and len(lista()) == len({x["texto"] for x in lista().values()}))

# materias: nueva aquí, cambiada allá, quitada
avisos.clear()
entornos._poner(entornos._agregar(json.loads(json.dumps(entornos.foto())), ["Escuela", "Química orgánica"]))
gira()
es("una materia nueva llega y ofrece prepararla", W.f["au-quimica-organica"]["tipo"] == "materia" and len(avisos) == 1 and avisos[0][2] == "https://aunori.ejemplo.ts.net/#/preparar/au-quimica-organica", avisos)
entornos._poner(entornos._horario(json.loads(json.dumps(entornos.foto())), ["Cálculo diferencial", "lun 10:00-12:00, mie 10:00-12:00"]))
gira()
es("el horario sube y el salón no se pierde", W.f["mat-calculo"]["datos"]["horario"][0] == {"dia": 1, "inicio": "10:00", "fin": "12:00", "lugar": "204"} and len(W.f["mat-calculo"]["datos"]["horario"]) == 2, W.f["mat-calculo"]["datos"]["horario"])
W.otro("mat-calculo", nombre="Cálculo I")
carpeta = lista("elementos", "elementos")[cal["id"]]["carpeta"]
gira()
es("el nombre cambia aquí y su carpeta no se mueve sola", lista("elementos", "elementos")[cal["id"]]["nombre"] == "Cálculo I" and lista("elementos", "elementos")[cal["id"]]["carpeta"] == carpeta and Path(carpeta).is_dir())
entornos._poner(entornos._quitar(json.loads(json.dumps(entornos.foto())), ["Química orgánica"]))
gira()
gira()
es("quitarla aquí no la borra allá ni la vuelve a traer", not W.f["au-quimica-organica"].get("borrada") and not any(x["nombre"] == "Química orgánica" for x in lista("elementos", "elementos").values()))
W.otro("mat-fisica", borrar=True)
gira()
gira()
es("borrarla allá no quita la de aquí ni la vuelve a subir", any(x["nombre"] == "Física II" for x in lista("elementos", "elementos").values()) and "au-fisica-ii" not in W.f)

# se pierde la memoria de lo enlazado
n, m = len(W.f), len(lista())
quita_estado()
gira()
es("sin memoria: se reconoce todo y nada se duplica", (len([f for f in W.f if f != "au-fisica-ii"]), len(lista())) == (n, m), (len(W.f), n, len(lista()), m))

# «Deshacer» un borrado que ya había llegado allá
orden(tareas, "_agregar", "Regar", dia(1))
reg = next(x["id"] for x in lista().values() if x["texto"] == "Regar")
gira()
antes = datos.cargar("tareas")[0]
orden(tareas, "_borrar", reg)
gira()
es("borrada en los dos", W.f[reg].get("borrada") and reg not in lista())
tareas._poner(antes)
gira()
es("al deshacer vuelve en los dos", reg in lista() and W.f[reg].get("datos", {}).get("texto") == "Regar")

# lo que se hace justo mientras se sincroniza
def mientras():
    orden(tareas, "_agregar", "Escrita a media vuelta")
    entornos._poner(entornos._agregar(json.loads(json.dumps(entornos.foto())), ["Escuela", "Botánica"]))
    entornos._poner(entornos._editar_ele(json.loads(json.dumps(entornos.foto())), ["Huerto", "color", "Rosa"]))
entornos._poner(entornos._editar_ele(json.loads(json.dumps(entornos.foto())), ["Huerto", "nombre", "Huerto grande"]))
W.otro("mat-calculo", color="Rosa")
W.durante = mientras
gira()
e = {x["nombre"]: x for x in lista("elementos", "elementos").values()}
es("lo de media vuelta se queda", "Botánica" in e and e["Huerto grande"]["color"] == "Rosa" and e["Cálculo I"]["color"] == "Rosa" and any(x["texto"] == "Escrita a media vuelta" for x in lista().values()), list(e))
gira()
es("y sube en la que sigue", W.f["au-huerto"]["datos"]["color"] == "Rosa" and "au-botanica" in W.f and any(f.get("datos", {}).get("texto") == "Escrita a media vuelta" for f in W.f.values()))

W.otro("mat-calculo", color="Oliva")
W.otro(rep["id"], texto="Lo cambió el teléfono")
orden(tareas, "_agregar", "Para que haya algo que enviar")
W.durante = lambda: orden(tareas, "_editar", rep["id"], "texto", "Lo estoy escribiendo aquí")
gira()
es("lo que se escribe en ese momento no se pisa", lista()[rep["id"]]["texto"] == "Lo estoy escribiendo aquí", lista()[rep["id"]])
gira()
es("y llega allá", W.f[rep["id"]]["datos"]["texto"] == "Lo estoy escribiendo aquí")
W.otro("mat-calculo", color="Rosa")
gira()

# algo que este Aunori no entiende no detiene lo demás
W.f["mat-calculo"]["datos"]["color"] = "Fucsia"
W.otro("mat-calculo", sigla="CALCULO")
W.otro("mat-doble", "materia", nombre="Cálculo I")
W.otro("pen-despues", "pendiente", texto="Llega aunque lo otro no quepa")
r = gira()
es("lo que no cabe no detiene lo demás", r.ok and "pen-despues" in lista() and lista("elementos", "elementos")[cal["id"]]["color"] == "Rosa" and "mat-doble" in enlace.leer_estado()["rechazos"], r.mensaje)
s = W.sec
gira()
es("y no se devuelve a la web", W.sec == s)

# una materia que se quita y se vuelve a crear es la misma
entornos._poner(entornos._quitar(json.loads(json.dumps(entornos.foto())), ["Botánica"]))
gira()
entornos._poner(entornos._agregar(json.loads(json.dumps(entornos.foto())), ["Escuela", "Botánica"]))
gira()
es("quitada y creada otra vez: la misma", sum(f.get("datos", {}).get("nombre") == "Botánica" for f in W.f.values()) == 1)
entornos._poner(entornos._agregar(json.loads(json.dumps(entornos.foto())), ["Escuela", "Taller"]))
gira()
entornos._poner(entornos._editar_ele(json.loads(json.dumps(entornos.foto())), ["Taller", "nombre", "Taller de barro"]))
gira()
entornos._poner(entornos._quitar(json.loads(json.dumps(entornos.foto())), ["Taller de barro"]))
gira()
entornos._poner(entornos._agregar(json.loads(json.dumps(entornos.foto())), ["Escuela", "Taller de barro"]))
gira()
es("también si nació con otro nombre", sum(f.get("datos", {}).get("nombre") == "Taller de barro" for f in W.f.values()) == 1 and "taller-de-barro" in lista("elementos", "elementos"), list(W.f))

# el servicio estaba apagado: cuenta cuándo se cambió, no cuándo se sincronizó
orden(tareas, "_editar", "pen-despues", "texto", "cambiado temprano")
os.utime(T / "config/aunori/tareas.json", (time.time() - 3600,) * 2)
W.otro("pen-despues", minutos=-30, texto="cambiado después")
gira()
es("gana lo más reciente aunque llegue antes", lista()["pen-despues"]["texto"] == "cambiado después" == W.f["pen-despues"]["datos"]["texto"], lista()["pen-despues"])

# allá se recupera la copia de anoche
gira()
anoche = json.loads(json.dumps([W.f, W.sec]))
orden(tareas, "_agregar", "De hoy", dia(2))
orden(tareas, "_editar", "pen-despues", "texto", "cambiado hoy")
entornos._poner(entornos._agregar(json.loads(json.dumps(entornos.foto())), ["Escuela", "Óptica"]))
gira()
n = len(lista())
W.f, W.sec, W.epoca = anoche[0], anoche[1], "otra"
W.otro("pen-otra", "pendiente", texto="Creado después de recuperar")
W.ordenes = {}
gira()
hoy = next(x["id"] for x in lista().values() if x["texto"] == "De hoy")
es("lo de hoy no se pierde aquí", len(lista()) == n + 1 and lista()["pen-despues"]["texto"] == "cambiado hoy" and any(x["nombre"] == "Óptica" for x in lista("elementos", "elementos").values()))
es("y vuelve a estar allá", W.f[hoy]["datos"]["texto"] == "De hoy" and W.f["pen-despues"]["datos"]["texto"] == "cambiado hoy" and W.f["au-optica"]["datos"]["nombre"] == "Óptica")
s = W.sec
gira()
gira()
es("y ahí se queda quieto", W.sec == s)
m = len(lista())

# permiso
W.estado = "espera"
r = gira()
es("dice el código que falta aprobar", not r.ok and "123 456" in r.mensaje, r.mensaje)
W.estado = "aprobado"
es("dirección con trampa, no", all(not enlace.DIRECCION.fullmatch(x) for x in ("http://a.b", "https://a.b/x", "https://a@b.c", "https://a.b\n", "file:///etc")))
es("al desconectar se va lo suyo y lo de aquí se queda", (enlace._desconectar(""), enlace.direccion() == "" and len(lista()) == m)[1])
orden(tareas, "_borrar", next(iter(lista())))
es("sin web no se anota nada de más", not (T / "state/aunori/borradas.json").exists() or "enlace-tareas" not in json.loads((T / "state/aunori/borradas.json").read_text()))

# el vigía del servicio
(T / "config/aunori/enlace.json").write_text(json.dumps({"version": 1, "direccion": "https://aunori.ejemplo.ts.net"}))
hechas, salen = [], []
real, enlace.vuelta = enlace.vuelta, lambda *a: (hechas.append(1), salen.pop(0) if salen else enlace.Resultado(True, "", {"informe": {}}))[1]
v = enlace.Vigia()
v._escucha = lambda donde: time.sleep(9)
v.paso(True, False)
v.paso(True, False)
es("al empezar, una vuelta y ya", len(hechas) == 1)
orden(tareas, "_agregar", "Para el vigía")
v.paso(False, False)
es("sin red no lo intenta", len(hechas) == 1)
v.paso(True, True)
es("al volver la red, sí", len(hechas) == 2)
for _ in range(5):
    v.toca.set()
    v.paso(False, False)
es("un aviso nunca deja al servicio dando vueltas", not v.toca.is_set())
v.paso(True, False)
es("y el aviso no se olvida", len(hechas) == 3)
salen += [enlace.Resultado(False, "sin red")] * 9
orden(tareas, "_agregar", "Otra para el vigía")
for _ in range(20):
    v.paso(True, False)
es("si falla no insiste sin parar", len(hechas) == 4)
v.no_antes = 0
v.paso(True, False)
es("pero lo vuelve a intentar", len(hechas) == 5)
enlace.vuelta = real
enlace._desconectar("")
es("desconectada, no hace nada", v.paso(True, True) is False and len(hechas) == 5)

shutil.rmtree(T, ignore_errors=True)
print(f"F13 enlace: {bien} de {total} bien.")
sys.exit(bien != total)
