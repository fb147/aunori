# SPDX-License-Identifier: GPL-3.0-or-later
"""aunori-sesion mínimo (07 §7): reloj, color por hora y archivos de estado.

- Cada 15 min, alineado al reloj (:00, :15, :30, :45): kitty toma los colores de esa hora
  (03 §3.2.2) y se escribe $XDG_RUNTIME_DIR/aunori/sesion.json (hora, sol, fase, paisaje).
- A las 4:00 (o al primer paso después, si el equipo dormía), con «cada día» encendido,
  pasa al siguiente paisaje de la vuelta (03 §3.2.1) con la acción apa.paisaje, y vacía de la
  papelera lo que Aunori borró hace más de 30 días (06 §6.3).
- Entre pasos duerme. Si el reloj salta (suspender, hibernar, cambio de hora), se pone al día.
"""

from __future__ import annotations

import datetime as dt
import json
import signal
import sys
import time
from pathlib import Path
from typing import Any

from . import acciones, apariencia, datos, idioma
from .base import ejecutar, escribir_json, runtime_dir, state_dir

PASO_MIN = 15
HORA_CAMBIO = 4
FONDO_ENTRADA = Path("/var/lib/aunori/entrada/fondo.png")


def estado_sesion(momento: dt.datetime) -> dict[str, Any]:
    ap = apariencia.ajustes()["apariencia"]
    g = apariencia._tema("generar_paletas")
    from . import clima
    u = clima.ubicacion() or {}
    dato = clima.ultimo() if u else {}
    sol = g.altura_sol(momento, u.get("lat"), u.get("lon"))
    crep, noche = g.fases(sol)
    fase = "noche" if noche > 0.95 else ("dia" if noche < 0.05 and crep < 0.05 else
                                          ("amanecer" if momento.hour < 12 else "atardecer"))
    return {"version": 1, "hora": momento.isoformat(timespec="minutes"), "sol": round(sol, 1),
            "fase": fase, "crepusculo": round(crep, 3), "noche": round(noche, 3),
            "paisaje": ap["paisaje"], "variante": ap["variante"],
            "clima": dato.get("clima", ""), "cielo": dato.get("cielo", ""), "temperatura": dato.get("temperatura"),
            "temporada": clima.temporada(momento, u.get("lat"))}


def _marca_ritmo() -> str:
    try:
        return (state_dir() / "ritmo-marca").read_text().strip()
    except OSError:
        return ""


def cambio_ritmo(momento: dt.datetime) -> str:
    """Aplica el ciclo del día o rotación por hora si tocaba cambiar; devuelve etiqueta o ""."""
    a = apariencia.ajustes()
    ap = a["apariencia"]
    obj = apariencia.objetivo_ritmo(ap, momento)
    if not obj:
        return ""
    pais, est, marca, etiqueta = obj
    if _marca_ritmo() == marca:
        return ""
    state_dir().mkdir(parents=True, exist_ok=True)
    (state_dir() / "ritmo-marca").write_text(marca + "\n")
    cambio = False
    if ap.get("paisaje") != pais:
        ap["paisaje"] = pais
        cambio = True
    if ap.get("estilo_fondo") != "imagen" and ap.get("estilo_fondo", "seda") != est:
        ap["estilo_fondo"] = est
        cambio = True
    if not cambio:
        return ""
    datos.guardar("ajustes", a)
    apariencia.aplicar_colores(ap, momento=momento)
    return etiqueta


def cambio_diario(momento: dt.datetime) -> str:
    """Devuelve el paisaje nuevo si tocaba cambiar, o "" si no. Avanza un paso por cada día que pasó, también
    con el equipo apagado: así el arranque, que lo saca de una tabla con el reloj, acierta el del día."""
    ap = apariencia.ajustes()["apariencia"]
    hoy, antes = apariencia.dias(momento, HORA_CAMBIO), apariencia.dia_del_paisaje()
    if antes == hoy:
        return ""
    apariencia.anotar_dia_del_paisaje(hoy)
    try:   # una vez al día: lo borrado hace más de 30 días se va de la papelera (06 §6.3)
        from . import entornos
        entornos.purgar_papelera()
    except Exception:  # noqa: BLE001
        pass
    if antes is None or not ap.get("diario", True):
        return ""
    vuelta = apariencia.vuelta(ap)
    actual = ap["paisaje"]
    pasos = max(1, hoy - antes)      # el reloj hacia atrás (un viaje) cuenta como un día
    siguiente = vuelta[(vuelta.index(actual) + pasos) % len(vuelta)] if actual in vuelta else vuelta[(pasos - 1) % len(vuelta)]
    if siguiente == actual:
        return ""
    r = acciones.ejecutar(acciones.CATALOGO["apa.paisaje"], [siguiente], origen="sesion")
    return siguiente if r.ok else ""


def entrada(momento: dt.datetime) -> str:
    """El fondo de ahora y los colores del día a la pantalla de entrada (04 §6.2), por aunori-raiz.
    Una vez por hora y solo si el fondo cambió; sin aunori-raiz instalado no hace nada."""
    from .base import AUNORI_RAIZ, cache_dir, llamar_raiz, state_dir
    fondo = cache_dir() / "fondo-actual.png"
    marca = state_dir() / "entrada-enviada"
    if not AUNORI_RAIZ.exists() or not fondo.exists():
        return ""
    # también si la entrada no lo tiene
    puesto = FONDO_ENTRADA.exists()
    if puesto and marca.exists() and marca.stat().st_mtime >= fondo.stat().st_mtime:
        return ""
    ap = apariencia.ajustes()["apariencia"]
    g = apariencia._tema("generar_paletas")
    p = g.paleta_dia(ap["paisaje"], ap["variante"], g.fuente())
    colores = ",".join(p[k].lower() for k in ("fondo", "vidrio", "acento", "acento2", "texto_fuerte", "texto_secundario", "error", "aviso"))
    r = llamar_raiz("entrada-fondo", colores, entrada=fondo.read_bytes())
    if r.ok:
        marca.touch()
    return r.mensaje


def arranque() -> str:
    """El arranque y el apagado (Plymouth) al día con la apariencia (04 §6.1)."""
    from . import arranque as _arranque
    return _arranque.paso()


def juego_abierto() -> bool:
    """¿Hay un juego abierto? Lo anota el árbitro en energia.json cada 10 s (08 §3.2)."""
    try:
        return bool(json.loads((runtime_dir() / "energia.json").read_text(encoding="utf-8")).get("juego"))
    except (OSError, ValueError, AttributeError):
        return False


def paso(momento: dt.datetime, *, jugando: bool = False, al_dia: bool = False) -> dict[str, Any]:
    """El paso de cada cuarto de hora. Jugando, solo lo ligero (la hora y el sol para el shell): el
    clima, los colores, la pantalla de entrada y la de arranque esperan a que se cierre el juego, y
    entonces se ponen al día (al_dia hace lo de cada hora aunque no sea su cuarto) (08 §3.2)."""
    from . import clima
    if jugando:
        e = estado_sesion(momento)
        escribir_json(runtime_dir() / "sesion.json", e)
        return e
    cada_hora = momento.minute < PASO_MIN or al_dia
    if cada_hora or not clima.ultimo():   # el clima, una vez por hora
        try:
            clima.actualizar()
        except Exception:  # noqa: BLE001 — sin clima el fondo sigue la hora
            pass
    tramo = cambio_ritmo(momento)
    ap = apariencia.ajustes()["apariencia"]
    nuevo = "" if ap.get("ritmo", "manual") != "manual" else cambio_diario(momento)
    if cada_hora or not FONDO_ENTRADA.exists():   # recién instalada, la entrada no espera una hora por su paisaje
        try:
            entrada(momento)
        except Exception:  # noqa: BLE001 — la pantalla de entrada no detiene la sesión
            pass
    if cada_hora:
        try:
            arranque()
        except Exception:  # noqa: BLE001 — el arranque tampoco
            pass
    ap = apariencia.ajustes()["apariencia"]
    if not nuevo and not tramo:   # apa.paisaje o cambio_ritmo ya regeneraron todo
        apariencia.aplicar_colores(ap, solo_kitty=True, momento=momento)
    e = estado_sesion(momento)
    if tramo:
        e["aviso"] = idioma.t("{tramo}: {paisaje}", tramo=idioma.t(tramo), paisaje=idioma.t(apariencia.NOMBRES.get(ap["paisaje"], ap["paisaje"])))
    elif nuevo:
        e["aviso"] = idioma.t("Hoy: {paisaje}", paisaje=idioma.t(apariencia.NOMBRES[nuevo]))
    escribir_json(runtime_dir() / "sesion.json", e)
    return e


def siguiente_paso(ahora: dt.datetime) -> dt.datetime:
    base = ahora.replace(second=0, microsecond=0)
    return base + dt.timedelta(minutes=PASO_MIN - base.minute % PASO_MIN)


def _carpetas_en_dolphin() -> None:
    """Las carpetas se abren en el administrador de archivos. Al instalar kitty, este
    se registra para «inode/directory» (kitty-open.desktop) y las carpetas terminan en una terminal:
    si eso pasó y está Dolphin, se corrige en cada entrada. Una elección propia que no sea kitty se respeta."""
    try:
        from . import accesos, preferencias
        actual = preferencias.predeterminada("archivos")
        if accesos.buscar("org.kde.dolphin.desktop") and (not actual or actual.startswith("kitty")):
            ejecutar(["xdg-mime", "default", "org.kde.dolphin.desktop", "inode/directory"], timeout=5)
            print("carpetas: de nuevo en Dolphin (kitty se había quedado con ellas).", flush=True)
    except Exception as ex:  # noqa: BLE001
        print(f"carpetas: {ex}", file=sys.stderr, flush=True)


def _asegurar_cache() -> None:
    """Las paletas y los íconos de ~/.cache/aunori salen del repositorio: se rehacen si faltan o si allá cambió algo
    (una actualización trae íconos nuevos, y sin esto se verían como huecos)."""
    from .base import cache_dir, ruta_repo
    c, tema = cache_dir(), ruta_repo() / "tema"
    colores = [tema / "paletas" / "fuente.json", tema / "generar_paletas.py"]
    for nombre, fuentes, hacer in (
            ("paletas", colores, lambda d: apariencia._tema("generar_paletas").tablas(d)),
            ("iconos", [*colores, tema / "generar_iconos.py", *sorted((ruta_repo() / "shell" / "iconos").glob("*.svg"))],
             lambda d: apariencia._tema("generar_iconos").generar(d))):
        firma = " ".join(f"{f.name}:{f.stat().st_mtime_ns}" for f in fuentes)
        marca = c / f".{nombre}-de"
        if (c / nombre).is_dir() and any((c / nombre).iterdir()) and marca.exists() and marca.read_text(encoding="utf-8") == firma:
            continue
        hacer(c / nombre)
        marca.write_text(firma, encoding="utf-8")
    if not (c / "hyprlock.conf").exists():       # el respaldo del bloqueo (08 §5.6)
        from . import preferencias
        preferencias._actualizar_hyprlock()


def main() -> int:
    try:
        _asegurar_cache()
    except Exception as ex:  # noqa: BLE001
        print(f"caché: {ex}", file=sys.stderr, flush=True)
    avisos = datos.reparar("ajustes")
    if avisos == "restaurado":
        print("ajustes.json estaba dañado: se usó la última copia buena.", flush=True)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print("aunori-sesion: en marcha.", flush=True)
    try:
        if n := len(datos.limpiar()):
            print(f"limpieza: {n} archivo(s) que ya no servían", flush=True)
    except OSError as ex:
        print(f"limpieza: {ex}", file=sys.stderr, flush=True)
    from . import camara
    camara.en_segundo_plano()   # quién tiene abierta la cámara, para la barra (05 §2.3)
    _carpetas_en_dolphin()
    try:
        from . import preferencias
        if h := preferencias.segun_region():
            print(f"región: {h}", flush=True)
        for h in preferencias.sensatas():   # PDF, imágenes, texto… sin elegir: una app adecuada
            print(f"apps: {h}", flush=True)
    except Exception as ex:  # noqa: BLE001
        print(f"apps: {ex}", file=sys.stderr, flush=True)
    try:
        from . import entornos
        entornos.lugares_sincronizar()   # las carpetas de los entornos en Lugares
    except Exception as ex:  # noqa: BLE001
        print(f"lugares: {ex}", file=sys.stderr, flush=True)
    try:
        from . import entornos
        n = entornos.migrar_contextos()   # CONTEXTO.md de antes → «CONTEXTO <nombre>.md» (13 §8.1)
        if n:
            print(f"contexto: {n} renombrado(s)", flush=True)
    except Exception as ex:  # noqa: BLE001
        print(f"contexto: {ex}", file=sys.stderr, flush=True)
    from . import reposo
    try:
        reposo.al_entrar()
    except Exception as ex:  # noqa: BLE001
        print(f"reposo: {ex}", file=sys.stderr, flush=True)
    try:
        from . import respaldo
        respaldo.sin_temporizador()
    except Exception as ex:  # noqa: BLE001
        print(f"respaldo: {ex}", file=sys.stderr, flush=True)
    dormido, volvio = reposo.dormido_total(), 0.0
    ultimo = None
    sol = None
    rec_minuto = None
    pendiente = False   # un paso que se hizo jugando: lo pesado queda para cuando se cierre el juego
    while True:
        ahora = dt.datetime.now().astimezone()
        cuarto = siguiente_paso(ahora) - dt.timedelta(minutes=PASO_MIN)
        jugando = juego_abierto()
        if cuarto != ultimo or (pendiente and not jugando):
            try:
                e = paso(ahora, jugando=jugando, al_dia=pendiente and not jugando)
                sol = e.get("sol")
                pendiente = jugando
                print(f"{e['hora'][11:16]} sol {e['sol']}° · {e['fase']} · {e['paisaje']}", flush=True)
            except Exception as ex:  # noqa: BLE001 — un paso fallido no tumba la sesión
                print(f"paso fallido: {ex}", file=sys.stderr, flush=True)
            ultimo = cuarto
        # el árbitro de energía, cada 10 s (08 §3.2)
        try:
            from . import arbitro
            arbitro.paso()
            from . import equipo
            equipo.luz_paso(sol)   # luz nocturna: su horario y su «apagar en…»
            equipo.nm_paso()       # No molestar: su horario
        except Exception as ex:  # noqa: BLE001
            print(f"árbitro: {ex}", file=sys.stderr, flush=True)
        # si acaba de despertar, avisa de lo que no volvió en cuanto root termina de comprobarlo (08 §5.5)
        if reposo.dormido_total() - dormido > 3:
            dormido, volvio = reposo.dormido_total(), time.time() - 15
        if volvio:
            try:
                volvio = 0.0 if reposo.al_volver(volvio) else volvio
            except Exception as ex:  # noqa: BLE001
                volvio = 0.0
                print(f"reposo: {ex}", file=sys.stderr, flush=True)
        # los recordatorios, una vez por minuto
        minuto = dt.datetime.now().replace(second=0, microsecond=0)
        if minuto != rec_minuto:
            rec_minuto = minuto
            try:
                from . import recordatorios
                for k in recordatorios.paso(dt.datetime.now()):
                    print(f"recordatorio: {k}", flush=True)
            except Exception as ex:  # noqa: BLE001
                print(f"recordatorios: {ex}", file=sys.stderr, flush=True)
            try:
                from . import respaldo
                if respaldo.al_paso(jugando):   # la copia programada, en cuanto toca y se puede (08 §9)
                    print("respaldo: empieza el programado", flush=True)
            except Exception as ex:  # noqa: BLE001
                print(f"respaldo: {ex}", file=sys.stderr, flush=True)
        # duerme hasta el siguiente cuarto, en tramos de 10 s para el árbitro y para notar saltos del reloj
        falta = (siguiente_paso(dt.datetime.now().astimezone()) - dt.datetime.now().astimezone()).total_seconds()
        time.sleep(max(1.0, min(10.0, falta + 0.5)))
