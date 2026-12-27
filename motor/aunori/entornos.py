# SPDX-License-Identifier: GPL-3.0-or-later
"""Áreas «entorno», «elemento» y «grupo» (06, 07 §1.1).

Datos: ~/.config/aunori/entornos.json y elementos.json. Cada cambio de datos guarda una foto de
los dos archivos: Deshacer vuelve a la foto anterior (07 §2). Al cambiar, Hyprland recibe el mapa
nuevo (siglas, colores y entornos) en datos.lua.

Números que no cambian nunca (06 §3.1): el entorno tiene «numero» (la «e» del mapa) y el elemento
«posicion» (la «p»), los dos asignados al crearse.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shlex
import shutil
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any

from . import agenda, datos, idioma
from .acciones import accion, lectura
from .base import Resultado, abrir, ejecutar, entorno_qt, lanzar, ruta_repo, runtime_dir

# ── Lectura ──────────────────────────────────────────────────────────────────────────────


def modelos() -> dict[str, Any]:
    return json.loads((ruta_repo() / "plantillas" / "modelos.json").read_text(encoding="utf-8"))


def foto() -> dict[str, Any]:
    return {"entornos": datos.cargar("entornos")[0], "elementos": datos.cargar("elementos")[0]}


def _sin_que(v: dict[str, Any]) -> dict[str, Any]:
    return {k: x for k, x in v.items() if not k.startswith("_")}


def entorno(f: dict[str, Any], quien: str) -> dict[str, Any]:
    """Por id, número o nombre (sin importar mayúsculas ni acentos)."""
    q = _plano(quien)
    for e in f["entornos"]["entornos"]:
        if q in (e["id"], str(e["numero"]), _plano(e["nombre"])):
            return e
    raise ValueError(idioma.t("No hay un entorno «{quien}». Hay: {lista}.",
                              quien=quien, lista=", ".join(e["nombre"] for e in f["entornos"]["entornos"])))


def elemento(f: dict[str, Any], quien: str) -> dict[str, Any]:
    """Por su id (lo que manda la interfaz) o por su nombre o sigla; si dos entornos tienen uno que se llama
    igual, el del entorno en el que se está."""
    todos = f["elementos"]["elementos"]
    exacto = next((x for x in todos if x["id"] == quien), None)
    if exacto:
        return exacto
    q = _plano(quien)
    iguales = [x for x in todos if q in (x["id"], _plano(x["nombre"]), _plano(x["sigla"]))]
    if not iguales:
        raise ValueError(idioma.t("No hay un elemento «{quien}».", quien=quien))
    if len(iguales) > 1:
        n = lugar().get("entorno")
        es = {e["id"]: e for e in f["entornos"]["entornos"]}
        iguales.sort(key=lambda x: (es.get(x["entorno"], {}).get("numero") != n, es.get(x["entorno"], {}).get("estado", "activo") != "activo"))
    return iguales[0]


def en_uso(f: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Los elementos de los entornos activos: los de uno en pausa o archivado no tienen clases ni avisos."""
    f = f or foto()
    activos = {e["id"] for e in f["entornos"]["entornos"] if e.get("estado", "activo") == "activo"}
    return [x for x in f["elementos"]["elementos"] if x["entorno"] in activos]


def con_clases(epoca: str, dia: Any) -> bool:
    """En «Vacaciones» no hay clases ni sus avisos, hasta el día en que se vuelve si se dijo (06 §6.3). La interfaz hace lo
    mismo en Semana.descansa."""
    p = (epoca or "").split()
    return p[:1] != ["vacaciones"] or (len(p) > 1 and dia.isoformat() >= p[1])


def de_entorno(f: dict[str, Any], e: dict[str, Any]) -> list[dict[str, Any]]:
    return sorted((x for x in f["elementos"]["elementos"] if x["entorno"] == e["id"]), key=lambda x: (x.get("orden", x["posicion"]), x["posicion"]))


def lugar() -> dict[str, Any]:
    """La pantalla con el foco, según escritorios.json (lo escribe Hyprland)."""
    try:
        d = json.loads((runtime_dir() / "escritorios.json").read_text(encoding="utf-8"))
        ps = d.get("pantallas") or []
        return next((p for p in ps if p.get("foco")), ps[0] if ps else {})
    except (OSError, ValueError):
        return {}


def activo(f: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """El elemento en el que se está (el grupo a la vista en la pantalla con el foco)."""
    f = f or foto()
    p = lugar()
    l = p.get("lugar") or {}
    if l.get("tipo") != "grupo":
        return None
    e = next((e for e in f["entornos"]["entornos"] if e["numero"] == p.get("entorno")), None)
    return next((x for x in f["elementos"]["elementos"]
                 if e and x["entorno"] == e["id"] and x["posicion"] == l.get("posicion")), None)


# ── Utilidades ───────────────────────────────────────────────────────────────────────────

_CIRILICO = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z",
    "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
})


def _plano(s: str) -> str:
    s = str(s).lower().translate(_CIRILICO)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().strip()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _id_libre(nombre: str, usados: set[str]) -> str:
    base = (_plano(nombre) or "x")[:34]
    i, v = 1, base
    while v in usados:
        i += 1
        v = f"{base}-{i}"
    return v


def _sigla(nombre: str, usadas: set[str]) -> str:
    llano = unicodedata.normalize("NFKD", nombre.lower().translate(_CIRILICO)).encode("ascii", "ignore").decode().upper()
    letras = re.sub(r"[^A-Z0-9]", "", llano)
    palabras = [p for p in re.split(r"\s+", llano) if p]
    cand = [letras[:3]]
    if len(palabras) > 1:
        cand.append("".join(p[0] for p in palabras)[:3])
    cand += [letras[:2] + str(i) for i in range(2, 10)]
    return next((c for c in cand if c and c not in usadas), (letras[:1] or "E") + str(len(usadas) + 1))


def _color_libre(usados: list[str]) -> str:
    cs = modelos()["colores"]
    return next((c for c in cs if c not in usados), cs[len(usados) % len(cs)])


def carpeta_base() -> Path:
    """Cada entorno es una carpeta en la raíz de la carpeta personal (~/Escuela/Matemáticas)."""
    return Path.home()


def carpeta_entorno(e: dict[str, Any]) -> Path:
    return carpeta_base() / _nombre_carpeta(e["nombre"])


def _a_papelera(cosa: Path) -> bool:
    if not cosa.exists():
        return True
    return ejecutar(["gio", "trash", "--", str(cosa)], timeout=10).returncode == 0


def _papelera_propia(p: Path) -> bool:
    """Si gio no puede (otro sistema de archivos), la papelera según freedesktop: files/ + info/*.trashinfo."""
    from urllib.parse import quote
    try:
        t = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "Trash"
        (t / "files").mkdir(parents=True, exist_ok=True)
        (t / "info").mkdir(parents=True, exist_ok=True)
        destino = t / "files" / p.name
        n = 1
        while destino.exists() or (t / "info" / (destino.name + ".trashinfo")).exists():
            n += 1
            destino = t / "files" / f"{p.stem} {n}{p.suffix}"
        (t / "info" / (destino.name + ".trashinfo")).write_text(
            f"[Trash Info]\nPath={quote(str(p))}\nDeletionDate={time.strftime('%Y-%m-%dT%H:%M:%S')}\n", encoding="utf-8")
        shutil.move(str(p), destino)
        return True
    except OSError:
        return False


def _de_papelera(p: Path) -> bool:
    """Lo contrario de _a_papelera: trae de vuelta lo último que se borró de ese lugar, si sigue en la papelera."""
    from urllib.parse import unquote
    if os.path.lexists(p):
        return False
    uid = os.getuid()
    cestos = [(Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "Trash", Path("/"))]
    cestos += [(a / c, a) for a in p.parents for c in (f".Trash-{uid}", f".Trash/{uid}")]
    hallados = []
    for cesto, raiz in cestos:
        for info in (cesto / "info").glob("*.trashinfo"):
            try:
                d = dict(l.split("=", 1) for l in info.read_text(encoding="utf-8").splitlines() if "=" in l)
            except (OSError, ValueError):
                continue
            cosa = cesto / "files" / info.name[:-len(".trashinfo")]
            if raiz / unquote(d.get("Path", "")) == p and os.path.lexists(cosa):
                hallados.append((d.get("DeletionDate", ""), cosa, info))
    if not hallados:
        return False
    _, cosa, info = max(hallados, key=lambda x: (x[0], x[1].name))
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        cosa.rename(p)
        info.unlink(missing_ok=True)
    except OSError as ex:
        print(f"papelera: no pude devolver {p}: {ex}", file=sys.stderr, flush=True)
        return False
    return True


def _solo_de_aunori(c: Path) -> bool:
    """Una carpeta en la que ya no queda nada de la persona: vacía, o solo con su biografía sin escribir."""
    try:
        return all(p.name == ".directory" or p.is_file() and _RE_CONTEXTO.match(p.name) and p.stat().st_size < 200 for p in c.iterdir())
    except OSError:
        return False


def _carpetas_a_la_papelera(b: dict[str, Any]) -> None:
    """Antes de guardar: si una no se puede, vuelven las que ya se habían ido y no se borra nada."""
    idas: list[Path] = []
    for c in map(Path, b["carpetas"]):
        if c.exists() and not _a_papelera(c):
            for x in reversed(idas):
                _de_papelera(x)
            raise RuntimeError(idioma.t("no pude mandar {carpeta} a la papelera; no borré nada", carpeta=c))
        idas.append(c)
    suya = Path(b["entorno"]) if b.get("entorno") else None
    if suya and suya.is_dir() and _solo_de_aunori(suya):
        _a_papelera(suya)


def _guardar_borrado(tipo: str, nombre: str, contenido: Any) -> None:
    """Lo borrado va a la papelera del sistema como un .json (06 §6.3: 30 días)."""
    import tempfile
    # junto a la papelera (~/.local/share): /tmp es otro sistema de archivos y gio no mueve entre ellos
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "aunori"
    base.mkdir(parents=True, exist_ok=True)
    d = Path(tempfile.mkdtemp(prefix="borrado-", dir=base))
    p = d / f"Aunori · {tipo} {_nombre_carpeta(nombre)} · {time.strftime('%Y-%m-%d %H.%M')}.json"
    p.write_text(json.dumps(contenido, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ok = _a_papelera(p) or _papelera_propia(p)
    shutil.rmtree(d, ignore_errors=True)
    if not ok:
        raise RuntimeError(idioma.t("no pude guardar lo borrado en la papelera; no borré nada"))


def purgar_papelera(dias: int = 30) -> int:
    """Lo que Aunori mandó a la papelera hace más de 30 días se va del todo (06 §6.3).
    Solo los registros «Aunori · …» que escribe _guardar_borrado; las carpetas las vacía la persona."""
    import datetime as dt
    from .base import xdg_dir
    papelera = xdg_dir("XDG_DATA_HOME", ".local/share") / "Trash"
    limite = dt.datetime.now() - dt.timedelta(days=dias)
    n = 0
    for info in (papelera / "info").glob("Aunori · *.trashinfo"):
        try:
            fecha = next(l.split("=", 1)[1] for l in info.read_text(encoding="utf-8").splitlines()
                         if l.startswith("DeletionDate="))
            if dt.datetime.fromisoformat(fecha) < limite:
                (papelera / "files" / info.name[:-len(".trashinfo")]).unlink(missing_ok=True)
                info.unlink()
                n += 1
        except (OSError, ValueError, StopIteration):
            continue
    return n


# ── Aplicar una foto ─────────────────────────────────────────────────────────────────────

def _reflejar() -> None:
    """Hyprland recibe el mapa nuevo (siglas, colores, entornos)."""
    from . import hypr
    hypr.generar(aplicar=True)


def _mover_carpetas(antes: dict[str, Any], f: dict[str, Any]) -> None:
    """Un entorno o elemento renombrado (o su Deshacer) lleva su carpeta consigo, si la vieja existe y
    la nueva no; nunca mezcla ni pisa."""
    def mover(a: Path, b: Path) -> None:
        if a != b and a.is_dir() and not b.exists():
            try:
                b.parent.mkdir(parents=True, exist_ok=True)
                a.rename(b)
            except OSError as ex:
                print(f"carpetas: no pude mover {a} a {b}: {ex}", file=sys.stderr, flush=True)
    ents = {e["id"]: e for e in antes["entornos"]["entornos"]}
    for e in f["entornos"]["entornos"]:
        if e["id"] in ents and ents[e["id"]]["nombre"] != e["nombre"]:
            mover(carpeta_entorno(ents[e["id"]]), carpeta_entorno(e))
    eles = {x["id"]: x for x in antes["elementos"]["elementos"]}
    for x in f["elementos"]["elementos"]:
        y = eles.get(x["id"])
        if y and y.get("carpeta") and x.get("carpeta") and y["carpeta"] != x["carpeta"]:
            mover(Path(y["carpeta"]).expanduser(), Path(x["carpeta"]).expanduser())


def _poner(v: dict[str, Any]) -> None:
    f = _sin_que(v)
    antes = foto()
    b = v.get("_borrar")   # lo borrado va a la papelera solo al aplicar (no al validar ni al simular), y antes de guardar
    if b:
        _guardar_borrado(b["tipo"], b["nombre"], b["contenido"])
        _carpetas_a_la_papelera(b)
    _mover_carpetas(antes, f)
    _renombrar_contextos(antes, f)
    if f["elementos"] != antes["elementos"]:
        datos.guardar("elementos", f["elementos"])
    if f["entornos"] != antes["entornos"]:
        datos.guardar("entornos", f["entornos"])
    deshaciendo = "_que" not in v         # una foto de antes: lo que vuelve trae su carpeta de la papelera, con lo que tenía
    viejos = {x["id"] for x in antes["entornos"]["entornos"] + antes["elementos"]["elementos"]}
    for e in f["entornos"]["entornos"]:   # un entorno nuevo nace con su carpeta en la raíz
        if e["id"] not in viejos and not (deshaciendo and _de_papelera(carpeta_entorno(e))):
            carpeta_entorno(e).mkdir(parents=True, exist_ok=True)
    for x in f["elementos"]["elementos"]:
        c = Path(x["carpeta"]).expanduser() if x.get("carpeta") else None
        if c and not c.exists():
            if deshaciendo and x["id"] not in viejos:
                _de_papelera(c)
            _preparar_carpeta(x, f)
    _reflejar()
    lugares_sincronizar(f)


def lugares_sincronizar(f: dict[str, Any] | None = None) -> None:
    """Las carpetas de los entornos en Lugares de Dolphin."""
    try:
        from . import lugares
        lugares.sincronizar((f or foto())["entornos"]["entornos"], carpeta_entorno)
    except Exception as ex:  # noqa: BLE001
        print(f"lugares: {ex}", file=sys.stderr, flush=True)


def _igual(v: dict[str, Any]) -> bool:
    return foto() == _sin_que(v)


def _que(v: Any) -> str:
    return (v.get("_que") or idioma.t("como estaba")) if isinstance(v, dict) else str(v)


def _sueltos(f: dict[str, Any]) -> set[str]:
    """Los elementos cuyo entorno no está: siguen guardados, pero nadie los vería (07 §5)."""
    hay = {e["id"] for e in f["entornos"]["entornos"]}
    return {x["id"] for x in f["elementos"]["elementos"] if x["entorno"] not in hay}


def _cambio(id_: str, area: str, orden: str, resumen: str, uso: str, hacer) -> None:
    """Una acción de datos: «hacer(foto, args)» devuelve la foto nueva con «_que»."""
    def validar(args: list[str]) -> dict[str, Any]:
        f = foto()
        nueva = hacer(json.loads(json.dumps(f)), args)
        problemas = datos.validar(nueva["entornos"], datos.esquema("entornos")) + \
            datos.validar(nueva["elementos"], datos.esquema("elementos"))
        if problemas:
            raise ValueError(idioma.t("No quedaría bien guardado: {problemas}.", problemas="; ".join(problemas[:3])))
        return nueva
    accion(id=id_, area=area, orden=orden, resumen=resumen, uso=uso,
           validar=validar, leer=foto, aplicar=_poner, verificar=_igual, describir=_que, entero=True,
           cuadra=lambda queda, hoy: _sueltos(queda) <= _sueltos(hoy))


def _opcion(args: list[str], nombre: str) -> bool:
    if f"--{nombre}" in args:
        args.remove(f"--{nombre}")
        return True
    return False


# ── Entornos ─────────────────────────────────────────────────────────────────────────────

def _crear(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t('Di la plantilla y el nombre: aunori entorno crear escuela "Escuela" [ícono] [color].'))
    ms = modelos()
    plantilla = _plano(args[0]).replace("-", "")
    if plantilla not in ms["plantillas"]:
        raise ValueError(idioma.t("Plantillas: {lista}.", lista=", ".join(ms["plantillas"])))
    m = ms["plantillas"][plantilla]
    nombre = (args[1] if len(args) > 1 else idioma.t(m["nombre"])).strip()
    es = f["entornos"]["entornos"]
    if any(_plano(e["nombre"]) == _plano(nombre) for e in es):
        raise ValueError(idioma.t("Ya hay un entorno «{nombre}». Elige otro nombre.", nombre=nombre))
    numeros = {e["numero"] for e in es}
    n = next(i for i in range(1, 200) if i not in numeros)
    es.append({"id": _id_libre(nombre, {e["id"] for e in es}), "numero": n, "nombre": nombre,
               "icono": args[2] if len(args) > 2 else m["icono"],
               "color": args[3] if len(args) > 3 else m["color"],
               "plantilla": plantilla, "epoca": "", "reglas": dict(m["reglas"]),
               "inicio": list(m["inicio"]), "muelle": datos.con_muelle_base(m["muelle"]), "descartadas": [], "estado": "activo"})
    _sembrar_en(f, es[-1])
    f["_que"] = idioma.t("«{nombre}» creado", nombre=nombre)
    return f


def _sembrar_en(f: dict[str, Any], e: dict[str, Any]) -> int:
    """Los elementos con que nace un entorno según su plantilla, solo si no tiene ninguno."""
    if de_entorno(f, e):
        return 0
    ini = modelos()["plantillas"].get(e.get("plantilla", ""), {}).get("iniciales", [])
    for x in ini:
        nombre_es = x["nombre"]
        nombre = idioma.t(nombre_es)
        sigla = "" if nombre != nombre_es else x.get("sigla", "")
        _nuevo_elemento(f, e, nombre, sigla, x.get("color", ""))
    return len(ini)


def _sembrar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t("Uso: aunori entorno sembrar <entorno|todos> (agrega sus elementos iniciales si no tiene)."))
    es = f["entornos"]["entornos"] if args[0] == "todos" else [entorno(f, args[0])]
    n = sum(_sembrar_en(f, e) for e in es if e.get("estado", "activo") == "activo")
    f["_que"] = idioma.n(n, "1 elemento inicial", "{n} elementos iniciales") if n else idioma.t("ya tenían elementos")
    return f


def singular(varios: str) -> str:
    """«Pacientes» → «paciente», «Habitaciones» → «habitación»: una propuesta, en español y en inglés; la persona la cambia."""
    p = varios.strip()
    b = p.lower()
    if idioma.activo() == "es":
        reglas = ((r"ones$", "ón"), (r"ces$", "z"), (r"(dad|tud)es$", r"\1"), (r"([aeiou])(l|r|n)es$", r"\1\2"), (r"([aeouáéíóú])s$", r"\1"))
    elif idioma.activo() == "en":
        reglas = ((r"([^aeiou])ies$", r"\1y"), (r"(ch|sh|x|ss|z)es$", r"\1"), (r"([^s])s$", r"\1"))
    else:
        reglas = ()
    for viejo, nuevo in reglas:
        if re.search(viejo, b):
            return re.sub(viejo, nuevo, p, flags=re.I)
    return p


def _palabras(args: list[str]) -> dict[str, str] | None:
    """Cómo se llaman los elementos de un entorno (06 §2): «Pacientes», y uno solo, «paciente». «normal», los de su plantilla."""
    varios, uno = (" ".join((args + ["", ""])[i].split()) for i in (0, 1))
    if _plano(varios) in ("", "-", "normal"):
        return None
    if max(len(varios), len(uno)) > 24:
        raise ValueError(idioma.t("Es muy largo: hasta {n} letras.", n=24))
    uno = uno or singular(varios)
    # «Pacientes» y «paciente», como los de fábrica; una sigla («RFC») se queda igual
    return {"varios": varios[:1].upper() + varios[1:], "uno": uno if uno[1:2].isupper() else uno[:1].lower() + uno[1:]}


CAMPOS_ENT = ("nombre", "icono", "color", "elementos", "epoca", "muelle", "inicio", "no_molestar", "perfil", "descartar", "recuperar")


def _editar_ent(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) < 3 or args[1] not in CAMPOS_ENT:
        raise ValueError(idioma.t("Uso: aunori entorno editar <entorno> <{campos}> <valor>.", campos="|".join(CAMPOS_ENT)))
    e = entorno(f, args[0])
    campo, valor = args[1], " ".join(args[2:]).strip()
    if campo in ("muelle", "inicio"):
        lista = e[campo]
        if valor[:1] in "+-" and len(valor) > 1:   # +app agrega · -app quita
            x = valor[1:]
            lista = [a for a in lista if a != x] + ([x] if valor[0] == "+" else [])
        else:
            lista = [x.strip() for x in valor.split(",") if x.strip()]
        e[campo] = lista
    elif campo == "elementos":
        if e.get("plantilla") == "juegos":
            raise ValueError(idioma.t("En un entorno de juegos los elementos son tiendas: su nombre no se cambia."))
        propias = _palabras(args[2:])
        e.pop("palabras", None)
        if propias:
            e["palabras"] = propias
    elif campo == "no_molestar":
        e["reglas"]["no_molestar"] = valor.lower() in ("si", "sí", "on", "true", "yes", "y", "sim", "sì", "да", "д")
    elif campo == "epoca":
        p = valor.split(maxsplit=1)
        if not p or p[0].lower() in ("-", "no", "normal", "clases"):
            e["epoca"] = ""
        elif p[0].lower() not in ("vacaciones", "vacation", "holidays"):
            raise ValueError(idioma.t("La época puede ser «vacaciones», «vacaciones <hasta cuándo>» o «-»."))
        else:
            vuelta = agenda._fecha(p[1]) if len(p) > 1 else ""
            if vuelta and vuelta <= dt.date.today().isoformat():
                raise ValueError(idioma.t("El regreso va después de hoy."))
            e["epoca"] = f"vacaciones {vuelta}".strip()
    elif campo == "perfil":
        e["reglas"]["perfil"] = "" if valor == "ninguno" else valor
    elif campo == "descartar":
        if valor not in e["descartadas"]:
            e["descartadas"].append(valor)
    elif campo == "recuperar":                  # una sugerencia descartada vuelve al Inicio (06 §2.1)
        if valor != "todas" and valor not in e["descartadas"]:
            raise ValueError(idioma.t("Esa sugerencia no está descartada. Descartadas: {lista}.", lista=", ".join(e["descartadas"]) or "—"))
        e["descartadas"] = [] if valor == "todas" else [x for x in e["descartadas"] if x != valor]
    elif campo == "nombre":
        if any(_plano(o["nombre"]) == _plano(valor) and o is not e for o in f["entornos"]["entornos"]):
            raise ValueError(idioma.t("Ya hay un entorno «{nombre}».", nombre=valor))
        viejo = str(carpeta_entorno(e))
        destino = carpeta_base() / _nombre_carpeta(valor)
        if destino.exists() and str(destino) != viejo and Path(viejo).exists():
            # nunca mezclar con una carpeta que ya existe
            raise ValueError(idioma.t("Ya hay una carpeta {destino}: muévela o elige otro nombre.", destino=destino))
        e["nombre"] = valor
        nuevo = str(carpeta_entorno(e))
        for x in de_entorno(f, e):   # sus carpetas viajan con la del entorno
            c = str(Path(x.get("carpeta") or "").expanduser()) if x.get("carpeta") else ""
            if c == viejo or c.startswith(viejo + "/"):
                x["carpeta"] = nuevo + c[len(viejo):]
    else:
        e[campo] = valor
    f["_que"] = idioma.t("«{nombre}»: {campo}", nombre=e["nombre"], campo=idioma.t(campo.replace("_", " ")))
    if campo == "elementos":
        f["_que"] = (idioma.t("«{nombre}»: ahora dice «{palabra}»", nombre=e["nombre"], palabra=e["palabras"]["varios"]) if e.get("palabras")
                     else idioma.t("«{nombre}»: las palabras de siempre", nombre=e["nombre"]))
    if campo == "epoca":
        f["_que"] = (idioma.t("«{nombre}», con clases", nombre=e["nombre"]) if not e["epoca"] else idioma.t("«{nombre}», de vacaciones", nombre=e["nombre"]) if " " not in e["epoca"]
                     else idioma.t("«{nombre}», de vacaciones hasta el {fecha}", nombre=e["nombre"], fecha=idioma.fecha_corta(dt.date.fromisoformat(e["epoca"].split()[1]))))
    return f


def _quedan_activos(f: dict[str, Any], sin: dict[str, Any]) -> None:
    if not any(e["estado"] == "activo" and e is not sin for e in f["entornos"]["entornos"]):
        raise ValueError(idioma.t("Es el único entorno activo: crea o reactiva otro antes."))


def _estado(nuevo: str, texto: str):
    def hacer(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
        if not args:
            raise ValueError(idioma.t("Di qué entorno."))
        e = entorno(f, args[0])
        if nuevo != "activo":
            _quedan_activos(f, e)
        e["estado"] = nuevo
        f["_que"] = idioma.t("«{nombre}» {estado}", nombre=e["nombre"], estado=idioma.t(texto))
        return f
    return hacer


def _borrar_ent(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    carpetas = _opcion(args, "carpetas")
    if not args:
        raise ValueError(idioma.t("Di qué entorno borrar."))
    e = entorno(f, args[0])
    _quedan_activos(f, e)
    suyos = de_entorno(f, e)
    f["entornos"]["entornos"] = [x for x in f["entornos"]["entornos"] if x is not e]
    f["elementos"]["elementos"] = [x for x in f["elementos"]["elementos"] if x["entorno"] != e["id"]]
    if f["entornos"].get("ultimo") == e["id"]:
        f["entornos"]["ultimo"] = next(x["id"] for x in f["entornos"]["entornos"] if x["estado"] == "activo")
    f["_que"] = (idioma.t("«{nombre}» a la papelera con sus carpetas", nombre=e["nombre"]) if carpetas
                 else idioma.t("«{nombre}» a la papelera", nombre=e["nombre"]))
    f["_borrar"] = {"tipo": "entorno", "nombre": e["nombre"], "contenido": {"entorno": e, "elementos": suyos},
                    "carpetas": _borrables(f, suyos) if carpetas else [], "entorno": str(carpeta_entorno(e)) if carpetas else ""}
    return f


# ── Elementos ────────────────────────────────────────────────────────────────────────────

def _ruta_carpeta(valor: str) -> str:
    """Lo que alguien escribe como carpeta: «~/Tesis», «Documentos/Tesis» (desde la carpeta personal) o la ruta entera."""
    valor = valor.strip()
    return str(Path.home() / Path(valor).expanduser()) if valor else ""


def _borrables(f: dict[str, Any], suyos: list[dict[str, Any]]) -> list[str]:
    """Las carpetas de lo que se quita. Nunca la personal ni una que tenga dentro algo que se queda."""
    cs = [Path(x["carpeta"]).expanduser() for x in suyos if x.get("carpeta")]
    quedan = [Path.home()] + [Path(x["carpeta"]).expanduser() for x in f["elementos"]["elementos"] if x.get("carpeta")]
    for c in cs:
        if any(c == q or c in q.parents for q in quedan):
            raise ValueError(idioma.t("No mando {carpeta} a la papelera: dentro hay cosas que no son de ahí. Quítalo sin su carpeta.", carpeta=c))
    return [str(c) for c in cs if not any(o in c.parents for o in cs)]


def _repetido(f: dict[str, Any], x: dict[str, Any]) -> None:
    for o in f["elementos"]["elementos"]:
        if o is not x and o["entorno"] == x["entorno"]:
            if _plano(o["nombre"]) == _plano(x["nombre"]):
                raise ValueError(idioma.t("Ya hay otro «{nombre}» en el mismo entorno.", nombre=o["nombre"]))
            if o["sigla"] == x["sigla"]:
                raise ValueError(idioma.t("La sigla {sigla} ya la usa «{nombre}».", sigla=o["sigla"], nombre=o["nombre"]))


def _agregar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) < 2:
        raise ValueError(idioma.t('Uso: aunori elemento agregar <entorno> "<nombre>" [sigla] [color] [carpeta].'))
    e = entorno(f, args[0])
    nombre = args[1].strip()
    _nuevo_elemento(f, e, nombre, args[2] if len(args) > 2 else "", args[3] if len(args) > 3 else "",
                    args[4] if len(args) > 4 else "")
    f["_que"] = idioma.t("«{nombre}» en {entorno}", nombre=nombre, entorno=e["nombre"])
    return f


def _nuevo_elemento(f: dict[str, Any], e: dict[str, Any], nombre: str, sigla: str = "", color: str = "",
                    carpeta: str = "") -> dict[str, Any]:
    suyos = de_entorno(f, e)
    if any(_plano(x["nombre"]) == _plano(nombre) for x in suyos):
        raise ValueError(idioma.t("«{entorno}» ya tiene «{nombre}».", entorno=e["nombre"], nombre=nombre))
    pos = next(i for i in range(1, 98) if i not in {x["posicion"] for x in suyos})
    siglas = {x["sigla"] for x in suyos}
    sigla = sigla.upper() if sigla and sigla.upper() not in siglas else _sigla(nombre, siglas)
    color = color or _color_libre([x["color"] for x in suyos])
    carpeta = _ruta_carpeta(carpeta) or str(carpeta_entorno(e) / _nombre_carpeta(nombre))
    todos = f["elementos"]["elementos"]
    x = {"id": _id_libre(nombre, {x["id"] for x in todos}), "entorno": e["id"], "nombre": nombre,
         "sigla": sigla, "color": color, "posicion": pos, "carpeta": carpeta,
         "apps": [], "arranque": [], "horario": []}
    todos.append(x)
    return x


CAMPOS_ELE = ("nombre", "sigla", "color", "carpeta", "apps")


def _editar_ele(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) < 3 or args[1] not in CAMPOS_ELE:
        raise ValueError(idioma.t("Uso: aunori elemento editar <elemento> <{campos}> <valor>.", campos="|".join(CAMPOS_ELE)))
    x = elemento(f, args[0])
    campo, valor = args[1], " ".join(args[2:]).strip()
    if campo == "apps":
        x["apps"] = [a.strip() for a in valor.split(",") if a.strip()]
    elif campo == "sigla":
        x["sigla"] = valor.upper()
    elif campo == "nombre":
        e = next((e for e in f["entornos"]["entornos"] if e["id"] == x["entorno"]), None)
        # si su carpeta era la de fábrica (~/Escuela/Matemáticas), se renombra con él
        if e and str(Path(x.get("carpeta") or "").expanduser()) == str(carpeta_entorno(e) / _nombre_carpeta(x["nombre"])):
            destino = carpeta_entorno(e) / _nombre_carpeta(valor)
            if destino.exists() and Path(x["carpeta"]).expanduser().exists():
                raise ValueError(idioma.t("Ya hay una carpeta {destino}: muévela o elige otro nombre.", destino=destino))
            x["carpeta"] = str(destino)
        x["nombre"] = valor
    elif campo == "carpeta":
        x["carpeta"] = _ruta_carpeta(valor)
    else:
        x[campo] = valor
    if campo in ("nombre", "sigla"):
        _repetido(f, x)
    f["_que"] = idioma.t("«{nombre}»: {campo}", nombre=x["nombre"], campo=idioma.t(campo))
    return f


def _arranque(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t('Uso: aunori elemento arranque <elemento> "orden 1; orden 2" (vacío: sin arranque).'))
    x = elemento(f, args[0])
    x["arranque"] = [c.strip() for c in " ".join(args[1:]).split(";") if c.strip()]
    f["_que"] = idioma.n(len(x["arranque"]), "«{nombre}» abre 1 app al entrar",
                         "«{nombre}» abre {n} apps al entrar", nombre=x["nombre"])
    return f


def _calificar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    """Una calificación de un elemento (examen, tarea, parcial): el Inicio del elemento saca el promedio."""
    if len(args) < 3:
        raise ValueError(idioma.t('Uso: aunori elemento calificar <elemento> "<nombre>" <valor 0–10> [AAAA-MM-DD].'))
    x = elemento(f, args[0])
    try:
        valor = float(args[2].replace(",", "."))
    except ValueError:
        raise ValueError(idioma.t("«{valor}» no es una calificación. Escribe un número, por ejemplo 8.5.", valor=args[2])) from None
    if not 0 <= valor <= 100:
        raise ValueError(idioma.t("La calificación va de 0 a 10 (o de 0 a 100)."))
    nombre = args[1].strip()[:60] or idioma.t("Calificación")
    try:
        fecha = dt.date.fromisoformat(args[3]).isoformat() if len(args) > 3 and args[3] else time.strftime("%Y-%m-%d")
    except ValueError:
        raise ValueError(idioma.t("La fecha va como AAAA-MM-DD.")) from None
    cal = x.setdefault("calificaciones", [])
    cal.append({"id": f"c{len(cal) + 1}-{int(time.time()) % 100000}", "nombre": nombre, "valor": valor,
                "fecha": fecha})
    f["_que"] = f"«{x['nombre']}»: {nombre} {valor:g}"
    return f


def _descalificar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) < 2:
        raise ValueError(idioma.t("Uso: aunori elemento descalificar <elemento> <id>."))
    x = elemento(f, args[0])
    antes = len(x.get("calificaciones") or [])
    x["calificaciones"] = [c for c in x.get("calificaciones") or [] if c["id"] != args[1]]
    if len(x["calificaciones"]) == antes:
        raise ValueError(idioma.t("«{nombre}» no tiene esa calificación.", nombre=x["nombre"]))
    f["_que"] = idioma.t("«{nombre}»: calificación quitada", nombre=x["nombre"])
    return f


DIAS = {
    "seg": 1, "ter": 2, "qua": 3, "qui": 4, "sex": 5,
    "mer": 3, "gio": 4, "ven": 5,
    "пн": 1, "пон": 1, "вт": 2, "вто": 2, "ср": 3, "сре": 3,
    "чт": 4, "чет": 4, "пт": 5, "пят": 5, "сб": 6, "суб": 6, "вс": 7, "вос": 7,
}


def _horario(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t('Uso: aunori elemento horario <elemento> "lun 08:00-09:30, mie 08:00-09:30".'))
    x = elemento(f, args[0])
    h = []
    for parte in " ".join(args[1:]).split(","):
        m = re.fullmatch(r"\s*(\w+)\.?\s+([\d:.apmh ]+?)\s*(?:-|–)\s*([\d:.apmh ]+?)\s*", _plano_dia(parte))
        if not parte.strip():
            continue
        dia_num = (agenda.dia_de(m[1]) or DIAS.get(m[1]) or DIAS.get(m[1][:3])) if m else None
        if not m or not dia_num:
            raise ValueError(idioma.t("No entendí «{parte}». Escribe como «lun 08:00-09:30».", parte=parte.strip()))
        c = {"dia": dia_num, "inicio": agenda._hora(m[2]), "fin": agenda._hora(m[3])}
        if c["fin"] <= c["inicio"]:
            raise ValueError(idioma.t("La hora de fin va después de la de inicio."))
        if c not in h:
            h.append(c)
    x["horario"] = sorted(h, key=lambda c: (c["dia"], c["inicio"]))
    f["_que"] = idioma.n(len(h), "«{nombre}» con 1 clase por semana",
                         "«{nombre}» con {n} clases por semana", nombre=x["nombre"])
    return f


def _plano_dia(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if unicodedata.category(c) != "Mn").lower()


def _quitar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    carpeta = _opcion(args, "carpeta")
    if not args:
        raise ValueError(idioma.t("Di qué elemento quitar."))
    x = elemento(f, args[0])
    f["elementos"]["elementos"] = [y for y in f["elementos"]["elementos"] if y is not x]
    f["_que"] = (idioma.t("«{nombre}» a la papelera con su carpeta", nombre=x["nombre"]) if carpeta
                 else idioma.t("«{nombre}» a la papelera", nombre=x["nombre"]))
    f["_borrar"] = {"tipo": "elemento", "nombre": x["nombre"], "contenido": x,
                    "carpetas": _borrables(f, [x]) if carpeta else []}
    return f


def _preparar_carpeta(x: dict[str, Any], f: dict[str, Any]) -> None:
    """Carpeta del elemento con sus subcarpetas y su biografía, «CONTEXTO <nombre>.md» (06 §1, 13 §8)."""
    if not x.get("carpeta"):
        return
    c = Path(x["carpeta"]).expanduser()
    e = next((e for e in f["entornos"]["entornos"] if e["id"] == x["entorno"]), {})
    subs = modelos()["plantillas"].get(e.get("plantilla", ""), {}).get("carpetas", [])
    for s in subs:
        (c / idioma.t(s)).mkdir(parents=True, exist_ok=True)
    c.mkdir(parents=True, exist_ok=True)
    ctx = ruta_contexto(c, x["nombre"])
    if not ctx.exists():
        ctx.write_text(f"# {x['nombre']}\n\n"
                       + idioma.t("Notas de {nombre} ({entorno}).", nombre=x["nombre"], entorno=e.get("nombre", "")) + "\n",
                       encoding="utf-8")


_cambio("entorno.crear", "entorno", "crear", "Entorno nuevo", "<plantilla> [\"nombre\"] [ícono] [color]", _crear)
_cambio("entorno.editar", "entorno", "editar", "Entorno editado", f"<entorno> <{'|'.join(CAMPOS_ENT)}> <valor>", _editar_ent)
_cambio("entorno.pausar", "entorno", "pausar", "Entorno en pausa", "<entorno>", _estado("pausado", "en pausa"))
_cambio("entorno.desarchivar", "entorno", "desarchivar", "Entorno activo", "<entorno>", _estado("activo", "activo otra vez"))
_cambio("entorno.archivar", "entorno", "archivar", "Entorno archivado", "<entorno>", _estado("archivado", "archivado"))
_cambio("entorno.borrar", "entorno", "borrar", "Entorno borrado", "<entorno> [--carpetas]", _borrar_ent)
_cambio("entorno.sembrar", "entorno", "sembrar", "Elementos iniciales", "<entorno|todos>", _sembrar)
_cambio("elemento.calificar", "elemento", "calificar", "Calificación", '<elemento> "nombre" <valor> [fecha]', _calificar)
_cambio("elemento.descalificar", "elemento", "descalificar", "Calificación quitada", "<elemento> <id>", _descalificar)
_cambio("elemento.agregar", "elemento", "agregar", "Elemento nuevo", "<entorno> \"nombre\" [sigla] [color] [carpeta]", _agregar)
_cambio("elemento.editar", "elemento", "editar", "Elemento editado", f"<elemento> <{'|'.join(CAMPOS_ELE)}> <valor>", _editar_ele)
_cambio("elemento.arranque", "elemento", "arranque", "Arranque del elemento", "<elemento> \"orden; orden\"", _arranque)
_cambio("elemento.horario", "elemento", "horario", "Horario del elemento", "<elemento> \"lun 08:00-09:30, …\"", _horario)
def _ordenar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    """El orden de la barra lateral (09 §3.2): «orden» aparte de «posicion», que fija los escritorios."""
    if len(args) != 2:
        raise ValueError(idioma.t("Uso: aunori elemento ordenar <entorno> id,id,…."))
    e = entorno(f, args[0])
    ids = [x.strip() for x in args[1].split(",") if x.strip()]
    suyos = {x["id"]: x for x in f["elementos"]["elementos"] if x["entorno"] == e["id"]}
    if sorted(ids) != sorted(suyos):
        raise ValueError(idioma.n(len(suyos), "La lista debe tener el elemento de {entorno}, una vez.",
                                  "La lista debe tener los {n} elementos de {entorno}, cada uno una vez.",
                                  entorno=e["nombre"]))
    for i, k in enumerate(ids):
        suyos[k]["orden"] = i + 1
    f["_que"] = idioma.t("orden de {entorno}", entorno=e["nombre"])
    return f


WIDGETS = ("sugerencias", "proxima-clase", "hoy", "pendientes", "proyectos", "agenda", "seguir-viendo", "seguir-jugando", "biblioteca",
           "elementos", "colecciones", "clima", "notas", "sistema", "examenes", "entregas", "promedios", "misiones",
           "mes", "recientes", "sonando", "concentracion")


def _widget(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    """Widgets de Inicio (09 §2.4): agregar · quitar · tamaño · mover, por entorno."""
    uso = idioma.t("Uso: aunori entorno widget <entorno> <agregar|quitar|tamaño|mover> <widget> [p|m|g|auto · antes|despues].")
    if len(args) < 3:
        raise ValueError(uso)
    e = entorno(f, args[0])
    orden, w = args[1], args[2]
    lista = list(e.get("inicio") or [])
    tipos = [x.split(":")[0] for x in lista]
    if orden == "agregar":
        if w not in WIDGETS:
            raise ValueError(idioma.t("Widgets: {lista}.", lista=", ".join(WIDGETS)))
        if w in tipos:
            raise ValueError(idioma.t("«{widget}» ya está en Inicio.", widget=w))
        if len(lista) >= 12:
            raise ValueError(idioma.t("Inicio ya tiene 12 widgets: quita uno para agregar otro."))
        lista.append(w)
    elif w not in tipos:
        raise ValueError(idioma.t("«{widget}» no está en Inicio de {entorno}.", widget=w, entorno=e["nombre"]))
    else:
        i = tipos.index(w)
        if orden == "quitar":
            lista.pop(i)
        elif orden in ("tamaño", "tamano"):
            t = args[3] if len(args) > 3 else "auto"
            if t not in ("p", "m", "g", "auto"):
                raise ValueError(idioma.t("Tamaños: p, m, g o auto."))
            lista[i] = w if t == "auto" else f"{w}:{t}"
        elif orden == "mover":
            d = -1 if (args[3] if len(args) > 3 else "") == "antes" else 1
            j = i + d
            if not 0 <= j < len(lista):
                raise ValueError(idioma.t("Ya está en la orilla."))
            lista[i], lista[j] = lista[j], lista[i]
        else:
            raise ValueError(uso)
    e["inicio"] = lista
    nombres = {"agregar": "agregado", "quitar": "quitado", "tamaño": "con otro tamaño", "tamano": "con otro tamaño", "mover": "movido"}
    f["_que"] = idioma.t("widget {widget} {accion}", widget=w, accion=idioma.t(nombres.get(orden, "")))
    return f


_cambio("elemento.ordenar", "elemento", "ordenar", "Barra lateral ordenada", "<entorno> id,id,…", _ordenar)
_cambio("entorno.widget", "entorno", "widget", "Inicio", "<entorno> <agregar|quitar|tamaño|mover> <widget> [p|m|g|auto · antes|despues]", _widget)
_cambio("elemento.quitar", "elemento", "quitar", "Elemento quitado", "<elemento> [--carpeta]", _quitar)


# ── Navegación: Hyprland hace el cambio; el motor elige y comprueba ──────────────────────

def _hypr(lua: str) -> None:
    r = ejecutar(["hyprctl", "eval", lua], timeout=3)
    if r.returncode != 0 or "error" in (r.stdout or "").lower():
        raise ValueError(idioma.t("Hyprland no respondió. ¿Está abierta la sesión de Aunori?"))


def _esperar(cond, segundos: float = 1.5) -> bool:
    fin = time.monotonic() + segundos
    while time.monotonic() < fin:
        if cond():
            return True
        time.sleep(0.06)
    return cond()


def _entorno_actual() -> Any:
    return lugar().get("entorno")


def _validar_entrar(args: list[str]) -> int:
    if not args:
        raise ValueError(idioma.t("Di a qué entorno entrar."))
    e = entorno(foto(), " ".join(args))
    _exigir_activo(e)
    return e["numero"]


def _exigir_activo(e: dict[str, Any]) -> None:
    if e["estado"] != "activo":
        raise ValueError(idioma.t("«{nombre}» está {estado}. Reactívalo antes en Ajustes › Entornos.",
                                  nombre=e["nombre"], estado=idioma.t(e["estado"])))


def _entrar(n: int) -> None:
    _hypr(f"AUNORI.escritorios.entorno_cambiar({int(n)})")
    f = foto()
    e = next((e for e in f["entornos"]["entornos"] if e["numero"] == n), None)
    if e and f["entornos"].get("ultimo") != e["id"]:
        f["entornos"]["ultimo"] = e["id"]
        datos.guardar("entornos", f["entornos"])


def _nombre_ent(n: Any) -> str:
    e = next((e for e in foto()["entornos"]["entornos"] if e["numero"] == n), None)
    return e["nombre"] if e else str(n)


accion(id="entorno.entrar", area="entorno", orden="entrar", resumen="Entorno", uso="<entorno>",
       validar=_validar_entrar, leer=_entorno_actual, aplicar=_entrar,
       verificar=lambda n: _esperar(lambda: _entorno_actual() == n), describir=_nombre_ent)


def _otro_lugar(f: dict[str, Any], quien: str) -> dict[str, Any]:
    """«grupo ir» también entiende Libre, un entorno y un nombre mal oído (13 §5.6)."""
    from .abrir import resolver_lugar
    q = _plano(quien)
    e = next((e for e in f["entornos"]["entornos"] if q == _plano(e["nombre"]) and e["estado"] == "activo"), None)
    if e:
        return {"tipo": "entorno", "e": e["numero"], "nombre": e["nombre"]}
    v = resolver_lugar(quien)
    if v is None:
        raise ValueError(idioma.t("Ya estás aquí."))
    return v if v["tipo"] == "libre" else _validar_ir([v["id"]])


def _validar_ir(args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError(idioma.t("Di a qué elemento ir."))
    f = foto()
    try:
        x = elemento(f, " ".join(args))
    except ValueError:
        return _otro_lugar(f, " ".join(args))
    e = next(e for e in f["entornos"]["entornos"] if e["id"] == x["entorno"])
    _exigir_activo(e)
    v = {"e": e["numero"], "p": x["posicion"], "sigla": x["sigla"], "nombre": x["nombre"],
         "arranque": x.get("arranque") or [], "carpeta": x.get("carpeta", "")}
    if e.get("plantilla") == "juegos":   # una tienda: entrar abre su lanzador, o lo trae si ya está abierto
        from .juegos import de_elemento
        t = de_elemento(x)
        if t and not t["instalada"]:
            raise ValueError(idioma.t("{tienda} no está instalada: instálala desde su tarjeta o el widget Biblioteca.",
                                      tienda=t["nombre"]))
        if t:
            v["tienda"] = {"lanzar": t["lanzar"], "clase": t["clase"]}
    return v


def _ventana_de(clase: str) -> str:
    """La dirección de una ventana abierta cuya clase coincide, o ""."""
    r = ejecutar(["hyprctl", "clients", "-j"], timeout=3)
    try:
        return next((c["address"] for c in json.loads(r.stdout or "[]") if re.match(clase, c.get("class") or "")), "")
    except ValueError:
        return ""


def _lugar_corto() -> dict[str, Any]:
    p = lugar()
    l = p.get("lugar") or {}
    return {"e": p.get("entorno"), "tipo": l.get("tipo"), "p": l.get("posicion"), "n": l.get("escritorio")}


def _ir(v: dict[str, Any]) -> None:
    if "tipo" in v:   # Deshacer: volver al lugar anterior
        if v.get("tipo") == "grupo":
            _hypr(f"AUNORI.escritorios.abrir_grupo({int(v['e'])}, {int(v['p'])})")
        elif v.get("tipo") == "libre":
            _hypr("AUNORI.escritorios.ir_libre()")
        elif v.get("tipo") == "entorno":
            _hypr(f"AUNORI.escritorios.entorno_cambiar({int(v['e'])})")
        elif v.get("e"):
            _hypr(f"AUNORI.escritorios.entorno_cambiar({int(v['e'])}); AUNORI.escritorios.inicio()")
        return
    if v.get("carpeta"):
        Path(v["carpeta"]).expanduser().mkdir(parents=True, exist_ok=True)
    t = v.get("tienda")
    if t:
        d = _ventana_de(t["clase"])
        if d:   # el lanzador ya está abierto: a él
            _hypr(f'hl.dispatch(hl.dsp.focus({{ window = "address:{d}" }}))')
            return
        orden = json.dumps(t["lanzar"], ensure_ascii=False)
        _hypr(f"local E = AUNORI.escritorios; local a = E.aqui(); local abierto = a and #E.escritorios(a.k, {int(v['e'])}, {int(v['p'])}) > 0; "
              f"E.abrir_grupo({int(v['e'])}, {int(v['p'])}, {json.dumps(v['sigla'], ensure_ascii=False)}, {{{orden}}}); "
              f"if abierto then hl.exec_cmd({orden}) end")
        return
    cmds = ", ".join(json.dumps(c.replace("{carpeta}", shlex.quote(v.get("carpeta", ""))), ensure_ascii=False) for c in v["arranque"])
    _hypr(f"AUNORI.escritorios.abrir_grupo({int(v['e'])}, {int(v['p'])}, {json.dumps(v["sigla"], ensure_ascii=False)}, {{{cmds}}})")


def _llegue(v: dict[str, Any]) -> bool:
    if v.get("tienda"):   # puede haber ido a la ventana del lanzador, esté donde esté
        return True
    if v.get("tipo") == "libre":
        return _esperar(lambda: _lugar_corto()["tipo"] == "libre")
    if "tipo" in v:
        return _esperar(lambda: _lugar_corto()["e"] == v.get("e"))
    return _esperar(lambda: (lambda l: l["tipo"] == "grupo" and l["e"] == v["e"] and l["p"] == v["p"])(_lugar_corto()))


accion(id="grupo.ir", area="grupo", orden="ir", resumen="Ir a", uso="<elemento|entorno|Libre>",
       validar=_validar_ir, leer=_lugar_corto, aplicar=_ir, verificar=_llegue,
       describir=lambda v: v.get("nombre") or (idioma.t("Inicio") if v.get("tipo") == "inicio" else idioma.t("el lugar anterior")))


def _rol(nombre: str, fabrica: str) -> str:
    """La app de un rol (archivos, navegador) tal como la tiene el usuario; si no, la de fábrica."""
    from .atajos import exportados
    a = next((a for a in exportados() if a.get("id") == f"rol-{nombre}"), None)
    return (a.get("app") or "").strip() if a and a.get("activo", True) and a.get("app") else fabrica


def arranque_al_empezar(x: dict[str, Any], plantilla: str) -> list[str]:
    """Lo que abre un elemento cuando se empieza el día en él (el selector «¿Qué haremos hoy?», 05 §19):
    su arranque si lo tiene; si no, sus apps; si no, su carpeta y el navegador. En Juegos, nada:
    la tienda abre su lanzador (lo hace «grupo ir»)."""
    if plantilla == "juegos":
        return []
    if x.get("arranque"):
        return list(x["arranque"])
    if x.get("apps"):
        return [str(a) for a in x["apps"] if str(a).strip()]
    cmds = []
    if x.get("carpeta"):
        arch = _rol("archivos", "dolphin")
        base = Path(arch.split()[0]).name if arch.split() else ""
        cmds.append(f"{arch} --new-window {{carpeta}}" if base == "dolphin" else f"{arch} {{carpeta}}")
    nav = _rol("navegador", "")
    if nav:
        cmds.append(nav)
    return cmds


def _validar_empezar(args: list[str]) -> dict[str, Any]:
    v = _validar_ir(args)
    if not v.get("tienda"):
        f = foto()
        x = elemento(f, " ".join(args))
        e = next(e for e in f["entornos"]["entornos"] if e["id"] == x["entorno"])
        v["arranque"] = arranque_al_empezar(x, e.get("plantilla", ""))
        if v.get("carpeta"):
            v["carpeta"] = str(Path(v["carpeta"]).expanduser())
    return v


accion(id="grupo.empezar", area="grupo", orden="empezar", resumen="Grupo", uso="<elemento>",
       validar=_validar_empezar, leer=_lugar_corto, aplicar=_ir, verificar=_llegue,
       describir=lambda v: v.get("nombre") or (idioma.t("Inicio") if v.get("tipo") == "inicio" else idioma.t("el lugar anterior")))


def _validar_cerrar(args: list[str]) -> dict[str, Any]:
    f = foto()
    x = elemento(f, " ".join(args)) if args else activo(f)
    if not x:
        raise ValueError(idioma.t("Di qué grupo cerrar, o hazlo desde dentro de él."))
    e = next(e for e in f["entornos"]["entornos"] if e["id"] == x["entorno"])
    return {"e": e["numero"], "p": x["posicion"], "nombre": x["nombre"]}


def _abiertos() -> list[tuple[Any, Any]]:
    try:
        d = json.loads((runtime_dir() / "escritorios.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [(p.get("entorno"), g.get("posicion")) for p in d.get("pantallas", []) for g in p.get("grupos", [])]


accion(id="grupo.cerrar", area="grupo", orden="cerrar", resumen="Grupo cerrado", uso="[elemento]",
       validar=_validar_cerrar, leer=lambda: None,
       aplicar=lambda v: _hypr(f"AUNORI.escritorios.cerrar_grupo({int(v['e'])}, {int(v['p'])})"),
       verificar=lambda v: _esperar(lambda: (v["e"], v["p"]) not in _abiertos(), 4), deshacible=False,
       inocua=True, pedir=True, describir=lambda v: v["nombre"], nota="cierra sus ventanas; sin decir cuál, donde está")


def _sin_args(args: list[str]) -> bool:
    if args:
        raise ValueError(idioma.t("Esta orden no lleva argumentos."))
    return True


accion(id="entorno.inicio", area="entorno", orden="inicio", resumen="Inicio", uso="",
       validar=_sin_args, leer=_lugar_corto, aplicar=lambda v: _hypr("AUNORI.escritorios.inicio()") if v is True else _ir(v),
       verificar=lambda v: _esperar(lambda: _lugar_corto()["tipo"] == "inicio") if v is True else _llegue(v),
       describir=lambda v: idioma.t("Inicio") if v is True else idioma.t("el lugar anterior"))


def _validar_n(args: list[str]) -> int:
    if len(args) != 1 or not args[0].isdigit() or not 1 <= int(args[0]) <= 9:
        raise ValueError(idioma.t("Di un escritorio del 1 al 9."))
    return int(args[0])


accion(id="grupo.nuevo", area="grupo", orden="nuevo", resumen="Escritorio nuevo", uso="",
       validar=_sin_args, leer=lambda: None, aplicar=lambda v: _hypr("AUNORI.escritorios.nuevo()"),
       verificar=lambda v: True, deshacible=False, inocua=True, describir=lambda v: idioma.t("al final del grupo"))
accion(id="grupo.mover", area="grupo", orden="mover", resumen="Ventana llevada", uso="<1–9>",
       validar=_validar_n, leer=lambda: None, aplicar=lambda n: _hypr(f"AUNORI.escritorios.mover({n}, true)"),
       verificar=lambda n: True, deshacible=False, inocua=True, describir=lambda n: idioma.t("al escritorio {n}", n=n))


# ── Lecturas (no cambian nada que haya que deshacer) ─────────────────────────────────────

def _nombre_carpeta(nombre: str) -> str:
    """Un nombre de entorno o elemento como nombre de carpeta: sin «/», sin «..» y sin punto al inicio."""
    n = re.sub(r"[/\\\x00]", "-", nombre).strip().lstrip(".").strip()
    return n or "elemento"


# ── La biografía de cada lugar: «CONTEXTO <nombre>.md» (13 §8) ─────────────────────────────

CONTEXTO_VIEJO = "CONTEXTO.md"
_RE_CONTEXTO = re.compile(r"^CONTEXTO( .+)?\.md$")


def nombre_contexto(nombre: str) -> str:
    """El archivo de la biografía de un lugar, armado como el nombre de su carpeta."""
    return f"CONTEXTO {_nombre_carpeta(nombre)}.md"


def ruta_contexto(carpeta: Path, nombre: str) -> Path:
    """La biografía de un lugar, en la raíz de su carpeta. Si solo hay una con otro nombre (el
    CONTEXTO.md de antes, o el lugar cambió de nombre fuera de Aunori), la renombra; si hay más de
    una, no toca ninguna y usa la de antes."""
    nueva = carpeta / nombre_contexto(nombre)
    if nueva.exists() or not carpeta.is_dir():
        return nueva
    otras = sorted(p for p in carpeta.iterdir() if p.is_file() and _RE_CONTEXTO.match(p.name))
    if len(otras) == 1:
        try:
            otras[0].rename(nueva)
            return nueva
        except OSError as ex:
            print(f"contexto: no pude renombrar {otras[0]} a {nueva}: {ex}", file=sys.stderr, flush=True)
            return otras[0]
    vieja = carpeta / CONTEXTO_VIEJO
    return vieja if vieja.is_file() else nueva


def _renombrar_contextos(antes: dict[str, Any], f: dict[str, Any]) -> None:
    """Un lugar renombrado (o su Deshacer) renombra su biografía con él; nunca pisa otra."""
    def renombrar(carpeta: Path, viejo: str, nuevo: str) -> None:
        a, b = carpeta / nombre_contexto(viejo), carpeta / nombre_contexto(nuevo)
        if a != b and a.is_file() and not b.exists():
            try:
                a.rename(b)
            except OSError as ex:
                print(f"contexto: no pude renombrar {a} a {b}: {ex}", file=sys.stderr, flush=True)
    ents = {e["id"]: e for e in antes["entornos"]["entornos"]}
    for e in f["entornos"]["entornos"]:
        v = ents.get(e["id"])
        if v and v["nombre"] != e["nombre"]:
            renombrar(carpeta_entorno(e), v["nombre"], e["nombre"])
    eles = {x["id"]: x for x in antes["elementos"]["elementos"]}
    for x in f["elementos"]["elementos"]:
        v = eles.get(x["id"])
        if v and v["nombre"] != x["nombre"] and x.get("carpeta"):
            renombrar(Path(x["carpeta"]).expanduser(), v["nombre"], x["nombre"])


def migrar_contextos(f: dict[str, Any] | None = None) -> int:
    """Al arrancar la sesión: cada CONTEXTO.md de antes pasa a «CONTEXTO <nombre>.md». Se puede
    repetir sin efecto. Devuelve cuántos renombró."""
    f = f or foto()
    lugares = [(carpeta_entorno(e), e["nombre"]) for e in f["entornos"]["entornos"]]
    lugares += [(Path(x["carpeta"]).expanduser(), x["nombre"]) for x in f["elementos"]["elementos"] if x.get("carpeta")]
    n = 0
    for carpeta, nombre in lugares:
        if (carpeta / CONTEXTO_VIEJO).is_file() and not (carpeta / nombre_contexto(nombre)).exists():
            n += ruta_contexto(carpeta, nombre).name != CONTEXTO_VIEJO
    return n


def _env_app() -> dict[str, str]:
    """El entorno para las apps, con el tema de Qt de la sesión (el servicio de la interfaz lo lleva vacío)."""
    return {**os.environ, **entorno_qt()}


def _abrir_con(cosa: str) -> Resultado:
    abrir(cosa)
    return Resultado(True, idioma.t("Abierto: {cosa}.", cosa=cosa))


def carpeta(args: list[str]) -> Resultado:
    f = foto()
    x = elemento(f, " ".join(args)) if args else activo(f)
    if not x or not x.get("carpeta"):
        return Resultado(False, idioma.t("Entra a un elemento para abrir su carpeta."), {"sin_reintento": True})
    c = Path(x["carpeta"]).expanduser()
    _preparar_carpeta(x, f)
    return _abrir_con(str(c))


def carpeta_aqui(f: dict[str, Any] | None = None) -> Path:
    """La carpeta del lugar donde estás: la del elemento en su grupo, la del entorno en
    su Inicio, y la carpeta personal en Libre o si el entorno no tiene carpeta (Juegos)."""
    f = f or foto()
    x = activo(f)
    if x and x.get("carpeta"):
        _preparar_carpeta(x, f)
        return Path(x["carpeta"]).expanduser()
    p = lugar()
    if (p.get("lugar") or {}).get("tipo") != "libre":
        e = next((e for e in f["entornos"]["entornos"] if e["numero"] == p.get("entorno")), None)
        if e and carpeta_entorno(e).is_dir():
            return carpeta_entorno(e)
    return Path.home()


def _lanzar_contextual(orden: list[str], cwd: str, env: dict[str, str]) -> None:
    """Lanza la app contextual fijándola al escritorio de origen en Hyprland si es posible."""
    ws = os.environ.get("AUNORI_WS_DESTINO", "").strip()
    if ws.isdigit() and int(ws) > 0 and os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") \
            and os.environ.get("AUNORI_SIN_SISTEMA") != "1" and shutil.which("hyprctl"):
        vars_extra = [f"{k}={v}" for k, v in env.items() if k == "QT_QPA_PLATFORMTHEME" or k.startswith("AUNORI_")]
        cmd_sh = f"cd {shlex.quote(cwd)} && exec " + " ".join(shlex.quote(a) for a in orden)
        if vars_extra:
            cmd_sh = "env " + " ".join(shlex.quote(x) for x in vars_extra) + " sh -c " + shlex.quote(cmd_sh)
        else:
            cmd_sh = "sh -c " + shlex.quote(cmd_sh)
        r = ejecutar(["hyprctl", "eval", f'hl.exec_cmd({json.dumps(cmd_sh, ensure_ascii=False)}, {{ workspace = "{ws} silent" }})'], timeout=3)
        if r.returncode == 0:
            return
    lanzar(orden, cwd=cwd, env=env)


def archivos(args: list[str]) -> Resultado:
    """Una ventana nueva del administrador de archivos en la carpeta de aquí (el botón del muelle)."""
    c = carpeta_aqui()
    app = args[0] if args else "dolphin"
    orden = [app, "--new-window", str(c)] if Path(app).name == "dolphin" else [app, str(c)]
    try:
        _lanzar_contextual(orden, str(c), _env_app())
    except OSError:
        return _abrir_con(str(c))
    return Resultado(True, idioma.t("Archivos en {carpeta}.", carpeta=c))


def contexto_aqui(f: dict[str, Any] | None = None) -> dict[str, Any]:
    """Contexto vivo del entorno y elemento activo para terminales, editores y scripts.

    En «Libre» actúa como comodín: no fija carpeta de proyecto ni perfil (trabaja desde $HOME).
    """
    f = f or foto()
    p = lugar()
    tipo = (p.get("lugar") or {}).get("tipo") or "inicio"
    libre = tipo == "libre"
    home = str(Path.home())

    if libre:
        ctx: dict[str, Any] = {
            "version": 1,
            "tipo": "libre",
            "libre": True,
            "entorno": None,
            "elemento": None,
            "carpeta": "",
            "carpeta_trabajo": home,
            "contexto_md": "",
            "proyecto": "",
            "proyecto_id": "",
            "perfil": "",
            "pendientes": [],
        }
        return ctx

    e = next((item for item in f["entornos"]["entornos"] if item["numero"] == p.get("entorno")), None)
    x = activo(f) if tipo == "grupo" else None

    carpeta_p = ""
    contexto_md = ""
    if x and x.get("carpeta"):
        _preparar_carpeta(x, f)
        cp = Path(x["carpeta"]).expanduser()
        carpeta_p = str(cp)
        md = ruta_contexto(cp, x["nombre"])
        if md.is_file():
            contexto_md = str(md)
    elif e:
        ce = carpeta_entorno(e)
        if ce.is_dir():
            carpeta_p = str(ce)
            md = ruta_contexto(ce, e["nombre"])
            if md.is_file():
                contexto_md = str(md)

    ent_info = ({"id": e["id"], "numero": e["numero"], "nombre": e["nombre"],
                 "plantilla": e.get("plantilla", "personal"),
                 "carpeta": str(carpeta_entorno(e)) if carpeta_entorno(e).is_dir() else ""}
                if e else None)
    elem_info = ({"id": x["id"], "nombre": x["nombre"], "sigla": x.get("sigla", ""),
                  "carpeta": str(Path(x["carpeta"]).expanduser()) if x.get("carpeta") else ""}
                 if x else None)

    if e and x:
        proyecto = f"{e['nombre']} · {x['nombre']}"
        proyecto_id = f"{e['id']}-{x['id']}"
    elif e:
        proyecto = e["nombre"]
        proyecto_id = e["id"]
    else:
        proyecto, proyecto_id = "", ""

    pendientes: list[str] = []
    try:
        ts = datos.cargar("tareas")[0].get("tareas") or []
        ids_elem = {x["id"]} if x else ({item["id"] for item in de_entorno(f, e)} if e else set())
        for t in ts:
            if not t.get("hecha") and t.get("elemento") in ids_elem:
                pendientes.append(str(t.get("titulo") or t.get("texto") or "").strip())
        pendientes = [s for s in pendientes if s][:10]
    except Exception:  # noqa: BLE001
        pass

    return {
        "version": 1,
        "tipo": tipo,
        "libre": False,
        "entorno": ent_info,
        "elemento": elem_info,
        "carpeta": carpeta_p,
        "carpeta_trabajo": carpeta_p or home,
        "contexto_md": contexto_md,
        "proyecto": proyecto,
        "proyecto_id": proyecto_id,
        "perfil": e["nombre"] if e else "",
        "pendientes": pendientes,
    }


def _guardar_contexto_vivo(ctx: dict[str, Any]) -> None:
    try:
        from .base import escribir_json
        escribir_json(runtime_dir() / "contexto.json", ctx)
    except OSError:
        pass


def _env_contexto(ctx: dict[str, Any]) -> dict[str, str]:
    env = _env_app()
    for k in ("AUNORI_ENTORNO", "AUNORI_ENTORNO_ID", "AUNORI_ELEMENTO", "AUNORI_ELEMENTO_ID",
              "AUNORI_CARPETA", "AUNORI_PROYECTO", "AUNORI_PROYECTO_ID", "AUNORI_PERFIL",
              "AUNORI_CONTEXTO_MD", "AUNORI_LIBRE"):
        env.pop(k, None)
    if ctx["libre"]:
        env["AUNORI_LIBRE"] = "1"
        return env
    if ctx["entorno"]:
        env["AUNORI_ENTORNO"] = ctx["entorno"]["nombre"]
        env["AUNORI_ENTORNO_ID"] = ctx["entorno"]["id"]
    if ctx["elemento"]:
        env["AUNORI_ELEMENTO"] = ctx["elemento"]["nombre"]
        env["AUNORI_ELEMENTO_ID"] = ctx["elemento"]["id"]
    if ctx["carpeta"]:
        env["AUNORI_CARPETA"] = ctx["carpeta"]
    if ctx["proyecto"]:
        env["AUNORI_PROYECTO"] = ctx["proyecto"]
    if ctx["proyecto_id"]:
        env["AUNORI_PROYECTO_ID"] = ctx["proyecto_id"]
    if ctx["perfil"]:
        env["AUNORI_PERFIL"] = ctx["perfil"]
    if ctx["contexto_md"]:
        env["AUNORI_CONTEXTO_MD"] = ctx["contexto_md"]
    return env


def entorno_contexto(args: list[str]) -> Resultado:
    """Devuelve el entorno, elemento y carpeta activos (pensado para scripts)."""
    ctx = contexto_aqui()
    _guardar_contexto_vivo(ctx)
    if ctx["libre"]:
        return Resultado(True, idioma.t("Libre (comodín, sin carpeta fija)."), ctx)
    donde = ctx["proyecto"] or idioma.t("Sin entorno")
    carp = ctx["carpeta"] or ctx["carpeta_trabajo"]
    return Resultado(True, f"{donde} → {carp}", ctx)


def terminal(args: list[str]) -> Resultado:
    """Abre una terminal en la carpeta del entorno/elemento (en Libre, en la carpeta personal)."""
    ctx = contexto_aqui()
    _guardar_contexto_vivo(ctx)
    app = args[0] if args else "kitty"
    base = Path(app).name.lower()
    cwd = ctx["carpeta_trabajo"]
    if not ctx["libre"] and ctx["carpeta"]:
        if base == "kitty":
            orden = [app, "--directory", cwd]
        elif base in ("alacritty", "foot"):
            orden = [app, "--working-directory", cwd]
        elif base == "wezterm":
            orden = [app, "start", "--cwd", cwd]
        elif base == "konsole":
            orden = [app, "--workdir", cwd]
        elif base == "ghostty":
            orden = [app, f"--working-directory={cwd}"]
        else:
            orden = [app]
    else:
        orden = [app]
    _lanzar_contextual(orden, cwd, _env_contexto(ctx))
    return Resultado(True, idioma.t("Terminal en {carpeta}.", carpeta=cwd), ctx)


_CARPETA_EDITOR = {"code": "Code", "code-oss": "Code - OSS", "codium": "VSCodium", "cursor": "Cursor",
                   "antigravity": "Antigravity"}


def perfil_editor(app: str, nombre: str) -> str:
    """El nombre del perfil del editor solo si ya existe en él; si no, "".

    «--profile Nombre» con un perfil que no existe crea uno vacío (sin extensiones ni ajustes) y parece
    que se perdió la configuración: el perfil por entorno se usa solo si la persona lo creó.
    """
    carpeta = _CARPETA_EDITOR.get(Path(app).name.lower())
    if not nombre or not carpeta:
        return ""
    from .base import xdg_dir
    ruta = xdg_dir("XDG_CONFIG_HOME", ".config") / carpeta / "User" / "globalStorage" / "storage.json"
    try:
        perfiles = json.loads(ruta.read_text(encoding="utf-8")).get("userDataProfiles") or []
    except (OSError, ValueError, AttributeError):
        return ""
    return nombre if any(isinstance(x, dict) and x.get("name") == nombre for x in perfiles) else ""


def editor(args: list[str]) -> Resultado:
    """Abre VS Code/Cursor en la carpeta del entorno, con el perfil del entorno si existe (en Libre, ventana limpia)."""
    ctx = contexto_aqui()
    _guardar_contexto_vivo(ctx)
    app = args[0] if args else "code"
    cwd = ctx["carpeta_trabajo"]
    orden = [app, "--new-window"]
    if not ctx["libre"]:
        perfil = perfil_editor(app, ctx["perfil"])
        if perfil:
            orden += ["--profile", perfil]
        if ctx["carpeta"]:
            orden.append(ctx["carpeta"])
    _lanzar_contextual(orden, cwd, _env_contexto(ctx))
    return Resultado(True, idioma.t("Editor en {carpeta}.", carpeta=cwd), ctx)


def tarjeta(args: list[str]) -> Resultado:
    """La tarjeta del elemento activo (o del nombrado) en el shell (Super + Shift + E)"""
    f = foto()
    x = elemento(f, " ".join(args)) if args else activo(f)
    if not x:
        return Resultado(False, idioma.t("Entra a un elemento para ver su tarjeta."), {"sin_reintento": True})
    from .paneles import shell
    shell("tarjeta", "abrir", x["id"])      # si el escritorio no responde, lo dice
    return Resultado(True, idioma.t("Tarjeta de «{nombre}».", nombre=x["nombre"]), {"id": x["id"]})


def elegir_carpeta(args: list[str]) -> Resultado:
    """La ventana del sistema para elegir la carpeta de un elemento (la guarda el formulario, con lo demás)."""
    from . import selector
    x = elemento(foto(), " ".join(args)) if args else None
    c = Path((x or {}).get("carpeta") or "~").expanduser()
    try:
        ruta = selector.elegir(idioma.t("Carpeta de {nombre}", nombre=x["nombre"]) if x else idioma.t("Elegir carpeta"), carpeta=True,
                               inicio=next((p for p in (c, *c.parents) if p.is_dir()), Path.home()))
    except RuntimeError as ex:
        return Resultado(False, str(ex))
    corta = "~" + ruta[len(str(Path.home())):] if ruta.startswith(str(Path.home()) + "/") else ruta
    return Resultado(True, idioma.t("Elegida: {ruta}.", ruta=corta) if ruta else idioma.t("Sin cambios."), {"ruta": corta})


def contexto(args: list[str]) -> Resultado:
    f = foto()
    x = elemento(f, " ".join(args)) if args else activo(f)
    if not x or not x.get("carpeta"):
        return Resultado(False, idioma.t("Entra a un elemento para abrir su contexto."), {"sin_reintento": True})
    _preparar_carpeta(x, f)
    return _abrir_con(str(ruta_contexto(Path(x["carpeta"]).expanduser(), x["nombre"])))


def app(args: list[str]) -> Resultado:
    x = activo()
    if not args or not args[0].isdigit() or not 1 <= int(args[0]) <= 3:
        return Resultado(False, idioma.t("Uso: aunori elemento app <1–3>."))
    if not x:
        return Resultado(False, idioma.t("Entra a un elemento para abrir sus apps."), {"sin_reintento": True})
    apps = x.get("apps") or []
    i = int(args[0]) - 1
    if i >= len(apps):
        n = len(apps)
        if not n:
            return Resultado(False, idioma.t("«{nombre}» todavía no tiene apps propias: agrégalas al editar el elemento.",
                                             nombre=x["nombre"]), {"sin_reintento": True})
        return Resultado(False, idioma.n(n, "«{nombre}» solo tiene 1 app propia: agrégalas al editar el elemento.",
                                         "«{nombre}» solo tiene {n} apps propias: agrégalas al editar el elemento.",
                                         nombre=x["nombre"]), {"sin_reintento": True})
    _hypr(f"AUNORI.atajos.abrir({json.dumps(apps[i])})")
    return Resultado(True, idioma.t("Abriendo {app}.", app=apps[i]))


def listar(args: list[str]) -> Resultado:
    f = foto()
    lineas = []
    for e in f["entornos"]["entornos"]:
        xs = de_entorno(f, e)
        lineas.append(f"{e['numero']:>3}  {e['nombre']} ({e['plantilla']}, {e['estado']}): "
                      + (", ".join(f"{x['sigla']} {x['nombre']}" for x in xs) or idioma.t("sin elementos")))
    return Resultado(True, "\n".join(lineas), f)


LECTURAS_ENTORNO = {
    "listar": listar,
    "archivos": archivos,
    "aqui": entorno_contexto,
    "terminal": terminal,
    "editor": editor,
}
lectura(area="entorno", orden="terminal", resumen="Abrir la terminal en este lugar")
lectura(area="entorno", orden="editor", resumen="Abrir el editor de código en este lugar")
lectura(area="entorno", orden="archivos", resumen="Abrir los archivos de este lugar")
lectura(area="elemento", orden="carpeta", resumen="Abrir la carpeta del elemento", uso="[elemento]")
lectura(area="elemento", orden="contexto", resumen="Abrir la biografía del elemento", uso="[elemento]")
lectura(area="elemento", orden="app", resumen="Abrir una app del elemento", uso="<1–3>")
lectura(area="elemento", orden="tarjeta", resumen="Ver la tarjeta del elemento", uso="[elemento]")
LECTURAS_ELEMENTO = {"carpeta": carpeta, "contexto": contexto, "app": app, "listar": listar, "tarjeta": tarjeta, "elegir-carpeta": elegir_carpeta}
LECTURAS = {**LECTURAS_ENTORNO, **LECTURAS_ELEMENTO}
