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

-- Abrir, cerrar o alternar una superficie del shell (02 §2, canal 3).
function B.shell(args)
    hl.exec_cmd("qs -c aunori ipc call " .. args)
end

-- Una píldora en la isla. La frase en español es la clave: el shell la traduce (Idioma.t) y pone
-- los datos en sus {huecos}. Nunca armar la frase pegando pedazos: así no se puede traducir.
function B.pildora(clave, datos)
    B.shell("isla pildoraCon " .. B.q(clave) .. " " .. B.q(B.json(datos or {})))
end

-- Igual, con singular y plural según n (Idioma.n; {n} queda puesto solo).
function B.pildora_n(n, singular, plural, datos)
    B.shell("isla pildoraN " .. tostring(math.floor(n)) .. " " .. B.q(singular) .. " " .. B.q(plural) .. " "
            .. B.q(B.json(datos or {})))
end

-- Un aviso breve de Hyprland (sin color propio: el de Hyprland), para lo que aún no existe.
function B.aviso(texto)
    hl.exec_cmd("hyprctl notify 1 3500 0 " .. B.q(texto))
end


-- Primero lo de Aunori; si esa pieza no responde (el motor dice «no conozco», el shell no corre),
-- el respaldo: una orden directa o un aviso.
function B.o_bien(principal, respaldo)
    local r = respaldo:sub(1, 6) == "aviso:" and ("hyprctl notify 1 3500 0 " .. B.q(respaldo:sub(7))) or respaldo
    hl.exec_cmd("sh -c " .. B.q(principal .. " >/dev/null 2>&1 || " .. r))
end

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
    local c = AUNORI.datos.cursor
    local clave = c and c.tema and (c.tema .. " " .. (c.tamano or 24))
    if clave and clave ~= AUNORI_CURSOR then
        AUNORI_CURSOR = clave
        hl.exec_cmd("hyprctl setcursor " .. clave)
    end
end
