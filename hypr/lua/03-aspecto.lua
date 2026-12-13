-- SPDX-License-Identifier: GPL-3.0-or-later
-- Aspecto de las ventanas (03 §5.3 y §7): borde degradado acento → acento2, sombra, desenfoque.
-- Los colores siguen la hora: el motor regenera datos.lua y llama a AUNORI.recargar().
local A = {}

function A.aplicar()
    local d = AUNORI.datos or {}
    local v, c, b = d.ventanas or {}, d.colores or {}, d.desenfoque or {}
    local t = math.max(0, math.min(40, tonumber(d.transparencia) or 32))
    -- la activa, en proporción a las inactivas (03 §5.2: 5 de 32 de fábrica); la pasa el motor desde tema.json
    local activa = tonumber(d.proporcion_activa) or (5 / 32)
    local efectos = d.efectos or "fuerte"
    local con_efectos = efectos ~= "ninguno"
    local passes = b.passes
    if type(passes) == "number" and efectos == "suave" then
        passes = math.max(1, passes - 1)
    end
    hl.config({
        general = {
            gaps_in = v.hueco_dentro or 5,
            gaps_out = v.hueco_fuera or 10,
            border_size = v.borde or 2,
            -- Sin datos.lua no se toca el color: se queda el de Hyprland (ningún color a mano, 03 §3.1)
            col = c.borde_activo and {
                active_border = { colors = c.borde_activo, angle = v.angulo_borde or 45 },
                inactive_border = c.borde_inactivo,
            } or nil,
            layout = "dwindle",
            resize_on_border = true,
        },
        decoration = {
            -- transparencia de Ajustes › Apariencia: las inactivas, el ajuste entero; la activa, en
            -- proporción (32 → 5 % activa y 32 % inactivas), kitty incluida
            active_opacity = 1 - t * activa / 100,
            inactive_opacity = 1 - t / 100,
            rounding = v.radio or 10,
            rounding_power = v.rounding_power or 2,
            shadow = {
                enabled = con_efectos,
                range = v.sombra_alcance or 12,
                render_power = v.sombra_potencia or 3,
                color = c.sombra,
            },
            blur = {
                enabled = con_efectos and (b.enabled ~= false),
                size = b.size, passes = passes,
                new_optimizations = b.new_optimizations, ignore_opacity = b.ignore_opacity,
                xray = b.xray, noise = b.noise, contrast = b.contrast,
                brightness = b.brightness, vibrancy = b.vibrancy,
            },
        },
        dwindle = { preserve_split = true },
        misc = {
            disable_hyprland_logo = true,
            disable_splash_rendering = true,
            force_default_wallpaper = 0,
            background_color = c.fondo,
            focus_on_activate = true,
        },
        ecosystem = { no_update_news = true, no_donation_nag = true },
    })
end

AUNORI.aspecto = A
A.aplicar()
