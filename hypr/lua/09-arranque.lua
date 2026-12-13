-- SPDX-License-Identifier: GPL-3.0-or-later
-- Arranque: variables de la sesión solo dentro de Hyprland (08 §7, 10 §3). Se ponen con hl.env,
-- se pasan a systemd --user y D-Bus al entrar y se quitan al salir, para que no lleguen a Plasma.
local B, d = AUNORI.base, AUNORI.datos
local nombres = {}
for _, par in ipairs(d.entorno or {}) do
    hl.env(par[1], par[2])
    nombres[#nombres + 1] = par[1]
end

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
    -- Variables a systemd --user y D-Bus antes de arrancar las apps de autostart (~/.config/autostart)
    local vars = {}
    if falta_bin then vars[#vars + 1] = "PATH" end
    for _, n in ipairs(nombres) do vars[#vars + 1] = n end
    local lista = table.concat(vars, " ")
    if #lista > 0 then
        hl.exec_cmd("systemctl --user import-environment " .. lista
            .. "; dbus-update-activation-environment --systemd " .. lista
            .. "; systemctl --user start xdg-desktop-autostart.target")
    else
        hl.exec_cmd("systemctl --user start xdg-desktop-autostart.target")
    end
end

AUNORI.on("hyprland.start", al_entrar)
-- Al recargar en caliente no se repite (el instalador corre «aunori hypr generar» por su cuenta)

AUNORI.on("hyprland.shutdown", function()
    if prueba or #nombres == 0 then return end
    os.execute("timeout 2 systemctl --user unset-environment " .. table.concat(nombres, " "))
end)
