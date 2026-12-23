// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que pide una red Wi-Fi para unirse (05 §4), en una tarjeta encima de la lista (RedesWifi): su contraseña; el usuario
// y la contraseña, si es de una escuela o empresa; y también el nombre y el tipo, si es «otra red» que no se ve.
// La contraseña sola la usa quien puso la tarjeta (señal «clave»). Lo demás lo conecta el motor (aunori red unirse), y
// mientras tanto la tarjeta sigue aquí: si algo no era, se corrige sin volver a escribirlo todo.
import QtQuick
import Quickshell.Networking
import qs.comun

Rectangle {
    id: t
    property var red: null                   // la red de la lista; null con «otra»: se escribe su nombre
    property bool otra: false
    property var visibles: []                // las que se ven: si la escrita es una de ellas, no está oculta
    readonly property bool abierta: !!red || otra
    readonly property bool ocupada: motor.ocupado
    signal conClave(string clave)
    signal unida(string nombre)
    signal cerrar()

    readonly property int tipo: red ? (empresa(red) ? 2 : 1) : tipos.visto     // 0 abierta · 1 contraseña · 2 usuario y contraseña
    function empresa(x) {
        const s = x.security
        return s === WifiSecurityType.Wpa2Eap || s === WifiSecurityType.WpaEap || s === WifiSecurityType.Wpa3SuiteB192
    }
    function abrir() {
        nombre.texto = ""; usuario.texto = ""; clave.texto = ""; dominio.texto = ""; clave.verClave = false
        mas = false; metodo.actual = 0; tipos.actual = 1; fallo = ""
        for (const c of [nombre, usuario, clave]) c.error = ""
        enfocar()
    }
    function enfocar() { (otra ? nombre : tipo === 2 && !usuario.texto ? usuario : clave).enfocar() }
    function unirse() {
        for (const c of [nombre, usuario, clave]) c.error = ""
        fallo = ""
        if (otra && !nombre.texto.trim()) { nombre.error = Idioma.t("Escribe el nombre de la red."); nombre.enfocar(); return }
        if (tipo === 2 && !usuario.texto.trim()) { usuario.error = Idioma.t("Escribe el usuario que te dieron para esta red."); usuario.enfocar(); return }
        if (tipo === 1 && clave.texto.length < 8) { clave.error = Idioma.t("Las contraseñas de Wi-Fi tienen al menos 8 caracteres."); clave.enfocar(); return }
        if (tipo === 2 && !clave.texto) { clave.error = Idioma.t("Escribe la contraseña."); clave.enfocar(); return }
        if (red && tipo === 1) { conClave(clave.texto); return }
        const n = red ? red.name : nombre.texto
        motor.cual = n
        motor.pedir(["red", "unirse"], JSON.stringify({ red: n, seguridad: ["abierta", "clave", "empresa"][tipo], usuario: usuario.texto, clave: tipo ? clave.texto : "",
                                                        dominio: dominio.texto, metodo: metodo.visto ? "ttls" : "peap", oculta: !visibles.some(x => x.name === n) }))
    }
    function dejar() { if (motor.running) motor.running = false; cerrar() }

    property bool mas: false
    property string fallo: ""
    Pedido {
        id: motor
        property string cual: ""
        onRespuesta: (ok, mensaje) => { if (!t.abierta) return; if (ok) t.unida(cual); else t.fallo = mensaje }
    }

    radius: 16
    height: abierta ? cont.implicitHeight + 24 : 0
    visible: height > 0; clip: true
    color: Tema.mezcla(Tema.vidrioElevado, Tema.acento, 0.10)
    border.width: 1; border.color: Tema.alfa(Tema.acento2, 0.45)
    Behavior on height { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }

    function _tecla(ev) { if (ev.key === Qt.Key_Escape) { dejar(); ev.accepted = true } }
    Column {
        id: cont
        x: 12; y: 12; width: parent.width - 24; spacing: 8
        Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "control"; font.weight: 700; color: Tema.textoFuerte
                text: t.otra ? Idioma.t("Otra red") : !t.red ? "" : t.tipo === 2 ? Idioma.t("Entrar a «{nombre}»", { nombre: t.red.name })
                                                                               : Idioma.t("Contraseña de «{nombre}»", { nombre: t.red.name }) }
        Campo { id: nombre; visible: t.otra; width: parent.width; enabled: !t.ocupada; pista: Idioma.t("Nombre de la red, con sus mayúsculas")
                onAceptado: t.tipo ? (t.tipo === 2 ? usuario : clave).enfocar() : t.unirse(); alTeclear: t._tecla }
        Segmentado { id: tipos; visible: t.otra; anchoMax: parent.width; enabled: !t.ocupada
                     opciones: [Idioma.t("Abierta"), Idioma.t("Contraseña"), Idioma.t("Con usuario")] }
        Texto { visible: t.tipo === 2; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario
                text: Idioma.t("Con tu cuenta de la escuela o del trabajo. El usuario suele llevar @ y el dominio.") }
        Campo { id: usuario; visible: t.tipo === 2; width: parent.width; enabled: !t.ocupada; pista: Idioma.t("Usuario")
                onAceptado: clave.enfocar(); alTeclear: t._tecla }
        Campo { id: clave; visible: t.tipo > 0; width: parent.width; secreto: true; enabled: !t.ocupada
                pista: t.tipo === 2 || t.otra ? Idioma.t("Contraseña") : Idioma.t("Escríbela aquí")
                onAceptado: t.unirse(); alTeclear: t._tecla }
        // lo que casi nunca hace falta
        Column {
            visible: t.tipo === 2 && t.mas; width: parent.width; spacing: 8
            Campo { id: dominio; width: parent.width; enabled: !t.ocupada; pista: Idioma.t("Dominio del servidor (opcional)"); onAceptado: t.unirse(); alTeclear: t._tecla }
            Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario
                    text: Idioma.t("Si te lo dieron, escríbelo: así se comprueba que la red es la de verdad antes de dar tu contraseña.") }
            Segmentado { id: metodo; anchoMax: parent.width; enabled: !t.ocupada; opciones: [Idioma.t("El de siempre (PEAP)"), "TTLS"] }
        }
        Texto { visible: t.fallo !== ""; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.error; text: t.fallo }
        Item {
            width: parent.width; height: botones.height
            Boton { visible: t.tipo === 2 && !t.mas && !t.ocupada && x + width < botones.x; mini: true; tipo: "secundario"; texto: Idioma.t("Más opciones"); onPulsado: t.mas = true }
            Texto { visible: t.ocupada; anchors.verticalCenter: parent.verticalCenter; width: botones.x - 8; elide: Text.ElideRight
                    estilo: "meta"; color: Tema.acento2; text: Idioma.t("Conectando…") }
            Row {
                id: botones
                anchors.right: parent.right; spacing: 8
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Cancelar"); onPulsado: t.dejar() }
                Boton { mini: true; texto: Idioma.t("Unirse"); enabled: !t.ocupada; onPulsado: t.unirse() }
            }
        }
    }
}
