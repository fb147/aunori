# SPDX-License-Identifier: GPL-3.0-or-later
"""Instalar y quitar apps por su nombre de siempre (13 §5.11).

  aunori apps instalar "<app>" [abrir]     de los repositorios o, si no está, de AUR
  aunori apps quitar "<app>"               con lo que ya nadie más usa
  aunori apps disponibles "<nombre>"       las que se llaman así y no están: lo que ofrece el buscador (05 §12)

Las dos trabajan a la vista, en una terminal que enseña lo que cambia y pide la contraseña: Aunori nunca la ve. Al
terminar, la terminal llama a «apps terminado», que comprueba si de verdad quedó, avisa y, si se pidió, abre la app."""

from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from . import abrir, accesos, acciones, idioma, sin_app
from .acciones import accion
from .base import Resultado, config_dir, lanzar, ruta_repo
from .base import abrir as abrir_archivo


def _correr(cmd: list[str], espera: float = 20) -> subprocess.CompletedProcess[str]:
    """Una consulta al gestor de paquetes, siempre en inglés para poder leerla."""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=espera, stdin=subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.TimeoutExpired):
        return subprocess.CompletedProcess(cmd, 127, "", "")


# ── Qué paquete es ───────────────────────────────────────────────────────────────────────

def conocidas() -> list[dict[str, Any]]:
    """Las propias primero, luego las de fábrica."""
    out: list[dict[str, Any]] = []
    for ruta in (config_dir() / "personal" / "programas.json", ruta_repo() / "plantillas" / "programas.json"):
        try:
            lista = json.loads(ruta.read_text(encoding="utf-8")).get("programas") or []
        except (OSError, ValueError, AttributeError):
            continue
        out += [p for p in lista if isinstance(p, dict) and p.get("nombre") and p.get("paquetes")]
    return out


def _nombres(p: dict[str, Any]) -> list[str]:
    return [abrir.plano(x) for x in (p["nombre"], *(p.get("dicen") or []))]


def _en_repos(paquete: str) -> bool:
    return _correr(["pacman", "-Si", "--", paquete]).returncode == 0


def _en_aur(paquete: str) -> dict[str, Any] | None:
    """Sus votos y si alguien lo cuida; None si no está (o no hay paru, o no hay red)."""
    if not shutil.which("paru"):
        return None
    r = _correr(["paru", "-Si", "--aur", "--", paquete])
    campos = dict(re.findall(r"^([A-Z][\w -]*?)\s*: (.*)$", r.stdout, re.M))
    if r.returncode != 0 or campos.get("Name") != paquete:
        return None
    return {"votos": int(campos.get("Votes") or 0), "cuida": campos.get("Maintainer") not in (None, "", "None")}


def instalado(paquete: str) -> bool:
    return _correr(["pacman", "-Qq", "--", paquete]).returncode == 0


def _limpio(dicho: str) -> str:
    q = re.sub(r"^(?:el|la|los|las|un|una|the|a|an)\s+", "", abrir.plano(dicho))
    return re.sub(r"^(?:app|aplicacion|programa|navegador|paquete|application|program|browser|package)\s+(?:de\s+|llamad[oa]\s+)?", "", q) or q


def _de_lista(p: dict[str, Any]) -> dict[str, Any]:
    base = {"nombre": p["nombre"], "nota": p.get("nota") or "", "conocida": True, "votos": 0, **{k: p[k] for k in ("uso", "inicia") if p.get(k)}}
    repos = next((x for x in p["paquetes"] if _en_repos(x)), "")
    if repos:
        return {**base, "paquete": repos, "via": "pacman"}
    if not shutil.which("paru"):
        raise ValueError(idioma.t("{app} no está en los repositorios de tu sistema: está en AUR, y para eso falta paru.", app=p["nombre"]))
    # si hay varios, el primero que exista de verdad; con uno solo (o sin red) no hace falta preguntar
    return {**base, "paquete": next((x for x in p["paquetes"] if _en_aur(x)), p["paquetes"][0]) if len(p["paquetes"]) > 1 else p["paquetes"][0], "via": "paru"}


def buscar(dicho: str) -> dict[str, Any]:
    """La app que se nombró: {nombre, paquete, via, conocida, votos, nota}. ValueError si no hay, con las que se parecen."""
    q = _limpio(dicho)
    if not q or not re.fullmatch(r"[\w .+@-]{1,80}", dicho.strip()):
        raise ValueError(idioma.t("Di el nombre de la app."))
    lista = conocidas()
    exacta = next((p for p in lista if q in _nombres(p)), None)
    if exacta:
        return _de_lista(exacta)
    # el nombre del paquete tal cual, o con guiones: «gnome calculator» → gnome-calculator
    posibles = [x for x in dict.fromkeys((dicho.strip().lower(), q.replace(" ", "-"), q.replace(" ", ""))) if re.fullmatch(r"[a-z0-9][a-z0-9+._@-]*", x)]
    suelta = {"nombre": dicho.strip(), "nota": "", "conocida": True, "votos": 0}
    repos = next((x for x in posibles if _en_repos(x)), "")
    if repos:
        return {**suelta, "paquete": repos, "via": "pacman"}
    parecida, parecidas = abrir._mejores(q, [(_nombres(p), p) for p in lista])
    if parecida:
        return _de_lista(parecida)
    for x in posibles:
        aur = _en_aur(x)
        if aur:
            return {**suelta, "paquete": x, "via": "paru", "conocida": False, **aur}
    nombres = [p["nombre"] for p in parecidas]
    if len(q) > 2 and posibles:                     # los que llevan ese nombre, los más cortos primero
        nombres += sorted((x for x in _correr(["pacman", "-Ssq", "--", re.escape(posibles[-1])]).stdout.split() if posibles[-1] in x), key=len)[:4]
    raise ValueError(idioma.t("No encuentro «{app}» para instalar. Se parecen: {lista}.", app=dicho, lista=", ".join(dict.fromkeys(nombres))) if nombres
                     else idioma.t("No encuentro «{app}» para instalar.", app=dicho))


def disponibles(args: list[str]) -> Resultado:
    """Para el buscador, mientras se escribe: rápido y sin internet. Las conocidas que se llaman así y no están, y el
    paquete de los repositorios que se llame justo así."""
    q = _limpio(" ".join(args))
    if len(q) < 2:
        return Resultado(True, "", {"apps": []})
    puestos = set(_correr(["pacman", "-Qq"]).stdout.split())
    def pega(p: dict[str, Any]) -> bool:
        return any(n.startswith(q) or (len(q) > 2 and f" {q}" in n) for n in _nombres(p))
    apps: dict[str, dict[str, str]] = {}
    exacta = False
    for p in conocidas():
        if pega(p):
            exacta = exacta or q in _nombres(p)
            if not puestos & set(p["paquetes"]):
                apps.setdefault(p["nombre"], {"nombre": p["nombre"], "nota": idioma.t(p["nota"]) if p.get("nota") else "", "icono": p["paquetes"][0].removesuffix("-bin")})
    suelto = q.replace(" ", "-")
    if not exacta and len(q) > 2 and suelto not in puestos and re.fullmatch(r"[a-z0-9][a-z0-9+._-]*", suelto):
        r = _correr(["pacman", "-Si", "--", suelto])
        m = re.search(r"^Description\s*: (.+)$", r.stdout, re.M) if r.returncode == 0 else None
        if m:
            apps.setdefault(suelto, {"nombre": suelto, "nota": m[1], "icono": suelto})
    return Resultado(True, "", {"apps": list(apps.values())[:4]})


def conocida(dicho: str) -> bool:
    """¿Se sabe qué paquete es sin preguntar a internet? Para las frases que se entienden sin IA (13 §6)."""
    q = _limpio(dicho)
    return any(q in _nombres(p) for p in conocidas()) or bool(re.fullmatch(r"[a-z0-9][a-z0-9+.-]*", q) and _en_repos(q))


# ── La terminal ──────────────────────────────────────────────────────────────────────────

def _carpeta() -> Path:
    d = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}") / "aunori" / "programas"
    d.mkdir(parents=True, exist_ok=True)
    return d


# Pacman no admite dos a la vez: la segunda terminal espera su turno. Cerrar la ventana a la mitad también cuenta como
# terminar. Si salió bien se cierra sola; si no, se queda para poder leer qué pasó.
_GUION = r"""dice=$1 espera=$2 bien=$3 mal=$4 cierra=$5 candado=$6 aunori=$7 id=$8; shift 8
fin() { "$aunori" apps terminado "$id" "$1" >/dev/null 2>&1; }
trap 'fin 129; exit 129' HUP TERM
trap : INT
printf '%s\n\n' "$dice"
exec 9>"$candado"
if ! flock -n 9; then printf '%s\n\n' "$espera"; flock 9 || { fin 130; exit 130; }; fi
"$@" 9>&-; c=$?
exec 9>&-
if [ $c -eq 0 ]; then printf '\n%s\n' "$bien"; else printf '\n%s\n' "$mal"; fi
trap - HUP TERM
fin $c
if [ $c -eq 0 ]; then sleep 3; else read -r -p "$cierra " _; fi
exit $c"""


def _terminal(titulo: str, dice: str, orden: list[str], trabajo: dict[str, Any]) -> None:
    id_ = secrets.token_hex(4)
    f = _carpeta() / f"{id_}.json"
    f.write_text(json.dumps({**trabajo, "origen": acciones.origen_de_ahora}, ensure_ascii=False), encoding="utf-8")
    if abrir._sin_sistema():                        # en las pruebas no se abre ninguna terminal
        return
    lanzar(["kitty", "--title", titulo, "sh", "-c", _GUION, "aunori", dice, idioma.t("Hay otra instalación en marcha: espero a que termine."), idioma.t("Listo."),
            idioma.t("No terminó: lo de arriba dice por qué. Si dice «404», actualiza el sistema y prueba otra vez."), idioma.t("Intro para cerrar."),
            str(_carpeta() / "turno"), str(ruta_repo() / "motor" / "bin" / "aunori"), id_, *orden])


# ── Instalar ─────────────────────────────────────────────────────────────────────────────

def _val_instalar(args: list[str]) -> dict[str, Any]:
    from . import juegos
    archivo = unquote(args[-1].removeprefix("file://")) if len(args) > 1 and args[-1].startswith("file://") else ""      # el que se quería abrir (sin_app.py)
    args = args[:-1] if archivo else args
    al_final = len(args) > 1 and args[-1].lower() in ("abrir", "open")
    dicho = " ".join(args[:-1] if al_final else args).strip()
    if not dicho:
        raise ValueError(idioma.t('Uso: aunori apps instalar "<app>" [abrir].'))
    tienda = next((t for t in juegos.tiendas([]) if _limpio(dicho) in (t["id"], abrir.plano(t["nombre"]))), None)
    if tienda:                                      # Steam y las demás tiendas saben lo suyo (multilib, el módulo)
        return {"tienda": juegos._validar_instalar([tienda["id"]]), "nombre": tienda["nombre"], "via": "tienda", "conocida": True, "nota": "", "votos": 0, "abrir": False}
    v = buscar(dicho)
    if instalado(v["paquete"]):
        raise ValueError(idioma.t("«{app}» ya está en tu equipo.", app=v["nombre"]))
    return {**v, "abrir": al_final, "archivo": archivo}


def _instalar(v: dict[str, Any]) -> None:
    if v["via"] == "tienda":
        from . import juegos
        juegos._instalar(v["tienda"])
        return
    aur = v["via"] == "paru"
    dice = idioma.t("Aunori: instalar «{app}». Pide tu contraseña y te enseña lo que va a instalar.", app=v["nombre"])
    if aur:
        dice += "\n" + idioma.t("Viene de AUR: lo mantiene la comunidad, no tu distribución. Puede tardar unos minutos.")
    orden = ["paru", "-S", "--needed", *(["--skipreview"] if v["conocida"] else []), "--", v["paquete"]] if aur else ["sudo", "pacman", "-S", "--needed", "--", v["paquete"]]
    if v.get("uso"):                                # LibreOffice: en el idioma de la persona, con su corrector y sus letras
        from . import modulos
        orden = modulos.orden_uso(v["uso"])
    _terminal(idioma.t("Instalar «{app}»", app=v["nombre"]), dice, orden,
              {"que": "instalar", "nombre": v["nombre"], "paquete": v["paquete"], "abrir": v["abrir"], "archivo": v.get("archivo", ""), "inicia": v.get("inicia", "")})


def _aviso_instalar(v: dict[str, Any], _origen: str) -> str:
    partes = [idioma.t(v["nota"]) if v["nota"] else ""]
    if v["via"] == "paru":
        partes.append(idioma.t("Viene de AUR, que mantiene la comunidad.") if v["conocida"] else
                      idioma.t("Viene de AUR y no la conozco: tiene {n} votos.", n=v["votos"]) + ("" if v.get("cuida") else " " + idioma.t("Nadie la cuida ahora.")))
    return " ".join([*(x for x in partes if x), idioma.t("Escribe tu contraseña en la terminal.")])


accion(id="apps.instalar", area="apps", orden="instalar", resumen="Instalación en una terminal", uso='"<app>" [abrir]', validar=_val_instalar, leer=lambda: None,
       aplicar=_instalar, verificar=lambda v: True, deshacible=False, inocua=True, avisar=_aviso_instalar,
       pedir_si=lambda v: not v["conocida"],         # una de AUR que nadie revisó: se pregunta, con sus votos
       describir=lambda v: v["nombre"] if isinstance(v, dict) else "", nota="también las que no trae el sistema, como Chrome; «abrir» la abre al terminar")


# ── Quitar ───────────────────────────────────────────────────────────────────────────────

def de_aunori() -> set[str]:
    """Lo que Aunori necesita para funcionar: no se quita, ni como dependencia de otra."""
    out: set[str] = set()
    for f in ("base.txt", "aur.txt"):
        try:
            out |= {x.split("#")[0].strip() for x in (ruta_repo() / "paquetes" / f).read_text(encoding="utf-8").splitlines()}
        except OSError:
            pass
    return out - {""}


def _acceso(id_: str) -> Path | None:
    return next((d / id_ for d in accesos.carpetas() if (d / id_).exists()), None)


def quitable(dicho: str) -> bool:
    """¿Es justo el nombre de una app instalada? Solo así vale «borra zen» sin pasar por la IA: «borra la nota» no es una app."""
    q = _limpio(dicho)
    return any(q in a["nombres"] for a in abrir.instaladas()) or any(q in _nombres(p) and any(map(instalado, p["paquetes"])) for p in conocidas())


def _val_quitar(args: list[str]) -> dict[str, Any]:
    dicho = " ".join(args).strip()
    if not dicho:
        raise ValueError(idioma.t('Uso: aunori apps quitar "<app>".'))
    app = abrir.resolver_app(_limpio(dicho))
    if app.get("juego"):
        raise ValueError(idioma.t("«{app}» es un juego: se quita desde su tienda.", app=app["nombre"]))
    f = _acceso(app["id"])
    v = {"nombre": app["nombre"], "navegador": bool(app.get("navegador")), "id": app["id"], "tambien": [], "sola": False}
    if f and "flatpak" in f.parts:
        return {**v, "paquete": app["id"].removesuffix(".desktop"), "via": "flatpak"}
    r = _correr(["pacman", "-Qqo", "--", str(f)]) if f else None
    if not r or r.returncode != 0 or not r.stdout.strip():
        raise ValueError(idioma.t("«{app}» no vino de un paquete, así que no la puedo quitar.", app=app["nombre"]) + (f" ({f})" if f else ""))
    paquete, suyos = r.stdout.split()[0], de_aunori()
    if paquete in suyos:
        raise ValueError(idioma.t("Aunori necesita «{app}» para funcionar: no la quito.", app=app["nombre"]))
    r = _correr(["pacman", "-Rsp", "--print-format", "%n", "--", paquete])
    if r.returncode != 0:                           # «removing X breaks dependency 'X' required by Y»
        quien = sorted(set(re.findall(r"required by (\S+)", r.stderr + r.stdout)))
        raise ValueError(idioma.t("«{app}» no se puede quitar: la necesita {lista}.", app=app["nombre"], lista=", ".join(quien[:4])) if quien
                         else idioma.t("El sistema no deja quitar «{app}».", app=app["nombre"]))
    otros = [x for x in r.stdout.split() if x != paquete]
    sola = bool(set(otros) & suyos)                 # arrastraría algo de Aunori: se quita solo ella
    return {**v, "paquete": paquete, "via": "pacman", "tambien": [] if sola else otros, "sola": sola}


def _quitar(v: dict[str, Any]) -> None:
    dice = idioma.t("Aunori: quitar «{app}». Pide tu contraseña y te enseña lo que va a quitar. Tus archivos se quedan.", app=v["nombre"])
    orden = ["flatpak", "uninstall", v["paquete"]] if v["via"] == "flatpak" else ["sudo", "pacman", "-R" if v["sola"] else "-Rs", "--", v["paquete"]]
    _terminal(idioma.t("Quitar «{app}»", app=v["nombre"]), dice, orden,
              {"que": "quitar", "nombre": v["nombre"], "paquete": v["paquete"], "via": v["via"], "navegador": v["navegador"], "id": v["id"]})


def _aviso_quitar(v: dict[str, Any], _origen: str) -> str:
    otros = [a for a in abrir.instaladas() if a.get("navegador") and a["id"] != v["id"]] if v["navegador"] else []
    partes = [idioma.t("Es el único navegador que tienes ahora.") if v["navegador"] and not otros else "", idioma.t("Escribe tu contraseña en la terminal.")]
    return " ".join(x for x in partes if x)


accion(id="apps.quitar", area="apps", orden="quitar", resumen="Desinstalación en una terminal", uso='"<app>"', validar=_val_quitar, leer=lambda: None,
       aplicar=_quitar, verificar=lambda v: True, deshacible=False, inocua=True, avisar=_aviso_quitar,
       describir=lambda v: v["nombre"] if isinstance(v, dict) else "", nota="la desinstala; para cerrarla es «apps cerrar»")


# ── Al terminar ──────────────────────────────────────────────────────────────────────────

def _su_acceso(paquete: str) -> str:
    """El id del acceso con el que se abre lo recién instalado; vacío si no trae ninguno (una orden de terminal)."""
    todos = accesos.todos()
    ids = [Path(x).name for x in _correr(["pacman", "-Qlq", "--", paquete]).stdout.splitlines() if x.endswith(".desktop") and "/applications/" in x]
    vistos = [i for i in ids if i in todos and not accesos.oculta(todos[i])]
    return next((i for i in vistos if i.removesuffix(".desktop").startswith(paquete.split("-")[0])), vistos[0] if vistos else "")


def _roles() -> None:
    """Super + Z y los demás roles eligen de nuevo entre lo que hay."""
    from . import preferencias
    if not abrir._sin_sistema():
        preferencias._hypr_generar()


def _a_quien_lo_pidio(t: dict[str, Any], texto: str, acceso: str, bien: bool) -> None:
    """El asistente, si se le pidió a él y está libre; si no, un aviso, con «Abrir» si hay qué abrir."""
    if t.get("origen") == "asistente":
        from . import asistente_servicio
        try:
            if asistente_servicio.enviar(["terminado", texto], arrancar=False, espera=2).get("ok"):
                return
        except (OSError, ValueError):
            pass
    if abrir._sin_sistema() or not shutil.which("notify-send"):
        return
    cmd = ["notify-send", "-a", "Aunori", "-i", "system-software-install" if bien else "dialog-warning", texto]
    if acceso and not t.get("abrir"):
        lanzar(["sh", "-c", 'r=$("$@"); [ "$r" = abrir ] && exec "$AUNORI" apps abrir "$ID"', "sh", *cmd, "-A", f"abrir={idioma.t('Abrir')}"],
               env={**os.environ, "AUNORI": str(ruta_repo() / "motor" / "bin" / "aunori"), "ID": acceso.removesuffix(".desktop")})
    else:
        lanzar(cmd)


def terminado(args: list[str]) -> Resultado:
    """La terminal acabó: ¿quedó? Se pregunta al sistema, no a la terminal."""
    if len(args) != 2 or not re.fullmatch(r"[0-9a-f]{8}", args[0]):
        raise ValueError(idioma.t("Esa orden la usa la terminal de las instalaciones."))
    f = _carpeta() / f"{args[0]}.json"
    try:
        t = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError(idioma.t("Esa instalación ya terminó.")) from None
    f.unlink(missing_ok=True)
    app, instalar = t["nombre"], t["que"] == "instalar"
    esta = _acceso(t["id"]) is not None if t.get("via") == "flatpak" else instalado(t["paquete"])
    if esta != instalar:
        texto = idioma.t("«{app}» no se instaló.", app=app) if instalar else idioma.t("«{app}» no se quitó: sigue en tu equipo.", app=app)
        _a_quien_lo_pidio(t, texto, "", False)
        return Resultado(True, texto, {"quedo": False})
    _roles()
    acceso = _su_acceso(t["paquete"]) if instalar else ""
    if instalar:
        texto = idioma.t("Listo: ya tienes «{app}».", app=app)
        if t.get("archivo") and Path(t["archivo"]).exists():      # lo que se quería abrir cuando faltaba la app
            abrir_archivo(t["archivo"])
            acceso = ""
        if t.get("inicia"):                                       # una IA: falta entrar con la cuenta, y eso se hace en su terminal
            texto += " " + idioma.t("Falta entrar con tu cuenta: se abre en una terminal.")
            if not abrir._sin_sistema():
                lanzar(["kitty", "--title", app, t["inicia"]])
        if t.get("abrir") and acceso:
            r = acciones.ejecutar(acciones.buscar("apps", "abrir"), [acceso.removesuffix(".desktop")], t.get("origen") or "cli")
            texto = idioma.t("Listo: ya tienes «{app}», y te la abrí.", app=app) if r.ok else texto
            t["abrir"] = r.ok
    else:
        texto = idioma.t("Listo: quité «{app}».", app=app)
        queda = accesos.leer(_acceso(accesos.abre_con("x-scheme-handler/https")) or Path("/")) if t.get("navegador") else {}
        if queda:
            texto += " " + idioma.t("Tus enlaces ahora se abren con {app}.", app=accesos.nombre(queda, "?"))
    _a_quien_lo_pidio(t, texto, acceso, True)
    return Resultado(True, texto, {"quedo": True, "acceso": acceso})


LECTURAS = {"terminado": terminado, "disponibles": disponibles, "sin-app": sin_app.sin_app}
