# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «cuentas» (15): Google como herramienta de sincronización, con el cliente propio de cada
persona (12 §2.1). Las claves van al llavero (Secret Service, «secret-tool»), nunca a un archivo;
~/.config/aunori/cuentas.json solo guarda el estado.

  aunori cuentas cliente "<id>" "<secreto>"       guarda el cliente de OAuth (llavero)
  aunori cuentas conectar                         abre el navegador y espera el permiso (5 min)
  aunori cuentas servicio <calendar|tasks|drive|gmail> <sí|no>
  aunori cuentas ical "<dirección secreta>"       calendario de solo lectura, sin cliente (12 §2.4)
  aunori cuentas desconectar [--locales]          borra la llave; lo local se queda (12 §9)
  aunori cuentas estado | sincronizar              (lecturas)
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any

from . import compartido, conciliar, idioma
from .acciones import accion, lectura
from .base import Resultado, abrir, config_dir, ejecutar, state_dir

AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
REVOCAR = "https://oauth2.googleapis.com/revoke"
ALCANCES = {   # 12 §2.3: solo los de los servicios encendidos
    "calendar": ["https://www.googleapis.com/auth/calendar.events", "https://www.googleapis.com/auth/calendar.calendarlist.readonly"],
    "tasks": ["https://www.googleapis.com/auth/tasks"],
    "drive": ["https://www.googleapis.com/auth/drive"],
    "gmail": ["https://www.googleapis.com/auth/gmail.metadata"],
}
SERVICIOS = tuple(ALCANCES)


# ── Llavero ──────────────────────────────────────────────────────────────────────────────

def _llave_leer(clave: str) -> str:
    if not shutil.which("secret-tool"):
        return ""
    r = ejecutar(["secret-tool", "lookup", "servicio", "aunori", "clave", clave], timeout=10)
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else ""


def llavero_cerrado() -> bool:
    """¿Está bloqueado? Se pregunta sin abrirlo: pedirle una clave haría salir su ventana de contraseña."""
    if not shutil.which("busctl"):
        return False
    r = ejecutar(["busctl", "--user", "get-property", "org.freedesktop.secrets", "/org/freedesktop/secrets/aliases/default",
                  "org.freedesktop.Secret.Collection", "Locked"], timeout=5)
    return r.stdout.strip() == "b true"


def abrir_llavero() -> bool:
    """Lo abre con su propia ventana de contraseña y espera la respuesta. Solo cuando la persona pidió algo que lo necesita."""
    if not llavero_cerrado() or os.environ.get("AUNORI_SIN_SISTEMA") == "1":
        return not llavero_cerrado()
    from gi.repository import Gio, GLib
    s, raiz, nada = "org.freedesktop.secrets", "/org/freedesktop/secrets", Gio.DBusCallFlags.NONE
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        _, aviso = bus.call_sync(s, raiz, "org.freedesktop.Secret.Service", "Unlock", GLib.Variant("(ao)", ([f"{raiz}/aliases/default"],)),
                                 None, nada, 15000, None).unpack()
        if aviso != "/":
            lazo = GLib.MainLoop()
            bus.signal_subscribe(s, "org.freedesktop.Secret.Prompt", "Completed", aviso, None, Gio.DBusSignalFlags.NONE, lambda *_: lazo.quit())
            bus.call_sync(s, aviso, "org.freedesktop.Secret.Prompt", "Prompt", GLib.Variant("(s)", ("",)), None, nada, 15000, None)
            GLib.timeout_add_seconds(180, lazo.quit)
            lazo.run()
    except GLib.Error:
        return False
    return not llavero_cerrado()


def llave(clave: str, pedir: bool = False) -> str:
    """Como _llave_leer, pero no confunde «no hay ninguna» («») con «el llavero no contesta» (falla): a quien va a
    guardar una clave nueva le importa, porque pisaría la buena. Con «pedir», si está cerrado ofrece abrirlo."""
    if not shutil.which("secret-tool"):
        raise RuntimeError(idioma.t("Falta secret-tool (libsecret): sin llavero no se guardan claves."))
    if pedir:
        abrir_llavero()
    r = ejecutar(["secret-tool", "lookup", "servicio", "aunori", "clave", clave], timeout=60)
    v = r.stdout.strip()
    if not v and (r.stderr.strip() or llavero_cerrado()):
        raise RuntimeError(idioma.t("El llavero sigue cerrado: ahí se guardan las claves.") if llavero_cerrado() else idioma.t("El llavero no contesta: ¿está desbloqueado?"))
    return v


def _llave_poner(clave: str, valor: str) -> None:
    if not shutil.which("secret-tool"):
        raise RuntimeError(idioma.t("Falta secret-tool (libsecret): sin llavero no se guardan claves."))
    try:
        # si el llavero está cerrado o aún no existe, sale su ventana: da tiempo de escribir la contraseña
        r = subprocess.run(["secret-tool", "store", "--label", f"Aunori: {clave}", "servicio", "aunori", "clave", clave],
                           input=valor, text=True, capture_output=True, timeout=180)
    except subprocess.TimeoutExpired:
        raise RuntimeError(idioma.t("El llavero sigue cerrado: ahí se guardan las claves.")) from None
    if r.returncode != 0:
        raise RuntimeError(idioma.t("El llavero no aceptó la clave: ¿está desbloqueado? {error}",
                                    error=r.stderr.strip()[:120]))


def _llave_borrar(clave: str) -> None:
    if shutil.which("secret-tool"):
        ejecutar(["secret-tool", "clear", "servicio", "aunori", "clave", clave], timeout=10)


# ── Estado (sin secretos) ────────────────────────────────────────────────────────────────

FABRICA = {"version": 1, "google": {"conectada": False, "servicios": {s: False for s in SERVICIOS}, "calendarios": [],
                                    "destino": "", "ultima": "", "errores": {}, "fallos": {}, "drive": {}},
           "ical": []}


def _completas(d: dict[str, Any]) -> dict[str, Any]:
    f = json.loads(json.dumps(FABRICA["google"]))        # una copia: quien la recibe la cambia
    g = {**f, **(d.get("google") or {})}
    g["servicios"] = {**f["servicios"], **(g.get("servicios") or {})}
    return {"version": 1, "google": g, "ical": d.get("ical") or []}


def estado_cuentas() -> dict[str, Any]:
    try:
        texto = (config_dir() / "cuentas.json").read_text(encoding="utf-8")
        return compartido.con_texto(_completas(json.loads(texto)), texto)
    except (OSError, ValueError, AttributeError):
        return _completas({})


def guardar_cuentas(d: dict[str, Any]) -> None:
    """Sin pisar lo que la persona cambió mientras se hablaba con Google (una vuelta con Drive tarda minutos).
    0o600 porque lleva URLs secretas iCal."""
    compartido.guardar(config_dir() / "cuentas.json", d, completar=_completas, modo=0o600)


def cliente() -> tuple[str, str]:
    try:
        c = json.loads(_llave_leer("google-cliente") or "{}")
    except ValueError:
        c = {}
    return c.get("id", ""), c.get("secreto", "")


# ── OAuth (app de escritorio: redirección a 127.0.0.1 con PKCE) ──────────────────────────

def _post(url: str, campos: dict[str, str]) -> dict[str, Any]:
    import urllib.request
    import urllib.error
    req = urllib.request.Request(url, data=urllib.parse.urlencode(campos).encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode(errors="replace")
        raise RuntimeError(idioma.t("Google respondió {codigo}: {cuerpo}", codigo=e.code, cuerpo=cuerpo[:200])) from None


def token_acceso() -> str:
    """Un token vigente: el guardado o uno nuevo con la llave de refresco."""
    try:
        t = json.loads(_llave_leer("google-token") or "{}")
    except ValueError:
        t = {}
    if not t.get("refresh_token"):
        raise RuntimeError(idioma.t("Google no está conectado: Ajustes › Cuentas › Conectar."))
    if t.get("access_token") and t.get("vence", 0) > time.time() + 60:
        return t["access_token"]
    cid, sec = cliente()
    try:
        n = _post(TOKEN, {"client_id": cid, "client_secret": sec, "refresh_token": t["refresh_token"], "grant_type": "refresh_token"})
    except RuntimeError as e:
        if "invalid_grant" in str(e):
            raise RuntimeError(idioma.t("El permiso de Google caducó o se quitó: vuelve a conectar.")) from None
        raise
    t.update({"access_token": n["access_token"], "vence": time.time() + int(n.get("expires_in", 3600))})
    _llave_poner("google-token", json.dumps(t))
    return t["access_token"]


def api(metodo: str, url: str, cuerpo: Any = None, params: dict[str, Any] | None = None) -> Any:
    import urllib.request
    import urllib.error
    if params:
        url += "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None}, doseq=True)
    req = urllib.request.Request(url, method=metodo, data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
                                 headers={"Authorization": "Bearer " + token_acceso(), "Content-Type": "application/json"})
    for espera in (1, 3, 8, 0):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                b = r.read()
                return json.loads(b) if b else {}
        except urllib.error.HTTPError as e:
            cuerpo_e = e.read().decode(errors="replace")
            if e.code in (404, 410):
                raise conciliar.NoEsta(idioma.t("Google {codigo}: {cuerpo}", codigo=e.code, cuerpo=cuerpo_e[:160])) from None
            # «vas muy rápido» o un tropiezo suyo: otra vez en un momento (crear algo, solo si es seguro que no se creó)
            rapido = e.code == 429 or e.code == 403 and "rateLimit" in cuerpo_e.replace("userRate", "rate")
            if not espera or not (rapido or e.code >= 500 and metodo != "POST"):
                raise RuntimeError(idioma.t("Google {codigo}: {cuerpo}", codigo=e.code, cuerpo=cuerpo_e[:160])) from None
        time.sleep(espera)
    return {}


def _conectar(_v: Any) -> None:
    import hashlib
    import secrets
    import http.server
    cid, sec = cliente()
    if not cid:
        raise RuntimeError(idioma.t("Primero pega el ID y el secreto del cliente (paso 5 del asistente)."))
    d = estado_cuentas()
    servicios = [s for s, x in d["google"]["servicios"].items() if x] or list(SERVICIOS)
    alcance = " ".join(a for s in servicios for a in ALCANCES[s])
    verificador = secrets.token_urlsafe(48)
    reto = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b"=").decode()
    estado = secrets.token_urlsafe(16)
    llegado: dict[str, str] = {}

    class Manejador(http.server.BaseHTTPRequestHandler):
        def do_GET(self):   # noqa: N802
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            if q.get("state") == estado:
                llegado.update(q)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            ok = "code" in q and q.get("state") == estado
            self.wfile.write(("<html><body style='font-family:sans-serif;background:#18130f;color:#f7efe3;text-align:center;padding-top:20vh'>"
                              + (f"<h2>{idioma.t('Listo: Aunori ya tiene el permiso.')}</h2><p>{idioma.t('Puedes cerrar esta pestaña.')}</p>" if ok
                                 else f"<h2>{idioma.t('No se dio el permiso.')}</h2><p>{idioma.t('Vuelve a Aunori e inténtalo otra vez.')}</p>")
                              + "</body></html>").encode())

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Manejador)
    redir = f"http://127.0.0.1:{srv.server_port}"
    url = AUTH + "?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redir, "response_type": "code", "scope": alcance, "state": estado,
        "code_challenge": reto, "code_challenge_method": "S256", "access_type": "offline", "prompt": "consent"})
    hilo = threading.Thread(target=lambda: [srv.handle_request() for _ in range(5) if not llegado], daemon=True)
    hilo.start()
    abrir(url)
    hilo.join(300)
    srv.server_close()
    if "code" not in llegado:
        # «Acceso bloqueado… Error 403: access_denied» no vuelve aquí: Google lo corta antes de pedir el permiso
        if "error" in llegado:
            raise RuntimeError(idioma.t(
                "No llegó el permiso ({error}). Si Google dijo «Acceso bloqueado» (Error 403: access_denied), "
                "tu app sigue «En pruebas»: en la consola, Google Auth Platform › Público, pulsa «Publicar app» "
                "(o agrega tu correo en «Usuarios de prueba») y vuelve a conectar.",
                error=llegado["error"],
            ))
        raise RuntimeError(idioma.t(
            "No llegó el permiso. Si Google dijo «Acceso bloqueado» (Error 403: access_denied), "
            "tu app sigue «En pruebas»: en la consola, Google Auth Platform › Público, pulsa «Publicar app» "
            "(o agrega tu correo en «Usuarios de prueba») y vuelve a conectar."
        ))
    t = _post(TOKEN, {"client_id": cid, "client_secret": sec, "code": llegado["code"], "code_verifier": verificador,
                      "redirect_uri": redir, "grant_type": "authorization_code"})
    if not t.get("refresh_token"):
        raise RuntimeError(idioma.t("Google no dio la llave de refresco: quita el acceso de Aunori en tu cuenta y vuelve a conectar."))
    _llave_poner("google-token", json.dumps({"refresh_token": t["refresh_token"], "access_token": t.get("access_token", ""),
                                             "vence": time.time() + int(t.get("expires_in", 3600)), "alcance": alcance}))
    d["google"]["conectada"] = True
    d["google"]["primera"] = True       # 12 §7: baja todo y pregunta antes de subir
    if not any(d["google"]["servicios"].values()):
        d["google"]["servicios"] = {s: s in ("calendar", "tasks") for s in SERVICIOS}
    guardar_cuentas(d)
    _sincronizar_servicio(True)


def _sincronizar_servicio(activar: bool) -> None:
    if os.environ.get("AUNORI_SIN_SISTEMA"):
        return
    activar = activar or (config_dir() / "enlace.json").exists()      # Aunori web (enlace.py) va en el mismo servicio
    ejecutar(["systemctl", "--user", "enable" if activar else "disable", "--now", "aunori-sincronizar.service"], timeout=15)


accion(id="cuentas.conectar", area="cuentas", orden="conectar", resumen="Google conectado", uso="",
       validar=lambda a: True, leer=lambda: estado_cuentas()["google"]["conectada"], aplicar=_conectar, deshacible=False,
       verificar=lambda v: estado_cuentas()["google"]["conectada"], describir=lambda v: idioma.t("listo") if v else "")


def _val_cliente(args: list[str]) -> dict[str, str]:
    cid = args[0].strip() if len(args) >= 1 else ""
    sec = args[1].strip() if len(args) >= 2 else ""
    if len(args) != 2 or not cid.endswith(".apps.googleusercontent.com") or len(sec) < 10:
        raise ValueError(idioma.t("Pega el ID (termina en .apps.googleusercontent.com) y el secreto del cliente."))
    return {"id": cid, "secreto": sec}


accion(id="cuentas.cliente", area="cuentas", orden="cliente", resumen="Cliente de Google guardado", uso='"<id>" "<secreto>"',
       validar=_val_cliente, leer=lambda: None, deshacible=False,
       aplicar=lambda v: _llave_poner("google-cliente", json.dumps(v)) if v else None,
       verificar=lambda v: v is None or cliente()[0] == v["id"], describir=lambda v: idioma.t("en el llavero") if v else "")


def _val_servicio(args: list[str]) -> dict[str, Any]:
    if len(args) != 2 or args[0] not in SERVICIOS or args[1].lower() not in ("sí", "si", "no", "yes", "y", "sim", "sì", "да", "д", "não", "nao", "нет", "н"):
        raise ValueError(idioma.t("Uso: aunori cuentas servicio <calendar|tasks|drive|gmail> <sí|no>."))
    si = args[1].lower() in ("sí", "si", "yes", "y", "sim", "sì", "да", "д")
    if args[0] == "drive" and si and not shutil.which("rclone"):
        raise ValueError(idioma.t("Drive necesita rclone: instálalo desde Ajustes › Cuentas."))
    s = dict(estado_cuentas()["google"]["servicios"])
    s[args[0]] = si
    return s


def _poner_servicios(s: dict[str, bool]) -> None:
    d = estado_cuentas()
    d["google"]["servicios"] = s
    guardar_cuentas(d)


accion(id="cuentas.servicio", area="cuentas", orden="servicio", resumen="Servicio de Google", uso="<servicio> <sí|no>",
       validar=_val_servicio, leer=lambda: estado_cuentas()["google"]["servicios"], aplicar=_poner_servicios,
       verificar=lambda v: estado_cuentas()["google"]["servicios"] == v,
       describir=lambda v: ", ".join(k for k, x in v.items() if x) or idioma.t("ninguno") if isinstance(v, dict) else str(v))


def _val_ical(args: list[str]) -> list[str]:
    l = estado_cuentas()["ical"]
    if len(args) == 2 and args[0] == "quitar":   # la dirección es secreta: no va al registro, así que se quita por número
        if not args[1].isdigit() or not 1 <= int(args[1]) <= len(l):
            raise ValueError(idioma.t("Di cuál quitar, del 1 al {n}.", n=len(l)) if l else idioma.t("No hay calendarios iCal."))
        return l[:int(args[1]) - 1] + l[int(args[1]):]
    url = args[0].strip() if len(args) == 1 else ""
    if url.startswith("webcal://"):
        url = "https" + url[6:]
    if len(args) != 1 or not re.match(r"https://[^\s/]+\.[^\s]+$", url):
        raise ValueError(idioma.t("Pega la «dirección secreta en formato iCal» (https://…/basic.ics)."))
    return l + [url] if url not in l else l


def _poner_ical(l: list[str]) -> None:
    d = estado_cuentas()
    d["ical"] = l
    guardar_cuentas(d)
    _sincronizar_servicio(bool(d["google"]["conectada"] or l))


accion(id="cuentas.ical", area="cuentas", orden="ical", resumen="Calendario iCal", uso='"<dirección secreta>" | quitar <n>',
       validar=_val_ical, leer=lambda: estado_cuentas()["ical"], aplicar=_poner_ical, deshacible=False,
       verificar=lambda v: estado_cuentas()["ical"] == v,
       describir=lambda v: idioma.n(len(v), "1 calendario de solo lectura", "{n} calendarios de solo lectura") if isinstance(v, list) else "")


def _desconectar(v: dict[str, Any]) -> None:
    if not v:
        return
    try:
        t = json.loads(_llave_leer("google-token") or "{}")
        if t.get("refresh_token"):
            _post(REVOCAR, {"token": t["refresh_token"]})
    except Exception:  # noqa: BLE001 — sin red: igual se borra la llave local
        pass
    _llave_borrar("google-token")
    _llave_borrar("rclone")
    (config_dir() / "rclone.conf").unlink(missing_ok=True)
    d = estado_cuentas()
    d["google"].update({"conectada": False, "ultima": "", "errores": {}, "fallos": {}})
    guardar_cuentas(d)
    if not d["ical"]:
        _sincronizar_servicio(False)
    from . import sincronizar
    if v.get("locales"):   # «Quitar también lo que solo vino de Google» (a la papelera de Aunori)
        sincronizar.quitar_de_google()
    sincronizar.olvidar()


accion(id="cuentas.desconectar", area="cuentas", orden="desconectar", resumen="Google desconectado", uso="[--locales]",
       validar=lambda a: {"locales": "--locales" in a}, leer=lambda: None, aplicar=_desconectar, deshacible=False,
       verificar=lambda v: not estado_cuentas()["google"]["conectada"], describir=lambda v: idioma.t("lo local se queda") if v else "")


def _conflictos() -> list[dict[str, Any]]:
    d = state_dir() / "conflictos"
    if not d.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for p in sorted(d.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[:50]:
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            st_p = p.stat()
        except (OSError, ValueError):
            continue
        tipo = "evento" if "-evento-" in p.name else ("tarea-borrada" if "-tarea-borrada-" in p.name else "tarea")
        resumen = raw.get("texto") or raw.get("titulo") or p.stem
        hora = dt.datetime.fromtimestamp(st_p.st_mtime).astimezone().isoformat(timespec="minutes")
        out.append({"archivo": p.name, "ruta": str(p), "tipo": tipo, "hora": hora, "resumen": resumen, "datos": raw})
    return out


def _val_conflicto(args: list[str]) -> str:
    if len(args) != 1 or not args[0]:
        raise ValueError(idioma.t("Uso: aunori cuentas conflicto-descartar <archivo|todos>."))
    nombre = args[0]
    if nombre == "todos":
        return "todos"
    if Path(nombre).name != nombre or "/" in nombre or ".." in nombre or not nombre.endswith(".json"):
        raise ValueError(idioma.t("Nombre de conflicto no válido."))
    if not (state_dir() / "conflictos" / nombre).is_file():
        raise ValueError(idioma.t("No existe el conflicto «{nombre}».", nombre=nombre))
    return nombre


def _descartar_conflicto(v: str) -> None:
    d = state_dir() / "conflictos"
    if v == "todos":
        if d.is_dir():
            for p in d.glob("*.json"):
                p.unlink(missing_ok=True)
        return
    (d / v).unlink(missing_ok=True)


accion(id="cuentas.conflicto_descartar", area="cuentas", orden="conflicto-descartar",
       resumen="Conflicto descartado", uso="<archivo|todos>", validar=_val_conflicto,
       leer=lambda: None, aplicar=_descartar_conflicto, deshacible=False,
       verificar=lambda v: True, describir=str)


def estado(args: list[str]) -> Resultado:
    d = estado_cuentas()
    d["cliente"] = bool(cliente()[0])
    d["llavero"] = bool(shutil.which("secret-tool"))
    d["llavero_cerrado"] = llavero_cerrado()
    d["rclone"] = bool(shutil.which("rclone"))
    g = d["google"]
    alcances: list[str] = []
    if g["conectada"]:
        try:
            tok = json.loads(_llave_leer("google-token") or "{}")
            alcances = str(tok.get("alcance", "")).split()
        except ValueError:
            alcances = []
    d["alcances"] = alcances
    d["faltan_permisos"] = {
        s: bool(g["conectada"] and alcances and any(a not in alcances for a in ALCANCES[s]))
        for s in SERVICIOS
    }
    d["conflictos"] = _conflictos()
    try:
        d["sincronizacion"] = json.loads((state_dir() / "sincronizar.json").read_text()).get("resumen", {})
    except (OSError, ValueError):
        d["sincronizacion"] = {}
    from . import enlace
    w = enlace.estado([])
    d["enlace"] = {**w.datos, "mensaje": w.mensaje}
    est = idioma.t("Google conectado") if g["conectada"] else idioma.t("Google sin conectar")
    msg = idioma.t("{estado} · última sincronización {hora}", estado=est, hora=g["ultima"][11:16]) if g.get("ultima") else est
    return Resultado(True, msg, d)


def llavero(args: list[str]) -> Resultado:
    """Abre el llavero con su ventana de contraseña (si no se abrió al entrar)."""
    return Resultado(True, idioma.t("El llavero está abierto.")) if abrir_llavero() else Resultado(False, idioma.t("El llavero sigue cerrado: ahí se guardan las claves."))


def sincronizar_ya(args: list[str]) -> Resultado:
    from . import sincronizar
    d = estado_cuentas()
    if not d["google"]["conectada"] and not d["ical"]:
        return Resultado(False, idioma.t("No hay cuentas conectadas: Ajustes › Cuentas."), {})
    if d["google"]["servicios"].get("drive") and d["google"].get("drive"):
        (state_dir() / "drive.ahora").touch()       # las carpetas pueden tardar: las lleva el servicio, aparte
    return sincronizar.vuelta(subir_primera="--subir" in args)


def _val_vincular(args: list[str]) -> dict[str, str]:
    """aunori cuentas vincular <elemento> [carpeta en Drive] (o «quitar»): 12 §5."""
    from . import entornos
    f = entornos.foto()
    el = next((e for e in f["elementos"]["elementos"] if e["id"] == (args[0] if args else "")), None)
    if not el or not el.get("carpeta"):
        raise ValueError(idioma.t("Di el elemento (su id) con carpeta: aunori cuentas vincular <elemento> [carpeta en Drive|quitar]."))
    if not shutil.which("rclone"):
        raise ValueError(idioma.t("Drive necesita rclone: instálalo desde Ajustes › Cuentas."))
    v = dict(estado_cuentas()["google"].get("drive") or {})
    if len(args) > 1 and args[1] == "quitar":
        v.pop(el["carpeta"], None)
    else:
        ent = next((e["nombre"] for e in f["entornos"]["entornos"] if e.get("id") == el["entorno"]), el["entorno"])
        v[el["carpeta"]] = args[1] if len(args) > 1 and args[1] else f"Aunori/{ent}/{el['nombre']}"
    return v


def _poner_drive(v: dict[str, str]) -> None:
    d = estado_cuentas()
    d["google"]["drive"] = v
    guardar_cuentas(d)
    (state_dir() / "drive.ahora").touch()


accion(id="cuentas.vincular", area="cuentas", orden="vincular", resumen="Carpetas en Drive", uso="<elemento> [carpeta en Drive|quitar]",
       validar=_val_vincular, leer=lambda: estado_cuentas()["google"].get("drive") or {}, aplicar=_poner_drive,
       verificar=lambda v: (estado_cuentas()["google"].get("drive") or {}) == v,
       describir=lambda v: idioma.n(len(v), "1 vinculada", "{n} vinculadas") if isinstance(v, dict) else str(v))


def _val_calendario(args: list[str]) -> list[str]:
    """aunori cuentas calendario <id o nombre> <sí|no>: otro calendario de la misma cuenta, de solo lectura (12 §2.3)."""
    g = estado_cuentas()["google"]
    lista = g.get("lista") or []
    if len(args) != 2:
        raise ValueError(idioma.t("Uso: aunori cuentas calendario <nombre> <sí|no>. Hay: {lista}.", lista=", ".join(x["nombre"] for x in lista) or "—"))
    c = next((x for x in lista if args[0] == x["id"]), None) or next((x for x in lista if args[0].lower() == x["nombre"].lower()), None)
    if not c or c.get("destino"):
        raise ValueError(idioma.t("No hay un calendario «{nombre}» que agregar.", nombre=args[0]))
    otros = [x for x in g.get("calendarios") or [] if x != c["id"]]
    return otros + ([c["id"]] if args[1].lower() in ("sí", "si", "yes", "y") else [])


def _poner_calendarios(l: list[str]) -> None:
    d = estado_cuentas()
    d["google"]["calendarios"] = l
    guardar_cuentas(d)
    (state_dir() / "sincronizar.ahora").touch()


accion(id="cuentas.calendario", area="cuentas", orden="calendario", resumen="Otros calendarios de Google", uso="<nombre> <sí|no>",
       validar=_val_calendario, leer=lambda: estado_cuentas()["google"].get("calendarios") or [], aplicar=_poner_calendarios,
       verificar=lambda v: (estado_cuentas()["google"].get("calendarios") or []) == v,
       describir=lambda v: idioma.n(len(v), "1 a la vista", "{n} a la vista") if isinstance(v, list) else str(v))

lectura(area="cuentas", orden="sincronizar", resumen="Sincronizar con Google y los calendarios", mientras="Sincronizando: en un momento está.")
lectura(area="cuentas", orden="llavero", resumen="Abrir el llavero", mientras="Escribe la contraseña en la ventana del llavero.")
LECTURAS = {"estado": estado, "sincronizar": sincronizar_ya, "llavero": llavero}
