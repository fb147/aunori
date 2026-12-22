#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Todo el código del motor y de los guiones, sin correrlo: que compile, que ningún módulo use un nombre que no
definió ni importó (eso solo truena al llegar a esa línea, ya en el equipo de alguien) y que no importe de más."""
import ast
import builtins
import re
import subprocess
import symtable
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SIEMPRE = set(dir(builtins)) | {"__file__", "__name__", "__doc__"}
mal: list[str] = []
# lo que se abre para la persona va con base.lanzar(): dentro del servicio que lo pide, se cerraría con él
A_MANO = re.compile(r"""(?:Popen|run|ejecutar)\(\[["'](?:xdg-open|gio["'], ["']open|kitty|satty|hyprsunset|wl-copy["'](?!, ["']--clear))|Popen\([^)]*notify-send""")


def nombres(f: str, src: str) -> None:
    lineas, importados = src.splitlines(), {}
    arbol = ast.parse(src)
    for n in ast.walk(arbol):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                importados[(a.asname or a.name).split(".")[0]] = n.lineno
    usados = {n.id for n in ast.walk(arbol) if isinstance(n, ast.Name)}
    texto = {n.value for n in ast.walk(arbol) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    for x, l in importados.items():
        if x not in usados and x not in texto and x != "annotations" and "noqa" not in lineas[l - 1]:
            mal.append(f"{f}:{l}: importa «{x}» y no lo usa")
    arriba = symtable.symtable(src, f, "exec")
    hay = {s.get_name() for s in arriba.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()} | SIEMPRE

    def ver(t: symtable.SymbolTable) -> None:
        for s in t.get_symbols():
            if s.is_global() and s.is_referenced() and s.get_name() not in hay and not s.get_name().startswith("__"):
                mal.append(f"{f}: usa «{s.get_name()}» sin definirlo (en {t.get_name()})")
            if s.is_global() and s.is_assigned():        # «global x» dentro de una función también lo define
                hay.add(s.get_name())
        for h in t.get_children():
            ver(h)
    ver(arriba)


total = 0
for f in sorted({*RAIZ.glob("motor/aunori/*.py"), *RAIZ.glob("motor/bin/*"), *RAIZ.glob("tema/*.py"), *RAIZ.glob("sistema/**/*"),
                 *RAIZ.glob("modulos/*/*"), *(RAIZ / n for n in ("instalar", "actualizar", "desinstalar"))}):
    if not f.is_file():
        continue
    try:
        src = f.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    rel, primera = str(f.relative_to(RAIZ)), src.split("\n", 1)[0]
    if f.suffix == ".py" or primera.startswith("#!") and "python" in primera:
        total += 1
        mal += [f"{rel}:{src[:m.start()].count(chr(10)) + 1}: ábrelo con base.lanzar()" for m in A_MANO.finditer(src) if not rel.endswith("/base.py")]
        try:
            nombres(rel, src)
        except SyntaxError as ex:
            mal.append(f"{rel}:{ex.lineno}: {ex.msg}")
    elif f.suffix == ".sh" or primera.startswith("#!") and primera.rstrip().endswith(("sh", "bash")):
        total += 1
        r = subprocess.run(["bash" if "bash" in primera or f.suffix == ".sh" else "sh", "-n", str(f)], capture_output=True, text=True)
        if r.returncode:
            mal.append(r.stderr.strip()[:200])
for m in mal:
    print("  " + m)
print(f"Sintaxis y nombres: {len(mal)} fallos en {total} archivos.")
sys.exit(bool(mal))
