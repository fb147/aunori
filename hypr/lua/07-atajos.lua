-- SPDX-License-Identifier: GPL-3.0-or-later
-- Atajos de una sola fuente (09 §5.3): cada atajo del sistema se declara aquí una vez, con su
-- categoría, teclas, nombre y acción. Los propuestos y los propios salen de personal/atajos.lua
-- (tabla de datos que escribe el motor). Todo se exporta a ~/.cache/aunori/atajos.json.
local B, E = AUNORI.base, AUNORI.escritorios
local antes_atajos = AUNORI.atajos
if antes_atajos then
    for _, h in ipairs(antes_atajos.manejadores or {}) do pcall(function() h:remove() end) end
    for _, h in ipairs(antes_atajos.sistema_manejadores or {}) do pcall(function() h:remove() end) end
end
local A = { manejadores = {}, sistema_manejadores = {}, exportados = {}, gestos_listos = false }
local dsp = hl.dsp

-- ── Acciones ─────────────────────────────────────────────────────────────────────────
-- Una acción de Aunori con su respaldo: una orden directa o, sin ella, un aviso de que no respondió. A la
-- interfaz: destino, función y lo que lleve (B.shell); su respaldo se pone con si_no.
local function shell(...) return { via = "shell", orden = { ... } } end
local function si_no(accion, respaldo) accion.respaldo = respaldo; return accion end
local function aunori(args, respaldo) return { via = "aunori", args = args, respaldo = respaldo } end
-- Volumen, silencio, micrófono y brillo (07 §5): la interfaz lo hace al momento, sin lanzar nada (sostener la
-- tecla son 25 pasos por segundo) ni anotarlo; sin ella, la orden directa.
local function tecla(cual, paso, directa) return si_no(shell("teclas", cual, paso), directa) end
local function resolver(a)
    if type(a) ~= "table" or not a.via then return a end
    local resp = a.respaldo or ("aviso:" .. ((AUNORI.datos.textos or {}).sin_respuesta or "Aunori no respondió."))
    if a.via == "shell" then
        return function() B.shell_o(resp, table.unpack(a.orden)) end
    end
    -- El motor responde 2 cuando no conoce la orden: solo entonces el respaldo
    return function()
        hl.exec_cmd("sh -c " .. B.q("aunori " .. a.args .. " --origen atajo >/dev/null 2>&1; [ $? -ne 2 ] || { " .. B.respaldo(resp) .. "; }"))   -- entre llaves: el respaldo entero solo si el motor faltó
    end
end

-- Apps de una sola instancia: sin esto, abrirlas «aquí» solo enfoca la ventana que ya está en otro
-- escritorio (y la vista salta allá). Con su opción, abren una ventana nueva donde estás
local NUEVA_VENTANA = {
    code = "--new-window", codium = "--new-window", ["code-oss"] = "--new-window",
    cursor = "--new-window", firefox = "--new-window", ["zen-browser"] = "--new-window", zen = "--new-window",
    chromium = "--new-window", ["google-chrome-stable"] = "--new-window", ["brave"] = "--new-window",
    obsidian = "", kate = "--new", dolphin = "--new-window",
}
local function nombre_app(app)
    local base = app:match("^(%S+)") or app
    return (base:match("([^/]+)$") or base):lower()
end
local function con_ventana_nueva(app)
    local base = app:match("^(%S+)") or app
    local op = NUEVA_VENTANA[nombre_app(app)]
    if op and op ~= "" and not app:find(op, 1, true) then
        return base .. " " .. op .. (app:sub(#base + 1):gsub(" ?%%[UuFfikcdDnNvm]", ""))
    end
    return (app:gsub(" ?%%[UuFfikcdDnNvm]", ""))
end
-- Apps contextuales: al abrirlas en un entorno o elemento nacen en su carpeta y con su contexto;
-- en «Libre» actúan como comodín (carpeta personal, sin perfil fijo)
local CONTEXTO_APP = {
    dolphin = "archivos", nautilus = "archivos", thunar = "archivos", nemo = "archivos",
    pcmanfm = "archivos", ["pcmanfm-qt"] = "archivos",
    kitty = "terminal", alacritty = "terminal", foot = "terminal", wezterm = "terminal",
    ghostty = "terminal", konsole = "terminal",
    code = "editor", codium = "editor", ["code-oss"] = "editor", cursor = "editor",
    antigravity = "editor",
}
-- Escritorio destino donde se lanzó la app: fija la ventana en la pantalla actual (y si estás en
-- Inicio o portada, entra al escritorio real de esta pantalla antes de lanzar para no dejarla oculta).
local function destino_lanzar()
    local a = E.aqui()
    if not a then return nil, nil end
    if not a.d or a.d.tipo == "inicio" then
        local id = E.libre(a.m)   -- el Libre de esta pantalla, sin quitarle a otra el suyo
        E.ir(id, a.m)
        return id, a.m
    end
    if a.d.tipo == "portada" then
        local hay = E.escritorios(a.d.k, a.d.e, a.d.p)
        local n = hay[1] or 1
        local id = E.id(a.d.k, a.d.e, a.d.p, n)
        E.ir(id, a.m)
        return id, a.m
    end
    return a.id, a.m
end
local function ejecutar_aqui(cmd, clase_app)
    local id, mon = destino_lanzar()
    if id then
        E.asegurar(id, mon)
        if clase_app and clase_app ~= "" then
            E.lanzamiento_pendiente = { id = id, mon = mon and mon.name or nil, clase = clase_app, t = os.time() }
        end
        hl.exec_cmd(cmd, { workspace = tostring(id) .. " silent" })
    else
        hl.exec_cmd(cmd)
    end
end
local function ventana_nueva(app)
    local limpio = app:gsub(" ?%%[UuFfikcdDnNvm]", "")
    local clase = nombre_app(app)
    local tipo = CONTEXTO_APP[clase]
    local dest, mon = destino_lanzar()
    if tipo and not limpio:find("%s") then
        local pref = dest and ("AUNORI_WS_DESTINO=" .. tostring(dest) .. " ") or ""
        if dest then
            E.asegurar(dest, mon)
            E.lanzamiento_pendiente = { id = dest, mon = mon and mon.name or nil, clase = clase, t = os.time() }
        end
        hl.exec_cmd("sh -c " .. B.q(pref .. "aunori entorno " .. tipo .. " " .. B.q(limpio) .. " || " .. con_ventana_nueva(app)),
                    dest and { workspace = tostring(dest) .. " silent" } or nil)
        return
    end
    ejecutar_aqui(con_ventana_nueva(app), clase)
end

-- Abrir aquí (06 §4.7): si la app ya tiene una ventana en este escritorio, se enfoca; si no, se abre
-- Modo juegos: los lanzadores con Easy Anti-Cheat, abiertos fuera del núcleo «-eac»,
-- primero ofrecen reiniciar en modo juegos; el panel deja abrirlos igual (A.nueva no pregunta)
local PIDEN_MODO = { "epic-games-launcher", "com.epicgames.eglv2", "com.heroicgameslauncher.hgl", "heroic" }
local function nucleo_eac()
    local f = io.open("/proc/sys/kernel/osrelease", "r")
    if not f then return false end
    local r = f:read("*l") or ""; f:close()
    return r:sub(-4) == "-eac"
end
local function pide_modo(app)
    local a = app:lower():gsub("%.desktop$", "")
    for _, x in ipairs(PIDEN_MODO) do if a == x then return true end end
    return false
end

local function abrir_aqui(app)
    return function()
        if not app or app == "" then return end
        if pide_modo(app) and not nucleo_eac() then
            B.shell("juegos", "ofrecer", (app:gsub("[^%w%.%-_]", "")))
            return
        end
        local ws = hl.get_active_workspace()
        local clase = nombre_app(app)
        -- si esa app ya tiene el foco, se abre otra ventana igual (dos terminales, dos navegadores)
        local act = hl.get_active_window()
        local ca = act and (act.class or ""):lower() or ""
        if ca ~= "" and (ca == clase or ca:find(clase, 1, true)) then ventana_nueva(app); return end
        for _, w in ipairs(ws and hl.get_workspace_windows(ws.id) or {}) do
            local c = (w.class or ""):lower()
            if c == clase or c:find(clase, 1, true) then
                hl.dispatch(dsp.focus({ window = "address:" .. w.address }))
                return
            end
        end
        ventana_nueva(app)
    end
end

-- Si el motor faltara, las capturas siguen: a Imágenes/Capturas y al portapapeles
local CAP = 'd="$(xdg-user-dir PICTURES 2>/dev/null || echo $HOME)/Capturas"; mkdir -p "$d"; f="$d/$(date +%Y-%m-%d_%H-%M-%S).png"; '
local function flotar() AUNORI.flotantes.soltar() end

local function f(fn, ...) local a = { ... } return function() fn(table.unpack(a)) end end

local function a_pantalla(lado)
    E.ventana_otra_pantalla(lado)
end

local zoom = tonumber((AUNORI.datos or {}).zoom) or 1
function A.sincronizar_zoom()
    zoom = tonumber((AUNORI.datos or {}).zoom) or 1
end
local function acercar(paso)
    local ok, actual = pcall(hl.get_config, "cursor:zoom_factor")
    if ok and tonumber(actual) then zoom = tonumber(actual) end
    zoom = math.max(1, math.min(4, zoom + paso))
    hl.config({ cursor = { zoom_factor = zoom } })
    if AUNORI.datos then AUNORI.datos.zoom = zoom end
end

-- ── Submapas (09 §5.6): vista de grupos, selector de entornos, Alt+Tab, redimensionar y captura ──

local sel = { vista = 1, vista_grupos = {}, vista_a = nil, ventana = 1, ventanas = {} }

local function salir() hl.dispatch(dsp.submap("reset")) end

-- Confirmar al soltar Super o Alt. Hyprland busca el atajo «al soltar» en el modo donde
-- se apretó la tecla (el normal) y lo descarta si entre medio se pulsó otra (Tab, ↑): los de los
-- submapas nunca se disparaban y Alt + Tab, Super + Tab y Super + Alt + ↑/↓ quedaban abiertos hasta
-- Intro o Esc. Mientras el modo siga abierto, se mira la tecla cada 40 ms; al soltarla, se confirma.
local CONFIRMAR, vigia = {}, nil
local function al_soltar(submapa, teclas)
    local hay = false
    for _, k in ipairs(teclas) do if hl.is_key_down(k) then hay = true end end
    if not hay then return end          -- se entró sin la tecla (gesto, ratón): Intro o Esc confirman
    local yo = {}
    vigia = yo
    local function mirar()
        if vigia ~= yo or hl.get_current_submap() ~= submapa then return end
        for _, k in ipairs(teclas) do
            if hl.is_key_down(k) then hl.timer(mirar, { timeout = 40, type = "oneshot" }) return end
        end
        vigia = nil
        if CONFIRMAR[submapa] then CONFIRMAR[submapa]() end
    end
    hl.timer(mirar, { timeout = 40, type = "oneshot" })
end
local SUPER_T, ALT_T = { "Super_L", "Super_R" }, { "Alt_L", "Alt_R" }

local function vista(d)
    local gs = sel.vista_grupos
    if #gs == 0 then
        local a = E.aqui()
        gs = a and E.grupos(a.k, a.e) or {}
        sel.vista_grupos, sel.vista_a = gs, a
    end
    if #gs == 0 then salir(); B.shell("vista", "cerrar") return end
    sel.vista = (sel.vista - 1 + d) % #gs + 1
    B.shell("vista", "elegir", sel.vista)
end
local function vista_entrar(d)
    local a = E.aqui()
    local gs = a and E.grupos(a.k, a.e) or {}
    sel.vista_grupos, sel.vista_a = gs, a
    if #gs == 0 then salir(); B.shell("vista", "cerrar") return end
    local idx
    if a and a.d and a.d.tipo ~= "inicio" then
        for i, p in ipairs(gs) do if p == a.d.p then idx = i break end end
    end
    sel.vista = idx or (d > 0 and 0 or 1)
    B.shell("vista", "abrir")
    hl.dispatch(dsp.submap("aunori-vista"))
    vista(d)
    al_soltar("aunori-vista", SUPER_T)
end
local function vista_cerrar_grupo()
    local a = sel.vista_a or E.aqui()
    local gs = sel.vista_grupos
    local p = gs[sel.vista]
    if p == nil or not a then return end
    E.cerrar_grupo(a.e, p, a.k)
    table.remove(gs, sel.vista)
    if #gs == 0 then salir(); B.shell("vista", "cerrar") return end
    sel.vista = math.max(1, math.min(sel.vista, #gs))
    B.shell("vista", "elegir", sel.vista)
end
local function vista_confirmar()
    salir()
    B.shell("vista", "cerrar")
    local a = sel.vista_a or E.aqui()
    local gs = sel.vista_grupos
    local p = gs[sel.vista]
    if p and a then
        local hay = E.escritorios(a.k, a.e, p)
        E.ir(E.id(a.k, a.e, p, hay[1] or (p == 0 and 1 or 0)))   -- abierto y vacío: su Inicio
    end
end

-- Super + ↑/↓: cambia de entorno al momento, en bucle; el selector se muestra un instante (sin
-- submapa ni esperar a soltar Super, que no siempre llegaba)
local function entorno_entrar(d)
    local a = E.aqui()
    local n = #E.lista
    if not a or n < 2 then return end
    local i = 1
    for j, e in ipairs(E.lista) do if e == a.e then i = j end end
    local destino = E.lista[(i - 1 + d) % n + 1]
    E.entorno_cambiar(destino)
    B.shell("entornos", "mostrar", destino)
end

-- Alt+Tab (05 §15): primero las ventanas del grupo actual, luego las demás, por uso reciente.
-- Recorrer solo marca en la tira del shell; al soltar Alt (o Intro) se va a la elegida.
local function ventana(d)
    if #sel.ventanas == 0 then salir(); B.shell("ventanas", "cerrar") return end
    sel.ventana = (sel.ventana - 1 + d) % #sel.ventanas + 1
    B.shell("ventanas", "elegir", sel.ventanas[sel.ventana].address)
end
local function ventana_entrar(d)
    local a = E.aqui()
    local lista = hl.get_windows({ mapped = true }) or {}
    local function del_grupo(w)
        local x = w.workspace and E.leer(w.workspace.id)
        if not (a and a.d and x) then return false end
        if a.d.tipo == "libre" then return x.tipo == "libre" end
        return x.tipo ~= "libre" and x.k == a.k and x.e == a.e and x.p == a.d.p
    end
    table.sort(lista, function(x, y)
        local gx, gy = del_grupo(x), del_grupo(y)
        if gx ~= gy then return gx end
        return (x.focus_history_id or 0) < (y.focus_history_id or 0)
    end)
    sel.ventanas, sel.ventana = lista, 1
    local dirs = {}
    for _, w in ipairs(lista) do dirs[#dirs + 1] = w.address end
    B.shell("ventanas", "abrir", table.concat(dirs, ","))
    hl.dispatch(dsp.submap("aunori-ventanas"))
    ventana(d)
    al_soltar("aunori-ventanas", ALT_T)
end
local function ventana_confirmar()
    salir()
    B.shell("ventanas", "cerrar")
    local w = sel.ventanas[sel.ventana]
    if w and E.ir_a_ventana(w.address) then
        hl.dispatch(dsp.window.bring_to_top({ window = "address:" .. w.address }))
    end
end

local L = { ignore_mods = true }
local LR = { ignore_mods = true, release = true }
local function sub_bind(teclas, accion, opts)
    local ok, h = pcall(hl.bind, teclas, accion, opts)
    if ok and h then A.sistema_manejadores[#A.sistema_manejadores + 1] = h end
end
-- Tab avanza y Shift + Tab retrocede, con un solo atajo: los de un submapa no miran Shift ni Super
-- (ignore_mods), y con dos cada Tab hacía las dos cosas y nunca se pasaba de la segunda
local function con_shift(fn)
    return function() fn((hl.is_key_down("Shift_L") or hl.is_key_down("Shift_R")) and -1 or 1) end
end
local function lateral(dir) B.shell("lateral", "mover", dir) end
local function lateral_entrar(dir) hl.dispatch(dsp.submap("aunori-lateral")); lateral(dir); al_soltar("aunori-lateral", SUPER_T) end
local function lateral_confirmar() salir(); B.shell("lateral", "confirmar") end
CONFIRMAR["aunori-vista"], CONFIRMAR["aunori-lateral"], CONFIRMAR["aunori-ventanas"] = vista_confirmar, lateral_confirmar, ventana_confirmar
local function registrar_submapas()
    hl.define_submap("aunori-vista", function()
        sub_bind("Tab", con_shift(vista), L)
        sub_bind("right", f(vista, 1), L); sub_bind("left", f(vista, -1), L)
        sub_bind("Return", vista_confirmar, L)
        sub_bind("Delete", vista_cerrar_grupo, L)   -- Supr: cierra el grupo marcado y sus ventanas
        sub_bind("Escape", function() salir(); B.shell("vista", "cerrar") end, L)
        sub_bind("Super_L", vista_confirmar, LR); sub_bind("Super_R", vista_confirmar, LR)
    end)
    -- Super + Alt + ↑/↓: recorrer la barra lateral, abierto o no; Intro o soltar Super abre
    hl.define_submap("aunori-lateral", function()
        sub_bind("up", f(lateral, "arriba"), L); sub_bind("down", f(lateral, "abajo"), L)
        sub_bind("Return", lateral_confirmar, L)
        sub_bind("Escape", function() salir(); B.shell("lateral", "cerrar") end, L)
        sub_bind("Super_L", lateral_confirmar, LR); sub_bind("Super_R", lateral_confirmar, LR)
    end)
    hl.define_submap("aunori-ventanas", function()
        sub_bind("Tab", con_shift(ventana), L)
        sub_bind("right", f(ventana, 1), L); sub_bind("left", f(ventana, -1), L)
        sub_bind("Return", ventana_confirmar, L); sub_bind("Escape", function() salir(); B.shell("ventanas", "cerrar") end, L)
        sub_bind("Alt_L", ventana_confirmar, LR); sub_bind("Alt_R", ventana_confirmar, LR)
    end)
    hl.define_submap("aunori-redimensionar", function()
        local R = { ignore_mods = true, repeating = true }
        sub_bind("left", dsp.window.resize({ x = -40, y = 0, relative = true }), R)
        sub_bind("right", dsp.window.resize({ x = 40, y = 0, relative = true }), R)
        sub_bind("up", dsp.window.resize({ x = 0, y = -40, relative = true }), R)
        sub_bind("down", dsp.window.resize({ x = 0, y = 40, relative = true }), R)
        sub_bind("Escape", salir, L); sub_bind("Return", salir, L)
    end)
    -- Captura de teclas (09 §5.2 paso 3): sin atajos, para que la combinación llegue a la caja.
    -- La sale el shell (hyprctl dispatch submap reset); por si acaso, se sale sola a los 30 s.
    hl.define_submap("aunori-captura", function()
        sub_bind("SUPER + CTRL + ALT + SHIFT + F24", salir, L)   -- un submapa necesita al menos una tecla
    end)
end
-- Si lo que abrió un modo se cierra por otro lado (un clic, otro panel, el escritorio que se reinicia), el
-- modo también: sin esto, Tab, Intro y las flechas no llegarían a las ventanas. Sin decir cuál: todos los
-- que dependen de la interfaz (el de redimensionar, no).
local CON_INTERFAZ = { ["aunori-vista"] = true, ["aunori-lateral"] = true, ["aunori-ventanas"] = true, ["aunori-captura"] = true }
function A.soltar_modo(cual)
    local hoy = hl.get_current_submap()
    if cual and hoy == cual or not cual and CON_INTERFAZ[hoy] then salir() end
end
function A.captura(si)
    if not si then salir() return end
    hl.dispatch(dsp.submap("aunori-captura"))
    hl.timer(function()
        if hl.get_current_submap() == "aunori-captura" then salir() end
    end, { timeout = 30000, type = "oneshot" })
end

-- ── Los del sistema ──────────────────────────────────────────────────────────────────
-- { id, categoría, teclas (una o lista), cómo se ven, nombre, acción, opciones }
local S = "SUPER"
-- Bloquear va directo a su puerta (08 §5.6), sin pasar por el motor: tapa antes. Sin ella, hyprlock
local function bloquear()
    hl.exec_cmd("sh -c " .. B.q("aunori-bloquear || exec hyprlock -c " .. B.q(B.rutas.cache .. "/aunori/hyprlock.conf")))
end
-- Asistente (13 §10.2): un toque escucha hasta la pausa; mantener, mientras está pulsada (al soltar, «tecla arriba»: si fue un
-- toque, no hace nada). Aparte de los demás: solo existen con el asistente encendido (13 §13.1, del_asistente)
local ASISTENTE = {
    { "asistente", "Asistente", S .. " + space", nil, "Hablarle al asistente (toque o mantener)", function() hl.exec_cmd("aunori-asistente tecla abajo") end },
    { "dictado", "Asistente", S .. " + SHIFT + space", nil, "Dictar en la ventana activa", function() hl.exec_cmd("aunori-asistente tecla abajo dictado") end },
    { "escribirle", "Asistente", S .. " + ALT + space", nil, "Escribirle al asistente", resolver(shell("asistente", "escribir")) },   -- 13 §11.1
}
-- Las que lo llevan dibujado. La de Copilot manda Super + Shift + F23
local ASISTENTE_ESPECIALES = { { S .. " + SHIFT + XF86TouchpadOff", "asistente" }, { "XF86Assistant", "asistente" },
                               { "XF86VoiceCommand", "asistente" }, { "XF86Dictate", "dictado" } }
local SISTEMA = {
    -- Shell. Super solo abre el menú de apps (como en otros sistemas); Super + Espacio queda libre
    { "apps", "Shell", "SUPER + Super_L", "Super (toque corto)", "Menú de apps", shell("shell", "alternar", "apps"), { release = true } },
    { "barra", "Shell", S .. " + B", nil, "Foco en la barra superior", shell("barra", "foco") },
    { "centro", "Shell", S .. " + T", nil, "Centro de control", shell("shell", "alternar", "centro") },
    { "avisos", "Shell", S .. " + N", nil, "Centro de avisos", shell("shell", "alternar", "avisos") },
    { "no-molestar", "Shell", S .. " + SHIFT + N", nil, "No molestar", aunori("avisos no-molestar alternar") },
    { "modos", "Shell", S .. " + P", nil, "Modos de pantalla", shell("shell", "alternar", "pantallas") },
    { "portapapeles-alt", "Shell", S .. " + Insert", nil, "Portapapeles (alterno)", shell("shell", "alternar", "portapapeles") },
    { "ajustes", "Shell", S .. " + I", nil, "Ajustes", shell("shell", "abrir", "ajustes") },
    { "panel-atajos", "Shell", S .. " + F8", nil, "Panel de Atajos", shell("shell", "alternar", "atajos") },
    { "misiones", "Shell", S .. " + SHIFT + G", nil, "Misiones del juego", shell("shell", "alternar", "misiones") },
    { "apagado", "Shell", S .. " + Escape", "Super + Esc", "Menú de apagado", shell("shell", "alternar", "apagado") },
    { "salir", "Shell", S .. " + SHIFT + Q", nil, "Cerrar sesión", si_no(shell("shell", "abrir", "salir"), 'hyprctl dispatch "hl.dsp.exit()"') },   -- sin el shell, cierra la sesión igual (en Lua, «dispatch exit» a secas falla)
    { "bloquear", "Shell", S .. " + L", nil, "Bloquear", bloquear },
    -- Capturas
    { "captura-zona", "Capturas", { "Print", S .. " + SHIFT + S", S .. " + X" }, "Impr Pant · Super + Shift + S · Super + X", "Captura de zona", aunori("captura zona", CAP .. 'g="$(slurp)" && grim -g "$g" "$f" && wl-copy < "$f"') },
    { "captura-barra", "Capturas", S .. " + Print", "Super + Impr Pant", "Barra de captura", shell("shell", "alternar", "captura") },
    { "captura-ventana", "Capturas", S .. " + SHIFT + X", nil, "Ventana activa", aunori("captura ventana") },
    { "captura-pantalla", "Capturas", S .. " + CTRL + X", nil, "Pantalla completa", aunori("captura pantalla", CAP .. 'grim "$f" && wl-copy < "$f"') },
    { "grabar", "Capturas", S .. " + ALT + X", nil, "Grabar o detener", aunori("captura grabar", 'pkill -INT -x wf-recorder || { d="$(xdg-user-dir VIDEOS 2>/dev/null || echo $HOME)/Grabaciones"; mkdir -p "$d"; wf-recorder -f "$d/$(date +%Y-%m-%d_%H-%M-%S).mp4"; }') },
    { "texto-qr", "Capturas", S .. " + SHIFT + T", nil, "Texto o QR de una zona", aunori("captura texto") },
    { "color", "Capturas", S .. " + SHIFT + C", nil, "Selector de color", aunori("captura color", "hyprpicker -a") },
    -- Ventanas
    { "cerrar", "Ventanas", S .. " + Q", nil, "Cerrar", dsp.window.close() },
    { "flotante", "Ventanas", S .. " + SHIFT + V", nil, "Flotante", flotar },
    { "completa", "Ventanas", S .. " + F", nil, "Pantalla completa", dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }) },
    { "maximizar", "Ventanas", S .. " + SHIFT + F", nil, "Maximizar", dsp.window.fullscreen({ mode = "maximized", action = "toggle" }) },
    { "division", "Ventanas", S .. " + J", nil, "Cambiar división", dsp.layout("togglesplit") },
    { "alt-tab", "Ventanas", "ALT + Tab", "Alt + Tab · Alt + Shift + Tab", "Cambiar de ventana", f(ventana_entrar, 1) },
    { "alt-tab-atras", "Ventanas", "ALT + SHIFT + Tab", nil, nil, f(ventana_entrar, -1) },
    { "redimensionar", "Ventanas", S .. " + SHIFT + R", nil, "Redimensionar con flechas", dsp.submap("aunori-redimensionar") },
    { "otra-pantalla-izq", "Ventanas", S .. " + CTRL + SHIFT + left", "Super + Ctrl + Shift + ←/→", "A la otra pantalla", f(a_pantalla, -1) },
    { "otra-pantalla-der", "Ventanas", S .. " + CTRL + SHIFT + right", nil, nil, f(a_pantalla, 1) },
    { "arrastrar", "Ventanas", S .. " + mouse:272", "Super + clic izq.", "Arrastrar", dsp.window.drag(), { mouse = true } },
    { "redimensionar-raton", "Ventanas", S .. " + mouse:273", "Super + clic der.", "Redimensionar", dsp.window.resize(), { mouse = true } },
    -- Escritorios
    { "inicio", "Escritorios", S .. " + 0", nil, "Inicio", E.inicio },
    { "a-libre", "Ventanas", S .. " + SHIFT + 0", nil, "Mandar la ventana a Libre (o, desde Libre, regresarla)", f(E.a_libre) },
    -- Super + Ctrl + ←/→ escritorios; Super + Ctrl + ↑/↓ entornos; Super + flechas, el foco
    { "anterior", "Escritorios", S .. " + CTRL + left", "Super + Ctrl + ←/→", "Escritorio anterior o siguiente; tras el último crea uno (si estás en uno vacío, vuelve al primero)", f(E.paso, -1) },
    { "siguiente", "Escritorios", S .. " + CTRL + right", nil, nil, f(E.paso, 1) },
    { "volver", "Escritorios", S .. " + code:49", "Super + º", "Volver al escritorio anterior (y regresar)", E.volver },
    { "grupo-anterior", "Escritorios", S .. " + ALT + left", "Super + Alt + ←/→", "Inicio, lo que tengas abierto y Libre, en bucle", f(E.grupo_paso, -1) },
    { "grupo-siguiente", "Escritorios", S .. " + ALT + right", nil, nil, f(E.grupo_paso, 1) },
    { "pasar-grupo-izq", "Escritorios", S .. " + ALT + SHIFT + left", "Super + Alt + Shift + ←/→", "Pasar el grupo entero a la otra pantalla", f(E.pasar_grupo, -1) },
    { "pasar-grupo-der", "Escritorios", S .. " + ALT + SHIFT + right", nil, nil, f(E.pasar_grupo, 1) },
    { "pasar-entorno", "Escritorios", S .. " + SHIFT + P", nil, "Pasar el entorno a la otra pantalla (o intercambiarlas)", f(E.pasar_entorno) },
    { "cerrar-grupo", "Escritorios", S .. " + CTRL + Q", nil, "Cerrar el grupo donde estás (o Libre) y sus ventanas", f(E.cerrar_aqui) },
    { "cerrar-todo", "Escritorios", S .. " + CTRL + SHIFT + Q", nil, "Cerrar todas las apps y grupos y dejar todo limpio", f(E.cerrar_todo) },
    { "lateral-arriba", "Escritorios", S .. " + ALT + up", "Super + Alt + ↑/↓", "Recorrer la barra lateral; al soltar Super, abre el marcado", f(lateral_entrar, "arriba") },
    { "lateral-abajo", "Escritorios", S .. " + ALT + down", nil, nil, f(lateral_entrar, "abajo") },
    { "entorno-arriba", "Escritorios", S .. " + CTRL + up", "Super + Ctrl + ↑/↓", "Entorno anterior o siguiente", f(entorno_entrar, -1) },
    { "entorno-abajo", "Escritorios", S .. " + CTRL + down", nil, nil, f(entorno_entrar, 1) },
    { "muelle", "Shell", S .. " + W", nil, "Foco en el muelle (flechas, Intro, Esc)", shell("muelle", "foco") },
    { "vista", "Escritorios", S .. " + Tab", "Super + Tab · Super + Shift + Tab", "Vista de grupos", f(vista_entrar, 1) },
    { "vista-atras", "Escritorios", S .. " + SHIFT + Tab", nil, nil, f(vista_entrar, -1) },
    { "especial", "Escritorios", S .. " + M", nil, "Escritorio especial", E.especial },
    { "al-especial", "Escritorios", S .. " + SHIFT + M", nil, "Llevar la ventana al especial", E.al_especial },
    { "zoom-mas", "Escritorios", S .. " + mouse_up", "Super + rueda", "Zoom de pantalla", f(acercar, 0.25) },
    { "zoom-menos", "Escritorios", S .. " + mouse_down", nil, nil, f(acercar, -0.25) },
    -- Elemento activo (solo dentro de un grupo)
    { "elemento-tarjeta", "Elemento activo", S .. " + SHIFT + E", nil, "Tarjeta del elemento", shell("shell", "abrir", "elemento") },
    { "elemento-carpeta", "Elemento activo", S .. " + SHIFT + D", nil, "Su carpeta en la app de Archivos", aunori("elemento carpeta") },
    { "elemento-contexto", "Elemento activo", S .. " + SHIFT + I", nil, "Su contexto", aunori("elemento contexto") },
    -- Sistema
    { "deshacer", "Sistema", S .. " + CTRL + Z", nil, "Deshacer lo último que hizo Aunori", aunori("accion deshacer") },
    { "silenciar", "Sistema", S .. " + F1", nil, "Silenciar", tecla("silencio", nil, "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle") },
    { "bajar-vol", "Sistema", S .. " + F2", nil, "Bajar volumen", tecla("volumen", -5, "wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%-"), { repeating = true } },
    { "subir-vol", "Sistema", S .. " + F3", nil, "Subir volumen", tecla("volumen", 5, "wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%+"), { repeating = true } },
    { "laptop", "Sistema", S .. " + F4", nil, "Pantalla de la laptop", aunori("pantalla interna alternar") },
    { "microfono", "Sistema", S .. " + F5", nil, "Silenciar micrófono", tecla("microfono", nil, "wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle") },
    { "red", "Sistema", S .. " + F6", nil, "Ajustes › Red", shell("shell", "ajustes", "red", "") },
    { "energia", "Sistema", S .. " + F7", nil, "Siguiente perfil de energía", aunori("energia siguiente") },
    { "bajar-brillo", "Sistema", S .. " + F9", nil, "Bajar brillo", tecla("brillo", -5, "brightnessctl -c backlight -n2 set 5%-"), { repeating = true } },
    { "subir-brillo", "Sistema", S .. " + F10", nil, "Subir brillo", tecla("brillo", 5, "brightnessctl -c backlight set 5%+"), { repeating = true } },
    { "luz-nocturna", "Sistema", S .. " + F11", nil, "Luz nocturna", aunori("pantalla luz-nocturna alternar") },
    { "reproducir", "Sistema", S .. " + F12", nil, "Reproducir o pausar", tecla("medios", "alternar", "playerctl play-pause") },
    { "cancion-siguiente", "Sistema", S .. " + SHIFT + F12", nil, "Canción siguiente", tecla("medios", "siguiente", "playerctl next") },
    { "cancion-anterior", "Sistema", S .. " + CTRL + F12", nil, "Canción anterior", tecla("medios", "anterior", "playerctl previous") },
}

-- Flechas: foco entre ventanas y mover en el mosaico (una fila cada uno)
for i, dir in ipairs({ "left", "right", "up", "down" }) do
    local primera = i == 1
    table.insert(SISTEMA, { "foco-" .. dir, "Ventanas", S .. " + " .. dir, primera and "Super + flechas" or nil,
                            primera and "Foco a la ventana de ese lado (en el borde, al escritorio de al lado)" or nil, f(E.foco_lado, dir) })
    table.insert(SISTEMA, { "mover-" .. dir, "Ventanas", S .. " + SHIFT + " .. dir, primera and "Super + Shift + flechas" or nil,
                            primera and "Mover la ventana (en el borde, al escritorio de al lado)" or nil,
                            (dir == "left" or dir == "right") and f(E.mover_lado, dir == "right" and 1 or -1) or dsp.window.move({ direction = dir }) })
end

-- Rangos de 1…9 (una fila cada uno en atajos.json)
local RANGOS = {
    { "escritorio", "Escritorios", S .. " + %d", "Super + 1…9", "Escritorio 1…9 del grupo (desde Inicio, Libre)", function(n) return f(E.escritorio, n) end },
    { "llevar", "Escritorios", S .. " + SHIFT + %d", "Super + Shift + 1…9", "Llevar la ventana y seguirla", function(n) return f(E.mover, n, true) end },
    { "enviar", "Escritorios", S .. " + ALT + %d", "Super + Alt + 1…9", "Llevar la ventana sin mover la vista", function(n) return f(E.mover, n, false) end },
}
local RANGO_APPS = { "elemento-app", "Elemento activo", S .. " + CTRL + %d", "Super + Ctrl + 1…3", "Su primera, segunda o tercera app",
                     function(n) return aunori("elemento app " .. n) end, 3 }

-- Teclas multimedia: hacen lo mismo que su par, con la pantalla bloqueada; no se editan
local MULTIMEDIA = {
    { "XF86AudioMute", "silenciar" }, { "XF86AudioLowerVolume", "bajar-vol" }, { "XF86AudioRaiseVolume", "subir-vol" },
    { "XF86AudioMicMute", "microfono" }, { "XF86MonBrightnessDown", "bajar-brillo" }, { "XF86MonBrightnessUp", "subir-brillo" },
    { "XF86AudioPlay", "reproducir" }, { "XF86AudioNext", "cancion-siguiente" }, { "XF86AudioPrev", "cancion-anterior" },
    -- Los audífonos Bluetooth mandan «pausa» al cambiar a modo de llamada: solo pausa, nunca reanuda (13 §10.2)
    { "XF86AudioPause", "reproducir", tecla("medios", "pausa", "playerctl -a pause") },
    { "XF86AudioStop", "reproducir", tecla("medios", "pausa", "playerctl -a pause") },
}
-- Las demás teclas especiales hacen lo que llevan dibujado; con la pantalla bloqueada, nada. Un id de la lista o su
-- acción. F23 a secas es «touchpad apagado»; con Super + Shift es la de Copilot (ASISTENTE_ESPECIALES)
local function luz_teclado(que) return aunori("pantalla luz-teclado " .. que) end
local ESPECIALES = {
    { "XF86TouchpadToggle", f(function() AUNORI.entrada.touchpad() end), { ignore_mods = true } },
    { S .. " + CTRL + F24", f(function() AUNORI.entrada.touchpad() end) },
    { "XF86TouchpadOn", f(function() AUNORI.entrada.touchpad(true) end) }, { "XF86TouchpadOff", f(function() AUNORI.entrada.touchpad(false) end) },
    { "XF86KbdBrightnessUp", luz_teclado("subir"), { repeating = true } }, { "XF86KbdBrightnessDown", luz_teclado("bajar"), { repeating = true } },
    { "XF86KbdLightOnOff", luz_teclado("alternar") },
    { "XF86Display", "modos" }, { "XF86ScreenSaver", "bloquear" }, { "XF86Tools", "ajustes" }, { "XF86Search", "apps" },
    { "XF86DoNotDisturb", "no-molestar" }, { "XF86SelectiveScreenshot", "captura-zona" },
    { "XF86WWW", "rol-navegador" }, { "XF86HomePage", "rol-navegador" }, { "XF86AudioMedia", "rol-musica" },
    { "XF86MyComputer", "rol-archivos" }, { "XF86Explorer", "rol-archivos" }, { "XF86Calculator", "rol-calculadora" }, { "XF86Mail", "rol-correo" },
}

-- ── Propuestos y roles (09 §5.5) ─────────────────────────────────────────────────────
-- Valores de fábrica; personal/atajos.lua (lo escribe el motor) los cambia.
local ROLES = {
    { "terminal", "Terminal", S .. " + K", { "kitty" } },
    { "archivos", "Archivos", S .. " + D", { "dolphin", "nautilus", "thunar" } },
    { "navegador", "Navegador", S .. " + Z", { "zen-browser", "firefox", "google-chrome-stable", "brave", "chromium", "vivaldi-stable", "librewolf", "microsoft-edge-stable", "opera" } },   -- Zen es el de Aunori
    { "navegador2", "Segundo navegador", S .. " + SHIFT + B", { "chromium", "google-chrome-stable", "brave" } },
    { "codigo", "Código", S .. " + C", { "code", "codium", "zeditor", "cursor" } },
    { "notas", "Notas", S .. " + O", { "obsidian" } },
    { "mensajes", "Mensajes", S .. " + U", { "telegram-desktop", "signal-desktop", "discord" } },   -- Super + W es el muelle
    { "juegos", "Juegos", S .. " + S", { "steam" } },
    { "monitor", "Monitor del sistema", S .. " + G", { "missioncenter", "plasma-systemmonitor", "gnome-system-monitor" } },
    -- Roles sin tecla de fábrica: los usan los muelles de las plantillas (06 §2)
    { "pdf", "PDF", false, { "okular", "papers", "evince", "zathura" } },
    { "imagenes", "Imágenes", false, { "gwenview", "loupe", "eog", "ristretto" } },
    { "video", "Video", false, { "mpv", "haruna", "celluloid", "vlc" } },
    { "musica", "Música", false, { "spotify", "elisa", "amberol", "rhythmbox" } },
    { "correo", "Correo", false, { "thunderbird", "geary", "evolution", "kmail" } },
    { "calculadora", "Calculadora", false, { "kcalc", "gnome-calculator", "qalculate-gtk", "qalculate-qt" } },
}
local PROPUESTOS = {
    { "portapapeles", "Portapapeles", S .. " + V", shell("shell", "alternar", "portapapeles") },
    { "editar-inicio", "Editar Inicio", S .. " + E", shell("inicio", "editar") },
}
local ACCIONES = {   -- acciones de Aunori para atajos propios (09 §5.4)
    portapapeles = shell("shell", "alternar", "portapapeles"), captura = aunori("captura zona", CAP .. 'g="$(slurp)" && grim -g "$g" "$f" && wl-copy < "$f"'),
    centro = shell("shell", "alternar", "centro"), calendario = shell("shell", "alternar", "calendario"),
    ["no-molestar"] = aunori("avisos no-molestar alternar"), ["luz-nocturna"] = aunori("pantalla luz-nocturna alternar"),
    ["editar-inicio"] = shell("inicio", "editar"), ["siguiente-paisaje"] = aunori("apariencia paisaje siguiente"),
    ajustes = shell("shell", "abrir", "ajustes"), bloquear = bloquear,
}

local function en_path(bin)
    if not bin or bin == "" then return false end
    if bin:sub(1, 2) == "~/" then return B.existe((os.getenv("HOME") or "") .. bin:sub(2)) end
    if bin:sub(1, 1) == "/" then return B.existe(bin) end
    for dir in (os.getenv("PATH") or "/usr/bin"):gmatch("[^:]+") do
        if B.existe(dir .. "/" .. bin) then return true end
    end
    return false
end

local function tiene_tecla(t) return type(t) == "string" and t ~= "" end

-- "SUPER + SHIFT + B" → "Super + Shift + B"
local NOMBRES = { SUPER = "Super", SHIFT = "Shift", CTRL = "Ctrl", ALT = "Alt", space = "Espacio",
                  left = "←", right = "→", up = "↑", down = "↓", Escape = "Esc", Print = "Impr Pant", period = "." }
local function ver(teclas)
    local p = {}
    for t in teclas:gmatch("[^+%s]+") do p[#p + 1] = NOMBRES[t] or t end
    return table.concat(p, " + ")
end

-- ── Registrar y exportar ─────────────────────────────────────────────────────────────

-- Cada atajo pulsado queda en ~/.local/state/aunori/hypr.log: así se sabe qué llegó y qué falló.
-- Las teclas repetidas (volumen, brillo, rueda) no escriben en disco en cada paso; solo los errores.
local function con_diario(teclas, accion, repetir)
    return function()
        if not repetir then B.anotar("tecla " .. teclas) end
        local ok, err
        if type(accion) == "function" then ok, err = pcall(accion) else ok, err = pcall(hl.dispatch, accion) end
        if not ok then B.anotar("  falló: " .. tostring(err)) end
    end
end

local function registrar(teclas, accion, opts)
    local repetir = (opts and opts.repeating) or teclas:find("mouse_", 1, true) ~= nil
    if not (opts and opts.mouse) and accion then accion = con_diario(teclas, accion, repetir) end
    local ok, h = pcall(hl.bind, teclas, accion, opts)
    if ok then return h end
    B.anotar("atajo «" .. teclas .. "»: " .. tostring(h))
end

local function fila(t) A.exportados[#A.exportados + 1] = t end

local function limpiar_legado()
    if not (antes_atajos and not antes_atajos.sistema_manejadores and hl.unbind) then return end
    local vistos = {}
    local function quitar(k)
        if not vistos[k] then vistos[k] = true; pcall(hl.unbind, k) end
    end
    for _, k in ipairs({ "Tab", "SHIFT + Tab", "left", "right", "up", "down", "Return", "Delete", "Escape",
                         "Super_L", "Super_R", "Alt_L", "Alt_R", "SUPER + CTRL + ALT + SHIFT + F24" }) do
        quitar(k)
    end
    for _, tabla in ipairs({ SISTEMA, ASISTENTE }) do for _, a in ipairs(tabla) do
        local lista = type(a[3]) == "table" and a[3] or { a[3] }
        for _, t in ipairs(lista) do quitar(t) end
    end end
    for _, r in ipairs(RANGOS) do for n = 1, 9 do quitar(string.format(r[3], n)) end end
    for n = 1, RANGO_APPS[7] do quitar(string.format(RANGO_APPS[3], n)) end
    for _, l in ipairs({ MULTIMEDIA, ESPECIALES, ASISTENTE_ESPECIALES }) do for _, m in ipairs(l) do quitar(m[1]) end end
end

local function sistema()
    limpiar_legado()
    registrar_submapas()
    local function reg_sys(t, acc, opts)
        local h = registrar(t, acc, opts)
        if h then A.sistema_manejadores[#A.sistema_manejadores + 1] = h end
    end
    local ultima_fila, filas_dir = nil, {}
    for _, a in ipairs(SISTEMA) do
        local id, cat, teclas, vista_t, nombre, accion, opts = table.unpack(a, 1, 7)
        accion = resolver(accion)
        local lista = type(teclas) == "table" and teclas or { teclas }
        for _, t in ipairs(lista) do reg_sys(t, accion, opts) end
        local grupo = id:match("^(foco)%-") or id:match("^(mover)%-")
        if nombre then
            local f_nueva = { id = id, origen = "sistema", categoria = cat, teclas = vista_t or ver(lista[1]),
                              raw = { table.unpack(lista) }, nombre = nombre, activo = true }
            fila(f_nueva)
            ultima_fila = f_nueva
            if grupo then filas_dir[grupo] = f_nueva end
        elseif grupo and filas_dir[grupo] then
            for _, t in ipairs(lista) do filas_dir[grupo].raw[#filas_dir[grupo].raw + 1] = t end
        elseif ultima_fila then
            for _, t in ipairs(lista) do ultima_fila.raw[#ultima_fila.raw + 1] = t end
        end
        A.por_id = A.por_id or {}
        A.por_id[id] = { accion = accion, opts = opts }
    end
    for _, r in ipairs(RANGOS) do
        local raw = {}
        for n = 1, 9 do
            local t = string.format(r[3], n)
            raw[#raw + 1] = t
            reg_sys(t, resolver(r[6](n)))
        end
        fila({ id = r[1], origen = "sistema", categoria = r[2], teclas = r[4], raw = raw, nombre = r[5], activo = true })
    end
    local raw_apps = {}
    for n = 1, RANGO_APPS[7] do
        local t = string.format(RANGO_APPS[3], n)
        raw_apps[#raw_apps + 1] = t
        reg_sys(t, resolver(RANGO_APPS[6](n)))
    end
    fila({ id = RANGO_APPS[1], origen = "sistema", categoria = RANGO_APPS[2], teclas = RANGO_APPS[4], raw = raw_apps, nombre = RANGO_APPS[5], activo = true })
    for _, m in ipairs(MULTIMEDIA) do
        local par = A.por_id[m[2]]
        reg_sys(m[1], m[3] and resolver(m[3]) or par.accion, { locked = true, repeating = (par.opts or {}).repeating })
    end
    for _, m in ipairs(ESPECIALES) do
        local id = type(m[2]) == "string" and m[2]
        reg_sys(m[1], id and function() if not A.correr(id) then B.pildora("No hay apps instaladas para esto") end end or resolver(m[2]), m[3])
    end
    -- Bloq Mayús: no consume la tecla, solo avisa al shell para mostrar la píldora y el toque suave
    reg_sys("Caps_Lock", function() B.shell("isla", "mayus") end, { release = true, non_consuming = true, ignore_mods = true })
    -- Gestos (09 §5.6): 3 dedos a los lados, arriba y abajo
    function A._gesto_vista(d) vista_entrar(d) end
    if not (antes_atajos and antes_atajos.gestos_listos) then
        pcall(hl.gesture, { fingers = 3, direction = "left", action = function() AUNORI.escritorios.paso(1) end })
        pcall(hl.gesture, { fingers = 3, direction = "right", action = function() AUNORI.escritorios.paso(-1) end })
        pcall(hl.gesture, { fingers = 3, direction = "up", action = function() AUNORI.atajos._gesto_vista(1) end })
        pcall(hl.gesture, { fingers = 3, direction = "down", action = function() AUNORI.escritorios.especial() end })
    end
    A.gestos_listos = true
end

-- Lo que cambia la persona: se quita y se vuelve a registrar al recargar
local function personales()
    for _, h in ipairs(A.manejadores) do pcall(function() h:remove() end) end
    A.manejadores = {}
    A.por_id = A.por_id or {}
    for _, r in ipairs(ROLES) do A.por_id["rol-" .. r[1]] = nil end
    for _, x in ipairs(PROPUESTOS) do A.por_id[x[1]] = nil end
    for k in pairs(A.por_id) do if k:sub(1, 7) == "propio-" then A.por_id[k] = nil end end
    local d = B.leer_datos(B.rutas.config .. "/aunori/personal/atajos.lua") or {}
    local roles, prop, propios = d.roles or {}, d.propuestos or {}, d.propios or {}
    local function poner(teclas, accion, id)
        local h = registrar(teclas, accion)
        if h then A.manejadores[#A.manejadores + 1] = h end
        if id then A.por_id[id] = { accion = accion } end
    end

    for _, r in ipairs(ROLES) do
        local id, nombre, tecla, candidatos = table.unpack(r)
        local p = roles[id] or {}
        local app = p.app
        if not app then for _, c in ipairs(candidatos) do if en_path(c) then app = c break end end end
        local hay = app and en_path(app:match("^%S+"))
        if p.tecla ~= nil then tecla = tiene_tecla(p.tecla) and p.tecla or false end
        local con_tecla = tiene_tecla(tecla)
        local activo = p.activo ~= false and hay
        if activo and con_tecla then poner(tecla, abrir_aqui(app), "rol-" .. id)
        elseif activo then A.por_id["rol-" .. id] = { accion = abrir_aqui(app) } end
        fila({ id = "rol-" .. id, origen = "propuesto", categoria = "Propuestos", teclas = con_tecla and ver(tecla) or "",
               raw = con_tecla and { tecla } or {},
               nombre = "Rol " .. nombre, detalle = hay and app or "(sin app instalada)", app = app, activo = activo == true })
    end
    for _, x in ipairs(PROPUESTOS) do
        local id, nombre, tecla, accion = table.unpack(x)
        accion = resolver(accion)
        local p = prop[id] or {}
        if p.tecla ~= nil then tecla = tiene_tecla(p.tecla) and p.tecla or false end
        local con_tecla = tiene_tecla(tecla)
        local activo = p.activo ~= false and con_tecla
        if activo then poner(tecla, accion, id) end
        fila({ id = id, origen = "propuesto", categoria = "Propuestos", teclas = con_tecla and ver(tecla) or "",
               raw = con_tecla and { tecla } or {}, nombre = nombre, activo = activo })
    end
    for i, x in ipairs(propios) do
        local accion, detalle, activo = nil, x.valor, true
        if x.tipo == "app" then
            activo = en_path(tostring(x.valor):match("^%S+") or "")
            accion = abrir_aqui(x.valor)
            if not activo then detalle = "(sin app instalada)" end
        elseif x.tipo == "carpeta" or x.tipo == "web" then accion = function() hl.exec_cmd("gio open " .. B.q(x.valor)) end
        elseif x.tipo == "accion" then accion = resolver(ACCIONES[x.valor])
        end
        local con_tecla = tiene_tecla(x.tecla)
        activo = activo and accion ~= nil and con_tecla
        if activo then poner(x.tecla, accion, "propio-" .. i) end
        fila({ id = "propio-" .. i, origen = "propio", categoria = "Propios", teclas = con_tecla and ver(x.tecla) or "",
               raw = con_tecla and { x.tecla } or {},
               nombre = x.nombre or detalle, detalle = detalle, tipo = x.tipo, activo = activo })
    end
end

-- «SUPER + SHIFT + space» y «shift + super + Espacio» son la misma combinación
local function combinacion(t)
    local p = {}
    for x in t:lower():gmatch("[^+%s]+") do p[#p + 1] = x == "espacio" and "space" or x end
    table.sort(p)
    return table.concat(p, "+")
end

-- Las del asistente (13 §13.1): sin él, o apagado, no se registran ni salen en la lista, y Super + Espacio queda libre. Si un
-- atajo de la persona tomó esa tecla mientras, manda el suyo: la fila lo dice
local function del_asistente()
    for _, a in ipairs(ASISTENTE) do A.por_id[a[1]] = nil end
    if AUNORI.datos.asistente == false then return end
    local tomadas = {}
    for i = A.base_sistema + 1, #A.exportados do
        local f = A.exportados[i]
        if f.activo then for _, t in ipairs(f.raw) do tomadas[combinacion(t)] = f.nombre end end
    end
    local function poner(t, id)
        local soltar = id ~= "escribirle" and { function() hl.exec_cmd("aunori-asistente tecla arriba") end, { release = true } } or nil
        for _, b in ipairs({ { A.por_id[id].accion }, soltar }) do
            local h = registrar(t, b[1], b[2])
            if h then A.manejadores[#A.manejadores + 1] = h end
        end
    end
    for i, a in ipairs(ASISTENTE) do
        local id, cat, t, _, nombre, accion = table.unpack(a, 1, 6)
        local otro = tomadas[combinacion(t)]
        A.por_id[id] = { accion = accion }
        if not otro then poner(t, id) end
        -- en la lista, tras el menú de apps
        table.insert(A.exportados, 1 + i, { id = id, origen = "sistema", categoria = cat, teclas = otro and "" or ver(t), raw = otro and {} or { t },
                                            nombre = nombre, detalle = otro, activo = not otro })
    end
    for _, e in ipairs(ASISTENTE_ESPECIALES) do poner(e[1], e[2]) end
end

-- Correr un atajo por su id, como si se pulsara (el shell y las pruebas)
function A.correr(id)
    local a = (A.por_id or {})[id]
    if not a then return false end
    if type(a.accion) == "function" then a.accion() else hl.dispatch(a.accion) end
    return true
end

function A.exportar()
    local salida = { version = 1, generado = os.date("%Y-%m-%dT%H:%M:%S"), atajos = A.exportados }
    B.escribir(B.rutas.cache .. "/aunori/atajos.json", B.json(salida) .. "\n")
end

-- Lo llama el motor tras escribir personal/atajos.lua (09 §5.3), y al encender o apagar el asistente
local filas_sistema = {}
function A.recargar()
    A.exportados = table.move(filas_sistema, 1, #filas_sistema, 1, {})
    A.base_sistema = #filas_sistema
    personales()
    del_asistente()
    A.con_asistente = AUNORI.datos.asistente
    A.exportar()
end
-- Los datos cambiaron (cada paso del tema, un ajuste): solo si es el asistente el que cambió
function A.asistente_al_dia() if A.con_asistente ~= AUNORI.datos.asistente then A.recargar() end end

-- El muelle y el buscador abren igual que los atajos: aquí, y en ventana nueva si la app es de una sola instancia
function A.abrir(app) abrir_aqui(app)() end
-- lanzar tal cual (un juego, una dirección steam://…): nunca enfoca otra ventana de la misma app
function A.lanzar(orden, clase) if orden and orden ~= "" then ejecutar_aqui(orden, clase) end end
-- «Ventana nueva aquí» y clic medio: siempre otra ventana
function A.nueva(app) if app and app ~= "" then ventana_nueva(app) end end
-- El asistente toma Esc (y Enter al confirmar) solo mientras escucha o pregunta (13 §10.2 y §11).
-- Lo llama el servicio: hyprctl eval 'AUNORI.atajos.asistente_teclas("escuchar"|"confirmar"|"")'
local teclas_asistente = (antes_atajos and antes_atajos.teclas_asistente) or {}
for _, h in ipairs(teclas_asistente) do pcall(function() h:remove() end) end
A.teclas_asistente = {}
function A.asistente_teclas(modo)
    for _, h in ipairs(A.teclas_asistente) do pcall(function() h:remove() end) end
    A.teclas_asistente = {}
    local function poner(t, orden)
        local ok, h = pcall(hl.bind, t, function() hl.exec_cmd("aunori-asistente " .. orden) end, {})
        if ok and h then A.teclas_asistente[#A.teclas_asistente + 1] = h end
    end
    if modo == "escuchar" then poner("Escape", "cancelar") end
    if modo == "confirmar" then
        poner("Escape", "confirmar no")
        poner("Return", "confirmar si")
    end
end

AUNORI.atajos = A
sistema()
filas_sistema = A.exportados
A.recargar()
