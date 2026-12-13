-- SPDX-License-Identifier: GPL-3.0-or-later
-- Teclado (distribución detectada, 10 §4), ratón y touchpad.
local E = {}

function E.aplicar()
    local t = AUNORI.datos.teclado or {}
    local e = AUNORI.datos.entrada or {}   -- Ajustes › Teclado y Ratón (05 §16)
    local function si(x, omision) if x == nil then return omision end return x end
    -- con dos o más distribuciones, Alt + Shift las alterna en xkb: funciona en todo, también en el
    -- bloqueo, sin depender de un atajo de Hyprland
    local opciones = t.opciones or ""
    if (t.layout or ""):find(",") and not opciones:find("grp:") then
        opciones = (opciones ~= "" and opciones .. "," or "") .. "grp:alt_shift_toggle"
    end
    hl.config({
        input = {
            kb_layout = t.layout or "us",
            kb_variant = t.variante or "",
            kb_model = t.modelo or "",
            kb_options = opciones,
            follow_mouse = 1,
            repeat_rate = e.tasa or 25,
            repeat_delay = e.retardo or 600,
            sensitivity = e.sensibilidad or 0,
            -- el ratón: zurdo, rueda al revés y aceleración plana
            left_handed = si(e.zurdo, false),
            natural_scroll = si(e.natural_raton, false),
            accel_profile = e.plana and "flat" or "adaptive",
            numlock_by_default = si(e.numlock, true),
            touchpad = {
                natural_scroll = si(e.natural, false),
                tap_to_click = si(e.toque, true),
                disable_while_typing = si(e.escribiendo, true),
            },
        },
        cursor = { warp_on_change_workspace = 0, hide_on_key_press = false, zoom_factor = AUNORI.datos.zoom or 1 },
        binds = { scroll_event_delay = 120 },
        gestures = { workspace_swipe_create_new = false },
    })
end

AUNORI.entrada = E
E.aplicar()
