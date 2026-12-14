#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Pruebas unitarias del motor (07 §8). Corren en carpetas temporales: no tocan los
datos de la persona ni el sistema (AUNORI_SIN_SISTEMA=1)."""

import json
import os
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
    def test_paisaje_cumple_el_contrato_y_se_deshace(self):
        r, _ = correr("apariencia", "paisaje", "montana")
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


ENV_REAL = {**os.environ, "XDG_RUNTIME_DIR": RUNTIME_REAL}   # PipeWire vive en el runtime real


@unittest.skipUnless(subprocess.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"], capture_output=True,
                                    env=ENV_REAL).returncode == 0, "sin PipeWire")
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


if __name__ == "__main__":
    unittest.main(verbosity=1)
