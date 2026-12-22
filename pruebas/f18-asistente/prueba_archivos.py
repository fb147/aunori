#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Archivos y carpetas (13 §5.9): crear, mover, renombrar y copiar sin otra IA, sin reemplazar nada y con Deshacer.
Todo en una carpeta personal de mentira. Con LibreOffice instalado, AUNORI_PRUEBA_OFFICE=1 abre además los documentos."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.dom import minidom

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f18-arch-"))
H = T / "home"
for d in ("home", "run", "config/aunori/personal/asistente", "state", "cache", "data"):
    (T / d).mkdir(parents=True)
os.environ.update(HOME=str(H), XDG_CONFIG_HOME=str(T / "config"), XDG_CACHE_HOME=str(T / "cache"), XDG_STATE_HOME=str(T / "state"),
                  XDG_DATA_HOME=str(T / "data"), XDG_RUNTIME_DIR=str(T / "run"), AUNORI_SIN_SISTEMA="1", LANG="es_MX.UTF-8",
                  AUNORI_ASISTENTE_SIMULADO=str(T / "simulado.json"))
for k in ("HYPRLAND_INSTANCE_SIGNATURE", "AUNORI_IDIOMA"):
    os.environ.pop(k, None)
for d in ("Documentos", "Descargas", "Mi Álgebra", ".secreto"):
    (H / d).mkdir()
(T / "config/user-dirs.dirs").write_text('XDG_DOCUMENTS_DIR="$HOME/Documentos"\nXDG_DOWNLOAD_DIR="$HOME/Descargas"\n', encoding="utf-8")
AJ = T / "config/aunori/personal/asistente/ajustes.json"
AJ.write_text('{"cerebros": ["simulado"], "nombre": "Asistente"}', encoding="utf-8")
sys.path.insert(0, str(REPO / "motor"))

from aunori import acciones as AC, asistente as A, documentos as D, registro  # noqa: E402

bien = total = 0


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


def hacer(orden, *args, simular=False):
    r = AC.ejecutar(AC.buscar("archivos", orden), list(args), origen="asistente", simular=simular)
    os.environ.get("VER") and print("   ", orden, args, "→", r.ok, r.mensaje)
    return r


def deshacer(r):
    d = AC.deshacer(r.datos["registro"], origen="asistente")
    os.environ.get("VER") and print("    deshacer →", d.ok, d.mensaje, str(d.datos)[-300:] if not d.ok else "")
    return d


def pon(ruta, texto="x"):
    p = H / ruta
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(texto, encoding="utf-8")
    return p


def en_papelera(nombre):
    return any(nombre in p.name for p in (T / "data/Trash/files").glob("*")) or any(nombre in p.name for p in (T / "data").rglob("*"))


def lugar(carpeta):
    A.lugar = lambda e="": {"tipo": "grupo" if carpeta else "libre", "libre": not carpeta, "entorno": None, "elemento": None,
                            "carpeta": str(carpeta or ""), "contexto_md": ""}


try:
    lugar(None)
    # ── Crear ──
    r = hacer("crear", "documento", "Nori", "# Nori\\nQué hace **ahora**\\n- Una\\n1. Dos", simular=True)
    es("con --simular no crea nada", r.ok and not (H / "Documentos/Nori.docx").exists())
    r = hacer("crear", "documento", "Nori", "# Nori\\nQué hace **ahora**\\n- Una\\n1. Dos", "abrir")
    p = H / "Documentos/Nori.docx"
    es("un documento, en Documentos y en Word", r.ok and p.is_file() and "«Nori.docx» en ~/Documentos" in r.mensaje)
    x = zipfile.ZipFile(p).read("word/document.xml").decode()
    es("con su título, su negrita y sus listas", 'w:val="Title"' in x and "<w:b/>" in x and x.count("<w:numPr>") == 2 and "**" not in x)
    es("no queda ejecutable", not os.access(p, os.X_OK))
    es("el contenido no se queda en el registro", "Qué hace" not in json.dumps(registro.leer(), ensure_ascii=False))
    r2 = hacer("crear", "documento", "Nori")
    es("si el nombre está ocupado, agrega un número y no reemplaza", r2.ok and (H / "Documentos/Nori 2.docx").exists() and "Dos" in x)
    es("crear no se confirma y se puede deshacer", AC.buscar("archivos", "crear").deshacible and not AC.buscar("archivos", "crear").pedir)
    d = deshacer(r)
    es("Deshacer lo manda a la papelera, no lo borra", d.ok and not p.exists() and en_papelera("Nori"))
    es("deshacer dos veces no", not deshacer(r).ok)
    r = hacer("crear", "texto", "lista del súper.txt", "pan\\nleche", "en", "Descargas")
    es("texto con su extensión, donde se diga", r.ok and (H / "Descargas/lista del súper.txt").read_text() == "pan\nleche\n")
    r = hacer("crear", "documento", "Informe v1.2")
    es("un punto en el nombre no es una extensión", r.ok and (H / "Documentos/Informe v1.2.docx").exists())
    for malo in (("texto", "virus.sh"), ("texto", "a.desktop"), ("documento", "x.pdf"), ("texto", "x.py"), ("documento", "/"), ("documento", "..")):
        es(f"no crea {malo[1]}", not hacer("crear", *malo).ok)
    r = hacer("crear", "documento", "../../fuera", "x")
    es("un nombre no puede salirse de su carpeta", r.ok and Path(r.datos["valor"]["ruta"]).parent == H / "Documentos" and not (T / "fuera.docx").exists())
    AJ.write_text('{"cerebros": ["simulado"], "nombre": "Asistente", "documentos": {"formato": "libre"}}', encoding="utf-8")
    r = hacer("crear", "hoja", "Gastos", "Mes | Total\\nEnero | 1200\\nSuma | =SUMA(B2:B2)")
    es("con formato libre, la hoja sale en .ods", r.ok and (H / "Documentos/Gastos.ods").exists())
    AJ.write_text('{"cerebros": ["simulado"], "nombre": "Asistente"}', encoding="utf-8")
    es("solo fórmulas sencillas: ninguna que salga a internet", D._formula("=PROMEDIO(A1:A3)") == "AVERAGE(A1:A3)"
       and not any(D._formula(f) for f in ('=WEBSERVICE("http://x")', "=HYPERLINK(A1)", "=DDE(A1)", "=A1&B1")))
    # ── Carpetas ──
    r = hacer("carpeta", "Cosas", "en", "~/Documentos")
    es("una carpeta nueva", r.ok and (H / "Documentos/Cosas").is_dir() and not hacer("carpeta", "Cosas", "en", "~/Documentos").ok)
    # ── Mover ──
    for n in ("a.pdf", "b.PDF", "c.txt"):
        pon(f"Descargas/{n}", n)
    pon("Documentos/Cosas/a.pdf", "otro")
    r = hacer("mover", "Descargas/*.pdf", "~/Documentos/Cosas")
    es("varios a la vez, y el que choca se numera sin reemplazar", r.ok and "2 cosas" in r.mensaje and (H / "Documentos/Cosas/a.pdf").read_text() == "otro"
       and (H / "Documentos/Cosas/a 2.pdf").read_text() == "a.pdf" and (H / "Descargas/c.txt").exists() and not (H / "Descargas/a.pdf").exists())
    es("Deshacer los regresa todos, con su nombre", deshacer(r).ok and (H / "Descargas/a.pdf").read_text() == "a.pdf" and (H / "Descargas/b.PDF").exists())
    r = hacer("mover", "descargas/A", "mi algebra")
    es("por su nombre, sin acentos, mayúsculas ni extensión", r.ok and (H / "Mi Álgebra/a.pdf").exists())
    r = hacer("mover", "Descargas/c", "~/Documentos/Nueva")
    es("si la carpeta no está, la crea", r.ok and (H / "Documentos/Nueva/c.txt").exists())
    es("y al deshacer la quita, vacía", deshacer(r).ok and not (H / "Documentos/Nueva").exists() and (H / "Descargas/c.txt").exists())
    pon("Descargas/uno dos.txt"), pon("Descargas/uno_dos.txt")
    r = hacer("mover", "Descargas/uno-dos", "Documentos")
    es("si hay varios parecidos, pregunta cuál", not r.ok and "Hay varios parecidos" in r.mensaje)
    # ── Lo que no toca ──
    pon(".secreto/llave", "s")
    os.symlink(H / ".secreto", H / "atajo")
    os.symlink("/etc", H / "sistema")
    es("nada fuera de la carpeta personal", not hacer("mover", "/etc/hosts", "Documentos").ok and not hacer("copiar", "sistema/hosts", "Documentos").ok)
    es("nada oculto, ni por un enlace", not any(hacer("copiar", c, "Documentos").ok for c in (".secreto/llave", "~/.secreto/llave", "atajo/llave"))
       and not hacer("crear", "texto", "x", "en", "~/.secreto").ok and not (H / "secreto").exists() and not hacer("mover", "Descargas/c.txt", "atajo").ok)
    es("ni con «..»", not hacer("mover", "Descargas/../.secreto/llave", "Documentos").ok)
    es("las carpetas de la persona no se mueven ni cambian de nombre", not hacer("mover", "Descargas", "Documentos").ok and not hacer("renombrar", "Documentos", "Docs").ok)
    sitio = H / "Proyecto"
    pon("Proyecto/CONTEXTO Proyecto.md"), pon("Proyecto/Conversaciones/2026-01-01.md"), (sitio / "Documentos").mkdir()
    lugar(sitio)
    es("ni la biografía ni las conversaciones", not hacer("mover", "CONTEXTO Proyecto.md", "~/Documentos").ok and not hacer("renombrar", "Conversaciones/2026-01-01.md", "x").ok
       and not hacer("mover", "Conversaciones", "~/Documentos").ok and (sitio / "Conversaciones/2026-01-01.md").exists())
    es("una carpeta no va dentro de sí misma", not hacer("mover", "Documentos", "Documentos/dentro").ok)
    # ── En un lugar ──
    r = hacer("crear", "documento", "Plan")
    es("en un lugar, el documento va a su carpeta Documentos", r.ok and (sitio / "Documentos/Plan.docx").exists())
    r = hacer("crear", "nota", "Idea", "hola")
    es("y una nota, a la carpeta del lugar", r.ok and (sitio / "Idea.md").exists())
    # ── Renombrar y copiar ──
    r = hacer("renombrar", "Idea", "Idea grande")
    es("renombrar conserva la extensión", r.ok and (sitio / "Idea grande.md").exists() and "→" in r.mensaje)
    r1 = hacer("renombrar", "Idea grande", "idea GRANDE")
    es("cambiar solo las mayúsculas se puede", r1.ok and (sitio / "idea GRANDE.md").exists())
    es("deshacer lo que ya cambió después lo dice, sin romper nada", not deshacer(r).ok and (sitio / "idea GRANDE.md").exists())
    es("y en orden sí", deshacer(r1).ok and deshacer(r).ok and (sitio / "Idea.md").exists())
    r = hacer("copiar", "Idea.md", "~/Documentos/Respaldo")
    pon("Documentos/Respaldo/mío.txt")
    es("copiar deja el original", r.ok and (sitio / "Idea.md").exists() and (H / "Documentos/Respaldo/Idea.md").exists())
    es("deshacer la copia no se lleva lo que se puso después en esa carpeta", deshacer(r).ok and (H / "Documentos/Respaldo/mío.txt").exists() and not (H / "Documentos/Respaldo/Idea.md").exists())
    r = hacer("mover", "Idea.md", "Documentos")
    (sitio / "Idea.md").write_text("nueva")
    es("si al deshacer el sitio ya está ocupado, no reemplaza", not deshacer(r).ok and (sitio / "Idea.md").read_text() == "nueva" and (sitio / "Documentos/Idea.md").exists())
    # ── Con el asistente ──
    lugar(None)

    def resp(acciones, decir="Listo."):
        return {"tipo": "accion", "decir": decir, "acciones": acciones, "buscar": None, "delegar": None, "leer": [], "biografia": [], "historia": None, "idea": None}
    (T / "simulado.json").write_text(json.dumps({
        "word": resp(['aunori archivos crear documento "Hoy" "# Hoy\nTrabajo en Aunori."', "abrir ~/Documentos/Hoy.docx"]),
        "ordena": resp(['aunori archivos carpeta "PDF" en "~/Documentos"', 'aunori archivos mover "Descargas/b.PDF" "~/Documentos/PDF"'])}, ensure_ascii=False), encoding="utf-8")
    pidio, abiertos = [], []
    abrir_real, A._abrir = A._abrir, lambda x: (abiertos.append(x), {"ok": True, "mensaje": ""})[1]
    es("crear y abrir lo mismo es una sola orden", A._juntar_abrir(['aunori archivos crear documento "Hoy" "x"', "abrir ~/Documentos/Hoy.docx"]) == ['aunori archivos crear documento "Hoy" "x" abrir']
       and len(A._juntar_abrir(['aunori archivos crear documento "Hoy"', "abrir ~/Descargas"])) == 2)
    r = A.atender("abre un archivo de word que se llame hoy", confirmar=lambda x: pidio.append(x))
    es("«un archivo de Word»: lo crea ella, sin encargarlo ni preguntar", r["ok"] and not pidio and not r.get("encargo") and (H / "Documentos/Hoy.docx").exists())
    r = A.atender("ordena mis descargas", confirmar=lambda x: pidio.append(x))
    es("una carpeta nueva y lo que va dentro, de un tirón", r["ok"] and not pidio and (H / "Documentos/PDF/b.PDF").exists())
    A._abrir = abrir_real
    bit = "\n".join(p.read_text(encoding="utf-8") for p in H.rglob("*.md") if "onversaciones" in str(p.parent))
    es("la bitácora anota lo que hizo", "archivos crear" in bit and "archivos mover" in bit)
    sis = A.armar_sistema("sistema", A.ajustes(), A.catalogo())
    es("la IA conoce las órdenes y sabe que no son encargos", "aunori archivos crear" in sis and "Los archivos los haces tú" in sis)
    es("en modo juego no hay archivos", "archivos" not in (A.areas_modo("juego") or set()))
    msj = A.armar_mensaje("hola", A.lugar(), "sistema", A.ajustes(), [], [])
    es("sabe qué es lo más nuevo en Descargas, solo por su nombre", "Lo más nuevo en" in msj and "c.txt" in msj)
    # ── Los documentos ──
    texto = "# Uno & <dos>\nEsto **es** *así* con 2 * 3 * 4\n## Parte\n- a\n- b\n1. c\nfin \x07"
    for ext, f in D.ESCRIBIR.items():
        for t in (texto, "", "a | b\n--- | ---\n1 | $2,300\nx | =SUM(A2:B2)"):
            p = T / f"doc{ext}"
            f(p, t)
            z = zipfile.ZipFile(p)
            try:
                [minidom.parseString(z.read(n)) for n in z.namelist() if n.endswith((".xml", ".rels"))]
                ok = z.testzip() is None
            except Exception as ex:  # noqa: BLE001
                ok = False
                print("   ", ext, ex)
            es(f"{ext} bien formado", ok)
    if os.environ.get("AUNORI_PRUEBA_OFFICE") == "1" and shutil.which("soffice"):
        for ext, a in ((".docx", "txt:Text"), (".odt", "txt:Text"), (".xlsx", "csv"), (".ods", "csv")):
            hoja = ext in (".xlsx", ".ods")
            D.ESCRIBIR[ext](T / f"o{ext}", "Mes | Gasto\nEnero | 1200\nFebrero | 2,300\nTotal | =SUMA(B2:B3)" if hoja else texto)
            subprocess.run(["soffice", f"-env:UserInstallation=file://{T}/perfil", "--headless", "--convert-to", a, "--outdir", str(T / ext[1:]), str(T / f"o{ext}")],
                           capture_output=True, timeout=90)
            s = "".join(p.read_text(encoding="utf-8", errors="replace") for p in (T / ext[1:]).glob("o.*"))
            es(f"LibreOffice abre el {ext}", "Total,3500" in s if hoja else all(x in s for x in ("Uno & <dos>", "Esto es así con 2 * 3 * 4", "Parte")))
finally:
    shutil.rmtree(T, ignore_errors=True)
print(f"Asistente, archivos: {bien} de {total}.")
sys.exit(bien != total)
