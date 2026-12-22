-- SPDX-License-Identifier: GPL-3.0-or-later
-- Teclado (distribución detectada, 10 §4), ratón y touchpad.
local B = AUNORI.base
local E = { raiz = "/sys/class/input" }

-- ── El touchpad (09 §5.6) ──
-- Se apaga con su tecla y, si se elige en Ajustes, mientras haya un ratón conectado. La tecla manda hasta que se
-- vuelve a pulsar o cambia el ratón; el ajuste nunca lo deja apagado sin otro ratón con que moverse.
local antes = B.conservado("entrada")
local mano, habia = antes.mano, antes.habia      -- lo que pidió la tecla (nada: lo que diga el ajuste) · si había ratón
B.conserva("entrada", function() return { mano = mano, habia = habia } end)

local function es_tactil(d)
    local n = (d.name or ""):lower()
    return n:find("touchpad", 1, true) or n:find("trackpad", 1, true) or n:find("glidepoint", 1, true) or n:find("bcm5974", 1, true)
end
-- Un ratón por USB o Bluetooth: mueve en X y en Y y no es táctil. La palanca y el touchpad de la laptop van por otra vía
local function hay_raton()
    for n = 0, 31 do
        local d = E.raiz .. "/mouse" .. n .. "/device/"
        local via = B.leer(d .. "id/bustype")
        if via and (via:find("0003", 1, true) or via:find("0005", 1, true)) then
            local ejes = tonumber((B.leer(d .. "capabilities/rel") or ""):match("(%x+)%s*$") or "0", 16) or 0
            local tactil = tonumber((B.leer(d .. "capabilities/abs") or ""):match("(%x+)%s*$") or "0", 16) or 0
            if ejes & 3 == 3 and tactil & 3 == 0 then return true end
        end
    end
    return false
end
local function encendido()
    if mano ~= nil then return mano end
    return not ((AUNORI.datos.entrada or {}).touchpad_raton and hay_raton())
end
local function poner_touchpad()
    local si, hay = encendido(), false
    for _, d in ipairs(hl.get_devices() or {}) do
        if d.type == "pointer" and es_tactil(d) then hl.device({ name = d.name, enabled = si }); hay = true end
    end
    return hay
end
-- La tecla del teclado: sin «si», alterna
function E.touchpad(si)
    if si == nil then si = not encendido() end
    mano = si
    if not poner_touchpad() then B.pildora("Este equipo no tiene touchpad")
    elseif si then B.pildora("Touchpad encendido")
    else B.pildora("Touchpad apagado") end
end
-- Se conectó o quitó un ratón (lo avisa la interfaz, y al arrancar)
function E.raton()
    local hay = hay_raton()
    if habia ~= nil and habia ~= hay then mano = nil end
    habia = hay
    poner_touchpad()
end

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
    pcall(poner_touchpad)
end

AUNORI.entrada = E
E.aplicar()
