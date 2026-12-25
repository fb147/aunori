# SPDX-License-Identifier: GPL-3.0-or-later
"""Las carpetas de tus proyectos y materias, también en Aunori web (12 §11.1). Apagado de fábrica.

  aunori enlace carpetas <sí|no>                     tener aquí y allá las mismas carpetas
  aunori enlace carpetas-ya                          (lectura) una vuelta ahora
  aunori enlace faltantes <elemento> <quitar|regresar>     lo que falta de golpe en un lado: ¿se quitó o se perdió?

Un proyecto queda igual en los dos lados. De una materia solo sube lo de aquí: lo de allá puede pesar mucho y se queda allá.

Cada vuelta parte de cómo quedó la anterior, aquí («l») y allá («w»), cada uno con su tamaño y su fecha:

- Lo que cambió en un lado pasa al otro, y la versión de antes queda en la papelera de ese lado.
- Lo que cambió en los dos se queda dos veces: lo de aquí conserva su nombre y lo de allá se guarda junto, con la fecha.
- Lo que se quita en un lado va a la papelera del otro. Si falta mucho de golpe no se quita nada: se pregunta.
- Lo oculto (.git, .env), los enlaces y las carpetas de programas (node_modules, venv) no van.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import http.client
import os
import secrets
import stat
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import compartido, datos, enlace, idioma
from .acciones import accion, lectura
from .base import Resultado, avisar, escribir_json, state_dir

PESADAS = {"__pycache__", "node_modules", "site-packages", "venv", "env"}      # las mismas que Aunori web no enseña
A_MEDIAS = (".part", ".crdownload", ".tmp", "~")
PEDAZO, TOPE_COSAS, REPOSO = 8 * 1024 * 1024, 40_000, 4.0
CADA, MIRAR = 900, 45
Foto = dict[str, list[int]]


# ── Lo que se recuerda ───────────────────────────────────────────────────────────────────

def _ruta_estado() -> Path:
    return state_dir() / "carpetas.json"


def leer_estado() -> dict[str, Any]:
    return {"ultima": "", "error": "", "carpetas": {}, **enlace._leer(_ruta_estado())}


def _ruta_base(ficha: str) -> Path:
    return state_dir() / "carpetas" / f"{ficha}.json"


def olvidar() -> None:
    """Como si nunca hubieran estado juntas: a la siguiente se juntan, y nada se quita."""
    for p in (state_dir() / "carpetas").glob("*.json"):
        p.unlink(missing_ok=True)


def activas() -> bool:
    return bool(enlace.direccion()) and enlace._leer(enlace.config_dir() / "enlace.json").get("carpetas") is True


# ── Mirar aquí ───────────────────────────────────────────────────────────────────────────

def _vale(nombre: str) -> bool:
    """Un nombre que también existe allá, igual letra por letra."""
    try:
        largo = len(nombre.encode("utf-8"))
    except UnicodeEncodeError:
        return False
    return (0 < largo <= 230 and nombre == nombre.strip() == unicodedata.normalize("NFC", nombre) and nombre[0] != "." and "\\" not in nombre
            and not any(unicodedata.category(c) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") for c in nombre))


def _ignorable(nombre: str) -> bool:
    return nombre.startswith((".", "~$")) or nombre in PESADAS or nombre.endswith(A_MEDIAS)


def mirar(raiz: Path) -> tuple[Foto, int]:
    """(cada archivo con su tamaño y su fecha, cuántos tienen un nombre que allá no se puede)."""
    from .entornos import _RE_CONTEXTO
    sale: Foto = {}
    raros, cola, disco = 0, [raiz], raiz.stat().st_dev
    while cola:
        aqui = cola.pop()
        with os.scandir(aqui) as it:
            for e in it:
                if _ignorable(e.name) or e.is_symlink():
                    continue
                s = e.stat(follow_symlinks=False)
                carpeta = stat.S_ISDIR(s.st_mode)
                if not (carpeta or stat.S_ISREG(s.st_mode)) or s.st_dev != disco:
                    continue
                if not _vale(e.name):
                    raros += 1
                elif carpeta:
                    cola.append(Path(e.path))
                elif aqui != raiz or s.st_size >= 200 or not _RE_CONTEXTO.match(e.name):       # la biografía sin escribir no cuenta
                    sale[os.path.relpath(e.path, raiz)] = [s.st_size, s.st_mtime_ns]
        if len(sale) > TOPE_COSAS:
            raise ValueError(idioma.t("«{carpeta}» tiene demasiados archivos para copiarla.", carpeta=raiz.name))
    return sale, raros


def _huella(p: Path) -> str:
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _es_llave(p: Path) -> bool:
    """Una llave privada (de SSH, de un certificado) no sale de este equipo."""
    with p.open("rb") as f:
        t = f.read(120)
    return t.startswith(b"-----BEGIN") and b"PRIVATE KEY" in t


def _sin_tapar(de: Path, a: Path) -> None:
    """Le pone su nombre definitivo. Si ya apareció otro que se llama así, no lo toca."""
    try:
        os.link(de, a)
    except FileExistsError:
        raise
    except OSError:                                     # hay discos (FAT) que no saben de enlaces
        if os.path.lexists(a):
            raise FileExistsError(str(a)) from None
        os.rename(de, a)


def _dentro(raiz: Path, rel: str) -> Path:
    """Dónde va aquí algo que se llama así allá. Nunca fuera de su carpeta, ni a través de un enlace."""
    ps = rel.split("/")
    if not all(_vale(x) for x in ps):
        raise ValueError(rel)
    p = raiz
    for x in ps[:-1]:
        p /= x
        if p.is_symlink() or p.exists() and not p.is_dir():
            raise ValueError(rel)
    p /= ps[-1]
    if p.is_symlink() or p.is_dir():
        raise ValueError(rel)
    return p


# ── Decidir ──────────────────────────────────────────────────────────────────────────────

def decidir(base: dict[str, Any], aqui: Foto, alla: Foto, espejo: bool) -> list[tuple[str, str]]:
    """Qué hacer con cada archivo: sube, baja, dos (está en los dos y no se sabe si es el mismo), quita_alla, quita_aqui u olvida."""
    sale = []
    for r in sorted(base.keys() | aqui.keys() | alla.keys()):
        l, w, b = aqui.get(r), alla.get(r), base.get(r)
        if b is None:
            que = "dos" if l and w else "sube" if l else "baja" if espejo else ""
        else:
            cl, cw = l != b["l"], w != b["w"]
            if l and w:
                que = "dos" if cl and cw else "sube" if cl else "baja" if cw else ""
            elif l:
                que = "sube" if cl else "quita_aqui" if espejo else ""          # de una materia: allá lo movieron o lo quitaron, y aquí se queda
            elif w and espejo:
                que = "baja" if cw else "quita_alla"
            else:
                que = "olvida"
        if que:
            sale.append((que, r))
    return sale


def faltan_de_golpe(plan: list[tuple[str, str]], base: dict[str, Any], aqui: Foto, alla: Foto) -> int:
    """Cuántos faltan, si son tantos que quizá se perdieron. Los que solo cambiaron de lugar no cuentan."""
    nuevos = {(q, *(aqui if q == "sube" else alla)[r]) for q, r in plan if q in ("sube", "baja") and r not in base}
    n = sum(1 for q, r in plan if q == "quita_alla" and ("sube", *base[r]["l"]) not in nuevos or q == "quita_aqui" and ("baja", *base[r]["w"]) not in nuevos)
    return n if n > 2 and n == len(base) or n > 10 and n * 3 > len(base) else 0


# ── Hacer ────────────────────────────────────────────────────────────────────────────────

class Cambio(Exception):
    """Cambió mientras se copiaba: se queda para la vuelta que sigue."""


class Vuelta:
    """Una carpeta, de principio a fin. Lo que alcanzó a hacer queda anotado aunque se corte."""

    def __init__(self, web: enlace.Web, ficha: str, raiz: Path, ruta: str, espejo: bool):
        self.web, self.ficha, self.raiz, self.ruta, self.espejo = web, ficha, raiz, ruta, espejo
        d = enlace._leer(_ruta_base(ficha))
        self.base: dict[str, Any] = d.get("base", {}) if d.get("ruta") == ruta and d.get("raiz") == str(raiz) else {}
        self.a_medias: dict[str, Any] = d.get("a_medias", {})
        self.no_caben: dict[str, Any] = d.get("no_caben", {})
        self.inf = {"subidos": 0, "bajados": 0, "quitados": 0, "dobles": 0, "despues": 0, "faltan": 0, "raros": 0, "archivos": 0}
        self._guardado = time.monotonic()

    def guardar(self, ya: bool = True) -> None:
        if ya or time.monotonic() - self._guardado > 5:
            escribir_json(_ruta_base(self.ficha), {"ruta": self.ruta, "raiz": str(self.raiz), "base": self.base, "a_medias": self.a_medias, "no_caben": self.no_caben})
            self._guardado = time.monotonic()

    def alla(self) -> Foto:
        try:
            d = self.web.pedir("GET", "/api/carpeta/todo", ruta=self.ruta)
        except enlace.Rechazo as ex:
            if ex.estado != 404:
                raise
            self.base = {}                              # la carpeta entera ya no está: nada se quita aquí por eso, vuelve a subir
            return {}
        if d.get("mas") or not isinstance(d.get("cosas"), list):
            raise ValueError(idioma.t("«{carpeta}» tiene demasiados archivos para copiarla.", carpeta=self.ruta.rpartition("/")[2]))
        return {r: [t, f] for r, t, f in d["cosas"] if all(_vale(x) and not _ignorable(x) for x in r.split("/"))}

    def todo(self, permiso: str = "") -> dict[str, int]:
        if not self.raiz.is_dir():                      # un disco sin conectar no es una carpeta vacía
            raise ValueError(idioma.t("No encuentro la carpeta {carpeta}.", carpeta=self.raiz))
        aqui, self.inf["raros"] = mirar(self.raiz)
        if not aqui and not self.base and not self.espejo:
            return self.inf
        alla = self.alla()
        plan = decidir(self.base, aqui, alla, self.espejo)
        if n := faltan_de_golpe(plan, self.base, aqui, alla):
            if permiso == "regresar":                   # como si nunca hubieran estado juntos: lo que falta vuelve del otro lado
                for q, r in plan:
                    if q in ("quita_alla", "quita_aqui"):
                        self.base.pop(r)
                plan = decidir(self.base, aqui, alla, self.espejo)
            elif permiso != "quitar":
                self.inf["faltan"] = n
                plan = [x for x in plan if x[0] not in ("quita_alla", "quita_aqui")]
        dos = [r for q, r in plan if q == "dos"]
        suyas = self._huellas([r for r in dos if aqui[r][0] == alla[r][0]])
        vacias: set[str] = set()
        try:
            # primero lo que se agrega y al final lo que se quita: si se corta a la mitad, sobra algo y no falta nada
            for q, r in sorted(plan, key=lambda x: x[0].startswith("quita")):
                l, w = aqui.get(r), alla.get(r)
                try:
                    if q == "dos" and suyas.get(r) and suyas[r] == _huella(self.raiz / r):
                        self.base[r] = {"l": l, "w": w}
                    elif q == "dos":
                        self._doble(r, l, w)
                    elif q == "sube":
                        self._sube(r, l, w)
                    elif q == "baja":
                        self._baja(r, l, w)
                    elif q == "quita_alla":
                        self.web.pedir("POST", "/api/archivo/borrar", {"ruta": f"{self.ruta}/{r}", "era": w})
                        self._quitado(r, vacias)
                    elif q == "quita_aqui":
                        self._a_la_papelera(r, l)
                        self._quitado(r, vacias)
                    elif q == "olvida":
                        self.base.pop(r, None)
                except (Cambio, FileNotFoundError):
                    self.inf["despues"] += 1
                except (ValueError, PermissionError):   # no se arregla solo con esperar
                    self.inf["raros"] += 1
                except enlace.Rechazo as ex:
                    if ex.estado >= 500 or ex.estado in (401, 403, 429):
                        raise
                    if ex.estado in (400, 413) and l:
                        self.no_caben[r] = l
                    self.inf["raros" if ex.estado in (400, 413) else "despues"] += 1
                self.guardar(False)
            self._sin_cascaras(vacias)
        finally:
            self.no_caben = {r: l for r, l in self.no_caben.items() if aqui.get(r) == l}
            self.a_medias = {r: x for r, x in self.a_medias.items() if aqui.get(r) == x["l"]}
            self.inf["archivos"] = len(self.base)
            self.guardar()
        return self.inf

    def _huellas(self, rs: list[str]) -> dict[str, str]:
        sale: dict[str, str] = {}
        while rs:
            d = self.web.pedir("POST", "/api/carpeta/huellas", {"ruta": self.ruta, "cosas": rs[:1000]}).get("huellas")
            if not isinstance(d, dict) or not d:
                break
            sale.update(d)
            rs = [r for r in rs if r not in d]
        return sale

    def _foto(self, r: str) -> list[int] | None:
        try:
            s = (self.raiz / r).stat(follow_symlinks=False)
            return [s.st_size, s.st_mtime_ns]
        except OSError:
            return None

    def _sube(self, r: str, l: list[int], w: list[int] | None) -> None:
        if self.no_caben.get(r) == l or l[0] < 20_000 and _es_llave(self.raiz / r):
            self.inf["raros"] += 1
            return
        if 0 <= time.time() - l[1] / 1e9 < REPOSO:      # quizá se está guardando
            raise Cambio(r)
        donde, _, nombre = r.rpartition("/")
        x = self.a_medias.get(r)
        if not x or x["l"] != l or x["w"] != w:
            x = self.a_medias[r] = {"id": secrets.token_hex(12), "l": l, "w": w}
            self.guardar()
        pide = {"id": x["id"], "nombre": nombre, "ruta": f"{self.ruta}/{donde}" if donde else self.ruta, "crear": True, "exacto": True, "tamano": l[0], "fecha": max(0, l[1])}
        va = self.web.pedir("POST", "/api/subidas", pide | ({"encima": {"tamano": w[0], "fecha": w[1]}} if w else {}))
        try:
            if "ruta" not in va:
                with (self.raiz / r).open("rb") as f:
                    f.seek(va["desde"])
                    while va["desde"] < l[0]:
                        t = f.read(PEDAZO)
                        if not t:
                            raise Cambio(r)
                        va = self.web.mandar("/api/subidas", t, id=x["id"], desde=va["desde"])
                        if f.tell() != va["desde"]:
                            f.seek(va["desde"])
                if self._foto(r) != l:
                    raise Cambio(r)
            d = self.web.pedir("POST", "/api/subidas/terminar", {"id": x["id"]})
        except (Cambio, enlace.Rechazo) as ex:
            if isinstance(ex, Cambio) or ex.estado == 409 and ex.que in ("cambio", "repetido"):
                self.a_medias.pop(r, None)
                with contextlib.suppress(enlace.Rechazo):
                    self.web.pedir("POST", "/api/subidas/cancelar", {"id": x["id"]})
            raise
        self.a_medias.pop(r, None)
        self.base[r] = {"l": l, "w": [d["tamano"], d["fecha"]]}
        self.inf["subidos"] += 1

    def _traer(self, r: str, w: list[int], destino: Path) -> Path:
        """Lo baja junto a donde va, con un nombre oculto: a medias nunca se ve."""
        destino.parent.mkdir(parents=True, exist_ok=True)
        t = destino.parent / f".aunori-{secrets.token_hex(6)}"
        try:
            with self.web.abierta("GET", "/api/archivo", espera=60, estante="mio", ruta=f"{self.ruta}/{r}", bajar=1) as s, t.open("xb") as f:
                while x := s.read(1024 * 1024):
                    f.write(x)
                f.flush()
                os.fsync(f.fileno())
            if t.stat().st_size != w[0]:
                raise Cambio(r)
            os.utime(t, ns=(w[1], w[1]))
            return t
        except BaseException as ex:
            t.unlink(missing_ok=True)
            if isinstance(ex, http.client.HTTPException):
                raise enlace.SinRed(str(ex)) from ex
            raise

    def _baja(self, r: str, l: list[int] | None, w: list[int]) -> None:
        p = _dentro(self.raiz, r)
        t = self._traer(r, w, p)
        try:
            if self._foto(r) != l:                      # lo cambió mientras bajaba
                raise Cambio(r)
            if l:
                self._a_la_papelera(r, l)
            _sin_tapar(t, p)
        except FileExistsError:
            raise Cambio(r) from None
        finally:
            t.unlink(missing_ok=True)
        self.base[r] = {"l": self._foto(r), "w": w}
        self.inf["bajados"] += 1

    def _doble(self, r: str, l: list[int], w: list[int]) -> None:
        """Cambió en los dos lados: aquí se guardan las dos, y de aquí suben las dos."""
        if 0 <= time.time() - l[1] / 1e9 < REPOSO:
            raise Cambio(r)
        p = _dentro(self.raiz, r)
        cuando = dt.datetime.fromtimestamp(w[1] / 1e9).strftime("%Y-%m-%d %H.%M")
        junto = p.with_name(idioma.t("{nombre} (de Aunori web, {fecha})", nombre=p.stem, fecha=cuando) + p.suffix)
        if not junto.exists():
            t = self._traer(r, w, junto)
            try:
                _sin_tapar(t, junto)
            finally:
                t.unlink(missing_ok=True)
        self._sube(r, l, w)
        self.inf["dobles"] += 1

    def _a_la_papelera(self, r: str, l: list[int] | None) -> None:
        from .entornos import _a_papelera, _papelera_propia
        p = _dentro(self.raiz, r)
        if self._foto(r) != l:
            raise Cambio(r)
        if not (_a_papelera(p) or _papelera_propia(p)):
            raise Cambio(r)

    def _quitado(self, r: str, vacias: set[str]) -> None:
        self.base.pop(r, None)
        self.inf["quitados"] += 1
        while r := r.rpartition("/")[0]:
            vacias.add(r)

    def _sin_cascaras(self, vacias: set[str]) -> None:
        """Las carpetas que se quedaron sin nada, de adentro hacia afuera. Si tienen algo, no se dejan."""
        for r in sorted(vacias, key=lambda x: -x.count("/")):
            p = self.raiz / r
            try:
                p.rmdir()
            except OSError:
                if p.exists():
                    continue
            try:
                self.web.pedir("POST", "/api/archivo/borrar", {"ruta": f"{self.ruta}/{r}", "vacia": True})
            except enlace.Rechazo:
                pass


# ── Una vuelta por todas ─────────────────────────────────────────────────────────────────

def _cuales() -> list[tuple[str, str, Path, bool]]:
    """(ficha, nombre, su carpeta aquí, si es un proyecto) de lo que ya está en los dos lados."""
    ele = {x["id"]: x for x in datos.cargar("elementos")[0]["elementos"]}
    casa, sale = Path.home().resolve(), []
    for k, b in enlace.leer_estado()["base"].items():
        x = ele.get(b["i"]) if b["q"] == "elemento" and not b.get("ido") else None
        if x and x.get("carpeta"):
            c = Path(x["carpeta"]).expanduser()
            if c.resolve() != casa and c.resolve() not in casa.parents:         # nunca la carpeta personal entera
                sale.append((k, x["nombre"], c, b["t"] == "proyecto"))
    return sale


def _su_ruta(web: enlace.Web, ficha: str, nombre: str, alla: dict[str, Any]) -> str:
    """La carpeta que tiene allá. Un proyecto que aún no tiene, la recibe."""
    suya = str(alla[ficha].get("carpeta") or "")
    if suya or alla[ficha]["tipo"] != "proyecto":
        return suya
    limpio = " ".join("".join(" " if c in '/\\:*?"<>|' else c for c in unicodedata.normalize("NFC", nombre)).split()).lstrip(". ")[:80].strip() or ficha
    ruta, i, usadas = f"Proyectos/{limpio}", 2, {x.get("carpeta") for x in alla.values()}
    while ruta in usadas:
        ruta, i = f"Proyectos/{limpio} ({i})", i + 1
    r = web.pedir("POST", "/api/cambios", {"cambios": [{"orden": secrets.token_hex(12), "id": ficha, "tipo": "proyecto", "campos": {"carpeta": ruta}}]})
    x = (r.get("resultados") or [{}])[0]
    if not x.get("ok"):
        raise ValueError(str(x.get("mensaje") or "")[:200])
    alla[ficha]["carpeta"] = ruta
    return ruta


def vuelta(web: enlace.Web | None = None, permiso: dict[str, str] | None = None) -> Resultado:
    if not activas():
        return Resultado(False, idioma.t("Las carpetas no se están copiando: Ajustes › Cuentas."))
    with compartido.cerrado("carpetas.lock", 0) as mia:
        if not mia:
            return Resultado(False, idioma.t("Ya se están copiando las carpetas."))
        web, st, total = web or enlace.Web(enlace.direccion()), leer_estado(), {"subidos": 0, "bajados": 0, "quitados": 0, "dobles": 0, "despues": 0}
        error, antes = "", {k: v.get("faltan", 0) for k, v in st["carpetas"].items()}
        try:
            d = web.pedir("GET", "/api/carpetas")
            fichas = d.get("fichas")
            if not isinstance(fichas, dict):
                raise enlace.Rechazo(200, "raro", idioma.t("Ahí no contesta Aunori web."))
            if st.get("epoca") != d.get("epoca"):       # allá se recuperó una copia de antes: lo que falte se perdió, nadie lo quitó
                olvidar()
                st["epoca"] = d.get("epoca")
            cuales = [x for x in _cuales() if x[0] in fichas]
            st["carpetas"] = {k: v for k, v in st["carpetas"].items() if k in {x[0] for x in cuales}}
            for ficha, nombre, raiz, espejo in cuales:
                suyo = {"nombre": nombre, "cuando": st["carpetas"].get(ficha, {}).get("cuando", ""), "archivos": 0, "faltan": 0, "error": ""}
                try:
                    if not espejo and not raiz.is_dir():
                        continue
                    ruta = _su_ruta(web, ficha, nombre, fichas) if raiz.is_dir() else str(fichas[ficha].get("carpeta") or "")
                    if not ruta:
                        continue
                    inf = Vuelta(web, ficha, raiz, ruta, espejo).todo((permiso or {}).get(ficha, ""))
                    for k in total:
                        total[k] += inf[k]
                    suyo.update(archivos=inf["archivos"], faltan=inf["faltan"], raros=inf["raros"], ruta=ruta)
                    if not inf["despues"] and not inf["faltan"]:
                        suyo["cuando"] = enlace._ya()
                except (ValueError, OSError) as ex:
                    if isinstance(ex, enlace.SinRed):
                        raise
                    suyo["error"] = str(ex)[:200]
                if suyo["archivos"] or suyo["faltan"] or suyo["error"]:
                    st["carpetas"][ficha] = suyo
                else:
                    st["carpetas"].pop(ficha, None)
            st["ultima"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
            web.pedir("POST", "/api/carpetas", {"carpetas": {k: {"cuando": v["cuando"], "archivos": v["archivos"], "espera": "faltan" if v["faltan"] else ""}
                                                             for k, v in st["carpetas"].items() if v["cuando"]}})
        except enlace.SinRed:
            error = idioma.t("Sin conexión: se enviará al volver.")
        except enlace.Rechazo as ex:
            error = str(ex)
        st["error"] = error
        if activas():                                   # si se apagó a media vuelta, no vuelve
            escribir_json(_ruta_estado(), st)
    for k, v in st["carpetas"].items():
        if v["faltan"] and not antes.get(k):
            avisar(idioma.t("Faltan {n} archivos en «{nombre}»", n=v["faltan"], nombre=v["nombre"]), idioma.t("No quité nada en el otro lado. Dime si los quitaste o se perdieron: Ajustes › Cuentas."))
    if total["dobles"]:
        avisar(idioma.t("Cambió en los dos lados"), idioma.t("Guardé las dos versiones, una junto a la otra."))
    if error:
        return Resultado(False, error, {"informe": total})
    n = total["subidos"] + total["bajados"] + total["quitados"]
    return Resultado(True, idioma.n(n, "Carpetas al día: 1 archivo.", "Carpetas al día: {n} archivos.") if n else idioma.t("Carpetas al día."), {"informe": total})


# ── En el servicio (sincronizar.py) ──────────────────────────────────────────────────────

class Vigia:
    """Decide cuándo toca. Mirar aquí no cuesta casi nada; hablar con la web, solo si algo cambió en un lado."""

    def __init__(self) -> None:
        self.avisada = threading.Event()                # la web dijo que allá cambió un archivo
        self.hilo: threading.Thread | None = None
        self.firma = ""
        self.mira = self.ultima = self.no_antes = 0.0
        self.fallos = 0

    @staticmethod
    def _firma() -> str:
        h = hashlib.sha1()
        for ficha, _, raiz, _ in _cuales():
            try:
                h.update(repr((ficha, str(raiz), sorted(mirar(raiz)[0].items()))).encode("utf-8", "replace"))
            except (OSError, ValueError):
                h.update(ficha.encode())
        return h.hexdigest()

    def paso(self, hay_red: bool, vuelta_: Callable[[], Resultado] = vuelta) -> None:
        ahora = time.time()
        if not hay_red or ahora < self.no_antes or self.hilo and self.hilo.is_alive() or not activas():
            return
        if not self.avisada.is_set() and ahora < self.mira:
            return

        def f() -> None:
            t = time.monotonic()
            try:
                firma = self._firma()
                self.mira = time.time() + max(MIRAR, 100 * (time.monotonic() - t))      # una carpeta enorme se mira menos seguido
                if firma == self.firma and not self.avisada.is_set() and time.time() - self.ultima < CADA:
                    return
                self.avisada.clear()
                r = vuelta_()
                inf = r.datos.get("informe", {}) if r.datos else {}
                if any(inf.values()):
                    print(r.mensaje, flush=True)
                if r.ok:
                    self.fallos, self.ultima = 0, time.time()
                    self.firma = "" if inf.get("despues") else firma                    # lo que quedó para después se intenta pronto
                    self.no_antes = time.time() + 5                                     # lo que sube uno mismo también avisa: que se junte
                else:
                    self.fallos += 1
                    self.no_antes = time.time() + min(CADA, 15 * 2 ** self.fallos)
            except Exception as ex:  # noqa: BLE001 — el servicio sigue
                self.mira = time.time() + CADA
                print(f"carpetas: {ex}", file=sys.stderr, flush=True)
        self.hilo = threading.Thread(target=f, daemon=True)
        self.hilo.start()


# ── Órdenes ──────────────────────────────────────────────────────────────────────────────

def _poner(si: bool) -> None:
    p = enlace.config_dir() / "enlace.json"
    escribir_json(p, {**enlace._leer(p), "carpetas": si})
    if not si:
        if donde := enlace.direccion():
            with contextlib.suppress(enlace.SinRed, enlace.Rechazo, OSError):
                enlace.Web(donde).pedir("POST", "/api/carpetas", {"carpetas": {}}, espera=3)
        with compartido.cerrado("carpetas.lock", 10):   # lo que ya se copió se queda en los dos lados
            _ruta_estado().unlink(missing_ok=True)
            olvidar()


def _val_si(args: list[str]) -> bool:
    enlace._exige()
    v = {"sí": True, "si": True, "no": False}.get(args[0].lower() if args else "")
    if v is None:
        raise ValueError(idioma.t("Uso: aunori enlace carpetas <sí|no>."))
    return v


accion(id="enlace.carpetas", area="enlace", orden="carpetas", resumen="Carpetas en Aunori web", uso="<sí|no>", validar=_val_si, leer=activas, aplicar=_poner,
       verificar=lambda v: activas() == v, describir=lambda v: idioma.t("activado") if v else idioma.t("desactivado"), persona=True)


def _val_faltantes(args: list[str]) -> tuple[str, str]:
    if len(args) != 2 or args[1] not in ("quitar", "regresar"):
        raise ValueError(idioma.t("Uso: aunori enlace faltantes <elemento> <quitar|regresar>."))
    cs = leer_estado()["carpetas"]
    k = next((k for k, v in cs.items() if v.get("faltan") and args[0].casefold() in (k.casefold(), v["nombre"].casefold())), "")
    if not k:
        raise ValueError(idioma.t("Ahí no falta nada."))
    return k, args[1]


def _faltantes(v: tuple[str, str]) -> None:
    r = vuelta(permiso={v[0]: v[1]})
    if not r.ok:
        raise RuntimeError(r.mensaje)


accion(id="enlace.faltantes", area="enlace", orden="faltantes", resumen="Archivos que faltaban", uso="<elemento> <quitar|regresar>", validar=_val_faltantes, leer=lambda: None,
       aplicar=_faltantes, verificar=lambda v: not leer_estado()["carpetas"].get(v[0], {}).get("faltan"),
       describir=lambda v: idioma.t("a la papelera") if v[1] == "quitar" else idioma.t("de vuelta"), deshacible=False, persona=True)
lectura(area="enlace", orden="carpetas-ya", resumen="Copiar las carpetas ahora", mientras="Copiando: en un momento está.")


def vuelta_ya(args: list[str]) -> Resultado:
    return vuelta()


LECTURAS = {"carpetas-ya": vuelta_ya}
