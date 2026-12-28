# SPDX-License-Identifier: GPL-3.0-or-later
"""Las acciones del asistente (13 §13, 05 §16): lo que cambia Ajustes › Asistente, con registro y Deshacer.

Cada una escribe en la capa personal de sus ajustes (~/.config/aunori/personal/asistente/ajustes.json,
que manda sobre los de fábrica) y avisa al servicio para que los relea. También da lo que Ajustes
muestra de él (`estado`): sus ajustes, qué IA hay, qué voces y con qué oye.
"""

from __future__ import annotations

import re
import subprocess
from typing import Any, Callable

from . import asistente, atencion, cerebros, idioma, lenguas
from .acciones import accion
from .base import ejecutar, xdg_dir

SI = ("si", "sí", "on", "yes", "y", "sim", "sì", "да", "д", "true", "1")
NO = ("no", "off", "não", "nao", "нет", "н", "false", "0")


def _si_no(args: list[str]) -> bool:
    if len(args) != 1 or args[0].lower() not in SI + NO:
        raise ValueError(idioma.t("Di «sí» o «no»."))
    return args[0].lower() in SI


def _leer(ruta: tuple[str, ...]) -> Any:
    v: Any = asistente.ajustes()
    for k in ruta:
        v = (v or {}).get(k) if isinstance(v, dict) else None
    return v


def _fabrica(ruta: tuple[str, ...]) -> Any:
    v: Any = asistente._leer_json(asistente._fabrica() / "ajustes.json")
    for k in ruta:
        v = v.get(k) if isinstance(v, dict) else None
    return v


def _poner_hoja(personal: dict[str, Any], ruta: tuple[str, ...], valor: Any) -> None:
    """Igual al de fábrica: se quita de la capa personal (así sigue a la fábrica); distinto: se escribe."""
    if isinstance(valor, dict):
        for k, v in valor.items():
            _poner_hoja(personal, ruta + (k,), v)
        return
    padres = [personal]
    for k in ruta[:-1]:
        nxt = padres[-1].get(k)
        if not isinstance(nxt, dict):
            nxt = {}
            padres[-1][k] = nxt
        padres.append(nxt)
    if valor == _fabrica(ruta):
        padres[-1].pop(ruta[-1], None)
        for i in range(len(ruta) - 1, 0, -1):   # los grupos que quedan vacíos se van
            if not padres[i]:
                padres[i - 1].pop(ruta[i - 1], None)
    else:
        padres[-1][ruta[-1]] = valor


def _poner(ruta: tuple[str, ...], valor: Any) -> None:
    asistente.cambiar_personal(lambda personal: _poner_hoja(personal, ruta, valor))
    asistente._recargar_servicio()


def _ajuste(orden: str, ruta: tuple[str, ...], resumen: str, uso: str, validar: Callable[[list[str]], Any],
            describir: Callable[[Any], str] = str, leer: Callable[[], Any] | None = None) -> None:
    """Una acción que cambia un solo ajuste: leer, poner y comprobar son la misma ruta. Un dict se mezcla
    con lo que ya hay (la voz cambia sin perder su velocidad)."""
    lee = leer or (lambda: _leer(ruta))
    accion(id=f"ast.{orden.replace('-', '_')}", area="asistente", orden=orden, resumen=resumen, uso=uso,
           validar=validar, leer=lee, aplicar=lambda v: _poner(ruta, v),
           verificar=lambda v: lee() == v, describir=describir)


# ── Validar ──────────────────────────────────────────────────────────────────────────────

def _nombre(args: list[str]) -> str:
    n = " ".join(" ".join(args).split())
    if not n or len(n) > 24 or re.search(r"[\"'`<>{}\\/\n]", n):
        raise ValueError(idioma.t("El nombre va de 1 a 24 letras, sin comillas ni símbolos."))
    return n


def _voz(args: list[str]) -> dict[str, str]:
    from . import voz
    nombre = args[0] if len(args) == 1 else ""
    if nombre in ("ninguna", "none", "no"):
        return {"motor": "ninguna", "voz": ""}
    if not nombre:
        raise ValueError(idioma.t("Di el nombre de una voz o «ninguna»."))
    if not voz.buscar(nombre):
        if nombre in voz.por_bajar():
            raise ValueError(idioma.t("Esa voz no está bajada: «aunori-asistente voces bajar {voz}».", voz=nombre))
        raise ValueError(idioma.t("No encuentro la voz «{voz}».", voz=nombre))
    ok, motivo = voz.funciona(nombre)
    if not ok:
        raise ValueError(motivo)
    return {"motor": voz.motor_de(nombre), "voz": nombre}


def _velocidad(args: list[str]) -> float:
    try:
        v = round(float(args[0].replace(",", ".")), 2) if len(args) == 1 else 0.0
    except ValueError:
        v = 0.0
    if not 0.5 <= v <= 2:
        raise ValueError(idioma.t("La velocidad va de 0.5 (lenta) a 2 (rápida); 1 es la normal."))
    return v


def _cerebros(args: list[str]) -> list[str]:
    """«claude» lo pone primero; «claude,agy,opencode» da el orden completo."""
    pedidos = [x.strip() for x in ",".join(args).split(",") if x.strip()]
    malos = [x for x in pedidos if x not in cerebros.NOMBRES or x == "simulado"]
    if not pedidos or malos:
        raise ValueError(idioma.t("Las IA son: {lista}.", lista=", ".join(c for c in cerebros.NOMBRES if c != "simulado")))
    actual = [c for c in (_leer(("cerebros",)) or []) if c in cerebros.NOMBRES]
    resto = [c for c in actual + [c for c in cerebros.NOMBRES if c != "simulado"] if c not in pedidos]
    orden: list[str] = []
    for c in pedidos + resto:
        if c not in orden:
            orden.append(c)
    return orden


def _ia(dicho: str) -> str:
    x = {"claude-code": "claude", "claudecode": "claude", "antigravity": "agy", "open-code": "opencode"}.get(dicho.lower(), dicho.lower())
    if x not in cerebros.NOMBRES or x == "simulado":
        raise ValueError(idioma.t("Las IA son: {lista}.", lista=", ".join(c for c in cerebros.NOMBRES if c != "simulado")))
    return x


def _modelo(args: list[str]) -> dict[str, str]:
    """«agy helium»: se busca en la lista de ese programa. «normal», el de fábrica."""
    if len(args) < 2:
        raise ValueError(idioma.t("Di la IA y el modelo: «claude haiku»."))
    ia, dicho = _ia(args[0]), " ".join(args[1:]).strip()
    aj = asistente.ajustes()
    m = _fabrica(("modelos", ia)) or "" if dicho.lower() == "normal" \
        else cerebros.buscar_modelo(ia, dicho, asistente.esfuerzo_de(aj, "sistema", ia))
    return {**(aj.get("modelos") or {}), ia: m}


ESFUERZOS = {"modo": "", "bajo": "low", "low": "low", "medio": "medium", "medium": "medium", "alto": "high", "high": "high",
             "muy-alto": "xhigh", "xhigh": "xhigh", "máximo": "max", "maximo": "max", "max": "max"}


def _esfuerzo(args: list[str]) -> dict[str, str]:
    if len(args) != 2 or args[1].lower() not in ESFUERZOS:
        raise ValueError(idioma.t("Di la IA y el esfuerzo: «bajo», «medio», «alto», «muy-alto», «máximo» o «modo» (el del modo)."))
    return {**(_leer(("esfuerzo_ia",)) or {}), _ia(args[0]): ESFUERZOS[args[1].lower()]}


def _por_ia(vacio: Callable[[], str]) -> Callable[[Any], str]:
    return lambda v: " · ".join(f"{cerebros.nombre(c)}: {x or vacio()}" for c, x in v.items()) if isinstance(v, dict) else str(v)


def _opcion(opciones: dict[str, str], error: str) -> Callable[[list[str]], str]:
    def validar(args: list[str]) -> str:
        if len(args) != 1 or args[0].lower() not in opciones:
            raise ValueError(idioma.t(error))
        return opciones[args[0].lower()]
    return validar


def _oido_motor(args: list[str]) -> str:
    from . import oido, parakeet
    v = args[0].lower() if len(args) == 1 else ""
    if v == "auto":
        return ""
    hay = oido.motores()
    if v == "parakeet":
        if v not in hay:
            raise ValueError(idioma.t("Parakeet no está bajado ({mb} MB): «aunori-asistente oido bajar», o en Ajustes › Asistente.", mb=parakeet.MB))
        return v
    if v == "whisper":
        v = next((m for m in hay if "whisper" in m), "")
        if not v:
            raise ValueError(idioma.t("Whisper no está instalado."))
        return v
    if v in hay:
        return v
    raise ValueError(idioma.t("Di «parakeet», «whisper» o «auto»."))


def _dias(args: list[str]) -> int:
    if len(args) != 1 or not args[0].isdigit() or int(args[0]) > 3650:
        raise ValueError(idioma.t("Di cuántos días se guardan (0 es siempre)."))
    return int(args[0])


def _segundos(args: list[str]) -> int:
    if len(args) != 1 or not args[0].isdigit() or int(args[0]) > 60:
        raise ValueError(idioma.t("Di cuántos segundos, de 0 (no sigue) a 60."))
    return int(args[0])


def _correo(args: list[str]) -> str:
    v = args[0].strip() if len(args) == 1 else ""
    if v.lower() in ("auto", "app", "gmail", "outlook"):
        return v.lower()
    if re.match(r"^https://\S+$", v) and "{texto}" in v:
        return v
    raise ValueError(idioma.t("Di «auto», «app», «gmail», «outlook» o una dirección https con {para}, {asunto} y {texto}."))


def _si_no_texto(v: Any) -> str:
    return idioma.t("sí") if v else idioma.t("no")


# ── Las acciones ─────────────────────────────────────────────────────────────────────────

_ajuste("nombre", ("nombre",), "Nombre del asistente", "<nombre>", _nombre)
_ajuste("voz", ("voz",), "Voz del asistente", "<voz|ninguna>", _voz,
        describir=lambda v: (v.get("voz") or idioma.t("sin voz")) if isinstance(v, dict) else str(v),
        leer=lambda: {"motor": _leer(("voz", "motor")) or "ninguna", "voz": _leer(("voz", "voz")) or ""})
_ajuste("ordenes", ("voz", "ordenes"), "Qué hace el asistente al cumplir una orden", "<tono|voz|nada>",
        _opcion({"tono": "tono", "voz": "voz", "nada": "nada"}, "Di «tono», «voz» o «nada»."),
        describir=lambda v: {"tono": idioma.t("un tono"), "voz": idioma.t("lo dice"), "nada": idioma.t("nada")}.get(str(v or "tono"), str(v)))
_ajuste("escritas", ("voz", "escritas"), "Cómo contesta el asistente lo que le escribes", "<nada|voz>",
        _opcion({"nada": "nada", "voz": "voz"}, "Di «nada» o «voz»."),
        describir=lambda v: idioma.t("también en voz alta") if v == "voz" else idioma.t("solo por escrito"))
_ajuste("velocidad", ("voz", "velocidad"), "Velocidad de la voz del asistente", "<0.5–2>", _velocidad)
_ajuste("cerebros", ("cerebros",), "Qué IA usa el asistente, en orden", "<ia[,ia…]>", _cerebros,
        describir=lambda v: " → ".join(v) if isinstance(v, list) else str(v))
_ajuste("modelo", ("modelos",), "Qué modelo usa cada IA del asistente", "<claude|agy|opencode> <modelo|normal>", _modelo,
        describir=_por_ia(lambda: idioma.t("el suyo")))
_ajuste("esfuerzo", ("esfuerzo_ia",), "Cuánto piensa cada IA del asistente", "<claude|agy|opencode> <bajo|medio|alto|muy-alto|máximo|modo>",
        _esfuerzo, describir=_por_ia(lambda: idioma.t("el del modo")))
_ajuste("oido-motor", ("oido", "motor"), "Con qué programa el asistente reconoce la voz", "<parakeet|whisper|auto>", _oido_motor,
        describir=lambda v: str(v or idioma.t("el que haya")))
_ajuste("oido-modelo", ("oido", "modelo"), "Modelo con que el asistente reconoce la voz", "<base|small>",
        _opcion({"base": "base", "small": "small"}, "El modelo es «base» (más ligero) o «small» (entiende mejor)."))
_ajuste("oido-cargado", ("oido", "cargado"), "Mantener cargado el modelo de voz", "<siempre|al-usar>",
        _opcion({"siempre": "siempre", "al-usar": "al usar", "al_usar": "al usar"},
                "Di «siempre» (responde antes, usa memoria) o «al-usar»."))
_ajuste("oido-aceleracion", ("oido", "aceleracion"), "Con qué reconoce la voz el asistente", "<auto|cpu|cuda|vulkan>",
        _opcion({"auto": "auto", "cpu": "cpu", "cuda": "cuda", "vulkan": "vulkan"}, "Di «auto», «cpu», «cuda» o «vulkan»."))
_ajuste("signos", ("dictado", "signos_hablados"), "Signos hablados al dictar («punto», «coma»)", "<sí|no>", _si_no,
        describir=_si_no_texto)
_ajuste("bitacora", ("bitacora", "activa"), "Bitácora de las conversaciones con el asistente", "<sí|no>", _si_no,
        describir=_si_no_texto)
_ajuste("bitacora-dias", ("bitacora", "dias"), "Días que se guarda la bitácora del asistente", "<0|días>", _dias)
_ajuste("ventana", ("datos", "ventana_activa"), "El asistente ve el título de la ventana activa", "<sí|no>", _si_no,
        describir=_si_no_texto)
_PERMISO = _opcion({"sí": "sí", "si": "sí", "preguntar": "preguntar", "no": "no"}, "Di «sí», «preguntar» o «no».")


def _describir_permiso(v: Any) -> str:
    return {"sí": idioma.t("sí"), "no": idioma.t("no")}.get(str(v), idioma.t("preguntar"))


_ajuste("leer", ("datos", "leer_archivos"), "El asistente lee archivos del lugar", "<sí|preguntar|no>", _PERMISO,
        describir=_describir_permiso)
_ajuste("capturas", ("datos", "capturas"), "El asistente mira la pantalla si se lo pides, y avisa", "<sí|preguntar|no>",
        _PERMISO, describir=_describir_permiso)
_ajuste("juego", ("juego", "activo"), "Modo juego del asistente", "<sí|no>", _si_no, describir=_si_no_texto)
_ajuste("medios", ("oido", "pausar_medios"), "Pausar lo que suena mientras el asistente escucha o habla", "<sí|no>", _si_no,
        describir=_si_no_texto)
_ajuste("interrumpir", ("oido", "interrumpir"), "Callar al asistente hablándole encima", "<sí|sin-bluetooth|no>",
        _opcion({"sí": "sí", "si": "sí", "sin-bluetooth": "sin-bluetooth", "no": "no"}, "Di «sí», «sin-bluetooth» o «no»."),
        describir=lambda v: {"sí": idioma.t("sí"), "no": idioma.t("no")}.get(str(v or "sí"), idioma.t("menos con micrófono Bluetooth")))
_ajuste("en-vivo", ("oido", "en_vivo"), "Mostrar lo que dices mientras lo dices", "<auto|sí|no>",
        _opcion({"auto": "auto", "sí": "sí", "si": "sí", "no": "no"}, "Di «auto», «sí» o «no»."),
        describir=lambda v: {"sí": idioma.t("sí"), "no": idioma.t("no")}.get(str(v or "auto"), idioma.t("si el equipo alcanza")))
_ajuste("senales", ("voz", "senales"), "Sonidos que dicen cuándo escucha el asistente", "<todas|escucha|no>",
        _opcion({"todas": "todas", "escucha": "escucha", "no": "no"}, "Di «todas», «escucha» o «no»."),
        describir=lambda v: {"escucha": idioma.t("solo al empezar a escuchar"), "no": idioma.t("no")}.get(str(v), idioma.t("todas")))
_ajuste("luz", ("luz",), "Luz arriba de la pantalla mientras el asistente trabaja", "<sí|no>", _si_no, describir=_si_no_texto)
_ajuste("cosas", ("datos", "aunori"), "El asistente conoce tu agenda, tareas, notas y lugares", "<sí|no>", _si_no, describir=_si_no_texto)
_ajuste("equipo", ("datos", "equipo"), "El asistente conoce cómo está tu equipo", "<sí|no>", _si_no, describir=_si_no_texto)
_ajuste("encargos", ("encargos", "aplicar"), "Guardar los cambios de un encargo", "<solo|revisar>",
        _opcion({"solo": "solo", "revisar": "revisar"}, "Di «solo» (los guarda al terminar) o «revisar» (los apruebas tú)."),
        describir=lambda v: idioma.t("los reviso antes") if v == "revisar" else idioma.t("al terminar"))
_ajuste("documentos", ("documentos", "formato"), "Formato de los documentos nuevos del asistente", "<word|libre>",
        _opcion({"word": "word", "office": "word", "libre": "libre", "libreoffice": "libre", "opendocument": "libre"}, "Di «word» o «libre»."),
        describir=lambda v: "OpenDocument" if v == "libre" else "Word")
_ajuste("correo", ("correo",), "Dónde prepara los correos el asistente", "<auto|app|gmail|outlook|dirección>", _correo,
        describir=lambda v: {"auto": idioma.t("automático"), "app": idioma.t("la app de correo"), "gmail": "Gmail", "outlook": "Outlook"}.get(str(v), str(v)))
_ajuste("palabra", ("palabra", "activa"), "Despertar al asistente con su nombre", "<sí|no>", _si_no, describir=_si_no_texto)
_ajuste("con-musica", ("palabra", "con_musica"), "Oír el nombre del asistente mientras suena música", "<audifonos|siempre|no>",
        _opcion({"audifonos": "audifonos", "audífonos": "audifonos", "siempre": "siempre", "no": "no"}, "Di «audifonos», «siempre» o «no»."),
        describir=lambda v: {"siempre": idioma.t("siempre"), "no": idioma.t("no")}.get(str(v), idioma.t("con audífonos")))
_ajuste("sensibilidad", ("palabra", "sensibilidad"), "Qué tan parecido debe sonar el nombre del asistente", "<baja|normal|alta>",
        _opcion({"baja": "baja", "normal": "normal", "alta": "alta"}, "Di «baja», «normal» o «alta»."))


def _idiomas(args: list[str]) -> list[str]:
    """«es,en»: el primero es el principal. «auto»: el de Aunori y el inglés."""
    lista = list(dict.fromkeys(x for a in args for x in a.lower().split(",") if x))
    if lista == ["auto"]:
        return []
    hay = {k for k, d in lenguas.sabidos().items() if d}
    if not lista or not set(lista) <= hay:
        raise ValueError(idioma.t("Di los idiomas por su código, el principal primero («es,en»), o «auto». Hay: {lista}.", lista=", ".join(sorted(hay))))
    return lista


def _pausa(args: list[str]) -> float:
    try:
        v = round(float(args[0].replace(",", ".")), 2) if len(args) == 1 else 0.0
    except ValueError:
        v = 0.0
    if not 0.4 <= v <= 3:
        raise ValueError(idioma.t("Di cuántos segundos, de 0.4 a 3."))
    return v


_ajuste("idiomas", ("oido", "idiomas"), "En qué idiomas entiende el asistente", "<código[,código…]|auto>", _idiomas,
        describir=lambda v: ", ".join(lenguas.nombre(x) for x in v) or idioma.t("el de Aunori y el inglés"))
_ajuste("atencion", ("oido", "atencion"), "A qué le hace caso el asistente tras responder", "<normal|nombre|todo>",
        _opcion({x: x for x in atencion.MODOS}, "Di «normal», «nombre» o «todo»."),
        describir=lambda v: {"nombre": idioma.t("solo si dices su nombre"), "todo": idioma.t("a todo lo que oye")}.get(v, idioma.t("a lo que parece para él")))
_ajuste("pausa", ("oido", "pausa"), "Cuánto silencio termina lo que le dices al asistente", "<0.4–3>", _pausa)
_ajuste("seguir", ("oido", "seguir"), "Segundos que el asistente sigue escuchando tras responder", "<0–60>", _segundos)


# Las respuestas de Claude Code en voz alta (13 §10.6): el ajuste y el gancho en ~/.claude/settings.json
# van juntos, y Deshacer regresa los dos.
def _cc_leer() -> dict[str, Any]:
    from . import claude_code
    m = str(_leer(("voz", "claude_code")) or "no")
    return {"modo": m if m in claude_code.MODOS else "no", "gancho": claude_code.gancho_puesto()}


def _cc_validar(args: list[str]) -> dict[str, Any]:
    from . import claude_code, voz
    m = args[0].lower().replace("-", "_") if len(args) == 1 else ""
    if m not in claude_code.MODOS:
        raise ValueError(idioma.t("Di «no», «siempre» o «sin-verla»."))
    if m != "no" and not voz.Voz(asistente.ajustes()).activa():
        raise ValueError(idioma.t("Primero elige una voz: sin voz no hay con qué decirlo."))
    claude_code._leer_settings()   # si settings.json no es un JSON válido, se avisa antes de tocar nada
    return {"modo": m, "gancho": m != "no"}


def _cc_aplicar(v: dict[str, Any]) -> None:
    from . import claude_code
    claude_code.poner_gancho(bool(v.get("gancho")))
    _poner(("voz", "claude_code"), v.get("modo", "no"))


def _cc_describir(v: Any) -> str:
    m = v.get("modo") if isinstance(v, dict) else str(v)
    return {"siempre": idioma.t("siempre"), "sin_verla": idioma.t("cuando no la ves")}.get(str(m), idioma.t("no"))


accion(id="ast.claude_code", area="asistente", orden="claude-code", resumen="Decir en voz alta lo que responde Claude Code",
       uso="<no|siempre|sin-verla>", validar=_cc_validar, leer=_cc_leer, aplicar=_cc_aplicar,
       verificar=lambda v: _cc_leer() == v, describir=_cc_describir)


# ── Encenderlo y apagarlo entero (13 §13.1) ──────────────────────────────────────────────

def al_dia() -> None:
    """Lo que el asistente tiene fuera de su servicio, como corresponda a encendido o apagado: el gancho de Claude Code,
    los encargos a medias y sus teclas (Hyprland las lee de datos.lua)."""
    from . import claude_code, encargos, hypr, modulos
    activo = modulos.activo("asistente")
    quiere = activo and str(_leer(("voz", "claude_code")) or "no") != "no"
    try:
        if claude_code.gancho_puesto() != quiere:
            claude_code.poner_gancho(quiere)
    except (OSError, ValueError):
        pass                                     # su archivo no se puede tocar: el gancho, sin servicio, no dice nada
    if not activo:
        encargos.detener_todos(idioma.t("Se detuvo al apagar el asistente."))
    hypr.generar()


def _val_encendido(args: list[str]) -> bool:
    from . import modulos
    si = _si_no(args)
    if not modulos.puesto("asistente"):
        raise ValueError(idioma.t("El asistente aún no está instalado. Se pone desde su página de Ajustes."))
    return si


def _encendido() -> bool:
    from . import modulos
    return modulos.activo("asistente")


def _encender(si: bool) -> None:
    from . import modulos
    (modulos.encender if si else modulos.apagar)("asistente")


def _quedo(si: bool) -> bool:
    from . import modulos
    return modulos.activo("asistente") == si and modulos.encendido("asistente") == si


accion(id="ast.encendido", area="asistente", orden="encendido", resumen="Asistente", uso="<sí|no>", validar=_val_encendido, leer=_encendido,
       aplicar=_encender, verificar=_quedo, describir=lambda v: idioma.t("encendido") if v else idioma.t("apagado"), persona=True)


def _ocupa() -> int:
    """Lo que bajó (modelos, voces) y lo que aprendió de la voz: lo que libera quitarlo."""
    d = xdg_dir("XDG_DATA_HOME", ".local/share") / "aunori" / "asistente"
    try:
        return int((ejecutar(["du", "-sB1", str(d)], timeout=5).stdout.split() or ["0"])[0]) if d.is_dir() else 0
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return 0


# ── Lo que muestra Ajustes ───────────────────────────────────────────────────────────────

def estado() -> dict[str, Any]:
    from . import modulos, oido, palabra, parakeet, voz
    aj = asistente.ajustes()
    try:
        voces = voz.voces()
    except OSError:
        voces = []
    return {
        "ajustes": aj,
        "apagado": modulos.apagado("asistente"),
        "ocupa": _ocupa(),
        "cerebros": [{"nombre": c, "instalado": cerebros.instalado(c)} for c in cerebros.NOMBRES if c != "simulado"],
        "voces": voces,
        "descargables": voz.por_bajar(voces),
        "oido": oido.motor_disponible((aj.get("oido") or {}).get("motor", "")),
        "oidos": oido.motores(),
        "parakeet_mb": parakeet.MB,
        "idiomas": [{"codigo": k, "nombre": lenguas.nombre(k)} for k, d in lenguas.sabidos().items() if d],
        "mis_idiomas": lenguas.mios(aj),
        "piper": voz.hay_piper(),
        "nombre_aprendido": palabra.aprendido(aj) is not None,
        "palabra_musica": palabra.con_musica(aj, palabra.aprendido(aj) is not None),
    }
