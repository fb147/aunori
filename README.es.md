# Aunori

**Escuela, trabajo, películas y juegos: cada cosa en su lugar, en la misma computadora.**
Aunori es un escritorio para Linux. Un atajo te lleva de uno a otro, y todo está justo donde lo dejaste.

*[Read in English](README.md)* · [YouTube](https://www.youtube.com/@sistemaunori) · [TikTok](https://www.tiktok.com/@sistemaunori) · [Ko-fi](https://ko-fi.com/fb147)

<img src="docs/imagenes/portada-es.webp" alt="Un juego en pantalla. Entra un aviso: clase en 10 minutos. Con el mismo atajo, la pantalla pasa a ser Escuela, luego Trabajo, Medios, Personal, y otra vez el juego." width="100%">

<sub>Capturas reales con datos inventados. Juego: Hollow Knight, de Team Cherry, que no tiene relación con Aunori.</sub>

## Por qué te puede gustar

- **Un atajo, otra computadora.** `Super + Ctrl + ↓` te lleva de Escuela a Trabajo, Medios o Juegos. Cada uno conserva sus apps, sus ventanas, sus carpetas y su Inicio.
- **Te avisa sin estorbar.** Diez minutos antes de clase, el aviso sale incluso sobre un juego en pantalla completa. El resto del tiempo, el escritorio se hace a un lado: sin sombras ni animaciones, y lo pesado espera a que cierres el juego.
- **Viene completo.** Navegador, PDF, fotos, video y archivos desde el primer día. Lo demás, según para qué uses tu computadora: LibreOffice, Visual Studio Code, Steam y Epic, o GIMP y Kdenlive.
- **Es tuyo, y cuida tu equipo.** Arma tu propio Inicio y elige uno de cuatro paisajes que siguen la hora del día. En equipos modestos, el Modo lite se enciende solo. No necesitas cuenta. Nori, el asistente, es opcional: viene apagado y usa la IA que tú ya tengas (Claude, Gemini u opencode).

## Instálalo

Sobre [CachyOS](https://cachyos.org) **sin escritorio** (en su instalador, elige «No Desktop»), escribe estas dos líneas:

```bash
git clone https://github.com/fb147/aunori
aunori/instalar
```

Contesta cinco preguntas al principio, déjalo trabajar unos minutos y reinicia: al encender ya estás en Aunori.

**¿Nunca has instalado Linux?** [Este video](https://youtu.be/7b399TBp3Gs) te lleva desde la memoria USB hasta tu escritorio, sin saltarse nada. También está [escrito, paso a paso](#instalación).

¿Cambiaste de idea? `aunori/desinstalar` te devuelve la configuración de antes. · [Lo nuevo](CHANGELOG.md)

## Míralo

<table>
  <tr>
    <td width="50%" valign="top"><a href="https://youtu.be/7PWxaHHCK_s"><img src="docs/imagenes/video-1-es.webp" alt="Qué es Aunori: 1 minuto" width="100%"></a><br><sub><b><a href="https://youtu.be/7PWxaHHCK_s">Qué es Aunori</a></b> · 1 minuto</sub></td>
    <td width="50%" valign="top"><a href="https://youtu.be/7b399TBp3Gs"><img src="docs/imagenes/video-2-es.webp" alt="Cómo instalarlo desde cero, con CachyOS incluido: 8 minutos" width="100%"></a><br><sub><b><a href="https://youtu.be/7b399TBp3Gs">Cómo instalarlo desde cero, con CachyOS incluido</a></b> · 8 minutos</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><a href="https://youtu.be/gTKvmVYlWrg"><img src="docs/imagenes/video-3-es.webp" alt="Tus primeros 10 minutos: 6 minutos" width="100%"></a><br><sub><b><a href="https://youtu.be/gTKvmVYlWrg">Tus primeros 10 minutos</a></b> · 6 minutos</sub></td>
    <td width="50%" valign="top"><a href="https://youtu.be/t3mmUk4x9As"><img src="docs/imagenes/video-4-es.webp" alt="Conectar Google, paso a paso: 5 minutos" width="100%"></a><br><sub><b><a href="https://youtu.be/t3mmUk4x9As">Conectar Google, paso a paso</a></b> · 5 minutos</sub></td>
  </tr>
</table>

## Un vistazo

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/imagenes/inicio-es.webp" alt="El Inicio de Aunori: agenda de hoy, pendientes, elementos y el mes" width="100%"><br><sub><b>Inicio.</b> Tu día de un vistazo. Tú decides qué lleva.</sub></td>
    <td width="50%" valign="top"><img src="docs/imagenes/ventanas-es.webp" alt="El entorno Escuela con un PDF de Física junto a la guía de estudio" width="100%"><br><sub><b>Una materia, con sus cosas.</b> Los apuntes y la guía, uno al lado del otro, en Escuela.</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/imagenes/aviso-es.webp" alt="Hollow Knight en pantalla completa con un aviso de clase encima" width="100%"><br><sub><b>Clase en 10 minutos.</b> El aviso sale sobre el juego. <i>Hollow Knight, de Team Cherry.</i></sub></td>
    <td width="50%" valign="top"><img src="docs/imagenes/paisajes-es.webp" alt="El mismo Inicio en Ámbar, Flor, Bosque y Mar" width="100%"><br><sub><b>Cuatro paisajes.</b> Ámbar, Flor, Bosque y Mar. Siguen la hora del día y el clima.</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/imagenes/ajustes-es.webp" alt="La página Apariencia de Ajustes, con todas las páginas a la izquierda" width="100%"><br><sub><b>Ajustes.</b> 20 páginas en una ventana normal, con un buscador que entiende sinónimos.</sub></td>
    <td width="50%" valign="top"><img src="docs/imagenes/nori-es.webp" alt="Chrome recién instalado y abierto, y Nori avisando que ya está" width="100%"><br><sub><b>Nori, si quieres.</b> Escribe «Instala Chrome y ábrelo». Tú pones la contraseña; te avisa cuando está.</sub></td>
  </tr>
</table>

---

## Con detalle

Aunori es un escritorio para Linux hecho sobre **Hyprland** y **Quickshell**. Organiza el trabajo por **entornos** (estudiar, trabajar, descansar, jugar), con superficies de vidrio traslúcido, luz viva, y cuatro paisajes que siguen la hora y el clima.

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
- **Cuatro paisajes vivos.** **Ámbar**, **Flor**, **Bosque** y **Mar**. El fondo de luz (orbes, cintas de seda y el sol, o la luna de noche) se dibuja en GPU según la hora (amanecer, día, atardecer y noche) y el clima, y de la paleta activa nacen todos los colores del escritorio, incluidas las apps GTK, Qt/KDE y kitty. Pueden rotar cada día o quedar fijos.
- **Ajustes (20 páginas).** Una ventana normal, con buscador por sinónimos en los cinco idiomas, deshacer con cuenta atrás de 15 s en cambios críticos de pantalla o teclado, y errores mostrados en la misma fila donde ocurrieron.
- **Modo editar (`Super + E`).** Permite agregar, mover, redimensionar o quitar widgets, apps del muelle, barra lateral y cambiar de paisaje, siempre con Deshacer.
- **Google opcional (con tu propio cliente).** Sincroniza agenda (Google Calendar + iCal de solo lectura) y pendientes (Google Tasks) en dos direcciones, avisa del correo importante sin leer el cuerpo (solo metadatos) y vincula una carpeta de Drive por elemento con `rclone`.
- **Energía y reposo.** Árbitro de energía automático (`Ahorro de batería`, `Normal`, `Máximo rendimiento` y `Juego`), avisos de batería, modo «No dormir» temporal e hibernación real en portátiles compatibles.
- **Modo lite.** Lo mínimo para la gráfica, para cualquier PC modesta, sin perder el aspecto de Aunori: el vidrio esmerilado ya viene dibujado, los paneles se abren en unos pocos cuadros y el fondo está quieto. Se enciende solo con batería baja, en Ahorro de batería y en equipos con menos de 6 GB de memoria o 4 hilos o menos.
- **El juego primero.** En pantalla completa, cuando el equipo lo permite, el juego va directo a la pantalla sin que el escritorio lo componga; lo que aparece encima sale al instante y sin efectos, y el trabajo pesado de Aunori espera a que cierres el juego.
- **Respaldo opcional** con `restic`: cifrado, con versiones, hacia un disco externo o Drive.
- **Nori, el asistente, es opcional.** Solo si lo pides: en el instalador la respuesta de fábrica es no. Hace dos cosas. Peticiones rápidas del equipo, hablando (`Super + Espacio`) o por escrito (`Super + Alt + Espacio`): cambiar un ajuste; abrir, instalar o quitar una app (en una terminal, para que veas todo); dictar, o que te guíe paso a paso para conectar Google. Y, en un entorno con carpeta, pensar ese proyecto contigo. No es para platicar.
  > **Nori no trae una IA propia ni usa una en tu computadora: responde con la que tú ya tengas (Claude Code, Antigravity con Gemini, u opencode), con tu cuenta y por internet. Tu voz se convierte en texto aquí. A esa IA le llega texto, y una imagen de la pantalla solo si preguntas por algo que ves. Lo de todos los días, como subir el volumen, funciona sin IA.**

  Se apaga o se quita entero desde Ajustes. Qué escucha, qué se queda y qué se envía: [PRIVACY.md](PRIVACY.md#el-asistente-con-ia-opcional).
- **Bienvenida y recorrido.** Bienvenida de 7 pasos (empieza eligiendo el idioma) y recorrido interactivo de 10 pasos para dejar todo listo en dos minutos.

---

## Instalación

Aunori se instala sobre **CachyOS** sin ningún escritorio. No hace falta haber usado Linux antes.

1. **Instala CachyOS.** Cuando su instalador pregunte por el escritorio, elige **«No Desktop»**. Al reiniciar sale una pantalla negra con texto: escribe tu usuario y tu contraseña (la contraseña no se ve mientras la escribes; es normal).
2. **Conéctate a internet.** Con cable no hay que hacer nada. Con Wi-Fi, escribe `nmtui`, elige «Activar una conexión» y tu red.
3. **Escribe estas dos líneas**, con Intro al final de cada una:

```bash
git clone https://github.com/fb147/aunori
aunori/instalar
```

4. **Contesta cinco preguntas**, todas al principio; Intro acepta lo sugerido en cada una:
   1. Tu idioma.
   2. Tu contraseña, que hace falta para instalar.
   3. Para qué la vas a usar (abajo).
   4. Si instala lo recomendado: la pantalla de entrada, una sesión de respaldo, energía, y lo que tu equipo tenga (impresoras, tarjeta NVIDIA…).
   5. Si quieres a Nori, el asistente.

   Después ya no pregunta nada: puedes dejarla sola.
5. **Acepta reiniciar.** Al encender, escribe tu contraseña: Aunori abre solo y te da la bienvenida.

¿Ya tienes otro escritorio? Abre tu terminal y pega lo mismo; Aunori no usa tu escritorio ni lo borra.

### Qué programas trae

Siempre, sin preguntar, lo de todos los días: archivos (Dolphin), internet (Zen), PDF (Okular), fotos (Gwenview), video y música (Haruna), texto (Kate), comprimidos (Ark, con `.7z` y `.rar`) y terminal (kitty). Cada uno abre ya lo suyo.

Lo demás, según para qué la uses. Puedes elegir varios (`1 4`) o ninguno:

| | Uso | Qué instala | Descarga |
|---|---|---|---|
| 1 | Estudiar | LibreOffice en tu idioma, corrector y letras compatibles con las de Word | unos 180 MB |
| 2 | Oficina | Lo mismo que Estudiar | unos 180 MB |
| 3 | Programar | Visual Studio Code, Python y Git | unos 350 MB |
| 4 | Jugar | Steam y Epic Games, con el controlador de video de tu tarjeta | unos 250 MB |
| 5 | Foto y video | GIMP, Kdenlive y OBS Studio | unos 260 MB |

Después se agregan en **Ajustes › Sistema › Programas por uso**. Para cualquier otra app, escribe su nombre en el buscador (`Super`): si no la tienes, sale «Instalar». Y si abres un archivo que ninguna app conoce, Aunori dice qué es y con qué se abre.

### Para quien ya conoce Linux

- **Distribución:** CachyOS (probada). **Arch Linux** también sirve; lo que solo está en AUR necesita `paru`.
- **Base:** Hyprland ≥ 0.57 (configuración en Lua) y Quickshell; el instalador comprueba las versiones.
- **Nunca como `root`:** el instalador usa `sudo` solo en los pasos de sistema y dice antes qué archivos toca.
- `aunori/instalar --simular` muestra cada paso sin cambiar nada.
- `--idioma es`, `--usos estudiar,jugar` (o `ninguno`), `--programas ocr,impresion` y `--modulos raiz,arranque` contestan sin preguntar.
- Todo lo reemplazado se respalda antes en `~/.local/state/aunori/antes-de-aunori/`, y la bitácora completa queda en `~/.local/state/aunori/instalar.log`.
- Aunori solo actúa en su propia sesión: la de respaldo, o cualquier otro escritorio que tengas, conservan su aspecto y sus servicios.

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

Aunori incluye cuatro paisajes dinámicos en oscuro, cada uno con dos variantes de acento:

| Paisaje | Paleta y carácter |
|---|---|
| **Ámbar** | Naranja y oro sobre grafito tibio |
| **Flor** | Rosa y durazno sobre ciruela honda |
| **Bosque** | Esmeralda y brote sobre verde profundo |
| **Mar** | Turquesa y espuma sobre azul abismo |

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

Aunori va en la **0.2**: completo para el día a día, y con ideas en camino.

- **Temas de fechas especiales.** Navidad, Año Nuevo, Día de Muertos, Halloween: el escritorio se viste solo ese día. Se quita con un clic y no vuelve hasta el año siguiente.

---

## Apoya el proyecto

Si Aunori te resulta útil o te inspira para personalizar tu escritorio, puedes apoyar su desarrollo o seguir los videos del proyecto:

- **Ko-fi:** https://ko-fi.com/fb147
- **YouTube:** https://www.youtube.com/@sistemaunori

---

## Licencia

Distribuido bajo la licencia **GPL-3.0-or-later**. Consulta el texto completo en [`LICENSE`](LICENSE).
