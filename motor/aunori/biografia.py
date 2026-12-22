# SPDX-License-Identifier: GPL-3.0-or-later
"""La biografía de cada lugar, «CONTEXTO <nombre>.md» (13 §8.3), y los documentos del modo ideas (13 §7.3).

Las arma el asistente con lo que la IA propone; la IA no las ve en su catálogo ni elige la ruta.
Cada acción cambia el cuerpo de una sección y nada más: lo que la persona escribió fuera de las
secciones se queda, y Deshacer regresa solo esa sección.

  aunori biografia anotar   <ruta> <sección> <texto>   cambio pequeño (en_que_va, archivos): se hace solo
  aunori biografia cambiar  <ruta> <sección> <texto>   cambio grande (las demás): pide confirmación
  aunori biografia historia <ruta> <línea>             agrega una línea fechada a «Historia»; nunca borra
  aunori biografia idea     <carpeta> <tema> <texto>   escribe Ideas/idea-<tema>.md
"""

from __future__ import annotations

import datetime as dt
import re
import unicodedata
from pathlib import Path
from typing import Any

from . import entornos, idioma
from .acciones import accion
from .base import carpetas_xdg, escribir_atomico

# Las secciones, en su orden (13 §8.2). «frase» es la línea «> …» bajo el título.
SECCIONES = (
    ("frase", ""),
    ("que_es", "Qué es y para quién"),
    ("que_se_espera", "Qué se espera"),
    ("en_que_va", "En qué va"),
    ("decisiones", "Decisiones"),
    ("como_trabajar", "Cómo trabajar aquí"),
    ("archivos", "Archivos importantes"),
    ("historia", "Historia"),
)
CLAVES = tuple(c for c, _ in SECCIONES)
PEQUENAS = ("en_que_va", "archivos")
GRANDES = ("frase", "que_es", "que_se_espera", "decisiones", "como_trabajar")
MAX_TEXTO = 6000
MAX_IDEA = 30000


def _norm(t: str) -> str:
    """«## Qué se espera (el objetivo…)» y «## que se espera:» son la misma sección."""
    t = re.sub(r"\(.*?\)", "", t.lower())
    t = "".join(ch for ch in unicodedata.normalize("NFKD", t) if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^\w\s]", " ", t).split())


def titulo(clave: str) -> str:
    """El título de una sección en el idioma de Aunori (las biografías nuevas se escriben así)."""
    return {"que_es": idioma.t("Qué es y para quién"), "que_se_espera": idioma.t("Qué se espera"),
            "en_que_va": idioma.t("En qué va"), "decisiones": idioma.t("Decisiones"),
            "como_trabajar": idioma.t("Cómo trabajar aquí"), "archivos": idioma.t("Archivos importantes"),
            "historia": idioma.t("Historia")}.get(clave, clave)


def _de_titulo(linea: str) -> str:
    """La clave de un «## …», o "" si no es una de las secciones."""
    n = _norm(linea[3:])
    for c, t in SECCIONES:
        if t and n in (_norm(t), _norm(titulo(c))):
            return c
    return ""


def _partir(texto: str) -> list[tuple[str, list[str]]]:
    """[(clave o "", líneas)]: el primer trozo es lo de antes del primer «## »; un «## » dentro de un
    bloque de código no cuenta."""
    trozos: list[tuple[str, list[str]]] = [("", [])]
    en_codigo = False
    for l in texto.split("\n"):
        if l.lstrip().startswith("```"):
            en_codigo = not en_codigo
        if not en_codigo and l.startswith("## "):
            trozos.append((_de_titulo(l) or "?", [l]))
        else:
            trozos[-1][1].append(l)
    return trozos


def _juntar(trozos: list[tuple[str, list[str]]]) -> str:
    return "\n".join("\n".join(ls) for _, ls in trozos).rstrip("\n") + "\n"


def cuerpo(texto: str, clave: str) -> str | None:
    """El cuerpo de una sección (sin su título), o None si no está."""
    if clave == "frase":
        cab = _partir(texto)[0][1]
        return next((l[1:].strip() for l in cab if l.startswith(">")), None)
    for c, ls in _partir(texto):
        if c == clave:
            return "\n".join(ls[1:]).strip()
    return None


def poner(texto: str, clave: str, nuevo: str | None) -> str:
    """El texto con la sección cambiada (None la quita). Una que falta va en su orden."""
    trozos = _partir(texto)
    if clave == "frase":
        cab = trozos[0][1]
        i = next((n for n, l in enumerate(cab) if l.startswith(">")), -1)
        if i >= 0:
            if nuevo is None:
                del cab[i]
            else:
                cab[i] = "> " + nuevo.strip().replace("\n", " ")
        elif nuevo is not None:
            t = next((n for n, l in enumerate(cab) if l.startswith("# ")), -1)
            cab[t + 1:t + 1] = ([""] if t >= 0 else []) + ["> " + nuevo.strip().replace("\n", " ")]
        return _juntar(trozos)
    bloque = [f"## {titulo(clave)}", "", nuevo.strip(), ""] if nuevo is not None else []
    i = next((n for n, (c, _) in enumerate(trozos) if c == clave), -1)
    if i >= 0:
        if nuevo is None:
            del trozos[i]
        else:
            trozos[i] = (clave, [trozos[i][1][0], "", nuevo.strip(), ""])
        return _juntar(trozos)
    if nuevo is None:
        return texto
    orden = CLAVES.index(clave)
    # tras la última sección conocida que va antes; si no hay, antes de la primera que va después
    antes = [n for n, (c, _) in enumerate(trozos) if c in CLAVES and CLAVES.index(c) < orden]
    despues = [n for n, (c, _) in enumerate(trozos) if c in CLAVES and CLAVES.index(c) > orden]
    donde = antes[-1] + 1 if antes else (despues[0] if despues else len(trozos))
    if donde > 0 and trozos[donde - 1][1] and trozos[donde - 1][1][-1].strip():
        trozos[donde - 1][1].append("")
    trozos.insert(donde, (clave, bloque))
    return _juntar(trozos)


# ── Qué archivos son biografías ──────────────────────────────────────────────────────────

def lugares() -> list[tuple[str, Path]]:
    """(nombre, carpeta) de cada entorno y elemento con carpeta."""
    f = entornos.foto()
    out = [(e["nombre"], entornos.carpeta_entorno(e)) for e in f["entornos"]["entornos"]]
    out += [(x["nombre"], Path(x["carpeta"]).expanduser()) for x in f["elementos"]["elementos"] if x.get("carpeta")]
    return [(n, c) for n, c in out if c.is_dir()]


def _es_biografia(ruta: Path) -> bool:
    for nombre, carpeta in lugares():
        if ruta.parent.resolve() == carpeta.resolve() and ruta.name in (entornos.nombre_contexto(nombre), entornos.CONTEXTO_VIEJO):
            return True
    return False


def _ruta(arg: str) -> Path:
    p = Path(arg).expanduser()
    if not p.is_absolute() or not _es_biografia(p):
        raise ValueError(idioma.t("«{ruta}» no es la biografía de un entorno ni de un elemento.", ruta=arg))
    return p


def _leer(ruta: Path) -> str:
    try:
        return ruta.read_text(encoding="utf-8")
    except FileNotFoundError:
        return f"# {ruta.stem.removeprefix('CONTEXTO ').strip()}\n"


def _texto(arg: str, maximo: int = MAX_TEXTO) -> str:
    t = arg.strip()
    if not t:
        raise ValueError(idioma.t("Falta el texto."))
    if len(t) > maximo:
        raise ValueError(idioma.t("El texto es muy largo (máximo {n} letras).", n=maximo))
    return t


# ── Las acciones ─────────────────────────────────────────────────────────────────────────

def _validar_seccion(permitidas: tuple[str, ...]):
    def validar(args: list[str]) -> dict[str, Any]:
        if len(args) != 3:
            raise ValueError(idioma.t("Uso: aunori biografia <anotar|cambiar> <ruta> <sección> <texto>."))
        ruta = _ruta(args[0])
        if args[1] not in permitidas:
            raise ValueError(idioma.t("La sección va entre: {lista}.", lista=", ".join(permitidas)))
        return {"ruta": str(ruta), "seccion": args[1], "cuerpo": _texto(args[2])}
    return validar


def _validar_historia(args: list[str]) -> dict[str, Any]:
    if len(args) != 2:
        raise ValueError(idioma.t("Uso: aunori biografia historia <ruta> <línea>."))
    ruta = _ruta(args[0])
    linea = _texto(args[1], 400).replace("\n", " ")
    antes = cuerpo(_leer(ruta), "historia") or ""
    nueva = f"- {dt.date.today().isoformat()} · {linea}"
    return {"ruta": str(ruta), "seccion": "historia", "cuerpo": (antes + "\n" + nueva).strip()}


def _leer_seccion(v: dict[str, Any]) -> dict[str, Any]:
    ruta = Path(v["ruta"])
    return {"ruta": v["ruta"], "seccion": v["seccion"],
            "cuerpo": cuerpo(_leer(ruta), v["seccion"]) if ruta.exists() else None}


def _poner_seccion(v: dict[str, Any]) -> None:
    ruta = Path(v["ruta"])
    escribir_atomico(ruta, poner(_leer(ruta), v["seccion"], v["cuerpo"]))


def _quedo(v: dict[str, Any]) -> bool:
    c = cuerpo(_leer(Path(v["ruta"])), v["seccion"])
    return (c is None) if v["cuerpo"] is None else (c or "").strip() == v["cuerpo"].strip().replace("\n", " " if v["seccion"] == "frase" else "\n")


def _describir(v: dict[str, Any]) -> str:
    if v is None or not isinstance(v, dict):
        return ""
    sec = titulo(v["seccion"]) if v["seccion"] != "frase" else idioma.t("la frase")
    if v.get("cuerpo") is None:
        return idioma.t("«{seccion}» vacía", seccion=sec)
    t = v["cuerpo"].strip().split("\n")[-1] if v["seccion"] == "historia" else v["cuerpo"].strip()
    return f"«{sec}» · " + (t[:80] + ("…" if len(t) > 80 else ""))


def _sin_estado() -> None:
    return None


accion(id="bio.anotar", area="biografia", orden="anotar", resumen="Biografía anotada",
       uso="<ruta> <en_que_va|archivos> <texto>", validar=_validar_seccion(PEQUENAS), leer=_sin_estado,
       leer_de=_leer_seccion, aplicar=_poner_seccion, verificar=_quedo, describir=_describir)
accion(id="bio.cambiar", area="biografia", orden="cambiar", resumen="Biografía cambiada",
       uso="<ruta> <frase|que_es|que_se_espera|decisiones|como_trabajar> <texto>", validar=_validar_seccion(GRANDES),
       leer=_sin_estado, leer_de=_leer_seccion, aplicar=_poner_seccion, verificar=_quedo, describir=_describir, pedir=True)
accion(id="bio.historia", area="biografia", orden="historia", resumen="Historia anotada",
       uso="<ruta> <línea>", validar=_validar_historia, leer=_sin_estado, leer_de=_leer_seccion,
       aplicar=_poner_seccion, verificar=_quedo, describir=_describir)


# ── Los documentos del modo ideas: <carpeta del lugar>/Ideas/idea-<tema>.md ─────────────

def tema_archivo(tema: str) -> str:
    t = "".join(ch for ch in unicodedata.normalize("NFKD", tema.lower()) if not unicodedata.combining(ch))
    t = "-".join(re.sub(r"[^a-z0-9ñ]+", " ", t).split())[:60]
    return f"idea-{t or 'sin-tema'}.md"


def carpeta_ideas(carpeta_lugar: str, sub: str = "Ideas") -> Path:
    """Las ideas de un lugar; en Libre (sin carpeta), en <Documentos>/Ideas."""
    if carpeta_lugar:
        return Path(carpeta_lugar).expanduser() / sub
    docs = next((p for p in carpetas_xdg() if p.name.lower() in ("documentos", "documents")), Path.home() / "Documentos")
    return docs / sub


def _validar_idea(args: list[str]) -> dict[str, Any]:
    """<carpeta> es donde van las ideas: una subcarpeta de un lugar, o <Documentos>/Ideas en Libre."""
    if len(args) != 3:
        raise ValueError(idioma.t("Uso: aunori biografia idea <carpeta> <tema> <texto>."))
    carpeta = Path(args[0]).expanduser()
    if not carpeta.is_absolute():
        raise ValueError(idioma.t("«{ruta}» no es la carpeta de un lugar.", ruta=args[0]))
    r = carpeta.resolve()
    if r.parent not in [c.resolve() for _, c in lugares()] + [carpeta_ideas("").parent.resolve()]:
        raise ValueError(idioma.t("«{ruta}» no es la carpeta de un lugar.", ruta=args[0]))
    return {"ruta": str(carpeta / tema_archivo(args[1])), "texto": _texto(args[2], MAX_IDEA)}


def _leer_idea(v: dict[str, Any]) -> dict[str, Any]:
    p = Path(v["ruta"])
    return {"ruta": v["ruta"], "texto": p.read_text(encoding="utf-8") if p.is_file() else None}


def _poner_idea(v: dict[str, Any]) -> None:
    p = Path(v["ruta"])
    if v["texto"] is None:
        p.unlink(missing_ok=True)
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    escribir_atomico(p, v["texto"].rstrip("\n") + "\n")


def _quedo_idea(v: dict[str, Any]) -> bool:
    p = Path(v["ruta"])
    return not p.exists() if v["texto"] is None else p.read_text(encoding="utf-8").strip() == v["texto"].strip()


accion(id="bio.idea", area="biografia", orden="idea", resumen="Idea guardada", uso="<carpeta> <tema> <texto>",
       validar=_validar_idea, leer=_sin_estado, leer_de=_leer_idea, aplicar=_poner_idea, verificar=_quedo_idea,
       describir=lambda v: Path(v["ruta"]).name if isinstance(v, dict) and v.get("texto") is not None
       else (idioma.t("sin archivo") if isinstance(v, dict) else ""))
