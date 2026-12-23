# SPDX-License-Identifier: GPL-3.0-or-later
"""Acciones del equipo que usan el Centro de control, el menú de apagado y las teclas.

Áreas: sonido (silenciar, micrófono, medios), pantalla (brillo, luz nocturna), avisos (No molestar),
red (Wi-Fi, modo avión), bt (Bluetooth), energia (perfil, siguiente) y sesion (bloquear, suspender,
hibernar, salir, reiniciar, apagar). Cada una con su contrato (07 §2): validar, leer, aplicar y
verificar leyendo el estado real; las de sesión no se deshacen.
Qué perfil manda lo decide el árbitro (arbitro.py, 08 §3.2); aquí solo se pide a power-profiles-daemon.
"""

from __future__ import annotations

import datetime as dt
import re
import shutil
from pathlib import Path
import subprocess
import time
from typing import Any, Iterable

from . import brillo, datos, idioma, relevo
from .acciones import accion, lectura
from .base import Resultado, ejecutar, escribir_json, interfaz, lanzar, ruta_repo, runtime_dir


def _ok(r: subprocess.CompletedProcess[str], que: str) -> None:
    if r.returncode != 0:      # el motivo va en la última línea; antes, muchas órdenes repiten su modo de uso
        dijo = [x.strip() for x in (r.stderr or r.stdout).splitlines() if x.strip()]
        raise ValueError(idioma.t("No pude cambiar {que}: {error}.", que=idioma.t(que),
                                  error=dijo[-1].rstrip(".")[:160] if dijo else idioma.t("sin respuesta")))


def _si_no_alternar(actual):
    def v(args: list[str]) -> bool:
        a = (args[0] if args else "alternar").lower()
        if a in ("alternar", "cambiar"):
            return not actual()
        if a in ("si", "sí", "on", "encender", "yes", "y", "sim", "sì", "да", "д"):
            return True
        if a in ("no", "off", "apagar", "não", "nao", "нет", "н"):
            return False
        raise ValueError(idioma.t("Di «sí», «no» o «alternar»."))
    return v


def _esperar(cond, segundos: float = 1.5) -> bool:
    fin = time.monotonic() + segundos
    while time.monotonic() < fin:
        if cond():
            return True
        time.sleep(0.08)
    return cond()


def _palabra(si: str, no: str):
    return lambda v: idioma.t(si) if v else idioma.t(no)


# ── Sonido ───────────────────────────────────────────────────────────────────────────────

def _resolver(dispositivo: str) -> str:
    """@DEFAULT_AUDIO_SOURCE@ falla si WirePlumber no tiene una entrada elegida (pasa en equipos nuevos):
    entonces se usa la primera entrada que haya, la misma que ve PulseAudio."""
    if dispositivo != "@DEFAULT_AUDIO_SOURCE@" or ejecutar(["wpctl", "inspect", dispositivo], timeout=2).returncode == 0:
        return dispositivo
    bloque = re.search(r"Sources:\n(.*?)\n\s*[│├└]─", ejecutar(["wpctl", "status"], timeout=3).stdout or "", re.S)
    ids = re.findall(r"(\*?)\s*(\d+)\.", bloque.group(1)) if bloque else []
    if not ids:
        raise RuntimeError(idioma.t("no hay micrófono"))
    return next((i for m, i in ids if m), ids[0][1])


def _mudo(dispositivo: str) -> bool:
    dispositivo = _resolver(dispositivo)
    r = ejecutar(["wpctl", "get-volume", dispositivo], timeout=2)
    if r.returncode != 0:
        raise RuntimeError(idioma.t("PipeWire no respondió"))
    return "MUTED" in r.stdout


def _poner_mudo(dispositivo: str):
    def poner(v: bool) -> None:
        # el shell ve el cambio por PipeWire y lo dice él (Latido.qml), venga de donde venga
        _ok(ejecutar(["wpctl", "set-mute", _resolver(dispositivo), "1" if v else "0"], timeout=2), "el silencio")
    return poner


for _id, _orden, _disp, _res in (("son.silenciar", "silenciar", "@DEFAULT_AUDIO_SINK@", "Sonido"),
                                  ("son.microfono", "microfono", "@DEFAULT_AUDIO_SOURCE@", "Micrófono")):
    accion(id=_id, area="sonido", orden=_orden, resumen=_res, uso="[alternar|sí|no]",
           validar=_si_no_alternar(lambda d=_disp: _mudo(d)), leer=lambda d=_disp: _mudo(d), aplicar=_poner_mudo(_disp),
           verificar=lambda v, d=_disp: _mudo(d) == v, describir=_palabra("silenciado", "con sonido"), nota="«sí» lo deja en silencio; «no», con sonido",
           avisar=lambda v, o, i=_id: idioma.t("Sin micrófono no puedo oírte: para encenderlo usa la tecla o el Centro de control.")
           if v and o == "asistente" and i == "son.microfono" else "")


def medios(args: list[str]) -> Resultado:
    """Al reproductor que suena (o al que está en pausa): alternar, siguiente, anterior; pausa calla a todos. No se deshace."""
    from . import sonando
    o = args[0] if args else "alternar"
    if o not in ("alternar", "siguiente", "anterior", "pausa"):
        return Resultado(False, idioma.t("Uso: aunori sonido medios <alternar|siguiente|anterior|pausa>."))
    if not shutil.which("playerctl"):
        return Resultado(False, idioma.t("Falta playerctl para controlar los medios."))
    hay = sonando.mandar(o)
    return Resultado(hay, idioma.t("Hecho.") if hay else idioma.t("No hay nada reproduciéndose."))


# ── Pantalla ─────────────────────────────────────────────────────────────────────────────

def _brillo() -> int:
    """El de la pantalla que se usa."""
    return brillo.cual()["valor"]


def _validar_brillo(args: list[str]) -> dict:
    a = args[-1].replace("%", "").replace("−", "-").lower() if args else ""
    a = "+10" if a in MAS else "-10" if a in MENOS else a
    if not re.fullmatch(r"[+-]?\d{1,3}", a):
        raise ValueError(idioma.t("Di el brillo de 1 a 100, o un cambio como +5 o −5."))
    x = brillo.cual(" ".join(args[:-1]))
    v = x["valor"] + int(a) if a[0] in "+-" else int(a)
    return {"pantalla": "" if x["canal"] is None else x["pantalla"], "nombre": x["nombre"], "valor": max(1, min(100, v))}   # nunca 0: parecería apagada


def _del_brillo(v: Any) -> dict:
    return v if isinstance(v, dict) else {"pantalla": "", "nombre": "", "valor": int(v)}      # los anotados antes eran solo el número


def _poner_brillo(v: Any) -> None:
    v = _del_brillo(v)
    _ok(brillo.poner(v["pantalla"], v["valor"]), "el brillo")
    interfaz("indicador", "brillo", v["pantalla"], v["valor"])      # la interfaz lo muestra (04 §5.4)


def _desc_brillo(v: Any) -> str:
    v = _del_brillo(v)
    varias = v["nombre"] and sum(not m.get("disabled") for m in _monitores()) > 1
    return f"{v['nombre']}: {idioma.pct(v['valor'])}" if varias else idioma.pct(v["valor"])


accion(id="pan.brillo", area="pantalla", orden="brillo", resumen="Brillo", uso="[\"<pantalla>\"] <1–100|+N|-N>",
       validar=_validar_brillo, leer=lambda: None, leer_de=lambda v: {**v, "valor": brillo.leer(v["pantalla"])}, aplicar=_poner_brillo,
       verificar=lambda v: _esperar(lambda: abs(brillo.leer(_del_brillo(v)["pantalla"]) - _del_brillo(v)["valor"]) <= 2),
       describir=_desc_brillo, nota="sin nombrar la pantalla, la que tiene el foco")


def _brillos(args: list[str]) -> Resultado:
    tercos: list[dict] = []
    hay = brillo.todas(probar=args[:1] == ["probar"], tercos=tercos)
    return Resultado(True, ", ".join(f"{x['nombre']}: {idioma.pct(x['valor'])}" for x in hay) or idioma.t("Ninguna pantalla deja cambiar su brillo desde aquí."),
                     {"brillos": hay, "tercos": tercos})


# La luz del teclado (09 §5.6). La de un color la regula el núcleo (*::kbd_backlight); la RGB toma el color del tema y
# su brillo es el de Apariencia. Las teclas del teclado valen para las dos.
LUCES = Path("/sys/class/leds")


def _led_teclado() -> tuple[str, int] | None:
    """El aparato y su nivel más alto (muchos tienen solo 2 o 3)."""
    for p in sorted(LUCES.glob("*kbd_backlight*")):
        n = _leer_texto(p / "max_brightness").strip()
        if n.isdigit() and int(n) > 0:
            return p.name, int(n)
    return None


def _luz_teclado() -> int:
    led = _led_teclado()
    if led:
        return round(int(_leer_texto(LUCES / led[0] / "brightness").strip() or 0) * 100 / led[1])
    from . import apariencia, hardware
    if (hardware.cargar_hardware().get("teclado_rgb") or {}).get("acceso"):
        return int(apariencia.ajustes()["apariencia"].get("teclado_brillo", 10))
    raise RuntimeError(idioma.t("Este teclado no tiene una luz que Aunori pueda cambiar."))


def _validar_luz_teclado(args: list[str]) -> int:
    a, ahora, led = args[0] if len(args) == 1 else "", _luz_teclado(), _led_teclado()
    paso = max(10, 100 / led[1]) if led else 10
    if a == "alternar":
        return 0 if ahora else 100 if led else 10
    if a in ("subir", "bajar"):
        return round(max(0, min(100, ahora + (paso if a == "subir" else -paso))))
    if a.isdigit() and int(a) <= 100:
        return int(a)
    raise ValueError(idioma.t("Di la luz del teclado: 0 (apagada) a 100, «subir», «bajar» o «alternar»."))


def _poner_luz_teclado(v: int) -> None:
    led = _led_teclado()
    if led:
        _ok(ejecutar(["brightnessctl", "-q", "-c", "leds", "-d", led[0], "set", str(round(v * led[1] / 100))], timeout=2), "la luz del teclado")
    else:
        from . import apariencia
        apariencia._poner_teclado_brillo(v)
    interfaz("indicador", "teclado", v)


def _quedo_luz_teclado(v: int) -> bool:
    led = _led_teclado()
    return abs(_luz_teclado() - v) <= (50 / led[1] + 1 if led else 0)


accion(id="pan.luz_teclado", area="pantalla", orden="luz-teclado", resumen="Luz del teclado", uso="<0–100|subir|bajar|alternar>",
       validar=_validar_luz_teclado, leer=_luz_teclado, aplicar=_poner_luz_teclado, verificar=_quedo_luz_teclado,
       describir=lambda v: idioma.pct(v) if v else idioma.t("apagada"))


# Modos de pantalla (Super + P, 05 §12) con Confirmar (05 §14): al cambiar, un temporizador de
# systemd --user vuelve al modo anterior en 15 s salvo que se pulse «Conservar». Así revierte
# aunque el shell falle.
MODOS = {"interna": "Solo laptop", "duplicar": "Duplicar", "extender": "Extender", "externa": "Solo externa"}
MODOS_PC = {**MODOS, "interna": "Solo la principal", "externa": "Solo la otra"}      # una PC de escritorio
UNIDAD_CONFIRMAR = "aunori-pantallas-confirmar"


def _monitores() -> list[dict]:
    import json
    r = ejecutar(["hyprctl", "monitors", "all", "-j"], timeout=3)
    try:
        return json.loads(r.stdout or "[]")
    except ValueError:
        return []


def _partes(ms: list[dict] | None = None) -> tuple[list[dict], list[dict]]:
    """(la de aquí, las otras). La de aquí es la de la laptop; en una PC de escritorio, la que dice Hyprland (la principal)."""
    from .hypr import RE_INTERNA
    ms = _monitores() if ms is None else ms
    aqui = [m for m in ms if RE_INTERNA.match(m["name"])]
    if not aqui and ms:
        base = _escritorios().get("base")
        aqui = [m for m in ms if m["name"] == base] or ms[:1]
    return aqui, [m for m in ms if m not in aqui]


def _escritorios() -> dict:
    """El mapa vivo que escribe Hyprland (hypr/lua/06-escritorios.lua)."""
    import json
    try:
        v = json.loads(_leer_texto(runtime_dir() / "escritorios.json") or "{}")
    except ValueError:
        return {}
    return v if isinstance(v, dict) else {}


def _con_laptop() -> bool:
    from .hypr import RE_INTERNA
    return any(RE_INTERNA.match(m["name"]) for m in _monitores())


def _nombre_modo(modo: str) -> str:
    return idioma.t((MODOS if _con_laptop() else MODOS_PC).get(modo, modo))


def _modo() -> str:
    aqui, otras = _partes()
    if not otras or all(m.get("disabled") for m in otras):
        return "interna"
    if aqui and all(m.get("disabled") for m in aqui):
        return "externa"
    if any((m.get("mirrorOf") or "none") != "none" for m in otras):
        return "duplicar"
    return "extender"


def _confirmar_en(args: list[str]) -> int:
    """Segundos para conservar un cambio de pantalla antes de que vuelva solo; 0 con «sin-confirmar»."""
    if "sin-confirmar" in args:
        return 0
    n = next((a[10:] for a in args if a.startswith("confirmar=")), "")
    return max(5, min(60, int(n))) if n.isdigit() else 15


def _con_la_tapa_abierta() -> None:
    """Con la tapa cerrada la pantalla de la laptop no se enciende: se dice, en vez de fallar sin explicar."""
    if any("closed" in _leer_texto(p) for p in Path("/proc/acpi/button/lid").glob("*/state")):
        raise ValueError(idioma.t("La laptop está cerrada: su pantalla se enciende al abrirla."))


def _leer_texto(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except OSError:
        return ""


def _validar_modo(args: list[str]) -> dict:
    if not args or args[0] not in MODOS:
        raise ValueError(idioma.t("Di el modo: {modos}.", modos=", ".join(MODOS)))
    if args[0] != "externa":
        _con_la_tapa_abierta()
    if args[0] != "interna" and not _partes()[1]:
        raise ValueError(idioma.t("Solo hay una pantalla conectada."))
    return {"modo": args[0], "confirmar": _confirmar_en(args[1:])}


def _hyprland_modo(modo: str):
    """Cuáles se encienden lo decide Hyprland (hypr/lua/01-pantallas.lua), que también cuida que nunca queden todas apagadas."""
    return ejecutar(["hyprctl", "eval", f"AUNORI.pantallas.poner('{modo}')"], timeout=5)


def _vuelve_sola(orden: list[str], anterior: str, segundos: int) -> bool:
    """Programa la orden que deja las pantallas como estaban si nadie confirma, y lo pregunta en pantalla."""
    for que in ("stop", "reset-failed"):
        ejecutar(["systemctl", "--user", que, f"{UNIDAD_CONFIRMAR}.timer", f"{UNIDAD_CONFIRMAR}.service"], timeout=3)
    aunori = shutil.which("aunori") or str(Path(__file__).resolve().parents[1] / "bin" / "aunori")
    r = ejecutar(["systemd-run", "--user", "--collect", f"--unit={UNIDAD_CONFIRMAR}", f"--on-active={segundos}", "--timer-property=AccuracySec=200ms",
                  "--description=Aunori: volver a las pantallas de antes si no se confirma",
                  aunori, "pantalla", *orden, "sin-confirmar", "--origen", "sesion"], timeout=5)
    if r.returncode != 0:
        return False
    interfaz("pantallas", "confirmar", anterior, segundos)
    return True


def _poner_modo(v) -> None:
    modo, confirmar = (v, 0) if isinstance(v, str) else (v["modo"], int(v["confirmar"]))   # al deshacer vuelve a uno que ya servía
    anterior = _modo()
    _ok(_hyprland_modo(modo), "las pantallas")
    if confirmar and anterior != modo and not _vuelve_sola(["modo", anterior], _nombre_modo(anterior), confirmar):
        # sin la vuelta automática no se cambia: con la externa negra no habría salida
        _hyprland_modo(anterior)
        raise RuntimeError(idioma.t("no pude programar la vuelta automática; dejé el modo como estaba"))


accion(id="pan.modo", area="pantalla", orden="modo", resumen="Modo de pantalla",
       uso="<interna|duplicar|extender|externa>", validar=_validar_modo, leer=_modo, aplicar=_poner_modo,
       verificar=lambda v: _esperar(lambda: _modo() == (v if isinstance(v, str) else v["modo"]), 3),
       describir=lambda v: _nombre_modo(v if isinstance(v, str) else v["modo"]),
       nota="con dos pantallas: interna es solo la laptop; externa, solo la otra; duplicar, lo mismo en las dos")


def _validar_interna(args: list[str]) -> dict:
    internas, externas = _partes()
    if not _con_laptop():
        raise ValueError(idioma.t("Este equipo no tiene pantalla interna."))
    a = (args[0] if args else "alternar").lower()
    activa_ahora = not all(m.get("disabled") for m in internas)
    if a in ("alternar", "cambiar"):
        encender = not activa_ahora
    elif a in ("si", "sí", "on", "encender", "yes", "y", "sim", "sì", "да", "д"):
        encender = True
    elif a in ("no", "off", "apagar", "não", "nao", "нет", "н"):
        encender = False
    else:
        raise ValueError(idioma.t("Di «sí», «no» o «alternar»."))
    if not encender and not externas:
        raise ValueError(idioma.t("Solo está la pantalla de la laptop; conéctale otra para apagarla."))
    if encender:
        _con_la_tapa_abierta()
    modo = ("extender" if externas else "interna") if encender else "externa"
    return {"modo": modo, "encender": encender, "confirmar": _confirmar_en(args[1:])}


accion(id="pan.interna", area="pantalla", orden="interna", resumen="Pantalla de la laptop",
       uso="[alternar|sí|no]", validar=_validar_interna,
       leer=lambda: {"modo": _modo(), "encender": _modo() != "externa", "confirmar": 0},
       aplicar=_poner_modo,
       verificar=lambda v: _esperar(lambda: (_modo() != "externa") == v["encender"], 3) if isinstance(v, dict) else True,
       describir=lambda v: (idioma.t("encendida") if v["encender"] else idioma.t("apagada")) if isinstance(v, dict) else str(v))


# ── Ajustar una pantalla: resolución y Hz, escala, y dónde está la otra ──────────
# La externa cambia al momento, con 15 s para confirmar. En la interna la escala también;
# su modo y Hz solo se guardan y se aplican al entrar de nuevo: en equipos con la pantalla interna en
# la NVIDIA, un cambio de modo en caliente es riesgoso. Lo elegido se guarda en pantallas.json y se respeta también en «modo extender».
ESCALAS = ("1", "1.25", "1.5", "1.6", "1.75", "2")
LADOS = ("izquierda", "derecha", "arriba", "abajo")


def _logico(m: dict) -> tuple[int, int]:
    w, h = m["width"], m["height"]
    if m.get("transform", 0) % 2:
        w, h = h, w
    return round(w / (m.get("scale") or 1)), round(h / (m.get("scale") or 1))


def _guardado(nombre: str) -> dict:
    v, _ = datos.cargar("pantallas")
    return next((x for x in v.get("pantallas", []) if x.get("nombre") == nombre), {})


def _guardar_pantalla(nombre: str, **cambios) -> None:
    from .hypr import RE_INTERNA
    v, _ = datos.cargar("pantallas")
    lista = v.get("pantallas", [])
    x = next((x for x in lista if x.get("nombre") == nombre), None)
    if x is None:
        x = {"nombre": nombre, "interna": bool(RE_INTERNA.match(nombre))}
        lista.append(x)
    x.update(cambios)
    v["pantallas"] = lista
    datos.guardar("pantallas", v)


def _al_dia() -> None:
    """Hyprland vuelve a leer lo guardado: es lo que pondrá al abrir la tapa o reconectar una pantalla."""
    from . import hypr
    hypr.generar()


def _principal() -> str:
    v, _ = datos.cargar("pantallas")
    return next((str(x.get("nombre") or "") for x in v.get("pantallas", []) if x.get("principal")), "")


def _validar_principal(args: list[str]) -> str:
    from . import dispositivos
    p = dispositivos.pantalla(" ".join(args))
    if p["apagada"]:
        raise ValueError(idioma.t("{nombre} está apagada: enciéndela para que sea la principal.", nombre=p["nombre"]))
    return p["id"]


def _poner_principal(nombre: str) -> None:
    v, _ = datos.cargar("pantallas")
    if not any(x.get("nombre") == nombre for x in v.get("pantallas", [])):
        _guardar_pantalla(nombre)
        v, _ = datos.cargar("pantallas")
    for x in v["pantallas"]:
        x["principal"] = x.get("nombre") == nombre
    datos.guardar("pantallas", v)
    _al_dia()


def _nombre_de(salida: str) -> str:
    from . import dispositivos
    return next((p["nombre"] for p in dispositivos.pantallas() if p["id"] == salida), salida)


accion(id="pan.principal", area="pantalla", orden="principal", resumen="Pantalla principal", uso="<pantalla>",
       validar=_validar_principal, leer=lambda: _principal() or None, aplicar=_poner_principal, verificar=lambda v: _principal() == v,
       describir=_nombre_de, nota="ahí empieza la sesión y ahí se juntan las ventanas de una pantalla que se desconecta")


def _lado_actual(nombre: str = "") -> str:
    aqui, otras = _partes()
    ext = [m for m in otras if not m.get("disabled") and (not nombre or m["name"] == nombre)]
    if not aqui or aqui[0].get("disabled") or not ext:
        return ""
    i, e = aqui[0], ext[0]
    if e["x"] >= i["x"] + _logico(i)[0] - 1:
        return "derecha"
    if e["x"] + _logico(e)[0] <= i["x"] + 1:
        return "izquierda"
    return "abajo" if e["y"] > i["y"] else "arriba"


def _rect(m: dict) -> tuple[int, int, int, int]:
    return (m.get("x", 0), m.get("y", 0), *_logico(m))


def _posicion(lado: str, aqui: dict, m: dict, otras: Iterable[dict] = ()) -> tuple[int, int]:
    """Dónde va «m» de ese lado de la de aquí. Si ahí ya hay otra pantalla, detrás de ella: encimadas, Hyprland se confunde."""
    w, h = _logico(m)
    def junto(r: tuple[int, int, int, int]) -> tuple[int, int]:
        return {"izquierda": (r[0] - w, r[1]), "derecha": (r[0] + r[2], r[1]), "arriba": (r[0], r[1] - h), "abajo": (r[0], r[1] + r[3])}[lado]
    x, y = junto(_rect(aqui))
    rects = [_rect(o) for o in otras]
    for _ in rects:
        choca = next((r for r in rects if x < r[0] + r[2] and r[0] < x + w and y < r[1] + r[3] and r[1] < y + h), None)
        if not choca:
            break
        nx, ny = junto(choca)
        x, y = (nx, y) if lado in ("izquierda", "derecha") else (x, ny)
    return x, y


def _ajuste_actual(nombre: str, que: str) -> str:
    from .hypr import RE_INTERNA
    m = next((m for m in _monitores() if m["name"] == nombre), None)
    if que == "lado":
        return _lado_actual(nombre)
    if que == "giro":
        return str((m or {}).get("transform", 0) % 4 * 90)
    g = _guardado(nombre)
    if que == "modo":
        if RE_INTERNA.match(nombre) and g.get("modo"):
            return str(g.get("modo"))
        return f"{m['width']}x{m['height']}@{m['refreshRate']:.2f}" if m else str(g.get("modo") or "")
    # Escala en vivo de hyprctl (en pantallas.json puede venir «auto», que saltaba la vuelta de 15 s)
    e = m["scale"] if m and m.get("scale") is not None else g.get("escala", "")
    try:
        x = round(float(e), 6)   # «1.0» → «1»; 4/3 → «1.333333» (con «:g» quedaba 1.33333 y Hyprland la rechazaba)
        return str(int(x)) if x == int(x) else str(x)
    except (TypeError, ValueError):
        return ""


def _escalas(m: dict) -> list[float]:
    """Las que admite Hyprland en esa pantalla: las que dejan un tamaño lógico entero."""
    w, h = (m["height"], m["width"]) if m.get("transform", 0) % 2 else (m["width"], m["height"])
    return [k / 120 for k in range(120, 241) if (w * 120) % k == 0 and (h * 120) % k == 0]


def _texto_escala(x: float) -> str:
    x = round(x, 6)
    return str(int(x)) if x == int(x) else str(x)


def _pct(escala: Any) -> str:
    return idioma.pct(round(float(escala) * 100))


MAS = ("+", "mas", "más", "subir", "mayor", "siguiente", "more", "bigger", "up")
MENOS = ("-", "−", "menos", "bajar", "menor", "anterior", "less", "smaller", "down")


def _leer_escala(dicho: str, m: dict, nombre: str) -> tuple[str, str]:
    """(la que se pone, el aviso si no es justo la pedida): «1.6», «160%», «mas»."""
    hay, ahora = _escalas(m), float(m.get("scale") or 1)
    t = re.sub(r"^([12]) (\d{1,3})$", r"\1.\2", dicho.lower().replace("%", "").strip()).replace(" ", "").replace(",", ".")   # «1 25»: 1.25
    if t in MAS or t in MENOS:     # el siguiente que se note: Hyprland admite algunas casi iguales
        otras = [e for e in hay if e >= ahora * 1.08] if t in MAS else [e for e in hay if e <= ahora / 1.08]
        if not otras:
            raise ValueError(idioma.t("{nombre} ya está en la escala más grande, {escala}.", nombre=nombre, escala=_pct(ahora)) if t in MAS else
                             idioma.t("{nombre} ya está en la escala más chica, {escala}.", nombre=nombre, escala=_pct(ahora)))
        return _texto_escala(min(otras) if t in MAS else max(otras)), ""
    try:
        x = float(t)
    except ValueError:
        x = 0.0
    x = x / 100 if x > 10 else x
    if not 1 <= x <= 2:
        raise ValueError(idioma.t("Escala: un número de 1 a 2, como {escalas}.", escalas=", ".join(ESCALAS)))
    cerca = min(hay, key=lambda e: abs(e - x))
    if abs(cerca - x) < 0.005:
        return _texto_escala(cerca), ""
    return _texto_escala(cerca), idioma.t("La escala {pedida} no se divide parejo en esa pantalla: puse {puesta}, la más cercana.",
                                          pedida=_pct(x), puesta=_pct(cerca))


_RES = {"720p": (1280, 720), "hd": (1280, 720), "1080p": (1920, 1080), "full hd": (1920, 1080), "fullhd": (1920, 1080), "1440p": (2560, 1440),
        "2k": (2560, 1440), "qhd": (2560, 1440), "4k": (3840, 2160), "2160p": (3840, 2160), "uhd": (3840, 2160)}
_TOPE = ("maxima", "máxima", "maximo", "máximo", "nativa", "recomendada", "max", "native", "maximum", "highest")


def _leer_modo(que: str, dicho: str, m: dict, actual: str, nombre: str) -> tuple[str, str]:
    """(«ancho x alto @ Hz», aviso) para «modo», «resolucion» (la de más Hz) o «hz» (con la resolución de ahora)."""
    modos = [(int(r[1]), int(r[2]), float(r[3]), f"{r[1]}x{r[2]}@{r[3]}")
             for r in (re.fullmatch(r"(\d+)x(\d+)@([\d.]+)Hz", x) for x in m.get("availableModes") or []) if r]
    t = " ".join(dicho.lower().split())
    if que == "modo":
        r = re.fullmatch(r"(\d+)x(\d+)@([\d.]+)", t)
        x = next((x for x in modos if r and x[:2] == (int(r[1]), int(r[2])) and abs(x[2] - float(r[3])) < 0.05), None)
        if not x:
            raise ValueError(idioma.t("«{valor}» no es un modo de {nombre}. Tiene: {modos}…",
                                      valor=dicho, nombre=nombre, modos=", ".join(sorted(x[3] for x in modos)[:6])))
        return dicho, ""
    if que == "resolucion":
        r = re.fullmatch(r"(\d{3,5})\s*(?:x|×|por|by|per|на)\s*(\d{3,5})", t)
        w, h = (int(r[1]), int(r[2])) if r else _RES.get(t, (0, 0))
        if t in _TOPE and modos:
            w, h = max((x[0] * x[1], x[0], x[1]) for x in modos)[1:]
        suyos = [x for x in modos if x[:2] == (w, h)]
        if not suyos:
            raise ValueError(idioma.t("{nombre} no tiene la resolución «{valor}». Tiene: {lista}.", nombre=nombre, valor=dicho, lista=", ".join(
                dict.fromkeys(f"{x[0]} × {x[1]}" for x in sorted(modos, key=lambda x: -x[0] * x[1])[:40]).keys()) or "—"))
        return max(suyos, key=lambda x: x[2])[3], ""
    r = re.fullmatch(r"(\d+)x(\d+)@([\d.]+)", actual)
    suyos = [x for x in modos if r and x[:2] == (int(r[1]), int(r[2]))]
    n = re.fullmatch(r"(\d{2,3})(?:\.\d+)?\s*(?:hz|hercios|hertz)?", t)
    if not suyos or not (n or t in _TOPE or t in MAS or t in MENOS):
        raise ValueError(idioma.t("Di los Hz: {lista}.", lista=", ".join(dict.fromkeys(str(round(x[2])) for x in sorted(suyos, key=lambda x: -x[2]))) or "—"))
    ahora = float(r[3])
    if t in _TOPE:
        x = max(suyos, key=lambda x: x[2])
    elif n:
        x = min(suyos, key=lambda x: abs(x[2] - float(n[1])))
    else:
        otros = [x for x in suyos if (x[2] > ahora + 1 if t in MAS else x[2] < ahora - 1)]
        x = (min if t in MAS else max)(otros or suyos, key=lambda x: x[2])
    aviso = idioma.t("No tiene {pedidos} Hz: puse {puestos}, lo más cercano.", pedidos=n[1], puestos=round(x[2])) if n and abs(x[2] - float(n[1])) > 1.5 else ""
    return x[3], aviso


def _leer_giro(dicho: str, m: dict) -> str:
    from .abrir import plano
    t = plano(dicho).replace("°", "")
    t = re.sub(r"\s*(?:grados|degrees)$", "", t)
    ahora = m.get("transform", 0) % 4 * 90
    v = {"horizontal": 0, "normal": 0, "landscape": 0, "vertical": 90, "portrait": 90, "vertical al reves": 270, "horizontal al reves": 180,
         "al reves": (ahora + 180) % 360, "de cabeza": 180, "upside down": 180}.get(t, (ahora + 90) % 360 if t in MAS or t in ("girar", "rotate") else None)
    v = int(t) if t in ("0", "90", "180", "270") else v
    if v is None:
        raise ValueError(idioma.t("Di cómo va la pantalla: horizontal, vertical, o los grados (0, 90, 180 o 270)."))
    return str(v)


def _nombre_giro(v: str) -> str:
    return {"0": idioma.t("Horizontal"), "90": idioma.t("Vertical"), "180": idioma.t("Horizontal al revés"), "270": idioma.t("Vertical al revés")}.get(v, v)


_QUE = {"modo": "modo", "resolucion": "resolucion", "resolución": "resolucion", "hz": "hz", "frecuencia": "hz", "refresco": "hz", "escala": "escala",
        "lado": "lado", "posicion": "lado", "posición": "lado", "giro": "giro", "orientacion": "giro", "orientación": "giro"}


def _validar_ajuste(args: list[str]) -> dict:
    """La pantalla puede ir por su nombre, o no ir: entonces es la que tiene el foco (13 §5.10)."""
    from . import dispositivos
    opciones = [a for a in args if a == "sin-confirmar" or a.startswith("confirmar=")]
    args = [a for a in args if a not in opciones]
    i = next((i for i, a in enumerate(args) if a.lower() in _QUE), None)
    if i is None or i + 1 >= len(args):
        raise ValueError(idioma.t("Uso: aunori pantalla ajustar [pantalla] escala <1–2|mas|menos> | resolucion <ancho>x<alto> | hz <n> | lado <izquierda|derecha|arriba|abajo> | giro <horizontal|vertical|0|90|180|270>."))
    p = dispositivos.pantalla(" ".join(args[:i]))
    que, valor, aviso = _QUE[args[i].lower()], " ".join(args[i + 1:]), ""
    if que == "lado":
        lado = next((k for k, ns in dispositivos.LADOS.items() if dispositivos.limpio(valor) in ns), "")
        if not lado:
            raise ValueError(idioma.t("Lado: {lados}.", lados=", ".join(LADOS)))
        aqui = _partes()[0][:1]
        base = aqui[0]["name"] if aqui and not aqui[0].get("disabled") else ""
        otras = [x for x in dispositivos.pantallas() if x["id"] != base and not x["apagada"]]
        if not base or not otras:
            raise ValueError(idioma.t("Con una sola pantalla encendida no hay lado que elegir."))
        if p["id"] == base and len(otras) == 1:       # «la laptop a la izquierda» es la otra a la derecha
            p, lado = otras[0], {"izquierda": "derecha", "derecha": "izquierda", "arriba": "abajo", "abajo": "arriba"}[lado]
        if p["id"] == base:
            raise ValueError(idioma.t("El lado se elige para las otras pantallas: {nombre} es la referencia.", nombre=p["nombre"]))
        valor = lado
    elif que == "escala":
        valor, aviso = _leer_escala(valor, p["m"], p["nombre"])
    elif que == "giro":
        valor = _leer_giro(valor, p["m"])
    else:
        valor, aviso = _leer_modo(que, valor, p["m"], _ajuste_actual(p["id"], "modo"), p["nombre"])
        que = "modo"
    return {"id": p["id"], "seccion": que, "que": que, "valor": valor, "nombre": p["nombre"], "interna": p["interna"], "aviso": aviso,
            "confirmar": _confirmar_en(opciones)}


def _anterior_ajuste(v: dict) -> dict | None:
    """Lo mismo, con lo que está puesto ahora: es lo que devuelve Deshacer, sin preguntar otra vez."""
    antes = _ajuste_actual(v["id"], v["que"])
    return {**v, "valor": antes, "confirmar": 0, "aviso": ""} if antes else None


def _aplicar_ajuste(v: dict) -> None:
    nombre, que, valor = v["id"], v["que"], v["valor"]
    todas = _monitores()
    m = next((m for m in todas if m["name"] == nombre), None)
    if not m:
        raise ValueError(idioma.t("{nombre} ya no está conectada.", nombre=v["nombre"]))
    g = _guardado(nombre)
    modo = g.get("modo") or _modo_texto(m)
    escala = g.get("escala") or m["scale"]
    giro = int(valor) if que == "giro" else m.get("transform", 0) % 4 * 90
    anterior = _ajuste_actual(nombre, que)
    if que == "modo":
        modo = valor
    elif que == "escala":
        escala = float(valor)
    x, y = m["x"], m["y"]
    lado = valor if que == "lado" else _su_lado(m, todas)
    aqui = _partes(todas)[0][:1]
    if lado and aqui:
        # la posición se recalcula con el tamaño nuevo: cambiar modo o escala no deja hueco entre pantallas
        x, y = _posicion(lado, aqui[0], _como_quedara(m, modo, escala, giro), _las_otras(todas, nombre))
    _guardar_pantalla(nombre, modo=modo, escala=escala, giro=giro, posicion=f"{x}x{y}", **({"lado": lado} if lado else {}))
    if v["interna"] and que == "modo":
        _al_dia()
        return   # modo y Hz: al entrar de nuevo (01-pantallas.lua lee pantallas.json en la primera carga)
    if v["interna"]:
        modo = _modo_texto(m)     # la escala y el giro sí en caliente: con el modo que ya está puesto, sin tocar resolución ni Hz
    reglas = [_regla(nombre, modo, f"{x}x{y}", escala, giro)]
    if aqui and aqui[0]["name"] == nombre:
        nueva = {**_como_quedara(m, modo, escala, giro), "x": x, "y": y}
        vecinas = _recolocar(nueva, todas)      # si crece, primero se apartan las otras; si encoge, se acercan después
        reglas = vecinas + reglas if _logico(nueva) > _logico(m) else reglas + vecinas
    _al_dia()
    _ok(ejecutar(["hyprctl", "eval", " ".join(reglas)], timeout=5), "la pantalla")
    if v["confirmar"] and anterior and anterior != valor:
        etiqueta = idioma.t("escala {pct} %", pct=round(float(anterior) * 100)) if que == "escala" else _nombre_giro(anterior) if que == "giro" else idioma.t(anterior)
        if not _vuelve_sola(["ajustar", nombre, que, anterior], etiqueta, int(v["confirmar"])) and que == "modo":
            _aplicar_ajuste({**v, "valor": anterior, "confirmar": 0})   # podría quedar negra y sin salida
            raise RuntimeError(idioma.t("no pude programar la vuelta automática; dejé el modo como estaba"))


def _modo_texto(m: dict) -> str:
    return f"{m['width']}x{m['height']}@{m['refreshRate']:.2f}"


def _regla(nombre: str, modo: str, posicion: str, escala: Any, giro: int) -> str:
    return (f"hl.monitor({{ output = '{nombre}', disabled = false, mode = '{modo}', position = '{posicion}', scale = '{escala}', "
            f"transform = {giro // 90} }})")


def _como_quedara(m: dict, modo: str, escala: Any, giro: int) -> dict:
    r = re.match(r"(\d+)x(\d+)", str(modo))
    return {**m, "transform": giro // 90, **({"width": int(r[1]), "height": int(r[2])} if r else {}), **({"scale": float(escala)} if str(escala) != "auto" else {})}


def _las_otras(todas: list[dict], nombre: str) -> list[dict]:
    """Las encendidas que ocupan lugar, menos la de aquí y la que se está acomodando."""
    aqui = _partes(todas)[0][:1]
    return [o for o in todas if o["name"] != nombre and o not in aqui and not o.get("disabled") and (o.get("mirrorOf") or "none") == "none"]


def _su_lado(m: dict, todas: list[dict]) -> str:
    """De qué lado de la de aquí está; la de aquí no tiene."""
    if m in _partes(todas)[0]:
        return ""
    return _guardado(m["name"]).get("lado") or _lado_actual(m["name"])


def _recolocar(aqui: dict, todas: list[dict]) -> list[str]:
    """La de aquí cambió de tamaño: las otras se mueven con ella, cada una de su lado, sin huecos ni encimarse."""
    reglas, puestas = [], []
    for o in _las_otras(todas, aqui["name"]):
        lado = _su_lado(o, todas)
        if not lado:
            continue
        x, y = _posicion(lado, aqui, o, puestas)
        puestas.append({**o, "x": x, "y": y})
        if (x, y) != (o["x"], o["y"]):
            _guardar_pantalla(o["name"], posicion=f"{x}x{y}", lado=lado)
            reglas.append(_regla(o["name"], _modo_texto(o), f"{x}x{y}", o["scale"], o.get("transform", 0) % 4 * 90))
    return reglas


def _verificar_ajuste(v: dict) -> bool:
    if v["interna"] and v["que"] == "modo":
        return str(_guardado(v["id"]).get("modo") or "") == v["valor"]
    if v["que"] in ("lado", "giro"):
        return _esperar(lambda: _ajuste_actual(v["id"], v["que"]) == v["valor"], 3)
    def ok():
        m = next((m for m in _monitores() if m["name"] == v["id"]), None)
        if not m:
            return False
        if v["que"] == "escala":
            return abs(m["scale"] - float(v["valor"])) < 0.01
        w, h, hz = re.fullmatch(r"(\d+)x(\d+)@([\d.]+)", v["valor"]).groups()
        return m["width"] == int(w) and m["height"] == int(h) and abs(m["refreshRate"] - float(hz)) < 0.5
    return _esperar(ok, 4)


def _desc_ajuste(v) -> str:
    if not isinstance(v, dict):
        return str(v)
    if v["que"] == "modo":
        r = re.fullmatch(r"(\d+)x(\d+)@([\d.]+)", v["valor"])
        return idioma.t("{nombre}: {w} × {h} a {hz} Hz", nombre=v["nombre"], w=r[1], h=r[2], hz=round(float(r[3]))) if r else f"{v['nombre']}: {v['valor']}"
    if v["que"] == "escala":
        return idioma.t("{nombre}: escala {valor}", nombre=v["nombre"], valor=_pct(v["valor"]))
    if v["que"] == "giro":
        return f"{v['nombre']}: {_nombre_giro(v['valor'])}"
    return idioma.t("{nombre}: a la {valor}", nombre=v["nombre"], valor=idioma.t(v["valor"])) if v["valor"] in ("izquierda", "derecha") \
        else f"{v['nombre']}: {idioma.t(v['valor'])}"


accion(id="pan.ajustar", area="pantalla", orden="ajustar", resumen="Ajustar una pantalla",
       uso="[\"<pantalla>\"] escala <1–2|mas|menos> | resolucion <<ancho>x<alto>|max> | hz <n|max> | lado <izquierda|derecha|arriba|abajo> | giro <horizontal|vertical|0|90|180|270>",
       validar=_validar_ajuste, leer=lambda: "", leer_de=_anterior_ajuste, aplicar=_aplicar_ajuste, verificar=_verificar_ajuste,
       describir=_desc_ajuste, nota="la pantalla va como se diga («laptop», «la otra», su marca); sin nombrarla, la que tiene el foco; escala 1.6 es 160 %",
       avisar=lambda v, o: " ".join(x for x in (v.get("aviso", ""), idioma.t("Se aplica al volver a entrar a tu sesión.")
                                                if v["interna"] and v["que"] == "modo" else "") if x))


def _por_confirmar() -> bool:
    return ejecutar(["systemctl", "--user", "is-active", "--quiet", f"{UNIDAD_CONFIRMAR}.timer"], timeout=3).returncode == 0


def _conservar(args: list[str]) -> Resultado:
    ejecutar(["systemctl", "--user", "stop", f"{UNIDAD_CONFIRMAR}.timer"], timeout=3)
    interfaz("pantallas", "cerrar")
    return Resultado(True, idioma.t("Configuración de pantallas conservada."))


def _regresar(args: list[str]) -> Resultado:
    """No esperar a la vuelta automática: ahora mismo."""
    if not _por_confirmar():
        return Resultado(False, idioma.t("No hay un cambio de pantallas por confirmar."))
    r = ejecutar(["systemctl", "--user", "start", f"{UNIDAD_CONFIRMAR}.service"], timeout=8)
    ejecutar(["systemctl", "--user", "stop", f"{UNIDAD_CONFIRMAR}.timer"], timeout=3)
    interfaz("pantallas", "cerrar")
    return Resultado(r.returncode == 0, idioma.t("Las pantallas volvieron a como estaban.") if r.returncode == 0 else
                     idioma.t("No pude regresar las pantallas: {error}.", error=(r.stderr or "").strip()[:120]))


TEMP_NOCHE = 4300   # sin ajuste guardado (intensidad 53)


# Luz nocturna: intensidad, horario (manual, con el sol o de hora a hora) y «apagar en…».
# ajustes.pantalla.noche = {intensidad 10–100, horario manual|sol|fijo, desde, hasta, apagar (ISO o «»),
# encendida (cómo quedó: al entrar a la sesión vuelve así si el horario es a mano)}
def _noche() -> dict:
    n = ((_ajustes().get("pantalla") or {}).get("noche")) or {}
    return {"intensidad": int(n.get("intensidad", 53)), "horario": n.get("horario", "manual"),
            "desde": n.get("desde", "21:00"), "hasta": n.get("hasta", "07:00"), "apagar": n.get("apagar", ""),
            "encendida": bool(n.get("encendida", False))}


def _guardar_noche(**cambios) -> None:
    a = _ajustes()
    pan = dict(a.get("pantalla") or {})
    pan["noche"] = {**_noche(), **cambios}
    a["pantalla"] = pan
    datos.guardar("ajustes", a)


def temperatura(intensidad: int) -> int:
    """10 % → 5700 K (apenas), 100 % → 2800 K (muy cálida)."""
    i = max(10, min(100, int(intensidad)))
    return int(round(6020 - 32.2 * i, -1))


def _luz_nocturna() -> bool:
    return ejecutar(["pgrep", "-x", "hyprsunset"], timeout=2).returncode == 0


def _poner_luz(v: bool, *, apagar: str = "") -> None:
    if v and not _luz_nocturna():
        lanzar(["hyprsunset", "-t", str(temperatura(_noche()["intensidad"]))])
    elif not v:
        ejecutar(["pkill", "-x", "hyprsunset"], timeout=2)
    n = _noche()
    if (n["apagar"] or "") != apagar or n["encendida"] != v:   # se recuerda para la próxima sesión
        _guardar_noche(apagar=apagar, encendida=v)


def _hora(t: str) -> str:
    from . import agenda
    h = agenda._hora(t)
    if not h:
        raise ValueError(idioma.t("Di la hora, como 18:30."))
    return h


def _de_a(t: str) -> tuple[str, str]:
    """«23:00-7 am» → («23:00», «07:00»)."""
    d, h = (_hora(x) for x in t.split("-"))
    if d == h:
        raise ValueError(idioma.t("El horario necesita una hora de inicio y otra de final distintas."))
    return d, h


def _hasta(t: str) -> str:
    ahora = dt.datetime.now().replace(second=0, microsecond=0)
    if t.lower() in ("mañana", "manana", "tomorrow", "amanhã", "amanha", "domani", "завтра"):
        fin = ahora.replace(hour=7, minute=0)
        if ahora.hour >= 7:
            fin += dt.timedelta(days=1)
    elif re.fullmatch(r"[1-9]\d{0,2}(h|min)", t):
        fin = ahora + (dt.timedelta(hours=int(t[:-1])) if t.endswith("h") else dt.timedelta(minutes=int(t[:-3])))
    else:
        try:
            h, m = map(int, _hora(t).split(":"))
        except ValueError:
            raise ValueError(idioma.t("Di una hora como 23:30, una duración como 1h o 30min, o «mañana».")) from None
        fin = ahora.replace(hour=h, minute=m)
        if fin <= ahora:
            fin += dt.timedelta(days=1)
    return fin.isoformat(timespec="minutes")


def _validar_luz(args: list[str]) -> dict:
    if args and args[0] == "hasta":
        if len(args) != 2:
            raise ValueError(idioma.t("Uso: aunori pantalla luz-nocturna hasta <23:30|1h|30min|mañana>."))
        return {"luz": True, "apagar": _hasta(args[1])}
    return {"luz": _si_no_alternar(_luz_nocturna)(args), "apagar": ""}


def _desc_luz(v) -> str:
    if isinstance(v, dict):
        if not v.get("luz"):
            return idioma.t("apagada")
        return idioma.t("encendida hasta las {hora}", hora=v["apagar"][11:16]) if v.get("apagar") else idioma.t("encendida")
    return idioma.t("encendida") if v else idioma.t("apagada")


accion(id="pan.luz", area="pantalla", orden="luz-nocturna", resumen="Luz nocturna",
       uso="[alternar|sí|no|hasta 23:30|hasta 1h|hasta mañana]",
       validar=_validar_luz, leer=lambda: {"luz": _luz_nocturna(), "apagar": _noche()["apagar"]},
       aplicar=lambda v: _poner_luz(v["luz"], apagar=v.get("apagar", "")) if isinstance(v, dict) else _poner_luz(bool(v)),
       verificar=lambda v: _esperar(lambda: _luz_nocturna() == (v["luz"] if isinstance(v, dict) else bool(v))),
       describir=_desc_luz)


def _validar_intensidad(args: list[str]) -> int:
    a = "".join(args).replace("%", "").replace("−", "-").lower()
    a = "+15" if a in MAS else "-15" if a in MENOS else a
    if not re.fullmatch(r"[+-]?\d{1,3}", a) or a[0] not in "+-" and not 10 <= int(a) <= 100:
        raise ValueError(idioma.t("Uso: aunori pantalla luz-intensidad <10–100|+N|-N>."))
    return max(10, min(100, _noche()["intensidad"] + int(a))) if a[0] in "+-" else int(a)


def _poner_intensidad(i: int) -> None:
    _guardar_noche(intensidad=i)
    if _luz_nocturna():   # en caliente, por el IPC de hyprsunset; si no responde, se vuelve a lanzar
        r = ejecutar(["hyprctl", "hyprsunset", "temperature", str(temperatura(i))], timeout=3)
        if r.returncode != 0 or "ok" not in (r.stdout or "").lower():
            ejecutar(["pkill", "-x", "hyprsunset"], timeout=2)
            _esperar(lambda: not _luz_nocturna(), 2)
            _poner_luz(True, apagar=_noche()["apagar"])


accion(id="pan.luz_intensidad", area="pantalla", orden="luz-intensidad", resumen="Intensidad de la luz nocturna",
       uso="<10–100|+N|-N>", validar=_validar_intensidad, leer=lambda: _noche()["intensidad"], aplicar=_poner_intensidad,
       verificar=lambda v: _noche()["intensidad"] == v, describir=lambda v: f"{idioma.pct(v)} ({temperatura(v)} K)",
       nota="más es más cálida; no la enciende")


def _validar_horario(args: list[str]) -> dict:
    a = args[0] if args else ""
    if a in ("manual", "sol"):
        return {"horario": a}
    if a.count("-") != 1:
        raise ValueError(idioma.t("Uso: aunori pantalla luz-horario <manual|sol|21:00-07:00>."))
    return {"horario": "fijo", **dict(zip(("desde", "hasta"), _de_a(a)))}


accion(id="pan.luz_horario", area="pantalla", orden="luz-horario", resumen="Horario de la luz nocturna",
       uso="<manual|sol|21:00-07:00>", validar=_validar_horario,
       leer=lambda: {k: _noche()[k] for k in ("horario", "desde", "hasta")},
       aplicar=lambda v: (_guardar_noche(**v), _NOCHE.update(previo=None)),
       verificar=lambda v: all(_noche()[k] == x for k, x in v.items()),
       describir=lambda v: (idioma.t("a mano") if v["horario"] == "manual"
                            else idioma.t("al ponerse el sol") if v["horario"] == "sol"
                            else idioma.t("de {desde} a {hasta}", desde=v["desde"], hasta=v["hasta"])))


_NOCHE: dict = {"previo": None, "repuesta": False}


def noche_toca(n: dict, ahora: dt.datetime, sol: float | None) -> bool | None:
    """Lo que pide el horario ahora (None: a mano). Pura: se prueba sin equipo."""
    if n["horario"] == "sol":
        return sol is not None and sol < 3   # un poco antes de ocultarse
    if n["horario"] == "fijo":
        a, b = n["desde"], n["hasta"]
        h = ahora.strftime("%H:%M")
        return (a <= h < b) if a <= b else (h >= a or h < b)
    return None


def luz_paso(sol: float | None) -> None:
    """Cada vuelta de la sesión: el «apagar en…» y el horario. El horario solo actúa al cambiar
    (de día a noche o al revés): encender o apagar a mano entre medio se respeta. Al entrar,
    a mano, la luz vuelve como quedó en la sesión anterior."""
    n = _noche()
    ahora = dt.datetime.now()
    if n["apagar"]:
        try:
            if dt.datetime.fromisoformat(n["apagar"]).replace(tzinfo=None) <= ahora:
                _poner_luz(False)
        except ValueError:
            _guardar_noche(apagar="")
        n = _noche()
    toca = noche_toca(n, ahora, sol)
    if not _NOCHE["repuesta"]:
        _NOCHE["repuesta"] = True
        if toca is None and n["encendida"] and not _luz_nocturna():   # con horario, manda el horario
            _poner_luz(True, apagar=n["apagar"])
    if toca is not None and toca != _NOCHE["previo"]:
        if _NOCHE["previo"] is not None or toca:   # al arrancar solo enciende si toca
            if toca != _luz_nocturna():
                _poner_luz(toca)
    _NOCHE["previo"] = toca


# ── Avisos: No molestar (05 §5) ──────────────────────────────────────────────────────────

def _ajustes():
    return datos.cargar("ajustes")[0]


def _nm() -> dict:
    a = _ajustes().get("avisos") or {}
    hasta = a.get("hasta", "")
    try:   # ya vencido cuenta como apagado, igual que en el shell: si no, «alternar» lo dejaba apagado
        if hasta and dt.datetime.fromisoformat(hasta) <= dt.datetime.now():
            return {"no_molestar": False, "hasta": ""}
    except ValueError:
        pass
    return {"no_molestar": bool(a.get("no_molestar")), "hasta": hasta}


def _validar_nm(args: list[str]) -> dict:
    a = args[0] if args else "alternar"
    if a == "hasta":
        if len(args) != 2:
            raise ValueError(idioma.t("Di la hora: aunori avisos no-molestar hasta 18:30, o «mañana»."))
        return {"no_molestar": True, "hasta": _hasta(args[1])}
    return {"no_molestar": _si_no_alternar(lambda: _nm()["no_molestar"])([a]), "hasta": ""}


def _poner_nm(v: dict) -> None:
    a = _ajustes()
    a["avisos"] = {**(a.get("avisos") or {}), **v}
    datos.guardar("ajustes", a)


accion(id="not.nomolestar", area="avisos", orden="no-molestar", resumen="No molestar",
       uso="[alternar|sí|no|hasta HH:MM|hasta 1h|hasta mañana]",
       validar=_validar_nm, leer=_nm, aplicar=_poner_nm, verificar=lambda v: _nm() == v,
       describir=lambda v: (idioma.t("activado hasta las {hora}", hora=v["hasta"][11:16]) if v.get("hasta")
                            else (idioma.t("activado") if v.get("no_molestar") else idioma.t("desactivado"))))


# Horario de No molestar: «cada noche de 23:00 a 07:00». Al entrar en el horario se
# enciende «hasta» su final (vence solo); como la luz nocturna, solo actúa al cambiar: apagarlo a mano
# entre medio se respeta. ajustes.avisos.horario = «HH:MM-HH:MM» o «».
def _validar_nm_horario(args: list[str]) -> dict:
    a = args[0] if args else ""
    if a in ("no", "nunca", "apagado", ""):
        return {"horario": ""}
    if a.count("-") != 1:
        raise ValueError(idioma.t("Di «no» o un horario como 23:00-07:00."))
    return {"horario": "-".join(_de_a(a))}


accion(id="not.nm_horario", area="avisos", orden="no-molestar-horario", resumen="Horario de No molestar",
       uso="<no|HH:MM-HH:MM>", validar=_validar_nm_horario,
       leer=lambda: {"horario": (_ajustes().get("avisos") or {}).get("horario", "")},
       aplicar=lambda v: (_poner_nm(v), _NM.update(previo=None)),
       verificar=lambda v: (_ajustes().get("avisos") or {}).get("horario", "") == v["horario"],
       describir=lambda v: (idioma.t("cada día de {desde} a {hasta}",
                                     desde=v["horario"].split("-")[0], hasta=v["horario"].split("-")[1])
                            if v["horario"] else idioma.t("sin horario")))

_NM: dict = {"previo": None}


def nm_fin(hasta: str, ahora: dt.datetime) -> dt.datetime:
    """El próximo «hasta» (hoy o mañana). Pura."""
    h, m = map(int, hasta.split(":"))
    fin = ahora.replace(hour=h, minute=m, second=0, microsecond=0)
    return fin if fin > ahora else fin + dt.timedelta(days=1)


def nm_paso() -> None:
    """Cada vuelta de la sesión: entra o sale del horario de No molestar."""
    hor = (_ajustes().get("avisos") or {}).get("horario", "")
    if not hor:
        _NM["previo"] = None
        return
    desde, hasta = hor.split("-")
    ahora = dt.datetime.now()
    toca = noche_toca({"horario": "fijo", "desde": desde, "hasta": hasta}, ahora, None)
    if toca and toca != _NM["previo"] and not _nm()["no_molestar"]:
        _poner_nm({"no_molestar": True, "hasta": nm_fin(hasta, ahora).isoformat(timespec="minutes")})
    _NM["previo"] = toca


# ── Red y Bluetooth ──────────────────────────────────────────────────────────────────────

def _wifi() -> bool:
    return ejecutar(["nmcli", "radio", "wifi"], timeout=3).stdout.strip() == "enabled"


accion(id="red.wifi", area="red", orden="wifi", resumen="Wi-Fi", uso="[alternar|sí|no]",
       validar=_si_no_alternar(_wifi), leer=_wifi,
       aplicar=lambda v: _ok(ejecutar(["nmcli", "radio", "wifi", "on" if v else "off"], timeout=5), "el Wi-Fi"),
       verificar=lambda v: _esperar(lambda: _wifi() == v, 3), describir=_palabra("encendido", "apagado"),
       avisar=lambda v, o: _sin_internet() if not v and o == "asistente" else "")


def _sin_internet() -> str:
    return idioma.t("Sin internet solo entiendo las órdenes de siempre.")


def _avion() -> bool:
    r = ejecutar(["rfkill", "-n", "-o", "SOFT"], timeout=2)
    estados = r.stdout.split()
    return bool(estados) and all(s == "blocked" for s in estados)


def _validar_avion(args: list[str]) -> bool:
    if not ejecutar(["rfkill", "-n", "-o", "SOFT"], timeout=2).stdout.split():
        raise ValueError(idioma.t("Este equipo no tiene radios inalámbricas (Wi-Fi o Bluetooth)."))
    return _si_no_alternar(_avion)(args)


accion(id="red.avion", area="red", orden="avion", resumen="Modo avión", uso="[alternar|sí|no]",
       validar=_validar_avion, leer=_avion,
       aplicar=lambda v: _ok(ejecutar(["rfkill", "block" if v else "unblock", "all"], timeout=3), "el modo avión"),
       verificar=lambda v: _esperar(lambda: _avion() == v, 3), describir=_palabra("activado", "desactivado"),
       avisar=lambda v, o: _sin_internet() if v and o == "asistente" else "")


def _bt() -> bool:
    r = ejecutar(["bluetoothctl", "show"], timeout=3)
    return "Powered: yes" in (r.stdout or "")


def _poner_bt(v: bool) -> None:
    if v:
        r = ejecutar(["rfkill", "-n", "-o", "TYPE,SOFT,HARD"], timeout=2)
        for linea in (r.stdout or "").splitlines():
            partes = linea.split()
            if len(partes) >= 3 and partes[0] == "bluetooth":
                if partes[2] == "blocked":
                    raise RuntimeError(idioma.t("El Bluetooth está bloqueado por un interruptor físico del equipo."))
                if partes[1] == "blocked":
                    ejecutar(["rfkill", "unblock", "bluetooth"], timeout=3)
    _ok(ejecutar(["bluetoothctl", "power", "on" if v else "off"], timeout=6), "el Bluetooth")


accion(id="bt.alternar", area="bt", orden="encendido", resumen="Bluetooth", uso="[alternar|sí|no]",
       validar=_si_no_alternar(_bt), leer=_bt, aplicar=_poner_bt,
       verificar=lambda v: _esperar(lambda: _bt() == v, 3), describir=_palabra("encendido", "apagado"))


# ── Energía: perfil (quién manda lo decide arbitro.py, 08 §3.2) ─────────────────────────

PERFILES = {"ahorro": "power-saver", "equilibrado": "balanced", "rendimiento": "performance"}
NOMBRES = {v: k for k, v in PERFILES.items()}


def _perfiles() -> tuple[str, list[str]]:
    """(el que está, los que este equipo tiene, en orden)."""
    from . import arbitro
    actual, hay = arbitro.perfiles_equipo()
    if not actual:
        raise RuntimeError(idioma.t("power-profiles-daemon no responde"))
    return NOMBRES.get(actual, actual), [k for k, v in PERFILES.items() if v in hay]


def _perfil() -> str:
    return _perfiles()[0]


def _validar_perfil(args: list[str]) -> str:
    if len(args) == 1 and args[0] == "siguiente":
        actual, orden = _perfiles()
        return orden[(orden.index(actual) + 1) % len(orden)] if actual in orden else "equilibrado"
    if len(args) == 1 and args[0] in ("automatico", "automático", "auto"):
        return f"auto:{_perfil()}"
    if len(args) != 1 or args[0] not in PERFILES:
        raise ValueError(idioma.t("Elige un perfil: ahorro, equilibrado, rendimiento o automatico."))
    if args[0] not in _perfiles()[1]:
        raise ValueError(idioma.t("Este equipo no tiene el perfil «{perfil}».", perfil=_desc_perfil(args[0])))
    return args[0]


def _poner_perfil(v: str) -> None:
    """Una elección a mano: el árbitro la respeta hasta «Automático» o un juego más nuevo (08 §3.2).
    «auto:<perfil>» (lo que guarda Deshacer si estaba en Automático) devuelve el control al árbitro."""
    from . import arbitro
    if v.startswith("auto:"):
        arbitro.elegir_manual(None)
        arbitro.paso()
        return
    arbitro.elegir_manual(v)
    _ok(ejecutar(["powerprofilesctl", "set", PERFILES[v]], timeout=5), "el perfil")
    arbitro.paso()


def _leer_perfil() -> str:
    from . import arbitro
    p = _perfil()
    return p if (arbitro.memoria().get("manual") or None) else f"auto:{p}"


def _desc_perfil(v: str) -> str:
    from .arbitro import NOMBRES
    nombre = lambda p: idioma.t(NOMBRES.get(p, p.capitalize()))  # noqa: E731
    return idioma.t("Automático ({perfil})", perfil=nombre(v[5:])) if v.startswith("auto:") else nombre(v)


def _automatico(v: bool | str) -> None:
    _poner_perfil(v if isinstance(v, str) else "auto:")      # con texto, al deshacer: el perfil que había


# «No dormir» (08 §5): un bloqueo de logind de reposo automático y tapa —nunca de «sleep»—
# que se quita solo. Es una unidad de usuario pasajera; «no» la detiene.
_DESPIERTO = "aunori-no-dormir"
_RE_DESPIERTO = re.compile(r"(?:[1-9]|1[0-2])h|(?:[1-9]\d|[1-6]\d\d)min")   # de 10 min a 12 h


def despierto_estado() -> dict[str, str | bool]:
    """Estado estructurado de «No dormir» para Ajustes."""
    r = ejecutar(["systemctl", "--user", "show", _DESPIERTO, "-p", "ActiveState,ActiveEnterTimestampMonotonic"], timeout=3)
    d = dict(l.split("=", 1) for l in r.stdout.splitlines() if "=" in l)
    if d.get("ActiveState") != "active":
        return {"activo": False, "hasta": "", "duracion": ""}
    import json
    info_f = runtime_dir() / "no-dormir"
    hasta_f = runtime_dir() / "no-dormir-hasta"
    hasta, dur = "", ""
    try:
        info = json.loads(info_f.read_text(encoding="utf-8"))
        hasta = str(info.get("hasta", ""))
        dur = str(info.get("duracion", ""))
    except (OSError, ValueError):
        pass
    if not hasta:
        hasta = hasta_f.read_text(encoding="utf-8").strip() if hasta_f.exists() else "activo"
    if not _RE_DESPIERTO.fullmatch(dur):
        dur = "1h"
    return {"activo": True, "hasta": hasta, "duracion": dur}


def despierto() -> str:
    """«» si no está; si está, hasta qué hora."""
    return despierto_estado()["hasta"]


def _segundos_despierto(v: str) -> int:
    return int(v[:-1]) * 3600 if v.endswith("h") else int(v[:-3]) * 60


def _desc_despierto(v: str) -> str:
    if v == "no":
        return idioma.t("se vuelve a dormir solo")
    return idioma.t("sin reposo automático hasta las {hora}", hora=time.strftime("%H:%M", time.localtime(time.time() + _segundos_despierto(v))))


def _val_despierto(args: list[str]) -> str:
    a = args[0].lower() if len(args) == 1 else ""
    if a in ("alternar", "sí", "si", "on", "yes", "sim", "sì"):
        return "no" if a == "alternar" and despierto() else "1h"
    if a != "no" and not _RE_DESPIERTO.fullmatch(a):
        raise ValueError(idioma.t("Di cuánto, como 1h, 3h o 30min, o no."))
    return a


def _poner_despierto(v: str) -> None:
    ejecutar(["systemctl", "--user", "stop", _DESPIERTO], timeout=5)
    ejecutar(["systemctl", "--user", "reset-failed", _DESPIERTO], timeout=5)
    m = runtime_dir() / "no-dormir-hasta"
    f_dur = runtime_dir() / "no-dormir"
    if v == "no":
        m.unlink(missing_ok=True)
        f_dur.unlink(missing_ok=True)
        return
    seg = _segundos_despierto(v)
    r = ejecutar(["systemd-run", "--user", "--collect", f"--unit={_DESPIERTO}", "--description=Aunori: No dormir",
                  "systemd-inhibit", "--what=idle:handle-lid-switch", "--who=aunori", "--why=No dormir", "--mode=block",
                  "sleep", str(seg)], timeout=10)
    if r.returncode != 0:
        raise RuntimeError(idioma.t("no pude poner «No dormir»: {error}",
                                    error=r.stderr.strip()[:120] or idioma.t("systemd-run falló")))
    hora = time.strftime("%H:%M", time.localtime(time.time() + seg))
    m.parent.mkdir(parents=True, exist_ok=True)
    m.write_text(hora, encoding="utf-8")
    escribir_json(f_dur, {"hasta": hora, "duracion": v})


accion(id="ene.despierto", area="energia", orden="no-dormir", resumen="No dormir", uso="<1h|3h|30min|no|alternar>",
       validar=_val_despierto, leer=lambda: despierto_estado()["duracion"] or "no", aplicar=_poner_despierto,
       verificar=lambda v: bool(despierto()) == (v != "no"), describir=_desc_despierto)


accion(id="ene.automatico", area="energia", orden="automatico", resumen="Perfil automático", uso="",
       validar=lambda a: True, leer=_leer_perfil, aplicar=_automatico, verificar=lambda v: True,
       describir=lambda v: _desc_perfil(v) if isinstance(v, str) else idioma.t("Aunori elige según la batería y lo que hagas"))


accion(id="ene.perfil", area="energia", orden="perfil", resumen="Perfil de energía", uso="<ahorro|equilibrado|rendimiento|automatico|siguiente>",
       validar=_validar_perfil, leer=_leer_perfil,
       aplicar=_poner_perfil,
       verificar=lambda v: v.startswith("auto:") or _esperar(lambda: _perfil() == v, 2), describir=_desc_perfil)


accion(id="ene.siguiente", area="energia", orden="siguiente", resumen="Perfil de energía", uso="",
       validar=lambda a: _validar_perfil(["siguiente"]), leer=_leer_perfil,
       aplicar=_poner_perfil,
       verificar=lambda v: v.startswith("auto:") or _esperar(lambda: _perfil() == v, 2), describir=_desc_perfil)


# ── Sesión (05 §13): no se deshacen ──────────────────────────────────────────────────────

SESION = {
    "bloquear": ([str(ruta_repo() / "motor" / "bin" / "aunori-bloquear")], "Bloqueado"),   # la única puerta (08 §5.6)
    "suspender": (["systemctl", "suspend"], "Suspendiendo"),
    "hibernar": (["systemctl", "hibernate"], "Hibernando"),
    "salir": (["hyprctl", "dispatch", "hl.dsp.exit()"], "Cerrando la sesión"),
    "respaldo": (["hyprctl", "dispatch", "hl.dsp.exit()"], "Pasando a la sesión de respaldo"),        # 02 §5.1
    # sin --no-wall, el aviso de texto de systemd parpadea entre el escritorio y la pantalla de apagado
    "reiniciar": (["systemctl", "--no-wall", "reboot"], "Reiniciando"),
    "apagar": (["systemctl", "--no-wall", "poweroff"], "Apagando"),
}
CIERRAN = ("salir", "respaldo", "reiniciar", "apagar")       # antes piden a cada app que se cierre


def _ventanas() -> list[dict]:
    import json
    r = ejecutar(["hyprctl", "clients", "-j"], timeout=3)
    try:
        return [c for c in json.loads(r.stdout or "[]") if c.get("mapped", True)]
    except ValueError:
        return []


def _cerrar_todo(segundos: float = 6, al_respaldo: bool = False) -> None:
    """Pide a cada ventana que se cierre, como al pulsar su ×, y espera (04 §6.6 punto 5).
    Si alguna sigue abierta (una app que pide guardar), no se apaga a la fuerza."""
    for c in _ventanas():
        ejecutar(["hyprctl", "eval", f"hl.dispatch(hl.dsp.window.close({{ window = 'address:{c['address']}' }}))"], timeout=2)
    if not _esperar(lambda: not _ventanas(), segundos):
        quedan = ", ".join(sorted({c.get("class") or c.get("title") or idioma.t("una app") for c in _ventanas()})[:3])
        if al_respaldo:
            raise RuntimeError(idioma.t("no salí de Aunori: {apps} sigue abierta (quizá quiere que guardes algo)", apps=quedan))
        raise RuntimeError(idioma.t("no apagué: {apps} sigue abierta (quizá quiere que guardes algo)", apps=quedan))


def _bloqueado() -> bool:
    """¿Hyprland tiene tapada la sesión? Con cualquier programa de bloqueo."""
    r = ejecutar(["hyprctl", "-j", "locked"], timeout=2)
    return r.returncode == 0 and '"locked":true' in (r.stdout or "").replace(" ", "")


def _validar_sesion(orden: str, args: list[str]) -> bool | None:
    if orden not in CIERRAN:
        return True
    if orden == "respaldo":
        relevo.comprobar()
    if not args:
        return None
    if len(args) == 1 and args[0] in ("reabrir", "limpio"):
        return args[0] == "reabrir"
    raise ValueError(idioma.t("Usa «reabrir» o «limpio» (o nada)."))


def _sesion(orden: str, cmd: list[str], reabrir_ventanas: bool | None = None) -> None:
    if orden in CIERRAN:
        from . import reabrir
        quiere = reabrir.preferencia() if reabrir_ventanas is None else bool(reabrir_ventanas)
        if reabrir_ventanas is not None:
            reabrir.guardar_preferencia(quiere)
        snap = reabrir.preparar() if quiere else None
        _cerrar_todo(al_respaldo=orden == "respaldo")
        if quiere:
            reabrir.guardar_foto(snap)
        else:
            reabrir.descartar()
    if orden == "respaldo":
        relevo.pedir()
    if orden == "hibernar":
        from . import reposo
        if reposo.nucleo_pendiente():
            raise RuntimeError(idioma.t("el sistema se actualizó: reinicia antes de hibernar, o se perdería lo que tienes abierto"))
    if orden in ("suspender", "hibernar") and not _bloqueado():
        # al volver, siempre bloqueado (con o sin el módulo «reposo», que también lo hace por hypridle)
        ejecutar(SESION["bloquear"][0], timeout=8)
        if not _bloqueado():
            raise RuntimeError(idioma.t("no se pudo bloquear la pantalla; no suspendí"))
    _ok(ejecutar(cmd, timeout=10), "la sesión")


for _o, (_cmd, _txt) in SESION.items():
    _con_reabrir = _o in CIERRAN
    accion(id=f"ses.{_o}", area="sesion", orden=_o, resumen=_txt,
           uso="[reabrir|limpio]" if _con_reabrir else "",
           validar=lambda a, o=_o: _validar_sesion(o, a), leer=lambda: None,
           aplicar=lambda v, o=_o, c=_cmd: _sesion(o, c, v if o in CIERRAN else None),
           verificar=(lambda v: _esperar(_bloqueado, 3)) if _o == "bloquear" else (lambda v: True),
           # no pierden nada: las apps se cierran como con su × y, si una quiere guardar, no se apaga (13 §10.8)
           deshacible=False, inocua=True, pedir=_o not in ("bloquear", "suspender"), describir=lambda v: "")


accion(id="ses.al_encender", area="sesion", orden="al-encender", resumen="Al encender, entrar a", uso="<aunori|respaldo>",
       validar=relevo.validar, leer=relevo.al_encender, aplicar=relevo.poner, verificar=lambda v: relevo.al_encender() == v,
       describir=relevo.nombre)


def _retomar(args: list[str]) -> Resultado:
    from . import reabrir
    return reabrir.retomar()


def _descartar(args: list[str]) -> Resultado:
    from . import reabrir
    return reabrir.descartar()


LECTURAS = {"medios": medios, "brillos": _brillos, "conservar": _conservar, "regresar": _regresar, "retomar": _retomar, "descartar": _descartar}
lectura(area="pantalla", orden="brillos", resumen="El brillo de cada pantalla")
lectura(area="pantalla", orden="conservar", resumen="Dejar las pantallas como quedaron")
lectura(area="pantalla", orden="regresar", resumen="Regresar las pantallas a como estaban")
lectura(area="sesion", orden="retomar", resumen="Volver a abrir las ventanas de la vez pasada")
