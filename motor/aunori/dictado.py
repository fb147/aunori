# SPDX-License-Identifier: GPL-3.0-or-later
"""Dictado (13 §10.3): lo que se dice se escribe en la ventana donde empezó, con `wtype`.

- Entiende «punto», «coma», «dos puntos», «punto y coma», «abre/cierra signo de pregunta»,
  «nueva línea», «nuevo párrafo» y «borra la última frase».
- En terminales nunca manda Enter: «nueva línea» se ignora.
- Si el foco cambió de ventana, no escribe: se pausa y lo dice.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from typing import Any

TERMINALES = ["kitty", "foot", "footclient", "alacritty", "wezterm", "org.wezfurlong.wezterm", "konsole",
              "org.kde.konsole", "gnome-terminal", "org.gnome.terminal", "org.gnome.ptyxis", "xterm", "ghostty",
              "com.mitchellh.ghostty", "tilix", "terminator", "st", "urxvt", "warp", "dev.warp.warp"]

# (expresión sobre el texto en minúsculas, lo que se escribe). El orden importa: lo largo primero.
_SIGNOS = [
    (r"\bpunto y coma\b", ";"), (r"\bpunto y aparte\b", ".\n"), (r"\bpunto y seguido\b", "."),
    (r"\bpuntos suspensivos\b", "…"), (r"\bdos puntos\b", ":"),
    (r"\babre signo de (?:pregunta|interrogaci[oó]n)\b", "¿"), (r"\bcierra signo de (?:pregunta|interrogaci[oó]n)\b", "?"),
    (r"\babre signo de exclamaci[oó]n\b", "¡"), (r"\bcierra signo de exclamaci[oó]n\b", "!"),
    (r"\babre par[eé]ntesis\b", "("), (r"\bcierra par[eé]ntesis\b", ")"),
    (r"\babre comillas\b", "«"), (r"\bcierra comillas\b", "»"),
    (r"\bnuevo p[aá]rrafo\b", "\n\n"), (r"\bnueva l[ií]nea\b", "\n"),
    (r"\bpunto\b", "."), (r"\bcoma\b", ","),
]
_BORRAR = re.compile(r"^\W*borra(?:r)?\s+(?:la\s+)?[uú]ltima\s+frase\W*$", re.I)


def es_terminal(clase: str, lista: list[str] | None = None) -> bool:
    c = (clase or "").lower()
    return any(c == t.lower() or c.endswith("." + t.lower()) for t in (lista or TERMINALES))


def procesar(texto: str, terminal: bool, signos: bool = True) -> list[tuple[str, str]]:
    """El texto dictado → pasos: ("texto", s), ("enter", ""), o ("borrar", "") para la última frase.
    Con «signos» apagado, «punto», «coma» y demás se escriben como palabras (13 §13, dictado.signos_hablados)."""
    if _BORRAR.match(texto.strip()):
        return [("borrar", "")]
    t = texto.strip()
    for patron, signo in (_SIGNOS if signos else []):
        # [ \t] y no \s: un salto de línea ya puesto no se come
        t = re.sub(r"[ \t]*[,.]?[ \t]*" + patron + r"[ \t]*[,.]?", signo if "\n" in signo else signo + " ", t, flags=re.I)
    t = re.sub(r"[ \t]+([,.;:?!»)…])", r"\1", t)
    t = re.sub(r"([?!….])\.", r"\1", t)          # «¿vienes? punto» no deja «?.»
    t = re.sub(r"([¿¡«(])[ \t]+", r"\1", t)
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n[ \t]+", "\n", t)
    t = re.sub(r"[ \t]{2,}", " ", t).strip(" \t")
    pasos: list[tuple[str, str]] = []
    for i, trozo in enumerate(t.split("\n")):
        if i > 0 and not terminal:
            pasos.append(("enter", ""))
        if trozo:
            pasos.append(("texto", trozo))
    return pasos


def ventana_activa() -> dict[str, Any]:
    try:
        r = subprocess.run(["hyprctl", "activewindow", "-j"], capture_output=True, text=True, timeout=2)
        return json.loads(r.stdout or "{}") or {}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {}


def es_juego(ventana: dict[str, Any]) -> bool:
    """¿La ventana es un juego? (la misma regla que la barra; 13 §7.5)."""
    from . import juegos
    try:
        return juegos.de_ventana(str(ventana.get("class", "")), str(ventana.get("title", ""))) is not None
    except (OSError, ValueError):
        return False


class Escritor:
    """Escribe en una ventana. Recuerda lo último escrito para «borra la última frase»."""

    def __init__(self, ventana: dict[str, Any], terminales: list[str] | None = None, signos: bool = True):
        self.signos = signos
        self.direccion = ventana.get("address", "")
        self.clase = ventana.get("class", "")
        self.terminal = es_terminal(self.clase, terminales)
        self.juego = es_juego(ventana)
        self.ultimo = ""

    def escribir(self, texto: str) -> tuple[bool, str]:
        """Escribe el texto dictado. Devuelve (escribió, motivo si no)."""
        from . import idioma
        if self.juego:                              # 13 §7.5: nunca se toca la entrada de un juego
            return False, idioma.t("El dictado no escribe en un juego.")
        if os.environ.get("AUNORI_SIN_SISTEMA") == "1":
            return False, "sin sistema"
        if not shutil.which("wtype"):
            return False, idioma.t("Falta {herramienta} en el equipo.", herramienta="wtype")
        if ventana_activa().get("address", "") != self.direccion:
            return False, idioma.t("Cambió la ventana: el dictado se pausó.")
        pasos = procesar(texto, self.terminal, self.signos)
        escrito = ""
        for tipo, valor in pasos:
            if tipo == "borrar":
                if self.ultimo:
                    subprocess.run(["wtype"] + ["-k", "BackSpace"] * len(self.ultimo), timeout=10)
                    self.ultimo = ""
                return True, ""
            if tipo == "enter":
                subprocess.run(["wtype", "-k", "Return"], timeout=5)
                escrito += "\n"
            else:
                sep = " " if (escrito or self.ultimo) and not escrito.endswith("\n") and not valor[:1] in ",.;:?!»)…" else ""
                subprocess.run(["wtype", "--", sep + valor], timeout=20)
                escrito += sep + valor
        self.ultimo = escrito
        return True, ""
