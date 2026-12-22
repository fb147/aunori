-- SPDX-License-Identifier: GPL-3.0-or-later
-- Conectar y quitar pantallas (06 §5). Cuando una se va (el cable, la tapa, Super + P), las ventanas de sus
-- escritorios pasan a la principal, detrás de las del mismo grupo; cuando vuelve, regresan a su lugar. Lo que
-- estabas usando te sigue, y conectar algo nunca te quita el foco.
-- Todo pasa por acomodar(): mira cómo están las cosas y las deja como deben. Correrla de más no mueve nada.
local B, E, P = AUNORI.base, AUNORI.escritorios, AUNORI.pantallas
local MAX = 9
local antes = B.conservado("conexion")
local casa = antes.casa or {}             -- ventana → { k, de = { { salida, id }… } }: de visita en la pantalla k, y de dónde viene
local vista = antes.vista or {}           -- salida → el último escritorio que mostró
local prestados = antes.prestados or {}   -- grupo de una pantalla ausente → el que se abrió por él ("" si ya lo estaba)
local ajena = antes.ajena or {}           -- salida → { ves, era }: muestra «ves» porque te siguió hasta ahí; antes mostraba «era», lo último primero
local presentes = antes.presentes or {}   -- salida → true: las que había la última vez
B.conserva("conexion", function()
    return { casa = casa, vista = vista, prestados = prestados, ajena = ajena, presentes = presentes }
end)

-- ── Dónde estabas ────────────────────────────────────────────────────────────────────
-- Se apunta un poco después de cada cambio: al quitar una pantalla, Hyprland mueve el foco antes de avisar, y
-- lo que hay que recordar es lo de antes. Mientras se acomoda, no se apunta.
local estaba, ocupado, apuntando = {}, false, false
local function id_de(m) return m and m.active_workspace and m.active_workspace.id end
local function propio(m, id)              -- ¿ese escritorio puede estar en esa pantalla? Libre, en cualquiera
    local d = E.leer(id)
    return d and not d.viejo and (d.tipo == "libre" or d.k == P.indice(m.name)) and d or nil
end
local function apuntar_ya()
    if ocupado then return end
    local w = hl.get_active_window()
    estaba.ventana = w and w.address
    for _, m in ipairs(P.lista()) do
        if m.focused then estaba.pantalla = m.name end
        if propio(m, id_de(m)) then vista[m.name] = id_de(m) end
        if ajena[m.name] and ajena[m.name].ves ~= id_de(m) then ajena[m.name] = nil end      -- ya fuiste a otro lado
    end
end
local function apuntar()
    if apuntando or ocupado then return end
    apuntando = true
    hl.timer(function() apuntando = false; pcall(apuntar_ya) end, { timeout = 200, type = "oneshot" })
end
for _, ev in ipairs({ "window.active", "workspace.active", "monitor.focused" }) do AUNORI.on(ev, apuntar) end
AUNORI.on("window.close", function(w) if w and w.address then casa[w.address] = nil end end)   -- su dirección puede tocarle a otra

-- ── Acomodar ─────────────────────────────────────────────────────────────────────────

local function mover(w, id) hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = id, follow = false })) end
local function con_ventanas(id) return #(hl.get_workspace_windows(id) or {}) > 0 end
local function xy(w) local a = type(w.at) == "table" and w.at or {}; return a.x or a[1] or 0, a.y or a[2] or 0 end
local function en_orden(l)                -- por escritorio y, dentro, como se leen: así el mosaico queda parecido
    table.sort(l, function(a, b)
        if a.de ~= b.de then return a.de < b.de end
        local ax, ay = xy(a.w)
        local bx, by = xy(b.w)
        if ax ~= bx then return ax < bx end
        if ay ~= by then return ay < by end
        return a.w.address < b.w.address
    end)
    return l
end

-- Las que están de visita y ya tienen a dónde volver: a la primera de donde salieron que hoy esté. Si la llevaste
-- a otro grupo, ahí se queda: ya decidiste
local function regresar(viva, ventanas)
    local l = {}
    for dir, c in pairs(casa) do
        local w = ventanas[dir]
        local d = w and E.leer(w.workspace and w.workspace.id)
        local i, d0
        for j, h in ipairs(c.de) do
            local x = E.leer(h.id)
            if x and viva[x.k] and viva[x.k].name == h.salida then i, d0 = j, x; break end
        end
        if not w then casa[dir] = nil
        elseif i then
            if d and d.tipo == "grupo" and d.k == c.k and d.e == d0.e and d.p == d0.p then
                l[#l + 1] = { w = w, de = c.de[i].id, m = viva[d0.k] }
                casa[dir] = i > 1 and { k = d0.k, de = table.move(c.de, 1, i - 1, 1, {}) } or nil
            else casa[dir] = nil end
        end
    end
    for _, x in ipairs(en_orden(l)) do
        E.asegurar(x.de, x.m)
        mover(x.w, x.de)
    end
    return #l
end

-- Las de escritorios cuya pantalla ya no está: a la principal, al final de su mismo grupo
local function recoger(viva, principal)
    local kp, l, destino, ultimo = P.indice(principal.name), {}, {}, {}
    for _, ws in ipairs(hl.get_workspaces() or {}) do
        local d = E.leer(ws.id)
        if d and d.tipo == "grupo" and not viva[d.k] then
            for _, w in ipairs(hl.get_workspace_windows(ws.id) or {}) do l[#l + 1] = { w = w, de = ws.id, d = d } end
        end
    end
    for _, x in ipairs(en_orden(l)) do
        if not destino[x.de] then
            local g = E.clave(kp, x.d.e, x.d.p)
            if not ultimo[g] then local hay = E.escritorios(kp, x.d.e, x.d.p); ultimo[g] = hay[#hay] or 0 end
            ultimo[g] = math.min(ultimo[g] + 1, MAX)
            destino[x.de] = E.id(kp, x.d.e, x.d.p, ultimo[g])
            E.asegurar(destino[x.de], principal)
            B.anotar("sin pantalla: escritorio " .. x.de .. " → " .. destino[x.de])
        end
        local c = casa[x.w.address] or { de = {} }
        c.k, c.de[#c.de + 1] = kp, { salida = P.salida(x.d.k) or "", id = x.de }
        casa[x.w.address] = c
        mover(x.w, destino[x.de])
    end
    return #l
end

-- Los grupos abiertos de una pantalla ausente siguen en la barra de la principal, y vuelven con ella
local function abiertos(viva, kp)
    local cambios, hubo = {}, false
    for g in pairs(E.abiertos) do
        local k, resto = g:match("^(%d+)(:.+)$")
        if k and not viva[tonumber(k)] and g ~= E.clave(0, 0, 0) then cambios[#cambios + 1] = { g = g, a = kp .. resto } end
    end
    for _, c in ipairs(cambios) do
        prestados[c.g] = E.abiertos[c.a] and "" or c.a
        E.abiertos[c.g], E.abiertos[c.a], hubo = nil, true, true
    end
    for g, a in pairs(prestados) do
        local k, e, p = g:match("^(%d+):(%d+):(%d+)$")
        if viva[tonumber(k)] then
            E.abiertos[g], prestados[g], hubo = true, nil, true
            local ka = tonumber(a:match("^(%d+)"))
            if ka and #E.escritorios(ka, tonumber(e), tonumber(p)) == 0 then E.abiertos[a] = nil end
        end
    end
    if hubo then E.guardar_abiertos() end
end

-- Lo que debe mostrar la pantalla m, de lo que se le propone (en orden): lo primero que siga teniendo algo; si
-- nada, otro escritorio con ventanas de esos grupos; si tampoco, el Inicio de su entorno
local function sirve(m, id)
    local d = propio(m, id)
    if not d or d.tipo == "inicio" or d.tipo == "portada" then return d ~= nil end
    if not con_ventanas(id) then return false end
    for _, x in ipairs(P.lista()) do if x.name ~= m.name and id_de(x) == id then return false end end
    return true
end
local function que_mostrar(m, ids)
    for _, id in ipairs(ids) do if sirve(m, id) then return id end end
    for _, id in ipairs(ids) do
        local d = propio(m, id)
        if d and d.tipo == "grupo" then
            for _, n in ipairs(E.escritorios(d.k, d.e, d.p)) do
                if con_ventanas(E.id(d.k, d.e, d.p, n)) then return E.id(d.k, d.e, d.p, n) end
            end
            return E.abiertos[E.clave(d.k, d.e, d.p)] and E.id(d.k, d.e, d.p, 0) or E.id(d.k, d.e)
        end
    end
    return E.id(P.indice(m.name), E.entorno_de(m))
end
local function juntar(uno, resto)       -- { uno, …resto }, aunque falte cualquiera de los dos
    local l = { uno }
    for _, x in ipairs(resto or {}) do if #l < 6 then l[#l + 1] = x end end
    return l
end

function E.acomodar()
    local lista = P.lista()
    if #lista == 0 then return 0, 0 end
    pcall(P.juntar)
    local principal, viva, ventanas = lista[1], {}, {}
    for _, m in ipairs(lista) do viva[P.indice(m.name)] = m end
    for _, w in ipairs(hl.get_windows() or {}) do ventanas[w.address] = w end
    local arranque = next(presentes) == nil
    local vuelven = regresar(viva, ventanas)
    local llegan = recoger(viva, principal)
    abiertos(viva, P.indice(principal.name))

    -- la vista de cada una: la que acaba de llegar, la que quedó fuera del mapa y la que se quedó sin sus visitas
    for i = #lista, 1, -1 do
        local m = lista[i]
        local id, nueva = id_de(m), not presentes[m.name] and not arranque
        local d, era = propio(m, id), ajena[m.name] and ajena[m.name].era
        if nueva or not d then id = que_mostrar(m, juntar(vista[m.name], era))
        elseif vuelven > 0 and d.tipo == "grupo" and not con_ventanas(id) then id = que_mostrar(m, juntar(id, era)) end
        local x = E.leer(id)
        if x and x.tipo ~= "libre" then E.entorno[m.name] = x.e end
        if id ~= id_de(m) then E.ir(id, m) end
    end
    presentes = {}
    for _, m in ipairs(lista) do presentes[m.name] = true end

    -- el foco: la ventana que usabas, esté donde esté (si su escritorio no se ve, se muestra); sin ventana, tu pantalla
    local w = estaba.ventana and ventanas[estaba.ventana]
    local d = w and E.leer(w.workspace and w.workspace.id)
    if d and d.tipo ~= "inicio" and d.tipo ~= "portada" then
        local id, se_ve = w.workspace.id, false
        for _, m in ipairs(P.lista()) do se_ve = se_ve or id_de(m) == id end
        if not se_ve then
            local en = viva[d.tipo == "libre" and P.indice(estaba.pantalla or "") or d.k] or principal
            if casa[w.address] or d.tipo == "libre" then
                ajena[en.name] = { ves = id, era = juntar(id_de(hl.get_monitor(en.name)), (ajena[en.name] or {}).era) }
            end
            if d.tipo ~= "libre" then E.entorno[en.name] = d.e end
            E.ir(id, en)
        end
        hl.dispatch(hl.dsp.focus({ window = "address:" .. w.address }))
    else
        local en = principal
        for _, m in ipairs(lista) do if m.name == estaba.pantalla then en = m end end
        hl.dispatch(hl.dsp.focus({ monitor = en.name }))
    end
    for _, m in ipairs(P.lista()) do
        if ajena[m.name] and ajena[m.name].ves ~= id_de(m) then ajena[m.name] = nil end
    end
    if E.borde then E.borde() end
    E.exportar()
    return vuelven, llegan
end

-- ── Cuándo ───────────────────────────────────────────────────────────────────────────

local vez = 0
local function pronto(ms, al_final)       -- varias seguidas (una pantalla que parpadea al despertar) cuentan como una
    ocupado = true
    vez = vez + 1
    local mia = vez
    hl.timer(function()
        if mia ~= vez then return end
        if #P.lista() == 0 then return end      -- ninguna encendida: se sigue en cuanto haya una, con lo que se apuntó
        local vuelven, llegan = 0, 0
        AUNORI.animaciones.con_fundido(function()
            local ok, a, b = pcall(E.acomodar)
            if ok then vuelven, llegan = a, b else B.anotar("acomodar: " .. tostring(a)) end
        end)
        hl.timer(function() if mia == vez then ocupado = false; pcall(apuntar_ya) end end, { timeout = 120, type = "oneshot" })
        if al_final then pcall(al_final, vuelven, llegan) end
    end, { timeout = ms, type = "oneshot" })
end
P.al_cambiar = function() pronto(120) end   -- Super + P y la tapa

AUNORI.on("monitor.added", function(m)
    local nombre = m and m.name
    if nombre == "FALLBACK" then return end
    ocupado = true
    hl.timer(function() pcall(P.estrenar, hl.get_monitor(nombre)); pcall(P.arreglar) end, { timeout = 1, type = "oneshot" })
    pronto(150, function(vuelven)
        if P.es_interna(nombre) then return end      -- abriste la tapa: no hay nada que contar
        if vuelven > 0 then
            B.pildora_n(vuelven, "Tu ventana volvió a {pantalla}", "Tus {n} ventanas volvieron a {pantalla}", { pantalla = nombre })
            return
        end
        hl.timer(function() pcall(E.ofrecer_traslado, hl.get_monitor(nombre)) end, { timeout = 600, type = "oneshot" })
    end)
end)
AUNORI.on("monitor.removed", function(m)
    local nombre = m and m.name
    if nombre == "FALLBACK" then return end
    ocupado = true
    hl.timer(function() pcall(P.arreglar) end, { timeout = 700, type = "oneshot" })   -- si era la única, se enciende la que haya
    pronto(500, function(_, llegan)
        if llegan > 0 then
            B.pildora_n(llegan, "Tu ventana de {pantalla} está aquí", "Tus {n} ventanas de {pantalla} están aquí", { pantalla = nombre })
        end
    end)
end)

AUNORI.on("hyprland.start", function() E.acomodar() end)
-- Cargada en una sesión ya abierta (una recarga): ordenar lo que haya
if #P.lista() > 0 then
    hl.timer(function() pcall(E.ordenar); pcall(E.acomodar); pcall(apuntar_ya) end, { timeout = 1, type = "oneshot" })
end
