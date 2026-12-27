-- SPDX-License-Identifier: GPL-3.0-or-later
-- F5: conectar y quitar pantallas (01-pantallas, 06-escritorios y 10-conexion) contra un Hyprland de mentira que hace lo
-- que el de verdad al enchufar y desenchufar: mueve los escritorios y el foco ANTES de avisar, devuelve los suyos a la que
-- vuelve, suma cada regla a la anterior de su salida e inventa FALLBACK si no queda ninguna. El reloj es virtual.
local REPO, T = os.getenv("AUNORI_REPO"), os.getenv("AUNORI_TMP")
local bien, total = 0, 0
local function es(nombre, cond, detalle)
    total = total + 1
    if cond then bien = bien + 1 else io.stderr:write("  falla: " .. nombre .. (detalle and ("  → " .. tostring(detalle)) or "") .. "\n") end
end

-- ── El mundo ─────────────────────────────────────────────────────────────────────────
local mundo, ahora, relojes, subs, n_reloj
local function nuevo_mundo()
    mundo = { salidas = {}, ws = {}, ventanas = {}, activa = nil, reglas = {}, pildoras = {}, ordenes = {}, pasos = 0 }
    ahora, relojes, subs, n_reloj = 0, {}, {}, 0
end
local function emitir(ev, x) for _, f in ipairs(subs[ev] or {}) do f(x) end end
local function salida(n) for _, m in ipairs(mundo.salidas) do if m.name == n then return m end end end
local function vivas() local l = {}; for _, m in ipairs(mundo.salidas) do if m.enabled and not m.is_mirror then l[#l + 1] = m end end; return l end
local function con_foco() for _, m in ipairs(vivas()) do if m.focused then return m end end end
local function ws(id, m) mundo.ws[id] = mundo.ws[id] or { id = id, monitor = m }; return mundo.ws[id] end
local function de(id) local l = {}; for _, w in ipairs(mundo.ventanas) do if w.workspace.id == id then l[#l + 1] = w end end; return l end
local function visible(id) for _, m in ipairs(vivas()) do if m.active_workspace and m.active_workspace.id == id then return m end end end
local function limpiar() for id in pairs(mundo.ws) do if #de(id) == 0 and not visible(id) then mundo.ws[id] = nil; emitir("workspace.removed") end end end
local function enfocar_pantalla(m)
    for _, x in ipairs(mundo.salidas) do x.focused = x == m end
    local l = m.active_workspace and de(m.active_workspace.id) or {}
    if not (mundo.activa and mundo.activa.workspace.id == (m.active_workspace or {}).id) then mundo.activa = l[#l] end
    emitir("monitor.focused", m); emitir("window.active", mundo.activa)
end
local function mostrar(id, m)
    local ya = visible(id)
    if ya and ya ~= m then m = ya else
        m.active_workspace = ws(id, m); mundo.ws[id].monitor = m
    end
    enfocar_pantalla(m); emitir("workspace.active", m.active_workspace); limpiar()
end
local temporal = 0
local function prender(m)
    m.enabled = true
    local suyos = {}
    for _, w in pairs(mundo.ws) do if w.antes == m.name then w.monitor, w.antes = m, nil; suyos[#suyos + 1] = w end end
    for _, x in ipairs(vivas()) do      -- la que lo mostraba se queda con otro
        if x ~= m and x.active_workspace and x.active_workspace.monitor == m then temporal = temporal + 1; x.active_workspace = ws(temporal, x) end
    end
    temporal = temporal + 1
    m.active_workspace = suyos[1] or ws(temporal, m)
    if not con_foco() then m.focused = true end
    if mundo.ninguna then mundo.ninguna = nil end
    emitir("monitor.added", m)
end
local function apagar(m)
    m.enabled, m.is_mirror = false, false
    local otra = vivas()[1]
    for _, w in pairs(mundo.ws) do if w.monitor == m then w.antes = w.antes or m.name; w.monitor = otra end end
    m.active_workspace = nil
    if m.focused and otra then enfocar_pantalla(otra) elseif not otra then m.focused = false; mundo.activa = nil; mundo.ninguna = true end
    emitir("monitor.removed", m); limpiar()
end
local function colocar(m, donde)
    local x, y = tostring(donde):match("^(-?%d+)x(-?%d+)$")
    if m and x then m.x, m.y = tonumber(x), tonumber(y)
    elseif m and donde == "auto" then m.x, m.y = 0, 0; for _, o in ipairs(vivas()) do if o ~= m then m.x = math.max(m.x, o.x + o.width) end end end
end
local function aplicar_regla(n)
    local r, m = mundo.reglas[n], salida(n)
    if not r or not m then return end
    local espejo = (r.mirror or "") ~= ""
    if r.disabled then if m.enabled then apagar(m) end; return end
    if espejo and not m.is_mirror then if m.enabled then apagar(m) end; m.enabled, m.is_mirror = true, true; return end
    if not espejo and m.is_mirror then m.is_mirror = false; prender(m) elseif not m.enabled then prender(m) end
end
local function enchufar(n, x, y, w, h)
    if salida(n) then return end
    mundo.salidas[#mundo.salidas + 1] = { name = n, x = x or 0, y = y or 0, width = w or 1920, height = h or 1080, scale = 1, refresh_rate = 60, enabled = false,
                                          is_mirror = false, focused = false, available_modes = { { width = w or 1920, height = h or 1080, refresh_rate = 60 }, { width = w or 1920, height = h or 1080, refresh_rate = 144 } } }
    local r = mundo.reglas[n]
    if r then colocar(salida(n), r.position) end
    if r and r.disabled then return end
    if r and (r.mirror or "") ~= "" then salida(n).enabled, salida(n).is_mirror = true, true; return end
    prender(salida(n))
end
local function desenchufar(n)
    local m = salida(n)
    if not m then return end
    local prendida = m.enabled and not m.is_mirror
    if prendida then apagar(m) end
    for i, x in ipairs(mundo.salidas) do if x == m then table.remove(mundo.salidas, i) break end end
end
local function esperar(ms)
    local fin = ahora + ms
    while true do
        table.sort(relojes, function(a, b) if a.t ~= b.t then return a.t < b.t end return a.n < b.n end)
        if not relojes[1] or relojes[1].t > fin then break end
        local r = table.remove(relojes, 1); ahora = r.t; r.fn()
    end
    ahora = fin
end
os.time = function() return 1000000 + ahora // 1000 end

local FALLBACK = { name = "FALLBACK", x = 0, y = 0, width = 1920, height = 1080, scale = 1, enabled = true, focused = true, active_workspace = { id = 1 } }
local function copia_regla(r)
    local c = mundo.reglas[r.output] or {}; for k, v in pairs(r) do c[k] = v end
    mundo.reglas[r.output] = c; colocar(salida(r.output), r.position); aplicar_regla(r.output)
end
hl = {
    dsp = {
        focus = function(t) return function()
            if t.monitor then local m = salida(t.monitor); if m and m.enabled then enfocar_pantalla(m) end
            elseif t.workspace then local m = con_foco(); if m then mostrar(t.workspace, m) end
            elseif t.window then
                for _, w in ipairs(mundo.ventanas) do if "address:" .. w.address == t.window then
                    local m = visible(w.workspace.id) or w.workspace.monitor or con_foco()
                    if m then mostrar(w.workspace.id, m); mundo.activa = w; emitir("window.active", w) end
                end end
            end
        end end,
        event = function(s) return function() local c = s:match('pildora%u%a*",(.*)'); if c then mundo.pildoras[#mundo.pildoras + 1] = c end end end,
        window = { move = function(t) return function()
            for _, w in ipairs(mundo.ventanas) do if "address:" .. w.address == t.window then
                w.workspace = ws(t.workspace, visible(t.workspace) or salida((mundo.duenos or {})[t.workspace]) or con_foco())
                w.monitor = w.workspace.monitor
            end end
            mundo.pasos = mundo.pasos + 1; limpiar()
        end end, close = function() return function() end end },
        workspace = { toggle_special = function() return function() end end },
    },
    on = function(ev, f) subs[ev] = subs[ev] or {}; table.insert(subs[ev], f); return { remove = function() end } end,
    env = function() end, config = function() end, get_config = function() return true end, curve = function() end, animation = function() end,
    exec_cmd = function(c) mundo.ordenes[#mundo.ordenes + 1] = c; local p = c:match("ipc call '?isla'? '?pildora%u%a*'?(.*)"); if p then mundo.pildoras[#mundo.pildoras + 1] = p end end,
    bind = function(k, f) mundo.binds = mundo.binds or {}; mundo.binds[k] = f; return { remove = function() end } end,
    monitor = function(r) if r.output ~= "" then copia_regla(r) end end,
    workspace_rule = function(r) mundo.duenos = mundo.duenos or {}; mundo.duenos[tonumber(r.workspace)] = r.monitor end,
    timer = function(f, o) n_reloj = n_reloj + 1; relojes[#relojes + 1] = { t = ahora + o.timeout, n = n_reloj, fn = f }; return {} end,
    get_monitors = function(o) if o and o.all then return { table.unpack(mundo.salidas) } end; local l = vivas(); return #l > 0 and l or (mundo.ninguna and { FALLBACK } or {}) end,
    get_monitor = salida,
    get_active_monitor = function() return con_foco() or vivas()[1] or FALLBACK end,
    get_workspaces = function() local l = {}; for _, w in pairs(mundo.ws) do l[#l + 1] = w end; table.sort(l, function(a, b) return a.id < b.id end); return l end,
    get_workspace_windows = de,
    get_windows = function() return { table.unpack(mundo.ventanas) } end,
    get_active_window = function() return mundo.activa end,
    dispatch = function(f) if type(f) == "function" then f() end end,
}

local P, E, B
local function cargar()
    AUNORI = { dir = REPO .. "/hypr", on = function(ev, f) return hl.on(ev, f) end }
    subs = {}; relojes = {}
    for _, p in ipairs({ "00-base", "01-pantallas", "04-animaciones", "06-escritorios", "10-conexion" }) do dofile(REPO .. "/hypr/lua/" .. p .. ".lua") end
    P, E, B = AUNORI.pantallas, AUNORI.escritorios, AUNORI.base
end
local function recargar() emitir("config.unload"); mundo.reglas = {}; cargar(); esperar(300) end
local function datos(pantallas)
    local f = io.open(T .. "/cache/aunori/hypr/datos.lua", "w")
    f:write([[return { version = 1, entorno = {}, tapa = "]] .. T .. [[/tapa", curvas = {}, curva_de = {}, tiempos = { entorno = 300 }, colores = {}, ventanas = {}, desenfoque = {},
        pantallas = ]] .. (pantallas or [[{ { nombre = "eDP-9", modo = "1600x1000@60", escala = 1, posicion = "0x0", principal = true },
                       { nombre = "HDMI-9", modo = "1920x1080@60", escala = 1, posicion = "1600x0" } }]]) .. [[,
        mapa = { entornos = { { numero = 1, nombre = "Uno", activo = true }, { numero = 2, nombre = "Dos", activo = true } },
                 grupos = { { e = 1, p = 1, sigla = "PA" }, { e = 1, p = 2, sigla = "PB" }, { e = 2, p = 1, sigla = "PC" } }, ultimo = 1 } }]])
    f:close()
end
local function tapa(cerrada)
    local f = io.open(T .. "/tapa", "w"); f:write("state:      " .. (cerrada and "closed" or "open") .. "\n"); f:close()
    local b = mundo.binds and mundo.binds["switch:" .. (cerrada and "on" or "off") .. ":Lid Switch"]
    if b then b() end
end
local cuenta = 0
local function abrir(id, nombre)
    cuenta = cuenta + 1
    local m = visible(id) or salida((mundo.duenos or {})[id]) or con_foco()
    local w = { address = string.format("0x%x", cuenta), title = nombre, class = "app", workspace = ws(id, m), at = { x = cuenta, y = 0 }, monitor = m }
    mundo.ventanas[#mundo.ventanas + 1] = w
    if visible(id) then mundo.activa = w; enfocar_pantalla(m); mundo.activa = w; emitir("window.active", w) end
    return w
end
local function cerrar(w)
    emitir("window.close", w)
    for i, x in ipairs(mundo.ventanas) do if x == w then table.remove(mundo.ventanas, i) break end end
    if mundo.activa == w then mundo.activa = nil end
    emitir("window.destroy"); limpiar()
end
local function ir(id, n) E.ir(id, salida(n)); local d = E.leer(id); if d.tipo ~= "libre" then E.entorno[n] = d.e end; esperar(250) end
local function arrancar(...)
    nuevo_mundo(); os.remove(T .. "/run/aunori/recarga.lua"); os.remove(T .. "/state/aunori/abiertos")
    tapa(false); temporal = 0
    for _, x in ipairs({ ... }) do enchufar(table.unpack(x)) end
    cargar(); emitir("hyprland.start"); esperar(400)
end
local function retrato(sin_foco)       -- quién está dónde y qué se ve: para comparar antes y después
    local l = {}
    for _, w in ipairs(mundo.ventanas) do l[#l + 1] = w.address .. "@" .. w.workspace.id end
    for _, m in ipairs(vivas()) do
        local id = m.active_workspace and m.active_workspace.id or 0
        l[#l + 1] = m.name .. ">" .. id .. (m.focused and mundo.activa and not sin_foco and "*" or "")
    end
    table.sort(l)
    return table.concat(l, " ") .. (sin_foco and "" or " | " .. tostring(mundo.activa and mundo.activa.address))
end
function m_texto(r) local t = {}; for _, m in ipairs(r) do t[#t + 1] = string.format("%s %d,%d %dx%d", m.name, m.x, m.y, m.w, m.h) end; return table.concat(t, " · ") end
-- Lo que siempre debe cumplirse, pase lo que pase
local function sano()
    if #mundo.salidas == 0 then return nil end
    local l = vivas()
    if #l == 0 then return "ninguna encendida" end
    local visto = {}
    for _, m in ipairs(l) do
        local id = m.active_workspace and m.active_workspace.id
        local d = E.leer(id)
        if not d then return m.name .. " muestra " .. tostring(id) .. ", fuera del mapa" end
        if d.tipo ~= "libre" and d.k ~= P.indice(m.name) then return m.name .. " muestra " .. id .. ", que es de otra" end
        if visto[id] then return "dos pantallas en " .. id end
        visto[id] = true
    end
    for _, w in ipairs(mundo.ventanas) do
        local d = E.leer(w.workspace.id)
        if not d then return w.address .. " fuera del mapa (" .. w.workspace.id .. ")" end
        if d.tipo == "inicio" or d.tipo == "portada" then return w.address .. " en un Inicio" end
        if d.tipo == "grupo" and not P.por_indice(d.k) then return w.address .. " en una pantalla que no está (" .. w.workspace.id .. ")" end
    end
    if not con_foco() then return "nadie tiene el foco" end
    local r = {}
    for i, m in ipairs(l) do r[i] = { name = m.name, x = m.x, y = m.y, w = m.width, h = m.height } end
    if next(P.lugares(r)) then return "encimadas o separadas: " .. m_texto(r) end
    return nil
end

local LAP, EXT = { "eDP-9", 0, 0, 1600, 1000 }, { "HDMI-9", 1600, 0, 1920, 1080 }
datos()

-- ── Cable ────────────────────────────────────────────────────────────────────────────
arrancar(LAP, EXT)
es("la laptop es la 0 y la otra la 1; el foco empieza en la principal", P.indice("eDP-9") == 0 and P.indice("HDMI-9") == 1 and con_foco().name == "eDP-9", retrato())
local function escritorio()
    ir(E.id(0, 1, 1, 1), "eDP-9"); local a = abrir(E.id(0, 1, 1, 1), "a")
    ir(E.id(1, 1, 1, 1), "HDMI-9"); local b = abrir(E.id(1, 1, 1, 1), "b")
    ir(E.id(1, 1, 1, 2), "HDMI-9"); local c = abrir(E.id(1, 1, 1, 2), "c"); local c2 = abrir(E.id(1, 1, 1, 2), "c2")
    ir(E.id(1, 2, 1, 1), "HDMI-9"); local d = abrir(E.id(1, 2, 1, 1), "d")
    ir(E.id(1, 1, 1, 2), "HDMI-9"); hl.dsp.focus({ window = "address:" .. a.address })(); esperar(300)
    return a, b, c, c2, d
end
local a, b, c, c2, d = escritorio()
local antes = retrato()
desenchufar("HDMI-9"); esperar(1500)
es("al quitarla, sus ventanas van detrás de las del mismo grupo en la principal",
   b.workspace.id == 1012 and c.workspace.id == 1013 and c2.workspace.id == 1013 and d.workspace.id == 2011 and a.workspace.id == 1011, retrato())
es("… y lo que usabas sigue enfrente", mundo.activa == a and visible(1011) ~= nil and sano() == nil, sano())
es("… se dice cuántas llegaron", #mundo.pildoras == 1 and mundo.pildoras[1]:find("están aquí", 1, true) ~= nil, mundo.pildoras[1])
enchufar(table.unpack(EXT)); esperar(1500)
es("al volver a ponerla, todo queda como estaba", retrato() == antes, retrato() .. "\n     antes " .. antes)
es("… y también se dice", #mundo.pildoras == 2 and mundo.pildoras[2]:find("volvieron", 1, true) ~= nil, mundo.pildoras[2])

-- ── Una app que se trae sola al frente: otro archivo en la que ya está, un enlace, su aviso ───────────
local function motor_en() local f = io.open(T .. "/state/aunori/entorno"); local t = f and f:read("n"); if f then f:close() end; return t end
hl.dsp.focus({ window = "address:" .. d.address })(); esperar(300)       -- d vive en el entorno 2 de la externa
es("una app de otro entorno que se activa sola lleva su pantalla a ese entorno, y solo la suya",
   E.entorno["HDMI-9"] == 2 and E.entorno["eDP-9"] == 1 and motor_en() == 2, E.entorno["HDMI-9"] .. " " .. E.entorno["eDP-9"] .. " " .. tostring(motor_en()))
E.volver(); esperar(300)
es("… y «volver» regresa al escritorio y al entorno de antes", visible(E.id(1, 1, 1, 2)) ~= nil and E.entorno["HDMI-9"] == 1, retrato())
hl.dsp.focus({ window = "address:" .. d.address })(); hl.dsp.focus({ window = "address:" .. a.address })(); esperar(300)
desenchufar("HDMI-9"); esperar(1500)
es("… y al desconectar la que mostraba otro entorno, la que queda sigue en el suyo", E.entorno["eDP-9"] == 1 and visible(1011) ~= nil and sano() == nil, retrato())
enchufar(table.unpack(EXT)); esperar(1500)
hl.dsp.focus({ window = "address:" .. c.address })(); esperar(300)

hl.dsp.focus({ window = "address:" .. c2.address })(); esperar(300); antes = retrato()
desenchufar("HDMI-9"); esperar(1500)
es("si usabas la que se va, te sigue a la principal", mundo.activa == c2 and visible(c2.workspace.id) and visible(c2.workspace.id).name == "eDP-9" and sano() == nil, retrato())
enchufar(table.unpack(EXT)); esperar(1500)
es("… y regresa contigo, con la laptop como estaba", retrato() == antes, retrato() .. "\n     antes " .. antes)

desenchufar("HDMI-9"); esperar(1500)
hl.dsp.window.move({ window = "address:" .. b.address, workspace = E.id(0, 1, 2, 1) })(); esperar(100)
cerrar(d); esperar(100)
local intrusa = abrir(E.id(0, 2, 1, 1), "nueva"); intrusa.address = d.address      -- Hyprland reusa las direcciones
enchufar(table.unpack(EXT)); esperar(1500)
es("la que llevaste a otro grupo ahí se queda; una nueva no hereda el viaje de otra", b.workspace.id == E.id(0, 1, 2, 1) and intrusa.workspace.id == 2011
   and c.workspace.id // 200000 == 1 and sano() == nil, retrato())

for _ = 1, 3 do desenchufar("HDMI-9"); esperar(200); enchufar(table.unpack(EXT)); esperar(100) end
local movio = mundo.pasos; esperar(1500)
es("un parpadeo del cable (al despertar) no mueve nada", mundo.pasos == movio and sano() == nil, sano())

-- ── Nunca ninguna encendida ──────────────────────────────────────────────────────────
arrancar(LAP, EXT); a, b, c, c2, d = escritorio(); antes = retrato()
P.poner("externa"); esperar(800)
es("solo externa: la laptop se apaga y sus ventanas pasan a la otra, detrás", not salida("eDP-9").enabled and a.workspace.id == E.id(1, 1, 1, 3) and c.workspace.id == E.id(1, 1, 1, 2)
   and visible(a.workspace.id) and sano() == nil, retrato())
desenchufar("HDMI-9"); esperar(1500)
es("si esa se desconecta, la laptop se enciende sola", salida("eDP-9").enabled and #vivas() == 1 and mundo.activa == a and visible(1011) and sano() == nil, retrato())
enchufar(table.unpack(EXT)); esperar(1500)
es("si vuelve enseguida, sigue el modo elegido", not salida("eDP-9").enabled and P.modo == "externa" and sano() == nil, retrato())
P.poner("extender"); esperar(800)
es("al extender, todo donde empezó", retrato() == antes, retrato() .. "\n     antes " .. antes)
P.poner("externa"); esperar(800); desenchufar("HDMI-9"); esperar(15000); enchufar(table.unpack(EXT)); esperar(1500)
es("tras un rato sin ella, enchufarla la enciende sin apagar la laptop", P.modo == "extender" and #vivas() == 2 and sano() == nil, retrato())
P.poner("interna"); esperar(800)
es("solo laptop: la otra se apaga", not salida("HDMI-9").enabled and sano() == nil, retrato())
desenchufar("HDMI-9"); esperar(15000); enchufar(table.unpack(EXT)); esperar(1500)
es("… y si la quitas y la vuelves a poner, se enciende", salida("HDMI-9").enabled and sano() == nil, retrato())
P.poner("duplicar"); esperar(800)
es("duplicar: la otra repite a la laptop", salida("HDMI-9").is_mirror and mundo.reglas["HDMI-9"].mirror == "eDP-9" and #vivas() == 1 and sano() == nil, sano())
P.poner("extender"); esperar(800)
es("… y extender quita el espejo", not salida("HDMI-9").is_mirror and #vivas() == 2 and sano() == nil, sano())
es("cada una vuelve con su modo, escala y lugar guardados", mundo.reglas["HDMI-9"].mode == "1920x1080@60" and mundo.reglas["HDMI-9"].position == "1600x0")

-- ── La tapa ──────────────────────────────────────────────────────────────────────────
arrancar(LAP, EXT); a, b, c, c2, d = escritorio(); antes = retrato()
tapa(true); esperar(1500)
es("cerrar la tapa con otra pantalla: se sigue en la otra, con lo que usabas", not salida("eDP-9").enabled and mundo.activa == a and visible(a.workspace.id).name == "HDMI-9" and sano() == nil, retrato())
local e = abrir(a.workspace.id, "e"); esperar(300)
tapa(false); esperar(1500)
es("al abrirla vuelve lo suyo; lo que abriste en la otra se queda allá", a.workspace.id == 1011 and P.indice(visible(e.workspace.id).name) == 1 and mundo.activa == e and sano() == nil, retrato())
es("… sin píldoras: nada que contar", #mundo.pildoras == 0, mundo.pildoras[1])
tapa(true); esperar(1500); desenchufar("HDMI-9"); esperar(1500)
es("con la tapa cerrada y sin la otra, la laptop se enciende (dormir lo decide el sistema)", #vivas() == 1 and vivas()[1].name == "eDP-9" and sano() == nil, sano())
tapa(false); esperar(500)
arrancar(LAP); tapa(true); esperar(1000)
es("cerrar la tapa sin otra pantalla no apaga nada", salida("eDP-9").enabled and sano() == nil)
enchufar(table.unpack(EXT)); esperar(1500)
es("conectar otra con la tapa cerrada: se usa la otra", not salida("eDP-9").enabled and salida("HDMI-9").enabled and con_foco().name == "HDMI-9" and sano() == nil, retrato())
nuevo_mundo(); os.remove(T .. "/run/aunori/recarga.lua"); enchufar(table.unpack(LAP)); enchufar(table.unpack(EXT))
do local f = io.open(T .. "/tapa", "w"); f:write("state:      closed\n"); f:close() end
cargar(); emitir("hyprland.start"); esperar(1500)
es("encender con la tapa cerrada: la sesión empieza en la otra", not salida("eDP-9").enabled and con_foco().name == "HDMI-9" and P.indice("HDMI-9") == 1 and sano() == nil, retrato())

-- ── Recargar la configuración ────────────────────────────────────────────────────────
arrancar(LAP, EXT); a, b, c, c2, d = escritorio(); antes = retrato()
recargar()
es("recargar no mueve nada", retrato() == antes and sano() == nil, retrato() .. "\n     antes " .. antes)
P.poner("externa"); esperar(800); recargar(); esperar(500)
es("recargar respeta «solo externa» (antes encendía la laptop)", not salida("eDP-9").enabled and P.modo == "externa" and sano() == nil, retrato())
P.poner("extender"); esperar(800); desenchufar("HDMI-9"); esperar(1500); recargar(); enchufar(table.unpack(EXT)); esperar(1500)
es("recargar sin la otra no olvida de dónde venían las ventanas", retrato() == antes, retrato() .. "\n     antes " .. antes)

-- ── Tres pantallas, y una de escritorio ──────────────────────────────────────────────
local DP = { "DP-9", 3520, 0, 1920, 1080 }
arrancar(LAP, EXT, DP)
ir(E.id(1, 1, 1, 1), "HDMI-9"); b = abrir(E.id(1, 1, 1, 1), "b")
ir(E.id(2, 1, 1, 1), "DP-9"); c = abrir(E.id(2, 1, 1, 1), "c"); esperar(300)
desenchufar("HDMI-9"); esperar(1500)
es("con tres, quitar la de en medio no cambia el número de la otra", P.indice("DP-9") == 2 and c.workspace.id == E.id(2, 1, 1, 1) and visible(c.workspace.id).name == "DP-9"
   and b.workspace.id == E.id(0, 1, 1, 1) and sano() == nil, retrato())
enchufar(table.unpack(EXT)); esperar(1500)
es("… y al volver recupera la suya", b.workspace.id == E.id(1, 1, 1, 1) and sano() == nil, retrato())
datos("{}")
arrancar(EXT, DP)
es("en un equipo sin pantalla propia, la primera por la izquierda es la 0", P.indice("HDMI-9") == 0 and P.indice("DP-9") == 1 and P.principal().name == "HDMI-9")
desenchufar("HDMI-9"); esperar(1500)
es("… si se apaga, la que queda es la principal", P.principal().name == "DP-9" and P.indice("DP-9") == 1 and sano() == nil, sano())
arrancar(EXT, DP); P.poner("interna"); esperar(800)
es("… «solo la principal» apaga la otra, y «solo la otra» al revés", P.base() == "HDMI-9" and salida("HDMI-9").enabled and not salida("DP-9").enabled and sano() == nil
   and (P.poner("externa") or true) and (esperar(800) or true) and not salida("HDMI-9").enabled and salida("DP-9").enabled and sano() == nil, retrato())
desenchufar("DP-9"); esperar(1500)
es("… y si se va la que quedaba, se enciende la principal", salida("HDMI-9").enabled and sano() == nil, sano())
arrancar(LAP); enchufar("DP-8", 1600, 0, 2560, 1440); esperar(1500)
es("una pantalla nueva se abre a su frecuencia más alta", mundo.reglas["DP-8"] and mundo.reglas["DP-8"].mode == "2560x1440@144.00", mundo.reglas["DP-8"] and mundo.reglas["DP-8"].mode)
es("… sin quitarte el foco", con_foco().name == "eDP-9")
datos([[{ { nombre = "eDP-9", posicion = "0x0" }, { nombre = "HDMI-9", posicion = "1600x0", principal = true } }]])
arrancar(LAP, EXT)
es("la principal elegida en Ajustes recibe el foco al entrar", P.principal().name == "HDMI-9" and con_foco().name == "HDMI-9" and P.indice("HDMI-9") == 1, retrato())

-- ── Dónde va cada una ────────────────────────────────────────────────────────────────
local function pon(l) local t = {}; for _, m in ipairs(l) do t[#t + 1] = { name = m[1], x = m[2], y = m[3], w = m[4], h = m[5] } end; return t end
local function queda(l) local c = P.lugares(l); for _, m in ipairs(l) do if c[m.name] then m.x, m.y = c[m.name].x, c[m.name].y end end; return m_texto(l), next(c) ~= nil end
es("si ya encajan, no se tocan (también arriba, abajo y desfasadas)", next(P.lugares(pon({ { "a", 0, 0, 1280, 800 }, { "b", -1920, -140, 1920, 1080 }, { "c", 200, 800, 1920, 1080 } }))) == nil)
es("encimadas: la otra pasa junto a la primera, de su lado", queda(pon({ { "a", 960, 0, 2560, 1600 }, { "b", 2560, 0, 1920, 1080 } })) == "a 960,0 2560x1600 · b 3520,0 1920x1080")
es("sin la laptop de en medio, las de los lados se juntan", queda(pon({ { "a", -1920, 0, 1920, 1080 }, { "b", 1280, 0, 1920, 1080 } })) == "a -1920,0 1920x1080 · b 0,0 1920x1080")
es("… y la de arriba sigue arriba", queda(pon({ { "a", 0, 0, 1280, 800 }, { "b", 100, -2000, 1920, 1080 } })) == "a 0,0 1280x800 · b 0,-1080 1920x1080")
local mal_puestas = 0
for s = 1, 3000 do
    math.randomseed(s)
    local l = {}
    for i = 1, math.random(2, 4) do l[i] = { "p" .. i, math.random(-3000, 3000), math.random(-2000, 2000), ({ 1280, 1920, 2560 })[math.random(3)], ({ 800, 1080, 1440 })[math.random(3)] } end
    l = pon(l); queda(l)
    if select(2, queda(l)) then mal_puestas = mal_puestas + 1 end
end
es("3000 mesas al azar: después de juntarlas, ninguna encimada ni suelta", mal_puestas == 0, mal_puestas)

-- ── Al azar: 400 tardes distintas ────────────────────────────────────────────────────
datos()
math.randomseed(20261222)
local malas, idas = {}, 0
for tarde = 1, 400 do
    arrancar(LAP, EXT)
    local historia = {}
    for _ = 1, 14 do
        local q, l = math.random(9), vivas()
        local m = l[math.random(#l)]
        if q == 1 then if salida("HDMI-9") then desenchufar("HDMI-9"); historia[#historia + 1] = "quita" else enchufar(table.unpack(EXT)); historia[#historia + 1] = "pone" end
        elseif q == 2 then if salida("DP-9") then desenchufar("DP-9"); historia[#historia + 1] = "quita3" else enchufar(table.unpack(DP)); historia[#historia + 1] = "pone3" end
        elseif q == 3 then local x = ({ "extender", "duplicar", "interna", "externa" })[math.random(4)]; P.poner(x); historia[#historia + 1] = x
        elseif q == 4 then local x = math.random(2) == 1; tapa(x); historia[#historia + 1] = x and "cierra" or "abre"
        elseif q == 5 and #mundo.ventanas > 0 then local w = mundo.ventanas[math.random(#mundo.ventanas)]; cerrar(w); historia[#historia + 1] = "cierra " .. w.address
        elseif q == 6 then recargar(); historia[#historia + 1] = "recarga"
        elseif m then
            local id = math.random(4) == 1 and E.libre(m) or E.id(P.indice(m.name), math.random(2), 1, math.random(3))
            E.ir(id, m); local x = E.leer(id); if x.tipo ~= "libre" then E.entorno[m.name] = x.e end
            abrir(id, "x"); historia[#historia + 1] = m.name .. "→" .. id
        end
        esperar(({ 0, 60, 400, 2500 })[math.random(4)])
    end
    esperar(4000)
    local mal = sano()
    if mal then malas[#malas + 1] = tarde .. ": " .. mal .. " [" .. table.concat(historia, ", ") .. "]" end
    -- quietos y con las dos: quitar y poner devuelve todo a su lugar
    tapa(false); P.poner("extender"); if salida("DP-9") then desenchufar("DP-9") end; if not salida("HDMI-9") then enchufar(table.unpack(EXT)) end; esperar(16000)
    for _, m in ipairs(vivas()) do if #de(m.active_workspace.id) == 0 then E.ir(E.id(P.indice(m.name), E.entorno_de(m)), m) end end   -- un escritorio vacío no dura
    esperar(300); emitir("workspace.removed"); esperar(300)      -- y los números quedan seguidos
    local foto, usaba = retrato(true), mundo.activa
    desenchufar("HDMI-9"); esperar(1500); enchufar(table.unpack(EXT)); esperar(1500)
    if retrato(true) ~= foto or (usaba and mundo.activa ~= usaba) then
        idas = idas + 1
        if idas <= 2 then io.stderr:write("     " .. foto .. "\n     " .. retrato(true) .. "\n     [" .. table.concat(historia, ", ") .. "]\n") end
    end
end
es("400 tardes al azar: siempre una encendida, cada ventana en una pantalla que existe y con el foco en algo", #malas == 0, malas[1])
es("… y quitar y poner la otra siempre devuelve todo a su lugar", idas == 0, idas .. " de 400")

print(string.format("Pantallas: %d de %d.", bien, total))
os.exit(bien == total and 0 or 1)
