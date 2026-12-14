# SPDX-License-Identifier: GPL-3.0-or-later
"""F11: Ajustes contra el catálogo (05 §16, 07).

1. Cada página del índice tiene su Pag*.qml y cada fila del índice existe con ese título.
2. Ningún control cambia algo sin una acción del catálogo: cada «hacer([área, orden…])» y cada
   «Estado.aunori/cambiar/pedir([…])» de Ajustes, paneles, editor e Inicio es una acción o lectura.
3. «aunori ajustes estado» responde en carpetas XDG temporales, y las preferencias se guardan y
   se deshacen.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "motor"))
AJ = REPO / "shell/superficies/ajustes"
bien = total = 0


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


# 1. Índice ↔ páginas
idx = (AJ / "indice.js").read_text(encoding="utf-8")
paginas = dict(re.findall(r'id: "([a-z]+)",[^}]*archivo: "([A-Za-z]+)"', idx))
es("18 páginas", len(paginas) == 18)
textos = {}
for pid, arch in paginas.items():
    f = AJ / f"Pag{arch}.qml"
    es(f"Pag{arch}.qml existe", f.exists())
    textos[pid] = f.read_text(encoding="utf-8") if f.exists() else ""
    for g in set(re.findall(r"\b(Grupo[A-Z][A-Za-z]+) \{", textos[pid])):   # grupos en su propio archivo
        if (AJ / f"{g}.qml").exists():
            textos[pid] += (AJ / f"{g}.qml").read_text(encoding="utf-8")
filas = re.findall(r'\["([a-z]+)", "([^"]+)", "[^"]*"\]', idx)
es("hay filas en el índice", len(filas) > 50)
for pid, t in filas:
    txt = textos.get(pid, "")
    es(f"fila «{t}» en {pid}", f'titulo: "{t}"' in txt or f'titulo: Idioma.t("{t}")' in txt)

# 2. Controles ↔ catálogo
from aunori import acciones  # noqa: E402
import importlib  # noqa: E402
cat = acciones.cargar_todo()
pares = {(a.area, a.orden) for a in cat.values()}
lecturas = set()
for area, mod in {**acciones.AREAS, **acciones.AREAS_EXTRA}.items():
    m = importlib.import_module(f"aunori.{mod}")
    for k in getattr(m, "LECTURAS", {}):
        lecturas.add((area, k))
llamadas = []
for d in ("superficies/ajustes", "superficies/paneles", "superficies/editor", "superficies/inicio"):
    for f in (REPO / "shell" / d).glob("*.qml"):
        for m in re.finditer(r'(?:hacer|aunori|cambiar|pedir)\((?:"[a-z]+", )?\["([a-z-]+)", "([a-z-]+)"', f.read_text(encoding="utf-8")):
            llamadas.append((f.name, m.group(1), m.group(2)))
es("hay controles", len(llamadas) > 60)
sin = [(f, a, o) for f, a, o in llamadas if a != "accion" and (a, o) not in pares and (a, o) not in lecturas]
for x in sin:
    print("  sin acción:", x)
es("0 controles sin acción", not sin)

# 3. El motor en XDG temporales
T = Path(tempfile.mkdtemp(prefix="aunori-f11-"))
ENV = {**os.environ, "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
       "XDG_STATE_HOME": str(T / "state"), "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"),
       "AUNORI_SIN_SISTEMA": "1", "AUNORI_IDIOMA": "es"}
ENV.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
(T / "run").mkdir()


def aunori(*a):
    r = subprocess.run([str(REPO / "motor/bin/aunori"), *a, "--json"], env=ENV, capture_output=True, text=True, timeout=60)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"ok": False, "mensaje": (r.stdout + r.stderr).strip()}


def aj():
    p = T / "config/aunori/ajustes.json"
    return json.loads(p.read_text()) if p.exists() else {}


e = aunori("ajustes", "estado")
es("ajustes estado", e.get("ok") and {"entrada", "fecha", "accesibilidad", "energia", "discos"} <= set(e.get("datos", {})))
es("touchpad natural", aunori("entrada", "touchpad", "natural", "sí")["ok"] and aj()["entrada"]["natural"] is True)
es("repetición fuera de rango", not aunori("entrada", "repeticion", "5", "100")["ok"])
es("texto 115", aunori("acc", "ajustar", "texto", "115")["ok"] and aj()["accesibilidad"]["texto"] == 115)
es("texto 117 rechazado", not aunori("acc", "ajustar", "texto", "117")["ok"])
es("semana domingo", aunori("fecha", "formato", "semana", "domingo")["ok"] and aj()["fecha"]["semana"] == "domingo")
es("suspender nunca", aunori("energia", "inactividad", "suspender", "nunca")["ok"] and aj()["energia"]["suspender"] == 0)
conf = (T / "cache/aunori/hypridle.conf")
es("hypridle sin suspender", conf.exists() and "suspender" not in conf.read_text() and "systemctl suspend" not in conf.read_text())
es("silenciar una app", aunori("apps", "avisos", "Telegram", "no")["ok"] and aj()["apps"]["silenciadas"] == ["Telegram"])
for _ in range(6):
    aunori("accion", "deshacer")
a = aj()
es("Deshacer deja todo como estaba", a.get("entrada", {}).get("natural") in (None, False)
   and a.get("accesibilidad", {}).get("texto", 100) == 100 and a.get("apps", {}).get("silenciadas", []) == [])
# las apps que abren cada tipo vienen del motor; «No molestar» vencido cuenta como apagado
es("candidatas por tipo", isinstance(e.get("datos", {}).get("candidatas"), dict) and "navegador" in e["datos"]["candidatas"])
(T / "config/aunori").mkdir(parents=True, exist_ok=True)
a = aj(); a["avisos"] = {"no_molestar": True, "hasta": "2020-01-01T08:00"}
(T / "config/aunori/ajustes.json").write_text(json.dumps(a))
r = aunori("avisos", "no-molestar", "--simular")
es("no molestar vencido: alternar lo enciende", r.get("ok") and r["datos"]["valor"]["no_molestar"] is True)
es("zona inexistente", not aunori("fecha", "zona", "Marte/Olympus")["ok"])
es("expulsar el disco del sistema no", not aunori("alm", "expulsar", "/dev/nvme0n1p2")["ok"])
# el ratón (aceleración plana, rueda, zurdos)
es("ratón: aceleración plana", aunori("entrada", "raton", "plana", "sí")["ok"] and aj()["entrada"]["plana"] is True)
es("ratón: zurdo con un valor raro", not aunori("entrada", "raton", "zurdo", "quizá")["ok"])
# «Seguir viendo» lee también los recientes de VLC, con audio
(T / "config/vlc").mkdir(parents=True, exist_ok=True)
(T / "m").mkdir(exist_ok=True)
for n in ("Clair de lune.flac", "Película.mkv", "Serie.mp4"):
    (T / "m" / n).write_bytes(b"x")
(T / "config/vlc/vlc-qt-interface.conf").write_text(
    f"[RecentsMRL]\nlist=file://{T}/m/Clair%20de%20lune.flac, file://{T}/m/Pel%C3%ADcula.mkv, file:///no/existe.mp4, file://{T}/m/Serie.mp4\ntimes=0, 0, 0, 0\n")
v = (aunori("ajustes", "videos").get("datos") or {}).get("videos", [])
es("recientes de VLC, con su tipo", [(x["nombre"], x["tipo"]) for x in v] == [("Clair de lune", "audio"), ("Película", "video"), ("Serie", "video")])

print(f"F11: {bien} de {total} bien.")
raise SystemExit(0 if bien == total else 1)
