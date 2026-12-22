# SPDX-License-Identifier: GPL-3.0-or-later
"""El diario del reposo contado como lo vivió la persona (08 §5.3 y §5.5).

El diario de root (/var/log/aunori/reposo.jsonl) anota cada paso por separado. Aquí se juntan: un
renglón por cada vez que el equipo durmió, con cuánto, por qué y si volvió bien. También avisa cuando
algo no volvió o cuando una sesión hibernada se perdió.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import time
from pathlib import Path
from typing import Any

from . import idioma
from .base import avisar, escribir_atomico, state_dir

DIARIO = Path("/var/log/aunori/reposo.jsonl")
SIN_HIBERNAR = Path("/run/systemd/sleep.conf.d/95-aunori-nucleo.conf")
SEGUIDO = 90   # s: suspender y, al rato, hibernar es un solo descanso


def dormido_total() -> float:
    """Segundos que el equipo pasó dormido desde que encendió."""
    return time.clock_gettime(time.CLOCK_BOOTTIME) - time.clock_gettime(time.CLOCK_MONOTONIC)


def encendido() -> float:
    return time.time() - time.clock_gettime(time.CLOCK_BOOTTIME)


def nucleo_pendiente() -> bool:
    """¿Se actualizó el núcleo que está corriendo? Hasta reiniciar no se puede hibernar (08 §5.2, regla 10)."""
    return SIN_HIBERNAR.exists() or not Path("/usr/lib/modules", os.uname().release, "vmlinuz").exists()


def _lineas(ruta: Path) -> list[dict[str, Any]]:
    """El final del diario; con años de uso no se lee entero."""
    try:
        with ruta.open("rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 64 * 1024))
            crudo = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    salida = []
    for l in crudo:
        try:
            v = json.loads(l)
            v["_t"] = dt.datetime.fromisoformat(v["hora"]).timestamp()
        except (ValueError, KeyError, TypeError):
            continue
        salida.append(v)
    return salida


def _fallas(l: dict[str, Any], de_fiar: bool) -> list[str]:
    """Qué no volvió, en palabras de la persona. Los renglones viejos (sin el núcleo anotado) daban por
    trabada la GPU por mensajes de antes de dormir: de ellos solo valen el Wi-Fi y Bluetooth."""
    f = []
    gpu = str(l.get("gpu", ""))
    if de_fiar and "trabada" in gpu:
        f.append(idioma.t("la imagen se quedó trabada"))
    elif de_fiar and "sincronización" in gpu:
        f.append(idioma.t("la tarjeta gráfica volvió con errores: si una app se congela, ciérrala y vuelve a abrirla"))
    elif de_fiar and "no ve la GPU" in gpu:
        f.append(idioma.t("la tarjeta gráfica no volvió: reinicia cuando puedas"))
    if str(l.get("wifi", "")).startswith("falla"):
        f.append(idioma.t("el Wi-Fi no respondió"))
    if l.get("bluetooth") == "no volvió":
        f.append(idioma.t("Bluetooth no volvió"))
    return f


def ciclos(n: int = 8, ruta: Path | None = None) -> list[dict[str, Any]]:
    """Las últimas veces que durmió, de la más nueva a la más vieja."""
    todos: list[dict[str, Any]] = []
    c: dict[str, Any] | None = None
    for l in _lineas(ruta or DIARIO):
        ev = l.get("evento")
        if ev == "se duerme":
            sigue = c is not None and c["hasta"] and l["_t"] - c["hasta"] <= SEGUIDO \
                and l.get("tipo") == c["tipo"] == "suspend-then-hibernate" and l.get("fase") == "hibernate" and c["fase"] == "suspend"
            if sigue:
                c.update(fase="hibernate", suspendido=c["hasta"] - c["desde"], hibernado_desde=l["_t"], hasta=None)
                continue
            c = {"desde": l["_t"], "hasta": None, "tipo": l.get("tipo", ""), "fase": l.get("fase", ""), "motivo": l.get("motivo", ""),
                 "antes": l.get("bateria"), "despues": None, "suspendido": 0.0, "hibernado_desde": None, "fallas": [],
                 "nucleo": l.get("nucleo", ""), "revisado": None}
            todos.append(c)
        elif c is None:
            continue
        elif ev == "vuelve":
            c.update(hasta=l["_t"], despues=l.get("bateria"))
        elif ev == "comprobación":
            c.update(fallas=_fallas(l, bool(c["nucleo"])), revisado=l["_t"])
        elif ev == "fallo":
            c["fallas"] = [idioma.t("no pudo dormir y se apagó en orden")]
    arranque = encendido()
    for i, x in enumerate(todos):
        # sin regreso y ya pasó otra cosa después: la sesión guardada se perdió
        x["perdido"] = x["hasta"] is None and (i < len(todos) - 1 or x["desde"] < arranque) and not x["fallas"]
    return todos[-n:][::-1]


def _cuanto(s: float) -> str:
    if s < 60:
        return idioma.t("{n} s", n=max(1, round(s)))
    m = round(s / 60)
    if m < 60:
        return idioma.t("{n} min", n=m)
    return idioma.t("{h} h {m} min", h=m // 60, m=m % 60) if m % 60 else idioma.t("{h} h", h=m // 60)


def _motivo(m: str) -> str:
    if m.startswith("guardián"):
        return idioma.t("la tapa estaba cerrada y algo no lo dejaba dormir")
    return {"tapa cerrada": idioma.t("tapa cerrada"), "batería al 5 %": idioma.t("se acababa la batería"),
            "orden, botón o inactividad": idioma.t("a petición o por inactividad")}.get(m, m)


def contar(c: dict[str, Any]) -> dict[str, Any]:
    """Un descanso listo para mostrar: título, detalle y si hubo algo que atender."""
    hiberna = c["fase"] == "hibernate"
    if c["perdido"]:
        titulo = idioma.t("Hibernó y no pudo volver") if hiberna else idioma.t("Se durmió y no volvió")
    elif c["hasta"] is None:
        titulo = idioma.t("No llegó a dormir") if c["fallas"] else idioma.t("Durmiendo")
    elif hiberna and c["suspendido"]:
        titulo = idioma.t("Suspendido {a} y después hibernado {b}", a=_cuanto(c["suspendido"]), b=_cuanto(c["hasta"] - c["hibernado_desde"]))
    else:
        n = _cuanto(c["hasta"] - c["desde"])
        titulo = idioma.t("Hibernado {n}", n=n) if hiberna else idioma.t("Suspendido {n}", n=n)
    partes = [_motivo(c["motivo"])]
    if c["antes"] is not None:
        partes.append(idioma.t("batería {a} → {b} %", a=c["antes"], b=c["despues"])
                      if c["despues"] is not None and c["despues"] != c["antes"] else idioma.t("batería {a} %", a=c["antes"]))
    if c["perdido"]:
        otro = c["nucleo"] and c["nucleo"] != os.uname().release and c["desde"] < encendido()
        partes.append(idioma.t("encendió con otro núcleo y se empezó de cero") if otro else idioma.t("el equipo encendió de cero"))
    return {"hora": dt.datetime.fromtimestamp(c["desde"]).astimezone().isoformat(timespec="minutes"), "titulo": titulo,
            "detalle": " · ".join(x for x in partes if x), "fallas": c["fallas"], "bien": not c["fallas"] and not c["perdido"],
            "hibernado": hiberna}


def diario(n: int = 8) -> list[dict[str, Any]]:
    return [contar(c) for c in ciclos(n)]


# ── Avisos (los da aunori-sesion) ────────────────────────────────────────────────────────

def _ya_avisado(c: dict[str, Any]) -> bool:
    """Una sola vez por cada descanso, aunque se cierre la sesión y se vuelva a entrar."""
    marca = state_dir() / "reposo-avisado"
    clave = f"{c['desde']:.0f}"
    try:
        if marca.read_text().strip() == clave:
            return True
    except OSError:
        pass
    escribir_atomico(marca, clave + "\n")
    return False


def al_entrar() -> None:
    """Si lo último fue hibernar y el equipo encendió de cero, decirlo: había cosas abiertas."""
    ultimo = ciclos(1)
    if not ultimo or not ultimo[0]["perdido"] or ultimo[0]["fase"] != "hibernate" or time.time() - ultimo[0]["desde"] > 7 * 86400:
        return
    if not _ya_avisado(ultimo[0]):
        c = contar(ultimo[0])
        avisar(idioma.t("La sesión que se hibernó no se pudo recuperar"), c["detalle"], icono="system-suspend-hibernate")


def al_volver(desde: float) -> bool:
    """Después de despertar: avisa si algo no volvió. False mientras root todavía lo comprueba."""
    ultimo = ciclos(1)
    if not ultimo or not ultimo[0]["revisado"] or ultimo[0]["revisado"] < desde:
        return time.time() - desde > 120
    if ultimo[0]["fallas"] and not _ya_avisado(ultimo[0]):
        f = ultimo[0]["fallas"]
        avisar(idioma.t("Al volver, algo no quedó bien"), (f[0][:1].upper() + f[0][1:]) + "".join("; " + x for x in f[1:]) + ".",
               urgencia="critical", icono="dialog-warning")
    return True
