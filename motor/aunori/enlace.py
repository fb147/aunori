# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «enlace» (12 §11): lo mismo aquí y en «Aunori web», la página que cada quien puede tener en su propio servidor.
Sin una dirección guardada no hace nada: Aunori funciona igual sin servidor.

  aunori enlace conectar <https://…>   pide entrada; la primera vez da un código que se aprueba desde otro aparato
  aunori enlace desconectar            deja de hablarle; lo de aquí y lo de allá se quedan como están
  aunori enlace abrir [#/lugar]        la página, en el navegador; con un lugar, ahí mismo
  aunori enlace sincronizar            (lectura) una vuelta ahora
  aunori enlace estado                 (lectura)
  aunori enlace hoy                    (lectura: lo que toca hoy, según la web)
  aunori enlace carpetas <sí|no>       también las carpetas de proyectos y materias (carpetas.py)

Qué se junta: pendientes ↔ tareas.json · exámenes ↔ los eventos de una materia que dicen «examen», «parcial»… ·
materias y proyectos ↔ los elementos de los entornos de escuela y de trabajo.

Cómo: cada cosa tiene el mismo id en los dos lados y se guarda cómo quedó en la última vuelta, aquí («l») y allá («w»).
Lo que cambió aquí sube con la hora en que se vio cambiar; si también cambió allá, la web decide campo por campo: gana lo
más reciente y lo otro queda en su historial. Allá solo se borra lo que alguien borró aquí a propósito. Si allá se
recupera una copia vieja (cambia su «época»), lo que aquí está más nuevo vuelve a subir y nada se borra por faltar allá.
"""

from __future__ import annotations

import datetime as dt
import http.client
import json
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from . import compartido, conciliar, datos, idioma
from .acciones import accion, lectura
from .base import Resultado, abrir, config_dir, escribir_json, state_dir

TOPE = 20 * 1024 * 1024
DIRECCION = re.compile(r"https://[a-z0-9-]+(\.[a-z0-9-]+)*(:\d{1,5})?", re.ASCII)
ID = re.compile(r"[a-z0-9][a-z0-9-]{3,39}", re.ASCII)          # lo que vale como id en los dos lados
LUGAR = re.compile(r"#/(hoy|escuela|proyectos|yo|(pendiente|examen|proyecto|materia)/[a-z0-9][a-z0-9-]{3,39})", re.ASCII)
SIGLA = re.compile(r"[A-ZÁÉÍÓÚÑ0-9]{1,4}")
EXAMEN = re.compile(r"exam|parcial|quiz|prueba|final|test|prova|экзам|контрольн", re.I)   # el mismo de WidgetPendientes.qml
PLANTILLA = {"materia": "escuela", "proyecto": "trabajo"}
CADA, COMPLETA = 900, 6 * 3600


class SinRed(OSError):
    """No contesta. Se intenta otra vez más tarde."""


class Rechazo(RuntimeError):
    def __init__(self, estado: int, que: str, mensaje: str):
        super().__init__(mensaje or idioma.t("Aunori web contestó {estado}.", estado=estado))
        self.estado, self.que = estado, que


# ── Hablarle ─────────────────────────────────────────────────────────────────────────────

class Remoto(Protocol):
    def pedir(self, metodo: str, ruta: str, datos: Any = None, **q: Any) -> dict[str, Any]: ...


class _SinDesvios(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a: Any, **k: Any) -> None:
        return None


class Web:
    """Sin cookies ni claves: qué aparato es este lo dice la red privada, y la persona lo aprueba una vez."""

    def __init__(self, donde: str):
        self.donde = donde
        self._abre = urllib.request.build_opener(_SinDesvios, urllib.request.ProxyHandler({}))

    def abierta(self, metodo: str, ruta: str, cuerpo: Any = None, /, espera: float = 20, **q: Any) -> Any:
        u = self.donde + ruta + ("?" + urllib.parse.urlencode(q) if q else "")
        crudo = isinstance(cuerpo, bytes)
        cab = {"User-Agent": "Aunori"} | ({"X-Aunori": "1", "Content-Type": "application/octet-stream" if crudo else "application/json"} if metodo != "GET" else {})
        p = urllib.request.Request(u, (cuerpo if crudo else json.dumps(cuerpo or {}).encode()) if metodo != "GET" else None, cab, method=metodo)
        try:
            return self._abre.open(p, timeout=espera)
        except urllib.error.HTTPError as ex:
            try:
                d = json.loads(ex.read(100_000))
                d = d if isinstance(d, dict) else {}
            except (ValueError, OSError, http.client.HTTPException):
                d = {}
            raise Rechazo(ex.code, str(d.get("que") or ""), str(d.get("mensaje") or "")[:300]) from None
        except (OSError, http.client.HTTPException) as ex:
            raise SinRed(str(ex)) from ex

    def mandar(self, ruta: str, trozo: bytes, /, **q: Any) -> dict[str, Any]:
        """Un pedazo de un archivo."""
        return self.pedir("PATCH", ruta, trozo, espera=120, **q)

    def pedir(self, metodo: str, ruta: str, datos: Any = None, /, espera: float = 20, **q: Any) -> dict[str, Any]:
        with self.abierta(metodo, ruta, datos, espera, **q) as r:
            try:
                b = r.read(TOPE + 1)
                d = json.loads(b) if len(b) <= TOPE else None
            except ValueError:
                d = None
            except (OSError, http.client.HTTPException) as ex:
                raise SinRed(str(ex)) from ex
        if not isinstance(d, dict):
            raise Rechazo(200, "raro", idioma.t("Ahí no contesta Aunori web."))
        return d


# ── Lo que se recuerda ───────────────────────────────────────────────────────────────────

def _ruta_estado() -> Path:
    return state_dir() / "enlace.json"


def _leer(p: Path) -> dict[str, Any]:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def direccion() -> str:
    d = _leer(config_dir() / "enlace.json").get("direccion")
    return d if isinstance(d, str) and DIRECCION.fullmatch(d) else ""


def leer_estado() -> dict[str, Any]:
    return {"sec": 0, "base": {}, "vistos": {}, "quietos": [], "quitadas": [], "rechazos": {}, **_leer(_ruta_estado())}


def _ya() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _de_la_web(direc: str, ficha: str, tipo: str) -> str:
    return f"{direc}/#/{tipo}/{ficha}"


# ── Cómo se dice cada cosa en los dos lados ──────────────────────────────────────────────

class Mapa:
    """Los elementos enlazados: su id de aquí ↔ su ficha de allá."""

    def __init__(self, base: dict[str, Any]):
        vivos = [(b["i"], f, b["t"]) for f, b in base.items() if b["q"] == "elemento" and not b.get("ido")]
        self.ficha = {i: f for i, f, _ in vivos}
        self.elemento = {f: i for i, f, _ in vivos}
        self.materias = {i for i, _, t in vivos if t == "materia"}


def _prefijo() -> str:
    return idioma.t("Examen: {titulo}", titulo="")


def _tarea_aqui(x: dict[str, Any], m: Mapa) -> dict[str, Any]:
    c = {"texto": x["texto"], "fecha": x.get("fecha") or "", "hecho": bool(x.get("hecha"))}
    e = x.get("elemento") or ""
    return {**c, "de": m.ficha.get(e, "")} if not e or e in m.ficha else c      # de un elemento sin enlazar no se dice nada


def _tarea_poner(x: dict[str, Any], c: dict[str, Any], m: Mapa) -> None:
    for k, aca in (("texto", "texto"), ("fecha", "fecha"), ("hecho", "hecha")):
        if k in c:
            x[aca] = c[k]
    _poner_elemento(x, c.get("de"), m)


def _poner_elemento(x: dict[str, Any], ficha: str | None, m: Mapa) -> None:
    if ficha == "":
        x.pop("elemento", None)
    elif ficha in m.elemento:
        x["elemento"] = m.elemento[ficha]


def _examen_aqui(x: dict[str, Any], m: Mapa) -> dict[str, Any]:
    t, p = x["titulo"], _prefijo()
    if t.startswith(p) and t[len(p):].strip() and not EXAMEN.search(t[len(p):]):
        t = t[len(p):].strip()
    c = {"titulo": t, "fecha": x["fecha"], "hora": x.get("hora") or ""}
    e = x.get("elemento") or ""
    return {**c, "materia": m.ficha.get(e, "")} if not e or e in m.materias else c


def _examen_poner(x: dict[str, Any], c: dict[str, Any], m: Mapa) -> None:
    from . import agenda
    if "titulo" in c:
        x["titulo"] = (c["titulo"] if EXAMEN.search(c["titulo"]) else _prefijo() + c["titulo"])[:120]
    if "fecha" in c:
        agenda._cambiar(x, "fecha", c["fecha"]) if x.get("fecha") else x.update(fecha=c["fecha"])
    if "hora" in c:
        agenda._cambiar(x, "hora", c["hora"])          # el fin se mueve con ella
    _poner_elemento(x, c.get("materia"), m)


def _hoy() -> str:
    return dt.date.today().isoformat()


@dataclass(frozen=True)
class Clase:
    """Una lista de aquí y su tipo de ficha de allá."""
    archivo: str                                                  # tareas · agenda
    lista: str
    tipo: str
    vacia: dict[str, Any]
    aqui: Callable[[dict[str, Any], Mapa], dict[str, Any]]        # lo de aquí, dicho con los campos de la web
    alla: Callable[[dict[str, Any]], dict[str, Any]]              # la ficha, con lo que cabe aquí
    poner: Callable[[dict[str, Any], dict[str, Any], Mapa], None]
    sube: Callable[[dict[str, Any], Mapa], bool]                  # ¿esto que la web no conoce va para allá?
    baja: Callable[[dict[str, Any]], bool]                        # ¿esto que aquí no está se trae?
    aparte: tuple[str, str]                                       # con qué nombre queda en Conflictos lo cambiado y lo borrado


TAREAS = Clase("tareas", "tareas", "pendiente", {"texto": "", "hecha": False, "fecha": ""}, _tarea_aqui,
               lambda d: {"texto": d["texto"][:200], "fecha": d["fecha"], "hecho": d["hecho"], "de": d["de"]}, _tarea_poner,
               lambda x, m: not x.get("hecha"), lambda d: not d["hecho"], ("tarea", "tarea-borrada"))
EXAMENES = Clase("agenda", "eventos", "examen", {"titulo": "", "fecha": "", "hora": "", "fin": ""}, _examen_aqui,
                 lambda d: {"titulo": d["titulo"][:120], "fecha": d["fecha"], "hora": d["hora"], "materia": d["materia"]}, _examen_poner,
                 lambda x, m: x.get("elemento") in m.materias and bool(EXAMEN.search(x["titulo"])) and x["fecha"] >= _hoy(),
                 lambda d: d["fecha"] >= _hoy(), ("evento", "evento"))


def _forma(archivo: str, lista: str) -> dict[str, Any]:
    return datos.esquema(archivo)["properties"][lista]["items"]


def _ajeno(x: dict[str, Any]) -> bool:
    return str(x.get("google") or "").startswith(("ro:", "ical:"))


# ── Enviar ───────────────────────────────────────────────────────────────────────────────

def _cambio(ficha: str, st: dict[str, Any], **mas: Any) -> dict[str, Any]:
    horas = [h for _, h in (st["vistos"].get(ficha) or {}).values()]
    return {"orden": secrets.token_hex(12), "id": ficha, "hecho": max(horas) if horas else st["base"].get(ficha, {}).get("h") or _ya(), **mas}


def _enviar(web: Remoto, cambios: list[dict[str, Any]]):
    """Cada cambio con lo que contestó la web. De cien en cien: si se corta, lo contestado ya quedó anotado."""
    for i in range(0, len(cambios), 100):
        parte = cambios[i:i + 100]
        r = web.pedir("POST", "/api/cambios", {"cambios": parte}).get("resultados")
        if not isinstance(r, list) or len(r) != len(parte):
            raise Rechazo(200, "raro", idioma.t("Ahí no contesta Aunori web."))
        yield from zip(parte, r)


# ── Pendientes y exámenes ────────────────────────────────────────────────────────────────

def _juntar(k: Clase, web: Remoto, st: dict[str, Any], llegaron: dict[str, Any], m: Mapa, inf: dict[str, int]) -> None:
    d, _ = datos.cargar(k.archivo)
    inicio = json.loads(json.dumps(d))
    base, lista, forma = st["base"], d[k.lista], _forma(k.archivo, k.lista)
    aqui = {x["id"]: x for x in lista}
    borradas = set(compartido.borradas("enlace-" + k.archivo))
    envia: list[dict[str, Any]] = []

    def quedo(x: dict[str, Any], y: dict[str, Any], w: dict[str, Any]) -> None:
        base[x["id"]] = {"q": k.tipo, "v": y["version"], "c": y.get("cambiada", ""), "w": w, "l": k.aqui(x, m)}
        st["vistos"].pop(x["id"], None)
        st["rechazos"].pop(x["id"], None)

    def aplica(x: dict[str, Any], c: dict[str, Any]) -> bool:
        """Lo de allá, si aquí cabe. Algo que este Aunori no entiende no detiene lo demás."""
        nuevo = json.loads(json.dumps(x))
        k.poner(nuevo, c, m)
        if mal := datos.validar(nuevo, forma):
            st["rechazos"][x["id"]] = mal[0][:200]
            return False
        x.clear()
        x.update(nuevo)
        return True

    def fuera(ficha: str) -> None:
        """Se borró allá: se borra aquí, con copia en Conflictos."""
        x = aqui.pop(ficha, None)
        if x is not None:
            conciliar.conflicto(k.aparte[1], x)
            lista.remove(x)
            inf["borradas"] += 1
        base.pop(ficha, None)
        st["vistos"].pop(ficha, None)

    def nueva(y: dict[str, Any], w: dict[str, Any]) -> bool:
        x = {"id": y["id"], **k.vacia}
        if not aplica(x, w):
            return False
        lista.append(x)
        aqui[x["id"]] = x
        quedo(x, y, w)
        return True

    try:
        for f, y in llegaron.items():
            if y.get("borrada") and base.get(f, {}).get("q") == k.tipo:
                fuera(f)
        for x in list(lista):
            f, y = x["id"], llegaron.get(x["id"])
            if _ajeno(x) or not ID.fullmatch(f) or y and not y.get("borrada") and y["tipo"] != k.tipo:
                continue
            b, l = base.get(f), k.aqui(x, m)
            if b and b.get("falta"):                    # allá se recuperó una copia que no lo tenía
                envia.append(_cambio(f, st, tipo=k.tipo, campos=l))
                continue
            if b is None and (y is None or y.get("borrada")):
                if f in st["quitadas"]:                 # se borró aquí, ya se había borrado allá, y «Deshacer» lo trajo
                    envia.append(_cambio(f, st, recuperar=True))
                elif y is None and k.sube(x, m):
                    envia.append(_cambio(f, st, tipo=k.tipo, campos=l))
                continue
            y = y or {"id": f, "version": b["v"], "cambiada": b["c"]}
            w = k.alla(y["datos"]) if "datos" in y else b["w"]
            if b is None:                               # ya estaba en los dos lados y no se recuerda cómo quedó: gana la web
                cambia = {c: z for c, z in w.items() if c in l and l[c] != z}
                antes = json.loads(json.dumps(x))
                if cambia and aplica(x, cambia):
                    conciliar.conflicto(k.aparte[0], antes)
                    inf["conflictos"] += 1
                quedo(x, y, w)
                continue
            mio = {c: z for c, z in l.items() if z != b["l"].get(c) and z != w.get(c)}
            if mio:
                envia.append(_cambio(f, st, base=b["v"], campos=mio))
                continue
            suyo = {c: z for c, z in w.items() if z != b["w"].get(c) and z != l.get(c)}
            if suyo and aplica(x, suyo):
                inf["bajadas"] += 1
            if "datos" in y or l != b["l"]:
                quedo(x, y, w)
        for f, b in list(base.items()):
            if b["q"] != k.tipo or f in aqui:
                continue
            if f in borradas:
                envia.append(_cambio(f, st, borrar=True))
            else:                                       # falta aquí sin que nadie lo borrara: vuelve
                y = llegaron.get(f) or {"id": f, "version": b["v"], "cambiada": b["c"]}
                w = k.alla(y["datos"]) if "datos" in y else b["w"]
                base.pop(f)
                if not w.get("hecho") and nueva(y, w):
                    inf["devueltas"] += 1
        for f, y in llegaron.items():
            if not y.get("borrada") and y["tipo"] == k.tipo and f not in aqui and f not in base and f not in borradas and ID.fullmatch(f) and k.baja(y["datos"]):
                inf["bajadas"] += nueva(y, k.alla(y["datos"]))
        for c, r in _enviar(web, envia):
            f = c["id"]
            if c.get("borrar"):
                if r.get("ok"):
                    base.pop(f, None)
                    st["quitadas"] = [*st["quitadas"], f][-300:]
                    inf["subidas"] += 1
            elif r.get("ok"):
                x, w, l = aqui[f], k.alla(r["ficha"]["datos"]), k.aqui(aqui[f], m)
                sabia = base.get(f, {}).get("w", {})
                aplica(x, {n: z for n, z in w.items() if z != l.get(n) and (n in c.get("campos", {}) or z != sabia.get(n))})
                quedo(x, r["ficha"], w)
                st["quitadas"] = [q for q in st["quitadas"] if q != f]
                inf["subidas"] += 1
            elif r.get("que") == "borrada":             # se cambió aquí lo que ya se había borrado allá
                fuera(f)
            else:
                st["rechazos"][f] = str(r.get("mensaje") or "")[:200]
        compartido.olvidar_borradas("enlace-" + k.archivo, [f for f in borradas if f not in base])
    finally:
        if d != inicio and direccion():
            ahora, _ = datos.cargar(k.archivo)          # lo que la persona cambió mientras se hablaba con la web gana, y sube en la que sigue
            quedan = compartido.juntar(inicio, ahora, d)
            datos.guardar(k.archivo, quedan)
            compartido.anotar_google(k.archivo, ahora[k.lista], quedan[k.lista])      # lo que se borró allá también se borra en Google
        _guardar_estado(st)


# ── Materias y proyectos ─────────────────────────────────────────────────────────────────

def _ele_aqui(x: dict[str, Any], tipo: str) -> dict[str, Any]:
    c = {"nombre": x["nombre"], "sigla": x["sigla"], "color": x["color"]}
    return {**c, "horario": [{k: h[k] for k in ("dia", "inicio", "fin")} for h in x.get("horario") or []]} if tipo == "materia" else c


def _ele_alla(d: dict[str, Any], tipo: str) -> dict[str, Any]:
    c = {"nombre": d["nombre"][:40].strip(), "color": d["color"]}
    if SIGLA.fullmatch(d["sigla"].upper()):
        c["sigla"] = d["sigla"].upper()
    return {**c, "horario": [{k: h[k] for k in ("dia", "inicio", "fin")} for h in d["horario"]]} if tipo == "materia" else c


def _con_lugar(horario: list[dict[str, Any]], alla: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """El horario de aquí no dice el salón: el que ya tiene la web se conserva."""
    de = {(h["dia"], h["inicio"]): h.get("lugar") for h in alla} | {h["dia"]: h.get("lugar") for h in alla}
    return [{**h, **({"lugar": l} if (l := de.get((h["dia"], h["inicio"])) or de.get(h["dia"])) else {})} for h in horario]


def _elementos(web: Remoto, st: dict[str, Any], llegaron: dict[str, Any], inf: dict[str, int]) -> list[tuple[str, str]]:
    """Devuelve las materias que nacieron aquí y acaban de llegar a la web: (nombre, ficha)."""
    from . import entornos
    inicio = json.loads(json.dumps(entornos.foto()))
    f = json.loads(json.dumps(inicio))
    base, quietos, forma = st["base"], set(st["quietos"]), _forma("elementos", "elementos")
    ent = {e["id"]: e for e in f["entornos"]["entornos"] if e.get("estado", "activo") != "archivado"}
    tipo_de = {p: t for t, p in PLANTILLA.items()}

    def tipo(x: dict[str, Any]) -> str:
        return tipo_de.get(ent.get(x["entorno"], {}).get("plantilla", ""), "")

    aqui = {x["id"]: x for x in f["elementos"]["elementos"]}
    enlazado = {b["i"]: k for k, b in base.items() if b["q"] == "elemento"}
    nuevas: list[tuple[str, str]] = []
    primera = not enlazado and not st.get("completa")

    def quedo(ficha: str, x: dict[str, Any], y: dict[str, Any]) -> None:
        t, d = y["tipo"], y["datos"]
        base[ficha] = {"q": "elemento", "t": t, "i": x["id"], "v": y["version"], "c": y.get("cambiada", ""), "w": _ele_alla(d, t), "l": _ele_aqui(x, t),
                       "lugares": [h for h in d.get("horario") or [] if h.get("lugar")]}
        enlazado[x["id"]] = ficha
        st["vistos"].pop(ficha, None)
        st["rechazos"].pop(ficha, None)

    def poner(x: dict[str, Any], c: dict[str, Any]) -> None:
        for n, v in c.items():
            if n in ("nombre", "sigla") and any(o is not x and o["entorno"] == x["entorno"] and entornos._plano(o[n]) == entornos._plano(v) for o in aqui.values()):
                continue                                # aquí ya lo usa otro
            if not datos.validar({**x, n: v}, forma):
                x[n] = v

    try:
        for b in base.values():
            if b["q"] == "elemento" and b["i"] in aqui:
                b.pop("ido", None)                      # «Deshacer» lo trajo
        for k, y in llegaron.items():
            b = base.get(k)
            if y.get("borrada"):
                if b and b["q"] == "elemento":          # se borró allá: aquí se queda, con su carpeta, y no se vuelve a subir
                    quietos.add(b["i"])
                    base.pop(k)
                    enlazado.pop(b["i"], None)
                continue
            t = y["tipo"]
            if t not in PLANTILLA or b or y["datos"]["estado"] in ("archivada", "terminado"):
                continue
            mismo = next((x for x in aqui.values() if x["id"] not in enlazado and tipo(x) == t
                          and (x["id"] == y["datos"]["aunori"] or entornos._plano(x["nombre"]) == entornos._plano(y["datos"]["nombre"][:40]))), None)
            if mismo is None:
                e = next((e for e in ent.values() if e.get("plantilla") == PLANTILLA[t] and e.get("estado", "activo") == "activo"), None)
                if e is None:
                    continue
                w = _ele_alla(y["datos"], t)
                try:
                    mismo = entornos._nuevo_elemento(f, e, w["nombre"], w.get("sigla", ""), w["color"])
                except (ValueError, StopIteration) as ex:       # dos con el mismo nombre allá: aquí solo cabe una
                    st["rechazos"][k] = str(ex)[:200]
                    continue
                mismo["horario"] = w.get("horario", [])
                if mal := datos.validar(mismo, forma):
                    f["elementos"]["elementos"].remove(mismo)
                    st["rechazos"][k] = mal[0][:200]
                    continue
                aqui[mismo["id"]] = mismo
                inf["bajadas"] += 1
            else:                                       # el mismo en los dos lados: gana la web, sin vaciar lo de aquí
                poner(mismo, {n: v for n, v in _ele_alla(y["datos"], t).items() if v})
            quietos.discard(mismo["id"])
            quedo(k, mismo, y)

        envia: list[dict[str, Any]] = []
        usados = {x.get("elemento") for a, l in (("tareas", "tareas"), ("agenda", "eventos")) for x in datos.cargar(a)[0][l]}
        iniciales = {entornos._plano(idioma.t(i["nombre"])) for p in PLANTILLA.values() for i in entornos.modelos()["plantillas"][p].get("iniciales", [])}
        for x in aqui.values():
            t = tipo(x)
            if x["id"] not in enlazado and t:           # se quitó aquí y se volvió a crear con el mismo nombre: es la misma
                for k, b in base.items():
                    if b.get("ido") and b["t"] == t and entornos._plano(b["l"]["nombre"]) == entornos._plano(x["nombre"]):
                        b.pop("ido")
                        b["i"] = x["id"]
                        enlazado[x["id"]] = k
                        break
            k = enlazado.get(x["id"])
            if k:
                b, y = base[k], llegaron.get(k)
                l = _ele_aqui(x, b["t"])
                if b.get("falta"):                      # allá se recuperó una copia que no lo tenía
                    envia.append(_cambio(k, st, tipo=b["t"], campos={**l, **({"horario": _con_lugar(l["horario"], b["lugares"])} if "horario" in l else {}), "aunori": x["id"]}))
                    continue
                w = _ele_alla(y["datos"], b["t"]) if y else b["w"]
                mio = {c: z for c, z in l.items() if z != b["l"].get(c) and z != w.get(c)}
                if mio:
                    if "horario" in mio:
                        mio["horario"] = _con_lugar(mio["horario"], y["datos"]["horario"] if y else b["lugares"])
                    envia.append(_cambio(k, st, base=b["v"], campos=mio))
                elif y:
                    suyo = {c: z for c, z in w.items() if z != b["w"].get(c) and z != l.get(c)}
                    if suyo:
                        poner(x, suyo)
                        inf["bajadas"] += 1
                    quedo(k, x, y)
            elif t and x["id"] not in quietos:
                # los de ejemplo con que nace un entorno no van hasta que se usan
                if entornos._plano(x["nombre"]) in iniciales and not x.get("horario") and x["id"] not in usados:
                    continue
                envia.append(_cambio(f"au-{x['id']}"[:48], st, tipo=t, campos={**_ele_aqui(x, t), "aunori": x["id"]}))
        for b in base.values():
            if b["q"] == "elemento" and b["i"] not in aqui:
                b["ido"] = True                         # se quitó aquí: allá se queda y no se vuelve a traer
        for c, r in _enviar(web, envia):
            x = next((x for x in aqui.values() if enlazado.get(x["id"], f"au-{x['id']}"[:48]) == c["id"]), None)
            if r.get("ok") and x:
                nacio = x["id"] not in enlazado
                poner(x, {n: v for n, v in _ele_alla(r["ficha"]["datos"], r["ficha"]["tipo"]).items() if v != _ele_aqui(x, r["ficha"]["tipo"]).get(n)})
                quedo(c["id"], x, r["ficha"])
                inf["subidas"] += 1
                if nacio and r["ficha"]["tipo"] == "materia" and not primera:
                    nuevas.append((x["nombre"], c["id"]))
            elif r.get("que") == "borrada" and x:
                quietos.add(x["id"])
                base.pop(c["id"], None)
            else:
                st["rechazos"][c["id"]] = str(r.get("mensaje") or "")[:200]
        st["quietos"] = sorted(q for q in quietos if q in aqui)
    finally:
        if f != inicio and direccion():
            with compartido.turno():                    # lo que la persona cambió mientras se hablaba con la web gana
                entornos._poner({**compartido.juntar(inicio, entornos.foto(), f), "_que": idioma.t("Aunori web")})
        _guardar_estado(st)
    return nuevas


# ── Una vuelta ───────────────────────────────────────────────────────────────────────────

def _guardar_estado(st: dict[str, Any]) -> None:
    if direccion():                                     # si se desconectó a media vuelta, no vuelve
        escribir_json(_ruta_estado(), st)


def _llegaron(web: Remoto, st: dict[str, Any]) -> tuple[dict[str, Any], int, bool]:
    """(fichas que cambiaron allá, hasta dónde, si se pidió todo). De vez en cuando se pide todo: así nada se queda atrás."""
    todo = not st["sec"] or time.time() - st.get("completa", 0) > COMPLETA
    desde, volvio, out = 0 if todo else st["sec"], False, {}
    while True:
        r = web.pedir("GET", "/api/cambios", desde=desde)
        if not isinstance(r.get("fichas"), list) or not isinstance(r.get("sec"), int):
            raise Rechazo(200, "raro", idioma.t("Ahí no contesta Aunori web."))
        epoca = str(r.get("epoca") or "")
        if epoca != st.setdefault("epoca", epoca) or r["sec"] < desde or not volvio and not r.get("mas") and r["sec"] < st["sec"]:
            st["epoca"], st["sec"] = epoca, 0
            todo, volvio, desde, out = True, True, 0, {}
            continue
        out.update({f["id"]: f for f in r["fichas"]})
        desde = r["sec"]
        if not r.get("mas"):
            break
    if volvio:
        _volver_a_subir(st, out)
    elif todo:                                          # lo que ya no está se borró
        out.update({k: {"id": k, "borrada": True} for k, b in st["base"].items() if k not in out and not b.get("falta")})
    return out, desde, todo


def _volver_a_subir(st: dict[str, Any], out: dict[str, Any]) -> None:
    """Allá se recuperó una copia de antes: lo que falta o quedó más viejo se compara con lo de aquí, que es más nuevo."""
    clases = {k.tipo: k for k in (TAREAS, EXAMENES)}
    for f, b in st["base"].items():
        y = out.get(f)
        if y is None:
            b["falta"] = True
        elif y["version"] < b["v"]:
            w = _ele_alla(y["datos"], b["t"]) if b["q"] == "elemento" else clases[b["q"]].alla(y["datos"])
            b.update(v=y["version"], w=w, l={c: w.get(c, z) for c, z in b["l"].items()})
        else:
            continue
        b["h"] = b["c"]                                 # sube con la hora de su último cambio: otro aparato pudo cambiarlo después


def vuelta(web: Remoto | None = None) -> Resultado:
    donde = direccion()
    if not donde:
        return Resultado(False, idioma.t("Aunori web no está conectada: Ajustes › Cuentas."))
    with compartido.cerrado("enlace.lock", 0) as mia:
        if not mia:
            return Resultado(False, idioma.t("Ya se está sincronizando; termina en unos segundos."))
        st, inf = leer_estado(), {k: 0 for k in ("subidas", "bajadas", "borradas", "devueltas", "conflictos")}
        nuevas: list[tuple[str, str]] = []
        web = web or Web(donde)
        from . import rumbo
        try:
            _anotar_vistos(st)
            yo = web.pedir("GET", "/api/yo")
            st["estado"], st["codigo"] = str(yo.get("estado") or ""), str(yo.get("codigo") or "")
            if st["estado"] == "aprobado":
                llegaron, sec, todo = _llegaron(web, st)
                nuevas = _elementos(web, st, llegaron, inf)
                m = Mapa(st["base"])
                _juntar(TAREAS, web, st, llegaron, m, inf)
                _juntar(EXAMENES, web, st, llegaron, m, inf)
                st["sec"] = sec
                if todo:
                    st["completa"] = time.time()
                rumbo.traer(web, st)
                rumbo.mandar_apuntes(web, st)
                st["ultima"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
            st["error"] = ""
        except SinRed:
            st["error"] = idioma.t("Sin conexión: se enviará al volver.")
        except Rechazo as ex:
            st["error"] = str(ex)
        _guardar_estado(st)
    _avisar(donde, nuevas, inf)
    if st["error"]:
        return Resultado(False, st["error"], {"informe": inf})
    if st["estado"] != "aprobado":
        return Resultado(False, _falta_aprobar(st), {"codigo": st["codigo"]})
    n = inf["subidas"] + inf["bajadas"] + inf["borradas"]
    return Resultado(True, idioma.n(n, "Aunori web al día: 1 cambio.", "Aunori web al día: {n} cambios.") if n else idioma.t("Aunori web al día."), {"informe": inf})


def _falta_aprobar(st: dict[str, Any]) -> str:
    c = st.get("codigo") or ""
    return idioma.t("Falta aprobar este equipo. Desde otro aparato, en Aunori web: Aparatos y ajustes › Dar acceso, con el código {codigo}.",
                    codigo=f"{c[:3]} {c[3:]}") if c else idioma.t("Este equipo ya no tiene acceso a Aunori web. Conéctalo otra vez.")


def _avisar(donde: str, nuevas: list[tuple[str, str]], inf: dict[str, int]) -> None:
    from .sincronizar import _avisar as avisar
    for nombre, ficha in nuevas[:3]:
        avisar(idioma.t("«{nombre}» ya está en Aunori web", nombre=nombre), idioma.t("Ahí se prepara: temario, plan y materiales."), _de_la_web(donde, ficha, "preparar"))
    if inf["conflictos"]:
        avisar(idioma.t("Cambió en los dos lados"), idioma.t("Quedó lo de Aunori web; lo de aquí está en Ajustes › Cuentas › Conflictos."))


def _anotar_vistos(st: dict[str, Any]) -> bool:
    """Anota cuándo cambió algo aquí: la hora del archivo. Si allá cambió lo mismo después, gana aquello."""
    m, vistos = Mapa(st["base"]), st["vistos"]
    antes, hoy = json.dumps(vistos, sort_keys=True), {}

    def hora(archivo: str) -> str:
        try:
            return min(_ya(), dt.datetime.fromtimestamp((config_dir() / f"{archivo}.json").stat().st_mtime, dt.timezone.utc).isoformat())
        except OSError:
            return _ya()
    for k in (TAREAS, EXAMENES):
        h = hora(k.archivo)
        hoy |= {x["id"]: (k.aqui(x, m), h) for x in datos.cargar(k.archivo)[0][k.lista] if x["id"] in st["base"]}
    aqui, h = {x["id"]: x for x in datos.cargar("elementos")[0]["elementos"]}, hora("elementos")
    hoy |= {f: (_ele_aqui(aqui[b["i"]], b["t"]), h) for f, b in st["base"].items() if b["q"] == "elemento" and b["i"] in aqui}
    for f, (l, h) in hoy.items():
        suyo = {c: v for c, v in l.items() if v != st["base"][f]["l"].get(c)}
        previo = vistos.get(f) or {}
        vistos[f] = {c: previo[c] if c in previo and previo[c][0] == v else [v, h] for c, v in suyo.items()}
        if not vistos[f]:
            del vistos[f]
    return json.dumps(vistos, sort_keys=True) != antes


def mirar() -> None:
    """Lo mismo sin hablar con nadie, para cuando no hay conexión."""
    with compartido.cerrado("enlace.lock", 0) as mia:
        if mia:                                         # si no, hay una vuelta en marcha y ya lo anota ella
            st = leer_estado()
            if _anotar_vistos(st):
                _guardar_estado(st)


# ── En el servicio (sincronizar.py) ──────────────────────────────────────────────────────

class Vigia:
    """Decide cuándo toca una vuelta: algo cambió aquí, la web avisó, o pasó un rato."""

    def __init__(self) -> None:
        self.toca = threading.Event()                   # lo prende quien escucha a la web: despierta al servicio
        self.archivos = threading.Event()               # y este, cuando allá cambió un archivo (carpetas.py)
        self.encargos = threading.Event()               # y este, cuando se encargó o se decidió algo (encargos_web.py)
        self.avisada = False
        self.vistas: tuple[float, ...] = ()             # cómo estaban los archivos al anotarlos
        self.enviadas: tuple[float, ...] = ()           # y al empezar la última vuelta que salió bien
        self.ultima = self.no_antes = self.desde = 0.0
        self.fallos, self.donde = 0, ""
        self.hilo: threading.Thread | None = None

    @staticmethod
    def _marcas() -> tuple[float, ...]:
        def m(n: str) -> float:
            try:
                return (config_dir() / f"{n}.json").stat().st_mtime
            except OSError:
                return 0
        return tuple(m(n) for n in ("tareas", "agenda", "elementos"))

    def paso(self, hay_red: bool, volvio: bool) -> bool:
        """Se llama a cada rato. True si está conectada (entonces conviene mirar más seguido)."""
        donde = direccion()
        if self.toca.is_set():                          # siempre se apaga: si no, el servicio daría vueltas sin descanso
            self.toca.clear()
            self.avisada = True
        if donde != self.donde:
            self.donde, self.vistas, self.enviadas = donde, (), ()
            self.ultima = self.no_antes = 0.0
            self.fallos, self.desde = 0, time.time()
        if not donde:
            return False
        marcas, ahora, pedido = self._marcas(), time.time(), state_dir() / "enlace.ahora"
        if marcas != self.vistas:                       # algo cambió aquí: se anota cuándo, haya red o no
            mirar()
            self.vistas = marcas
        ya = volvio or pedido.exists()
        if hay_red and (ya or ahora >= self.no_antes and (self.avisada or marcas != self.enviadas or ahora - self.ultima >= CADA)):
            pedido.unlink(missing_ok=True)
            self.avisada, self.ultima, self.enviadas = False, ahora, marcas      # lo que cambie durante la vuelta cuenta para la que sigue
            r = vuelta()
            if r.ok:
                self.fallos, self.no_antes = 0, 0.0
                if any(r.datos["informe"].values()):
                    print(r.mensaje, flush=True)
            else:                                       # se intenta otra vez, cada vez con más calma
                self.enviadas = ()
                esperando = leer_estado().get("estado") == "espera"              # a que alguien apruebe este equipo
                self.fallos = 0 if esperando else self.fallos + 1
                self.no_antes = ahora + ((5 if ahora - self.desde < 900 else 60) if esperando else min(CADA, 15 * 2 ** self.fallos))
        if not (self.hilo and self.hilo.is_alive()):
            self.hilo = threading.Thread(target=self._escucha, args=(donde,), daemon=True)
            self.hilo.start()
        return True

    def _escucha(self, donde: str) -> None:
        """La web avisa por aquí cuando algo cambia. Manda una señal cada 20 s: si falta, se vuelve a llamar."""
        pausa = 5.0
        while direccion() == donde:
            try:
                with Web(donde).abierta("GET", "/api/eventos", espera=50) as r:
                    self.no_antes = 0.0                 # contesta: lo que esperaba turno por un fallo va ya
                    self.toca.set()
                    pausa = 5.0
                    while direccion() == donde:
                        linea = r.readline(65536)
                        if not linea:
                            break
                        if linea.startswith(b"data:") and b'"sec"' in linea:
                            self.toca.set()
                        elif linea.startswith(b"data:") and b'"archivos"' in linea:
                            self.archivos.set()
                        elif linea.startswith(b"data:") and b'"encargos"' in linea:
                            self.encargos.set()
                            self.toca.set()
            except (Rechazo, OSError, http.client.HTTPException):
                pass
            time.sleep(pausa)
            pausa = min(120.0, pausa * 2)


# ── Órdenes ──────────────────────────────────────────────────────────────────────────────

def _val_conectar(args: list[str]) -> str:
    d = (args[0] if args else "").strip().lower().split("#")[0].rstrip("/")
    d = d if "://" in d else "https://" + d
    if not DIRECCION.fullmatch(d):
        raise ValueError(idioma.t("Escribe la dirección de tu Aunori web, como la abres en el teléfono: https://…"))
    return d


def _conectar(donde: str) -> None:
    web = Web(donde)
    try:
        yo = web.pedir("GET", "/api/yo")
        if "estado" not in yo or "version" not in yo:
            raise Rechazo(200, "raro", idioma.t("Ahí no contesta Aunori web."))
        if yo["estado"] not in ("aprobado", "espera"):
            yo = web.pedir("POST", "/api/pedir")
    except SinRed:
        raise RuntimeError(idioma.t("No contesta. Revisa la dirección y que este equipo esté en la misma red privada (Tailscale).")) from None
    with compartido.cerrado("enlace.lock", 10):         # una vuelta en marcha termina antes
        otra = direccion() != donde
        if otra:
            _ruta_estado().unlink(missing_ok=True)
        if otra or not (config_dir() / "enlace.json").exists():
            escribir_json(config_dir() / "enlace.json", {"version": 1, "direccion": donde})
        _guardar_estado({**leer_estado(), "estado": str(yo.get("estado") or ""), "codigo": str(yo.get("codigo") or ""), "error": ""})
    from . import cuentas
    cuentas._sincronizar_servicio(True)


def _desconectar(_v: Any) -> None:
    (config_dir() / "enlace.json").unlink(missing_ok=True)
    with compartido.cerrado("enlace.lock", 10):
        _ruta_estado().unlink(missing_ok=True)
        compartido.olvidar_todas("enlace-")
    from . import carpetas, cuentas, rumbo
    rumbo.olvidar()
    with compartido.cerrado("carpetas.lock", 10):
        carpetas._ruta_estado().unlink(missing_ok=True)
        carpetas.olvidar()
    c = cuentas.estado_cuentas()
    cuentas._sincronizar_servicio(bool(c["google"]["conectada"] or c["ical"]))


def _como_quedo(_v: Any) -> str:
    st = leer_estado()
    return idioma.t("listo") if st.get("estado") == "aprobado" else _falta_aprobar(st)


accion(id="enlace.conectar", area="enlace", orden="conectar", resumen="Aunori web", uso="<https://…>", validar=_val_conectar, leer=direccion, aplicar=_conectar,
       verificar=lambda v: direccion() == v, describir=_como_quedo, deshacible=False, persona=True)
accion(id="enlace.desconectar", area="enlace", orden="desconectar", resumen="Aunori web desconectada", uso="", validar=lambda a: "", leer=direccion, aplicar=_desconectar,
       verificar=lambda v: not direccion(), describir=lambda v: "", deshacible=False, persona=True)
accion(id="enlace.abrir", area="enlace", orden="abrir", resumen="Aunori web", uso="[#/lugar]", validar=lambda a: _lugar(a), leer=lambda: None, aplicar=abrir,
       verificar=lambda v: True, describir=lambda v: idioma.t("abierta"), deshacible=False, inocua=True)


def _lugar(args: list[str]) -> str:
    d, r = _exige(), (args[0] if args else "").strip()
    if r and not LUGAR.fullmatch(r):
        raise ValueError(idioma.t("Ese lugar no existe en Aunori web."))
    return f"{d}/{r}" if r else d


def _exige() -> str:
    d = direccion()
    if not d:
        raise ValueError(idioma.t("Aunori web no está conectada: Ajustes › Cuentas."))
    return d


def estado(args: list[str]) -> Resultado:
    from . import carpetas
    donde, st = direccion(), leer_estado()
    d = {"carpetas": {"activas": carpetas.activas(), **carpetas.leer_estado()},
         "direccion": donde, "estado": st.get("estado", "") if donde else "", "codigo": st.get("codigo", ""), "ultima": st.get("ultima", ""), "error": st.get("error", ""),
         "rechazos": st["rechazos"], "enlazadas": len(st["base"]), "por_enviar": len(st["vistos"])}
    if not donde:
        return Resultado(True, idioma.t("Aunori web sin conectar"), d)
    if d["error"]:
        return Resultado(True, d["error"], d)
    if d["estado"] != "aprobado":
        return Resultado(True, _falta_aprobar(st), d)
    if n := len(d["rechazos"]):
        return Resultado(True, idioma.n(n, "Aunori web conectada · 1 cosa no pudo pasar", "Aunori web conectada · {n} cosas no pudieron pasar"), d)
    return Resultado(True, idioma.t("Aunori web conectada · última sincronización {hora}", hora=d["ultima"][11:16]) if d["ultima"] else idioma.t("Aunori web conectada"), d)


def sincronizar_ya(args: list[str]) -> Resultado:
    return vuelta()


def hoy(args: list[str]) -> Resultado:
    """Lo que toca hoy, en una frase por cosa."""
    try:
        d = Web(_exige()).pedir("GET", "/api/hoy")
    except SinRed:
        return Resultado(False, idioma.t("Aunori web no contesta ahora."))
    except Rechazo as ex:
        return Resultado(False, str(ex))
    t, base = d.get("toca") or {}, leer_estado()["base"]

    def nombre(ficha: Any) -> str:
        l = base.get(str(ficha), {}).get("l", {})
        return str(l.get("nombre") or l.get("texto") or l.get("titulo") or "")
    que = str(t.get("nombre") or nombre(t.get("id")))
    de = nombre(t.get("materia"))
    que = f"{que} ({de})" if que and de and de != que else que or de
    if not que:
        return Resultado(True, idioma.t("Nada más por hoy"), d)
    if t.get("tipo") == "clase":
        return Resultado(True, idioma.t("Clase de {nombre}, de {inicio} a {fin}.", nombre=que, inicio=t.get("inicio", ""), fin=t.get("fin", "")), d)
    return Resultado(True, idioma.t("Toca ahora, {minutos} minutos: {titulo}.", minutos=t.get("minutos", 10), titulo=que), d)


lectura(area="enlace", orden="sincronizar", resumen="Sincronizar con Aunori web", mientras="Sincronizando: en un momento está.")
lectura(area="enlace", orden="hoy", resumen="Lo que toca hoy, según Aunori web")
LECTURAS = {"estado": estado, "sincronizar": sincronizar_ya, "hoy": hoy}
