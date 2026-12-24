# 02 — Arquitectura

Este documento dice **de qué piezas está hecho Aunori, qué hace cada una y cómo se hablan**. El comportamiento visible está en `05`; las acciones del motor, una por una, en `07`.

---

## 1. Las capas

```text
┌──────────────────────────────────────────────────────────────────────┐
│  Shell (Quickshell, shell/)            lo que se ve y se toca        │
│  barras · muelle · paneles · Inicio · avisos · Ajustes               │
├──────────────────────────────────────────────────────────────────────┤
│  Motor (Python, motor/)                la única puerta de cambios    │
│  orden `aunori` · capa de acciones · árbitro de energía              │
├────────────────────────┬─────────────────────────────────────────────┤
│  Servicios de sesión   │  Hyprland (hypr/, config en Lua)            │
│  aunori-sesion         │  ventanas · escritorios · atajos · reglas   │
│                        │  animaciones · desenfoque                   │
│  aunori-portapapeles   │                                             │
│  aunori-sincronizar    │                                             │
├────────────────────────┴─────────────────────────────────────────────┤
│  aunori-raiz (root, lista cerrada, polkit)                           │
├──────────────────────────────────────────────────────────────────────┤
│  Sistema: CachyOS · systemd · PipeWire/WirePlumber · NetworkManager  │
│  BlueZ · UPower · power-profiles-daemon · logind · snapper           │
└──────────────────────────────────────────────────────────────────────┘
```

| Capa | Lenguaje | Qué hace | Qué **no** hace |
|---|---|---|---|
| **Shell** | QML (Quickshell 0.3+) | Dibuja las superficies, escucha eventos y pide cambios al motor | Nunca escribe archivos de datos ni llama a herramientas del sistema para cambiar algo. Solo lee estado y pide |
| **Motor** | Python 3, biblioteca estándar y paquetes de pacman (sin `venv`) | Valida, aplica, verifica y registra cada cambio. Guarda los datos. Decide el perfil de energía | No dibuja nada. No pide contraseñas |
| **Hyprland** | Lua (Hyprland 0.57+) | Compositor: ventanas, escritorios, atajos, reglas, animaciones de ventanas y desenfoque | No guarda datos propios: lee los de Aunori |
| **Servicios de sesión** | Python y bash, unidades de `systemd --user` | Lo que corre siempre mientras dura la sesión: reloj del fondo y clima, portapapeles, sincronización | Solo arrancan dentro de Hyprland |
| **`aunori-raiz`** | Python, en `/usr/lib/aunori/` | Las pocas acciones que necesitan root, de una lista cerrada | Nada fuera de su lista. Nunca el EC |
| **Sistema** | — | Los servicios de siempre de Linux | — |

**Regla de oro:** todo cambio de estado pasa por el motor. El shell, Hyprland, los atajos y las pruebas piden; el motor hace. Así hay un solo lugar donde se valida, se registra y se deshace.

---

## 2. Cómo se comunican

```text
 Shell ──(1) aunori <área> <orden> --json --origen shell──▶ Motor
 Shell ◀─(2) archivos de estado (FileView) ─────────────── Motor
 Shell ◀─(3) evento «aunori ["destino","función",…]» ────── Hyprland ◀── Motor / atajos
 Motor ──(4) hyprctl eval 'AUNORI.…' / hyprctl -j ───────▶ Hyprland
 Shell ◀─(5) eventos de Hyprland (módulo Hyprland) ─────── Hyprland
 Motor ──(6) pkexec /usr/lib/aunori/aunori-raiz <acción> ─▶ aunori-raiz
```

| # | Canal | Para qué | Regla |
|---|---|---|---|
| 1 | **Orden `aunori`** | Pedir un cambio o una consulta | Siempre con `--json` y `--origen` (`shell`, `atajo`, `cli`, `sesion`, `asistente`). Respuesta: `{"ok": bool, "mensaje": str, "datos": {…}}`. Cuesta unos 50 ms (medido) |
| 2 | **Archivos de estado** | Que el shell se entere de los cambios | El motor escribe de forma atómica (temporal y renombrar); el shell los vigila con `FileView`. Nunca se consulta en bucle |
| 3 | **Mensajes a la interfaz** | Abrir, cerrar o alternar superficies, marcar, avisar | Un destino, su función y lo que lleve: `B.shell("vista", "elegir", 2)` en Lua, `interfaz("isla", "pildora", texto)` en el motor. Viajan como un evento propio de Hyprland, por el socket que la interfaz ya escucha: 0.1 ms, en orden y sin lanzar nada. La interfaz dice cuál es su proceso al arrancar (`Ordenes.qml` → `AUNORI.base.interfaz_lista`); si no corre, o el mensaje pasa de 1 000 bytes, va por `qs ipc call` (50 ms y sin orden garantizado) y, si tampoco responde, el atajo usa su respaldo. Los mismos destinos responden a `qs -c aunori ipc call <destino> <función> …` para la terminal, los atajos propios y las pruebas (`Canal.qml`), y ese es también el camino cuando se espera una respuesta |
| 4 | **Lua de Hyprland** | Mover escritorios, ventanas y aplicar aspecto en caliente | En Hyprland 0.57 se usa `hyprctl eval` (el motor) o el mismo socket (la interfaz, `Estado.hypr`) con funciones de `AUNORI.*` definidas en `hypr/lua/`, nunca el viejo `keyword`. Las que hay: `AUNORI.recargar()` (vuelve a leer `datos.lua`), `AUNORI.escritorios.*` (`inicio`, `escritorio n`, `paso ±1`, `nuevo`, `grupo_paso ±1`, `mover n seguir`, `abrir_grupo e p sigla`, `entorno_cambiar e`), `AUNORI.atajos.recargar()`, `AUNORI.atajos.captura(sí/no)` y `AUNORI.atajos.soltar_modo(modo)`. Hyprland escribe el mapa vivo en `$XDG_RUNTIME_DIR/aunori/escritorios.json` (canal 2) |
| 5 | **Eventos de Hyprland** | Saber qué ventanas y escritorios hay | Módulo Hyprland de Quickshell (socket de eventos). Sin consultas periódicas |
| 6 | **`aunori-raiz`** | Lo que necesita root | `pkexec`, regla de polkit: sin contraseña solo en la sesión local activa de quien instaló, y solo esa ruta |

---

## 3. El contrato de una acción

Toda acción del motor sigue los mismos cinco pasos (`07` tiene el catálogo):

1. **Validar** la orden y sus valores. Si algo falta o no sirve, responde `ok: false` con un mensaje que dice qué hacer.
2. **Guardar el estado anterior** (para Deshacer). Si depende de a qué se aplica (una sección de un archivo, un encargo), se lee con el valor ya validado.
3. **Aplicar.**
4. **Verificar** que de verdad quedó aplicado. Si no, lo dice: nunca responde «hecho» sin comprobarlo.
5. **Registrar** en `~/.local/state/aunori/acciones.log`: hora, identificador, valor, origen y resultado.

Lo que no se puede deshacer, o se lleva datos, se confirma en la interfaz antes de pedirlo al motor (`07` §3). Una acción puede pedir confirmación aunque se pueda deshacer (`pedir`): así los cambios grandes de la biografía de un lugar (`13` §8.3). Y una que no se deshace puede no pedirla si no cambia nada (`inocua`): abrir una app, ir a un lugar, poner música.

---

## 4. Dónde vive cada cosa

### 4.1 En el repositorio (se versiona)

```text
aunori/
├── instalar  actualizar  desinstalar     instalador (11)
├── README.md  LICENSE  CHANGELOG.md
├── docs/                                  estos documentos
├── paquetes/                              listas de pacman y AUR, y opcionales por módulo
├── hypr/                                  hyprland.lua, lua/, plantillas (hypridle, xdph)
├── shell/                                 configuración «aunori» de Quickshell
│   ├── shell.qml                          punto de entrada: una instancia por pantalla
│   ├── bloqueo.qml                        pantalla de bloqueo: otro proceso, solo mientras está puesta
│   ├── comun/                             singletons y piezas base: Tema, Estado, Vidrio, Halo, Emergente…
│   ├── controles/                 botones, interruptores, deslizadores, campos, chips, teclas
│   ├── superficies/               una carpeta por superficie de 05: barra/, muelle/, centro/…
│   └── iconos/                            íconos de sistema en SVG (se colorean al instalar)
├── motor/
│   ├── bin/                               aunori, aunori-sesion, aunori-sincronizar…
│   └── aunori/                            paquete Python: una carpeta o módulo por área de 07
├── tema/                                  tema.json (curvas y tiempos), paletas/, generadores
├── fondos/  sonidos/                      generadores (las imágenes y los WAV no se versionan)
├── plantillas/                            plantillas de entorno, ajustes por omisión y esquemas
├── systemd/                               unidades de usuario (plantillas)
├── sistema/                               aunori-raiz, polkit, tmpfiles, logind/sleep
├── modulos/                               módulos opcionales: instalar, quitar, probar
└── pruebas/                               pruebas por pieza y por área (12)
```

Cada superficie es una carpeta con su archivo principal y sus partes, y los controles reutilizables viven aparte. Ningún archivo QML debe pasar de unas 400 líneas.

### 4.2 En el equipo de cada persona (no se versiona)

| Qué | Dónde |
|---|---|
| Datos | `~/.config/aunori/`: `ajustes.json`, `entornos.json`, `elementos.json`, `agenda.json`, `tareas.json`, `pantallas.json`, `hardware.json`, `instalacion.json`, `cuentas.json`, `notas/`, `personal/` |
| Estado | `~/.local/state/aunori/`: `acciones.log`, `instalar.log`, `antes-de-aunori/`, copias previas a cada migración |
| Diarios del sistema | `/var/log/aunori/`: `reposo.jsonl` (diario del reposo), `guardian.log`, `raiz.log`. Los escribe root; se leen sin `sudo` |
| Caché | `~/.cache/aunori/`: fondos y sus capas, `fondo-actual.png`, `atajos.json`, `paletas/` (tablas por altura del sol), `iconos/` (íconos coloreados), `apps/` (colores de kitty, GTK y Qt antes de aplicarlos), `hypr/datos.lua`: tabla de datos sin código para Hyprland (variables, teclado, pantallas, curvas, tiempos, desenfoque, medidas y colores de la hora) que escribe `aunori hypr generar`. Se puede borrar entera: se rehace al iniciar sesión, y si faltan los colores con la sesión abierta, la interfaz los pide y los vuelve a leer sin reiniciarse |
| Sonidos | `~/.local/share/sounds/aunori/` |
| Claves de cuentas | En el llavero del sistema (Secret Service, `gnome-keyring`), nunca en archivos (`12`) |
| Piezas de root | `/usr/lib/aunori/aunori-raiz`, `/usr/share/polkit-1/rules.d/90-aunori.rules`, `/usr/lib/tmpfiles.d/aunori.conf` y lo que agreguen los módulos |

** Nombres de las capas del shell** (los lee `hypr/lua/05-capas.lua`): `aunori-<superficie>` la anima QML y Hyprland solo la desenfoca; `aunori-anim-<superficie>` la anima Hyprland (avisos: desde arriba; vista de grupos: fundido); `aunori-fondo` no se anima ni se desenfoca.

### 4.3 Reglas de los datos

- **Un archivo por tipo de dato,** con campo `version`. El motor migra al leer una versión anterior y deja copia en `~/.local/state/aunori/copias/`.
- **Escritura atómica** siempre (temporal y renombrar). Un corte nunca deja un archivo a medias.
- **Solo el motor escribe** en `~/.config/aunori/`. El shell lee.
- **Los ids son estables** (`alg`, `escuela`), los nombres se pueden cambiar.

---

## 5. Arranque de una sesión

1. **Encendido.** Contraseña del disco (LUKS2) en todas las pantallas conectadas, con Plymouth y los colores que tocan a esa hora (`04` §6.1).
2. **SDDM** con el tema de Aunori, generado desde la paleta activa, sobre un Hyprland mínimo (sin Xorg): solo aparece al cerrar sesión o sin entrada directa. **Aunori** está elegido de antemano; un selector en la misma pantalla permite entrar a la **sesión de respaldo** (§5.1) o a otra que haya instalada. La pantalla de entrada tiene su propia animación de entrada y de salida hacia el escritorio (`05`).
3. **Hyprland** carga `~/.config/hypr/hyprland.lua` (enlace al repositorio). Lee las variables de Wayland y del cursor de `hypr/environment.d/90-aunori.conf`, más las de los módulos instalados.
4. **Al arrancar** (`hypr/lua/09-arranque.lua`): pasa esas variables a `systemd --user` y D-Bus, y abre las apps marcadas para el inicio (`aunori apps al-entrar`, `10` §3).
5. **Servicios** que cuelgan de ese objetivo: `aunori-shell` (Quickshell), `aunori-sesion`, `aunori-portapapeles` y `aunori-sincronizar` (si hay cuentas). Cada unidad lee también el archivo de variables, así que no depende del orden de arranque. `aunori-apps.target` abre las apps del inicio: systemd no deja arrancar `xdg-desktop-autostart.target` a mano, solo si otra unidad la pide. `aunori-bloqueo` no arranca con la sesión: lo abre `aunori-bloquear` (`08` §5.6).
6. **El shell** entra con el fondo en 680 ms y la cascada de Inicio (`04`).
7. **Al apagar, reiniciar o cerrar sesión** el shell hace su animación de salida (`04`, `05`) antes de pedirlo al sistema; nunca la retrasa más de 600 ms.
8. **Al salir** de Hyprland se detiene el objetivo y se quitan las variables de `systemd --user`: la sesión de respaldo, Plasma u otra no heredan nada.

### 5.1 Si Aunori no abre: la sesión de respaldo

Con el módulo `niri` (`10` §6), SDDM no abre Hyprland directamente: abre `/usr/lib/aunori/entrar`, un guion de bash de root que **no usa nada de Aunori** (ni su motor, ni su interfaz, ni su repositorio). Si lo que falla es Aunori, eso sigue en pie.

- **Dos sesiones** en `/usr/share/wayland-sessions/`: «Aunori» (`aunori.desktop`) y «Sesión de respaldo» (`aunori-respaldo.desktop`). Las que ponen los paquetes (Hyprland, niri, Plasma) no se tocan, pero en la pantalla de entrada no salen (`04` §6.2): «Niri» a secas es niri de fábrica, sin apps a la vista ni «Reparar Aunori», y por el nombre se confundía con esta. No es un tercer escalón: si niri no abre, tampoco abre esta. Quien ya usaba niri por su cuenta (su `~/.config/niri/config.kdl` no es el que niri escribe solo) conserva su sesión: el módulo lo anota en `/usr/share/aunori/respaldo/con-niri`.
- **Qué es abrir bien:** Hyprland responde y `aunori-shell` lleva 10 s seguidos en pie. A partir de ahí `entrar` solo espera a que la sesión termine: no vigila nada más, no gasta procesador y nunca vuelve a intervenir.
- **Qué es fallar:** Hyprland no llega a abrir; se cae al abrir (`start-hyprland` lo levanta en modo seguro); o la interfaz se rinde (`failed`) o no arranca en 60 s.
- **La segunda vez va sola:** si falló Hyprland, se vuelve a abrir; si falló la interfaz, solo se levanta la interfaz, sin cerrar nada. **A la segunda falla seguida entra la sesión de respaldo**, en la misma entrada y sin volver a pedir la contraseña.
- **Nunca cierra a la fuerza:** para pasar al respaldo pide a cada ventana que se cierre, como con su ×. Si alguna sigue abierta (quiere guardar), se queda donde está y lo dice; el respaldo entra cuando la persona cierre la sesión.
- **Si el equipo se congela** al abrir y se apaga a la fuerza, también cuenta: la falla se anota **antes** de abrir y se borra al abrir bien. Apagar o salir con normalidad no cuenta.
- **Cuándo se vuelve a intentar con Aunori:** al pedirlo («Volver a Aunori»), después de reparar, o al siguiente encendido si desde entonces cambiaron los paquetes del sistema. Mientras no pase nada de eso, se entra al respaldo: repetir una falla que congela el equipo no ayuda.
- **De una a otra sin salir:** `$XDG_RUNTIME_DIR/aunori-entrada/siguiente` dice qué abrir cuando termine la sesión de ahora (`respaldo` o `aunori`). Lo escriben el menú de apagado y la sesión de respaldo; se usa una vez y se borra.
- **Limpieza entre las dos:** se quitan de `systemd --user` las variables que no estaban al entrar y se detienen los servicios de Aunori.
- **Si el respaldo tampoco abre** (niri necesita aceleración gráfica; sin ella se queda en negro, y por eso se comprueba que haya pantallas), se vuelve a Aunori si de ahí se venía, o a la pantalla de entrada.
- **Lo que recuerda:** `~/.local/state/aunori/entrada/estado` (cuántas fallas seguidas, cuál y cuándo) y `registro.log`, las últimas 200 líneas.

**Qué trae la sesión de respaldo.** niri con su propia configuración (`/usr/share/aunori/respaldo/`; no lee ni escribe `~/.config/niri`), y nada que dependa de Quickshell, de Python ni de Hyprland:

| Pieza | Con qué |
|---|---|
| Barra de arriba: apps, terminal, archivos, navegador, reloj, red, sonido, batería, «Reparar Aunori», «Volver a Aunori» y salir | `waybar` |
| Barra de abajo: las ventanas abiertas, en las dos pantallas (clic para ir a una), y «Cerrar ventana»; sin nada abierto no se ve | `waybar` |
| Bienvenida: qué es esto y tres salidas, reparar, volver a Aunori o seguir trabajando | `fuzzel` |
| Fondo: el de la pantalla de entrada, que ya es el del día | `swaybg` |
| Lanzador (`Super + Espacio`) y menú de salir | `fuzzel` |
| Terminal, archivos | `kitty`, `dolphin` (los que ya hay) |
| Wi-Fi | `nmtui` en la terminal |
| Bloqueo al suspender y a los 10 min | `swaylock` y `swayidle` |

El teclado es el elegido en Aunori y las capturas van a la carpeta de imágenes: `entrar` escribe las dos cosas en `$XDG_RUNTIME_DIR/aunori-entrada/niri.kdl`, que incluye la configuración de fábrica, y lo valida; si niri no lo acepta, abre con la de fábrica sola.

**Quien llega ahí no la conoce, y no tiene que aprender nada:** cada ventana ocupa la pantalla entera, lleva su barra de título con × (la dibuja la app) y aparece abajo en cuanto se abre; niri las pone en fila, y sin esa lista una ventana fuera de la vista parecía perdida. La bienvenida sale un segundo después de entrar: si Aunori falló dice qué pasó y viene marcada «Reparar Aunori»; si se entró por gusto, «Seguir trabajando aquí». Con Esc o un clic fuera se queda uno trabajando, y todo lo que ofrece sigue en la barra.

Los atajos son los de siempre donde existe lo mismo: `Super + Q` cierra, `Super + F` pantalla completa, `Super + L` bloquea, `Super + 1–9` escritorios, `Super + Esc` salir. Las barras hablan en palabras, no con dibujos. En español si Aunori está en español; en inglés con los demás idiomas.

**«Reparar Aunori»** (`/usr/lib/aunori/reparar`; también con `aunori-reparar` desde una consola de texto, `Ctrl + Alt + F3`): revisa y dice en palabras qué falla (disco lleno, núcleo recién actualizado, bibliotecas que no cuadran, enlaces rotos, archivos cambiados, datos dañados) y recomienda **una** de estas, que solo corren si la persona las elige: liberar espacio, reiniciar, actualizar el sistema, reinstalar los programas de Aunori, volver a aplicar Aunori, buscar una versión más nueva y regresar a la anterior. Revisar no cambia nada. Si hay archivos de Aunori cambiados por la persona, lo dice; antes de volver a aplicar ofrece guardarlos aparte (`git stash`), y sin un sí no los toca. Los detalles técnicos se abren aparte. Cómo volver a una instantánea del sistema solo lo explica.

---

## 6. Reglas de construcción

1. **Cada componente QML en su archivo.** Quickshell no resuelve bien componentes en línea al recargar en caliente.
2. **Nunca `sed -i` en QML.** Rompe el vigilante de archivos de Quickshell. Se escribe de forma atómica o se reinicia el servicio.
3. **Ningún `MultiEffect` en una animación infinita.** Solo en transiciones finitas o sombras estáticas.
4. **Carga diferida** (`LazyLoader`) para todo lo que no está siempre a la vista: paneles, Ajustes, editor, asistentes, y las superficies poco usadas (captura y su vista previa, tarjeta del elemento, permisos, modos de pantalla y formularios: `SuperficieDiferida` en `shell.qml`, ~60 MB de RAM y 50 de gráfica). Se crean al pedirse y se descargan al terminar su salida; su `abierto` espera a que existan (`_nacido`) para que la entrada se anime. Lo que se usa a cada rato y debe salir al instante (buscador, `Super + Tab`, `Alt + Tab`, selector de entornos, apagado) sigue siempre cargado.
5. **Un solo implementador a la vez** sobre el repositorio.
6. **Hyprland 0.57+:** `hyprctl eval` para todo lo dinámico; escritorios con ids numéricos fijos (`06`), sin `name:` en las reglas.
7. **Cada pieza con su prueba** antes de darla por terminada (`11`).
8. **Lo que se abre para la persona no vive en el servicio que lo pide.** Apps, archivos, la terminal que actualiza, el grabador, los avisos con botones y lo copiado van en su propio «scope» de systemd (`app.slice`): en el motor con `base.lanzar()` y `base.abrir()`, en la interfaz con `Abrir`. Dentro de `aunori-shell` (o del asistente, o de un encargo), systemd los cierra con él cuando se reinicia, se cae o termina: un documento sin guardar, `pacman` a media actualización. Dos pruebas estáticas lo vigilan (F3 y F4).

---

## 7. En resumen

1. **El motor es una orden suelta:** cada pedido arranca Python (unos 50 ms), lo que alcanza para acciones de hasta 100 ms. Un área que pase de ese tiempo va a `aunori-sesion`, con un socket.
2. **Estructura del shell:** la de §4.1 (`superficies/`, `controles/`).
