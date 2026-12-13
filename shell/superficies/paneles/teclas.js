// SPDX-License-Identifier: GPL-3.0-or-later
// La combinación pulsada, como la escribe Hyprland («SUPER + SHIFT + K»); "" si falta la tecla.
// La usan «+ Agregar» y el cambio de tecla en la fila.
.pragma library

function combinacion(e, Qt) {
    const solo = [Qt.Key_Shift, Qt.Key_Control, Qt.Key_Alt, Qt.Key_Meta, Qt.Key_Super_L, Qt.Key_Super_R, Qt.Key_AltGr]
    if (solo.indexOf(e.key) >= 0) return ""
    const k = nombre(e.key, Qt)
    if (!k) return ""
    const m = []
    if (e.modifiers & Qt.MetaModifier) m.push("SUPER")
    if (e.modifiers & Qt.ShiftModifier) m.push("SHIFT")
    if (e.modifiers & Qt.ControlModifier) m.push("CTRL")
    if (e.modifiers & Qt.AltModifier) m.push("ALT")
    return m.concat([k]).join(" + ")
}

function nombre(k, Qt) {
    if (k >= Qt.Key_A && k <= Qt.Key_Z) return String.fromCharCode(k)
    if (k >= Qt.Key_0 && k <= Qt.Key_9) return String.fromCharCode(k)
    if (k >= Qt.Key_F1 && k <= Qt.Key_F24) return "F" + (k - Qt.Key_F1 + 1)
    const t = {}
    t[Qt.Key_Left] = "left"; t[Qt.Key_Right] = "right"; t[Qt.Key_Up] = "up"; t[Qt.Key_Down] = "down"
    t[Qt.Key_Return] = "Return"; t[Qt.Key_Enter] = "Return"; t[Qt.Key_Space] = "space"; t[Qt.Key_Tab] = "Tab"; t[Qt.Key_Backtab] = "Tab"
    t[Qt.Key_Period] = "period"; t[Qt.Key_Comma] = "comma"; t[Qt.Key_Minus] = "minus"; t[Qt.Key_Plus] = "plus"
    t[Qt.Key_Slash] = "slash"; t[Qt.Key_Backspace] = "BackSpace"; t[Qt.Key_Delete] = "Delete"; t[Qt.Key_Insert] = "Insert"
    t[Qt.Key_Home] = "Home"; t[Qt.Key_End] = "End"; t[Qt.Key_PageUp] = "Prior"; t[Qt.Key_PageDown] = "Next"
    t[Qt.Key_Print] = "Print"; t[Qt.Key_Escape] = "Escape"
    t[Qt.Key_Exclam] = "1"; t[Qt.Key_At] = "2"; t[Qt.Key_NumberSign] = "3"; t[Qt.Key_Dollar] = "4"; t[Qt.Key_Percent] = "5"
    t[Qt.Key_AsciiCircum] = "6"; t[Qt.Key_Ampersand] = "7"; t[Qt.Key_Asterisk] = "8"; t[Qt.Key_ParenLeft] = "9"; t[Qt.Key_ParenRight] = "0"
    return t[k] || ""
}
