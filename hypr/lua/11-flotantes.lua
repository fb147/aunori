-- SPDX-License-Identifier: GPL-3.0-or-later
-- Lo que flota, cabe (06 §4): un diálogo de abrir archivos más alto que la pantalla dejaba sus botones detrás de la barra o
-- fuera, y sin ellos no hay cómo terminar. La regla «aunori-flota-cabe» (08) pone el tope de tamaño; aquí, el sitio.
local B, E, on = AUNORI.base, AUNORI.escritorios, AUNORI.on
local AIRE = 12
local F = {}
AUNORI.flotantes = F

-- lo útil de una pantalla, en las medidas de las ventanas: sin la barra, el muelle ni el lateral
function F.area(m)
    local s, girada = (m.scale and m.scale > 0) and m.scale or 1, (tonumber(m.transform) or 0) % 2 == 1
    local r = m.reserved or {}
    local an, al = (girada and m.height or m.width) / s, (girada and m.width or m.height) / s
    return { ancho = an, alto = al, x = (m.x or 0) + (r.left or 0) + AIRE, y = (m.y or 0) + (r.top or 0) + AIRE,
             an = math.floor(an - (r.left or 0) - (r.right or 0) - 2 * AIRE), al = math.floor(al - (r.top or 0) - (r.bottom or 0) - 2 * AIRE) }
end

-- a este tamaño como mucho, y al centro de lo útil
function F.poner(w, ancho, alto)
    local m, cual = w.monitor or hl.get_active_monitor(), "address:" .. w.address
    if not m then return end
    local a = F.area(m)
    ancho, alto = math.floor(math.min(ancho, a.an)), math.floor(math.min(alto, a.al))
    local t = w.size or {}
    if ancho ~= t.x or alto ~= t.y then hl.dispatch(hl.dsp.window.resize({ x = ancho, y = alto, window = cual })) end
    hl.dispatch(hl.dsp.window.move({ x = math.floor(a.x + (a.an - ancho) / 2), y = math.floor(a.y + (a.al - alto) / 2), window = cual }))
end

-- si no cabe o se sale, se acomoda; lo que la persona movió a mano no se vuelve a mirar (solo al abrir y al cambiar de pantallas)
function F.cabe(w)
    if not (w and w.address and w.floating and w.mapped and not w.pinned and (w.fullscreen or 0) == 0 and w.monitor and w.size and w.at) then return false end
    local a = F.area(w.monitor)
    if w.size.x <= a.an + 1 and w.size.y <= a.al + 1 and w.at.x >= a.x - AIRE and w.at.y >= a.y - AIRE
        and w.at.x + w.size.x <= a.x + a.an + AIRE and w.at.y + w.size.y <= a.y + a.al + AIRE then return false end
    F.poner(w, w.size.x, w.size.y)
    return true
end
local function por_direccion(a)
    for _, w in ipairs(hl.get_windows() or {}) do if w.address == a then return w end end
end
local function luego(ms, f) hl.timer(function() local ok, e = pcall(f); if not ok then B.anotar("flotantes: " .. tostring(e)) end end, { timeout = ms, type = "oneshot" }) end

on("window.open", function(w)
    if not (w and w.address) then return end
    local a = w.address
    for _, ms in ipairs({ 1, 400 }) do luego(ms, function() F.cabe(por_direccion(a)) end) end     -- las de GTK crecen recién abiertas
end)
function F.todas() for _, w in ipairs(hl.get_windows() or {}) do F.cabe(w) end end
on("monitor.added", function() luego(900, F.todas) end)
on("monitor.removed", function() luego(900, F.todas) end)

-- Ajustes (05 §16) es una ventana como las demás, pero en un escritorio lleno le tocaba una franja donde no se puede
-- usar: si el mosaico no le da sitio, se abre flotando, al centro
local AJUSTES = { ancho = 960, alto = 680, poco_ancho = 520, poco_alto = 400 }
function E.ajustes_con_sitio()
    for _, w in ipairs(hl.get_windows() or {}) do
        local t = tostring(w.class or "") == "org.quickshell" and w.size
        if t and not w.floating and (w.fullscreen or 0) == 0 and (t.x < AJUSTES.poco_ancho or t.y < AJUSTES.poco_alto) then
            hl.dispatch(hl.dsp.window.float({ action = "on", window = "address:" .. w.address }))
            F.poner(w, AJUSTES.ancho, AJUSTES.alto)
            return true
        end
    end
    return false
end

-- Super + Shift + V: al soltarla del mosaico queda centrada y a un 70 % de la pantalla (si no, kitty y otras
-- pedían la pantalla entera y no se notaba el cambio)
function F.soltar()
    local w = E.ventana_aqui()
    if not w then return end
    local iba = w.floating
    hl.dispatch(hl.dsp.window.float({ action = "toggle" }))
    local m = w.monitor or hl.get_active_monitor()
    if iba or not m then return end
    local a = F.area(m)
    F.poner(w, a.ancho * 0.7, a.alto * 0.7)
end
