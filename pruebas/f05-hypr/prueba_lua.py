# SPDX-License-Identifier: GPL-3.0-or-later
"""F5: pruebas unitarias de los módulos Lua (hypr/lua/00–09) con un entorno hl simulado."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f05-lua-"))
for d in ("home", "config/aunori/personal", "cache/aunori/hypr", "state/aunori", "run/aunori"):
    (T / d).mkdir(parents=True, exist_ok=True)
os.chmod(T / "run", 0o700)

LUA_HARNESS = r'''
local REPO = os.getenv("AUNORI_REPO")
local T = os.getenv("AUNORI_TMP")

local bien, total = 0, 0
local function es(nombre, cond)
    total = total + 1
    if cond then
        bien = bien + 1
    else
        io.stderr:write("  falla: " .. nombre .. "\n")
    end
end

-- Stub de hl configurable
local estado = {
    monitors = {
        { id = 1, name = "eDP-9", width = 1600, height = 1000, scale = 1, x = 0, y = 0, refresh_rate = 60, transform = 0, focused = true, active_workspace = { id = 1001 }, reserved = {} },
        { id = 2, name = "DP-9", width = 1920, height = 1080, scale = 1, x = 1600, y = 0, refresh_rate = 60, transform = 0, focused = false, active_workspace = { id = 201001 }, reserved = {} },
    },
    workspaces = {},
    windows = {},
    active_window = nil,
    submap = "",
    keys_down = {},
    configs = {},
    curves = {},
    anims = {},
    layer_rules = {},
    window_rules = {},
    monitor_rules = {},
    workspace_rules = {},
    binds = {},
    timers = {},
    subs = {},
    dispatches = {},
    execs = {},
    exec_reglas = {},
    envs = {},
    zoom = 1,
    aparatos = { { name = "abc0001:00-touchpad", type = "pointer" }, { name = "abc0001:00-mouse", type = "pointer" }, { name = "un-teclado", type = "keyboard" } },
    aparato = {},
}

local function clone(t)
    if type(t) ~= "table" then return t end
    local r = {}
    for k, v in pairs(t) do r[k] = clone(v) end
    return r
end

hl = {
    dsp = setmetatable({
        submap = function(s) return { kind = "submap", s = s } end,
        layout = function(s) return { kind = "layout", s = s } end,
        focus = function(t) return { kind = "focus", t = t } end,
        send_shortcut = function(t) return { kind = "send_shortcut", t = t } end,
        event = function(s) return { kind = "evento", s = s } end,
        window = {
            close = function(t) return { kind = "wclose", t = t } end,
            float = function(t) return { kind = "wfloat", t = t } end,
            resize = function(t) return { kind = "wresize", t = t } end,
            center = function() return { kind = "wcenter" } end,
            move = function(t) return { kind = "wmove", t = t } end,
            fullscreen = function(t) return { kind = "wfs", t = t } end,
            bring_to_top = function(t) return { kind = "wtop", t = t } end,
            drag = function() return { kind = "wdrag" } end,
        },
        workspace = {
            toggle_special = function(s) return { kind = "special", s = s } end,
        },
    }, {}),
    on = function(ev, fn)
        local sub = { ev = ev, fn = fn, remove = function() end }
        estado.subs[ev] = estado.subs[ev] or {}
        table.insert(estado.subs[ev], fn)
        return sub
    end,
    env = function(k, v) estado.envs[k] = v end,
    exec_cmd = function(c, r) table.insert(estado.execs, c); table.insert(estado.exec_reglas, r or false) end,
    config = function(t)
        table.insert(estado.configs, t)
        if t.cursor and t.cursor.zoom_factor then estado.zoom = t.cursor.zoom_factor end
    end,
    get_config = function(k)
        if k == "cursor:zoom_factor" then return estado.zoom end
        return nil
    end,
    curve = function(n, spec) estado.curves[n] = spec end,
    animation = function(spec) table.insert(estado.anims, spec) end,
    layer_rule = function(r) table.insert(estado.layer_rules, r) end,
    window_rule = function(r) table.insert(estado.window_rules, r) end,
    monitor = function(r) table.insert(estado.monitor_rules, r) end,
    workspace_rule = function(r) table.insert(estado.workspace_rules, r) end,
    define_submap = function(name, fn) estado.modo_al_definir = name; fn(); estado.modo_al_definir = nil end,
    bind = function(teclas, accion, opts)
        local h = { teclas = teclas, accion = accion, opts = opts, removed = false, modo = estado.modo_al_definir or "", remove = function(self) self.removed = true end }
        table.insert(estado.binds, h)
        return h
    end,
    gesture = function() end,
    get_devices = function() return estado.aparatos end,
    device = function(t) estado.aparato[t.name] = t.enabled end,
    timer = function(fn, opts)
        local item = { fn = fn, opts = opts }
        table.insert(estado.timers, item)
        return item
    end,
    get_monitors = function() return estado.monitors end,
    get_monitor = function(n) for _, m in ipairs(estado.monitors) do if m.name == n then return m end end end,
    get_active_monitor = function()
        for _, m in ipairs(estado.monitors) do if m.focused then return m end end
        return estado.monitors[1]
    end,
    get_workspaces = function() return estado.workspaces end,
    get_workspace_windows = function(id)
        local l = {}
        for _, w in ipairs(estado.windows) do
            if w.workspace and w.workspace.id == id then l[#l + 1] = w end
        end
        return l
    end,
    get_windows = function() return estado.windows end,
    get_active_window = function() return estado.active_window end,
    get_active_workspace = function()
        local m = hl.get_active_monitor()
        return m and m.active_workspace or nil
    end,
    get_current_submap = function() return estado.submap end,
    is_key_down = function(k) return estado.keys_down[k] == true end,
    dispatch = function(cmd)
        table.insert(estado.dispatches, cmd)
        if type(cmd) ~= "table" then return end
        if cmd.kind == "submap" then
            estado.submap = (cmd.s == "reset") and "" or cmd.s
        elseif cmd.kind == "focus" and cmd.t then
            if cmd.t.monitor then
                for _, m in ipairs(estado.monitors) do m.focused = (m.name == cmd.t.monitor) end
            elseif cmd.t.workspace then
                local m = hl.get_active_monitor()
                if m then m.active_workspace = { id = cmd.t.workspace } end
            end
        elseif cmd.kind == "wmove" and cmd.t and cmd.t.window and cmd.t.workspace then
            local addr = cmd.t.window:gsub("^address:", "")
            for _, w in ipairs(estado.windows) do
                if w.address == addr then w.workspace = { id = cmd.t.workspace } end
            end
            if cmd.t.follow then
                local m = hl.get_active_monitor()
                if m then m.active_workspace = { id = cmd.t.workspace } end
            end
        elseif cmd.kind == "wclose" and cmd.t and cmd.t.window then
            local addr = cmd.t.window:gsub("^address:", "")
            for i = #estado.windows, 1, -1 do
                if estado.windows[i].address == addr then table.remove(estado.windows, i) end
            end
        end
    end,
}

-- ¿Se le pidió esto a la interfaz por «qs ipc call»? (en las pruebas no hay interfaz viva, salvo donde se dice)
local function pedido(...)
    local p = {}
    for i, x in ipairs({ ... }) do p[i] = "'" .. tostring(x) .. "'" end
    local quiere, todo = "ipc call " .. table.concat(p, " "), table.concat(estado.execs, "\n")
    return (todo:gsub("'\\''", "'")):find(quiere, 1, true) ~= nil
end

-- Una tecla de verdad: como Hyprland, corre TODOS los atajos del modo actual que coincidan (con ignore_mods,
-- las teclas modificadoras no cuentan). mods: { "SUPER", "SHIFT" }
local function pulsar(tecla, mods)
    local function orden(l) local c = {}; for _, m in ipairs(l) do c[#c + 1] = m:upper() end; table.sort(c); return table.concat(c, "+") end
    local modo = estado.submap
    for _, b in ipairs(estado.binds) do
        local p = {}
        for t in tostring(b.teclas):gmatch("[^+%s]+") do p[#p + 1] = t end
        local k = table.remove(p)
        local o = b.opts or {}
        if not b.removed and b.modo == modo and k == tecla and not o.release and (o.ignore_mods or orden(p) == orden(mods or {})) then
            if type(b.accion) == "function" then b.accion() else hl.dispatch(b.accion) end
        end
    end
end

-- 0. Carga sin datos.lua
os.remove(T .. "/cache/aunori/hypr/datos.lua")
os.remove(T .. "/state/aunori/hypr.log")
os.execute("rmdir " .. T .. "/state/aunori 2>/dev/null || true")
AUNORI = { dir = REPO .. "/hypr", subs = {}, on = function(ev, fn) return hl.on(ev, fn) end }

dofile(REPO .. "/hypr/lua/00-base.lua")
AUNORI.base.anotar("prueba-crea-dir")
es("00-base: crea state/aunori si falta", AUNORI.base.existe(T .. "/state/aunori/hypr.log"))

-- Rotación ~1 MB
local fbig = io.open(T .. "/state/aunori/hypr.log", "w")
fbig:write(string.rep("x", 1024 * 1024 + 10))
fbig:close()
AUNORI.base.anotar("despues-rotar")
es("00-base: rota hypr.log a .1", AUNORI.base.existe(T .. "/state/aunori/hypr.log.1") and #AUNORI.base.leer(T .. "/state/aunori/hypr.log") < 200)

-- 04-animaciones sin curvas -> fallback "default"
dofile(REPO .. "/hypr/lua/04-animaciones.lua")
es("04-animaciones: fallback bezier default", estado.anims[1] and estado.anims[1].bezier == "default")

-- Carga datos completos para el resto
AUNORI.datos = {
    version = 1,
    entorno = { { "XCURSOR_SIZE", "24" } },
    cursor = { tema = "Bibata-Modern-Amber", tamano = 32 },
    teclado = { layout = "latam" },
    entrada = {},
    zoom = 2.0,
    pantallas = { { nombre = "eDP-9", modo = "highrr", posicion = "auto", escala = "auto" } },
    curvas = { entra = { 0.2, 0, 0.2, 1 }, sale = { 0.4, 0, 1, 1 }, calma = { 0.4, 0, 0.2, 1 } },
    tiempos = { abrir_ventana = 380, cerrar_ventana = 200, mover_ventana = 320, escritorio = 380, entorno = 300, especial = 360, capas = 220, borde = 300, hover = 120, reducido = 150 },
    reducido = false,
    efectos = "ninguno",
    desenfoque = { enabled = true, size = 10, passes = 3, contrast = 1.06, brightness = 0.90, vibrancy = 0.25, noise = 0.014 },
    ventanas = { radio = 18, rounding_power = 3.2, borde = 2, angulo_borde = 45, hueco_dentro = 5, hueco_fuera = 10, sombra_alfa = "88", sombra_alcance = 12, sombra_potencia = 3 },
    mapa = { entornos = { { numero = 1, nombre = "Personal", activo = true }, { numero = 2, nombre = "Trabajo", activo = true } }, grupos = { { e = 1, p = 1, sigla = "PR", orden = 1, borde = { "rgba(111111ff)", "rgba(222222ff)" } } }, ultimo = 1 },
    colores = { borde_activo = { "rgba(aaaaaaaa)", "rgba(bbbbbbbb)" }, borde_inactivo = "rgba(333333ff)", sombra = "rgba(00000088)", fondo = "rgba(111111ff)" },
}

-- 01-pantallas
estado.monitor_rules = {}
dofile(REPO .. "/hypr/lua/01-pantallas.lua")
es("01-pantallas: siempre emite fallback output=''", #estado.monitor_rules == 2 and estado.monitor_rules[2].output == "")
-- Reaplicar sin ser primera carga con highrr/auto: no debe anotar mismatch
local antes_log = AUNORI.base.leer(T .. "/state/aunori/hypr.log") or ""
AUNORI.pantallas.aplicar()
local despues_log = AUNORI.base.leer(T .. "/state/aunori/hypr.log") or ""
es("01-pantallas: igual() acepta highrr/auto sin warning", antes_log == despues_log)
-- Un monitor en vertical: el giro va siempre en su regla (sin él, Hyprland se queda con el de antes)
do
    local antes, reglas = AUNORI.datos.pantallas, estado.monitor_rules
    AUNORI.datos.pantallas = { { nombre = "eDP-9", modo = "highrr" }, { nombre = "DP-9", modo = "1920x1080@60.00", giro = 90 } }
    estado.monitor_rules = {}
    AUNORI.pantallas.aplicar()
    local g = {}
    for _, r in ipairs(estado.monitor_rules) do g[r.output] = r.transform end
    es("01-pantallas: cada una con su giro", g["eDP-9"] == 0 and g["DP-9"] == 1)
    -- La de la laptop, guardada con otro número de conector: conserva lo suyo
    local function reglas_con(l)
        AUNORI.datos.pantallas, estado.monitor_rules = l, {}
        AUNORI.pantallas.aplicar()
        local r = {}
        for _, x in ipairs(estado.monitor_rules) do r[x.output] = x end
        return r
    end
    local r = reglas_con({ { nombre = "eDP-7", modo = "1600x1000@60.00", escala = 2, posicion = "0x0", principal = true } })
    es("01-pantallas: la de la laptop conserva su escala con otro conector", r["eDP-9"] and r["eDP-9"].scale == 2)
    r = reglas_con({ { nombre = "eDP-7", escala = 2 }, { nombre = "eDP-9", escala = 1.5 } })
    es("01-pantallas: con el nombre exacto, manda ese", r["eDP-9"].scale == 1.5)
    r = reglas_con({ { nombre = "DP-7", escala = 2 } })
    es("01-pantallas: lo de un monitor no pasa a la de la laptop", r["eDP-9"] == nil)
    AUNORI.datos.pantallas, estado.monitor_rules = antes, reglas
end

-- 02-entrada + 03-aspecto
dofile(REPO .. "/hypr/lua/02-entrada.lua")
-- El touchpad: con un ratón conectado (si se eligió), con su tecla, y de vuelta al quitar el ratón
local EN, TP = AUNORI.entrada, "abc0001:00-touchpad"
EN.raiz = T .. "/aparatos"
local function aparato(n, via, rel, abs)
    os.execute("mkdir -p " .. T .. "/aparatos/mouse" .. n .. "/device/id " .. T .. "/aparatos/mouse" .. n .. "/device/capabilities")
    for f, v in pairs({ ["id/bustype"] = via, ["capabilities/rel"] = rel, ["capabilities/abs"] = abs }) do
        local h = io.open(T .. "/aparatos/mouse" .. n .. "/device/" .. f, "w"); h:write(v .. "\n"); h:close()
    end
end
aparato(0, "0018", "3", "0"); aparato(1, "0003", "0", "260800000000003")       -- palanca de la laptop; touchpad por USB: no son ratones
EN.raton()
es("02-entrada: solo el touchpad se toca, y empieza encendido", estado.aparato[TP] == true and estado.aparato["abc0001:00-mouse"] == nil)
AUNORI.datos.entrada = { touchpad_raton = true }
EN.aplicar()
es("02-entrada: la palanca y un touchpad por USB no cuentan como ratón", estado.aparato[TP] == true)
aparato(2, "0005", "1943", "0"); EN.raton()
es("02-entrada: con un ratón Bluetooth se apaga", estado.aparato[TP] == false)
EN.touchpad()
es("02-entrada: la tecla lo enciende aunque haya ratón", estado.aparato[TP] == true and pedido("isla", "pildoraCon", "Touchpad encendido"))
EN.raton()
es("02-entrada: otro aviso con el mismo ratón respeta la tecla", estado.aparato[TP] == true)
os.execute("rm -r " .. T .. "/aparatos/mouse2"); EN.touchpad(false); EN.raton()
es("02-entrada: apagado con la tecla, al quitar el ratón vuelve", estado.aparato[TP] == true)
AUNORI.datos.entrada = nil
estado.configs = {}
dofile(REPO .. "/hypr/lua/03-aspecto.lua")
local dec = estado.configs[#estado.configs].decoration
es("03-aspecto: transparencia default 32 (activa 5 %, inactivas 32 %)", math.abs(dec.active_opacity - 0.95) < 1e-6 and math.abs(dec.inactive_opacity - 0.68) < 1e-6)
es("03-aspecto: efectos ninguno apaga blur y sombra", dec.blur.enabled == false and dec.shadow.enabled == false)

AUNORI.datos.efectos = "suave"
AUNORI.datos.transparencia = 50
AUNORI.aspecto.aplicar()
dec = estado.configs[#estado.configs].decoration
es("03-aspecto: clamp 40 y suave reduce passes", math.abs(dec.inactive_opacity - 0.60) < 1e-6 and dec.blur.enabled == true and dec.blur.passes == 2 and dec.shadow.enabled == true and dec.blur.size == 10)

-- Modo lite (03 §6.6): sin desenfoque ni sombras y ventanas opacas
AUNORI.datos.lite = true
AUNORI.aspecto.aplicar()
dec = estado.configs[#estado.configs].decoration
es("03-aspecto: modo lite apaga blur y sombra y deja las ventanas opacas",
   dec.blur.enabled == false and dec.shadow.enabled == false and dec.active_opacity == 1 and dec.inactive_opacity == 1)
AUNORI.datos.lite = nil
AUNORI.aspecto.aplicar()

-- 03-aspecto: modo_juego(true/false) y persistencia tras aplicar()
AUNORI.aspecto.modo_juego(true)
local cj = estado.configs[#estado.configs]
es("03-aspecto: modo_juego(true) optimiza compositor sin quitar el desenfoque del vidrio",
   AUNORI.aspecto.en_juego == true
   and cj.decoration.blur == nil and cj.decoration.shadow.enabled == false
   and cj.animations.enabled == false and cj.misc.mouse_move_focuses_monitor == false)
local function leer_juego_json()
    local f = io.open(os.getenv("XDG_RUNTIME_DIR") .. "/aunori/juego.json", "r")
    if not f then return "" end
    local t = f:read("a"); f:close(); return t
end
es("03-aspecto: modo juego deja el juego sin componer (direct_scanout) y anota sus pantallas",
   cj.render and cj.render.direct_scanout == 1 and leer_juego_json():find('"pantallas":%["') ~= nil)
AUNORI.aspecto.aplicar()
local cj2 = estado.configs[#estado.configs]
local cj2_base = estado.configs[#estado.configs - 1]
es("03-aspecto: aplicar() en juego conserva modo juego (y el desenfoque)",
   cj2.decoration.shadow.enabled == false and cj2.animations.enabled == false
   and cj2.decoration.blur == nil and cj2_base.decoration.blur.enabled == true)
AUNORI.aspecto.modo_juego(false)
local cr = estado.configs[#estado.configs]
es("03-aspecto: modo_juego(false) restaura compositor",
   AUNORI.aspecto.en_juego == false
   and cr.misc.mouse_move_focuses_monitor == true and cr.render.direct_scanout == 0
   and leer_juego_json() == '{"pantallas":[]}\n')

-- 04-animaciones token generacional
estado.anims = {}
estado.timers = {}
dofile(REPO .. "/hypr/lua/04-animaciones.lua")
AUNORI.animaciones.con_fundido(function() end)
local t1 = estado.timers[#estado.timers]
AUNORI.animaciones.con_fundido(function() end)
local t2 = estado.timers[#estado.timers]
local n_antes = #estado.anims
t1.fn()
es("04-animaciones: token ignora timer viejo", #estado.anims == n_antes)
t2.fn()
es("04-animaciones: timer vigente restaura slide", #estado.anims == n_antes + 1 and estado.anims[#estado.anims].style == "slide")

AUNORI.datos.reducido = true
estado.timers = {}
AUNORI.animaciones.con_fundido(function() end)
es("04-animaciones: reducido usa duracion reducida", estado.timers[#estado.timers].opts.timeout == 180)
AUNORI.datos.reducido = false

-- Modo lite: sin animaciones (cada cambio, un cuadro); al apagarlo vuelven
local function animaciones_de_la_ultima()
    for i = #estado.configs, 1, -1 do
        local c = estado.configs[i]
        if c.animations then return c.animations end
    end
end
AUNORI.datos.lite = true
AUNORI.animaciones.aplicar()
local ar = animaciones_de_la_ultima()
AUNORI.datos.lite = nil
AUNORI.animaciones.aplicar()
local an = animaciones_de_la_ultima()
es("04-animaciones: modo lite sin animaciones, y vuelven al apagarlo",
   ar and ar.enabled == false and an and an.enabled == true)

-- 05-capas
dofile(REPO .. "/hypr/lua/05-capas.lua")
local capas = {}
for _, r in ipairs(estado.layer_rules) do capas[r.name] = r end
es("05-capas: regex acepta guiones y reglas banners/vista (los avisos los anima QML)",
   capas["aunori-qml"].match.namespace == "^aunori-[a-z-]+$"
   and capas["aunori-banners"] and capas["aunori-banners"].no_anim == true and capas["aunori-banners"].animation == nil
   and capas["aunori-vista"] and capas["aunori-vista"].animation == "fade"
   and not capas["aunori-anim-avisos"])

-- 06-escritorios
dofile(REPO .. "/hypr/lua/06-escritorios.lua")
dofile(REPO .. "/hypr/lua/11-flotantes.lua")
local E = AUNORI.escritorios
-- Limpiar timers iniciales
estado.timers = {}

-- cerrar_aqui / cerrar_grupo alcance por monitor
estado.workspaces = {
    { id = 1011 },   -- k=0, e=1, p=1, n=1
    { id = 201011 }, -- k=1, e=1, p=1, n=1
}
estado.windows = {
    { address = "0x1", workspace = { id = 1011 }, monitor = estado.monitors[1], class = "kitty" },
}
estado.monitors[1].focused = false; estado.monitors[1].active_workspace = { id = 1011 }
estado.monitors[2].focused = true;  estado.monitors[2].active_workspace = { id = 201011 }
E.cerrar_aqui()   -- monitor 2 tiene 0 ventanas en p=1 -> cierra SOLO monitor 2 sin tocar 0x1 en monitor 1
es("06-escritorios: cerrar_aqui en k=1 no cierra ventana de k=0", #estado.windows == 1 and estado.windows[1].address == "0x1")

-- E.pasar_grupo: mueve todos los escritorios de un grupo (p=1) de k=0 a k=1 y deja k=0 en p=2
estado.monitors[1].x = 0; estado.monitors[2].x = 1600
estado.monitors[1].focused = true; estado.monitors[2].focused = false
estado.monitors[1].active_workspace = { id = 1011 }
estado.monitors[2].active_workspace = { id = 201001 }
E.entorno[estado.monitors[1].name] = 1
E.entorno[estado.monitors[2].name] = 1
E.abiertos = { ["0:1:1"] = true, ["0:1:2"] = true }
E.ultimo = { ["0:1:1"] = 2 }
estado.workspaces = { { id = 1011 }, { id = 1012 }, { id = 1021 } }
estado.windows = {
    { address = "0xa1", workspace = { id = 1011 }, monitor = estado.monitors[1], class = "kitty" },
    { address = "0xa2", workspace = { id = 1012 }, monitor = estado.monitors[1], class = "code" },
    { address = "0xb1", workspace = { id = 1021 }, monitor = estado.monitors[1], class = "zen" },
}
E.pasar_grupo(1)
es("06-escritorios: pasar_grupo mueve p=1 entero a k=1 sin tocar p=2",
   estado.windows[1].workspace.id == 201011 and estado.windows[2].workspace.id == 201012
   and estado.windows[3].workspace.id == 1021 and E.abiertos["1:1:1"] and not E.abiertos["0:1:1"]
   and estado.monitors[1].active_workspace.id == 1021 and estado.monitors[2].active_workspace.id == 201012)

-- E.pasar_entorno (destino vacío): pasa todos los grupos abiertos de k=0 a k=1
estado.monitors[1].focused = true; estado.monitors[2].focused = false
estado.monitors[1].active_workspace = { id = 1011 }
estado.monitors[2].active_workspace = { id = 202001 }
E.entorno[estado.monitors[1].name] = 1
E.entorno[estado.monitors[2].name] = 2
E.abiertos = { ["0:1:1"] = true, ["0:1:2"] = true }
E.ultimo = {}
estado.workspaces = { { id = 1011 }, { id = 1021 }, { id = 202001 } }
estado.windows = {
    { address = "0xc1", workspace = { id = 1011 }, monitor = estado.monitors[1], class = "kitty" },
    { address = "0xc2", workspace = { id = 1021 }, monitor = estado.monitors[1], class = "code" },
}
E.pasar_entorno()
es("06-escritorios: pasar_entorno traslada todos los grupos al monitor vacío",
   estado.windows[1].workspace.id == 201011 and estado.windows[2].workspace.id == 201021
   and E.entorno[estado.monitors[2].name] == 1 and estado.monitors[1].active_workspace.id == 1001
   and estado.monitors[2].active_workspace.id == 201011)

-- E.pasar_entorno (ambas pantallas ocupadas): intercambia k=0 (entorno 1) ↔ k=1 (entorno 2)
estado.monitors[1].focused = true; estado.monitors[2].focused = false
estado.monitors[1].active_workspace = { id = 1011 }
estado.monitors[2].active_workspace = { id = 202011 }
E.entorno[estado.monitors[1].name] = 1
E.entorno[estado.monitors[2].name] = 2
E.abiertos = { ["0:1:1"] = true, ["1:2:1"] = true }
E.ultimo = {}
estado.workspaces = { { id = 1011 }, { id = 202011 } }
estado.windows = {
    { address = "0xd1", workspace = { id = 1011 }, monitor = estado.monitors[1], class = "kitty" },
    { address = "0xd2", workspace = { id = 202011 }, monitor = estado.monitors[2], class = "code" },
}
E.pasar_entorno()
es("06-escritorios: pasar_entorno intercambia pantallas cuando ambas tienen ventanas",
   estado.windows[1].workspace.id == 201011 and estado.windows[2].workspace.id == 2011
   and E.entorno[estado.monitors[1].name] == 2 and E.entorno[estado.monitors[2].name] == 1
   and E.abiertos["1:1:1"] and E.abiertos["0:2:1"] and not E.abiertos["8:2:1"])

-- E.ventana_otra_pantalla: desde grupo hacia monitor en Inicio crea/usa el mismo grupo en vez de Libre
estado.monitors[1].focused = true; estado.monitors[2].focused = false
estado.monitors[1].active_workspace = { id = 1011 }
estado.monitors[2].active_workspace = { id = 201001 }
E.entorno[estado.monitors[1].name] = 1; E.entorno[estado.monitors[2].name] = 1
E.abiertos = { ["0:1:1"] = true }
E.ultimo = {}
estado.workspaces = { { id = 1011 }, { id = 201001 } }
estado.windows = { { address = "0xe1", workspace = { id = 1011 }, monitor = estado.monitors[1], class = "kitty" } }
estado.active_window = estado.windows[1]
E.ventana_otra_pantalla(1)
es("06-escritorios: ventana_otra_pantalla hacia Inicio conserva el grupo",
   estado.windows[1].workspace.id == 201011 and E.abiertos["1:1:1"])
-- desde la de la derecha: hacia ese lado no hay otra; sin decir el lado, va a la que sigue; y por su nombre
local function desde_la_derecha()
    estado.monitors[1].focused = false; estado.monitors[2].focused = true
    estado.monitors[1].active_workspace = { id = 1001 }; estado.monitors[2].active_workspace = { id = 201011 }
    estado.windows = { { address = "0xe2", workspace = { id = 201011 }, monitor = estado.monitors[2], class = "kitty" } }
    estado.active_window = estado.windows[1]
end
desde_la_derecha()
local por_lado = E.ventana_otra_pantalla(1)
local sin_lado = E.ventana_otra_pantalla()
local donde = estado.windows[1].workspace.id
desde_la_derecha()
local por_nombre = E.ventana_otra_pantalla(estado.monitors[1].name)
es("06-escritorios: ventana_otra_pantalla sin lado sirve desde cualquiera, y también por el nombre de la pantalla",
   por_lado == false and sin_lado and donde < 200000 and por_nombre and estado.windows[1].workspace.id < 200000
   and E.ventana_otra_pantalla("NO-HAY") == false)
estado.monitors[1].focused = true; estado.monitors[2].focused = false

-- E.ofrecer_traslado: ofrece aviso cuando k=0 tiene ventanas y k=1 está vacío
estado.monitors[1].active_workspace = { id = 1011 }; estado.monitors[2].active_workspace = { id = 201001 }
E.entorno[estado.monitors[1].name] = 1; E.entorno[estado.monitors[2].name] = 1
E.abiertos = { ["0:1:1"] = true }
estado.workspaces = { { id = 1011 }, { id = 201001 } }
estado.windows = { { address = "0xf1", workspace = { id = 1011 }, monitor = estado.monitors[1], class = "kitty" } }
estado.execs = {}
local ofrecio = E.ofrecer_traslado(estado.monitors[2])
local mando_ipc = false
for _, c in ipairs(estado.execs) do if c:find("ofrecerTraslado", 1, true) then mando_ipc = true end end
es("06-escritorios: ofrecer_traslado lanza aviso IPC si k=0 tiene ventanas y k=1 vacío", ofrecio and mando_ipc)

-- monitor.focused llama borde()
estado.configs = {}
estado.monitors[1].focused = true; estado.monitors[1].active_workspace = { id = 1011 }
E.borde()
estado.configs = {}
estado.monitors[1].active_workspace = { id = 1001 }   -- cambia a Inicio para que borde() cambie el borde
for _, fn in ipairs(estado.subs["monitor.focused"] or {}) do fn() end
for _, t in ipairs(estado.timers) do t.fn() end
es("06-escritorios: monitor.focused actualiza borde()", #estado.configs > 0)

-- a_libre compara índice real del monitor (estando en monitor 1, devolver a monitor 0 dice otra pantalla)
estado.monitors[1].focused = false; estado.monitors[2].focused = true
estado.monitors[2].active_workspace = { id = 1999991 }
estado.windows = { { address = "0x2", workspace = { id = 1999991 }, monitor = estado.monitors[2], class = "kitty", title = "k" } }
estado.active_window = estado.windows[1]
E.previo["DP-9"] = 1011   -- era de pantalla 0 (k=0)
estado.execs = {}
E.a_libre()
local dijo_otra = false
for _, c in ipairs(estado.execs) do if c:find("la otra pantalla", 1, true) then dijo_otra = true end end
es("06-escritorios: a_libre desde k=1 hacia k=0 indica otra pantalla", dijo_otra)

-- mover_lado en monitor rotado + Libre
estado.monitors[2].transform = 1   -- width=1920, height=1080 -> rotado ancho=1080
estado.monitors[2].x = 1600; estado.monitors[2].scale = 1
estado.workspaces = { { id = 1999991 } }
estado.monitors[1].active_workspace = { id = 1999992 }
estado.windows = {
    { address = "0x3", workspace = { id = 1999991 }, monitor = estado.monitors[2], at = { x = 1600 + 1060, y = 0 }, size = { x = 50, y = 500 }, floating = false },
    { address = "0x4", workspace = { id = 1999991 }, monitor = estado.monitors[2], at = { x = 1600, y = 0 }, size = { x = 50, y = 500 }, floating = false },
}
estado.active_window = estado.windows[1]
E.mover_lado(1)
es("06-escritorios: mover_lado en Libre rotado mueve y trae Libre al monitor",
   estado.windows[1].workspace.id == 1999992 and estado.monitors[2].active_workspace.id == 1999992 and estado.monitors[2].focused)

-- Ajustes sin sitio en el mosaico se abre flotando, dentro de la pantalla; con sitio, o si ya flota, se queda como está
do
    local m = estado.monitors[1]
    local antes, girada, ancho_, alto_, esc_, res_ = estado.windows, m.transform, m.width, m.height, m.scale, m.reserved
    m.transform, m.width, m.height, m.scale, m.reserved = 0, 2560, 1600, 2, { top = 48, bottom = 78, left = 0, right = 0 }
    local function abre(ancho, alto, flota)
        local w = { address = "0xaj", class = "org.quickshell", title = "Ajustes", workspace = { id = 1011 }, monitor = m,
                    size = { x = ancho, y = alto }, floating = flota or false }
        estado.windows, estado.timers, estado.dispatches = { w }, {}, {}
        for _, fn in ipairs(estado.subs["window.open"] or {}) do fn(w) end
        for _, t in ipairs(estado.timers) do t.fn() end
        local r
        for _, d in ipairs(estado.dispatches) do if type(d) == "table" and d.kind == "wresize" then r = d.t end end
        return r
    end
    local r = abre(200, 315)
    es("06-escritorios: Ajustes en una franja se abre flotando y cabe entre la barra y el muelle",
       r and r.x == 960 and r.y == 650 and r.window == "address:0xaj")
    es("06-escritorios: con sitio en el mosaico, o ya flotando, no se toca", not abre(700, 600) and not abre(200, 315, true))
    -- cualquier otra que flote: si no cabe o se sale, se encoge y se centra en lo útil; si cabe, no se toca
    local function dialogo(x, y, ancho, alto, cambios)
        local w = { address = "0xdi", class = "xdg-desktop-portal-gtk", title = "Abrir", workspace = { id = 1011 }, monitor = m, mapped = true,
                    at = { x = x, y = y }, size = { x = ancho, y = alto }, floating = true }
        for k, v in pairs(cambios or {}) do w[k] = v end
        estado.windows, estado.dispatches = { w }, {}
        AUNORI.flotantes.cabe(w)
        local t, s
        for _, d in ipairs(estado.dispatches) do if d.kind == "wresize" then t = d.t elseif d.kind == "wmove" then s = d.t end end
        return t, s
    end
    local t, s = dialogo(92, -147, 1096, 869)
    es("11-flotantes: un diálogo más alto que la pantalla se encoge a lo útil", t and t.x == 1096 and t.y == 650 and t.window == "address:0xdi")
    es("11-flotantes: y queda entre la barra y el muelle", s and s.x == 92 and s.y == 60)
    t, s = dialogo(300, -80, 600, 400)
    es("11-flotantes: uno que cabe pero se sale solo se mueve", not t and s and s.x == 340 and s.y == 185)
    es("11-flotantes: el que cabe, el del mosaico, el fijado y el de pantalla completa no se tocan",
       not select(2, dialogo(100, 100, 600, 400)) and not select(2, dialogo(0, 0, 1280, 800, { floating = false }))
       and not select(2, dialogo(1200, 700, 300, 200, { pinned = true })) and not select(2, dialogo(0, 0, 1280, 800, { fullscreen = 2 })))
    estado.windows, m.transform, m.width, m.height, m.scale, m.reserved = antes, girada, ancho_, alto_, esc_, res_
end

-- rescatar lleva ventana de monitor 1 Inicio a Libre en monitor 1 (no monitor 0)
estado.monitors[1].focused = true; estado.monitors[2].focused = false
estado.monitors[1].active_workspace = { id = 1001 }
estado.monitors[2].active_workspace = { id = 201001 }
local w_res = { address = "0x5", workspace = { id = 201001 }, monitor = estado.monitors[2] }
estado.windows = { w_res }
estado.timers = {}
for _, fn in ipairs(estado.subs["window.open"] or {}) do fn(w_res) end
for _, t in ipairs(estado.timers) do t.fn() end
es("06-escritorios: rescatar lleva Libre al monitor de la ventana", estado.monitors[2].active_workspace.id == 1999991)

-- compactar() y grupo_vacio() en monitor sin foco restauran el foco al monitor activo
estado.monitors[1].focused = true;  estado.monitors[1].active_workspace = { id = 1001 }
estado.monitors[2].focused = false; estado.monitors[2].active_workspace = { id = 201012 }
estado.workspaces = { { id = 201012 } }   -- hueco en 201011
estado.windows = { { address = "0xc1", workspace = { id = 201012 }, monitor = estado.monitors[2] } }
estado.timers = {}
for _, fn in ipairs(estado.subs["workspace.removed"] or {}) do fn() end
for _, t in ipairs(estado.timers) do t.fn() end
es("06-escritorios: compactar actualiza monitor sin foco y restaura foco",
   estado.windows[1].workspace.id == 201011 and estado.monitors[2].active_workspace.id == 201011 and estado.monitors[1].focused)

-- grupo_vacio() en monitor sin foco vuelve a su Inicio y restaura foco
E.abiertos = { ["1:1:1"] = true }
estado.workspaces = { { id = 201011 } }
estado.windows = {}
estado.timers = {}
for _, fn in ipairs(estado.subs["window.destroy"] or {}) do fn() end
for _, t in ipairs(estado.timers) do t.fn() end
es("06-escritorios: grupo_vacio en monitor sin foco vuelve a su Inicio y restaura foco",
   estado.monitors[2].active_workspace.id == 201010 and estado.monitors[1].focused)

-- E.aplicar() redirige entorno borrado en monitor sin foco y restaura foco
E.entorno["DP-9"] = 2
estado.monitors[1].focused = true;  estado.monitors[1].active_workspace = { id = 1001 }
estado.monitors[2].focused = false; estado.monitors[2].active_workspace = { id = 202011 }
AUNORI.datos.mapa.entornos = { { numero = 1, nombre = "Personal", activo = true } }
estado.timers = {}
E.aplicar()
for _, t in ipairs(estado.timers) do t.fn() end
es("06-escritorios: E.aplicar redirige entorno borrado y restaura foco",
   estado.monitors[2].active_workspace.id == 201001 and estado.monitors[1].focused)

-- E.asegurar con monitores vacíos no revienta
local m_bak = estado.monitors
estado.monitors = {}
local ok_nil = pcall(E.asegurar, 1011, nil)
es("06-escritorios: E.asegurar guarda nil", ok_nil)
estado.monitors = m_bak

-- 07-atajos
dofile(REPO .. "/hypr/lua/07-atajos.lua")
-- CONFIRMAR["aunori-lateral"] al soltar Super
estado.submap = ""
estado.keys_down = { Super_L = true }
estado.timers = {}
estado.execs = {}
AUNORI.atajos.correr("lateral-abajo")
es("07-atajos: entra en submap aunori-lateral", estado.submap == "aunori-lateral")
estado.keys_down = {}
for _, t in ipairs(estado.timers) do t.fn() end
es("07-atajos: soltar Super confirma aunori-lateral", estado.submap == "" and pedido("lateral", "confirmar"))

-- vista_entrar d=-1 y d=1
estado.monitors[1].focused = true; estado.monitors[2].focused = false
estado.monitors[1].active_workspace = { id = 1001 }
estado.workspaces = { { id = 1011 }, { id = 1021 }, { id = 1031 } }
E.abiertos = { ["0:1:1"] = true, ["0:1:2"] = true, ["0:1:3"] = true }
estado.execs = {}
AUNORI.atajos.correr("vista-atras")   -- d = -1 desde Inicio -> último (3)
es("07-atajos: vista_entrar(-1) elige el ultimo", pedido("vista", "elegir", 3))
estado.monitors[1].active_workspace = { id = 1011 }   -- dentro de grupo 1
estado.execs = {}
AUNORI.atajos.correr("vista")         -- d = 1 desde grupo 1 -> siguiente (2)
es("07-atajos: vista_entrar(1) en grupo 1 empieza en el siguiente (2)", pedido("vista", "elegir", 2))
-- vista_cerrar_grupo en el último grupo restante cierra vista sin leer lista obsoleta
estado.workspaces = { { id = 1011 } }
E.abiertos = { ["0:1:1"] = true }
AUNORI.atajos.correr("vista")
local del_fn
for _, b in ipairs(estado.binds) do if b.teclas == "Delete" then del_fn = b.accion end end
estado.execs = {}
del_fn()
es("07-atajos: vista_cerrar_grupo cierra vista cuando no quedan grupos", estado.submap == "" and pedido("vista", "cerrar"))

-- zoom sincronizado con AUNORI.datos.zoom
AUNORI.atajos.correr("zoom-mas")
es("07-atajos: zoom parte de AUNORI.datos.zoom (2.0 -> 2.25)", math.abs(estado.zoom - 2.25) < 1e-6)

-- flotar usa E.ventana_aqui() y transform
estado.monitors[1].active_workspace = { id = 1011 }
estado.active_window = { address = "0x9", workspace = { id = 1021 }, floating = false, monitor = estado.monitors[1] }
estado.dispatches = {}
AUNORI.atajos.correr("flotante")
es("07-atajos: flotar no toca ventana fuera de pantalla", #estado.dispatches == 0)

estado.active_window = { address = "0x9", workspace = { id = 1011 }, floating = false, monitor = estado.monitors[1] }
estado.monitors[1].transform = 1   -- width=1600, height=1000 -> mw=1000, mh=1600 -> 700 x 1120
estado.dispatches = {}
AUNORI.atajos.correr("flotante")
local res_cmd
for _, d in ipairs(estado.dispatches) do if d.kind == "wresize" then res_cmd = d.t end end
es("07-atajos: flotar rota dimensiones con transform%2==1", res_cmd and res_cmd.x == 700 and res_cmd.y == 1120)

-- Las teclas especiales del teclado: hacen lo que llevan dibujado; la de Copilot no apaga el touchpad
estado.submap = ""
estado.execs = {}; pulsar("XF86AudioNext"); es("07-atajos: siguiente canción", pedido("teclas", "medios", "siguiente"))
estado.execs = {}; pulsar("XF86AudioPrev"); es("07-atajos: canción anterior", pedido("teclas", "medios", "anterior"))
estado.execs = {}; pulsar("XF86AudioPause"); es("07-atajos: «pausa» de los audífonos solo pausa", pedido("teclas", "medios", "pausa"))
estado.execs = {}; pulsar("XF86TouchpadToggle", { "SUPER", "CTRL" })
es("07-atajos: la tecla del touchpad, con lo que mande el teclado", pedido("isla", "pildoraCon", "Touchpad apagado"))
estado.execs = {}; pulsar("XF86TouchpadOff", { "SUPER", "SHIFT" })
es("07-atajos: la tecla de Copilot llama al asistente", table.concat(estado.execs, "\n"):find("aunori%-asistente tecla abajo") and not pedido("isla", "pildoraCon", "Touchpad apagado"))
estado.execs = {}; pulsar("XF86Display"); es("07-atajos: la tecla de pantallas abre sus modos", pedido("shell", "alternar", "pantallas"))
do
    local usadas, dobles = {}, {}
    for _, b in ipairs(estado.binds) do
        local k = b.modo .. "|" .. b.teclas .. "|" .. tostring((b.opts or {}).release or false)
        if not b.removed then if usadas[k] then dobles[#dobles + 1] = k end; usadas[k] = true end
    end
    es("07-atajos: ninguna tecla con dos acciones (" .. table.concat(dobles, ", ") .. ")", #dobles == 0)
end

-- repetir no escribe log síncrono
local log_antes = AUNORI.base.leer(T .. "/state/aunori/hypr.log") or ""
AUNORI.atajos.correr("subir-vol")
local log_despues = AUNORI.base.leer(T .. "/state/aunori/hypr.log") or ""
es("07-atajos: teclas repetidas no escriben log sincrono", log_antes == log_despues)

-- Alt+Tab: del_grupo con Libre en monitor secundario y ventana_confirmar via E.ir_a_ventana
estado.monitors[1].focused = false; estado.monitors[1].active_workspace = { id = 1011 }
estado.monitors[2].focused = true;  estado.monitors[2].active_workspace = { id = 1999991 }
estado.windows = {
    { address = "0xa1", workspace = { id = 1011 }, monitor = estado.monitors[1], focus_history_id = 1 },
    { address = "0xa2", workspace = { id = 1999992 }, monitor = estado.monitors[1], focus_history_id = 5 },
}
E.entorno["eDP-9"] = 2   -- distinto de 1 para comprobar que ir_a_ventana lo actualiza
estado.execs = {}
AUNORI.atajos.correr("alt-tab")   -- elige 0xa2 primero porque pertenece al grupo Libre (k=0 en monitor k=1)
local abrir_arg = table.concat(estado.execs, "\n"):match("'ventanas' 'abrir' '([^\n']+)'")
es("07-atajos: Alt+Tab del_grupo incluye Libre en monitor secundario", abrir_arg and abrir_arg:sub(1, 4) == "0xa2")
estado.keys_down = {}
local ret_win
for _, b in ipairs(estado.binds) do if b.teclas == "Return" then ret_win = b.accion end end
-- seleccionar 0xa1 (siguiente, en entorno 1)
AUNORI.atajos.correr("alt-tab-atras")
-- confirmar vía Alt release (ventana_confirmar)
estado.dispatches = {}
estado.timers = {}
estado.keys_down = { Alt_L = true }
AUNORI.atajos.correr("alt-tab")   -- en 0xa2 (1) -> tab-atras o ventana(1) va a 0xa1 (2)
AUNORI.atajos.correr("alt-tab")   -- en index 2 -> 0xa1
estado.keys_down = {}
for _, t in ipairs(estado.timers) do t.fn() end
es("07-atajos: ventana_confirmar enruta por E.ir_a_ventana y actualiza E.entorno",
   E.entorno["eDP-9"] == 1)

-- comandos y respaldo hyprlock/wpctl
local ex_all = ""
local function contiene_cmd(s, sub)
    -- B.q convierte ' en '\'' dentro de sh -c '...'
    local qsub = sub:gsub("'", "'\\''")
    return s:find(sub, 1, true) ~= nil or s:find(qsub, 1, true) ~= nil
end
estado.execs = {}; AUNORI.atajos.correr("red"); ex_all = table.concat(estado.execs, "\n")
es("07-atajos: Super+F6 -> shell ajustes red ''", pedido("shell", "ajustes", "red", ""))
estado.execs = {}; AUNORI.atajos.correr("salir"); ex_all = table.concat(estado.execs, "\n")
es("07-atajos: Super+Shift+Q fallback hyprctl dispatch \"hl.dsp.exit()\"", contiene_cmd(ex_all, 'hyprctl dispatch "hl.dsp.exit()"'))
estado.execs = {}; AUNORI.atajos.correr("bloquear"); ex_all = table.concat(estado.execs, "\n")
es("07-atajos: bloquear va directo a su puerta, sin el motor", ex_all:find("aunori-bloquear ||", 1, true) ~= nil and not ex_all:find("aunori sesion", 1, true))
es("07-atajos: sin la puerta, hyprlock con su archivo", ex_all:find("hyprlock -c ", 1, true) ~= nil and ex_all:find("/cache/aunori/hyprlock.conf", 1, true) ~= nil)
estado.execs = {}; AUNORI.atajos.correr("bajar-vol"); ex_all = table.concat(estado.execs, "\n")
es("07-atajos: bajar-vol fallback wpctl", contiene_cmd(ex_all, "wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%-"))

-- Con la interfaz viva, los mensajes van directos y en orden, sin lanzar nada (02 §2, canal 3)
do
    local viva, dichos = AUNORI.base.interfaz_viva, function()
        local l = {}
        for _, d in ipairs(estado.dispatches) do if type(d) == "table" and d.kind == "evento" then l[#l + 1] = d.s end end
        return table.concat(l, "\n")
    end
    local foco, abiertos, escritorios = estado.monitors[1].active_workspace, E.abiertos, estado.workspaces
    local f1, f2 = estado.monitors[1].focused, estado.monitors[2].focused
    estado.monitors[1].focused, estado.monitors[2].focused = true, false
    estado.monitors[1].active_workspace, estado.workspaces = { id = 1011 }, { { id = 1011 }, { id = 1021 } }
    E.abiertos = { ["0:1:1"] = true, ["0:1:2"] = true }
    estado.execs, estado.dispatches, estado.timers, estado.keys_down = {}, {}, {}, { Super_L = true }
    AUNORI.base.interfaz_viva = function() return true end
    AUNORI.atajos.correr("vista")
    estado.keys_down = {}
    for _, t in ipairs(estado.timers) do t.fn() end
    local d = dichos()
    -- Tab otra vez con Super apretado: avanza de uno en uno; con Shift, retrocede (antes hacía las dos cosas a la vez)
    E.abiertos = { ["0:1:1"] = true, ["0:1:2"] = true, ["0:1:3"] = true, ["0:1:4"] = true }
    estado.workspaces = { { id = 1011 }, { id = 1021 }, { id = 1031 }, { id = 1041 } }
    estado.monitors[1].active_workspace = { id = 1011 }
    estado.dispatches, estado.timers, estado.keys_down = {}, {}, { Super_L = true }
    pulsar("Tab", { "SUPER" }); pulsar("Tab", { "SUPER" }); pulsar("Tab", { "SUPER" })
    estado.keys_down.Shift_L = true; pulsar("Tab", { "SUPER", "SHIFT" }); estado.keys_down.Shift_L = nil
    local marcados = {}
    for n in dichos():gmatch('"elegir",(%d+)') do marcados[#marcados + 1] = n end
    es("Super + Tab varias veces: de uno en uno, y con Shift hacia atrás", table.concat(marcados, " ") == "2 3 4 3")
    pulsar("Escape", { "SUPER" })
    es("Esc sale del modo de la vista", estado.submap == "")
    estado.dispatches = {}; AUNORI.atajos._gesto_vista(1); local dentro = estado.submap
    AUNORI.atajos.soltar_modo("aunori-ventanas"); local sigue = estado.submap
    AUNORI.atajos.soltar_modo("aunori-vista")
    es("si la vista se cierra con un clic, su modo del teclado también (y solo el suyo)", dentro == "aunori-vista" and sigue == dentro and estado.submap == "")
    AUNORI.atajos._gesto_vista(1); AUNORI.base.interfaz_lista(4243)
    es("si la interfaz se reinicia con la vista abierta, el teclado no se queda en ese modo", estado.submap == "")
    es("canal: un toque de Super + Tab manda abrir, elegir y cerrar en ese orden y sin procesos",
       #estado.execs == 0 and d:match('^aunori %["vista","abrir"%]\naunori %["vista","elegir",2%]\naunori %["vista","cerrar"%]') ~= nil)
    estado.dispatches = {}; AUNORI.atajos.correr("bajar-vol"); AUNORI.atajos.correr("silenciar")
    es("canal: volumen y silencio, directo a la interfaz", #estado.execs == 0 and dichos() == 'aunori ["teclas","volumen",-5]\naunori ["teclas","silencio"]')
    estado.dispatches = {}; AUNORI.base.pildora("Dijo «hola» y \"adiós\"", { n = 3 })
    es("canal: acentos, comillas y datos llegan enteros", dichos() == 'aunori ["isla","pildoraCon","Dijo «hola» y \\"adiós\\"","{\\"n\\":3}"]')
    estado.dispatches = {}; AUNORI.base.interfaz_lista(4242)
    es("canal: al presentarse se le dice si hay desenfoque", AUNORI_INTERFAZ == 4242 and dichos() == 'aunori ["shell","desenfoque",true]')
    estado.dispatches = {}; AUNORI.base.di_desenfoque()
    es("canal: el desenfoque solo se repite si cambió", dichos() == "")
    estado.dispatches = {}; AUNORI.base.shell("isla", "pildora", ("x"):rep(1100))
    es("canal: lo que no cabe en un evento va por «qs ipc call»", dichos() == "" and #estado.execs == 1)
    AUNORI.base.interfaz_viva, estado.execs = viva, {}
    AUNORI.base.shell("isla", "mayus")
    es("canal: con la interfaz caída, por «qs ipc call»", viva() == false and pedido("isla", "mayus"))
    estado.monitors[1].active_workspace, estado.dispatches, estado.execs = foco, {}, {}
    E.abiertos, estado.workspaces = abiertos, escritorios
    estado.monitors[1].focused, estado.monitors[2].focused = f1, f2
end

-- en_path con ruta absoluta y con_ventana_nueva lowercase
local fake_bin = T .. "/cache/Code"
local fb = io.open(fake_bin, "w"); fb:write("#!/bin/sh\n"); fb:close()
local pf = T .. "/config/aunori/personal/atajos.lua"
AUNORI.base.escribir(pf, 'return { roles = { codigo = { app = "' .. fake_bin .. '", tecla = "SUPER + C" }, notas = { tecla = "", activo = true } }, propuestos = { portapapeles = { activo = false } }, propios = { { tipo = "web", valor = "https://example.org", tecla = "SUPER + Y", nombre = "Ex" } } }\n')
AUNORI.atajos.recargar()
estado.execs = {}; estado.windows = {}; estado.active_window = nil
AUNORI.atajos.correr("rol-codigo")
es("07-atajos: en_path acepta ruta absoluta y con_ventana_nueva usa lowercase",
   table.concat(estado.execs, "\n"):find(fake_bin .. " --new-window", 1, true) ~= nil)
es("07-atajos: tecla='' no es valida ni registra bind", AUNORI.atajos.por_id["propio-1"] ~= nil and AUNORI.atajos.por_id["portapapeles"] == nil)
AUNORI.base.escribir(pf, 'return { roles = {}, propuestos = {}, propios = {} }\n')
AUNORI.atajos.recargar()
es("07-atajos: personales limpia entradas quitadas de por_id", AUNORI.atajos.por_id["propio-1"] == nil)

-- El asistente apagado (13 §13.1): ni teclas ni filas, y Super + Espacio libre; al encenderlo, todo vuelve a su lugar
do
    local function fila(id) for i, f in ipairs(AUNORI.atajos.exportados) do if f.id == id then return f, i end end end
    local function vivas(t) local n = 0; for _, b in ipairs(estado.binds) do if not b.removed and b.teclas == t then n = n + 1 end end; return n end
    local SUYAS = { "SUPER + space", "SUPER + SHIFT + space", "SUPER + ALT + space", "SUPER + SHIFT + XF86TouchpadOff", "XF86Assistant", "XF86VoiceCommand", "XF86Dictate" }
    local function cuantas() local n = 0; for _, t in ipairs(SUYAS) do n = n + vivas(t) end; return n end
    local total = #AUNORI.atajos.exportados
    es("asistente: encendido, sus filas van tras el menú de apps y sus teclas, al pulsar y al soltar",
       select(2, fila("asistente")) == 2 and select(2, fila("dictado")) == 3 and select(2, fila("escribirle")) == 4 and cuantas() == 13)
    AUNORI.datos.asistente = false; AUNORI.atajos.asistente_al_dia()
    es("asistente: apagado, ni una tecla ni una fila", cuantas() == 0 and not fila("asistente") and not fila("dictado") and not fila("escribirle") and #AUNORI.atajos.exportados == total - 3
       and not AUNORI.atajos.correr("asistente"))
    es("asistente: apagado, tampoco en atajos.json", not (AUNORI.base.leer(T .. "/cache/aunori/atajos.json") or ""):find('"dictado"', 1, true))
    estado.execs = {}; pulsar("XF86TouchpadOff", { "SUPER", "SHIFT" }); pulsar("XF86Assistant"); pulsar("space", { "SUPER" })
    es("asistente: apagado, la tecla de Copilot no hace nada (ni apaga el touchpad)", #estado.execs == 0)
    AUNORI.base.escribir(pf, 'return { roles = {}, propuestos = {}, propios = { { tipo = "web", valor = "https://example.org", tecla = "SUPER + space", nombre = "Mi página" } } }\n')
    AUNORI.atajos.recargar()
    es("asistente: apagado, Super + Espacio es de quien lo quiera", vivas("SUPER + space") == 1)
    AUNORI.datos.asistente = true; AUNORI.atajos.asistente_al_dia()
    es("asistente: al encenderlo manda el atajo de la persona, y la fila lo dice", vivas("SUPER + space") == 1 and fila("asistente").detalle == "Mi página"
       and fila("asistente").teclas == "" and not fila("asistente").activo and fila("dictado").activo and vivas("XF86Assistant") == 2)
    AUNORI.base.escribir(pf, 'return { roles = {}, propuestos = {}, propios = {} }\n')
    AUNORI.atajos.recargar()
    es("asistente: y al soltar esa tecla vuelve a ser suya", cuantas() == 13 and fila("asistente").activo and #AUNORI.atajos.exportados == total)
    AUNORI.datos.asistente = nil; AUNORI.atajos.asistente_al_dia()
    es("asistente: sin el dato (datos.lua de antes), como siempre", cuantas() == 13)
end

-- atajos.json contiene campo raw expandido
local aj_json = AUNORI.base.leer(T .. "/cache/aunori/atajos.json") or ""
es("07-atajos: atajos.json exporta raw expandido",
   aj_json:find('"raw":["SUPER + Escape"]', 1, true) ~= nil
   and aj_json:find('"SUPER + 9"', 1, true) ~= nil
   and aj_json:find('"SUPER + down"', 1, true) ~= nil)

-- Fijar escritorio de origen al lanzar apps y mandar todos los juegos al grupo Steam
estado.monitors[1].focused = true; estado.monitors[2].focused = false
estado.monitors[1].active_workspace = { id = 1011 }
estado.execs = {}; estado.exec_reglas = {}
AUNORI.atajos.lanzar("zen-browser")
es("07-atajos: lanzar fija el escritorio de origen con regla silent",
   type(estado.exec_reglas[1]) == "table" and estado.exec_reglas[1].workspace == "1011 silent")

AUNORI.datos.mapa = {
    entornos = {
        { numero = 1, nombre = "Personal", plantilla = "personal", activo = true },
        { numero = 3, nombre = "Juegos", plantilla = "juegos", activo = true },
    },
    grupos = {
        { e = 3, p = 1, sigla = "EPI", nombre = "Epic", orden = 1 },
        { e = 3, p = 2, sigla = "STM", nombre = "Steam", orden = 2 },
    },
    ultimo = 1,
}
AUNORI.escritorios.aplicar()
es("06-escritorios: es_juego detecta .exe de juegos (con su tienda) y excluye ayudantes e instaladores",
   AUNORI.escritorios.es_juego({ class = "granjaestelar2.exe", _tienda = "epic" })
   and not AUNORI.escritorios.es_juego({ class = "setup.exe" })
   and AUNORI.escritorios.es_juego({ class = "steam_app_12345" })
   and not AUNORI.escritorios.es_juego({ class = "explorer.exe" })
   and not AUNORI.escritorios.es_juego({ class = "epicgameslauncher.exe" })
   and not AUNORI.escritorios.es_juego({ class = "zen" }))

-- Modo juego: juego.json lista solo las pantallas donde se ve el juego (el shell lo usa, 08 §3.2)
do
    local w_bak, m_bak = estado.windows, {}
    for i, m in ipairs(estado.monitors) do m_bak[i] = m.active_workspace end
    estado.monitors[1].active_workspace = { id = 7001 }
    estado.monitors[2].active_workspace = { id = 7002 }
    estado.windows = { { address = "0xjuego", class = "steam_app_99", workspace = { id = 7002 } } }
    AUNORI.aspecto.modo_juego(true)
    local con = leer_juego_json()
    estado.windows = {}
    AUNORI.aspecto.revisar_juego()
    local sin, sigue = leer_juego_json(), AUNORI.aspecto.en_juego
    AUNORI.aspecto.modo_juego(false)
    es("modo juego: anota solo la pantalla del juego y la quita al dejar de verse",
       con == '{"pantallas":["DP-9"]}\n' and sin == '{"pantallas":[]}\n' and sigue == false)
    estado.windows = w_bak
    for i, m in ipairs(estado.monitors) do m.active_workspace = m_bak[i] end
end

-- Steam abierto en STM-1 (3021); juego de Steam abierto desde Libre (1999991) -> va en silencio a STM-2 (3022)
estado.windows = {
    { address = "0xst", class = "steam", workspace = { id = 3021 } },
    { address = "0xep", class = "epicgameslauncher", workspace = { id = 3011 } },
    { address = "0xjg", class = "steam_app_12345", workspace = { id = 1999991 } },
}
estado.monitors[1].active_workspace = { id = 1999991 }
AUNORI.escritorios.entorno[estado.monitors[1].name] = 1
estado.dispatches = {}
local mov1 = AUNORI.escritorios.ubicar_juego(estado.windows[3])
local dmv1
for _, d in ipairs(estado.dispatches) do if d.kind == "wmove" then dmv1 = d.t end end
es("06-escritorios: juego de Steam abierto desde Libre se mueve en silencio a STM-2",
   mov1 == true and dmv1 ~= nil and dmv1.workspace == 3022 and dmv1.follow == false
   and AUNORI.escritorios.abiertos["0:3:2"] == true)

-- Juego de Epic (Granja Estelar 2) abierto mientras estas en Libre -> va en silencio a EPI-2 (3012), NO a Steam
estado.dispatches = {}
local mov_epi = AUNORI.escritorios.ubicar_juego({ address = "0xsr", class = "granjaestelar2.exe", _tienda = "epic", workspace = { id = 1999991 } })
local dmv_epi
for _, d in ipairs(estado.dispatches) do if d.kind == "wmove" then dmv_epi = d.t end end
es("06-escritorios: juego de Epic abierto desde Libre va a EPI-2 y no a Steam",
   mov_epi == true and dmv_epi ~= nil and dmv_epi.workspace == 3012 and dmv_epi.follow == false)

-- Si el usuario sigue esperando dentro de Juegos (en STM-1) y abre juego de Epic -> sigue la vista a EPI-2 (3012)
estado.monitors[1].active_workspace = { id = 3021 }
AUNORI.escritorios.entorno[estado.monitors[1].name] = 3
estado.dispatches = {}
local mov2 = AUNORI.escritorios.ubicar_juego({ address = "0xjg2", class = "fortniteclient-win64-shipping.exe", _tienda = "epic", workspace = { id = 3021 } })
local dmv2
for _, d in ipairs(estado.dispatches) do if d.kind == "wmove" then dmv2 = d.t end end
es("06-escritorios: juego de Epic abierto desde Juegos sigue la vista al grupo Epic (EPI-2)",
   mov2 == true and dmv2 ~= nil and dmv2.workspace == 3012 and dmv2.follow == true)

-- Multi-monitor: si el usuario esta en Juegos en el monitor externo (k=1), juego de Epic va a EPI en monitor externo (203011)
estado.monitors[1].focused = false; estado.monitors[2].focused = true
estado.monitors[2].active_workspace = { id = 203021 }
AUNORI.escritorios.entorno[estado.monitors[1].name] = 3
AUNORI.escritorios.entorno[estado.monitors[2].name] = 3
estado.dispatches = {}
local mov3 = AUNORI.escritorios.ubicar_juego({ address = "0xjg3", class = "granjaestelar2.exe", _tienda = "epic", workspace = { id = 203021 } })
local dmv3
for _, d in ipairs(estado.dispatches) do if d.kind == "wmove" then dmv3 = d.t end end
es("06-escritorios: juego de Epic en monitor externo se queda en EPI del monitor externo (203011)",
   mov3 == true and dmv3 ~= nil and dmv3.workspace == 203011 and dmv3.follow == true)
estado.monitors[1].focused = true; estado.monitors[2].focused = false

-- Super + Ctrl + Shift + Q: doble toque para cerrar todo y dejar limpio en Inicio
estado.windows = {
    { address = "0xa", class = "kitty", workspace = { id = 1011 } },
    { address = "0xb", class = "zen", workspace = { id = 1999991 } },
}
AUNORI.escritorios.abiertos = { ["0:1:1"] = true, ["0:3:2"] = true }
estado.dispatches = {}; estado.execs = {}
local r_ct1 = AUNORI.escritorios.cerrar_todo()
es("06-escritorios: cerrar_todo primer toque solo avisa y no cierra",
   r_ct1 == false and #estado.dispatches == 0 and table.concat(estado.execs, "\n"):find("Pulsa otra vez", 1, true) ~= nil)
estado.dispatches = {}; estado.execs = {}
local r_ct2 = AUNORI.escritorios.cerrar_todo()
local cerradas = 0
for _, d in ipairs(estado.dispatches) do if d.kind == "wclose" then cerradas = cerradas + 1 end end
es("06-escritorios: cerrar_todo segundo toque cierra todas las ventanas, limpia abiertos y suena",
   r_ct2 == true and cerradas == 2 and next(AUNORI.escritorios.abiertos) == nil
   and table.concat(estado.execs, "\n"):find("workspace-clean", 1, true) ~= nil)

-- Libre con dos pantallas: cada una vuelve al suyo. La laptop en Libre 1 y la externa en Libre 2; la
-- externa se va a Trabajo y la laptop se usa (el «último Libre» común pasa a ser el 1). Al volver a
-- Libre desde la externa (la cápsula «Li» o Super + Alt), regresa a su Libre 2 y la laptop no cambia
local EL = AUNORI.escritorios
local function L(n) return EL.id(0, 0, 0, n) end
local function activo(i, id)
    for j, m in ipairs(estado.monitors) do m.focused = (j == i) end
    estado.monitors[i].active_workspace = { id = id }
    for _, fn in ipairs(estado.subs["workspace.active"] or {}) do fn() end
end
estado.windows = {
    { address = "0xl1", class = "kitty", workspace = { id = L(1) } },
    { address = "0xl2", class = "zen", workspace = { id = L(2) } },
}
estado.workspaces = { { id = L(1) }, { id = L(2) }, { id = 202001 } }
EL.libre_de = {}; EL.ultimo = {}
EL.entorno["eDP-9"] = 1; EL.entorno["DP-9"] = 1
activo(2, L(2)); activo(1, L(1))
EL.entorno["DP-9"] = 2
activo(2, 202001)          -- la externa entra a Trabajo
activo(1, L(1))            -- se usa la laptop
activo(2, 202001)          -- y se vuelve a la externa
EL.ir_libre("DP-9")
es("06-escritorios: Libre desde la externa vuelve a su Libre 2 y no le quita el 1 a la laptop",
   estado.monitors[2].active_workspace.id == L(2) and estado.monitors[1].active_workspace.id == L(1))
activo(2, 202001)
estado.dispatches = {}
EL.grupo_paso(1)           -- Super + Alt + →: de Inicio al siguiente lugar; con un solo grupo, Libre
es("06-escritorios: Super + Alt a Libre desde la externa tampoco toca la laptop",
   estado.monitors[2].active_workspace.id == L(2) and estado.monitors[1].active_workspace.id == L(1))
-- su Libre lo tiene la otra pantalla: va a otro que no esté a la vista o a uno nuevo, nunca al de la laptop
estado.workspaces = { { id = L(1) }, { id = L(2) }, { id = L(3) }, { id = 202001 } }
estado.monitors[2].active_workspace = { id = 202001 }
EL.libre_de["DP-9"] = 1
es("06-escritorios: si su Libre está a la vista en la laptop, va a otro que no lo esté",
   EL.libre(estado.monitors[2]) == L(3) or EL.libre(estado.monitors[2]) == L(2))
estado.workspaces = { { id = L(1) }, { id = 202001 } }
es("06-escritorios: sin otro Libre fuera de la vista, uno nuevo (el 2) y la laptop sigue en el 1",
   EL.libre(estado.monitors[2]) == L(2))
-- mandar una ventana a Libre desde la externa: va al Libre de la externa, no al que muestra la laptop
estado.workspaces = { { id = L(1) }, { id = L(2) }, { id = 202011 } }
estado.windows = { { address = "0xw", class = "kitty", title = "k", workspace = { id = 202011 }, monitor = estado.monitors[2] } }
estado.active_window = estado.windows[1]
EL.libre_de["DP-9"] = 2
activo(2, 202011)
EL.a_libre()
es("06-escritorios: Super + Shift + 0 en la externa manda la ventana a su Libre 2",
   estado.windows[1].workspace.id == L(2) and estado.monitors[1].active_workspace.id == L(1))
estado.monitors[1].focused = true; estado.monitors[2].focused = false
estado.active_window = nil

-- abrir una app en otro lugar sin moverse ni soltar el foco (13 §5.6)
do
    local regla, enc = nil, {}
    local wr0 = hl.window_rule
    hl.window_rule = function(r)
        regla = r; r.enabled = r.enabled ~= false
        return { set_enabled = function(_, v) r.enabled = v end, is_enabled = function() return r.enabled end }
    end
    estado.workspaces = { { id = 3021 } }
    estado.windows = { { address = "0xtrabajo", class = "kitty", title = "k", workspace = { id = 3021 }, monitor = estado.monitors[1] } }
    estado.active_window = estado.windows[1]
    activo(1, 3021)
    estado.execs, estado.exec_reglas, estado.dispatches, estado.timers = {}, {}, {}, {}
    EL.abrir_en("zen --new-window https://x", "Zen.Web+", "libre")
    local ws = estado.exec_reglas[1] and estado.exec_reglas[1].workspace or ""
    es("06-escritorios: abrir en Libre lanza la app allá, callada, y sin moverse",
       estado.execs[1] == "zen --new-window https://x" and ws:match("^19999%d%d silent$") ~= nil and estado.monitors[1].active_workspace.id == 3021)
    es("06-escritorios: la regla es de esa app, sin foco, y su nombre va literal",
       regla and regla.enabled and regla.no_initial_focus == true and regla.workspace == ws and regla.match.class == "(?i)^zen" .. string.char(92) .. ".web" .. string.char(92) .. "+$" and #estado.dispatches == 0)
    local id = tonumber(ws:match("^%d+"))
    for _, dir in ipairs({ "0xn1", "0xn2" }) do
        local w = { address = dir, class = "Zen.Web+", title = "", workspace = { id = id }, monitor = estado.monitors[1] }
        table.insert(estado.windows, w)
        for _, fn in ipairs(estado.subs["window.open"] or {}) do fn(w) end
    end
    local movio = false
    for _, d in ipairs(estado.dispatches) do if type(d) == "table" and (d.kind == "focus" or d.kind == "wmove") then movio = true end end
    es("06-escritorios: al llegar (también si abre dos), nadie se mueve ni pierde el foco", not movio and estado.monitors[1].active_workspace.id == 3021)
    es("06-escritorios: la regla aguanta la segunda ventana y luego se apaga", regla.enabled == true and (function()
        for _, t in ipairs(estado.timers) do t.fn() end
        return regla.enabled == false and EL.lanzamiento_pendiente == nil
    end)())
    local primera, cuantas = regla, 0
    hl.window_rule = function(r) cuantas = cuantas + 1; return { set_enabled = function(_, v) r.enabled = v end } end
    EL.abrir_en("zen", "Zen.Web+", "libre")
    es("06-escritorios: otra vez la misma app y lugar enciende la misma regla, no agrega otra", cuantas == 0 and primera.enabled == true)
    EL.abrir_en("obsidian", "obsidian", { e = 3, p = 4 })
    es("06-escritorios: si se abre otra cosa antes de que llegue, la regla anterior no se queda encendida", cuantas == 1 and primera.enabled == false)
    es("06-escritorios: también en un elemento, en su último escritorio", (estado.exec_reglas[3].workspace or "") == "3041 silent")
    EL.sin_destino(); EL.lanzamiento_pendiente = nil
    hl.window_rule = wr0
    estado.windows, estado.active_window, estado.workspaces = {}, nil, {}
end

-- El escritorio especial (Super + M): vacío no oscurece la pantalla y dice cómo llenarlo; una ventana va y vuelve
do
    local E, m = AUNORI.escritorios, estado.monitors[1]
    local antes = { m.active_workspace, hl.dispatch }
    for i, x in ipairs(estado.monitors) do x.focused = i == 1 end
    m.active_workspace = { id = 2011 }
    hl.dispatch = function(cmd)       -- el falso no sabe de escritorios especiales: aquí se muestran y esconden
        if type(cmd) == "table" and cmd.kind == "special" then
            m.active_special_workspace = not m.active_special_workspace and { id = -98, name = "special:aunori" } or nil
        end
        antes[2](cmd)
        for _, w in ipairs(estado.windows) do
            if w.workspace and w.workspace.id == "special:aunori" then w.workspace = { id = -98, name = "special:aunori" } end
        end
    end
    estado.execs, estado.windows, estado.active_window = {}, {}, nil
    E.especial()
    es("especial: vacío no se abre y dice cómo llenarlo", m.active_special_workspace == nil
       and pedido("isla", "pildoraCon", "El escritorio especial está vacío: Super + Shift + M le lleva una ventana"))
    E.al_especial()
    es("especial: sin ventana lo dice", pedido("isla", "pildoraCon", "Aquí no hay ninguna ventana"))
    local w1, w2 = { address = "0xe1", workspace = { id = 2011 }, monitor = m }, { address = "0xe2", workspace = { id = 2011 }, monitor = m }
    estado.windows, estado.active_window = { w1, w2 }, w1
    E.al_especial()
    es("especial: la ventana se va y dice con qué verla", w1.workspace.name == "special:aunori" and m.active_workspace.id == 2011
       and pedido("isla", "pildoraCon", "En el escritorio especial: Super + M la muestra y la esconde"))
    estado.active_window = w2; E.al_especial(); E.especial()
    es("especial: con ventanas se abre", m.active_special_workspace ~= nil)
    estado.active_window = w1; E.al_especial()
    es("especial: desde él la ventana regresa aquí y el resto se guarda", w1.workspace.id == 2011 and w2.workspace.name == "special:aunori"
       and m.active_special_workspace == nil)
    -- una pantalla que no existe: se dice, y nada se mueve
    estado.execs = {}
    estado.active_window = w1
    local dos = table.remove(estado.monitors, 2)

    E.ventana_otra_pantalla(1); E.pasar_entorno()
    es("otra pantalla: sin ella, lo dice y nada se mueve", pedido("isla", "pildoraCon", "No hay otra pantalla conectada") and w1.workspace.id == 2011)
    table.insert(estado.monitors, dos)
    hl.dispatch, m.active_workspace, m.active_special_workspace = antes[2], antes[1], nil
    estado.windows, estado.active_window = {}, nil
end

-- 08-reglas
dofile(REPO .. "/hypr/lua/08-reglas.lua")
local wr = {}
for _, r in ipairs(estado.window_rules) do wr[r.name] = r end
es("08-reglas: kitty sin regla propia (sigue la transparencia de todas) y Ajustes con opacity 1.0 override, en mosaico",
   wr["aunori-kitty"] == nil
   and wr["aunori-ajustes"] and wr["aunori-ajustes"].opacity == "1.0 override 1.0 override"
   and wr["aunori-ajustes"].float == false and wr["aunori-ajustes"].size == nil)
es("08-reglas: fullscreen tiene opaque=true", wr["aunori-pantalla-completa"] and wr["aunori-pantalla-completa"].match.fullscreen == true and wr["aunori-pantalla-completa"].opaque == true)
local op_cls = wr["aunori-opacas"] and wr["aunori-opacas"].match.class or ""
es("08-reglas: navegadores/discord/steam/libreoffice/okular/zoom fuera de aunori-opacas",
   not op_cls:find("firefox", 1, true) and not op_cls:find("zen", 1, true) and not op_cls:find("discord", 1, true)
   and not op_cls:find("libreoffice", 1, true) and not op_cls:find("okular", 1, true) and not op_cls:find("zoom", 1, true)
   and not op_cls:find("|steam|", 1, true) and op_cls:find("steam_app_.*", 1, true) ~= nil and op_cls:find("mpv", 1, true) ~= nil)

-- 03-aspecto: el modo juego solo apaga efectos con un juego a la vista, y sobrevive a la recarga
estado.windows = { { address = "0xmj", class = "steam_app_777", workspace = { id = 3021 } } }
estado.monitors[1].active_workspace = { id = 3021 }
estado.monitors[2].active_workspace = { id = 201011 }
AUNORI.aspecto.modo_juego(true)
local mj_visto = AUNORI.aspecto.en_juego == true and estado.configs[#estado.configs].animations ~= nil
    and estado.configs[#estado.configs].animations.enabled == false
estado.monitors[1].active_workspace = { id = 1999991 }   -- el juego queda en otro escritorio
AUNORI.aspecto.revisar_juego()
local mj_oculto = AUNORI.aspecto.en_juego == false and estado.configs[#estado.configs].misc.mouse_move_focuses_monitor == true
estado.monitors[1].active_workspace = { id = 3021 }      -- vuelve al juego
AUNORI.aspecto.revisar_juego()
local mj_vuelve = AUNORI.aspecto.en_juego == true
es("03-aspecto: modo juego solo con el juego a la vista (y vuelve al regresar)", mj_visto and mj_oculto and mj_vuelve)
local esc = AUNORI.escritorios
AUNORI.aspecto = nil
dofile(REPO .. "/hypr/lua/03-aspecto.lua")              -- recarga: la tabla se rehace, el pedido no
AUNORI.escritorios = esc
AUNORI.aspecto.revisar_juego()
es("03-aspecto: el pedido de modo juego sobrevive a la recarga",
   AUNORI.aspecto.pedido_juego == true and AUNORI.aspecto.en_juego == true)
AUNORI.aspecto.modo_juego(false)
estado.windows = {}

-- 09-arranque: encadena import-environment y dbus-update-activation-environment antes de autostart
estado.subs["hyprland.start"] = {}
dofile(REPO .. "/hypr/lua/09-arranque.lua")
estado.execs = {}
for _, fn in ipairs(estado.subs["hyprland.start"] or {}) do fn() end
local ex_arr = table.concat(estado.execs, "\n")
es("09-arranque: import-env y dbus-update encadenados antes de autostart",
   ex_arr:find("import%-environment.*dbus%-update%-activation%-environment.*aunori apps al%-entrar") ~= nil)

print(string.format("Lua F5: %d de %d.", bien, total))
os.exit(bien == total and 0 or 1)
'''

script_path = T / "test_f05.lua"
script_path.write_text(LUA_HARNESS, encoding="utf-8")
env = {
    **os.environ,
    "HOME": str(T / "home"),
    "XDG_CONFIG_HOME": str(T / "config"),
    "XDG_CACHE_HOME": str(T / "cache"),
    "XDG_STATE_HOME": str(T / "state"),
    "XDG_RUNTIME_DIR": str(T / "run"),
    "AUNORI_REPO": str(REPO),
    "AUNORI_TMP": str(T),
    "AUNORI_HYPR_PRUEBA": "0",
}
r = subprocess.run(["lua", str(script_path)], env=env, text=True)
sys.exit(r.returncode)
