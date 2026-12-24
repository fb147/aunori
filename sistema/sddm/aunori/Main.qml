// SPDX-License-Identifier: GPL-3.0-or-later
// Pantalla de entrada de Aunori (04 §6.2, 05 §17). Fondo desenfocado, reloj de 92 px,
// tarjeta de vidrio con filo especular, inicial con halo radial, contraseña con foco y enviar,
// selector de sesión y botones de energía; cascada de entrada y salida coherente.
// Colores: theme.conf(.user).
import QtQuick
import QtQuick.Effects
import QtQuick.Shapes
import Qt.labs.folderlistmodel

Rectangle {
    id: raiz
    width: 1920; height: 1080
    color: config.fondo

    readonly property color cFondo: config.fondo
    readonly property color cVidrio: config.vidrio
    readonly property color cAcento: config.acento
    readonly property color cAcento2: config.acento2
    readonly property color cTexto: config.texto_fuerte
    readonly property color cSec: config.texto_secundario
    readonly property color cError: config.error
    readonly property color cAviso: config.aviso
    function alfa(c, a) { return Qt.rgba(c.r, c.g, c.b, a) }
    // Diseñado para 1920×1080: cada pantalla lo escala a la suya (2560×1600, 4K), sea cual sea el
    // compositor. En las más chicas no se encoge.
    readonly property real k: Math.max(1, Math.min(width / 1920, height / 1080))
    readonly property real s: lienzo.height / 1100
    // Con varias pantallas la tarjeta sale en la principal y en la que tenga el teclado, no en todas
    readonly property bool conTarjeta: primaryScreen || Window.active

    // Idioma de la pantalla de entrada: lo escribe el instalador o aunori-raiz en theme.conf.user
    readonly property var _textos: ({
        es: {
            sesion: "Sesión", clave: "Contraseña", mal: "Contraseña incorrecta", espera: "Demasiados intentos: espera {n} min",
            mayus: "Bloq Mayús está activado", respaldo: "Respaldo", respaldoPar: "(respaldo)", sesionRespaldo: "Sesión de respaldo",
            otros: "Otros escritorios",
            reiniciar: "Reiniciar", apagar: "Apagar",
            dias: ["Domingo", "Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"],
            meses: ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
            fmt: "{dia} {d} de {mes}"
        },
        en: {
            sesion: "Session", clave: "Password", mal: "Incorrect password", espera: "Too many attempts: wait {n} min",
            mayus: "Caps Lock is on", respaldo: "Fallback", respaldoPar: "(fallback)", sesionRespaldo: "Fallback session",
            otros: "Other desktops",
            reiniciar: "Restart", apagar: "Shut down",
            dias: ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            meses: ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
            fmt: "{dia}, {mes} {d}"
        },
        pt: {
            sesion: "Sessão", clave: "Senha", mal: "Senha incorreta", espera: "Muitas tentativas: aguarde {n} min",
            mayus: "Caps Lock está ativado", respaldo: "Alternativa", respaldoPar: "(alternativa)",
            reiniciar: "Reiniciar", apagar: "Desligar",
            dias: ["Domingo", "Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado"],
            meses: ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"],
            fmt: "{dia}, {d} de {mes}"
        },
        it: {
            sesion: "Sessione", clave: "Password", mal: "Password errata", espera: "Troppi tentativi: attendi {n} min",
            mayus: "Bloc Maiusc è attivo", respaldo: "Ripiego", respaldoPar: "(ripiego)",
            reiniciar: "Riavvia", apagar: "Spegni",
            dias: ["Domenica", "Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato"],
            meses: ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"],
            fmt: "{dia} {d} {mes}"
        },
        ru: {
            sesion: "Сессия", clave: "Пароль", mal: "Неверный пароль", espera: "Слишком много попыток: подождите {n} мин",
            mayus: "Включён Caps Lock", respaldo: "Резерв", respaldoPar: "(резерв)",
            reiniciar: "Перезагрузить", apagar: "Выключить",
            dias: ["Воскресенье", "Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота"],
            meses: ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
            fmt: "{dia}, {d} {mes}"
        }
    })
    readonly property string idioma: {
        const c = String(config.idioma || "").trim().toLowerCase()
        if (_textos[c]) return c
        const loc = String(Qt.locale().name || "").toLowerCase().split("_")[0]
        return _textos[loc] ? loc : "en"
    }
    readonly property var txt: _textos[idioma] || _textos.en

    // Curvas de Aunori: entrada amplia que se posa, calma y salida suave
    readonly property var cEntra: [0.14, 1, 0.28, 1, 1, 1]
    readonly property var cCalma: [0.16, 1, 0.30, 1, 1, 1]
    readonly property var cSale: [0.30, 0, 0.70, 1, 1, 1]
    readonly property var cRebote: [0.32, 1.45, 0.60, 1, 1, 1]   // el toque de Aunori: al soltar, un solo rebote medido
    readonly property int tRebote: 380
    readonly property int tPaso: 65
    readonly property int tCascada: 560
    readonly property int tEntrada: 760
    readonly property int tSalida: 340
    readonly property int tVelo: 240
    readonly property int tHover: 220
    readonly property int tPulsar: 130

    property bool iniciado: false
    property bool listaAbierta: false
    property real pildoraY: 0              // dónde está la píldora de sesión al abrir la lista
    property bool saliendo: false
    Component.onCompleted: { iniciado = true; clave.forceActiveFocus() }

    // ── Sesión (04 §6.2): Aunori y su respaldo. Las que solo vienen de rebote con un programa no son un escritorio y no
    // salen: «Hyprland» y «Niri» a secas (los motores de las dos) y un «Plasma» sin sus paneles, que llega con lo que da
    // sus colores a las apps de KDE. Un escritorio de verdad (GNOME, Plasma completo) va en «Otros escritorios». Sin el
    // módulo «niri», Aunori es «Hyprland» y el respaldo, Plasma si está completo ──
    FolderListModel { id: paneles; folder: raiz.dePlasma; nameFilters: ["metadata.json"]; showDirs: false }
    FolderListModel { id: niriPropio; folder: raiz.delRespaldo; nameFilters: ["con-niri"]; showDirs: false }
    property url dePlasma: "file:///usr/share/plasma/shells/org.kde.plasma.desktop"      // de plasma-desktop, no de sus bibliotecas
    property url delRespaldo: "file:///usr/share/aunori/respaldo"      // «con-niri»: la persona ya usaba niri (módulo «niri»)
    // Si la carpeta no existe, Qt contesta con la carpeta de trabajo: se mira que el archivo sea justo ese
    readonly property bool conPlasma: paneles.count > 0 && String(paneles.get(0, "fileUrl")) === dePlasma + "/metadata.json"
    readonly property bool conNiri: niriPropio.count > 0 && String(niriPropio.get(0, "fileUrl")) === delRespaldo + "/con-niri"
    readonly property var sesiones: {
        const l = []
        for (let i = 0; i < sessionModel.rowCount(); i++) {
            const f = String(sessionModel.data(sessionModel.index(i, 0), Qt.UserRole + 2) || "").split("/").pop().replace(/\.desktop$/, "")
            const n = String(sessionModel.data(sessionModel.index(i, 0), Qt.UserRole + 4) || "")
            l.push({ i: i, archivo: f, nombre: f === "aunori" ? "Aunori" : f === "aunori-respaldo" ? (txt.sesionRespaldo || _textos.en.sesionRespaldo) : n,
                     lugar: f === "aunori" ? 0 : f === "aunori-respaldo" ? 1 : f === "hyprland" ? 2 : 3 })
        }
        return l.sort((a, b) => a.lugar - b.lugar || a.i - b.i)
    }
    readonly property bool conRespaldo: sesiones.some(x => x.lugar === 1)
    readonly property bool conAunori: sesiones.some(x => x.lugar === 0)
    function deRebote(x) {
        return x.archivo === "hyprland-uwsm" || (conAunori && x.archivo === "hyprland") || (conRespaldo && x.archivo === "niri" && !conNiri)
            || (x.archivo.startsWith("plasma") && !conPlasma)
    }
    readonly property var visibles: { const v = sesiones.filter(x => !deRebote(x)); return v.length ? v : sesiones }
    readonly property var aLaVista: visibles.filter(x => x.lugar < 2 || esPlasma(x) || (!conAunori && x.lugar === 2))
    readonly property var otras: aLaVista.length ? visibles.filter(x => !aLaVista.includes(x)) : []
    property bool otrasAbiertas: false
    onListaAbiertaChanged: if (listaAbierta) otrasAbiertas = otras.some(x => x.i === sesion)
    // Con la de respaldo puesta, siempre Aunori: ninguna otra viene marcada por haber sido la última. La de respaldo, solo
    // si así se eligió en Ajustes: que nadie se quede en ella sin querer. Sin ella, la última que se usó
    property int sesion: {
        const de = f => (visibles.find(x => x.archivo === f) || { i: -1 }).i
        if (config.sesion === "aunori-respaldo" && conRespaldo) return de("aunori-respaldo")
        if (de("aunori") >= 0) return de("aunori")
        const ultima = visibles.find(x => x.i === sessionModel.lastIndex) || visibles.find(x => x.archivo === "hyprland") || visibles[0]
        return ultima ? ultima.i : 0
    }
    readonly property var elegida: sesiones.find(x => x.i === sesion) || ({ archivo: "", nombre: "", lugar: 3 })
    function esPlasma(x) { return !conRespaldo && x.nombre.toLowerCase().indexOf("plasma") >= 0 }
    readonly property bool respaldo: elegida.lugar === 1 || esPlasma(elegida)

    property string usuario: userModel.lastUser || (userModel.count > 0 ? userModel.data(userModel.index(0, 0), Qt.UserRole + 1) : "")
    property bool fallo: false
    // Tras varios fallos, PAM (pam_faillock) rechaza un rato hasta la contraseña buena; lo cuenta en dos mensajes, en
    // el idioma del sistema: cuántos fallos van y cuántos minutos faltan. Sin decirlo, parecía que estaba mal escrita
    property var notas: []
    property int espera: 0
    // Bloq Mayús: en Wayland SDDM no lo sabe, así que también se deduce de lo que se escribe
    property bool mayusVista: false
    readonly property bool mayus: keyboard.capsLock || mayusVista
    function enviarClave() {
        if (saliendo) return
        notas = []
        sddm.login(raiz.usuario, clave.text, raiz.sesion)
    }

    Connections {
        target: sddm
        function onInformationMessage(texto) { raiz.notas.push(String(texto)) }
        function onLoginFailed() {
            const cifras = raiz.notas.map(n => (n.match(/\d+/) || [])[0]).filter(n => n !== undefined)
            raiz.espera = cifras.length > 1 ? Number(cifras[cifras.length - 1]) : cifras.length ? 10 : 0
            raiz.fallo = true
            clave.text = ""
            temblor.restart()
            clave.forceActiveFocus()
        }
        function onLoginSucceeded() {
            raiz.listaAbierta = false
            raiz.saliendo = true
            salida.start()
        }
    }

    // ── Fondo: de «fondo» a la imagen en 680 ms, desenfocado ──
    // El desenfoque trabaja siempre al mismo tamaño y se escala hasta cubrir la pantalla: si cambiaba de
    // tamaño (al reconectar un monitor) la imagen salía estirada.
    Item {
        id: cielo
        anchors.centerIn: parent
        width: 1920; height: 1200
        scale: Math.max(raiz.width / width, raiz.height / height)
        Image {
            id: imagen
            anchors.fill: parent
            source: config.fondoImagen ? "file://" + config.fondoImagen : ""
            fillMode: Image.PreserveAspectCrop
            sourceSize: Qt.size(1920, 1200)
            visible: false
        }
        MultiEffect {
            id: fondo
            anchors.fill: parent
            source: imagen
            blurEnabled: true; blur: 0.7; blurMax: 48
            brightness: -0.12
            opacity: 0
            NumberAnimation on opacity {
                running: raiz.iniciado
                to: 1; duration: raiz.tEntrada
                easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra
            }
        }
    }

    // ── El fondo respira: velo y dos orbes en textura cacheada (256×256) ──
    Rectangle {
        id: tono
        anchors.fill: parent
        opacity: 0.16
        property color c: raiz.cAcento
        SequentialAnimation on c {
            running: !raiz.saliendo
            loops: Animation.Infinite
            ColorAnimation { to: raiz.cAcento2; duration: 30000; easing.type: Easing.InOutSine }
            ColorAnimation { to: raiz.cAcento; duration: 30000; easing.type: Easing.InOutSine }
        }
        gradient: Gradient {
            GradientStop { position: 0; color: raiz.alfa(tono.c, 0.0) }
            GradientStop { position: 1; color: raiz.alfa(tono.c, 1.0) }
        }
    }
    Repeater {
        model: [{ x: 0.22, y: 0.30, c: raiz.cAcento, t: 9000 }, { x: 0.78, y: 0.68, c: raiz.cAcento2, t: 11000 }]
        Shape {
            id: halo
            required property var modelData
            width: raiz.width * 0.75; height: width
            x: raiz.width * modelData.x - width / 2; y: raiz.height * modelData.y - height / 2
            layer.enabled: true
            layer.textureSize: Qt.size(256, 256)
            layer.smooth: true
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeWidth: 0; strokeColor: "transparent"
                fillGradient: RadialGradient {
                    centerX: halo.width / 2; centerY: halo.height / 2; focalX: centerX; focalY: centerY
                    centerRadius: halo.width / 2; focalRadius: 0
                    GradientStop { position: 0.0; color: raiz.alfa(halo.modelData.c, 0.6) }
                    GradientStop { position: 0.5; color: raiz.alfa(halo.modelData.c, 0.22) }
                    GradientStop { position: 1.0; color: raiz.alfa(halo.modelData.c, 0) }
                }
                PathRectangle { x: 0; y: 0; width: halo.width; height: halo.height }
            }
            opacity: 0.10
            SequentialAnimation on opacity {
                running: !raiz.saliendo
                loops: Animation.Infinite
                NumberAnimation { to: 0.24; duration: halo.modelData.t; easing.type: Easing.InOutSine }
                NumberAnimation { to: 0.08; duration: halo.modelData.t; easing.type: Easing.InOutSine }
            }
            SequentialAnimation on scale {
                running: !raiz.saliendo
                loops: Animation.Infinite
                NumberAnimation { to: 1.12; duration: halo.modelData.t; easing.type: Easing.InOutSine }
                NumberAnimation { to: 0.94; duration: halo.modelData.t; easing.type: Easing.InOutSine }
            }
        }
    }

    // Partículas pastel flotando muy despacio en el cielo de entrada
    Repeater {
        model: [
            { x: 0.12, y: 0.18, r: 6, c: 0, d: 5200 }, { x: 0.24, y: 0.34, r: 4, c: 1, d: 6400 },
            { x: 0.36, y: 0.14, r: 5, c: 2, d: 5800 }, { x: 0.64, y: 0.16, r: 6, c: 1, d: 6100 },
            { x: 0.78, y: 0.26, r: 4, c: 0, d: 5400 }, { x: 0.88, y: 0.42, r: 5, c: 2, d: 6700 },
            { x: 0.18, y: 0.72, r: 5, c: 1, d: 6000 }, { x: 0.30, y: 0.84, r: 4, c: 0, d: 5600 },
            { x: 0.72, y: 0.78, r: 6, c: 2, d: 6300 }, { x: 0.85, y: 0.68, r: 4, c: 1, d: 5100 }
        ]
        Rectangle {
            id: mota
            required property var modelData
            x: raiz.width * modelData.x - width / 2
            y: raiz.height * modelData.y - height / 2
            width: modelData.r * 2 * raiz.k; height: width; radius: width / 2
            color: modelData.c === 0 ? raiz.cAcento : (modelData.c === 1 ? raiz.cAcento2 : raiz.cTexto)
            opacity: 0.20
            SequentialAnimation on opacity {
                running: !raiz.saliendo; loops: Animation.Infinite
                NumberAnimation { to: 0.62; duration: mota.modelData.d; easing.type: Easing.InOutSine }
                NumberAnimation { to: 0.14; duration: mota.modelData.d; easing.type: Easing.InOutSine }
            }
            SequentialAnimation on scale {
                running: !raiz.saliendo; loops: Animation.Infinite
                NumberAnimation { to: 1.35; duration: mota.modelData.d; easing.type: Easing.InOutSine }
                NumberAnimation { to: 0.85; duration: mota.modelData.d; easing.type: Easing.InOutSine }
            }
        }
    }

    // Grano fino: evita anillos de cuantización en el desenfoque
    Image { anchors.fill: parent; source: "grano.png"; fillMode: Image.Tile; opacity: 0.035; smooth: false }

    // Cerrar selector al hacer clic fuera
    MouseArea {
        anchors.fill: parent
        enabled: raiz.listaAbierta
        onClicked: { raiz.listaAbierta = false; clave.forceActiveFocus() }
    }

    function formatearFecha(d) {
        const dia = raiz.txt.dias[d.getDay()], mes = raiz.txt.meses[d.getMonth()]
        return raiz.txt.fmt.replace("{dia}", dia).replace("{d}", d.getDate()).replace("{mes}", mes)
    }

    Item {
    id: lienzo
    width: raiz.width / raiz.k; height: raiz.height / raiz.k
    transformOrigin: Item.TopLeft; scale: raiz.k

    // ── Reloj y fecha (cascada 60 ms / 120 ms) ──
    Text {
        id: reloj
        anchors.horizontalCenter: parent.horizontalCenter
        y: 150 * raiz.s
        font.family: "Nunito"; font.weight: Font.Bold; font.pixelSize: 92
        color: raiz.cTexto
        text: Qt.formatTime(new Date(), "HH:mm")
        opacity: 0
        transform: Translate { id: relojMueve; y: 16 }
        SequentialAnimation {
            running: raiz.iniciado
            PauseAnimation { duration: raiz.tPaso }
            ParallelAnimation {
                NumberAnimation { target: reloj; property: "opacity"; to: 1; duration: raiz.tCascada; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra }
                NumberAnimation { target: relojMueve; property: "y"; to: 0; duration: raiz.tCascada; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra }
            }
        }
    }
    Text {
        id: fecha
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: reloj.bottom
        font.family: "Nunito"; font.pixelSize: 18
        color: raiz.cSec
        text: raiz.formatearFecha(new Date())
        opacity: 0
        transform: Translate { id: fechaMueve; y: 16 }
        SequentialAnimation {
            running: raiz.iniciado
            PauseAnimation { duration: raiz.tPaso * 2 }
            ParallelAnimation {
                NumberAnimation { target: fecha; property: "opacity"; to: 1; duration: raiz.tCascada; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra }
                NumberAnimation { target: fechaMueve; property: "y"; to: 0; duration: raiz.tCascada; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra }
            }
        }
    }
    Timer {
        interval: 1000; running: !raiz.saliendo; repeat: true
        onTriggered: {
            const ahora = new Date()
            reloj.text = Qt.formatTime(ahora, "HH:mm")
            fecha.text = raiz.formatearFecha(ahora)
        }
    }

    // ── Tarjeta de vidrio (cascada 180 ms) ──
    Item {
        id: tarjeta
        width: 420; height: 306
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.max(fecha.y + fecha.height + 32, parent.height * 0.42)
        transform: [Translate { id: tarjetaEntra; y: 16 }, Translate { id: mueve }]
        opacity: 0
        SequentialAnimation {
            running: raiz.iniciado
            PauseAnimation { duration: raiz.tPaso * 3 }
            ParallelAnimation {
                NumberAnimation { target: tarjeta; property: "opacity"; to: 1; duration: raiz.tCascada; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra }
                NumberAnimation { target: tarjetaEntra; property: "y"; to: 0; duration: raiz.tCascada; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra }
            }
        }

        Item {   // en una pantalla sin el teclado la tarjeta se retira; el reloj y el fondo se quedan
        id: hoja
        anchors.fill: parent
        opacity: raiz.conTarjeta ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma } }

        // 8 · sombra suave
        MultiEffect {
            anchors.fill: tarjetaRelleno
            source: tarjetaRelleno
            shadowEnabled: true
            shadowColor: raiz.alfa(raiz.cFondo, 0.55)
            shadowBlur: 0.85
            shadowVerticalOffset: 10
            shadowHorizontalOffset: 0
        }
        // 1 · relleno de vidrio
        Rectangle {
            id: tarjetaRelleno
            anchors.fill: parent; radius: 34
            color: raiz.alfa(raiz.cVidrio, 0.64)
        }
        // 5 · velo de luz superior
        Rectangle {
            anchors.fill: parent; radius: 34
            gradient: Gradient {
                GradientStop { position: 0; color: raiz.alfa(raiz.cTexto, 0.09) }
                GradientStop { position: 0.42; color: "transparent" }
            }
        }
        // 2 · borde de 1 px
        Rectangle {
            anchors.fill: parent; radius: 34
            color: "transparent"
            border.width: 1; border.color: raiz.alfa(raiz.cTexto, 0.18)
        }
        // 3 y 6 · filo especular superior de 1 px + acento sutil
        Rectangle {
            x: 34; y: 0; width: parent.width - 68; height: 1
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.0; color: "transparent" }
                GradientStop { position: 0.25; color: raiz.alfa(raiz.cAcento, 0.42) }
                GradientStop { position: 0.50; color: raiz.alfa(raiz.cTexto, 0.48) }
                GradientStop { position: 0.75; color: raiz.alfa(raiz.cAcento2, 0.45) }
                GradientStop { position: 1.0; color: "transparent" }
            }
        }
        // 4 · reflejo inferior sutil
        Rectangle {
            x: 28; y: parent.height - 1; width: parent.width - 56; height: 1
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.0; color: "transparent" }
                GradientStop { position: 0.5; color: raiz.alfa(raiz.cAcento2, 0.22) }
                GradientStop { position: 1.0; color: "transparent" }
            }
        }

        Column {
            id: colTarjeta
            anchors.centerIn: parent
            width: parent.width - 64
            spacing: 11

            // Avatar con halo radial suave y filo especular
            Item {
                anchors.horizontalCenter: parent.horizontalCenter
                width: 72; height: 72
                Shape {
                    id: avatarHalo
                    anchors.centerIn: parent
                    width: 118; height: 118
                    layer.enabled: true
                    layer.textureSize: Qt.size(128, 128)
                    layer.smooth: true
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath {
                        strokeWidth: 0; strokeColor: "transparent"
                        fillGradient: RadialGradient {
                            centerX: avatarHalo.width / 2; centerY: avatarHalo.height / 2; focalX: centerX; focalY: centerY
                            centerRadius: avatarHalo.width / 2; focalRadius: 0
                            GradientStop { position: 0.0; color: raiz.alfa(raiz.cAcento, 0.34) }
                            GradientStop { position: 0.55; color: raiz.alfa(raiz.cAcento2, 0.12) }
                            GradientStop { position: 1.0; color: raiz.alfa(raiz.cAcento2, 0) }
                        }
                        PathRectangle { x: 0; y: 0; width: avatarHalo.width; height: avatarHalo.height }
                    }
                }
                Rectangle {
                    anchors.fill: parent; radius: 36
                    gradient: Gradient { GradientStop { position: 0; color: raiz.cAcento } GradientStop { position: 1; color: raiz.cAcento2 } }
                    border.width: 1; border.color: raiz.alfa(raiz.cTexto, 0.28)
                    Text {
                        anchors.centerIn: parent
                        text: (raiz.usuario || "A").charAt(0).toUpperCase()
                        font.family: "Nunito"; font.weight: Font.Bold; font.pixelSize: 32
                        color: raiz.cFondo
                    }
                }
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: raiz.usuario || raiz.txt.sesion
                font.family: "Nunito"; font.weight: Font.DemiBold; font.pixelSize: 20
                color: raiz.cTexto
            }

            // Campo de contraseña con brillo de foco suave y flecha de enviar
            Item {
                width: parent.width; height: 48
                Rectangle {
                    anchors.fill: parent; anchors.margins: -4; radius: 28
                    color: "transparent"
                    border.width: 4
                    border.color: raiz.alfa(raiz.fallo ? raiz.cError : raiz.cAcento2, clave.activeFocus ? 0.22 : 0)
                    Behavior on border.color { ColorAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma } }
                }
                Rectangle {
                    anchors.fill: parent; radius: 24
                    color: raiz.alfa(raiz.cFondo, 0.62)
                    border.width: 1.5
                    border.color: raiz.fallo ? raiz.cError : (clave.activeFocus ? raiz.cAcento2 : raiz.alfa(raiz.cTexto, 0.20))
                    Behavior on border.color { ColorAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma } }

                    Rectangle {
                        x: 24; y: 1; width: parent.width - 48; height: 1
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0.0; color: "transparent" }
                            GradientStop { position: 0.5; color: raiz.alfa(raiz.cTexto, 0.22) }
                            GradientStop { position: 1.0; color: "transparent" }
                        }
                    }

                    TextInput {
                        id: clave
                        anchors.fill: parent; anchors.leftMargin: 20; anchors.rightMargin: 50
                        verticalAlignment: TextInput.AlignVCenter
                        echoMode: TextInput.Password; passwordCharacter: "•"
                        font.family: "Nunito"; font.pixelSize: 18; color: raiz.cTexto
                        focus: true
                        onTextChanged: if (text) raiz.fallo = false
                        onAccepted: raiz.enviarClave()
                        Keys.onEscapePressed: {
                            if (raiz.listaAbierta) raiz.listaAbierta = false
                            else if (clave.text.length > 0) clave.text = ""
                        }
                        Keys.onPressed: ev => {
                            ev.accepted = false
                            if (ev.key === Qt.Key_CapsLock) { if (!ev.isAutoRepeat) raiz.mayusVista = !raiz.mayusVista; return }
                            const may = ev.text.toUpperCase(), min = ev.text.toLowerCase()
                            if (ev.text.length === 1 && may !== min)   // una letra: ¿salió al revés de lo que dice Mayús?
                                raiz.mayusVista = (ev.text === may) !== Boolean(ev.modifiers & Qt.ShiftModifier)
                        }
                        Text {
                            visible: !clave.text
                            anchors.verticalCenter: parent.verticalCenter
                            text: raiz.txt.clave
                            font.family: "Nunito"; font.pixelSize: 18; color: raiz.cSec
                        }
                    }

                    // Botón enviar
                    Rectangle {
                        id: enviarBtn
                        width: 34; height: 34; radius: 17
                        anchors.right: parent.right; anchors.rightMargin: 7; anchors.verticalCenter: parent.verticalCenter
                        color: clave.text.length > 0
                             ? (enviarZona.pressed ? raiz.cAcento : raiz.alfa(raiz.cAcento, enviarZona.containsMouse ? 0.96 : 0.80))
                             : raiz.alfa(raiz.cTexto, enviarZona.containsMouse ? 0.16 : 0.08)
                        scale: enviarZona.pressed ? 0.90 : (enviarZona.containsMouse ? 1.05 : 1)
                        Behavior on color { ColorAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma } }
                        Behavior on scale { NumberAnimation { duration: enviarZona.pressed ? raiz.tPulsar : raiz.tRebote; easing.type: Easing.BezierSpline; easing.bezierCurve: enviarZona.pressed ? raiz.cCalma : raiz.cRebote } }

                        Shape {
                            anchors.centerIn: parent; width: 18; height: 18
                            preferredRendererType: Shape.CurveRenderer
                            ShapePath {
                                strokeWidth: 2
                                strokeColor: clave.text.length > 0 ? raiz.cFondo : raiz.cSec
                                fillColor: "transparent"
                                capStyle: ShapePath.RoundCap
                                joinStyle: ShapePath.RoundJoin
                                startX: 4; startY: 9
                                PathLine { x: 14; y: 9 }
                                PathMove { x: 10; y: 5 }
                                PathLine { x: 14; y: 9 }
                                PathLine { x: 10; y: 13 }
                            }
                        }
                        MouseArea {
                            id: enviarZona
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: raiz.enviarClave()
                        }
                    }
                }
            }

            // Aviso de error o Bloq Mayús
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                height: text !== "" ? 18 : 2
                verticalAlignment: Text.AlignVCenter
                opacity: text !== "" ? 1 : 0
                Behavior on height { NumberAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra } }
                Behavior on opacity { NumberAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma } }
                font.family: "Nunito"; font.pixelSize: 14
                color: raiz.fallo && !raiz.espera ? raiz.cError : raiz.cAviso
                text: raiz.fallo && raiz.espera ? raiz.txt.espera.replace("{n}", raiz.espera) : raiz.fallo ? raiz.txt.mal + (raiz.mayus ? " · " + raiz.txt.mayus : "")
                    : raiz.mayus ? raiz.txt.mayus : ""
            }

            // Píldora de sesión con ▾ giratorio
            Rectangle {
                id: pildoraSesion
                anchors.horizontalCenter: parent.horizontalCenter
                width: pilFila.implicitWidth + 32; height: 32; radius: 16
                color: raiz.respaldo
                     ? raiz.alfa(raiz.cAviso, pilZona.containsMouse ? 0.34 : 0.25)
                     : raiz.alfa(raiz.cTexto, (pilZona.containsMouse || raiz.listaAbierta) ? 0.14 : 0.08)
                border.width: 1
                border.color: raiz.respaldo ? raiz.cAviso : raiz.alfa(raiz.cTexto, (pilZona.containsMouse || raiz.listaAbierta) ? 0.24 : 0.10)
                scale: pilZona.pressed ? 0.96 : 1
                Behavior on color { ColorAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma } }
                Behavior on border.color { ColorAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma } }
                Behavior on scale { NumberAnimation { duration: pilZona.pressed ? raiz.tPulsar : raiz.tRebote; easing.type: Easing.BezierSpline; easing.bezierCurve: pilZona.pressed ? raiz.cCalma : raiz.cRebote } }

                Row {
                    id: pilFila
                    anchors.centerIn: parent
                    spacing: 6
                    Text {
                        font.family: "Nunito"; font.pixelSize: 14; color: raiz.cTexto
                        text: (raiz.elegida.nombre || raiz.txt.sesion) + (raiz.esPlasma(raiz.elegida) ? " · " + raiz.txt.respaldo : "")
                    }
                    Text {
                        font.family: "Nunito"; font.pixelSize: 14; color: raiz.cSec
                        text: "▾"
                        rotation: raiz.listaAbierta ? 180 : 0
                        Behavior on rotation { NumberAnimation { duration: 220; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra } }
                    }
                }
                MouseArea {
                    id: pilZona
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: { raiz.pildoraY = pildoraSesion.mapToItem(lienzo, 0, 0).y; raiz.listaAbierta = !raiz.listaAbierta }
                }
            }
        }
        }   // hoja
    }

    // ── Lista desplegable de sesiones con fundido/escala y hover en fila ──
    Item {
        id: lista
        visible: opacity > 0.01
        opacity: raiz.listaAbierta ? 1 : 0
        scale: raiz.listaAbierta ? 1 : 0.94
        // Debajo de la tarjeta, sin tapar la píldora; al desplegar «Otros escritorios» sube lo justo para caber. En una
        // pantalla baja, donde ni plegada cabe, se abre hacia arriba sobre la píldora
        readonly property bool abajoCabe: raiz.pildoraY + 38 + filas.implicitHeight + 16 <= lienzo.height - 8
        transformOrigin: abajoCabe ? Item.Top : Item.Bottom
        anchors.horizontalCenter: parent.horizontalCenter
        y: abajoCabe ? Math.min(tarjeta.y + tarjeta.height + 10, lienzo.height - 8 - height) : Math.max(8, raiz.pildoraY - height - 10)
        width: 260; height: col.implicitHeight + 16
        Behavior on opacity { NumberAnimation { duration: raiz.listaAbierta ? 200 : 150; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.listaAbierta ? raiz.cEntra : raiz.cSale } }
        Behavior on scale { NumberAnimation { duration: raiz.listaAbierta ? 200 : 150; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.listaAbierta ? raiz.cEntra : raiz.cSale } }

        MultiEffect {
            anchors.fill: listaFondo
            source: listaFondo
            shadowEnabled: true
            shadowColor: raiz.alfa(raiz.cFondo, 0.5)
            shadowBlur: 0.75
            shadowVerticalOffset: 8
        }
        Rectangle {
            id: listaFondo
            anchors.fill: parent; radius: 18
            color: raiz.alfa(raiz.cVidrio, 0.92)
            border.width: 1; border.color: raiz.alfa(raiz.cTexto, 0.16)
        }
        Rectangle {
            x: 18; y: 0; width: parent.width - 36; height: 1
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: raiz.alfa(raiz.cTexto, 0.35) }
                GradientStop { position: 1; color: "transparent" }
            }
        }
        Column {
            id: col
            anchors.centerIn: parent; width: parent.width - 16
            Column {
                id: filas
                width: parent.width
                spacing: 2
                Repeater { model: raiz.aLaVista.length ? raiz.aLaVista : raiz.visibles; delegate: filaSesion }
                Rectangle {
                    visible: raiz.otras.length > 0
                    width: parent.width; height: 32; radius: 12
                    color: otrasZona.containsMouse ? raiz.alfa(raiz.cTexto, 0.10) : "transparent"
                    scale: otrasZona.pressed ? 0.98 : 1
                    Behavior on color { ColorAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma } }
                    Behavior on scale { NumberAnimation { duration: otrasZona.pressed ? raiz.tPulsar : raiz.tRebote; easing.type: Easing.BezierSpline; easing.bezierCurve: otrasZona.pressed ? raiz.cCalma : raiz.cRebote } }
                    Text {
                        anchors.verticalCenter: parent.verticalCenter; x: 14
                        font.family: "Nunito"; font.pixelSize: 14; color: raiz.cSec
                        text: raiz.txt.otros || raiz._textos.en.otros
                    }
                    Text {
                        anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; anchors.rightMargin: 14
                        font.family: "Nunito"; font.pixelSize: 14; color: raiz.cSec
                        text: "▾"
                        rotation: raiz.otrasAbiertas ? 180 : 0
                        Behavior on rotation { NumberAnimation { duration: 220; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra } }
                    }
                    MouseArea {
                        id: otrasZona
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: raiz.otrasAbiertas = !raiz.otrasAbiertas
                    }
                }
            }
            Item {
                width: parent.width; clip: true
                height: raiz.otrasAbiertas ? otrasFilas.implicitHeight : 0
                opacity: raiz.otrasAbiertas ? 1 : 0
                Behavior on height { enabled: raiz.listaAbierta; NumberAnimation { duration: 220; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra } }
                Behavior on opacity { NumberAnimation { duration: 200; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra } }
                Column {
                    id: otrasFilas
                    width: parent.width
                    topPadding: 2; spacing: 2
                    Repeater { model: raiz.otras; delegate: filaSesion }
                }
            }
        }
    }
    Component {
        id: filaSesion
        Rectangle {
            id: fila
            required property var modelData
            readonly property bool ajena: raiz.otras.some(x => x.i === modelData.i)      // «modelData» es una copia
            width: parent ? parent.width : 0; height: ajena ? 30 : 36; radius: 12
            color: modelData.i === raiz.sesion
                 ? raiz.alfa(raiz.cAcento, filaZona.containsMouse ? 0.42 : 0.30)
                 : (filaZona.containsMouse ? raiz.alfa(raiz.cTexto, 0.10) : "transparent")
            scale: filaZona.pressed ? 0.98 : 1
            Behavior on color { ColorAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma } }
            Behavior on scale { NumberAnimation { duration: filaZona.pressed ? raiz.tPulsar : raiz.tRebote; easing.type: Easing.BezierSpline; easing.bezierCurve: filaZona.pressed ? raiz.cCalma : raiz.cRebote } }

            Text {
                anchors.verticalCenter: parent.verticalCenter; x: fila.ajena ? 26 : 14
                width: parent.width - x - 10; elide: Text.ElideRight
                text: fila.modelData.nombre + (raiz.esPlasma(fila.modelData) ? " " + raiz.txt.respaldoPar : "")
                font.family: "Nunito"; font.pixelSize: fila.ajena ? 14 : 15; color: fila.ajena ? raiz.cSec : raiz.cTexto
            }
            MouseArea {
                id: filaZona
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    raiz.sesion = fila.modelData.i
                    raiz.listaAbierta = false
                    clave.forceActiveFocus()
                }
            }
        }
    }

    // ── Botones de energía (cascada 240 ms) ──
    Row {
        id: botones
        anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 32
        spacing: 12
        opacity: 0
        transform: Translate { id: botonesMueve; y: 16 }
        SequentialAnimation {
            running: raiz.iniciado
            PauseAnimation { duration: raiz.tPaso * 4 }
            ParallelAnimation {
                NumberAnimation { target: botones; property: "opacity"; to: 1; duration: raiz.tCascada; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra }
                NumberAnimation { target: botonesMueve; property: "y"; to: 0; duration: raiz.tCascada; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cEntra }
            }
        }
        Repeater {
            model: [{ t: raiz.txt.reiniciar, f: () => sddm.reboot() }, { t: raiz.txt.apagar, f: () => sddm.powerOff() }]
            Rectangle {
                id: btnEnergia
                required property var modelData
                width: tx.implicitWidth + 32; height: 40; radius: 20
                color: raiz.alfa(raiz.cVidrio, zz.containsMouse ? 0.85 : 0.56)
                border.width: 1; border.color: raiz.alfa(raiz.cTexto, zz.containsMouse ? 0.28 : 0.14)
                scale: zz.pressed ? 0.93 : (zz.containsMouse ? 1.03 : 1)
                Behavior on color { ColorAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma } }
                Behavior on border.color { ColorAnimation { duration: raiz.tHover; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma } }
                Behavior on scale { NumberAnimation { duration: zz.pressed ? raiz.tPulsar : raiz.tRebote; easing.type: Easing.BezierSpline; easing.bezierCurve: zz.pressed ? raiz.cCalma : raiz.cRebote } }

                Rectangle {
                    x: 20; y: 0; width: parent.width - 40; height: 1
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: "transparent" }
                        GradientStop { position: 0.5; color: raiz.alfa(raiz.cTexto, zz.containsMouse ? 0.35 : 0.20) }
                        GradientStop { position: 1; color: "transparent" }
                    }
                }
                Text { id: tx; anchors.centerIn: parent; text: btnEnergia.modelData.t; font.family: "Nunito"; font.pixelSize: 15; color: raiz.cTexto }
                MouseArea {
                    id: zz
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: btnEnergia.modelData.f()
                }
            }
        }
    }

    }   // lienzo

    // Contraseña rechazada: ±6 px tres veces en 300 ms, sin rebote
    SequentialAnimation {
        id: temblor
        loops: 3
        NumberAnimation { target: mueve; property: "x"; to: 6; duration: 25; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma }
        NumberAnimation { target: mueve; property: "x"; to: -6; duration: 50; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma }
        NumberAnimation { target: mueve; property: "x"; to: 0; duration: 25; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma }
    }

    // Al aceptar: UI sale en 220–300 ms, fondo desenfoca a 0, velo cubre al final (después del desenfoque)
    Rectangle { id: velo; anchors.fill: parent; color: raiz.cFondo; opacity: 0 }
    ParallelAnimation {
        id: salida
        NumberAnimation { target: tarjeta; property: "scale"; to: 0.96; duration: raiz.tSalida; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cSale }
        NumberAnimation { target: tarjeta; property: "opacity"; to: 0; duration: raiz.tSalida; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cSale }
        NumberAnimation { target: reloj; property: "opacity"; to: 0; duration: 220; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cSale }
        NumberAnimation { target: fecha; property: "opacity"; to: 0; duration: 220; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cSale }
        NumberAnimation { target: botones; property: "opacity"; to: 0; duration: 220; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cSale }
        NumberAnimation { target: lista; property: "opacity"; to: 0; duration: 150; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cSale }
        NumberAnimation { target: fondo; property: "blur"; to: 0; duration: raiz.tSalida; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma }
        NumberAnimation { target: fondo; property: "brightness"; to: 0; duration: raiz.tSalida; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma }
        SequentialAnimation {
            PauseAnimation { duration: 140 }
            NumberAnimation { target: velo; property: "opacity"; to: 1; duration: raiz.tVelo; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.cCalma }
        }
    }
}
