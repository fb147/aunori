# SPDX-License-Identifier: GPL-3.0-or-later
"""aunori-sincronizar (12 §7): concilia tareas.json y agenda.json con Google Tasks y Calendar, trae los calendarios de
solo lectura, avisa del correo importante (solo metadatos) y corre «rclone bisync» en las carpetas vinculadas.

Conciliación a tres bandas (conciliar.py): para cada pendiente o evento se guarda la «base» (cómo quedó en la
última vuelta). Si cambió solo aquí, sube; si cambió solo en Google, baja; si cambió en los dos,
gana Google y la versión local se guarda en ~/.local/state/aunori/conflictos/ (12 §7.4).
Las carpetas de Drive van aparte, en su propio hilo: pueden tardar minutos y lo demás no las espera.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from . import compartido, conciliar, datos, ical, idioma
from .base import Resultado, config_dir, escribir_json, lanzar, state_dir

API_T = "https://tasks.googleapis.com/tasks/v1"
API_C = "https://www.googleapis.com/calendar/v3"
API_G = "https://gmail.googleapis.com/gmail/v1/users/me"
TOPE_ICAL = 20 * 1024 * 1024


def _ruta_estado() -> Path:
    return state_dir() / "sincronizar.json"


def leer_estado() -> dict[str, Any]:
    try:
        return json.loads(_ruta_estado().read_text())
    except (OSError, ValueError):
        return {}


# ── Los «remotos» de verdad (conciliar.py dice qué hacer con ellos) ───────────────────────

class GoogleTareas:
    def __init__(self):
        from . import cuentas
        self.api = cuentas.api

    def _todas(self, url: str, **params: Any) -> list[dict[str, Any]]:
        out, tok = [], None
        while True:
            r = self.api("GET", url, params={**params, "maxResults": 100, "pageToken": tok})
            out += r.get("items", [])
            tok = r.get("nextPageToken")
            if not tok:
                return out

    def listas(self):
        return {x["title"]: x["id"] for x in reversed(self._todas(f"{API_T}/users/@me/lists"))}

    def crear_lista(self, titulo):
        return self.api("POST", f"{API_T}/users/@me/lists", {"title": titulo})["id"]

    def renombrar_lista(self, lista, titulo):
        self.api("PATCH", f"{API_T}/users/@me/lists/{lista}", {"title": titulo})

    def tareas(self, lista):
        return self._todas(f"{API_T}/lists/{lista}/tasks", showCompleted="true", showHidden="true", showDeleted="true")

    def crear(self, lista, cuerpo):
        return self.api("POST", f"{API_T}/lists/{lista}/tasks", cuerpo)

    def cambiar(self, lista, gid, cuerpo):
        return self.api("PATCH", f"{API_T}/lists/{lista}/tasks/{gid}", cuerpo)

    def mover(self, lista, gid, a):
        try:
            return self.api("POST", f"{API_T}/lists/{lista}/tasks/{gid}/move", params={"destinationTasklist": a})
        except RuntimeError:                        # las que se repiten no se pueden mover: se copia entera y se quita la vieja
            g = self.api("GET", f"{API_T}/lists/{lista}/tasks/{gid}")
            nueva = self.crear(a, {k: g[k] for k in ("title", "notes", "status", "due") if g.get(k)})
            self.borrar(lista, gid)
            return nueva

    def borrar(self, lista, gid):
        with contextlib.suppress(conciliar.NoEsta):
            self.api("DELETE", f"{API_T}/lists/{lista}/tasks/{gid}")


class GoogleAgenda:
    def __init__(self):
        from . import cuentas
        self.api = cuentas.api
        self.zona = _zona()
        self.por_defecto: dict[str, list[int]] = {}   # calendario → minutos de sus recordatorios de siempre

    def eventos(self, cal, token):
        out, pag = [], None
        hoy = dt.datetime.now(dt.timezone.utc)
        while True:
            p = {"singleEvents": "true", "showDeleted": "true", "maxResults": 250, "pageToken": pag}
            if token:
                p["syncToken"] = token
            else:
                p["timeMin"] = (hoy - dt.timedelta(days=conciliar.DIAS_ATRAS)).isoformat()
                p["timeMax"] = (hoy + dt.timedelta(days=conciliar.DIAS_ADELANTE)).isoformat()
            try:
                r = self.api("GET", f"{API_C}/calendars/{_q(cal)}/events", params=p)
            except conciliar.NoEsta:
                if not token:
                    raise
                return self.eventos(cal, "")        # el token caducó: otra vez completa
            out += r.get("items", [])
            if "defaultReminders" in r:
                self.por_defecto[cal] = sorted({int(o.get("minutes", 0)) for o in r["defaultReminders"] or []
                                                if o.get("method", "popup") == "popup"})
            pag = r.get("nextPageToken")
            if not pag:
                return out, r.get("nextSyncToken", "")

    def calendarios(self) -> list[dict[str, Any]]:
        return self.api("GET", f"{API_C}/users/me/calendarList", params={"maxResults": 250}).get("items", [])

    def uno(self, cal, gid):
        try:
            return self.api("GET", f"{API_C}/calendars/{_q(cal)}/events/{gid}")
        except conciliar.NoEsta:
            return None

    def crear(self, cal, cuerpo):
        return self.api("POST", f"{API_C}/calendars/{_q(cal)}/events", cuerpo)

    def cambiar(self, cal, gid, cuerpo):
        return self.api("PATCH", f"{API_C}/calendars/{_q(cal)}/events/{gid}", cuerpo)

    def borrar(self, cal, gid):
        with contextlib.suppress(conciliar.NoEsta):
            self.api("DELETE", f"{API_C}/calendars/{_q(cal)}/events/{gid}")


def _q(s: str) -> str:
    import urllib.parse
    return urllib.parse.quote(s, safe="")


def _zona() -> str:
    try:
        return os.path.realpath("/etc/localtime").split("zoneinfo/", 1)[1]
    except IndexError:
        return "UTC"


# ── Gmail (solo metadatos) ───────────────────────────────────────────────────────────────

def correo(vistos: list[str]) -> tuple[int, list[dict[str, str]], list[str]]:
    from . import cuentas
    r = cuentas.api("GET", f"{API_G}/messages", params={"labelIds": ["UNREAD", "IMPORTANT", "INBOX", "CATEGORY_PERSONAL"], "maxResults": 25})
    ids = [m["id"] for m in r.get("messages", [])]
    nuevos = []
    for i in ids:
        if i in vistos:
            continue
        m = cuentas.api("GET", f"{API_G}/messages/{i}", params={"format": "metadata", "metadataHeaders": ["From", "Subject"]})
        h = {x["name"]: x["value"] for x in m.get("payload", {}).get("headers", [])}
        nuevos.append({"id": i, "de": re.sub(r"\s*<.*>", "", h.get("From", "")).strip('" ') or idioma.t("Alguien"),
                       "asunto": h.get("Subject", idioma.t("(sin asunto)"))})
    return r.get("resultSizeEstimate", len(ids)), nuevos, ids


def _avisar(titulo: str, cuerpo: str, abrir: str = "", urgencia: str = "normal") -> None:
    cmd = ["notify-send", "-a", "Aunori", "-u", urgencia, "-i", "mail-unread" if abrir else "dialog-warning", titulo, cuerpo]
    if abrir:
        sh = 'r=$(notify-send -a Aunori -i mail-unread -A "abrir=$4" "$1" "$2"); [ "$r" = abrir ] && gio open "$3"'
        cmd = ["sh", "-c", sh, "sh", titulo, cuerpo, abrir, idioma.t("Abrir")]
    lanzar(cmd)


# ── Drive (rclone bisync) ────────────────────────────────────────────────────────────────

def _rclone_env() -> dict[str, str]:
    from . import cuentas
    clave = cuentas.llave("rclone")          # si el llavero no contesta, falla: otra clave no abriría rclone.conf
    if not clave:
        clave = secrets.token_urlsafe(24)
        cuentas._llave_poner("rclone", clave)
    return {**os.environ, "RCLONE_CONFIG": str(config_dir() / "rclone.conf"), "RCLONE_CONFIG_PASS": clave}


def _remoto(env: dict[str, str]) -> str:
    return "aunori"


def preparar_rclone() -> None:
    """Crea el remoto «aunori» con el cliente y la llave de Google; la configuración va cifrada."""
    from . import cuentas
    env = _rclone_env()
    cid, sec = cuentas.cliente()
    t = json.loads(cuentas._llave_leer("google-token") or "{}")
    token = json.dumps({"access_token": t.get("access_token", ""), "token_type": "Bearer", "refresh_token": t["refresh_token"],
                        "expiry": dt.datetime.fromtimestamp(t.get("vence", 0), dt.timezone.utc).isoformat()})
    # Sin secretos en la línea de órdenes (ps los muestra): se escribe el archivo (solo para la persona)
    # y rclone lo cifra con la llave del llavero en el acto.
    p = config_dir() / "rclone.conf"
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="." + p.name + ".", dir=p.parent)
    try:
        os.chmod(tmp, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(f"[aunori]\ntype = drive\nclient_id = {cid}\nclient_secret = {sec}\nscope = drive\ntoken = {token}\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    os.chmod(p, 0o600)
    r = subprocess.run(["rclone", "config", "encryption", "set"], input=f"{env['RCLONE_CONFIG_PASS']}\n{env['RCLONE_CONFIG_PASS']}\n",
                       text=True, env=env, capture_output=True, timeout=30)
    if r.returncode != 0 or "RCLONE_ENCRYPT_V0" not in p.read_text(errors="replace")[:400]:      # antes va una línea de rclone
        p.unlink(missing_ok=True)
        raise RuntimeError(idioma.t("no pude cifrar la configuración de Drive; no la dejé guardada"))
    os.chmod(p, 0o600)


def _apartados_a_papelera(d: Path) -> None:
    """Lo que bisync apartó (borrado o reemplazado) va a la papelera de verdad, con su .trashinfo."""
    if not d.is_dir():
        return
    from .entornos import _a_papelera, _papelera_propia
    for x in sorted(d.iterdir()):
        if not (_a_papelera(x) or _papelera_propia(x)):
            continue
    try:
        d.rmdir()
    except OSError:
        pass


def drive(vinculadas: dict[str, str], hechas: list[str]) -> tuple[list[str], list[str]]:
    """Corre bisync por carpeta. Devuelve (errores, carpetas ya iniciadas)."""
    env = _rclone_env()
    remoto = _remoto(env)
    papelera = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "aunori/drive-apartado"
    errores = []
    for loc, rem in vinculadas.items():
        Path(loc).mkdir(parents=True, exist_ok=True)
        cmd = ["rclone", "bisync", loc, f"{remoto}:{rem}", "--create-empty-src-dirs", "--conflict-resolve", "none",
               "--conflict-loser", "num", "--conflict-suffix", "pc,teléfono", "--backup-dir1", str(papelera / dt.date.today().isoformat()),
               "--resilient", "--recover", "--max-lock", "2m", "--drive-use-trash"]
        if loc not in hechas:
            cmd.append("--resync")
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=1800)
        _apartados_a_papelera(papelera / dt.date.today().isoformat())
        if r.returncode == 0:
            hechas = sorted(set(hechas) | {loc})
        else:
            errores.append(f"{Path(loc).name}: {r.stderr.strip().splitlines()[-1][:120] if r.stderr.strip() else idioma.t('rclone falló')}")
    return errores, hechas


# ── Una vuelta ───────────────────────────────────────────────────────────────────────────

def _nombres() -> dict[str, str]:
    from . import entornos
    return {e["id"]: e["nombre"] for e in entornos.foto()["elementos"]["elementos"]}


def _fusionar(antes: dict[str, Any], nuevo: dict[str, Any], clave: str) -> dict[str, Any]:
    """Lo que la persona cambió en el archivo mientras se hablaba con Google gana sobre la vuelta:
    se toma de lo que hay ahora y la próxima vuelta lo sube."""
    global _cambio_en_vuelta
    ahora, _ = datos.cargar(clave)
    if ahora == antes:
        return nuevo
    _cambio_en_vuelta = True
    return compartido.juntar(antes, ahora, nuevo)


_cambio_en_vuelta = False        # la persona cambió algo durante la vuelta: falta subirlo


def _conectada() -> bool:
    """¿Sigue conectada? Se puede desconectar a media vuelta: entonces no se guarda nada de ella."""
    from . import cuentas
    return cuentas.estado_cuentas()["google"]["conectada"]


def vuelta(subir_primera: bool = False, solo: tuple[str, ...] = ()) -> Resultado:
    import fcntl
    state_dir().mkdir(parents=True, exist_ok=True)
    candado = open(state_dir() / "sincronizar.lock", "w")   # una vuelta a la vez (servicio y «Sincronizar ahora»)
    try:
        fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        candado.close()
        return Resultado(False, idioma.t("Ya se está sincronizando; termina en unos segundos."))
    try:
        return _vuelta(subir_primera, solo)
    finally:
        candado.close()


def _vuelta(subir_primera: bool = False, solo: tuple[str, ...] = ()) -> Resultado:
    from . import cuentas
    c = cuentas.estado_cuentas()
    g = c["google"]
    st = leer_estado()
    resumen = st.get("resumen", {})
    primera = g.get("primera", False) and not subir_primera
    hechos = []

    def servicio(nombre: str, f) -> None:
        if solo and nombre not in solo:
            return
        try:
            f()
            g["errores"].pop(nombre, None)
            g["fallos"][nombre] = 0
            hechos.append(nombre)
        except Exception as e:  # noqa: BLE001 — un servicio no tumba a los demás
            if isinstance(e, OSError) or isinstance(e.__cause__, OSError):   # sin internet: no es un fallo que avisar
                g["errores"][nombre] = idioma.t("Sin conexión: se enviará al volver.")
                return
            g["errores"][nombre] = str(e)[:200]
            g["fallos"][nombre] = g["fallos"].get(nombre, 0) + 1
            caducado = str(e) == idioma.t("El permiso de Google caducó o se quitó: vuelve a conectar.")
            if g["fallos"][nombre] == (1 if caducado else 3):
                _avisar(idioma.t("No se pudo sincronizar {servicio}", servicio=nombre.capitalize()),
                        idioma.t("{error} · Ajustes › Cuentas", error=str(e)[:160]), urgencia="critical")

    def con_google(clave: str, estado: str, hacer) -> None:
        """Una conciliación: guarda lo hecho aunque se corte a la mitad, y recuerda en qué quedó en ese momento."""
        local, _ = datos.cargar(clave)
        borradas = compartido.borradas(clave)
        corte = None
        try:
            nuevo, base, extra, inf = hacer(local, borradas)
        except conciliar.AMedias as ex:
            corte = ex
            nuevo, base, extra, inf = ex.hecho if len(ex.hecho) == 4 else (ex.hecho[0], ex.hecho[1], "", ex.hecho[2])
        if not _conectada():
            return
        nuevo = _fusionar(local, nuevo, clave)
        if nuevo != local:
            datos.guardar(clave, nuevo)
            lista = "tareas" if clave == "tareas" else "eventos"
            compartido.anotar_enlace(clave, local[lista], nuevo[lista])     # lo que se borró en Google también se borra en Aunori web
        st[estado] = base
        if estado == "calendar":
            st["cal_token"] = extra
        resumen[estado] = inf
        st["resumen"] = resumen
        escribir_json(_ruta_estado(), st)           # ya: si se apaga el equipo a media vuelta, no se sube otra vez lo mismo
        compartido.olvidar_borradas(clave, [x for x in borradas if x not in base])
        if inf["conflictos"]:
            _avisar(idioma.t("Cambió en los dos lados"),
                    idioma.t("Quedó la versión del teléfono; la tuya está en Ajustes › Cuentas › Conflictos."))
        if inf["devueltas"]:
            _avisar(idioma.n(inf["devueltas"], "Volvió 1 cosa de Google", "Volvieron {n} cosas de Google"),
                    idioma.t("Faltaban aquí sin que nadie las borrara; en Google seguían."))
        if corte:
            raise corte

    def f_tasks():
        def hacer(local, borradas):
            nuevo, base, inf = conciliar.conciliar_tareas(local, st.get("tasks", {}), GoogleTareas(), _nombres(),
                                                          subir_nuevas=not primera, borradas=borradas)
            return nuevo, base, "", inf
        con_google("tareas", "tasks", hacer)

    def f_calendar():
        cal = g.get("destino") or "primary"
        ga = GoogleAgenda()
        tok = st.get("cal_token", "") if st.get("eventos_v") == 2 else ""   # una vuelta completa trae lo que antes no se guardaba
        con_google("agenda", "calendar", lambda local, borradas: conciliar.conciliar_agenda(
            local, st.get("calendar", {}), ga, cal, tok, subir_nuevas=not primera, borradas=borradas))
        st["eventos_v"] = 2
        if not tok or not g.get("lista") or time.time() - st.get("lista_hora", 0) > 3600:
            with contextlib.suppress(RuntimeError):   # sin ese permiso (conectada hace tiempo), solo no se pueden elegir
                g["lista"] = [{"id": x["id"], "nombre": x.get("summaryOverride") or x.get("summary") or x["id"], "color": _color(x.get("backgroundColor", "")),
                               "destino": x["id"] == cal or cal == "primary" and bool(x.get("primary"))} for x in ga.calendarios()]
                st["lista_hora"] = time.time()
        otros = [x for x in g.get("calendarios") or [] if x != cal]
        listas = {x: ga.eventos(x, "")[0] for x in otros}
        if ga.por_defecto:   # los recordatorios de siempre de cada calendario
            st["avisos_cal"] = {**(st.get("avisos_cal") or {}), **ga.por_defecto, "_destino": cal}
        ajenos("ro:", listas, otros)

    def ajenos(prefijo: str, listas: dict[str, list[dict[str, Any]]], elegidos: list[str]) -> None:
        """Los de solo lectura: los que llegaron se reemplazan, los que fallaron se quedan, los que ya no están elegidos se van."""
        local, _ = datos.cargar("agenda")
        nuevo = conciliar.solo_de(local, prefijo, elegidos)
        for k, evs in listas.items():
            nuevo = conciliar.calendarios_ajenos(nuevo, k, evs, prefijo)
        if nuevo != local and (prefijo == "ical:" or _conectada()):
            datos.guardar("agenda", nuevo)

    def f_ical():
        claves = {hashlib.sha1(u.encode()).hexdigest()[:10]: u for u in c["ical"]}
        if not solo and sorted(claves) == st.get("ical_cuales") and time.time() - st.get("ical_hora", 0) < 870:
            return
        listas, fallos, sin_red = {}, [], None
        for k, url in claves.items():
            try:
                with urllib.request.urlopen(re.sub(r"^webcal://", "https://", url), timeout=30) as r:
                    listas[k] = ical.leer(ical.entero(r.read(TOPE_ICAL).decode("utf-8-sig", "replace")), conciliar.DIAS_ATRAS, conciliar.DIAS_ADELANTE)
            except (OSError, ValueError) as e:
                if isinstance(e, OSError) and not isinstance(e, urllib.error.HTTPError):
                    sin_red = e
                fallos.append(str(e)[:80])
        ajenos("ical:", listas, list(claves))
        st.update(ical_cuales=sorted(claves), ical_hora=0 if fallos else time.time())
        if fallos:
            raise RuntimeError("; ".join(fallos)) from (sin_red if not listas else None)      # sin internet no es un fallo

    def f_gmail():
        if time.time() - st.get("gmail_hora", 0) < 290 and not solo:
            return
        cuenta, nuevos, ids = correo(st.get("gmail_vistos", []))
        if st.get("gmail_vistos") is not None:     # la primera vez no avisa de lo viejo
            if len(nuevos) == 1:
                _avisar(nuevos[0]["de"], nuevos[0]["asunto"], f"https://mail.google.com/mail/u/0/#inbox/{nuevos[0]['id']}")
            elif nuevos:
                _avisar(idioma.n(len(nuevos), "1 correo importante", "{n} correos importantes"),
                        " · ".join(n["de"] for n in nuevos[:4]), "https://mail.google.com/mail/u/0/#inbox")
        st.update(gmail_vistos=ids, gmail_hora=time.time())
        resumen["correo"] = cuenta

    if g["conectada"]:
        s = g["servicios"]
        if s.get("tasks"):
            servicio("tasks", f_tasks)
        if s.get("calendar"):
            servicio("calendar", f_calendar)
        if s.get("gmail"):
            servicio("gmail", f_gmail)
    if c["ical"] or st.get("ical_cuales"):
        servicio("ical", f_ical)
    pend = sum(resumen.get(k, {}).get("pendientes_subir", 0) for k in ("tasks", "calendar"))
    resumen["pendientes_subir"] = pend
    if subir_primera or (g.get("primera") and not pend):
        g["primera"] = False
    g["ultima"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    st["resumen"] = resumen
    if not g["conectada"] or _conectada():       # desconectada a media vuelta: su estado ya se borró y no vuelve
        escribir_json(_ruta_estado(), st)
        cuentas.guardar_cuentas(c)
    errores = g["errores"]
    partes = [idioma.t("Sincronizado: {lista}", lista=", ".join(hechos)) if hechos else idioma.t("Nada que sincronizar")]
    if errores:
        partes.append(idioma.t("Con errores: {errores}", errores="; ".join(f"{k}: {v}" for k, v in errores.items())))
    if pend:
        partes.append(idioma.n(pend, "Hay 1 cosa solo en Aunori: «Subir» en Ajustes › Cuentas",
                               "Hay {n} cosas solo en Aunori: «Subir» en Ajustes › Cuentas"))
    return Resultado(not errores, ". ".join(partes) + ".", {"resumen": resumen, "errores": errores})


def _color(hexa: str) -> str:
    """El color de un calendario de Google, dicho con el más parecido de la paleta: así se lee sobre cualquier paisaje."""
    import colorsys
    from .base import ruta_repo

    def tono(h: str) -> float:
        return colorsys.rgb_to_hls(*(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))[0]
    try:
        t = tono(hexa)
        paleta = json.loads((ruta_repo() / "tema/paletas/fuente.json").read_text(encoding="utf-8"))["elementos"]
        return min((n for n in paleta if not n.startswith("_")), key=lambda n: min(abs(t - tono(paleta[n])), 1 - abs(t - tono(paleta[n]))))
    except (ValueError, KeyError, TypeError, OSError):
        return ""


def vuelta_drive() -> None:
    """Las carpetas vinculadas. En su hilo y con su candado: pueden tardar minutos."""
    from . import cuentas
    with compartido.cerrado("drive.lock", 0) as mia:
        g = cuentas.estado_cuentas()["google"]
        if not mia or not (g["conectada"] and g["servicios"].get("drive") and g.get("drive")):
            return
        ruta, viejo = state_dir() / "drive.json", leer_estado()
        try:
            d = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = {"hechas": viejo.get("drive_hechas", [])}
        error = ""
        try:
            if not (config_dir() / "rclone.conf").exists():
                preparar_rclone()
            errores, d["hechas"] = drive(g["drive"], d["hechas"])
            error = "; ".join(errores)
        except Exception as e:  # noqa: BLE001 — queda dicho en Ajustes › Cuentas
            error = str(e)[:200] or type(e).__name__
        if not _conectada():
            return
        escribir_json(ruta, {**d, "hora": time.time()})
        c = cuentas.estado_cuentas()
        f = c["google"]
        f["fallos"]["drive"] = f["fallos"].get("drive", 0) + 1 if error else 0
        if error:
            f["errores"]["drive"] = error
        else:
            f["errores"].pop("drive", None)
        cuentas.guardar_cuentas(c)
        if f["fallos"]["drive"] == 3:
            _avisar(idioma.t("No se pudo sincronizar {servicio}", servicio="Drive"), idioma.t("{error} · Ajustes › Cuentas", error=error[:160]), urgencia="critical")


def olvidar() -> None:
    """Al desconectar: en qué quedó con esa cuenta ya no vale. Al volver a conectar se compara todo de nuevo, y nada de lo
    que se haya quitado aquí entre tanto se borra en Google."""
    for n in ("sincronizar.json", "drive.json"):
        (state_dir() / n).unlink(missing_ok=True)
    compartido.olvidar_todas("google")


def quitar_de_google() -> None:
    """Desconectar con «Quitar también lo que solo vino de Google»: va a la papelera de Aunori."""
    pap = state_dir() / "papelera-google.json"
    quitado = {"tareas": [], "eventos": []}
    for n, k in (("tareas", "tareas"), ("agenda", "eventos")):
        d, _ = datos.cargar(n)
        quitado[k] = [x for x in d[k] if x.get("google")]
        datos.guardar(n, {**d, k: [x for x in d[k] if not x.get("google")]})
    escribir_json(pap, quitado)


# ── El servicio ──────────────────────────────────────────────────────────────────────────

def _mtime(n: str) -> float:
    try:
        return (config_dir() / f"{n}.json").stat().st_mtime
    except OSError:
        return 0


def _hay_ruta() -> bool:
    """¿Hay una ruta por defecto? Leer /proc es gratis; nmcli cada 10 s no lo era."""
    try:
        for l in Path("/proc/net/route").read_text().splitlines()[1:]:
            c = l.split()
            if len(c) > 2 and c[1] == "00000000" and c[0] != "lo":
                return True
        return any(c[0] == "0" * 32 and c[1] == "00" and c[-1] != "lo"
                   for c in (l.split() for l in Path("/proc/net/ipv6_route").read_text().splitlines()) if len(c) > 9)
    except (OSError, IndexError):
        return True


def main() -> int:
    import signal
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print("aunori-sincronizar: en marcha.", flush=True)
    from . import carpetas as carpetas_web
    from . import encargos_web, enlace
    vigia, vigia_c = enlace.Vigia(), carpetas_web.Vigia()
    vigia_c.avisada = vigia.archivos
    vigia_e = encargos_web.Vigia(vigia_c.avisada)
    vigia_e.avisada = vigia.encargos
    ultima, marcas, cambio, red = 0.0, (_mtime("tareas"), _mtime("agenda")), 0.0, True
    carpetas, ultima_d = None, 0.0
    while True:
        ahora = time.time()
        m = (_mtime("tareas"), _mtime("agenda"))
        if m != marcas:
            cambio, marcas = ahora, m
        hay_red = _hay_ruta()
        volvio = hay_red and not red
        red = hay_red
        pedido = (state_dir() / "sincronizar.ahora").exists()
        from . import cuentas
        con_correo = cuentas.estado_cuentas()["google"]["servicios"].get("gmail")
        if hay_red and (pedido or volvio or ahora - ultima >= 900 or (cambio and ahora - cambio >= 10)
                        or (con_correo and ahora - leer_estado().get("gmail_hora", 0) >= 300)):
            global _cambio_en_vuelta
            _cambio_en_vuelta = False
            try:
                (state_dir() / "sincronizar.ahora").unlink(missing_ok=True)
                r = vuelta()
                print(r.mensaje, flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"vuelta fallida: {e}", file=sys.stderr, flush=True)
            if ahora - ultima >= 900 or pedido or volvio:
                ultima = ahora
            cambio = time.time() if _cambio_en_vuelta else 0.0
            marcas = (_mtime("tareas"), _mtime("agenda"))
        ya = state_dir() / "drive.ahora"
        if hay_red and (ya.exists() or ahora - ultima_d >= 900) and not (carpetas and carpetas.is_alive()):
            ya.unlink(missing_ok=True)
            ultima_d = ahora
            carpetas = threading.Thread(target=vuelta_drive, daemon=True)
            carpetas.start()
        try:
            enlazada = vigia.paso(hay_red, volvio)
        except Exception as e:  # noqa: BLE001
            enlazada = False
            print(f"enlace: {e}", file=sys.stderr, flush=True)
        try:
            vigia_c.paso(hay_red)
        except Exception as e:  # noqa: BLE001
            print(f"carpetas: {e}", file=sys.stderr, flush=True)
        try:
            vigia_e.paso(hay_red)
        except Exception as e:  # noqa: BLE001
            print(f"encargos de la web: {e}", file=sys.stderr, flush=True)
        vigia.toca.wait(5 if enlazada else 10)      # si la web avisa de un cambio, no se espera
