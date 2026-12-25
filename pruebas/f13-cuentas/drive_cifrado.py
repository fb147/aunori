#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""La configuración de Drive queda cifrada con el rclone de verdad, y solo la abre la llave del llavero (12 §5).

Datos inventados, en una carpeta temporal. No sale a internet.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if not shutil.which("rclone"):
    print("F13 Drive cifrado: falta rclone, no se corre.")
    sys.exit(0)
CASA = Path(tempfile.mkdtemp(prefix="aunori-f13-drive-"))
os.environ.update(HOME=str(CASA), XDG_CONFIG_HOME=str(CASA / "config"), XDG_STATE_HOME=str(CASA / "state"), XDG_DATA_HOME=str(CASA / "data"), AUNORI_IDIOMA="es")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "motor"))
from aunori import cuentas, sincronizar  # noqa: E402
from aunori.base import config_dir  # noqa: E402

bien = total = 0


def es(que: str, si: bool) -> None:
    global bien, total
    total += 1
    bien += bool(si)
    if not si:
        print("  falla:", que)


llaves = {"google-token": '{"access_token": "acceso-inventado", "refresh_token": "refresco-inventado", "vence": 0}'}
cuentas.llave = lambda k, pedir=False: llaves.get(k, "")
cuentas._llave_leer = lambda k: llaves.get(k, "")
cuentas._llave_poner = llaves.__setitem__
cuentas.cliente = lambda: ("cliente-inventado", "secreto-inventado")
try:
    sincronizar.preparar_rclone()
    falla = ""
except RuntimeError as e:
    falla = str(e)
p = config_dir() / "rclone.conf"
es(f"se guarda sin quejarse ({falla})", not falla and p.exists())
dice = p.read_text(errors="replace") if p.exists() else "refresco-inventado"
es("nada queda a la vista", not any(x in dice for x in ("inventado", "[aunori]", "token")))
es("solo la persona la lee", p.exists() and p.stat().st_mode & 0o777 == 0o600)


def abre(clave: str) -> str:
    env = {**os.environ, "RCLONE_CONFIG": str(p), "RCLONE_CONFIG_PASS": clave}
    return subprocess.run(["rclone", "listremotes", "--ask-password=false"], env=env, capture_output=True, text=True, timeout=30).stdout.strip()


es("la llave del llavero la abre", abre(llaves.get("rclone", "")) == "aunori:")
es("otra llave no", abre("otra") == "")
es("no quedan archivos a medias", [x.name for x in config_dir().glob(".rclone*")] == [])
shutil.rmtree(CASA, ignore_errors=True)
print(f"F13 Drive cifrado: {bien} de {total} bien.")
sys.exit(bien != total)
