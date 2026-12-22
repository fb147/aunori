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
import os
import signal
import sys
import time
from pathlib import Path
from typing import Any

from . import acciones, apariencia, datos, idioma
from .base import ejecutar, escribir_json, runtime_dir, state_dir

PASO_MIN = 15
HORA_CAMBIO = 4


def estado_sesion(momento: dt.datetime) -> dict[str, Any]:
    if momento.minute < PASO_MIN:
        try:
            from . import respaldo
            respaldo.revisar_atraso()   # 08 §9: aviso si un respaldo programado lleva 7 días sin hacerse
        except Exception:  # noqa: BLE001
            pass
    ap = apariencia.ajustes()["apariencia"]
    g = apariencia._tema("generar_paletas")
    from . import clima
    u = clima.ubicacion() or {}
    sol = g.altura_sol(momento, u.get("lat"), u.get("lon"))
    crep, noche = g.fases(sol)
    fase = "noche" if noche > 0.95 else ("dia" if noche < 0.05 and crep < 0.05 else
                                          ("amanecer" if momento.hour < 12 else "atardecer"))
    return {"version": 1, "hora": momento.isoformat(timespec="minutes"), "sol": round(sol, 1),
            "fase": fase, "crepusculo": round(crep, 3), "noche": round(noche, 3),
            "paisaje": ap["paisaje"], "variante": ap["variante"],
            "clima": clima.ultimo().get("clima", "") if u else "", "temperatura": clima.ultimo().get("temperatura") if u else None,
            "temporada": clima.temporada(momento, u.get("lat"))}


def _dia_del_paisaje() -> str:
    try:
        return (state_dir() / "paisaje-dia").read_text().strip()
    except OSError:
        return ""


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
    """Devuelve el paisaje nuevo si tocaba cambiar, o "" si no."""
    ap = apariencia.ajustes()["apariencia"]
    hoy = (momento - dt.timedelta(hours=HORA_CAMBIO)).date().isoformat()   # el «día» empieza a las 4:00
    if _dia_del_paisaje() == hoy:
        return ""
    (state_dir()).mkdir(parents=True, exist_ok=True)
    primera_vez = _dia_del_paisaje() == ""
    (state_dir() / "paisaje-dia").write_text(hoy + "\n")
    try:   # una vez al día: lo borrado hace más de 30 días se va de la papelera (06 §6.3)
        from . import entornos
        entornos.purgar_papelera()
    except Exception:  # noqa: BLE001
        pass
    if primera_vez or not ap.get("diario", True):
        return ""
    vuelta = [p for p in ap.get("vuelta") or apariencia.PAISAJES if p in apariencia.PAISAJES] or ["tierra"]
    actual = ap["paisaje"]
    siguiente = vuelta[(vuelta.index(actual) + 1) % len(vuelta)] if actual in vuelta else vuelta[0]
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
    puesto = Path("/var/lib/aunori/entrada/fondo.png").exists()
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


def _con_cargador() -> bool:
    for f in Path("/sys/class/power_supply").glob("*/online"):
        try:
            if f.read_text().strip() == "1":
                return True
        except OSError:
            pass
    return False


def arranque() -> str:
    """El arranque y el apagado (Plymouth) con los colores del día (04 §6.1), por aunori-raiz. Solo si
    cambiaron y con el cargador puesto: rehacer el initramfs tarda; sin cargador, se intenta la hora
    siguiente. Sin aunori-raiz instalado no hace nada."""
    from .base import AUNORI_RAIZ, llamar_raiz, state_dir
    if not AUNORI_RAIZ.exists() or not Path("/usr/share/plymouth/themes/aunori/aunori.script").exists():
        return ""
    ap = apariencia.ajustes()["apariencia"]
    g = apariencia._tema("generar_paletas")
    p = g.paleta_dia(ap["paisaje"], ap["variante"], g.fuente())
    claves = ("fondo", "encabezado", "acento", "acento2", "enlace", "texto_fuerte", "texto_secundario",
              "vidrio", "error", "borde_vidrio", "brillo_fin")
    lista = [str(p.get(k) or p["fondo"]).lower() for k in claves]
    colores = ",".join(lista)
    marca = state_dir() / "arranque-colores"
    try:
        if marca.read_text().strip() == colores:
            return ""
    except OSError:
        pass
    if not _con_cargador():
        return ""
    r = llamar_raiz("arranque-colores", ",".join(lista[:6]), ",".join(lista[6:]))   # cada argumento ≤ 64
    if r.ok:
        marca.write_text(colores + "\n")
    return r.mensaje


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
    if cada_hora:
        try:
            entrada(momento)
        except Exception:  # noqa: BLE001 — la pantalla de entrada no detiene la sesión
            pass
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
        from . import preferencias
        actual = preferencias.predeterminada("archivos")
        dolphin = any(Path(d, "applications", "org.kde.dolphin.desktop").exists()
                      for d in ("/usr/share", os.path.expanduser("~/.local/share")))
        if dolphin and (not actual or actual.startswith("kitty")):
            ejecutar(["xdg-mime", "default", "org.kde.dolphin.desktop", "inode/directory"], timeout=5)
            print("carpetas: de nuevo en Dolphin (kitty se había quedado con ellas).", flush=True)
    except Exception as ex:  # noqa: BLE001
        print(f"carpetas: {ex}", file=sys.stderr, flush=True)


def _asegurar_cache() -> None:
    """Regenera paletas e íconos si falta ~/.cache/aunori/{paletas,iconos}."""
    from .base import cache_dir
    c = cache_dir()
    pal_ok = (c / "paletas").is_dir() and any((c / "paletas").glob("*.json"))
    ico_ok = (c / "iconos").is_dir() and any((c / "iconos").iterdir())
    if pal_ok and ico_ok:
        return
    if not pal_ok:
        apariencia._tema("generar_paletas").tablas(c / "paletas")
    if not ico_ok:
        apariencia._tema("generar_iconos").generar(c / "iconos")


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
    _carpetas_en_dolphin()
    try:
        from . import preferencias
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
                if not jugando:
                    try:   # los cuadros del bloqueo que respira, listos antes de bloquear
                        from . import bloqueo
                        bloqueo.preparar_respira()
                    except Exception as ex:  # noqa: BLE001
                        print(f"bloqueo: {ex}", file=sys.stderr, flush=True)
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
        # duerme hasta el siguiente cuarto, en tramos de 10 s para el árbitro y para notar saltos del reloj
        falta = (siguiente_paso(dt.datetime.now().astimezone()) - dt.datetime.now().astimezone()).total_seconds()
        time.sleep(max(1.0, min(10.0, falta + 0.5)))
