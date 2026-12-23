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
2. **SDDM** con el tema de Aunori, generado desde la paleta activa, sobre un Hyprland mínimo (sin Xorg): solo aparece al cerrar sesión o sin entrada directa. **Hyprland** está elegido de antemano; un selector en la misma pantalla permite entrar a **Plasma** como respaldo. La pantalla de entrada tiene su propia animación de entrada y de salida hacia el escritorio (`05`).
3. **Hyprland** carga `~/.config/hypr/hyprland.lua` (enlace al repositorio). Lee las variables de Wayland y del cursor de `hypr/environment.d/90-aunori.conf`, más las de los módulos instalados.
4. **Al arrancar** (`hypr/lua/09-arranque.lua`): pasa esas variables a `systemd --user` y D-Bus, y abre las apps marcadas para el inicio (`aunori apps al-entrar`, `10` §3).
5. **Servicios** que cuelgan de ese objetivo: `aunori-shell` (Quickshell), `aunori-sesion`, `aunori-portapapeles` y `aunori-sincronizar` (si hay cuentas). Cada unidad lee también el archivo de variables, así que no depende del orden de arranque. `aunori-apps.target` abre las apps del inicio: systemd no deja arrancar `xdg-desktop-autostart.target` a mano, solo si otra unidad la pide. `aunori-bloqueo` no arranca con la sesión: lo abre `aunori-bloquear` (`08` §5.6).
6. **El shell** entra con el fondo en 680 ms y la cascada de Inicio (`04`).
7. **Al apagar, reiniciar o cerrar sesión** el shell hace su animación de salida (`04`, `05`) antes de pedirlo al sistema; nunca la retrasa más de 600 ms.
8. **Al salir** de Hyprland se detiene el objetivo y se quitan las variables de `systemd --user`: Plasma u otra sesión no heredan nada.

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
