-- SPDX-License-Identifier: GPL-3.0-or-later
-- Las pantallas (06 §5, 10 §4). Aquí, y solo aquí, se decide cuáles van encendidas, dónde y con qué número:
--   · Lo de cada una (modo, escala, lugar) viene de pantallas.json, vía datos.lua. Las que no están ahí
--     van en automático.
--   · Cuáles se usan lo dicen el modo (Super + P) y la tapa: cerrada, y con otra pantalla, se trabaja en la
--     otra. Una regla manda sobre todas: siempre queda una encendida. Si se va la única, se enciende la que haya.
--   · El modo vale mientras la otra siga conectada: enchufar una pantalla siempre la enciende.
--   · Cada una tiene su número mientras dure la sesión: 0 la de la laptop (o la primera) y 1… las demás.
--     Quitar una no cambia el de las otras y, si vuelve, recupera el suyo: sus escritorios la esperan.
local B = AUNORI.base
local antes = B.conservado("pantallas")
local P = { modo = antes.modo or "extender" }     -- extender · duplicar · interna · externa
local numeros = antes.numeros or {}                -- salida → su número
local calladas = antes.calladas or {}              -- salidas con regla de apagada o de espejo
local MODOS = { extender = true, duplicar = true, interna = true, externa = true }
local NADIE = "FALLBACK"                           -- la que inventa Hyprland cuando no queda ninguna
local MAX = 8                                      -- 0…8: la franja 9 es la de Libre (06-escritorios)
B.conserva("pantallas", function() return { modo = P.modo, numeros = numeros, calladas = calladas } end)

function P.es_interna(nombre)
    return nombre:match("^eDP") ~= nil or nombre:match("^LVDS") ~= nil or nombre:match("^DSI") ~= nil
end
local function encendida(m) return m.enabled ~= false end
-- Lo guardado de una pantalla. El conector de la de la laptop cambia de número según qué gráfica cargue primero: si con
-- el nombre de hoy no hay nada, vale lo que se guardó con el otro
local function guardada(nombre)
    local otra
    for _, p in ipairs(AUNORI.datos.pantallas or {}) do
        if p.nombre == nombre then return p end
        if P.es_interna(p.nombre) and (not otra or p.principal) then otra = p end
    end
    if not otra or not P.es_interna(nombre) then return end
    for _, m in ipairs(hl.get_monitors({ all = true }) or {}) do
        if m.name == otra.nombre then return end      -- son dos pantallas distintas, las dos en uso
    end
    return otra
end

-- Las conectadas, encendidas o no
function P.todas()
    local l = {}
    for _, m in ipairs(hl.get_monitors({ all = true }) or {}) do
        if m.name ~= NADIE then l[#l + 1] = m end
    end
    return l
end

-- ¿La tapa está cerrada? Se pregunta al equipo cada vez: después de dormir, su último aviso puede ser viejo
local tapa_dicha = false
function P.tapa_cerrada()
    local t = AUNORI.datos.tapa and B.leer(AUNORI.datos.tapa)
    if not t then return tapa_dicha end
    return t:find("closed", 1, true) ~= nil
end

-- ── Números y orden (06 §3.1) ────────────────────────────────────────────────────────

local function numerar(l)
    local sin, usado = {}, {}
    for _, m in ipairs(l) do if not numeros[m.name] then sin[#sin + 1] = m end end
    if #sin == 0 then return end
    table.sort(sin, function(a, b)
        local ia, ib = P.es_interna(a.name), P.es_interna(b.name)
        if ia ~= ib then return ia end
        if a.x ~= b.x then return a.x < b.x end
        return a.y < b.y
    end)
    for n, k in pairs(numeros) do usado[k] = n end
    local conectada, primero = {}, 0
    for _, m in ipairs(P.todas()) do
        conectada[m.name] = true
        if P.es_interna(m.name) then primero = 1 end       -- el 0 es de la laptop, aunque esté apagada
    end
    for _, m in ipairs(sin) do
        local k = P.es_interna(m.name) and not usado[0] and 0 or nil
        for i = primero, MAX do if not k and not usado[i] then k = i end end
        for n, i in pairs(numeros) do       -- todos ocupados: el de una que ya no está
            if not k and not conectada[n] then k = i; numeros[n] = nil; break end
        end
        numeros[m.name] = k or MAX
        usado[k or MAX] = m.name
    end
end

-- Las que se usan ahora, la principal primero: la que se eligió en Ajustes; si no está, la de la laptop, o la
-- del número más bajo
function P.lista()
    local l = {}
    for _, m in ipairs(hl.get_monitors() or {}) do
        if m.name ~= NADIE and encendida(m) and not m.is_mirror then l[#l + 1] = m end
    end
    numerar(l)
    local function peso(m)
        if (guardada(m.name) or {}).principal then return -2 end
        return P.es_interna(m.name) and -1 or numeros[m.name]
    end
    table.sort(l, function(a, b)
        local pa, pb = peso(a), peso(b)
        if pa ~= pb then return pa < pb end
        return numeros[a.name] < numeros[b.name]
    end)
    return l
end
function P.principal() return P.lista()[1] end

function P.indice(nombre)
    if not numeros[nombre] then
        local l = P.lista()                 -- aprovecha para numerar a las nuevas
        if nombre == NADIE then return l[1] and numeros[l[1].name] or 0 end
    end
    return numeros[nombre] or 0
end
function P.por_indice(k)
    for _, m in ipairs(P.lista()) do if numeros[m.name] == k then return m end end
end
function P.salida(k)                        -- de quién es un número, esté conectada o no
    for n, i in pairs(numeros) do if i == k then return n end end
end

-- «La de aquí», contra la que se entienden los modos (solo esta, solo la otra) y los lados: la de la laptop. En una
-- PC de escritorio, la que se eligió como principal o, si no, la del número más bajo
function P.base(todas)
    local mejor, suyo
    for _, m in ipairs(todas or P.todas()) do
        local peso = P.es_interna(m.name) and -2 or (guardada(m.name) or {}).principal and -1 or numeros[m.name] or MAX + 1
        if not suyo or peso < suyo then mejor, suyo = m.name, peso end
    end
    return mejor
end

-- ── Cuáles van encendidas ────────────────────────────────────────────────────────────

-- Lo que le toca a cada conectada: true, false o el nombre de la que repite (duplicar)
function P.reparto(todas, modo, cerrada)
    local dentro, fuera, toca, base = {}, {}, {}, P.base(todas)
    for _, m in ipairs(todas) do
        local l = (P.es_interna(m.name) or m.name == base) and dentro or fuera
        l[#l + 1] = m.name
    end
    local dos = #dentro > 0 and #fuera > 0
    for _, n in ipairs(dentro) do toca[n] = not (dos and (cerrada or modo == "externa")) end
    for _, n in ipairs(fuera) do
        toca[n] = true
        if dos and not cerrada and modo == "interna" then toca[n] = false end
        if dos and not cerrada and modo == "duplicar" then toca[n] = dentro[1] end
    end
    return toca, #fuera
end

local function regla(nombre, toca)
    if toca == false then return { output = nombre, disabled = true } end
    local p, interna = guardada(nombre) or {}, P.es_interna(nombre)
    local giro = math.floor((tonumber(p.giro) or 0) / 90) % 4           -- en vertical, sobre su base (05 §14)
    if type(toca) == "string" then
        return { output = nombre, disabled = false, mode = "preferred", position = "auto", scale = "auto", mirror = toca, transform = giro }
    end
    -- Hyprland suma cada regla a la anterior de esa salida: sin decir «mirror», un espejo no se quitaba nunca
    return { output = nombre, disabled = false, mirror = "", mode = p.modo or (interna and "highrr" or "preferred"),
             position = p.posicion or (interna and "0x0" or "auto"), scale = p.escala or "auto", transform = giro }
end
local function declarar(r)
    calladas[r.output] = (r.disabled or r.mirror ~= "") and true or nil
    hl.monitor(r)
end

-- Solo las que cambian: volver a poner el mismo modo provoca un cambio de modo (en NVIDIA, riesgoso)
local function igual(r, m)
    local ancho, alto, hz = tostring(r.mode):match("^(%d+)x(%d+)@?([%d.]*)$")
    local modo_ok = not ancho or (tonumber(ancho) == m.width and tonumber(alto) == m.height
        and (hz == "" or math.abs((tonumber(hz) or 0) - (m.refresh_rate or 0)) < 0.5))
    local escala_ok = tonumber(r.scale) == nil or math.abs(tonumber(r.scale) - m.scale) < 0.01
    local x, y = tostring(r.position):match("^(-?%d+)x(-?%d+)$")
    local giro_ok = r.transform == (tonumber(m.transform) or 0) % 4
    return modo_ok and escala_ok and giro_ok and (not x or (tonumber(x) == m.x and tonumber(y) == m.y))
end
local function actual(m)
    return string.format("%dx%d@%.2f", m.width, m.height, m.refresh_rate or 60)
end

-- En la primera carga de cada sesión se aplica pantallas.json. Las pantallas ya existen en ese momento, así
-- que «primera» se sabe por una marca con la firma de la instancia. En una recarga se declara el modo que ya
-- está puesto: la regla sigue presente (sin ella Hyprland volvería a «preferred») y nunca hay un cambio de
-- modo en caliente. Lo elegido en Ajustes se aplica con su propia acción, que confirma.
local function primera_carga()
    local dir, sig = os.getenv("XDG_RUNTIME_DIR"), os.getenv("HYPRLAND_INSTANCE_SIGNATURE")
    if not dir or not sig then return true end
    local ruta = dir .. "/aunori-pantallas-" .. sig
    if B.existe(ruta) then return false end
    local f = io.open(ruta, "w")
    if f then f:write("1"); f:close() end
    return true
end

function P.aplicar()
    local primera, todas, hay = primera_carga(), P.todas(), {}
    for _, m in ipairs(todas) do hay[m.name] = m end
    local toca = P.reparto(todas, P.modo, P.tapa_cerrada())
    local nombres, vista = {}, {}
    for _, p in ipairs(AUNORI.datos.pantallas or {}) do nombres[#nombres + 1] = p.nombre; vista[p.nombre] = true end
    for _, m in ipairs(todas) do
        -- sin guardar con ese nombre, pero apagada, o la de la laptop con otro
        if not vista[m.name] and (toca[m.name] ~= true or guardada(m.name)) then nombres[#nombres + 1] = m.name end
    end
    for _, n in ipairs(nombres) do
        local r, m = regla(n, toca[n]), hay[n]
        if m and not primera and encendida(m) and not r.disabled and r.mirror == "" and not igual(r, m) then
            B.anotar("pantalla " .. n .. " distinta de pantallas.json: se aplica al entrar de nuevo")
            r.mode = actual(m)
        end
        declarar(r)
    end
    hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })
end

-- Cada conectada, como le toca ahora. Primero las que se encienden: nunca hay un momento sin ninguna.
-- Lo que esté encendido y siga así no se toca.
local vigilar
function P.arreglar()
    local todas, cambio = P.todas(), false
    local toca = P.reparto(todas, P.modo, P.tapa_cerrada())
    for _, apagar in ipairs({ false, true }) do
        for _, m in ipairs(todas) do
            local t = toca[m.name]
            local ya = t == false and not encendida(m) or t == true and encendida(m) and not m.is_mirror
                or type(t) == "string" and encendida(m) and m.is_mirror == true
            if not ya and (t == false) == apagar then
                declarar(regla(m.name, t))
                cambio = true
            end
        end
    end
    if cambio and P.al_cambiar then P.al_cambiar() end
    vigilar()
    return cambio
end

function P.poner(modo)
    if not MODOS[modo] then return false end
    P.modo = modo
    return P.arreglar()
end

-- Con alguna apagada o en espejo se mira cada 2 s: Hyprland no avisa cuando se desconecta una apagada. Sin
-- ninguna externa por 10 s (menos puede ser el equipo despertando), el modo vuelve a «extender» y las que
-- tenían regla de apagada la pierden: al volver a enchufarlas, se encienden.
local ESPERA, vigilando, sin_otra = 10, false, nil
vigilar = function()
    if vigilando or (P.modo == "extender" and next(calladas) == nil) then return end
    vigilando = true
    hl.timer(function()
        vigilando = false
        local todas, conectada = P.todas(), {}
        for _, m in ipairs(todas) do conectada[m.name] = true end
        local _, fuera = P.reparto(todas, P.modo, P.tapa_cerrada())
        if fuera > 0 then sin_otra = nil
        elseif #todas > 0 then
            sin_otra = sin_otra or os.time()
            if os.time() - sin_otra >= ESPERA then
                P.modo, sin_otra = "extender", nil
                for n in pairs(calladas) do if not conectada[n] then declarar(regla(n, true)) end end
            end
        end
        P.arreglar()
    end, { timeout = 2000, type = "oneshot" })
end

-- Una pantalla que no se conocía se abre en su modo «preferido», que casi siempre es 60 Hz aunque dé más: se
-- le pone la frecuencia más alta de esa misma resolución
function P.estrenar(m)
    if not m or guardada(m.name) or m.name == NADIE or type(m.available_modes) ~= "table" then return false end
    local mejor = m.refresh_rate or 60
    for _, x in ipairs(m.available_modes) do
        if x.width == m.width and x.height == m.height and (x.refresh_rate or 0) > mejor + 1 then mejor = x.refresh_rate end
    end
    if mejor <= (m.refresh_rate or 60) + 1 then return false end
    hl.monitor({ output = m.name, mode = string.format("%dx%d@%.2f", m.width, m.height, mejor), position = "auto", scale = "auto" })
    return true
end

-- ── Dónde va cada una ────────────────────────────────────────────────────────────────

-- El lugar guardado vale para las pantallas que había al elegirlo: con otras (la laptop cerrada, el monitor de otro
-- sitio) podían quedar encimadas, o con un hueco que el puntero no cruza. Si eso pasa, se juntan: cada una del lado
-- en que estaba respecto a la primera. Si ya encajan, no se tocan. l: { { name, x, y, w, h }… }
local function misma_columna(a, b) return a.x < b.x + b.w and b.x < a.x + a.w end
local function misma_fila(a, b) return a.y < b.y + b.h and b.y < a.y + a.h end
local function encimadas(a, b) return misma_columna(a, b) and misma_fila(a, b) end
local function se_tocan(a, b)
    return misma_fila(a, b) and (math.abs(a.x + a.w - b.x) <= 1 or math.abs(b.x + b.w - a.x) <= 1)
        or misma_columna(a, b) and (math.abs(a.y + a.h - b.y) <= 1 or math.abs(b.y + b.h - a.y) <= 1)
end
function P.lugares(l)
    local bien, unidas, crece = true, { [1] = true }, true
    for i = 1, #l do for j = i + 1, #l do if encimadas(l[i], l[j]) then bien = false end end end
    while crece do
        crece = false
        for i in pairs(unidas) do
            for j = 1, #l do
                if not unidas[j] and se_tocan(l[i], l[j]) then unidas[j], crece = true, true end
            end
            if crece then break end
        end
    end
    for j = 1, #l do bien = bien and unidas[j] == true end
    if bien then return {} end
    local b, resto, puestas, cambian = l[1], {}, { l[1] }, {}
    for i = 2, #l do
        local m = l[i]
        local dx, dy = m.x + m.w / 2 - b.x - b.w / 2, m.y + m.h / 2 - b.y - b.h / 2
        resto[#resto + 1] = { m = m, dx = dx, dy = dy, i = i }
    end
    table.sort(resto, function(p, q)      -- las más cercanas, primero
        local a, c = math.abs(p.dx) + math.abs(p.dy), math.abs(q.dx) + math.abs(q.dy)
        if a ~= c then return a < c end
        return p.i < q.i
    end)
    for _, r in ipairs(resto) do
        local m, de_lado = r.m, math.abs(r.dx) * b.h >= math.abs(r.dy) * b.w
        local n = { x = b.x, y = b.y, w = m.w, h = m.h }
        local fila = { y = n.y, h = n.h }
        local columna = { x = n.x, w = n.w }
        for _, p in ipairs(puestas) do    -- pegada a la última que haya de ese lado
            if de_lado and misma_fila(p, fila) then n.x = r.dx >= 0 and math.max(n.x, p.x + p.w) or r.dx < 0 and math.min(n.x, p.x - m.w)
            elseif not de_lado and misma_columna(p, columna) then n.y = r.dy >= 0 and math.max(n.y, p.y + p.h) or r.dy < 0 and math.min(n.y, p.y - m.h) end
        end
        puestas[#puestas + 1] = n
        if n.x ~= m.x or n.y ~= m.y then cambian[m.name] = n end
    end
    return cambian
end
function P.juntar()
    local l, base = {}, P.base()
    for _, m in ipairs(P.lista()) do
        local w, h = m.width / m.scale, m.height / m.scale
        if (m.transform or 0) % 2 == 1 then w, h = h, w end
        table.insert(l, m.name == base and 1 or #l + 1, { name = m.name, x = m.x, y = m.y, w = math.floor(w + 0.5), h = math.floor(h + 0.5) })
    end
    for nombre, n in pairs(#l > 1 and P.lugares(l) or {}) do
        hl.monitor({ output = nombre, position = string.format("%dx%d", n.x, n.y) })     -- lo demás, como estaba
    end
end

-- La tapa: al cerrarla se espera un poco (quizá el equipo se va a dormir); al abrirla, al momento
for _, x in ipairs({ { "on", true, 400 }, { "off", false, 1 } }) do
    pcall(hl.bind, "switch:" .. x[1] .. ":Lid Switch", function()
        tapa_dicha = x[2]
        hl.timer(function() pcall(P.arreglar) end, { timeout = x[3], type = "oneshot" })
    end, { locked = true })
end

AUNORI.pantallas = P
P.aplicar()
vigilar()
