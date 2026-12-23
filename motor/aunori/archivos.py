# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «archivos» (13 §5.9): crear, mover, renombrar y copiar. Nunca reemplaza nada y todo se deshace.

  aunori archivos crear <documento|hoja|presentacion|texto|nota> "<nombre>" ["<contenido>"] [en "<carpeta>"] [abrir]
  aunori archivos carpeta "<nombre>" [en "<carpeta>"]
  aunori archivos mover|copiar "<archivo, carpeta o Descargas/*.pdf>" "<carpeta>"
  aunori archivos renombrar "<archivo o carpeta>" "<nombre nuevo>"
  aunori archivos recientes [<entorno, elemento o carpeta>] [<cuántos>]

Solo dentro de la carpeta personal y nunca en lo oculto. Lo que se deshace va a la papelera, no se borra.
"""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Any

from . import documentos, entornos, idioma
from .acciones import accion, lectura
from .base import Resultado, carpetas_xdg, ruta_repo

MAX_VARIOS, MAX_CONTENIDO = 200, 100_000
MAX_COPIA, MAX_COPIA_BYTES = 5000, 2 * 1024 ** 3
_CLASES = {"documento": "documento", "doc": "documento", "word": "documento", "hoja": "hoja", "excel": "hoja", "calculo": "hoja",
           "presentacion": "presentacion", "diapositivas": "presentacion", "powerpoint": "presentacion", "texto": "texto", "nota": "nota", "markdown": "nota"}
_FORMATO = {"word": {"documento": ".docx", "hoja": ".xlsx"}, "libre": {"documento": ".odt", "hoja": ".ods"}}
_FIJAS = {"presentacion": ".odp", "texto": ".txt", "nota": ".md"}
DE_TEXTO = (".txt", ".md", ".csv", ".tex", ".srt")       # lo demás (código, programas) es un encargo, que sí pregunta


class NoEsta(ValueError):
    """No existe: quizá haya que crearla. Lo prohibido es otra cosa, y no se crea en su lugar."""


def _asistente() -> Any:
    from . import asistente            # aquí: el asistente también importa las áreas
    return asistente


def _corto(p: str | Path) -> str:
    return _asistente()._corto(p)


# ── Las rutas ────────────────────────────────────────────────────────────────────────────

def _lugar() -> Path | None:
    c = _asistente().lugar()
    return Path(c["carpeta"]) if c.get("carpeta") and not c.get("libre") else None


def _documentos() -> Path:
    return next((p for p in carpetas_xdg() if p.name.lower() in ("documentos", "documents", "documenti", "документы")), Path.home())


def _permitida(p: Path) -> Path:
    """La misma ruta, con su carpeta ya sin enlaces, si está dentro de la personal y no en algo oculto."""
    casa = Path.home().resolve()
    try:
        q = p.parent.resolve() / p.name if p.name not in ("", ".", "..") else p.resolve()
        partes = q.relative_to(casa).parts
    except (ValueError, OSError, RuntimeError):
        raise ValueError(idioma.t("Solo trabajo con lo que está en tu carpeta personal: {cosa}.", cosa=_corto(p))) from None
    if any(x.startswith(".") for x in partes):
        raise ValueError(idioma.t("No toco archivos ni carpetas ocultas: {cosa}.", cosa=_corto(p)))
    return q


def _parecidos(carpeta: Path, nombre: str) -> list[Path]:
    """Lo que en esa carpeta se llama igual sin mayúsculas ni acentos, con o sin su extensión."""
    clave = _asistente().clave_nombre
    q = clave(nombre)
    try:
        cosas = [x for x in carpeta.iterdir() if not x.name.startswith(".")]
    except OSError:
        return []
    return [x for x in cosas if clave(x.name) == q] or [x for x in cosas if clave(x.stem) == q]


def _hallar(dicho: str, que_sea_carpeta: bool = False) -> Path:
    """Algo que existe, por su ruta o su nombre: desde la carpeta del lugar o la personal."""
    dicho = dicho.strip().rstrip("/") or dicho.strip()
    p = Path(dicho).expanduser()
    lugar = _lugar()
    bases = [Path("/")] if p.is_absolute() else [b for b in (lugar, Path.home()) if b]
    partes = [x for x in (p.relative_to("/") if p.is_absolute() else p).parts if x != "."]
    if ".." in partes:
        raise ValueError(idioma.t("No encuentro «{cosa}».", cosa=dicho))
    if any(x.startswith(".") for x in partes):
        raise ValueError(idioma.t("No toco archivos ni carpetas ocultas: {cosa}.", cosa=dicho))
    for base in bases:
        aqui = base
        for x in partes:
            if os.path.lexists(aqui / x):
                aqui = aqui / x
                continue
            hay = _parecidos(aqui, x) if aqui != Path("/") else []
            if len(hay) > 1:
                raise ValueError(idioma.t("Hay varios parecidos a «{cosa}»: {lista}. Dime cuál.", cosa=x, lista=", ".join(h.name for h in hay[:6])))
            if not hay:
                break
            aqui = hay[0]
        else:
            if not que_sea_carpeta or aqui.is_dir():
                # de una carpeta importa adónde lleva: un enlace puede apuntar a algo oculto o de fuera
                return _permitida(aqui.resolve() if que_sea_carpeta else aqui)
    conocidas = _asistente().conocidas(partes[0]) if partes and not p.is_absolute() else []     # «Huerto», «Descargas»
    for c in conocidas[:1]:
        resto = c.joinpath(*partes[1:])
        if resto.exists() and (not que_sea_carpeta or resto.is_dir()):
            return _permitida(resto.resolve() if que_sea_carpeta else resto)
    raise NoEsta(idioma.t("No encuentro «{cosa}».", cosa=dicho))


def _nombre(dicho: str) -> str:
    n = re.sub(r"[\x00-\x1f\x7f]", "", entornos._nombre_carpeta(dicho)) if dicho.strip(" ./") else ""
    while len(n.encode()) > 200:
        n = n[:-1]
    if not n.strip():
        raise ValueError(idioma.t("Falta el nombre."))
    return n.strip()


def _libre(p: Path, ocupados: set[Path] | None = None) -> Path:
    """La ruta, o la misma con un número si ese nombre ya está: nunca se reemplaza nada."""
    q, n = p, 1
    es_carpeta = p.suffix == "" or p.is_dir()
    while os.path.lexists(q) or q in (ocupados or ()):
        n += 1
        q = p.with_name(f"{p.name} {n}" if es_carpeta else f"{p.stem} {n}{p.suffix}")
    return q


def _fijas() -> list[Path]:
    """Las carpetas que Aunori necesita donde están."""
    out = [Path.home(), ruta_repo(), *carpetas_xdg()]
    try:
        f = entornos.foto()
        out += [entornos.carpeta_entorno(e) for e in f["entornos"]["entornos"]]
        out += [Path(x["carpeta"]).expanduser() for x in f["elementos"]["elementos"] if x.get("carpeta")]
    except Exception:  # noqa: BLE001 — sin datos de entornos, las demás
        pass
    return [p.resolve() for p in out if p]


def _se_puede_mover(p: Path, fijas: list[Path]) -> None:
    if any(p == f or p in f.parents for f in fijas):
        raise ValueError(idioma.t("«{cosa}» es una carpeta que Aunori necesita ahí: no la muevo. Si es un lugar, cámbialo desde su entorno.", cosa=p.name))
    if entornos._RE_CONTEXTO.match(p.name) or idioma.t("Conversaciones") in p.relative_to(Path.home().resolve()).parts:
        raise ValueError(idioma.t("«{cosa}» es parte de la memoria del lugar: no la muevo.", cosa=p.name))


# ── Lo que llega en la orden ─────────────────────────────────────────────────────────────

def _final(args: list[str]) -> tuple[list[str], str, bool]:
    """(lo demás, la carpeta de «en», si termina en «abrir»)."""
    args, abrir, en = list(args), False, ""
    if len(args) > 1 and args[-1] == "abrir":
        args.pop()
        abrir = True
    if len(args) >= 3 and args[-2] == "en":
        en = args[-1]
        args = args[:-2]
    return args, en, abrir


def _destino(clase: str = "") -> Path:
    """Donde va lo que no dice dónde: la carpeta del lugar o, en Libre y el Inicio, Documentos."""
    lugar = _lugar()
    if lugar and lugar.is_dir():
        docs = lugar / idioma.t("Documentos")
        return _permitida(docs if clase in ("documento", "hoja", "presentacion") and docs.is_dir() else lugar.resolve())
    return _permitida(_documentos().resolve())


def _carpeta(dicha: str) -> tuple[Path, bool]:
    """(la carpeta, si hay que crearla). Una nueva solo se crea dentro de una que ya está."""
    try:
        return _hallar(dicha, que_sea_carpeta=True), False
    except NoEsta:
        padre, _, nombre = dicha.strip().rstrip("/").rpartition("/")
        p = _permitida((_hallar(padre, que_sea_carpeta=True) if padre else _destino()) / _nombre(nombre))
        if os.path.lexists(p):
            raise ValueError(idioma.t("«{cosa}» no es una carpeta.", cosa=_corto(p))) from None
        return p, True


def _extension(clase: str) -> str:
    formato = str(((_asistente().ajustes().get("documentos")) or {}).get("formato") or "word")
    return _FIJAS.get(clase) or _FORMATO.get(formato, _FORMATO["word"])[clase]


def _val_crear(args: list[str]) -> dict[str, Any]:
    args, en, abrir = _final(args)
    uso = idioma.t('Uso: aunori archivos crear <documento|hoja|presentacion|texto|nota> "<nombre>" ["<contenido>"] [en "<carpeta>"] [abrir].')
    if not args:
        raise ValueError(uso)
    clase = _CLASES.get(_asistente().plano(args[0]))
    if clase:
        args = args[1:]
    if not args:
        raise ValueError(uso)
    nombre, texto = _nombre(args[0]), " ".join(args[1:]).replace("\\n", "\n")
    m = re.search(r"\.[A-Za-z0-9]{1,8}$", nombre)
    ext = m.group(0).lower() if m else ""
    if ext not in documentos.ESCRIBIR and ext not in DE_TEXTO:
        if not clase or ext in (".pdf", ".doc", ".xls", ".ppt", ".pptx", ".py", ".sh", ".js", ".html", ".desktop"):
            raise ValueError(idioma.t("No creo archivos «{ext}»: puedo hacer documentos, hojas, presentaciones, texto y notas.", ext=ext or nombre))
        ext = _extension(clase)
        nombre += ext                               # «Informe v1.2» no trae extensión, aunque tenga un punto
    if len(texto) > MAX_CONTENIDO:
        raise ValueError(idioma.t("Es demasiado texto para un solo archivo."))
    clase = {".docx": "documento", ".odt": "documento", ".xlsx": "hoja", ".ods": "hoja", ".odp": "presentacion"}.get(ext, "")
    carpeta, nueva = _carpeta(en) if en else (_destino(clase), False)
    return {"hacer": "crear", "ruta": str(_libre(carpeta / nombre)), "texto": texto, "abrir": abrir, "nueva": nueva}


def _val_carpeta(args: list[str]) -> dict[str, Any]:
    args, en, _ = _final(args)
    if not args:
        raise ValueError(idioma.t('Uso: aunori archivos carpeta "<nombre>" [en "<carpeta>"].'))
    p = _permitida((_carpeta(en)[0] if en else _destino()) / _nombre(args[0]))
    if os.path.lexists(p):
        raise ValueError(idioma.t("Ya existe «{cosa}».", cosa=_corto(p)))
    return {"hacer": "carpeta", "ruta": str(p), "nueva": False}


def _origenes(dicho: str) -> list[Path]:
    padre, _, patron = dicho.strip().rstrip("/").rpartition("/")
    if not re.search(r"[*?]", patron):
        return [_hallar(dicho)]
    carpeta = _hallar(padre, que_sea_carpeta=True) if padre else _destino()
    import fnmatch
    hay = sorted(x for x in carpeta.iterdir() if not x.name.startswith(".") and fnmatch.fnmatch(x.name.lower(), patron.lower()))
    if not hay:
        raise ValueError(idioma.t("No hay nada como «{patron}» en {carpeta}.", patron=patron, carpeta=_corto(carpeta)))
    if len(hay) > MAX_VARIOS:
        raise ValueError(idioma.t("Son {n}: hago hasta {maximo} a la vez.", n=len(hay), maximo=MAX_VARIOS))
    return [_permitida(x) for x in hay]


def _val_pasar(args: list[str], hacer: str) -> dict[str, Any]:
    if len(args) == 3 and args[1] in ("a", "en"):
        args = [args[0], args[2]]
    if len(args) != 2:
        raise ValueError(idioma.t('Uso: aunori archivos <mover|copiar> "<archivo o carpeta>" "<carpeta>".'))
    cosas, (destino, nueva) = _origenes(args[0]), _carpeta(args[1])
    fijas, pares, ocupados = _fijas() if hacer == "mover" else [], [], set()
    for x in cosas:
        if hacer == "mover":
            _se_puede_mover(x, fijas)
            if x.parent == destino:
                raise ValueError(idioma.t("«{cosa}» ya está en {carpeta}.", cosa=x.name, carpeta=_corto(destino)))
        if x.is_dir() and not x.is_symlink() and (destino == x or x in destino.parents):
            raise ValueError(idioma.t("«{cosa}» no puede ir dentro de sí misma.", cosa=x.name))
        q = _libre(destino / x.name, ocupados)
        ocupados.add(q)
        pares.append([str(x), str(q)])
    if hacer == "copiar":
        _que_quepa(cosas)
    return {"hacer": hacer, "pares": pares, "ruta": pares[0][0], "destino": str(destino), "nueva": nueva}


def _que_quepa(cosas: list[Path]) -> None:
    n = tam = 0
    for x in cosas:
        for raiz, carpetas, archivos in os.walk(x) if x.is_dir() and not x.is_symlink() else [(str(x.parent), [], [x.name])]:
            n += len(archivos) + len(carpetas)
            for a in archivos:
                try:
                    tam += os.lstat(os.path.join(raiz, a)).st_size
                except OSError:
                    pass
            if n > MAX_COPIA or tam > MAX_COPIA_BYTES:
                raise ValueError(idioma.t("Es demasiado para copiarlo así: usa el explorador de archivos."))


def _val_renombrar(args: list[str]) -> dict[str, Any]:
    if len(args) == 3 and args[1] in ("a", "como"):
        args = [args[0], args[2]]
    if len(args) != 2:
        raise ValueError(idioma.t('Uso: aunori archivos renombrar "<archivo o carpeta>" "<nombre nuevo>".'))
    x = _hallar(args[0])
    _se_puede_mover(x, _fijas())
    n = _nombre(args[1])
    if not x.is_dir() and x.suffix and not n.lower().endswith(x.suffix.lower()):
        n += x.suffix                               # la extensión no se cambia con solo decirlo: el archivo sería otro
    if n == x.name:
        raise ValueError(idioma.t("Ya se llama «{nombre}».", nombre=n))
    q = _permitida(x.with_name(n))
    if os.path.lexists(q) and not (q.exists() and x.exists() and q.samefile(x)):
        raise ValueError(idioma.t("Ya existe «{cosa}».", cosa=_corto(q)))
    return {"hacer": "renombrar", "pares": [[str(x), str(q)]], "ruta": str(x), "destino": str(x.parent), "nueva": False}


# ── Hacerlo y deshacerlo ─────────────────────────────────────────────────────────────────

def _anterior(v: dict[str, Any]) -> dict[str, Any]:
    if v["hacer"] in ("quitar", "regresar"):         # deshacer no se deshace
        return dict(v)
    if v["hacer"] in ("crear", "carpeta"):
        return {"hacer": "quitar", "rutas": [v["ruta"]], "ruta": v["ruta"], "quitar": str(Path(v["ruta"]).parent) if v["nueva"] else ""}
    if v["hacer"] == "copiar":
        rutas = [b for _, b in v["pares"]]
        return {"hacer": "quitar", "rutas": rutas, "ruta": rutas[0], "quitar": v["destino"] if v["nueva"] else ""}
    return {"hacer": "regresar", "pares": [[b, a] for a, b in v["pares"]], "ruta": v["pares"][0][1],
            "destino": str(Path(v["pares"][0][0]).parent), "quitar": v["destino"] if v["nueva"] else ""}


def _pasar(pares: list[list[str]]) -> None:
    """Mueve todos o ninguno."""
    hechos: list[list[str]] = []
    try:
        for a, b in pares:
            mismo = os.path.lexists(a) and os.path.lexists(b) and os.path.samefile(a, b)      # solo cambian las mayúsculas
            if not os.path.lexists(a):
                raise ValueError(idioma.t("Ya no está: {cosa}.", cosa=_corto(a)))
            if os.path.lexists(b) and not mismo:
                raise ValueError(idioma.t("Ya existe «{cosa}».", cosa=_corto(b)))
            Path(b).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(a, b)
            hechos.append([a, b])
    except (OSError, ValueError, shutil.Error) as ex:
        for a, b in reversed(hechos):
            shutil.move(b, a)
        raise ValueError(str(ex) if isinstance(ex, ValueError) else idioma.t("No pude moverlo: {error}.", error=getattr(ex, "strerror", None) or type(ex).__name__)) from None


def _escribir(p: Path, texto: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    os.close(os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644))      # si alguien lo creó en medio, no se pisa
    try:
        hacer = documentos.ESCRIBIR.get(p.suffix.lower())
        if hacer:
            hacer(p, texto)
        else:
            p.write_text(texto + ("\n" if texto and not texto.endswith("\n") else ""), encoding="utf-8")
    except Exception:
        p.unlink(missing_ok=True)
        raise


def _hacer(v: dict[str, Any]) -> None:
    que = v["hacer"]
    if que == "crear":
        _escribir(Path(v["ruta"]), v.pop("texto", ""))        # el contenido no se queda en el registro de acciones
        if v["abrir"]:
            _asistente()._abrir(v["ruta"])
    elif que == "carpeta":
        Path(v["ruta"]).mkdir(parents=True)
    elif que == "copiar":
        Path(v["destino"]).mkdir(exist_ok=True)
        hechas: list[str] = []
        try:
            for a, b in v["pares"]:
                if os.path.lexists(b):
                    raise FileExistsError(17, idioma.t("ya existe"), b)
                hechas.append(b)
                if Path(a).is_dir() and not Path(a).is_symlink():
                    shutil.copytree(a, b, symlinks=True)
                else:
                    shutil.copy2(a, b, follow_symlinks=False)
        except (OSError, shutil.Error) as ex:
            _quitar([b for b in hechas if not isinstance(ex, FileExistsError) or b != ex.filename])
            raise ValueError(idioma.t("No pude copiarlo: {error}.", error=getattr(ex, "strerror", None) or type(ex).__name__)) from None
    elif que == "quitar":
        if not any(os.path.lexists(r) for r in v["rutas"]):
            raise ValueError(idioma.t("Ya no está: {cosa}.", cosa=_corto(v["rutas"][0])))
        _quitar(v["rutas"])
        v["hecho"] = True
    else:
        _pasar(v["pares"])
    if v.get("quitar"):                              # la carpeta que se creó para eso, si quedó vacía
        try:
            Path(v["quitar"]).rmdir()
        except OSError:
            pass


def _quitar(rutas: list[str]) -> None:
    for r in rutas:
        if os.path.lexists(r) and not (entornos._a_papelera(Path(r)) or entornos._papelera_propia(Path(r))):
            raise ValueError(idioma.t("No pude mandar a la papelera: {cosa}.", cosa=_corto(r)))


def _quedo(v: dict[str, Any]) -> bool:
    if v["hacer"] in ("crear", "carpeta"):
        return Path(v["ruta"]).exists()
    if v["hacer"] == "quitar":
        return not any(os.path.lexists(r) for r in v["rutas"])
    return all(os.path.lexists(b) and (v["hacer"] == "copiar" or a.lower() == b.lower() or not os.path.lexists(a)) for a, b in v["pares"])


def _decir(v: Any) -> str:
    if not isinstance(v, dict):
        return ""
    if v["hacer"] == "quitar":
        return idioma.t("a la papelera") if v.get("hecho") else idioma.t("sin crear")
    if v["hacer"] in ("crear", "carpeta"):
        p = Path(v["ruta"])
        return idioma.t("«{nombre}» en {carpeta}", nombre=p.name, carpeta=_corto(p.parent))
    a, b = (Path(x) for x in v["pares"][0])
    if a.parent == b.parent and len(v["pares"]) == 1:
        return f"«{a.name}» → «{b.name}»"
    que = f"«{b.name}»" if len(v["pares"]) == 1 else idioma.t("{n} cosas", n=len(v["pares"]))
    return idioma.t("{que} a {carpeta}", que=que, carpeta=_corto(b.parent))


_COMUN: dict[str, Any] = {"area": "archivos", "leer": lambda: None, "leer_de": _anterior, "aplicar": _hacer, "verificar": _quedo, "describir": _decir}
accion(id="arch.crear", orden="crear", resumen="Archivo nuevo", validar=_val_crear,
       uso='<documento|hoja|presentacion|texto|nota> "<nombre>" ["<contenido>"] [en "<carpeta>"] [abrir]', **_COMUN)
accion(id="arch.carpeta", orden="carpeta", resumen="Carpeta nueva", uso='"<nombre>" [en "<carpeta>"]', validar=_val_carpeta, **_COMUN)
accion(id="arch.mover", orden="mover", resumen="Movido", uso='"<archivo, carpeta o Descargas/*.pdf>" "<carpeta>"',
       validar=lambda a: _val_pasar(a, "mover"), **_COMUN)
accion(id="arch.copiar", orden="copiar", resumen="Copiado", uso='"<archivo, carpeta o Descargas/*.pdf>" "<carpeta>"',
       validar=lambda a: _val_pasar(a, "copiar"), **_COMUN)
accion(id="arch.renombrar", orden="renombrar", resumen="Nombre nuevo", uso='"<archivo o carpeta>" "<nombre nuevo>"', validar=_val_renombrar, **_COMUN)


# ── Lo último que se tocó (09 §2.4): para seguir donde se dejó ───────────────────────────

MIRA, MIRA_SEGUNDOS = 6000, 0.4      # cuántos archivos y cuánto tiempo, como mucho: en una carpeta enorme, lo de arriba
_AJENAS = {"node_modules", "__pycache__", "venv", "env", "build", "dist", "target", "vendor", "site-packages"}
_A_MEDIAS = (".part", ".crdownload", ".tmp", ".swp", ".lock", ".bak", "~")


def _de_quien(dicho: str) -> list[Path]:
    """Las carpetas de un entorno (la suya y las de sus elementos), de un elemento, o la que se diga."""
    if not dicho:
        return [entornos.carpeta_aqui()]
    if dicho[0] in "/~":
        return [Path(dicho).expanduser()]
    f = entornos.foto()
    e = next((e for e in f["entornos"]["entornos"] if dicho in (e["id"], e["nombre"])), None)
    if e is None:
        x = entornos.elemento(f, dicho)
        return [Path(x["carpeta"]).expanduser()] if x.get("carpeta") else []
    suyas = [Path(x["carpeta"]).expanduser() for x in f["elementos"]["elementos"] if x["entorno"] == e["id"] and x.get("carpeta")]
    return [entornos.carpeta_entorno(e), *suyas]


def ultimos(carpetas: list[Path], cuantos: int = 5) -> list[dict[str, Any]]:
    """Los archivos cambiados hace menos, sin lo oculto, lo que generan los programas ni los CONTEXTO. Por niveles: si hay
    demasiado, queda sin ver lo más hondo."""
    import time
    from collections import deque
    limite, vistos, halla = time.monotonic() + MIRA_SEGUNDOS, 0, {}
    raices = [c for c in dict.fromkeys(carpetas) if c.is_dir() and not any(p in carpetas for p in c.parents)]
    cola = deque((c, c) for c in raices)
    while cola and vistos < MIRA and time.monotonic() < limite:
        carpeta, raiz = cola.popleft()
        try:
            cosas = list(os.scandir(carpeta))
        except OSError:
            continue
        for x in cosas:
            vistos += 1
            try:
                if x.name.startswith(".") or x.is_symlink():
                    continue
                if x.is_dir():
                    if x.name not in _AJENAS:
                        cola.append((Path(x.path), raiz))
                elif not x.name.endswith(_A_MEDIAS) and not (x.name.startswith("CONTEXTO") and x.name.endswith(".md")):
                    halla[x.path] = (x.stat().st_mtime, raiz)
            except OSError:
                continue
    ahora = time.time()
    orden = sorted(halla.items(), key=lambda k: -min(k[1][0], ahora))[:cuantos]
    return [{"nombre": Path(r).name, "ruta": r, "cuando": int(min(t, ahora)),
             "donde": " › ".join(Path(r).parent.relative_to(raiz.parent if len(raices) > 1 else raiz).parts)} for r, (t, raiz) in orden]


def recientes(args: list[str]) -> Resultado:
    n = int(args.pop()) if args and args[-1].isdigit() else 5
    lista = ultimos(_de_quien(" ".join(args)), max(1, min(n, 30)))
    return Resultado(True, "\n".join(x["nombre"] for x in lista) or idioma.t("Nada reciente en esa carpeta."), {"archivos": lista})


lectura(area="archivos", orden="recientes", resumen="Lo último que se tocó")
LECTURAS = {"recientes": recientes}
