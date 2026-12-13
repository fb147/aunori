-- SPDX-License-Identifier: GPL-3.0-or-later
-- Pantallas desde pantallas.json (10 §4), vía datos.lua. Las que no están ahí: preferida y automática.
local P = {}

-- Solo las que cambian: volver a poner el mismo modo provoca un cambio de modo (en NVIDIA, riesgoso)
local function igual(p, m)
    if not m then return false end
    local modo = tostring(p.modo or "preferred")
    local modo_ok = modo == "" or modo == "preferred" or modo == "highrr" or modo == "highres"
    if not modo_ok then
        local ancho, alto, hz = modo:match("^(%d+)x(%d+)@?([%d.]*)$")
        modo_ok = tonumber(ancho) == m.width and tonumber(alto) == m.height
            and (hz == "" or math.abs((tonumber(hz) or 0) - (m.refresh_rate or 0)) < 0.5)
    end
    local esc = p.escala
    local escala_ok = esc == nil or esc == "" or esc == "auto"
        or (tonumber(esc) ~= nil and math.abs(tonumber(esc) - m.scale) < 0.01)
    local pos = tostring(p.posicion or "auto")
    local pos_ok = pos == "" or pos:match("^auto") ~= nil
    if not pos_ok then
        local x, y = pos:match("^(-?%d+)x(-?%d+)$")
        pos_ok = tonumber(x) == m.x and tonumber(y) == m.y
    end
    return modo_ok and escala_ok and pos_ok
end

-- En la primera carga de cada sesión de Hyprland se aplica pantallas.json. Las pantallas ya existen en
-- ese momento, así que «primera» se sabe por una marca en XDG_RUNTIME_DIR con la firma de la instancia.
-- En una recarga se declara
-- el modo que ya está puesto: la regla sigue presente (sin ella Hyprland volvería a «preferred») y
-- nunca hay un cambio de modo en caliente (en NVIDIA, riesgoso). Lo elegido en Ajustes se aplica con
-- su propia acción, que confirma.
local function marca()
    local dir = os.getenv("XDG_RUNTIME_DIR")
    local sig = os.getenv("HYPRLAND_INSTANCE_SIGNATURE")
    if not dir or not sig then return nil end
    return dir .. "/aunori-pantallas-" .. sig
end

local function primera_carga()
    local ruta = marca()
    if not ruta then return true end
    local f = io.open(ruta, "r")
    if f then f:close(); return false end
    f = io.open(ruta, "w")
    if f then f:write("1"); f:close() end
    return true
end

local function actual(m)
    return string.format("%dx%d@%.2f", m.width, m.height, m.refresh_rate or 60)
end

function P.aplicar()
    local hay = {}
    for _, m in ipairs(hl.get_monitors() or {}) do hay[m.name] = m end
    local primera = primera_carga()
    for _, p in ipairs(AUNORI.datos.pantallas or {}) do
        local m = hay[p.nombre]
        local modo = p.modo or "preferred"
        if m and not primera and not igual(p, m) then
            AUNORI.base.anotar("pantalla " .. p.nombre .. " distinta de pantallas.json: se aplica al entrar de nuevo")
            modo = actual(m)
        end
        hl.monitor({
            output = p.nombre,
            mode = modo,
            position = p.posicion or "auto",
            scale = p.escala or "auto",
        })
    end
    hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })
end

-- La principal: la interna (eDP, LVDS, DSI) o, si no hay, la primera por posición (06 §3.1).
function P.principal()
    local lista = hl.get_monitors() or {}
    table.sort(lista, function(a, b)
        local ia = a.name:match("^eDP") or a.name:match("^LVDS") or a.name:match("^DSI")
        local ib = b.name:match("^eDP") or b.name:match("^LVDS") or b.name:match("^DSI")
        if (ia ~= nil) ~= (ib ~= nil) then return ia ~= nil end
        if a.x ~= b.x then return a.x < b.x end
        return a.y < b.y
    end)
    return lista
end

-- Índice k de una pantalla: 0 la principal, 1… las extras (06 §3.1).
function P.indice(nombre)
    for i, m in ipairs(P.principal()) do
        if m.name == nombre then return i - 1 end
    end
    return 0
end

function P.por_indice(k)
    return P.principal()[k + 1]
end

AUNORI.pantallas = P
P.aplicar()
