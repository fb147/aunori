#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Pruebas unitarias del motor (07 §8). Corren en carpetas temporales: no tocan los
datos de la persona ni el sistema (AUNORI_SIN_SISTEMA=1)."""

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
TMP = tempfile.mkdtemp(prefix="aunori-f04-")
RUNTIME_REAL = os.environ.get("XDG_RUNTIME_DIR", "")
for v in ("XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME"):
    os.environ[v] = os.path.join(TMP, v.lower())
os.environ["XDG_RUNTIME_DIR"] = os.path.join(TMP, "run")
os.environ["AUNORI_SIN_SISTEMA"] = "1"
os.environ["AUNORI_IDIOMA"] = "es"
sys.dont_write_bytecode = True
sys.path.insert(0, str(RAIZ / "motor"))

from aunori import acciones, datos, orden, registro  # noqa: E402

# Una acción falsa: un número en memoria, con fallas a pedido.
_ESTADO = {"v": 10, "romper": False, "mentir": False}


def _validar(args):
    if len(args) != 1 or not args[0].isdigit():
        raise ValueError("Di un número.")
    return int(args[0])


def _aplicar(v):
    if _ESTADO["romper"]:
        raise KeyError("explotó")   # un error de programación, no un mensaje (RuntimeError sí lo es)
    if not _ESTADO["mentir"]:
        _ESTADO["v"] = v


acciones.accion(id="prueba.libre", area="prueba", orden="libre", resumen="Número",
                uso="<n>", validar=_validar, leer=lambda: _ESTADO["v"], aplicar=_aplicar,
                verificar=lambda v: _ESTADO["v"] == v)
acciones.AREAS["prueba"] = "prueba"
sys.modules["aunori.prueba"] = type(sys)("aunori.prueba")


def correr(*argv):
    r, codigo = orden.correr(list(argv))
    return r, codigo


class Contrato(unittest.TestCase):
    def setUp(self):
        _ESTADO.update(v=10, romper=False, mentir=False)

    def test_cinco_pasos_y_registro(self):
        r, c = correr("prueba", "libre", "42", "--origen", "shell")
        self.assertTrue(r.ok); self.assertEqual(c, 0)
        self.assertEqual(_ESTADO["v"], 42)
        l = registro.buscar(r.datos["registro"])
        self.assertEqual((l["accion"], l["valor"], l["anterior"], l["origen"], l["ok"]), ("prueba.libre", 42, 10, "shell", True))

    def test_validar_dice_que_hacer(self):
        r, c = correr("prueba", "libre", "x")
        self.assertFalse(r.ok); self.assertEqual(c, 1); self.assertIn("número", r.mensaje)

    def test_nunca_dice_hecho_sin_comprobar(self):
        _ESTADO["mentir"] = True
        r, c = correr("prueba", "libre", "7")
        self.assertFalse(r.ok); self.assertIn("no quedó aplicado", r.mensaje)

    def test_error_inesperado_corto_y_traza_al_registro(self):
        _ESTADO["romper"] = True
        r, _ = correr("prueba", "libre", "7")
        self.assertFalse(r.ok); self.assertIn("Registro", r.mensaje)
        self.assertIn("explotó", registro.buscar(r.datos["registro"])["traza"])

    def test_simular_no_cambia(self):
        r, _ = correr("prueba", "libre", "99", "--simular")
        self.assertTrue(r.ok); self.assertTrue(r.datos["simulado"]); self.assertEqual(_ESTADO["v"], 10)

    def test_simular_no_hace_nada_en_ninguna_orden(self):
        """«apps al-entrar --simular» abría las apps de verdad."""
        from unittest import mock
        acciones.cargar_todo()
        corridas = []
        with mock.patch.dict(sys.modules["aunori.preferencias"].LECTURAS, {"al-entrar": corridas.append}):
            r, _ = correr("apps", "al-entrar", "--simular")
        self.assertTrue(r.ok and r.datos.get("simulado"), r.mensaje); self.assertEqual(corridas, [])
        ordenes = {o for m in list(sys.modules.values()) if (m.__name__ if m else "").startswith("aunori.") for o in (getattr(m, "LECTURAS", None) or {})}
        con_contrato = {o for _, o in acciones.HACEN}
        self.assertEqual(sorted(ordenes - acciones.CON_EFECTO - acciones.SOLO_LEEN - con_contrato), [], "di si hace algo (CON_EFECTO) o solo lee (SOLO_LEEN)")

    def test_origen_desconocido_mal_escrito(self):
        r, c = correr("prueba", "libre", "5", "--origen", "otro")
        self.assertFalse(r.ok); self.assertEqual(c, 2); self.assertEqual(_ESTADO["v"], 10)

    def test_deshacer_en_cadena(self):
        correr("prueba", "libre", "20"); correr("prueba", "libre", "30")
        self.assertTrue(correr("accion", "deshacer")[0].ok); self.assertEqual(_ESTADO["v"], 20)
        self.assertTrue(correr("accion", "deshacer")[0].ok); self.assertEqual(_ESTADO["v"], 10)

    def test_deshacer_por_id_una_sola_vez(self):
        r, _ = correr("prueba", "libre", "50")
        id_ = r.datos["registro"]
        self.assertTrue(correr("accion", "deshacer", id_)[0].ok)
        r2, c = correr("accion", "deshacer", id_)
        self.assertFalse(r2.ok); self.assertIn("ya se deshizo", r2.mensaje)

    def test_arrastre_no_se_registra(self):
        antes = len(registro.leer())
        correr("prueba", "libre", "11", "--arrastre")
        self.assertEqual(len(registro.leer()), antes)

    def test_deshacer_un_deslizador_vuelve_a_donde_empezo(self):
        """Al soltarlo, lo que se ve ya cambió: sin «--antes» se anotaba 84 → 84 y Deshacer no hacía nada."""
        correr("prueba", "libre", "84", "--arrastre")
        r, _ = correr("prueba", "libre", "84", "--antes=10", "--origen", "shell")
        self.assertEqual((r.datos["anterior"], r.datos["valor"]), (10, 84))
        self.assertTrue(correr("accion", "deshacer", r.datos["registro"])[0].ok); self.assertEqual(_ESTADO["v"], 10)

    def test_todo_deslizador_en_vivo_dice_de_donde_partio(self):
        faltan = []
        for f in (RAIZ / "shell" / "superficies").rglob("*.qml"):
            lineas = f.read_text(encoding="utf-8").split("\n")
            for i, l in enumerate(lineas):
                if "onSoltado:" in l and any("onCambiado:" in x for x in lineas[max(0, i - 5):i]) and "--antes=" not in l:
                    faltan.append(f"{f.relative_to(RAIZ)}:{i + 1}")
        self.assertEqual(faltan, [])

    def test_origen_y_orden_mal_escritos(self):
        self.assertEqual(correr("prueba", "libre", "1", "--origen", "nadie")[1], 2)
        self.assertEqual(correr("nada", "x")[1], 2)
        self.assertEqual(correr("prueba")[1], 2)
        self.assertEqual(correr("prueba", "volar")[1], 2)


class Registro(unittest.TestCase):
    def test_rota_y_guarda_tres(self):
        viejo = registro.LIMITE
        registro.LIMITE = 2000
        try:
            for i in range(120):
                registro.anotar({"accion": "x", "ok": True, "mensaje": "m" * 40, "i": i})
            p = registro.ruta()
            self.assertTrue(p.with_name("acciones.log.3").exists())
            self.assertFalse(p.with_name("acciones.log.4").exists())
            self.assertLessEqual(p.stat().st_size, 2000 + 400)
        finally:
            registro.LIMITE = viejo


class Datos(unittest.TestCase):
    def test_fabrica_y_guardar(self):
        v, aviso = datos.cargar("ajustes")
        self.assertIn(aviso, ("nuevo", ""))
        v["apariencia"]["paisaje"] = "mar"
        datos.guardar("ajustes", v)
        self.assertEqual(datos.cargar("ajustes")[0]["apariencia"]["paisaje"], "mar")

    def test_rechaza_lo_que_no_cumple_el_esquema(self):
        v, _ = datos.cargar("ajustes")
        v["apariencia"]["paisaje"] = "luna"
        with self.assertRaises(datos.DatosInvalidos):
            datos.guardar("ajustes", v)

    def test_danado_usa_la_ultima_copia_buena(self):
        v, _ = datos.cargar("ajustes")
        v["apariencia"]["paisaje"] = "bosque"
        datos.guardar("ajustes", v)
        datos.ruta("ajustes").write_text("{ esto no es json")
        v2, aviso = datos.cargar("ajustes")
        self.assertEqual((aviso, v2["apariencia"]["paisaje"]), ("restaurado", "bosque"))
        self.assertEqual(datos.reparar("ajustes"), "restaurado")
        self.assertEqual(datos.cargar("ajustes")[1], "")

    def test_completa_lo_que_falta(self):
        datos.ruta("ajustes").write_text(json.dumps({"version": 1, "apariencia": {"paisaje": "mar"}}))
        v, aviso = datos.cargar("ajustes")
        self.assertEqual((aviso, v["apariencia"]["paisaje"], v["apariencia"]["efectos"]), ("", "mar", "fuerte"))

    def test_migra_con_copia(self):
        datos.MIGRACIONES["prueba"] = {1: lambda d: {**d, "nuevo": True}}
        esq = RAIZ / "plantillas" / "esquemas" / "prueba.json"
        esq.write_text(json.dumps({"type": "object", "properties": {"version": {"type": "integer", "const": 2}}}))
        try:
            datos.ruta("prueba").write_text(json.dumps({"version": 1}))
            v, aviso = datos.cargar("prueba")
            self.assertEqual((aviso, v["version"], v["nuevo"]), ("migrado", 2, True))
            self.assertTrue(list(datos.dir_copias().glob("prueba.*.antes-de-migrar.json")))
        finally:
            esq.unlink()


class Apariencia(unittest.TestCase):
    def test_un_paisaje_que_ya_no_se_ofrece_se_sigue_leyendo(self):
        """«Cielo» se turnaba en la 0.1.0: con él puesto, la actualización se detenía a la mitad."""
        from aunori import apariencia
        a = apariencia.ajustes()
        antes = json.loads(json.dumps(a))
        self.addCleanup(datos.guardar, "ajustes", antes)
        for x in json.loads((RAIZ / "plantillas/esquemas/ajustes.json").read_text(encoding="utf-8"))["properties"]["apariencia"]["properties"]["paisaje"]["enum"]:
            a["apariencia"]["paisaje"] = x
            datos.guardar("ajustes", a)
            r = apariencia.estado([])
            self.assertTrue(r.ok and r.datos["paisaje"] == x, x)
            self.assertIn(apariencia._paisaje(["siguiente"]), apariencia.PAISAJES, x)

    def test_paisaje_cumple_el_contrato_y_se_deshace(self):
        r, _ = correr("apariencia", "paisaje", "mar")
        self.assertTrue(r.ok, r.mensaje)
        kitty = Path(os.environ["XDG_CONFIG_HOME"]) / "kitty" / "aunori-colores.conf"
        self.assertTrue(kitty.exists())
        r, _ = correr("accion", "deshacer")
        self.assertTrue(r.ok, r.mensaje)

    def test_catalogo_completo(self):
        r, _ = correr("accion", "catalogo")
        ids = {f["id"] for f in r.datos["acciones"]}
        self.assertTrue({"son.vol", "apa.paisaje", "apa.variante", "apa.hora"} <= ids)
        for f in r.datos["acciones"]:
            self.assertTrue(f["orden"].startswith("aunori ") and f["resumen"])


class TeclasDelEquipo(unittest.TestCase):
    """Música y luz del teclado: lo que hacen sus teclas (09 §5.6), con aparatos de mentira."""

    def test_musica_va_a_quien_suena(self):
        from aunori import sonando
        pedidos = []

        def falso(*a):
            if a[:2] == ("-a", "status"):
                return lista
            pedidos.append(a)
            return ""
        lista = "navegador.1\tPaused\nmusica\tPlaying\nvideo\tStopped\n"
        self.assertTrue(sonando.mandar("alternar", falso))
        self.assertEqual(pedidos.pop(), ("-p", "musica", "play-pause"))        # antes, el primero de la lista: el navegador
        self.assertTrue(sonando.mandar("pausa", falso))
        self.assertEqual(pedidos.pop(), ("-p", "musica", "pause"))
        lista = "video\tStopped\nnavegador.1\tPaused\n"
        sonando.mandar("siguiente", falso)
        self.assertEqual(pedidos.pop(), ("-p", "navegador.1", "next"))
        sonando.mandar("pausa", falso)
        self.assertEqual(pedidos, [])                                          # «pausa» nunca reanuda
        lista = ""
        self.assertFalse(sonando.mandar("alternar", falso))

    def test_luz_del_teclado(self):
        from aunori import equipo
        with tempfile.TemporaryDirectory() as t:
            led = Path(t) / "equipo::kbd_backlight"
            led.mkdir()
            (led / "max_brightness").write_text("3\n")
            (led / "brightness").write_text("1\n")
            antes = equipo.LUCES, equipo.ejecutar, equipo.interfaz
            equipo.LUCES = Path(t)
            equipo.ejecutar = lambda o, **k: ((led / "brightness").write_text(o[-1]), subprocess.CompletedProcess(o, 0, "", ""))[1]
            equipo.interfaz = lambda *a: None
            try:
                for pide, queda in (("subir", "2"), ("subir", "3"), ("subir", "3"), ("bajar", "2"), ("alternar", "0"), ("bajar", "0"), ("alternar", "3"), ("40", "1")):
                    v = equipo._validar_luz_teclado([pide])
                    equipo._poner_luz_teclado(v)
                    self.assertEqual((led / "brightness").read_text(), queda, pide)
                    self.assertTrue(equipo._quedo_luz_teclado(v), pide)
                with self.assertRaises(ValueError):
                    equipo._validar_luz_teclado(["mucho"])
            finally:
                equipo.LUCES, equipo.ejecutar, equipo.interfaz = antes


ENV_REAL = {**os.environ, "XDG_RUNTIME_DIR": RUNTIME_REAL}   # PipeWire vive en el runtime real


@unittest.skipUnless(subprocess.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"], capture_output=True,
                                    env=ENV_REAL).returncode == 0, "sin PipeWire")
class AbrirAparte(unittest.TestCase):
    """Lo que se abre para la persona no vive en el servicio que lo pide (02 §2.3)."""

    def test_va_en_su_propio_scope(self):
        from aunori import base
        antes = os.environ.pop("AUNORI_SIN_SISTEMA", None), os.environ.get("XDG_RUNTIME_DIR"), shutil.which
        with tempfile.TemporaryDirectory() as t:
            try:
                os.environ["XDG_RUNTIME_DIR"] = t
                shutil.which = lambda x: "/usr/bin/" + x
                self.assertEqual(base.aparte(["kate"]), ["kate"])                       # sin systemd de usuario, tal cual
                (Path(t) / "systemd").mkdir()
                (Path(t) / "systemd/private").touch()
                self.assertEqual(base.aparte(["kate", "a b"])[-3:], ["--", "kate", "a b"])
                self.assertIn("--scope", base.aparte(["kate"]))
                os.environ["AUNORI_SIN_SISTEMA"] = "1"
                self.assertEqual(base.aparte(["kate"]), ["kate"])
            finally:
                shutil.which = antes[2]
                for k, v in (("AUNORI_SIN_SISTEMA", antes[0]), ("XDG_RUNTIME_DIR", antes[1])):
                    os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def test_con_el_tema_de_la_sesion(self):
        from aunori import base
        de_qt = ("QT_QPA_PLATFORMTHEME", "QS_ICON_THEME", "AUNORI_QT", "QT_PLUGIN_PATH", "AUNORI_QT_PLUGINS")
        antes = {k: os.environ.pop(k, None) for k in de_qt}      # la sesión desde la que se prueba puede traerlas
        os.environ["QT_QPA_PLATFORMTHEME"], os.environ["QS_ICON_THEME"] = "", "breeze"     # como en el servicio de la interfaz
        self.assertEqual(base.tema_qt(), "kde")            # una sesión abierta antes de qt6ct: sigue como estaba
        self.assertNotIn("QT_PLUGIN_PATH", base.entorno_qt())
        os.environ.update(AUNORI_QT="qt6ct", QT_PLUGIN_PATH="", AUNORI_QT_PLUGINS="/x/kiconthemes6")
        try:
            with tempfile.TemporaryFile() as sale:
                base.lanzar(["env"], salida=sale).wait(5)
                sale.seek(0)
                entorno = sale.read().decode()
            self.assertIn("QT_QPA_PLATFORMTHEME=qt6ct\n", entorno)
            self.assertIn("QT_PLUGIN_PATH=/x/kiconthemes6\n", entorno)
            self.assertNotIn("QS_ICON_THEME", entorno)
        finally:
            for k, v in antes.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


class Grabar(unittest.TestCase):
    """Grabar la pantalla (05 §12) con grabadores de mentira: el estado es el proceso, no un aviso."""

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.bin, self.antes = Path(self.t.name) / "bin", (os.environ["PATH"], os.environ.get("XDG_RUNTIME_DIR"), os.environ["HOME"])
        os.environ["HOME"] = self.t.name
        self.bin.mkdir()
        os.environ["PATH"] = f"{self.bin}:{self.antes[0]}"
        os.environ["XDG_RUNTIME_DIR"] = self.t.name
        # corridas con «&», las pruebas heredan SIGINT apagada, y un guion de bash ya no puede atenderla
        signal.signal(signal.SIGINT, signal.default_int_handler)
        for x in ("wf-recorder", "gpu-screen-recorder"):
            self.grabador(x)

    def tearDown(self):
        from aunori import captura
        if pid := captura._pid_grabacion():
            os.kill(pid, 9)
        os.environ["PATH"], os.environ["HOME"] = self.antes[0], self.antes[2]
        os.environ.pop("XDG_RUNTIME_DIR") if self.antes[1] is None else os.environ.__setitem__("XDG_RUNTIME_DIR", self.antes[1])
        self.t.cleanup()

    def grabador(self, nombre, cuerpo="trap 'exit 0' INT; while :; do sleep 0.05; done"):
        """Un grabador falso que se llama igual en la lista de procesos (exec -a)."""
        f = self.bin / nombre
        f.write_text(f"#!/bin/bash\n[ -n \"$OTRA\" ] || {{ export OTRA=1; exec -a {nombre} bash \"$0\" \"$@\"; }}\n{cuerpo}\n")
        f.chmod(0o755)

    def test_empieza_se_sabe_y_se_detiene(self):
        from aunori import captura
        r = captura.grabar(["empezar", "pantalla"])
        self.assertTrue(r.ok, r.mensaje)
        self.assertEqual(r.datos["grabador"], "gpu-screen-recorder")
        d = captura._grabacion()
        self.assertEqual(d["archivo"], r.datos["archivo"])
        self.assertTrue(captura.grabar(["empezar"]).ok)                 # ya graba: no empieza otra
        self.assertEqual(captura._pid_grabacion(), d["pid"])
        r = captura.grabar(["detener"])
        self.assertTrue(r.ok)
        self.assertIn(d["archivo"], r.mensaje)                          # dice dónde quedó
        self.assertEqual(captura._pid_grabacion(), 0)
        self.assertTrue(json.loads((Path(self.t.name) / "aunori/grabacion.json").read_text())["detenida"])

    def test_si_se_cae_no_dice_que_graba(self):
        from aunori import captura
        captura.grabar(["empezar", "pantalla"])
        os.kill(captura._pid_grabacion(), 9)
        for _ in range(50):
            if not captura._pid_grabacion():
                break
            time.sleep(0.02)
        self.assertEqual(captura._grabacion(), {})

    def test_un_numero_reusado_no_es_el_grabador(self):
        from aunori import base, captura
        (Path(self.t.name) / "aunori").mkdir(exist_ok=True)
        base.escribir_json(Path(self.t.name) / "aunori/grabacion.json", {"pid": os.getpid(), "archivo": "x.mp4", "desde": 1})
        self.assertEqual(captura._pid_grabacion(), 0)

    def test_si_uno_no_puede_graba_el_otro(self):
        from aunori import captura
        self.grabador("gpu-screen-recorder", "echo 'gsr error: failed to open encoder' >&2; echo 'despedida' >&2; exit 1")
        r = captura.grabar(["empezar", "pantalla"])
        self.assertEqual(r.datos["grabador"], "wf-recorder")
        captura.grabar(["detener"])
        self.grabador("wf-recorder", "exit 1")
        r = captura.grabar(["empezar", "pantalla"])
        self.assertFalse(r.ok)
        self.assertIn("failed to open encoder", r.mensaje)              # el motivo, no la última línea
        self.assertEqual(captura._pid_grabacion(), 0)


class Modulos(unittest.TestCase):
    """Los módulos y la actualización desde Ajustes (10 §6 y §8): cuáles están de verdad, y la terminal que los pone."""

    def setUp(self):
        from aunori import modulos
        self.m = modulos
        self.lanzado = []
        self._lanzar, modulos.lanzar = modulos.lanzar, lambda orden, **k: self.lanzado.append(orden)

    def tearDown(self):
        self.m.lanzar = self._lanzar

    def _unidad(self, nombre):
        p = Path(os.environ["XDG_CONFIG_HOME"]) / "systemd" / "user" / nombre
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch()
        self.addCleanup(p.unlink, missing_ok=True)
        return p

    def test_cuenta_lo_que_hay_no_lo_que_dice_el_registro(self):
        self.assertFalse(self.m.puesto("asistente"))
        self.assertEqual(self.m.para_actualizar(["reposo", "asistente"]), [], "los que se quitaron a mano no vuelven solos")
        self._unidad("aunori-asistente.service")
        self.assertEqual(self.m.para_actualizar([]), ["asistente"], "y el que se puso a mano se actualiza")
        self.assertEqual(self.m.para_actualizar(["asistente"]), ["asistente"])

    def test_cada_modulo_tiene_carpeta_nombre_y_como_saber_si_esta(self):
        en_disco = {p.parent.name for p in (RAIZ / "modulos").glob("*/instalar")}
        self.assertEqual(en_disco, set(self.m.ORDEN))
        self.assertEqual(en_disco, set(self.m.textos()))
        for x in self.m.ORDEN:
            self.assertTrue(x == "juegos" or x in self.m.EN_LA_CUENTA or (RAIZ / "modulos" / x / "archivos").is_file(), x)

    def test_solo_lo_de_la_lista(self):
        for malo in ([], ["otro"], ["raiz", "nvidia"], ["raiz; rm -rf ~"]):
            self.assertRaises(ValueError, self.m.validar, malo)
        self.assertRaises(ValueError, self.m.validar_preparar, ["cualquiera"])
        self.assertEqual(self.m.validar_preparar(["respaldo"]), "respaldo")

    def test_la_terminal_dice_si_salio_bien(self):
        for orden, dice, codigo in ((["true"], "Listo.", 0), (["sh", "-c", "exit 3"], "No terminó: lo de arriba dice por qué.", 3)):
            self.m.en_terminal("Título", "Qué va a hacer", orden)
            guion = self.lanzado[-1]
            guion = guion[guion.index("sh"):]
            r = subprocess.run(guion, input="\n", capture_output=True, text=True, timeout=10)
            self.assertEqual(r.returncode, codigo)
            self.assertTrue(r.stdout.startswith("Qué va a hacer") and dice in r.stdout, r.stdout)

    def test_instalar_uno_no_toca_lo_demas(self):
        self.m.instalar("asistente")
        self.assertEqual(self.lanzado[-1][-3:], [str(RAIZ / "instalar"), "--solo", "asistente"])
        simula = [str(RAIZ / "instalar"), "--simular", "--solo", "asistente"]
        reg = Path(os.environ["XDG_CONFIG_HOME"]) / "aunori" / "instalacion.json"
        self.assertFalse(reg.exists())
        self.assertEqual(subprocess.run(simula, capture_output=True, text=True, timeout=60).returncode, 1, "sin Aunori instalado no hay a qué agregarle")
        reg.parent.mkdir(parents=True, exist_ok=True)
        reg.write_text('{"version": 1, "modulos": []}', encoding="utf-8")
        self.addCleanup(reg.unlink)
        r = subprocess.run(simula, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("aunori-asistente.service", r.stdout)
        for ajeno in ("quickshell/aunori", "aunori-shell", "hyprctl", "Programas"):
            self.assertNotIn(ajeno, r.stdout)

    def test_la_inactividad_con_corriente_y_con_bateria(self):
        from aunori import preferencias
        e = {**preferencias.FABRICA["energia"]}
        self.assertNotIn("suspender-enchufado", preferencias.escribir_inactividad(e).read_text(), "de fábrica, enchufado no se duerme")
        t = preferencias.escribir_inactividad({**e, "suspender_enchufado": 30}).read_text()
        self.assertIn("timeout = 1800", t)
        for x in ("suspender-con-bateria", "suspender-enchufado", "hay-corriente"):
            self.assertTrue(os.access(RAIZ / "modulos" / "reposo" / x, os.X_OK), x)
        self.assertIn(subprocess.run([RAIZ / "modulos/reposo/hay-corriente"], timeout=10).returncode, (0, 3))


class Limpieza(unittest.TestCase):
    def test_quita_lo_a_medias_y_las_copias_de_mas(self):
        from aunori.base import state_dir
        est, cop = state_dir(), datos.dir_copias()
        shutil.rmtree(cop, ignore_errors=True)
        cop.mkdir(parents=True)
        viejo, nuevo, ajeno = est / ".arbitro.json.9slegm54", est / ".clima.json.abcd1234", est / ".paletas-de"
        for f in (viejo, nuevo, ajeno):
            f.write_text("{}")
        for f in (viejo, ajeno):
            os.utime(f, (time.time() - 7200,) * 2)
        for n in range(8):
            (cop / f"ajustes.2026121{n}-101010.danado.json").write_text("{}")
            (cop / f"2026-12-1{n}_101010").mkdir()
            (cop / f"2026-12-1{n}_101010" / "ajustes.json").write_text("{}")
        otros = [cop / "entornos.20250101-101010.danado.json", cop / "ajustes.bueno.json", cop / "ajustes.danado-visto", cop / "cosa mía.json"]
        for f in otros:
            f.write_text("{}")
        self.assertEqual(len(datos.limpiar()), 1 + 3 + 3)
        self.assertFalse(viejo.exists())
        self.assertTrue(nuevo.exists() and ajeno.exists() and all(f.exists() for f in otros))
        self.assertEqual(sorted(f.name[8:16] for f in cop.glob("ajustes.2*")), [f"2026121{n}" for n in range(3, 8)])
        self.assertEqual(len(list(cop.glob("2026-*"))), 5)
        self.assertEqual(datos.limpiar(), [])
        shutil.rmtree(cop)


class Volumen(unittest.TestCase):
    """La acción de ejemplo de F4, de verdad: cinco pasos, Deshacer y menos de 150 ms."""

    def test_volumen_real(self):
        aunori = str(RAIZ / "motor" / "bin" / "aunori")
        antes = json.loads(subprocess.run([aunori, "sonido", "estado", "--json"], capture_output=True, text=True, env=ENV_REAL).stdout)["datos"]["volumen"]
        nuevo = 30 if antes != 30 else 35
        mejor = None
        for _ in range(3):   # la mejor de tres: con el equipo ocupado (justo después de la galería) una sola medida engaña
            t0 = time.monotonic()
            p = subprocess.run([aunori, "sonido", "vol", str(nuevo), "--json", "--origen", "shell"], capture_output=True, text=True, env=ENV_REAL)
            ms = (time.monotonic() - t0) * 1000
            r = json.loads(p.stdout)
            self.assertTrue(r["ok"], r["mensaje"])
            p = subprocess.run([aunori, "accion", "deshacer", r["datos"]["registro"], "--json"], capture_output=True, text=True, env=ENV_REAL)
            self.assertTrue(json.loads(p.stdout)["ok"])
            mejor = ms if mejor is None else min(mejor, ms)
            if mejor < 150:
                break
        self.assertLess(mejor, 150, f"tardó {mejor:.0f} ms (la mejor de tres)")
        ahora = json.loads(subprocess.run([aunori, "sonido", "estado", "--json"], capture_output=True, text=True, env=ENV_REAL).stdout)["datos"]["volumen"]
        self.assertEqual(ahora, antes)


class ReabrirSesion(unittest.TestCase):
    """Captura, preferencia y reconstrucción de sesión al reiniciar o apagar."""

    def test_decodificar_y_preparar_filtra_juegos_y_duplicados(self):
        from aunori import reabrir
        self.assertEqual(reabrir.decodificar_espacio(205051), {"k": 1, "e": 5, "tipo": "grupo", "p": 5, "n": 1})
        self.assertEqual(reabrir.decodificar_espacio(1999992), {"k": 0, "e": 0, "tipo": "libre", "p": 0, "n": 2})
        self.assertIsNone(reabrir.decodificar_espacio(0))

        foto = {
            "entornos": {"entornos": [{"id": "trabajo", "numero": 5, "nombre": "Trabajo", "estado": "activo"}]},
            "elementos": {"elementos": [
                {"id": "proy-a", "entorno": "trabajo", "posicion": 4, "sigla": "CAS", "nombre": "Proyecto A", "carpeta": "/tmp/proy a"},
                {"id": "proy-b", "entorno": "trabajo", "posicion": 5, "sigla": "EA", "nombre": "Proyecto B", "carpeta": "/tmp/proy-b"},
            ]},
        }
        clientes = [
            {"address": "0x1", "mapped": True, "class": "kitty", "pid": 0, "workspace": {"id": 205041}},
            {"address": "0x2", "mapped": True, "class": "kitty", "pid": 0, "workspace": {"id": 205051}},
            {"address": "0x3", "mapped": True, "class": "firefox", "pid": 0, "workspace": {"id": 1999991}},
            {"address": "0x4", "mapped": True, "class": "firefox", "pid": 0, "workspace": {"id": 1999992}},
            {"address": "0x5", "mapped": True, "class": "game.exe", "pid": 0, "workspace": {"id": 3011}},
            {"address": "0x6", "mapped": True, "class": "steam_app_123", "pid": 0, "workspace": {"id": 3011}},
            {"address": "0x7", "mapped": True, "class": "org.quickshell", "pid": 0, "workspace": {"id": 1999991}},
        ]
        esc = {"pantallas": [{"nombre": "DP-9", "indice": 1, "entorno": 5, "foco": True, "lugar": {"tipo": "grupo", "posicion": 5, "escritorio": 1}}]}

        snap = reabrir.preparar(clientes=clientes, escritorios=esc, foto=foto)
        self.assertIsNotNone(snap)
        self.assertEqual(snap["siglas"], ["CAS", "EA"])
        self.assertEqual(snap["foco"]["p"], 5)
        clases = [v["clase"] for v in snap["ventanas"]]
        self.assertEqual(clases.count("kitty"), 2)
        self.assertNotIn("game.exe", clases)
        self.assertNotIn("steam_app_123", clases)
        self.assertNotIn("org.quickshell", clases)
        self.assertLessEqual(clases.count("firefox"), 1)
        self.assertIn("'/tmp/proy a'", snap["ventanas"][0]["cmd"])

        # Guardar y descartar
        reabrir.guardar_foto(snap)
        self.assertTrue(reabrir.ruta().exists())
        r = reabrir.descartar()
        self.assertTrue(r.ok)
        self.assertFalse(reabrir.ruta().exists())

        # Lua de retomar: cada ventana a la pantalla donde estaba, aunque hoy tenga otro número; si no está, a la principal
        lua2, n2 = reabrir.construir_lua_retomar(snap, ({"eDP-9": 0, "DP-9": 1}, 0), foto=foto)
        self.assertEqual(n2, snap["total"])
        self.assertIn("205041 silent", lua2)
        self.assertIn(f"QT_QPA_PLATFORMTHEME={reabrir.tema_qt()}", lua2)
        lua3, _ = reabrir.construir_lua_retomar(snap, ({"eDP-9": 0, "HDMI-9": 1, "DP-9": 2}, 0), foto=foto)
        self.assertIn("405041 silent", lua3)
        self.assertNotIn("205041 silent", lua3)
        lua1, n1 = reabrir.construir_lua_retomar(snap, ({"eDP-9": 0}, 0), foto=foto)
        self.assertEqual(n1, snap["total"])
        self.assertIn('"5041 silent', lua1)
        self.assertNotIn("205041 silent", lua1)
        # la de la laptop, hoy con otro conector y sin ser la principal: sus ventanas vuelven a ella
        lap = {**snap, "pantallas": [{**p, "salida": "eDP-7"} for p in snap["pantallas"]]}
        self.assertIn("205041 silent", reabrir.construir_lua_retomar(lap, ({"DP-9": 0, "eDP-9": 1}, 0), foto=foto)[0])
        vieja = {**snap, "pantallas": [{k: v for k, v in p.items() if k != "salida"} for p in snap["pantallas"]]}   # guardada por una versión sin nombres
        self.assertIn("205041 silent", reabrir.construir_lua_retomar(vieja, ({"eDP-9": 0, "DP-9": 1}, 0), foto=foto)[0])

    def test_validacion_sesion_reabrir(self):
        from aunori import reabrir
        reabrir.guardar_preferencia(False)
        self.assertFalse(reabrir.preferencia())
        reabrir.guardar_preferencia(True)
        self.assertTrue(reabrir.preferencia())

        r1, c1 = correr("sesion", "reiniciar", "reabrir", "--simular")
        self.assertTrue(r1.ok and c1 == 0, r1.mensaje)
        r2, c2 = correr("sesion", "apagar", "limpio", "--simular")
        self.assertTrue(r2.ok and c2 == 0, r2.mensaje)
        r3, c3 = correr("sesion", "salir", "--simular")
        self.assertTrue(r3.ok and c3 == 0, r3.mensaje)
        r4, c4 = correr("sesion", "reiniciar", "invalido", "--simular")
        self.assertFalse(r4.ok)
        self.assertEqual(c4, 1)


class FondoYPaletaImagen(unittest.TestCase):
    """Estilos independientes de fondo, atmósfera por entorno e imagen con paleta oscura."""

    def test_estilo_atmosfera_e_imagen_paleta(self):
        from PIL import Image
        img = Path(tempfile.gettempdir()) / "aunori-prueba-fondo.png"
        Image.new("RGB", (32, 32), (35, 130, 195)).save(img)
        try:
            r1, c1 = correr("apariencia", "fondo", "flujo")
            self.assertTrue(r1.ok and c1 == 0, r1.mensaje)
            r2, c2 = correr("apariencia", "atmosfera", "no")
            self.assertTrue(r2.ok and c2 == 0, r2.mensaje)
            r3, c3 = correr("apariencia", "atmosfera", "sí")
            self.assertTrue(r3.ok and c3 == 0, r3.mensaje)
            r4, c4 = correr("apariencia", "imagen", str(img))
            self.assertTrue(r4.ok and c4 == 0, r4.mensaje)
            tabla = Path(os.environ["XDG_CACHE_HOME"]) / "aunori" / "paletas" / "imagen-0.json"
            self.assertTrue(tabla.is_file())
            datos_t = json.loads(tabla.read_text(encoding="utf-8"))
            self.assertEqual(len(datos_t["pasos"]), 29)
            r5, c5 = correr("apariencia", "imagen", "quitar")
            self.assertTrue(r5.ok and c5 == 0, r5.mensaje)
            r6, c6 = correr("apariencia", "clima", "ninguno")
            self.assertTrue(r6.ok and c6 == 0, r6.mensaje)
            r7, c7 = correr("apariencia", "clima", "lluvia")
            self.assertTrue(r7.ok and c7 == 0, r7.mensaje)
            r8, c8 = correr("apariencia", "clima", "auto")
            self.assertTrue(r8.ok and c8 == 0, r8.mensaje)
            # Ciclo del día y cambio por hora
            from aunori import apariencia
            import datetime as dt
            esperado = [(8, "mar", "velo"), (12, "bosque", "flujo"), (16, "tierra", "seda"),
                        (19, "pradera", "seda"), (23, "mar", "bruma")]
            for h, pais_e, est_e in esperado:
                o = apariencia.objetivo_ritmo({"ritmo": "dia"}, dt.datetime(2026, 6, 15, h, 0))
                self.assertIsNotNone(o)
                self.assertEqual((o[0], o[1]), (pais_e, est_e))
            r9, c9 = correr("apariencia", "ritmo", "dia")
            self.assertTrue(r9.ok and c9 == 0, r9.mensaje)
            r10, c10 = correr("apariencia", "ritmo", "hora")
            self.assertTrue(r10.ok and c10 == 0, r10.mensaje)
            r11, c11 = correr("apariencia", "ritmo", "manual")
            self.assertTrue(r11.ok and c11 == 0, r11.mensaje)
        finally:
            img.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main(verbosity=1)
