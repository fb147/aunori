# SPDX-License-Identifier: GPL-3.0-or-later
"""F5: conectar y quitar pantallas (pantallas.lua), con carpetas temporales."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix="aunori-f05-pantallas-") as d:
    T = Path(d)
    for x in ("home", "cache/aunori/hypr", "state/aunori", "run/aunori"):
        (T / x).mkdir(parents=True)
    env = {**os.environ, "HOME": str(T / "home"), "XDG_CACHE_HOME": str(T / "cache"), "XDG_STATE_HOME": str(T / "state"), "XDG_RUNTIME_DIR": str(T / "run"),
           "HYPRLAND_INSTANCE_SIGNATURE": "prueba", "AUNORI_REPO": str(AQUI.parents[1]), "AUNORI_TMP": str(T)}
    sys.exit(subprocess.run(["lua", str(AQUI / "pantallas.lua")], env=env, timeout=120).returncode)
