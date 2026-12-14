// SPDX-License-Identifier: GPL-3.0-or-later
// Consumo y rendimiento del equipo (05 §2.3): CPU, memoria, temperatura, gráficas y batería. Una
// sola lectura para todas las pantallas, con un solo «sh» que lee con «read» (sin abrir otros
// programas): cada 5 s mientras la barra la muestra; cada 2 s con su panel abierto, y entonces
// también la gráfica dedicada (si está despierta) y los programas que más usan la CPU.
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
    property var _antes: null

    readonly property string _base: "read -r l < /proc/stat; echo \"$l\"\n"
        + "while read -r k v u; do case \"$k\" in MemTotal:|MemAvailable:) echo \"$k $v\";; esac; done < /proc/meminfo\n"
        + "for h in /sys/class/hwmon/hwmon*; do [ -r \"$h/name\" ] || continue; read -r n < \"$h/name\"\n"
        + "  case \"$n\" in k10temp|coretemp|zenpower|cpu_thermal) [ -r \"$h/temp1_input\" ] && read -r t < \"$h/temp1_input\" && echo \"temp $t\"; break;; esac; done\n"
        + "for b in /sys/class/power_supply/BAT*; do [ -r \"$b/status\" ] || continue; read -r s < \"$b/status\"; [ \"$s\" = \"Not charging\" ] && s=Lleno; c=0; v=0; p=0; k=-1\n"
        + "  [ -r \"$b/current_now\" ] && read -r c < \"$b/current_now\"; [ -r \"$b/voltage_now\" ] && read -r v < \"$b/voltage_now\"\n"
        + "  [ -r \"$b/power_now\" ] && read -r p < \"$b/power_now\"; [ -r \"$b/capacity\" ] && read -r k < \"$b/capacity\"\n"
        + "  echo \"bat $s $c $v $p $k\"; break; done\n"
        + "for g in /sys/class/drm/card*/device/gpu_busy_percent; do [ -r \"$g\" ] && read -r u < \"$g\" && echo \"gpu $u\" && break; done\n"
    readonly property string _extra: "for d in /sys/bus/pci/drivers/nvidia/0000:*; do [ -r \"$d/power/runtime_status\" ] || continue\n"
        + "  read -r st < \"$d/power/runtime_status\"\n"
        + "  if [ \"$st\" = active ] && command -v nvidia-smi >/dev/null; then echo \"nv $(nvidia-smi --query-gpu=utilization.gpu,temperature.gpu --format=csv,noheader,nounits | head -1)\"; else echo \"nv reposo\"; fi; break; done\n"
        // top da el % de un núcleo: se reparte entre todos, como «Procesador». Sin los hilos del núcleo
        // (kworker y compañía: su cmdline está vacía), que no le dicen nada a la persona
        + "top -b -n 2 -d 0.5 -w 512 -o %CPU | awk -v nucleos=\"$(nproc)\" '/^top -/{f++} f==2 && $1 ~ /^[0-9]+$/ && $12 != \"top\" {"
        + "a=\"/proc/\" $1 \"/cmdline\"; l=\"\"; r=(getline l < a); close(a); if (r <= 0 || l == \"\") next;"
        + " c=$12; for(i=13;i<=NF;i++) c=c\" \"$i; print \"proc\", $9 / nucleos, c; if (++n==4) exit}'\n"

    Process {
        id: medir
        command: ["sh", "-c", r._base + (r.detalle ? r._extra : "")]
        environment: ({ LC_ALL: "C" })
        stdout: StdioCollector { onStreamFinished: r._leer(text) }
    }
    Timer {
        interval: r.detalle ? 2000 : 5000; repeat: true; triggeredOnStart: true
        running: r.enBarra || r.detalle
        onTriggered: if (!medir.running) medir.running = true
    }
    onDetalleChanged: if (detalle && !medir.running) medir.running = true

    function _leer(t) {
        const procs = []
        let dedic = ""
        for (const l of t.trim().split("\n")) {
            const p = l.trim().split(/\s+/)
            if (p[0] === "cpu") {
                const c = p.slice(1).map(Number), ocio = c[3] + (c[4] || 0), total = c.reduce((a, b) => a + b, 0)
                if (_antes && total > _antes.total) cpu = Math.max(0, Math.min(1, 1 - (ocio - _antes.ocio) / (total - _antes.total)))
                _antes = { ocio: ocio, total: total }
            } else if (p[0] === "MemTotal:") memTotal = Number(p[1]) * 1024
            else if (p[0] === "MemAvailable:") { memUsada = Math.max(0, memTotal - Number(p[1]) * 1024); mem = memTotal > 0 ? memUsada / memTotal : 0 }
            else if (p[0] === "temp") temp = Number(p[1]) / 1000
            else if (p[0] === "gpu") gpu = Number(p[1]) / 100
            else if (p[0] === "bat") {
                const a = Number(p[2]), v = Number(p[3]), w = Number(p[4])
                carga = Number(p[5]); cargando = p[1] === "Charging" || p[1] === "Full" || p[1] === "Lleno"
                vatios = p[1] === "Discharging" ? (w > 0 ? w / 1e6 : a * v / 1e12) : -1
            } else if (p[0] === "nv") {
                if (p[1] === "reposo") dedic = "reposo"
                else { const q = p.slice(1).join("").split(","); dedic = String(Number(q[0]) || 0); tempDedicada = Number(q[1]) || -1 }
            } else if (p[0] === "proc" && Number(p[1]) >= 0.1)
                procs.push({ cpu: Number(p[1]), nombre: ({ qs: Idioma.t("Shell de Aunori"), "aunori-sesion": Idioma.t("Sesión de Aunori") })[p[2]] || p.slice(2).join(" ") })
        }
        dedicada = detalle ? dedic : dedicada
        if (detalle) procesos = procs
    }
}
