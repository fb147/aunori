# SPDX-License-Identifier: GPL-3.0-or-later
"""Cómo está el equipo (13 §5.10): pantallas, sonido, redes, Bluetooth, energía, avisos y apps abiertas, con
los nombres por los que se pueden pedir. Son datos para la IA, nunca órdenes.

Se lee todo a la vez en cada pregunta; lo que no responde en ESPERA segundos no va. Nunca van los títulos de
las ventanas, las redes de los vecinos ni el lugar del clima."""

from __future__ import annotations

import datetime as dt
import os
import re
import shutil
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable

ESPERA = 0.8
MAX_APPS, MAX_PROCESOS = 12, 6
# «¿por qué está lenta?»: solo entonces se mide qué programa trabaja más, que tarda un poco
LENTA = re.compile(r"\b(?:lent[ao]s?|trabad[ao]s?|traba|procesador|cpu|ram|memoria|consum\w*|calient\w*|caliente|calor|temperatura|ventilador\w*|"
                   r"rendimiento|procesos?|slow|lag\w*|hot|heat|fans?|memory|process\w*|performance|lenta|travad\w*|quente|rallent\w*|caldo|медленн\w*|греется|память)\b", re.I)


def _si(v: Any) -> str:
    return "sí" if v else "no"


def _entre(nombres: list[str]) -> str:
    return ", ".join(f"«{n}»" for n in nombres)


def _pantallas(_: str) -> str:
    from . import dispositivos, equipo
    ps = dispositivos.pantallas()
    partes = []
    for x in ps:
        if x["apagada"]:
            partes.append(f"«{x['nombre']}» apagada")
            continue
        m = x["m"]
        modos = [(int(r[1]) * int(r[2]), int(r[1]), int(r[2]), float(r[3])) for r in (re.match(r"(\d+)x(\d+)@([\d.]+)", y) for y in m.get("availableModes") or []) if r]
        hz = max((y[3] for y in modos if y[1:3] == (m["width"], m["height"])), default=0)
        tope = max(modos, default=(0, 0, 0, 0))
        mas = [f"hasta {round(hz)} Hz"] if hz > m["refreshRate"] + 1 else []
        mas += [f"su máximo es {tope[1]}×{tope[2]}"] if tope[0] > m["width"] * m["height"] else []
        partes.append(f"«{x['nombre']}» {m['width']}×{m['height']} a {round(m['refreshRate'])} Hz{' (' + ', '.join(mas) + ')' if mas else ''}, escala {equipo._pct(m['scale'])}"
                      f" (puede {', '.join(equipo._pct(e).removesuffix(' %') for e in equipo._escalas(m))})"
                      + (f", a la {x['lado']}" if x["lado"] in ("izquierda", "derecha") else f", {x['lado']}" if x["lado"] else "")
                      + (", la que está mirando" if x["foco"] and len(ps) > 1 else ""))
    activas = sum(not x["apagada"] for x in ps)
    return "Pantallas: " + "; ".join(partes) + (f" · modo {equipo._modo()}" if activas and len(ps) > 1 else "") if partes else ""


def _luz(_: str) -> str:
    from . import equipo
    n = equipo._noche()
    from . import brillo as _brillo
    hay = _brillo.todas(leer=False)      # una de escritorio puede no tener
    brillo = (f"brillo {hay[0]['valor']} % · " if len(hay) == 1 else "brillo: " + ", ".join(f"{x['nombre']} {x['valor']} %" for x in hay) + " · ") if hay else ""
    return (f"{brillo}Luz nocturna (cálida): {'encendida' if equipo._luz_nocturna() else 'apagada'}"
            + (f" hasta las {n['apagar'][11:16]}" if n.get("apagar") else "") + f", intensidad {n['intensidad']} %, horario {n['horario']}")


def _sonido(_: str) -> str:
    from . import dispositivos, equipo, sonido
    salidas = dispositivos.sonidos("salida")
    ahora = next((x["nombre"] for x in salidas if x["elegida"]), "")
    otras = [x["nombre"] for x in salidas if not x["elegida"]]
    return (f"Sonido: volumen {sonido._leer_vol()} %" + (", en silencio" if equipo._mudo(sonido.SALIDA) else "")
            + (f"; suena por «{ahora}»" if ahora else "") + (f"; también puede por {_entre(otras)}" if otras else "")
            + f" · micrófono {'silenciado' if equipo._mudo(sonido.ENTRADA) else 'encendido'}")


def _redes(_: str) -> str:
    from . import dispositivos, equipo, preferencias
    from .base import ejecutar
    wifi = equipo._wifi()
    cable = any(l == "ethernet:connected" for l in (ejecutar(["nmcli", "-t", "-f", "TYPE,STATE", "device"], timeout=3).stdout or "").splitlines())
    todas = dispositivos.redes() if wifi else []
    ahora = next((x["nombre"] for x in todas if x["conectada"]), "")
    suyas = [x["nombre"] for x in todas if x["guardada"] and x["cerca"] and not x["conectada"]]
    vpns = preferencias.vpns()
    return (f"Wi-Fi: {'encendido' if wifi else 'apagado'}" + (f", conectado a «{ahora}»" if ahora else ", sin conectar" if wifi else "")
            + (f"; guardadas a la vista: {_entre(suyas)}" if suyas else "") + (" · internet por cable: conectado" if cable else "") + f" · modo avión: {_si(equipo._avion())} · VPN: "
            + (", ".join(f"«{v['nombre']}» {'conectada' if v['activa'] else 'desconectada'}" for v in vpns) or "ninguna"))


_TIPOS_BT = {"audifonos": "audífonos", "raton": "ratón", "telefono": "teléfono", "camara": "cámara"}


def _bluetooth(_: str) -> str:
    from . import dispositivos, equipo
    suyos = [x for x in dispositivos.bluetooth() if x["emparejado"]]
    return f"Bluetooth: {'encendido' if equipo._bt() else 'apagado'} · emparejados: " + ("; ".join(
        f"«{x['nombre']}»" + (f" ({_TIPOS_BT.get(x['tipo'], x['tipo'])})" if x["tipo"] else "") + (" conectado" if x["conectado"] else "")
        + (f", batería {x['bateria']} %" if x["conectado"] and x["bateria"] is not None else "") for x in suyos) or "ninguno")


def _bateria() -> str:
    for d in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        try:
            carga, estado = (d / "capacity").read_text().strip(), (d / "status").read_text().strip()
        except OSError:
            continue
        return f" · batería {carga} %, " + {"Charging": "cargando", "Discharging": "sin conectar", "Full": "llena"}.get(estado, "conectada")
    return ""


def _energia(_: str) -> str:
    from . import equipo
    v = equipo._leer_perfil()
    fijo, real = not v.startswith("auto:"), v.removeprefix("auto:")
    return (f"Energía: perfil {real or 'sin perfiles'}" + (", elegido por la persona" if fijo and real else ", automático" if real else "") + _bateria()
            + f" · No dormir: {('hasta las ' + str(equipo.despierto())) if equipo.despierto() else 'no'}")


def _avisos(_: str) -> str:
    from . import equipo
    nm = equipo._nm()
    return "No molestar: " + ((f"sí, hasta las {nm['hasta'][11:16]}" if nm.get("hasta") else "sí") if nm.get("no_molestar") else "no")


def _apariencia(_: str) -> str:
    from . import apariencia
    a = apariencia.ajustes()["apariencia"]
    return (f"Apariencia: paisaje {a['paisaje']}" + (f", fondo {a['estilo_fondo']}" if a.get("estilo_fondo") else "")
            + f", luz y movimiento {a['efectos']}, modo lite {_si(a.get('lite'))}"
            + (f", transparencia {a['transparencia']} %" if a.get("transparencia") is not None else ""))


def _abiertas(_: str) -> str:
    """Las apps con ventana y cuántas; sus títulos no: pueden decir de más."""
    from . import abrir
    ventanas = [str(c["class"]) for c in abrir._clientes() if c.get("class")]
    apps = abrir.instaladas() if ventanas else []
    nombre = {k: next((a["nombre"] for a in apps if abrir._es_de({"class": k}, a)), k) for k in set(ventanas)}
    cuenta = Counter(nombre[k] for k in ventanas)
    return "Apps abiertas: " + (", ".join(n + (f" ({k} ventanas)" if k > 1 else "") for n, k in cuenta.most_common(MAX_APPS)) or "ninguna")


def _grabando(_: str) -> str:
    from . import captura
    return "Grabando la pantalla ahora mismo" if captura._pid_grabacion() else ""


def _clima(_: str) -> str:
    from . import clima
    u = clima.ultimo()
    if any(u.get(x) is None for x in ("temperatura", "maxima", "minima")):
        return ""
    g = clima.en_grados
    ahora = dt.datetime.now().astimezone()
    moja = next((h for h in u.get("horas") or [] if h["lluvia"] >= 50 and ahora < dt.datetime.fromisoformat(h["hora"]) < ahora + dt.timedelta(hours=12)), None)
    manana = next((d for d in u.get("dias") or [] if d["fecha"] == (ahora + dt.timedelta(days=1)).date().isoformat()), None)
    return (f"Clima: {u['clima']}, {g(u['temperatura'])} {clima.unidad()} (máx. {g(u['maxima'])}, mín. {g(u['minima'])})"
            + (f"; lluvia probable a las {moja['hora'][11:16]} ({moja['lluvia']} %)" if moja else "")
            + (f"; mañana: {manana['cielo']}, de {g(manana['minima'])} a {g(manana['maxima'])}, lluvia {manana['lluvia']} %" if manana else ""))


def _tiempos() -> dict[int, tuple[str, int]]:
    out = {}
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                t = (d / "stat").read_text()
                c = t[t.rindex(")") + 2:].split()
                out[int(d.name)] = (t[t.index("(") + 1:t.rindex(")")], int(c[11]) + int(c[12]))
            except (OSError, ValueError, IndexError):
                continue
    return out


def _carga(frase: str) -> str:
    """Memoria, disco y temperatura; y qué trabaja más, si la pregunta va de eso."""
    mem = dict(re.findall(r"^(\w+):\s+(\d+)", Path("/proc/meminfo").read_text(), re.M))
    total, libre = int(mem["MemTotal"]) / 2**20, int(mem["MemAvailable"]) / 2**20
    d = shutil.disk_usage(Path.home())
    grados = next((round(int((h / "temp1_input").read_text()) / 1000) for h in Path("/sys/class/hwmon").glob("hwmon*")
                   if (h / "name").exists() and (h / "name").read_text().strip() in ("k10temp", "coretemp", "zenpower")), None)
    linea = (f"Memoria: {total - libre:.1f} de {total:.0f} GB en uso · disco: {d.free / 2**30:.0f} GB libres de {d.total / 2**30:.0f}"
             + (f" · procesador a {grados} °C" if grados else ""))
    if not LENTA.search(frase):
        return linea
    antes, t0 = _tiempos(), time.monotonic()
    time.sleep(0.35)
    lapso, hz, trabajo = time.monotonic() - t0, os.sysconf("SC_CLK_TCK"), Counter()
    for pid, (nombre, t) in _tiempos().items():
        if pid in antes:
            trabajo[nombre] += 100 * (t - antes[pid][1]) / hz / lapso
    pesa: Counter[str] = Counter()
    for f in Path("/proc").glob("[0-9]*/statm"):
        try:
            pesa[(f.parent / "comm").read_text().strip()] += int(f.read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE")
        except (OSError, ValueError, IndexError):
            continue
    return (f"{linea} · lo que más trabaja (100 % es un núcleo de {os.cpu_count()}): "
            + (", ".join(f"{n} {v:.0f} %" for n, v in trabajo.most_common(MAX_PROCESOS) if v >= 1) or "nada")
            + " · lo que más memoria usa: " + ", ".join(f"{n} {v / 2**30:.1f} GB" for n, v in pesa.most_common(MAX_PROCESOS)))


# ── Un dato que ya se tiene, al momento y sin IA (13 §6): «¿qué hora es?» ─────────────────

def decir(que: str) -> str:
    """La frase que lo contesta, o «» si no se sabe: entonces contesta la IA."""
    from . import idioma
    try:
        return {"hora": _d_hora, "fecha": _d_fecha, "bateria": _d_bateria, "clima": _d_clima, "cancion": _d_cancion, "red": _d_red,
                "espacio": _d_espacio}[que](idioma)
    except Exception:  # noqa: BLE001 — sin el dato, que lo intente la IA
        return ""


def _d_hora(idioma: Any) -> str:
    from . import preferencias
    ahora = dt.datetime.now()
    if preferencias.seccion("fecha").get("24h", True):
        return idioma.t("Son las {hora}.", hora=ahora.strftime("%H:%M"))
    return idioma.t("Son las {hora}.", hora=f"{ahora.hour % 12 or 12}:{ahora:%M} " + (idioma.t("de la mañana") if ahora.hour < 12 else
                                                                                     idioma.t("de la tarde") if ahora.hour < 20 else idioma.t("de la noche")))


def _d_fecha(idioma: Any) -> str:
    f = idioma.fecha_larga(dt.date.today())
    # dentro de la frase el día va en minúscula, menos en inglés, que siempre lo escribe con mayúscula
    return idioma.t("Hoy es {fecha}.", fecha=f if idioma.activo() == "en" else f[:1].lower() + f[1:])


def _d_bateria(idioma: Any) -> str:
    d = next(iter(sorted(Path("/sys/class/power_supply").glob("BAT*"))), None)
    if d is None:
        return idioma.t("Esta computadora no tiene batería.")
    carga, estado = (d / "capacity").read_text().strip(), (d / "status").read_text().strip()
    return (idioma.t("Queda {n} % de batería, y no está conectada.", n=carga) if estado == "Discharging" else
            idioma.t("La batería está al {n} %, y está conectada.", n=carga))


def _d_clima(idioma: Any) -> str:
    from . import clima
    u = clima.ultimo()
    if not u.get("clima") or (dt.datetime.now().astimezone() - dt.datetime.fromisoformat(u["hora"]).astimezone()).total_seconds() > 3 * 3600:
        return ""
    cielo = {"despejado": idioma.t("Está despejado"), "parcial": idioma.t("Está algo nublado"), "nublado": idioma.t("Está nublado"),
             "niebla": idioma.t("Hay niebla"), "llovizna": idioma.t("Está lloviznando"), "lluvia": idioma.t("Está lloviendo"),
             "nieve": idioma.t("Está nevando"), "tormenta": idioma.t("Hay tormenta")}.get(u.get("cielo") or u["clima"], idioma.t("Está nublado"))
    return idioma.t("{cielo}, con {n} grados. Hoy la máxima es de {max} y la mínima de {min}.", cielo=cielo, n=clima.en_grados(u["temperatura"]), max=clima.en_grados(u["maxima"]), min=clima.en_grados(u["minima"]))


def _d_cancion(idioma: Any) -> str:
    from . import sonando
    suena = sonando.que_suena()
    return idioma.t("Suena {cancion}.", cancion=suena) if suena else ""


def _d_red(idioma: Any) -> str:
    from . import dispositivos
    from .base import ejecutar
    ahora = next((x["nombre"] for x in dispositivos.redes() if x["conectada"]), "")
    if ahora:
        return idioma.t("Estás en la red {red}.", red=ahora)
    hay = (ejecutar(["nmcli", "-t", "-f", "CONNECTIVITY", "general"], timeout=3).stdout or "").strip()
    return idioma.t("Tienes internet por cable.") if hay == "full" else idioma.t("No hay internet.") if hay == "none" else ""


def _d_espacio(idioma: Any) -> str:
    d = shutil.disk_usage(Path.home())
    return idioma.t("Quedan {n} GB libres de {total}.", n=round(d.free / 2**30), total=round(d.total / 2**30))


# (el área que la deja ver en un modo limitado, quién la lee)
PARTES: tuple[tuple[str, Callable[[str], str]], ...] = (
    ("pantalla", _pantallas), ("pantalla", _luz), ("sonido", _sonido), ("red", _redes), ("bt", _bluetooth), ("energia", _energia),
    ("avisos", _avisos), ("apariencia", _apariencia), ("apps", _abiertas), ("captura", _grabando), ("sis", _carga), ("clima", _clima))


def resumen(areas: set[str] | None, frase: str = "") -> list[str]:
    """[«El equipo ahora: …»], o [] si nada respondió. En las pruebas, solo con AUNORI_PRUEBA_EQUIPO=1 (y programas falsos)."""
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1" and os.environ.get("AUNORI_PRUEBA_EQUIPO") != "1":
        return []
    listas: dict[int, str] = {}

    def leer(i: int, f: Callable[[str], str]) -> None:
        try:
            listas[i] = f(frase)
        except Exception:  # noqa: BLE001 — lo que este equipo no tiene, o no respondió, no va
            pass

    hilos = [threading.Thread(target=leer, args=(i, f), daemon=True) for i, (area, f) in enumerate(PARTES) if areas is None or area in areas]
    fin = time.monotonic() + ESPERA
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(max(0.0, fin - time.monotonic()))
    lineas = [t for _, t in sorted(listas.items()) if t]
    return ["El equipo ahora (así se llaman las cosas; úsalas por su nombre):\n" + "\n".join(f"- {t}" for t in lineas)] if lineas else []
