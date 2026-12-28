# Privacy

*[Leer en español](#privacidad)*

Aunori is a desktop that runs entirely on your computer. It has no server, no user accounts of its own and no telemetry: the Aunori project never receives any of your data.

## What leaves your computer

Only what the services you use need:

- **Weather:** the city you choose (approximate coordinates) goes to Open-Meteo to get the forecast.
- **Google, only if you connect it:** Aunori talks directly from your computer to Google, with the OAuth client you register in your own Google Cloud project. Nothing passes through anyone else.
- **Other calendars, only if you add one by its link (iCal):** they are downloaded from that address.
- **Aunori web, only if you connect your own server:** tasks, upcoming exams, subjects and projects sync directly with the server address you configure over Tailscale. [Details below](#aunori-web-optional).
- **The AI assistant, only if you install it:** what you ask it, as text, goes to the AI program you choose. [Details below](#the-ai-assistant-optional).

## Google data

Aunori only asks for the services you turn on:

| Service | Permission | What for |
|---|---|---|
| Calendar | Read and write events; read the list of calendars | Show your events in Aunori and create or move them from it |
| Tasks | Read and write tasks | Keep your to-dos the same on your computer and your phone |
| Drive | Drive access | Sync only the folders you link (the reduced permission can't see files uploaded from your phone) |
| Gmail | Metadata only (sender, subject, labels) | Notify you of important mail; the content of your messages is never read |

What comes from Google stays on your computer (`~/.config/aunori`, `~/.local/state/aunori` and your linked folders). The access key is kept in your system keyring, never in a file. Aunori does not share it with anyone, use it for advertising or use it to train AI models. There is one exception, and you decide it: if you install the AI assistant, your upcoming events and pending tasks go to the AI you chose so that it can answer you, unless you turn that off ([details](#the-ai-assistant-optional)). Aunori's use and transfer of information received from Google APIs adheres to the [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), including the Limited Use requirements.

## The AI assistant (optional)

Aunori works the same without it. The installer asks whether you want it, and the default answer is no. **Settings › Assistant** turns it off (it stops listening and sends nothing) or removes it.

**What it listens to.** Your microphone, only while you call it with its key, and for a few seconds after it answers, in case you go on (**Keep the conversation going** turns that off). What it hears then that doesn't seem meant for it is dropped on your computer; if it isn't clear, the AI you chose decides. You can also wake it by saying its name; that is off until you turn it on, and then the microphone stays open and your computer itself recognizes the name.

**What stays on your computer.** Your voice: it becomes text on your computer, and the audio is neither saved nor sent. Its spoken answers are made on your computer too. Each conversation is saved as text in your folders (**Keep the conversations** turns that off); if you sync one of those folders with Google Drive, it goes along.

**What is sent, and to whom.** Common requests, such as “turn the volume up”, are solved on your computer without any AI. Everything else goes as text to the AI program you chose from the ones you already have (Claude Code, opencode or Antigravity), with your own account: to that company, never to the Aunori project. If the one you prefer does not answer, the next one you have installed is asked. What you said goes together with what it needs to understand you:

| What | How to turn it off |
|---|---|
| Date and time, the environment, subject or project you are in, the names of the files in its folder, its notes for AIs (`CONTEXTO … .md`) and the last few exchanges | It always goes |
| Your environments, your events for the next 14 days, pending tasks, notes and game missions, and the names of your latest downloads | **Know your calendar and tasks** |
| The state of your computer: displays, sound, names of networks and Bluetooth devices, battery, open apps and weather | **Know your computer** |
| The title of the window in front and what is playing | **See the active window** |
| The content of files in the folder you are in, when it needs them | **Read files** (it asks you first) |
| A picture of your screen, only when you ask about something you see. It always tells you, never shows password managers, and the picture is deleted afterwards | **See the screen** |

- **Long jobs** (“fix the spelling in my report”) are given to Claude Code, which can read the files in that folder, but not write them. You are asked first.
- **What comes from Google:** if you connected it, the events and tasks above include Google's. Your mail is never sent.
- **What that company does with it** is set by its terms and your account. Some free models may keep what they receive, or use it to improve: check the one you choose, or turn off the options above.
- **Music and searches:** when you ask for a song, its name is looked up on YouTube; a search opens in your browser.
- **Installing or removing apps:** your system's package manager does it. If the app isn't in your system's repositories, its name is looked up in the AUR (aur.archlinux.org).
- **The step-by-step Google guide** lives on your computer and works without any AI. Your client secret is pasted in Settings, never to the assistant: if you type it to it by mistake, it doesn't send it or save it, and it doesn't look at your screen in the steps where the secret shows.
- **Installing it** downloads its speech models and voices from Hugging Face, GitHub and PyPI.

## Disconnecting Google

**Settings › Accounts › Disconnect Google** removes the key from the keyring and stops syncing. Your local copies stay, and nothing is deleted in Google. You can also remove access at any time from <https://myaccount.google.com/permissions>.

## Aunori web (optional)

Aunori works 100% without a server. Connecting **Settings › Accounts › Aunori web** is opt-in and only talks directly to the private server address you enter (`https://…ts.net` over Tailscale), approved once with a 6-digit code. No password or token is stored on your computer.

- **By default when connected:** tasks, upcoming exams, School subjects (name, code, color, schedule) and Work projects sync both ways, plus priority/goal summaries from your server.
- **Also your folders (off by default):** syncs your Work project folders both ways and uploads your School subject folders one way, skipping hidden files (`.git`, `.env`), symlinks, heavy build/dependency folders and private keys. Short AI session notes in `.aunori/conversaciones.jsonl` inside synced folders are sent to your server's log.
- **Remote jobs from your phone:** only run when **Also your folders** is on. Claude Code runs read-only inside an isolated sandbox (`bwrap`, hiding the rest of your home directory and session sockets) with secret patterns denied for `Read`, `Grep` and `Glob`. Nothing is written until you approve it, and executable, hidden, script or build files must be reviewed and applied locally.
- **Disconnecting** forgets the server address and sync state; your local and server files remain untouched.

## Contact

Questions about privacy: open an issue at <https://github.com/fb147/aunori/issues>.

---

# Privacidad

Aunori es un escritorio que funciona entero en tu computadora. No tiene servidor, ni cuentas propias, ni telemetría: el proyecto Aunori nunca recibe tus datos.

## Qué sale de tu computadora

Solo lo que necesitan los servicios que usas:

- **Clima:** la ciudad que eliges (coordenadas aproximadas) va a Open-Meteo para traer el pronóstico.
- **Google, solo si lo conectas:** Aunori habla directo desde tu computadora con Google, con el cliente de OAuth que registras en tu propio proyecto de Google Cloud. Nada pasa por nadie más.
- **Otros calendarios, solo si agregas uno por su enlace (iCal):** se bajan de esa dirección.
- **Aunori web, solo si conectas tu propio servidor:** tus pendientes, exámenes, materias y proyectos se sincronizan directo con la dirección de tu servidor por Tailscale. [Los detalles, abajo](#aunori-web-opcional).
- **El asistente con IA, solo si lo instalas:** lo que le pides va, como texto, al programa de IA que elijas. [Los detalles, abajo](#el-asistente-con-ia-opcional).

## Datos de Google

Aunori solo pide los servicios que enciendes:

| Servicio | Permiso | Para qué |
|---|---|---|
| Calendar | Leer y escribir eventos; leer la lista de calendarios | Ver tus eventos en Aunori y crearlos o moverlos desde ahí |
| Tasks | Leer y escribir tareas | Tener tus pendientes iguales en la computadora y en el teléfono |
| Drive | Acceso a Drive | Sincronizar solo las carpetas que vinculas (el permiso reducido no ve lo que subes desde el teléfono) |
| Gmail | Solo metadatos (remitente, asunto, etiquetas) | Avisarte del correo importante; nunca se lee el contenido de tus correos |

Lo que llega de Google se queda en tu computadora (`~/.config/aunori`, `~/.local/state/aunori` y tus carpetas vinculadas). La llave de acceso se guarda en el llavero del sistema, nunca en un archivo. Aunori no lo comparte con nadie, ni lo usa para publicidad ni para entrenar modelos de IA. Hay una sola excepción, y la decides tú: si instalas el asistente con IA, tus próximos eventos y tareas pendientes van a la IA que elegiste para que pueda contestarte, salvo que lo apagues ([detalles](#el-asistente-con-ia-opcional)). El uso y la transferencia que Aunori hace de la información recibida de las API de Google cumple la [Política de datos de usuario de los servicios de las API de Google](https://developers.google.com/terms/api-services-user-data-policy), incluidos los requisitos de uso limitado.

## El asistente con IA (opcional)

Aunori funciona igual sin él. El instalador pregunta si lo quieres, y la respuesta de fábrica es no. En **Ajustes › Asistente** se apaga (deja de escuchar y no envía nada) o se quita.

**Qué escucha.** Tu micrófono, solo mientras lo llamas con su tecla. También se le puede despertar diciendo su nombre; eso viene apagado, y si lo enciendes el micrófono se queda abierto y es tu computadora la que reconoce el nombre.

**Qué se queda en tu computadora.** Tu voz: se convierte en texto en tu equipo, y el audio no se guarda ni se envía. Sus respuestas en voz alta también se hacen en tu equipo. Cada conversación se guarda como texto en tus carpetas (se apaga con **Guardar las conversaciones**); si sincronizas una de esas carpetas con Google Drive, va con ella.

**Qué se envía, y a quién.** Lo común, como «sube el volumen», se resuelve en tu computadora sin ninguna IA. Lo demás va, como texto, al programa de IA que elijas entre los que ya tengas (Claude Code, opencode o Antigravity), con tu propia cuenta: a esa empresa, nunca al proyecto Aunori. Si el que prefieres no responde, se le pregunta al siguiente que tengas instalado. Junto con lo que dijiste va lo que necesita para entenderte:

| Qué | Cómo se apaga |
|---|---|
| La fecha y la hora, el entorno, materia o proyecto en que estás, los nombres de los archivos de su carpeta, sus notas para las IAs (`CONTEXTO … .md`) y los últimos turnos de la conversación | Va siempre |
| Tus entornos, tus eventos de los próximos 14 días, tareas pendientes, notas y misiones de juegos, y los nombres de tus últimas descargas | **Conocer tu agenda y tus tareas** |
| Cómo está tu equipo: pantallas, sonido, nombres de redes y aparatos Bluetooth, batería, apps abiertas y clima | **Conocer tu equipo** |
| El título de la ventana de enfrente y lo que está sonando | **Ver la ventana activa** |
| El contenido de archivos de la carpeta en que estás, cuando lo necesita | **Leer archivos** (antes te pregunta) |
| Una imagen de tu pantalla, solo cuando preguntas por algo que ves. Siempre avisa, nunca enseña los gestores de contraseñas y la imagen se borra al terminar | **Ver la pantalla** |

- **Los trabajos largos** («corrige la ortografía de mi informe») se le encargan a Claude Code, que puede leer los archivos de esa carpeta, pero no escribirlos. Antes se te pregunta.
- **Lo que viene de Google:** si lo conectaste, los eventos y tareas de arriba incluyen los de Google. Tu correo nunca se envía.
- **Qué hace esa empresa con lo que recibe** lo dicen sus condiciones y tu cuenta. Algunos modelos gratuitos pueden guardar lo que reciben, o usarlo para mejorar: revisa el que elijas, o apaga las opciones de arriba.
- **Música y búsquedas:** al pedir una canción, su nombre se busca en YouTube; una búsqueda se abre en tu navegador.
- **Instalar o quitar apps:** lo hace el gestor de paquetes de tu sistema. Si la app no está en los repositorios de tu sistema, su nombre se busca en AUR (aur.archlinux.org).
- **La guía paso a paso de Google** está en tu computadora y funciona sin ninguna IA. El secreto de tu cliente se pega en Ajustes, nunca al asistente: si se lo escribes por error, no lo envía ni lo guarda, y no mira tu pantalla en los pasos donde el secreto se ve.
- **Al instalarlo** se bajan sus modelos de voz y sus voces de Hugging Face, GitHub y PyPI.

## Desconectar Google

**Ajustes › Cuentas › Desconectar Google** borra la llave del llavero y deja de sincronizar. Tus copias locales se quedan y nada se borra en Google. También puedes quitar el acceso cuando quieras en <https://myaccount.google.com/permissions>.

## Aunori web (opcional)

Aunori funciona al 100 % sin servidor. Conectar **Ajustes › Cuentas › Aunori web** es opcional y solo habla directo con la dirección de tu propio servidor (`https://…ts.net` por Tailscale), aprobada una vez con un código de seis números. En tu computadora no se guarda ninguna contraseña ni llave.

- **Al conectarlo:** se sincronizan en ambos sentidos tus pendientes, exámenes próximos, materias de Escuela (nombre, sigla, color y horario) y proyectos de Trabajo, además del resumen de prioridades y metas desde tu servidor.
- **También tus carpetas (apagado de fábrica):** mantiene iguales tus carpetas de Trabajo y sube las de Escuela en un sentido, omitiendo ocultos (`.git`, `.env`), enlaces simbólicos, carpetas pesadas y llaves privadas. Los apuntes breves de IA en `.aunori/conversaciones.jsonl` de las carpetas copiadas se envían a la bitácora de tu servidor.
- **Encargos desde el teléfono:** solo corren si **También tus carpetas** está encendido. Claude Code corre en solo lectura dentro de una caja aislada (`bwrap`, ocultando el resto de tu carpeta personal y los sockets de sesión) y con patrones de secretos negados para `Read`, `Grep` y `Glob`. Nada se guarda hasta que lo apruebas, y los archivos ocultos, ejecutables, scripts o de compilación solo se aplican tras revisarlos en tu equipo.
- **Desconectar** olvida la dirección y el estado de sincronización; los archivos locales y del servidor no se tocan.

## Contacto

Preguntas sobre privacidad: abre un «issue» en <https://github.com/fb147/aunori/issues>.
