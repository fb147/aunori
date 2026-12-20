-- SPDX-License-Identifier: GPL-3.0-or-later
-- Animaciones de Hyprland desde tema.json (04 §2–3): solo las tres curvas, ningún tiempo a mano.
-- En Hyprland la velocidad va en décimas de segundo: speed = ms / 100.
local M = {}

local function curvas()
    for nombre, p in pairs(AUNORI.datos.curvas or {}) do
        hl.curve("aunori-" .. nombre, { type = "bezier", points = { { p[1], p[2] }, { p[3], p[4] } } })
    end
end

local function anim(hoja, clave, curva, estilo, factor)
    local d = AUNORI.datos or {}
    local ms = ((d.tiempos or {})[clave] or 300) * (factor or 1)
    if d.reducido then ms, curva = (d.tiempos or {}).reducido or 150, "calma" end
    local bez = (d.curvas and d.curvas[curva]) and ("aunori-" .. curva) or "default"
    local spec = { leaf = hoja, enabled = true, speed = ms / 100, bezier = bez }
    if estilo then spec.style = (d.reducido and estilo:match("^slide")) and "fade" or estilo end
    hl.animation(spec)
end

function M.aplicar()
    curvas()
    -- Modo rendimiento (03 §6.6): sin animaciones; cada cambio es un solo cuadro
    hl.config({ animations = { enabled = not (AUNORI.datos or {}).rendimiento, workspace_wraparound = false } })
    anim("global", "capas", "calma")
    -- las ventanas nacen como los paneles (04 §5.1): crecen desde el 86 % y se asientan con un rebote
    -- medido; la luz llega antes. Al cerrarse, todo junto y más rápido
    anim("windowsIn", "abrir_ventana", "rebote", "popin 86%", 1.15)
    anim("windowsOut", "cerrar_ventana", "sale", "popin 90%", 0.86)
    anim("windowsMove", "mover_ventana", "entra")
    anim("fadeIn", "abrir_ventana", "entra", nil, 0.55)
    anim("fadeOut", "cerrar_ventana", "sale", nil, 0.86)
    anim("fadeSwitch", "borde", "calma")
    anim("fadeShadow", "borde", "calma")
    anim("fadeDim", "borde", "calma")
    anim("border", "borde", "calma")
    hl.animation({ leaf = "borderangle", enabled = false })        -- sin giro (04 §3.1)
    anim("layersIn", "capas", "entra", "fade")
    anim("layersOut", "capas", "sale", "fade")
    anim("fadeLayersIn", "capas", "entra")
    anim("fadeLayersOut", "capas", "sale")
    anim("workspaces", "escritorio", "entra", "slide")             -- la dirección la da el número (06 §3.1)
    anim("specialWorkspaceIn", "especial", "entra", "slidevert")   -- baja desde arriba
    anim("specialWorkspaceOut", "especial", "sale", "slidevert")
    anim("zoomFactor", "hover", "calma")
end

-- Cambiar de entorno es un fundido, no un deslizamiento (04 §4.1): «entorno» en calma, y el
-- deslizamiento vuelve 30 ms después de terminar. El token evita que cambios rápidos pisen un fundido nuevo.
local fundido_gen = 0
function M.con_fundido(accion)
    fundido_gen = fundido_gen + 1
    local gen = fundido_gen
    anim("workspaces", "entorno", "calma", "fade")
    local ok, err = pcall(accion)
    local d = AUNORI.datos or {}
    local t = d.tiempos or {}
    local ms = (d.reducido and (t.reducido or 150) or (t.entorno or 300)) + 30
    hl.timer(function()
        if fundido_gen == gen then
            anim("workspaces", "escritorio", "entra", "slide")
        end
    end, { timeout = ms, type = "oneshot" })
    if not ok then error(err) end
end

AUNORI.animaciones = M
M.aplicar()
