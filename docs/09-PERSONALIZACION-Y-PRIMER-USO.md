# 09 — Personalización y primer uso

Cómo se cambia Aunori **a la vista, sin archivos**: el modo editar, los (+) y (−), arrastrar, los menús «Editar…», el Centro de control editable y los atajos. También el primer arranque: el asistente de bienvenida y el recorrido.

**Reglas de toda personalización:**
1. **Se guarda al momento.** «Listo» no guarda: solo sale.
2. **Todo tiene Deshacer** (aviso de 10 s y registro, `07` §5).
3. **Quitar no borra.** Quitar una app del muelle no la desinstala; quitar un elemento de la barra lateral no borra su carpeta.
4. **Cada cambio es una acción del motor** (`07` §4), con registro y Deshacer.
5. **Concordancia:** los textos usan el vocabulario de la plantilla, o la palabra propia del entorno (`06` §2). Como esa puede ser cualquiera, donde va la palabra **no se pone nada que dependa de su género**: «Agregar paciente», «Primero agrega materias», nunca «agrega un…» ni «este…».

| Plantilla | Singular | El primero | Plural |
|---|---|---|---|
| Personal, Vacía | un elemento | el primer elemento | los elementos |
| Escuela | una materia | la primera materia | las materias |
| Trabajo | un proyecto | el primer proyecto | los proyectos |
| Medios | una colección | la primera colección | las colecciones |
| Juegos | un juego | el primer juego | los juegos |

---

## 1. Mapa: qué se cambia y dónde

| Qué | Modo editar | Fuera del modo editar | Ajustes |
|---|---|---|---|
| Widgets de Inicio | Pestaña Widgets, tarjeta (+), (−), ⚙, arrastrar | — | — |
| Muelle | Pestaña Muelle | (+) al final; clic derecho en una app; «Fijar en el muelle» en Todas las apps | — |
| Barra lateral | Pestaña Barra lateral | (+) al final; clic derecho en una ficha; arrastrar | Entornos |
| Barra superior | Pestaña Barra superior | Clic derecho en su fondo › «Editar la barra superior…» | Apariencia |
| Paisaje, variante, luz, fondo vivo | Pestaña Paisaje y fondo | — | Apariencia |
| Estilo del fondo, imagen propia, clima, atmósfera por entorno, cambio automático (`03` §6.5 y §11) | — | — | Apariencia |
| Luz del teclado RGB (solo si hay uno compatible, `10` §6) | — | — | Teclado y atajos |
| Atajos | Pestaña Atajos (resumen) | Panel de Atajos (`Super + F8` o su botón) | Teclado y atajos |
| Centro de control | — | Lápiz al pie del Centro de control | — |
| Entornos, y cómo se llaman sus elementos | — | Pie del selector: «Entorno nuevo», «Editar entornos» | Entornos |
| Eventos y tareas | — | «+ Evento» del Calendario, «+ Pendiente» de la tarjeta | — |

---

## 2. Modo editar de Inicio

### 2.1 Cómo se entra

| Vía | Detalle |
|---|---|
| Botón **«Editar Inicio»** | Abajo a la derecha de Inicio, sobre el muelle: 34 px de alto, lápiz en degradado, el texto y la tecla `Super+E` dibujada; vidrio claro a 0.7 de opacidad, 1 con el puntero |
| `Super + E` | Desde cualquier escritorio: va a Inicio de esa pantalla y entra |
| Pulsación larga de 600 ms | En una zona vacía de Inicio. A los 200 ms aparece un anillo de 46 px que se llena hasta los 600; moverse 6 px o soltar cancela |
| Clic derecho en una zona vacía | Menú: «Editar Inicio», «Agregar widget…», «Paisaje y fondo…» |
| «Editar el muelle…», «Editar la barra lateral…» | Entran directo a esa pestaña |

Al entrar se cierran paneles y menús. Con dos pantallas, se edita la del puntero.

### 2.1b Con el teclado

Super + E abre el editor con el foco en las pestañas (←/→). Tab recorre; Ctrl + Tab o Ctrl + 1…6 cambian de pestaña; Intro o Espacio hacen; en una ficha (widget, app del muelle, elemento) ←/→ pasan a la vecina, Ctrl + ←/→ la mueven, Supr la quita y Espacio cambia el tamaño de un widget; Ctrl + Z deshace; Esc sale.

### 2.2 Qué cambia en pantalla (380 ms, `aunori-entra`)

| Pieza | Qué hace |
|---|---|
| Inicio | Se aleja: escala 0.92 y sube 30 px |
| Fondo | Brillo 0.72, saturación 0.9, escala 1.02 |
| Muelle → editor | El editor nace del muelle hasta 1360 px de ancho, a 12 px del borde inferior, radio 26; su contenido aparece 150 ms después. Mide 252 px de alto y crece con lo que lleve dentro (más filas, letra grande): nada se corta, e Inicio se hace a un lado lo mismo |
| Banner | Baja desde arriba: «● Editando Inicio de **<entorno>** · arrastra para ordenar · (−) quita · (+) agrega», con **Listo** |
| Cada widget | Contorno de 1 px, (−) arriba a la izquierda, ⚙ arriba a la derecha; deja de inclinarse; sus botones no responden |
| Al final de la fila | Tarjeta (+) «Agregar widget» |
| Barra lateral | (−) en cada ficha; se ordena arrastrando |

### 2.3 El editor: seis pestañas

Pestañas a la izquierda; **Deshacer (n)** y **Listo** a la derecha. El cuerpo se desplaza en horizontal (también con la rueda vertical) y se desvanece en el borde por donde sigue.

| Pestaña | Contenido |
|---|---|
| **Widgets** | Galería de tarjetas de 176 px: ícono, nombre, descripción, «Para <plantilla>» si se recomienda, y **+ Agregar**. Solo salen los que aún no están: los de Inicio se ven a la izquierda, con (−), orden y tamaño |
| **Muelle** | Fichas de las apps del muelle con (−), ordenables; al final, (+) «Fijar app». Nota: «Muelle de <entorno> · n de 12. (−) la quita del muelle; la app sigue instalada.» |
| **Barra lateral** | Fichas de los elementos con (−), ordenables; al final, (+) «Agregar <uno>». Nota: «(−) lo quita del entorno; su carpeta y sus archivos se quedan.» |
| **Barra superior** | «Siempre a la vista» (izquierda, isla, derecha: no se quitan) y «Botones opcionales»: Rendimiento, Atajos, Portapapeles y Menú de apagado (los mismos de Ajustes › Apariencia) |
| **Paisaje y fondo** | Cuatro tarjetas de paisaje con vista previa viva **a la hora actual**; «Cambia cada día» (interruptor) y qué paisajes entran en la vuelta; variantes de acento; nivel de efectos (Fuerte · Equilibrado · Suave · Ninguno); interruptores «Los colores siguen la hora», «Profundidad del fondo» |
| **Atajos** | Resumen y botones **Abrir Atajos** y **+ Agregar uno** |

### 2.4 Widgets

| Clave | Nombre | Qué muestra | Para |
|---|---|---|---|
| `sugerencias` | Sugerencias | Propuestas de apps y de orden para el entorno (`06` §2.1) | Todas menos Vacía |
| `proxima-clase` | Próxima clase | La clase en curso o la que sigue, hoy u otro día, y cuánto falta; un toque va a su escritorio. Sin horario, el botón que lo pone | Escuela |
| `hoy` | Hoy | Clases, entregas, eventos y tareas del día | Escuela |
| `entregas` | Entregas, Tareas o Pendientes, como los llame la plantilla | Los de este entorno, lo más próximo primero; se marcan, se agregan y se cambian aquí (un toque en su texto). De más de seis, «y {n} más» | Escuela, Trabajo, Personal |
| `pendientes` | Tus pendientes | Los de todos los entornos y los que no son de ninguno | Personal |
| `examenes` · `promedios` | Próximos exámenes · Promedios | Los exámenes de todas las materias; el promedio general y el de cada materia **que ya tenga calificaciones**, y cuántas faltan | Escuela |
| `proyectos` | Proyectos | Cada proyecto con sus pendientes | Trabajo |
| `agenda` | Agenda de hoy | Eventos de hoy, también de Google | Personal, Trabajo |
| `mes` | Mes | El mes, con hasta 3 puntos por día en el color de su elemento (sin la rutina diaria); un clic en un día abre el calendario ahí | — |
| `seguir-viendo` · `seguir-jugando` | Seguir viendo · Seguir jugando | Lo último que se vio, escuchó o jugó | Medios, Juegos |
| `biblioteca` · `misiones` | Biblioteca · Misiones y notas | Las tiendas y sus juegos; lo que se quiere lograr en cada uno | Juegos |
| `elementos` · `colecciones` | El plural de la plantilla | Accesos grandes a los elementos | Personal, Medios, Juegos |
| `recientes` | Archivos recientes | Los 5 últimos archivos tocados en las carpetas del entorno, con miniatura si son imágenes, dónde están y hace cuánto. Clic abre; clic derecho, su carpeta | — |
| `sonando` | Sonando | Lo que suena en cualquier app: carátula, título, avance y controles; la carátula lleva a su ventana | — |
| `concentracion` | Concentración | 15, 25 o 50 minutos en la cuenta atrás de la isla, sin avisos mientras tanto (se quitan solos al terminar o cancelar); al acabar ofrece un descanso de 5 o 10 | — |
| `clima` | Clima | Temperatura, cielo, máxima y mínima; las próximas horas de dos en dos, a qué hora es probable que llueva y mañana (en Grande, los próximos 4 días). Sin red, el último dato con su hora (hasta un día); sin ciudad, «Elegir ciudad» | — |
| `notas` | Notas rápidas | Libreta del entorno, guardada 500 ms después de dejar de escribir | — |
| `sistema` | Sistema | CPU, memoria, disco y batería con barras de datos; se actualiza cada 5 s **solo mientras está a la vista** | — |

- **Tamaños:** Automático · Pequeño · Mediano · Grande, sobre una misma rejilla: en el ancho de 3 medianos caben justo 4 pequeños o 2 grandes. Un mediano mide 342 px al 100 % de tamaño de texto y crece con él. Con sitio para dos columnas (un monitor en vertical), el pequeño ocupa media fila y el grande, la fila entera.
- **Acomodo sin huecos:** en orden, cada widget va en lo más alto donde quepa y, si empata, a la izquierda. Hay 3 columnas en un portátil, 4 o 5 en una pantalla ancha si los widgets las llenan, y 2 o 1 en una angosta. Si uno crece o se va, los demás se corren a su sitio. Si no caben, Inicio se desplaza.
- **Horas y grados** como los lee la persona: reloj de 12 o 24 horas y °C o °F (Ajustes › Fecha e idioma). En una instalación nueva se toman del país del sistema.
- **Agregar:** entra al final con 14 partículas. **Quitar:** (−), partículas y aviso «Widget <nombre> quitado · Nada se borró» con Deshacer. **Ordenar:** arrastrando (`04` §7.2).
- **Voltear (⚙):** el reverso tiene tamaño, «← Antes», «Después →», **Quitar** y **Listo**.

### 2.5 Cómo se sale

**Listo**, Esc (sin formulario abierto), `Super + E` otra vez, o al ir a otro grupo, escritorio o entorno. El editor vuelve al muelle en 260 ms. Si hubo cambios, aviso «Cambios guardados · N cambios en Inicio de <entorno>».

---

## 3. Fuera del modo editar

### 3.1 Muelle

- **(+) al final:** «Fijar una app en el muelle» (vacío: «Fija aquí las apps», fija).
- **Selector de apps** (capa de 640 px): búsqueda con foco inmediato y rejilla de 5 columnas con las apps instaladas que no están en el muelle. Clic: se fija con 12 partículas y el selector sigue abierto. Sin resultados: «Ninguna app instalada se llama así.»
- **Máximo 12 apps:** «El muelle está lleno · Quita una app para fijar otra».
- **Clic derecho en una app:** «Ventana nueva aquí», «Quitar del muelle» (con Deshacer), «Todas las apps», «Editar el muelle…».
- **Arrastrar** una app del muelle la reordena; arrastrarla fuera del muelle 40 px y soltar la quita (con partículas y Deshacer).
- **Arrastrar** una app desde Todas las apps al muelle la fija.

### 3.2 Barra lateral

- **(+) al final:** «Agregar <uno>»; sin elementos, «Agregar <el primero>», fija.
- **Formulario «Agregar <uno>»** (capa de 470 px): Nombre (foco inmediato, ejemplo de la plantilla), **Sigla** (propuesta de 2–3 letras, editable), Color (12 muestras, el siguiente libre), **Horario** («Agregar y poner su horario», solo Escuela; `05` §12), **Vincular** con una lista de Google Tasks y una carpeta de Drive (si hay cuenta, `12`), y la ruta que se creará: «Carpeta: <base>/<entorno>/<nombre> con Apuntes, Tareas, Exámenes, Recursos». **Cancelar** y **+ Agregar** (Intro).
- **Al agregar:** la ficha entra con 14 partículas, aviso con Deshacer, y se crean la carpeta, sus subcarpetas y su `CONTEXTO <nombre>.md` (`13` §8).
- **Clic derecho en una ficha:** el menú del elemento, con **«Editar…»** (el mismo formulario, lleno, con su carpeta: se puede ligar una que ya existe), «Editar la barra lateral…» y «Quitar del entorno…».
- **Quitar:** confirmación «¿Quitar <nombre> de <entorno>?» que aclara «Su carpeta, sus archivos y su contexto no se borran», con la casilla «También mandar su carpeta a la papelera» (apagada). 22 partículas y Deshacer.
- **Arrastrar** fichas las reordena en vertical.

### 3.3 Barra superior

Clic derecho en su fondo: «Editar la barra superior…» y «Atajos». Botones opcionales: Atajos y Apagado. Lo demás es la base y no se quita.

### 3.4 Centro de control

- **Lápiz** al pie, junto al engrane.
- **En edición:** deslizadores, perfil y medios se atenúan a 0.35; cada mosaico visible tiene contorno y (−) (no en el último); se ordenan arrastrando; debajo, «Ocultos · clic para agregar» con (+); el pie dice «Arrastra para ordenar», **Restaurar** y **Listo**.
- **Catálogo:** Wi-Fi, Bluetooth, No molestar, Luz nocturna (visibles de fábrica); Modo avión, VPN, Micrófono, Perfil, No dormir, Modo lite (ocultos de fábrica).

### 3.5 Entornos

Pie del selector de entorno: **+ Entorno nuevo** (asistente, `06` §6.3) y **Editar entornos** (Ajustes › Entornos: nombre, ícono, color, plantilla, reglas, orden, pausar, archivar, borrar).

---

## 4. Estados vacíos

| Dónde | Qué se ve |
|---|---|
| Inicio sin widgets | Tarjeta «Este es Inicio de <entorno>»: «Aquí van los widgets… Se agregan con el (+), se ordenan arrastrando y se quitan con (−). A la izquierda, la barra lateral guarda <los elementos>; abajo, el muelle tiene las apps.» Botones **Agregar widgets**, **Ver el recorrido** |
| Barra lateral vacía | Solo el (+) con «Agregar <el primero>», fijo |
| Muelle vacío | Solo el (+) con «Fija aquí las apps», fijo |
| Widget sin elementos | «Todavía no hay <elementos>» y **+ Agregar <uno>** |
| Sin atajos propios | «Aún no hay atajos propios.» y **+ Agregar atajo** |
| Búsqueda sin resultados | «Nada coincide con «…».» y la acción que toque |
| Saludo sin elementos | «<fecha> · <clima> · todavía no hay <elementos>» |

Todos con el diseño de `03` §8.9.

---

## 5. Atajos

### 5.1 El panel

- Se abre con `Super + F8` o el botón de teclado de la barra; nace de la esquina derecha; 440 px de ancho.
- **Cabecera:** «Atajos · N en total · n propios» y **+ Agregar**.
- **Búsqueda** con foco inmediato (nombre, detalle y tecla, sin importar acentos).
- **Filtros:** Todos · Propuestos · Propios · Sistema, y **↺ Restaurar**.
- **Secciones:** Propuestos, Propios, Elemento activo, y las del sistema (§5.6).
- **Fila:** ícono, nombre, origen, detalle y teclas dibujadas. Con el puntero: en un propuesto, ✎ cambiar y ⏻ desactivar; en un propio, ✎ y 🗑; en uno del sistema, ⚙ (abre Ajustes en esa fila; las del sistema no se cambian).
- Fila nueva o cambiada: brilla 1.6 s.

### 5.2 Agregar un atajo en 4 pasos

1. **¿Qué debe hacer?** Abrir una app · Abrir una carpeta · Abrir una página · Acción de Aunori.
2. **Elegir:** la app (rejilla), la carpeta (con sugerencias y validación «Esa carpeta no existe»), la página (debe empezar con `https://`) o la acción (§5.4).
3. **Pulsa la combinación:** caja de captura con foco; mientras tiene el foco, Hyprland entra en un submapa sin atajos para que la combinación llegue a la caja. Validación en vivo: verde si está libre; rojo si choca, con «Reemplazar» (el otro se queda sin tecla) o «Elegir otra»; inválida si no lleva un modificador o es solo una tecla reservada.
4. **Nombre y resumen:** nombre (hasta 48 caracteres), «<teclas> → abre <…>», **Guardar**.

Al guardar: funciona al instante, la fila aparece arriba de Propios y el aviso trae Deshacer.

### 5.3 Cómo se guarda y se aplica

- **`~/.config/aunori/personal/atajos.json`** (versión 2): roles con su app y tecla, teclas de los propuestos, propuestos desactivados y atajos propios (tipo app, carpeta, web o acción).
- **Aplicar:** el motor valida, escribe una tabla de datos en Lua (`personal/atajos.lua`, sin código) y llama a `AUNORI.atajos.recargar()`, que quita las teclas anteriores, registra las nuevas y exporta `~/.cache/aunori/atajos.json` (lo leen el panel y Ajustes).
- **Fuente única:** cada atajo del sistema se declara una sola vez en `hypr/lua/` con su categoría, tecla, descripción y acción.
- Una app desinstalada deja su atajo «(sin app instalada)» y sin registrar.
- `personal/atajos.lua` es `return { roles = { terminal = { app, tecla, activo } … }, propuestos = { portapapeles = { tecla, activo } … }, propios = { { tipo, valor, tecla, nombre } … } }`. Sin él valen los de fábrica: cada rol toma la primera app instalada de su lista (Terminal: kitty; Archivos: dolphin, nautilus, thunar; Navegador: firefox, zen-browser, chromium, brave; Segundo navegador: chromium, google-chrome-stable, brave; Código: code, codium, zeditor; Notas: obsidian; Mensajes: telegram-desktop, signal-desktop, discord; Juegos: steam; Monitor: missioncenter, plasma-systemmonitor, gnome-system-monitor).
- Cada fila de `atajos.json`: `id`, `origen` (sistema · propuesto · propio), `categoria`, `teclas` (como se ven: «Super + ←/→»), `nombre`, `detalle`, `activo`. Los pares de §5.6 son una sola fila, como en la tabla.
- Ninguna tecla se queda muda: si la pieza de Aunori no responde, un respaldo directo o el aviso «Aún no existe en Aunori: <nombre>». `AUNORI.atajos.correr(<id>)` ejecuta un atajo por su id (el shell y las pruebas).

### 5.4 Acciones de Aunori para atajos propios

Portapapeles · Captura de zona · Centro de control · Calendario · Alternar No molestar · Alternar luz nocturna · Editar Inicio · Siguiente paisaje · Abrir Ajustes · Bloquear la pantalla · **Nueva tarea rápida**.

### 5.5 Los propuestos

Se cambian, desactivan o restauran desde el panel.

| Tecla | Propuesto |
|---|---|
| `Super + V` | Portapapeles |
| `Super + E` | Editar Inicio |
| `Super + K` | Rol Terminal |
| `Super + D` | Rol Archivos |
| `Super + Z` | Rol Navegador |
| `Super + Shift + B` | Rol Segundo navegador (cambió: `Super + B` es el foco de la barra) |
| `Super + C` | Rol Código |
| `Super + O` | Rol Notas |
| `Super + W` | Rol Mensajes |
| `Super + S` | Rol Juegos |
| `Super + G` | Rol Monitor del sistema |

Un rol sin app instalada no registra su tecla y su fila ofrece «Elegir app…».

### 5.6 Tabla completa del sistema

**Shell**

| Tecla | Acción |
|---|---|
| `Super` (toque corto) | Menú de apps |
| `Super + B` | Foco en la barra superior (Tab recorre, Intro abre, Esc sale) |
| `Super + T` | Centro de control |
| `Super + N` | Centro de avisos |
| `Super + Shift + N` | No molestar |
| `Super + P` | Modos de pantalla |
| `Super + Insert` | Portapapeles (alterno) |
| `Super + I` | Ajustes |
| `Super + F8` | Panel de Atajos |
| `Super + Shift + G` | Misiones del juego (encima del juego que tienes enfrente) |
| `Super + Esc` | Menú de apagado |
| `Super + Shift + Q` | Cerrar sesión |
| `Super + L` | Bloquear |

**Capturas**

| Tecla | Acción |
|---|---|
| `Impr Pant` · `Super + Shift + S` · `Super + X` | Captura de zona |
| `Super + Impr Pant` | Barra de captura |
| `Super + Shift + X` | Ventana activa |
| `Super + Ctrl + X` | Pantalla completa |
| `Super + Alt + X` | Grabar o detener |
| `Super + Shift + T` | Texto o QR de una zona |
| `Super + Shift + C` | Selector de color |

**Ventanas**

| Tecla | Acción |
|---|---|
| `Super + Q` | Cerrar |
| `Super + Shift + V` | Flotante |
| `Super + F` · `Super + Shift + F` | Pantalla completa · Maximizar |
| `Super + J` | Cambiar división |
| `Alt + Tab` · `Alt + Shift + Tab` | Cambiar de ventana |
| `Super + flechas` | Foco a la ventana de ese lado; en el borde, al escritorio de al lado |
| `Super + Shift + flechas` | Mover la ventana; con ←/→ en el borde, al escritorio de al lado (tras el último, uno nuevo) |
| `Super + Shift + R` | Redimensionar con flechas |
| `Super + Ctrl + Shift + ←/→` | A la otra pantalla |
| `Super + clic izq.` · `Super + clic der.` | Arrastrar · Redimensionar |

**Escritorios**

| Tecla | Acción |
|---|---|
| `Super + 0` | Inicio |
| `Super + Shift + 0` | Mandar la ventana a Libre; desde Libre, regresarla |
| `Super + 1…9` | Escritorio 1…9 del grupo (desde Inicio, Libre) |
| `Super + Shift + 1…9` · `Super + Alt + 1…9` | Llevar la ventana y seguirla · sin mover la vista |
| `Super + Ctrl + ←/→` | Escritorio anterior o siguiente; tras el último crea uno nuevo, y si ese está vacío vuelve al primero; en un elemento, el primero es su Inicio |
| `Super + º` | Volver al escritorio anterior (y regresar) |
| `Super + W` | Foco en el muelle: flechas eligen, Intro abre, Esc sale (Mensajes pasa a `Super + U`) |
| `Super + Alt + ←/→` | Grupo abierto anterior o siguiente (Inicio, lo abierto, Libre) |
| `Super + Alt + ↑/↓` | Recorrer la barra lateral; al soltar Super abre el marcado |
| `Super + Ctrl + Q` | Cerrar el grupo donde estás (o Libre) y sus ventanas (con ventanas, pulsar otra vez en 4 s) |
| `Super + Ctrl + Shift + Q` | Cerrar todo: ventanas y grupos de todos los entornos y pantallas (pulsar otra vez en 4 s) |
| `Super + Alt + Shift + ←/→` | Pasar el grupo entero a la otra pantalla |
| `Super + Shift + P` | Pasar el entorno a la otra pantalla (o intercambiarlas) |
| `Super + Ctrl + ↑/↓` | Elegir entorno (al soltar Super) |
| `Super + Tab` · `Super + Shift + Tab` | Vista de grupos (Supr cierra el marcado) |
| `Super + M` · `Super + Shift + M` | Escritorio especial · llevar la ventana ahí |
| `Super + rueda` | Zoom de pantalla |

**Elemento activo** (solo dentro de un grupo)

| Tecla | Acción |
|---|---|
| `Super + Shift + E` | Tarjeta del elemento |
| `Super + Shift + D` | Su carpeta en la app de Archivos |
| `Super + Shift + I` | Su `CONTEXTO <nombre>.md` |
| `Super + Ctrl + 1…3` | Su primera, segunda o tercera app |

**Sistema**

| Tecla | Acción |
|---|---|
| `Super + Ctrl + Z` | Deshacer lo último que hizo Aunori |
| `Super + F1` · `F2` · `F3` | Silenciar · bajar · subir volumen |
| `Super + F4` | Pantalla de la laptop |
| `Super + F5` | Silenciar micrófono |
| `Super + F6` | Ajustes › Red |
| `Super + F7` | Siguiente perfil de energía |
| `Super + F9` · `F10` | Bajar · subir brillo |
| `Super + F11` | Luz nocturna |
| `Super + F12` · `Super + Shift + F12` · `Super + Ctrl + F12` | Reproducir o pausar · canción siguiente · canción anterior |

**Teclas especiales del teclado.** Hacen lo que llevan dibujado y no se editan:

- **Con la pantalla bloqueada también:** volumen, silencio, micrófono, brillo, reproducir, siguiente y anterior. Van a quien está sonando (o al último que sonó); sin nadie, la isla dice «No hay nada reproduciéndose.». «Pausa» y «detener» callan todo y nunca reanudan (`13` §10.2).
- **Touchpad:** su tecla lo apaga y lo enciende; manda hasta volver a pulsarla o conectar o quitar un ratón. Ajustes › Ratón y touchpad › «Apagar con un ratón conectado» lo apaga solo mientras haya un ratón por USB o Bluetooth; al quitarlo, vuelve. Ningún ajuste deja la laptop sin puntero.
- **Luz del teclado** (subir, bajar, alternar): la de un color, por sus propios niveles; la RGB, la de Ajustes › Teclado. El indicador muestra el valor (`05` §7).
- **Pantallas** abre los modos (`Super + P`), **bloquear**, **herramientas** abre Ajustes, **buscar** el menú de apps, **captura** la de zona, **No molestar**, y **asistente**, **Copilot** y **dictado** al asistente (`13`); con él apagado o sin instalar, no hacen nada.
- **Navegador, archivos, calculadora, correo y música** abren la app de su rol; sin ninguna instalada, la isla lo dice.

**Gestos:** 3 dedos a los lados (escritorio), arriba (vista de grupos), abajo (escritorio especial); deslizar avisos (`04` §7.5).

---

## 6. Primer uso

### 6.1 Asistente de bienvenida

Aparece en la primera sesión mientras `ajustes.json` no diga `primer_uso.hecho`. Ventana centrada sobre el fondo, con avance arriba (7 puntos), **Atrás**, **Siguiente** y **Saltar este paso** en cada paso. Se puede retomar desde Ajustes › Sistema.

| # | Paso | Qué tiene |
|---|---|---|
| 0 | **Idioma** | Pantalla inicial: título que cicla suavemente entre los cinco idiomas cada ~2 s (se detiene al elegir y respeta movimiento reducido) y lista con el nombre propio de cada idioma (`English`, `Español`, `Português`, `Italiano`, `Русский`), con el del instalador/sistema ya marcado. Al elegir uno, toda la bienvenida cambia al instante y se guarda con `aunori ajustes idioma` |
| 1 | **Hola** | «¿Cómo quieres que te salude?», **opcional** y vacío: sin nombre, el saludo es «Buenos días» (`shell/comun/Persona.qml`; quien viene de la 0.1.0 conserva el suyo). Y la **ciudad** (buscador de Open-Meteo) para el clima y el sol. «Sin ubicación» deja el clima apagado y el sol en horas fijas |
| 2 | **Red** | Wi-Fi con contraseña, 802.1X (escuela o empresa), o «Ya tengo red» si hay cable o ya está conectada |
| 3 | **Paisaje** | Las cuatro tarjetas con vista previa viva a la hora actual; «Cambia cada día» encendido; nivel de efectos |
| 4 | **Para qué lo usarás** | «Personal» ya está (se puede borrar después). Casillas para agregar cascarones: Escuela, Trabajo, Medios, Juegos (se crean en el idioma elegido). Llegan marcadas las de los usos que se dijeron al instalar (`10` §7.1), y se pueden cambiar. Cada uno dice qué trae y que sus sugerencias aparecerán en su Inicio |
| 5 | **Cuentas** (opcional) | Google: casillas Calendar, Tasks, Drive, Gmail y «Conectar» (`12`). «Después» salta todo |
| 6 | **Listo** | Resumen de lo elegido y **Empezar** |

Al empezar: se escriben los archivos, la pantalla entra a Inicio con la animación de `04` §6.4 y la isla ofrece el recorrido.

### 6.2 Recorrido de 10 pasos

**Se ofrece** en la isla al terminar la bienvenida y **al entrar a cada sesión**: «¿Un recorrido de 10 pasos? Con animaciones y para probar», con **Más tarde**, **Ver el recorrido** y la casilla **No volver a mostrar**. Espera la respuesta (no se va sola). La casilla pone `primer_uso.recorrido` en `false` (`aunori ajustes recorrido no`); Ajustes › Sistema › «Preguntar por el recorrido al entrar» lo vuelve a encender. También se abre desde Inicio vacío, Ajustes › Sistema o una pista de primer uso.

| # | Señala | Título | Animación | Pruébalo (avanza solo) |
|---|---|---|---|---|
| 1 | Izquierda de la barra | Entornos | El nombre cambia con Super + Ctrl + ↓ | Cambiar de entorno |
| 2 | Izquierda de la barra | Inicio, grupos y Libre | La gota recorre Inicio → grupo → Libre | Ir a otro lugar |
| 3 | Barra lateral | Barra lateral: <los elementos> | Se despliega con nombres y un clic abre el grupo | Abrir un grupo (si hay elementos) |
| 4 | Muelle | Muelle | La lupa recorre los íconos; uno se abre | — |
| 5 | — | Ordenar ventanas | Una ventana pasa al escritorio de al lado | — |
| 6 | La isla | La isla | La hora se abre en el calendario | Abrir el calendario |
| 7 | Cápsula de estado | Centro de control | Mosaicos que se encienden, brillo que sube | Abrir el centro |
| 8 | Cápsula de rendimiento | Rendimiento | — | Abrir su panel |
| 9 | «Editar Inicio» | Hazlo tuyo | Un widget cambia de lugar | Entrar al modo editar |
| 10 | Los widgets | Listo | Las tarjetas entran en cascada | — |

- **Cómo se ve:** velo de `sombra` con un hueco alrededor de lo señalado, anillo de `acento2` que late **solo mientras el recorrido está abierto**. Tarjeta de vidrio de 380 px con ícono, título, la animación (`bienvenida/Demo.qml`; quieta con movimiento reducido), texto, el «Pruébalo», puntos de avance, **Atrás** o **Saltar**, y **Siguiente** o **Listo**.
- **El velo no bloquea:** solo la tarjeta toma el puntero, y el teclado es «a pedido»; así lo señalado se usa de verdad. Al hacerlo, el recuadro dice «¡Eso es!» y pasa al siguiente en 1.5 s (cierra el panel que abrió).
- → o Intro avanzan, ← retrocede, Esc cierra. Al terminar, las pistas de primer uso quedan vistas.
- **Si lo señalado no está**, el paso lo explica sin hueco.

### 6.3 Pistas de primer uso

La primera vez que se ve la barra lateral, el muelle o Libre, un globo con flecha lo explica en una frase, con **Entendido** y **Ver el recorrido**. Una a la vez (la que salió primero; las demás esperan su turno), solo en la pantalla con el foco y nunca durante la bienvenida, el recorrido o el modo editar. Las vistas se guardan en `~/.local/state/aunori/pistas`.

### 6.4 Apoyo en Ko-fi

Aunori es gratis; quien quiera apoyarlo lo hace en Ko-fi. Se recuerda **sin insistir**:

- **Cuándo:** una vez por encendido, a los 30 min de sesión. La marca vive en `XDG_RUNTIME_DIR`, así que reiniciar el shell no lo repite.
- **Cuándo no:** nunca durante la bienvenida, el recorrido o el modo editar, con No molestar, con un juego enfrente, con una ventana a pantalla completa ni con la pantalla bloqueada. Si algo de eso pasa, espera y vuelve a mirar cada minuto.
- **Cómo se ve:** igual que la oferta del recorrido, en la isla. «¿Te gusta Aunori? Si te sirve, puedes apoyarlo en Ko-fi», con **Más tarde**, **Apoyar en Ko-fi** y la casilla **No volver a mostrar**. Espera la respuesta.
- **Qué pasa al responder:** **Apoyar en Ko-fi** abre la página y ya no vuelve a preguntar. **Más tarde** lo deja para el próximo encendido. La casilla pone `primer_uso.apoyo` en `false` (`aunori ajustes apoyo no`).
- **Dónde está siempre:** en Ajustes › Sistema › **Acerca de Aunori**, junto a la versión, el código, los videos y el interruptor «Recordar el apoyo» (que lo vuelve a encender).

---

## 7. Validaciones y mensajes

| Caso | Mensaje (en la misma línea) |
|---|---|
| Nombre vacío | «Escribe un nombre.» (el botón principal se desactiva) |
| Nombre repetido en el entorno | «Ya hay <uno> con ese nombre.» |
| Sigla repetida | «Esa sigla ya la usa <nombre>.» |
| Carpeta sin permiso | «No se puede crear la carpeta ahí. Elige otra base en Ajustes › Almacenamiento.» |
| Atajo que choca | «Ya la usa «<nombre>».» con **Reemplazar** y **Elegir otra** |
| Atajo reservado | «Esa combinación es del sistema y no se puede usar.» |
| Muelle lleno | «El muelle está lleno · Quita una app para fijar otra» |

---

## 8. Qué se guarda y dónde

| Qué | Dónde |
|---|---|
| Widgets, orden y tamaños por entorno | `entornos.json` |
| Muelle y orden de la barra lateral por entorno | `entornos.json` |
| Botones de la barra, mosaicos del Centro de control, apariencia, primer uso | `ajustes.json` |
| Oferta del recorrido, recuerdo del apoyo o llegada ya vistos en esta sesión | `$XDG_RUNTIME_DIR/aunori/` |
| Última elección de la pantalla de llegada (si fue Escritorio libre) | `~/.local/state/aunori/llegada` |
| Elementos | `elementos.json` |
| Atajos | `personal/atajos.json` (y su `atajos.lua` generado) |
| Notas rápidas | `notas/<entorno>.md` |
| Sugerencias descartadas | `entornos.json` (por entorno) |

---

## 9. Comprobaciones

- Cada vía de §2.1 entra al modo editar, y cada vía de §2.5 sale.
- Agregar, quitar, ordenar y cambiar de tamaño un widget; Deshacer cada paso.
- Fijar, quitar (por menú y arrastrando fuera) y ordenar apps del muelle; el muelle lleno avisa.
- Agregar, editar, quitar y ordenar elementos; la carpeta no se borra salvo que se marque.
- El Centro de control se edita, restaura y guarda.
- Un atajo propio de cada tipo funciona al instante; uno que choca ofrece Reemplazar; Restaurar vuelve a fábrica.
- La bienvenida completa, y también saltando cada paso, deja un sistema usable.
- Una persona que nunca vio Aunori, con solo el recorrido, logra: crear un entorno, agregar un elemento, fijar una app y cambiar el paisaje, sin ayuda (prueba de intuición, `01` §2).
- Ningún texto concuerda mal en las cinco plantillas.

---

## 10. En resumen

- Arrastrar una app fuera del muelle la quita (con Deshacer).
- Atajos del elemento activo: `Super + Shift + E/D/I` y `Super + Ctrl + 1…3`.
