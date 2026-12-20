// SPDX-License-Identifier: GPL-3.0-or-later
// Misiones y notas de cada juego: en Juegos no hay entregas ni pendientes, sino lo que
// quieres hacer en cada juego («derrotar al jefe del Abismo», «construir la granja de hierro») y tus
// apuntes (rutas, códigos, dónde dejaste algo). Se guardan solo en este equipo, en
// ~/.config/aunori/juegos/misiones.json; nunca van a Google. En el Inicio de una tienda, solo sus juegos.
// La lista tiene un alto fijo (filasVisibles): con más misiones se desplaza y sus bordes se desvanecen,
// en vez de crecer y encoger todo el Inicio. Una misión nueva baja la lista hasta ella.
import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Io
import Quickshell.Widgets
import qs.comun
import qs.controles

Column {
    id: m
    property var elemento: null          // la tienda, en su Inicio: solo sus juegos
    property int filasVisibles: 5        // las que se ven sin desplazar (el panel encima de un juego deja más)
    spacing: 10

    // los juegos de aquí: los jugados primero (lo último que jugaste arriba), luego por nombre
    readonly property var _tiendaEl: m.elemento ? Estado.tiendaDe(m.elemento) : null
    readonly property var juegos: Estado.juegos
        .filter(j => !m.elemento || (_tiendaEl && (j.origen || "").toLowerCase() === _tiendaEl.id))
        .slice().sort((a, b) => ((b.ultimo || 0) - (a.ultimo || 0)) || (a.nombre < b.nombre ? -1 : (a.nombre > b.nombre ? 1 : 0)))
    property string elegido: ""          // el panel sobre un juego lo trae ya elegido
    readonly property var juego: juegos.find(j => j.id === elegido) || juegos.find(j => (datos[j.id] || {}).misiones) || juegos[0] || null
    readonly property var suyo: juego ? (datos[juego.id] || { misiones: [], nota: "" }) : { misiones: [], nota: "" }

    FileView {
        id: archivo
        path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori/juegos/misiones.json"
        printErrors: false; atomicWrites: true; watchChanges: true
        onFileChanged: reload()
        onLoaded: { try { m._cacheDatos = JSON.parse(text() || "{}") } catch (e) {} }
    }
    property var _cacheDatos: null
    function _parsear() { try { return JSON.parse(archivo.text() || "{}") } catch (e) { return {} } }
    readonly property var datos: _cacheDatos !== null ? _cacheDatos : _parsear()
    property string _notaSucioDe: ""
    function volcarNota() {
        guardarNota.stop()
        const id = _notaSucioDe || (m.juego ? m.juego.id : "")
        if (!_notaSucioDe || !id) { _notaSucioDe = ""; return }
        _notaSucioDe = ""
        m.guardar(id, { nota: nota.text })
    }
    function guardar(id, cambio) {
        const d = JSON.parse(JSON.stringify(m.datos))
        d[id] = Object.assign({ misiones: [], nota: "" }, d[id] || {}, cambio)
        m._cacheDatos = d
        const txt = JSON.stringify(d, null, 1)
        Quickshell.execDetached(["sh", "-c", 'mkdir -p "$(dirname "$1")" && t="$1.tmp.$$" && printf "%s" "$2" > "$t" && mv -f "$t" "$1"', "_", archivo.path, txt])
    }
    function agregar(t) {
        if (!m.juego || !t.trim()) return
        volcarNota()
        m.guardar(m.juego.id, { misiones: (m.suyo.misiones || []).concat([{ texto: t.trim(), hecha: false }]) })
        Qt.callLater(() => lista.positionViewAtEnd())
    }
    function marcar(i) {
        volcarNota()
        const l = (m.suyo.misiones || []).slice(); l[i] = Object.assign({}, l[i], { hecha: !l[i].hecha })
        m.guardar(m.juego.id, { misiones: l })
    }
    function quitar(i) {
        volcarNota()
        const l = (m.suyo.misiones || []).slice(); l.splice(i, 1)
        m.guardar(m.juego.id, { misiones: l })
    }

    // ── El juego: sus íconos; el elegido, resaltado ──
    Flow {
        width: m.width; spacing: 6
        visible: m.juegos.length > 1
        Repeater {
            model: m.juegos.slice(0, 8)
            Rectangle {
                id: ch
                required property var modelData
                readonly property bool es: m.juego && m.juego.id === modelData.id
                readonly property int pendientes: ((m.datos[modelData.id] || {}).misiones || []).filter(x => !x.hecha).length
                width: 36; height: 36; radius: 11
                color: es ? Tema.alfa(Tema.acento, 0.30) : Tema.alfa(Tema.tinte, zc.containsMouse ? 0.12 : 0.05)
                border.width: es ? 1 : 0; border.color: Tema.alfa(Tema.acento, 0.7)
                Behavior on color { MovColor { clave: "hover" } }
                ClippingRectangle {
                    anchors.centerIn: parent; width: 26; height: 26; radius: 7; color: "transparent"
                    IconoImagen { anchors.fill: parent; source: Estado.iconoJuego(ch.modelData) }
                }
                Rectangle {   // cuántas misiones le quedan
                    visible: ch.pendientes > 0
                    x: parent.width - width + 3; y: -3; width: 15; height: 15; radius: 7.5
                    color: Tema.acento2
                    Texto { anchors.centerIn: parent; text: ch.pendientes > 9 ? "9+" : ch.pendientes; estilo: "tecla"; font.weight: 700; color: Tema.sobreAcento }
                }
                MouseArea { id: zc; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: { m.volcarNota(); m.elegido = ch.modelData.id } }
            }
        }
    }
    Texto {
        visible: !!m.juego
        width: m.width; elide: Text.ElideRight
        text: m.juego ? m.juego.nombre : ""
        estilo: "control"; font.weight: 700; color: Tema.textoVivo
    }

    // ── Misiones: casilla para tacharla, × para quitarla; alto fijo, se desplaza ──
    Item {
        width: m.width
        visible: (m.suyo.misiones || []).length > 0
        height: Math.min(lista.contentHeight, m.filasVisibles * 30 + 12)
        Behavior on height { Mov { clave: "crecer"; curvaNombre: "entra" } }
    ListView {
        id: lista
        anchors.fill: parent
        clip: true
        model: m.suyo.misiones || []
        interactive: contentHeight > height + 1
        boundsBehavior: Flickable.StopAtBounds
        layer.enabled: mascaraLista.activa
        layer.effect: MultiEffect { maskEnabled: true; maskSource: mascaraLista; maskSpreadAtMin: 1 }
        delegate: Item {
            id: f
            required property var modelData
            required property int index
            width: lista.width; height: 30
            Rectangle {
                id: casilla
                anchors.verticalCenter: parent.verticalCenter
                width: 20; height: 20; radius: 6
                color: f.modelData.hecha ? Tema.alfa(Tema.acento, 0.85) : "transparent"
                border.width: 1.5; border.color: f.modelData.hecha ? Tema.acento : Tema.alfa(Tema.textoFuerte, 0.4)
                Behavior on color { MovColor { clave: "hover" } }
                Icono { anchors.centerIn: parent; nombre: "hecho"; lado: 14; color: Tema.sobreAcento
                        scale: f.modelData.hecha ? 1 : 0; visible: scale > 0.01
                        Behavior on scale { Mov { clave: "golpe"; curvaNombre: f.modelData.hecha ? "rebote" : "sale" } } }
                Onda { id: luzM; radio: 6; color: Tema.brilloFin; fuerza: 0.45 }
                Toque { id: toqueM; pulsado: false }
                MouseArea {
                    anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        if (!f.modelData.hecha) {
                            luzM.lanzar(); toqueM.latir(2)   // lograda: se enciende y late una vez, sin chispas
                            Avisos.sonar("task-complete")
                        }
                        m.marcar(f.index)
                    }
                }
            }
            Texto {
                x: 30; anchors.verticalCenter: parent.verticalCenter
                width: parent.width - x - 26; elide: Text.ElideRight
                text: f.modelData.texto; estilo: "control"
                color: f.modelData.hecha ? Tema.textoSecundario : Tema.textoFuerte
                font.strikeout: !!f.modelData.hecha
            }
            Icono {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                nombre: "cerrar"; lado: 14; color: Tema.textoSecundario
                opacity: zq.containsMouse || zf.containsMouse ? 1 : 0
                MouseArea { id: zq; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: m.quitar(f.index) }
            }
            MouseArea { id: zf; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton; z: -1 }
        }
    }
    MascaraBordes { id: mascaraLista; hoja: lista; anchors.fill: lista; arribaPx: 18; abajoPx: 22 }
    Rectangle {   // dónde va la lista, a la derecha, solo si hay más de las que caben
        visible: lista.interactive
        x: parent.width - 3; width: 3; radius: 1.5
        y: lista.visibleArea.yPosition * parent.height
        height: Math.max(18, lista.visibleArea.heightRatio * parent.height)
        color: Tema.alfa(Tema.textoFuerte, 0.22)
    }
    }
    Texto {
        visible: !!m.juego && (m.suyo.misiones || []).length === 0
        width: m.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
        text: m.juego ? Idioma.t("¿Qué quieres lograr en {juego}? Una misión, un logro, algo por construir.", { juego: m.juego.nombre })
                      : Idioma.t("¿Qué quieres lograr en este juego? Una misión, un logro, algo por construir.")
    }
    Campo {
        visible: !!m.juego
        width: m.width; icono: "mas"; pista: Idioma.t("Nueva misión")
        onAceptado: { m.agregar(texto); texto = "" }
    }

    // ── Apuntes del juego: rutas, códigos, dónde dejaste algo ──
    Rectangle {
        visible: !!m.juego
        width: m.width; height: Math.max(70, nota.implicitHeight + 18); radius: 12
        color: Tema.alfa(Tema.tinte, nota.activeFocus ? 0.11 : 0.06)
        border.width: nota.activeFocus ? 1 : 0; border.color: Tema.alfa(Tema.acento, 0.6)
        Timer { id: guardarNota; interval: 600; onTriggered: m.volcarNota() }
        // al cerrar el panel (o salir del Inicio) con la nota a medio guardar, se guarda igual
        Component.onDestruction: m.volcarNota()
        TextEdit {
            id: nota
            anchors { fill: parent; margins: 9 }
            wrapMode: TextEdit.Wrap; selectByMouse: true
            color: Tema.textoFuerte; selectionColor: Tema.alfa(Tema.acento, 0.45)
            font.family: Tema.letra.familia || "Nunito"; font.pointSize: Tema.puntos("base")
            // al cambiar de juego (o si el archivo cambió fuera) se muestra lo suyo, salvo mientras escribes
            readonly property string guardada: m.suyo.nota || ""
            onGuardadaChanged: if (!activeFocus && !m._notaSucioDe) text = guardada
            readonly property string deJuego: m.juego ? m.juego.id : ""
            onDeJuegoChanged: { m.volcarNota(); focus = false; text = guardada }
            Component.onCompleted: text = guardada
            onTextChanged: if (activeFocus && m.juego) { m._notaSucioDe = m.juego.id; guardarNota.restart() }
            Text {
                visible: nota.text === "" && !nota.activeFocus
                width: nota.width; wrapMode: Text.WordWrap
                text: Idioma.t("Apuntes: rutas, códigos, dónde dejaste algo…")
                color: Tema.textoSecundario; font: nota.font
            }
        }
    }
    Texto {
        visible: m.juegos.length === 0
        width: m.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
        text: m.elemento ? Idioma.t("Cuando instales juegos de {nombre}, aquí anotas sus misiones.", { nombre: m.elemento.nombre })
                         : Idioma.t("Cuando instales juegos, aquí anotas sus misiones.")
    }
}
