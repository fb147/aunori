// SPDX-License-Identifier: GPL-3.0-or-later
// Consumo y rendimiento del equipo (05 §2.3): CPU, memoria, temperatura, gráficas y batería. Una
// sola lectura para todas las pantallas, con un solo «sh» que lee con «read» (sin abrir otros
// programas): cada 5 s mientras la barra la muestra; cada 2 s con su panel abierto, y entonces
// también cada núcleo y su frecuencia, el disco, la red, el tiempo encendido, la gráfica dedicada (si
// está despierta) y los programas que más usan la CPU. Guarda los últimos 40 usos de la CPU para su
// gráfica.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: r
    readonly property bool enBarra: ((Estado.ajustes.apariencia || {}).botones || {}).rendimiento !== false
    readonly property bool detalle: !!Estado.panel && Estado.panel.nombre === "rendimiento"
    property real cpu: 0            // 0–1
    property real mem: 0            // 0–1
    property real memUsada: 0       // bytes
    property real memTotal: 0
    property real temp: -1          // °C de la CPU
    property real gpu: -1           // 0–1 de la integrada (gpu_busy_percent), o -1
    property string dedicada: ""    // "" (no hay), "reposo" o el % de uso de NVIDIA
    property real tempDedicada: -1
    property int carga: -1          // % de la batería, o -1 sin batería
    property bool cargando: false
    property real vatios: -1        // lo que gasta la batería al descargarse, o -1
    property var procesos: []       // [{ nombre, cpu }] con el panel abierto
    property var historia: []       // los últimos 40 usos de la CPU (0–1), el más nuevo al final
    property var nucleos: []        // 0–1 por núcleo, con el panel abierto
    property real ghz: -1           // frecuencia media de los núcleos
    property real swapUsada: 0      // bytes
    property real discoUsado: -1    // bytes de la raíz, o -1
    property real discoTotal: 0
    property real bajada: -1        // bytes por segundo por la red (sin «lo»), o -1
    property real subida: -1
    property real encendido: -1     // segundos desde que arrancó el equipo
    property real horasQuedan: -1   // al descargarse: lo que dura la batería a este ritmo
    property var _antes: null
    property var _antesN: []
    property var _antesRed: null

    readonly property string _base: "read -r l < /proc/stat; echo \"$l\"\n"
        + "while read -r k v u; do case \"$k\" in MemTotal:|MemAvailable:|SwapTotal:|SwapFree:) echo \"$k $v\";; esac; done < /proc/meminfo\n"
        + "for h in /sys/class/hwmon/hwmon*; do [ -r \"$h/name\" ] || continue; read -r n < \"$h/name\"\n"
        + "  case \"$n\" in k10temp|coretemp|zenpower|cpu_thermal) [ -r \"$h/temp1_input\" ] && read -r t < \"$h/temp1_input\" && echo \"temp $t\"; break;; esac; done\n"
        + "for b in /sys/class/power_supply/BAT*; do [ -r \"$b/status\" ] || continue; read -r s < \"$b/status\"; [ \"$s\" = \"Not charging\" ] && s=Lleno; c=0; v=0; p=0; k=-1\n"
        + "  [ -r \"$b/current_now\" ] && read -r c < \"$b/current_now\"; [ -r \"$b/voltage_now\" ] && read -r v < \"$b/voltage_now\"\n"
        + "  [ -r \"$b/power_now\" ] && read -r p < \"$b/power_now\"; [ -r \"$b/capacity\" ] && read -r k < \"$b/capacity\"\n"
        + "  e=0; if [ -r \"$b/energy_now\" ]; then read -r e < \"$b/energy_now\"; elif [ -r \"$b/charge_now\" ]; then read -r q < \"$b/charge_now\"; e=$((q * (v / 1000) / 1000)); fi\n"
        + "  echo \"bat $s $c $v $p $k $e\"; break; done\n"
        + "for g in /sys/class/drm/card*/device/gpu_busy_percent; do [ -r \"$g\" ] && read -r u < \"$g\" && echo \"gpu $u\" && break; done\n"
    readonly property string _extra: "while read -r l; do case \"$l\" in cpu[0-9]*) echo \"$l\";; cpu*) ;; *) break;; esac; done < /proc/stat\n"
        + "f=0; n=0; for c in /sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq; do [ -r \"$c\" ] && read -r x < \"$c\" && f=$((f + x)) && n=$((n + 1)); done; [ $n -gt 0 ] && echo \"ghz $((f / n))\"\n"
        + "read -r u x < /proc/uptime; echo \"up $u\"\n"
        + "df -B1 --output=used,size / 2>/dev/null | tail -1 | { read -r a b; echo \"disco $a $b\"; }\n"
        + "awk 'NR > 2 { sub(/:/, \" \"); if ($1 != \"lo\") { rx += $2; tx += $10 } } END { print \"red\", rx + 0, tx + 0 }' /proc/net/dev\n"
        + "for d in /sys/bus/pci/drivers/nvidia/0000:*; do [ -r \"$d/power/runtime_status\" ] || continue\n"
        + "  read -r st < \"$d/power/runtime_status\"\n"
        + "  if [ \"$st\" = active ] && command -v nvidia-smi >/dev/null; then echo \"nv $(nvidia-smi --query-gpu=utilization.gpu,temperature.gpu --format=csv,noheader,nounits | head -1)\"; else echo \"nv reposo\"; fi; break; done\n"
        // top da el % de un núcleo: se reparte entre todos, como «Procesador». Sin los hilos del núcleo
        // (kworker y compañía: su cmdline está vacía), que no le dicen nada a la persona
        + "top -b -n 2 -d 0.5 -w 512 -o %CPU | awk -v nucleos=\"$(nproc)\" '/^top -/{f++} f==2 && $1 ~ /^[0-9]+$/ && $12 != \"top\" {"
        + "a=\"/proc/\" $1 \"/cmdline\"; l=\"\"; r=(getline l < a); close(a); if (r <= 0 || l == \"\") next;"
        + " c=$12; for(i=13;i<=NF;i++) c=c\" \"$i; print \"proc\", $9 / nucleos, c; if (++n==5) exit}'\n"

    Process {
        id: medir
        command: ["sh", "-c", r._base + (r.detalle ? r._extra : "")]
        environment: ({ LC_ALL: "C" })
        stdout: StdioCollector { onStreamFinished: r._leer(text) }
    }
    Timer {
        // el uso sale de comparar dos lecturas: la segunda, en seguida (si no, la barra decía 0 % los primeros 5 s)
        interval: r.detalle ? 2000 : r.historia.length ? 5000 : 800; repeat: true; triggeredOnStart: true
        running: (r.enBarra || r.detalle) && !Latido.bloqueada
        onTriggered: if (!medir.running) medir.running = true
    }
    onDetalleChanged: if (detalle && !medir.running) medir.running = true

    function _uso(c, antes) {   // de una línea «cpu…» de /proc/stat: { ocio, total } y el uso desde la anterior
        const ocio = c[3] + (c[4] || 0), total = c.reduce((a, b) => a + b, 0)
        return { ocio: ocio, total: total, uso: antes && total > antes.total ? Math.max(0, Math.min(1, 1 - (ocio - antes.ocio) / (total - antes.total))) : -1 }
    }
    function _leer(t) {
        const procs = [], nuc = [], antesN = []
        let dedic = "", swT = 0, swL = 0
        for (const l of t.trim().split("\n")) {
            const p = l.trim().split(/\s+/)
            if (p[0] === "cpu") {
                const u = _uso(p.slice(1).map(Number), _antes)
                if (u.uso >= 0) { cpu = u.uso; historia = historia.concat([u.uso]).slice(-40) }
                _antes = u
            } else if (/^cpu\d+$/.test(p[0])) {
                const k = nuc.length, u = _uso(p.slice(1).map(Number), _antesN[k])
                nuc.push(Math.max(0, u.uso)); antesN.push(u)
            } else if (p[0] === "ghz") ghz = Number(p[1]) / 1e6
            else if (p[0] === "up") encendido = Number(p[1])
            else if (p[0] === "disco") { discoUsado = Number(p[1]) || -1; discoTotal = Number(p[2]) || 0 }
            else if (p[0] === "red") {
                const ahora = Date.now(), rx = Number(p[1]), tx = Number(p[2])
                if (_antesRed && ahora > _antesRed.t && rx >= _antesRed.rx) {
                    const dt = (ahora - _antesRed.t) / 1000
                    bajada = (rx - _antesRed.rx) / dt; subida = Math.max(0, tx - _antesRed.tx) / dt
                }
                _antesRed = { t: ahora, rx: rx, tx: tx }
            } else if (p[0] === "SwapTotal:") swT = Number(p[1]) * 1024
            else if (p[0] === "SwapFree:") swL = Number(p[1]) * 1024
            else if (p[0] === "MemTotal:") memTotal = Number(p[1]) * 1024
            else if (p[0] === "MemAvailable:") { memUsada = Math.max(0, memTotal - Number(p[1]) * 1024); mem = memTotal > 0 ? memUsada / memTotal : 0 }
            else if (p[0] === "temp") temp = Number(p[1]) / 1000
            else if (p[0] === "gpu") gpu = Number(p[1]) / 100
            else if (p[0] === "bat") {
                const a = Number(p[2]), v = Number(p[3]), w = Number(p[4])
                carga = Number(p[5]); cargando = p[1] === "Charging" || p[1] === "Full" || p[1] === "Lleno"
                vatios = p[1] === "Discharging" ? (w > 0 ? w / 1e6 : a * v / 1e12) : -1
                const e = Number(p[6]) || 0
                horasQuedan = vatios > 0.5 && e > 0 ? e / 1e6 / vatios : -1
            } else if (p[0] === "nv") {
                if (p[1] === "reposo") dedic = "reposo"
                else { const q = p.slice(1).join("").split(","); dedic = String(Number(q[0]) || 0); tempDedicada = Number(q[1]) || -1 }
            } else if (p[0] === "proc" && Number(p[1]) >= 0.1)
                procs.push({ cpu: Number(p[1]), nombre: ({ qs: Idioma.t("Shell de Aunori"), "aunori-sesion": Idioma.t("Sesión de Aunori") })[p[2]] || p.slice(2).join(" ") })
        }
        // la primera al abrir el panel puede venir sin lo suyo (se pidió antes): no borra lo que ya se ve
        const entera = detalle && nuc.length > 0
        if (entera) dedicada = dedic
        swapUsada = Math.max(0, swT - swL)
        if (entera) { procesos = procs; nucleos = nuc; _antesN = antesN }
        else if (!detalle) { _antesN = []; _antesRed = null }
    }
}
