#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Revisión de diseño en sesión: abre cada superficie del shell (Inicio, paneles,
cada página de Ajustes, el editor, la tarjeta, los formularios, la bienvenida, el recorrido y el
buscador) y le pide al revisor del shell los textos que se salen de su caja, se cortan o se enciman.
No aplica nada: la bienvenida se recorre sin «Empezar» y todo se cierra al final.
Uso: revisar_diseno.py [--json]"""
import json
import subprocess
import sys
import time


def ipc(*a):
    return subprocess.run(["qs", "-c", "aunori", "ipc", "call", *a], capture_output=True, text=True, timeout=20).stdout.strip()


def hypr(lua):
    subprocess.run(["hyprctl", "eval", lua], capture_output=True, timeout=10)


def revisar(nombre, espera=1.2):
    time.sleep(espera)
    try:
        hs = json.loads(ipc("revisor", "todo") or "[]")
    except ValueError:
        hs = [{"tipo": "error", "texto": "el revisor no respondió", "donde": ""}]
    return [{**h, "pantalla": nombre} for h in hs]


def lugar():
    """El escritorio que se ve en la pantalla con el foco: ahí se devuelve a la persona al terminar."""
    try:
        m = next(x for x in json.loads(subprocess.run(["hyprctl", "-j", "monitors"], capture_output=True, text=True).stdout) if x["focused"])
        return int(m["activeWorkspace"]["id"])
    except (StopIteration, ValueError, KeyError):
        return 0


def main():
    todo, estaba = [], lugar()
    hypr("AUNORI.escritorios.inicio()")
    todo += revisar("Inicio", 2)
    for p in ("centro", "avisos", "calendario", "medios", "apps", "portapapeles", "atajos", "rendimiento", "apagado",
              "pantallas", "captura", "microfono", "bluetooth", "elemento", "misiones", "juegos"):
        ipc("shell", "abrir", p)
        todo += revisar("panel " + p)
        ipc("shell", "cerrar", p)
        ipc("shell", "cerrar", "")
    for pag in ("red", "bt", "sonido", "pantallas", "apariencia", "entornos", "avisos", "teclado", "raton", "apps", "energia",
                "almacenamiento", "impresoras", "privacidad", "fecha", "accesibilidad", "respaldo", "sistema", "cuentas", "asistente"):
        ipc("shell", "ajustes", pag, "")
        todo += revisar("Ajustes › " + pag, 1.6)
    ipc("shell", "cerrar", "ajustes")
    for pes in ("widgets", "muelle", "lateral", "barra", "paisaje", "atajos"):
        ipc("inicio", "pestana", pes)
        todo += revisar("Editar › " + pes)
    ipc("inicio", "salir")
    for tipo in ("entorno", "elemento"):
        ipc("formulario", "abrir", tipo, "")
        todo += revisar("Formulario " + tipo)
        ipc("formulario", "cerrar")
    ipc("avisos", "breve", "Aviso de prueba de la revisión de diseño")
    todo += revisar("Aviso breve", 0.8)
    ipc("vista", "abrir")
    todo += revisar("Vista de grupos")
    ipc("vista", "cerrar")
    ipc("entornos", "mostrar", "1")
    todo += revisar("Selector de entornos", 0.7)
    for n in range(7):
        ipc("revisor", "bienvenida", str(n))
        todo += revisar(f"Bienvenida paso {n + 1}")
    ipc("revisor", "bienvenida", "-1")
    for n in range(1, 11):
        ipc("shell", "recorrido", str(n))
        todo += revisar(f"Recorrido paso {n}", 1.0)
    ipc("shell", "recorrido", "--", "-1")
    if estaba:
        hypr(f"AUNORI.escritorios.ir({estaba})")
    # abrir todas las pantallas deja cargado lo que no se volverá a ver: el shell vuelve limpio
    # (así la medición de reposo de F16 no hereda esta visita)
    subprocess.run(["systemctl", "--user", "restart", "aunori-shell"], check=False)
    time.sleep(6)
    if "--json" in sys.argv:
        print(json.dumps(todo, ensure_ascii=False, indent=1))
    else:
        for h in todo:
            print(f"{h['pantalla']:<26} {h['tipo']:<22} {h.get('sobra', ''):>4}  {h['texto'][:50]:<50}  {h['donde'][-60:]}")
        print(f"Revisión de diseño: {len(todo)} hallazgos.")
    return 1 if any(h["tipo"] != "con…" for h in todo) else 0


if __name__ == "__main__":
    sys.exit(main())
