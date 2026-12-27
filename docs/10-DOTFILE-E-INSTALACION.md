# 10 — Dotfile e instalación

Aunori se reparte como un repositorio con instalador que cualquiera puede usar en su equipo con CachyOS o Arch. Este documento fija los principios, la estructura, dónde queda cada cosa, la detección del equipo, los módulos y cómo se instala, actualiza y quita.

**Estado:** el instalador, `actualizar`, `desinstalar`, los módulos `raiz` y `nvidia`, la detección y la prueba de portabilidad **ya existen** (`02` §7). Este documento es la meta; lo que falta o cambia se marca **(por hacer)**.

---

## 1. Principios

1. **Nada personal en el repositorio:** ni nombres, ni materias, ni rutas `/home/…`, ni coordenadas, ni cuentas, ni claves. Lo personal vive en `~/.config/aunori/` y lo crea la bienvenida.
2. **Todo por el instalador.** Ningún paso a mano. Lo que necesita `sudo` lo pide el instalador, diciendo antes qué archivo toca. Correrlo otra vez es seguro (idempotente).
3. **Equipo detectado, no supuesto:** pantallas, GPU, batería, retroiluminación, teclado, touchpad, fabricante.
4. **Lo de un equipo concreto es un módulo opcional,** que solo se ofrece si el hardware coincide.
5. **Funciona sin cuentas.**
6. **Se puede quitar:** el desinstalador deja la cuenta como estaba.
7. **Español primero.** Otros idiomas, después de 1.0.
8. **Solo pacman y AUR** (con `paru`). Sin entornos virtuales, `pip` ni Flatpak.

---

## 2. Estructura del repositorio

La de `02` §4.1. Además:

| Carpeta | Qué guarda |
|---|---|
| `paquetes/` | `base.txt` (pacman), `aur.txt` (paru), `opcionales/<módulo>.txt`, `programas/<grupo>.txt` (`basicas` va siempre; lo demás se recomienda) y `usos/<uso>.txt` (§7.1) |
| `plantillas/` | Plantillas de entorno, sugerencias (`sugerencias.json`), ajustes por omisión y esquemas de los JSON |
| `modulos/<nombre>/` | `instalar`, `quitar`, `probar` y su lista de paquetes |
| `sistema/` | `aunori-raiz`, su regla de polkit, `tmpfiles`, plantillas de `logind` y `sleep` |
| `docs/` | Estos documentos |

---

## 3. Dónde queda cada cosa

| Qué | Dónde | Cómo |
|---|---|---|
| Repositorio | Donde se clone (el README usa `~/aunori`) | `git clone` |
| Raíz del repositorio | Variable `AUNORI_DIR` en `~/.config/environment.d/90-aunori.conf` | La escribe el instalador |
| Hyprland | `~/.config/hypr` → `$AUNORI_DIR/hypr` | Enlace |
| Shell | `~/.config/quickshell/aunori` → `$AUNORI_DIR/shell` | Enlace |
| Órdenes | `~/.local/bin/aunori` y los servicios | Enlaces a `$AUNORI_DIR/motor/bin/` |
| Servicios de usuario | `~/.config/systemd/user/aunori-*.service` | Generados con la ruta real |
| Apps al iniciar sesión | `~/.config/autostart` y `/etc/xdg/autostart` | La norma de freedesktop, como en cualquier escritorio (`motor/aunori/al_entrar.py`). Al entrar se espera a la bandeja y se abren; las que repetirían lo de Aunori (blueman, nm-applet, la bienvenida de CachyOS) se apartan solo en esta sesión. Quitar una del sistema en Ajustes › Apps la calla solo en Hyprland |
| Variables de Wayland | `hypr/environment.d/90-aunori.conf` (más las de módulos) | Solo dentro de Hyprland: las lee `hyprland.lua`, las pasa a systemd al arrancar y las quita al salir. La sesión de respaldo y cualquier otro escritorio no heredan nada |
| Lo que solo leen las apps de KDE | `hypr/xdg/`: su esquema de colores, el menú de «Abrir con › Otra aplicación…», y su indexador de archivos (baloo) apagado: Dolphin busca por nombre sin él | Por `XDG_CONFIG_DIRS`, solo dentro de la sesión (`09-arranque.lua`): otro escritorio del equipo no lo ve. La lista de apps que ellas guardan también es aparte (`KDESYCOCA`). La sesión de respaldo lleva su copia en `/usr/share/aunori/respaldo/xdg` |
| Idioma de las apps | `LANG` y `LANGUAGE` en `hypr/datos.lua` | Como las variables de Wayland: solo dentro de Hyprland. Si el sistema está en otro de los cinco idiomas, el elegido en Aunori (es_MX y Aunori en ruso → `ru_RU.UTF-8`); si no, el `LANG` del sistema tal cual, para respetar la región (es_ES, pt_PT) o un idioma que Aunori no tiene |
| Datos, estado, caché, sonidos | `02` §4.2 | — |
| Piezas de sistema | `/usr/lib/aunori/`, polkit, `tmpfiles`, temas de SDDM y Plymouth | `sudo`, por módulo |

---

## 4. Detección del equipo

Al instalar y en cada arranque de sesión; resultado en `hardware.json` y `pantallas.json`. Lo que la persona cambie en Ajustes manda sobre lo detectado: el modo, la escala, el giro, el lado y cuál es la principal. La pantalla de la laptop es una sola aunque su conector cambie de número entre un arranque y otro (pasa con dos gráficas, según cuál cargue primero): lo guardado la sigue. Con menos de 6 GB de memoria o 4 hilos o menos (`modesto`), la primera detección deja encendido el Modo lite (`03` §6.6).

| Qué | Cómo | Qué decide |
|---|---|---|
| Pantallas | `/sys/class/drm` al instalar; `hyprctl monitors -j` en sesión | Principal (la elegida en Ajustes; si no, la interna o la primera), extras, resoluciones de los fondos, escala inicial. Lo hace `aunori hypr pantallas`; lo elegido en Ajustes (modo, escala, posición) se conserva |
| GPU | `lspci -nnk` | Ofrece el módulo `nvidia` |
| Portátil | Batería y tapa en `/sys` y `/proc/acpi` | Ofrece `hibernacion` y `guardian`, y lo de tapa y batería de `reposo` |
| Retroiluminación | `/sys/class/backlight`, `kbd_backlight` | Brillo interno y luz del teclado |
| Teclado | `localectl` | Distribución en Hyprland (y con él, el bloqueo), SDDM y Plymouth |
| Touchpad | `hyprctl devices -j` | Gestos |
| Fabricante | `/sys/class/dmi/id` | Módulos de fabricante |
| Zona, idioma | `timedatectl`, `localectl` | Reloj, fechas, primer día de la semana |

Ningún nombre de pantalla, GPU o fabricante queda escrito en el código.

---

## 5. Capa personal

En `~/.config/aunori/personal/`, lo que cada quien cambia sin tocar el repositorio:

| Archivo | Qué |
|---|---|
| `atajos.json` | Roles, propuestos y atajos propios (`09` §5.3) |
| `hypr.lua` | Lua propio que se carga al final (reglas de ventanas, atajos extra) |
| `paquetes.txt` | Apps personales; las instala `instalar --personal` |

**Roles de apps:** terminal, archivos, navegador, segundo navegador, código, notas, PDF, imágenes, video, música, mensajes, juegos, monitor del sistema. Cada uno se resuelve con lo instalado y las apps predeterminadas del sistema; se cambia en Ajustes › Apps.

**Carpetas:** la de cada elemento es `<base>/<entorno>/<elemento>/`. La base es `~/Documentos/Aunori` o la que se elija (por ejemplo, una carpeta sincronizada).

---

## 6. Módulos

Cada módulo tiene `instalar`, `quitar` y `probar`. El instalador los ofrece según el equipo; los de sistema piden `sudo` uno por uno y antes dicen qué archivos crean.

| Módulo | Se ofrece si | Qué hace | Estado |
|---|---|---|---|
| `raiz` (recomendado) | Siempre | `aunori-raiz` y su regla de polkit (`08` §2) | Existe |
| `nvidia` | Hay GPU NVIDIA | Variables solo en Hyprland; memoria de video al hibernar | Existe |
| `reposo` | Siempre | Cuándo se atenúa, se bloquea y se apaga la pantalla (`hypridle`); en una portátil, además, `logind`, la batería al 5 % y el USB sin despertar (`08` §5.6) | Existe |
| `hibernacion` | Portátil con swap suficiente | Modo `platform`, suspender → hibernar; comprueba que el equipo puede hibernar (`08` §5.6) | Existe |
| `guardian` | Es portátil | Guardián de la funda, diario del reposo y comprobación al volver (`08` §5.6) | Existe |
| `arranque` | Se pregunta (recomendado); sin otra pantalla de entrada en el equipo, va siempre: sin ella no habría por dónde entrar | Temas de SDDM (sobre Wayland) y Plymouth generados desde la paleta, con su gancho del initramfs (`04` §6.1); **entrada directa** tras la contraseña del disco (inicio automático de SDDM). La pantalla de entrada trae su propio respaldo si Hyprland no abre (`04` §6.2) | Existe |
| `niri` (recomendado) | Se pregunta | La **sesión de respaldo** (`02` §5.1): `niri` con barra, lanzador, Wi-Fi, archivos y «Reparar Aunori», sin nada de Aunori por debajo. Si Aunori no abre dos veces seguidas, entra sola. Unos 56 MB. No hace falta otro escritorio instalado, y **no quita ni toca** ninguno que haya | Existe |
| `juegos` | Viene con el uso «Jugar» (§7.1) | Steam y Epic Games Launcher para el entorno Juegos, con el controlador de Vulkan de 32 bits de la tarjeta del equipo (sin preguntar cuál): cada tienda aparece en su barra lateral y sus juegos en el muelle (`06`) | Existe |
| `teclado-rgb` | Hay un teclado MSI MysticLight | Regla udev con `uaccess` (solo quien está sentado en el equipo) para que el color del teclado siga al tema; su brillo está en Ajustes › Teclado (`08` §1) | Existe |
| `asistente` | Se pregunta, con «no» de fábrica | El asistente por voz, con IA (`13`): `whisper-cpp`, su modelo (`small` por omisión; `AUNORI_ASISTENTE_MODELO=base` para uno más chico) y el servicio `aunori-asistente` que escucha con `Super + Espacio`. Sin `whisper-cpp` oye con openai-whisper si está. Sin el módulo, el asistente sigue disponible por texto con `aunori-asistente`. Si ya está Parakeet, no baja otro reconocedor; los modelos se comprueban con su SHA-256. Se apaga o se quita en Ajustes › Asistente (`13` §13.1): si la persona lo apagó, `instalar` pone lo nuevo sin encenderlo ni bajar nada | Existe |
| De otros fabricantes | Si el controlador lo admite | Por ejemplo, luz de otros teclados | Por hacer |

- **Desde Ajustes › Sistema › Módulos** se instalan después, uno por uno (`instalar --solo <módulo>`): solo sus paquetes, su `instalar`, su `probar` y el registro; no toca lo demás ni reinicia la interfaz.
- **Cuáles están se mira en el equipo,** no en el registro (`motor/aunori/modulos.py`): uno quitado a mano con `modulos/<m>/quitar` no vuelve solo en la siguiente actualización, y el asistente cuenta aunque se haya puesto a mano.
- **`archivos`:** una ruta por línea y, tras ` # `, para qué es; se enseña en el idioma de la persona antes de pedir la contraseña.
- **No son módulos** `restic` (respaldo), `rclone` (Drive), CUPS, el cortafuegos ni el núcleo de Easy Anti-Cheat: la fila de Ajustes que los necesita los instala y los enciende (`05` §16, condición 7).

---

## 7. Instalar

```text
./instalar [--simular] [--idioma es|en|pt|it|ru] [--usos a,b|ninguno] [--modulos a,b] [--programas a,b] [--personal] [--actualizar]
./instalar --solo a,b        nada más esos módulos, en un Aunori ya instalado
./instalar --solo-usos a,b   nada más los programas de esos usos
```

| Paso | Qué hace |
|---|---|
| Idioma (1.ª pregunta) | Lo primero en terminal interactiva: pregunta en los cinco idiomas a la vez (`English`, `Español`, `Português`, `Italiano`, `Русский`) con el detectado desde `LANG` por defecto (Enter acepta). Todo lo demás del instalador sale en ese idioma, y se guarda en `ajustes.json` para la bienvenida y la sesión de Hyprland |
| 1. Comprobaciones | CachyOS o Arch; no root; internet (sin él: «escribe `nmtui`, elige tu red y vuelve a intentar»). Pide la **contraseña** (2.ª pregunta) y la mantiene viva hasta el final; si aun así vence, lo dice y suena, en vez de esperar callado |
| 2. Preguntas | **¿Para qué la vas a usar?** (3.ª, §7.1), **¿Instalar lo recomendado?** (4.ª: Enter acepta todo; «no», uno por uno: los módulos que el equipo admite, Tesseract, impresoras y escáneres, y Solaar si hay algo Logitech) y **Nori** (5.ª, con «no» de fábrica y diciendo de qué IA depende). Después no hay ninguna interrupción |
| 3. Paquetes | `base.txt`, `aur.txt` (`--needed`) y `paru` si falta («No Desktop» no lo trae; instalarlo antes cortaba las preguntas), sin preguntas de pacman: los proveedores ambiguos van escritos (`pipewire-jack`, `mesa`, `qt6-multimedia-ffmpeg`). Habilita y genera en `/etc/locale.gen` los locales de los cinco idiomas. Si la lista de paquetes tiene 3 días o más, «actualizar antes el sistema» entra en lo recomendado (`pacman -Syu`): los servidores borran las versiones viejas y la descarga daría 404. Nunca actualiza solo la lista, que deja el equipo a medias |
| 4. Programas | Los de `basicas`, los recomendados y los de cada uso, con lo que depende del idioma (LibreOffice, corrector, sinónimos, datos de Tesseract). Si uno falla, los demás siguen; si AUR no contesta, se salta, se usa la alternativa de los repositorios cuando existe, y al final se dice qué faltó y cómo reintentarlo |
| 5. Respaldo | Lo que se va a reemplazar, a `~/.local/state/aunori/antes-de-aunori/<fecha>/` |
| 6. Enlaces y archivos | §3, con `AUNORI_DIR`, y guarda `idioma.codigo` en `ajustes.json` antes de generar `hypr/datos.lua` |
| 7. Detección | `hardware.json`, `pantallas.json` |
| 8. Generadores | Paletas por hora, GTK, Qt/KDE, kitty, el respaldo del bloqueo (`hyprlock`), íconos coloreados, cursor, fondos para cada pantalla y paisaje, sonidos, datos de Hyprland (`hypr/datos.lua`, también antes del enlace del paso 6, para que Hyprland nunca cargue sin ellos) y con ellos `atajos.json` |
| 9. Servicios | `aunori-shell`, `aunori-sesion`, `aunori-portapapeles`, `aunori-apps.target` (las apps del inicio) y los de los módulos |
| 10. Módulos de sistema | Uno por uno |
| 11. Registro | `instalacion.json`: versión, ruta, módulos y archivos de sistema creados |
| 12. Verificación | `Hyprland --verify-config`, el `probar` de cada módulo y, si el repositorio tiene cambios propios, `pruebas/portabilidad.sh` |
| Listo | Lo que no se pudo instalar, si algo faltó, y **«¿Reiniciar ahora?»** (Enter acepta; dentro de otro escritorio, donde puede haber algo sin guardar, Enter es «no») |

- **De dónde se parte:** CachyOS con **«No Desktop»**, el único camino que se enseña. Ningún escritorio hace falta: `base.txt` trae todo lo que Aunori usa y nada de ella arrastra Plasma. Quien ya tenga otro escritorio pega lo mismo en su terminal; Aunori no lo usa ni lo borra. Lo que ya había llegado con otro programa se apunta como pedido (`pacman -D --asexplicit`), para que no se vaya al quitar ese programa. A quien viene de la 0.1.0 sin usar Plasma, el instalador le dice cómo quitar las piezas que ya sobran; no las quita él.
- **Al actualizar** no pregunta: llega lo que falte de `basicas` y de los usos elegidos, sin cambiar con qué abre la persona cada cosa. Lo que ya se había puesto una vez y no está es porque lo quitó, y no vuelve (`instalacion.json` › `dados`).
- **La consola de texto** no tiene todas las letras: ahí `modulos/comun.sh` (`consola`) cambia ✓ ✗ › « … por signos que sí se ven, y las líneas se doblan a 80 columnas.
- **`--simular`:** dice cada paso sin hacerlo.
- **Fallos:** se detiene, dice qué paso falló y cómo reintentar. Nunca deja el sistema a medias sin decirlo.
- **Bitácora:** `~/.local/state/aunori/instalar.log`.
- **Tiempo:** sin contar las descargas, menos de 5 min (los fondos de cinco paisajes son lo más largo; se generan en segundo plano si hace falta).

### 7.1 Los programas

**Los de todos los días** (`paquetes/programas/basicas.txt`) van siempre, sin preguntar, y cada uno abre ya lo suyo: Dolphin (con vistas previas), Okular, Gwenview, Haruna (video y música), Kate, Ark con `7zip` y `unrar`, Zen (navegador y correo) y kitty, más letras para cualquier idioma. La calculadora, las capturas, el portapapeles, el calendario y las notas ya los trae Aunori.

**Según el uso** (`paquetes/usos/<uso>.txt`: `# nombre`, `# trae`, `# descarga` en MB, `# entorno` y `# modulo`; un paquete con `a|b` prueba `a` y, si no se puede, `b`):

| Uso | Instala | Marca en la bienvenida |
|---|---|---|
| 1. Estudiar | LibreOffice en su idioma, corrector, sinónimos y letras con las medidas de las de Word | Escuela |
| 2. Oficina | Lo mismo | Trabajo |
| 3. Programar | Visual Studio Code (AUR; si no, `code`), `python-pip` y Git | Trabajo |
| 4. Jugar | El módulo `juegos` | Juegos |
| 5. Foto y video | GIMP, Kdenlive y OBS Studio | — |

- Lo elegido queda en `instalacion.json` (`usos`). Ajustes › Sistema › **Programas por uso** enseña cuáles están (se mira en el equipo) y agrega otro (`aunori sis uso <uso>`, que abre `instalar --solo-usos` en una terminal).
- **Con qué se abre cada cosa** lo pone la sesión al entrar (`preferencias.sensatas`), solo en los tipos que nadie eligió. La primera vez reparte la familia entera: el `.mov` va con el `.mp4` y la `.heic` con el `.png`. Después (quien actualiza, o quien ya había elegido lo principal) solo completa lo que ninguna app abre: nada que ya se abría cambia de app. El correo va con su app de correo o, si no hay, con el navegador que la persona eligió.
- **Lo que ninguna app abre** (`motor/aunori/sin_app.py`): dos accesos escondidos (`sistema/apps/`) reciben el doble clic, y Aunori dice qué es y ofrece instalar con qué (`plantillas/tipos.json`); al terminar, el archivo se abre solo. En cuanto hay una app de verdad para ese tipo, se usa ella.
- **Cualquier otra app:** el buscador (`05` §12) ofrece «Instalar» al escribir el nombre de una que no está.

---

## 8. Actualizar

`./actualizar` o Ajustes › Sistema › «Actualizar Aunori»:
1. Se niega si hay cambios locales en el repositorio y lo dice.
2. `git pull --ff-only`. Si no hay nada nuevo y lo que hay ya está aplicado, lo dice y termina: no reinicia la interfaz para nada.
3. Copia los datos de `~/.config/aunori/` a `~/.local/state/aunori/copias/<fecha>/` y, con el módulo `raiz`, toma una instantánea del sistema.
4. `instalar --actualizar`: paquetes nuevos, migraciones de los JSON, regenerar lo generado y los módulos que siguen puestos. El asistente apagado sigue apagado.
5. Reinicia el shell y recarga Hyprland.
6. Muestra lo nuevo del `CHANGELOG.md`.

---

## 9. Desinstalar

`./desinstalar [--simular] [--borrar-datos]`:
- Pide confirmación.
- Quita los módulos en orden inverso, los servicios de usuario y los enlaces; restaura `antes-de-aunori/`.
- **La pantalla de entrada** vuelve a ser la de antes (`/var/lib/aunori/pantalla-anterior`). Si no había ninguna («No Desktop»), se apaga SDDM y vuelve la consola de texto, salvo que alguien haya puesto otro escritorio.
- **GTK:** en los `settings.ini`, que son de la persona, solo se devuelven las tres claves que cambia el tema (`gtk_antes` en `instalacion.json`).
- **Conserva** `~/.config/aunori/`; con `--borrar-datos`, lo manda a la papelera.
- **Paquetes:** los lista para quitarlos a mano; no se desinstalan solos.

---

## 10. Portabilidad

`pruebas/portabilidad.sh` corre en cada instalación y antes de cada publicación, y **falla** si encuentra en el repositorio (fuera de `docs/` y `modulos/`):
- `/home/` o el nombre de quien construye;
- nombres de pantalla escritos fijos (`eDP-1`, `HDMI-A-1`);
- coordenadas;
- `client_secret`, `refresh_token`, `ya29.` o cualquier token;
- direcciones de correo.

---

## 11. Publicación

- **Licencia:** GPL-3.0-or-later.
- **Antes de publicar:** portabilidad en verde; pruebas de `11` en una cuenta limpia y en una máquina virtual; capturas con datos ficticios.
- **Historial de git:** se publica limpio, sin datos personales.

---

## 12. Comprobaciones

- Instalar en una cuenta nueva del mismo equipo: entra a la bienvenida sin errores.
- Instalar en una máquina virtual sin NVIDIA ni batería: no ofrece esos módulos y todo funciona.
- **Desde cero, en CachyOS «No Desktop»,** en español y en inglés: las dos líneas del README sirven tal cual (también con `fish`), las cinco preguntas se leen bien en 80 columnas, y al reiniciar la pantalla de entrada trae Aunori elegido y la bienvenida se abre sola.
- No llega nada del escritorio KDE: `pacman -Qq | grep -xE 'plasma-(desktop|workspace|integration|login-manager)|kwin|xdg-desktop-portal-kde'` no imprime nada.
- Cada uso instala lo suyo y marca su entorno en la bienvenida; dos a la vez, ninguno, y uno agregado después desde Ajustes.
- Texto, PDF, fotos (`.heic`), video, música y comprimidos se abren con doble clic en su app, con vista previa en Dolphin. Un `.docx` sin LibreOffice, o un tipo que nadie conoce, dice qué es y ofrece con qué.
- Con AUR caído la instalación termina, dice qué faltó y cómo reintentarlo.
- Instalar dos veces seguidas: la segunda no cambia nada.
- `--simular` no cambia nada.
- Desinstalar deja `~/.config/hypr` y lo demás como estaban antes.
- En la sesión de respaldo y en otro escritorio no hay ninguna variable ni servicio de Aunori.
- Sin Quickshell o sin Hyprland (desinstalados a propósito), al segundo intento se entra a la sesión de respaldo y «Reparar Aunori» dice qué falta.
- Portabilidad en verde.

---

## 13. En resumen

- **Dónde clonar:** el README usa `~/aunori`; cualquier carpeta sirve.
