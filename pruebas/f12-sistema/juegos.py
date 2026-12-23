# SPDX-License-Identifier: GPL-3.0-or-later
"""Los juegos de Epic y de Steam, con un HOME falso: la última línea de cada instalación vale, los
a medio instalar no salen, el título del catálogo, la portada por su clave, Easy Anti-Cheat por su
carpeta, y un acceso directo de Epic no duplica el juego."""
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-juegos-"))
os.environ["HOME"] = str(T)
EPIC = T / ".local/share/com.epicgames.eglv2"
for d in (EPIC / "cache/prod", EPIC / "shortcut-icons", T / "Games/Uno/Juego/Binaries/Win64/EasyAntiCheat", T / "Games/Dos",
          T / ".local/share/applications"):
    d.mkdir(parents=True)
L = lambda **k: json.dumps({"namespace": "ns", "platform": "Windows", **k})
(EPIC / "installations.jsonl").write_text("\n".join([
    json.dumps({"version": 1, "entries": 4}),
    L(installationId="A", complete=False, dir=str(T / "Games/Uno"), itemId="i1", artifactId="Uno", launchExecutable="x.exe"),
    L(installationId="A", complete=True, dir=str(T / "Games/Uno"), itemId="i1", artifactId="Uno", launchExecutable="x.exe"),
    L(installationId="B", complete=True, dir=str(T / "Games/Dos"), itemId="i2", artifactId="Dos", launchExecutable="y.exe"),
    L(installationId="C", complete=False, dir=str(T / "Games/Tres"), itemId="i3", artifactId="Tres", launchExecutable="z.exe"),
]) + "\n")
(EPIC / "cache/prod/catalog-cache.json").write_text(json.dumps({"items": {"i1": {"item": {"title": "Juego Uno"}}}}))
(EPIC / "last-played.json").write_text(json.dumps({"cuenta": {"ns:i1:Uno": "2026-12-09T23:27:31.706009283+00:00"}}))
(EPIC / "shortcut-icons" / (hashlib.sha1(b"ns:i1:Uno").hexdigest()[:16] + ".png")).write_bytes(b"png")
(T / ".local/share/applications/uno.desktop").write_text(
    "[Desktop Entry]\nName=Juego Uno\nExec=epic x\nCategories=Game;\nX-Epic-Games-Launcher-Link=com.epicgames.launcher://apps/ns:i1:Uno\n")
sys.path.insert(0, str(REPO / "motor"))
from aunori import juegos  # noqa: E402

bien = total = 0


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


js = {j["id"]: j for j in juegos.listar()}
es("los instalados, sin los a medio instalar", set(js) == {"epic-uno", "epic-dos"})
u = js.get("epic-uno", {})
es("título del catálogo; sin él, la carpeta", u.get("nombre") == "Juego Uno" and js.get("epic-dos", {}).get("nombre") == "Dos")
es("portada por su clave", u.get("icono", "").endswith(".png") and js.get("epic-dos", {}).get("icono") == "epic-games-launcher")
es("Easy Anti-Cheat por su carpeta", u.get("eac") is True and js.get("epic-dos", {}).get("eac") is False)
es("lo último jugado", u.get("ultimo", 0) > 1_700_000_000)
es("se abre con el lanzador de Epic", "com.epicgames.launcher://apps/ns:i1:Uno?action=launch" in u.get("lanzar", ""))
es("su origen es Epic", u.get("origen") == "Epic")

# Steam: el que se está bajando por primera vez no sale; el instalado que se actualiza, sí. Y un juego en Flatpak
S = T / ".local/share/Steam/steamapps"
S.mkdir(parents=True)
for id_, nombre, estado in (("10", "Listo", "4"), ("20", "Bajando", "1026"), ("30", "Con actualización", "1030"), ("40", "Proton 9.0", "4")):
    (S / f"appmanifest_{id_}.acf").write_text(f'"AppState"\n{{\n\t"appid"\t\t"{id_}"\n\t"name"\t\t"{nombre}"\n\t"StateFlags"\t\t"{estado}"\n}}\n')
(T / ".local/share/applications/org.x.Laberinto.desktop").write_text(
    "[Desktop Entry]\nType=Application\nName=Laberinto\nExec=flatpak run --file-forwarding org.x.Laberinto @@u %U @@\nCategories=Game;\n")
js = {j["id"]: j for j in juegos.listar()}
es("Steam: los instalados, sin el que se está bajando ni sus herramientas", {"steam-10", "steam-30"} <= set(js) and not {"steam-20", "steam-40"} & set(js))
es("un juego de Flatpak se abre sin las marcas de archivos", js.get("app-org.x.Laberinto", {}).get("lanzar") == "flatpak run --file-forwarding org.x.Laberinto")
print(f"Juegos de Epic y Steam: {bien} de {total}.")
sys.exit(0 if bien == total else 1)
