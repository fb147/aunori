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
    envs = {},
    zoom = 1,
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
    exec_cmd = function(c) table.insert(estado.execs, c) end,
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
    define_submap = function(name, fn) fn() end,
    bind = function(teclas, accion, opts)
        local h = { teclas = teclas, accion = accion, opts = opts, removed = false, remove = function(self) self.removed = true end }
        table.insert(estado.binds, h)
        return h
    end,
    gesture = function() end,
    timer = function(fn, opts)
        local item = { fn = fn, opts = opts }
        table.insert(estado.timers, item)
        return item
    end,
    get_monitors = function() return estado.monitors end,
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

-- 02-entrada + 03-aspecto
dofile(REPO .. "/hypr/lua/02-entrada.lua")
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

-- 05-capas
dofile(REPO .. "/hypr/lua/05-capas.lua")
local capas = {}
for _, r in ipairs(estado.layer_rules) do capas[r.name] = r end
es("05-capas: regex acepta guiones y reglas banners/vista",
   capas["aunori-qml"].match.namespace == "^aunori-[a-z-]+$"
   and capas["aunori-banners"] and capas["aunori-banners"].animation == "slide top"
   and capas["aunori-vista"] and capas["aunori-vista"].animation == "fade"
   and not capas["aunori-anim-avisos"])

-- 06-escritorios
dofile(REPO .. "/hypr/lua/06-escritorios.lua")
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

-- E.recoger sin mutar en pairs()
E.abiertos = { ["1:1:1"] = true, ["1:2:1"] = true, ["0:1:2"] = true }
E.recoger(1)
es("06-escritorios: recoger migra E.abiertos sin mutar en pairs", E.abiertos["0:1:1"] and E.abiertos["0:2:1"] and E.abiertos["0:1:2"] and not E.abiertos["1:1:1"] and not E.abiertos["1:2:1"])

-- monitor.focused llama borde()
estado.configs = {}
estado.monitors[1].focused = true; estado.monitors[1].active_workspace = { id = 1011 }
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
es("07-atajos: soltar Super confirma aunori-lateral", estado.submap == "" and table.concat(estado.execs, "\n"):find("lateral confirmar", 1, true) ~= nil)

-- vista_entrar d=-1 y d=1
estado.monitors[1].focused = true; estado.monitors[2].focused = false
estado.monitors[1].active_workspace = { id = 1001 }
estado.workspaces = { { id = 1011 }, { id = 1021 }, { id = 1031 } }
E.abiertos = { ["0:1:1"] = true, ["0:1:2"] = true, ["0:1:3"] = true }
estado.execs = {}
AUNORI.atajos.correr("vista-atras")   -- d = -1 desde Inicio -> último (3)
es("07-atajos: vista_entrar(-1) elige el ultimo", table.concat(estado.execs, "\n"):find("vista elegir 3", 1, true) ~= nil)
estado.monitors[1].active_workspace = { id = 1011 }   -- dentro de grupo 1
estado.execs = {}
AUNORI.atajos.correr("vista")         -- d = 1 desde grupo 1 -> siguiente (2)
es("07-atajos: vista_entrar(1) en grupo 1 empieza en el siguiente (2)", table.concat(estado.execs, "\n"):find("vista elegir 2", 1, true) ~= nil)
-- vista_cerrar_grupo en el último grupo restante cierra vista sin leer lista obsoleta
estado.workspaces = { { id = 1011 } }
E.abiertos = { ["0:1:1"] = true }
AUNORI.atajos.correr("vista")
local del_fn
for _, b in ipairs(estado.binds) do if b.teclas == "Delete" then del_fn = b.accion end end
estado.execs = {}
del_fn()
es("07-atajos: vista_cerrar_grupo cierra vista cuando no quedan grupos", estado.submap == "" and table.concat(estado.execs, "\n"):find("vista cerrar", 1, true) ~= nil)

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
local abrir_arg = table.concat(estado.execs, "\n"):match("ventanas abrir ([^\n']+)")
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
es("07-atajos: Super+F6 -> shell ajustes red ''", contiene_cmd(ex_all, "ipc call shell ajustes red ''"))
estado.execs = {}; AUNORI.atajos.correr("salir"); ex_all = table.concat(estado.execs, "\n")
es("07-atajos: Super+Shift+Q fallback hyprctl dispatch \"hl.dsp.exit()\"", contiene_cmd(ex_all, 'hyprctl dispatch "hl.dsp.exit()"'))
estado.execs = {}; AUNORI.atajos.correr("bloquear"); ex_all = table.concat(estado.execs, "\n")
es("07-atajos: bloquear referencia cache/aunori/hyprlock.conf", contiene_cmd(ex_all, "hyprlock -c '" .. T .. "/cache/aunori/hyprlock.conf'"))
estado.execs = {}; AUNORI.atajos.correr("bajar-vol"); ex_all = table.concat(estado.execs, "\n")
es("07-atajos: bajar-vol fallback wpctl", contiene_cmd(ex_all, "wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%-"))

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

-- atajos.json contiene campo raw expandido
local aj_json = AUNORI.base.leer(T .. "/cache/aunori/atajos.json") or ""
es("07-atajos: atajos.json exporta raw expandido",
   aj_json:find('"raw":["SUPER + Escape"]', 1, true) ~= nil
   and aj_json:find('"SUPER + 9"', 1, true) ~= nil
   and aj_json:find('"SUPER + down"', 1, true) ~= nil)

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

-- 09-arranque: encadena import-environment y dbus-update-activation-environment antes de autostart
estado.subs["hyprland.start"] = {}
dofile(REPO .. "/hypr/lua/09-arranque.lua")
estado.execs = {}
for _, fn in ipairs(estado.subs["hyprland.start"] or {}) do fn() end
local ex_arr = table.concat(estado.execs, "\n")
es("09-arranque: import-env y dbus-update encadenados antes de autostart",
   ex_arr:find("import%-environment.*dbus%-update%-activation%-environment.*xdg%-desktop%-autostart%.target") ~= nil)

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
