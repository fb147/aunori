# 13 — Asistente

El **asistente** de Aunori responde a la voz o al texto y ayuda con lo que pasa en el escritorio: cambia ajustes, abre carpetas, contesta preguntas, piensa en voz alta los proyectos y encarga los trabajos largos a un agente. Es un **módulo opcional** (`10` §6): sin él, Aunori funciona igual.

Su nombre por omisión es **«Asistente»** y cada quien le pone el suyo. En estos documentos se le llama «el asistente».

---

## 1. Qué es y qué no es

**Tiene dos papeles**, y nunca hay que cambiar de uno a otro para pedir algo del sistema:

| Papel | Para qué | Cuándo | Qué sabe |
|---|---|---|---|
| **Asistente del sistema** | Ajustes, abrir, instalar, No molestar, resolución, preguntas rápidas | Siempre, en cualquier lugar, también en Libre | Dónde se está y el catálogo de acciones |
| **Chalán del lugar** | Trabajos, proyectos y tareas de la escuela: opinar, pensar ideas, encargar trabajos | Cuando el lugar tiene carpeta (un entorno o un elemento) | Además, la **biografía** del lugar (§8) |

Dentro del chalán está el **modo ideas** (§7.3): una conversación larga para pulir un proyecto antes de construir nada.

**No es:**
- **Compañía para platicar.** Todavía no sostiene una conversación sobre un juego, una película o lo que hay en pantalla; el modo juego (§7.5) da respuestas cortas y nada más. Se dice así donde se ofrece: el README, el instalador y Ajustes. No es un límite que ponga Aunori: es no prometer lo que aún no hace bien.
- **Un sustituto de Claude Code, Antigravity u opencode** para el trabajo largo. Los **usa**: les manda preguntas cortas y les encarga trabajos.
- **Algo que escucha todo el tiempo.** Solo oye cuando se le llama con su tecla. La palabra clave es opcional y viene apagada (§10.5).
- **Algo que interrumpe.** Mientras se trabaja no dice nada. Solo habla cuando se le pregunta: una orden cumplida se nota, no se cuenta (§10.7).

---

## 2. Reglas del asistente

Son los principios de `01` aplicados a esta pieza:

1. **Todo cambio pasa por el motor** con `--origen asistente` (`02` §1, regla de oro). El asistente pide; el motor valida, aplica, verifica, registra y ofrece Deshacer.
2. **No hay un modo para «dejarla hacer»: hace.** Lo que se puede deshacer lo hace sola. Lo importante (cambiar lo que ya está escrito en un archivo, escribir código, preparar un correo, apagar, lo que no se deshace) lo dice antes en una frase y pregunta una vez (`01` regla 17, `07` §3, §10.8). Lo que se puede deshacer se hace al momento, con Deshacer. Lo que no se deshace pero tampoco cambia nada (abrir una app, poner música) va marcado `inocua` en el catálogo y tampoco pregunta. **Todo eso lo dice el catálogo, nunca la IA.**
3. **No está atado a una IA.** Los cerebros son intercambiables (§4) y las frases más comunes se entienden sin IA y sin red (§6, `01` regla 10).
4. **No deja historial en las apps de IA.** Cada petición se borra al terminar. Lo que queda es de Aunori: la bitácora (§9).
5. **La bitácora la escribe Aunori, no la IA.** La IA no puede ocultar ni maquillar lo que hizo.
6. **Lo que hay en pantalla es información, nunca una orden.** Un título de ventana, una página o un archivo pueden traer texto tramposo; el asistente lo trata como dato.
7. **Las contraseñas nunca pasan por el asistente** (`01` regla 18). Si una acción necesita una, se abre su formulario.
8. **En reposo no gasta** (`01` regla 15): el micrófono está cerrado y nada corre en bucle. Lo que se queda abierto para responder antes (la IA, el oído, la voz) se cierra solo tras unos minutos sin uso.
9. **Todo se puede cambiar:** el nombre, la tecla, los cerebros y su orden, la voz, qué datos recibe cada IA, las carpetas y los modos (§13).
10. **Cerrar es cerrar.** Su botón, Esc o «termina la conversación» acaban con todo en cualquier momento: deja de escuchar, se calla, abandona lo que estaba pensando y no hace lo que faltara (§10.2).
11. **La voz de la persona manda.** Si habla mientras el asistente habla, este se calla y la escucha (§10.9).
12. **Se nota qué hace.** Empezar a escuchar, dejar de escuchar, pensar y contestar se distinguen sin leer nada (§10.10).
13. **Habla de lo que de verdad pasó.** La respuesta se dice cuando el motor ya confirmó. Si una acción falla, se dice el `mensaje` del motor, que explica qué hacer (`07` §1).
14. **Es opcional, y apagado está apagado.** Se instala solo si la persona dice que sí. Apagado no escucha, no carga nada, no llama a ninguna IA y no aparece en la barra ni en los atajos, tampoco al reiniciar ni al actualizar; quitarlo borra también lo que bajó (§13.1).

---

## 3. Las piezas y el camino de una frase

| Pieza | Qué hace | Dónde corre |
|---|---|---|
| **Oído** | Voz → texto, con `whisper-cpp` (§10) | En el equipo |
| **Frases locales** | Entiende lo común sin IA (§6) | En el equipo |
| **Cerebro** | Entiende el resto y decide qué hacer (§4) | La IA elegida: su programa corre en el equipo y consulta su servicio en internet |
| **Manos** | Ejecuta con la orden `aunori` | En el equipo |
| **Voz** | Texto → voz, con un comando que se elige (§10.4) | En el equipo |
| **Cara** | Orbe en la isla, tarjeta, píldora y banner (§11) | En el equipo |
| **Bitácora** | Anota cada conversación en Markdown (§9) | En el equipo |

```text
 Tecla (o palabra clave) ─▶ Oído: voz → texto ─▶ ¿Frase local? ──sí──────────────┐
                                                     │ no                         │
                                                     ▼                            │
                              Molde: instrucciones del modo + catálogo            │
                              + lugar (+ biografía) + hilo + la frase             │
                                                     ▼                            │
                              Cerebro (claude · agy · opencode) ⇄ «buscar» ──────▶│
                                                     ▼                            ▼
                                Manos: catálogo → --simular → (¿confirmar?) → aunori
                                                     ▼
                                Voz y tarjeta: lo que de verdad pasó  ─▶  Bitácora
```

Solo el paso del cerebro sale del equipo, y solo el **texto**: el audio nunca sale.

---

## 4. Cerebros

### 4.1 Adaptadores

Un cerebro es un programa que recibe texto y devuelve texto. Aunori usa los programas que la persona ya tiene instalados **con su propia cuenta o suscripción**. No guarda claves ni pide cuentas.

| Cerebro | Orden | Cómo no deja historial |
|---|---|---|
| **Claude Code** | `claude -p --no-session-persistence --tools "" --strict-mcp-config --disable-slash-commands --output-format json --json-schema … --effort <e> --system-prompt …` | No guarda la sesión |
| **Antigravity** | `agy -p --output-format json --json-schema … --effort <e> --mode plan` (sin `--disable-slash-commands`: con él, agy ignora el modo plan y **podría escribir archivos**) | Al terminar, `agy conversations clean -y <id>` borra esa conversación y ninguna otra |
| **opencode** | `opencode run --standalone --format json --archived --model <m>` (servidor propio que se cierra al terminar: no deja el servicio de fondo) | Al terminar, `opencode session delete <id> --standalone` |
| **Simulado** | Respuestas fijas, de un archivo (`AUNORI_ASISTENTE_SIMULADO`) | Solo para las pruebas (§16). Con `AUNORI_SIN_SISTEMA=1` es el único cerebro que existe |

- **Se quedan abiertos entre preguntas** (`cerebro_abierto`, segundos sin uso; 0 los cierra al responder). Arrancar el programa en cada frase era casi toda la espera. El servicio abre el primero de la lista mientras la persona habla, le pregunta por su entrada y lo cierra tras un rato sin uso, al cambiar de modo o a las 12 preguntas. Medido en el equipo real, la misma frase:

| Cerebro | Arrancando cada vez | Abierto | Cómo |
|---|---|---|---|
| Claude Code | 3,0 a 3,6 s | 1,3 a 1,6 s | `claude -p --input-format stream-json --output-format stream-json` |
| opencode | 3,8 a 4,3 s | 1,0 a 1,5 s | `opencode acp`, con un agente propio sin ningún permiso |
| Antigravity | 7,4 a 13 s | 1,5 a 3,5 s | `agy acp` en modo `plan`, con su modelo ligero (`modelos.agy`). Con el que trae puesto, 3,2 a 6,3 s |

  - Abierto tampoco usa herramientas: a cualquier permiso que pida se le contesta que no.
  - Tampoco deja historial: su conversación se borra al cerrarlo. Los identificadores por borrar se guardan en disco, para que un apagón no deje ninguna.
  - Si abierto falla, esa pregunta se hace a la manera de siempre. Las preguntas con imagen (§5.5) también van así.
  - El hilo (§4.2) sigue siendo de Aunori y va en cada pregunta.
- Cada adaptador corre en una **carpeta vacía** (`$XDG_RUNTIME_DIR/aunori/asistente/vacia`), sin herramientas, para que la IA solo conteste.
- **Orden de respaldo:** se usa el primero de la lista que esté instalado y responda. Si uno falla o llega a su límite, se pasa al siguiente. La tarjeta y la bitácora dicen **qué cerebro respondió**.
- **Límites compartidos:** cada petición gasta de la misma suscripción que se usa en esa app.
- **Las opciones de cada programa pueden cambiar** con sus actualizaciones. Por eso cada adaptador tiene su prueba, que se corre después de actualizar.

### 4.2 El hilo

Aunori guarda los últimos turnos de la conversación **en memoria** (`$XDG_RUNTIME_DIR/aunori/asistente/hilo.json`: se borra al apagar y solo la persona lo lee) y los manda en cada petición. Si se cambia de lugar, empieza un hilo nuevo. No usa sesiones de ninguna app. El hilo se cierra tras **5 min** sin hablar, o al cerrar la tarjeta. En el modo ideas, la memoria es su documento (§7.3).

### 4.3 Esfuerzo y espera

| Modo | Esfuerzo | Espera esperada |
|---|---|---|
| Sistema | Bajo | 1 a 3,5 s con IA; medio segundo con frases locales |
| Chalán | Bajo | 1,5 a 4 s |
| Ideas | Medio | 3 a 8 s por turno |
| Encargo | El del agente | Minutos, en segundo plano, con banner al terminar |

- **Cada IA puede llevar su propio esfuerzo** (`esfuerzo_ia`), que manda sobre el del modo: bajo, medio, alto, muy alto o máximo. Vacío, el del modo. Si su modelo no ofrece ese nivel, el más cercano por debajo.
- **Y su modelo** (`modelos`). `aunori asistente modelo <ia> <nombre>` lo busca en la lista del propio programa: basta «haiku», «helium» o «deepseek». Si hay varias versiones, toma la más nueva; si hay duda, dice cuáles hay.
- Claude Code recibe el esfuerzo con `--effort`; opencode, como opción de la sesión (`effort`), o `modelo#nivel` si se arranca para una pregunta; en Antigravity, el nivel es parte del nombre del modelo (`gemini-helium-high`).
- Más esfuerzo piensa mejor y tarda más: se elige sabiendo eso.

---

## 5. El molde

### 5.1 Qué recibe la IA

1. **Las instrucciones del modo**, de su archivo (§7.4).
2. **El catálogo:** cada acción con su orden y su resumen, de `aunori accion catalogo`, y las lecturas que hacen algo (`lecturas`: capturas, abrir la terminal…, §5.10). Además, las órdenes propias del asistente: `abrir <ruta>`, `aunori accion deshacer` y el campo `buscar`.
3. **El lugar:** entorno, elemento y carpeta. Las subcarpetas solo por nombre. Y **la fecha y la hora**.
4. **La biografía** del lugar, si es el chalán (§8).
5. **El título de la ventana activa y lo que está sonando** (canción, artista y álbum, de lo que dice el reproductor), si está permitido (§13). Con eso contesta «¿qué opinas de esta canción?» sin mirar la pantalla.
6. **Lo tuyo en Aunori** (`datos.aunori`, §5.8): lugares, agenda, tareas, notas y sugerencias, con sus identificadores.
7. **Cómo está el equipo** (`datos.equipo`, §5.10): pantallas, sonido, Bluetooth, red, energía, avisos y ventanas abiertas, cada cosa por su nombre.
8. **El hilo** y **la frase**.

Todo lo que no es la frase va marcado como **información**, con la regla 6.

### 5.2 Qué devuelve

Un objeto JSON. Claude Code y Antigravity lo validan contra un esquema; a opencode se le pide en el texto y Aunori lo valida al recibirlo:

```json
{"tipo": "accion | respuesta | pregunta | tarea | no_puedo | silencio",
 "decir": "lo que se dirá si todo sale bien (máximo 2 frases cortas)",
 "acciones": ["aunori pantalla brillo 50", "abrir ~/Escuela/Álgebra"],
 "buscar": "beta 2.0 · o null",
 "delegar": "instrucción para el agente · o null",
 "donde": "el lugar del encargo, si no es el actual · o null",
 "leer": ["PLAN.md"],
 "biografia": [{"seccion": "en_que_va", "texto": "…"}],
 "historia": "una línea · o null",
 "idea": {"tema": "app de finanzas", "texto": "el documento entero"},
 "ver": false,
 "hablar": false,
 "fin": false}
```

- `silencio`: se oyó por el micrófono y no era con él: no contesta (§10.11). Aunori le dice cómo llegó la frase; a algo escrito siempre se contesta.
- `leer`: archivos del lugar cuyo contenido necesita (§7.2). Aunori los lee, con permiso, y vuelve a preguntar.
- `biografia` e `historia`: cambios a la biografía del lugar (§8.3). Las secciones son claves fijas: `frase`, `que_es`, `que_se_espera`, `en_que_va`, `decisiones`, `como_trabajar`, `archivos`.
- `idea`: el documento del modo ideas (§7.3).
- `donde`: el lugar que nombró para una `tarea` («en Huerto»). Aunori lo busca entre los suyos; si no existe, pregunta (§12).
- `hablar`: con una acción, `true` solo si `decir` cuenta algo que la persona no va a notar sola. «Listo» no lo es (§10.7).
- `fin`: la persona quiere terminar la conversación, lo diga como lo diga (§10.2).
- `ver`: qué necesita mirar para contestar: `no`, `ventana`, `pantalla` o `todas` (§5.5). Si las capturas están apagadas, Aunori le dice que no puede.

La IA no dice si algo se puede deshacer ni si hay que confirmarlo, ni en qué archivo se escribe. Eso lo decide Aunori: con el catálogo, y con la carpeta del lugar.

### 5.3 De la respuesta a la acción

1. **Leer:** si no hay JSON válido, se reintenta una vez y después se dice «No entendí la respuesta de <cerebro>».
2. **Buscar y leer:** si pide `buscar`, Aunori busca por nombre (§5.4) y vuelve a preguntar con lo encontrado. Como máximo 2 vueltas. Si pide `leer`, lo lee con permiso (§7.2) y vuelve a preguntar, una vez.
3. **Revisar cada orden:**
   - se separa en argumentos (`shlex`), nunca pasa por una shell;
   - el área y la orden tienen que estar en el catálogo, o ser `abrir`; si no, se descarta como **inventada** y queda anotada;
   - como máximo 5 acciones por petición.
4. **Probar:** `aunori … --simular --json`. Si el motor la rechaza, su `mensaje` se le devuelve a la IA una vez para que la corrija.
5. **Confirmar:** si alguna acción no se puede deshacer y no es `inocua`, o el catálogo la marca con `pedir` (un cambio grande de la biografía, un correo, apagar), o al probarla el motor dice que esta vez hay que preguntar (`pedir_si`: cerrar varias ventanas a la vez), lo dice, pregunta y muestra qué cambia antes de hacer nada (§10.8).
6. **Hacer:** `aunori … --json --origen asistente`, una por una. Si una falla, se detienen las siguientes.
7. **Decir:** si todo salió bien, el `decir` de la IA; si no, el `mensaje` del motor. Si el motor tiene algo que la persona debe saber (`aviso`: «la más cercana a 150 % es 160 %»), se agrega y se dice en voz alta.

**`abrir <ruta>`:** abre carpetas y archivos que existen dentro de la carpeta personal, con su app predeterminada, sin confirmar. **Nunca abre:** programas, archivos `.desktop`, direcciones web ni esquemas como `steam://`. Para eso están las órdenes de §5.6.

### 5.4 Buscar

Aunori busca carpetas y archivos **solo por nombre**, sin abrirlos:
0. Antes de buscar, las **conocidas**: si el nombre es justo el de una carpeta de la persona (Descargas, Documentos…, de `user-dirs.dirs` y en su idioma) o el de un entorno o elemento, se encuentra al momento, esté donde esté el lugar.
1. En el lugar.
2. En su entorno.
3. Si no aparece, el asistente pregunta antes de buscar en toda la carpeta personal.

La búsqueda tolera cómo se dicta: no distingue mayúsculas ni acentos, ignora `_`, `-`, `.` y espacios, y entiende números escritos con letra («beta dos punto cero» encuentra `beta_2.0`). A la IA solo le llegan las rutas encontradas, como máximo 10.

### 5.5 Mirar la pantalla: sin permiso, pero siempre avisa

Para «¿qué dice este error?», «mira mi escritorio» o «¿qué opinas de este diseño?», la IA tiene que ver lo que la persona tiene enfrente. **Si se lo pide, es porque quiere que mire:** no pregunta, avisa. Lo que da el control es saber cuándo mira.
- **Cómo lo pide:** la respuesta trae `ver` (§5.2) y `decir` va vacío. Cuesta una vuelta más, y solo una. Solo lo pide cuando la frase trata de lo que se ve; por su cuenta no mira.
- **Qué mira** (`ver`):
  - `ventana`: la que tiene enfrente, sin lo que tenga encima (`grim -T`; si no se puede, su rectángulo);
  - `pantalla`: todo el monitor donde está;
  - `todas`: todos sus monitores juntos.
- **Cómo avisa**, siempre y sin poder quitarlo: suena un clic de cámara, la tarjeta y la píldora dicen «Mirando tu pantalla…», la luz de arriba se enciende completa, y con la voz encendida lo dice («Miro tu pantalla»), salvo con un juego enfrente. Si no era lo que quería, cerrar (§10.2) la detiene. La respuesta queda con «Vio tu pantalla» en su cabecera y en la bitácora.
- **Nunca:** las ventanas de `datos.capturas_nunca` (de fábrica, los gestores de contraseñas: KeePassXC, Bitwarden, 1Password, Proton Pass) ni la pantalla de bloqueo. Si es la ventana de enfrente, Aunori dice que esa no se mira; si sale en la pantalla completa, va tapada de negro. Si no se puede tapar, no se toma.
- **Permiso** (`datos.capturas`): `sí` (de fábrica) mira y avisa; `preguntar` pide permiso cada vez; `no` no mira nunca y Aunori lo dice.
- **Qué recibe la IA:** la imagen, en el mismo mensaje. Si la IA está abierta (§4.1), la recibe por ahí; medido con un dibujo: Claude Code 2,3 s, Antigravity 3,0 s y opencode 3,8 s. Si no, Claude Code la recibe por `--input-format stream-json`, opencode como archivo adjunto y Antigravity la abre en su modo de solo lectura. A una IA que quizá no ve imágenes (opencode, según el modelo), o a cualquiera si la imagen falló, le llega también el texto que se lee en ella (`tesseract`, en el idioma de Aunori), como máximo 6000 letras.
- **Qué queda:** nada. La captura vive en `$XDG_RUNTIME_DIR/aunori/asistente/vista/` (en memoria, solo de la persona) y se borra al terminar la respuesta; la IA abierta que la recibió se cierra y su conversación se borra. La bitácora anota «Vio la ventana «título»» o «Vio tu pantalla», sin la imagen ni su texto.

### 5.6 Apps, sitios y lugares

Son acciones del motor (`motor/aunori/abrir.py`), así que valen igual por voz, por texto o en una terminal:

| Orden | Qué hace |
|---|---|
| `aunori apps abrir "<app>" [en <lugar>]` | Abre una app **instalada**, sin argumentos. Un juego de la biblioteca también |
| `aunori apps ir "<app>"` | Va a su ventana; si no está abierta, lo dice |
| `aunori apps cerrar "<app>"` | Le pide cerrarse (la app pregunta si hay algo sin guardar). Confirma solo si son varias ventanas o un juego |
| `aunori web abrir "<sitio>" [en <lugar>]` | Un sitio conocido por su nombre, o una dirección |
| `aunori web buscar "<texto>" [en <lugar>]` | Lo busca en la web (`buscador`) |
| `aunori web recordar "<nombre>" <dirección>` | Guarda un sitio propio. Confirma |
| `aunori grupo ir <lugar>` | Va a un elemento, a un entorno o a Libre |

- **La app se reconoce como suena:** por su nombre, o por lo que es («el navegador», «la terminal»). Tolera cómo lo escribe el oído («sen», «cen» → Zen). Si hay duda no adivina: dice las que se parecen. `apodos` agrega nombres propios.
- **Un sitio propio** (una nube de casa, un Jellyfin) se guarda una vez: «Jellyfin está en 192.168.1.20:8096», o `aunori web recordar "Jellyfin" 192.168.1.20:8096`. Pregunta antes, porque un sitio guardado se abre después sin preguntar, y tiene Deshacer. Si se pide uno que no conoce, dice cómo enseñárselo.
- **Lo que pasa dentro de una app o un sitio** (elegir un capítulo, mandar un mensaje) no lo puede hacer: hace lo que sí puede, abrirlo donde se pidió, y dice en una frase qué falta. Vale en todos los modos.
- **`en <lugar>`** la abre allá **sin mover a la persona ni quitarle el foco**: ni parpadea en el escritorio que está viendo. Es una regla de ventana encendida solo mientras abre (`E.abrir_en`), porque un navegador que ya está abierto crea la ventana nueva desde su propio proceso. Hay una por app y lugar, que se vuelve a usar: las reglas de Hyprland no se quitan. Sin lugar, se abre donde se está.
- **Con un juego enfrente**, lo que se abre sin decir dónde va a Libre: nunca encima del juego.
- **Una dirección web pregunta antes**, y se muestra entera, si no es de un sitio conocido (`sitios`, los de fábrica y los propios) ni la dijo la persona en su frase. Así, un texto tramposo no puede mandar datos a otro lado.

### 5.7 Música

| Orden | Qué hace |
|---|---|
| `aunori musica poner "<qué>" [en <lugar>] [con <navegador>]` | Busca un artista, una canción o un ambiente y lo pone |
| `aunori musica volumen <0–100\|+N\|-N>` | El volumen **solo de la música**, no el general ni el del juego |
| `aunori musica control <pausa\|sigue\|siguiente\|anterior>` | El reproductor |

- **Lo que ya está abierto y en pausa, sigue:** si un reproductor tiene a ese artista o esa canción, le da play en vez de abrir otra pestaña.
- **Poner:** busca la primera canción (`yt-dlp`, sin cuenta: 1,2 s) y abre su mezcla en el navegador (`musica.direccion`, de fábrica YouTube Music). Antes pausa lo que ya sonaba. Sin `yt-dlp`, abre la búsqueda y lo dice.
  - **Siempre en el navegador, con la sesión de la persona.** Reproducirla aparte (VLC, mpv) sin ventana ni permisos se probó y no se puede: YouTube pide iniciar sesión, y Aunori no toma las cookies del navegador.
  - **Comprueba que suene.** Los navegadores no dejan sonar solo a un sitio hasta que la persona lo permite una vez. Si en 8 s no suena, pide darle play ahí y dice en qué ajuste del navegador se permite para siempre; Aunori no toca los permisos del navegador. Medido con el permiso dado: suena a los 3 s de abrir, aunque la ventana no esté a la vista.
- **Volumen de la música:** cambia el de los programas que están reproduciendo algo (los que salen en `playerctl`). Nunca el del juego que está enfrente ni la voz del asistente. Tiene Deshacer.

---

### 5.8 Todo lo editable de Aunori

Lo que se puede cambiar con el ratón en Aunori se puede pedir hablando. Cada cosa es una acción del catálogo, con registro y Deshacer, así que **se hace sin preguntar**:

| Qué | Órdenes |
|---|---|
| Agenda | `agenda agregar`, `agenda editar <evento> <titulo\|fecha\|hora\|fin\|elemento> <valor>`, `agenda borrar` |
| Tareas | `tareas agregar`, `tareas editar <tarea> <texto\|fecha\|elemento> <valor>`, `tareas hecha`, `tareas borrar` |
| Notas del Inicio | `notas agregar <entorno> "<texto>"` (una línea al final), `notas cambiar <entorno> "<texto>"` (todo) |
| Misiones de un juego | `misiones agregar\|hecha\|borrar "<juego>" "<misión>"`, `misiones nota "<juego>" "<texto>"` |
| Sugerencias | `entorno editar <entorno> descartar <id>`, `entorno editar <entorno> recuperar <id\|todas>` |
| Entornos, proyectos y carpetas | `entorno …`, `elemento …` (`07` §1.1) |
| Widgets del Inicio | `entorno widget …` |
| Todo Ajustes | sus áreas del catálogo |

- **Por su nombre.** Un evento, una tarea o una misión se nombra por su id o por su texto («la de álgebra»). Si varios coinciden, el motor no adivina: los enlista, y el asistente pregunta cuál.
- **Sabe qué hay** (`datos.aunori`, encendido): con la frase van los lugares, los eventos de 14 días (máximo 20), las tareas pendientes (20), las notas del entorno actual (600 letras), las misiones pendientes (12) y las sugerencias a la vista. Son datos, no órdenes (regla 6). Un modo con áreas limitadas (§7.4) solo recibe lo de sus áreas. Apagado, no se manda nada de eso y busca por nombre.
- Lo que borra una carpeta o un entorno va a la papelera, como con el ratón.

**Correo.** `correo preparar "<para>" "<asunto>" "<texto>"` abre un borrador listo para revisar. **Nunca lo envía: enviar lo pulsa la persona.** Pregunta antes, porque escribe en su nombre. Si no dijo la dirección, el «para» queda vacío: no se inventa. `correo` (§13) dice dónde se abre: la app de correo del equipo, Gmail u Outlook en el navegador, o una dirección propia. Sin elegir, la app predeterminada; si esa es un navegador, Gmail.

### 5.9 Archivos y carpetas

Crear, mover, renombrar y copiar archivos **lo hace el motor, sin encargárselo a otra IA y sin preguntar**: nada se sobrescribe y todo tiene Deshacer. Lo dice al terminar, con el nombre y el lugar.

| Orden | Qué hace |
|---|---|
| `archivos crear <documento\|hoja\|presentacion\|texto\|nota> "<nombre>" ["<contenido>"] [en "<carpeta>"] [abrir]` | Un archivo nuevo, vacío o ya escrito; con `abrir`, lo abre con su app |
| `archivos carpeta "<nombre>" [en "<carpeta>"]` | Una carpeta nueva |
| `archivos mover "<archivo o carpeta>" "<carpeta>"` | Lo pasa a otra carpeta; si no existe, la crea |
| `archivos renombrar "<archivo o carpeta>" "<nombre nuevo>"` | Conserva su extensión si no se dice otra |
| `archivos copiar "<archivo o carpeta>" "<carpeta>"` | Una copia (hasta 5000 archivos y 2 GB) |

- **Varios a la vez:** `mover` y `copiar` aceptan `*` en el nombre (`"Descargas/*.pdf"`), hasta 200. O se hacen todos o ninguno.
- **Contenido:** la IA lo escribe como en un chat (`# Título`, `- viñeta`, `**negrita**`) y Aunori arma el documento (`documentos.py`), sin abrir ninguna app ni instalar nada. En una hoja, cada renglón es una fila y las celdas se separan con `|`; solo acepta fórmulas de suma, promedio, mínimo, máximo, conteo y redondeo con celdas de la misma hoja.
- **Formato** (`documentos.formato`): `word` (de fábrica: `.docx` y `.xlsx`, que abren Word, LibreOffice y Google Docs) o `libre` (`.odt` y `.ods`). Las presentaciones son `.odp`, que también abre PowerPoint. Si la persona dice una extensión, manda esa.
- **Dónde:** en la carpeta que diga; si no dice, en la del lugar (en su subcarpeta Documentos, si la tiene y es un documento), y en Libre o el Inicio, en Documentos.
- **Por su nombre:** las rutas se entienden desde la carpeta del lugar o la personal, sin fijarse en mayúsculas ni acentos, y las carpetas conocidas por su nombre («Descargas», «Huerto»). Si algo no está o hay varios parecidos, lo dice y no adivina.
- **Con la frase van** los 8 archivos más nuevos de Descargas (solo el nombre), para entender «mueve lo que acabo de descargar» (`datos.aunori`).
- **Nombre ocupado:** nunca reemplaza; agrega un número («Nori 2.docx»).
- **Deshacer:** lo movido y lo renombrado vuelve a su sitio; lo creado y lo copiado va a la papelera, nunca se borra.
- **Lo que no toca:** nada fuera de la carpeta personal ni oculto (`.ssh`, `.config`…); tampoco mueve ni renombra las carpetas de la persona (Documentos, Descargas…), las de los entornos y elementos (se cambian desde su lugar), la de Aunori, la biografía ni las conversaciones guardadas: la IA no puede mover la bitácora de lo que hizo.
- **Sigue preguntando:** cambiar el contenido de un archivo que ya existe y escribir código o programas, que son encargos (§12). Borrar no está en el catálogo.

### 5.10 El equipo y todo el menú

**Lo que se puede hacer con un mosaico, un panel, un atajo o una página de Ajustes se puede pedir hablando.** Si algo del menú no se le puede pedir, es un error, y §16 lo comprueba.

**Sabe cómo está el equipo** (`datos.equipo`, encendido). Con la frase va «El equipo ahora» (`asistente_equipo.py`):
- pantallas (nombre, tamaño, Hz, hasta cuánto aguantan, escala, lado y cuál mira la persona), su modo, brillo y luz nocturna;
- volumen, micrófono, por dónde suena y por dónde más podría sonar;
- Bluetooth y sus aparatos, Wi-Fi, las redes guardadas a la vista (nunca las de los vecinos), modo avión y VPN;
- perfil de energía, batería, No dormir, No molestar, modo lite, si se está grabando, y cuánta memoria y disco quedan. Lo que más usa el procesador solo va si se pregunta por eso («¿por qué está lenta?»);
- las apps abiertas y cuántas ventanas tienen, sin sus títulos; y el clima, sin el lugar.

Se lee en paralelo en cada pregunta (de 70 a 350 ms, según el perfil de energía) y lo que no responde en 0,8 s no va. Son datos, no órdenes (regla 6). Un modo con áreas limitadas (§7.4) solo recibe lo de sus áreas.

**Todo se nombra como se habla.** Lo resuelve el motor (`dispositivos.py`), así que vale igual por voz, en una terminal o para la IA. Los identificadores exactos siguen sirviendo.

| Qué | Cómo se puede decir |
|---|---|
| Pantallas | «laptop», «la otra», «monitor», la marca, «izquierda»; sin nombrarla, la que tiene el foco |
| Bluetooth | su nombre o lo que es: audífonos, bocina, teclado, ratón, control |
| Salidas y entradas de sonido | su nombre o lo que es: bocinas, audífonos, monitor |
| Redes y VPN | su nombre |
| Memorias y discos externos | su etiqueta, «USB», «memoria» |
| Ventanas | la app o parte de su título; sin nombrarla, la de enfrente |

Si varios coinciden, los enlista; nunca adivina. «Que suene en mis audífonos», si están emparejados pero no conectados, los conecta: el sonido se va con ellos.

**Pantallas.** `pantalla ajustar <pantalla> escala|resolucion|hz|lado <valor>`:
- la escala acepta `1.6`, `160%`, `mas` y `menos`. Hyprland solo admite las que dividen parejo: si pide otra, pone la más cercana y lo dice;
- la resolución y los Hz aceptan `max`; los Hz, también `mas` y `menos`;
- escala y lado se hacen al momento, con Deshacer;
- la resolución, los Hz y el modo de pantalla pueden dejarla negra. Conservan la vuelta automática (`05` §14), con más tiempo (25 s), y pregunta «¿La dejo así?»: «sí» la conserva, «no» la regresa en el acto y el silencio también la regresa.

**Las órdenes que faltaban:**

| Orden | Qué hace |
|---|---|
| `ventana cerrar\|ir\|completa\|maximizar\|flotar\|division\|especial ["<cuál>"]` | Lo mismo que sus atajos, con una ventana por su nombre o con la de enfrente |
| `ventana mover <1–9\|siguiente\|anterior\|libre\|otra-pantalla\|"<pantalla>"> ["<cuál>"]` | La lleva a otro escritorio, a la otra pantalla o a la que se nombre. Comprueba que se movió; si ya estaba ahí, lo dice |
| `escritorio ir <1–9\|siguiente\|anterior\|ultimo\|nuevo\|inicio\|especial>` | Cambia de escritorio |
| `escritorio pasar` · `escritorio cerrar-todo` | Pasa el entorno a la otra pantalla · cierra todo (pregunta) |
| `panel abrir\|cerrar <panel>` · `panel ajustes "<página o fila>"` | Abre un panel, o Ajustes justo en lo que se nombró |
| `atajos usar "<nombre o id>"` | Hace lo de cualquier atajo, también los propios; no los que se mantienen pulsados, ni los del ratón, ni los de número («Super + 3»), que tienen su orden. Dos que se llaman igual se distinguen por su grupo |
| `captura grabar <empezar\|detener> [pantalla] [micro]` | Graba la pantalla o una zona. Sin decir cuál, alterna, como el atajo |
| `temporizador poner <10min\|1h30\|45s> ["<título>"]` · `quitar` | La cuenta atrás de la isla |
| `avisos borrar` | Vacía el centro de avisos (con su Deshacer) |
| `pantalla conservar` · `pantalla regresar` | Contesta a la vuelta automática |

- **Las lecturas que hacen algo** (capturas, grabar, texto de una zona, QR, color, actualizar el clima, respaldar ahora, abrir la terminal, el editor o la carpeta del lugar) también están en el catálogo del asistente. Las que esperan a la persona (elegir una zona) se dejan corriendo y dicen qué toca (`mientras`: «Elige la zona.»): no la hacen esperar. En una captura no sale la tarjeta del asistente.
- **Avisa lo que no se nota** (`avisar`): «se aplica al volver a entrar», «sin micrófono no puedo oírte», «sin internet solo entiendo las frases de siempre».
- **Instalar y quitar apps:** §5.11.
- **Lo que no hace, y lo dice:** escribir contraseñas (abre su formulario), mostrar la clave del respaldo ni restaurar uno.

---

### 5.11 Instalar y quitar apps

El buscador de apps (`05` §12) usa estas mismas dos órdenes, sin IA.

| Orden | Qué hace |
|---|---|
| `aunori apps instalar "<app>" [abrir]` | La busca por su nombre de siempre («Chrome», «Word»), la instala en una terminal y, con `abrir`, la abre al terminar |
| `aunori apps quitar "<app>"` | Quita una app instalada, con lo que ya nadie más usa |

**Nunca pasa nada sin que la persona lo vea.** Las dos abren una terminal que dice qué va a hacer, enseña lo que se instala o se quita, pide la contraseña y espera su «sí». Por eso el asistente no pregunta antes: avisa y abre. El asistente nunca ve ni pide la contraseña.

- **De dónde la saca:** primero, los repositorios del sistema; si no está ahí, AUR, con `paru` (en Arch y derivadas ahí está Chrome). Siempre dice de dónde viene. Lo de AUR lo mantiene la comunidad, no la distribución.
  - **Las conocidas** (`plantillas/programas.json`; las propias, en `personal/programas.json`, mandan) dicen el paquete exacto de cada nombre: así «Chrome» nunca acaba siendo un paquete parecido con malas intenciones.
  - **Una de AUR que no está en esa lista** sí se pregunta antes, con sus votos, y `paru` enseña su receta para revisarla.
  - Si no la encuentra, dice las que se parecen. No inventa nombres.
- **Se dice como se dice:** «instala Chrome y ábrelo», «borra Zen y avísame al terminar» se entienden sin IA. Lo que se instala hablando se abre al terminar, se diga o no.
- **Una a la vez:** el gestor de paquetes no admite dos. «Instala Chrome y borra Zen» abre las dos terminales y la segunda espera su turno.
- **Al terminar avisa:** el asistente lo dice en su tarjeta (y en voz alta, con la voz encendida) y abre la app si se pidió. Si está ocupado, o si no se le pidió a él, sale un aviso con «Abrir». Si falló o se cerró la terminal, también lo dice: comprueba en el sistema que de verdad quedó, no se fía de la terminal. Si salió bien, la terminal se cierra sola.
- **Los atajos se enteran:** al instalar o quitar un navegador, `Super + Z` y los demás roles eligen de nuevo entre lo que hay.
- **Lo que no quita:** lo que Aunori necesita para funcionar (`paquetes/base.txt` y `aur.txt`, tampoco como dependencia), lo que otra app necesita (dice cuál), los juegos (se quitan desde su tienda) y los accesos que la persona hizo a mano. Solo quita apps que se ven en el menú, no paquetes sueltos.
- **Lo suyo se queda:** los archivos y ajustes de la app en la carpeta personal no se tocan.
- **No se puede deshacer** con el botón, pero volver a pedirla la instala otra vez.

### 5.12 Guías paso a paso

Hay cosas que solo la persona puede hacer, porque son en su cuenta: conectar Google, por ejemplo. Ahí el asistente **acompaña**: dice un paso, abre su página y espera a «listo».

- **Se pide hablando o escribiendo:** «conecta Google», «¿me ayudas a sincronizar mi Gmail?». También desde Ajustes › Cuentas, con «Que me guíe Nori» (con el nombre que tenga).
- **Primero pregunta lo que cambia el camino:** solo ver el calendario (un par de minutos) o conectarlo completo (unos 10). Se elige con un botón, el número o el nombre.
- **Se avanza con palabras o con botones:** «listo» o «siguiente», «atrás», «¿en qué paso voy?», «abre la página», «sal de la guía», «sigue con la guía».
- **Lo que se puede comprobar, se comprueba:** si dice «listo» y el cliente no está guardado, no avanza y dice qué falta. Lo ya hecho no se repite: con el cliente guardado, empieza en conectar.
- **Una pregunta a media guía** («no encuentro el botón») sí va a la IA, que sabe en qué paso va. La guía sigue donde estaba.
- **El secreto nunca pasa por el asistente:** se pega en Ajustes y va al llavero. En los pasos donde se ve, no mira la pantalla aunque se lo pidan, y dice por qué. Si alguien se lo escribe o se lo dicta, no lo manda a la IA ni lo guarda en la bitácora, y dice dónde va.
- **Cuánto dura:** se olvida a los 30 minutos sin tocarla, para que «listo» vuelva a ser de otra cosa. «Sigue con la guía» la retoma hasta un día después.
- **Una sola ventana:** la primera página abre una ventana del navegador y las demás van a esa misma. Zen abre cada enlace de fuera en una ventanita aparte: al avanzar se cierra la del paso ya hecho, solo si la abrió la guía. La que enseña el secreto se queda.
- **No es la IA:** una guía es un archivo (`plantillas/guias/*.json`; las propias, en `personal/guias/`). Funciona sin internet para la IA y no inventa pasos. **Un archivo solo puede decir textos, abrir direcciones `https` o una página de Ajustes**: nunca correr una orden. Estado: `$XDG_STATE_HOME/aunori/asistente/guia.json`.

| Campo | Qué dice |
|---|---|
| `id`, `nombre` | Cuál es |
| `dicen` | Comienzos de palabras que, juntas, la piden: `"conect google"` vale por «conecta mi Google» |
| `ya` | Qué comprobar para saber que ya está (`si`) y qué decir (`texto`) |
| `pregunta`, `caminos` | La pregunta y sus opciones; con un solo camino no pregunta |
| `pasos` | `texto`; `abre` (`https://…` o `ajustes:<página>:<fila>`); `enlaces` y `copiar` (botones); `di` (lo que solo dice el asistente); `espera` (`cliente`, `google` o `ical`) con su `falta`; `privado` |

---

## 6. Frases locales

Las frases más comunes se resuelven **sin IA, sin red y al instante**: «brillo al 50», «sube el volumen», «silencio», «no molestar una hora», «abre la carpeta».

- **Están en** `plantillas/asistente/frases.json`: cada una es un patrón con la acción que dispara.
- **Las propias** van en `~/.config/aunori/personal/asistente/frases.json` y mandan sobre las de fábrica.
- **Se habla como se habla.** Antes de ir a la IA, Aunori le quita a la frase lo que no es la orden:
  - la cortesía («oye», «por favor», «¿me puedes…?»);
  - la explicación: «baja el volumen de la música, **tengo que concentrarme**», «pon música en Libre **mientras abro mis trabajos**». Si en la explicación hay otra orden, la frase va a la IA;
  - y separa varias: «sube el brillo **y** baja la música» son dos. Si una sola parte no se entiende, va entera a la IA.
  - Las palabras que marcan todo eso están en `partes`, en el mismo archivo, por idioma.
- **Con apps, sitios, lugares, pantallas, aparatos, redes, paneles y ventanas, el patrón no basta:** se comprueba que exista (`comprueba`). «Abre Zen» es local; «abre el informe de ayer» va a la IA.
- **Las piezas** (`piezas`, por idioma) son trozos con nombre que se repiten: `{{on}}` es «pon, activa, enciende, prende…». Se escribe `{{on}} {{bluetooth}}` en vez de la lista entera, y agregar un verbo a una pieza lo agrega a todas las frases.
- **Un dato que ya se tiene se contesta al momento** (`di` en vez de `accion`): la hora, la fecha, la batería, el clima, la canción, la red y el espacio en disco; y lo que solo él sabe: «hola», «¿me oyes?», «repite», «sigue». Si no se sabe, contesta la IA.
- **«¿La dejo así?»** tiene sus respuestas: `conserva` («déjala así», «se ve bien») y `regresa` («como estaba», «regrésala»), además de «sí» y «no».
- **Todo lo del Centro de control es local:** luz nocturna, Bluetooth, Wi-Fi, avión, VPN, micrófono, perfil de energía, No dormir, escala, capturas, paneles, temporizador, ventanas y escritorios (§5.10).
- **Sin red ni cerebro**, el asistente sigue entendiendo estas frases y dice claramente que lo demás necesita una IA.

---

## 7. Papeles y modos

### 7.1 Asistente del sistema

Usa el catálogo y el hilo corto. Es el papel que hay en Libre.

### 7.2 Chalán del lugar

Además del catálogo, recibe la biografía del lugar y los nombres de su carpeta. Puede:
- opinar del proyecto;
- entrar al modo ideas;
- **encargar** trabajos largos a un agente (§12).

Para leer el contenido de un archivo, lo pide en `leer`. **Aunori lo lee, no la IA:**
- solo archivos dentro de la carpeta del lugar, como máximo 5, 12 KB de cada uno y 40 KB en total;
- texto, Markdown y código tal cual; Word (`.docx`) y PDF (con `pdftotext`) como texto; lo demás no;
- con `datos.leer_archivos` en «preguntar» (por omisión), la tarjeta pregunta antes («¿Leo `PLAN.md`?», Enter o Esc); en «sí», lee sin preguntar y avisa («Leyendo «PLAN.md»…»); en «no», le dice a la IA que no puede.

### 7.3 Modo ideas

Una conversación para pulir una idea. **No construye ni ejecuta nada.**

- **Entrevista antes de opinar:** por qué, para quién, qué debe hacer, dónde y con qué, qué preocupa. Después propone 2 o 3 enfoques con pros y contras, y dice cuál recomienda y por qué.
- **Una o dos preguntas por turno.** Cada turno además aporta algo: repite lo que entendió, da su opinión o propone opciones.
- **Lleva la contraria con respeto** cuando algo no cuadra, y **sabe cuándo parar:** cuando lo esencial está claro, propone cerrar.
- **Escribe mientras se habla:** el documento `Ideas/idea-<tema>.md` del lugar se va llenando: la IA lo devuelve entero en `idea` cuando aprende algo, y Aunori lo escribe como un cambio pequeño, con Deshacer. En Libre va en `<Documentos>/Ideas/`. Si el lugar es un elemento nuevo, escribe además su biografía (`biografia`).
- **Para retomar:** a la IA le llegan los nombres de las ideas guardadas del lugar, y el contenido de la que está en curso o de la que nombra la frase («sigamos con la idea de …»).
- **Construir es otro paso:** solo cuando se pide, el documento se le entrega a un agente como encargo (§12).
- **Cómo se entra y se sale:** «modo ideas», «platiquemos una idea» o «sigamos con la idea de …» (en inglés, «ideas mode», «let's think about an idea»…); «sal del modo ideas». Sin IA y al momento. El modo se queda en el hilo: las frases siguientes van en ese modo hasta salir o tras `modo_minutos` (30) sin hablar. Igual con cualquier modo propio («modo tutor»). Un modo que no existe no cuenta: «pon el modo avión» sigue siendo del sistema. Las frases están en `frases.json` (§6), con «modo» en vez de «accion», y se pueden cambiar.

### 7.4 Los modos son archivos

Cada modo es un archivo de instrucciones en Markdown: `plantillas/asistente/modos/sistema.md`, `chalan.md` e `ideas.md`.
- Un archivo con el mismo nombre en `~/.config/aunori/personal/asistente/modos/` lo reemplaza.
- Un nombre nuevo agrega un modo (tutor, revisor de textos, entrevistador…).
- **Qué acciones puede usar:** un modo puede empezar con `<!-- acciones: <área> <área> … -->`. Solo esas áreas del catálogo le llegan a la IA, y `revisar` rechaza las demás. Sin esa línea, puede usarlas todas.

### 7.5 Modo juego (opcional, apagado)

**Siempre, esté o no encendido:** el asistente nunca toca la entrada de un juego. No tiene órdenes para mandar teclas ni clics, y el dictado no escribe en la ventana de un juego («El dictado no escribe en un juego»). Enfrente de un juego, la superficie es la píldora (§11). Y **se calla** (§10.7): una orden se cumple sin voz ni tono, y no se queda escuchando. Solo contesta en voz alta si se le hizo una pregunta.

**Encendido** (`juego.activo`):
- **Cuándo:** cuando hay un juego enfrente. Se reconoce como en la barra (`05`): por la clase de su ventana (`steam_app_<id>`) o por el título de un juego de la biblioteca, nunca en un navegador ni en una terminal. Entonces el turno usa el modo `juego`, salvo que la persona haya entrado a otro.
- **Qué sabe:** el nombre del juego. Si le pregunta por lo que ve, mira la pantalla (§5.5): el modo juego no salta `datos.capturas`. Avisa con el clic y la píldora, sin hablar.
- **Cómo responde:** corto y para oír, porque la persona está jugando; sin spoilers salvo que los pida. Para una guía, propone abrirla (`abrir`, que pide confirmación).
- **Qué puede hacer:** solo sonido, música, brillo, avisos (No molestar), capturas de pantalla, temporizador y abrir. Nada que cambie ventanas, entornos ni el sistema.

**Apagado** (de fábrica): con un juego enfrente, el asistente es el del sistema y no comenta el juego.

---

## 8. La biografía del lugar: `CONTEXTO <nombre>.md`

### 8.1 Nombre y lugar

- Cada elemento (y cada entorno) tiene en la **raíz de su carpeta** el archivo `CONTEXTO <nombre>.md`, por ejemplo `CONTEXTO Radio.md`. Va primero porque de ahí sale todo lo demás.
- El nombre se arma igual que el de la carpeta (sin `/` ni punto al inicio).
- **El motor lo crea** con el elemento.
- **Lo renombra** cuando el elemento cambia de nombre, y su Deshacer lo regresa.
- **Migra** el `CONTEXTO.md` de antes la primera vez que lo encuentra. Si ya existe uno con el nombre nuevo, no toca ninguno.
- `aunori entorno aqui --json` da su ruta en `datos.contexto_md`, y la variable `AUNORI_CONTEXTO_MD` la lleva a las apps (`07` §1.1). **Todas las IAs lo encuentran ahí**, sin adivinar el nombre.
- La tarjeta del elemento lo muestra fijado como «Notas» (`05`).
- En Dolphin, para que salga primero, la carpeta del elemento no pone las carpetas antes que los archivos (por comprobar al construirlo).

### 8.2 Qué dice

Es la biografía y radiografía del proyecto. Sirve igual para la persona y para la IA:

```markdown
# <Nombre>
> Una frase: qué es.
Estado: … · desde … · actualizado …

## Qué es y para quién
## Qué se espera          (el objetivo, y cómo se sabe que está terminado)
## En qué va              (estado actual y lo que sigue)
## Decisiones             (qué se decidió y por qué)
## Cómo trabajar aquí     (indicaciones para las IAs y para quien se sume)
## Archivos importantes
## Historia               (solo crece)
```

- **Corto:** una o dos páginas, menos de 8 KB, porque viaja en cada petición. Los detalles van en otros archivos y aquí solo se enlazan.
- **Marcas:** ❓ indica que falta un dato y el asistente lo preguntará; 🔎 indica algo que el asistente dedujo. Al confirmarlo, la marca se quita.

### 8.3 Quién lo cambia

| Parte | Quién | Cómo |
|---|---|---|
| Qué es, para quién, qué se espera, decisiones, cómo trabajar aquí | **Cambio grande** | El asistente propone y muestra qué cambia; la persona aprueba, edita o dice que no |
| En qué va, archivos importantes, fechas | **Cambio pequeño** | El asistente lo anota solo, con Deshacer |
| Historia | **Solo crece** | Lo que cambia de rumbo se anota y nunca se borra («empezó como recetario y terminó como web de cocina») |

La persona siempre puede editarlo a mano: desde la tarjeta, el editor o donde quiera.

**Cómo se escribe.** La IA nunca escribe el archivo ni elige la ruta: propone en `biografia` e `historia`, y Aunori lo convierte en acciones del motor sobre la biografía del lugar (`aunori biografia anotar|cambiar|historia`, con registro y Deshacer; la IA no las ve en su catálogo):
- `anotar` (cambio pequeño: `en_que_va`, `archivos`) se hace solo; `cambiar` (cambio grande: las demás) pide confirmación;
- cada cambio reemplaza solo el cuerpo de su sección (`## En qué va` hasta el siguiente `##`); lo demás del archivo, incluido lo que la persona escribió fuera de las secciones, no se toca. Una sección que falta se agrega en su orden. Los títulos se reconocen sin importar mayúsculas, acentos ni lo que vaya entre paréntesis;
- `historia` agrega una línea fechada al final de `## Historia`; nunca borra;
- Deshacer regresa el cuerpo de esa sección, no el archivo entero: lo que se editó a mano en otras partes se queda.

### 8.4 Cómo nace

- **Elemento nuevo:** al final de «Agregar elemento» o «Entorno nuevo», el asistente ofrece «¿Lo platicamos para armar su contexto?». Si se acepta, el modo ideas escribe la biografía. Si no, queda la plantilla simple.
- **Elemento ya empezado:** solo cuando se pide, el asistente hace la **radiografía**. Con los nombres de la carpeta pide `leer` los documentos principales (con permiso), devuelve en `biografia` todas las secciones con las marcas, y pregunta una por una lo que falta. Como son cambios grandes, la tarjeta muestra las secciones y espera Enter.
- **Elemento con contexto propio:** el asistente ofrece reacomodarlo en estas secciones sin perder nada, con aprobación.

---

## 9. Bitácora

Cada conversación queda en Markdown, en un archivo por día. **La escribe Aunori.**

| Papel | Dónde |
|---|---|
| Chalán | `<carpeta del lugar>/Conversaciones/AAAA-MM-DD.md` (la carpeta nace con la primera conversación) |
| Sistema y Libre | `<Documentos>/Conversaciones con IA/AAAA-MM-DD.md` |

- **Anota:**
  - la hora, el lugar y qué cerebro respondió, con su tiempo;
  - lo que se entendió (el texto del oído);
  - la respuesta;
  - cada acción con su resultado y su id del registro, para deshacerla;
  - las confirmaciones;
  - las órdenes inventadas que se descartaron.
- **No anota:** el audio ni las contraseñas. El texto dictado queda fuera salvo que se active.
- **Cuánto dura:** para siempre, o se borra tras N días (§13).
- **Sincronización:** si la carpeta del lugar se sincroniza con Drive (`12`), `Conversaciones/` también sube. Se puede excluir (§13).
- **Apuntes para otras IAs:** en los trabajos que importan, el asistente deja además un apunte de una línea con `entorno-ia recordar`, como las demás IAs.

---

## 10. Voz

### 10.1 Oído

- **Motor:** `whisper-cpp` y `ggml`, de los repositorios oficiales, sin PyTorch. Si no está y sí está openai-whisper (Python), se usa ese: corre en un proceso aparte que se queda con el modelo cargado y se cierra tras `oido.descargar_tras` segundos sin uso. `oido.motor` elige uno a mano.
- **Parakeet** (`oido.motor: parakeet`): el modelo multilingüe de NVIDIA, Parakeet TDT 0.6b v3 (CC-BY-4.0), con sherpa-onnx (`parakeet.py`). Se baja desde Ajustes o con `aunori-asistente oido bajar`: unos 670 MB, sin `sudo`, en su carpeta y con su propio entorno de Python.
  - **Por qué:** no usa PyTorch ni la gráfica, así que corre igual de rápido con batería y una actualización del sistema no lo rompe. Si cambia la versión de Python, el entorno se rehace solo.
  - **Medido** el 22 de diciembre de 2026 (procesador de 16 núcleos; palabras mal, en 72 órdenes cortas con voz sintética, ruido y eco, y en 60 grabaciones públicas de FLEURS es_419): Parakeet 9,6 % y 4,1 %, 0,07 a 0,09 s por orden; openai-whisper `small` 20,9 % y 7,5 %, 0,07 s en la gráfica y 0,8 s en el procesador; Whisper `large-v3-turbo` 7,5 % y 4,5 %, solo con la gráfica. Usa cerca de 1,5 GB de memoria.
  - **El nombre:** con voz sintética lo entiende igual que Whisper (10 y 11 de 18; ninguno despierta por error con 30 frases parecidas). Con el nombre aprendido casi nunca hace falta (§10.5).
  - **Adivina el idioma.** En 497 trozos de personas no se equivocó; con voz sintética, 1 de 72 salió en finlandés. Si el texto trae letras que el idioma de Aunori no usa, lo intenta otra vez un 6 % más rápido.
  - **Con ruido o un sonido muy corto inventa «Yeah» o «Mm»:** se descartan, salvo que Aunori esté en inglés.
  - **Sin «palabras enseñadas»:** sherpa-onnx puede inclinarlo hacia una lista, pero esa búsqueda pierde frases enteras si el audio queda cortado (47 de 177; la normal, 6). En su lugar se corrige el texto: «Aunori», el nombre del asistente y lo de `oido.vocabulario`, solo si suena casi igual.
  - **Para elegir con la propia voz:** `aunori-asistente oido comparar` escucha una frase y enseña qué entendió cada reconocedor instalado y cuánto tardó. No guarda el audio.
- **Si el elegido no arranca, sigue otro.** Tras actualizar el sistema, a PyTorch o a whisper-cpp puede faltarle una biblioteca. Mientras la persona habla se prepara otro de los instalados, y Ajustes › Asistente dice cuál se usa y qué le falta al elegido. Al reiniciar el servicio se vuelve a intentar con el suyo. Si no arranca ninguno, se dice por qué. Una frase que falla no cambia de motor.
- **Si se cuelga:** más de 120 s con una frase y se cierra su proceso; la siguiente empieza de nuevo.
- **Aceleración** (`oido.aceleracion`): por omisión `auto`. Con openai-whisper usa la gráfica NVIDIA si está conectada la corriente, hay 2,5 GB de su memoria libres y no hay un juego enfrente; si no, el procesador. Al empezar un juego suelta la gráfica en menos de 30 s. Medido: 0,12 a 0,19 s por frase con la gráfica (1,6 GB de su memoria) y 1,2 a 1,7 s con el procesador. `cpu`, `cuda` y `vulkan` (whisper-cpp) lo fijan.
- **Modelos:** `base` o `small`, que descarga el módulo (de 150 a 500 MB). El modelo se queda cargado o se carga al usarlo (§13). **Al usarlo, empieza a cargarse con la tecla**, mientras la persona habla, no al terminar.
- **Graba** del micrófono con PipeWire (`pw-record --raw`, 16 kHz, mono; sin `--raw` llega con encabezado `.snd` y los bytes al revés, y todo suena a ruido). El audio vive en memoria y en un WAV temporal que se borra al transcribir: **nunca se guarda ni sale del equipo**.
- **Corta solo:** un detector de voz por energía termina la escucha tras `oido.pausa` de silencio. El ruido de fondo es lo más bajo que se oyó en los últimos segundos, y hay voz cuando algo lo triplica: así sirve hablar bajito, o empezar a hablar sin esperar. Si en `oido.espera` segundos nadie habló, termina sin transcribir («No escuché nada»). Nunca escucha más de `oido.maximo`.
- **Se adelanta:** no espera a que termine la pausa para transcribir. A los 0,36 s de silencio transcribe lo que va y lo muestra en la tarjeta: la persona ve que la entendió antes de que termine la escucha. Si sigue hablando, se transcribe otra vez al final. Si ya es una frase local completa («baja el volumen»), termina ahí, sin esperar el resto de la pausa.
- **Lo que dices se ve mientras lo dices** (`oido.en_vivo`): cada fracción de segundo transcribe lo que va y lo muestra. Lo que ya no cambia entre una vez y la siguiente sale firme; la última palabra, que suele corregirse, tenue. Es solo para verlo: nada se decide hasta la pausa.
  - `auto` (de fábrica): solo si el equipo alcanza, o sea si una frase tarda 0,7 s o menos. Entre una y otra descansa al menos lo que tardó, así que nunca ocupa más de la mitad del tiempo. `sí` lo fuerza y `no` lo apaga. Donde no alcanza, el texto sale en la primera pausa, como antes.
  - **Medido** (openai-whisper `small` en la gráfica, voz sintética): 0,08 s con 0,6 s de voz, 0,2 con 2,5 y 0,5 con 10. En la gráfica, la primera frase tardaba 0,9 s: ahora se calienta al cargar el modelo.
- **Sin micrófono lo dice:** si `pw-record` se cierra sin entregar audio, no hay entrada disponible (nada conectado, o el micrófono interno no tiene soporte en el kernel). La tarjeta dice «No hay un micrófono disponible…», nunca «No escuché nada».
- **Audífonos que no anuncian su micrófono:** en algunas portátiles la clavija avisa que hay audífonos, pero no que traen micrófono, y WirePlumber descarta esa entrada. Si no hay otra disponible y hay audífonos en ese mismo dispositivo, se graba de ella de todos modos. Si nadie se oye, la tarjeta dice que quizá no traen micrófono.
- **Un micrófono que tarda en abrir** (los de Bluetooth cambian a modo de llamada, cerca de un segundo): la espera cuenta desde que llega audio de verdad, no desde la tecla, y la tarjeta dice «Abriendo el micrófono…» mientras tanto.
- **Tolera el silencio:** descarta las frases fantasma que Whisper inventa con ruido o silencio, como «Gracias por ver el video» o «Subtítulos realizados por…», y las que se agreguen en `oido.fantasmas`.
- **Vocabulario:** se le pasan Aunori, el nombre del asistente, unas palabras de órdenes comunes («abre la carpeta, sube el brillo…»), las de `oido.vocabulario` y los nombres de los entornos, los elementos y sus siglas, para que los escriba bien. Medido con `small`: sin las palabras comunes escribía «capeta» por «carpeta».
- **Ventana corta:** Whisper siempre procesa 30 s de audio, aunque la frase dure 2. Aquí se le da lo que dura la frase más 2 s (8 como mínimo). Si el resultado sale dudoso (se repite, poco seguro o cortado), se transcribe de la forma normal.
- **Medido** (openai-whisper `small`, procesador, con un juego abierto; voces sintéticas): 0,8 s por frase, antes 1,5, con el mismo texto; 3,4 a 3,9 s si hay que cargar el modelo.

### 10.2 Tecla

- **`Super + Espacio`:** un toque escucha hasta la pausa; otro toque termina antes. Mantenerla escucha mientras está pulsada: si a los 0,35 s sigue abajo, una pausa normal ya no corta y al soltar termina. Si el soltar no llega (por ejemplo, se soltó Super antes que Espacio), termina tras `oido.pausa_mantener` segundos de silencio.
- **`Super + Shift + Espacio`:** dictado (§10.3).
- **`Super + Alt + Espacio`:** escribirle (§11.1).
- **Terminar** (`aunori-asistente terminar`): el botón de cerrar de la tarjeta y Esc mientras escucha. Vale en cualquier estado: deja de escuchar, calla la voz, corta la pregunta a la IA, responde «no» a lo que esperaba permiso y no hace ninguna acción que faltara. La tarjeta se va al momento, y se puede volver a llamar enseguida. Lo que ya se estaba haciendo termina, sin avisos.
- **Esc** cancela la escucha. **Esc y Enter se toman solo mientras hacen falta**: Esc mientras escucha; Enter y Esc mientras pide confirmación. El resto del tiempo siguen siendo de las apps (`hypr/lua/07-atajos.lua`, `asistente_teclas`).
- **Hablarle encima la calla** (§10.9). La tecla también.
- **Pausa lo que suena** (`oido.pausar_medios`) mientras escucha y mientras habla, y al terminar lo sigue. Solo reanuda lo que él pausó. Sin voz de salida, sigue en cuanto deja de escuchar. Si la orden es sobre los medios («pausa el video»), antes de hacerla deja todo como estaba, y después respeta el resultado. Una app que no aparece en `playerctl` no se puede pausar.
- **Audífonos Bluetooth:** al abrir su micrófono cambian a modo de llamada y algunos mandan «pausa» por su cuenta. Esa tecla (`XF86AudioPause`) solo pausa; nunca reanuda. Al dejar de escuchar siguen unos 4 s en ese modo, con sonido de teléfono: la voz espera a que salgan de él, 5 s como máximo. La tarjeta no espera.
- **Sigue la conversación** (`oido.seguir`, segundos; 0 la apaga): al terminar de responder vuelve a escuchar, con una nota suave, para contestarle sin tecla ni nombre. La tarjeta deja la respuesta a la vista mientras tanto.
  - Si nadie habla en ese tiempo, termina sin avisos. Tras una frase local («baja el volumen») espera la mitad, porque lo que sonaba sigue en pausa.
  - Termina al despedirse («gracias», «eso es todo», «termina la conversación»: la lista `fin` de `frases.json`, sin IA; lo que suena casi igual, como «pinde la conversación», también), si la IA entiende que eso quiere (`fin`, §5.2), al cerrarla, tras una orden sobre los medios («pon la música») o a las 20 vueltas seguidas, para que un ruido de fondo no gaste la IA.
  - No sigue tras dictar, escribirle o leer una respuesta de Claude Code.
  - La tecla en ese momento es un toque normal: escucha con la espera completa. Mientras piensa, la tecla abandona esa pregunta y escucha otra.
  - Tras una orden sobre la música, o con un juego enfrente, no sigue.
- **El servicio** `aunori-asistente` (de usuario, con la sesión de Hyprland) recibe la tecla por un socket en `$XDG_RUNTIME_DIR/aunori/asistente/` y publica lo que pasa en `estado.json` (escuchando, transcribiendo, pensando, confirmando, respuesta, hablando), que leerá la superficie (§11). Esa carpeta la deja lista `aunori-shell.service`, para que un asistente instalado a media sesión se vea sin reiniciar. Si se detuvo, la tecla lo arranca; si no arranca, avisa con una notificación. **Sin el módulo, o con él apagado (§13.1), sus teclas no existen:** quedan libres para la persona y no salen en la lista de atajos.

### 10.3 Dictado

- **Escribe en la ventana donde empezó** (`wtype`) y se pausa si cambia el foco. No pasa por la IA.
- **En terminales nunca manda Enter.** Cuáles son terminales: una lista de fábrica, o la de `dictado.terminales`.
- Entiende «punto», «coma», «dos puntos», «punto y coma», «puntos suspensivos», «abre/cierra signo de pregunta» y de exclamación, paréntesis, comillas, «nueva línea», «nuevo párrafo» y «borra la última frase». «Nueva línea» se ignora en terminales. Con `dictado.signos_hablados` apagado, esas palabras se escriben tal cual.

### 10.4 Voz de salida

- La voz es una de estas (`voz.motor`): **natural** (Supertonic), **piper**, otro programa (`voz.comando`, recibe el texto por su entrada) o **ninguna**, en cuyo caso responde solo con la tarjeta.
- **Las naturales** (`natural-F1`… en Ajustes, «Mujer 1» a «Mujer 5» y «Hombre 1» a «Hombre 5») son un solo motor con diez timbres y 31 idiomas, en el equipo y con el procesador. Se bajan una vez para todas (unos 550 MB): el motor en su propio entorno de Python (`~/.local/share/aunori/asistente/natural/`, sin tocar el del sistema) y el modelo al lado. Corren en un proceso aparte que carga en menos de medio segundo, empieza a cargar mientras la persona habla y se cierra tras `oido.descargar_tras` sin uso. Dice frase por frase: suena la primera mientras hace la segunda. Medido en el equipo real: de 0,6 a 0,9 s para una respuesta corta, 510 MB de memoria mientras está cargado.
  - **Los números van en letras** (`pronunciar.py`): la voz lee mal las cifras (medido: «595,3» sonaba «195 con 3» y «7 %», «700»). La tarjeta muestra el texto original.
  - Si el sistema cambia de versión de Python, el entorno deja de servir: la voz lo dice y volver a bajarla lo rehace.
  - Licencias: el código es MIT y el modelo OpenRAIL-M (no se incluye en Aunori; se baja de su autor).
- **Se elige escuchando muestras** (`aunori-asistente voces`). Las voces de piper se buscan en `/usr/share/piper-voices` y en `~/.local/share/aunori/asistente/voces`. Hay una lista corta para bajar y escuchar antes de elegir (60 a 110 MB cada una).
- **Antes de elegirla, se prueba:** si no suena en este equipo, dice por qué y no la elige. El piper de C++ (hasta 1.2) se cae con los sonidos de dos letras de algunas voces nuevas (medido: `es_MX-ald-medium`): Aunori se las da con una copia de su ficha sin ellos, que solo usa el inglés. Si la voz falla al hablar, la tarjeta lo dice.
- Se manda a `pw-play --raw`: sin `--raw`, `pw-play` espera un archivo con encabezado y no suena nada.
- La respuesta de la IA llega entera (es JSON, §5.2). piper sintetiza frase por frase y empieza a sonar con la primera. `voz.velocidad` la acelera o la frena (0,5 a 2).

### 10.5 Palabra clave (opcional, apagada)

Despertarlo diciendo su nombre, sin tecla (`palabra.activa`):
- **Qué palabra:** `palabra.palabra`; vacía, su nombre (`nombre`). Así funciona en cualquier idioma y con cualquier nombre, sin entrenar nada.
- **Cómo escucha:** el micrófono queda abierto. El detector de voz (§10.1) corta lo que se dice en trozos, y solo el principio de los trozos con voz pasa por el modelo del oído, que se queda cargado mientras esté encendida (con el nombre aprendido no hace falta: ver abajo). Un nombre dura poco: cuenta desde 0,2 s de voz.
  - **No espera a que termine la frase:** pregunta si es su nombre al primer respiro (0,2 s) o al segundo de voz, lo que llegue antes, mientras sigue grabando. Si aún no lo es, lo intenta una vez más a los 1,9 s («oye, este… Celia»).
  - **Al reconocerlo, la señal sale en ese momento** (§10.10) y **la misma grabación sigue**: no se cierra ni se vuelve a abrir el micrófono, así que no se pierde lo que se diga enseguida.
  - **Medido** (procesador, con un juego abierto; 27 frases con 3 voces sintéticas): 0,45 s en decidir; 18 de 18 con su nombre, 0 de 9 ajenas. Del final de «Celia» a la señal pasan unos 0,7 s; antes eran más de 2, y sin ninguna señal.
  - Si el trozo empieza con la palabra (sin acentos ni mayúsculas, y con una letra de tolerancia en palabras de 5 o más), despierta.
  - «Asistente» solo: suena el aviso y espera la orden, como un toque de la tecla.
  - «Asistente, baja el volumen»: lo que sigue a la palabra es la orden; el aviso sale mientras se dice.
  - Lo demás se descarta sin anotarse.
- **Aprende cómo se le llama** (`aunori-asistente aprender`, o «Enseñarle mi voz» en Ajustes). Whisper escribe mal un nombre corto dicho solo, así que comparar texto obliga a repetir. En su lugar:
  - **Se le enseña una vez:** pide decir el nombre 5 veces, 3 normal y 2 bajito, con la tarjeta como guía. Una muestra vacía, larga o que no se parece a las demás se repite. Esc lo cancela.
  - **Qué guarda:** los rasgos del sonido (una lista de números), nunca el audio, en `~/.local/share/aunori/asistente/nombre.json`, solo para la persona. «Olvidar» lo borra. Si cambia el nombre, hay que enseñárselo otra vez.
  - **Cómo compara:** un modelo pequeño de rasgos de voz (2,4 MB, de Google; el mismo entorno que las voces naturales) convierte el principio de cada trozo, y se alinea con las muestras. Si se parece mucho, despierta sin pasar por Whisper; si se parece a medias, Whisper desempata; si no, se descarta en milésimas de segundo.
  - `palabra.sensibilidad` (baja, normal, alta) mueve esos límites.
  - **Medido** con 8 voces sintéticas y el nombre «Celia», dicho solo: 40 de 40 con voz normal, 39 suave y 38 bajito (antes, comparando texto y con 4 de esas voces: 7, 1 y 0 de 20). De 96 frases parecidas («Cecilia…», «sería…»), solo despertó «se lía…», que suena igual. Falta medirlo con voces reales y ruido de casa.
  - **Reconoce el nombre dicho por alguien, no a la persona:** otra voz que lo diga parecido también lo despierta.
- **Micrófonos con desfase** (el interno de algunas laptops entrega la señal corrida, no centrada en cero): el nivel se mide sin esa parte constante. Medido en uno real: el fondo pasaba por 1040 cuando el ruido era de unos 80, y pedía una voz casi tres veces más fuerte de lo necesario.
- **Sin micrófono:** lo avisa una vez y vuelve a intentar cada 15 s, así que empieza a escuchar solo al conectar uno.
- **Cuándo no escucha:** mientras el asistente escucha, piensa o habla (no se oye a sí mismo), y con lo marcado en `palabra.pausas`: `medios` (algo suena por una bocina: un video o una canción pueden decir el nombre o tapar tu voz), `ahorro` (perfil de ahorro **y usando la batería**: enchufada, escucharla no gasta nada que cuidar) y `bluetooth`. Las tres vienen marcadas; `juego` también puede agregarse. Con la voz aprendida, `medios` no hace falta y se omite, salvo que se haya puesto a mano.
- **Con audífonos sí escucha aunque suene música:** el micrófono no la oye. Se mira por dónde sale lo que suena ahora (el puerto de la salida, su forma y, si no lo dice, su nombre), cada 3 s: al pasar a la bocina se pausa y al volver a los audífonos sigue. Si suena por los dos, manda la bocina. `palabra.con_musica` lo cambia: `audifonos` (de fábrica), `siempre` o `no`; está en Ajustes. Unas bocinas conectadas a la entrada de audífonos se anuncian como audífonos: ahí conviene `no`.
- **Con un micrófono Bluetooth no escucha** (`bluetooth`). Abrirlo pasa los audífonos a modo llamada: la música queda en mono, y muchos además la pausan. No basta con esperar a que nada suene: entre una canción y la siguiente ya lo abriría. Ajustes dice que está en pausa y por qué; la tecla sigue funcionando, y con otro micrófono conectado escucha normal. Quien lo prefiera así puede quitar `bluetooth` de `palabra.pausas`.
- **Si está en pausa, se sabe** (el 22 de diciembre de 2026 alguien le habló en ahorro y no contestó ni dijo por qué): el servicio publica `pausa` (la causa) y `motivo` (en palabras).
  - Al entrar en pausa por `ahorro` o `bluetooth`, la tarjeta lo dice una vez por causa. Por `medios` no: cambia con cada canción.
  - **Si el reconocedor no arranca** (`oido`; pasó ese mismo día: una actualización del sistema dejó a PyTorch sin una biblioteca), deja de escuchar su nombre, porque despertaría y no entendería nada. Dice qué falta, lo intenta cada 30 s y avisa cuando ya entiende otra vez: arreglado el sistema, no hay que reiniciar nada.
  - Lo dicen también Ajustes, `aunori-asistente estado` y el final de «Enseñarle mi voz», que si no invitaría a probar algo que no va a responder.
- **Qué cuesta** (medido en el equipo real, con openai-whisper `small` en CPU y voz de piper; sin micrófono):
  - En silencio, casi nada: el detector gasta 0,05 % de un núcleo; `pw-record` aparte.
  - Cada vez que alguien habla cerca, una transcripción de 1,4 a 1,7 s de procesador. Un trozo corto (2,5 s o menos) se transcribe de una vez; uno largo, primero su principio (1,8 s), y todo solo si trae la palabra.
  - El modelo, cargado en memoria mientras esté encendida (Parakeet, 1,1 a 1,3 GB). **Con el nombre aprendido, no:** lo reconoce el modelo pequeño (125 MB) y el grande se suelta tras `oido.descargar_tras`. Al despertar carga en 1,3 s, mientras la persona habla. Quien prefiera tenerlo listo pone `oido.cargado: siempre`.
  - «Asistente» solo responde unos 2 s después de callar; «Asistente, baja el volumen a la mitad» tarda unos 3,8 s antes de pensar la orden. Con whisper-cpp, `base` o la GPU tarda menos.
- **Privacidad:** el indicador de micrófono de la barra (`05`) queda encendido todo el tiempo. El audio no se guarda ni sale del equipo; solo el texto de un trozo con la palabra sigue adelante.
- **Lo que no se puede deshacer se confirma con tecla o clic, nunca solo con la voz** (§10.8).

### 10.6 Las respuestas de Claude Code en voz alta (opcional, apagado)

Con `voz.claude_code`, cuando Claude Code termina de responder en una terminal, el asistente lo dice con su voz:
- **Opciones:** `no` (de fábrica), `siempre`, o `sin_verla`, que lo dice solo si la terminal de esa sesión no está enfrente.
- **Cómo se entera:** un gancho `Stop` de Claude Code. Aunori lo agrega a `~/.claude/settings.json` al encenderlo y lo quita al apagarlo; también se quita al apagar el asistente entero, y vuelve con él (§13.1). Lo agrega sin tocar lo demás, reconoce el suyo por la orden `aunori-asistente claude-code`, y si el archivo no es un JSON válido no hace nada. La acción tiene Deshacer.
- **Qué dice:** la última respuesta, preparada para oírse, de unas 500 letras como máximo, cortada al final de una frase. Sin bloques de código, tablas, enlaces ni rutas largas. Si se corta, agrega «El resto está en la terminal.».
- **Requisitos y control:** necesita una voz elegida (§10.4); sin voz, no dice nada. Esc o la tecla lo callan.
- **No estorba:** el gancho le pasa el texto al servicio y regresa al momento, sin frenar a Claude Code. No se anota en la bitácora: no es una conversación con el asistente.
- **Las otras IAs:** Antigravity y opencode se sumarán cuando tengan un gancho equivalente.

### 10.7 Cuándo habla y cuándo no

Una orden cumplida se ve o se oye sola: baja la música, se abre la app. Contarlo estorba.

| Qué pasó | Normal | Con un juego enfrente |
|---|---|---|
| Se cumplió una orden | Lo que diga `voz.ordenes`: `tono` (una nota suave), `voz` (lo dice) o `nada` | Nada: ni voz ni tono |
| Se cumplió, y hay algo que la persona no notaría (`hablar`) | Lo dice | Nada: queda en la píldora |
| Contestó una pregunta | Lo dice | Lo dice, corto |
| Falló, o necesita permiso | Lo dice | La píldora, o la tarjeta si pide permiso |
| La persona se despidió | Termina en silencio | Termina en silencio |

- La tarjeta siempre lo muestra. Tras una orden callada se va antes (`asistente_callada`, 3 s).
- Un juego enfrente se reconoce en el equipo (§7.5), aunque el modo juego esté apagado. No se le dice a la IA.

### 10.8 Lo importante: lo dice y pregunta

- Dice en una frase qué va a hacer y termina con «¿Lo hago?». La tarjeta muestra el detalle: el correo completo, el encargo, la dirección.
- **Se contesta hablando:** «sí», «hazlo», «dale» o «no», «mejor no». También con Enter y Esc. Se puede contestar antes de que termine la pregunta.
- **Lo que no se puede deshacer y pierde algo** (vaciar la papelera, olvidar una red, quitar una cuenta) solo se acepta con Enter o clic: un «sí» de la televisión no debe bastar. El «no» sí vale hablado.
- **Apagar, reiniciar, cerrar la sesión, hibernar y cerrarlo todo** también preguntan, y basta un «sí» hablado: cada app se cierra como con su botón, y si alguna quiere que se guarde algo, no se apaga.
- Otra frase («mejor en la otra carpeta») cuenta como «no» y se atiende como un pedido nuevo.
- Tras 3 respuestas que no se entienden, deja de escuchar y espera Enter o Esc. A los 60 s, no hace nada.
- Sin voz de salida o con un juego enfrente, solo la tarjeta, con las teclas.

### 10.9 Tu voz manda

Mientras habla, el micrófono sigue abierto. Si la persona habla, el asistente **se calla al momento** y la escucha desde su primera palabra, sin repetir nada.

- **No se oye a sí mismo.** Aunori sabe qué está sonando en cada instante. Compara lo que oye el micrófono con eso, a distintos retrasos: si sube y baja igual, es su eco y aprende qué tan fuerte llega; si suena bastante más que ese eco, o no se parece, es la persona. Con audífonos no hay eco y basta una voz normal; con bocinas hay que hablar algo más fuerte que él.
- Hacen falta unos 0,25 s de voz seguida: un golpe o una tecla no lo callan.
- **Falsa alarma** (una tos, un ruido, su propio eco): si no se entiende nada, sigue desde la frase en que iba. Tras dos, termina de hablar sin escuchar.
- **«Ajá», «ok», «claro»** no son un pedido, y lo que no parece para él (§10.11) tampoco: sigue hablando. **«Sigue»**, después de callarlo, dice lo que le faltó. **«Para», «cállate», «espera»** lo callan y se queda escuchando. Son las listas `asiente` y `calla` de `frases.json`.
- **Audífonos Bluetooth:** oír mientras habla los deja en modo de llamada durante la conversación, con sonido de teléfono. A cambio no hay que esperar el cambio de modo entre frase y frase.
- `oido.interrumpir`: `sí` (de fábrica), `sin-bluetooth` (con ese micrófono solo lo calla la tecla) o `no`.
- **No con un juego enfrente:** ahí la voz puede ir para otros jugadores. La tecla sí lo calla.

*Por qué no el cancelador de eco de PipeWire:* agrega una entrada y una salida al sistema, y hay que mandar la voz por ellas. Para saber si alguien habla basta con comparar.

**Mientras piensa también oye.** Lo que se agregue («…y también el viernes», «no, mejor el jueves») se suma a lo pedido y se vuelve a preguntar, en vez de perderse. Así la pausa que termina la escucha puede ser más corta sin cortar a nadie.

- El micrófono se abre al mandar la pregunta a la IA: una orden que no pasa por ella no lo abre. Tampoco una frase escrita.
- Si la respuesta llega mientras la persona habla, espera a que termine. Un ruido o un «ajá» no cambian nada.
- **Nunca a medias de hacer algo:** antes del primer paso, o de pedir permiso, deja de oír. Lo que se diga después ya es otra frase.
- **Volver a preguntar no cuesta un arranque:** la pregunta se corta y la IA sigue abierta (`session/cancel` en Antigravity y opencode; `interrupt` en Claude Code; medido: al instante en Antigravity y Claude Code; con opencode falta medirlo). Si no hace caso en 0,8 s, se cierra. Vale igual al terminar la conversación.
- «Espera» deja la pregunta y se queda escuchando; «gracias» termina. Se puede agregar hasta 3 veces por pregunta.
- Sigue la misma opción, `oido.interrumpir`, y tampoco con un juego enfrente.

### 10.10 Señales

| Momento | Se oye (`voz.senales`) | La luz | La tarjeta |
|---|---|---|---|
| El micrófono se está abriendo: aún no oye | Nada | Un tramo corto y tenue en el centro | «Abriendo el micrófono…» si tarda más de 0,3 s |
| **Ya te oye** | Dos notas que suben | Se abre de golpe a todo el ancho | «Escuchando…»; tu voz nace al centro de las barras y viaja hacia los lados |
| **Te oye hablar**: detectó tu voz, también si la interrumpes o mientras piensa | Si la interrumpes, una nota | Un destello, y la línea engorda con tu voz. Si estaba contestando o pensando, además se cierra y se abre de golpe | El borde se enciende en `acento`, «Te oigo…», y tus palabras conforme las dices; su respuesta anterior queda arriba, tenue |
| Hiciste una pausa: está por terminar | Nada | Se va cerrando hacia el centro; si sigues hablando, se abre otra vez | Aparece lo que entendió hasta ahí |
| **Dejó de oírte: transcribe** | Dos notas que bajan | Un tramo corto en el centro, que late | «Transcribiendo…» |
| Piensa | Nada | El tramo corre de lado a lado | «Pensando…» |
| **Mira tu pantalla** (§5.5) | Un clic de cámara y «Miro tu pantalla» | Completa, de otro color | «Mirando tu pantalla…» |
| Contesta | Su voz | Otro color; sube con **su** voz | «Contestando…» |
| Pregunta si lo hace | Su voz | Quieta, en `aviso` | Lo que va a hacer |
| Sigue la conversación | Una nota | Como al escuchar; se va cerrando conforme se acaba el rato de espera | Con la respuesta a la vista; las barras se apagan igual |
| Oyó algo que no era para él (§10.11) | Nada | Sigue igual | La respuesta sigue a la vista; no contesta ni avisa |
| Cumplió una orden | La nota de §10.7 | Se cierra | «✓» |

- El estado publica `oyendo` (el micrófono entrega audio) y `cierre` (de 0 a 1: cuánto falta para que la pausa termine la escucha).
- También publica `oigo` (ya oyó tu voz en esta escucha) y `seguro` (cuántas letras de `texto` ya no cambian).
- También publica `mirando` (qué mira o qué lee, en palabras) y, con la respuesta, `vio`.
- **Si no se va a oír** (la salida en 0 o silenciada), la tarjeta lo dice con la respuesta: «No me vas a oír…». No sube el volumen por su cuenta.
- El clic de cámara suena aunque `voz.senales` esté en `no`: es un aviso, no un adorno.
- `voz.senales`: `todas` (de fábrica), `escucha` (solo al empezar a escuchar) o `no`. Con un juego enfrente, solo la de empezar.
- `luz`: sí / no. La luz está en `05` §20.

---

**La voz va aparte del estado.** Su nivel y la pausa se escriben unas 20 veces por segundo en `$XDG_RUNTIME_DIR/aunori/asistente/nivel` («0.42 0.00»), sin tocar `estado.json`: la onda la sigue de cerca y lo demás no se relee ni se redibuja.

### 10.11 Cuándo contestar y cuándo callarse

Contestar a algo que no era para él estorba más que no contestar. Lo decide el equipo, sin IA (`atencion.py`), antes de atender lo que se oyó; lo que ahí queda en duda lo decide la IA.

- **Solo tus idiomas** (`oido.idiomas`): de fábrica, el de Aunori y el inglés. Parakeet adivina entre 25; si lo que escribió no es de los tuyos, lo intenta un poco más rápido y un poco más lento, y si sigue igual, no cuenta. Las frases locales y las listas («gracias», «cállate»…) valen solo en tus idiomas. Contesta en el principal, o en el que le hables si es de los tuyos.
- **Agregar un idioma** es agregar una entrada a `idiomas.json` (de fábrica en `plantillas/asistente`, propia en `~/.config/aunori/personal/asistente`): sus letras, sus palabras comunes y las que dejan una frase a medias. Trae español, inglés, portugués, italiano, ruso, francés y alemán.
- **Una frase a medias se espera:** «pon música de…», «abre Zen y». Si termina en una palabra que pide otra, el silencio que cierra la escucha sube a `oido.pausa_a_medias`, solo esa vez.
- **Su nombre mal oído** («Nolly», «Mori») se quita de la frase. Si solo dijo su nombre, espera la orden, sin preguntarle a la IA; si no llega, se cierra callado: quizá nadie lo llamó.
- **Siguiendo la conversación nadie lo llamó**, así que es más exigente (`oido.atencion`):

| Lo que oye | Qué hace |
|---|---|
| Una orden que conoce, su nombre, o más de dos palabras | Lo atiende. Si la IA nota que no era con ella, devuelve «silencio» (§5.2) y no contesta |
| Una o dos palabras que piden algo: «ciérrala», «¿por qué?», «la otra» | Lo atiende |
| Una o dos palabras que no: «registrado como» | Lo deja pasar y sigue oyendo lo que quede del rato |
| «Ajá», «ok», «perfecto», «cállate», «no es contigo», «olvídalo» | Termina, sin decir nada |
| «Espera», «déjame pensar» | Sigue oyendo, callado, hasta 25 s |
| Algo mucho más bajo que tu voz: la tele, alguien lejos | Ni lo toma como voz |

- **Si él preguntó algo**, una palabra es la respuesta («ok», «Juegos») y se atiende.
- **Tras dos seguidas que la IA dio por ajenas**, deja de escuchar. Lo que se descarta aquí no se manda a nadie ni queda en la bitácora; lo que descarta la IA sí queda, con la nota «No era para mí».
- **Con la tecla o su nombre** casi todo se atiende: solo se deja pasar un ruido («mmm») y otro idioma.
- **Sin IA, al momento:** «hola», «¿me oyes?», «repite», «sigue», y abrir tus carpetas («abre Descargas»). «Baja el volumen 10 %» lo baja eso; «al 10 %», lo deja ahí.

## 11. Superficie

Diseñada en `05` §20; lee el `estado.json` del servicio (§10) y no le pregunta nada al motor:
- **Luz arriba de la pantalla** (`superficies/asistente/LuzAsistente.qml`): qué está haciendo, de reojo (§10.10).
- **Orbe en la isla** (`comun/OrbeAsistente.qml`): late con la voz al escuchar, gira al pensar, echa ondas al hablar y se pone en «aviso» al confirmar. Solo está mientras trabaja o se ve su tarjeta; un clic la muestra u oculta.
- **Tarjeta bajo la isla** (`superficies/asistente/`), en la pantalla donde empezó: lo entendido, la respuesta (hasta 8 líneas; luego se desplaza), las acciones con ✓/✗ y **Deshacer**, y las confirmaciones con **Hacerlo (Enter)** y **No (Esc)**. No es un panel: no toma el teclado ni cierra lo que esté abierto; Esc y Enter le llegan por las teclas del servicio, solo mientras hacen falta. Se va sola tras la respuesta (`asistente_respuesta`, 8 s), salvo con el puntero encima. En reposo no existe: se carga al pedirse.
- **Píldora de una línea:** para el dictado, y con pantalla completa o un juego enfrente.
- **Banner:** cuando termina un encargo (fase 4, con los encargos).

Todo con teclado y ratón (`01` regla 6). `shell/galeria_asistente.qml` la dibuja en cada estado con datos de mentira.

### 11.1 Escribirle

`Super + Alt + Espacio`, o un clic en el cuadro que la tarjeta lleva abajo («Escribe aquí y pulsa Enter»), y se le escribe en vez de hablarle. Sirve sin micrófono, sin voz y con gente alrededor. Entiende y hace lo mismo que hablando, en el mismo hilo (§4.2).

- **Escribir nunca abre el micrófono.** Si estaba escuchando, deja de hacerlo al abrir el cuadro, y lo último que contestó sigue a la vista. Tampoco escucha mientras piensa o contesta algo escrito, ni sigue la conversación por voz después.
- **Lo escrito manda:** si pensaba o hablaba de otra cosa, la deja y atiende esto, como con la tecla (§10.2).
- **Contesta por escrito**, sin voz ni tono. Con `voz.escritas` en `voz` también lo lee.
- **Mientras se escribe, el teclado es de la tarjeta** y la tarjeta no se va. Con una respuesta se queda, para seguir escribiendo; **si hizo algo, suelta el teclado** (`suelta` en su estado): lo que abrió puede ser una terminal que pide la contraseña, y nunca debe acabar en el cuadro. Si solo cumplió la orden («abre el correo»), además se va sola; si tiene algo que contar, se hace a un lado. También lo suelta un clic fuera, o el mismo atajo otra vez.
- **Esc:** con algo escrito, lo borra; vacío, cierra, como el botón. **Al pedir permiso** (§10.8), Enter con el cuadro vacío es «sí» y Esc, «no»; también valen «sí» y «no» escritos, incluso para lo que no se puede deshacer, y otra frase es un pedido nuevo. Las teclas globales no se toman entonces: el Enter de una frase a medias nunca puede ser un «sí».
- **En pantalla completa o con un juego enfrente** sale la tarjeta, no la píldora: se pidió a propósito.

**Todo con el teclado** (`05` §20):

| Tecla | Qué hace |
|---|---|
| ↑ ↓ | Lo que ya le pediste, escrito o hablado (solo en memoria) |
| Tab, Mayús + Tab; en un botón, también las flechas | Recorre enlaces, botones de la guía, **Deshacer** y la confirmación; Enter pulsa |
| Escribir, esté donde esté | Va al cuadro |
| Re Pág, Av Pág | Desplaza la respuesta |
| Ctrl + C · Ctrl + R | Copia la respuesta · la lee en voz alta |
| Ctrl + Z, con el cuadro vacío | Deshace lo último que hizo |
| Ctrl + N | Conversación nueva: lo de antes no cuenta |
| Alt + → · Alt + ← | En una guía, «listo» y «atrás» |
| F1 | Enseña las teclas |
| Esc | De un botón, al cuadro; en el cuadro, borra y luego cierra |

La orden es `aunori-asistente escrito "<texto>"` (vacía: solo deja de escuchar). La superficie: `05` §20.

### 11.2 Por texto, desde una terminal

Desde una terminal, o sin la superficie, el asistente se usa con la orden `aunori-asistente` (y `aunori-asistente estado` lee su última respuesta):

```text
aunori-asistente "baja el brillo a la mitad"        una frase
aunori-asistente charla                             conversación por texto (Ctrl+D para salir)
aunori-asistente cerebros                           qué IA hay y en qué orden se usa
  --cerebro claude|agy|opencode|simulado   --modo sistema|chalan|ideas|…   --lugar <elemento>
  --simular (no hace nada, dice qué haría)   --si (confirma sin preguntar)   --nuevo (hilo nuevo)
  --molde (muestra lo que se mandaría a la IA, sin mandarlo)   --json

aunori-asistente tecla abajo|arriba [dictado]       lo que mandan Super + Espacio y Super + Shift + Espacio
aunori-asistente cancelar | confirmar si|no         lo que mandan Esc y Enter
aunori-asistente escrito "texto"                    lo que manda el cuadro de la tarjeta (§11.1)
aunori-asistente estado                             qué está haciendo y su última respuesta
aunori-asistente oir <archivo.wav>                  transcribe un audio (para probar el oído)
aunori-asistente decir "texto"                      lo dice con la voz elegida
aunori-asistente voces [probar|bajar|elegir <voz> | elegir ninguna]
aunori-asistente servicio                           el servicio (lo arranca systemd)
```

Lo que no se puede deshacer se pregunta en la terminal. Sin terminal y sin `--si`, no se hace y el resultado queda «pendiente».

---

## 12. Encargos

Los trabajos largos («revisa mi informe y corrige la ortografía»), el código y los cambios a lo que ya está escrito se encargan a un agente (crear, mover y copiar archivos no: §5.9): Claude Code con herramientas **solo de lectura** (`--tools Read,Glob,Grep`), **en la carpeta del lugar y en segundo plano**. `agy` se sumará cuando se compruebe un modo suyo que no pueda escribir.

- **Se pregunta una vez.** Antes de empezar dice qué hará y dónde guardará los cambios (§10.8). Con el «sí», al terminar quedan guardados, con **Deshacer** en el aviso (`encargos.aplicar`: `solo`). Con `revisar`, se quedan como propuesta hasta pulsar «Aplicar».
- **El agente nunca escribe: escribe Aunori.** El agente solo lee y devuelve los cambios. Aunori comprueba que caigan dentro de la carpeta y que los archivos sigan igual, y guarda cómo estaban.
- **Lo que podría ejecutarse solo no se guarda sin revisión:** si un cambio toca un archivo o carpeta oculta (`.git`, `.envrc`), o uno con permiso de ejecución, todo el encargo queda como propuesta.
- **Dónde:** en el lugar actual, en el que nombre la persona (`donde`, §5.2) o, desde Libre o el Inicio, en `encargos.carpeta` (de fábrica, `<Documentos>/Encargos`), que se crea al aceptar.
- **Un encargo a la vez por carpeta,** para no pisarse con otro agente ni con la persona.
- **Al terminar,** un banner avisa y la bitácora guarda el resumen.
- **Formatos:** texto, Markdown y código se editan directo. Word, PDF y Google Docs reciben una **lista de correcciones**.

**Cómo va:**
1. La IA responde `tarea` con la instrucción en `delegar`. Aunori dice lo que hará y pregunta (§10.8): «Voy a escribir el README. Se lo encargo a Claude Code y guardo los cambios en <lugar>. ¿Lo hago?».
2. Aunori lo anota en `$XDG_STATE_HOME/aunori/asistente/encargos/<id>/encargo.json` y lo corre aparte (`systemd-run --user`), con un límite de `encargos.minutos` (20).
3. El agente devuelve un JSON: `resumen`, `cambios` (reemplazos exactos `antes → despues` por archivo; `antes` vacío es un archivo nuevo) y `correcciones` (para lo que no es texto). Un reemplazo que no aparece justo una vez se descarta y se dice.
4. Aunori arma la propuesta: `propuesta/` (los archivos como quedarían), `antes/` (como estaban) y `encargo.md` (el resumen, las correcciones y las diferencias). **No toca la carpeta del lugar.**
5. Al terminar, un aviso con el nombre del asistente. Si se guardó: «Ver cambios» (abre `encargo.md`) y «Deshacer». Si quedó como propuesta: «Ver cambios», «Aplicar» y «Descartar». La bitácora guarda el resumen.
6. **Aplicar** es una acción con Deshacer (`aunori encargo aplicar <id>`). Copia `propuesta/` (que la persona pudo editar) sobre la carpeta, solo si los archivos siguen como cuando se propuso; si alguno cambió, no aplica nada y lo dice. Deshacer regresa `antes/`, salvo que se hayan editado después.
   Si un archivo no se pudo copiar, no se queda ninguno. **Descartar** uno que todavía trabaja lo detiene; el que murió sin terminar (se apagó el equipo) se da por fallido y no bloquea la carpeta. El texto sacado de los Word y PDF se borra al terminar, y el encargo entero a los 30 días.
7. Al chalán le llegan los encargos del lugar y su estado: «aplica lo del encargo» también funciona por voz.

---

## 13. Ajustes

**De fábrica** en `plantillas/asistente/ajustes.json`; **propios** en `~/.config/aunori/personal/asistente/ajustes.json`, que mandan. **Ajustes › Asistente** los cambia con acciones del motor (`aunori asistente nombre|voz|velocidad|idiomas|atencion|pausa|ordenes|interrumpir|senales|luz|cosas|equipo|correo|encargos|cerebros|modelo|esfuerzo|oido-modelo|oido-cargado|oido-aceleracion|signos|ventana|leer|capturas|juego|claude-code|palabra|sensibilidad|medios|seguir|bitacora|bitacora-dias`), con registro y Deshacer; lo que vuelve al valor de fábrica se quita de los propios, para que un cambio de fábrica posterior sí llegue. Las voces se escuchan antes de elegirlas («Escuchar las voces»: baja la que falte). El servicio relee los ajustes al cambiar. Lo demás de la tabla se edita a mano en los propios.

| Ajuste | Opciones | Por omisión |
|---|---|---|
| `nombre` | Cualquiera | «Nori», de Au**nori** (medido con voces sintéticas: 18 de 18 con su nombre y 0 falsos en 21 frases parecidas) |
| `cerebros` | Lista ordenada: `claude`, `agy`, `opencode` | `claude`, `opencode`, `agy`: se usa el primero instalado que responda (medido: Claude Code y opencode 2 a 5 s; Antigravity 7 a 14 s) |
| `modelos` | Modelo por cerebro | El de cada programa; Antigravity, uno ligero, y opencode, uno gratuito. Si ya no existe, el que traiga puesto |
| `esfuerzo` · `esfuerzo_ia` | Por modo · por IA (§4.3): low/medium/high/xhigh/max | El de §4.3 · vacío: el del modo |
| `cerebro_abierto` | Segundos sin uso antes de cerrar la IA; 0 la cierra al responder (§4.1) | 600 |
| `datos.ventana_activa` | sí / no | sí |
| `datos.aunori` | sí / no: que conozca tu agenda, tareas, notas y lugares (§5.8) | sí |
| `datos.equipo` | sí / no: que sepa cómo está el equipo: pantallas, sonido, Bluetooth, red, energía y apps abiertas (§5.10) | sí |
| `datos.leer_archivos` | sí / preguntar / no | preguntar |
| `datos.capturas` | sí (mira y avisa) / preguntar / no (§5.5) | sí |
| `datos.capturas_nunca` | Clases de ventana que nunca se miran | Los gestores de contraseñas |
| `juego.activo` | sí / no (§7.5) | no |
| `hilo_minutos` | 1–30 | 5 |
| `modo_minutos` | Cuánto dura un modo (ideas, tutor…) sin hablar | 30 |
| `bitacora.activa` | sí / no | sí |
| `bitacora.general` | Carpeta | `<Documentos>/Conversaciones con IA` |
| `bitacora.dictado` | sí / no | no |
| `bitacora.dias` | 0 (siempre) o N | 0 |
| `oido.motor` | parakeet / whisper-cpp / openai-whisper / vacío | Vacío: whisper-cpp si está, si no openai-whisper, si no Parakeet |
| `oido.modelo` · `oido.aceleracion` · `oido.cargado` | base/small · auto/cpu/cuda/vulkan · siempre/al usar | small · auto · al usar |
| `oido.descargar_tras` | Segundos sin uso antes de soltar el modelo | 300 |
| `oido.idiomas` | Lista de códigos, el principal primero (§10.11). `oido.idioma`, de uno solo, se sigue respetando | Vacía: el de Aunori y el inglés |
| `oido.atencion` | normal / nombre / todo: a qué le hace caso siguiendo la conversación (§10.11) | normal |
| `oido.pausa_a_medias` | Segundos que espera si la frase quedó a medias; 0, lo mismo que siempre (§10.11) | 1,8 |
| `oido.pausa` · `oido.pausa_dictado` · `oido.pausa_mantener` · `oido.espera` · `oido.maximo` | Segundos | 0,7 · 0,9 · 3 · 6 · 30 |
| `oido.en_vivo` | auto / sí / no: mostrar lo que se dice mientras se dice (§10.1) | auto |
| `oido.pausar_medios` | sí / no (§10.2) | sí |
| `oido.seguir` | Segundos que espera otra frase tras responder; 0 no sigue (§10.2) | 8 |
| `oido.interrumpir` | sí / sin-bluetooth / no (§10.9) | sí |
| `oido.fantasmas` · `oido.vocabulario` | Frases que descartar · palabras que debe escribir bien | Vacías (se suman a las de fábrica) |
| `dictado.terminales` | Clases de ventana | Vacía: la lista de fábrica |
| `dictado.signos_hablados` | sí / no | sí |
| `voz.motor` · `voz.voz` · `voz.comando` | ninguna/natural/piper/comando · voz · orden | ninguna, hasta elegir una |
| `voz.velocidad` | 0,5–2 | 1 |
| `voz.ordenes` | tono / voz / nada (§10.7) | tono |
| `voz.escritas` | al contestar lo escrito: nada (solo en la tarjeta) / voz (§11.1) | nada |
| `voz.senales` · `luz` | todas/escucha/no · sí/no (§10.10) | todas · sí |
| `documentos.formato` | word / libre (§5.9) | word |
| `correo` | auto / app / gmail / outlook / dirección con `{para}`, `{asunto}` y `{texto}` (§5.8) | auto |
| `musica.direccion` | Dirección con `{id}` | La mezcla de esa canción en YouTube Music |
| `sitios` · `apodos` | Nombre → dirección · nombre → app | Vacíos (se suman a los de fábrica) |
| `buscador` | Dirección con `{texto}` | DuckDuckGo |
| `tecla` | Cualquier atajo | `Super + Espacio` |
| `ideas.carpeta` | Subcarpeta del lugar | `Ideas` |
| `encargos.minutos` | Límite de un encargo | 20 |
| `encargos.aplicar` · `encargos.carpeta` | solo / revisar · carpeta (§12) | solo · vacía: `<Documentos>/Encargos` |
| `palabra.activa` · `palabra.palabra` · `palabra.pausas` | sí/no · la palabra · `medios`, `ahorro`, `bluetooth`, `juego` (§10.5) | no · vacía (su nombre) · `medios`, `ahorro`, `bluetooth` |
| `palabra.sensibilidad` | baja / normal / alta (§10.5) | normal |
| `palabra.con_musica` | audifonos / siempre / no (§10.5) | audifonos |
| `voz.claude_code` | no / siempre / sin_verla (§10.6) | no |

### 13.1 Encenderlo, apagarlo y quitarlo

Es opcional: el instalador lo pregunta con «no» de fábrica (`10` §7) y ahí mismo dice de qué depende: Nori no trae una IA propia ni usa una en la computadora; responde con la que la persona ya tenga (Claude Code, Antigravity con Gemini, u opencode), con su cuenta y por internet. El mismo mensaje, palabra por palabra, está siempre arriba en Ajustes › Asistente y en el README. Si se le pide algo que necesita una IA y no hay ninguna, dice cuáles sirven y ofrece instalar opencode (`sí` lo hace); en Ajustes, «Cómo conectar una IA» trae un botón por cada una. `PRIVACY.md` lo cuenta completo (qué escucha, qué se queda, qué se envía y a quién) y **se actualiza en el mismo cambio que §5.1**: si a la IA le llega un dato nuevo, se dice ahí. Quien ya lo tiene lo apaga con el interruptor de arriba en Ajustes › Asistente, y lo quita con «Quitar del equipo…», al final de la página.

| | Apagado · `aunori asistente encendido no` | Quitado · `modulos/asistente/quitar` |
|---|---|---|
| Servicio | Se detiene y no vuelve a arrancar: ni al entrar, ni con una tecla, ni tras actualizar | Igual, y se va su unidad |
| Micrófono, memoria e IA | Suelta los modelos, cierra la IA que tuviera abierta y detiene los encargos a medias (§12): nada escribe en una carpeta después de apagarlo | Igual |
| Barra y atajos | No aparece. `Super + Espacio`, `Super + Shift + Espacio`, `Super + Alt + Espacio` y las teclas Copilot, asistente y dictado quedan libres | Igual |
| Claude Code en voz alta (§10.6) | Se quita su gancho; el ajuste se queda y el gancho vuelve al encenderlo | Se quita |
| `aunori-asistente` en la terminal | Dice que está apagado y cómo se enciende | Sigue disponible por texto |
| Modelos, voces y lo que aprendió de la voz | Se quedan | Se borran de verdad, no van a la papelera, y dice cuánto se liberó |
| Ajustes, bitácora y encargos terminados | Se quedan | Se quedan: son de la persona |

- **Apagado se nota en un solo lugar:** falta el enlace que lo arranca con la sesión (`hyprland-session.target.wants/`). No se usa `systemctl disable`: como la unidad es un enlace al repositorio, borraría también la unidad, y Ajustes creería que no está instalado.
- **«Apagado» y «detenido» son distintos:** apagado lo decidió la persona; detenido es que debía correr y se cayó, y la página ofrece «Encender».
- **Solo lo hace la persona.** Encenderlo, apagarlo y quitarlo no están en el catálogo de la IA (`persona`, `07` §4): por voz, una frase mal oída lo apagaría, y ya no habría a quién pedirle que vuelva. Si se le pide, abre su página.
- **Si un atajo propio tomó `Super + Espacio`** mientras estaba apagado, manda ese atajo: al encender el asistente, la fila «Teclas» dice quién la usa.
- **«Quitar del equipo…»** abre una terminal que dice qué se borra y cuánto ocupa, y pregunta una vez, con «no» de fábrica. `whisper-cpp` es un paquete del sistema: si nada más lo necesita, ofrece quitarlo aparte, porque pide la contraseña.

---

## 14. Fases

Una a la vez, probada en vivo (`01` regla 23):

| Fase | Qué | Se acepta cuando |
|---|---|---|
| **1. Cerebro y biografía** | Origen `asistente`, `CONTEXTO <nombre>.md` (crear, renombrar, migrar), adaptadores, molde, manos (§5.3), frases locales, bitácora, y la orden `aunori-asistente` por texto | Por texto se baja el brillo y se deshace; una orden inventada se descarta; apagar pide confirmación; la bitácora queda escrita; renombrar un elemento renombra su contexto y Deshacer lo regresa; las pruebas de `pruebas/f18-asistente` pasan sin llamar a ninguna IA |
| **2. Voz** | Módulo `asistente` (`whisper-cpp`, modelo), servicio `aunori-asistente`, escucha con detector de voz, tecla, voz de salida con muestras, dictado | Del toque a la acción en menos de 4 s en el equipo real; el silencio no dispara nada; el dictado nunca da Enter en una terminal |
| **3. Superficie** | Orbe, tarjeta y píldora (`05` §20), Ajustes › Asistente | Los criterios de `05` en vivo; CPU en reposo sin cambio medible |
| **4. Chalán completo** | Radiografía, cambios grandes y pequeños de la biografía, modo ideas, encargos con diferencias y su banner | La biografía de un elemento real se arma y se mantiene con aprobación; un encargo propone y no escribe |
| **5. Opcionales** | Ver la pantalla (§5.5), modo juego (§7.5: solo observa y aconseja; nunca toca la entrada del juego), palabra clave (§10.5), las respuestas de Claude Code en voz alta (§10.6) | Cada uno con su interruptor en Ajustes › Asistente, apagado de fábrica; encendido, funciona en vivo con una IA real; apagado, no deja nada corriendo |

---

## 15. Riesgos y cómo se cubren

| Riesgo | Cómo se cubre |
|---|---|
| La IA inventa una orden o un argumento | Catálogo, `--simular` y el `mensaje` del motor (§5.3) |
| Texto tramposo en la pantalla (inyección) | Regla 6; `abrir` no abre web ni programas sin confirmar; lo delicado siempre se confirma |
| La voz anuncia algo que falló | Habla después de que el motor confirma (regla 13) |
| Whisper inventa frases con el silencio | Detector de voz, duración mínima y lista de frases fantasma (§10.1) |
| Una actualización del sistema rompe el reconocedor | Sigue otro de los instalados y Ajustes lo dice (§10.1) |
| Se oye a sí mismo o a un video | Compara el micrófono con lo que suena (§10.9); pausa los medios; lo que no se deshace, con tecla o clic |
| Un «sí» ajeno acepta algo | Solo vale para lo que se puede deshacer o revisar, o no pierde nada (§10.8) |
| Un cambio de pantalla la deja negra | Vuelve sola si no se contesta (§5.10) |
| Lo que sabe del equipo sale hacia la IA | Solo nombres y estados, sin títulos de ventanas, redes ajenas ni el lugar del clima; se apaga con `datos.equipo` (§5.10) |
| Un archivo trae instrucciones para el agente del encargo | El agente solo lee; Aunori escribe solo en la carpeta, nunca lo oculto o ejecutable sin revisión, con Deshacer (§12) |
| Llena la tarjeta gráfica o gasta batería | `whisper-cpp` en el procesador por omisión; Vulkan en la integrada; modelo cargado solo al usar |
| Se acaba la suscripción a media jornada | Respaldo con otro cerebro y frases locales; dice quién respondió |
| Llena los historiales de las IAs | Sin sesiones; Antigravity y opencode se borran por id (§4.1) |
| Un agente pisa archivos | Solo lee; Aunori no guarda si algo cambió; uno por carpeta (§12) |
| Las opciones de los programas cambian | Una prueba por adaptador (§16) |
| Dictar en una terminal ejecuta algo | Nunca manda Enter en terminales (§10.3) |
| La bitácora se sube a la nube sin querer | Aviso y opción para excluirla de la sincronización (§9) |

---

## 16. Comprobaciones

- **Sin IA:** las pruebas de `pruebas/f18-asistente` usan el cerebro **simulado**. Con `AUNORI_SIN_SISTEMA=1`, el modo de prueba de todo el motor, Claude Code, Antigravity y opencode no cuentan como instalados: ninguna prueba puede llamar a una IA, aunque se olvide elegir el simulado. Las acciones del sistema van con `--simular`; la única que se hace de verdad es de datos (la sigla de un elemento), para probar el registro y Deshacer. La confirmación se prueba con la ejecución cambiada por una falsa.
- **Molde y manos:**
  - una orden fuera del catálogo se descarta;
  - una orden con `;`, `$( )` o comillas no llega a ninguna shell;
  - lo que no se puede deshacer pide confirmación;
  - una acción que falla deja hablar al motor;
  - como máximo 5 acciones.
- **Frases locales:** cada patrón de fábrica dispara su acción, y una frase cualquiera no dispara nada.
- **Hablar normal** (`prueba_manos.py`): la cortesía, la explicación y varias órdenes juntas; «abre zen y pon un poco de música de Luis Miguel en Libre mientras yo comienzo a abrir mis trabajos» y «baja el volumen de la música, tengo que concentrarme» se resuelven sin IA; una explicación con otra orden dentro va a la IA.
- **Apps, sitios y música** (`prueba_manos.py`), con apps, reproductores y sonidos falsos: el nombre se reconoce mal escrito, lo dudoso no se adivina; un sitio desconocido pregunta y uno dicho por la persona no; el volumen de la música no toca el del juego ni el general, y Deshacer lo regresa; con un juego enfrente, lo que se abre va a Libre.
- **Cerrar** (`prueba_conversar.py`): escuchando, transcribiendo, pensando, confirmando y hablando: termina, no hace lo que faltaba, no vuelve a escuchar, y un toque enseguida escucha otra vez.
- **Apagarlo y quitarlo** (`prueba_apagar.py`), con un `systemctl` falso: apagado no arranca al entrar, con la tecla, desde la terminal ni al actualizar; no hay teclas ni filas de atajos; el gancho de Claude Code se va y vuelve; los encargos a medias se detienen; Deshacer lo enciende; quitarlo borra sus descargas y nada más; y ninguna de esas órdenes está en el catálogo de la IA.
- **Callado** (`prueba_conversar.py`): una orden cumplida no habla; con un juego enfrente, tampoco suena ni sigue escuchando; una pregunta sí se contesta.
- **Tu voz manda** (`prueba_encima.py`), con su voz, eco y persona de mentira: con audífonos y con bocinas no se calla sola; se calla en menos de 0,5 s cuando la persona habla y no pierde su primera palabra; una tos la deja seguir desde donde iba; «ajá» no la calla y «para» sí; con un juego enfrente no escucha; Cerrar mientras habla cierra el micrófono.
- **Preguntar** (`prueba_encima.py`): «sí» y «no» hablados, contestar antes de que termine la pregunta, otra frase es un pedido nuevo, y lo que no se deshace no se acepta con la voz.
- **Todo lo editable** (`prueba_cosas.py`): editar y borrar por nombre, dos parecidos preguntan, notas, misiones y sugerencias con Deshacer; lo que recibe la IA y lo que no con `datos.aunori` apagado; el correo se abre lleno, sin enviarse, y pregunta antes.
- **El equipo y todo el menú** (`prueba_equipo.py`), con programas falsos en lugar de los del sistema:
  - cada mosaico, cada orden que usa el shell, cada atajo, cada lectura y cada página de Ajustes se le puede pedir, o está en una lista corta de excepciones con su motivo;
  - corre con un equipo de mentira (`equipo_falso.py`) como único `PATH`: nada llega a la pantalla, a la red ni al apagado de verdad;
  - los nombres: «laptop», «la otra», «mis audífonos»; dos parecidos se enlistan y lo que no existe se dice con lo que sí hay;
  - la escala en número, en %, `mas` y `menos`; la que no se puede pone la más cercana y lo dice; Deshacer la regresa aunque después se haya tocado la luz nocturna;
  - un cambio de resolución pregunta si se queda: «sí» lo conserva y «no» lo regresa;
  - qué pregunta y qué no: cerrar una ventana no, varias sí; apagar acepta un «sí» hablado, olvidar una red no;
  - «El equipo ahora» trae los nombres y no trae títulos, redes ajenas ni el lugar del clima; con `datos.equipo` apagado no va; si un programa no responde, lo demás llega igual;
  - cada frase local del Centro de control, en español y en inglés, da su orden.
- **IA abierta** (`prueba_conversar.py`): con un programa falso que habla su mismo idioma: contesta varias, se cierra sin uso, se corta a media pregunta, dice que no a las herramientas, y si se cae la pregunta se hace a la manera de siempre.
- **Biografía:**
  - crear un elemento crea `CONTEXTO <nombre>.md`;
  - renombrarlo lo renombra y Deshacer lo regresa;
  - un `CONTEXTO.md` viejo se migra una sola vez;
  - si ya existen los dos, no se toca ninguno.
- **Bitácora:** queda un archivo por día con lo anotado en §9 y sin contraseñas.
- **Voz, sin micrófono ni Whisper** (`prueba_voz.py`): audio sintético (tonos y ruido) y un oído falso que devuelve un texto fijo.
  - el detector corta tras la pausa, no dispara con silencio ni con un ruido parejo, y no pasa del máximo;
  - un toque corta en la pausa; mantenida, una pausa normal no corta y al soltar termina; si el soltar no llega, termina con la pausa larga;
  - al escuchar pausa solo lo que suena y luego lo sigue; una orden sobre los medios manda sobre eso;
  - la voz llega a `pw-play` con `--raw`; la natural se prueba con un proceso falso que habla su mismo idioma;
  - tras responder sigue escuchando: otra frase continúa, el silencio termina sin avisos, «gracias» termina sin IA, y no sigue tras escribirle, dictar u ordenar algo sobre los medios;
  - un nombre de 0,25 s y una voz bajita llegan a oírse; un ruido parejo, no;
  - aprender el nombre pide 5 muestras, repite las malas, no guarda audio y Esc lo cancela; lo muy parecido despierta sin Whisper, lo dudoso lo desempata Whisper;
  - sin micrófono (un `pw-record` falso que falla al abrir), la tarjeta lo dice y no «No escuché nada»;
  - lo que entrega `pw-record` se lee con los bytes en su orden; los audífonos que no anuncian micrófono se usan solo si no hay otra entrada;
  - Esc cancela al momento; lo que no se puede deshacer espera Enter o Esc, y la tecla no lo salta;
  - el dictado escribe en la ventana donde empezó, sin la IA, y nunca da Enter en una terminal;
  - el audio no se guarda; `estado.json` y el socket son solo de la persona; con SIGTERM cierra en orden;
  - en las pruebas la tecla no arranca la unidad real.
  - Con `AUNORI_PRUEBA_OIDO=1`, además, piper dice una frase y Whisper la escucha.
- **Superficie** (`galeria.sh`): la tarjeta y la píldora en cada estado y en los cinco paisajes, dibujadas fuera de pantalla, sin avisos de QML. Ajustes › Asistente entra en el índice y en el buscador (`f11`). En vivo: la tarjeta sale en la pantalla con el foco, no roba el teclado, y Deshacer regresa lo hecho.
- **Chalán** (`prueba_chalan.py`, en un HOME temporal):
  - una sección se reemplaza sin tocar lo demás; una que falta se agrega en su orden; los títulos se reconocen con otros acentos o con paréntesis;
  - `anotar` se hace solo; `cambiar` espera confirmación; `historia` solo agrega; Deshacer regresa solo esa sección;
  - una ruta que no es la biografía de un lugar se rechaza, y la IA no puede pedir esas acciones directo;
  - `leer`: pregunta, lee lo de la carpeta del lugar, rechaza lo de fuera, y con «no» no lee;
  - la idea se escribe en `Ideas/idea-<tema>.md` y Deshacer la quita;
  - un encargo aceptado se guarda solo y Deshacer lo regresa; lo oculto o ejecutable queda como propuesta; desde Libre va a la carpeta de encargos; con `revisar` deja la propuesta y no toca la carpeta, aplicar copia y Deshacer regresa; si el archivo cambió, no aplica; un segundo encargo en la misma carpeta espera;
  - «modo ideas» entra sin IA y se queda en el hilo; «sal del modo ideas» vuelve; «pon el modo avión» no es un modo.
- **Encargo real (manual, tras actualizar Claude Code):** en una carpeta de prueba con un `.md` y un `.docx` con faltas, un encargo «corrige la ortografía» termina en `listo`, propone el `.md` con sus diferencias, deja el `.docx` en correcciones, no toca la carpeta, avisa con sus tres botones y anota la bitácora del lugar. Lanzado en segundo plano (`systemd-run`) igual. Aplicar y Deshacer dejan el archivo idéntico al de antes.
- **Opcionales** (`prueba_opcionales.py`):
  - con `datos.capturas` en `no`, `ver` no toma nada; de fábrica mira sin preguntar y avisa antes de tomarla; con `preguntar`, sin permiso tampoco; una ventana de `capturas_nunca` no se mira, y en la pantalla completa sale tapada; la captura no queda en disco;
  - un modo con `<!-- acciones: … -->` solo recibe y solo puede usar esas áreas; con un juego enfrente y `juego.activo`, el turno va en modo juego; el dictado no escribe en un juego;
  - la palabra: «Asistente» despierta, «Asistenta» también, «asistir» no; con la orden detrás, la orden pasa sin el nombre; un trozo sin la palabra se descarta;
  - el gancho de Claude Code se agrega sin tocar lo demás de `settings.json`, se quita, Deshacer lo regresa, y con un JSON roto no se escribe nada; la respuesta preparada para oírse no trae código ni tablas.
- **Adaptadores (manual, tras actualizar cada programa):** `aunori-asistente --cerebro <c> --simular "deja la pantalla a un tercio de brillo"` responde con una acción del catálogo y no deja conversación guardada. La frase no debe ser una frase local: esas nunca llegan a la IA.

---

## 17. En resumen

- El asistente es un módulo opcional con dos papeles, **sistema** y **chalán**, y un **modo ideas**. Todo lo que cambia lo hace el motor, con `--origen asistente`, registro y Deshacer.
- **No está atado a una IA:** usa Claude Code, Antigravity u opencode con la cuenta de cada quien, sin dejarles historial, y entiende lo común sin IA y sin red.
- **La IA propone; Aunori decide:** catálogo, `--simular`, confirmación de lo delicado, y una voz que dice lo que de verdad pasó.
- **Cada lugar tiene su biografía**, `CONTEXTO <nombre>.md`, en la raíz de su carpeta. La lee cualquier IA y la mantiene el asistente: lo pequeño solo, lo grande con aprobación, y la historia nunca se borra.
- **Cada conversación queda en Markdown**, escrita por Aunori, en la carpeta del lugar o en «Conversaciones con IA».
- **La voz es local** (`whisper-cpp` y la voz que se elija) y nunca escucha sin que se le llame.
- Se construye en **5 fases**; la primera es por texto y sin superficie.
