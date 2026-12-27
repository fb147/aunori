# SPDX-License-Identifier: GPL-3.0-or-later
"""Un archivo que ninguna app abre (10 §7): Aunori lo dice y ofrece qué instalar, en vez de un doble clic en silencio.

  aunori apps sin-app <archivo…>

Lo llaman dos accesos escondidos de sistema/apps: «zz-aunori-sin-app» acepta «application/octet-stream», del que heredan
todos los tipos que no son texto, así que solo le toca lo que nadie más abre; «zz-aunori-documentos» nombra los que por
dentro son otra cosa (un .docx es un .zip, y se abría en Ark). Los marcados «siempre» (el .deb que se baja de una página)
se explican aunque Ark sepa enseñar lo que llevan dentro. Si mientras tanto llegó una app para ese tipo, se abre
con ella: quien instala LibreOffice no tiene que elegir nada."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

from . import abrir, accesos, idioma, paneles
from .base import Resultado, ejecutar, lanzar, ruta_repo


def _tipo(f: Path) -> str:
    r = ejecutar(["gio", "info", "-a", "standard::content-type", "--", str(f)], timeout=5).stdout
    return next((l.partition("content-type:")[2].strip() for l in r.splitlines() if "standard::content-type:" in l), "")


def sugerencia(tipo: str, nombre: str) -> dict[str, Any]:
    """Qué es y qué app lo abre, según plantillas/tipos.json; vacío si no se sabe."""
    try:
        lista = json.loads((ruta_repo() / "plantillas" / "tipos.json").read_text(encoding="utf-8"))["tipos"]
    except (OSError, ValueError, KeyError):
        return {}
    fin, real = nombre.lower(), accesos.tipo_real(tipo)
    return next((x for x in lista if any(fin.endswith(e) for e in x["terminan"]) or real in map(accesos.tipo_real, x.get("tipos") or [])), {})


def sin_app(args: list[str]) -> Resultado:
    archivos = [Path(unquote(a.removeprefix("file://"))) for a in args if a]
    archivos = [f for f in archivos if f.exists()]
    if not archivos:
        return Resultado(False, idioma.t('Uso: aunori apps sin-app "<archivo>".'))
    f = archivos[0]
    tipo = _tipo(f)
    s = sugerencia(tipo, f.name)
    otra = accesos.quien_abre(tipo) if tipo and tipo != "application/octet-stream" and not s.get("siempre") else ""
    ruta_app = accesos.buscar(otra) if otra else None
    if ruta_app:
        if not abrir._sin_sistema():
            lanzar(["gio", "launch", str(ruta_app), *map(str, archivos)])
        return Resultado(True, idioma.t("Abierto con {app}.", app=accesos.nombre(accesos.leer(ruta_app), otra)), {"app": otra, "tipo": tipo})
    que, app = idioma.t(s["que"]) if s.get("que") else "", s.get("app", "")
    titulo = idioma.t("No hay con qué abrir «{archivo}»", archivo=f.name)
    texto = que or idioma.t("Ninguna de tus apps conoce este tipo de archivo ({tipo}).", tipo=tipo or f.suffix or "?")
    datos = {"titulo": titulo, "texto": texto, "app": app, "archivo": "file://" + quote(str(f)), "tipo": tipo, "buscar": not s or bool(s.get("buscar"))}
    if not abrir._sin_sistema() and not (os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and paneles.pregunta("formulario", "abrir", "sin-app", json.dumps(datos, ensure_ascii=False)) is not None):
        # en la sesión de respaldo no está la interfaz de Aunori: se dice en una terminal
        fin = idioma.t("Para instalar una: aunori apps instalar \"{app}\"", app=app or idioma.t("nombre de la app"))
        if shutil.which("kitty"):
            lanzar(["kitty", "--title", "Aunori", "sh", "-c", 'printf "\\n  %s\\n  %s\\n\\n  %s\\n\\n" "$1" "$2" "$3"; read -r -p "  $4 " _', "sh", titulo, texto, fin, idioma.t("Intro para cerrar.")])
    return Resultado(True, titulo + ". " + texto, datos)
