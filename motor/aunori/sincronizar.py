# SPDX-License-Identifier: GPL-3.0-or-later
"""aunori-sincronizar (12 §7): concilia tareas.json y agenda.json con Google Tasks y Calendar,
avisa del correo importante (solo metadatos) y corre «rclone bisync» en las carpetas vinculadas.

Conciliación a tres bandas: para cada pendiente o evento se guarda la «base» (cómo quedó en la
última vuelta). Si cambió solo aquí, sube; si cambió solo en Google, baja; si cambió en los dos,
gana Google y la versión local se guarda en ~/.local/state/aunori/conflictos/ (12 §7.4).
Las funciones de conciliación reciben el «remoto» como objeto: la prueba usa uno falso.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any, Protocol

from . import compartido, datos, idioma
from .base import Resultado, config_dir, escribir_json, lanzar, state_dir

API_T = "https://tasks.googleapis.com/tasks/v1"
API_C = "https://www.googleapis.com/calendar/v3"
API_G = "https://gmail.googleapis.com/gmail/v1/users/me"
MARCA = re.compile(r"\s*\[aunori:([a-z0-9-]*)\]\s*$")


def _ruta_estado() -> Path:
    return state_dir() / "sincronizar.json"


def leer_estado() -> dict[str, Any]:
    try:
        return json.loads(_ruta_estado().read_text())
    except (OSError, ValueError):
        return {}


def _huella(x: dict[str, Any], campos: tuple[str, ...]) -> str:
    return hashlib.sha1(json.dumps([x.get(c, "") for c in campos], ensure_ascii=False).encode()).hexdigest()[:16]


def _huella_e(x: dict[str, Any]) -> str:
    """La de un evento. «recordar» solo cuenta si el evento lo tiene: así los de antes no cambian de huella."""
    h = _huella(x, CAMPOS_E)
    if "recordar" in x:
        h = hashlib.sha1(json.dumps([h, x["recordar"]]).encode()).hexdigest()[:16]
    return h


def _conflicto(tipo: str, local: dict[str, Any]) -> None:
    d = state_dir() / "conflictos"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{dt.datetime.now():%Y%m%d-%H%M%S}-{tipo}-{local['id']}.json").write_text(json.dumps(local, ensure_ascii=False, indent=1))


# ── Tasks ────────────────────────────────────────────────────────────────────────────────

CAMPOS_T = ("texto", "fecha", "hecha", "elemento")


class RemotoTareas(Protocol):
    def listas(self) -> dict[str, str]: ...                       # título → id
    def crear_lista(self, titulo: str) -> str: ...
    def tareas(self, lista: str) -> list[dict[str, Any]]: ...
    def crear(self, lista: str, t: dict[str, Any]) -> dict[str, Any]: ...
    def cambiar(self, lista: str, gid: str, t: dict[str, Any]) -> dict[str, Any]: ...
    def borrar(self, lista: str, gid: str) -> None: ...


class GoogleTareas:
    def __init__(self):
        from . import cuentas
        self.api = cuentas.api

    def listas(self):
        return {x["title"]: x["id"] for x in self.api("GET", f"{API_T}/users/@me/lists", params={"maxResults": 100}).get("items", [])}

    def crear_lista(self, titulo):
        return self.api("POST", f"{API_T}/users/@me/lists", {"title": titulo})["id"]

    def tareas(self, lista):
        out, tok = [], None
        while True:
            r = self.api("GET", f"{API_T}/lists/{lista}/tasks", params={"showCompleted": "true", "showHidden": "true",
                                                                        "showDeleted": "true", "maxResults": 100, "pageToken": tok})
            out += r.get("items", [])
            tok = r.get("nextPageToken")
            if not tok:
                return out

    def crear(self, lista, t):
        return self.api("POST", f"{API_T}/lists/{lista}/tasks", t)

    def cambiar(self, lista, gid, t):
        return self.api("PATCH", f"{API_T}/lists/{lista}/tasks/{gid}", t)

    def borrar(self, lista, gid):
        self.api("DELETE", f"{API_T}/lists/{lista}/tasks/{gid}")


def _a_google_t(x: dict[str, Any]) -> dict[str, Any]:
    g = {"title": x["texto"], "status": "completed" if x.get("hecha") else "needsAction", "notes": ""}
    g["due"] = f"{x['fecha']}T00:00:00.000Z" if x.get("fecha") else None
    return g


def _de_google_t(g: dict[str, Any], elemento: str) -> dict[str, Any]:
    x = {"texto": (g.get("title") or idioma.t("(sin título)"))[:200], "hecha": g.get("status") == "completed",
         "fecha": (g.get("due") or "")[:10]}
    if elemento:
        x["elemento"] = elemento
    return x


def conciliar_tareas(local: dict[str, Any], base: dict[str, Any], r: RemotoTareas, nombres: dict[str, str],
                     subir_nuevas: bool = True) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Devuelve (tareas.json nuevo, base nueva, informe). nombres: id del elemento → nombre."""
    inf = {"subidas": 0, "bajadas": 0, "borradas": 0, "conflictos": 0, "pendientes_subir": 0}
    listas = r.listas()
    ids_lista: dict[str, str] = {}

    general = "Aunori"

    def lista_de(elem: str) -> str:
        t = nombres.get(elem, general) if elem else general
        if t not in listas:
            listas[t] = r.crear_lista(t)
        ids_lista[elem] = listas[t]
        return listas[t]

    elem_de_lista = {listas[n]: e for e, n in nombres.items() if n in listas}
    if general in listas:
        elem_de_lista[listas[general]] = ""
    # también las listas que ya conoce la base, por id: si un elemento cambió de nombre, su lista
    # en Google conserva el viejo y sus tareas no se dan por borradas
    for b in base.values():
        if b.get("l") and b["l"] not in elem_de_lista and b["l"] in listas.values():
            elem_de_lista[b["l"]] = ""
    remotas: dict[str, tuple[str, dict[str, Any]]] = {}
    leidas: set[str] = set()
    for lid in list(elem_de_lista):
        for g in r.tareas(lid):
            remotas[g["id"]] = (lid, g)
        leidas.add(lid)

    tareas = [dict(x) for x in local["tareas"]]
    nueva_base: dict[str, Any] = {}
    por_gid = {x.get("google"): x for x in tareas if x.get("google")}
    for x in list(tareas):
        gid = x.get("google")
        h = _huella(x, CAMPOS_T)
        if not gid:
            if not subir_nuevas:
                inf["pendientes_subir"] += 1
                continue
            lid = lista_de(x.get("elemento", ""))
            g = r.crear(lid, _a_google_t(x))
            x["google"] = g["id"]
            nueva_base[g["id"]] = {"h": h, "u": g.get("updated", ""), "l": lid}
            inf["subidas"] += 1
            continue
        b = base.get(gid, {})
        lid, g = remotas.get(gid, (b.get("l", ""), None))
        if g is None or g.get("deleted"):
            if b and (g is not None or lid in leidas):   # se borró en Google: se borra aquí (con copia)
                _conflicto("tarea-borrada", x)
                tareas.remove(x)
                inf["borradas"] += 1
            elif b:
                nueva_base[gid] = b        # su lista no se leyó: no se sabe, se queda
            continue
        cambio_local = b.get("h") != h
        cambio_remoto = b.get("u") != g.get("updated")
        if cambio_local and cambio_remoto:
            _conflicto("tarea", x)
            inf["conflictos"] += 1
            cambio_local = False
        if cambio_local:
            g = r.cambiar(lid, gid, _a_google_t(x))
            inf["subidas"] += 1
        elif cambio_remoto:
            x.update(_de_google_t(g, elem_de_lista.get(lid, x.get("elemento", ""))))
            if not x.get("elemento"):
                x.pop("elemento", None)
            inf["bajadas"] += 1
        nueva_base[gid] = {"h": _huella(x, CAMPOS_T), "u": g.get("updated", ""), "l": lid}
    # borradas aquí: estaban en la base y ya no están en local
    for gid, b in base.items():
        if gid not in por_gid and gid in remotas and not remotas[gid][1].get("deleted"):
            r.borrar(b["l"], gid)
            inf["borradas"] += 1
    # nuevas en Google
    for gid, (lid, g) in remotas.items():
        if gid in por_gid or gid in base or g.get("deleted") or not g.get("title"):
            continue
        x = {"id": secrets.token_hex(4), **_de_google_t(g, elem_de_lista.get(lid, "")), "google": gid}
        tareas.append(x)
        nueva_base[gid] = {"h": _huella(x, CAMPOS_T), "u": g.get("updated", ""), "l": lid}
        inf["bajadas"] += 1
    return {**local, "tareas": tareas}, nueva_base, inf


# ── Calendar ─────────────────────────────────────────────────────────────────────────────

CAMPOS_E = ("titulo", "fecha", "hora", "fin", "elemento")


class RemotoAgenda(Protocol):
    def eventos(self, cal: str, token: str) -> tuple[list[dict[str, Any]], str]: ...
    def crear(self, cal: str, e: dict[str, Any]) -> dict[str, Any]: ...
    def cambiar(self, cal: str, gid: str, e: dict[str, Any]) -> dict[str, Any]: ...
    def borrar(self, cal: str, gid: str) -> None: ...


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
                p["timeMin"] = (hoy - dt.timedelta(days=30)).isoformat()
                p["timeMax"] = (hoy + dt.timedelta(days=365)).isoformat()
            try:
                r = self.api("GET", f"{API_C}/calendars/{_q(cal)}/events", params=p)
            except LookupError:            # 410: el token caducó, otra vez completa
                return self.eventos(cal, "")
            out += r.get("items", [])
            if "defaultReminders" in r:
                self.por_defecto[cal] = sorted({int(o.get("minutes", 0)) for o in r["defaultReminders"] or []
                                                if o.get("method", "popup") == "popup"})
            pag = r.get("nextPageToken")
            if not pag:
                return out, r.get("nextSyncToken", "")

    def crear(self, cal, e):
        return self.api("POST", f"{API_C}/calendars/{_q(cal)}/events", _a_google_e(e, self.zona))

    def cambiar(self, cal, gid, e):
        return self.api("PATCH", f"{API_C}/calendars/{_q(cal)}/events/{gid}", _a_google_e(e, self.zona))

    def borrar(self, cal, gid):
        try:
            self.api("DELETE", f"{API_C}/calendars/{_q(cal)}/events/{gid}")
        except RuntimeError as e:
            if "410" not in str(e) and "404" not in str(e):
                raise


def _q(s: str) -> str:
    import urllib.parse
    return urllib.parse.quote(s, safe="")


def _zona() -> str:
    try:
        return os.path.realpath("/etc/localtime").split("zoneinfo/", 1)[1]
    except IndexError:
        return "UTC"


def _a_google_e(x: dict[str, Any], zona: str) -> dict[str, Any]:
    desc = f"[aunori:{x.get('elemento', '')}]" if x.get("elemento") else ""
    if x.get("hora"):
        ini = dt.datetime.fromisoformat(f"{x['fecha']}T{x['hora']}")
        fin = dt.datetime.fromisoformat(f"{x['fecha']}T{x['fin']}") if x.get("fin") else ini + dt.timedelta(hours=1)
        g = {"summary": x["titulo"], "description": desc,
             "start": {"dateTime": ini.isoformat(), "timeZone": zona}, "end": {"dateTime": fin.isoformat(), "timeZone": zona}}
    else:
        d = dt.date.fromisoformat(x["fecha"])
        g = {"summary": x["titulo"], "description": desc, "start": {"date": d.isoformat()}, "end": {"date": (d + dt.timedelta(days=1)).isoformat()}}
    if isinstance(x.get("recordar"), list):   # sin «recordar», Google pone (o deja) los del calendario
        g["reminders"] = {"useDefault": False, "overrides": [{"method": "popup", "minutes": int(m)} for m in x["recordar"][:5]]}
    return g


def _recordar_de(g: dict[str, Any]) -> list[int] | None:
    """Los recordatorios de un evento de Google: sus minutos, o None si usa los de su calendario."""
    r = g.get("reminders")
    if not isinstance(r, dict) or r.get("useDefault", True):
        return None
    return sorted({int(o.get("minutes", 0)) for o in r.get("overrides") or [] if o.get("method", "popup") == "popup"})


def _limpio(x: dict[str, Any]) -> dict[str, Any]:
    if not x.get("elemento"):
        x.pop("elemento", None)
    if x.get("recordar", 0) is None:
        x.pop("recordar", None)
    return x


def _de_google_e(g: dict[str, Any]) -> dict[str, Any]:
    s, e = g.get("start", {}), g.get("end", {})
    x = {"titulo": (g.get("summary") or idioma.t("(sin título)"))[:120]}
    if "dateTime" in s:
        ini = dt.datetime.fromisoformat(s["dateTime"].replace("Z", "+00:00")).astimezone()
        fin = dt.datetime.fromisoformat(e.get("dateTime", s["dateTime"]).replace("Z", "+00:00")).astimezone()
        x.update(fecha=ini.date().isoformat(), hora=ini.strftime("%H:%M"), fin=fin.strftime("%H:%M") if fin.date() == ini.date() else "")
    else:
        x.update(fecha=s.get("date", "")[:10], hora="", fin="")
    m = MARCA.search(g.get("description") or "")
    if m and m.group(1):
        x["elemento"] = m.group(1)
    x["recordar"] = _recordar_de(g)   # None: los del calendario (_limpio lo quita)
    return x


def conciliar_agenda(local: dict[str, Any], base: dict[str, Any], r: RemotoAgenda, cal: str, token: str,
                     subir_nuevas: bool = True) -> tuple[dict[str, Any], dict[str, Any], str, dict[str, Any]]:
    """Solo el calendario destino va en las dos direcciones. Devuelve (agenda, base, token, informe)."""
    inf = {"subidas": 0, "bajadas": 0, "borradas": 0, "conflictos": 0, "pendientes_subir": 0}
    cambios, token2 = r.eventos(cal, token)
    remotos = {g["id"]: g for g in cambios}
    eventos = [dict(x) for x in local["eventos"]]
    nueva = dict(base)
    por_gid = {x.get("google"): x for x in eventos if x.get("google")}
    for x in list(eventos):
        gid = x.get("google", "")
        if gid.startswith(("ro:", "ical:")):
            continue
        h = _huella_e(x)
        if not gid:
            if not subir_nuevas:
                inf["pendientes_subir"] += 1
                continue
            g = r.crear(cal, x)
            x["google"] = g["id"]
            nueva[g["id"]] = {"h": h, "u": g.get("updated", "")}
            inf["subidas"] += 1
            continue
        b = base.get(gid, {})
        g = remotos.get(gid)
        if g is not None and g.get("status") == "cancelled":
            eventos.remove(x)
            nueva.pop(gid, None)
            inf["borradas"] += 1
            continue
        cambio_local = b.get("h") != h
        cambio_remoto = g is not None and b.get("u") != g.get("updated")
        if cambio_local and cambio_remoto:
            _conflicto("evento", x)
            inf["conflictos"] += 1
            cambio_local = False
        if cambio_local:
            g = r.cambiar(cal, gid, x)
            inf["subidas"] += 1
        elif cambio_remoto:
            x.update(_de_google_e(g))
            _limpio(x)
            inf["bajadas"] += 1
        elif g is not None and x.get("recordar") != _recordar_de(g):
            x["recordar"] = _recordar_de(g)   # los recordatorios que ya tenía en Google (la primera vuelta completa)
            _limpio(x)
        nueva[gid] = {"h": _huella_e(x), "u": (g or {}).get("updated", b.get("u", ""))}
    for gid in list(base):
        if gid not in por_gid and not (remotos.get(gid, {}).get("status") == "cancelled"):
            r.borrar(cal, gid)
            nueva.pop(gid, None)
            inf["borradas"] += 1
    for gid, g in remotos.items():
        if gid in por_gid or gid in base or g.get("status") == "cancelled":
            continue
        x = _limpio({"id": secrets.token_hex(4), **_de_google_e(g), "google": gid})
        eventos.append(x)
        nueva[gid] = {"h": _huella_e(x), "u": g.get("updated", "")}
        inf["bajadas"] += 1
    return {**local, "eventos": eventos}, nueva, token2, inf


def calendarios_ajenos(local: dict[str, Any], cal: str, lista: list[dict[str, Any]], prefijo: str) -> dict[str, Any]:
    """Calendarios de solo lectura (otros de Google o iCal): se reemplazan enteros, nunca se suben."""
    eventos = [x for x in local["eventos"] if not x.get("google", "").startswith(f"{prefijo}{cal}:")]
    for g in lista:
        if g.get("status") == "cancelled":
            continue
        x = {"id": "r" + hashlib.sha1(f"{cal}{g['id']}".encode()).hexdigest()[:10], **_de_google_e(g), "google": f"{prefijo}{cal}:{g['id']}"}
        x.pop("elemento", None)
        eventos.append(_limpio(x))
    return {**local, "eventos": eventos}


def _ics_fecha(val: str) -> dt.date | None:
    s = re.sub(r"[^0-9]", "", val)[:8]
    if len(s) != 8:
        return None
    try:
        return dt.date(int(s[:4]), int(s[4:6]), int(s[6:8]))
    except ValueError:
        return None


def _ics_dt(val: str) -> dt.datetime | None:
    s = val.strip()
    z = dt.timezone.utc if s.endswith("Z") else None
    limpio = s.rstrip("Z").split("+")[0].split("-")[0]
    for fmt, largo in (("%Y%m%dT%H%M%S", 15), ("%Y%m%dT%H%M", 13)):
        if len(limpio) >= largo:
            try:
                return dt.datetime.strptime(limpio[:largo], fmt).replace(tzinfo=z)
            except ValueError:
                pass
    d = _ics_fecha(s)
    return dt.datetime(d.year, d.month, d.day, tzinfo=z) if d else None


def leer_ical(texto: str) -> list[dict[str, Any]]:
    """Lo mínimo de un .ics: VEVENT con UID, SUMMARY, DTSTART y DTEND, en la forma de Google."""
    texto = re.sub(r"\r?\n[ \t]", "", texto)
    out = []
    hoy = dt.date.today()
    for bloque in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", texto, re.S):
        c: dict[str, str] = {}
        solo_fecha = False
        for linea in bloque.strip().splitlines():
            if ":" in linea:
                k, v = linea.split(":", 1)
                clave = k.split(";", 1)[0].strip().upper()
                c[clave] = v.strip()
                if clave == "DTSTART":
                    solo_fecha = "VALUE=DATE" in k.upper()
        ini = c.get("DTSTART", "")
        if not ini:
            continue
        resumen = c.get("SUMMARY", "").replace("\\,", ",").replace("\\;", ";").replace("\\n", " ").replace("\\\\", "\\")
        g: dict[str, Any] = {"id": hashlib.sha1(c.get("UID", ini).encode()).hexdigest()[:12], "summary": resumen}
        if solo_fecha or len(ini.strip()) == 8:
            d = _ics_fecha(ini)
            if not d:
                continue
            g["start"] = {"date": d.isoformat()}
        else:
            t = _ics_dt(ini)
            if not t:
                continue
            fin = c.get("DTEND", ini)
            tf = _ics_dt(fin) or t
            d = t.date()
            g["start"], g["end"] = {"dateTime": t.isoformat()}, {"dateTime": tf.isoformat()}
        if hoy - dt.timedelta(days=30) <= d <= hoy + dt.timedelta(days=365):
            out.append(g)
    return out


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
    if r.returncode != 0 or "RCLONE_ENCRYPT_V0" not in p.read_text(errors="replace")[:40]:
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
            g["errores"][nombre] = str(e)[:200]
            g["fallos"][nombre] = g["fallos"].get(nombre, 0) + 1
            caducado = str(e) == idioma.t("El permiso de Google caducó o se quitó: vuelve a conectar.") or "caducó" in str(e)
            if g["fallos"][nombre] == 3 or caducado:
                _avisar(idioma.t("No se pudo sincronizar {servicio}", servicio=nombre.capitalize()),
                        idioma.t("{error} · Ajustes › Cuentas", error=str(e)[:160]), urgencia="critical")

    def f_tasks():
        local, _ = datos.cargar("tareas")
        nuevo, base, inf = conciliar_tareas(local, st.get("tasks", {}), GoogleTareas(), _nombres(), subir_nuevas=not primera)
        if not _conectada():
            return
        nuevo = _fusionar(local, nuevo, "tareas")
        if nuevo != local:
            datos.guardar("tareas", nuevo)
        st["tasks"] = base
        resumen["tasks"] = inf
        if inf["conflictos"]:
            _avisar(idioma.t("Cambió en los dos lados"),
                    idioma.t("Quedó la versión del teléfono; la tuya está en Ajustes › Cuentas › Conflictos."))

    def f_calendar():
        local, _ = datos.cargar("agenda")
        cal = g.get("destino") or "primary"
        ga = GoogleAgenda()
        tok = st.get("cal_token", "") if st.get("recordar_v") == 1 else ""   # una vuelta completa trae los recordatorios de antes
        nuevo, base, tok, inf = conciliar_agenda(local, st.get("calendar", {}), ga, cal, tok, subir_nuevas=not primera)
        for otro in g.get("calendarios") or []:
            if otro != cal:
                evs, _ = ga.eventos(otro, "")
                nuevo = calendarios_ajenos(nuevo, otro, evs, "ro:")
        if not _conectada():
            return
        st["recordar_v"] = 1
        if ga.por_defecto:   # los recordatorios de siempre de cada calendario
            st["avisos_cal"] = {**(st.get("avisos_cal") or {}), **ga.por_defecto, "_destino": cal}
        nuevo = _fusionar(local, nuevo, "agenda")
        if nuevo != local:
            datos.guardar("agenda", nuevo)
        st.update(calendar=base, cal_token=tok)
        resumen["calendar"] = inf
        if inf["conflictos"]:
            _avisar(idioma.t("Cambió en los dos lados"),
                    idioma.t("Quedó el evento del teléfono; el tuyo está en Ajustes › Cuentas › Conflictos."))

    def f_ical():
        local, _ = datos.cargar("agenda")
        nuevo = local
        for i, url in enumerate(c["ical"]):
            with urllib.request.urlopen(url, timeout=30) as r:
                nuevo = calendarios_ajenos(nuevo, str(i), leer_ical(r.read().decode("utf-8", "replace")), "ical:")
        if nuevo != local:
            datos.guardar("agenda", nuevo)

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

    def f_drive():
        if time.time() - st.get("drive_hora", 0) < 870 and not solo and not st.get("drive_ya"):
            return
        if not (config_dir() / "rclone.conf").exists():
            preparar_rclone()
        errores, hechas = drive(g.get("drive", {}), st.get("drive_hechas", []))
        st.update(drive_hechas=hechas, drive_hora=time.time(), drive_ya=False)
        if errores:
            raise RuntimeError("; ".join(errores))

    if g["conectada"]:
        s = g["servicios"]
        if s.get("tasks"):
            servicio("tasks", f_tasks)
        if s.get("calendar"):
            servicio("calendar", f_calendar)
        if s.get("gmail"):
            servicio("gmail", f_gmail)
        if s.get("drive") and g.get("drive"):
            servicio("drive", f_drive)
    if c["ical"]:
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


def quitar_de_google() -> None:
    """Desconectar con «Quitar también lo que solo vino de Google»: va a la papelera de Aunori."""
    pap = state_dir() / "papelera-google.json"
    quitado = {"tareas": [], "eventos": []}
    for n, k in (("tareas", "tareas"), ("agenda", "eventos")):
        d, _ = datos.cargar(n)
        quitado[k] = [x for x in d[k] if x.get("google")]
        datos.guardar(n, {**d, k: [x for x in d[k] if not x.get("google")]})
    escribir_json(pap, quitado)
    try:
        _ruta_estado().unlink()
    except OSError:
        pass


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
    ultima, marcas, cambio, red = 0.0, (_mtime("tareas"), _mtime("agenda")), 0.0, True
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
        time.sleep(10)
