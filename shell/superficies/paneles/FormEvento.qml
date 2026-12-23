// SPDX-License-Identifier: GPL-3.0-or-later
// Un evento nuevo, o uno que se cambia (05 §9), dentro del calendario: título, horas y a qué elemento va. El día es el
// elegido en el calendario: tocar otro mientras está abierto lo mueve ahí. Sus botones van en la línea del día, siempre a la vista. Si termina antes de la hora en que empieza,
// termina al día siguiente, y lo dice.
import QtQuick
import Quickshell.Hyprland
import qs.comun
import qs.controles

Column {
    id: f
    property date dia: new Date()
    property var evento: null               // el que se cambia, de agenda.json; null: uno nuevo
    property string elemento: ""
    property bool enviando: false
    signal listo()
    signal abierto()
    spacing: 8

    function nuevo(t, h) { evento = null; elemento = ""; titulo.error = ""; titulo.texto = t; hora.texto = h ? Tema.horaDe(h) : ""; fin.texto = ""; abierto(); enfoca.start() }
    function editar(ev) { evento = ev; elemento = ev.elemento || ""; titulo.error = ""; titulo.texto = ev.titulo; hora.poner(ev.hora); fin.poner(ev.fin); abierto(); enfoca.start() }
    function cerrar() { evento = null; titulo.error = ""; listo() }
    Timer { id: enfoca; interval: 80; onTriggered: (titulo.texto === "" || f.evento ? titulo : hora.texto === "" ? hora : titulo).enfocar() }
    readonly property bool puede: !enviando && titulo.texto.trim() !== "" && hora.bien && fin.bien && (!fin.valor || (hora.valor !== "" && (fin.valor !== hora.valor || varios)))
    readonly property bool varios: !!(evento && evento.hasta)
    readonly property string fecha: Qt.formatDate(dia, "yyyy-MM-dd")
    // un evento de varios días que se abrió en uno de en medio sigue empezando cuando empezaba, salvo que se elija otro día
    property date _alAbrir: new Date()
    onEventoChanged: _alAbrir = dia
    readonly property bool movido: !!evento && !Fechas.mismo(dia, _alAbrir)

    function guardar() {
        if (!puede) return
        enviando = true
        const luego = (ok, m) => { f.enviando = false; if (ok) f.cerrar(); else titulo.error = m }
        if (!evento) { Estado.ordenLuego(["agenda", "agregar", titulo.texto.trim(), fecha, hora.valor, fin.valor, elemento], luego); return }
        const c = []
        if (titulo.texto.trim() !== evento.titulo) c.push("titulo=" + titulo.texto.trim())
        if (movido) c.push("fecha=" + fecha)
        if (hora.valor !== (evento.hora || "")) c.push("hora=" + (hora.valor || "-"))
        if (fin.valor !== (evento.fin || "") || hora.valor !== (evento.hora || "")) c.push("fin=" + (fin.valor || "-"))
        if (elemento !== (evento.elemento || "")) c.push("elemento=" + (elemento || "-"))
        if (!c.length) { luego(true, ""); return }
        Estado.ordenLuego(["agenda", "editar", evento.id].concat(c), luego)
    }
    function tecla(ev) { if (ev.key === Qt.Key_Escape) { f.cerrar(); ev.accepted = true } }

    Campo { id: titulo; width: f.width; pista: Idioma.t("Título del evento")
            onTextoChanged: if (error) error = ""
            onAceptado: f.guardar()
            alTeclear: ev => f.tecla(ev) }
    Row {
        width: f.width; spacing: 8
        CampoHora { id: hora; width: (f.width - 8) / 2; pista: Idioma.t("Hora (por ejemplo, {hora})", { hora: Tema.horaDe("18:30") }); onAceptado: f.guardar(); alTeclear: ev => f.tecla(ev) }
        CampoHora { id: fin; width: (f.width - 8) / 2; pista: Idioma.t("Fin (opcional)"); onAceptado: f.guardar(); alTeclear: ev => f.tecla(ev)
                    queja: foco || !valor ? "" : !hora.valor && hora.bien ? Idioma.t("Pon la hora inicial") : valor === hora.valor && !f.varios ? Idioma.t("Debe ser después") : "" }
    }
    Texto { visible: text !== ""; estilo: "meta"; color: Tema.textoSecundario
            text: f.varios ? Idioma.t("Dura hasta el {fecha}.", { fecha: Idioma.fechaCorta(f.evento.hasta) })
                : hora.valor && fin.valor && fin.valor < hora.valor ? Idioma.t("Termina al día siguiente.") : "" }
    // a qué elemento va: su color en el calendario, y sale en su Inicio
    Flow {
        width: f.width; spacing: 6
        // los del entorno en el que se está, primero
        readonly property var els: {
            const l = Fechas.enUso.filter(x => { const e = Estado.entornos.find(y => y.id === x.entorno) || {}; return e.plantilla !== "juegos" && e.plantilla !== "medios" })
            const w = Hyprland.focusedWorkspace, e = Estado.entorno(w ? Math.floor(w.id % 200000 / 1000) : 0).id
            const aqui = x => x.entorno === e || x.id === (f.evento || {}).elemento
            return l.filter(aqui).concat(l.filter(x => !aqui(x)))
        }
        visible: els.length > 0
        Repeater {
            model: parent.els.slice(0, 14)
            Chip { required property var modelData; filtro: true; texto: modelData.nombre; elegido: f.elemento === modelData.id
                   onPulsado: f.elemento = elegido ? "" : modelData.id }
        }
    }
}
