// SPDX-License-Identifier: GPL-3.0-or-later
// Idioma del shell (05 §16, 09 §6.1): lee idiomas/<código>.json y traduce en vivo sin reiniciar.
// Las claves son los textos en español; «t()» y «n()» leen «rev» para que todas las ligaduras
// se recalculen al instante cuando cambia el idioma.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: idi

    readonly property var disponibles: [
        { codigo: "en", nombre: "English" },
        { codigo: "es", nombre: "Español" },
        { codigo: "pt", nombre: "Português" },
        { codigo: "it", nombre: "Italiano" },
        { codigo: "ru", nombre: "Русский" }
    ]
    readonly property var _validos: ["es", "en", "pt", "it", "ru"]
    readonly property var _locales: ({ es: "es_MX", en: "en_US", pt: "pt_BR", it: "it_IT", ru: "ru_RU" })

    readonly property var _metaEs: ({
        codigo: "es", nombre: "Español", locale: "es_MX.UTF-8",
        dias: ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"],
        dias_cortos: ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"],
        dias_inicial: ["L", "M", "X", "J", "V", "S", "D"],
        meses: ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
        meses_genitivo: ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
        meses_cortos: ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
        fecha_larga: "{dia} {d} de {mes}",
        fecha_corta: "{d}/{m}"
    })

    function _json(f) { try { return JSON.parse(f.text()) } catch (e) { return null } }

    function detectar(lang) {
        const raw = String(lang !== undefined ? lang : (Quickshell.env("LANG") || "")).trim().toLowerCase()
        const pref = raw.split(".")[0].split("_")[0].split("-")[0]
        return _validos.indexOf(pref) >= 0 ? pref : "en"
    }

    FileView {
        id: fAjustes
        path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori/ajustes.json"
        watchChanges: true
        onFileChanged: reload()
        blockLoading: true
        printErrors: false
    }

    // Cambio inmediato mientras el motor escribe ajustes.json (se limpia al coincidir)
    property string _temporal: ""
    readonly property string _guardado: {
        const aj = _json(fAjustes)
        const c = aj && aj.idioma ? aj.idioma.codigo : ""
        return _validos.indexOf(c) >= 0 ? c : ""
    }
    on_GuardadoChanged: if (_temporal && _guardado === _temporal) _temporal = ""

    // Lo elegido en Ajustes manda; si aún no hay, el de LANG. AUNORI_IDIOMA es solo del instalador:
    // si el shell la leyera, un cambio en Ajustes volvería al idioma de la variable.
    readonly property string codigo: {
        if (_temporal && _validos.indexOf(_temporal) >= 0) return _temporal
        return _guardado || detectar()
    }

    function elegir(cod) {
        if (_validos.indexOf(cod) >= 0) _temporal = cod
    }

    FileView {
        id: fDic
        path: idi.codigo === "es" ? "" : (Quickshell.shellDir + "/../idiomas/" + idi.codigo + ".json")
        watchChanges: true
        onFileChanged: reload()
        blockLoading: true
        printErrors: false
    }

    // lo que le falte a un idioma sale en inglés, no en español
    readonly property bool _conIngles: codigo !== "es" && codigo !== "en"
    FileView {
        id: fIngles
        path: idi._conIngles ? Quickshell.shellDir + "/../idiomas/en.json" : ""
        blockLoading: true
        printErrors: false
    }
    readonly property var _ingles: _conIngles ? (_json(fIngles) || ({})) : ({})

    readonly property var _dic: codigo === "es" ? ({}) : (_json(fDic) || ({}))
    property int rev: 0
    onCodigoChanged: rev++
    on_DicChanged: rev++

    readonly property var locale: {
        void rev
        return Qt.locale(_locales[codigo] || "en_US")
    }

    // 1.5 o 1,5: como escribe la región del sistema si habla este idioma (es_ES no es es_MX); si no, como el idioma
    readonly property string _decimal: { void rev; const s = Qt.locale(); return s.name.slice(0, 2) === codigo ? s.decimalPoint : locale.decimalPoint }
    // «40 %» en español y ruso, «40%» en los demás; en la barra siempre junto, que ahí no sobra lugar
    function pct(x) { return x + (codigo === "es" || codigo === "ru" ? " %" : "%") }
    function num(x, decimales) { return Number(x).toFixed(decimales || 0).replace(".", _decimal) }

    function nombreDe(cod) {
        const f = disponibles.find(x => x.codigo === cod)
        return f ? f.nombre : cod
    }

    function _sustituir(texto, vars) {
        if (!vars) return texto
        let s = texto
        for (const k in vars) s = s.split("{" + k + "}").join(String(vars[k]))
        return s
    }

    function t(texto, vars) {
        void rev
        return _sustituir(typeof _dic[texto] === "string" ? _dic[texto] : typeof _ingles[texto] === "string" ? _ingles[texto] : texto, vars)
    }

    function _indicePlural(cant, ruso) {
        const k = Math.abs(Math.floor(Number(cant) || 0))
        if (ruso) {
            const m10 = k % 10, m100 = k % 100
            if (m10 === 1 && m100 !== 11) return 0
            if (m10 >= 2 && m10 <= 4 && !(m100 >= 12 && m100 <= 14)) return 1
            return 2
        }
        return k === 1 ? 0 : 1
    }

    function n(cant, singular, plural, vars) {
        void rev
        const propio = Array.isArray(_dic[plural]), formas = propio ? _dic[plural] : _ingles[plural] || [singular, plural]
        return _sustituir(formas[_indicePlural(cant, propio && codigo === "ru")] || plural, Object.assign({ n: cant }, vars || {}))
    }

    function meta(clave) {
        void rev
        if (codigo !== "es" && _dic && _dic._meta && _dic._meta[clave] !== undefined) return _dic._meta[clave]
        return _metaEs[clave]
    }

    function fechaLarga(d) {
        void rev
        const dias = meta("dias"), meses = meta("meses_genitivo"), fmt = meta("fecha_larga")
        const dia = dias[(d.getDay() + 6) % 7], mes = meses[d.getMonth()]
        return _sustituir(fmt, { dia: dia, d: d.getDate(), mes: mes })
    }

    // «2026-12-14» → día y mes en el orden del idioma: 14/12, 12/14 (inglés), 14.12 (ruso)
    function fechaCorta(iso) {
        void rev
        if (!iso) return ""
        return _sustituir(meta("fecha_corta") || "{d}/{m}", { d: iso.slice(8, 10), m: iso.slice(5, 7) })
    }

    function mesAnio(d) {
        void rev
        const m = meta("meses")[d.getMonth()]
        return m.charAt(0).toUpperCase() + m.slice(1) + " " + d.getFullYear()
    }
}
