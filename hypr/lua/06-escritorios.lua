-- SPDX-License-Identifier: GPL-3.0-or-later
-- El mapa de escritorios (06 §3–4). La dirección del deslizamiento la da el número:
--   Inicio  1000·e + 1        grupo  1000·e + 10·p + n        Libre  1999990 + n
--   Inicio de un elemento: 1000·e + 10·p (su escritorio 0, sin ventanas, antes del 1)
--   Libre es uno solo para todos los entornos y todas las pantallas: vive
--   en la franja 199 de la «pantalla» 9, por encima de todo número de cualquier pantalla real, y viene a
--   la pantalla donde se le llama. Hyprland desliza según el número: Libre va siempre a la derecha.
--   pantalla extra k: + 200000·k. Cada pantalla tiene su propio entorno.  e cuenta desde 1: todo número < 1000 está fuera del mapa.
-- Cada escritorio se registra con su regla (número, nombre, pantalla) antes de crearse.
local B = AUNORI.base
-- Se puede volver a cargar en una sesión abierta (sin recargar Hyprland): quita sus eventos
-- de la carga anterior y se queda con lo que ya sabía de cada pantalla
for _, s in ipairs(AUNORI.subs_escritorios or {}) do pcall(function() s:remove() end) end
local subs = {}
AUNORI.subs_escritorios = subs
local function on(evento, fn) local s = AUNORI.on(evento, fn); subs[#subs + 1] = s; return s end
local antes = AUNORI.escritorios
local E = {
    entorno = {},     -- pantalla → su entorno (cada una el suyo)
    siglas = {},      -- [e][p] → sigla (la registra el motor al abrir un elemento)
    ultimo = {},      -- "k:e:p" → último escritorio usado del grupo (p = 0 para Libre)
    reglas = {},      -- id → true (regla ya registrada)
    avisado9 = {},    -- grupo → ya se avisó del límite de 9
    bordes = {},      -- [e][p] → borde del elemento (06 §6.2: su color al 50 % con el acento)
    lista = { 1 },    -- números de los entornos activos, en orden (para el selector)
    abiertos = {},    -- "k:e:p" → true: grupos abiertos aunque se hayan quedado vacíos
    libre_de = {},    -- pantalla → su último escritorio de Libre (cada pantalla vuelve al suyo)
}
local LIBRE, MAX = 0, 9
local FRANJA_LIBRE = 199   -- la franja común de Libre
local K_LIBRE = 9          -- en la franja de una «pantalla» que no existe: su número queda arriba de todos

-- ── Números y nombres ────────────────────────────────────────────────────────────────

function E.id(k, e, p, n)
    local base = 200000 * k + 1000 * e
    if p == nil then return base + 1 end            -- Inicio
    if p == LIBRE then return 200000 * K_LIBRE + 1000 * FRANJA_LIBRE + 990 + n end   -- uno para todas
    return base + 10 * p + n
end

-- id → { k, e, tipo = "inicio" | "portada" | "grupo" | "libre", p, n } o nil si está fuera del mapa
function E.leer(id)
    if type(id) ~= "number" or id < 1000 then return nil end
    local k = id // 200000
    local r = id % 200000
    local e, x = r // 1000, r % 1000
    if e < 1 then return nil end
    if x == 1 then return { k = k, e = e, tipo = "inicio" } end
    if x >= 991 and x <= 999 then
        -- de un formato anterior (uno por entorno en otra franja, por pantalla o con su número bajo):
        -- se migra al cargar. El común se lee como de la pantalla 0
        if k == K_LIBRE and e == FRANJA_LIBRE then return { k = 0, e = e, tipo = "libre", p = LIBRE, n = x - 990 } end
        return { k = k, e = e, tipo = "libre", p = LIBRE, n = x - 990, viejo = true }
    end
    if x >= 11 and x <= 989 and x % 10 ~= 0 then return { k = k, e = e, tipo = "grupo", p = x // 10, n = x % 10 } end
    if x >= 10 and x <= 970 and x % 10 == 0 then return { k = k, e = e, tipo = "portada", p = x // 10, n = 0 } end
    return nil
end

local function pantalla()
    return hl.get_active_monitor()
end

-- El mapa que manda el motor en datos.lua (06 §8): siglas, bordes y entornos activos
function E.aplicar()
    local m = (AUNORI.datos or {}).mapa or {}
    E.siglas, E.bordes, E.ordenes, E.nombres_grupo = {}, {}, {}, {}
    for _, g in ipairs(m.grupos or {}) do
        E.ordenes[g.e] = E.ordenes[g.e] or {}
        E.ordenes[g.e][g.p] = g.orden or g.p
        E.siglas[g.e] = E.siglas[g.e] or {}
        E.siglas[g.e][g.p] = g.sigla
        E.nombres_grupo[g.e] = E.nombres_grupo[g.e] or {}
        E.nombres_grupo[g.e][g.p] = g.nombre or g.sigla or ""
        E.bordes[g.e] = E.bordes[g.e] or {}
        E.bordes[g.e][g.p] = g.borde
    end
    E.lista = {}
    E.nombres_entorno = {}
    E.plantillas = {}
    for _, e in ipairs(m.entornos or {}) do
        E.nombres_entorno[e.numero] = e.nombre
        E.plantillas[e.numero] = e.plantilla or ""
        if e.activo then E.lista[#E.lista + 1] = e.numero end
    end
    if #E.lista == 0 then E.lista = { 1 } end
    -- una pantalla cuyo entorno se borró o archivó pasa al último usado (o al primero) y a su Inicio
    local hay = {}
    for _, e in ipairs(E.lista) do hay[e] = true end
    local foco = pantalla()
    local foco_nombre = foco and foco.name
    local redirigir = {}
    for _, m in ipairs(hl.get_monitors() or {}) do
        local e = E.entorno[m.name]
        if e and not hay[e] then
            local u = ((AUNORI.datos or {}).mapa or {}).ultimo
            E.entorno[m.name] = hay[u] and u or E.lista[1]
            local d = E.leer(m.active_workspace and m.active_workspace.id)
            if d and d.tipo ~= "libre" and d.e == e and E.ir and E.id then
                redirigir[#redirigir + 1] = { nombre = m.name, ent = E.entorno[m.name] }
            end
        end
    end
    if #redirigir > 0 then
        hl.timer(function() pcall(function()
            local por_nombre = {}
            for _, m in ipairs(hl.get_monitors() or {}) do por_nombre[m.name] = m end
            for _, r in ipairs(redirigir) do
                local mon = por_nombre[r.nombre]
                if mon then E.ir(E.id(AUNORI.pantallas.indice(r.nombre), r.ent), mon) end
            end
            if foco_nombre and por_nombre[foco_nombre] then
                hl.dispatch(hl.dsp.focus({ monitor = foco_nombre }))
            end
        end) end, { timeout = 1, type = "oneshot" })
    end
    E.reglas = {}            -- los nombres pudieron cambiar: se vuelven a registrar al ir
    if E.borde then E.borde() end   -- tras recargar el aspecto, el borde del elemento vuelve
    if E.exportar and #(hl.get_monitors() or {}) > 0 then E.exportar() end   -- sin pantallas (verify-config) no hay temporizadores
end

local function sigla(e, p)
    return (E.siglas[e] or {})[p] or ("g" .. p)
end

function E.nombre(d)
    local s
    if d.tipo == "inicio" then s = "inicio"
    elseif d.tipo == "libre" then s = "libre-" .. d.n
    elseif d.tipo == "portada" then s = sigla(d.e, d.p) .. "-inicio"
    else s = sigla(d.e, d.p) .. "-" .. d.n end
    if d.k > 0 then s = s .. "-ext" .. d.k end
    return s
end

local function clave(k, e, p)
    if p == LIBRE then return "0:" .. FRANJA_LIBRE .. ":0" end
    return k .. ":" .. e .. ":" .. p
end
-- ¿El escritorio d es del grupo p del entorno e en la pantalla k? Libre es de todos y de todas
local function del_grupo(d, k, e, p)
    if not d or d.tipo == "inicio" or d.tipo == "portada" or d.p ~= p then return false end
    if p == LIBRE then return d.tipo == "libre" end
    return d.k == k and d.e == e
end
E.del_grupo = del_grupo

-- ── Pantallas ────────────────────────────────────────────────────────────────────────

local function entorno_de(m)
    if not E.entorno[m.name] then   -- tras recargar: el del lugar donde está
        local d = E.leer(m.active_workspace and m.active_workspace.id)
        if d and d.tipo ~= "libre" then E.entorno[m.name] = d.e return d.e end
        local p = AUNORI.pantallas.por_indice(0)
        E.entorno[m.name] = (p and E.entorno[p.name]) or ((AUNORI.datos or {}).mapa or {}).ultimo or 1
    end
    return E.entorno[m.name]
end

-- La ventana activa, solo si está a la vista en el escritorio de la pantalla con el foco: en un
-- escritorio vacío, Hyprland sigue dando la última que tuvo el foco aunque esté en otro, y moverla la
-- traería de allá
function E.ventana_aqui()
    local w = hl.get_active_window()
    local m = pantalla()
    if not w or not m or not m.active_workspace or not w.workspace then return nil end
    local especial = m.active_special_workspace and m.active_special_workspace.id
    if w.workspace.id ~= m.active_workspace.id and w.workspace.id ~= especial then return nil end
    return w
end

-- ── Registrar e ir ───────────────────────────────────────────────────────────────────

function E.asegurar(id, m)
    local d = E.leer(id)
    if not d then return end
    if d.tipo == "libre" and not d.viejo then m = m or pantalla() end   -- Libre nace donde se le llama
    m = m or AUNORI.pantallas.por_indice(d.k) or pantalla()
    if not m then return end
    local nombre = E.nombre(d)
    local r = E.reglas[id]
    if r and r.nombre == nombre and r.monitor == m.name then return end
    local ok, err = pcall(hl.workspace_rule, { workspace = tostring(id), default_name = nombre, monitor = m.name })
    if ok then E.reglas[id] = { nombre = nombre, monitor = m.name }
    else B.anotar("regla " .. id .. ": " .. tostring(err)) end
end

function E.ir(id, mon)
    local d = E.leer(id)
    if d and d.tipo == "libre" and not d.viejo then
        -- Libre viene a la pantalla indicada o la del foco. Hyprland no muestra un escritorio en dos
        -- pantallas: si otra lo está mostrando, esa se queda en Libre, en otro escritorio de Libre
        -- que no esté a la vista o en uno nuevo vacío; solo con los 9 ocupados vuelve a su Inicio
        local aqui = mon or pantalla()
        if not aqui then return end
        E.asegurar(id, aqui)
        for _, m in ipairs(hl.get_monitors() or {}) do
            if m.name ~= aqui.name and m.active_workspace and m.active_workspace.id == id then
                local vistos = {}
                for _, x in ipairs(hl.get_monitors() or {}) do
                    if x.active_workspace then vistos[x.active_workspace.id] = true end
                end
                local hay = E.escritorios(0, 0, LIBRE)
                local otro
                local u = E.ultimo[clave(0, 0, LIBRE)]
                for _, n in ipairs(hay) do
                    local x = E.id(0, 0, LIBRE, n)
                    if not vistos[x] and (not otro or n == u) then otro = x end
                end
                local nuevo = (hay[#hay] or 0) + 1   -- ninguno libre: uno nuevo al final (hasta el 9)
                if not otro and nuevo <= MAX then otro = E.id(0, 0, LIBRE, nuevo) end
                otro = otro or E.id(AUNORI.pantallas.indice(m.name), entorno_de(m))
                E.asegurar(otro, m)
                hl.dispatch(hl.dsp.focus({ monitor = m.name }))
                hl.dispatch(hl.dsp.focus({ workspace = otro, on_current_monitor = true }))
            end
        end
        hl.dispatch(hl.dsp.focus({ monitor = aqui.name }))
        hl.dispatch(hl.dsp.focus({ workspace = id, on_current_monitor = true }))
        return
    end
    E.asegurar(id, mon)
    if mon then
        hl.dispatch(hl.dsp.focus({ monitor = mon.name }))
        hl.dispatch(hl.dsp.focus({ workspace = id, on_current_monitor = true }))
    else
        hl.dispatch(hl.dsp.focus({ workspace = id }))
    end
end

-- El escritorio de Libre que le toca a la pantalla m al entrar a Libre (sin pedir un número): el
-- último suyo, si ninguna otra pantalla lo está mostrando; si no, otro de Libre que no esté a la
-- vista (el último usado primero) y, sin ninguno, uno nuevo al final. Así, entrar a Libre desde una
-- pantalla nunca le quita a la otra el que tiene. Pedir un número (Super + n, sus puntos en la
-- barra) sí lo trae, y a la otra le da otro (E.ir)
function E.libre(m)
    m = m or pantalla()
    local hay = E.escritorios(0, 0, LIBRE)
    local existe, fuera = {}, {}
    for _, n in ipairs(hay) do existe[n] = true end
    for _, x in ipairs(hl.get_monitors() or {}) do
        if (not m or x.name ~= m.name) and x.active_workspace then fuera[x.active_workspace.id] = true end
    end
    local function sirve(n) return n and existe[n] and not fuera[E.id(0, 0, LIBRE, n)] end
    local suyo = m and E.libre_de[m.name]
    local u = E.ultimo[clave(0, 0, LIBRE)]
    if sirve(suyo) then return E.id(0, 0, LIBRE, suyo) end
    if sirve(u) then return E.id(0, 0, LIBRE, u) end
    for i = #hay, 1, -1 do
        if sirve(hay[i]) then return E.id(0, 0, LIBRE, hay[i]) end
    end
    local nuevo = (hay[#hay] or 0) + 1
    if nuevo <= MAX then return E.id(0, 0, LIBRE, nuevo) end
    return E.id(0, 0, LIBRE, suyo or u or 1)   -- los 9 a la vista: no queda otro
end

-- Entrar a Libre en la pantalla m (o la del foco; m puede ser su nombre): la cápsula «Li», Super + Alt
function E.ir_libre(m)
    if type(m) == "string" then
        local nombre = m
        m = nil
        for _, x in ipairs(hl.get_monitors() or {}) do if x.name == nombre then m = x end end
    end
    m = m or pantalla()
    if m then E.ir(E.libre(m), m) end
end

-- El lugar de la pantalla con el foco: { m, k, e, d (o nil si está fuera del mapa), id }
function E.aqui()
    local m = pantalla()
    if not m then return nil end
    local ws = m.active_workspace
    local id = ws and ws.id
    return { m = m, k = AUNORI.pantallas.indice(m.name), e = entorno_de(m), d = E.leer(id), id = id }
end

-- Escritorios que existen de un grupo (con ventanas o a la vista), en orden
function E.escritorios(k, e, p)
    local lista = {}
    for _, ws in ipairs(hl.get_workspaces() or {}) do
        local d = E.leer(ws.id)
        if del_grupo(d, k, e, p) and not d.viejo then
            lista[#lista + 1] = d.n
        end
    end
    table.sort(lista)
    return lista
end

-- Grupos abiertos de la franja (k, e): los de elementos por posición y Libre al final
function E.grupos(k, e)
    local vistos, lista = {}, {}
    for _, ws in ipairs(hl.get_workspaces() or {}) do
        local d = E.leer(ws.id)
        if d and d.tipo ~= "inicio" and ((d.k == k and d.e == e) or d.tipo == "libre") and not d.viejo and not vistos[d.p] then
            vistos[d.p] = true
            lista[#lista + 1] = d.p
        end
    end
    -- los que se abrieron y quedaron vacíos siguen en la barra: ya los abriste
    for g in pairs(E.abiertos) do
        local gk, ge, gp = g:match("^(%-?%d+):(%-?%d+):(%-?%d+)$")
        gk, ge, gp = tonumber(gk), tonumber(ge), tonumber(gp)
        if gk == k and ge == e and gp and not vistos[gp] then vistos[gp] = true; lista[#lista + 1] = gp end
    end
    -- en el orden de la barra lateral; la posición fija los escritorios, no el orden
    local o = (E.ordenes or {})[e] or {}
    table.sort(lista, function(a, b)
        if a == LIBRE then return false end
        if b == LIBRE then return true end
        local oa, ob = o[a] or a, o[b] or b
        if oa ~= ob then return oa < ob end
        return a < b
    end)
    return lista
end

local function grupo_de(a)
    -- Desde Inicio (o fuera del mapa), los números van a Libre (09 §5.6)
    if not a.d or a.d.tipo == "inicio" then return LIBRE end
    return a.d.p
end

local function tope(k, e, p, n)
    local hay = E.escritorios(k, e, p)
    local ultimo = hay[#hay] or 0
    if n > ultimo + 1 then n = ultimo + 1 end          -- los números siguen seguidos (06 §4.5)
    if n > MAX then
        local g = clave(k, e, p)
        if not E.avisado9[g] then
            E.avisado9[g] = true
            B.pildora("Hasta 9 escritorios por grupo")
        end
        return nil
    end
    return n
end

-- ── Navegar (09 §5.6, Escritorios) ───────────────────────────────────────────────────

function E.inicio()
    local a = E.aqui()
    if a then E.ir(E.id(a.k, a.e)) end
end

function E.escritorio(n)
    local a = E.aqui()
    if not a then return end
    local p = grupo_de(a)
    n = tope(a.k, a.e, p, n)
    if n then E.ir(E.id(a.k, a.e, p, n)) end
end

-- En bucle entre los que existen; nunca crea uno
-- Super + Ctrl + ←/→: al siguiente o al anterior. Pasado el último: si en él hay
-- ventanas, se crea uno nuevo a la derecha; si está vacío, se vuelve al primero (no se apilan vacíos).
-- Con «sin_crear» (el foco que llega al borde) solo da la vuelta
function E.paso(d, sin_crear)
    local a = E.aqui()
    if not a or not a.d or a.d.tipo == "inicio" then return end
    local hay = E.escritorios(a.k, a.e, a.d.p)
    if a.d.p ~= LIBRE then table.insert(hay, 1, 0) end   -- el Inicio del elemento va antes del 1
    local i = 1
    for j, n in ipairs(hay) do if n == a.d.n then i = j end end
    if d > 0 and i == #hay then
        local vacio = #(hl.get_workspace_windows(a.id) or {}) == 0
        if a.d.tipo == "portada" then vacio = sin_crear end   -- desde su Inicio, → abre el escritorio 1
        if not vacio and not sin_crear then
            local n = tope(a.k, a.e, a.d.p, a.d.n + 1)
            if n then E.ir(E.id(a.k, a.e, a.d.p, n)); return end
        end
        if #hay > 1 then   -- la vuelta al primero: fundido, no un deslizamiento hacia la izquierda
            AUNORI.animaciones.con_fundido(function() E.ir(E.id(a.k, a.e, a.d.p, hay[1])) end)
        end
        return
    end
    if #hay < 2 then return end
    local j = (i - 1 + d) % #hay + 1
    if d < 0 and j > i then
        AUNORI.animaciones.con_fundido(function() E.ir(E.id(a.k, a.e, a.d.p, hay[j])) end)
        return
    end
    E.ir(E.id(a.k, a.e, a.d.p, hay[j]))
end

function E.nuevo()
    local a = E.aqui()
    if not a then return end
    local p = grupo_de(a)
    local hay = E.escritorios(a.k, a.e, p)
    local n = tope(a.k, a.e, p, (hay[#hay] or 0) + 1)
    if n then E.ir(E.id(a.k, a.e, p, n)) end
end

-- Super + flechas: el foco va a la ventana de ese lado (o a la otra pantalla, si está
-- de ese lado); si ya no hay nada hacia allá, ←/→ pasan al escritorio anterior o siguiente
function E.foco_lado(dir)
    local antes = hl.get_active_window()
    local m0 = pantalla()
    hl.dispatch(hl.dsp.focus({ direction = dir }))
    local ahora = hl.get_active_window()
    local m1 = pantalla()
    local cambio = (antes and ahora and antes.address ~= ahora.address) or (not antes and ahora) or (m0 and m1 and m0.name ~= m1.name)
    if not cambio and (dir == "left" or dir == "right") then E.paso(dir == "right" and 1 or -1, true) end
end

-- Super + º: al escritorio anterior y, otra vez, de regreso (como Alt + Tab, para lugares)
E.previo = {}
function E.volver()
    local a = E.aqui()
    if not a then return end
    local p = E.previo[a.m.name]
    if not p or p == a.id then return end
    local d = E.leer(p)
    if d and d.tipo ~= "libre" and d.e ~= a.e then
        AUNORI.animaciones.con_fundido(function() E.entorno[a.m.name] = d.e; E.recordar(); E.ir(p) end)
    else
        E.ir(p)
    end
end
on("workspace.active", function(ws)
    local m = pantalla()
    if not m then return end
    local actual = m.active_workspace and m.active_workspace.id
    E._ultimo = E._ultimo or {}
    if E._ultimo[m.name] and E._ultimo[m.name] ~= actual then E.previo[m.name] = E._ultimo[m.name] end
    E._ultimo[m.name] = actual
end)

-- Super + Alt + ←/→: Inicio → cada elemento del entorno (abierto o no) → Libre, en bucle
function E.grupo_paso(d)
    -- solo recorre lo que ya abriste: Inicio, tus elementos abiertos y Libre.
    -- Los cerrados se abren desde la barra lateral, nunca solos al pasar
    local a = E.aqui()
    if not a then return end
    local lugares = { "inicio" }
    for _, p in ipairs(E.grupos(a.k, a.e)) do
        if p ~= LIBRE then lugares[#lugares + 1] = p end
    end
    lugares[#lugares + 1] = LIBRE
    local aqui = (not a.d or a.d.tipo == "inicio") and "inicio" or a.d.p
    local i = 1
    for j, x in ipairs(lugares) do if x == aqui then i = j end end
    local j = (i - 1 + d) % #lugares + 1
    -- dar la vuelta (← desde Inicio a Libre, → desde Libre a Inicio) desliza al revés de la tecla:
    -- un fundido no engaña. Igual si el orden elegido pone un elemento antes que otro
    -- de número menor: el deslizamiento sigue al número del escritorio
    local function al_reves()
        local x, y = lugares[i], lugares[j]
        if x == "inicio" or y == "inicio" then return false end
        local nx, ny = (x == LIBRE) and math.huge or x, (y == LIBRE) and math.huge or y
        return (d > 0) ~= (ny > nx)
    end
    if (d < 0 and j > i) or (d > 0 and j < i) or al_reves() then
        return AUNORI.animaciones.con_fundido(function() E._grupo_ir(a, lugares[j]) end)
    end
    E._grupo_ir(a, lugares[j])
end
function E._grupo_ir(a, p)
    if p == "inicio" then return E.inicio() end
    if p == LIBRE then return E.ir_libre(a.m) end
    local hay = E.escritorios(a.k, a.e, p)
    local n = E.ultimo[clave(a.k, a.e, p)] or (p == LIBRE and 1 or 0)
    local existe = n == 0 and p ~= LIBRE
    for _, x in ipairs(hay) do if x == n then existe = true end end
    -- abierto y vacío: a su Inicio (escritorio 0); Libre, al 1
    E.ir(E.id(a.k, a.e, p, existe and n or (hay[1] or (p == LIBRE and 1 or 0))))
end

-- Llevar la ventana activa al escritorio n del grupo; seguir = la vista va con ella
function E.mover(n, seguir)
    local a = E.aqui()
    local w = E.ventana_aqui()
    if not a or not w then return end
    local p = grupo_de(a)
    n = tope(a.k, a.e, p, n)
    if not n then return end
    local id = E.id(a.k, a.e, p, n)
    E.asegurar(id)
    hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = id, follow = seguir and p ~= LIBRE }))
    if seguir and p == LIBRE then E.ir(id) end   -- Libre viene a esta pantalla
end

-- Super + Shift + 0: Libre es la bandeja común. Desde un elemento, la ventana va a Libre
-- (la vista se queda); desde Libre, vuelve a donde estaba (o a donde estabas antes de venir a Libre)
local origen = {}   -- dirección de la ventana → escritorio de donde salió
-- Con dirección (el clic derecho del muelle o de la cápsula «Li»), esa ventana
-- aunque no tenga el foco; sin ella, la activa de esta pantalla (Super + Shift + 0).
function E.a_libre(direccion, en)
    local a, w = E.aqui(), E.ventana_aqui()
    if direccion then
        local quiere = tostring(direccion):gsub("^0x", "")
        w = nil
        for _, x in ipairs(hl.get_windows() or {}) do
            if tostring(x.address):gsub("^0x", "") == quiere then w = x end
        end
        if not w or not w.workspace then return end
        local m_en
        if en then   -- pedida desde la barra de esa pantalla: tiene que estar a la vista ahí
            for _, x in ipairs(hl.get_monitors() or {}) do if x.name == en then m_en = x end end
            if not m_en or not m_en.active_workspace or m_en.active_workspace.id ~= w.workspace.id then
                B.pildora("Esa ventana no está a la vista en esta pantalla")
                return
            end
        end
        a = { m = w.monitor or m_en or (a and a.m), id = w.workspace.id, d = E.leer(w.workspace.id) }
    end
    if not a or not w then return end
    local nombre = (w.title and w.title ~= "" and w.title or w.class or "La ventana"):sub(1, 40)
    if a.d and a.d.tipo == "libre" then
        local o = origen[w.address] or (a.m and E.previo[a.m.name])
        local od = o and E.leer(o)
        if not od or od.tipo == "libre" or od.tipo == "inicio" or od.viejo then
            B.pildora("Ya está en Libre: entra a un elemento y tráela con Super + Shift + número")
            return
        end
        if od.tipo == "portada" then o = E.id(od.k, od.e, od.p, 1) end
        origen[w.address] = nil
        E.asegurar(o)
        hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = o, follow = false }))
        local x = E.leer(o)
        local m_ref = a.m or pantalla()
        local k_aqui = m_ref and AUNORI.pantallas.indice(m_ref.name)
        local lugar = { lugar = sigla(x.e, x.p) .. " " .. x.n }
        if k_aqui and x.k ~= k_aqui then B.pildora("De vuelta en {lugar} (la otra pantalla)", lugar)
        else B.pildora("De vuelta en {lugar}", lugar) end
        return
    end
    origen[w.address] = a.id
    local id = E.libre(a.m)
    local n = E.leer(id).n
    E.asegurar(id, a.m)
    hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = id, follow = false }))
    B.pildora("En Libre {n}: {nombre} · Super + Shift + 0 la regresa", { n = n, nombre = nombre })
end

-- Clic derecho en un ícono del muelle: su ventana a la vista en esa pantalla
function E.a_libre_app(clase, inicial, en)
    local m
    for _, x in ipairs(hl.get_monitors() or {}) do if x.name == en then m = x end end
    local ws = m and m.active_workspace and m.active_workspace.id
    for _, w in ipairs(hl.get_windows() or {}) do
        local c = (w.class or ""):lower()
        if w.workspace and w.workspace.id == ws and (c == clase or c:find(clase, 1, true) or (inicial ~= "" and c == inicial:lower())) then
            return E.a_libre(w.address, en)
        end
    end
    B.pildora("Esa app no tiene ventana en este escritorio")
end

-- Super + Shift + ←/→: mueve la ventana en el mosaico; si ya está en el borde, la lleva
-- al escritorio de al lado y la vista la sigue. A la derecha del último se crea uno nuevo para ella
-- (salvo que ya esté sola: ya tiene el suyo). A la izquierda del 1 no hay nada.
function E.mover_lado(d)
    local w = E.ventana_aqui()
    local a = E.aqui()
    if not w or not a then return end
    local dir = d > 0 and "right" or "left"
    local m = w.monitor or a.m
    if not m then return end
    local r = m.reserved or {}
    local esc = (m.scale and m.scale > 0) and m.scale or 1
    local rotado = (tonumber(m.transform) or 0) % 2 == 1
    local ancho = (rotado and (m.height or 0) or (m.width or 0)) / esc
    local margen = 48
    local borde
    if w.floating or not a.d or a.d.tipo == "inicio" then
        borde = true
    elseif d > 0 then
        borde = w.at.x + w.size.x >= (m.x or 0) + ancho - (r.right or 0) - margen
    else
        borde = w.at.x <= (m.x or 0) + (r.left or 0) + margen
    end
    if not borde then
        hl.dispatch(hl.dsp.window.move({ direction = dir }))
        return
    end
    if not a.d or a.d.tipo == "inicio" then return end
    local p = a.d.p
    local hay = E.escritorios(a.k, a.e, p)
    local destino = a.d.n + d
    if destino < 1 then return end
    if destino > (hay[#hay] or 0) then
        local solos = 0
        for _, v in ipairs(hl.get_windows() or {}) do
            if v.workspace and v.workspace.id == E.id(a.k, a.e, p, a.d.n) then solos = solos + 1 end
        end
        if solos <= 1 then return end
    end
    local n = tope(a.k, a.e, p, destino)
    if not n then return end
    local id = E.id(a.k, a.e, p, n)
    E.asegurar(id)
    hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = id, follow = p ~= LIBRE }))
    if p == LIBRE then E.ir(id, a.m) end
end

-- Abrir el grupo de un elemento (lo pide el motor): vuelve a su último escritorio o al 1
-- Abrir un elemento (06 §4.1): su grupo en el último escritorio usado; si estaba cerrado, en el 1
-- y con su arranque (§6.2), que se abre ahí mismo.
-- los grupos abiertos sobreviven a una recarga de Hyprland (se guardan por sesión)
local RUTA_ABIERTOS = B.rutas.runtime .. "/aunori/grupos-abiertos"
local function guardar_abiertos()
    local l = {}
    for g in pairs(E.abiertos) do l[#l + 1] = g end
    B.escribir(RUTA_ABIERTOS, table.concat(l, "\n") .. "\n")
end
for g in tostring(B.leer(RUTA_ABIERTOS) or ""):gmatch("[^\n]+") do E.abiertos[g] = true end

function E.abrir_grupo(e, p, s, arranque)
    local a = E.aqui()
    if not a then return end
    if s then
        E.siglas[e] = E.siglas[e] or {}
        E.siglas[e][p] = s
    end
    local cambia = e ~= a.e
    local cerrado = #E.escritorios(a.k, e, p) == 0
    E.abiertos[clave(a.k, e, p)] = true
    guardar_abiertos()
    local ir = function()
        E.entorno[a.m.name] = e   -- solo esta pantalla cambia de entorno
        if cambia then E.recordar() end
        -- cerrado: a su Inicio, o al 1 si tiene apps de arranque que abrir ahí
        local n = (not cerrado and E.ultimo[clave(a.k, e, p)]) or ((arranque and #arranque > 0) and 1 or 0)
        local dest = E.id(a.k, e, p, n)
        E.ir(dest)
        if cerrado then
            local regla = n > 0 and { workspace = tostring(dest) .. " silent" } or nil
            for _, c in ipairs(arranque or {}) do hl.exec_cmd(c, regla) end
        end
    end
    if cambia then AUNORI.animaciones.con_fundido(ir) else ir() end
end

-- Cerrar un grupo (06 §4.8): sus ventanas se cierran (las apps piden guardar si hace falta).
-- Con k, solo en esa pantalla (salvo Libre, que es común a todas). Sin k, en todas las pantallas.
function E.cerrar_grupo(e, p, k)
    for g in pairs(E.abiertos) do
        local gk, ge, gp = g:match("^(%-?%d+):(%-?%d+):(%-?%d+)$")
        if p == LIBRE then
            if tonumber(ge) == FRANJA_LIBRE and tonumber(gp) == LIBRE then E.abiertos[g] = nil end
        elseif (not k or tonumber(gk) == k) and tonumber(ge) == e and tonumber(gp) == p then
            E.abiertos[g] = nil
        end
    end
    guardar_abiertos()
    E.exportar()
    local a = E.aqui()
    -- Libre es común a todos los entornos: cerrarlo cierra sus ventanas
    local function suyo(d)
        if not d or d.tipo == "inicio" then return false end
        if p == LIBRE then return d.tipo == "libre" end
        return (not k or d.k == k) and d.e == e and d.p == p
    end
    for _, ws in ipairs(hl.get_workspaces() or {}) do
        if suyo(E.leer(ws.id)) then
            for _, w in ipairs(hl.get_workspace_windows(ws.id) or {}) do
                hl.dispatch(hl.dsp.window.close({ window = "address:" .. w.address }))
            end
        end
    end
    -- cerrado: cada pantalla que lo mostraba (o su Inicio) vuelve al Inicio de su entorno;
    -- la del foco, al final, para que el foco quede donde estabas
    for _, m in ipairs(hl.get_monitors() or {}) do
        local d = m.active_workspace and E.leer(m.active_workspace.id)
        if d and suyo(d) and not (a and a.m and m.name == a.m.name) then
            local inicio = E.id(AUNORI.pantallas.indice(m.name), entorno_de(m))
            E.ir(inicio, m)
        end
    end
    if a and a.m then hl.dispatch(hl.dsp.focus({ monitor = a.m.name })) end
    if a and a.d and suyo(a.d) then E.ir(E.id(a.k, a.e), a.m) elseif a and a.id then E.ir(a.id, a.m) end
end

-- ── Traslado entre pantallas (grupo entero, entorno entero o intercambio) ─────────────

local function otra_pantalla(m_ref, lado)
    local lista = AUNORI.pantallas.principal()
    if #lista < 2 then return nil, nil end
    if type(lado) == "string" then      -- por su nombre, con tres o más pantallas
        for _, m in ipairs(lista) do
            if m.name == lado and not (m_ref and m.name == m_ref.name) then return m, AUNORI.pantallas.indice(m.name) end
        end
        return nil, nil
    end
    if lado then
        local ord = {}
        for i, m in ipairs(lista) do ord[i] = m end
        table.sort(ord, function(a, b) return (a.x or 0) < (b.x or 0) end)
        local idx = 1
        for j, m in ipairs(ord) do if m_ref and m.name == m_ref.name then idx = j end end
        local dest = ord[idx + lado]
        if not dest or (m_ref and dest.name == m_ref.name) then return nil, nil end
        return dest, AUNORI.pantallas.indice(dest.name)
    end
    local idx = 1
    for j, m in ipairs(lista) do if m_ref and m.name == m_ref.name then idx = j end end
    local dest = lista[(idx % #lista) + 1]
    if not dest or (m_ref and dest.name == m_ref.name) then return nil, nil end
    return dest, AUNORI.pantallas.indice(dest.name)
end

-- La que pide un atajo o un menú; si no la hay, lo dice (la tecla no puede parecer rota)
local function otra_o_avisar(m_ref, lado)
    local m, k = otra_pantalla(m_ref, lado)
    if m and k ~= nil then return m, k end
    if #AUNORI.pantallas.principal() < 2 then B.pildora("No hay otra pantalla conectada")
    elseif lado == -1 then B.pildora("No hay otra pantalla a la izquierda")
    elseif lado == 1 then B.pildora("No hay otra pantalla a la derecha") end
    return nil, nil
end

local function _ventanas_en_entorno(k, e)
    local n = 0
    for _, ws in ipairs(hl.get_workspaces() or {}) do
        local d = E.leer(ws.id)
        if d and d.tipo == "grupo" and d.k == k and d.e == e then
            n = n + #(hl.get_workspace_windows(ws.id) or {})
        end
    end
    return n
end

-- Toma foto de un grupo (sus escritorios y direcciones de ventana) antes de mover nada.
local function _foto_grupo(k, e, p)
    local ns = E.escritorios(k, e, p)
    local escs = {}
    for _, n in ipairs(ns) do
        local addrs = {}
        for _, w in ipairs(hl.get_workspace_windows(E.id(k, e, p, n)) or {}) do
            addrs[#addrs + 1] = w.address
        end
        if #addrs > 0 then escs[#escs + 1] = { n = n, addrs = addrs } end
    end
    return { p = p, escs = escs, ult = E.ultimo[clave(k, e, p)] }
end

-- Coloca la foto de un grupo en (k_dest, e, p); si conservar_destino es true, añade al final sin pisar.
local function _colocar_foto_grupo(foto, k_dest, e, m_dest, conservar_destino)
    local p = foto.p
    local siguiente = 1
    if conservar_destino then
        local dest_ns = E.escritorios(k_dest, e, p)
        siguiente = (dest_ns[#dest_ns] or 0) + 1
    end
    local primero_dest, ult_dest = nil, nil
    for _, item in ipairs(foto.escs) do
        local n_dest = math.min(siguiente, MAX)
        siguiente = siguiente + 1
        local ws_dest = E.id(k_dest, e, p, n_dest)
        E.asegurar(ws_dest, m_dest)
        for _, addr in ipairs(item.addrs) do
            hl.dispatch(hl.dsp.window.move({ window = "address:" .. addr, workspace = ws_dest, follow = false }))
        end
        if not primero_dest then primero_dest = n_dest end
        if foto.ult == item.n then ult_dest = n_dest end
    end
    E.abiertos[clave(k_dest, e, p)] = true
    if ult_dest or primero_dest then
        E.ultimo[clave(k_dest, e, p)] = ult_dest or primero_dest
    end
    return ult_dest or primero_dest or 0
end

local function _grupos_propios(k, e)
    local out = {}
    for _, p in ipairs(E.grupos(k, e)) do
        if p ~= LIBRE then out[#out + 1] = p end
    end
    return out
end

-- Super + Alt + Shift + ←/→ (o clic derecho en la cápsula de la barra):
-- pasa el grupo entero (todos sus escritorios y ventanas) a la otra pantalla.
function E.pasar_grupo(lado, e_arg, p_arg, k_arg)
    local a = E.aqui()
    local k_orig = k_arg ~= nil and tonumber(k_arg) or (a and a.k)
    local e = e_arg ~= nil and tonumber(e_arg) or (a and a.e)
    local p = p_arg ~= nil and tonumber(p_arg) or (a and a.d and a.d.tipo ~= "inicio" and a.d.p or nil)
    local m_orig = (k_orig ~= nil and AUNORI.pantallas.por_indice(k_orig)) or (a and a.m)
    if not m_orig or k_orig == nil or not e then return false end
    local m_dest, k_dest = otra_o_avisar(m_orig, lado)
    if not m_dest or k_dest == k_orig then return false end

    if not p then
        B.pildora("Entra a un grupo o usa Super + Shift + P para pasar todo el entorno")
        return false
    end
    if p == LIBRE then
        -- Libre es común a todas las pantallas: solo lo traemos a la otra pantalla
        local id = (a and a.d and a.d.tipo == "libre" and a.id) or E.id(0, 0, LIBRE, E.ultimo[clave(0, 0, LIBRE)] or 1)
        E.ir(id, m_dest)
        E.exportar()
        return true
    end

    local d_orig = m_orig.active_workspace and E.leer(m_orig.active_workspace.id)
    local estaba_viendo = d_orig and d_orig.k == k_orig and d_orig.e == e and d_orig.p == p
    local foto = _foto_grupo(k_orig, e, p)
    E.abiertos[clave(k_orig, e, p)] = nil
    E.ultimo[clave(k_orig, e, p)] = nil
    local n_ver = _colocar_foto_grupo(foto, k_dest, e, m_dest, true)
    guardar_abiertos()

    local cambiar_ent = E.entorno[m_dest.name] ~= e
    local aplicar_vista = function()
        if estaba_viendo then
            local p2
            for _, cand in ipairs(_grupos_propios(k_orig, e)) do
                if cand ~= p then p2 = cand; break end
            end
            if p2 then
                local n2 = E.ultimo[clave(k_orig, e, p2)] or (E.escritorios(k_orig, e, p2)[1] or 0)
                E.ir(E.id(k_orig, e, p2, n2), m_orig)
            else
                E.ir(E.id(k_orig, e), m_orig)
            end
        end
        E.entorno[m_dest.name] = e
        E.ir(E.id(k_dest, e, p, n_ver), m_dest)
        E.recordar()
        if E.borde then E.borde() end
        E.exportar()
    end
    if cambiar_ent then AUNORI.animaciones.con_fundido(aplicar_vista) else aplicar_vista() end
    B.pildora("{lugar} → {pantalla}", { lugar = sigla(e, p), pantalla = m_dest.name })
    return true
end

-- Super + Shift + P (o aviso al conectar monitor):
-- pasa todos los grupos abiertos del entorno actual a la otra pantalla;
-- si la otra pantalla ya tenía ventanas abiertas, intercambia ambas pantallas.
function E.pasar_entorno(lado, k_orig_arg, k_dest_arg)
    local a = E.aqui()
    local k_orig = k_orig_arg ~= nil and tonumber(k_orig_arg) or (a and a.k)
    local m_orig = (k_orig ~= nil and AUNORI.pantallas.por_indice(k_orig)) or (a and a.m)
    if not m_orig or k_orig == nil then return false end
    local m_dest, k_dest
    if k_dest_arg ~= nil then
        k_dest = tonumber(k_dest_arg)
        m_dest = AUNORI.pantallas.por_indice(k_dest)
    else
        m_dest, k_dest = otra_o_avisar(m_orig, lado)
    end
    if not m_dest or k_dest == nil or k_dest == k_orig then return false end

    local e_orig = entorno_de(m_orig)
    local e_dest = entorno_de(m_dest)
    local d_orig = m_orig.active_workspace and E.leer(m_orig.active_workspace.id)
    local d_dest = m_dest.active_workspace and E.leer(m_dest.active_workspace.id)
    local p_orig_act = (d_orig and d_orig.k == k_orig and d_orig.e == e_orig and d_orig.p and d_orig.p ~= LIBRE) and d_orig.p or nil
    local p_dest_act = (d_dest and d_dest.k == k_dest and d_dest.e == e_dest and d_dest.p and d_dest.p ~= LIBRE) and d_dest.p or nil

    local grupos_orig = _grupos_propios(k_orig, e_orig)
    local grupos_dest = _grupos_propios(k_dest, e_dest)
    local hay_en_dest = _ventanas_en_entorno(k_dest, e_dest) > 0

    if #grupos_orig == 0 and not hay_en_dest then
        B.pildora("No hay grupos abiertos en este entorno para pasar")
        return false
    end

    local hacer = function()
        if hay_en_dest then
            -- Ambas pantallas tienen trabajo: fotografiamos ambas antes de mover (franjas k distintas no chocan)
            local fotos_orig, fotos_dest = {}, {}
            for _, p in ipairs(grupos_orig) do fotos_orig[#fotos_orig + 1] = _foto_grupo(k_orig, e_orig, p) end
            for _, p in ipairs(grupos_dest) do fotos_dest[#fotos_dest + 1] = _foto_grupo(k_dest, e_dest, p) end
            for _, p in ipairs(grupos_orig) do
                E.abiertos[clave(k_orig, e_orig, p)] = nil
                E.ultimo[clave(k_orig, e_orig, p)] = nil
            end
            for _, p in ipairs(grupos_dest) do
                E.abiertos[clave(k_dest, e_dest, p)] = nil
                E.ultimo[clave(k_dest, e_dest, p)] = nil
            end
            local mapa_orig_ver, mapa_dest_ver = {}, {}
            for _, f in ipairs(fotos_orig) do
                mapa_orig_ver[f.p] = _colocar_foto_grupo(f, k_dest, e_orig, m_dest, false)
            end
            for _, f in ipairs(fotos_dest) do
                mapa_dest_ver[f.p] = _colocar_foto_grupo(f, k_orig, e_dest, m_orig, false)
            end
            guardar_abiertos()
            E.entorno[m_orig.name] = e_dest
            E.entorno[m_dest.name] = e_orig
            if p_dest_act and mapa_dest_ver[p_dest_act] ~= nil then
                E.ir(E.id(k_orig, e_dest, p_dest_act, mapa_dest_ver[p_dest_act]), m_orig)
            elseif #grupos_dest > 0 then
                local p0 = grupos_dest[1]
                E.ir(E.id(k_orig, e_dest, p0, mapa_dest_ver[p0] or 0), m_orig)
            else
                E.ir(E.id(k_orig, e_dest), m_orig)
            end
            if p_orig_act and mapa_orig_ver[p_orig_act] ~= nil then
                E.ir(E.id(k_dest, e_orig, p_orig_act, mapa_orig_ver[p_orig_act]), m_dest)
            elseif #grupos_orig > 0 then
                local p0 = grupos_orig[1]
                E.ir(E.id(k_dest, e_orig, p0, mapa_orig_ver[p0] or 0), m_dest)
            else
                E.ir(E.id(k_dest, e_orig), m_dest)
            end
            B.pildora("Pantallas intercambiadas")
        else
            -- Destino vacío: traslada todo el entorno origen al destino y deja origen en Inicio
            local fotos_orig, nombres = {}, {}
            for _, p in ipairs(grupos_orig) do
                fotos_orig[#fotos_orig + 1] = _foto_grupo(k_orig, e_orig, p)
                nombres[#nombres + 1] = sigla(e_orig, p)
            end
            for _, p in ipairs(grupos_orig) do
                E.abiertos[clave(k_orig, e_orig, p)] = nil
                E.ultimo[clave(k_orig, e_orig, p)] = nil
            end
            local mapa_ver = {}
            for _, f in ipairs(fotos_orig) do
                mapa_ver[f.p] = _colocar_foto_grupo(f, k_dest, e_orig, m_dest, true)
            end
            guardar_abiertos()
            E.ir(E.id(k_orig, e_orig), m_orig)
            E.entorno[m_dest.name] = e_orig
            local p_ver = (p_orig_act and mapa_ver[p_orig_act] ~= nil) and p_orig_act or grupos_orig[1]
            if p_ver then
                E.ir(E.id(k_dest, e_orig, p_ver, mapa_ver[p_ver] or 0), m_dest)
            else
                E.ir(E.id(k_dest, e_orig), m_dest)
            end
            B.pildora("{lugar} → {pantalla}", { lugar = table.concat(nombres, ", "), pantalla = m_dest.name })
        end
        E.recordar()
        if E.borde then E.borde() end
        E.exportar()
    end
    AUNORI.animaciones.con_fundido(hacer)
    return true
end

-- Super + Ctrl + Shift + ←/→: mover una ventana a la otra pantalla.
-- Si la ventana está en un grupo (p. ej. CAS) y la otra pantalla está en Inicio,
-- la lleva a su mismo grupo en la otra pantalla en vez de perderla en Libre.
function E.ventana_otra_pantalla(lado)
    local w = E.ventana_aqui()
    local a = E.aqui()
    if not w or not a then return false end
    local m_dest, k_dest = otra_o_avisar(w.monitor or a.m, lado)
    if not m_dest or not m_dest.active_workspace then return false end
    local d_dest = E.leer(m_dest.active_workspace.id)
    if a.d and a.d.tipo == "grupo" and (not d_dest or d_dest.tipo == "inicio" or d_dest.tipo == "portada") then
        local e, p = a.d.e, a.d.p
        local hay = E.escritorios(k_dest, e, p)
        local n = E.ultimo[clave(k_dest, e, p)] or hay[1] or 1
        local dest_id = E.id(k_dest, e, p, n)
        E.abiertos[clave(k_dest, e, p)] = true
        guardar_abiertos()
        E.entorno[m_dest.name] = e
        E.asegurar(dest_id, m_dest)
        hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = dest_id, follow = true }))
        E.ir(dest_id, m_dest)
        E.recordar()
        if E.borde then E.borde() end
        E.exportar()
        return true
    end
    hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = m_dest.active_workspace.id, follow = true }))
    return true
end

-- Al conectar un monitor externo: si la laptop tiene trabajo abierto y la nueva pantalla está vacía,
-- ofrece pasarlo con un aviso discreto con botón de acción (sin ventana modal).
function E.ofrecer_traslado(mon_nuevo)
    local lista = AUNORI.pantallas.principal()
    if #lista < 2 then return false end
    local m0 = AUNORI.pantallas.por_indice(0)
    if not m0 then return false end
    local m_dest, k_dest
    if mon_nuevo and mon_nuevo.name and mon_nuevo.name ~= m0.name then
        k_dest = AUNORI.pantallas.indice(mon_nuevo.name)
        m_dest = AUNORI.pantallas.por_indice(k_dest)
    end
    if not m_dest or k_dest == 0 then
        m_dest, k_dest = lista[2], 1
    end
    if not m_dest or k_dest == 0 then return false end
    local e0 = entorno_de(m0)
    if _ventanas_en_entorno(0, e0) == 0 or _ventanas_en_entorno(k_dest, entorno_de(m_dest)) > 0 then
        return false
    end
    local gs = _grupos_propios(0, e0)
    local siglas_l = {}
    for _, p in ipairs(gs) do siglas_l[#siglas_l + 1] = sigla(e0, p) end
    local ent_nom = (E.nombres_entorno and E.nombres_entorno[e0]) or ("Entorno " .. e0)
    local detalle = #siglas_l > 0 and (ent_nom .. " (" .. table.concat(siglas_l, ", ") .. ")") or ent_nom
    B.shell("avisos", "ofrecerTraslado", detalle, m_dest.name, 0, k_dest)
    return true
end

-- Super + Ctrl + Q: cerrar el grupo donde estás (o Libre) con sus ventanas.
-- Con ventanas, pide pulsarlo otra vez en 4 s (está junto a Super + Q y no se deshace)
local pedido_cerrar = nil
function E.cerrar_aqui()
    local a = E.aqui()
    if not a or not a.d or a.d.tipo == "inicio" then return end
    local p = a.d.p
    local n = 0
    for _, ws in ipairs(hl.get_workspaces() or {}) do
        local d = E.leer(ws.id)
        if d and d.tipo ~= "inicio" and ((p == LIBRE and d.tipo == "libre" and not d.viejo) or (p ~= LIBRE and d.k == a.k and d.e == a.e and d.p == p)) then
            n = n + #(hl.get_workspace_windows(ws.id) or {})
        end
    end
    local clave_c = (p == LIBRE and "0:" .. FRANJA_LIBRE .. ":0" or (a.k .. ":" .. a.e .. ":" .. p))
    if n > 0 and not (pedido_cerrar and pedido_cerrar.c == clave_c and os.time() - pedido_cerrar.t <= 4) then
        pedido_cerrar = { c = clave_c, t = os.time() }
        if p == LIBRE then
            B.pildora_n(n, "¿Cerrar Libre y su ventana? Pulsa otra vez", "¿Cerrar Libre y sus {n} ventanas? Pulsa otra vez")
        else
            B.pildora_n(n, "¿Cerrar {nombre} y su ventana? Pulsa otra vez", "¿Cerrar {nombre} y sus {n} ventanas? Pulsa otra vez",
                        { nombre = sigla(a.e, p) })
        end
        return
    end
    pedido_cerrar = nil
    E.cerrar_grupo(a.e, p, a.k)
end

-- Super + Ctrl + Shift + Q: cerrar todas las ventanas y grupos de todos los entornos y pantallas,
-- dejando todo limpio en Inicio. Con ventanas abiertas, pide pulsarlo otra vez en 4 s.
local pedido_cerrar_todo = nil
function E.cerrar_todo(forzar)
    local wins = hl.get_windows() or {}
    local n = #wins
    local grupos_hay = 0
    for _ in pairs(E.abiertos or {}) do grupos_hay = grupos_hay + 1 end
    if n == 0 and grupos_hay == 0 then
        B.pildora("Todo limpio")
        for _, m in ipairs(hl.get_monitors() or {}) do
            E.ir(E.id(AUNORI.pantallas.indice(m.name), entorno_de(m)), m)
        end
        return false
    end
    if not forzar and n > 0 and not (pedido_cerrar_todo and os.time() - pedido_cerrar_todo <= 4) then
        pedido_cerrar_todo = os.time()
        B.pildora_n(n, "¿Cerrar todo (1 ventana)? Pulsa otra vez", "¿Cerrar todo ({n} ventanas)? Pulsa otra vez")
        return false
    end
    pedido_cerrar_todo = nil
    local addrs = {}
    for _, w in ipairs(wins) do
        if w.address then addrs[#addrs + 1] = w.address end
    end
    for _, addr in ipairs(addrs) do
        pcall(hl.dispatch, hl.dsp.window.close({ window = "address:" .. addr }))
    end
    E.abiertos = {}
    guardar_abiertos()
    local foco = pantalla()
    local foco_nom = foco and foco.name
    for _, m in ipairs(hl.get_monitors() or {}) do
        E.ir(E.id(AUNORI.pantallas.indice(m.name), entorno_de(m)), m)
    end
    if foco_nom then pcall(hl.dispatch, hl.dsp.focus({ monitor = foco_nom })) end
    B.shell("isla", "sonido", "workspace-clean")
    B.pildora("Todo limpio")
    E.exportar()
    return true
end

-- Inmersión (06 §6.2): dentro de un elemento, el borde toma su color; Hyprland lo anima (04)
local borde_puesto
local function borde()
    local a = E.aqui()
    local b = a and a.d and a.d.tipo == "grupo" and (E.bordes[a.e] or {})[a.d.p] or nil
    local c = (AUNORI.datos or {}).colores or {}
    local quiero = b or c.borde_activo
    if not quiero then return end
    local k = table.concat(quiero, " ")
    if k == borde_puesto then return end
    borde_puesto = k
    hl.config({ general = { col = { active_border = { colors = quiero,
        angle = ((AUNORI.datos or {}).ventanas or {}).angulo_borde or 45 } } } })
end
E.borde = function() borde_puesto = nil; borde() end

-- Cada pantalla tiene su entorno: cambiarlo en una no toca las demás, así se juega en una
-- mientras en la otra sigue el trabajo a la vista. El motor
-- lee «el entorno» de la pantalla con el foco: se anota al cambiarlo y al pasar de pantalla
local anotado
function E.recordar()
    local a = E.aqui()
    if not a or a.e == anotado then return end
    anotado = a.e
    B.escribir(B.rutas.estado .. "/aunori/entorno", tostring(a.e) .. "\n")   -- el último usado (06 §6.1)
end

-- Cambiar de entorno en la pantalla del foco: fundido cruzado (04 §4.1)
function E.entorno_cambiar(e)
    local a = E.aqui()
    if not a or e == a.e or type(e) ~= "number" or e < 1 then return end
    AUNORI.animaciones.con_fundido(function()
        E.entorno[a.m.name] = e
        E.ir(E.id(a.k, e))
        E.recordar()
    end)
end

-- Ir a una ventana aunque esté en otro entorno (05 §3 «Ir a la ventana»): fundido si cambia el entorno
function E.ir_a_ventana(direccion)
    local w
    for _, x in ipairs(hl.get_windows() or {}) do if x.address == direccion then w = x end end
    if not w then return false end
    local d = w.workspace and E.leer(w.workspace.id)
    local a = E.aqui()
    local enfocar = function()
        hl.dispatch(hl.dsp.focus({ window = "address:" .. w.address }))
    end
    -- la ventana está en la pantalla d.k: esa pasa a su entorno, si hace falta
    local m = d and d.tipo ~= "libre" and AUNORI.pantallas.por_indice(d.k)
    if m and E.entorno[m.name] ~= d.e then
        AUNORI.animaciones.con_fundido(function() E.entorno[m.name] = d.e; enfocar(); E.recordar() end)
    else
        enfocar()
    end
    return true
end
function E.ir_a_app(clase)
    clase = tostring(clase):lower()
    for _, w in ipairs(hl.get_windows({ mapped = true }) or {}) do
        local c = (w.class or ""):lower()
        if c == clase or c:find(clase, 1, true) or clase:find(c, 1, true) and #c > 2 then
            return E.ir_a_ventana(w.address)
        end
    end
    return false
end

-- El escritorio especial (Super + M): se asoma encima de donde estés y se va con la misma tecla. Vacío no se abre:
-- sería oscurecer la pantalla sin motivo. Super + Shift + M le lleva la ventana, y desde él la regresa.
local ESPECIAL = "special:aunori"
local function el_especial()     -- cuántas ventanas tiene y la pantalla que lo muestra (nil si está escondido)
    local n, en = 0, nil
    for _, w in ipairs(hl.get_windows() or {}) do
        if w.workspace and w.workspace.name == ESPECIAL then n = n + 1 end
    end
    for _, m in ipairs(hl.get_monitors() or {}) do
        if m.active_special_workspace and m.active_special_workspace.name == ESPECIAL then en = m end
    end
    return n, en
end

function E.especial()
    local n, en = el_especial()
    if n == 0 and not en then B.pildora("El escritorio especial está vacío: Super + Shift + M le lleva una ventana"); return end
    hl.dispatch(hl.dsp.workspace.toggle_special("aunori"))
end

function E.al_especial()
    local w = E.ventana_aqui()
    if not w then B.pildora("Aquí no hay ninguna ventana"); return end
    if w.workspace and w.workspace.name == ESPECIAL then      -- desde ahí, de vuelta a donde estás
        local a = E.aqui()
        if not a or not a.id then return end
        hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = a.id, follow = true }))
        if select(2, el_especial()) then hl.dispatch(hl.dsp.workspace.toggle_special("aunori")) end   -- con más ventanas seguiría encima
        return
    end
    hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = ESPECIAL, follow = false }))
    B.pildora("En el escritorio especial: Super + M la muestra y la esconde")
end

-- ── Red de seguridad y orden ─────────────────────────────────────────────────────────

-- Inicio nunca tiene ventanas (06 §4.6): lo que caiga ahí o fuera del mapa va a Libre y la vista lo sigue
local function rescatar(w)
    if not w or not w.address or not w.workspace then return end
    local ws = w.workspace
    if ws.special or (ws.name or ""):sub(1, 8) == "special:" then return end
    local d = E.leer(ws.id)
    if d and d.tipo == "portada" then   -- el Inicio de un elemento tampoco: al escritorio de su grupo
        local hay = E.escritorios(d.k, d.e, d.p)
        local u = E.ultimo[clave(d.k, d.e, d.p)]
        local n = hay[1] or 1
        for _, x in ipairs(hay) do if x == u then n = u end end
        local id = E.id(d.k, d.e, d.p, n)
        E.asegurar(id)
        hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = id, follow = true }))
        return
    end
    if d and d.tipo ~= "inicio" then return end
    local m = w.monitor or pantalla()
    if not m then return end
    -- al Libre de esta pantalla; si otra lo está mostrando, la ventana nueva no se lo lleva (E.libre)
    local id = E.libre(m)
    E.asegurar(id, m)
    -- sin seguirla: Libre puede estar en otra pantalla; E.ir lo trae a esta
    hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = id, follow = false }))
    E.ir(id, m)
    if not d then B.anotar("ventana fuera del mapa (escritorio " .. tostring(ws.id) .. ") → " .. id) end
end

-- Todas las ventanas fuera del mapa a Libre de su pantalla, sin mover la vista (al cargar en caliente)
function E.ordenar()
    local nuevos, siguiente = {}, nil
    local ventanas = hl.get_windows() or {}
    table.sort(ventanas, function(x, y) return (x.workspace and x.workspace.id or 0) < (y.workspace and y.workspace.id or 0) end)
    for _, w in ipairs(ventanas) do
        local ws = w.workspace
        if ws and not ws.special and (ws.name or ""):sub(1, 8) ~= "special:" then
            local d = E.leer(ws.id)
            if d and d.tipo == "portada" then
                local id = E.id(d.k, d.e, d.p, 1)
                E.asegurar(id)
                hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = id, follow = false }))
            elseif d and d.viejo then   -- un Libre de un formato anterior (de entorno o de pantalla) → el común,
                if not nuevos[ws.id] then   -- en escritorios nuevos al final: no se encima con lo que ya había
                    local hay = E.escritorios(0, 0, LIBRE)
                    siguiente = math.max(siguiente or 1, (hay[#hay] or 0) + 1)
                    nuevos[ws.id] = math.min(siguiente, MAX)
                    siguiente = siguiente + 1
                end
                local id = E.id(0, 0, LIBRE, nuevos[ws.id])
                E.asegurar(id, w.monitor or AUNORI.pantallas.por_indice(0))
                hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = id, follow = false }))
            elseif not d or d.tipo == "inicio" then
                local m = w.monitor or pantalla()
                if m then
                    local k, e = AUNORI.pantallas.indice(m.name), entorno_de(m)
                    local id = E.id(k, e, LIBRE, 1)
                    E.asegurar(id, m)
                    hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = id, follow = false }))
                end
            end
        end
    end
    -- la pantalla que mostraba un Libre viejo pasa a mostrar el nuevo (no a su Inicio)
    local foco = pantalla()
    for _, m in ipairs(hl.get_monitors() or {}) do
        local viejo = m.active_workspace and m.active_workspace.id
        if viejo and nuevos[viejo] then
            hl.dispatch(hl.dsp.focus({ monitor = m.name }))
            hl.dispatch(hl.dsp.focus({ workspace = E.id(0, 0, LIBRE, nuevos[viejo]), on_current_monitor = true }))
        end
    end
    if foco and next(nuevos) then hl.dispatch(hl.dsp.focus({ monitor = foco.name })) end
end

-- Renumerar: los escritorios de cada grupo quedan 1, 2, 3… sin huecos (06 §4.4)
local function compactar()
    local por_grupo = {}
    for _, ws in ipairs(hl.get_workspaces() or {}) do
        local d = E.leer(ws.id)
        if d and (d.tipo == "grupo" or d.tipo == "libre") then
            local g = clave(d.k, d.e, d.p)
            por_grupo[g] = por_grupo[g] or { d = d, ns = {} }
            table.insert(por_grupo[g].ns, d.n)
        end
    end
    -- la memoria de una pantalla que apunta a un Libre que ya no existe se olvida antes de renumerar:
    -- si no, apuntaría al que ocupe su número
    local libres = {}
    for _, n in ipairs((por_grupo[clave(0, 0, LIBRE)] or { ns = {} }).ns) do libres[n] = true end
    for nombre, n in pairs(E.libre_de) do
        if not libres[n] then E.libre_de[nombre] = nil end
    end
    local foco = pantalla()
    local foco_nombre = foco and foco.name
    local cambio_foco = false
    for g_clave, g in pairs(por_grupo) do
        table.sort(g.ns)
        for i, n in ipairs(g.ns) do
            if n ~= i then
                local de, a_id = E.id(g.d.k, g.d.e, g.d.p, n), E.id(g.d.k, g.d.e, g.d.p, i)
                local m_dest = (g.d.p ~= LIBRE) and AUNORI.pantallas.por_indice(g.d.k) or nil
                local viendo = {}
                for _, m in ipairs(hl.get_monitors() or {}) do
                    if m.active_workspace and m.active_workspace.id == de then
                        viendo[#viendo + 1] = m
                    end
                end
                E.asegurar(a_id, m_dest or viendo[1])
                for _, w in ipairs(hl.get_workspace_windows(de) or {}) do
                    hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = a_id, follow = false }))
                end
                if E.ultimo[g_clave] == n then E.ultimo[g_clave] = i end
                if g.d.p == LIBRE then
                    for nombre, x in pairs(E.libre_de) do
                        if x == n then E.libre_de[nombre] = i end
                    end
                end
                for _, m in ipairs(viendo) do
                    E.ir(a_id, m)
                    cambio_foco = true
                end
            end
        end
    end
    if cambio_foco and foco_nombre then
        hl.dispatch(hl.dsp.focus({ monitor = foco_nombre }))
    end
end

-- Un grupo que se queda sin ventanas vuelve a su Inicio: el del elemento o, en Libre, el del entorno
local function grupo_vacio()
    local foco = pantalla()
    local foco_nombre = foco and foco.name
    local cambio_foco = false
    for _, m in ipairs(hl.get_monitors() or {}) do
        local id = m.active_workspace and m.active_workspace.id
        local d = E.leer(id)
        if d and d.tipo ~= "inicio" and d.tipo ~= "portada" then
            local gk = d.tipo == "libre" and 0 or d.k
            local ge = d.tipo == "libre" and 0 or d.e
            local hay_ventanas = false
            for _, n in ipairs(E.escritorios(gk, ge, d.p)) do
                if #(hl.get_workspace_windows(E.id(gk, ge, d.p, n)) or {}) > 0 then
                    hay_ventanas = true
                    break
                end
            end
            if not hay_ventanas then
                local k, e = AUNORI.pantallas.indice(m.name), entorno_de(m)
                local abierto = E.abiertos[clave(gk, ge, d.p)]
                local destino = (d.p == LIBRE or not abierto) and E.id(k, e) or E.id(k, e, d.p, 0)
                E.ir(destino, m)
                cambio_foco = true
            end
        end
    end
    if cambio_foco and foco_nombre then
        hl.dispatch(hl.dsp.focus({ monitor = foco_nombre }))
    end
end

-- Cada pantalla en su lugar del mapa (al arrancar y al conectar o quitar una): con fundido
function E.colocar(fundido)
    local hacer = function()
        local lista = AUNORI.pantallas.principal()
        for i = #lista, 1, -1 do                         -- la principal al final: queda con el foco
            local m = lista[i]
            local k = i - 1
            local d = E.leer(m.active_workspace and m.active_workspace.id)
            if not d or d.viejo or (d.k ~= k and d.tipo ~= "libre") then
                local id = E.id(k, entorno_de(m))
                E.asegurar(id, m)
                hl.dispatch(hl.dsp.focus({ monitor = m.name }))
                hl.dispatch(hl.dsp.focus({ workspace = id }))
            end
        end
    end
    if fundido then AUNORI.animaciones.con_fundido(hacer) else hacer() end
end

-- ── Estado para el shell (barra, barra lateral): $XDG_RUNTIME_DIR/aunori/escritorios.json ──

local pendiente = false
function E.exportar()   -- agrupado: varias llamadas seguidas escriben una sola vez
    if pendiente then return end
    pendiente = true
    hl.timer(function() pendiente = false; pcall(E.escribir_estado) end, { timeout = 50, type = "oneshot" })
end

function E.escribir_estado()
    local salida = { version = 1, pantallas = {} }
    for k, m in ipairs(AUNORI.pantallas.principal()) do
        local e = entorno_de(m)
        local d = E.leer(m.active_workspace and m.active_workspace.id)
        local grupos = {}
        local hay_libre = false
        for _, p in ipairs(E.grupos(k - 1, e)) do
            if p == LIBRE then hay_libre = true end
            local ns = E.escritorios(k - 1, e, p)
            local apps = {}   -- por escritorio, las clases de sus ventanas (sin repetir, hasta 3): sus íconos en la barra
            for i, n in ipairs(ns) do
                local vistas, l = {}, {}
                for _, w in ipairs(hl.get_workspace_windows(E.id(k - 1, e, p, n)) or {}) do
                    local c = w.class or ""
                    if c ~= "" and not vistas[c] and #l < 3 then vistas[c] = true; l[#l + 1] = c end
                end
                apps[i] = l
            end
            if p ~= LIBRE then table.insert(ns, 1, 0); table.insert(apps, 1, {}) end   -- su Inicio, primero
            grupos[#grupos + 1] = { posicion = p, sigla = p == LIBRE and "libre" or sigla(e, p),
                                    escritorios = ns, apps = apps }
        end
        -- Libre siempre está en la barra, aunque no tenga ventanas: al pulsarlo se crea su 1
        if not hay_libre then
            grupos[#grupos + 1] = { posicion = LIBRE, sigla = "libre", escritorios = {}, apps = {} }
        end
        salida.pantallas[#salida.pantallas + 1] = {
            nombre = m.name, indice = k - 1, entorno = e, foco = m.focused == true,
            -- el Inicio de un elemento es un lugar de su grupo, el escritorio 0
            lugar = d and { tipo = d.tipo == "portada" and "grupo" or d.tipo, posicion = d.p, escritorio = d.n } or { tipo = "fuera" },
            grupos = grupos,
        }
    end
    B.escribir(B.rutas.runtime .. "/aunori/escritorios.json", B.json(salida) .. "\n")
end

-- ── Eventos ──────────────────────────────────────────────────────────────────────────

local function despues(f)   -- fuera del evento: Hyprland termina de crear o quitar primero
    hl.timer(function() pcall(f) end, { timeout = 1, type = "oneshot" })
end

-- Toda ventana nace en el mosaico: lo que pida pantalla completa en su primer segundo y
-- medio (navegadores que recuerdan su estado, apps que arrancan así) se queda en el mosaico; se niega
-- en el mismo evento, sin animación. Después, Super + F y los videos la piden como siempre
local nuevas = {}
local QUIEREN_PANTALLA = { "^steam_app_", "^gamescope", "^mpv$", "^vlc$", "%.exe$", "^org%.kde%.haruna$", "^celluloid", "^io%.github%.celluloid" }
local function quiere_pantalla(w)
    local c = tostring(w.class or ""):lower()
    if w.content_type == "game" or w.content_type == "video" then return true end
    for _, p in ipairs(QUIEREN_PANTALLA) do if c:find(p) then return true end end
    return false
end
local function al_mosaico(w)
    if w and w.address and nuevas[w.address] and (w.fullscreen or 0) ~= 0 and not w.floating and not quiere_pantalla(w) then
        pcall(hl.dispatch, hl.dsp.window.fullscreen({ mode = (w.fullscreen == 1) and "maximized" or "fullscreen",
                                                      action = "unset", window = "address:" .. w.address }))
    end
end
on("window.open_early", function(w)
    if not (w and w.address) then return end
    local a = w.address
    nuevas[a] = true
    hl.timer(function() nuevas[a] = nil end, { timeout = 1500, type = "oneshot" })
end)
-- Los juegos se juegan a pantalla completa y siempre viven en el grupo Steam del entorno Juegos:
-- aunque se lancen desde cualquier otro lugar (o te pases a Libre mientras cargan), se acomodan
-- en su escritorio sin invadir el resto de entornos. Super + F los devuelve al mosaico.
local JUEGOS = { "^steam_app_%d", "^gamescope", "^heroic.*game", "^lutris%-game", "%.x86_64$", "%.x86$" }   -- .x86_64: juegos nativos (Unity)
local NO_JUEGO_EXE = {
    ["explorer.exe"] = true, ["winecfg.exe"] = true, ["wineboot.exe"] = true, ["services.exe"] = true,
    ["winedevice.exe"] = true, ["plugplay.exe"] = true, ["svchost.exe"] = true, ["rpcss.exe"] = true,
    ["tabtip.exe"] = true, ["conhost.exe"] = true, ["epicgameslauncher.exe"] = true,
    ["epicwebhelper.exe"] = true, ["crashreportclient.exe"] = true, ["steam.exe"] = true,
    ["steamwebhelper.exe"] = true, ["eac_launcher.exe"] = true, ["easyanticheat_eos_setup.exe"] = true,
}
-- Detecta de qué tienda salió un juego mirando su clase y /proc/<pid>/cmdline:
-- Epic (-eglv2 / -EpicPortal / com.epicgames) -> "epic", Heroic -> "heroic", Lutris -> "lutris", Steam -> "steam".
local function leer_cmdline(pid)
    if not pid or pid <= 0 then return "" end
    local f = io.open("/proc/" .. tostring(math.floor(pid)) .. "/cmdline", "rb")
    if not f then return "" end
    local s = f:read("*a") or ""
    f:close()
    return s:gsub("%z", " "):lower()
end

local function tienda_de_juego(w)
    if not w then return nil end
    if w._tienda then return tostring(w._tienda):lower() end
    local c = tostring(w.class or ""):lower()
    if c:find("^steam_app_%d") then return "steam" end
    if c:find("^heroic") then return "heroic" end
    if c:find("^lutris") then return "lutris" end
    local cmd = leer_cmdline(w.pid)
    if cmd ~= "" then
        if cmd:find("eglv2", 1, true) or cmd:find("epicportal", 1, true) or cmd:find("epicapp=", 1, true)
           or cmd:find("com.epicgames", 1, true) or cmd:find("epicgames", 1, true) then
            return "epic"
        end
        if cmd:find("heroic", 1, true) then return "heroic" end
        if cmd:find("lutris", 1, true) then return "lutris" end
        if cmd:find("steamapps", 1, true) or cmd:find("steam_app", 1, true) then return "steam" end
    end
    return nil
end
E.tienda_de_juego = tienda_de_juego

local function es_juego(w)
    if not w then return false end
    local c = tostring(w.class or ""):lower()
    if NO_JUEGO_EXE[c] then return false end
    if w.content_type == "game" then return true end
    for _, p in ipairs(JUEGOS) do if c:find(p) then return true end end
    -- un .exe solo es juego si se sabe de qué tienda salió (Steam, Epic, Heroic, Lutris): así los
    -- instaladores y las apps de Windows con Wine no se mandan a Juegos ni se ponen en pantalla completa
    if c:sub(-4) == ".exe" then return tienda_de_juego(w) ~= nil end
    return false
end
E.es_juego = es_juego

-- Destino para cualquier juego: el grupo de su tienda en Juegos (Epic -> EPI, Steam -> STM, Heroic, Lutris)
-- en la pantalla donde estás (sin tienda detectada: Steam o el primer grupo de Juegos).
function E.destino_juego(k_preferido, tienda_nombre)
    local e_juegos
    for _, e in ipairs(E.lista or {}) do
        if (E.plantillas or {})[e] == "juegos" then e_juegos = e; break end
    end
    if not e_juegos then
        for _, e in ipairs(E.lista or {}) do
            local nom = tostring((E.nombres_entorno or {})[e] or ""):lower()
            if nom == "juegos" or nom == "games" then e_juegos = e; break end
        end
    end
    if not e_juegos then return nil end

    local buscada = tienda_nombre and tostring(tienda_nombre):lower() or nil
    local p_tienda, p_steam, p_primero
    local nombres = (E.nombres_grupo or {})[e_juegos] or {}
    local siglas = (E.siglas or {})[e_juegos] or {}
    local ps = {}
    for p in pairs(siglas) do ps[#ps + 1] = p end
    table.sort(ps)
    for _, p in ipairs(ps) do
        if not p_primero then p_primero = p end
        local nom = tostring(nombres[p] or ""):lower()
        local sig = tostring(siglas[p] or ""):upper()
        if buscada and not p_tienda then
            if nom:find(buscada, 1, true)
               or (buscada == "epic" and sig == "EPI")
               or (buscada == "steam" and sig == "STM")
               or (buscada == "heroic" and sig == "HER")
               or (buscada == "lutris" and sig == "LUT") then
                p_tienda = p
            end
        end
        if not p_steam and (nom:find("steam", 1, true) or sig == "STM") then p_steam = p end
    end
    local p_dest = p_tienda or p_steam or p_primero
    if not p_dest then return nil end

    -- Pantalla: 1) la que se pida explícitamente o la del foco actual (si muestra Juegos o donde estás),
    -- 2) si no, otra pantalla que esté mostrando Juegos, 3) si no, la principal (0).
    local a = E.aqui()
    local k_dest = k_preferido
    if not k_dest and a and a.e == e_juegos then k_dest = a.k end
    if not k_dest then
        for _, m in ipairs(hl.get_monitors() or {}) do
            if E.entorno[m.name] == e_juegos then k_dest = AUNORI.pantallas.indice(m.name); break end
        end
    end
    if not k_dest and a then k_dest = a.k end
    k_dest = k_dest or 0

    -- Escritorio dentro del grupo de la tienda: el primer hueco sin otras ventanas
    local n_dest = 1
    for n = 1, MAX do
        local ws_id = E.id(k_dest, e_juegos, p_dest, n)
        local ws_wins = hl.get_workspace_windows(ws_id) or {}
        if #ws_wins == 0 then n_dest = n; break end
        n_dest = math.min(n + 1, MAX)
    end
    return { k = k_dest, e = e_juegos, p = p_dest, n = n_dest, id = E.id(k_dest, e_juegos, p_dest, n_dest) }
end

local function ubicar_juego(w)
    if not (w and w.address and es_juego(w)) then return false end
    local d = E.leer(w.workspace and w.workspace.id)
    local tienda = tienda_de_juego(w)
    local dest = E.destino_juego(nil, tienda)
    if not dest then return false end
    -- Si ya nació en el grupo de su tienda (o en cualquier grupo de Juegos cuando no se identificó tienda), se queda ahí
    if d and d.tipo == "grupo" and d.e == dest.e and (d.p == dest.p or tienda == nil) then return false end
    E.abiertos[clave(dest.k, dest.e, dest.p)] = true
    guardar_abiertos()
    local mon_dest = AUNORI.pantallas.por_indice(dest.k)
    E.asegurar(dest.id, mon_dest)
    local a = E.aqui()
    local seguir = a ~= nil and a.e == dest.e and a.k == dest.k
    pcall(hl.dispatch, hl.dsp.window.move({ window = "address:" .. w.address, workspace = dest.id, follow = seguir }))
    if seguir and mon_dest then
        E.entorno[mon_dest.name] = dest.e; E.recordar()
    end
    E.exportar()
    return true
end
E.ubicar_juego = ubicar_juego

-- Apps de una sola instancia (navegadores como Zen/Firefox/Chromium) abren ventanas nuevas desde su
-- proceso ya vivo en otra pantalla: si recién se pidió abrirla aquí, la traemos al escritorio pedido.
local function ubicar_lanzamiento(w)
    local p = E.lanzamiento_pendiente
    if not (p and w and w.address) then return false end
    if os.time() - (p.t or 0) > (p.callado and 15 or 5) then E.lanzamiento_pendiente = nil; return false end
    local c = tostring(w.class or ""):lower()
    if c == "" or not p.clase or (c ~= p.clase and not c:find(p.clase, 1, true) and not p.clase:find(c, 1, true)) then
        return false
    end
    E.lanzamiento_pendiente = nil
    if p.callado then                                -- algunas abren dos (Zen y su «Little Zen»): la regla sigue un momento
        local vez = E.vez_destino
        hl.timer(function() if E.vez_destino == vez then E.sin_destino() end end, { timeout = 2500, type = "oneshot" })
    end
    if w.workspace and w.workspace.id == p.id then return p.callado == true end
    local mon = p.mon and (function() for _, m in ipairs(hl.get_monitors() or {}) do if m.name == p.mon then return m end end end)() or nil
    E.asegurar(p.id, mon)
    local a = E.aqui()
    local seguir = not p.callado and a ~= nil and a.m and a.m.name == p.mon
    pcall(hl.dispatch, hl.dsp.window.move({ window = "address:" .. w.address, workspace = p.id, follow = seguir }))
    E.exportar()
    return true
end

-- Abrir una app en otro lugar sin ir a él ni soltar el foco (13 §5.6): destino es "libre" o { e =, p = }.
-- Un navegador que ya corre crea la ventana desde su propio proceso, así que la regla de exec_cmd no la
-- alcanza: hace falta una regla por clase, encendida solo mientras llega la ventana. Las reglas de Hyprland no
-- se quitan ni se reemplazan: se guarda una por app y lugar, y se vuelve a encender esa.
local reglas_destino, regla_destino = {}, nil
function E.sin_destino()
    if regla_destino then pcall(function() regla_destino:set_enabled(false) end); regla_destino = nil end
end
function E.abrir_en(cmd, clase, destino)
    if not cmd or cmd == "" then return end
    local a = E.aqui()
    local m = a and a.m or pantalla()
    local id
    if destino == "libre" then
        id = E.libre(m)
    elseif type(destino) == "table" and destino.e and destino.p then
        local k = a and a.k or 0
        local hay = E.escritorios(k, destino.e, destino.p)
        local n = E.ultimo[clave(k, destino.e, destino.p)]
        if not n or n < 1 then n = hay[1] or 1 end
        id = E.id(k, destino.e, destino.p, n)
        E.abiertos[clave(k, destino.e, destino.p)] = true
        guardar_abiertos()
    end
    if not id then return end
    E.asegurar(id, m)
    local ws = tostring(id) .. " silent"
    clase = tostring(clase or ""):lower()
    if clase ~= "" then
        E.sin_destino()                              -- la de antes, si aún esperaba: que no se quede encendida
        local patron = "(?i)^" .. clase:gsub("[%^%$%(%)%%%.%[%]%*%+%-%?{}|\\]", "\\%0") .. "$"
        local cual = clase .. " " .. ws
        if not reglas_destino[cual] then
            local ok, r = pcall(hl.window_rule, { name = "aunori-destino " .. cual, match = { class = patron }, workspace = ws, no_initial_focus = true, enabled = true })
            if ok then reglas_destino[cual] = r else B.anotar("regla aunori-destino: " .. tostring(r)) end
        end
        regla_destino = reglas_destino[cual]
        if regla_destino then pcall(function() regla_destino:set_enabled(true) end) end
        E.vez_destino = (E.vez_destino or 0) + 1
        E.lanzamiento_pendiente = { id = id, mon = m and m.name or nil, clase = clase, t = os.time(), callado = true }
        local mio = E.lanzamiento_pendiente
        hl.timer(function()                          -- nunca llegó: que no se lleve otra ventana de esa app
            if E.lanzamiento_pendiente == mio then E.lanzamiento_pendiente = nil; E.sin_destino() end
        end, { timeout = 15000, type = "oneshot" })
    end
    hl.exec_cmd(cmd, { workspace = ws })
end

local function a_pantalla_completa(w)
    if not (w and w.address and not w.floating and es_juego(w)) then return end   -- diálogos y avisos flotantes, no
    local a = w.address
    hl.timer(function()   -- ya en su grupo y con su tamaño: entonces pantalla completa
        for _, v in ipairs(hl.get_windows() or {}) do
            if v.address == a and not v.floating and (v.fullscreen or 0) ~= 2 then
                pcall(hl.dispatch, hl.dsp.window.fullscreen({ mode = "fullscreen", action = "set", window = "address:" .. a }))
            end
        end
    end, { timeout = 400, type = "oneshot" })
end
on("window.fullscreen", function(w) al_mosaico(w) end)
on("window.open", function(w)
    al_mosaico(w)
    local movido = ubicar_juego(w) or ubicar_lanzamiento(w)
    a_pantalla_completa(w)
    despues(function() if not movido then rescatar(w) end; E.exportar() end)
end)
on("window.move_to_workspace", function(w) despues(function() rescatar(w); E.exportar() end) end)
on("window.destroy", function() despues(function() grupo_vacio(); compactar(); E.exportar() end) end)
on("workspace.removed", function() despues(function() compactar(); E.exportar() end) end)
on("workspace.active", function()
    local a = E.aqui()
    if a and a.d and a.d.tipo ~= "inicio" then E.ultimo[clave(a.k, a.e, a.d.p)] = a.d.n end
    if a and a.d and a.d.tipo == "libre" and not a.d.viejo then E.libre_de[a.m.name] = a.d.n end
    if a and not a.d and not (a.m.active_special_workspace) then
        B.anotar("escritorio fuera del mapa: " .. tostring(a.id) .. " → Inicio")
        despues(function() E.ir(E.id(a.k, a.e)) end)
    end
    borde()
    E.exportar()
end)
on("monitor.focused", function() despues(function() E.recordar(); borde(); E.exportar() end) end)
on("monitor.added", function(mon)
    despues(function()
        E.colocar(true)
        E.exportar()
        hl.timer(function() pcall(E.ofrecer_traslado, mon) end, { timeout = 700, type = "oneshot" })
    end)
end)
-- Al desconectar una pantalla: sus escritorios quedan en la que sigue, pero con el número de
-- la pantalla que ya no está y la barra no los muestra. Cada ventana pasa a la principal, a su mismo
-- entorno y grupo (Libre, una materia, un proyecto), en escritorios nuevos al final de ese grupo
function E.recoger(n)   -- n: cuántas pantallas quedan (para probar sin desconectar nada)
    local n_pant = n or #AUNORI.pantallas.principal()
    local huerfanos = {}
    for _, ws in ipairs(hl.get_workspaces() or {}) do
        local d = E.leer(ws.id)
        if d and d.k >= n_pant and d.tipo ~= "inicio" and #(hl.get_workspace_windows(ws.id) or {}) > 0 then
            huerfanos[#huerfanos + 1] = { id = ws.id, d = d }
        end
    end
    table.sort(huerfanos, function(a, b) return a.id < b.id end)
    local siguiente = {}   -- grupo de destino → siguiente número libre
    for _, h in ipairs(huerfanos) do
        local d = h.d
        local g = clave(0, d.e, d.p)
        if not siguiente[g] then
            local hay = E.escritorios(0, d.e, d.p)
            siguiente[g] = (hay[#hay] or 0) + 1
        end
        local n = math.min(siguiente[g], MAX)
        siguiente[g] = siguiente[g] + 1
        local destino = E.id(0, d.e, d.p, n)
        E.asegurar(destino, AUNORI.pantallas.por_indice(0))
        for _, w in ipairs(hl.get_workspace_windows(h.id) or {}) do
            hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = destino, follow = false }))
        end
        if d.tipo == "grupo" then E.abiertos[clave(0, d.e, d.p)] = true end
        B.anotar("pantalla desconectada: escritorio " .. h.id .. " → " .. destino)
    end
    -- los grupos abiertos de esa pantalla siguen abiertos en la principal
    local migrar = {}
    for g in pairs(E.abiertos) do
        local gk, ge, gp = g:match("^(%-?%d+):(%-?%d+):(%-?%d+)$")
        if tonumber(gk) and tonumber(gk) >= n_pant then
            migrar[#migrar + 1] = { g = g, nuevo = "0:" .. ge .. ":" .. gp }
        end
    end
    for _, x in ipairs(migrar) do
        E.abiertos[x.g] = nil
        E.abiertos[x.nuevo] = true
    end
    guardar_abiertos()
end

on("monitor.removed", function() despues(function() pcall(E.recoger); E.colocar(true); E.exportar() end) end)
on("hyprland.start", function() E.colocar(false); E.exportar() end)

if antes then
    E.entorno, E.previo, E._ultimo = antes.entorno or {}, antes.previo or {}, antes._ultimo or {}
    E.ultimo = antes.ultimo or {}   -- el último escritorio de cada grupo: al volver a uno, vuelve ahí
    E.libre_de = antes.libre_de or {}
    for k in pairs(antes) do rawset(antes, k, nil) end
    setmetatable(antes, { __index = E, __newindex = E })   -- 07 guarda la tabla anterior: ahora apunta a esta
end
AUNORI.escritorios = E

-- Cargada en una sesión ya abierta (enlace nuevo o recarga): ordenar lo que haya y colocar las pantallas
E.aplicar()
if #(hl.get_monitors() or {}) > 0 then
    despues(function() E.ordenar(); E.colocar(false); E.exportar() end)
end
