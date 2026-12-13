// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Teclado y atajos: distribución (con cuenta atrás: un teclado mal puesto no deja
// escribir), repetición, Bloq Num y el panel de Atajos.
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Teclado y atajos"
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
    readonly property var nombres: ({ latam: "Español (Latinoamérica)", es: "Español (España)", us: "Inglés (EE. UU.)", gb: "Inglés (Reino Unido)",
                                      br: "Portugués (Brasil)", pt: "Portugués", fr: "Francés", de: "Alemán", it: "Italiano" })
    function nombreXkb(l) { const x = String(l || "us").split(",")[0]; return p.nombres[x] || x }
    readonly property var distribuciones: [["latam", "Español (Latinoamérica)"], ["es", "Español (España)"], ["us", "Inglés (EE. UU.)"],
                                           ["us,latam", "Inglés y español (Lat.)"], ["us,es", "Inglés y español (Esp.)"], ["gb", "Inglés (Reino Unido)"],
                                           ["br", "Portugués (Brasil)"], ["pt", "Portugués"], ["fr", "Francés"], ["de", "Alemán"], ["it", "Italiano"]]
    Grupo {
        Fila { aj: p.aj; clave: "teclado"; titulo: "Distribución"
               detalle: "Ahora: " + (p.distribuciones.find(d => d[0] === p.actual) || [0, p.nombreXkb(p.actual)])[1] + ((p.e.teclado || {}).layout ? "" : " (la detectada al instalar)") + ". Si no puedes escribir, vuelve sola en 15 s."
            Flow { spacing: 6; width: Math.min(560, p.width - 60)      // salta de línea si no cabe
                Repeater { model: p.distribuciones
                    Chip { required property var modelData; texto: modelData[1]; elegido: p.actual === modelData[0]
                           onPulsado: if (p.actual !== modelData[0]) p.hacer(["entrada", "teclado", modelData[0]], "teclado", true) } } } }
        Fila { aj: p.aj; clave: "arranque"; titulo: "Al desbloquear el disco"
               detalle: "La contraseña del disco se escribe con «" + p.nombreXkb(p.disco) + "». Ahí no se puede cambiar: si usas otra, ponla igual aquí. Al cambiarla, el arranque se actualiza en segundo plano (espera un momento antes de reiniciar)."
            Boton { mini: true; tipo: "secundario"; texto: "Usar la de la sesión"
                    enabled: p.disco.split(",")[0] !== ((p.e.teclado || {}).layout || p.detectada).split(",")[0]
                    onPulsado: p.hacer(["entrada", "arranque"], "arranque") } }
        Fila { aj: p.aj; clave: "repeticion"; titulo: "Repetición de teclas"
               detalle: "Velocidad " + Math.round(slTasa.visto) + " por segundo · empieza a los " + Math.round(slRetardo.visto) + " ms"
            Column { spacing: 8
                Deslizador { id: slTasa; width: 260; tipo: "brillo"; icono: "teclado"
                             minimo: 10; maximo: 60; paso: 1; conRueda: false
                             valor: p.e.tasa || 25
                             formato: v => Math.round(v) + " por segundo"
                             onSoltado: v => p.hacer(["entrada", "repeticion", String(Math.round(v)), String(Math.round(slRetardo.visto))], "repeticion") }
                Deslizador { id: slRetardo; width: 260; tipo: "brillo"; icono: "teclado"
                             minimo: 150; maximo: 1000; paso: 10; conRueda: false
                             valor: p.e.retardo || 600
                             formato: v => "Espera " + Math.round(v) + " ms"
                             onSoltado: v => p.hacer(["entrada", "repeticion", String(Math.round(slTasa.visto)), String(Math.round(v))], "repeticion") }
            } }
        Fila { aj: p.aj; clave: "numlock"; titulo: "Bloq Num al iniciar"
            Interruptor { encendido: p.e.numlock !== false; onCambiado: x => p.hacer(["entrada", "numlock", x ? "sí" : "no"], "numlock") } }
    }
    Grupo {
        Fila { aj: p.aj; clave: "atajos"; titulo: "Atajos"
               detalle: Estado.atajos.length + " atajos · " + Estado.atajos.filter(a => a.origen === "propio").length + " propios · Super + F8"
            Boton { mini: true; texto: "Abrir Atajos"; onPulsado: { p.aj.cerrar(); Estado.alternarPanel("atajos") } } }
    }
}
