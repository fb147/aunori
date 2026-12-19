// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Teclado y atajos: distribución (con cuenta atrás: un teclado mal puesto no deja
// escribir), repetición, Bloq Num, la luz del teclado RGB (si lo hay) y el panel de Atajos.
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Teclado y atajos")
    readonly property var e: p.est.entrada || ({})
    // la del disco (/etc/vconsole.conf) y la detectada al instalar
    FileView { id: fCons; path: "/etc/vconsole.conf"; printErrors: false; watchChanges: true; onFileChanged: reload() }
    FileView { id: fHw; path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori/hardware.json"; printErrors: false }
    readonly property var consolaAXkb: ({ "la-latin1": "latam", es: "es", us: "us", uk: "gb", "br-abnt2": "br", "pt-latin1": "pt", "fr-latin1": "fr", "de-latin1": "de", it: "it" })
    readonly property string disco: {
        const t = fCons.text() || ""
        const x = t.match(/^XKBLAYOUT=(\S+)/m)
        if (x) return x[1]
        const k = t.match(/^KEYMAP=(\S+)/m)
        return k ? (p.consolaAXkb[k[1]] || k[1]) : "us"
    }
    readonly property string actual: (p.e.teclado || {}).layout || p.detectada   // marcada aunque no se haya elegido
    readonly property string detectada: { try { return (JSON.parse(fHw.text() || "{}").teclado || {}).layout || "us" } catch (e) { return "us" } }
    // teclado RGB que sigue al tema (hardware.json, lo rehace aunori-sesion al entrar)
    readonly property var rgb: { try { return JSON.parse(fHw.text() || "{}").teclado_rgb || ({}) } catch (e) { return ({}) } }
    readonly property int brilloRgb: (p.est.apariencia || {}).teclado_brillo ?? 10
    readonly property var nombres: ({ latam: Idioma.t("Español (Latinoamérica)"), es: Idioma.t("Español (España)"), us: Idioma.t("Inglés (EE. UU.)"), gb: Idioma.t("Inglés (Reino Unido)"),
                                      br: Idioma.t("Portugués (Brasil)"), pt: Idioma.t("Portugués"), fr: Idioma.t("Francés"), de: Idioma.t("Alemán"), it: Idioma.t("Italiano") })
    function nombreXkb(l) { const x = String(l || "us").split(",")[0]; return p.nombres[x] || x }
    readonly property var distribuciones: [["latam", Idioma.t("Español (Latinoamérica)")], ["es", Idioma.t("Español (España)")], ["us", Idioma.t("Inglés (EE. UU.)")],
                                           ["us,latam", Idioma.t("Inglés y español (Lat.)")], ["us,es", Idioma.t("Inglés y español (Esp.)")], ["gb", Idioma.t("Inglés (Reino Unido)")],
                                           ["br", Idioma.t("Portugués (Brasil)")], ["pt", Idioma.t("Portugués")], ["fr", Idioma.t("Francés")], ["de", Idioma.t("Alemán")], ["it", Idioma.t("Italiano")]]
    Grupo {
        Fila { aj: p.aj; clave: "teclado"; titulo: Idioma.t("Distribución")
               readonly property string _nombreDist: (p.distribuciones.find(d => d[0] === p.actual) || [0, p.nombreXkb(p.actual)])[1]
               detalle: (p.e.teclado || {}).layout
                   ? Idioma.t("Ahora: {dist}. Si no puedes escribir, vuelve sola en 15 s.", { dist: _nombreDist })
                   : Idioma.t("Ahora: {dist} (la detectada al instalar). Si no puedes escribir, vuelve sola en 15 s.", { dist: _nombreDist })
            Flow { spacing: 6; width: Math.min(560, p.width - 60)      // salta de línea si no cabe
                Repeater { model: p.distribuciones
                    Chip { required property var modelData; texto: modelData[1]; elegido: p.actual === modelData[0]
                           onPulsado: if (p.actual !== modelData[0]) p.hacer(["entrada", "teclado", modelData[0]], "teclado", true) } } } }
        Fila { aj: p.aj; clave: "arranque"; titulo: Idioma.t("Al desbloquear el disco")
               detalle: Idioma.t("La contraseña del disco se escribe con «{dist}». Ahí no se puede cambiar: si usas otra, ponla igual aquí. Al cambiarla, el arranque se actualiza en segundo plano (espera un momento antes de reiniciar).", { dist: p.nombreXkb(p.disco) })
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Usar la de la sesión")
                    enabled: p.disco.split(",")[0] !== ((p.e.teclado || {}).layout || p.detectada).split(",")[0]
                    onPulsado: p.hacer(["entrada", "arranque"], "arranque") } }
        Fila { aj: p.aj; clave: "repeticion"; titulo: Idioma.t("Repetición de teclas")
               detalle: Idioma.t("Velocidad {tasa} por segundo · empieza a los {ms} ms", { tasa: Math.round(slTasa.visto), ms: Math.round(slRetardo.visto) })
            Column { spacing: 8
                Deslizador { id: slTasa; width: 260; tipo: "brillo"; icono: "teclado"
                             minimo: 10; maximo: 60; paso: 1; conRueda: false
                             valor: p.e.tasa || 25
                             formato: v => Idioma.t("{n} por segundo", { n: Math.round(v) })
                             onSoltado: v => p.hacer(["entrada", "repeticion", String(Math.round(v)), String(Math.round(slRetardo.visto))], "repeticion") }
                Deslizador { id: slRetardo; width: 260; tipo: "brillo"; icono: "teclado"
                             minimo: 150; maximo: 1000; paso: 10; conRueda: false
                             valor: p.e.retardo || 600
                             formato: v => Idioma.t("Espera {n} ms", { n: Math.round(v) })
                             onSoltado: v => p.hacer(["entrada", "repeticion", String(Math.round(slTasa.visto)), String(Math.round(v))], "repeticion") }
            } }
        Fila { aj: p.aj; clave: "teclado_rgb"; titulo: Idioma.t("Luz del teclado"); visible: p.rgb.hay === true
               detalle: !p.rgb.acceso ? Idioma.t("Falta el permiso para cambiar su color: instala el módulo con «./instalar --modulos teclado-rgb»")
                      : slRgb.visto < 1 ? Idioma.t("Apagada") : Idioma.t("Toma el color del tema · {n} %", { n: Math.round(slRgb.visto) })
            Deslizador { id: slRgb; width: 260; tipo: "brillo"; icono: "teclado"; enabled: p.rgb.acceso === true
                         minimo: 0; maximo: 100; paso: 5; conRueda: false
                         valor: p.brilloRgb
                         formato: v => v < 1 ? Idioma.t("Apagada") : Math.round(v) + " %"
                         onSoltado: v => p.hacer(["apariencia", "teclado_brillo", String(Math.round(v))], "teclado_rgb") } }
        Fila { aj: p.aj; clave: "numlock"; titulo: Idioma.t("Bloq Num al iniciar")
            Interruptor { encendido: p.e.numlock !== false; onCambiado: x => p.hacer(["entrada", "numlock", x ? "sí" : "no"], "numlock") } }
    }
    Grupo {
        Fila { aj: p.aj; clave: "atajos"; titulo: Idioma.t("Atajos")
               detalle: Idioma.t("{total} atajos · {propios} propios · Super + F8", { total: Estado.atajos.length, propios: Estado.atajos.filter(a => a.origen === "propio").length })
            Boton { mini: true; texto: Idioma.t("Abrir Atajos"); onPulsado: { p.aj.cerrar(); Estado.alternarPanel("atajos") } } }
    }
}
