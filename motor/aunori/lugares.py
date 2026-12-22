# SPDX-License-Identifier: GPL-3.0-or-later
"""Las carpetas de los entornos en «Lugares» del administrador de archivos.

Dolphin (y el diálogo de archivos de KDE) lee ~/.local/share/user-places.xbel. Aunori pone ahí un
lugar por entorno con carpeta (~/Personal, ~/Escuela, ~/Trabajo…), entre Vídeos y la Papelera, y
los marca con un ID «aunori-<id>» para poder quitarlos o renombrarlos sin tocar los de la persona.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .base import escape_xml as escape

ARCHIVO = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "user-places.xbel"
ICONOS = {"personal": "folder-favorites", "escuela": "folder-book", "trabajo": "folder-documents",
          "medios": "folder-videos", "juegos": "folder-games"}
_NUESTRO = re.compile(r'\n? <bookmark href="[^"]*">(?:(?!</bookmark>).)*?<ID>aunori-[^<]*</ID>.*?</bookmark>', re.S)

_VACIO = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE xbel>
<xbel xmlns:bookmark="http://www.freedesktop.org/standards/desktop-bookmarks" xmlns:kdepriv="http://www.kde.org/kdepriv" xmlns:mime="http://www.freedesktop.org/standards/shared-mime-info">
</xbel>
"""


def _bloque(e: dict[str, Any], carpeta: Path) -> str:
    icono = ICONOS.get(e.get("plantilla", ""), "folder")
    return (f'\n <bookmark href="file://{quote(str(carpeta))}">\n  <title>{escape(e["nombre"])}</title>\n  <info>\n'
            f'   <metadata owner="http://freedesktop.org">\n    <bookmark:icon name="{icono}"/>\n   </metadata>\n'
            f'   <metadata owner="http://www.kde.org">\n    <ID>aunori-{escape(e["id"])}</ID>\n'
            f'    <isSystemItem>false</isSystemItem>\n   </metadata>\n  </info>\n </bookmark>')


def _bloque_de(texto: str, id_: str) -> re.Match | None:
    return re.search(r'\n? <bookmark href="[^"]*">(?:(?!</bookmark>).)*?<ID>aunori-' + re.escape(id_) + r'</ID>.*?</bookmark>',
                     texto, re.S)


def sincronizar(entornos: list[dict[str, Any]], carpeta_de) -> bool:
    """Un lugar por entorno activo cuya carpeta existe. True si cambió el archivo.
    Si el lugar ya está, solo se le pone al día la ruta y el nombre: lo que la persona hizo con él en
    Dolphin (ocultarlo, moverlo de sitio) se respeta. Los de entornos que ya no están se quitan."""
    try:
        viejo = ARCHIVO.read_text(encoding="utf-8") if ARCHIVO.exists() else _VACIO
    except OSError:
        return False
    if "</xbel>" not in viejo:
        return False   # algo raro: mejor no tocarlo
    nuevo = viejo
    quiero = {e["id"]: e for e in entornos
              if e.get("estado", "activo") == "activo" and carpeta_de(e).is_dir()}
    # los que sobran, fuera
    for m in list(_NUESTRO.finditer(nuevo)):
        i = re.search(r"<ID>aunori-([^<]*)</ID>", m.group(0))
        if i and i.group(1) not in quiero:
            nuevo = nuevo.replace(m.group(0), "", 1)
    faltan = ""
    for id_, e in quiero.items():
        m = _bloque_de(nuevo, id_)
        if m:   # ya está: ruta y nombre al día, lo demás como lo dejó la persona
            b = re.sub(r'<bookmark href="[^"]*">', f'<bookmark href="file://{quote(str(carpeta_de(e)))}">', m.group(0), count=1)
            b = re.sub(r"<title>[^<]*</title>", f"<title>{escape(e['nombre'])}</title>", b, count=1)
            nuevo = nuevo.replace(m.group(0), b, 1)
        else:
            faltan += _bloque(e, carpeta_de(e))
    if faltan:
        # en «Lugares», entre Vídeos y la Papelera (Dolphin agrupa por tipo y respeta el orden del archivo)
        for marca in ('\n <bookmark href="trash:/">', '\n <bookmark href="remote:/">', "\n</xbel>"):
            if marca in nuevo:
                nuevo = nuevo.replace(marca, faltan + marca, 1)
                break
    if nuevo == viejo:
        return False
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    tmp = ARCHIVO.with_name(ARCHIVO.name + ".aunori")
    tmp.write_text(nuevo, encoding="utf-8")
    os.replace(tmp, ARCHIVO)
    return True
