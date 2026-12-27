# SPDX-License-Identifier: GPL-3.0-or-later
"""F6: qué ofrece la isla según lo que se copia (05 §2.2). Tan importante lo que reconoce como lo que deja en paz."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "motor"))
from aunori.copiado import que_es  # noqa: E402

HOY = dt.date(2026, 12, 22)
bien = total = 0


def es(texto, espera, ingles=False):
    global bien, total
    total += 1
    x = que_es(texto, HOY, ingles)
    sale = None if x is None else (x["dato"], x.get("sitio")) if x["tipo"] == "enlace" else (x["dato"], x["hora"], x["titulo"]) if x["tipo"] == "fecha" else ("lugar", x["dato"])
    if sale == espera:
        bien += 1
    else:
        print(f"  falla: {texto!r}\n     quiero {espera}\n     sale   {sale}")


# Enlaces
es("https://archlinux.org/packages/?q=qt6", ("https://archlinux.org/packages/?q=qt6", "archlinux.org"))
es("  www.escuela.ejemplo/becas\n", ("https://www.escuela.ejemplo/becas", "escuela.ejemplo"))
_con_clave = "https://usuario:clave" + "@" + "www.ejemplo.org/a"          # partida: no es un correo
es(_con_clave, (_con_clave, "ejemplo.org"))
for no in ("mira https://a.org y dime", "notas.txt", "http://", "ftp://x.org/a", "https://a.org https://b.org", "import os.path"):
    es(no, None)
# Fechas en los cinco idiomas, con y sin año, hora y título
es("12 de marzo", ("2027-03-12", "", ""))
es("Examen de Álgebra: 12 de marzo de 2027 a las 10:00", ("2027-03-12", "10:00", "Examen de Álgebra"))
es("24 de diciembre, 8 pm: cena", ("2026-12-24", "20:00", "cena"))
es("22 de diciembre", ("2026-12-22", "", ""))
es("Entrega del proyecto 2027-01-15", ("2027-01-15", "", "Entrega del proyecto"))
es("15/01/2027 18:30 hrs", ("2027-01-15", "18:30", ""))
es("01/15/2027", ("2027-01-15", "", ""))
es("03/04/2027", ("2027-04-03", "", ""))
es("03/04/2027", ("2027-03-04", "", ""), ingles=True)
es("Dentist, March 5th at 4:15 pm", ("2027-03-05", "16:15", "Dentist"), ingles=True)
es("Friday, January 8, 2027", ("2027-01-08", "", ""), ingles=True)
es("Reunião 3 de fevereiro às 14h", ("2027-02-03", "14:00", "Reunião"))
es("Cena il 9 gennaio alle 20:30", ("2027-01-09", "20:30", "Cena"))
es("Встреча 14 февраля в 19:00", ("2027-02-14", "19:00", "Встреча"))
# Lo que no se ofrece: pasadas, varias, imposibles, números sueltos
for no in ("12 de marzo de 2019", "del 3 de enero al 5 de febrero", "31 de febrero", "versión 6.12.10", "192.168.1.10", "3.14.15", "página 12", "1/2",
           "2026-12-01", "tel. 55 1234 5678", "10:30", "may 3 people come in at once and leave before the others arrive so that nobody waits too long in the corridor of the old building where we used to meet every single week without fail, as you know well"):
    es(no, None)
# Direcciones
es("Av. Universidad 3000, Coyoacán, CDMX", ("lugar", "Av. Universidad 3000, Coyoacán, CDMX"))
es("Calle 5 de Mayo #12\nCentro, Oaxaca", ("lugar", "Calle 5 de Mayo #12, Centro, Oaxaca"))
es("Calle 16 de Septiembre, Centro", ("lugar", "Calle 16 de Septiembre, Centro"))
es("Cena 24 de diciembre 20:00, Av. Reforma 222", ("2026-12-24", "20:00", "Cena, Av. Reforma 222"))
es("Blvd. Adolfo López Mateos 201, Col. Centro", ("lugar", "Blvd. Adolfo López Mateos 201, Col. Centro"))
es("1600 Pennsylvania Ave NW, Washington", ("lugar", "1600 Pennsylvania Ave NW, Washington"))
es("Via Roma, 10, Torino", ("lugar", "Via Roma, 10, Torino"))
es("Rua Augusta 1500, São Paulo", ("lugar", "Rua Augusta 1500, São Paulo"))
es("ул. Арбат, д. 12, Москва", ("lugar", "ул. Арбат, д. 12, Москва"))
_punto = ("10.12345", "-20.54321")                                      # partido: no es la casa de nadie
es(", ".join(_punto), ("lugar", ",".join(_punto)))
for no in ("la calle estaba vacía", "via email", "Largo plazo", "plaza disponible", "for i in range(10): print(i)", "contraseña123", "1, 2, 3", "", "ok",
           "El corso è finito", "Total: 1500 pesos", "square root of 16"):
    es(no, None)
print(f"Copiado: {bien} de {total}.")
sys.exit(bien != total)
