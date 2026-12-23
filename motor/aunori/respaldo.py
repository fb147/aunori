# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «respaldo» (08 §9): copia cifrada y con versiones de las carpetas que la persona elija.

Apagado de fábrica. restic hace el trabajo (restic.py); la clave va al llavero («respaldo») y nunca a un archivo ni a la
línea de órdenes. El destino es una carpeta (un disco externo, una de la red) o «drive» (Google Drive por rclone).

  aunori respaldo carpetas <ruta,ruta,…>     qué (más «aunori» para ~/.config/aunori)
  aunori respaldo destino <carpeta|drive>    si ahí ya hay un respaldo, se usa ese (con su clave)
  aunori respaldo cuando <manual|diario|semanal>
  aunori respaldo activar <sí|no>            al activar: abre el que haya o crea uno
  aunori respaldo ahora [--aqui]             va en su propia unidad: cerrar la ventana no la corta; --aqui la espera
  aunori respaldo recuperar <versión> <ruta> [--aqui]      a ~/Recuperado/<fecha>, igual que «ahora»
  aunori respaldo detener | estado | versiones | archivos <versión> [carpeta]
  aunori respaldo clave [copiar] | clave-guardada | usar-clave      la última la lee de la entrada estándar, nunca de la orden
  aunori respaldo elegir <destino|carpeta>   lo mismo que «destino» o sumar a «carpetas», con el selector

La programada la empieza aunori-sesion (al_paso) en el primer minuto en que toca y se puede.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from . import idioma, preferencias, restic
from .acciones import lectura
from .base import Resultado, ahora_iso, avisar, carpetas_xdg, con_corriente, config_dir, ejecutar, escribir_json, interfaz, state_dir

preferencias.FABRICA["respaldo"] = {"activo": False, "carpetas": [], "destino": "", "cuando": "diario"}
CADA = {"diario": dt.timedelta(hours=20), "semanal": dt.timedelta(days=6, hours=20)}
ESPERA_TRAS_FALLO = dt.timedelta(hours=1)
CADA_LIMPIEZA, CADA_REVISION, ATRASO = dt.timedelta(days=7), dt.timedelta(days=30), dt.timedelta(days=7)
UNIDAD = "aunori-copia"
AL_ENTRAR = 300                                    # segundos: recién entrada la sesión, el disco es de la persona
FUERA = ("**/.cache", "**/node_modules", "**/__pycache__", "**/*.tmp", "**/.Trash-*", "**/lost+found")
DE_LA_RED = ("fuse.rclone", "fuse.gvfsd-fuse", "fuse.sshfs", "fuse.portal", "nfs", "nfs4", "cifs")
_NACIO = time.monotonic()


def conf() -> dict[str, Any]:
    return preferencias.seccion("respaldo")


def _estado_ruta() -> Path:
    return state_dir() / "respaldo.json"


def _leer_estado() -> dict[str, Any]:
    try:
        d = json.loads(_estado_ruta().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _anotar(**cambios: Any) -> dict[str, Any]:
    e = {**_leer_estado(), **cambios}
    escribir_json(_estado_ruta(), e)
    return e


def _hace(e: dict[str, Any], clave: str) -> dt.timedelta | None:
    """Cuánto pasó desde esa marca; None si no la hay o quedó en el futuro (el reloj cambió)."""
    try:
        t = dt.datetime.now().astimezone() - dt.datetime.fromisoformat(e[clave])
    except (KeyError, TypeError, ValueError):
        return None
    return t if t >= dt.timedelta(0) else None


def _ruta(x: str) -> str:
    return str(config_dir() if x == "aunori" else Path(x).expanduser())


def _rutas(c: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Las que se copian, y las elegidas que ya no existen."""
    todas = [_ruta(x) for x in c["carpetas"]]
    return [x for x in todas if Path(x).exists()], [x for x in todas if not Path(x).exists()]


def nombres(rutas: list[str]) -> dict[str, str]:
    """Cómo se llama cada carpeta para la persona; dos que se llaman igual dicen además dónde están."""
    def corto(x: str) -> str:
        return idioma.t("Datos de Aunori") if _ruta(x) == str(config_dir()) else (Path(x).name or x)
    veces = [corto(x) for x in dict.fromkeys(rutas)]
    return {x: corto(x) if veces.count(corto(x)) < 2 else f"{corto(x)} · {Path(x).parent.name or '/'}" for x in rutas}


# ── La clave ─────────────────────────────────────────────────────────────────────────────

def _clave() -> str:
    """La del llavero, o «» si no hay ninguna. Si el llavero no contesta, falla: confundirlo con «no hay» pisaría la buena."""
    from . import cuentas
    return cuentas.llave("respaldo", pedir=True)


def _clave_nueva() -> str:
    """Se va a copiar a mano y a escribir en otro equipo: en grupos y sin letras que se confundan (119 bits)."""
    import secrets
    return "-".join("".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(4)) for _ in range(6))


def _guardar_clave(nueva: str, vieja: str) -> None:
    """La anterior nunca se pierde: abre las copias que se hicieron con ella."""
    from . import cuentas
    if vieja and vieja != nueva:
        cuentas._llave_poner(f"respaldo-antes-{dt.datetime.now():%Y-%m-%d-%H%M%S}", vieja)
    cuentas._llave_poner("respaldo", nueva)
    if cuentas.llave("respaldo") != nueva:
        raise RuntimeError(idioma.t("El llavero no guardó la clave: no se activó nada."))


# ── El destino ───────────────────────────────────────────────────────────────────────────

def _drive_listo() -> bool:
    if not shutil.which("rclone"):
        return False
    if (config_dir() / "rclone.conf").exists():
        return True
    from . import cuentas
    g = cuentas.estado_cuentas()["google"]
    return bool(g.get("conectada") and g.get("servicios", {}).get("drive"))


_MIRADA: dict[str, Any] = {"hilo": None}


def _conectado(destino: str) -> bool:
    """¿Está el disco? Una carpeta de la red cuyo servidor se fue deja colgado a quien la mire: se mira en un hilo, que
    aunori-sesion no se puede parar."""
    if destino == "drive":
        return True
    if _MIRADA["hilo"] is not None and _MIRADA["hilo"].is_alive():
        return False
    visto: list[bool] = []
    _MIRADA["hilo"] = h = threading.Thread(target=lambda: visto.append(Path(destino).is_dir()), daemon=True)
    h.start()
    h.join(timeout=5)
    return bool(visto and visto[0])


def _asegurar_rclone(destino: str) -> None:
    if destino == "drive" and not (config_dir() / "rclone.conf").exists():
        from . import sincronizar
        sincronizar.preparar_rclone()


def _mirar(destino: str) -> str:
    """Qué hay ahí: «listo» (la clave lo abre), «otra» (hay uno con otra clave) o «nada»."""
    if destino != "drive" and not (Path(restic.lugar(destino)) / "config").exists():
        return "nada"
    try:
        restic.correr(destino, "cat", "config", "--no-lock", limite=120, clave=None if _clave() else "?")
        return "listo"
    except restic.Falla as e:
        if e.codigo in (restic.SIN_REPO, restic.CLAVE_MALA):
            return "nada" if e.codigo == restic.SIN_REPO else "otra"
        raise


def _abrir(destino: str, crear: bool) -> str:
    _asegurar_rclone(destino)
    que = _mirar(destino)
    if que == "nada" and crear:
        if not _clave():
            _guardar_clave(_clave_nueva(), "")
            _anotar(clave_guardada=False)
        restic.correr(destino, "init")
        que = "listo"
    _anotar(abierto=destino if que == "listo" else "", pide_clave=destino if que == "otra" else "")
    return que


def _mismo_disco(destino: str) -> bool:
    """¿Está en el mismo disco que los archivos de la persona? Entonces, si falla, se van los dos."""
    if destino == "drive":
        return False
    donde = [ejecutar(["findmnt", "-nvo", "SOURCE", "-T", x], timeout=5).stdout.strip() for x in (destino, str(Path.home()))]
    return bool(donde[0]) and donde[0] == donde[1]


# ── Configurar ───────────────────────────────────────────────────────────────────────────

def _dentro(destino: str, carpetas: list[str]) -> bool:
    """¿El destino está dentro de algo que se respalda? Se copiaría a sí mismo cada vez."""
    if not destino or destino == "drive":
        return False
    p = Path(destino).expanduser().resolve()
    return any(Path(_ruta(x)).resolve() in (p, *p.parents) for x in carpetas)


def _v_carpetas(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) != 1:
        raise ValueError(idioma.t("Uso: aunori respaldo carpetas <ruta,ruta,…> (y «aunori» para los datos de Aunori)."))
    l = list(dict.fromkeys(x.strip() for x in args[0].split(",") if x.strip()))
    if antes.get("activo") and not l:
        raise ValueError(idioma.t("El respaldo está activo: deja al menos una carpeta o apágalo primero."))
    # una que ya estaba elegida y desapareció se puede quedar: quizá vuelva (un disco), y se avisa al copiar
    malas = [x for x in l if x != "aunori" and x not in antes["carpetas"] and not Path(x).expanduser().is_dir()]
    if malas:
        raise ValueError(idioma.t("No existe la carpeta «{carpeta}».", carpeta=malas[0]))
    if _dentro(antes["destino"], l):
        raise ValueError(idioma.t("El destino no puede estar dentro de lo que se respalda."))
    antes["carpetas"] = l
    return antes


def _v_destino(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) != 1:
        raise ValueError(idioma.t("Uso: aunori respaldo destino <carpeta|drive>."))
    if not restic.hay():
        raise ValueError(idioma.t("Falta restic: instálalo desde Ajustes › Respaldo."))
    d = args[0]
    if d == "drive":
        if not _drive_listo():
            raise ValueError(idioma.t("Para Drive, primero conecta Google con Drive en Ajustes › Cuentas."))
    else:
        p = Path(d).expanduser()
        if p.name == "aunori-respaldo" and (p / "config").exists():
            p = p.parent                        # se eligió el respaldo mismo en vez de la carpeta que lo tiene
        if not p.is_dir():
            raise ValueError(idioma.t("No existe «{ruta}». Conecta el disco y elige una carpeta en él.", ruta=d))
        if not os.access(p, os.W_OK):
            raise ValueError(idioma.t("No se puede escribir en «{ruta}».", ruta=d))
        if p.resolve() == Path.home().resolve():
            raise ValueError(idioma.t("Elige un disco o una carpeta aparte, no tu carpeta personal."))
        d = str(p.absolute())
        if _dentro(d, antes["carpetas"]):
            raise ValueError(idioma.t("El destino no puede estar dentro de lo que se respalda."))
    antes["destino"] = d
    return antes


def _v_cuando(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) != 1 or args[0] not in ("manual", *CADA):
        raise ValueError(idioma.t("Elige: manual, diario o semanal."))
    antes["cuando"] = args[0]
    return antes


def _v_activar(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    si = preferencias._si(args[0]) if args else True
    if si:
        if not restic.hay():
            raise ValueError(idioma.t("Falta restic: instálalo desde Ajustes › Respaldo."))
        if not antes["carpetas"]:
            raise ValueError(idioma.t("Primero elige qué carpetas respaldar."))
        if not antes["destino"]:
            raise ValueError(idioma.t("Primero elige dónde guardar el respaldo."))
        if not _conectado(antes["destino"]):
            raise ValueError(idioma.t("El disco del respaldo no está conectado."))
    antes["activo"] = si
    return antes


def _despues_destino(c: dict[str, Any]) -> None:
    if c["destino"] and _conectado(c["destino"]) and _abrir(c["destino"], crear=c["activo"]) == "otra" and c["activo"]:
        raise RuntimeError(idioma.t("Ahí ya hay un respaldo hecho con otra clave. Para usarlo, apaga primero este."))


def _despues_activar(c: dict[str, Any]) -> None:
    if not c["activo"]:
        restic.detener()
    elif _abrir(c["destino"], crear=True) == "otra":
        raise RuntimeError(idioma.t("Ahí ya hay un respaldo hecho con otra clave: escríbela en «Dónde» para usarlo."))
    else:
        e = _anotar(desde=ahora_iso(), ultimo_intento="", ultimo_error="", aviso="", aviso_dia="")
        if (_toca(c, e) or not e.get("ultimo_ok")) and not _espera(c) and os.environ.get("AUNORI_SIN_SISTEMA") != "1":
            _aparte("ahora")                           # la primera, a la vista; si ahora no se puede, la empieza al_paso


def _desc(v: Any) -> str:
    if not isinstance(v, dict):
        return str(v)
    if not v["activo"]:
        return (idioma.n(len(v["carpetas"]), "apagado · 1 carpeta elegida", "apagado · {n} carpetas elegidas")
                if v["carpetas"] else idioma.t("apagado"))
    donde = "Google Drive" if v["destino"] == "drive" else v["destino"]
    return idioma.n(len(v["carpetas"]), "1 carpeta → {donde}, {cuando}", "{n} carpetas → {donde}, {cuando}",
                    donde=donde, cuando=idioma.t(v["cuando"]))


for _o, _f, _u, _d in (("carpetas", _v_carpetas, "<ruta,ruta,…>", None), ("cuando", _v_cuando, "<manual|diario|semanal>", None),
                       ("destino", _v_destino, "<carpeta|drive>", _despues_destino), ("activar", _v_activar, "<sí|no>", _despues_activar)):
    preferencias._cambio_seccion(f"respaldo.{_o}", "respaldo", _o, "Respaldo", _u, "respaldo", _f, despues=_d, describir=_desc)


# ── Lo que tarda: en su propia unidad, una a la vez ──────────────────────────────────────

def _aparte(*args: str, programado: bool = False) -> Resultado:
    """No es parte de la ventana, la terminal ni el asistente que lo pidió. Al cerrar la sesión o apagar llega un SIGINT
    solo al motor, que deja a restic (y a rclone, que lo lleva) soltar el candado del respaldo."""
    if restic.avance():
        return Resultado(False, idioma.t("El respaldo ya está trabajando: espera a que termine."))
    aunori = shutil.which("aunori") or str(Path.home() / ".local/bin/aunori")
    restic.decir(fase="empezando")                     # que se vea desde el clic
    r = ejecutar(["systemd-run", "--user", "--collect", "--quiet", "--expand-environment=no", f"--unit={UNIDAD}", "--description=Aunori: respaldo", "-p", "Nice=15",
                  "-p", "IOSchedulingClass=idle", "-p", "CPUWeight=20", "-p", "KillMode=mixed", "-p", "KillSignal=SIGINT", "-p", "TimeoutStopSec=20",
                  *(["--setenv=GOMAXPROCS=2"] if programado else []),          # sola y callada: sin despertar los ventiladores
                  aunori, "respaldo", *args, "--aqui", "--origen", "sesion"], timeout=15)
    if r.returncode != 0:
        restic.decir(fase="")
        return Resultado(False, idioma.t("No se pudo empezar el respaldo: {error}", error=(r.stderr.strip().splitlines() or ["?"])[-1][:160]))
    return Resultado(True, idioma.t("Trabajando: sigue solo hasta terminar."), {"en_marcha": True})


def _con_turno(hacer: Any) -> Resultado:
    with contextlib.suppress(ValueError):              # quien lo lanzó pudo dejar el corte apagado, y entonces no llegaría
        signal.signal(signal.SIGINT, signal.default_int_handler)
    with restic.turno(espera=1.0) as mio:
        if not mio:
            return Resultado(False, idioma.t("El respaldo ya está trabajando: espera a que termine."), {"ocupado": True})
        r = Resultado(False, idioma.t("El respaldo se cortó."))
        try:
            r = hacer()
        except KeyboardInterrupt:
            r = Resultado(False, idioma.t("Detenido."), {"detenido": True})
        except restic.Falla as e:
            r = Resultado(False, str(e), {"pasajera": e.pasajera, "detenido": e.codigo == restic.DETENIDO})
        finally:
            restic.decir(fase="", ok=r.ok, detenido=bool(r.datos.get("detenido")), mensaje=r.mensaje, carpeta=r.datos.get("carpeta", ""), hora=ahora_iso())
    return r


def _largo(destino: str, *args: str, fase: str) -> tuple[int, dict[str, Any], str]:
    codigo, resumen, errores = restic.con_avance(destino, *args, fase=fase)
    if codigo == restic.OCUPADO:        # un corte de luz a media copia deja su candado; «unlock» solo quita los abandonados
        with contextlib.suppress(restic.Falla):
            restic.correr(destino, "unlock")
        codigo, resumen, errores = restic.con_avance(destino, *args, fase=fase)
    if codigo == restic.DETENIDO:
        raise KeyboardInterrupt
    return codigo, resumen, errores


# ── Copiar ───────────────────────────────────────────────────────────────────────────────

def ahora(args: list[str]) -> Resultado:
    c, programado = conf(), "--programado" in args
    if not c["activo"]:
        return Resultado(False, idioma.t("El respaldo está apagado: actívalo en Ajustes › Respaldo."))
    if "--aqui" not in args and os.environ.get("AUNORI_SIN_SISTEMA") != "1":
        return _aparte("ahora", *(["--programado"] if programado else []), programado=programado)
    r = _con_turno(lambda: _respaldar(c))
    if not r.ok and not (r.datos.get("detenido") or r.datos.get("ocupado")):
        _anotar(ultimo_error=r.mensaje, error_hora=ahora_iso())
        if programado and not r.datos.get("pasajera"):
            _avisar_una_vez(idioma.t("El respaldo no se pudo hacer: {error}", error=r.mensaje), cada_dia=True)
    elif not programado and "--aqui" in args:
        interfaz("avisos", "breve", r.mensaje)
    return r


def _de_la_red(rutas: list[str]) -> list[str]:
    """Lo de la red montado dentro de lo elegido (Drive como carpeta, un servidor): no se baja para volver a subirlo."""
    out = []
    with contextlib.suppress(OSError):
        for l in Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines():
            campos = l.split()
            punto = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), campos[4])
            if campos[campos.index("-") + 1] in DE_LA_RED and any(punto.startswith(r.rstrip("/") + "/") for r in rutas):
                out.append(punto)
    return out


def _respaldar(c: dict[str, Any]) -> Resultado:
    destino, (rutas, faltan) = c["destino"], _rutas(c)
    _anotar(ultimo_intento=ahora_iso())
    if not rutas:
        raise restic.Falla(1, idioma.t("Ninguna de las carpetas elegidas existe."))
    _con_destino()
    fuera = [y for x in (*FUERA, *map(restic.escapar, _de_la_red(rutas))) for y in ("--exclude", x)]
    copia = ("backup", "--tag", "aunori", "--group-by", "host", "--cleanup-cache", "--exclude-caches", *fuera, "--", *rutas)
    codigo, resumen, errores = _largo(destino, *copia, fase="copiando")
    # sin espacio: lo que dejaron las copias cortadas estorba y solo se limpia tras una buena, que así nunca llegaría. Se
    # suelta lo que ya no sirve (sin reescribir nada: no habría dónde) y se intenta una vez más
    if codigo not in (0, restic.A_MEDIAS) and restic.lleno(errores) and _largo(destino, "prune", "--max-repack-size", "0", fase="liberando")[0] == 0:
        codigo, resumen, errores = _largo(destino, *copia, fase="copiando")
    if codigo not in (0, restic.A_MEDIAS) or not resumen.get("snapshot_id"):
        if not _conectado(destino):
            _anotar(ultimo_intento="")                 # en cuanto vuelva el disco, se intenta de nuevo
            raise restic.Falla(1, idioma.t("El disco del respaldo se desconectó a media copia."), True)
        raise restic.falla(codigo, errores)
    no_leidos = [str(m["item"]) for m in restic.mensajes(errores) if m.get("message_type") == "error" and m.get("item")]
    peros = []
    if faltan:
        peros.append(idioma.t("ya no existe {carpetas}", carpetas=", ".join(nombres(faltan).values())))
    if no_leidos or codigo == restic.A_MEDIAS:
        peros.append(idioma.n(max(1, len(no_leidos)), "1 archivo no se pudo leer", "{n} archivos no se pudieron leer"))
    antes = _leer_estado()
    e = _anotar(ultimo_ok=ahora_iso(), ultimo_error="", peros=peros, no_leidos=no_leidos[:20], abierto=destino,
                archivos=resumen.get("total_files_processed"), bytes=resumen.get("total_bytes_processed"),
                # una copia recién nacida no tiene nada que limpiar ni que comprobar
                limpio=antes.get("limpio") or ahora_iso(), revisado=antes.get("revisado") or ahora_iso())
    n = int(resumen.get("files_new") or 0) + int(resumen.get("files_changed") or 0)
    mensaje = idioma.n(n, "Respaldo hecho: 1 archivo nuevo o cambiado.", "Respaldo hecho: {n} archivos nuevos o cambiados.")
    if peros:
        mensaje += " " + idioma.t("Ojo: {peros}.", peros="; ".join(peros))
        _avisar_una_vez(idioma.t("Respaldo hecho, pero {peros}.", peros="; ".join(peros)))
    try:
        _cuidar(destino, e)
    except KeyboardInterrupt:
        pass                                           # la copia ya está hecha: lo que faltó de ordenar queda para la próxima
    return Resultado(True, mensaje, _leer_estado())


def _cuidar(destino: str, e: dict[str, Any]) -> None:
    """Con la copia hecha: soltar las versiones que ya no se guardan (de los últimos 3 días, ninguna: la de la mañana puede ser
    la buena; después, una por día, por semana y por mes), liberar espacio cada semana y, cada mes, comprobar que
    lo guardado se puede leer (un trozo al azar: un disco que empieza a fallar da la cara)."""
    codigo, _, errores = _largo(destino, "forget", "--tag", "aunori", "--group-by", "host", "--keep-within", "3d", "--keep-daily", "7", "--keep-weekly", "5",
                                "--keep-monthly", "12", fase="ordenando")
    if codigo == 0 and (_hace(e, "limpio") or CADA_LIMPIEZA) >= CADA_LIMPIEZA:
        # aparte: «forget --prune» no limpia si no soltó ninguna versión, y los restos de una copia cortada se quedarían
        codigo, _, errores = _largo(destino, "prune", fase="ordenando")
        if codigo == 0:
            _anotar(limpio=ahora_iso())
    if codigo != 0:
        print(f"respaldo: no se pudo ordenar: {restic.falla(codigo, errores)}", file=sys.stderr, flush=True)
    if (_hace(e, "revisado") or CADA_REVISION) < CADA_REVISION:
        return
    codigo, resumen, errores = _largo(destino, "check", *([] if destino == "drive" else ["--read-data-subset", "500M"]), fase="comprobando")
    if codigo == 0:
        _anotar(revisado=ahora_iso(), danado=False)
    elif resumen.get("num_errors") and _conectado(destino) and not restic.falla(codigo, errores).pasajera:
        _anotar(danado=True)
        avisar(idioma.t("Respaldo"), idioma.t("La copia tiene partes dañadas: conviene empezar una nueva en otro disco."), urgencia="critical", icono="drive-harddisk")


def detener(args: list[str]) -> Resultado:
    if not restic.detener():
        return Resultado(False, idioma.t("No hay nada que detener."))
    return Resultado(True, idioma.t("Deteniendo…"))


# ── La programada (la llama aunori-sesion, una vez por minuto) ───────────────────────────

def _toca(c: dict[str, Any], e: dict[str, Any]) -> bool:
    hecho, intento = _hace(e, "ultimo_ok"), _hace(e, "ultimo_intento")
    return (c["activo"] and c["cuando"] in CADA and (hecho is None or hecho >= CADA[c["cuando"]])
            and (intento is None or intento >= ESPERA_TRAS_FALLO))


def _espera(c: dict[str, Any]) -> str:
    """Qué falta para poder hacerlo solo: «corriente», «disco», «llavero», «red», «datos» (la red es de un celular) o nada."""
    from . import cuentas
    if not con_corriente():
        return "corriente"
    if not _conectado(c["destino"]):
        return "disco"
    if cuentas.llavero_cerrado():
        return "llavero"                               # pedir la clave abriría una ventana de contraseña de la nada
    if c["destino"] == "drive":
        with contextlib.suppress(OSError, subprocess.TimeoutExpired):
            if ejecutar(["nmcli", "-g", "CONNECTIVITY", "general"], timeout=5).stdout.strip() in ("none", "limited", "portal"):
                return "red"
            if any(x.startswith("yes") for x in ejecutar(["nmcli", "-g", "GENERAL.METERED", "device", "show"], timeout=5).stdout.split("\n")):
                return "datos"
    return ""


def _avisar_una_vez(texto: str, cada_dia: bool = False) -> None:
    """El mismo aviso no se repite (o una vez al día, mientras siga sin arreglarse)."""
    e, hoy = _leer_estado(), dt.date.today().isoformat()
    if e.get("aviso") == texto and (not cada_dia or e.get("aviso_dia") == hoy):
        return
    _anotar(aviso=texto, aviso_dia=hoy)
    interfaz("avisos", "conPagina", texto, "respaldo")


def al_paso(jugando: bool = False) -> bool:
    """Empieza la copia si toca y se puede, y avisa si lleva 7 días sin poder hacerse. Dice si la empezó."""
    c = conf()
    if jugando or not c["activo"] or c["cuando"] not in CADA or time.monotonic() - _NACIO < AL_ENTRAR:
        return False
    e = _leer_estado()
    falta = _espera(c) if _toca(c, e) else "no toca"
    if not falta:
        return _aparte("ahora", "--programado", programado=True).ok
    sin = _hace(e, "ultimo_ok") if e.get("ultimo_ok") else _hace(e, "desde")
    if sin is not None and sin > ATRASO + CADA[c["cuando"]] and e.get("atraso_dia") != dt.date.today().isoformat():
        _anotar(atraso_dia=dt.date.today().isoformat())
        interfaz("avisos", "conPagina", idioma.n(sin.days, "1 día sin respaldo.", "{n} días sin respaldo.") + " " + {
            "corriente": idioma.t("Enchufa el equipo y empieza solo."), "disco": idioma.t("Conecta el disco y empieza solo."),
            "datos": idioma.t("Con una red que no sea de datos empieza solo."), "red": idioma.t("Con conexión empieza solo."),
            "llavero": idioma.t("El llavero está cerrado."), "no toca": str(e.get("ultimo_error") or "")}[falta], "respaldo")
    return False


def sin_temporizador() -> None:
    """Aunori 0.1.0 dejaba un temporizador de systemd; ahora lo lleva la sesión y los dos copiarían dos veces."""
    d = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd" / "user"
    viejas = [d / f"aunori-respaldo.{x}" for x in ("timer", "service") if (d / f"aunori-respaldo.{x}").exists()]
    if viejas and os.environ.get("AUNORI_SIN_SISTEMA") != "1":
        ejecutar(["systemctl", "--user", "disable", "--now", "aunori-respaldo.timer"], timeout=15)
        for x in viejas:
            x.unlink(missing_ok=True)
        ejecutar(["systemctl", "--user", "daemon-reload"], timeout=15)


# ── Ver ──────────────────────────────────────────────────────────────────────────────────

def _sugeridas() -> list[str]:
    """Las de siempre y las de sus entornos y elementos."""
    from . import entornos
    fuera = ("Descargas", "Downloads", "Público", "Public", "Plantillas", "Templates")
    suyas = [d for d in carpetas_xdg() if d.name not in fuera]
    with contextlib.suppress(OSError, ValueError, KeyError):
        f = entornos.foto()
        suyas += [entornos.carpeta_entorno(e) for e in f["entornos"]["entornos"]]
        suyas += [Path(x["carpeta"]).expanduser() for x in f["elementos"]["elementos"] if x.get("carpeta")]
    hay = [d for d in dict.fromkeys(suyas) if d.is_dir() and d != Path.home()]
    return [str(d) for d in hay if not any(p in hay for p in d.parents)]        # la que ya va dentro de otra no se repite


def _discos() -> list[str]:
    """Discos externos montados (/run/media/<persona>/…) en los que se puede escribir."""
    base = Path("/run/media") / (os.environ.get("USER") or "-")
    try:
        return [str(x) for x in sorted(base.iterdir()) if os.access(x, os.W_OK)]
    except OSError:
        return []


def estado(args: list[str]) -> Resultado:
    from . import cuentas
    c, e = conf(), _leer_estado()
    d, sugeridas = c["destino"], _sugeridas()
    aqui = bool(d) and _conectado(d)
    datos = {**{k: e.get(k) for k in ("ultimo_ok", "ultimo_error", "error_hora", "archivos", "bytes")}, **c, "peros": e.get("peros") or [],
             "no_leidos": e.get("no_leidos") or [], "danado": bool(e.get("danado")), "clave_guardada": e.get("clave_guardada") is not False,
             "restic": restic.hay(), "sugeridas": sugeridas, "nombres": nombres(["aunori", *c["carpetas"], *sugeridas]), "faltan": _rutas(c)[1],
             "discos": _discos(), "drive": _drive_listo(), "conectado": aqui, "abierto": bool(d) and e.get("abierto") == d,
             "pide_clave": bool(d) and e.get("pide_clave") == d, "mismo_disco": aqui and _mismo_disco(d), "libre": 0, "espera": "", "en_marcha": restic.avance(),
             "toca": _toca(c, e), "siguiente": "", "llavero_cerrado": cuentas.llavero_cerrado()}
    if aqui and d != "drive":
        with contextlib.suppress(OSError):
            datos["libre"] = shutil.disk_usage(d).free
    if datos["toca"]:
        datos["espera"] = _espera(c)
    elif c["activo"] and c["cuando"] in CADA:
        hecho, intento, ahora_ = _hace(e, "ultimo_ok"), _hace(e, "ultimo_intento"), dt.datetime.now().astimezone()
        faltan = max(CADA[c["cuando"]] - hecho if hecho is not None else dt.timedelta(0), ESPERA_TRAS_FALLO - intento if intento is not None else dt.timedelta(0))
        datos["siguiente"] = (ahora_ + faltan).isoformat(timespec="minutes")
    return Resultado(True, _desc(c), datos)


def _con_destino() -> str:
    d = conf()["destino"]
    if not d:
        raise restic.Falla(1, idioma.t("Primero elige dónde guardar el respaldo."))
    if not _conectado(d):
        raise restic.Falla(1, idioma.t("El disco del respaldo no está conectado."), True)
    return d


def _versiones(destino: str) -> list[dict[str, Any]]:
    """De la más nueva a la más vieja, con la hora de este equipo."""
    crudas = json.loads(restic.correr(destino, "snapshots", "--no-lock", "--tag", "aunori") or "[]") or []
    con_hora = sorted(((dt.datetime.fromisoformat(s["time"]).astimezone(), s) for s in crudas), key=lambda x: x[0], reverse=True)
    return [{"id": s["short_id"], "hora": h.strftime("%Y-%m-%dT%H:%M"), "rutas": s.get("paths") or [], "equipo": s.get("hostname") or "",
             "archivos": (s.get("summary") or {}).get("total_files_processed"), "bytes": (s.get("summary") or {}).get("total_bytes_processed")} for h, s in con_hora]


def versiones(args: list[str]) -> Resultado:
    try:
        l = _versiones(_con_destino())
    except restic.Falla as e:
        return Resultado(False, str(e))
    return Resultado(True, idioma.n(len(l), "1 versión.", "{n} versiones."), {"versiones": l})


def _nodos(destino: str, version: str, ruta: str) -> list[dict[str, Any]]:
    """Esa entrada y, si es una carpeta, lo que tiene dentro."""
    return [m for m in restic.mensajes(restic.correr(destino, "ls", "--no-lock", version, ruta)) if m.get("path")]


def archivos(args: list[str]) -> Resultado:
    """Lo que hay en una carpeta de esa versión. Sin carpeta, las que se eligieron: pedirle a restic la raíz lo recorre todo."""
    if not args:
        return Resultado(False, idioma.t("Uso: aunori respaldo archivos <versión> [carpeta]."))
    try:
        destino, ruta = _con_destino(), (args[1].rstrip("/") if len(args) > 1 else "")
        if ruta:
            l = [{"ruta": n["path"], "nombre": n.get("name") or n["path"], "tipo": n.get("type"), "bytes": n.get("size") or 0, "hora": (n.get("mtime") or "")[:16]}
                 for n in _nodos(destino, args[0], ruta) if str(Path(n["path"]).parent) == ruta]
            l.sort(key=lambda x: (x["tipo"] != "dir", x["nombre"].casefold()))
        else:
            v = next((x for x in _versiones(destino) if x["id"] == args[0]), None)
            if v is None:
                return Resultado(False, idioma.t("Esa versión ya no está."))
            l = [{"ruta": r, "nombre": n, "tipo": "dir", "bytes": 0, "hora": ""} for r, n in nombres(v["rutas"]).items()]
    except restic.Falla as e:
        return Resultado(False, str(e))
    return Resultado(True, idioma.n(len(l), "1 entrada.", "{n} entradas."), {"entradas": l})


# ── Recuperar ────────────────────────────────────────────────────────────────────────────

def recuperar(args: list[str]) -> Resultado:
    """A ~/Recuperado/<fecha>/<nombre>: nunca toca lo que hay."""
    pedido = [x for x in args if x != "--aqui"]
    if len(pedido) != 2:
        return Resultado(False, idioma.t("Uso: aunori respaldo recuperar <versión> <ruta>."))
    if "--aqui" not in args and os.environ.get("AUNORI_SIN_SISTEMA") != "1":
        return _aparte("recuperar", *pedido)
    r = _con_turno(lambda: _recuperar(pedido[0], pedido[1].rstrip("/")))
    if r.ok:
        interfaz("avisos", "conCarpeta", r.mensaje, r.datos["carpeta"])
    elif not r.datos.get("detenido"):
        interfaz("avisos", "conPagina", r.mensaje, "respaldo")
    return r


def _recuperar(version: str, ruta: str) -> Resultado:
    repo, nombre = _con_destino(), Path(ruta).name
    destino = Path.home() / idioma.t("Recuperado") / dt.datetime.now().strftime("%Y-%m-%d %H.%M.%S")
    yo = next((n for n in _nodos(repo, version, ruta) if n["path"] == ruta), None)
    if yo is None:
        raise restic.Falla(1, idioma.t("«{nombre}» no está en esa versión.", nombre=nombre))
    # la carpeta (o la que tiene al archivo) como raíz: así llega «Tarea.pdf», no «home/persona/Documentos/Tarea.pdf»
    orden = (["restore", f"{version}:{ruta}", "--target", str(destino / nombre)] if yo.get("type") == "dir" else
             ["restore", f"{version}:{Path(ruta).parent}", "--target", str(destino), "--include", "/" + restic.escapar(nombre)])
    pesa = next((m.get("total_bytes") or 0 for m in restic.mensajes(restic.correr(repo, *orden, "--dry-run")) if m.get("message_type") == "summary"), 0)
    if pesa > shutil.disk_usage(Path.home()).free - 500_000_000:
        raise restic.Falla(1, idioma.t("No cabe en tu carpeta personal: pesa {n} GB.", n=round(pesa / 1e9, 1)))
    destino.mkdir(parents=True)
    try:
        codigo, _, errores = _largo(repo, *orden, fase="recuperando")
        if codigo != 0:
            raise restic.falla(codigo, errores)
        if not os.path.lexists(destino / nombre):
            raise restic.Falla(1, idioma.t("No se pudo recuperar «{nombre}».", nombre=nombre))
    except (restic.Falla, KeyboardInterrupt):
        with contextlib.suppress(OSError):
            destino.rmdir()                            # solo si quedó vacía: lo que alcanzó a llegar se queda
        raise
    return Resultado(True, idioma.t("Recuperado en {destino}.", destino=str(destino).replace(str(Path.home()), "~", 1)), {"carpeta": str(destino)})


# ── La clave, a la vista ─────────────────────────────────────────────────────────────────

def clave(args: list[str]) -> Resultado:
    try:
        k = _clave()
    except RuntimeError as e:
        return Resultado(False, str(e))
    if k and args == ["copiar"]:                       # marcada como secreta: no se queda en el historial del portapapeles
        from . import captura
        captura._copiar(k, secreto=True)
        return Resultado(True, idioma.t("Clave copiada."))
    return Resultado(bool(k), idioma.t("Guárdala fuera de este equipo: sin ella no se recupera nada. {clave}", clave=k)
                     if k else idioma.t("Aún no hay clave."), {"clave": k})


def clave_guardada(args: list[str]) -> Resultado:
    """La persona dice que ya la guardó fuera de este equipo: la página deja de recordárselo."""
    _anotar(clave_guardada=True)
    return Resultado(True, idioma.t("Anotado: la clave está guardada."))


def usar_clave(args: list[str]) -> Resultado:
    """La clave de un respaldo que ya existe (en un equipo nuevo): si lo abre, se guarda en el llavero."""
    if args:
        return Resultado(False, idioma.t("La clave se escribe por la entrada estándar, no en la orden."))
    if sys.stdin.isatty():
        import getpass
        nueva = getpass.getpass(idioma.t("Clave del respaldo: ")).strip()
    else:
        nueva = sys.stdin.readline().strip()
    if not nueva:
        return Resultado(False, idioma.t("Escribe la clave del respaldo."))
    try:
        destino = _con_destino()
        _asegurar_rclone(destino)
        # copiada de un papel o del teléfono: con mayúsculas, espacios, sin guiones o con otros también vale
        letras = re.sub(r"[\W_]+", "", nueva).lower()
        for k in dict.fromkeys((nueva, re.sub(r"\s+", "", nueva).lower(), "-".join(re.findall(".{1,4}", letras)))):
            try:
                restic.correr(destino, "cat", "config", "--no-lock", limite=120, clave=k)
                break
            except restic.Falla as e:
                if e.codigo != restic.CLAVE_MALA:
                    raise
        else:
            return Resultado(False, idioma.t("Esa clave no abre este respaldo."))
        _guardar_clave(k, _clave())
        _anotar(abierto=destino, pide_clave="", clave_guardada=True)
        n = len(_versiones(destino))
    except RuntimeError as e:
        return Resultado(False, str(e))
    return Resultado(True, idioma.n(n, "Respaldo abierto: tiene 1 versión.", "Respaldo abierto: tiene {n} versiones."), {"cuantas": n})


def elegir(args: list[str]) -> Resultado:
    """Con el selector de carpetas: «destino» (empieza en los discos externos) o «carpeta» (se suma a lo que se respalda)."""
    from . import acciones, selector
    if len(args) != 1 or args[0] not in ("destino", "carpeta"):
        return Resultado(False, idioma.t("Uso: aunori respaldo elegir <destino|carpeta>."))
    es_destino, discos = args[0] == "destino", _discos()
    ruta = selector.elegir(idioma.t("Dónde guardar el respaldo") if es_destino else idioma.t("Carpeta para respaldar"), carpeta=True,
                           inicio=discos[0] if es_destino and discos else Path.home())
    antes = conf()["carpetas"]
    if not ruta or (not es_destino and ruta in antes):
        return Resultado(True, idioma.t("Sin cambios."))
    return acciones.ejecutar(acciones.CATALOGO["respaldo.destino" if es_destino else "respaldo.carpetas"], [ruta if es_destino else ",".join([*antes, ruta])], origen="shell")


for _o, _r in (("ahora", "Respaldar ahora"), ("detener", "Detener el respaldo")):
    lectura(area="respaldo", orden=_o, resumen=_r)
lectura(area="respaldo", orden="elegir", resumen="Elegir qué o dónde respaldar", uso="<destino|carpeta>", mientras="Elige la carpeta en la ventana.")
LECTURAS = {"ahora": ahora, "detener": detener, "estado": estado, "versiones": versiones, "archivos": archivos, "recuperar": recuperar,
            "clave": clave, "clave-guardada": clave_guardada, "usar-clave": usar_clave, "elegir": elegir}
