# Aunori

*[Read in English](README.md)* · [YouTube](https://www.youtube.com/@fb147-v) · [Ko-fi](https://ko-fi.com/fb147)

Aunori es un escritorio para Linux hecho sobre **Hyprland** y **Quickshell**. Organiza el trabajo por **entornos** (estudiar, trabajar, descansar, jugar), con superficies de vidrio traslúcido, luz viva, y cinco paisajes que siguen la hora y el clima.

Se reparte como *dotfile*: un repositorio con instalador que detecta el equipo (pantallas, GPU, portátil, teclado) y no lleva datos de nadie. Todo lo personal vive en `~/.config/aunori/`, fuera del repositorio.

Aunori funciona sin cuentas y sin red. Las dos suman, pero nunca hacen falta.

---

## Idiomas

Aunori incluye **cinco idiomas** integrados en el instalador, el shell, el motor, la pantalla de bloqueo, la pantalla de entrada (SDDM) y el arranque (Plymouth):

- **English** (`en`)
- **Español** (`es`, base)
- **Português (Brasil)** (`pt`)
- **Italiano** (`it`)
- **Русский** (`ru`)

El idioma se elige al empezar la instalación, en el primer paso de la bienvenida (una pantalla con un saludo que pasa por los cinco idiomas) o en vivo en **Ajustes › Fecha e idioma › Idioma** (todo el escritorio cambia al instante sin reiniciar; las apps siguen el nuevo idioma al volver a entrar).

### Cómo contribuir una traducción

Cada idioma vive en un solo archivo JSON al estilo de gettext en [`idiomas/`](idiomas/) (por ejemplo, [`idiomas/en.json`](idiomas/en.json)), donde las claves son los textos en español y los plurales son listas con las formas de ese idioma. Para agregar un idioma nuevo:

1. Copia [`idiomas/en.json`](idiomas/en.json) a `idiomas/<código>.json` (p. ej. `idiomas/fr.json`) y traduce `_meta` (código, nombre, locale, respuestas sí/no, días, meses y formato de fecha) y todas las entradas, conservando las variables `{x}` sin traducir sus nombres.
2. Registra el código nuevo en `motor/aunori/idioma.py`, `shell/comun/Idioma.qml`, `plantillas/esquemas/ajustes.json` e `instalar` (además de las cadenas cortas de SDDM y Plymouth).
3. Corre `bash pruebas/f17-idiomas/todo.sh` para comprobar cobertura total de claves, variables y formas plurales.

---

## Qué trae

- **Entornos.** `Personal` de fábrica, más los que agregues desde plantillas: **Escuela**, **Trabajo**, **Medios**, **Juegos** y **Vacía**. Cada uno tiene su Inicio con widgets, su muelle, su barra lateral con sus elementos (materias, proyectos, colecciones, tiendas de juegos) y sus reglas. Cada elemento abre su propio grupo de escritorios, y **Libre** es común a todos.
- **Barra con isla dinámica.** Muestra la hora, los grupos con sus escritorios e íconos, el entorno, la música, las grabaciones y los temporizadores, y la cápsula de **rendimiento** (CPU, memoria y temperatura, con su panel: perfil de energía y lo que más consume). Desde la barra se abren el Centro de control, los avisos, el calendario, el portapapeles y los atajos.
- **Cinco paisajes vivos.** **Ámbar**, **Flor**, **Bosque**, **Mar** y **Cielo**. El fondo de luz (orbes, cintas de seda y el sol, o la luna de noche) se dibuja en GPU según la hora (amanecer, día, atardecer y noche) y el clima, y de la paleta activa nacen todos los colores del escritorio, incluidas las apps GTK, Qt/KDE y kitty. Pueden rotar cada día o quedar fijos.
- **Ajustes (18 páginas).** Una ventana normal, con buscador por sinónimos en los cinco idiomas, deshacer con cuenta atrás de 15 s en cambios críticos de pantalla o teclado, y errores mostrados en la misma fila donde ocurrieron.
- **Modo editar (`Super + E`).** Permite agregar, mover, redimensionar o quitar widgets, apps del muelle, barra lateral y cambiar de paisaje, siempre con Deshacer.
- **Google opcional (con tu propio cliente).** Sincroniza agenda (Google Calendar + iCal de solo lectura) y pendientes (Google Tasks) en dos direcciones, avisa del correo importante sin leer el cuerpo (solo metadatos) y vincula una carpeta de Drive por elemento con `rclone`.
- **Energía y reposo.** Árbitro de energía automático (`Ahorro de batería`, `Normal`, `Máximo rendimiento` y `Juego`), avisos de batería, modo «No dormir» temporal e hibernación real en portátiles compatibles.
- **Modo lite.** Lo mínimo para la gráfica, para cualquier PC modesta, sin perder el aspecto de Aunori: el vidrio esmerilado ya viene dibujado, los paneles se abren en unos pocos cuadros y el fondo está quieto. Se enciende solo con batería baja, en Ahorro de batería y en equipos con menos de 6 GB de memoria o 4 hilos o menos.
- **El juego primero.** En pantalla completa el juego va directo a la pantalla sin que el escritorio lo componga; lo que aparece encima sale al instante y sin efectos, y el trabajo pesado de Aunori espera a que cierres el juego.
- **Respaldo opcional** con `restic`: cifrado, con versiones, hacia un disco externo o Drive.
- **Asistente con IA, opcional.** Solo si lo pides: en el instalador la respuesta de fábrica es no. Hace dos cosas. Peticiones rápidas del equipo, hablando (`Super + Espacio`) o por escrito (`Super + Alt + Espacio`): cambiar un ajuste; abrir, instalar o quitar una app (en una terminal, para que veas todo); dictar, o que te guíe paso a paso para conectar Google. Y, en un entorno con carpeta, pensar ese proyecto contigo. No es para platicar: todavía no sostiene una conversación sobre un juego, una película o lo que hay en pantalla. Tu voz se reconoce en tu computadora y no sale de ella; lo que le pides va, como texto, al programa de IA que elijas entre los que ya tengas (Claude Code, opencode o Antigravity). Se apaga o se quita entero desde Ajustes. Qué escucha, qué se queda y qué se envía: [PRIVACY.md](PRIVACY.md#el-asistente-con-ia-opcional).
- **Bienvenida y recorrido.** Bienvenida de 7 pasos (empieza eligiendo el idioma) y recorrido interactivo de 10 pasos para dejar todo listo en dos minutos.

---

## Requisitos

- **Distribución:** **CachyOS** (probado y recomendado). **Arch Linux** puro también es compatible (requiere `paru` para paquetes de AUR).
- **Entorno gráfico:** **Hyprland ≥ 0.57** (configuración en Lua) y **Quickshell**. El instalador verifica las versiones e instala los paquetes base.
- **Cuenta normal con `sudo`:** el instalador nunca se corre como `root`; pide `sudo` solo en los pasos de sistema y explica antes qué archivos tocará.

---

## Instalación recomendada

1. Instala **CachyOS**. Aunori está probado con dos de los escritorios que ofrece su instalador, y queda igual con los dos:
   - **Plasma Desktop:** lo más sencillo para empezar, porque puedes pegar la línea de abajo en una terminal. Plasma queda instalado e intacto, pero Aunori no lo necesita.
   - **No Desktop:** solo Aunori. Escribes la misma línea en la consola de texto; si usas Wi-Fi, conéctate antes con `nmtui`.
2. Inicia sesión, abre una terminal (en Plasma, Konsole) y pega esta línea:

```bash
git clone https://github.com/fb147/aunori.git ~/aunori && ~/aunori/instalar
```

3. Elige tu idioma (el detectado viene marcado; Intro lo acepta), escribe tu contraseña cuando la pida y responde las preguntas (Intro acepta la opción recomendada). Al terminar, reinicia: la pantalla de entrada ya trae elegida la sesión **Aunori** (sin el módulo `niri`, esa sesión se llama **Hyprland**).

Durante la instalación, el script detecta tu hardware, genera los locales del sistema para los cinco idiomas y pregunta qué **módulos** y **programas opcionales** quieres instalar (Intro acepta lo sugerido: sí a todos, menos al asistente con IA y a LibreOffice):

- **Steam y Epic** se preguntan como módulo `juegos`.
- **Programas (`--programas`):**
  - **Zen** (`navegador`): navegador predeterminado opcional de Aunori (`zen-browser-bin`).
  - **Apps de KDE** (`kde`): Kate, Okular, Gwenview y Ark.
  - **LibreOffice** (`oficina`, «no» por defecto): documentos, hojas de cálculo y presentaciones (`libreoffice-fresh` y el paquete de tu idioma).
  - **Tesseract** (`ocr`): reconocimiento de texto para capturas de pantalla con los datos del idioma elegido.
  - **Impresoras y escáneres** (`impresion`): CUPS, SANE y `sane-airscan`.
  - **Solaar** (`logitech`): ofrecido automáticamente si hay un receptor o dispositivo Logitech conectado.
- **Flags útiles:**
  - `./instalar --simular` muestra cada paso sin modificar el equipo.
  - `./instalar --idioma es` elige el idioma sin preguntar (`es`, `en`, `pt`, `it`, `ru`).
  - `./instalar --modulos raiz,arranque` agrega módulos de sistema después.
  - `./instalar --programas navegador,kde` instala grupos opcionales sin volver a preguntar.
- Todo lo reemplazado se respalda antes en `~/.local/state/aunori/antes-de-aunori/` y la bitácora completa queda en `~/.local/state/aunori/instalar.log`.

La bienvenida aparece sola la primera vez. Aunori solo actúa en su propia sesión: la de respaldo, Plasma o cualquier otro escritorio que tengas conservan su aspecto y sus servicios.

---

## Atajos esenciales

Todos los atajos salen de [`hypr/lua/07-atajos.lua`](hypr/lua/07-atajos.lua) y se pueden ver o cambiar en `Super + F8`.

| Atajo | Qué hace |
|---|---|
| `Super` (toque corto) | Todas las apps |
| `Super + Ctrl + ↑/↓` | Cambiar de entorno |
| `Super + Ctrl + ←/→` | Escritorio anterior o siguiente |
| `Super + Alt + ←/→` | Recorrer Inicio, grupos abiertos y Libre |
| `Super + Alt + ↑/↓` | Recorrer la barra lateral |
| `Super + 0` | Ir a Inicio |
| `Super + Tab` / `Alt + Tab` | Vista de grupos / Cambiador de ventanas |
| `Super + T` | Centro de control |
| `Super + N` | Centro de avisos |
| `Super + I` | Ajustes |
| `Super + Espacio` | Hablarle al asistente, si lo instalaste (mantenla o tócala) |
| `Super + Alt + Espacio` | Escribirle al asistente |
| `Super + E` | Editar Inicio |
| `Super + L` | Bloquear pantalla |
| `Super + Ctrl + Z` | Deshacer lo último que hizo Aunori |
| `Super + F8` | Panel completo de atajos |
| `Super + Esc` | Menú de apagado |

---

## Paisajes

Aunori incluye cinco paisajes dinámicos en oscuro, cada uno con dos variantes de acento:

| Paisaje | Paleta y carácter |
|---|---|
| **Ámbar** | Naranja y oro sobre grafito tibio |
| **Flor** | Rosa y durazno sobre ciruela honda |
| **Bosque** | Esmeralda y brote sobre verde profundo |
| **Mar** | Turquesa y espuma sobre azul abismo |
| **Cielo** | Azul y lavanda sobre pizarra nocturna |

---

## Módulos de sistema

Lo propio de cada equipo vive en `modulos/`:

| Módulo | Se ofrece | Qué hace |
|---|---|---|
| `raiz` *(recomendado)* | Siempre | Instala `aunori-raiz` y su regla de `polkit` para energía, tapa, entrada e instantáneas en sesión local |
| `arranque` | Siempre | Instala el tema de Plymouth y la pantalla de entrada SDDM de Aunori (con raíz cifrada LUKS, entrada directa a Hyprland) |
| `niri` *(recomendado)* | Siempre | La sesión de respaldo: un escritorio sencillo y aparte, con Wi-Fi, archivos y «Reparar Aunori», que entra solo si Aunori no abre dos veces seguidas (unos 56 MB) |
| `juegos` | Siempre | Instala Steam (habilita `multilib` si hace falta) y Epic Games Launcher (`epic-games-launcher-bin`) |
| `nvidia` | Si hay GPU NVIDIA | Aceleración de video, GLX en Hyprland y servicios de reposo del controlador |
| `hibernacion` | En portátiles con swap real | Hibernar en modo `platform` y transición suspender → hibernar |
| `reposo` | En portátiles | Gestión de tapa, botón de encendido, batería al 5 %, USB e inactividad |
| `guardian` | En portátiles | Guardián de funda cerrada y diario de reposo en `/var/log/aunori/reposo.jsonl` |
| `asistente` | Siempre, con «no» de fábrica | El asistente con IA, para peticiones rápidas y tus proyectos: reconocer la voz en tu equipo y el servicio que atiende `Super + Espacio` (unos 500 MB) |

---

## Actualizar y desinstalar

```bash
./actualizar                      # git pull, copia de seguridad y ./instalar --actualizar
./desinstalar                     # quita enlaces, servicios y módulos y restaura el respaldo previo
```

- `desinstalar` conserva tus datos personales en `~/.config/aunori/` salvo que pases `--borrar-datos`.
- Nada se elimina de forma irreversible: lo retirado pasa a la papelera (`gio trash`).
- Los paquetes instalados no se desinstalan automáticamente; las listas están en `paquetes/`.

---

## Para modificar Aunori

- **Regla de oro:** todo cambio de estado pasa por el motor (`motor/bin/aunori <área> <orden>`), con validación, registro y Deshacer.
- **Pruebas:**
  - `bash pruebas/todas.sh` corre la batería completa.
  - `bash pruebas/f17-idiomas/todo.sh` valida los cinco idiomas (claves, variables, plurales, QML y motor).
  - `bash pruebas/portabilidad.sh` falla si queda algún dato personal en el repositorio.
  - `bash pruebas/colores.sh` falla si aparece un color escrito a mano fuera de `Tema.qml`.
- **Especificación completa:** en `docs/` (empieza por [`docs/00-LEEME.md`](docs/00-LEEME.md)).

---

## Lo que viene

Aunori va en la **0.1**: completo para el día a día, y con ideas en camino.

- **Temas de fechas especiales.** Navidad, Año Nuevo, Día de Muertos, Halloween: el escritorio se viste solo ese día. Se quita con un clic y no vuelve hasta el año siguiente.

---

## Apoya el proyecto

Si Aunori te resulta útil o te inspira para personalizar tu escritorio, puedes apoyar su desarrollo o seguir los videos del proyecto:

- **Ko-fi:** https://ko-fi.com/fb147
- **YouTube:** https://www.youtube.com/@fb147-v

---

## Licencia

Distribuido bajo la licencia **GPL-3.0-or-later**. Consulta el texto completo en [`LICENSE`](LICENSE).
