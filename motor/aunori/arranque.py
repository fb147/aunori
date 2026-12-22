# SPDX-License-Identifier: GPL-3.0-or-later
"""La pantalla de arranque y de apagado (Plymouth) sigue a la sesión (04 §6.1).

El tema viaja dentro del initramfs, y rehacerlo cuesta casi un minuto. Por eso no se manda «el color de
ahora», sino todo lo que puede tocar: las paletas y la tabla del ritmo (cuál a cada hora de cada día). Con
eso el propio arranque elige la suya con el reloj (sistema/arranque/momento), y el initramfs solo se rehace
cuando la persona cambia algo: el paisaje, la variante, la imagen, el ritmo, el idioma o el teclado.

La verdad está en un solo sitio, el config.json del tema instalado; aquí se compara con lo que debería decir.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

from . import apariencia, idioma
from .base import AUNORI_RAIZ, con_corriente, llamar_raiz, state_dir

TEMA = Path("/usr/share/plymouth/themes/aunori")
GENERADOR = Path("/usr/lib/aunori/plymouth/generar.py")   # copia de root (módulo «raiz»): sin ella, aunori-raiz es de antes
# los deja aunori-raiz si un initramfs no se pudo rehacer o se cortó a la mitad
PENDIENTES = tuple(Path("/var/lib/aunori") / n for n in ("arranque-pendiente", "arranque-pendiente-haciendo"))
HORA_CAMBIO = 4                                           # el día de los paisajes empieza a las 4:00 (03 §3.2.1)
# los once colores del tema, en el orden del generador (sistema/plymouth/aunori/generar.py, CLAVES)
CLAVES = ("fondo", "encabezado", "acento", "acento2", "enlace", "texto_fuerte", "texto_secundario",
          "vidrio", "error", "borde_vidrio", "brillo_fin")


def horario(ap: dict[str, Any], momento: dt.datetime) -> dict[str, Any]:
    """{inicio, base, filas}: qué paisaje toca a cada hora. Cada fila es un día y se repiten en orden."""
    fijo = apariencia._paisaje_efectivo(ap)
    if fijo == "imagen":                       # los colores salen de la imagen: siempre los mismos
        return {"inicio": 0, "base": 0, "filas": [["imagen"] * 24]}
    ritmo = ap.get("ritmo", "manual")
    if ritmo in ("dia", "hora"):
        dias = 4 if ritmo == "hora" else 1     # «cada hora» se corre un paisaje cada día: se repite a los cuatro
        cero = dt.datetime(1970, 1, 1)
        filas = [[apariencia.objetivo_ritmo({"ritmo": ritmo}, cero + dt.timedelta(days=d, hours=h))[0] for h in range(24)]
                 for d in range(dias)]
        return {"inicio": 0, "base": 0, "filas": filas}
    if ap.get("diario", True):
        vuelta = apariencia.vuelta(ap)
        if len(vuelta) > 1:
            dia = apariencia.dia_del_paisaje() or apariencia.dias(momento, HORA_CAMBIO)
            # el paisaje de «dia» es el actual; si no está en la vuelta, mañana toca el primero
            base = dia - vuelta.index(fijo) if fijo in vuelta else dia + 1
            return {"inicio": HORA_CAMBIO, "base": base % len(vuelta), "filas": [[p] * 24 for p in vuelta]}
    return {"inicio": 0, "base": 0, "filas": [[fijo] * 24]}


def config(ap: dict[str, Any] | None = None, momento: dt.datetime | None = None) -> dict[str, Any]:
    """Todo lo que necesita el tema de arranque, como lo pide el generador."""
    from . import preferencias
    ap = ap or apariencia.ajustes()["apariencia"]
    h = horario(ap, momento or dt.datetime.now().astimezone())
    g = apariencia._tema("generar_paletas")
    paletas = {}
    for nombre in dict.fromkeys(p for fila in h["filas"] for p in fila):
        p = g.paleta_dia(nombre, 0 if nombre == "imagen" else ap["variante"], g.fuente())
        paletas[nombre] = {k: str(p.get(k) or p["fondo"]).lower() for k in CLAVES}
    return {"idioma": idioma.activo(), "teclado": (preferencias.teclado_disco() or "us").split(",")[0], "paletas": paletas, **h}


def instalada() -> dict[str, Any] | None:
    try:
        return json.loads((TEMA / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def paso() -> str:
    """El paso de cada hora: si el tema instalado no dice lo que debería, se manda. Se espera a verlo igual
    dos horas seguidas (quien está probando paisajes no rehace el arranque a cada clic) y a tener corriente.
    Sin aunori-raiz o sin el tema instalados no hace nada."""
    if not GENERADOR.exists() or not AUNORI_RAIZ.exists() or not (TEMA / "aunori.script").exists():
        return ""
    quiere = config()
    marca = state_dir() / "arranque-visto.json"
    if instalada() == quiere and not any(p.exists() for p in PENDIENTES):
        marca.unlink(missing_ok=True)
        return ""
    texto = json.dumps(quiere, ensure_ascii=False, sort_keys=True)
    try:
        visto = marca.read_text(encoding="utf-8")
    except OSError:
        visto = ""
    if visto != texto:
        state_dir().mkdir(parents=True, exist_ok=True)
        marca.write_text(texto, encoding="utf-8")
        return ""
    if not con_corriente():
        return ""
    r = llamar_raiz("arranque-tema", entrada=texto.encode())
    if r.ok:
        marca.unlink(missing_ok=True)
    return r.mensaje
