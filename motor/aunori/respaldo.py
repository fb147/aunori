# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «respaldo» (08 §9): copia cifrada y con versiones de las carpetas que la persona elija.

Apagado de fábrica. restic hace el trabajo; la contraseña va al llavero (clave «respaldo») y se
le pasa a restic con RESTIC_PASSWORD_COMMAND, nunca en un archivo. El destino es una carpeta
(un disco externo, una carpeta de red montada) o «drive» (Google Drive por rclone, en
«Aunori-Respaldo», con la configuración cifrada de Cuentas).

  aunori respaldo carpetas <ruta,ruta,…>     qué (más «aunori» para ~/.config/aunori)
  aunori respaldo destino <carpeta|drive>
  aunori respaldo cuando <manual|diario|semanal>
  aunori respaldo activar <sí|no>            al activar: crea la clave y el repositorio, y el temporizador
  aunori respaldo ahora | estado | versiones | archivos <versión> [ruta] | recuperar <versión> <ruta> | clave
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from . import idioma, preferencias
from .acciones import lectura
from .base import Resultado, config_dir, escribir_json, state_dir

preferencias.FABRICA["respaldo"] = {"activo": False, "carpetas": [], "destino": "", "cuando": "manual"}
UNIDADES = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "systemd/user"
CLAVE_CMD = "secret-tool lookup servicio aunori clave respaldo"


def conf() -> dict[str, Any]:
    return preferencias.seccion("respaldo")


def _repo(c: dict[str, Any]) -> str:
    if c["destino"] == "drive":
        return "rclone:aunori:Aunori-Respaldo"
    return str(Path(c["destino"]).expanduser() / "aunori-respaldo")


def _env(c: dict[str, Any]) -> dict[str, str]:
    env = {**os.environ, "RESTIC_REPOSITORY": _repo(c), "RESTIC_PASSWORD_COMMAND": CLAVE_CMD}
    if c["destino"] == "drive":
        from . import sincronizar
        env.update({k: v for k, v in sincronizar._rclone_env().items() if k.startswith("RCLONE_")})
    return env


def _restic(c: dict[str, Any], *args: str, timeout: int = 7200) -> subprocess.CompletedProcess:
    if not shutil.which("restic"):
        raise RuntimeError(idioma.t("Falta restic: sudo pacman -S restic."))
    return subprocess.run(["restic", *args], env=_env(c), capture_output=True, text=True, timeout=timeout)


def _rutas(c: dict[str, Any]) -> list[str]:
    out = []
    for r in c["carpetas"]:
        if r == "aunori":
            out.append(str(config_dir()))
        elif Path(r).expanduser().exists():
            out.append(str(Path(r).expanduser()))
    return out


def _estado_ruta() -> Path:
    return state_dir() / "respaldo.json"


def _leer_estado() -> dict[str, Any]:
    try:
        return json.loads(_estado_ruta().read_text())
    except (OSError, ValueError):
        return {}


# ── Configurar ───────────────────────────────────────────────────────────────────────────

def _drive_listo() -> bool:
    if not shutil.which("rclone"):
        return False
    if (config_dir() / "rclone.conf").exists():
        return True
    from . import cuentas
    g = cuentas.estado_cuentas()["google"]
    return bool(g.get("conectada") and g.get("servicios", {}).get("drive"))


def _v_carpetas(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) != 1:
        raise ValueError(idioma.t("Uso: aunori respaldo carpetas <ruta,ruta,…> (y «aunori» para los datos de Aunori)."))
    l = [x.strip() for x in args[0].split(",") if x.strip()]
    if antes.get("activo") and not l:
        raise ValueError(idioma.t("El respaldo está activo: deja al menos una carpeta o apágalo primero."))
    malas = [x for x in l if x != "aunori" and not Path(x).expanduser().is_dir()]
    if malas:
        raise ValueError(idioma.t("No existe la carpeta «{carpeta}».", carpeta=malas[0]))
    antes["carpetas"] = l
    return antes


def _v_destino(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) != 1:
        raise ValueError(idioma.t("Uso: aunori respaldo destino <carpeta|drive>."))
    d = args[0]
    if d == "drive":
        if not _drive_listo():
            raise ValueError(idioma.t("Para Drive, primero conecta Google con Drive en Ajustes › Cuentas."))
    else:
        p = Path(d).expanduser()
        if not p.is_dir():
            raise ValueError(idioma.t("No existe «{ruta}». Conecta el disco y elige una carpeta en él.", ruta=d))
        if not os.access(p, os.W_OK):
            raise ValueError(idioma.t("No se puede escribir en «{ruta}».", ruta=d))
        casa = Path.home().resolve()
        if any(Path(x).expanduser().resolve() in (p.resolve(), *p.resolve().parents) for x in antes["carpetas"] if x != "aunori"):
            raise ValueError(idioma.t("El destino no puede estar dentro de lo que se respalda."))
        if p.resolve() == casa:
            raise ValueError(idioma.t("Elige un disco o una carpeta aparte, no tu carpeta personal."))
        d = str(p)
    antes["destino"] = d
    return antes


def _v_cuando(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if len(args) != 1 or args[0] not in ("manual", "diario", "semanal"):
        raise ValueError(idioma.t("Elige: manual, diario o semanal."))
    antes["cuando"] = args[0]
    return antes


def _v_activar(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    si = preferencias._si(args[0]) if args else True
    if si:
        if not shutil.which("restic"):
            raise ValueError(idioma.t("Falta restic: sudo pacman -S restic."))
        if not antes["carpetas"]:
            raise ValueError(idioma.t("Primero elige qué carpetas respaldar."))
        if not antes["destino"]:
            raise ValueError(idioma.t("Primero elige dónde guardar el respaldo."))
    antes["activo"] = si
    return antes


def _temporizador(c: dict[str, Any]) -> None:
    """Crea o quita aunori-respaldo.timer según «cuando» (solo enchufado y con prioridad baja)."""
    UNIDADES.mkdir(parents=True, exist_ok=True)
    aunori = shutil.which("aunori") or str(Path.home() / ".local/bin/aunori")
    (UNIDADES / "aunori-respaldo.service").write_text(
        "# GENERADO por aunori (08 §9): un respaldo programado.\n[Unit]\nDescription=Aunori: respaldo\nConditionACPower=true\n\n"
        f"[Service]\nType=oneshot\nExecStart={aunori} respaldo ahora --programado\nNice=19\nIOSchedulingClass=idle\n")
    timer = UNIDADES / "aunori-respaldo.timer"
    if c["activo"] and c["cuando"] != "manual":
        timer.write_text("# GENERADO por aunori (08 §9).\n[Unit]\nDescription=Aunori: respaldo programado\n\n[Timer]\n"
                         f"OnCalendar={'daily' if c['cuando'] == 'diario' else 'weekly'}\nPersistent=true\nRandomizedDelaySec=20min\n\n"
                         "[Install]\nWantedBy=timers.target\n")
        subprocess.run(["systemctl", "--user", "daemon-reload"], capture_output=True, timeout=15)
        subprocess.run(["systemctl", "--user", "enable", "--now", "aunori-respaldo.timer"], capture_output=True, timeout=15)
    else:
        subprocess.run(["systemctl", "--user", "disable", "--now", "aunori-respaldo.timer"], capture_output=True, timeout=15)
        timer.unlink(missing_ok=True)
        subprocess.run(["systemctl", "--user", "daemon-reload"], capture_output=True, timeout=15)


def _asegurar_rclone(c: dict[str, Any]) -> None:
    if c.get("destino") == "drive" and not (config_dir() / "rclone.conf").exists():
        from . import sincronizar
        sincronizar.preparar_rclone()


def _despues_destino(c: dict[str, Any]) -> None:
    _asegurar_rclone(c)
    if c["activo"]:
        _temporizador(c)


def _despues(c: dict[str, Any]) -> None:
    import secrets
    if c["activo"]:
        _asegurar_rclone(c)
        from . import cuentas
        if not cuentas._llave_leer("respaldo"):
            cuentas._llave_poner("respaldo", secrets.token_urlsafe(18))
        r = _restic(c, "cat", "config", timeout=120)
        if r.returncode != 0:
            r = _restic(c, "init", timeout=300)
            if r.returncode != 0:
                raise RuntimeError(idioma.t("No pude crear el respaldo en ese destino: {error}",
                                            error=(r.stderr.strip().splitlines() or ["?"])[-1][:160]))
    _temporizador(c)


def _desc(v: Any) -> str:
    if not isinstance(v, dict):
        return str(v)
    if not v["activo"]:
        return (idioma.n(len(v["carpetas"]), "apagado · 1 carpeta elegida", "apagado · {n} carpetas elegidas")
                if v["carpetas"] else idioma.t("apagado"))
    donde = "Google Drive" if v["destino"] == "drive" else v["destino"]
    return idioma.n(len(v["carpetas"]), "1 carpeta → {donde}, {cuando}", "{n} carpetas → {donde}, {cuando}",
                    donde=donde, cuando=idioma.t(v["cuando"]))


for _o, _f, _u in (("carpetas", _v_carpetas, "<ruta,ruta,…>"), ("cuando", _v_cuando, "<manual|diario|semanal>")):
    preferencias._cambio_seccion(f"respaldo.{_o}", "respaldo", _o, "Respaldo", _u, "respaldo", _f,
                                 despues=lambda c: _temporizador(c) if c["activo"] else None, describir=_desc)
preferencias._cambio_seccion("respaldo.destino", "respaldo", "destino", "Respaldo", "<carpeta|drive>", "respaldo", _v_destino,
                             despues=_despues_destino, describir=_desc)
preferencias._cambio_seccion("respaldo.activar", "respaldo", "activar", "Respaldo", "<sí|no>", "respaldo", _v_activar,
                             despues=_despues, describir=_desc)


# ── Hacer, ver y recuperar ───────────────────────────────────────────────────────────────

def _avisar(titulo: str, cuerpo: str, urgente: bool = False) -> None:
    subprocess.Popen(["notify-send", "-a", "Aunori", "-u", "critical" if urgente else "normal", "-i", "drive-harddisk", titulo, cuerpo],
                     start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ahora(args: list[str]) -> Resultado:
    c = conf()
    if not c["activo"]:
        return Resultado(False, idioma.t("El respaldo está apagado: actívalo en Ajustes › Sistema › Respaldo."))
    rutas = _rutas(c)
    if not rutas:
        return Resultado(False, idioma.t("Ninguna de las carpetas elegidas existe."))
    if c["destino"] != "drive" and not Path(c["destino"]).is_dir():
        e = _leer_estado()
        e["ultimo_error"] = idioma.t("El destino no está conectado.")
        escribir_json(_estado_ruta(), e)
        return Resultado(False, idioma.t("El disco del respaldo no está conectado."))
    excluir = ["--exclude", "**/.cache", "--exclude", "**/node_modules", "--exclude", "**/__pycache__", "--exclude", "**/*.tmp"]
    r = _restic(c, "backup", "--json", "--tag", "aunori", *excluir, *rutas)
    e = _leer_estado()
    hora = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    resumen = next((json.loads(l) for l in reversed(r.stdout.splitlines()) if '"message_type":"summary"' in l), {})
    if r.returncode in (0, 3):   # 3: algunos archivos no se pudieron leer, pero el respaldo existe
        e.update(ultimo_ok=hora, ultimo_error="" if r.returncode == 0 else idioma.t("Algunos archivos no se pudieron leer."),
                 archivos=resumen.get("total_files_processed"), bytes=resumen.get("total_bytes_processed"))
        escribir_json(_estado_ruta(), e)
        _restic(c, "forget", "--tag", "aunori", "--keep-daily", "7", "--keep-weekly", "5", "--keep-monthly", "12", "--prune", timeout=3600)
        return Resultado(True, idioma.t("Respaldo hecho: {nuevos} archivos nuevos, {cambiados} cambiados.",
                                        nuevos=resumen.get("files_new", 0), cambiados=resumen.get("files_changed", 0)), e)
    e["ultimo_error"] = (r.stderr.strip().splitlines() or [idioma.t("restic falló")])[-1][:200]
    escribir_json(_estado_ruta(), e)
    if "--programado" in args:
        _avisar(idioma.t("El respaldo no se pudo hacer"),
                idioma.t("{error} · Ajustes › Sistema › Respaldo", error=e["ultimo_error"]), True)
    return Resultado(False, idioma.t("El respaldo falló: {error}", error=e["ultimo_error"]), e)


def revisar_atraso() -> None:
    """Aviso si un respaldo programado lleva más de 7 días sin hacerse (una vez al día). Lo llama aunori-sesion."""
    c = conf()
    if not c["activo"] or c["cuando"] == "manual":
        return
    e = _leer_estado()
    ultimo = e.get("ultimo_ok") or ""
    hoy = dt.date.today().isoformat()
    if e.get("avisado") == hoy:
        return
    if not ultimo or dt.datetime.fromisoformat(ultimo).date() < dt.date.today() - dt.timedelta(days=7):
        e["avisado"] = hoy
        escribir_json(_estado_ruta(), e)
        _avisar(idioma.t("Más de 7 días sin respaldo"), idioma.t("Conecta el disco o revisa Ajustes › Sistema › Respaldo."))


def _sugeridas() -> list[str]:
    out = []
    for clave in ("DOCUMENTS", "PICTURES", "DESKTOP", "MUSIC", "VIDEOS"):
        try:
            d = subprocess.run(["xdg-user-dir", clave], capture_output=True, text=True, timeout=3).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            d = ""
        if d and d != str(Path.home()) and Path(d).is_dir():
            out.append(d)
    return out


def _discos() -> list[str]:
    """Carpetas de discos externos montados (/run/media/<usuario>/…)."""
    base = Path("/run/media") / os.environ.get("USER", "")
    return [str(x) for x in sorted(base.iterdir())] if base.is_dir() else []


def estado(args: list[str]) -> Resultado:
    c = conf()
    e = _leer_estado()
    return Resultado(True, _desc(c), {**c, **e, "restic": bool(shutil.which("restic")), "sugeridas": _sugeridas(), "discos": _discos(),
                                      "drive": _drive_listo()})


def versiones(args: list[str]) -> Resultado:
    c = conf()
    r = _restic(c, "snapshots", "--json", "--tag", "aunori", timeout=300)
    if r.returncode != 0:
        return Resultado(False, idioma.t("No pude leer el respaldo: {error}",
                                         error=(r.stderr.strip().splitlines() or ["?"])[-1][:160]))
    l = [{"id": s["short_id"], "hora": s["time"][:16].replace("T", " "), "rutas": s.get("paths", [])} for s in json.loads(r.stdout or "[]")]
    return Resultado(True, idioma.n(len(l), "1 versión.", "{n} versiones."), {"versiones": list(reversed(l))})


def archivos(args: list[str]) -> Resultado:
    if not args:
        return Resultado(False, idioma.t("Uso: aunori respaldo archivos <versión> [carpeta]."))
    c = conf()
    ruta = args[1] if len(args) > 1 else ""
    r = _restic(c, "ls", "--json", args[0], *([ruta] if ruta else []), timeout=300)
    if r.returncode != 0:
        return Resultado(False, idioma.t("No pude abrir esa versión."))
    base = ruta.rstrip("/") if ruta else ""
    raices: set[str] = set()
    nodos: list[dict[str, Any]] = []
    for linea in r.stdout.splitlines():
        try:
            n = json.loads(linea)
        except ValueError:
            continue
        if n.get("struct_type") == "snapshot":
            raices.update(str(p).rstrip("/") for p in (n.get("paths") or []))
            continue
        p = n.get("path", "")
        if n.get("struct_type") != "node" or not p:
            continue
        nodos.append(n)
    hijos = []
    rutas_nodos = {n["path"].rstrip("/") for n in nodos}
    for n in nodos:
        p = n["path"].rstrip("/")
        padre = str(Path(p).parent).rstrip("/")
        if base:
            if padre == base:
                hijos.append({"ruta": n["path"], "nombre": n.get("name"), "tipo": n.get("type"), "tam": n.get("size", 0)})
        elif (raices and p in raices) or (not raices and padre not in rutas_nodos):
            hijos.append({"ruta": n["path"], "nombre": n.get("name") or p, "tipo": n.get("type"), "tam": n.get("size", 0)})
    return Resultado(True, idioma.n(len(hijos), "1 entrada.", "{n} entradas."), {"entradas": hijos[:400]})


def recuperar(args: list[str]) -> Resultado:
    """Recupera a ~/Recuperado/<fecha>/…: nunca sobrescribe lo que hay."""
    if len(args) < 2:
        return Resultado(False, idioma.t("Uso: aunori respaldo recuperar <versión> <ruta>."))
    c = conf()
    destino = Path.home() / "Recuperado" / dt.datetime.now().strftime("%Y-%m-%d %H.%M")
    destino.mkdir(parents=True, exist_ok=True)
    r = _restic(c, "restore", args[0], "--target", str(destino), "--include", args[1], timeout=7200)
    if r.returncode != 0:
        return Resultado(False, idioma.t("No se pudo recuperar: {error}",
                                         error=(r.stderr.strip().splitlines() or ["?"])[-1][:160]))
    return Resultado(True, idioma.t("Recuperado en {destino}.", destino=destino), {"carpeta": str(destino)})


def clave(args: list[str]) -> Resultado:
    from . import cuentas
    k = cuentas._llave_leer("respaldo")
    return Resultado(bool(k), idioma.t("Guárdala en un lugar seguro: sin ella no se recupera nada. {clave}", clave=k)
                     if k else idioma.t("Aún no hay clave."), {"clave": k})


lectura(area="respaldo", orden="ahora", resumen="Respaldar ahora", mientras="Respaldando: sigue solo hasta terminar.")
LECTURAS = {"ahora": ahora, "estado": estado, "versiones": versiones, "archivos": archivos, "recuperar": recuperar, "clave": clave}
