# 08 — Sistema y seguridad

Lo que Aunori hace con el equipo: root, energía, gráficos, reposo, cifrado, instantáneas, actualizaciones y privacidad. Regla general: **lo del equipo se decide solo, con reglas claras, y se explica**; nunca se pide micro-gestionarlo (`01` §7).

---

## 1. Límites que no se cruzan

1. **Root solo por `aunori-raiz`** (§2). Ninguna otra pieza usa `sudo` ni `pkexec`. Los teclados RGB no necesitan root: la regla udev del módulo `teclado-rgb` da acceso con `uaccess`, solo a quien está sentado en el equipo, y solo a los modelos de su lista.
2. **Nunca se escriben registros del controlador embebido (EC).** Sin control de ventiladores ni límite de carga por esa vía.
3. **Sin límite de carga de la batería**. La página de Energía lo marca «No disponible» con el motivo.
4. **Nada de entornos virtuales, `pip` ni Flatpak** para piezas de Aunori: solo paquetes de pacman y del AUR (con `paru`).
5. **Lo que puede dejar el equipo sin red o sin pantalla** se aplica con reversión automática (15 s para pantallas; temporizador para Wi-Fi y Bluetooth en las pruebas).
6. **Antes de cambiar el sistema** (actualizar, instalar, quitar), una instantánea.

---

## 2. `aunori-raiz`

- Programa en `/usr/lib/aunori/aunori-raiz`, dueño root, sin permisos de escritura para nadie más.
- **Lista cerrada** de acciones; cada argumento se valida (tipo, rango, largo máximo). Lo que no está en la lista se rechaza y se registra.
- **Regla de polkit** (`/usr/share/polkit-1/rules.d/90-aunori.rules`): sin contraseña **solo** para esa ruta, **solo** en la sesión local activa y **solo** para quien instaló. Cualquier otro caso pide contraseña en el diálogo del shell.
- **Registro** en el diario del sistema: hora, acción, argumentos y resultado.

| Acción | Para qué | Estado |
|---|---|---|
| `cpu-turbo`, `cpu-frecuencia-max` | Límites de CPU por perfil | Existe |
| `gpu-relojes` | Límite de relojes de la GPU por perfil | Existe |
| `powerd` | Servicio de perfiles | Existe |
| `perfil-escribir` | Escribir el perfil activo | Existe |
| `wifi-revisar` | Recargar el driver del Wi-Fi si no vuelve tras despertar | Existe |
| `instantanea-crear`, `instantanea-listar` | snapper | Existe |
| `logind-tapa` | Qué hace la tapa sin pantalla externa: `suspender-hibernar` (de fábrica), `suspender`, `hibernar` o `nada`. Con pantalla externa, siempre se sigue trabajando | Existe |
| `logind-boton` | Qué hace una pulsación corta del botón de encendido: `hibernar` (de fábrica), `suspender`, `apagar` o `nada`. La pulsación larga siempre apaga | Existe |
| `reposo-config` | Modo de hibernación (`platform` de fábrica, o `shutdown`) y minutos de suspender → hibernar: 5, 10 (de fábrica), 15, 30 o 60 | Existe |
| `entrada-fondo` | El fondo de ahora y 8 colores del día para la pantalla de entrada (SDDM) | Existe |
| `entrada-idioma`, `teclado-arranque` | El idioma de la entrada y del arranque; la distribución con la que se escribe la contraseña del disco | Existe |
| `arranque-tema` | El tema de Plymouth al día con la sesión: idioma, teclado, paletas y tabla del ritmo, en JSON por la entrada estándar (máximo 32 KB). Lo valida y lo dibuja la copia de root del generador (`/usr/lib/aunori/plymouth/`, nunca código de quien llama). Si algo cambió, o la vez anterior no se pudo, el initramfs se rehace en un servicio aparte, de uno en uno, y al apagar se le espera | Existe |
| `cortafuegos-activar` | Activa ufw; nunca lo apaga | Existe |
| `al-encender` | A qué sesión se entra al encender: `aunori` o `respaldo` (`02` §5.1). Cambia `Session=` de la entrada directa, si la hay, y la que viene elegida en la pantalla de entrada. Solo si el módulo `niri` está puesto | Existe |
| `arranque` | Qué arranca primero, el núcleo de los juegos o el de siempre (`06`) | Existe |

---

## 3. Energía

### 3.1 Perfiles

En los selectores angostos (Centro de control, panel de Rendimiento) van cortos: Ahorro · Normal · Máximo · Juego. Los identificadores (`ahorro`, `equilibrado`, `rendimiento`, `juego`) no cambian.

| Perfil | Para qué | Cómo se siente |
|---|---|---|
| **Ahorro de batería** | Batería, biblioteca, clase | Silencioso, frío, sin turbo |
| **Normal** | Casi todo | Silencioso, sin temperaturas dañinas |
| **Máximo rendimiento** | Compilar, renderizar, simular | Toda la potencia y los ventiladores |
| **Juego** | Al abrir un juego | Como Máximo rendimiento, con GPU al máximo. No toca No molestar: los avisos y recordatorios llegan encima del juego (que va a pantalla completa) |

### 3.2 El árbitro

Un solo lugar (`aunori-sesion`) decide el perfil, con esta prioridad:

1. **Seguridad térmica:** si la CPU o la GPU pasan del límite, baja, diga lo que diga lo demás.
2. **Elección manual o juego activo:** gana el más reciente.
3. **Entorno:** su perfil de techo (`06` §2).
4. **Fuente:** con batería, Ahorro de batería; enchufado, Normal.

- **Qué cambia cada perfil en el equipo** (lo aplica el árbitro con `aunori-raiz` y solo si cambió; lo revisa cada minuto por si otra herramienta lo movió):

| Perfil | power-profiles-daemon | Turbo de la CPU | `nvidia-powerd` | Hyprland |
|---|---|---|---|---|
| Ahorro de batería | `power-saver` | Apagado | Apagado | Normal |
| Normal | `balanced` | Encendido | Encendido enchufado, apagado con batería | Normal |
| Máximo rendimiento | `performance` | Encendido | Encendido | Normal |
| Juego | `performance` | Encendido | Encendido | Modo juego |

- **Modo juego de Hyprland:** sin sombras ni animaciones (el desenfoque se queda: detrás de un juego opaco no cuesta nada, y sin él el vidrio de lo que flota se leía mal), y el foco no salta de pantalla con el puntero, **solo mientras el juego está a la vista** en alguna pantalla. Al pasar a otro escritorio vuelven los efectos; al regresar al juego se apagan otra vez. Sobrevive a una recarga de Hyprland.
  - **El juego sin componer:** en pantalla completa, cada cuadro del juego va directo a la pantalla (`render.direct_scanout`), sin que Hyprland lo componga: menos trabajo para la gráfica y menos retraso. Se apaga al salir del modo juego. Si algo aparece encima (un aviso, un panel), Hyprland vuelve a componer mientras se ve. **No pasa en todos los equipos:** con NVIDIA y más de una tarjeta, Hyprland dibuja el puntero por software (`cursor:no_hardware_cursors` en automático), y mientras se vea el puntero el juego se compone como siempre (`hyprctl monitors`: `directScanoutBlockedBy` dice `SW`; visto el 27 de diciembre con un juego real). Falta ver si basta con que el juego lo esconda; cambiar esa opción solo durante el juego está por probar en un equipo así.
  - **Las pantallas del juego:** Hyprland anota en `$XDG_RUNTIME_DIR/aunori/juego.json` las pantallas donde se ve el juego (`{"pantallas": ["HDMI-A-1"]}`, vacía sin juego; al cargar empieza vacía).
- **Encima del juego, nada se anima** (`03` §6.6): con el juego a la vista en la pantalla que se usa, lo que sale encima (avisos, el indicador de volumen y brillo, los paneles) aparece y se va al instante, sin sombras, brillos ni partículas, y el vidrio con cuerpo. En la otra pantalla todo se ve como siempre. El fondo de la pantalla del juego no cambia mientras se juega (ni guarda la foto para el bloqueo): se pone al día al cerrarlo.
- **Lo pesado espera al juego:** con un juego abierto (`juego` en `energia.json`), cada cuarto de hora `aunori-sesion` solo anota la hora y el sol para el shell. El clima, los colores de kitty, el ritmo y el paisaje del día, la pantalla de entrada, la de arranque (rehacer el initramfs) y los cuadros del bloqueo esperan; al cerrar el juego se ponen al día en los siguientes 10 s. El árbitro, los recordatorios, la luz nocturna, No molestar y la sincronización siguen igual (son ligeros).
- **Enfriar:** pasado el límite (CPU 95 °C, 97 °C jugando; GPU 87 °C) baja el perfil; no vuelve a subir hasta que la CPU baja de 88 °C y la GPU de 80 °C. Mientras tanto el motivo dice «enfriando CPU (91 °C)».
- **El motivo siempre se ve** en el Centro de control: «Juego: lo pidió Steam», «Ahorro de batería: con batería al 18 %».
- **Automático** devuelve el control al árbitro.
- Cambiar de entorno nunca pisa una elección manual.

### 3.3 Batería

- Aviso al 20 % (`battery-low`, con «Perfil Ahorro»), aviso crítico al 10 %, **hibernar al 5 %**.
- Con 20 % o menos y sin cargador, los efectos pasan a `ninguno` (`03` §5.2).
- Con 20 % o menos o en el perfil Ahorro de batería, el **Modo lite** se pone solo (`03` §6.6): vidrio ya dibujado, animaciones de pocos cuadros (con 20 % o menos, ninguna) y el fondo quieto; el árbitro lo anota en `energia.json` (`modo_lite`) y, si cambió, regenera los datos de Hyprland.

---

## 4. Gráficos

- **Detección al instalar** (`10`): GPU integrada, dedicada o ambas; fabricante.
- **Con NVIDIA** (módulo `nvidia`): sus variables de Wayland solo dentro de Hyprland, nunca en otras sesiones. Memoria de video guardada al hibernar.
- **En la primera instalación** el equipo usa la GPU dedicada siempre (MUX en dedicado); Aunori no cambia el MUX.
- Si al volver del reposo la imagen se congela, se registra y se avisa (§5.5).

---

## 5. Reposo

### 5.1 Qué hace cada cosa

| Acción | Qué pasa | Consumo | Para volver |
|---|---|---|---|
| Bloquear | Pantalla de bloqueo; todo sigue | Normal | Contraseña de sesión |
| Suspender | La memoria sigue con energía | Bajo | 2 s + contraseña de sesión |
| **Hibernar** | La memoria (y la de la GPU) se guardan **en el disco, cifradas**, y el equipo **se apaga del todo** | Cero | Botón + contraseña del disco (~20–30 s), todo como estaba |
| Apagar · Reiniciar | Se cierran las apps | Cero | Arranque limpio |

**Hibernar es un apagado real** (modo `platform`, S4): el equipo queda apagado y solo lo despiertan el botón y la tapa (el USB no, §5.2 regla 8). *En este equipo, el modo `shutdown` (S5) guardaba la imagen pero se colgaba sin apagarse, con los ventiladores encendidos (6 de diciembre); `platform` sí apaga.*

### 5.2 Reglas automáticas

1. **Tapa cerrada con pantalla externa:** se sigue trabajando en la otra; la de la laptop se apaga y sus ventanas pasan allá (`06` §5). La pantalla de entrada hace lo mismo.
2. **Tapa cerrada sin pantalla:** suspende y, a los 10 min, hiberna.
3. **Inactividad:** a los 9 min todas las pantallas se oscurecen despacio (una capa de la interfaz, no el brillo del panel: los monitores externos también avisan), se bloquea a los 10 y las pantallas se apagan a los 11; con batería suspende a los 15 y hiberna 10 min después; enchufado no se suspende solo, salvo que se elija en Ajustes › Energía › «Suspender enchufado». Un equipo sin batería es siempre «enchufado»: antes se dormía a los 15 min como si fuera una portátil.
4. **Batería al 5 %:** hiberna.
5. **Una orden explícita siempre se cumple.** «No dormir» solo detiene el reposo automático y se apaga solo (1 h, 2 h o al cerrar una app). Nunca queda activo para siempre.
6. **Guardián de la funda:** tapa cerrada, sin pantalla y despierto 2 min después → hiberna a la fuerza. Con «No dormir», solo si pasa de 90 °C. Si la hibernación falla, apaga de forma ordenada.
7. **Si algo impide hibernar,** avisa con sonido y mensaje, y dice qué. Nunca se queda encendido en silencio.
8. **El USB no despierta el equipo;** solo la tapa y el botón.
9. **Núcleo sin hibernación** (el de Easy Anti-Cheat arranca con `lockdown=integrity`, que la apaga): la tapa usa `HandleLidSwitch=sleep` con `SleepOperation=suspend-then-hibernate suspend`, así que suspende; el guardián y la suspensión por inactividad también suspenden en vez de hibernar; la batería al 5 % apaga (UPower) y el menú Energía muestra «Hibernar» desactivado con el motivo. Con el núcleo de siempre todo sigue igual.
10. **Núcleo actualizado y sin reiniciar:** no se hiberna. La sesión la guarda el núcleo que está corriendo y la abriría el nuevo, que la descarta: se perdería todo lo abierto (pasó el 7 de diciembre). Al actualizar, `aunori-nucleo` lo apaga en `/run/systemd/sleep.conf.d/` y se quita solo al reiniciar. Mientras tanto es como la regla 9, y el menú Energía dice que hay que reiniciar.

### 5.3 Diario del reposo

Cada suspensión, hibernación y regreso se anota con hora, motivo, temperatura y si todo volvió bien. En Ajustes › Energía › «Diario del reposo» sale un renglón por descanso (`motor/aunori/reposo.py`): cuánto, por qué, la batería y lo que no volvió. Una sesión hibernada que no se pudo recuperar se avisa al entrar, una vez.

Al anotar nunca se le pregunta nada a la GPU: en ese momento está dormida, y preguntarle retrasaba 5 s cada ida y de 2 a 3 s cada regreso.

### 5.4 Al volver

- **De hibernar o suspender:** todo como estaba (la sesión nunca se cerró).
- **De apagar o reiniciar:** escritorio limpio, con lo marcado «al iniciar sesión» en segundo plano (sincronización de cuentas, KDE Connect, Tailscale si están instalados).

### 5.5 Comprobación al volver

Wi-Fi (si no responde en 10 s, `wifi-revisar`), Bluetooth, pantalla externa y GPU. De la GPU solo cuenta lo que el núcleo diga después de volver, y una pantalla que pierde un cuadro al encender no es un fallo: solo si no para. Lo que falle se anota y lo avisa `aunori-sesion`.

### 5.6 Cómo está hecho

| Pieza | Módulo | Dónde |
|---|---|---|
| Hibernar en modo `platform`; suspender → hibernar a los 10 min | `hibernacion` | `/etc/systemd/sleep.conf.d/90-aunori.conf` |
| No hibernar tras actualizar el núcleo (§5.2, regla 10) | `hibernacion` | `/usr/lib/aunori/aunori-nucleo`, desde el gancho de pacman `/etc/pacman.d/hooks/95-aunori-nucleo.hook` |
| No perder la sesión hibernada por tardar en escribir la contraseña del disco | `arranque` | `sistema/arranque/hibernada`, un generador de systemd que solo vive en el initramfs. systemd espera 2 minutos al disco con la sesión guardada y los cuenta desde que enciende; aquí se cuentan desde que el disco se abre, así que uno que ya no está tampoco deja el equipo esperando. Sin el módulo `arranque` queda lo de systemd |
| Tapa y botón (§5.2, reglas 1 y 2) | `reposo` | `/etc/systemd/logind.conf.d/90-aunori.conf`; se recarga sin cerrar la sesión |
| Batería: aviso al 20 %, crítico al 10 %, hibernar al 5 % | `reposo` | `/etc/UPower/UPower.conf.d/90-aunori.conf` |
| El USB no despierta | `reposo` | Regla de udev `/etc/udev/rules.d/90-aunori-usb.rules`, sin nombres del equipo |
| Inactividad (§5.2, regla 3) | `reposo` | `hypridle` con `modulos/reposo/hypridle.conf`, en el servicio de usuario `aunori-inactividad`, que cuelga de `hyprland-session.target`: nunca corre en otro escritorio. «Con corriente» lo dice `modulos/reposo/hay-corriente`, que cuenta también los cargadores USB-C y los inalámbricos |
| Bloquear | `reposo` y la sesión | `motor/bin/aunori-bloquear`, la única puerta, y el servicio `aunori-bloqueo` (abajo) |
| Guardián de la funda (§5.2, regla 6) | `guardian` | `/usr/lib/aunori/aunori-guardian`, servicio root que revisa cada 15 s; modo `--prueba` con tapa, pantallas y temperatura falsas |
| Diario del reposo (§5.3) y comprobación al volver (§5.5) | `guardian` | Gancho `/usr/lib/systemd/system-sleep/aunori-diario`; escribe `/var/log/aunori/reposo.jsonl`, legible sin `sudo` (lo escribe root al dormir y al despertar) |

- **La pantalla de bloqueo.** Quien tapa la sesión es Hyprland (protocolo `ext-session-lock`), no la ventana: si el programa que la dibuja se cae, la sesión sigue tapada.
  - **Una sola puerta:** `aunori-bloquear`. La usan `Super + L`, el menú de apagado, la inactividad, «antes de dormir» y `aunori sesion bloquear`. Abre el servicio y no termina bien hasta que Hyprland confirma que ya tapa: suspender espera a eso.
  - **Si se cae,** el servicio la levanta en 0.1 s y retoma el mismo bloqueo (`misc:allow_session_lock_restore`). **Si no puede** (no tapa en 3 s, o se cae cinco veces seguidas), entra `hyprlock`. En ninguno de los casos se ve el escritorio.
  - **Solo abre la contraseña** (PAM, `system-auth`). El proceso no escucha órdenes: ni atajo, ni `ipc`, ni modo de prueba. Las actualizaciones de Aunori no lo tocan mientras está puesto.
  - **Los intentos** los cuenta `pam_faillock` (de fábrica, 3 fallos y 10 min de espera); se avisa antes del que obliga a esperar y se dice cuánto falta.
  - **Si alguna vez quedara tapada sin campo** (aviso de Hyprland de que el bloqueo murió), desde otra consola (`Ctrl + Alt + F3`), con tu usuario: `systemctl --user restart aunori-bloqueo`. Para usar siempre `hyprlock`: `systemctl --user mask aunori-bloqueo`; para volver, `unmask`.
- **Antes de dormir y al volver** (`modulos/reposo/antes-de-dormir` y `al-despertar`, desde `hypridle`): antes, el fondo vivo se pausa para no disputar la GPU mientras NVIDIA guarda la memoria de video, los avisos de USB, cargador y micrófono se callan, y la sesión se bloquea. Al volver, espera a `nvidia-resume`, vuelve a abrir la pantalla de bloqueo si estaba puesta (con NVIDIA, sus texturas no sobreviven a la suspensión; la sesión sigue tapada mientras tanto), despierta las pantallas externas con un ciclo de DPMS, reinicia el shell si dejó de responder y devuelve los avisos 8 s después (o a los 60 s, si el gancho no llegó).
- **«No dormir»** es un bloqueo de logind (`idle` y tapa, nunca `sleep`) a nombre de `aunori`, que se quita solo. Desde F2 lo respetan el guardián y logind; la orden `aunori energia no-dormir <1h|3h|30min|no>` y el Centro de control lo encienden.
- **NVIDIA:** la memoria de video la guardan los servicios del controlador (`nvidia-suspend`, `nvidia-hibernate`, `nvidia-resume`, `nvidia-suspend-then-hibernate`) en `/var/tmp`, con `/etc/modprobe.d/90-aunori-nvidia.conf` (`PreserveVideoMemoryAllocations=1`, `UseKernelSuspendNotifiers=0`). Lo pone el módulo `nvidia` y pide reiniciar una vez. *Con los notificadores del kernel, en las dos primeras hibernaciones (6 de diciembre) la GPU volvió con errores de sincronización (`nv_drm_semsurf_fence_wait_ioctl`) y kitty se congeló.*

---

## 6. Cifrado del disco

- **LUKS2** en todo el disco salvo la partición de arranque. Una contraseña al encender y **entrada directa** a la sesión (`04` §10).
- **Llave de recuperación:** una segunda contraseña larga, guardada fuera del equipo.
- La imagen de hibernación vive en el disco cifrado, así que también va cifrada.
- La pantalla de la contraseña usa la distribución del teclado del sistema (para la ñ y la @); se prueba antes de depender de ella.
- **Protege** el equipo apagado o hibernado; **no** el encendido o suspendido (ahí protege el bloqueo). Por eso, para la calle, hibernar.
- **El llavero** (`gnome-keyring`) se abre solo al entrar y nunca pide nada; guarda las claves de cuentas (`12`).

---

## 7. Instantáneas y actualizaciones

- **snapper** en btrfs, con instantánea antes y después de cada operación de pacman (ya viene en CachyOS) y antes de cada «Actualizar Aunori».
- **Volver a una instantánea:** desde el menú de arranque (Limine) o Ajustes › Sistema, con confirmación.
- **Actualizar el sistema:** Ajustes › Sistema muestra cuántas hay, de cuánto, y si alguna toca el kernel, la GPU o Hyprland (en ese caso, lo dice y recomienda reiniciar después). Nunca se actualiza solo.
- **Actualizar Aunori:** `git pull` del repositorio y el instalador en modo actualizar, con copia de los datos antes (`10`).

---

## 8. Privacidad

- **Indicadores** en la barra: pantalla compartida, cámara, micrófono (`05` §2.3).
- **No molestar** automático al compartir pantalla.
- **Portapapeles:** nunca guarda lo marcado como contraseña; se vacía con confirmación.
- **Cortafuegos** (`ufw`): activo, solo entradas que la persona permite.
- **Contraseña al despertar:** siempre.
- **Ubicación:** solo la ciudad elegida para el clima y el sol; nada más la usa.
- **Nada sale del equipo** salvo: el clima (Open-Meteo, solo coordenadas aproximadas) y las cuentas conectadas (`12`).

---

## 9. Respaldo

**Qué es.** Una copia de **los archivos de la persona** (las carpetas que elija) en otro lugar, con **versiones**: se puede recuperar un archivo como estaba ayer o hace un mes, aunque se haya borrado o dañado. No es lo mismo que:
- las **instantáneas** (§7), que cuidan el **sistema** y viven en el mismo disco;
- **Drive** (`12`), que **sincroniza**: si se borra algo aquí, se borra allá.

**Aunori no obliga a nada.** El respaldo viene **apagado** y cada persona decide si lo usa, **qué** respalda, **dónde** y **cuándo**, en **Ajustes › Respaldo**. Sin `restic`, la página solo ofrece instalarlo.
- **Qué:** las carpetas de la persona y las de sus entornos, «Datos de Aunori» (`~/.config/aunori`) y cualquier otra con el selector. No se ofrecen las que ya van dentro de otra. Fuera siempre: cachés, temporales, `node_modules` y lo montado de la red.
- **Dónde:** un disco externo (aparece solo al conectarlo), una carpeta de la red o Google Drive, en una carpeta aparte (`aunori-respaldo`). En el mismo disco que los archivos se puede, con aviso. No puede ir dentro de lo que se copia.
- **Cuándo:** a mano, diario o semanal. La mira `aunori-sesion` cada minuto: empieza cuando toca **y** hay corriente, el disco está, el llavero está abierto, hay red (sin datos medidos, para Drive) y no se está jugando. Si falta algo, la fila dice qué y empieza sola al resolverse. La primera, al encenderlo.
- **La copia no es de la ventana:** corre en su propia unidad (`aunori-copia`), con prioridad baja, y sigue al cerrar Ajustes. Cómo va (contando, copiando, ordenando…) lo escribe el motor en `$XDG_RUNTIME_DIR/aunori/respaldo.json`; se puede detener y no deja candados.
- **Cómo:** `restic`, cifrado y con versiones, todas del equipo en un grupo. Se guardan todas las de 3 días, una por día de 7, una por semana de 5 y una por mes de 12. Cada semana se libera espacio; cada mes se lee un trozo al azar, y si algo está dañado se avisa.
- **Si no cabe,** quita lo que dejaron las copias cortadas y lo intenta otra vez; si aun así no cabe, lo dice. Un corte de luz deja un candado: el siguiente intento lo quita.
- **La clave** se crea al encenderlo y va al llavero; la página pide guardarla fuera del equipo hasta que la persona dice «Ya la guardé». Al copiarla no queda en el historial del portapapeles, y nunca va escrita en una orden. Vale con mayúsculas, espacios o sin guiones.
- **Un equipo nuevo:** al elegir un lugar que ya tiene respaldo pide su clave; con ella se ven sus versiones y las copias nuevas se suman. La que hubiera en el llavero no se pierde.
- **Llavero cerrado** (la contraseña de entrada no es la suya): al pedir algo que lo necesita sale su ventana, y la página y Cuentas traen «Abrir el llavero». Lo programado nunca la abre: espera.
- **Recuperar:** se elige una versión por su fecha, se recorre como cualquier carpeta y llega a `~/Recuperado/<fecha>`, sin tocar lo que hay. Antes se mira si cabe.
- **Avisos:** si una copia programada falla (uno por día), si quedaron archivos sin leer, si lleva más de 7 días sin poder hacerse o si la copia está dañada.

**Un solo selector de archivos** (`selector.py`): el del portal del sistema, el mismo de las apps. Lo usan el respaldo, la imagen de fondo y las VPN.

---

## 10. Comprobaciones

- `aunori-raiz` rechaza una acción fuera de la lista y un argumento fuera de rango, y lo registra.
- Sin sesión activa (por SSH), la regla de polkit pide contraseña.
- Diez ciclos de hibernar y volver con navegador, editor, terminal y archivos abiertos: todo vuelve.
- **La funda:** hibernar, guardar 30 min sin cargador; al sacarla, fría, con la misma batería (±1 %) y todo como estaba; el diario lo confirma.
- Tapa sin pantalla: suspende y a los 10 min hiberna; mover el ratón no la despierta.
- Con «No dormir» activo, Hibernar desde el menú funciona.
- Al volver: Wi-Fi en menos de 10 s, Bluetooth, audio, pantalla externa y GPU sin tropiezos.
- La contraseña del disco con ñ y @ se escribe bien; la llave de recuperación abre el disco.
- Batería al 5 % (simulada): hiberna.
- El árbitro: abrir Steam → Juego con su motivo; cerrar Steam → vuelve; elegir Ahorro a mano y cambiar de entorno → sigue en Ahorro.
- En la sesión de respaldo y en otro escritorio no aparece ninguna variable de Aunori ni de NVIDIA de Hyprland.
- La sesión de respaldo se bloquea al suspender y a los 10 min sin usarse.

---

## 11. En resumen

- **Tapa y botón** los maneja `aunori-raiz` (`logind-tapa`, `logind-boton`), con valores cerrados.
- **Respaldo:** opcional, apagado de fábrica; cada persona elige qué, dónde y cuándo (§9).
- **Juego** es un cuarto perfil, visible solo con un juego abierto.
- **Reposo:** botón de encendido = hibernar; valores cerrados de `logind-tapa`, `logind-boton` y `reposo-config` (§2); diario en `/var/log/aunori/reposo.jsonl`; avisos visibles en F8; «No dormir» como bloqueo de logind, con su orden en F4; bloqueo propio, con `hyprlock` de respaldo (§5.6).
