#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# F17: idiomas y traducciones.
set -uo pipefail
cd "$(dirname "$0")/../.."
python3 -I pruebas/f17-idiomas/prueba.py
