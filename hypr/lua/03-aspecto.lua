-- SPDX-License-Identifier: GPL-3.0-or-later
-- Aspecto de las ventanas (03 §5.3 y §7): borde degradado acento → acento2, sombra, desenfoque.
-- Los colores siguen la hora: el motor regenera datos.lua y llama a AUNORI.recargar().
-- Modo juego: lo pide el árbitro mientras hay un juego abierto, pero solo apaga sombras y animaciones
-- mientras un juego está a la vista en alguna pantalla. El desenfoque se queda: el juego es opaco (no
-- cuesta nada detrás de él) y sin desenfoque el vidrio de lo que flota se leía mal (si lo dejas en otro escritorio,
-- el resto del escritorio vuelve a verse como siempre). El pedido vive en una global, como AUNORI_SUBS,
-- para sobrevivir a la recarga de Hyprland (que rehace la tabla AUNORI).
-- Además, en pantalla completa el juego va directo a la pantalla sin que Hyprland lo componga
-- (direct_scanout), y las pantallas donde se ve quedan en juego.json para el shell (08 §3.2).
local A = { en_juego = false, pedido_juego = AUNORI_PEDIDO_JUEGO == true }

local function _aplicar_modo_juego()
    hl.config({
        decoration = {
            shadow = { enabled = false },
        },
        animations = { enabled = false },
        misc = { mouse_move_focuses_monitor = false },
        render = { direct_scanout = 1 },
    })
end

-- Las pantallas que muestran un juego ahora (por nombre, en orden)
local function _pantallas_con_juego()
    local E = AUNORI.escritorios
    local lista = {}
    for _, m in ipairs(hl.get_monitors() or {}) do
        local ws = m.active_workspace
        local hay = not (E and E.es_juego)   -- sin escritorios todavía: como si se viera
        for _, w in ipairs(not hay and ws and hl.get_workspace_windows(ws.id) or {}) do
            if E.es_juego(w) then hay = true; break end
        end
        if hay and m.name then lista[#lista + 1] = tostring(m.name) end
    end
    table.sort(lista)
    return lista
end

-- juego.json: el shell pone al estilo del Modo lite lo que sale encima del juego y el fondo de esa
-- pantalla espera a que se cierre (solo se escribe si cambió)
local function _anotar_pantallas(lista)
    local clave = table.concat(lista, ",")
    if clave == A._pantallas then return end
    A._pantallas = clave
    local B = AUNORI.base
    if B and B.escribir then
        pcall(B.escribir, B.rutas.runtime .. "/aunori/juego.json", B.json({ pantallas = lista }) .. "\n")
    end
end

function A.revisar_juego()
    local pantallas = A.pedido_juego and _pantallas_con_juego() or {}
    _anotar_pantallas(pantallas)
    local quiere = #pantallas > 0
    if quiere == A.en_juego then return end
    A.en_juego = quiere
    if quiere then
        _aplicar_modo_juego()
        return
    end
    A.aplicar()
    if AUNORI.animaciones and AUNORI.animaciones.aplicar then
        AUNORI.animaciones.aplicar()
    end
    hl.config({
        misc = { mouse_move_focuses_monitor = true },
        render = { direct_scanout = 0 },
    })
end

function A.modo_juego(activo)
    A.pedido_juego = activo == true
    AUNORI_PEDIDO_JUEGO = A.pedido_juego
    A.revisar_juego()
end

function A.aplicar()
    local d = AUNORI.datos or {}
    local v, c, b = d.ventanas or {}, d.colores or {}, d.desenfoque or {}
    local t = math.max(0, math.min(40, tonumber(d.transparencia) or 32))
    -- la activa, en proporción a las inactivas (03 §5.2: 5 de 32 de fábrica); la pasa el motor desde tema.json
    local activa = tonumber(d.proporcion_activa) or (5 / 32)
    local efectos = d.efectos or "fuerte"
    -- Modo lite (03 §6.6): sin desenfoque ni sombras y ventanas opacas (nada que mezclar)
    local lite = d.lite == true
    local con_efectos = efectos ~= "ninguno" and not lite
    if lite then t = 0 end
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
            -- la pantalla de bloqueo (08 §5.6): si su programa se cae, otro puede retomarla; mientras vuelve, todo
            -- sigue tapado, sin la pantalla de emergencia de Hyprland (que es para cuando nadie vuelve)
            allow_session_lock_restore = true,
            lockdead_screen_delay = 4000,
        },
        ecosystem = { no_update_news = true, no_donation_nag = true },
    })
    if A.en_juego then _aplicar_modo_juego() end
    AUNORI.base.di_desenfoque()
end

AUNORI.aspecto = A
A.aplicar()

-- Con un juego pedido, revisar si se ve cada vez que cambia lo que muestran las pantallas
-- (fuera del evento, para que Hyprland termine de mover o cerrar la ventana primero)
local function revisar_luego()
    if not (A.pedido_juego or A.en_juego) then return end
    hl.timer(function() pcall(A.revisar_juego) end, { timeout = 1, type = "oneshot" })
end
for _, ev in ipairs({ "workspace.active", "window.open", "window.destroy", "window.move_to_workspace" }) do
    AUNORI.on(ev, revisar_luego)
end
-- por si algo ajeno lo apaga o lo enciende: se mira al cambiar de escritorio
AUNORI.on("workspace.active", function() AUNORI.base.di_desenfoque() end)
pcall(_anotar_pantallas, {})   -- al cargar, sin juego a la vista (lo de una sesión anterior no vale)
pcall(revisar_luego)   -- tras una recarga con un juego abierto: vuelve a ponerse solo
