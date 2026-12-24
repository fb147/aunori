-- SPDX-License-Identifier: GPL-3.0-or-later
-- Arranque: variables de la sesión solo dentro de Hyprland (08 §7, 10 §3). Se ponen con hl.env,
-- se pasan a systemd --user y D-Bus al entrar y se quitan al salir, para que no lleguen a Plasma.
local B, d = AUNORI.base, AUNORI.datos
local nombres = {}
for _, par in ipairs(d.entorno or {}) do
    hl.env(par[1], par[2])
    nombres[#nombres + 1] = par[1]
end

-- Las apps de Qt y de KDE con los colores de Aunori (03 §11): qt6ct y, para las de KDE, lo de xdg/ (su esquema y el menú
-- de «Abrir con»), que solo ve esta sesión: Plasma hace lo mismo con lo suyo. La lista de apps que ellas guardan
-- (KDESYCOCA) también es aparte. «kiconthemes6», que llega con Dolphin, pinta los íconos con esos colores en todas; sin
-- él, las carpetas con vista previa salían del azul de fábrica. Las AUNORI_QT… los repiten para la interfaz, que los
-- lleva vacíos (systemd/aunori-shell.service).
local qt = "kde"
local complemento = io.open("/usr/lib/qt6/plugins/platformthemes/libqt6ct.so", "rb")
if complemento then complemento:close(); qt = "qt6ct" end
local de_kde = "/usr/lib/qt6/plugins/kiconthemes6"
local plugins = os.getenv("QT_PLUGIN_PATH") or ""
if not (":" .. plugins .. ":"):find(":" .. de_kde .. ":", 1, true) then plugins = (plugins ~= "" and plugins .. ":" or "") .. de_kde end
for _, par in ipairs({ { "QT_QPA_PLATFORMTHEME", qt }, { "AUNORI_QT", qt }, { "QT_PLUGIN_PATH", plugins }, { "AUNORI_QT_PLUGINS", plugins } }) do
    hl.env(par[1], par[2])
    nombres[#nombres + 1] = par[1]
end
local xdg = AUNORI.dir .. "/xdg"
local dirs = {}
for x in (os.getenv("XDG_CONFIG_DIRS") or ""):gmatch("[^:]+") do     -- al recargar ya trae la nuestra
    if x ~= xdg then dirs[#dirs + 1] = x end
end
local dirs_antes = table.concat(dirs, ":")
hl.env("XDG_CONFIG_DIRS", xdg .. ":" .. (dirs_antes ~= "" and dirs_antes or "/etc/xdg"))
nombres[#nombres + 1] = "XDG_CONFIG_DIRS"
hl.env("KDESYCOCA", (os.getenv("HOME") or "") .. "/.cache/aunori/apps-kde.sycoca")
nombres[#nombres + 1] = "KDESYCOCA"

-- «aunori» vive en ~/.local/bin, que no todas las cuentas tienen en el PATH (una cuenta nueva no):
-- se agrega aquí y se pasa a systemd --user. No se quita al salir: es inocuo para otras sesiones.
local casa = os.getenv("HOME") or ""
local path = os.getenv("PATH") or "/usr/local/bin:/usr/bin"
local falta_bin = casa ~= "" and not (":" .. path .. ":"):find(":" .. casa .. "/.local/bin:", 1, true)
if falta_bin then hl.env("PATH", casa .. "/.local/bin:" .. path) end

-- En una prueba anidada (AUNORI_HYPR_PRUEBA=1) no se toca systemd ni el cursor de la sesión real
local prueba = os.getenv("AUNORI_HYPR_PRUEBA") == "1"

local function al_entrar()
    B.anotar("sesión iniciada")
    if prueba then return end
    local c = d.cursor or {}
    if c.tema then AUNORI_CURSOR = c.tema .. " " .. (c.tamano or 24); hl.exec_cmd("hyprctl setcursor " .. AUNORI_CURSOR) end
    -- Pantallas detectadas en cada arranque (10 §4) y los colores de esta hora
    hl.exec_cmd("aunori hypr pantallas --origen sesion; aunori hypr generar --origen sesion")
    hl.exec_cmd("command -v kbuildsycoca6 >/dev/null && kbuildsycoca6 >/dev/null 2>&1")     -- «Abrir con», al día (0.05 s)
    -- Variables a systemd --user y D-Bus antes de abrir las apps del inicio (motor/aunori/al_entrar.py)
    local vars = {}
    if falta_bin then vars[#vars + 1] = "PATH" end
    for _, n in ipairs(nombres) do vars[#vars + 1] = n end
    local lista = table.concat(vars, " ")
    if #lista > 0 then
        hl.exec_cmd("systemctl --user import-environment " .. lista
            .. "; dbus-update-activation-environment --systemd " .. lista
            .. "; aunori apps al-entrar --origen sesion")
    else
        hl.exec_cmd("aunori apps al-entrar --origen sesion")
    end
end

AUNORI.on("hyprland.start", al_entrar)
-- Al recargar en caliente no se repite (el instalador corre «aunori hypr generar» por su cuenta)

AUNORI.on("hyprland.shutdown", function()
    if prueba or #nombres == 0 then return end
    os.execute("timeout 2 systemctl --user unset-environment " .. table.concat(nombres, " "))
    if dirs_antes ~= "" then os.execute("timeout 2 systemctl --user set-environment 'XDG_CONFIG_DIRS=" .. dirs_antes:gsub("'", "") .. "'") end
end)
