# SPDX-License-Identifier: GPL-3.0-or-later
"""Los mensajes de los generadores en el idioma de Aunori: t y n del motor (motor/aunori/idioma.py)."""
import sys
from pathlib import Path

_MOTOR = str(Path(__file__).resolve().parents[1] / "motor")
if _MOTOR not in sys.path:
    sys.path.insert(0, _MOTOR)
from aunori.idioma import n, t  # noqa: E402,F401
