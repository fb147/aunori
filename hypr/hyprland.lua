-- SPDX-License-Identifier: GPL-3.0-or-later
-- Hyprland de Aunori. ~/.config/hypr es un enlace a esta carpeta.
-- Los datos (variables, teclado, pantallas, tiempos, colores) los genera el motor en
-- ~/.cache/aunori/hypr/datos.lua; la lógica vive en lua/, un archivo por tema.

local fuente = debug.getinfo(1, "S").source:sub(2)
AUNORI = { dir = fuente:match("(.*)/") or "." }

-- Las suscripciones a eventos de una carga anterior se quitan: al recargar no se duplican
for _, s in ipairs(AUNORI_SUBS or {}) do pcall(function() s:remove() end) end
AUNORI_SUBS = {}
function AUNORI.on(evento, fn)
    local s = hl.on(evento, fn)
    AUNORI_SUBS[#AUNORI_SUBS + 1] = s
    return s
end

local partes = {
    "00-base", "01-pantallas", "02-entrada", "03-aspecto", "04-animaciones",
    "05-capas", "06-escritorios", "07-atajos", "08-reglas", "09-arranque", "10-conexion",
    "11-flotantes",
}
for _, p in ipairs(partes) do
    local ok, err = pcall(dofile, AUNORI.dir .. "/lua/" .. p .. ".lua")
    if not ok and os.getenv("AUNORI_HYPR_ESTRICTO") == "1" then
        error(p .. ": " .. tostring(err))   -- en las pruebas, un fallo es un error de la configuración
    elseif not ok then
        hl.notification.create({ text = "Aunori: falló " .. p .. ": " .. tostring(err), timeout = 15000 })
    end
end

-- Lo propio de cada persona, al final (10 §3): ~/.config/aunori/personal/hypr.lua
if AUNORI.base then
    local propio = AUNORI.base.rutas.config .. "/aunori/personal/hypr.lua"
    if AUNORI.base.existe(propio) then
        local ok, err = pcall(dofile, propio)
        if not ok then AUNORI.base.anotar("personal/hypr.lua: " .. tostring(err)) end
    end
end
