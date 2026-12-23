#!/usr/bin/python3 -ISE
# SPDX-License-Identifier: GPL-3.0-or-later
"""Un equipo de mentira (13 §16): los programas del sistema que usa el motor, con su estado en un JSON.

Se instala en una carpeta que es el único PATH de la prueba (`instalar`), así que nada llega al equipo de
verdad: ni la pantalla, ni la red, ni un apagado. Cada programa es este mismo archivo con otro nombre."""

import json
import os
import re
import subprocess
import sys

PROGRAMAS = ("hyprctl nmcli bluetoothctl pactl wpctl brightnessctl powerprofilesctl rfkill systemctl systemd-run loginctl pgrep pkill hyprsunset qs lsblk "
             "xdg-mime playerctl notify-send udisksctl hyprlock slurp grim wf-recorder pkexec sudo xdg-open gtk-launch wl-copy nvidia-smi").split()

LAPTOP = {"id": 0, "name": "eDP-9", "make": "Acme Display", "model": "P1400", "description": "Acme Display P1400", "width": 2560, "height": 1600, "refreshRate": 240.0, "x": 0, "y": 0,
          "scale": 2.0, "transform": 0, "focused": True, "disabled": False, "mirrorOf": "none",
          "availableModes": ["2560x1600@240.00Hz", "2560x1600@60.00Hz", "1920x1080@60.00Hz"]}
OTRA = {"id": 1, "name": "HDMI-A-9", "make": "Acme Electric Company", "model": "A27V5", "description": "Acme Electric Company A27V5", "width": 1920, "height": 1080,
        "refreshRate": 60.0, "x": 1280, "y": 0, "scale": 1.0, "transform": 0, "focused": False, "disabled": False, "mirrorOf": "none",
        "availableModes": ["1920x1080@60.00Hz", "1920x1080@144.00Hz", "1280x720@60.00Hz"]}


def _sonido(id_, nombre, desc, forma="", puertos=()):
    return {"name": nombre, "description": desc, "properties": {"object.id": id_, "device.form_factor": forma},
            "ports": [{"type": t, "availability": "unknown"} for t in puertos]}


DE_FABRICA = {
    "monitores": [LAPTOP, OTRA], "brillo": 50, "luz": False, "perfil": "balanced", "unidades": {}, "log": [], "tarda": {},
    "wifi": True, "avion": False, "cable": False, "internet": "full", "conectada": "Casa Río", "guardadas": ["Casa Río", "Escuela", "Oficina"],
    "cerca": [["Casa Río", 80, "WPA2"], ["Escuela", 60, "WPA2"], ["VECINO-5G", 40, "WPA2"], ["Cafetería", 30, ""]],
    "vpns": {"Trabajo": False, "Casa segura": False},
    "bt": False, "aparatos": {
        "AA:BB:CC:00:00:01": {"nombre": "Sonora Aire Uno X3", "clase": "0x240404", "icono": "audio-headset", "emparejado": True, "conectado": False, "bateria": 80},
        "AA:BB:CC:00:00:02": {"nombre": "MX Master 3", "clase": "0x002580", "icono": "input-mouse", "emparejado": True, "conectado": False, "bateria": None},
        "AA:BB:CC:00:00:03": {"nombre": "Xbox Wireless Controller", "clase": "0x000508", "icono": "input-gaming", "emparejado": True, "conectado": False, "bateria": None},
        "AA:BB:CC:00:00:09": {"nombre": "Bocina nueva", "clase": "0x240414", "icono": "audio-card", "emparejado": False, "conectado": False, "bateria": None}},
    "salidas": [_sonido("51", "alsa_output.pci.analog", "Altavoces de la laptop", "internal", ("Speaker",)), _sonido("52", "alsa_output.hdmi", "A27V5", "", ("HDMI",)),
                _sonido("53", "alsa_output.usb", "Audífonos USB", "headset", ("Headset",))],
    "entradas": [_sonido("61", "alsa_input.usb", "Micrófono USB", "", ("Mic",)), _sonido("62", "alsa_input.webcam", "Cámara C920", "webcam")],
    "salida": "51", "entrada": "61", "vol": 0.4, "mudo": False, "mudo_micro": False, "ventanas": []}


def instalar(carpeta, archivo):
    """Pone los programas falsos en «carpeta» y su estado de fábrica en «archivo»."""
    carpeta.mkdir(parents=True, exist_ok=True)
    yo = carpeta / "equipo_falso"
    yo.write_text(open(__file__, encoding="utf-8").read().replace("ESTADO = \"\"", f"ESTADO = {str(archivo)!r}", 1), encoding="utf-8")
    yo.chmod(0o755)
    for p in PROGRAMAS:
        (carpeta / p).unlink(missing_ok=True)
        (carpeta / p).symlink_to(yo)
    for p in ("sh", "bash", "env", "sleep", "python3"):        # estos no tocan nada
        (carpeta / p).unlink(missing_ok=True)
        (carpeta / p).symlink_to(f"/usr/bin/{p}")
    archivo.write_text(json.dumps(DE_FABRICA), encoding="utf-8")


ESTADO = ""


def _lua(e, codigo):
    """hl.monitor({ output = 'X', mode = …, scale = … }) y AUNORI.pantallas.poner('modo'): lo que cambia de cada pantalla."""
    for modo in re.findall(r"AUNORI\.pantallas\.poner\('(\w+)'\)", codigo):
        dentro = [x for x in e["monitores"] if x["name"].startswith("eDP")] or [x for x in e["monitores"] if x["name"] == e.get("base")]
        for x in e["monitores"]:
            interna = x in dentro
            x["disabled"] = modo == ("externa" if interna else "interna")
            x["mirrorOf"] = dentro[0]["name"] if modo == "duplicar" and not interna else "none"
    for m in re.finditer(r"hl\.monitor\(\{(.*?)\}\)", codigo):
        c = dict(re.findall(r"(\w+) = '?([^',]+?)'?(?:,| *$)", m[1].strip()))
        x = next(x for x in e["monitores"] if x["name"] == c["output"])
        if "disabled" in c:
            x["disabled"] = c["disabled"] == "true"
        x["mirrorOf"] = c.get("mirror", "none")
        r = re.fullmatch(r"(\d+)x(\d+)@([\d.]+)", c.get("mode", ""))
        if r:
            x.update(width=int(r[1]), height=int(r[2]), refreshRate=float(r[3]))
        if re.fullmatch(r"[\d.]+", c.get("scale", "")):
            x["scale"] = float(c["scale"])
        r = re.fullmatch(r"(-?\d+)x(-?\d+)", c.get("position", ""))
        if r:
            x.update(x=int(r[1]), y=int(r[2]))


def correr(yo, a, e):
    t = " ".join(a)
    if yo == "hyprctl":
        if a[0] == "monitors":
            print(json.dumps([m for m in e["monitores"] if "all" in a or not m["disabled"]]))
        elif a[0] == "eval":
            _lua(e, a[1])
            print("ok")
        elif a[0] == "clients":
            print(json.dumps(e["ventanas"]))
        elif a[0] == "activewindow":
            print(json.dumps(e["ventanas"][0] if e["ventanas"] else {}))
        else:
            print("ok" if a[0] == "hyprsunset" else "{}")
    elif yo == "nmcli":
        campos = a[a.index("-f") + 1] if "-f" in a else ""
        todas = [*[(n, "802-11-wireless") for n in e["guardadas"]], *[(n, "wireguard") for n in e["vpns"]]]
        if a[:2] == ["radio", "wifi"]:
            if len(a) > 2:
                e["wifi"] = a[2] == "on"
            print("enabled" if e["wifi"] else "disabled")
        elif "wifi connect" in t:
            if a[-1] not in [c[0] for c in e["cerca"]]:
                sys.exit("Error: No network with SSID found.")
            e["conectada"] = a[-1]
        elif "wifi list" in t:
            for n, s, clave in e["cerca"] if e["wifi"] else []:
                d = {"ACTIVE": "yes" if n == e["conectada"] else "no", "SIGNAL": str(s), "SECURITY": clave, "SSID": n.replace(":", "\\:")}
                print(":".join(d[c] for c in campos.split(",")))
        elif campos == "802-11-wireless.ssid":
            for u in a[a.index("show") + 1:]:
                print(campos + ":" + bytes.fromhex(u).decode().replace(":", "\\:"))
        elif "connection show" in t:
            for n, tipo in todas:
                if "--active" not in a or e["vpns"].get(n) or n == e["conectada"]:
                    print({"TYPE,NAME": f"{tipo}:{n}", "TYPE,UUID,NAME": f"{tipo}:{n.encode().hex()}:perfil de {n}", "NAME,TYPE": f"{n}:{tipo}", "NAME": n}[campos])
        elif a[:2] in (["connection", "up"], ["connection", "down"]):
            e["vpns"][a[-1]] = a[1] == "up"
        elif a[:2] == ["connection", "delete"]:
            e["vpns"].pop(a[-1], None)
            e["guardadas"] = [n for n in e["guardadas"] if n != a[-1] and n.encode().hex() not in a[3:]]
        elif a[-1] == "general":
            print(e["internet"])
        elif a[-1] == "device":
            print("\n".join({"TYPE,STATE": ["wifi:connected", *(["ethernet:connected"] if e["cable"] else [])], "DEVICE,TYPE": ["wlan0:wifi"]}.get(campos, [])))
    elif yo == "bluetoothctl":
        a = a[2:] if a[0] in ("--timeout", "--agent") else a
        a = a[2:] if a[0] == "--timeout" else a
        x = e["aparatos"].get(a[1]) if len(a) > 1 else None
        if a[0] == "show":
            print(f"Powered: {'yes' if e['bt'] else 'no'}")
        elif a[0] == "power":
            e["bt"] = a[1] == "on"
        elif a[0] == "devices":
            print("\n".join(f"Device {m} {d['nombre']}" for m, d in e["aparatos"].items()))
        elif a[0] == "info" and x:
            si = lambda v: "yes" if v else "no"  # noqa: E731
            print(f"\tName: {x['nombre']}\n\tClass: {x['clase']}\n\tIcon: {x['icono']}\n\tPaired: {si(x['emparejado'])}\n\tConnected: {si(x['conectado'])}"
                  + (f"\n\tBattery Percentage: 0x50 ({x['bateria']})" if x["bateria"] else ""))
        elif a[0] in ("connect", "disconnect") and x and e["bt"]:
            x["conectado"] = a[0] == "connect"
        elif a[0] == "pair" and x:
            x["emparejado"] = True
        elif a[0] == "remove":
            e["aparatos"].pop(a[1], None)
    elif yo == "pactl":
        que = "salidas" if t.endswith(("sinks", "sink")) else "entradas"
        print(json.dumps(e[que], ensure_ascii=False) if "list" in a else next(x["name"] for x in e[que] if x["properties"]["object.id"] == e[que[:-1]]))
    elif yo == "wpctl":
        micro = "SOURCE" in t
        if a[0] == "inspect":
            print(f"id {e['entrada' if micro else 'salida']}, type PipeWire:Interface:Node")
        elif a[0] == "get-volume":
            print(f"Volume: {e['vol']:.2f}" + (" [MUTED]" if e["mudo_micro" if micro else "mudo"] else ""))
        elif a[0] == "set-volume":
            e["vol"] = float(a[-1])
        elif a[0] == "set-mute":
            e["mudo_micro" if micro else "mudo"] = a[-1] == "1"
        elif a[0] == "set-default":
            e["salida" if a[1] in [x["properties"]["object.id"] for x in e["salidas"]] else "entrada"] = a[1]
    elif yo == "brightnessctl":
        if "set" in a:
            e["brillo"] = int(a[-1].rstrip("%"))
        print(f"pantalla,backlight,{e['brillo']},{e['brillo']}%,100")
    elif yo == "powerprofilesctl":
        if a[0] == "set":
            e["perfil"] = a[1]
        print("\n".join(f"{'*' if p == e['perfil'] else ' '} {p}:\n    CpuDriver:\tamd_pstate" for p in ("performance", "balanced", "power-saver"))
              if a[0] == "list" else e["perfil"])
    elif yo == "rfkill":
        if a[0] in ("block", "unblock"):
            e["avion"] = a[0] == "block"
        s = "blocked" if e["avion"] else "unblocked"
        print(f"bluetooth {s} unblocked\nwlan {s} unblocked" if "TYPE" in t else f"{s}\n{s}")
    elif yo == "systemd-run":
        u = next(x[7:] for x in a if x.startswith("--unit="))
        i = next(i for i, x in enumerate(a) if not x.startswith("--"))
        e["unidades"][u] = a[i:]
    elif yo == "systemctl":
        u = a[-1].rsplit(".", 1)[0]
        if "is-active" in a:
            sys.exit(0 if u in e["unidades"] else 3)
        if "show" in a:
            print("ActiveState=" + ("active" if a[a.index("show") + 1] in e["unidades"] else "inactive"))
        elif "stop" in a:
            e["unidades"].pop(a[a.index("stop") + 1].rsplit(".", 1)[0], None)
        elif "start" in a:                                    # la vuelta automática: corre la orden que se programó
            guardar(e)
            r = subprocess.run(e["unidades"][u], capture_output=True).returncode
            e.clear()
            e.update(leer())
            sys.exit(r)
    elif yo in ("pgrep", "pkill"):
        hay = {"hyprsunset": e["luz"], "wf-recorder": e.get("grabando", False)}.get(a[-1], False)
        if yo == "pkill" and a[-1] == "hyprsunset":
            e["luz"] = False
        sys.exit(0 if hay else 1)
    elif yo == "hyprsunset":
        e["luz"] = True
    elif yo == "lsblk":
        print(json.dumps({"blockdevices": [
            {"name": "sda", "path": "/dev/sda", "size": 1, "type": "disk", "rm": False, "tran": "nvme", "children": [
                {"name": "sda1", "path": "/dev/sda1", "size": 9, "mountpoints": ["/"], "label": "raiz", "type": "part"}]},
            {"name": "sdb", "path": "/dev/sdb", "size": 1, "type": "disk", "rm": True, "tran": "usb", "children": [
                {"name": "sdb1", "path": "/dev/sdb1", "size": 9, "mountpoints": ["/run/media/x/FOTOS"], "label": "FOTOS", "type": "part"}]}]}))
    elif yo in ("playerctl", "slurp", "grim", "nvidia-smi", "pkexec", "sudo", "xdg-mime"):
        sys.exit(1)


def leer():
    return json.loads(open(ESTADO, encoding="utf-8").read())


def guardar(e):
    with open(f"{ESTADO}.{os.getpid()}", "w", encoding="utf-8") as f:
        json.dump(e, f, ensure_ascii=False)
    os.replace(f"{ESTADO}.{os.getpid()}", ESTADO)


if __name__ == "__main__" and ESTADO:
    import fcntl
    import time
    yo, args = os.path.basename(sys.argv[0]), sys.argv[1:]
    tarda = leer()["tarda"].get(yo, 0)
    if tarda:
        time.sleep(tarda)
    # «start» corre otra orden que también usa estos programas: no puede quedarse con el candado
    candado = open(f"{ESTADO}.candado", "w")
    if not (yo == "systemctl" and "start" in args):
        fcntl.flock(candado, fcntl.LOCK_EX)
    e = leer()
    antes = json.dumps(e)
    try:
        correr(yo, args, e)
    finally:
        if yo in ("systemctl", "qs", "hyprlock", "loginctl", "pkexec", "sudo", "nmcli", "bluetoothctl") and not {"show", "is-active", "list", "info", "devices"} & set(args):
            e["log"].append([yo, *args])
        if json.dumps(e) != antes:
            guardar(e)
