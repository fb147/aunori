-- SPDX-License-Identifier: GPL-3.0-or-later
-- El Hyprland que hay detrás de la pantalla de entrada (04 §6.2). SDDM lo corre con la cuenta «sddm»
-- mientras se escribe la contraseña y lo cierra al entrar: sin él, SDDM levantaba un Xorg entero.
-- No tiene atajos ni lanza nada: solo pone las pantallas y el teclado.

-- El teclado es el mismo de la contraseña del disco: /etc/vconsole.conf
local teclado = {}
local f = io.open("/etc/vconsole.conf", "r")
if f then
    for linea in f:lines() do
        local clave, valor = linea:match('^%s*(XKB%u+)%s*=%s*"?([%w_,:-]*)"?')
        if clave then teclado[clave] = valor end
    end
    f:close()
end

-- El color de fondo del tema: entre el arranque y la pantalla de entrada no hay un parpadeo negro
local fondo = "000000"
f = io.open("/var/lib/aunori/entrada/theme.conf.user", "r")
if f then
    for linea in f:lines() do fondo = linea:match("^fondo=#(%x%x%x%x%x%x)%s*$") or fondo end
    f:close()
end

hl.config({
    input = {
        kb_layout = teclado.XKBLAYOUT or "us",
        kb_variant = teclado.XKBVARIANT or "",
        kb_model = teclado.XKBMODEL or "",
        kb_options = teclado.XKBOPTIONS or "",
        numlock_by_default = true,
        follow_mouse = 1,
        touchpad = { tap_to_click = true },
    },
    general = { border_size = 0, gaps_in = 0, gaps_out = 0 },
    decoration = { rounding = 0, blur = { enabled = false }, shadow = { enabled = false } },
    animations = { enabled = false },
    misc = {
        disable_hyprland_logo = true, disable_splash_rendering = true, force_default_wallpaper = 0,
        disable_watchdog_warning = true, disable_autoreload = true, background_color = "rgb(" .. fondo .. ")",
    },
    ecosystem = { no_update_news = true, no_donation_nag = true },
    xwayland = { enabled = false },
})

-- Cada pantalla a su tamaño real; el tema ya se ajusta solo al de cada una
hl.monitor({ output = "", mode = "preferred", position = "auto", scale = 1 })

local function interna(m) return m.name:match("^eDP") or m.name:match("^LVDS") or m.name:match("^DSI") end
local function leer(ruta)
    local a = io.open(ruta, "r")
    if not a then return nil end
    local t = a:read("a"); a:close()
    return t
end
local function tapa_cerrada()
    for _, n in ipairs({ "LID0", "LID", "LID1" }) do
        local t = leer("/proc/acpi/button/lid/" .. n .. "/state")
        if t then return t:find("closed", 1, true) ~= nil end
    end
    return false
end

-- Con la tapa cerrada y otra pantalla conectada, la de la laptop se apaga: la contraseña salía donde nadie la ve
local function encender()
    local cerrada, todas, otra = tapa_cerrada(), hl.get_monitors({ all = true }) or {}, false
    for _, m in ipairs(todas) do otra = otra or not interna(m) and m.name ~= "FALLBACK" end
    for _, m in ipairs(todas) do
        local toca = not (cerrada and otra)
        if interna(m) and (m.enabled ~= false) ~= toca then
            hl.monitor({ output = m.name, disabled = not toca, mode = "preferred", position = "auto", scale = 1 })
        end
    end
end

-- El teclado empieza en la pantalla principal (la interna si hay), no en la última que abrió su ventana
local function a_la_principal()
    local principal
    for _, m in ipairs(hl.get_monitors() or {}) do
        if interna(m) then principal = m; break end
        principal = principal or m
    end
    if not principal or not principal.active_workspace then return end
    for _, w in ipairs(hl.get_workspace_windows(principal.active_workspace.id) or {}) do
        hl.dispatch(hl.dsp.focus({ window = "address:" .. w.address }))
        return
    end
end
-- Hyprland da el foco a cada ventana justo después de avisar que abrió: se espera un momento. Al
-- desconectar una pantalla, el teclado se quedaba sin dueño y la contraseña no se podía escribir.
for _, evento in ipairs({ "window.open", "window.close", "monitor.added", "monitor.removed" }) do
    hl.on(evento, function() hl.timer(function() pcall(encender); a_la_principal() end, { timeout = 150, type = "oneshot" }) end)
end
for _, como in ipairs({ "on", "off" }) do
    pcall(hl.bind, "switch:" .. como .. ":Lid Switch", function() hl.timer(encender, { timeout = 200, type = "oneshot" }) end, { locked = true })
end
