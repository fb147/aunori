# SPDX-License-Identifier: GPL-3.0-or-later
"""Los aparatos por su nombre (13 §5.10): pantallas, Bluetooth, sonido, redes, VPN, memorias y apps.

Cada lista trae lo que hay ahora y los nombres por los que se le puede llamar: el suyo, su marca o lo que es
(«la laptop», «la otra», «mis audífonos»). Los identificadores exactos (el nombre de la salida, una dirección, un número de
PipeWire) siguen sirviendo y van primero. Si varios coinciden, se enlistan: nunca adivina.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from . import idioma
from .abrir import _mejores, plano
from .base import ejecutar

# Lo que es cada cosa, como se dice en los idiomas de Aunori (ya en plano: sin acentos ni mayúsculas)
INTERNA = ("laptop", "portatil", "interna", "integrada", "notebook", "computadora", "built in", "internal", "interno", "ноутбук")
EXTERNA = ("externa", "externo", "segunda", "monitor", "tele", "television", "televisor", "tv", "proyector",
           "external", "second", "projector", "projetor", "esterno", "proiettore", "монитор", "телевизор")
FOCO = ("", "esta", "este", "aqui", "actual", "activa", "enfrente", "de enfrente", "donde estoy", "this", "current", "esta pantalla", "questo", "questa")
OTRA = ("otra", "la otra", "other", "outra", "altra", "другои", "другой")
LADOS = {"izquierda": ("izquierda", "left", "esquerda", "sinistra", "слева"), "derecha": ("derecha", "right", "direita", "destra", "справа"),
         "arriba": ("arriba", "encima", "top", "above", "up", "acima", "cima", "sopra", "сверху"),
         "abajo": ("abajo", "debajo", "bottom", "below", "down", "abaixo", "sotto", "снизу")}
TIPOS = {
    "audifonos": ("audifonos", "audifono", "auriculares", "auricular", "cascos", "diadema", "headphones", "headset", "earbuds",
                  "earphones", "fones", "fone", "fones de ouvido", "cuffie", "auricolari", "наушники"),
    "bocina": ("bocina", "bocinas", "altavoz", "altavoces", "parlante", "parlantes", "speaker", "speakers", "caixa de som",
               "caixas de som", "alto falante", "altoparlante", "altoparlanti", "casse", "колонка", "колонки"),
    "teclado": ("teclado", "keyboard", "tastiera", "клавиатура"),
    "raton": ("raton", "mouse", "мышь"),
    "control": ("control", "mando", "gamepad", "controller", "joystick", "controle", "геимпад", "геймпад"),
    "telefono": ("telefono", "celular", "movil", "phone", "cellphone", "telefone", "cellulare", "телефон"),
    "monitor": ("monitor", "tele", "television", "tv", "hdmi", "pantalla", "screen", "монитор", "телевизор"),
    "microfono": ("microfono", "microphone", "mic", "microfone", "микрофон"),
    "camara": ("camara", "webcam", "camera", "камера"),
    "reloj": ("reloj", "watch", "smartwatch", "relogio", "orologio", "часы"),
    "computadora": ("computadora", "compu", "laptop", "computer", "computador", "портативный компьютер", "компьютер"),
    "impresora": ("impresora", "printer", "stampante", "принтер"),
}
MEMORIA = ("usb", "memoria", "memoria usb", "disco", "disco externo", "pendrive", "flash drive", "drive", "stick", "pen drive",
           "chiavetta", "флешка")
_DETERMINA = re.compile(r"^(?:a|al|el|la|los|las|lo|mi|mis|un|una|de|del|en|the|my|to|of|o|os|as|ao|um|uma|meu|minha|meus|il|i|gli|le|mio|mia|miei)\s+")
_VAGAS = {"audio", "device", "controller", "corporation", "company", "electric", "inc", "ltd", "estereo", "stereo", "analogico",
          "analog", "digital", "interno", "monitor", "pro", "the", "de", "del", "la", "el", "para", "con", "and", "new", "wireless"}


def limpio(dicho: str) -> str:
    """«a mis Audífonos» → «audifonos»."""
    q = plano(dicho)
    for _ in range(4):
        sin = _DETERMINA.sub("", q)
        if sin == q:
            break
        q = sin
    return q


def trozos(nombre: str) -> set[str]:
    """Las partes seguidas de un nombre: «Sonora Aire Uno X3» también es «aire uno»."""
    p = plano(nombre).split()[:9]
    return {t for i in range(len(p)) for j in range(i + 1, len(p) + 1)
            for t in [" ".join(p[i:j])] if len(t) >= 3 and not t.isdigit() and (j - i > 1 or t not in _VAGAS)}


def tipo_de(q: str) -> str:
    return next((t for t, ns in TIPOS.items() if q in ns), "")


def _lista(xs: list[dict[str, Any]], n: int = 8) -> str:
    return ", ".join(dict.fromkeys(x["nombre"] for x in xs[:n])) or idioma.t("ninguno")


def elegir(dicho: str, opciones: list[dict[str, Any]], no_hay: Callable[[str], str]) -> dict[str, Any]:
    """La opción que se nombró. Cada una trae «id», «nombre» (el que se ve) y «nombres» (los otros, en plano)."""
    exacta = next((x for x in opciones if str(x["id"]).lower() == dicho.strip().lower()), None)
    if exacta:
        return exacta
    q = limpio(dicho)
    if not q:
        raise ValueError(no_hay(dicho))
    for suyos in (lambda x: {plano(x["nombre"])}, lambda x: set(x["nombres"]), lambda x: trozos(x["nombre"])):
        hay = [x for x in opciones if q in suyos(x)]
        if len(hay) == 1:
            return hay[0]
        if hay:
            raise ValueError(idioma.t("Hay varios que coinciden: {lista}. ¿Cuál?", lista=_lista(hay)))
    x, _ = _mejores(q, [([plano(y["nombre"]), *y["nombres"]], y) for y in opciones])
    if x is None:
        raise ValueError(no_hay(dicho))
    return x


# ── Pantallas ────────────────────────────────────────────────────────────────────────────

def nombre_pantalla(m: dict[str, Any], interna: bool) -> str:
    if interna:
        return idioma.t("Laptop")
    marca, modelo = str(m.get("make") or "").split(), str(m.get("model") or "").strip()
    if not modelo:
        return str(m.get("description") or m["name"])
    return modelo if not marca or plano(marca[0]) in plano(modelo) else f"{marca[0]} {modelo}"


def pantallas(monitores: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Las conectadas, de izquierda a derecha: {id, nombre, interna, apagada, foco, lado, nombres, m}."""
    from . import equipo
    from .hypr import RE_INTERNA
    ms = equipo._monitores() if monitores is None else monitores
    out = [{"id": m["name"], "interna": bool(RE_INTERNA.match(m["name"])), "apagada": bool(m.get("disabled")),
            "foco": bool(m.get("focused")), "m": m, "lado": "", "nombres": []} for m in ms]
    activas = [x for x in out if not x["apagada"]]
    if len(activas) > 1:
        def centro(x: dict[str, Any]) -> tuple[float, float]:
            w, h = equipo._logico(x["m"])
            return x["m"].get("x", 0) + w / 2, x["m"].get("y", 0) + h / 2
        ejes = list(zip(*(centro(x) for x in activas)))
        eje = 0 if max(ejes[0]) - min(ejes[0]) >= max(ejes[1]) - min(ejes[1]) else 1
        orden = sorted(activas, key=lambda x: centro(x)[eje])
        orden[0]["lado"], orden[-1]["lado"] = ("izquierda", "derecha") if eje == 0 else ("arriba", "abajo")
        out.sort(key=lambda x: (x["apagada"], centro(x)[eje] if not x["apagada"] else 0))
    llamadas = [nombre_pantalla(x["m"], x["interna"]) for x in out]
    for x, n in zip(out, llamadas):
        x["nombre"] = f"{n} ({x['id']})" if llamadas.count(n) > 1 else n       # dos monitores iguales
        x["nombres"] = [plano(n), plano(str(x["m"].get("description") or "")), *(INTERNA if x["interna"] else EXTERNA)]
        if len(activas) == 1 and not x["apagada"]:      # con una sola, «mi monitor» es esa
            x["nombres"] += ["monitor", "principal", "main", "display"]
        if len(activas) == 2 and not x["apagada"] and not x["foco"]:
            x["nombres"] += OTRA
        if x["lado"]:
            x["nombres"] += LADOS[x["lado"]]
    return out


def pantalla(dicho: str = "") -> dict[str, Any]:
    """La que se nombró; sin nombrarla, la que tiene el foco."""
    todas = pantallas()
    q = limpio(dicho)
    q = re.sub(r"^(?:pantalla|monitor|display|screen|tela|schermo|экран)\s+(?:de\s+|del\s+|of\s+)?(?:la\s+|el\s+|the\s+|mi\s+|my\s+)?(?=\S)", "", q)
    q = re.sub(r"\s+(?:screen|display|monitor)$", "", q)
    if limpio(q) in FOCO or q in ("pantalla", "screen", "display", "tela", "schermo", "экран"):
        x = next((x for x in todas if x["foco"]), None) or next((x for x in todas if not x["apagada"]), None)
        if x:
            return x
    x = elegir(dicho if any(y["id"].lower() == dicho.strip().lower() for y in todas) else q, todas,
               lambda d: idioma.t("No hay una pantalla «{nombre}» conectada. Hay: {lista}.", nombre=dicho, lista=_lista(todas)))
    if x["apagada"]:
        raise ValueError(idioma.t("{nombre} está apagada en el modo de pantalla de ahora.", nombre=x["nombre"]))
    return x


# ── Bluetooth ────────────────────────────────────────────────────────────────────────────

def _tipo_bt(info: str) -> str:
    from .bluetooth import tipo
    c, i, a = re.search(r"Class: 0x([0-9a-fA-F]+)", info), re.search(r"Icon: ([\w-]+)", info), re.search(r"Appearance: 0x([0-9a-fA-F]+)", info)
    return tipo(int(c[1], 16) if c else 0, i[1] if i else "", int(a[1], 16) if a else 0)


def bluetooth() -> list[dict[str, Any]]:
    """Los que conoce el equipo: {id (dirección), nombre, tipo, conectado, emparejado, bateria}."""
    try:
        crudos = re.findall(r"^Device ((?:[0-9A-F]{2}:){5}[0-9A-F]{2}) (.+)$", ejecutar(["bluetoothctl", "devices"], timeout=4).stdout or "", re.M)
    except (OSError, subprocess.TimeoutExpired):
        return []
    from .preferencias import _bt_info
    with ThreadPoolExecutor(max_workers=6) as ex:
        infos = list(ex.map(_bt_info, [mac for mac, _ in crudos[:24]]))
    out = []
    for (mac, nombre), info in zip(crudos, infos):
        tipo = _tipo_bt(info)
        bat = re.search(r"Battery Percentage: \S+ \((\d+)\)", info)
        out.append({"id": mac, "nombre": nombre.strip(), "tipo": tipo, "conectado": "Connected: yes" in info, "emparejado": "Paired: yes" in info,
                    "bateria": int(bat[1]) if bat else None, "nombres": list(TIPOS.get(tipo, ()))})
    return out


def _sin_nombre(mac: str, nombre: str) -> bool:
    return nombre.replace("-", ":").upper() == mac       # los que no dicen cómo se llaman


def aparato_bt(dicho: str, para: str) -> dict[str, Any]:
    """El aparato para «conectar», «desconectar», «olvidar» o «emparejar» (este último busca lo que esté cerca)."""
    if re.fullmatch(r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}", dicho.strip()):
        mac = dicho.strip().upper()
        return next((x for x in bluetooth() if x["id"] == mac), {"id": mac, "nombre": mac, "tipo": "", "conectado": False, "emparejado": False})
    if para == "emparejar":
        from . import equipo
        if not equipo._bt():
            equipo._poner_bt(True)
            equipo._esperar(equipo._bt, 3)
        ejecutar(["bluetoothctl", "--timeout", "8", "scan", "on"], timeout=14)
        cerca = [x for x in bluetooth() if not x["emparejado"] and not _sin_nombre(x["id"], x["nombre"])]
        if not cerca:
            raise ValueError(idioma.t("No encontré aparatos nuevos cerca. Ponlo en modo de emparejar y pídelo otra vez."))
        if not limpio(dicho):
            if len(cerca) == 1:
                return cerca[0]
            raise ValueError(idioma.t("Encontré cerca: {lista}. ¿Cuál emparejo?", lista=_lista(cerca)))
        return elegir(dicho, cerca, lambda d: idioma.t("No encontré «{nombre}» cerca. Encontré: {lista}.", nombre=d, lista=_lista(cerca)))
    suyos = [x for x in bluetooth() if x["emparejado"]]
    if not suyos:
        raise ValueError(idioma.t("No hay aparatos Bluetooth emparejados."))
    conectados, sueltos = [x for x in suyos if x["conectado"]], [x for x in suyos if not x["conectado"]]
    if para == "desconectar":
        if not conectados:
            raise ValueError(idioma.t("No hay ningún aparato Bluetooth conectado."))
        suyos = conectados
    q = limpio(dicho)
    if not q or q in ("bluetooth", "aparato", "dispositivo", "device"):
        unicos = sueltos if para == "conectar" and sueltos else suyos
        if len(unicos) == 1:
            return unicos[0]
        raise ValueError(idioma.t("Hay varios que coinciden: {lista}. ¿Cuál?", lista=_lista(unicos)))
    if para == "conectar" and tipo_de(q):                          # «mis audífonos»: los que faltan por conectar
        de_ese = [x for x in sueltos if q in x["nombres"]]
        if len(de_ese) == 1:
            return de_ese[0]
    return elegir(dicho, suyos, lambda d: idioma.t("No hay un aparato Bluetooth «{nombre}». Hay: {lista}.", nombre=d, lista=_lista(suyos)))


# ── Sonido ───────────────────────────────────────────────────────────────────────────────

def _tipos_audio(x: dict[str, Any]) -> list[str]:
    """Lo que es una salida o entrada, por sus conectores; una interna puede ser bocina y, con algo enchufado, audífonos."""
    p = x.get("properties") or {}
    forma, nombre = str(p.get("device.form_factor") or "").lower(), str(x.get("name") or "").lower()
    out = []
    for c in x.get("ports") or []:
        que, hay = str(c.get("type") or "").lower(), str(c.get("availability") or "").lower() != "not available"
        t = {"hdmi": "monitor", "displayport": "monitor", "speaker": "bocina", "headphones": "audifonos", "headset": "audifonos",
             "earpiece": "audifonos", "mic": "microfono"}.get(que)
        if t and (hay or t == "bocina"):
            out.append(t)
    for pista, t in (("headset", "audifonos"), ("headphone", "audifonos"), ("speaker", "bocina"), ("portable", "bocina"), ("webcam", "camara")):
        if pista in forma:
            out.append(t)
    if "hdmi" in nombre:
        out.append("monitor")
    if not out and nombre.startswith("bluez"):
        out.append("audifonos")
    return list(dict.fromkeys(out))


def _hay_puerto(x: dict[str, Any]) -> bool:
    """¿Tiene algo conectado? Una gráfica anuncia una salida por conector, aunque solo uno tenga monitor."""
    ps = x.get("ports") or []
    return not ps or any(str(c.get("availability") or "").lower() != "not available" for c in ps)


def _monitores_con_sonido(tarjeta: str) -> list[str]:
    """El nombre de cada monitor que recibe sonido por esa tarjeta, en el orden de sus conectores (lo dice su EDID)."""
    nombres = []
    for f in sorted(Path(f"/proc/asound/card{tarjeta}").glob("eld#*"), key=lambda f: [int(n) for n in re.findall(r"\d+", f.name)]):
        try:
            d = dict(l.split(None, 1) for l in f.read_text(errors="replace").splitlines() if len(l.split(None, 1)) == 2)
        except OSError:
            continue
        if d.get("eld_valid", "").strip() == "1" and d.get("monitor_name", "").strip():
            nombres.append(d["monitor_name"].strip())
    return nombres


# Lo que ALSA y PipeWire agregan al nombre del aparato: el modo, no quién es
_MODO_AUDIO = re.compile(r"[\s,·-]+(?:analog(?:ue)?|digital|est[ée]reo|stereo|mono|multichannel|multicanal|surround|pro|envolvente)\b.*$", re.I)


def _nombre_audio(x: dict[str, Any], tipo: str, tipos: list[str], monitor: str) -> str:
    """Como lo llamaría una persona: «Bocinas del equipo», el modelo del monitor, los audífonos por su nombre."""
    crudo = str(x.get("description") or x.get("name"))
    p = x.get("properties") or {}
    if "monitor" in tipos and "hdmi" in str(x.get("name") or "").lower():
        tecnico = re.search(r"hdmi|displayport|controller|output|salida|estéreo|stereo", crudo, re.I)
        return monitor or (idioma.t("Monitor") if tecnico else crudo)
    if str(p.get("device.form_factor") or "").lower() == "internal" or p.get("device.bus") == "pci":
        activo = next((c for c in x.get("ports") or [] if c.get("name") == x.get("active_port")), {})
        que = str(activo.get("type") or "").lower()
        if tipo == "salida":
            return idioma.t("Audífonos") if que in ("headphones", "headset", "earpiece") else idioma.t("Bocinas del equipo") if que in ("speaker", "analog", "") else crudo
        clavija = re.search(r"headset|headphone|audífono|jack|stereo microphone", str(activo.get("description") or ""), re.I)
        return idioma.t("Micrófono de los audífonos") if clavija else idioma.t("Micrófono del equipo")
    return _MODO_AUDIO.sub("", crudo).strip() or crudo


def sonidos(tipo: str) -> list[dict[str, Any]]:
    """Las salidas o entradas de sonido que tienen algo conectado, y la elegida:
    {id (de PipeWire), nodo, nombre, elegida, tipos, clase}."""
    que, defecto = ("sinks", "get-default-sink") if tipo == "salida" else ("sources", "get-default-source")
    try:
        crudos = json.loads(ejecutar(["pactl", "-f", "json", "list", que], timeout=4).stdout or "[]")
        ahora = ejecutar(["pactl", defecto], timeout=3).stdout.strip()
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []
    out = []
    for x in crudos:
        id_ = str((x.get("properties") or {}).get("object.id") or "")
        if not id_ or str(x.get("name") or "").endswith(".monitor") or (x.get("monitor_source") and tipo == "entrada"):
            continue
        if not _hay_puerto(x) and x.get("name") != ahora:
            continue
        p, tipos = x.get("properties") or {}, _tipos_audio(x)
        out.append({"id": id_, "nodo": str(x.get("name") or ""), "nombre": "", "elegida": x.get("name") == ahora, "tipos": tipos,
                    "clase": tipos[0] if tipos else ("bocina" if tipo == "salida" else "microfono"), "crudo": x,
                    "orden": (str(p.get("alsa.card") or ""), int(p.get("alsa.device") or 0) if str(p.get("alsa.device") or "0").isdigit() else 0),
                    "nombres": [n for t in tipos for n in TIPOS.get(t, ())]})
    # los monitores de cada tarjeta, en el orden de sus conectores
    for tarjeta in {x["orden"][0] for x in out if "monitor" in x["tipos"] and x["orden"][0]}:
        suyos = sorted((x for x in out if x["orden"][0] == tarjeta and "monitor" in x["tipos"]), key=lambda x: x["orden"][1])
        for x, n in zip(suyos, _monitores_con_sonido(tarjeta)):
            x["monitor"] = n
    for x in out:
        x["nombre"] = _nombre_audio(x["crudo"], tipo, x["tipos"], x.pop("monitor", ""))
    for x in out:                                                  # dos iguales: con el nombre técnico, para distinguirlas
        if sum(1 for y in out if y["nombre"] == x["nombre"]) > 1:
            x["nombres"].append(x["nombre"])
            x["repetido"] = True
    for x in out:
        crudo = x.pop("crudo")
        x.pop("orden")
        x["nombres"].append(plano(str(crudo.get("description") or "")))   # también se le puede llamar como lo nombra PipeWire
        if x.pop("repetido", False):
            x["nombre"] = f"{x['nombre']} · {crudo.get('description') or crudo.get('name')}"
    return out


def sonido(tipo: str, dicho: str) -> dict[str, Any]:
    if dicho.strip().isdigit():                                    # el número de PipeWire, como lo manda Ajustes
        return {"id": dicho.strip(), "nombre": dicho.strip()}
    hay = sonidos(tipo)
    q = limpio(dicho)
    otras = [x for x in hay if not x["elegida"]]
    if q in OTRA and len(otras) == 1:
        return otras[0]
    return elegir(dicho, hay, lambda d: idioma.t("No hay un dispositivo de sonido «{nombre}». Hay: {lista}.", nombre=d, lista=_lista(hay)))


# ── Redes ────────────────────────────────────────────────────────────────────────────────

def _campos(linea: str, n: int) -> list[str]:
    """Una línea de «nmcli -t»: separa por «:» sin romper los «\\:» de los nombres."""
    return [c.replace("\\:", ":").replace("\\\\", "\\") for c in re.split(r"(?<!\\):", linea, maxsplit=n - 1)]


def redes_guardadas() -> dict[str, list[str]]:
    """Red → los UUID de lo guardado. Lo guardado puede llamarse distinto («Casa» para «INFINITUM1234»): manda la red."""
    lista = ejecutar(["nmcli", "-t", "-f", "TYPE,UUID,NAME", "connection", "show"], timeout=4).stdout or ""
    filas = [c[1:] for c in (_campos(l, 3) for l in lista.splitlines()) if len(c) == 3 and c[0] == "802-11-wireless"]
    ssid = ejecutar(["nmcli", "-t", "-f", "802-11-wireless.ssid", "connection", "show", *(u for u, _ in filas)], timeout=4).stdout or "" if filas else ""
    nombres = [_campos(l, 2)[1] for l in ssid.splitlines() if ":" in l]
    out: dict[str, list[str]] = {}
    for i, (uuid, nombre) in enumerate(filas):
        out.setdefault(nombres[i] if len(nombres) == len(filas) else nombre, []).append(uuid)
    return out


def redes(buscar: bool = False) -> list[dict[str, Any]]:
    """Las Wi-Fi a la vista y las guardadas: {id, nombre, conectada, guardada, cerca, clave}."""
    try:
        vistas = ejecutar(["nmcli", "-t", "-f", "ACTIVE,SIGNAL,SECURITY,SSID", "device", "wifi", "list", "--rescan", "yes" if buscar else "no"],
                          timeout=20 if buscar else 4).stdout or ""
        suyas = list(redes_guardadas())
    except (OSError, subprocess.TimeoutExpired):
        return []
    out: dict[str, dict[str, Any]] = {}
    for c in (_campos(l, 4) for l in vistas.splitlines()):
        if len(c) == 4 and c[3] and (c[3] not in out or c[0] == "yes"):
            out[c[3]] = {"id": c[3], "nombre": c[3], "conectada": c[0] == "yes", "guardada": c[3] in suyas, "cerca": True,
                         "clave": bool(c[2].strip("- ")), "nombres": []}
    for n in suyas:
        out.setdefault(n, {"id": n, "nombre": n, "conectada": False, "guardada": True, "cerca": False, "clave": True, "nombres": []})
    return list(out.values())


def red(dicho: str, guardada: bool = False, buscar: bool = True) -> dict[str, Any]:
    todas = [x for x in redes() if x["guardada"] or not guardada]
    no_hay = lambda d: idioma.t("No veo la red «{nombre}». Las tuyas: {lista}.", nombre=d,  # noqa: E731
                                lista=_lista([x for x in todas if x["guardada"]]))
    dicho = re.sub(r"^\s*(?:la\s+)?(?:red|wi-?fi|network|rede|rete)\s+(?:de\s+)?(?=\S)", "", dicho, flags=re.I)
    try:
        return elegir(dicho, todas, no_hay)
    except ValueError:
        if guardada or not buscar:
            raise
        todas = redes(buscar=True)                                 # quizá apareció hace un momento
        return elegir(dicho, todas, no_hay)


def vpn(dicho: str) -> dict[str, Any]:
    from .preferencias import vpns
    hay = [{**x, "id": x["nombre"], "nombres": []} for x in vpns()]
    return elegir(re.sub(r"^\s*(?:la\s+)?vpn\s+(?:de\s+)?(?=\S)", "", dicho, flags=re.I), hay,
                  lambda d: idioma.t("No hay una VPN «{nombre}». Hay: {lista}.", nombre=d, lista=_lista(hay)))


# ── Memorias y apps ──────────────────────────────────────────────────────────────────────

def memoria(dicho: str) -> dict[str, Any]:
    from .preferencias import discos
    hay = [{**x, "id": x["ruta"], "nombre": x["etiqueta"] or x["montado"].rsplit("/", 1)[-1], "nombres": list(MEMORIA)}
           for x in discos() if x["quitable"]]
    if not hay or dicho.startswith("/dev/") and not any(x["id"] == dicho for x in hay):
        raise ValueError(idioma.t("Solo se expulsan memorias y discos externos montados."))
    if not limpio(dicho) and len(hay) == 1:
        return hay[0]
    return elegir(dicho, hay, lambda d: idioma.t("No hay una memoria «{nombre}». Hay: {lista}.", nombre=d, lista=_lista(hay)))


def app(dicho: str) -> str:
    """El .desktop de una app: el que se dio, o el de la app que se nombró."""
    from . import abrir, accesos
    if dicho.endswith(".desktop") or accesos.buscar(dicho + ".desktop"):
        return dicho if dicho.endswith(".desktop") else dicho + ".desktop"
    id_ = str(abrir.resolver_app(dicho)["id"])
    if not id_.endswith(".desktop"):                               # un juego o Ajustes: no son una app del menú
        raise ValueError(idioma.t("No encuentro la app «{app}».", app=dicho))
    return id_
