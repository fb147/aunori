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

-- El teclado empieza en la pantalla principal (la interna si hay), no en la última que abrió su ventana
local function a_la_principal()
    local principal
    for _, m in ipairs(hl.get_monitors() or {}) do
        if m.name:match("^eDP") or m.name:match("^LVDS") or m.name:match("^DSI") then principal = m; break end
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
    hl.on(evento, function() hl.timer(a_la_principal, { timeout = 150, type = "oneshot" }) end)
end
