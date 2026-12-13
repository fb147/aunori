# SPDX-License-Identifier: GPL-3.0-or-later
"""Áreas «entorno», «elemento» y «grupo» (06, 07 §1.1).

Datos: ~/.config/aunori/entornos.json y elementos.json. Cada cambio de datos guarda una foto de
los dos archivos: Deshacer vuelve a la foto anterior (07 §2). Al cambiar, Hyprland recibe el mapa
nuevo (siglas, colores y entornos) en datos.lua.

Números que no cambian nunca (06 §3.1): el entorno tiene «numero» (la «e» del mapa) y el elemento
«posicion» (la «p»), los dos asignados al crearse.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import shutil
import sys
import tempfile
import time
import unicodedata
from pathlib import Path
from typing import Any

from . import datos
from .acciones import accion
from .base import Resultado, ejecutar, ruta_repo, runtime_dir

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
    raise ValueError(f"No hay un entorno «{quien}». Hay: {', '.join(e['nombre'] for e in f['entornos']['entornos'])}.")


def elemento(f: dict[str, Any], quien: str) -> dict[str, Any]:
    q = _plano(quien)
    for x in f["elementos"]["elementos"]:
        if q in (x["id"], _plano(x["nombre"]), _plano(x["sigla"])):
            return x
    raise ValueError(f"No hay un elemento «{quien}».")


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

def _plano(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _id_libre(nombre: str, usados: set[str]) -> str:
    base = (_plano(nombre) or "x")[:34]
    i, v = 1, base
    while v in usados:
        i += 1
        v = f"{base}-{i}"
    return v


def _sigla(nombre: str, usadas: set[str]) -> str:
    llano = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().upper()
    letras = re.sub(r"[^A-Z0-9]", "", llano)
    palabras = [p for p in re.split(r"\s+", llano) if p]
    cand = [letras[:3]]
    if len(palabras) > 1:
        cand.append("".join(p[0] for p in palabras)[:3])
    cand += [letras[:2] + str(i) for i in range(2, 10)]
    return next((c for c in cand if c and c not in usadas), letras[:1] + str(len(usadas) + 1))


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


def _guardar_borrado(tipo: str, nombre: str, contenido: Any) -> None:
    """Lo borrado va a la papelera del sistema como un .json (06 §6.3: 30 días)."""
    # junto a la papelera (~/.local/share): /tmp es otro sistema de archivos y gio no mueve entre ellos
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "aunori"
    base.mkdir(parents=True, exist_ok=True)
    d = Path(tempfile.mkdtemp(prefix="borrado-", dir=base))
    p = d / f"Aunori · {tipo} {_nombre_carpeta(nombre)} · {time.strftime('%Y-%m-%d %H.%M')}.json"
    p.write_text(json.dumps(contenido, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ok = _a_papelera(p) or _papelera_propia(p)
    shutil.rmtree(d, ignore_errors=True)
    if not ok:
        raise RuntimeError("no pude guardar lo borrado en la papelera; no borré nada")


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
    _mover_carpetas(antes, f)
    if f["elementos"] != antes["elementos"]:
        datos.guardar("elementos", f["elementos"])
    if f["entornos"] != antes["entornos"]:
        datos.guardar("entornos", f["entornos"])
    if b:
        for c in b["carpetas"]:
            _a_papelera(Path(c).expanduser())
    viejos = {e["id"] for e in antes["entornos"]["entornos"]}
    for e in f["entornos"]["entornos"]:   # un entorno nuevo nace con su carpeta en la raíz
        if e["id"] not in viejos:
            carpeta_entorno(e).mkdir(parents=True, exist_ok=True)
    for x in f["elementos"]["elementos"]:
        if x.get("carpeta") and not Path(x["carpeta"]).expanduser().exists():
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
    return (v.get("_que") or "como estaba") if isinstance(v, dict) else str(v)


def _cambio(id_: str, area: str, orden: str, resumen: str, uso: str, hacer) -> None:
    """Una acción de datos: «hacer(foto, args)» devuelve la foto nueva con «_que»."""
    def validar(args: list[str]) -> dict[str, Any]:
        f = foto()
        nueva = hacer(json.loads(json.dumps(f)), args)
        problemas = datos.validar(nueva["entornos"], datos.esquema("entornos")) + \
            datos.validar(nueva["elementos"], datos.esquema("elementos"))
        if problemas:
            raise ValueError("No quedaría bien guardado: " + "; ".join(problemas[:3]) + ".")
        return nueva
    accion(id=id_, area=area, orden=orden, resumen=resumen, uso=uso,
           validar=validar, leer=foto, aplicar=_poner, verificar=_igual, describir=_que)


def _opcion(args: list[str], nombre: str) -> bool:
    if f"--{nombre}" in args:
        args.remove(f"--{nombre}")
        return True
    return False


# ── Entornos ─────────────────────────────────────────────────────────────────────────────

def _crear(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError("Di la plantilla y el nombre: aunori entorno crear escuela \"Escuela\" [ícono] [color].")
    ms = modelos()
    plantilla = _plano(args[0]).replace("-", "")
    if plantilla not in ms["plantillas"]:
        raise ValueError(f"Plantillas: {', '.join(ms['plantillas'])}.")
    m = ms["plantillas"][plantilla]
    nombre = (args[1] if len(args) > 1 else m["nombre"]).strip()
    es = f["entornos"]["entornos"]
    if any(_plano(e["nombre"]) == _plano(nombre) for e in es):
        raise ValueError(f"Ya hay un entorno «{nombre}». Elige otro nombre.")
    numeros = {e["numero"] for e in es}
    n = next(i for i in range(1, 200) if i not in numeros)
    es.append({"id": _id_libre(nombre, {e["id"] for e in es}), "numero": n, "nombre": nombre,
               "icono": args[2] if len(args) > 2 else m["icono"],
               "color": args[3] if len(args) > 3 else m["color"],
               "plantilla": plantilla, "epoca": "", "reglas": dict(m["reglas"]),
               "inicio": list(m["inicio"]), "muelle": datos.con_muelle_base(m["muelle"]), "descartadas": [], "estado": "activo"})
    _sembrar_en(f, es[-1])
    f["_que"] = f"«{nombre}» creado"
    return f


def _sembrar_en(f: dict[str, Any], e: dict[str, Any]) -> int:
    """Los elementos con que nace un entorno según su plantilla, solo si no tiene ninguno."""
    if de_entorno(f, e):
        return 0
    ini = modelos()["plantillas"].get(e.get("plantilla", ""), {}).get("iniciales", [])
    for x in ini:
        _nuevo_elemento(f, e, x["nombre"], x.get("sigla", ""), x.get("color", ""))
    return len(ini)


def _sembrar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError("Uso: aunori entorno sembrar <entorno|todos> (agrega sus elementos iniciales si no tiene).")
    es = f["entornos"]["entornos"] if args[0] == "todos" else [entorno(f, args[0])]
    n = sum(_sembrar_en(f, e) for e in es if e.get("estado", "activo") == "activo")
    f["_que"] = f"{n} elementos iniciales" if n else "ya tenían elementos"
    return f


CAMPOS_ENT = ("nombre", "icono", "color", "epoca", "muelle", "inicio", "no_molestar", "perfil", "descartar")


def _editar_ent(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) < 3 or args[1] not in CAMPOS_ENT:
        raise ValueError(f"Uso: aunori entorno editar <entorno> <{'|'.join(CAMPOS_ENT)}> <valor>.")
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
    elif campo == "no_molestar":
        e["reglas"]["no_molestar"] = valor in ("si", "sí", "on", "true")
    elif campo == "perfil":
        e["reglas"]["perfil"] = "" if valor == "ninguno" else valor
    elif campo == "descartar":
        if valor not in e["descartadas"]:
            e["descartadas"].append(valor)
    elif campo == "nombre":
        if any(_plano(o["nombre"]) == _plano(valor) and o is not e for o in f["entornos"]["entornos"]):
            raise ValueError(f"Ya hay un entorno «{valor}».")
        viejo = str(carpeta_entorno(e))
        destino = carpeta_base() / _nombre_carpeta(valor)
        if destino.exists() and str(destino) != viejo and Path(viejo).exists():
            # nunca mezclar con una carpeta que ya existe
            raise ValueError(f"Ya hay una carpeta {destino}: muévela o elige otro nombre.")
        e["nombre"] = valor
        nuevo = str(carpeta_entorno(e))
        for x in de_entorno(f, e):   # sus carpetas viajan con la del entorno
            c = str(Path(x.get("carpeta") or "").expanduser()) if x.get("carpeta") else ""
            if c == viejo or c.startswith(viejo + "/"):
                x["carpeta"] = nuevo + c[len(viejo):]
    else:
        e[campo] = valor
    f["_que"] = f"«{e['nombre']}»: {campo.replace('_', ' ')}"
    return f


def _quedan_activos(f: dict[str, Any], sin: dict[str, Any]) -> None:
    if not any(e["estado"] == "activo" and e is not sin for e in f["entornos"]["entornos"]):
        raise ValueError("Es el único entorno activo: crea o reactiva otro antes.")


def _estado(nuevo: str, texto: str):
    def hacer(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
        if not args:
            raise ValueError("Di qué entorno.")
        e = entorno(f, args[0])
        if nuevo != "activo":
            _quedan_activos(f, e)
        e["estado"] = nuevo
        f["_que"] = f"«{e['nombre']}» {texto}"
        return f
    return hacer


def _borrar_ent(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    carpetas = _opcion(args, "carpetas")
    if not args:
        raise ValueError("Di qué entorno borrar.")
    e = entorno(f, args[0])
    _quedan_activos(f, e)
    suyos = de_entorno(f, e)
    f["entornos"]["entornos"] = [x for x in f["entornos"]["entornos"] if x is not e]
    f["elementos"]["elementos"] = [x for x in f["elementos"]["elementos"] if x["entorno"] != e["id"]]
    if f["entornos"].get("ultimo") == e["id"]:
        f["entornos"]["ultimo"] = next(x["id"] for x in f["entornos"]["entornos"] if x["estado"] == "activo")
    f["_que"] = f"«{e['nombre']}» a la papelera" + (" con sus carpetas" if carpetas else "")
    f["_borrar"] = {"tipo": "entorno", "nombre": e["nombre"], "contenido": {"entorno": e, "elementos": suyos},
                    "carpetas": [x["carpeta"] for x in suyos if x.get("carpeta")] if carpetas else []}
    return f


# ── Elementos ────────────────────────────────────────────────────────────────────────────

def _agregar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) < 2:
        raise ValueError("Uso: aunori elemento agregar <entorno> \"<nombre>\" [sigla] [color] [carpeta].")
    e = entorno(f, args[0])
    nombre = args[1].strip()
    _nuevo_elemento(f, e, nombre, args[2] if len(args) > 2 else "", args[3] if len(args) > 3 else "",
                    args[4] if len(args) > 4 else "")
    f["_que"] = f"«{nombre}» en {e['nombre']}"
    return f


def _nuevo_elemento(f: dict[str, Any], e: dict[str, Any], nombre: str, sigla: str = "", color: str = "",
                    carpeta: str = "") -> dict[str, Any]:
    suyos = de_entorno(f, e)
    if any(_plano(x["nombre"]) == _plano(nombre) for x in suyos):
        raise ValueError(f"«{e['nombre']}» ya tiene «{nombre}».")
    pos = next(i for i in range(1, 98) if i not in {x["posicion"] for x in suyos})
    siglas = {x["sigla"] for x in suyos}
    sigla = sigla.upper() if sigla and sigla.upper() not in siglas else _sigla(nombre, siglas)
    color = color or _color_libre([x["color"] for x in suyos])
    carpeta = carpeta or str(carpeta_entorno(e) / _nombre_carpeta(nombre))
    todos = f["elementos"]["elementos"]
    x = {"id": _id_libre(nombre, {x["id"] for x in todos}), "entorno": e["id"], "nombre": nombre,
         "sigla": sigla, "color": color, "posicion": pos, "carpeta": carpeta,
         "apps": [], "arranque": [], "horario": []}
    todos.append(x)
    return x


CAMPOS_ELE = ("nombre", "sigla", "color", "carpeta", "apps")


def _editar_ele(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) < 3 or args[1] not in CAMPOS_ELE:
        raise ValueError(f"Uso: aunori elemento editar <elemento> <{'|'.join(CAMPOS_ELE)}> <valor>.")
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
                raise ValueError(f"Ya hay una carpeta {destino}: muévela o elige otro nombre.")
            x["carpeta"] = str(destino)
        x["nombre"] = valor
    else:
        x[campo] = valor
    f["_que"] = f"«{x['nombre']}»: {campo}"
    return f


def _arranque(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError("Uso: aunori elemento arranque <elemento> \"orden 1; orden 2\" (vacío: sin arranque).")
    x = elemento(f, args[0])
    x["arranque"] = [c.strip() for c in " ".join(args[1:]).split(";") if c.strip()]
    f["_que"] = f"«{x['nombre']}» abre {len(x['arranque'])} apps al entrar"
    return f


def _calificar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    """Una calificación de un elemento (examen, tarea, parcial): el Inicio del elemento saca el promedio."""
    if len(args) < 3:
        raise ValueError('Uso: aunori elemento calificar <elemento> "<nombre>" <valor 0–10> [AAAA-MM-DD].')
    x = elemento(f, args[0])
    try:
        valor = float(args[2].replace(",", "."))
    except ValueError:
        raise ValueError(f"«{args[2]}» no es una calificación. Escribe un número, por ejemplo 8.5.") from None
    if not 0 <= valor <= 100:
        raise ValueError("La calificación va de 0 a 10 (o de 0 a 100).")
    nombre = args[1].strip()[:60] or "Calificación"
    cal = x.setdefault("calificaciones", [])
    cal.append({"id": f"c{len(cal) + 1}-{int(time.time()) % 100000}", "nombre": nombre, "valor": valor,
                "fecha": args[3] if len(args) > 3 and args[3] else time.strftime("%Y-%m-%d")})
    f["_que"] = f"«{x['nombre']}»: {nombre} {valor:g}"
    return f


def _descalificar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) < 2:
        raise ValueError("Uso: aunori elemento descalificar <elemento> <id>.")
    x = elemento(f, args[0])
    antes = len(x.get("calificaciones") or [])
    x["calificaciones"] = [c for c in x.get("calificaciones") or [] if c["id"] != args[1]]
    if len(x["calificaciones"]) == antes:
        raise ValueError(f"«{x['nombre']}» no tiene esa calificación.")
    f["_que"] = f"«{x['nombre']}»: calificación quitada"
    return f


DIAS = {"lun": 1, "mar": 2, "mie": 3, "jue": 4, "vie": 5, "sab": 6, "dom": 7}


def _horario(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError("Uso: aunori elemento horario <elemento> \"lun 08:00-09:30, mie 08:00-09:30\".")
    x = elemento(f, args[0])
    h = []
    for parte in " ".join(args[1:]).split(","):
        m = re.fullmatch(r"\s*(\w+)\s+(\d\d:\d\d)-(\d\d:\d\d)\s*", _plano_dia(parte))
        if not parte.strip():
            continue
        if not m or m.group(1)[:3] not in DIAS:
            raise ValueError(f"No entendí «{parte.strip()}». Escribe como «lun 08:00-09:30».")
        h.append({"dia": DIAS[m.group(1)[:3]], "inicio": m.group(2), "fin": m.group(3)})
    x["horario"] = h
    f["_que"] = f"«{x['nombre']}» con {len(h)} clases por semana"
    return f


def _plano_dia(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def _quitar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    carpeta = _opcion(args, "carpeta")
    if not args:
        raise ValueError("Di qué elemento quitar.")
    x = elemento(f, args[0])
    f["elementos"]["elementos"] = [y for y in f["elementos"]["elementos"] if y is not x]
    f["_que"] = f"«{x['nombre']}» a la papelera" + (" con su carpeta" if carpeta else "")
    f["_borrar"] = {"tipo": "elemento", "nombre": x["nombre"], "contenido": x,
                    "carpetas": [x["carpeta"]] if carpeta and x.get("carpeta") else []}
    return f


def _preparar_carpeta(x: dict[str, Any], f: dict[str, Any]) -> None:
    """Carpeta del elemento con sus subcarpetas y su CONTEXTO.md (06 §1)."""
    if not x.get("carpeta"):
        return
    c = Path(x["carpeta"]).expanduser()
    e = next((e for e in f["entornos"]["entornos"] if e["id"] == x["entorno"]), {})
    subs = modelos()["plantillas"].get(e.get("plantilla", ""), {}).get("carpetas", [])
    for s in subs:
        (c / s).mkdir(parents=True, exist_ok=True)
    c.mkdir(parents=True, exist_ok=True)
    ctx = c / "CONTEXTO.md"
    if not ctx.exists():
        ctx.write_text(f"# {x['nombre']}\n\nNotas de {x['nombre']} ({e.get('nombre', '')}).\n",
                       encoding="utf-8")


_cambio("entorno.crear", "entorno", "crear", "Entorno nuevo", "<plantilla> [\"nombre\"] [ícono] [color]", _crear)
_cambio("entorno.editar", "entorno", "editar", "Entorno editado", "<entorno> <campo> <valor>", _editar_ent)
_cambio("entorno.pausar", "entorno", "pausar", "Entorno en pausa", "<entorno>", _estado("pausado", "en pausa"))
_cambio("entorno.desarchivar", "entorno", "desarchivar", "Entorno activo", "<entorno>", _estado("activo", "activo otra vez"))
_cambio("entorno.archivar", "entorno", "archivar", "Entorno archivado", "<entorno>", _estado("archivado", "archivado"))
_cambio("entorno.borrar", "entorno", "borrar", "Entorno borrado", "<entorno> [--carpetas]", _borrar_ent)
_cambio("entorno.sembrar", "entorno", "sembrar", "Elementos iniciales", "<entorno|todos>", _sembrar)
_cambio("elemento.calificar", "elemento", "calificar", "Calificación", '<elemento> "nombre" <valor> [fecha]', _calificar)
_cambio("elemento.descalificar", "elemento", "descalificar", "Calificación quitada", "<elemento> <id>", _descalificar)
_cambio("elemento.agregar", "elemento", "agregar", "Elemento nuevo", "<entorno> \"nombre\" [sigla] [color] [carpeta]", _agregar)
_cambio("elemento.editar", "elemento", "editar", "Elemento editado", "<elemento> <campo> <valor>", _editar_ele)
_cambio("elemento.arranque", "elemento", "arranque", "Arranque del elemento", "<elemento> \"orden; orden\"", _arranque)
_cambio("elemento.horario", "elemento", "horario", "Horario del elemento", "<elemento> \"lun 08:00-09:30, …\"", _horario)
def _ordenar(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    """El orden de la barra lateral (09 §3.2): «orden» aparte de «posicion», que fija los escritorios."""
    if len(args) != 2:
        raise ValueError("Uso: aunori elemento ordenar <entorno> id,id,….")
    e = entorno(f, args[0])
    ids = [x.strip() for x in args[1].split(",") if x.strip()]
    suyos = {x["id"]: x for x in f["elementos"]["elementos"] if x["entorno"] == e["id"]}
    if sorted(ids) != sorted(suyos):
        raise ValueError(f"La lista debe tener los {len(suyos)} elementos de {e['nombre']}, cada uno una vez.")
    for i, k in enumerate(ids):
        suyos[k]["orden"] = i + 1
    f["_que"] = f"orden de {e['nombre']}"
    return f


WIDGETS = ("sugerencias", "proxima-clase", "hoy", "pendientes", "proyectos", "agenda", "seguir-viendo", "seguir-jugando", "biblioteca",
           "elementos", "colecciones", "clima", "notas", "sistema", "examenes", "entregas", "promedios", "misiones")


def _widget(f: dict[str, Any], args: list[str]) -> dict[str, Any]:
    """Widgets de Inicio (09 §2.4): agregar · quitar · tamaño · mover, por entorno."""
    uso = "Uso: aunori entorno widget <entorno> <agregar|quitar|tamaño|mover> <widget> [p|m|g|auto · antes|despues]."
    if len(args) < 3:
        raise ValueError(uso)
    e = entorno(f, args[0])
    orden, w = args[1], args[2]
    lista = list(e.get("inicio") or [])
    tipos = [x.split(":")[0] for x in lista]
    if orden == "agregar":
        if w not in WIDGETS:
            raise ValueError("Widgets: " + ", ".join(WIDGETS) + ".")
        if w in tipos:
            raise ValueError(f"«{w}» ya está en Inicio.")
        if len(lista) >= 12:
            raise ValueError("Inicio ya tiene 12 widgets: quita uno para agregar otro.")
        lista.append(w)
    elif w not in tipos:
        raise ValueError(f"«{w}» no está en Inicio de {e['nombre']}.")
    else:
        i = tipos.index(w)
        if orden == "quitar":
            lista.pop(i)
        elif orden in ("tamaño", "tamano"):
            t = args[3] if len(args) > 3 else "auto"
            if t not in ("p", "m", "g", "auto"):
                raise ValueError("Tamaños: p, m, g o auto.")
            lista[i] = w if t == "auto" else f"{w}:{t}"
        elif orden == "mover":
            d = -1 if (args[3] if len(args) > 3 else "") == "antes" else 1
            j = i + d
            if not 0 <= j < len(lista):
                raise ValueError("Ya está en la orilla.")
            lista[i], lista[j] = lista[j], lista[i]
        else:
            raise ValueError(uso)
    e["inicio"] = lista
    nombres = {"agregar": "agregado", "quitar": "quitado", "tamaño": "con otro tamaño", "tamano": "con otro tamaño", "mover": "movido"}
    f["_que"] = f"widget {w} {nombres.get(orden, '')}"
    return f


_cambio("elemento.ordenar", "elemento", "ordenar", "Barra lateral ordenada", "<entorno> id,id,…", _ordenar)
_cambio("entorno.widget", "entorno", "widget", "Inicio", "<entorno> <agregar|quitar|tamaño|mover> <widget> […]", _widget)
_cambio("elemento.quitar", "elemento", "quitar", "Elemento quitado", "<elemento> [--carpeta]", _quitar)


# ── Navegación: Hyprland hace el cambio; el motor elige y comprueba ──────────────────────

def _hypr(lua: str) -> None:
    r = ejecutar(["hyprctl", "eval", lua], timeout=3)
    if r.returncode != 0 or "error" in (r.stdout or "").lower():
        raise ValueError("Hyprland no respondió. ¿Está abierta la sesión de Aunori?")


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
        raise ValueError("Di a qué entorno entrar.")
    e = entorno(foto(), " ".join(args))
    if e["estado"] != "activo":
        raise ValueError(f"«{e['nombre']}» está {e['estado']}. Reactívalo antes en Ajustes › Entornos.")
    return e["numero"]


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


def _validar_ir(args: list[str]) -> dict[str, Any]:
    if not args:
        raise ValueError("Di a qué elemento ir.")
    f = foto()
    x = elemento(f, " ".join(args))
    e = next(e for e in f["entornos"]["entornos"] if e["id"] == x["entorno"])
    v = {"e": e["numero"], "p": x["posicion"], "sigla": x["sigla"], "nombre": x["nombre"],
         "arranque": x.get("arranque") or [], "carpeta": x.get("carpeta", "")}
    if e.get("plantilla") == "juegos":   # una tienda: entrar abre su lanzador, o lo trae si ya está abierto
        from .juegos import de_elemento
        t = de_elemento(x)
        if t and not t["instalada"]:
            raise ValueError(f"{t['nombre']} no está instalada: instálala desde su tarjeta o el widget Biblioteca.")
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
    if "tipo" in v:
        return _esperar(lambda: _lugar_corto()["e"] == v.get("e"))
    return _esperar(lambda: (lambda l: l["tipo"] == "grupo" and l["e"] == v["e"] and l["p"] == v["p"])(_lugar_corto()))


accion(id="grupo.ir", area="grupo", orden="ir", resumen="Grupo", uso="<elemento>",
       validar=_validar_ir, leer=_lugar_corto, aplicar=_ir, verificar=_llegue,
       describir=lambda v: v.get("nombre") or ("Inicio" if v.get("tipo") == "inicio" else "el lugar anterior"))


def _validar_cerrar(args: list[str]) -> dict[str, Any]:
    f = foto()
    x = elemento(f, " ".join(args)) if args else activo(f)
    if not x:
        raise ValueError("Di qué grupo cerrar, o hazlo desde dentro de él.")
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
       describir=lambda v: v["nombre"])


def _sin_args(args: list[str]) -> bool:
    if args:
        raise ValueError("Esta orden no lleva argumentos.")
    return True


accion(id="entorno.inicio", area="entorno", orden="inicio", resumen="Inicio", uso="",
       validar=_sin_args, leer=_lugar_corto, aplicar=lambda v: _hypr("AUNORI.escritorios.inicio()") if v is True else _ir(v),
       verificar=lambda v: _esperar(lambda: _lugar_corto()["tipo"] == "inicio") if v is True else _llegue(v),
       describir=lambda v: "Inicio" if v is True else "el lugar anterior")


def _validar_n(args: list[str]) -> int:
    if len(args) != 1 or not args[0].isdigit() or not 1 <= int(args[0]) <= 9:
        raise ValueError("Di un escritorio del 1 al 9.")
    return int(args[0])


accion(id="grupo.nuevo", area="grupo", orden="nuevo", resumen="Escritorio nuevo", uso="",
       validar=_sin_args, leer=lambda: None, aplicar=lambda v: _hypr("AUNORI.escritorios.nuevo()"),
       verificar=lambda v: True, deshacible=False, describir=lambda v: "al final del grupo")
accion(id="grupo.mover", area="grupo", orden="mover", resumen="Ventana llevada", uso="<1–9>",
       validar=_validar_n, leer=lambda: None, aplicar=lambda n: _hypr(f"AUNORI.escritorios.mover({n}, true)"),
       verificar=lambda n: True, deshacible=False, describir=lambda n: f"al escritorio {n}")


# ── Lecturas (no cambian nada que haya que deshacer) ─────────────────────────────────────

def _nombre_carpeta(nombre: str) -> str:
    """Un nombre de entorno o elemento como nombre de carpeta: sin «/», sin «..» y sin punto al inicio."""
    n = re.sub(r"[/\\\x00]", "-", nombre).strip().lstrip(".").strip()
    return n or "elemento"


def _abrir_con(cosa: str) -> Resultado:
    # sin shell: un nombre con $(…) o comillas es solo un nombre
    subprocess.Popen(["xdg-open", cosa], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return Resultado(True, f"Abierto: {cosa}.")


def carpeta(args: list[str]) -> Resultado:
    f = foto()
    x = elemento(f, " ".join(args)) if args else activo(f)
    if not x or not x.get("carpeta"):
        return Resultado(False, "Entra a un elemento para abrir su carpeta.", {"sin_reintento": True})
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


def archivos(args: list[str]) -> Resultado:
    """Una ventana nueva del administrador de archivos en la carpeta de aquí (el botón del muelle)."""
    c = carpeta_aqui()
    app = args[0] if args else "dolphin"
    orden = [app, "--new-window", str(c)] if Path(app).name == "dolphin" else [app, str(c)]
    try:
        subprocess.Popen(orden, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return _abrir_con(str(c))
    return Resultado(True, f"Archivos en {c}.")


def tarjeta(args: list[str]) -> Resultado:
    """La tarjeta del elemento activo (o del nombrado) en el shell (Super + Shift + E)"""
    f = foto()
    x = elemento(f, " ".join(args)) if args else activo(f)
    if not x:
        return Resultado(False, "Entra a un elemento para ver su tarjeta.", {"sin_reintento": True})
    r = ejecutar(["qs", "-c", "aunori", "ipc", "call", "tarjeta", "abrir", x["id"]], timeout=3)
    return Resultado(r.returncode == 0, f"Tarjeta de «{x['nombre']}».", {"id": x["id"]})


def contexto(args: list[str]) -> Resultado:
    f = foto()
    x = elemento(f, " ".join(args)) if args else activo(f)
    if not x or not x.get("carpeta"):
        return Resultado(False, "Entra a un elemento para abrir su CONTEXTO.md.", {"sin_reintento": True})
    _preparar_carpeta(x, f)
    return _abrir_con(str(Path(x["carpeta"]).expanduser() / "CONTEXTO.md"))


def app(args: list[str]) -> Resultado:
    x = activo()
    if not args or not args[0].isdigit() or not 1 <= int(args[0]) <= 3:
        return Resultado(False, "Uso: aunori elemento app <1–3>.")
    if not x:
        return Resultado(False, "Entra a un elemento para abrir sus apps.", {"sin_reintento": True})
    apps = x.get("apps") or []
    i = int(args[0]) - 1
    if i >= len(apps):
        n = len(apps)
        cuantas = "todavía no tiene apps propias" if not n else f"solo tiene {n} app{'s' if n > 1 else ''} propia{'s' if n > 1 else ''}"
        return Resultado(False, f"«{x['nombre']}» {cuantas}: agrégalas al editar el elemento.", {"sin_reintento": True})
    _hypr(f"AUNORI.atajos.abrir({json.dumps(apps[i])})")
    return Resultado(True, f"Abriendo {apps[i]}.")


def listar(args: list[str]) -> Resultado:
    f = foto()
    lineas = []
    for e in f["entornos"]["entornos"]:
        xs = de_entorno(f, e)
        lineas.append(f"{e['numero']:>3}  {e['nombre']} ({e['plantilla']}, {e['estado']}): "
                      + (", ".join(f"{x['sigla']} {x['nombre']}" for x in xs) or "sin elementos"))
    return Resultado(True, "\n".join(lineas), f)


LECTURAS_ENTORNO = {"listar": listar, "archivos": archivos}
LECTURAS_ELEMENTO = {"carpeta": carpeta, "contexto": contexto, "app": app, "listar": listar, "tarjeta": tarjeta}
LECTURAS = {**LECTURAS_ENTORNO, **LECTURAS_ELEMENTO}
