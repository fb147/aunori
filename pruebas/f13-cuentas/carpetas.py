# SPDX-License-Identifier: GPL-3.0-or-later
"""F13: las carpetas en Aunori web (12 §11.1) contra una web falsa en memoria, con las mismas reglas que la de verdad:
no numera, solo reemplaza lo que sigue igual, y lo que se quita va a su papelera."""
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-carpetas-"))
os.environ.update({"HOME": str(T / "casa"), "XDG_STATE_HOME": str(T / "state"), "XDG_CONFIG_HOME": str(T / "config"), "XDG_RUNTIME_DIR": str(T / "run"),
                   "XDG_DATA_HOME": str(T / "data"), "XDG_CACHE_HOME": str(T / "cache"), "AUNORI_SIN_SISTEMA": "1", "LANG": "es_MX.UTF-8", "LANGUAGE": "es", "TZ": "America/Mexico_City"})
for c in ("casa", "run", "config/aunori", "state/aunori"):
    (T / c).mkdir(parents=True)
sys.path.insert(0, str(REPO / "motor"))
from aunori import carpetas, datos, enlace, entornos  # noqa: E402

entornos._reflejar = entornos.lugares_sincronizar = lambda *a: None
bien = total = 0


def es(nombre, cond, mas=""):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre, mas)


class FalsaWeb:
    def __init__(self):
        self.a, self.papelera, self.partes, self.fichas, self.epoca, self.cae, self.pedidas = {}, [], {}, {}, "una", None, []

    def abierta(self, metodo, ruta, datos=None, /, espera=20, **q):
        self.pedidas.append(ruta)
        b, _ = self.a[q["ruta"]]
        return io.BytesIO(b)

    def mandar(self, ruta, trozo, /, **q):
        if self.cae:
            raise enlace.SinRed("cortado")
        p = self.partes[q["id"]]
        assert q["desde"] == len(p["b"])
        p["b"] += trozo[:q.get("tope", 1000)]           # la web guarda lo que alcanza y dice hasta dónde
        return {"desde": len(p["b"])}

    def pedir(self, metodo, ruta, datos=None, /, espera=20, **q):
        self.pedidas.append(ruta)
        d = json.loads(json.dumps(datos or {}))
        if ruta == "/api/carpetas":
            return {"ok": True} if metodo == "POST" else {"epoca": self.epoca, "fichas": json.loads(json.dumps(self.fichas))}
        if ruta == "/api/cambios":
            c = d["cambios"][0]
            self.fichas[c["id"]].update(c["campos"])
            return {"resultados": [{"ok": True}]}
        if ruta == "/api/carpeta/todo":
            base = q["ruta"] + "/"
            cosas = [[k[len(base):], len(b), f] for k, (b, f) in self.a.items() if k.startswith(base)]
            if not cosas:
                raise enlace.Rechazo(404, "no-esta", "")
            return {"cosas": cosas, "mas": False}
        if ruta == "/api/carpeta/huellas":
            return {"huellas": {x: hashlib.sha256(self.a[f"{d['ruta']}/{x}"][0]).hexdigest() for x in d["cosas"]}}
        if ruta == "/api/subidas":
            self.partes.setdefault(d["id"], {**d, "b": b""})
            return {"desde": len(self.partes[d["id"]]["b"])}
        if ruta == "/api/subidas/cancelar":
            if d["id"] not in self.partes:
                raise enlace.Rechazo(404, "no-esta", "")
            self.partes.pop(d["id"])
            return {}
        if ruta == "/api/subidas/terminar":
            p = self.partes[d["id"]]
            assert len(p["b"]) == p["tamano"]
            k = f"{p['ruta']}/{p['nombre']}"
            if k in self.a:
                e = p.get("encima")
                if not e or [e["tamano"], e["fecha"]] != [len(self.a[k][0]), self.a[k][1]]:
                    raise enlace.Rechazo(409, "cambio" if e else "repetido", "")
                self.papelera.append(k)
            self.a[k] = (p["b"], p["fecha"])
            del self.partes[d["id"]]
            return {"ruta": k, "tamano": p["tamano"], "fecha": p["fecha"]}
        if ruta == "/api/archivo/borrar":
            if d.get("vacia"):
                return {}
            b, f = self.a[d["ruta"]]
            if d["era"] != [len(b), f]:
                raise enlace.Rechazo(409, "cambio", "")
            self.papelera.append(d["ruta"])
            del self.a[d["ruta"]]
            return {}
        raise AssertionError(ruta)

    def pon(self, k, t, hace=60):
        self.a[k] = (t.encode(), time.time_ns() - int(hace * 1e9))


def pon(p, t, hace=60):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(t)
    os.utime(p, (time.time() - hace,) * 2)


D = carpetas.decidir
b = {"x": {"l": [1, 1], "w": [1, 1]}}
for espejo, casos in ((True, {"baja": ({}, {"x": [2, 2]}), "quita_alla": ({}, {"x": [1, 1]}), "quita_aqui": ({"x": [1, 1]}, {}), "sube": ({"x": [2, 2]}, {}), "dos": ({"x": [2, 2]}, {"x": [3, 3]}), "olvida": ({}, {})}),
                      (False, {"olvida": ({}, {"x": [1, 1]}), "sube": ({"x": [2, 2]}, {}), "baja": ({"x": [1, 1]}, {"x": [2, 2]})})):
    for que, (l, w) in casos.items():
        es(f"decide {que} ({'proyecto' if espejo else 'materia'})", D(b, l, w, espejo) == [(que, "x")], D(b, l, w, espejo))
es("sin cambios no hace nada", D(b, {"x": [1, 1]}, {"x": [1, 1]}, True) == [] and D(b, {"x": [1, 1]}, {}, False) == [] and D({}, {}, {"x": [1, 1]}, False) == [])

datos.guardar("entornos", {**datos.cargar("entornos")[0], "entornos": []})
entornos._poner(entornos._crear(json.loads(json.dumps(entornos.foto())), ["trabajo", "Trabajo"]))
entornos._poner(entornos._agregar(json.loads(json.dumps(entornos.foto())), ["Trabajo", "Huerto: azotea"]))
x = next(e for e in datos.cargar("elementos")[0]["elementos"] if e["nombre"].startswith("Huerto"))
AQUI = Path(x["carpeta"]).expanduser()
AQUI.mkdir(parents=True, exist_ok=True)
W = FalsaWeb()
enlace.Web = lambda donde: W
W.fichas = {"pro-1": {"tipo": "proyecto", "nombre": x["nombre"], "carpeta": ""}, "pro-2": {"tipo": "proyecto", "nombre": "Otro", "carpeta": "Proyectos/Huerto azotea"}}
es("apagado de fábrica", not carpetas.activas() and not carpetas.vuelta(W).ok and not W.pedidas)
(T / "config/aunori/enlace.json").write_text(json.dumps({"version": 1, "direccion": "https://aunori.ejemplo.ts.net"}))
(T / "state/aunori/enlace.json").write_text(json.dumps({"base": {"pro-1": {"q": "elemento", "i": x["id"], "t": "proyecto"}}}))
es("conectado, sigue apagado", not carpetas.activas() and not carpetas.vuelta(W).ok and not W.pedidas)
carpetas._poner(True)
pon(AQUI / "plan.txt", "p" * 2500)
pon(AQUI / "Fotos/a.txt", "a")
pon(AQUI / ".env", "secreto")
pon(AQUI / "llave.txt", "-----BEGIN RSA PRIVATE KEY-----")
r = carpetas.vuelta(W)
R = "Proyectos/Huerto azotea (2)"
es("sube lo visible, por pedazos, a su propia carpeta", r.ok and {k: len(v[0]) for k, v in W.a.items()} == {f"{R}/plan.txt": 2500, f"{R}/Fotos/a.txt": 1}, (r, list(W.a)))
es("una segunda vuelta no hace nada", carpetas.vuelta(W).mensaje == "Carpetas al día.")
W.pon(f"{R}/plan.txt", "corregido en el teléfono")
W.pon(f"{R}/../fuera.txt", "no")
W.pon(f"{R}/.oculto", "no")
W.pon(f"{R}/~$borrador.docx", "temp")
W.pon(f"{R}/bajada.part", "temp")
carpetas.vuelta(W)
es("baja lo que cambió allá", (AQUI / "plan.txt").read_text() == "corregido en el teléfono")
es("nunca fuera de su carpeta ni oculto", not (AQUI.parent / "fuera.txt").exists() and not (AQUI / ".oculto").exists())
es("temporales de allá no se bajan ni se borran", not (AQUI / "~$borrador.docx").exists() and not (AQUI / "bajada.part").exists()
   and f"{R}/~$borrador.docx" in W.a and f"{R}/bajada.part" in W.a)
W.a.pop(f"{R}/../fuera.txt"), W.a.pop(f"{R}/.oculto"), W.a.pop(f"{R}/~$borrador.docx"), W.a.pop(f"{R}/bajada.part")
pon(AQUI / "plan.txt", "de aquí", 30)
W.pon(f"{R}/plan.txt", "de allá", 20)
carpetas.vuelta(W)
carpetas.vuelta(W)
es("cambió en los dos: se quedan las dos, en los dos", sorted(p.read_text() for p in AQUI.glob("plan*")) == ["de allá", "de aquí"] == sorted(v[0].decode() for k, v in W.a.items() if "plan" in k), list(W.a))
pon(AQUI / "nuevo.txt", "z")
W.cae = True
r = carpetas.vuelta(W)
es("sin conexión lo dice y no pierde nada", not r.ok and (AQUI / "nuevo.txt").exists() and f"{R}/nuevo.txt" not in W.a)
W.cae = None
es("y al volver sigue", carpetas.vuelta(W).datos["informe"]["subidos"] == 1)
shutil.rmtree(AQUI)
AQUI.mkdir()
r = carpetas.vuelta(W)
es("se vació de golpe: pregunta y no quita", len(W.a) == 4 and carpetas.leer_estado()["carpetas"]["pro-1"]["faltan"] == 4, r)
carpetas._faltantes(carpetas._val_faltantes([x["nombre"], "regresar"]))
es("regresan", len([p for p in AQUI.rglob("*") if p.is_file()]) == 4)
(AQUI / "nuevo.txt").unlink()
carpetas.vuelta(W)
es("uno que se quita va a la papelera de allá", f"{R}/nuevo.txt" in W.papelera and f"{R}/nuevo.txt" not in W.a)
W.a.pop(f"{R}/Fotos/a.txt")
W.epoca = "otra"
carpetas.vuelta(W)
es("allá se recuperó una copia vieja: vuelve a subir", f"{R}/Fotos/a.txt" in W.a and (AQUI / "Fotos/a.txt").exists())
enlace._desconectar(None)
es("al desconectar se olvida", not carpetas.activas() and not list((T / "state/aunori/carpetas").glob("*")) and (AQUI / "plan.txt").exists())
shutil.rmtree(T, ignore_errors=True)
print(f"carpetas: {bien} de {total} en verde")
sys.exit(bien != total)
