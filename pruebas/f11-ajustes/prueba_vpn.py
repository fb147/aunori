# SPDX-License-Identifier: GPL-3.0-or-later
"""F11: importar una VPN (08 §red) con un NetworkManager de mentira: hace lo que el de verdad (conecta las de WireGuard en cuanto
llegan y rechaza un nombre de archivo que no sirva de interfaz). Queda lista, con su nombre, apagada y sin conectarse sola."""
import json
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f11v-"))
(T / "bin").mkdir()
(T / "bin/nmcli").write_text('''#!/usr/bin/env python3
import json, os, re, sys, uuid
f = os.environ["RED_FALSA"]; e = json.load(open(f)); a = sys.argv[1:]
def fin(texto="", codigo=0):
    json.dump(e, open(f, "w")); print(texto, file=sys.stderr if codigo else sys.stdout); sys.exit(codigo)
if "import" in a:
    tipo, stem = a[a.index("type") + 1], os.path.splitext(os.path.basename(a[-1]))[0]
    if tipo == "wireguard" and not re.fullmatch(r"[A-Za-z0-9_=+.-]{1,15}", stem): fin("Error: the name of the WireGuard config must be a valid interface name", 2)
    u = str(uuid.uuid4()); e[u] = {"id": stem, "tipo": "wireguard" if tipo == "wireguard" else "vpn", "sola": True, "activa": tipo == "wireguard", "dice": open(a[-1]).read()}
    fin(f"Connection '{stem}' ({u}) successfully added.")
if "modify" in a:
    c = e[a[a.index("uuid") + 1]]; c["id"] = a[a.index("connection.id") + 1]; c["sola"] = a[a.index("connection.autoconnect") + 1] == "yes"; fin()
if "down" in a:
    c = e[a[a.index("uuid") + 1]]; antes, c["activa"] = c["activa"], False; fin("" if antes else "Error: not an active connection", 0 if antes else 10)
nombre = lambda c: c["id"].replace("\\\\", "\\\\\\\\").replace(":", "\\\\:")
if "--active" in a: fin("\\n".join(nombre(c) for c in e.values() if c["activa"]))
fin("\\n".join(nombre(c) + ":" + c["tipo"] for c in e.values()) + "\\nCasa:802-11-wireless")
''')
(T / "bin/nmcli").chmod(0o755)
for k in ("config", "state", "cache", "run", "data", "casa"):
    (T / k).mkdir()
(T / "red.json").write_text("{}")
os.environ.update({"PATH": f"{T / 'bin'}:{os.environ['PATH']}", "RED_FALSA": str(T / "red.json"), "HOME": str(T / "casa"), "AUNORI_IDIOMA": "es", "AUNORI_SIN_SISTEMA": "1",
                   **{f"XDG_{k}": str(T / v) for k, v in (("CONFIG_HOME", "config"), ("STATE_HOME", "state"), ("CACHE_HOME", "cache"), ("RUNTIME_DIR", "run"), ("DATA_HOME", "data"))}})
sys.path.insert(0, str(REPO / "motor"))
from aunori import preferencias as P  # noqa: E402

bien = total = 0


def es(nombre, cond, extra=""):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre, str(extra)[:300])


def importa(nombre):
    f = T / "casa" / nombre
    f.write_text(nombre)
    os.environ["AUNORI_ELEGIDA"] = str(f)
    r = P.vpn_elegir([])
    return r, {c["id"]: c for c in json.loads((T / "red.json").read_text()).values()}


r, red = importa("casa.conf")
es("WireGuard: lista, apagada y sin conectarse sola", r.ok and not red["casa"]["activa"] and not red["casa"]["sola"], r.mensaje)
r, red = importa("proton mx gratis 12.conf")
es("un nombre largo o con espacios entra, y se queda con su nombre", r.ok and red.get("proton mx gratis 12", {}).get("dice") == "proton mx gratis 12.conf", r.mensaje)
r, red = importa("trabajo: norte.ovpn")
es("OpenVPN, y con dos puntos en el nombre", r.ok and not red["trabajo: norte"]["sola"] and "trabajo: norte" in [x["nombre"] for x in P.vpns()], r.mensaje)
r, red = importa("casa.conf")
es("la misma otra vez no se duplica: se dice", not r.ok and "Ya hay una VPN" in r.mensaje and len(red) == 3, r.mensaje)
r, _ = importa("foto.png")
es("lo que no es de VPN se dice", not r.ok and "no parece de VPN" in r.mensaje, r.mensaje)
os.environ["AUNORI_ELEGIDA"] = ""
es("cerrar el selector no es un error", P.vpn_elegir([]).ok)
print(f"F11 VPN: {bien} de {total}")
sys.exit(bien != total)
