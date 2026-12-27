# 06 — Entornos y escritorios

Cómo organiza Aunori el trabajo: entornos, elementos, grupos y escritorios; cómo se navega; qué pasa al cambiar de entorno; y un día real, paso a paso. Las superficies que se nombran están en `05`; los tiempos, en `04`.

---

## 1. El modelo

```text
Entorno  (Escuela)                         ← un ámbito de la vida
 ├── Inicio                                ← su portada; nunca tiene ventanas
 ├── Elemento  (Álgebra)  → Grupo ALG      ← cada cosa en la que se trabaja
 │                            ├── escritorio 1
 │                            └── escritorio 2
 ├── Elemento  (Física)   → Grupo FIS
 └── Libre                → Grupo Li       ← lo que no es de ningún elemento
```

| Término | Qué es | Ejemplo |
|---|---|---|
| **Entorno** | Un ámbito de la vida con sus elementos, su muelle, su Inicio, sus avisos y su energía | Personal, Escuela, Trabajo, Medios, Juegos |
| **Plantilla** | El molde con el que nace un entorno: vocabulario, apps, widgets, carpetas y sugerencias | Personal, Escuela, Trabajo, Medios, Juegos, Vacía |
| **Elemento** | Cada cosa del entorno, con carpeta, color, sigla, apps, pendientes y su biografía, `CONTEXTO <nombre>.md` (`13` §8) | La materia Álgebra, el proyecto Radio, la colección Steam |
| **Grupo** | Los escritorios abiertos de un elemento | ALG con 2 escritorios |
| **Escritorio** | Un espacio de ventanas dentro de un grupo, del 1 al 9 | ALG · 2 |
| **Inicio** | La portada del entorno | — |
| **Libre** | El grupo de lo suelto | Spotify, Telegram, una calculadora |
| **Época** | El momento del entorno | Semestre, vacaciones, pausa |
| **Archivo** | Lo cerrado, con todo su contenido | Semestre 2027-1 |

**Todo se crea, se edita y se borra desde la interfaz** (`01` principio 3).

**Aunori es modular.** En el primer arranque solo existe **un entorno, «Personal»**. Desde ahí cada persona agrega los que quiera a partir de las plantillas, que son **cascarones**: traen su forma, su vocabulario y sugerencias, pero ningún contenido. Agregar uno nunca quita otro: se pueden tener Juegos y Medios a la vez, o dos entornos de Trabajo.

---

## 2. Plantillas: cascarones con sugerencias

| Plantilla | Sus elementos se llaman | Apps del muelle (roles) | Widgets de Inicio | Carpetas de cada elemento | Al entrar |
|---|---|---|---|---|---|
| **Personal** (la de fábrica) | Elementos (lo que sea: un viaje, la casa, un pasatiempo) | Archivos, Navegador, Mensajes, Música | Agenda de hoy, Pendientes, Elementos, **Sugerencias** | Documentos | — |
| **Escuela** | Materias (horario, entregas, calificaciones) | Archivos, PDF, Notas, Navegador | Próxima clase, Hoy, Pendientes, **Sugerencias** | Apuntes, Tareas, Exámenes, Recursos | Perfil Equilibrado; aviso 10 min antes de cada clase |
| **Trabajo** | Proyectos (repositorio, pendientes, entregas) | Código, Terminal, Navegador, Archivos | Proyectos, Agenda de hoy, Pendientes, **Sugerencias** | Documentos, Entregables, Reuniones | Perfil Rendimiento |
| **Medios** | Colecciones (Videos, Fotos, Música) | Video, Imágenes, Música, Navegador | Seguir viendo, Colecciones, **Sugerencias** | Las de siempre (`~/Videos`, `~/Imágenes`, `~/Música`) | — (los avisos siguen llegando) |
| **Juegos** | Juegos o tiendas (Steam, emuladores, otra tienda) | Juegos, Mensajes, Música | Seguir jugando, Colecciones, **Sugerencias** | — | Perfil Juego al abrir un juego (`08`); los avisos llegan encima del juego |
| **Vacía** | Elementos | Archivos, Navegador | Agenda de hoy | Documentos | — |

**Cada entorno llama a lo suyo como quiera.** Un médico tiene «Pacientes», un despacho «Obras» o «Casos», y no «Proyectos». Se escribe al crear o editar el entorno: el plural y, si hace falta, el singular (Aunori lo propone: «Pacientes» → «paciente»). Vale en todos lados: la barra lateral, el Inicio, el modo editar, el selector y Nori. Vacío, vuelve a la palabra de la plantilla. Con palabra propia, las propuestas de la plantilla («Ventas», «Marketing») no salen, porque ya no vienen al caso. En Juegos no se cambia: ahí los elementos son tiendas. Orden: `aunori entorno editar <entorno> elementos "Pacientes" ["paciente"]`, o `elementos normal`.

### 2.1 El widget «Sugerencias»

Cada plantilla (menos Vacía) trae en su Inicio un widget que **propone, nunca hace solo**. Cada sugerencia es una tarjeta con un botón y una ×; la × la descarta para siempre en ese entorno. El widget se quita como cualquier otro.

| Plantilla | Ejemplos de sugerencias |
|---|---|
| Personal | «Agrega tu primer elemento» · «Conecta Google para ver tu agenda en el teléfono» · «Elige el paisaje del día» |
| Escuela | «Agrega tus materias con su horario» · «Organiza cada materia en Apuntes, Tareas, Exámenes y Recursos» · «Instala Obsidian para tus apuntes» · «Conecta Google para ver tus pendientes en el teléfono» (sin Google) |
| Trabajo | «Agrega un proyecto desde una carpeta o repositorio» · «Instala VS Code» · «Vincula una carpeta de Drive para compartir entregables» |
| Medios | «Agrega tus colecciones (Videos, Fotos, Música)» · «Instala mpv para videos» · «Fija Spotify en el muelle» |
| Juegos | «Instala Steam» · «Agrega tu biblioteca de juegos» · «Activa el perfil Juego automático» |

- **Instalar** una app abre una terminal que dice qué instala y pide la contraseña (`aunori apps instalar`, `13` §5.11); al terminar, un aviso con «Abrir».
- Las sugerencias de apps solo proponen apps de los repositorios oficiales o del AUR que Aunori conoce (lista en `plantillas/sugerencias.json`).
- Se agotan: cuando se hizo o descartó todo, el widget dice «Todo listo» y ofrece quitarse.

- **Las apps son roles** (Archivos, PDF, Notas, Navegador, Código, Terminal, Imágenes, Juegos, Mensajes, Música): el instalador los resuelve con lo instalado, y cada uno se cambia en Ajustes › Apps. Una app que falta no aparece.
- Lo que trae la plantilla es solo el punto de partida: todo se cambia después.

---

## 3. El mapa

Cada pantalla tiene **su propia franja**, de izquierda a derecha:

```text
Inicio │ grupo A: 1 2 … │ grupo B: 1 2 … │ … │ Libre: 1 2 …
```

- **Los grupos** van en el orden de la barra lateral; Inicio siempre a la izquierda y Libre siempre a la derecha.
- **El escritorio especial** (`Super + M`) está encima de la franja: se asoma donde estés y se va con la misma tecla. `Super + Shift + M` le lleva la ventana y lo dice; desde él, la regresa a donde estás. Vacío no se abre: dice cómo llenarlo. **La vista de grupos** es una capa encima de todo.
- **Cada entorno tiene su franja.** Cambiar de entorno no es moverse por la franja, es cambiar de franja: por eso es un fundido.

### 3.1 Números de Hyprland

La dirección del deslizamiento la decide Hyprland comparando números de escritorio. Aunori los fija con una fórmula para que **el sentido siempre coincida con el mapa**:

| Lugar | Número | Nombre |
|---|---|---|
| Inicio del entorno `e` en la pantalla 0 | `1000·e + 1` | `inicio` |
| Escritorio `n` (1–9) del elemento en la posición `p` del entorno `e` | `1000·e + 10·p + n` | `<sigla>-<n>` |
| Escritorio `n` de Libre, **común a todos los entornos y todas las pantallas** | `9·200000 + 199·1000 + 990 + n` = `1999990 + n`: más alto que todo número de cualquier pantalla, así Libre siempre se desliza desde la derecha | `libre-<n>` |
| Lo mismo en la pantalla número `k` (1–8) | el mismo `+ 200000·k` | sufijo `-ext<k>` |

- `e` es el entorno **del elemento**, no el activo. Cuenta desde 1: así todo número menor que 1000 está fuera del mapa y la red de seguridad lo reconoce. `p` va de 1 a 97.
- **El número de cada pantalla es suyo mientras dure la sesión.** El 0 es de la interna (`eDP*`, `LVDS*`, `DSI*`), aunque esté apagada; en un equipo sin pantalla propia, de la primera por la izquierda. Las demás toman el siguiente libre. Quitar una no cambia el de las otras y, si vuelve, recupera el suyo: por eso sus escritorios la esperan.
- **La principal** es la que se elige en Ajustes › Pantallas; si no está conectada o no se eligió, la interna, y si no hay, la del número más bajo. No cambia ningún número: dice dónde empieza la sesión y a dónde van las ventanas de una que se desconecta.
- Cada escritorio se registra con su regla (número, nombre, pantalla) **antes** de crearse. Cualquier escritorio fuera del mapa se corrige solo y queda anotado.
- Lo que se ve en la barra es la **posición** (1, 2, 3…), nunca el número interno.

---

## 4. Reglas de los escritorios

1. **Abrir un elemento abre su grupo** en el escritorio 1, con su arranque (§6.2). Si ya estaba abierto, vuelve al último escritorio usado.
2. **Dos elementos a la vez son dos grupos.** Se cambia con la barra, la barra lateral, `Super + Alt + ←/→` (solo pasa por los abiertos, nunca abre uno cerrado) o la vista de grupos.
3. **Hasta 9 escritorios por grupo y pantalla.** Al llegar a 9, un aviso breve, una sola vez.
4. **Los escritorios son los que tienen ventanas, más el que está a la vista.** Al salir de uno vacío, desaparece y los demás se renumeran. Nunca hay dos vacíos seguidos al final.
5. **`Super + ←/→` va en bucle** entre los escritorios que existen y **nunca crea** uno. Para crear: «+» en la barra, `Super + Ctrl + Alt + →`, o `Super + N` con N mayor que el último (crea uno al final, así que los números siguen seguidos).
6. **Inicio nunca tiene ventanas.** Lo que se abre desde Inicio va a Libre (a la ventana que esa app ya tenga ahí, o a una nueva) y la vista lo sigue. Si una ventana cae en Inicio por cualquier vía, una red de seguridad la manda a Libre.
7. **Abrir aquí.** El muelle y las teclas de rol abren la app en el escritorio actual; si ya tiene una ventana en ese escritorio, la enfocan. El clic medio abre otra.
8. **Cerrar un grupo** cierra sus ventanas (las apps piden guardar si hace falta); el elemento sigue en la barra lateral. Si un grupo se queda sin ventanas, se cierra solo y vuelve a Inicio. Con ventanas abiertas, la isla pregunta «¿Cerrar Álgebra y sus 3 ventanas? Pulsa otra vez» y espera la segunda pulsación 4 s.
   **Cerrar todo** (`Super + Ctrl + Shift + Q`) cierra las ventanas y grupos de todos los entornos y pantallas, con la misma confirmación de dos pulsaciones, y deja cada pantalla en su Inicio con «Todo limpio».
9. **Mover una ventana:** `Super + Shift + N` (la sigue la vista), `Super + Alt + N` (sin mover la vista), o arrastrándola en la vista de grupos.
10. **Los juegos van a pantalla completa y a su tienda.** Una ventana de juego (Steam y Proton, gamescope, Heroic, Lutris o un juego nativo `.x86_64`) pasa a pantalla completa al aparecer, aunque el juego arranque en ventana; nunca queda debajo del muelle ni de las barras. Los avisos y recordatorios se ven encima. `Super + F` la devuelve al mosaico. Además va, en silencio, al grupo de **su tienda** en el entorno Juegos de esa pantalla (Epic, Steam, Heroic, Lutris; la tienda se lee de la clase y de la orden con la que se lanzó), aunque se haya abierto desde otro lugar. Un programa de Windows (`.exe`) cuenta como juego solo si se sabe de qué tienda salió: instaladores, lanzadores y apps de Wine se quedan donde están. Las ventanas flotantes (diálogos) nunca se fuerzan a pantalla completa.
11. **Lo que flota, cabe.** Un diálogo (abrir o guardar un archivo, una contraseña) nunca queda más grande que lo útil de la pantalla ni con sus botones detrás de la barra o fuera: al abrirse, si no cabe se encoge, y si se sale se centra (`11-flotantes.lua`). También al cambiar de pantallas. Lo que la persona mueve a mano se respeta.

---

## 5. Pantallas

- **Cada pantalla es independiente:** su entorno, sus grupos, sus escritorios, su Inicio y sus barras. Cambiar algo en una nunca mueve la otra: se juega en una mientras en la otra sigue a la vista un render o un reporte. El motor y los atajos usan el entorno de la pantalla con el foco.
- **La pantalla sigue a la app que se trae sola al frente.** Abrir otro archivo o un enlace en una app que ya está abierta, o tocar su aviso, puede llevarte a otro entorno: esa pantalla pasa a él, con su barra, su borde y su contexto, igual que con «Ir a la ventana» (`05` §3). `Super + º` te regresa.
- **Libre es uno para todas, y cada pantalla vuelve al suyo:** al entrar a Libre sin pedir un número (la cápsula «Li» de la barra, `Super + Alt + ←/→`, una app abierta desde Inicio), cada pantalla regresa al último escritorio de Libre que mostró. Si otra pantalla lo tiene a la vista, no se lo quita: va a otro de Libre que no esté a la vista o, si no hay, a uno nuevo. Un escritorio pedido por su número (`Super + número` desde Inicio, sus puntos en la barra) sí viene a la pantalla donde se le llama; si otra lo mostraba, esa no sale de Libre: pasa a otro escritorio de Libre que no esté a la vista o, si no hay, a uno nuevo vacío; solo con los 9 ocupados vuelve a su Inicio. Es la bandeja común: **`Super + Shift + 0`** manda la ventana al Libre de esa pantalla desde cualquier entorno, y desde Libre la regresa a donde estaba (o a donde estabas antes de venir). Un archivo abierto viaja con su ventana.
- **Las órdenes del teclado** actúan sobre la pantalla del cursor; las de la barra, sobre la suya.
- **Al desconectar una** (el cable, la tapa o `Super + P`), las ventanas de sus escritorios pasan a la principal, detrás de las del mismo grupo, con un fundido; la isla dice cuántas llegaron. Lo que estabas usando te sigue.
- **Al reconectarla**, cada ventana vuelve a su lugar y cada pantalla a lo que mostraba. Conectar algo nunca quita el foco. La que se llevó a otro grupo mientras tanto se queda donde se puso; una que parpadea al despertar no mueve nada. Una pantalla nueva entra en el entorno de la principal, a su frecuencia más alta.
- **Siempre queda una encendida.** Si se va la única que lo estaba, se enciende la que haya. El modo de `Super + P` vale mientras la otra siga conectada (con 10 s de margen, por si el equipo está despertando): enchufar una pantalla siempre la enciende.
- **Tapa cerrada con otra pantalla:** la de la laptop se apaga y sus ventanas pasan a la otra; al abrirla, vuelven.
- **Nunca encimadas ni separadas.** El lugar de cada una se guarda respecto a las que había; con otra combinación, si se enciman o queda un hueco que el puntero no cruza, se juntan: cada una del lado en que estaba.
- **`Super + P`:** solo la de la laptop · Duplicar · Extender · solo la externa, con Confirmar pantallas (15 s). En una PC de escritorio, la principal hace de laptop: «Solo la principal» y «Solo la otra».
- **`Super + Ctrl + Shift + ←/→`** manda la ventana a la otra pantalla (al mismo grupo, o a Libre si allá no está).
- **`Super + Alt + Shift + ←/→`** (o clic derecho en la cápsula del grupo) pasa **el grupo entero**, con todos sus escritorios y ventanas, a la otra pantalla; la isla dice «ALG → HDMI-A-1».
- **`Super + Shift + P`** pasa **el entorno entero** (todos sus grupos abiertos) a la otra pantalla. Si la otra ya tenía ventanas, las dos pantallas se intercambian.
- **Al conectar una pantalla externa vacía** con trabajo abierto en la laptop, un aviso discreto ofrece pasarlo, con un botón; nunca una ventana que interrumpa.

---

## 6. Entornos

### 6.1 Cambiar de entorno

- **Cómo:** `Super + Ctrl + ↑/↓` con Super sostenido (soltar aplica), el selector de la barra, la rueda sobre él o Inicio.
- **Qué cambia, en esa pantalla:** Inicio, barra lateral, muelle, grupos y escritorios. Fundido cruzado de 300 ms.
- **Qué cambia en todo el equipo:** No molestar y perfil de energía según el entorno (si nadie los eligió a mano, `08`), y la agenda que se destaca.
- **Qué no cambia:** la música sigue en la isla, las ventanas del entorno anterior siguen abiertas (ocultas) y se recuperan al volver, y lo que la otra pantalla muestra.
- **Al entrar a la sesión** se abre el **último entorno usado** en cada pantalla. Opción en Ajustes › Entornos: «según el horario» (por ejemplo, Escuela en horario de clases).

### 6.2 Entrar a un elemento

Pasar de Inicio a un elemento se siente como entrar a un taller:
- **Color del elemento:** el borde de la ventana activa y la cápsula activa de la barra toman el color del elemento, mezclado al 50 % con el acento, con un fundido de 300 ms. Al salir, vuelven.
- **Arranque del elemento:** al abrir un grupo cerrado, se lanza su arranque (definido en el elemento: por ejemplo, Archivos en su carpeta y Notas en sus apuntes). Las apps restauran lo suyo (el navegador sus pestañas, el editor su carpeta).
- **Tramo del elemento** en el muelle y su barra lateral.
- **Atajos del elemento** (categoría «Elemento activo», `09`): abrir su tarjeta, su carpeta, su `CONTEXTO <nombre>.md` y sus apps 1, 2 y 3.

### 6.3 Ciclo de vida

| Situación | Qué se hace | Qué pasa |
|---|---|---|
| **Primera vez** | Asistente de bienvenida (`09`) | Crea «Personal» y, si se eligen, otros desde las plantillas |
| **Algo nuevo** (un trabajo, un pasatiempo) | «Entorno nuevo»: plantilla, nombre, ícono y color, elementos, Inicio y apps, reglas, resumen | Aparece en el selector y en Ajustes › Entornos |
| **Agregar un elemento** | (+) de la barra lateral o tarjeta | Carpeta con sus subcarpetas, ficha, color libre |
| **Vacaciones** | «De vacaciones» en la ventana del horario (`05` §12), con el día en que se vuelve si se sabe | Sin clases en la agenda, en Inicio ni en los avisos hasta ese día, y vuelven solas; las materias se atenúan en la barra lateral; sus carpetas siguen |
| **Fin de semestre** | Ajustes › Entornos › «Administrar» › «Archivar», y un entorno nuevo para el que empieza | El anterior guarda todo como estaba (materias, horario, calificaciones, carpetas) y sale del selector. Nada se borra |
| **Ya no se usa** | Pausar o archivar | Sale del selector; se reactiva desde Ajustes › Entornos |
| **Borrar un entorno** | Ajustes › Entornos › «Borrar…», con confirmación que nombra lo que se va | Sus datos van a la papelera (`gio trash`) y quedan 30 días; las carpetas de sus elementos **no** se tocan salvo que se marque «también sus carpetas» |
| **Borrar un elemento** | Menú del elemento › «Quitar del entorno…» | Igual: ficha y datos a la papelera, carpeta intacta salvo que se marque |

Todo lo de esta tabla ofrece **Deshacer** en el aviso que lo confirma.

---

## 7. Un día real, paso a paso

Persona que estudia y trabaja en proyectos; laptop y una pantalla externa a ratos. Partió de «Personal» y agregó tres entornos desde las plantillas: Escuela (Álgebra, Física, Radio), Proyectos (plantilla Trabajo: Aunori, Tienda) y Juegos.

| Hora | Qué hace | Qué ve |
|---|---|---|
| 7:40 | Enciende y escribe la contraseña del disco | Emblema de Aunori; luego el escritorio entra desde el velo en 680 ms. Paisaje del día: Bosque al amanecer |
| 7:41 | — | Inicio de **Escuela** (el último usado): «Buenos días», «Álgebra a las 8:00 · 2 pendientes esta semana» |
| 7:55 | — | Aviso: «Álgebra en 5 min», con «Abrir Álgebra» |
| 7:56 | Clic en «Abrir Álgebra» | Entra por la derecha al grupo ALG: Archivos en su carpeta y Notas en sus apuntes; el borde de las ventanas toma el color de Álgebra |
| 8:30 | Necesita el PDF de la tarea en otro escritorio | `Super + 2`: escritorio nuevo, entra por la derecha. Abre el PDF desde la pila «Carpetas» del muelle |
| 9:30 | Le anotan una tarea; la apunta en el teléfono, en Google Tasks, lista «Álgebra» | Al minuto, el globo de la ficha ALG pasa de 2 a 3 y la tarea aparece en la tarjeta |
| 10:00 | Llega a la biblioteca y conecta la pantalla externa | La externa abre Escuela en su Inicio; la laptop sigue en ALG · 2 |
| 10:05 | En la externa, abre Física | Solo la externa cambia |
| 13:00 | Desconecta la externa | Física pasa a la laptop, detrás de Álgebra, con un fundido |
| 14:00 | `Super + ↓`, «Proyectos», suelta | Fundido de 300 ms: otra barra lateral (Aunori, Tienda), otro muelle (Código, Terminal…), perfil Rendimiento. La música sigue en la isla |
| 14:01 | Clic en Aunori en la barra lateral y No molestar 2 h en el Centro de control | Se abre el grupo Aunori con sus apps y su carpeta; los avisos esperan |
| 16:30 | Pantalla cálida: es el atardecer | Los acentos se entibian poco a poco; el cielo del fondo se vuelve naranja |
| 21:00 | `Super + ↓`, «Juegos» | Abre Steam, el juego va a pantalla completa y el perfil pasa a Juego; un recordatorio llega encima del juego |
| 23:30 | Cierra la tapa sin pantalla externa | Suspende y a los 10 min hiberna. Al día siguiente, todo está como lo dejó, en Flor |

---

## 8. Datos

| Archivo | Qué guarda |
|---|---|
| `entornos.json` | Entornos: id, nombre, ícono, color, plantilla, cómo se llaman sus elementos (`palabras`), época, reglas (No molestar, perfil), widgets de Inicio, apps del muelle, orden de los elementos, estado (activo, pausado, archivado) |
| `elementos.json` | Elementos: id, entorno, nombre, sigla, color, carpeta, apps propias, arranque, horario, lista de Google Tasks y carpeta de Drive vinculadas |
| `grupos.json` (estado) | Por pantalla: entorno activo, grupos abiertos, último escritorio de cada grupo, qué apps había en cada escritorio |
| `agenda.json` | Clases y eventos (fuente única; Google Calendar se concilia con ella, `12`). `recordar`: minutos de sus recordatorios (`05` §5) |
| `tareas.json` | Pendientes y entregas por elemento (fuente única; Google Tasks se concilia con ella) |
| `plantillas/modelos.json` · `sugerencias.json` | Las plantillas (vocabulario, ícono, color, muelle, widgets, carpetas, reglas) y sus sugerencias; de fábrica, en el repositorio |

El entorno guarda su `numero` (la `e` del mapa) y el elemento su `posicion` (la `p`): se asignan al crearse y no cambian, así un grupo abierto nunca cambia de lugar al borrar otro. Deshacer vuelve a la foto anterior de los dos archivos.

---

## 9. Comprobaciones

- Cada fila de §7 se recorre en vivo y sale como dice.
- Cada regla de §4, una por una, con teclado y con ratón.
- Con dos pantallas: cambiar entorno, grupo o escritorio en una no mueve la otra; desconectar y reconectar devuelve cada ventana a su lugar. `pruebas/f05-hypr/prueba_pantallas.py` lo recorre con cables, tapa, modos y recargas al azar.
- Crear, editar, pausar, archivar y borrar un entorno y un elemento desde la interfaz, con Deshacer en cada paso.
- Ninguna ventana termina en Inicio.
- Reiniciar el shell a la mitad no pierde los grupos abiertos.

---

## 10. En resumen

- **Aunori es modular:** en el primer arranque solo hay «Personal»; las plantillas (Escuela, Trabajo, Medios, Juegos, Vacía) son cascarones con el widget «Sugerencias». Juegos y Medios son plantillas distintas.
- **Libre es uno solo** para todos los entornos (por eso es «libre»).
- **El borde de las ventanas** toma el color del elemento, mezclado al 50 % con el acento.
- **Papelera de 30 días** para entornos y elementos borrados.
