# SPDX-License-Identifier: GPL-3.0-or-later
"""F18: qué sesiones ofrece la pantalla de entrada y cuál viene marcada (04 §6.2). Carga el Main.qml de verdad con las
listas de SDDM de mentira, sin ventana. Con AUNORI_CAPTURAS=carpeta deja ahí una imagen de la lista."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
QML = next((x for x in ("/usr/lib/qt6/bin/qml", shutil.which("qml6")) if x and os.path.exists(x)), None)
FOTOS = os.environ.get("AUNORI_CAPTURAS", "")
NOMBRES = {"aunori": "Aunori", "aunori-respaldo": "Aunori: fallback session", "hyprland": "Hyprland", "niri": "Niri",
           "hyprland-uwsm": "Hyprland (uwsm-managed)", "plasma": "Plasma (Wayland)", "gnome": "GNOME"}
TODAS = ["aunori-respaldo", "aunori", "hyprland-uwsm", "hyprland", "niri", "plasma"]
ARNES = """import QtQuick
import QtQuick.Window
Window {
    id: w
    width: @ANCHO@; height: @ALTO@; visible: true
    readonly property var lista: @LISTA@
    property bool primaryScreen: true
    QtObject { id: config; property string fondoImagen: "@FONDO@"; property color fondo: "#18130f"; property color vidrio: "#1c1611"
        property color acento: "#c96a35"; property color acento2: "#daaa40"; property color texto_fuerte: "#f7efe3"
        property color texto_secundario: "#a8977f"; property color error: "#e0684e"; property color aviso: "#f2af48"
        property string idioma: "@IDIOMA@"; property string sesion: "@AJUSTE@" }
    QtObject { id: sddm; signal loginFailed(); signal loginSucceeded(); signal informationMessage(string texto); function login(u, c, s) {} }
    QtObject { id: keyboard; property bool capsLock: false }
    QtObject { id: userModel; property string lastUser: "ana"; property int count: 1; function index(a, b) { return a } function data(i, r) { return "Ana" } }
    QtObject { id: sessionModel; property int lastIndex: w.lista.findIndex(x => x[0] === "@ULTIMA@")
        function rowCount() { return w.lista.length }
        function index(a, b) { return a }
        function data(i, r) { return r === Qt.UserRole + 2 ? "/usr/share/wayland-sessions/" + w.lista[i][0] + ".desktop" : w.lista[i][1] } }
    Loader { id: l; anchors.fill: parent; source: "file://@MAIN@" }
    Timer { id: reloj; property int paso: 0; interval: @ESPERA@; running: true; repeat: true
        onTriggered: {
            const m = l.item, de = v => v.map(x => x.nombre)
            if (!m) { console.log("SALE {}"); Qt.quit(); return }
            if (paso === 0) { m.listaAbierta = true; if (@ABRE@) m.otrasAbiertas = true }
            if (paso++ === 0 && "@FOTO@") return
            const fin = () => { console.log("SALE " + JSON.stringify({ aLaVista: de(m.aLaVista), otras: de(m.otras), marcada: m.elegida.archivo, desplegada: m.otrasAbiertas })); Qt.quit() }
            stop()
            if ("@FOTO@") m.grabToImage(r => { r.saveToFile("@FOTO@"); fin() }); else fin()
        } }
}
"""


def entrada(hay, ultima="", ajuste="", idioma="es", foto="", alto=1080, abre=False):
    with tempfile.TemporaryDirectory(prefix="aunori-f18-") as t:
        s = ARNES
        foto = f"{FOTOS}/{foto}.png" if FOTOS and foto else ""
        fondo = "/var/lib/aunori/entrada/fondo.png" if foto else ""
        for k, v in {"LISTA": json.dumps([[x, NOMBRES[x]] for x in hay]), "ULTIMA": ultima, "AJUSTE": ajuste, "IDIOMA": idioma, "FOTO": foto, "FONDO": fondo,
                     "MAIN": REPO / "sistema/sddm/aunori/Main.qml", "ESPERA": 1500 if foto else 1, "ANCHO": alto * 16 // 9, "ALTO": alto,
                     "ABRE": "true" if abre else "false"}.items():
            s = s.replace(f"@{k}@", str(v))
        Path(t, "arnes.qml").write_text(s)
        r = subprocess.run([QML, f"{t}/arnes.qml"], capture_output=True, text=True, timeout=40, env={
            **os.environ, "QT_QPA_PLATFORM": "offscreen", "QT_LOGGING_RULES": "*.debug=true;qt.*=false", "QT_FORCE_STDERR_LOGGING": "1",
            "QT_QUICK_BACKEND": "" if foto else "software", "XDG_CACHE_HOME": t, "XDG_CONFIG_HOME": t})
    dice = r.stdout + r.stderr
    sale = [x.split("SALE ", 1)[1] for x in dice.splitlines() if "SALE " in x]
    assert sale, dice[-1500:]
    raros = [x for x in dice.splitlines() if "Main.qml" in x and ("Error" in x or "Unable" in x)]
    assert not raros, raros[:3]
    return json.loads(sale[0])


def las_dos_de_aunori_a_la_vista():
    r = entrada(TODAS, foto="lista")
    assert r["aLaVista"] == ["Aunori", "Sesión de respaldo"], r
    assert r["otras"] == ["Hyprland", "Hyprland (uwsm-managed)", "Niri", "Plasma (Wayland)"], r
    assert r["marcada"] == "aunori" and not r["desplegada"], r


def ninguna_otra_viene_marcada():
    for ultima in TODAS:
        r = entrada(TODAS, ultima=ultima)
        assert r["marcada"] == "aunori", (ultima, r)


def el_respaldo_solo_si_se_eligio_en_ajustes():
    assert entrada(TODAS, ultima="niri", ajuste="aunori-respaldo")["marcada"] == "aunori-respaldo"


def sin_el_modulo_hyprland_y_plasma():
    r = entrada(["hyprland-uwsm", "hyprland", "gnome", "plasma"], ultima="gnome")
    assert r["aLaVista"] == ["Hyprland", "Plasma (Wayland)"] and r["otras"] == ["Hyprland (uwsm-managed)", "GNOME"], r
    assert r["marcada"] == "gnome" and r["desplegada"], "sin la sesión de respaldo, la última que se usó, y se ve cuál es"


def sin_nada_conocido_se_ven_todas():
    r = entrada(["gnome", "niri"], ultima="niri")
    assert r["aLaVista"] == [] and r["otras"] == [] and r["marcada"] == "niri", r


def en_ingles_y_en_pantalla_baja():
    r = entrada(TODAS, idioma="en", foto="lista-abierta-baja", alto=720, abre=True)
    assert r["aLaVista"] == ["Aunori", "Fallback session"], r


CASOS = [f for f in list(globals().values()) if callable(f) and getattr(f, "__module__", "") == __name__ and f.__name__.islower() and f is not entrada]


@unittest.skipUnless(QML, "falta qt6-declarative")
class Sesiones(unittest.TestCase):
    def test_todos_los_casos(self):
        def corre(f):
            try:
                f()
                return f.__name__, ""
            except Exception as e:  # noqa: BLE001 — cualquier tropiezo es una falla del caso
                return f.__name__, f"{type(e).__name__}: {e}"[:1500]
        with ThreadPoolExecutor(4) as ex:
            for nombre, mal in ex.map(corre, [f for f in CASOS if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]]):
                print(f"  {'MAL ' if mal else 'bien'} {nombre.replace('_', ' ')}", flush=True)
                with self.subTest(nombre):
                    self.assertEqual(mal, "")


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])
