-- SPDX-License-Identifier: GPL-3.0-or-later
-- Base: rutas, datos generados por el motor, escritura atómica, JSON y diario.
local B = {}

function B.q(s) return "'" .. tostring(s):gsub("'", "'\\''") .. "'" end

local home = os.getenv("HOME") or ""
local function xdg(var, respaldo)
    local v = os.getenv(var)
    if v and v:sub(1, 1) == "/" then return v end
    return home .. "/" .. respaldo
end
B.rutas = {
    config = xdg("XDG_CONFIG_HOME", ".config"),
    cache = xdg("XDG_CACHE_HOME", ".cache"),
    estado = xdg("XDG_STATE_HOME", ".local/state"),
    runtime = os.getenv("XDG_RUNTIME_DIR") or "/tmp",
}

function B.existe(ruta)
    local f = io.open(ruta, "r")
    if f then f:close() return true end
    return false
end

function B.leer(ruta)
    local f = io.open(ruta, "r")
    if not f then return nil end
    local t = f:read("a")
    f:close()
    return t
end

-- Un archivo de datos en Lua (sin código): se carga con un entorno vacío.
function B.leer_datos(ruta)
    local texto = B.leer(ruta)
    if not texto then return nil end
    local trozo = load(texto, "@" .. ruta, "t", {})
    if not trozo then return nil end
    local ok, t = pcall(trozo)
    if ok and type(t) == "table" then return t end
    return nil
end

local carpetas = {}
local function asegurar_dir(dir)
    if dir and dir ~= "" and not carpetas[dir] then
        os.execute("mkdir -p " .. B.q(dir))
        carpetas[dir] = true
    end
end

function B.escribir(ruta, texto)
    asegurar_dir(ruta:match("(.*)/"))
    local tmp = ruta .. ".tmp"
    local f = io.open(tmp, "w")
    if not f then return false end
    f:write(texto)
    f:close()
    return os.rename(tmp, ruta)
end

local MAX_LOG = 1024 * 1024   -- ~1 MB
function B.anotar(texto)
    local dir = B.rutas.estado .. "/aunori"
    local ruta = dir .. "/hypr.log"
    asegurar_dir(dir)
    local f = io.open(ruta, "a")
    if not f then
        carpetas[dir] = nil
        asegurar_dir(dir)
        f = io.open(ruta, "a")
    end
    if not f then return end
    local tam = f:seek("end")
    if tam and tam >= MAX_LOG then
        f:close()
        os.rename(ruta, ruta .. ".1")
        f = io.open(ruta, "a")
        if not f then return end
    end
    f:write(os.date("%Y-%m-%dT%H:%M:%S ") .. texto .. "\n")
    f:close()
end

-- JSON mínimo para exportar (atajos.json, estado): tablas, cadenas, números y booleanos.
local function esc(s)
    return '"' .. s:gsub('[%c"\\]', function(c)
        local m = { ['"'] = '\\"', ["\\"] = "\\\\", ["\n"] = "\\n", ["\t"] = "\\t" }
        return m[c] or string.format("\\u%04x", c:byte())
    end) .. '"'
end
function B.json(v)
    local t = type(v)
    if t == "string" then return esc(v) end
    if t == "number" or t == "boolean" then return tostring(v) end
    if t ~= "table" then return "null" end
    if #v > 0 or next(v) == nil then
        local p = {}
        for _, x in ipairs(v) do p[#p + 1] = B.json(x) end
        return "[" .. table.concat(p, ",") .. "]"
    end
    local claves = {}
    for k in pairs(v) do claves[#claves + 1] = tostring(k) end
    table.sort(claves)
    local p = {}
    for _, k in ipairs(claves) do p[#p + 1] = esc(k) .. ":" .. B.json(v[k]) end
    return "{" .. table.concat(p, ",") .. "}"
end

-- Una orden del motor, sin esperar (07 §1: siempre con --origen).
function B.aunori(args)
    hl.exec_cmd("aunori " .. args .. " --origen atajo")
end

-- ── Hablarle a la interfaz (02 §2, canal 3) ──────────────────────────────────────────
-- Un mensaje es un destino, su función y lo que lleve: B.shell("vista", "elegir", 2). Va como un evento
-- propio de Hyprland, que la interfaz ya escucha: llega en 0.1 ms, en orden y sin lanzar nada. Ella dice
-- cuál es su proceso al arrancar (Ordenes.qml). Si no corre o el mensaje no cabe (Hyprland corta sus
-- eventos a 1024 bytes), va por «qs ipc call»: 50 ms y sin orden garantizado, pero llega.
local TOPE_EVENTO = 1000
function B.interfaz_viva()
    local f = AUNORI_INTERFAZ and io.open("/proc/" .. AUNORI_INTERFAZ .. "/comm", "r")
    if not f then return false end
    local r = f:read("*l"); f:close()
    return r == "qs" or r == "quickshell"
end
local function directo(m)
    local t = "aunori " .. B.json(m)
    if #t > TOPE_EVENTO or not B.interfaz_viva() then return false end
    hl.dispatch(hl.dsp.event(t))
    return true
end
local function por_ipc(m)
    local p = {}
    for i, x in ipairs(m) do p[i] = B.q(x) end
    return "qs -c aunori ipc call " .. table.concat(p, " ")
end
function B.shell(...)
    local m = { ... }
    if not directo(m) then hl.exec_cmd(por_ipc(m)) end
end
-- Con respaldo si la interfaz no está: una orden, o «aviso:…» (un aviso breve de Hyprland).
function B.shell_o(respaldo, ...)
    local m = { ... }
    if directo(m) then return end
    hl.exec_cmd("sh -c " .. B.q(por_ipc(m) .. " >/dev/null 2>&1 || { " .. B.respaldo(respaldo) .. "; }"))
end
function B.respaldo(r)
    return r:sub(1, 6) == "aviso:" and ("hyprctl notify 1 3500 0 " .. B.q(r:sub(7))) or r
end
-- ¿Hyprland desenfoca detrás? Sin desenfoque, el vidrio de la interfaz toma más cuerpo (03 §5.1). Solo
-- se dice si cambió, salvo al presentarse.
local dicho
function B.di_desenfoque(siempre)
    local hay = hl.get_config("decoration:blur:enabled") ~= false
    if (hay ~= dicho or siempre) and B.interfaz_viva() then
        dicho = hay
        B.shell("shell", "desenfoque", hay)
    end
end
function B.interfaz_lista(pid)
    AUNORI_INTERFAZ = math.floor(pid)
    B.di_desenfoque(true)
    if AUNORI.atajos then AUNORI.atajos.soltar_modo() end   -- recién llegada, no tiene abierto nada que use el teclado
    if AUNORI.entrada then AUNORI.entrada.raton() end       -- por si se conectó o quitó un ratón sin ella (02-entrada)
end

-- Una píldora en la isla. La frase en español es la clave: el shell la traduce (Idioma.t) y pone
-- los datos en sus {huecos}. Nunca armar la frase pegando pedazos: así no se puede traducir.
function B.pildora(clave, datos)
    B.shell("isla", "pildoraCon", clave, B.json(datos or {}))
end

-- Igual, con singular y plural según n (Idioma.n; {n} queda puesto solo).
function B.pildora_n(n, singular, plural, datos)
    B.shell("isla", "pildoraN", math.floor(n), singular, plural, B.json(datos or {}))
end

-- ── Lo que sobrevive a una recarga ───────────────────────────────────────────────────
-- Al recargar, Hyprland empieza el Lua de cero: las globales se pierden. Cada parte dice qué quiere
-- conservar (B.conserva) y al volver a cargar lo recoge (B.conservado). Vale solo dentro de la misma
-- sesión de Hyprland: su firma va en el archivo.
local RUTA_RECARGA = B.rutas.runtime .. "/aunori/recarga.lua"
local FIRMA = os.getenv("HYPRLAND_INSTANCE_SIGNATURE") or ""
local conservan, anterior = {}, nil
local function literal(v)
    local t = type(v)
    if t == "string" then return string.format("%q", v) end
    if t == "number" or t == "boolean" then return tostring(v) end
    if t ~= "table" then return "nil" end
    local p = {}
    for k, x in pairs(v) do p[#p + 1] = "[" .. literal(k) .. "]=" .. literal(x) end
    return "{" .. table.concat(p, ",") .. "}"
end
function B.conserva(nombre, fn) conservan[nombre] = fn end
function B.conservado(nombre)
    if not anterior then
        local t = FIRMA ~= "" and B.leer_datos(RUTA_RECARGA)
        anterior = t and t.firma == FIRMA and t or {}
    end
    return anterior[nombre] or {}
end
function B.conservar()
    local t = { firma = FIRMA }
    for nombre, fn in pairs(conservan) do
        local ok, v = pcall(fn)
        if ok and type(v) == "table" then t[nombre] = v end
    end
    B.escribir(RUTA_RECARGA, "return " .. literal(t) .. "\n")
end
AUNORI.on("config.unload", B.conservar)
AUNORI_INTERFAZ = AUNORI_INTERFAZ or B.conservado("base").interfaz
B.conserva("base", function() return { interfaz = AUNORI_INTERFAZ } end)

-- Los datos que genera el motor; con valores mínimos si todavía no existen.
B.ruta_datos = B.rutas.cache .. "/aunori/hypr/datos.lua"
function B.cargar_datos()
    local d = B.leer_datos(B.ruta_datos)
    if not d then
        B.anotar("sin datos.lua: se usan valores mínimos (corre «aunori hypr generar»)")
        d = { entorno = {}, pantallas = {}, teclado = {}, tiempos = {}, curvas = {}, curva_de = {},
              desenfoque = {}, ventanas = {}, colores = {}, cursor = {} }
    end
    AUNORI.datos = d
    return d
end

AUNORI.base = B
B.cargar_datos()

-- Volver a leer los datos y aplicarlos en caliente (lo llama el motor).
function AUNORI.recargar()
    B.cargar_datos()
    for _, m in ipairs({ "aspecto", "animaciones", "entrada", "escritorios" }) do   -- las pantallas no: un cambio de modo no se hace en caliente
        if AUNORI[m] and AUNORI[m].aplicar then pcall(AUNORI[m].aplicar) end
    end
    if AUNORI.atajos and AUNORI.atajos.sincronizar_zoom then pcall(AUNORI.atajos.sincronizar_zoom) end
    if AUNORI.atajos and AUNORI.atajos.asistente_al_dia then pcall(AUNORI.atajos.asistente_al_dia) end
    local c = AUNORI.datos.cursor
    local clave = c and c.tema and (c.tema .. " " .. (c.tamano or 24))
    if clave and clave ~= AUNORI_CURSOR then
        AUNORI_CURSOR = clave
        hl.exec_cmd("hyprctl setcursor " .. clave)
    end
end
