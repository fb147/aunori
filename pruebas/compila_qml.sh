#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Cada archivo QML del shell compila: un error de sintaxis en una página que se carga
# por nombre (Ajustes › Sistema) pasó inadvertido porque solo falla al abrirla.
set -uo pipefail
cd "$(dirname "$0")/../shell"
arnes="zz-compila-$$.qml"
trap 'rm -f "$arnes"' EXIT
{
    echo "import QtQuick"; echo "import Quickshell"
    find . -name '*.qml' ! -name 'zz-*' -printf '%h\n' | sort -u | grep -v '^\.$' | sed 's|^\./||; s|/|.|g; s|^|import qs.|'
    cat <<'QML'
ShellRoot {
    Component.onCompleted: {
        const fs = Quickshell.env("AUNORI_ARCHIVOS").trim().split(" ")
        let malas = 0
        for (const f of fs) {
            const c = Qt.createComponent(Qt.resolvedUrl(f), Component.PreparePropertyCache)
            if (c.status === Component.Error) { malas++; console.log("MAL " + c.errorString()) }
        }
        console.log("COMPILA " + (fs.length - malas) + " de " + fs.length)
        sale.start()
    }
    Timer { id: sale; interval: 1; onTriggered: Qt.quit() }     // desde onCompleted no hay quien lo oiga: esperaba los 90 s
}
QML
} > "$arnes"
archivos=$(find . -name '*.qml' ! -name 'zz-*' ! -name shell.qml ! -name galeria.qml | sed 's|^\./||' | sort | tr '\n' ' ')
salida=$(AUNORI_ARCHIVOS="$archivos" timeout 90 qs -p "$arnes" 2>&1 | grep -E "MAL |COMPILA " | sed -E 's/^.*qml[^:]*: //')
echo "$salida" | grep "MAL " | sed 's/^/  /'
linea=$(echo "$salida" | grep -o "COMPILA [0-9]* de [0-9]*")
echo "QML: ${linea:-sin respuesta del arnés}"
[ -n "$linea" ] && ! echo "$salida" | grep -q "MAL "
