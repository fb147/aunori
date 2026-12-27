# SPDX-License-Identifier: GPL-3.0-or-later
"""F15: los programas de todos los días y por uso (10 §7).

1. Con qué se abre cada cosa si nadie eligió, y que una elección no se cambia.
2. Un archivo que ninguna app abre: qué se dice, qué se ofrece, y que con una app de verdad se abre con ella.
3. Lo que ofrece el buscador al escribir el nombre de una app que no está.
4. Los usos: sus archivos están completos y Ajustes sabe cuáles ya están.
5. El saludo: sin nombre si no se dio uno; quien viene de antes conserva el suyo.
6. Al desinstalar, los settings.ini de GTK vuelven a decir lo de antes, sin tocar lo demás.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f15-programas-"))
CASA = T / "casa"
APPS = CASA / ".local/share/applications"
for d in (APPS, CASA / ".config", T / "state", T / "cache", T / "run"):
    d.mkdir(parents=True)
os.environ.update({"XDG_CONFIG_HOME": str(CASA / ".config"), "XDG_STATE_HOME": str(T / "state"), "XDG_CACHE_HOME": str(T / "cache"), "XDG_RUNTIME_DIR": str(T / "run"),
                   "XDG_DATA_HOME": str(CASA / ".local/share"), "HOME": str(CASA), "AUNORI_IDIOMA": "es", "AUNORI_SIN_SISTEMA": "1", "XDG_CURRENT_DESKTOP": "Hyprland"})
sys.path.insert(0, str(REPO / "motor"))
from aunori import accesos, instalacion, modulos, preferencias, programas, sin_app  # noqa: E402

bien = total = 0


def es(nombre, cond, detalle=""):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre, detalle)


def app(id_, nombre, tipos, oculta=False):
    (APPS / id_).write_text(f"[Desktop Entry]\nType=Application\nName={nombre}\nExec=cat %U\nMimeType={';'.join(tipos)};\n" + ("NoDisplay=true\n" if oculta else ""))


# Lo que de verdad dicen abrir (basicas.txt), con sus trampas: Okular también acepta imágenes, y Haruna usa el nombre viejo del .mkv
app("org.kde.dolphin.desktop", "Dolphin", ["inode/directory"])
app("org.kde.okular.desktop", "Okular", ["application/vnd.kde.okular-archive"])
app("okularApplication_pdf.desktop", "Okular", ["application/pdf"], oculta=True)
app("okularApplication_kimgio.desktop", "Okular", ["image/png", "image/jpeg", "image/heif"], oculta=True)
app("okularApplication_epub.desktop", "Okular", ["application/epub+zip"], oculta=True)
app("org.kde.gwenview.desktop", "Gwenview", ["image/png", "image/jpeg", "image/webp", "image/heif", "image/avif"])
app("org.kde.haruna.desktop", "Haruna", ["video/mp4", "video/x-matroska", "video/quicktime", "audio/mpeg", "audio/flac", "audio/x-opus+ogg"])
app("org.kde.kate.desktop", "Kate", ["text/plain"])
app("zen.desktop", "Zen", ["text/html", "x-scheme-handler/https", "x-scheme-handler/mailto"])
for f in (REPO / "sistema/apps").glob("*.desktop"):
    (APPS / f.name).symlink_to(f)
subprocess.run(["update-desktop-database", str(APPS)], check=False, capture_output=True)
LISTA = CASA / ".config/mimeapps.list"


def abre(tipo):
    return subprocess.run(["xdg-mime", "query", "default", tipo], capture_output=True, text=True).stdout.strip()


# 1 · los predeterminados
LISTA.write_text("[Default Applications]\nimage/png=otra-que-elegi.desktop\n")
app("otra-que-elegi.desktop", "Otra", ["image/png"])
app("mi-video.desktop", "Mi video", ["video/mp4", "video/webm"])
accesos._ABRE_DE[0] = ()
preferencias.sensatas()
espera = {"application/pdf": "org.kde.okular.desktop", "application/epub+zip": "org.kde.okular.desktop", "text/plain": "org.kde.kate.desktop", "application/json": "org.kde.kate.desktop",
          "video/mp4": "org.kde.haruna.desktop", "video/x-matroska": "org.kde.haruna.desktop", "video/matroska": "org.kde.haruna.desktop", "video/quicktime": "org.kde.haruna.desktop",
          "audio/mpeg": "org.kde.haruna.desktop", "audio/flac": "org.kde.haruna.desktop", "x-scheme-handler/mailto": "zen.desktop", "application/vnd.debian.binary-package": "zz-aunori-documentos.desktop"}
mal = {t: abre(t) for t, a in espera.items() if abre(t) != a}
es("cada cosa se abre con la suya, sin que nadie elija", not mal, mal)
es("lo que la persona eligió no se cambia", abre("image/png") == "otra-que-elegi.desktop", abre("image/png"))
antes = LISTA.read_text()
es("una carpeta de red se abre en Dolphin, no en un navegador", all(f"x-scheme-handler/{x}=org.kde.dolphin.desktop" in LISTA.read_text() for x in ("smb", "sftp", "ftp")))
es("otra vez no cambia nada", preferencias.sensatas() == [] and LISTA.read_text() == antes)
LISTA.write_text("[Default Applications]\nvideo/mp4=mi-video.desktop\n")
preferencias.sensatas()
es("quien eligió otro para el .mp4 lo conserva, y el .webm va con ese", abre("video/mp4") == abre("video/webm") == "mi-video.desktop", (abre("video/mp4"), abre("video/webm")))
app("mi-navegador.desktop", "Mi navegador", ["text/html", "x-scheme-handler/https", "x-scheme-handler/http", "x-scheme-handler/mailto"])
LISTA.write_text("[Default Applications]\nx-scheme-handler/http=mi-navegador.desktop\nx-scheme-handler/https=mi-navegador.desktop\ntext/html=mi-navegador.desktop\n")
accesos._ABRE_DE[0] = ()
preferencias.sensatas()
es("el correo va con el navegador que eligió, no con Zen", abre("x-scheme-handler/mailto") == "mi-navegador.desktop", abre("x-scheme-handler/mailto"))
LISTA.write_text("[Default Applications]\nvideo/mp4=mi-video.desktop\n")
preferencias.sensatas()
es("y las fotos, sin elegir, son de Gwenview: también la .heic del teléfono", abre("image/png") == abre("image/heif") == "org.kde.gwenview.desktop", (abre("image/png"), abre("image/heif")))

# quien actualiza: Aunori ya había repartido lo principal, y el .mov y el .json los abre otra app sin que nadie la eligiera
app("mi-editor.desktop", "Mi editor", ["video/quicktime", "application/json", "application/vnd.debian.binary-package"])
app("mi-correo.desktop", "Mi correo", ["x-scheme-handler/mailto"])
subprocess.run(["update-desktop-database", str(APPS)], check=False, capture_output=True)
LISTA.write_text("[Default Applications]\nvideo/mp4=org.kde.haruna.desktop\ntext/plain=org.kde.kate.desktop\nimage/png=org.kde.gwenview.desktop\n[Added Associations]\nx-scheme-handler/mailto=mi-correo.desktop;\n")
accesos._ABRE_DE[0] = ()
preferencias.sensatas()
puestas = preferencias._elegidas()
es("al actualizar, lo que ya se abría con otra app se queda igual", not {"video/quicktime", "application/json", "application/vnd.debian.binary-package"} & set(puestas), puestas)
es("y se completa lo que no abría nadie", puestas.get("application/yaml") == "org.kde.kate.desktop" and puestas.get("x-scheme-handler/smb") == "org.kde.dolphin.desktop" and puestas.get("video/matroska") == "org.kde.haruna.desktop", puestas)
es("la app de correo que ya lo abría se queda", abre("x-scheme-handler/mailto") == "mi-correo.desktop", abre("x-scheme-handler/mailto"))
for x in ("mi-editor.desktop", "mi-correo.desktop"):
    (APPS / x).unlink()
subprocess.run(["update-desktop-database", str(APPS)], check=False, capture_output=True)
LISTA.write_text("[Default Applications]\nvideo/mp4=mi-video.desktop\n")
accesos._ABRE_DE[0] = ()
preferencias.sensatas()

# 2 · lo que ninguna app abre
D = T / "archivos"
D.mkdir()
(D / "raro.zzz").write_bytes(b"\x00\x01\x02\x03" * 40)
(D / "juego.exe").write_bytes(b"MZ" + b"\x00" * 200)
(D / "app.deb").write_bytes(b"!<arch>\ndebian-binary   ")
(D / "Tarea 1.docx").write_bytes(b"PK\x03\x04" + b"\x00" * 40)
r = sin_app.sin_app([str(D / "raro.zzz")])
es("uno que nadie conoce: lo dice y ofrece buscar", r.ok and "raro.zzz" in r.mensaje and r.datos["buscar"] and not r.datos["app"], r.datos)
r = sin_app.sin_app(["file://" + str(D / "juego.exe")])
es("un .exe: explica y sugiere Bottles", r.datos.get("app") == "Bottles" and "Windows" in r.mensaje, r.datos)
r = sin_app.sin_app([str(D / "app.deb")])
es("un .deb: explica, aunque Ark lo abra", "otro Linux" in r.mensaje, r.datos)
es("sin archivo, dice cómo se usa", not sin_app.sin_app([str(D / "no-existe")]).ok)
docx = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
quien, accesos.quien_abre = accesos.quien_abre, lambda t: ""
r = sin_app.sin_app([str(D / "Tarea 1.docx")])
es("un .docx sin LibreOffice: lo ofrece, y recuerda qué se quería abrir", r.datos.get("app") == "LibreOffice" and r.datos["archivo"].endswith("Tarea%201.docx"), r.datos)
accesos.quien_abre = quien
app("org.falso.Escritor.desktop", "Escritor", [docx])
accesos._ABRE_DE[0] = ()
visto = accesos.quien_abre(docx)
es("con una app de verdad, el .docx es suyo", visto and visto not in accesos.SIN_APP, visto)
tipos = json.loads((REPO / "plantillas/tipos.json").read_text(encoding="utf-8"))["tipos"]
nombres = {p["nombre"] for p in programas.conocidas()}
es("todo lo que se sugiere se puede instalar", all(x["app"] in nombres for x in tipos if x.get("app")), [x.get("app") for x in tipos if x.get("app") and x["app"] not in nombres])
del_acceso = set(next(l for l in (REPO / "sistema/apps/zz-aunori-documentos.desktop").read_text().splitlines() if l.startswith("MimeType=")).removeprefix("MimeType=").strip(";").split(";"))
es("tipos.json y su acceso dicen lo mismo", del_acceso == {t for x in tipos for t in x.get("tipos") or []}, del_acceso ^ {t for x in tipos for t in x.get("tipos") or []})
programas.instalado = lambda paquete: False
v = programas._val_instalar(["LibreOffice", r.datos["archivo"]])
es("instalar y abrir lo que se quería abrir", v["archivo"].endswith("Tarea 1.docx") and v["uso"] == "oficina", v)

# 3 · el buscador
hay = {"discord"}
programas._correr = lambda cmd, **k: subprocess.CompletedProcess(cmd, 0, "\n".join(hay) if cmd[1] == "-Qq" else "Name : x\nDescription     : Un programa\n" if cmd[-1] == "musescore" else "", "") \
    if cmd[1] == "-Qq" or cmd[-1] == "musescore" else subprocess.CompletedProcess(cmd, 1, "", "")
d = lambda q: [x["nombre"] for x in programas.disponibles([q]).datos["apps"]]  # noqa: E731
es("lo que ya está no se ofrece", d("discord") == [] and d("disc") == [])
hay = set()
es("lo que no está sí, aun a medio escribir", d("disc") == ["Discord"] and "LibreOffice" in d("word"), (d("disc"), d("word")))
es("y un paquete de los repositorios, por su nombre justo", d("musescore") == ["musescore"] and d("nada-de-esto") == [] and d("m") == [], (d("musescore"), d("nada-de-esto")))

# 4 · los usos
for u in modulos.ORDEN_USOS:
    x = modulos._uso(u)
    es(f"uso «{u}» completo", x["nombre"] and x["trae"] and int(x["descarga"]) > 0 and (x["paquetes"] or x.get("modulo")), x)
es("los mismos usos en el instalador", f"for u in {' '.join(modulos.ORDEN_USOS)}; do" in (REPO / "instalar").read_text(encoding="utf-8"))
estado = modulos.usos()
es("Ajustes recibe cada uno con si ya está", [x["id"] for x in estado] == list(modulos.ORDEN_USOS) and all(isinstance(x["puesto"], bool) for x in estado))
try:
    modulos.validar_uso(["volar"])
    es("un uso que no existe se rechaza", False)
except ValueError as ex:
    es("un uso que no existe se rechaza", "estudiar" in str(ex))
es("instalar un uso llama al instalador", modulos.orden_uso("foto")[-2:] == ["--solo-usos", "foto"])

# 5 · el saludo
persona = (REPO / "shell/comun/Persona.qml").read_text(encoding="utf-8")
es("sin nombre se saluda sin nombre; quien viene de antes conserva el suyo", "_pu.hecho && !_pu.sin_nombre ? _cuenta" in persona)
es("la bienvenida anota que no se dio nombre", preferencias._v_bienvenida({}, ["hecha", ""])["sin_nombre"] is True and preferencias._v_bienvenida({}, ["hecha", "Ana"])["sin_nombre"] is False)

# 6 · lo de GTK
g3, g4 = (CASA / ".config" / v / "settings.ini" for v in ("gtk-3.0", "gtk-4.0"))
g3.parent.mkdir(parents=True, exist_ok=True)
suyo = "[Settings]\n# mi letra\ngtk-font-name=Arial 11\ngtk-theme-name=Mio\n"
g3.write_text(suyo)
antes = instalacion._gtk_antes()
es("se anota lo que decía, y lo que no existía", antes == {"gtk-3.0": {"gtk-theme-name": "Mio"}, "gtk-4.0": None}, antes)
g4.parent.mkdir(parents=True, exist_ok=True)
g4.write_text("[Settings]\ngtk-theme-name=adw-gtk3-dark\ngtk-icon-theme-name=breeze-dark\n")
g3.write_text("[Settings]\n# mi letra\ngtk-font-name=Arial 12\ngtk-theme-name=adw-gtk3-dark\ngtk-application-prefer-dark-theme=1\n")
instalacion._a_la_papelera = lambda p, simular: p.unlink() or "a la papelera"
instalacion._gtk_devolver(antes, False)
r = g3.read_text().splitlines()
es("vuelve su tema, y lo que cambió después se queda", sorted(r) == sorted(["[Settings]", "gtk-theme-name=Mio", "# mi letra", "gtk-font-name=Arial 12"]) and r[0] == "[Settings]", r)
es("el que creó el tema se va", not g4.exists())
es("quien instaló antes de que se anotara no pierde nada", instalacion._gtk_devolver({}, False) == [] and g3.exists())

print(f"F15 programas: {bien} de {total}")
sys.exit(bien != total)
