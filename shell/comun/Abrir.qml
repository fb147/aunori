// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que se abre desde la interfaz (un archivo, una página, una app) no es parte de ella: va en su propio «scope» de
// systemd. Dentro de aunori-shell.service, systemd lo cerraría con él al reiniciarse o caerse, con lo que tuviera sin
// guardar; lo copiado también se perdía: lo sirve wl-copy mientras nadie copie otra cosa. Y va con el tema de Qt de la
// sesión, que la interfaz lleva vacío. Su gemelo en el motor: base.lanzar().
pragma Singleton
import Quickshell

Singleton {
    function app(orden) {
        Quickshell.execDetached({ command: ["systemd-run", "--user", "--scope", "--collect", "--quiet", "--expand-environment=no", "--slice=app.slice", "--"].concat(orden),
                                  environment: { QT_QPA_PLATFORMTHEME: Quickshell.env("QT_QPA_PLATFORMTHEME") || Quickshell.env("AUNORI_QT") || "kde",
                                                 QT_PLUGIN_PATH: Quickshell.env("QT_PLUGIN_PATH") || Quickshell.env("AUNORI_QT_PLUGINS") || null, QS_ICON_THEME: null } })
    }
    // un archivo, una carpeta o una dirección, con la app que la persona tenga para eso
    function cosa(x) { app(["gio", "open", x]) }
    function uri(ruta) { return "file://" + encodeURI(ruta).replace(/[?#]/g, encodeURIComponent) }
    // su carpeta, con él marcado (el explorador que sepa: FileManager1); si ninguno sabe, solo la carpeta
    function carpetaDe(archivo) {
        app(["sh", "-c", 'busctl --user call org.freedesktop.FileManager1 /org/freedesktop/FileManager1 org.freedesktop.FileManager1 ShowItems ass 1 "$1" "" >/dev/null 2>&1 || exec gio open "$(dirname "$2")"',
             "_", uri(archivo), archivo])
    }
}
