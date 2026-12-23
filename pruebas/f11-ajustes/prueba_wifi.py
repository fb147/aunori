#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Unirse a una red Wi-Fi oculta o con usuario y contraseña (05 §4): lo que se pide, cómo se guarda y qué se dice cuando
no entra. Con un NetworkManager de mentira: no cambia ninguna red."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-wifi-"))
for k, d in (("HOME", "h"), ("XDG_RUNTIME_DIR", "r"), ("XDG_STATE_HOME", "s"), ("XDG_CONFIG_HOME", "c")):
    (T / d).mkdir()
    os.environ[k] = str(T / d)
os.environ["AUNORI_SIN_SISTEMA"] = "1"
sys.path.insert(0, str(RAIZ / "motor"))
from aunori import idioma, wifi as W  # noqa: E402


def de(**k) -> dict:
    return W.leer(json.dumps(k))


class Pedido(unittest.TestCase):
    def test_lo_que_falta_se_dice(self) -> None:
        for malo in ("", "[]", "{}", '{"red": "  "}'):
            self.assertRaises(ValueError, W.leer, malo)
        self.assertRaises(ValueError, de, red="x" * 33)
        self.assertRaises(ValueError, de, red="Casa", clave="corta")
        self.assertRaises(ValueError, de, red="eduroam", seguridad="empresa", usuario="yo")
        self.assertEqual(de(red="ñ" * 16, clave="x" * 8)["red"], "ñ" * 16)          # 32 bytes justos

    def test_el_tipo_se_entiende_solo(self) -> None:
        self.assertEqual([de(red="A")["seguridad"], de(red="A", clave="12345678")["seguridad"], de(red="A", usuario="u", clave="x")["seguridad"]],
                         ["abierta", "clave", "empresa"])

    def test_los_espacios_de_la_clave_se_respetan(self) -> None:
        d = de(red=" Casa ", clave=" con espacio ", dominio="@escuela.example")
        self.assertEqual((d["red"], d["clave"], d["dominio"]), (" Casa ", " con espacio ", "escuela.example"))


class Guardada(unittest.TestCase):
    def test_oculta_con_contrasena(self) -> None:
        a = W.ajustes(de(red="Casa", clave="12345678", oculta=True))
        self.assertEqual(a["802-11-wireless"]["hidden"], ("b", True))
        self.assertEqual(a["802-11-wireless-security"], {"key-mgmt": ("s", "wpa-psk"), "psk": ("s", "12345678")})
        self.assertNotIn("802-1x", a)

    def test_abierta(self) -> None:
        self.assertNotIn("802-11-wireless-security", W.ajustes(de(red="Plaza")))

    def test_de_una_escuela(self) -> None:
        a = W.ajustes(de(red="eduroam", usuario="yo", clave="x"))["802-1x"]
        self.assertEqual((a["eap"], a["phase2-auth"]), (("as", ["peap"]), ("s", "mschapv2")))
        self.assertNotIn("system-ca-certs", a)
        a = W.ajustes(de(red="eduroam", usuario="yo", clave="x", metodo="ttls", dominio="escuela.example"))["802-1x"]
        self.assertEqual((a["eap"], a["phase2-auth"]), (("as", ["ttls"]), ("s", "pap")))
        self.assertEqual((a["system-ca-certs"], a["domain-suffix-match"]), (("b", True), ("s", "escuela.example")))      # las dos, o no protege


class Explica(unittest.TestCase):
    def test_cada_motivo_dice_que_hacer(self) -> None:
        casa, escuela = de(red="Casa", clave="12345678"), de(red="eduroam", usuario="yo", clave="x")
        textos = {W.explica(casa, 7), W.explica(escuela, 7), W.explica({**escuela, "dominio": "x"}, 7), W.explica(casa, 53), W.explica(casa, 15), W.explica(casa, 1)}
        self.assertEqual(len(textos), 6)
        self.assertTrue(all("Casa" in t or "eduroam" in t for t in textos))

    def test_la_clave_no_va_en_la_orden(self) -> None:
        self.assertFalse(W.unirse(["Casa", "12345678"]).ok)

    def test_no_conectar_es_un_error_con_su_motivo(self) -> None:
        W._Red = type("Falsa", (), {"unirse": lambda self, d: 53})
        with self.assertRaisesRegex(RuntimeError, "Casa"):
            W.unir(de(red="Casa", clave="12345678"))


if __name__ == "__main__":
    idioma.activo()
    unittest.main()
