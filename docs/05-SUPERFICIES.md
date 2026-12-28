# 05 — Superficies

Cada pieza que se ve en pantalla, en una ficha: **qué es, cómo se abre, qué tiene, cómo se comporta y cómo se comprueba que está terminada**. Lo visual común está en `03`; los tiempos y la dirección, en `04`; la personalización de cada pieza, en `09`.

**Regla:** una superficie que no está aquí no existe en Aunori. Una nueva entra primero a este documento.

**Reglas comunes a todas:**
- Un panel a la vez: abrir uno cierra el anterior.
- Se cierran con Esc, clic fuera, abrir otro panel, enfocar otra ventana, cambiar de escritorio, grupo o entorno, o pulsar `Super` solo. Excepciones: diálogos de permiso, Confirmar pantallas y asistentes (solo con sus botones o Esc).
- Toda superficie funciona con teclado: Tab y flechas recorren, Intro activa, Esc cierra; el foco siempre se ve (`03` §8.1).
- Cada pantalla tiene sus propias barras, muelle e Inicio, que leen el estado de **esa** pantalla (`06`).
- Los textos de la interfaz no hablan de «tus» cosas ni del «usuario».

---

## 1. Mapa de la pantalla

```text
┌──────────────────────────────────────────────────────────────────────────┐
│ ⌂ Escuela ▾  ◖ALG 1 2 +◗ FIS Li    │ 09:41 ☀ 21°  ♪ ▮▮ │  ▤ ● ES  ◐ 🔔 ⏻ │  ← barra superior
├────┬─────────────────────────────────────────────────────────────────────┤
│ALG │                                                                     │
│FIS │                                                                     │
│QUI │              escritorio (ventanas) o Inicio                         │
│ +  │                                                                     │
│    │                                                                     │
│ ↑  │                                                                     │
│barra                                                                     │
│lateral          ┌──────────────────────────────────────────┐             │
│    │            │ 📁 Ok │ 🗂 🦊 💬 🎮  (+)                 │  ← muelle    │
└────┴────────────┴──────────────────────────────────────────┴─────────────┘
```

| Pieza | Medidas | Zona reservada |
|---|---|---|
| Barra superior | Cápsula flotante de 40 px de alto, a 6 px del borde superior y de los lados, radio 20 | 48 px |
| Barra lateral | Columna flotante de 56 px de ancho, a 8 px del borde izquierdo, entre la barra y el muelle; fichas de 44, separación 8 | 72 px, solo dentro de un grupo |
| Muelle | Cápsula flotante centrada de 64 px de alto, a 8 px del borde inferior; íconos de 44, separación 8 | 78 px |

---

## 2. Barra superior

**Qué es.** La única barra horizontal. Dice dónde se está (izquierda), qué pasa ahora (centro) y cómo está el equipo (derecha).

### 2.1 Izquierda: dónde estoy

- **Selector de entorno:** ícono y nombre del entorno de esa pantalla, con ▾. Clic: menú con los entornos, «Entorno nuevo…» y «Editar entornos…». La rueda sobre él cambia de entorno.
- **Grupos**, en orden: Inicio (ícono de casa), los elementos abiertos (por sigla, en su color) y Libre («Li»).
  - El grupo activo se expande en una cápsula `acento` con sus escritorios `1 2 3…` y un «+». Una **gota** marca el escritorio activo y se desliza al cambiar (`04` §4.2).
  - Los números siempre son seguidos: un escritorio vacío desaparece al salir de él y los demás se renumeran.
  - Clic en un grupo: va a él. Clic en un número: va a ese escritorio. «+»: escritorio nuevo al final.
- **Al dejar el puntero** sobre un grupo: su nombre y las miniaturas de sus escritorios (§2.4).

### 2.2 Centro: la isla

- **El orbe del asistente** (§20), antes de la hora, solo mientras trabaja.
- **Siempre:** la hora (cifras tabulares) y el clima: el ícono del cielo (sol o luna, sol con nube, nube, niebla, lluvia, nieve, tormenta) y la temperatura, separados de la hora por un punto. El mismo cielo y el mismo nombre en Inicio, Ajustes y el bloqueo (`Clima.qml`, `clima.py`). Sin ubicación, o si el último dato tiene más de 6 h, solo el sol o la luna. Clic en la hora: **Calendario** (§9).
- **Una cápsula viva**, solo la de mayor prioridad: Compartiendo pantalla > Grabando (con Detener) > Temporizador > Probando un tema. El temporizador sigue aunque la interfaz se reinicie (`comun/Cuenta.qml`, en la memoria de la sesión).
- **Cápsula de medios** (§3) cuando algo suena o está en pausa, venga de donde venga.
- **Desde la isla bajan**, solo en la pantalla donde estás, las píldoras breves de estado: micrófono, Bloq Mayús, cargador conectado o desconectado, dispositivo USB conectado, copiado, la cuenta atrás de una captura, «Hoy: Bosque», las de los escritorios («Todo limpio», «ALG → Acme A27V5») y por qué una tecla no hizo nada («No hay otra pantalla a la izquierda», «No hay ningún micrófono conectado»). Llegan por eventos, con un sonido suave si los sonidos están encendidos; con un juego enfrente se callan, y también al entrar a la sesión y alrededor del reposo, para no encadenar avisos de USB al despertar. Las que manda Hyprland van con la frase en español como clave y sus datos aparte, y el shell las traduce al idioma de Aunori.
- **Al conectar una memoria o un disco externo**, la isla ofrece «Abrir Fotos»: la monta y enseña lo que tiene (si está cifrada, pide su contraseña en una terminal). Nada se monta solo, y lo que ya estaba al entrar no se anuncia. En Ajustes › Almacenamiento están las que siguen sin abrir y el botón de expulsar, que suelta el disco entero.
- **Al copiar** un enlace, una fecha o una dirección, la isla ofrece durante 6 s la acción que toca: «Abrir archlinux.org», «Agendar: viernes 12 de marzo · 10:00» (abre el calendario en ese día con el formulario ya lleno) o «Ver en el mapa». Ignorarla no hace nada, y con el puntero encima espera. Lo reconoce el motor (`motor/aunori/copiado.py`) en los cinco idiomas, solo en textos cortos y sin guardar nada; lo que una app marca como contraseña ni se mira. Un enlace copiado desde el navegador no se ofrece: ya se está viendo. Con un juego enfrente tampoco. Se quita en Ajustes › Apariencia.
- **Modo del teclado:** mientras las flechas cambian el tamaño de una ventana (`Super + Shift + R`), la isla lo dice y con qué se termina.

### 2.3 Derecha: cómo está el equipo

En este orden:
1. **Privacidad:** una cápsula encendida en `acento`, con un punto, mientras una app graba con el micrófono, usa la cámara o comparte la pantalla: un ícono por cada cosa. Tranquila y sin color si el micrófono está silenciado o si el asistente solo espera su nombre (`13` §10.5). Sin nada que decir, no está. Clic: el panel **Micrófono** (§4), con quién lo usa. Clic medio: silenciar o encender.
   - Lo que pasa por PipeWire se sabe por sus eventos. La cámara que una app abre por su cuenta (`/dev/video*`: Chrome, Zoom, OBS…) la vigila `aunori-sesion` (`motor/aunori/camara.py`): el núcleo avisa de cada apertura y solo entonces se mira de quién es.
2. **Bandeja** de apps (StatusNotifierItem). Clic la activa; clic derecho abre su menú, dibujado por Aunori como los demás: casillas marcadas, opciones atenuadas y submenús (con «Atrás»). Las que no caben, y las que se declaran en reposo, van tras un **«Más»** con su ícono y su nombre.
3. **Distribución del teclado** («US»), solo si hay varias y la puesta no es la principal. Clic: la siguiente. Al cambiarla (`Alt + Shift`), una píldora dice cuál quedó.
4. **Rendimiento:** el ícono del perfil de energía (hoja Ahorro de batería, pulso Normal, rayo Máximo rendimiento, mando Juego) y, cada dato con su etiqueta: CPU (con un decimal por debajo de 10 %), RAM, temperatura de la CPU y, con la batería descargándose, lo que gasta en vatios (por ejemplo «CPU 1,8% RAM 20% 68°C»). Se tiñe de `aviso` con la CPU a 90 °C o más, o al 90 % o más. Se mide cada 5 s con un solo `sh` que lee con `read` (sin abrir otros programas). Clic: panel de **Rendimiento**: el perfil (y «Volver a automático» si se eligió a mano); una tarjeta del procesador con su uso grande, frecuencia media y temperatura, la gráfica del último minuto (los últimos 40 datos, línea de luz `acento2 → acento` sobre un área que se desvanece) y una barrita por núcleo; luego memoria (con la de intercambio si pasa de 100 MB), gráfica integrada, gráfica dedicada (o «En reposo», sin despertarla), disco de la raíz y batería con su consumo y lo que le queda a ese ritmo, en barras de datos; la red ahora (↓ y ↑); los cinco programas que más usan la CPU y, abajo, cuánto lleva encendido el equipo. Con el panel abierto se mide cada 2 s.
5. **Cápsula de estado:** Wi-Fi (en `aviso` si está conectado pero sin internet, o si la red pide iniciar sesión), Bluetooth (atenuado si está apagado, con un punto si hay algo conectado), volumen y batería, con porcentajes. Clic: Centro de control (§4). Rueda: volumen. Clic medio: silenciar.
6. **Atajos** (ícono de teclado en degradado): panel de Atajos (`09`).
7. **Campana** con el número de no leídos: centro de avisos (§5).
8. **Apagado:** menú de apagado (§13).

Rendimiento, atajos, portapapeles y apagado se pueden ocultar (`09`).

### 2.4 Banners de la barra

Estas zonas, al dejar el puntero 280 ms (`hover_abrir`), despliegan bajo ellas un banner interactivo (familia «Banners de la barra», `04` §5.1). Se queda mientras el puntero esté encima y hasta 450 ms después de salir (`hover_cerrar`); con un clic dentro, se queda abierto. No le quita el teclado a la ventana. **Nunca aparece si la ventana activa está en pantalla completa**, ni con un menú abierto.

| Zona | Qué muestra el banner |
|---|---|
| Entorno | El selector de entornos (§15) |
| Grupos | Su nombre, cuántas ventanas tiene y sus escritorios en miniatura, en vivo; un clic en uno va a él. Así un grupo reducido a un punto también dice cuál es |
| Hora | El calendario, con la agenda de hoy (§9) |
| Cápsula de estado | En palabras: la red, su señal y si hay internet; lo conectado por Bluetooth con su pila; por dónde suena; la batería con lo que le queda y el perfil de energía con su motivo |

Lo que suena (§3), la cápsula viva y la campana se abren con un clic: de paso hacia sus botones no debe salir nada.

### 2.5 Criterios de aceptación

- **Nada se encima ni se sale**, a cualquier ancho y con lo que haya abierto. La isla va siempre en el centro exacto; `CuerpoBarra.qml` prueba cada tamaño de la isla con el detalle que le deja a cada lado y se queda con la combinación que pierde menos. Los niveles, en orden, están en `Medidas.qml`:
  - izquierda: los íconos de las apps (todos, solo el grupo activo, solo su escritorio), la sigla a dos letras, el nombre del entorno, los grupos inactivos a un punto de su color y, al final, lo que no cabe tras un **«+N»** que los nombra. El grupo activo siempre se ve; si tiene más escritorios de los que caben, los de alrededor del actual;
  - derecha: Rendimiento a solo la CPU, los porcentajes, la bandeja, y los botones de portapapeles, atajos y apagado, todos en **«Más»**: nada se pierde, ni tampoco su atajo;
  - isla: el título de lo que suena, sus controles, el clima y la carátula. La hora, nunca.
  - Las medidas se calculan con la letra y los datos, no con lo dibujado: así la barra no vuelve a repartir por su propio resultado. Lo comprueba `pruebas/f06-barras/barra.sh` en 999 casos (nueve anchos de 720 a 2560 px, 0 a 12 grupos, 1 a 9 escritorios, con y sin música y bandeja, y la letra al 140 %).
- La gota se desliza al escritorio correcto con tecla, gesto y clic, en el sentido del mapa.
- Los números siempre son seguidos después de cerrar un escritorio intermedio.
- Con dos pantallas, cada barra muestra el entorno, grupos y escritorios de la suya; cambiar en una no cambia la otra.
- Hora y clima correctos; el clima sin red muestra el último dato con su hora.
- Los porcentajes de la cápsula de estado cambian en menos de 200 ms tras cambiar volumen o enchufar el cargador (por eventos, no por consultas).
- Los banners no aparecen con una ventana en pantalla completa.
- La barra completa se recorre con teclado (`Super + B`, §19).
- Ningún color escrito a mano; los cinco estados de la cápsula viva se ven bien en los cinco paisajes.

---

## 3. Medios: cápsula y banner

**Qué es.** El control de lo que suena, siempre en el mismo lugar, venga del entorno, escritorio o pantalla que venga (MPRIS).

- **Cápsula** en la isla: carátula de 16 × 16, título que se desplaza si no cabe (una sola pasada al aparecer, nunca en bucle), reproducir/pausar y siguiente.
- **Banner de medios** (al dejar el puntero, o con clic en la carátula):
  - carátula grande (160 × 160, radio 16) con un reflejo de su color dominante detrás;
  - título, artista y álbum;
  - barra de progreso que se puede arrastrar, con tiempo transcurrido y total;
  - anterior, reproducir/pausar, siguiente; aleatorio y repetir si el reproductor los ofrece;
  - volumen de esa app;
  - **selector de reproductores** si hay más de uno (Spotify, Zen, mpv…), en chips;
  - **«Ir a la ventana»**: salta al escritorio y la ventana de origen, aunque esté en otro entorno (fundido, `04` §4.1).
- **Teclas:** `Super + F12` y las de medios del teclado controlan el reproductor activo (el último que sonó).

**Criterios:**
- Con Spotify y un video de Zen a la vez, el selector cambia entre los dos y la cápsula sigue al que suena.
- Desde otro entorno, «Ir a la ventana» llega a la ventana correcta.
- La barra de progreso avanza sin consultas periódicas al reproductor (posición calculada desde la última señal).
- Sin nada reproduciéndose, la cápsula no está y la isla no deja hueco.

---

## 4. Centro de control

**Se abre** con `Super + T` o clic en la cápsula de estado; nace de la esquina derecha. Ancho 380 px.

- **Mosaicos** (cuadrícula de 2 columnas): Wi-Fi, Bluetooth, No molestar, Luz nocturna, Modo avión, VPN, Micrófono, Perfil de energía, No dormir, Modo lite (`03` §6.6; dice si está encendido por la batería o por Ahorro de batería). El de Perfil de energía dice el nombre completo del perfil. El círculo del ícono enciende o apaga; el resto del mosaico abre su **detalle** dentro del mismo panel (lista de redes, dispositivos…), con la transición de `04` §5.3 y una flecha para volver.
- **Deslizadores** de volumen y brillo (`03` §8.5), con arrastre en vivo. El ícono del volumen lo silencia. A su derecha, un botón: el del volumen abre el detalle **Sonido** (por dónde suena, con el nombre que le daría una persona y sin las salidas donde no hay nada conectado, y el volumen de cada app); el del brillo, los modos de pantalla (§14).
- **El brillo es el de la pantalla que se usa:** el deslizador cambia la pantalla donde se abrió el Centro de control, y las teclas, la que tiene el foco. La de la laptop lo hace por el núcleo; un monitor, por su cable (DDC/CI, con `ddcutil`), si obedece: se comprueba una vez por monitor, moviéndolo 1 % y regresándolo. Como también se cambia con sus botones, se vuelve a leer al abrir el Centro de control, si pasó más de un minuto. Estando en uno que no se deja, cambia el de la laptop. Ajustes › Pantallas tiene un deslizador por pantalla y, del monitor que contesta sin obedecer, dice qué revisar en su menú.
- **Micrófono** (mosaico, y panel propio desde la barra): interruptor, un medidor en vivo para ver si te oye (en decibeles, desde el ruido de fondo; no en un micrófono Bluetooth, porque abrirlo bajaría la calidad de lo que suena), su volumen, con cuál escuchar si hay varios, y qué apps usan ahora el micrófono, la cámara o la pantalla: un clic va a su ventana. El mosaico dice quién lo usa, o «Nadie lo usa».
- **Perfil de energía:** control segmentado Ahorro · Normal · Máximo · Automático (nombres cortos, para que quepan; el completo va en el motivo), con el **motivo** del perfil activo debajo («Juego: lo pidió Steam») (`08`).
- **Medios:** tarjeta compacta del reproductor activo.
- **Pie:** lápiz (editar mosaicos, `09`) y engrane (Ajustes).

**Criterios:**
- Cada mosaico cambia su estado en el sistema y el ícono lo refleja al confirmarse, no antes.
- Un mosaico que el equipo no soporta dice «No disponible» con el motivo.
- **Bluetooth** (el detalle del mosaico, el panel `bluetooth` y Ajustes › Bluetooth: la misma lista):
  - Arriba **tus aparatos** (los conectados primero) y abajo lo que hay **cerca**, el más próximo primero, cada uno con el ícono de lo que es. Busca sola mientras está a la vista, menos al vincular. Los que no dicen su nombre van aparte. Con el puntero encima nada se mueve: lo nuevo entra al final.
  - BlueZ no vincula sin un «agente» que conteste, así que Aunori tiene el suyo (`aunori bt agente`), que vive mientras el shell y el Bluetooth están encendidos. Vincula, marca de confianza **solo si salió bien** y conecta.
  - **Lo que un aparato pregunta** sale en una tarjeta sobre la lista: comparar un número (teléfonos), escribir en él un código, con las teclas que ya llegaron (teclados), escribir aquí el suyo (los viejos) o dar permiso. Si la lista no está a la vista, sale como aviso con botones.
  - **Si falla, su fila dice por qué y qué hacer:** no responde, no aceptó, el código no coincidió, ya no reconoce este equipo…
  - **Nada entra sin que se pida:** el equipo solo es vinculable mientras se vincula algo o con «Dejar que otros lo vean» (Ajustes; se quita solo en 3 minutos), y lo que empieza otro siempre se pregunta.
  - `aunori bt emparejar` (terminal y asistente) pasa por el mismo agente. Sin shell se hace directo, y solo sirve con lo que no pide código.
- **Redes Wi-Fi** (`RedesWifi.qml`, la misma lista aquí, en Ajustes › Red y en la bienvenida): lo que pide la red se escribe en una tarjeta encima de la lista (`TarjetaWifi.qml`), y la lista sigue ahí, quieta. Las de una escuela o empresa (802.1X, como eduroam) piden usuario y contraseña; en «Más opciones», el dominio del servidor (así se comprueba su certificado antes de dar la contraseña) y el método. «Otra red…» es para una que no se ve. Si no entra, la tarjeta dice por qué y conserva lo escrito; una red que no conectó no se guarda (`motor/aunori/wifi.py`).
- Apagar el Wi-Fi o el Bluetooth desde aquí en las pruebas siempre lleva temporizador de vuelta (`11`).

---

## 5. Avisos y centro de avisos

**Aunori es el servidor de notificaciones** del sistema; no hay `mako` ni `dunst`.

- **Banners** arriba a la derecha, bajo la barra, de 360 px de ancho, apilados (máximo 3; los demás esperan).
  - Se van solos a los 5 s, cada uno a los suyos aunque lleguen o se vayan otros; los críticos se quedan. Con el puntero sobre cualquiera, se detiene el reloj de todos.
  - Gestos: deslizar a la derecha descarta (con partículas), hacia arriba guarda sin descartar (`04` §7.5).
  - Un aviso que se vuelve a dibujar (cambió la pantalla, o llegó repetido) no repite su entrada.
  - Llevan ícono de la app, título, texto (3 líneas como máximo) y hasta 3 botones.
- **Urgencia:** baja (sin sonido), normal (campanita), crítica (se queda y suena aun con No molestar).
- **Una app que insiste no satura la pantalla ni la memoria:**
  - el mismo aviso (misma app, título y texto) es una sola tarjeta con «×N», arriba con la hora nueva; tiene banner y sonido hasta la 10.ª vez (también los críticos), después solo crece el contador;
  - más de 10 avisos de una app en un minuto: el resto va al centro, sin banner ni sonido (los críticos distintos pasan siempre);
  - esperan 10 banners como máximo; los que sobran quedan solo en el centro;
  - suena una vez por segundo como máximo;
  - el centro guarda los 200 más nuevos, y el aviso que ya no está en ninguna parte (banner ido, fuera de esos 200) se suelta de la memoria.
- **Centro de avisos** (`Super + N` o la campana), desde la esquina derecha:
  - agrupados por app, con los más recientes arriba;
  - el que se va solo de la esquina, o se descarta ahí, se queda aquí hasta que se borre;
  - los avisos con botones se guardan 7 días y sus botones siguen funcionando;
  - los efímeros («Color copiado») no se guardan;
  - arriba, No molestar con «hasta…» (1 h, hasta mañana, hasta que lo apague);
  - «Borrar todo», con Deshacer.
- **No molestar** se activa a mano, por horario, por entorno, «hasta HH:MM» y solo al compartir pantalla.
- **Avisos propios de Aunori** siempre con una acción: Deshacer, Abrir Ajustes o Reintentar.
- ** Gmail:** los avisos de correo importante (`12`) llegan como avisos normales de la app «Correo», con «Abrir» (solo metadatos: Aunori nunca lee el correo).
- **Recordatorios** (`motor/aunori/recordatorios.py`, los revisa `aunori-sesion` cada minuto):
  - **Eventos** con hora: a los minutos de sus propios recordatorios de Google Calendar. Si usa los de siempre, valen los de su calendario. Los eventos sin Google usan Ajustes › Notificaciones (30 min por omisión).
  - **Clases** de los horarios: unos minutos antes (10 por omisión).
  - **Entregas** (pendientes con fecha) y eventos propios de todo el día: ese día, a una hora (8:00 por omisión). Los de todo el día de calendarios ajenos, como los festivos, no avisan, salvo que traigan recordatorios propios.
  - **Cómo se ve:** cada recordatorio lleva el **color de su elemento**: un velo que entra por la izquierda sobre el vidrio, el filo del banner y la ficha del elemento con su sigla. En la esquina de la ficha va una **insignia del color e ícono de su entorno**, así que se sabe de dónde es sin leerlo. Sin elemento: vidrio solo y una ficha de calendario.
  - **«Abrir»** lleva al elemento (`aunori grupo ir`).
  - Nunca avisa dos veces lo mismo (`~/.local/state/aunori/recordatorios.json`). Tras suspender, solo avisa lo que aún no empieza, y de varios recordatorios vencidos de lo mismo, uno.
  - `aunori recordatorios proximos` lista lo de las próximas 24 h.

**Criterios:**
- `notify-send` con las tres urgencias, con y sin No molestar.
- Un recordatorio de una materia y otro de un proyecto se distinguen por color sin leerlos. Con la escala de pantalla en 2.0 y el texto grande, la sigla cabe en su ficha.
- Un aviso con botones de una app ya cerrada sigue funcionando desde el centro.
- Cinco avisos a la vez: se ven 3 y los otros entran conforme se van.
- El número de la campana cuenta los llegados desde la última vez que se abrió.

---

## 6. Barra lateral

**Qué es.** Los elementos (materias, proyectos, colecciones) del entorno de esa pantalla. Solo aparece **dentro de un grupo**; en Inicio y en Libre se aparta (`04` §4.2).

- **Ficha** de 44 px por elemento (`03` §9.4), con:
  - un globo con sus pendientes de aquí a siete días, vencidos o sin fecha (de `tareas.json`, que se concilia con Google Tasks, `12`); con el color de acento si uno es para hoy o ya se pasó;
  - un punto si su grupo está abierto;
  - en clase, una línea abajo que se llena con ella.
- **Puntero encima:** la columna se despliega con los nombres y, debajo de cada uno, lo que tiene cerca: «Hoy a las 10:00 · 2 pendientes», «En clase hasta las 13:54», «12 juegos».
- **Clic:** va a su grupo (lo abre si está cerrado). Si ya es el grupo activo, abre su tarjeta (§7).
- **Clic derecho:** ir o abrir, ver su tarjeta, abrir su carpeta, escritorio nuevo (si es el activo), cerrar, «Editar…», «Editar la barra lateral…» (ahí se ordenan), «Quitar del entorno…».
- **Al final, siempre, el (+)** «Agregar materia» (o proyecto, o colección, según la plantilla). Sin elementos, su etiqueta queda fija.
- **Si no caben**, se desplazan con la rueda: siempre asoma media ficha y ese borde se desvanece, para que se note que hay más, y la activa (o la marcada con el teclado) queda a la vista.

**Criterios:**
- Entra y sale por la izquierda según el mapa; entre dos grupos no se mueve.
- El globo coincide con los pendientes de la semana, también los creados en el teléfono tras sincronizar.
- Con 15 elementos se puede llegar a todos con la rueda y el teclado.

---

## 7. Tarjeta del elemento

**Se abre** desde la ficha (clic si ya es el grupo activo, o «Ver tarjeta»). Crece desde la ficha.

- **Cabecera:** cara de 64 px, nombre, horario y próxima clase o fecha clave; botones «Trabajar» y cerrar.
- **Secciones:**
  - **Pendientes:** sus entregas y tareas (`tareas.json`, la misma lista que ve el teléfono en Google Tasks), por fecha; se marcan aquí y se agregan con «+ Pendiente».
  - **Calificación** (anillo), solo en la plantilla Escuela.
  - **Archivos:** recientes de su carpeta; con Drive conectado, un punto indica que la carpeta está sincronizada (`12`).
  - **Notas:** las primeras líneas de su `CONTEXTO <nombre>.md` (`13` §8), con «Editar».
- «Trabajar» cierra la tarjeta y abre la carpeta del elemento en su grupo.

**Criterios:**
- Una tarea marcada aquí aparece marcada en el teléfono tras sincronizar, y al revés.
- La tarjeta vuelve a la ficha al cerrarse.

---

## 8. Muelle

**Qué es.** Las apps del entorno de esa pantalla, más las del elemento en el que se está.

- **Tramo del elemento** (solo dentro de un grupo, a la izquierda, separado por una línea): su carpeta y sus apps propias.
- **Tramo del entorno:** las apps fijas del entorno, solo las instaladas. En Juegos, además, sus tiendas y todos sus juegos.
- **Lupa** hasta 138 % (radio de influencia 140 px, 160 ms).
- **Indicador** bajo cada app con ventanas: un punto por ventana, hasta 3.
- **Clic:** abre la app aquí o enfoca su ventana en este escritorio. **Clic medio:** otra ventana. **Clic derecho:** ventana nueva aquí, mandarla a Libre o regresarla, quitar del muelle, «Todas las apps», «Editar el muelle…».
- **Puntero encima** (con ventanas abiertas): la vista previa de sus ventanas en vivo, las usadas hace menos primero, con su título y dónde está cada una. Clic: ir a ella, aunque esté en otro entorno; × o clic medio: cerrarla.
- **Si no caben**, los íconos se encogen hasta 30 px; si ni así, los últimos van en un «+N» con su menú. Nada se sale de la pantalla (`pruebas/f06-barras/muelle.sh`).
- **Al final, el (+)** «Fijar una app en el muelle». Con el muelle vacío, la etiqueta «Fija aquí las apps» queda fija.
- No lleva «Todas las apps» (está en el teclado).

**Criterios:**
- Una app ya abierta en este escritorio se enfoca en lugar de abrir otra.
- Desde Inicio, la app se abre en Libre y la vista la sigue.
- Una app desinstalada desaparece del muelle sin dejar hueco.

---

## 9. Calendario

**Se abre** con clic en la hora; nace del centro de la barra. Ancho 420 px.

- **Vistas:** Mes (las semanas que toca, de 4 a 6) y Semana (7 filas con franjas horarias), con ‹ ›, «Hoy» y un segmentado Mes · Semana.
- **Días** con puntos de color: clases, entregas, eventos y tareas (cada uno con el color de su elemento o de su calendario de Google).
- **Agenda del día elegido**, abajo: lo de ese día en orden; las entregas y tareas se marcan aquí; un toque en un evento lo abre para cambiarlo y uno en una clase abre el horario (§12); borrar lleva Deshacer. Lo que dura varios días sale en cada uno. Lo de un calendario de solo lectura dice de cuál es y no se toca.
- **«+ Evento»**, o el que se tocó: en el lugar de la lista, con el título, las horas y el elemento (opcional). El día es el elegido: tocar otro lo mueve («Mover aquí»). Las horas se escriben como sea («8», «8:30 pm», «1830»). Si termina antes de empezar, termina al día siguiente, y lo dice. Con Google conectado, llega al teléfono (`12`).
- **Detalles de temporada:** en la cabecera del mes, un pequeño adorno de la estación (hojas en otoño, gotas en temporada de lluvias, flores en primavera, estrellas en diciembre), dibujado en los colores del paisaje. Estático.
- **Estado de sincronización** al pie: «Sincronizado hace 3 min» o «Sin conexión: se enviará al volver», con «Sincronizar ahora».

**Criterios:**
- Un evento creado en el teléfono aparece en menos de 1 min con la red disponible (o al pulsar Sincronizar).
- Un evento creado sin red se ve al momento y llega a Google al volver la red.
- Mes ↔ Semana cambia de alto con la animación de `04` §5.3.

---

## 10. Inicio

**Qué es.** La portada de cada entorno, en cada pantalla. **Nunca tiene ventanas**: lo que se abre desde aquí va a Libre.

- **Fondo dinámico** a la vista (§18). Sin reloj grande: la hora la da la isla.
- **Saludo** según la hora con el nombre de la persona y una línea: fecha · clima (y a qué hora es probable que llueva) · lo próximo de hoy: el evento o la clase que sigue o, si no hay, cuántos pendientes vencen hoy.
- **Widgets** de la plantilla, editables y acomodados sin huecos (`09` §2.4): próxima clase, pendientes, proyectos, agenda, mes, archivos recientes, sonando, concentración, clima, notas rápidas…
- **Entrada en cascada** al llegar (`04` §5.2).
- **«Editar Inicio»** abajo a la derecha, `Super + E`, clic derecho o pulsación larga en una zona vacía.
- **Sin widgets:** tarjeta «Este es Inicio de <entorno>», que explica cada lugar y ofrece el recorrido (`09`).
- **Escritorio vacío** (no Inicio): una tarjeta discreta «Escritorio 2 de Álgebra» al centro, para no confundirlo.

**Criterios:**
- Ninguna ventana se queda nunca en Inicio, de ninguna forma.
- Con dos pantallas, cada Inicio es el del entorno de su pantalla.
- Inicio completo aparece en menos de 1.3 s tras entrar.

---

## 11. Rendimiento

Panel que abre la cápsula de rendimiento de la barra (§2.3), en la familia «barra», de 380 px:
- **Cabecera:** ícono de pulso, «Rendimiento» y el motivo del perfil («Máximo rendimiento: lo elegiste tú»).
- **Perfil:** segmentado Ahorro · Normal · Máximo (nombres cortos; y Juego, solo a la vista, cuando lo pone el árbitro); «Volver a automático» si se eligió a mano.
- **Uso:** procesador con temperatura, memoria, gráfica integrada, gráfica dedicada (o «En reposo», sin despertarla) y batería con su consumo, en barras de datos (03 §8.6) que pasan a `aviso` cerca del límite.
- **Lo que más usa ahora:** los cuatro programas con más CPU en ese momento (el shell se llama «Shell de Aunori»).
- **Pie:** engrane a Ajustes › Energía.
- Mide cada 2 s mientras está abierto; cerrado, solo lo de la cápsula, cada 5 s.

---

## 12. Ventanas centradas

| Superficie | Se abre con | Qué tiene | Criterios |
|---|---|---|---|
| **Todas las apps** | `Super` (toque corto) | Cuadrícula de íconos con búsqueda de foco inmediato; sin escribir, por grupos (Recientes, Todas, Internet…, Ctrl + ←/→); las flechas recorren, Intro abre; clic derecho o Ctrl + Intro: fijar en el muelle. Al escribir el nombre de una app que no está, al final sale **«Instalar <app>»** (con un «+»; las conocidas de `plantillas/programas.json` o un paquete que se llame justo así), y en una que sí está, clic derecho › **«Quitar del equipo…»**; las dos abren la terminal de `13` §5.11. El ícono de una app instalada con la sesión abierta sale al momento (`comun/IconosApps.qml`: Qt lee los del sistema una vez, y lo que falte se busca en el disco) | Escribir 3 letras e Intro abre la primera coincidencia en menos de 100 ms |
| **Portapapeles** | `Super + V` o su botón en la barra | Panel de la barra: historial con búsqueda; cada cosa es una tarjeta con filo de luz y su clase arriba (un enlace con su sitio, un color con su muestra, una imagen con su miniatura, cuántos renglones); llegan en cascada al abrir y la marcada lleva una barrita de luz; al copiar, la tarjeta se enciende y el panel se cierra; × o Supr borra uno; vaciar con confirmación | Nunca guarda lo marcado como contraseña |
| **Pantallas** | `Super + P` | Solo laptop · Duplicar · Extender · Solo externa (en una PC de escritorio: Solo la principal · … · Solo la otra). El dibujo pone la otra del lado en que está. Lo que ahora no se puede sale apagado y dice por qué: falta otra pantalla, o la laptop está cerrada | Cada cambio pasa por Confirmar pantallas (§14) |
| **Horario** | «Horario…» en un elemento o en su tarjeta, «Poner horario» en Próxima clase, o un toque en una clase del calendario | La semana en una rejilla, de 7 a 17 h o hasta donde lleguen las clases, cada una con el color de su elemento. Se arrastra sobre un día para poner una; un toque en una la abre abajo: de quién es, qué días y a qué horas. Las que van a la misma hora varios días se cambian juntas. Las que se enciman se ven una al lado de otra, y se dice | Una clase se pone con un arrastre y un clic; la ventana no cambia de tamaño al tocar una |
| **Ajustes** | `Super + I` | §16 | — |

- **Lo que no cabe se desplaza** (`Hoja.qml`, en paneles, formularios y tarjetas): el borde donde hay más se desvanece, lo que toma el foco queda a la vista y la luz de los botones de la orilla sale entera.

---

## 13. Menú de apagado

**Se abre** con `Super + Esc` o el botón de la barra; `Super + Shift + Q` lo abre con «Cerrar sesión» marcado (Intro sale). Velo desenfocado a pantalla completa.

- Seis botones circulares de 82 px en vidrio, con ícono de 30 px: Bloquear, Suspender, Hibernar, Cerrar sesión, Reiniciar, Apagar. Al abrir no hay ninguno marcado; la primera flecha marca Hibernar (Suspender si no se puede).
- El elegido sube 5 px, crece a 1.06 con un rebote medido, se tiñe de su tono al 0.34 y lleva aura. ←/→ eligen, Intro ejecuta, Esc cancela. Al elegir apagar, reiniciar o cerrar sesión, la orden sale en cuanto los demás botones se recogen (`desvanecer`), sin esperas de más.
- Debajo del elegido, una línea que explica qué hará («Guarda todo y apaga del todo; vuelve como estaba»).
- **«Volver a abrir las ventanas al volver a entrar»:** una casilla debajo de los botones (encendida de fábrica; la tecla `R` la cambia). Con Cerrar sesión, Reiniciar o Apagar, Aunori anota qué apps había y en qué grupo y escritorio vivían antes de pedirles cerrarse (`~/.local/state/aunori/sesion-guardada.json`; nunca diálogos, portales ni juegos). Al volver, «¿Qué haremos hoy?» ofrece la tarjeta **Retomar sesión** (§19), o la sesión vuelve sola si esa pantalla está apagada. La sesión guardada se reemplaza en la siguiente salida.
- **«Entrar a la sesión de respaldo»** (`02` §5.1): una píldora discreta bajo la casilla, que también se alcanza con ↓. Cierra las apps con cuidado, como Cerrar sesión, y abre la sesión de respaldo en el acto, **una sola vez** y sin volver a pedir la contraseña; al salir de ella con «Volver a Aunori» se está otra vez aquí. Solo aparece si la sesión se abrió como «Aunori».
- **Animación de salida** de `04` §6.6.

**Criterios:**
- Cada uno de los seis hace lo que dice (las pruebas de reposo de `08`).
- Apagar con una app que pide guardar no fuerza el cierre.

---

## 14. Diálogos del sistema

- **Permisos (polkit):** agente propio, en el idioma de Aunori. Dice qué app lo pide y para qué. La contraseña va directo a polkit; Aunori no la guarda. Avisa Bloq Mayús y, al tercer error, lo dice. Solo se cierra con sus botones o Esc.
- **Confirmar pantallas:** «¿Conservar esta configuración?» con cuenta atrás de 15 s visible, Conservar y Revertir. El temporizador corre en `systemd --user`: revierte aunque el shell falle.

---

## 15. Navegación

| Superficie | Se abre con | Qué tiene |
|---|---|---|
| **Vista de grupos** | `Super + Tab`, 3 dedos arriba | Los grupos de esa pantalla con miniaturas en vivo de sus escritorios; con Super sostenido, Tab avanza y Shift+Tab retrocede; al soltar Super, Intro o clic, se entra; × cierra un grupo. Cada ventana lleva el ícono de su app. Con más grupos de los que caben, la rueda los recorre y el marcado queda a la vista |
| **Selector de entornos** | `Super + Ctrl + ↑/↓` sostenido | Lista vertical de entornos con su ícono y color; al soltar Super se entra (fundido) |
| **Cambiador de ventanas** | `Alt + Tab` | Primero las ventanas del grupo actual; al soltar Alt se entra; clic derecho, acciones de ventana |
| **Captura** | `Super + Impr Pant` | Barra: zona, ventana y pantalla en grande; grabar, texto o QR y color al lado; esperar (ya, 3 o 10 s), «Editar al terminar» (Satty) y «Micrófono al grabar». Se graba con la GPU a 60 fps y con el sonido del sistema (`gpu-screen-recorder`, que sin codificador en la gráfica usa el procesador; si no puede, `wf-recorder`). La zona se elige con los colores del paisaje. Al capturar: vista previa abajo a la derecha con Editar, Abrir, Carpeta y Borrar; se va sola a los 7 s. Mientras graba, cápsula en la isla con el tiempo y Detener: sigue al proceso que graba, así que se quita si se cae y vuelve si la interfaz se reinicia. Al terminar, la misma vista previa con el primer cuadro, lo que dura y lo que pesa, y Copiar en vez de Editar; si se cortó, lo dice y conserva lo que alcanzó a guardar |

Las teclas de la vista de grupos y del selector las maneja Hyprland (submapa); las superficies no toman el teclado.

---

## 16. Ajustes

**Se abre** con `Super + I`, desde el engrane del Centro de control o con `qs -c aunori ipc call shell ajustes <página>`. Es una **ventana normal**: se abre en el escritorio actual, Hyprland la acomoda junto a lo que haya y se mueve de escritorio o se pone a flotar como cualquier app. Pedirla otra vez la trae al frente. En una ventana angosta, la lista de páginas se angosta y las filas largas bajan de línea; por debajo de 480 px la lista se queda en sus íconos. Si el escritorio está tan lleno que no le dejaría sitio (menos de 520 × 400), sale flotando al centro en vez de apretarse en una franja (`E.ajustes_con_sitio`, `11-flotantes.lua`). Al volver a ella tras más de 2 s en otra cosa, relee el estado: lo que se instaló o cambió fuera ya se ve.

- La página abierta siempre se ve en la lista, los bordes por donde sigue algo se desvanecen y la barra de desplazamiento se puede arrastrar.
- **Lateral** con buscador arriba y las páginas: Red · Bluetooth · Sonido · Pantallas · Energía · Teclado y atajos · Ratón y touchpad · Impresoras · Almacenamiento · Entornos · Notificaciones · Apariencia · **Cuentas** · **Asistente** (§20) · Apps · Privacidad y seguridad · Fecha e idioma · Accesibilidad · **Respaldo** · Sistema.
- **Una página está completa** cuando:
  1. cubre lo necesario sin abrir una terminal;
  2. cada control tiene su acción del motor y su nivel (`07`);
  3. cada error se explica en la misma línea, con lo que hay que hacer;
  4. lo que puede dejar la pantalla inservible se aplica con cuenta atrás de 15 s;
  5. el buscador encuentra cada fila (también por sinónimos), y pone primero la página que se llama así, luego las filas que empiezan con lo escrito y al final las que solo coinciden por sus sinónimos;
  6. lo que el equipo no soporta dice «No disponible» con el motivo;
  7. si solo falta algo que se puede instalar o encender, la fila trae el botón que lo hace: nadie tiene que copiar una orden. «Instalar…» pone el módulo (`modulo`, `10` §6) o el programa (`preparar`: impresoras, cortafuegos, respaldo, Drive y el núcleo de Easy Anti-Cheat) en una terminal que dice qué corre y cómo terminó; «Encender» arranca el servicio que se detuvo (`detenido`).
- **Respaldo** (`08` §9): encenderlo, qué, dónde, cuándo, su clave, cómo va la copia y recuperar. Lo que se despliega bajo el borde (las copias, una guía) sube solo a la vista.
- **Sistema:** además del equipo y el historial, tiene «Actualizar el sistema», «Actualizar Aunori» (con la versión puesta), **Programas por uso** (`10` §7.1: cuáles están, y agregar otro) y **Módulos**: los que sirven en este equipo, con lo que da cada uno y si están (`10` §6 y §8). Con el módulo `niri`, el grupo **Sesión de respaldo** (`02` §5.1): qué es, con «Entrar ahora» (una sola vez), y **«Al encender, entrar a»** Aunori o la sesión de respaldo; con entrada directa se abre esa, y sin ella viene elegida en la pantalla de entrada.
- **Asistente** (`13` §13.1): arriba, siempre, de qué IA depende Nori y qué le llega. Sin su módulo solo se ve además cómo instalarlo. Con él, arriba está «Usar el asistente» y al final «Quitar del equipo…», con lo que libera. Apagado, la página se queda en esas dos filas y el buscador no ofrece las demás; si el servicio se detuvo solo, dice cómo encenderlo.
- **Teclado y atajos:** si hay un teclado RGB compatible, la fila **Luz del teclado** cambia su brillo (0 la apaga); el color lo da el tema. Sin el permiso del módulo `teclado-rgb`, la fila lo instala.
- **Fecha e idioma:** reloj de 12 o 24 horas (también en agenda, avisos y horarios), en qué día empieza la semana y temperatura en °C o °F; selector en vivo de los cinco idiomas (`English`, `Español`, `Português`, `Italiano`, `Русский`) mediante `aunori ajustes idioma <código>`, con botón **Cerrar sesión ahora** para aplicar `LANG`/`LANGUAGE` a las apps en la siguiente sesión (nunca cierra la sesión sola). Al día se mantienen español e inglés; los otros tres están en pausa y lo que les falte sale en inglés.
- El contenido de cada página se detalla en `07` (acciones), `08` (sistema), `09` (apariencia y atajos) y `12` (cuentas).

**Criterios:** las siete condiciones, página por página (`11`).

---

## 17. Pantalla de entrada y bloqueo

- **Entrada (SDDM):** `04` §6.2. Tarjeta de vidrio, selector de sesión Aunori / Sesión de respaldo, tema generado desde la paleta y su propio respaldo si Hyprland no abre.
- **Bloqueo:** `04` §6.3; cómo está hecho, `08` §5.6.
- **Estilos del bloqueo**, a elegir en Apariencia con la miniatura de cada uno (la pantalla de verdad, con el fondo y la hora de ahora, quieta):
  1. **Clásico:** el reloj arriba y la tarjeta al centro.
  2. **Espacial:** el reloj amplio (×1.3) y aireado, y la tarjeta abajo, compacta y sin retrato.
  3. **Mínimo:** solo la hora y la fecha, abajo a la izquierda. La tarjeta, la agenda, la música y los botones aparecen al mover el puntero o escribir, y se guardan al rato de no tocar nada.

**Criterios:**
- Los colores de SDDM, del bloqueo y de Plymouth son los del paisaje del día, y sus textos siguen el idioma elegido (en SDDM y Plymouth, con `theme.conf.user` y `aunori.script`, que ponen el instalador y `aunori-raiz entrada-idioma`).
- Bloq Mayús se avisa en las tres.
- Con varios fallos seguidos, la entrada y el bloqueo dicen cuánto hay que esperar; nunca rechazan la contraseña buena sin explicar por qué.
- En el bloqueo nada se encima ni se corta, de 1024 × 768 a 3840 × 2160, también en vertical, con la letra al 140 % y en los tres estilos (`pruebas/f09-fondo/bloqueo.sh`).

---

## 18. Fondo dinámico

- **Fondo de luz** (`03` §6.5): orbes de color, cintas de seda y el sol que cruza el cielo con la hora (de noche, la luna y pocas estrellas), con los colores del tema. Cuatro estilos de luz (Seda, Velo, Flujo, Bruma) o una imagen propia. Sin dibujos figurativos.
- **El aliento de cada tema** (`03` §6.5): Ámbar, brasas de luz que suben; Flor, destellos que caen como pétalos; Bosque, rayos de luz entre las hojas; Mar, un horizonte con olas de luz y un camino de destellos bajo el sol o la luna. Es lo que da a cada tema su emoción (hogar, ternura, refugio, calma).
- **Cambios:** fundido de 4 s al cambiar la hora, el clima o el tema; una ola de luz de 1.85 s al cambiar de estilo; quieto cuando no se ve.
- **Clima:** de Open-Meteo con la ubicación elegida en el asistente; con nubes o lluvia una bruma de luz vela el cielo, que pierde color, y el sol se apaga un poco; sin red, el último dato; sin ubicación, el fondo solo sigue la hora. Se puede fijar o apagar en Ajustes › Apariencia.
- **Atmósfera por entorno:** un matiz suave del color del entorno o elemento activo.
- **Para el bloqueo y SDDM:** la pantalla principal guarda la escena en `~/.cache/aunori/fondo-actual.png`.
- **Resolución:** la de cada pantalla con el cargador; con batería, al 75 % y ampliada con suavizado (es un shader: no hay imágenes que generar).

**Criterios:**
- Cambiar la hora del sistema a mano mueve el sol con su fundido.
- Con ventanas encima, el fondo no gasta GPU.

---

## 19. Pantalla de llegada («¿Qué haremos hoy?»)

Aparece **una sola vez al iniciar una sesión nueva de Hyprland** (nunca al desbloquear ni al reiniciar el shell: la marca vive en `$XDG_RUNTIME_DIR/aunori/llegada-<firma>`), siempre que la bienvenida ya esté hecha y **Ajustes › Entornos › Elegir entorno al entrar** esté encendido (`primer_uso.llegada`, de fábrica sí; con vista previa en vivo «Verlo ahora» y por IPC `llegada probar` / `cerrar` / `estado`).

- **Pantallas:** el selector sale en la pantalla con el foco (`WlrLayer.Overlay`); las demás pantallas muestran solo el velo y las chispas sobre su fondo. Mientras no se abra el menú de una tarjeta, el selector sigue al puntero: al pasar a otra pantalla, se apaga en la vieja (`desvanecer`, `aunori-sale`) y aparece en la nueva subiendo 14 px (`paneles`, `aunori-entra`), con el teclado. Mientras se elige, barra, muelle, barra lateral e Inicio permanecen ocultos (`Llegada.vela = 0`) y la oferta del recorrido, las pistas y el recuerdo de apoyo esperan.
- **Contenido:** saludo con fecha, la pregunta «¿Qué haremos hoy?» letra por letra y una fila de tarjetas de vidrio con los entornos activos más **Escritorio libre**. El último entorno usado (o Libre, si fue lo último elegido ahí sin cambiar después) viene ya enfocado y marcado **Último**. Si al salir se guardó la sesión (§13), la primera tarjeta es **Retomar sesión**, marcada **Guardada**, con un resumen de lo que volverá a abrir; elegirla reabre cada app en su grupo y escritorio. Elegir otra tarjeta no borra la sesión guardada.
- **Menú pequeño y apertura:** al elegir un entorno se abre bajo su tarjeta (o encima si no cabe) un menú con **Inicio** y sus elementos, mostrando los íconos de lo que abrirá cada opción:
  - **Inicio:** entra sin abrir apps.
  - **Elemento (fuera de Juegos):** `aunori grupo empezar` abre su lista de arranque si la tiene; si no, sus apps; si no, su carpeta y el navegador.
  - **Juegos:** una tienda abre su lanzador (Steam, Epic); otro elemento entra solo a su escritorio.
  - **Escritorio libre:** entra directo, sin menú.
- **Teclado y puntero:** `←`/`→` eligen, `Enter` abre o entra (dos veces seguidas entra al último), `1`–`9` abren directo, `Esc` o `↑` cierran el menú. Con el puntero, las tarjetas y opciones responden con lupa como el muelle e inclinación suave; las chispas del fondo se apartan y rodean la tarjeta elegida en su color, y el fondo tiene paralaje leve solo mientras se elige.
- **Respaldo:** un botón discreto abajo a la derecha abre la sesión de respaldo (`02` §5.1). Sin el módulo `niri` no está. En la vista previa solo muestra un aviso.
- **Movimiento reducido / efectos `ninguno` / perfil de ahorro:** sin chispas, lupa ni paralaje; solo fundidos breves de 150 ms.
- **Modo lite** (`03` §6.6): sin ninguna animación; todo aparece y se va en un cuadro, y quieta no dibuja nada.

**Criterios:**
- Al entrar a una sesión nueva, elegir un entorno o elemento lleva a ese lugar y abre lo que corresponde; reiniciar el shell no vuelve a mostrar la pantalla.
- Apagar «Elegir entorno al entrar» entra directo al escritorio.

---

## 20. Asistente

**Qué es.** La cara del asistente (`13`): una **luz** en el borde de arriba, un **orbe** en la isla, una **tarjeta** bajo la isla y una **píldora** para el dictado. Leen lo que publica el servicio (`$XDG_RUNTIME_DIR/aunori/asistente/estado.json`, `13` §10.2) y no deciden nada: sus botones mandan órdenes al servicio o al motor.

**Se abre** con `Super + Espacio` (hablarle), `Super + Alt + Espacio` (escribirle) o `Super + Shift + Espacio` (dictar). En reposo, el orbe no está y la isla no deja hueco.

- **Luz** (todo el borde de arriba de la pantalla donde empezó; una línea de 3 px y un resplandor de 72 px que se desvanece hacia abajo). Se entiende de reojo, sin leer (`13` §10.10):
  - **abriendo el micrófono:** un tramo corto y tenue en el centro: todavía no oye;
  - **escuchando:** se abre desde el centro a todo el ancho, en `acento`; el resplandor sube con tu voz; al hacer una pausa se va cerrando hacia el centro, y al seguir hablando se abre otra vez;
  - **te oye hablar:** un destello y la línea, de 4 a 9 px, engorda con tu voz; si la interrumpes, se cierra y se abre de golpe desde el centro;
  - **transcribiendo:** un tramo corto en el centro, que late;
  - **pensando:** el tramo corre de lado a lado;
  - **mirando tu pantalla** (13 §5.5): completa y en `acento2`, sin moverse;
  - **contestando:** en `acento2`, y el resplandor sube con **su** voz;
  - **confirmando:** `aviso`, quieta;
  - **al terminar:** se cierra hacia el centro.
  - No recibe el puntero ni el teclado. No sale al dictar, en pantalla completa ni con un juego enfrente. En reposo no existe. Con movimiento reducido no corre ni late: solo cambia de color. Se apaga con `luz` (`13` §13).
- **Orbe** (en la isla, antes de la hora; 18 px):
  - **escuchando:** crece y late con el nivel de la voz (0 a 1, unas 20 veces por segundo; `13` §10.10) y un resplandor lo llena, en `acento → acento2`;
  - **transcribiendo y pensando:** el degradado gira despacio;
  - **confirmando:** `aviso`, quieto, hasta que se responde;
  - **hablando:** echa ondas hacia fuera, en `acento2`.
  - Clic: muestra u oculta la tarjeta. Con movimiento reducido no late, no gira ni echa ondas: solo cambia de color.
- **Tarjeta** (bajo la isla, en la pantalla con el foco; 420 px de ancho; vidrio elevado):
  - **No es un panel:** no cierra el panel abierto, no toma el teclado (salvo mientras se le escribe) y no le quita el foco a la ventana donde se escribe. Esc y Enter le llegan por las teclas del servicio, que se toman solo mientras hacen falta (`13` §10.2). Por eso clic fuera no la cierra; su botón cerrar, sí, y termina la conversación entera, esté en lo que esté (`13` §10.2). Un clic en el orbe solo la oculta.
  - **Cabecera:** el nombre del asistente (`13` §13) y lo que hace en palabras: «Escuchando…», «Te oigo…», «Transcribiendo…», «Pensando… · puedes agregar algo», «¿Lo hago?», «Contestando… · habla y me callo» y, al terminar, la IA que contestó y los segundos («Claude Code · 3,1 s»; sin IA: «Al momento»).
  - **Barras de voz** (`OndaAsistente.qml`, 28 px de alto): al escuchar, cada sílaba nace en el centro y viaja hacia los lados, de `acento` a `acento2`; al contestar, la suya, al revés; al pensar, una ola corre por ellas. Mientras espera otra frase se apagan hacia el centro conforme se acaba el rato, y en cuanto te oye vuelven. Con movimiento reducido no viajan: solo cambian de color y de altura.
  - **Lo entendido:** la frase transcrita. Antes de que hables: «Habla; termino cuando hagas una pausa».
  - **Mientras hablas** (`13` §10.10): el borde de la tarjeta se enciende en `acento` con un destello, la cabecera dice «Te oigo…» y tus palabras salen conforme las dices, con un cursor al final; las que aún pueden cambiar, tenues. Lo último que dijo ella queda arriba, tenue y en dos líneas como máximo. En la píldora, las últimas palabras.
  - **Orden cumplida sin hablar** (`13` §10.7): se va a los 3 s (`asistente_callada`), no a los 8.
  - **Sigue la conversación** (`13` §10.2): tras responder vuelve a escuchar; la cabecera dice «Te escucho…» con el nivel de la voz y la respuesta sigue a la vista.
  - **Aprendiendo el nombre** (`13` §10.5): la cabecera dice «Aprendiendo cómo me llamas», y el cuerpo, qué decir («Di «Asistente», con tu voz normal»), cuántas van («2 de 5») y el nivel.
  - **La respuesta** (`decir`), hasta 8 líneas; si es más larga, se desplaza dentro de la tarjeta.
  - **Lo hecho:** cada paso con ✓ o ✗ y el mensaje del motor. Los que se pueden deshacer, con **Deshacer** (`aunori accion deshacer <id>`); hecho, el botón dice «Deshecho».
  - **Confirmación:** bajo «Necesito tu permiso», en lista, lo que lo pide (`13` §5.3): lo que no se puede deshacer (y lo dice), un cambio grande de la biografía con su sección y el texto nuevo, leer un archivo, o un encargo con lo que se pide. Dos botones: **Hacerlo (Enter)** y **No (Esc)**. Se queda hasta responder; a los 60 s, «No hice nada». Debajo, si oye: «O dime «sí» o «no»»; si no se puede deshacer: «No se puede deshacer: confírmalo con Enter» (`13` §10.8).
  - **Aviso:** una línea en `aviso` («No escuché nada», «No hay un micrófono disponible…», «La voz no funcionó…», «Cambió la ventana: el dictado se pausó»).
  - **Escribirle** (`13` §11.1): abajo, un campo de una línea, «Escribe aquí y pulsa Enter», siempre a la vista menos al dictar y al aprender el nombre. Un clic o `Super + Alt + Espacio` le dan el teclado; mientras lo tiene, la tarjeta no se va ni se vuelve píldora. Debajo, una línea dice las teclas del momento y **F1** las enseña todas (`13` §11.1): Tab recorre todo lo que se puede pulsar, ↑ trae lo ya pedido y Esc regresa. Sin nada reciente, la tarjeta es solo la cabecera y el campo.
  - **Si hizo algo y lo cuenta** (instalar una app), se va a la orilla derecha y suelta el teclado: no tapa lo que abrió.
  - **En una guía** (`13` §5.12): «Paso 3 de 7» con sus rayas, qué hacer, lo que se abre o se copia en ese paso, y los botones **Listo**, **Abrir la página** (o **Abrir Ajustes**), **Atrás** y **Dejar la guía**. Al abrir la página suelta el teclado y se va a la orilla derecha, para no taparla; abajo, si el paso es en Ajustes. No se va sola mientras haya guía; cerrarla la quita de la vista, y «listo» la sigue.
  - **Cuándo se va:** sola, `asistente_respuesta` después de la respuesta (o de terminar de hablar); no mientras el puntero esté encima ni mientras confirma. Un aviso sin respuesta se va igual.
  - **Con una ventana en pantalla completa o un juego enfrente**, en vez de la tarjeta sale la píldora; la confirmación sí sale como tarjeta.
- **Píldora** (bajo la isla, una línea, como las píldoras breves de §2.2):
  - **dictando:** «Dictando…» con el nivel de la voz;
  - **al terminar:** lo escrito, o por qué se pausó, durante `asistente_pildora`;
  - en pantalla completa o con un juego, también para hablarle: «Escuchando…», «Pensando…» y la respuesta en una línea.
- **Encargos** (`13` §12): al terminar, un aviso normal (§5) con el nombre del asistente, el resumen y sus botones. Si se guardó: «Ver cambios» (abre `encargo.md` con las diferencias y las correcciones) y «Deshacer». Si quedó como propuesta: «Ver cambios», «Aplicar» (si trae cambios) y «Descartar». Si falló, el aviso dice por qué.
- **Opcionales** (`13` fase 5), todos apagados de fábrica:
  - **Modo:** en modo ideas o juego, la cabecera de la tarjeta lo dice («Modo ideas · Claude Code · 3,2 s»).
  - **Claude Code en voz alta:** la tarjeta muestra lo que se dice, con la cabecera «Respuesta de Claude Code»; Esc o la tecla lo callan.
  - **Palabra clave:** el micrófono queda abierto con el nombre «Asistente · Espera su nombre», así que el indicador de la barra (§3) lo muestra todo el tiempo. Al oír su nombre suena una campanita y el orbe escucha.
  - **Dictado en un juego:** no se escribe; la píldora dice «El dictado no escribe en un juego».
- **Ajustes › Asistente** (§16): nombre; voz (ninguna o una, con «Escuchar» antes de elegir, y las que se pueden bajar); velocidad de la voz; qué IA usa primero, con las que no están instaladas atenuadas; el modelo y el esfuerzo de cada una; modelo del oído y si se queda cargado; cuánto sigue la conversación; si hablarle encima lo calla; las señales con sonido y la luz; si conoce tu agenda y tus tareas; dónde prepara los correos; si los encargos se guardan solos; enseñarle la voz para despertar con su nombre, probar qué tan sensible es y olvidarla; signos hablados al dictar; bitácora y cuántos días se guarda; si ve la ventana activa. Cada control es una acción `aunori asistente …`, con registro y Deshacer. Arriba, el interruptor que lo apaga entero; al final, «Quitar del equipo…» (`13` §13.1). Sin el módulo `asistente`, la página lo dice y cómo instalarlo.
- **Apagado o sin instalar** (`13` §13.1), nada de esta sección existe: ni orbe, ni luz, ni tarjeta, ni sus teclas.

**Criterios:**
- En reposo, el asistente no le cuesta CPU al shell: el orbe no existe, la tarjeta no está cargada y solo hay un `FileView` del estado.
- Del toque a que aparece el orbe, menos de 150 ms.
- Dictando en un editor con la tarjeta o la píldora a la vista, el texto sigue entrando en el editor.
- Deshacer desde la tarjeta regresa el cambio, y queda en el registro.
- Confirmación: Enter lo hace, Esc no, y los botones igual.
- Con dos pantallas, la tarjeta sale en la del foco.
- De reojo, sin leer, se distingue si escucha, piensa, contesta o pregunta.
- Hablarle encima la calla en menos de medio segundo.
- Los cuatro estados del orbe se distinguen en los cinco paisajes; ningún color escrito a mano; con movimiento reducido, nada late ni gira.

---

## 21. En resumen

- **Medidas:** barra flotante de 40 px, lateral de 56, muelle de 64.
- **`Super + B`** pone el foco en la barra superior; «Segundo navegador» va en `Super + Shift + B`.
- **Tres estilos** de reloj de bloqueo.
- **Ajustes**, ventana en mosaico como cualquier app (de 960 × 680 si flota).
