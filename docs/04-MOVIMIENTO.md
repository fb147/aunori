# 04 — Movimiento

Cómo se mueve Aunori: principios, curvas, tiempos, la dirección de cada transición y el ciclo de vida completo, desde el encendido hasta el apagado. El aspecto (color, vidrio, luz) está en `03`; el mapa de escritorios, en `06`; cada superficie, en `05`.

---

## 1. Siete principios

1. **El movimiento enseña el mapa.** Cada lugar tiene una posición fija (`06` §3) y cada transición la respeta, así que siempre se puede predecir por dónde entra algo.
2. **Misma intención, mismo movimiento.** Tecla, gesto, clic o vista de grupos: si el destino es el mismo, la animación es la misma.
3. **Lo que aparece sale de su origen y vuelve a él.** El Centro de control nace de la cápsula de estado, el Calendario del reloj, la tarjeta de un elemento de su ficha, un menú del muelle del propio muelle.
4. **Nunca se espera a una animación.**
   - Toda animación se interrumpe desde su valor actual; la nueva dura en proporción a lo que falta, con un mínimo del 35 %.
   - El teclado nunca queda bloqueado y las órdenes no se encolan.
   - Una superficie que se está cerrando ya no recibe teclado ni clics.
5. **Rebote medido, nunca resorte.** Lo pequeño que se toca o que llega (botones, mosaicos, la perilla de un interruptor, la píldora de un segmentado, un aviso, el ícono del muelle) se asienta con **un solo** sobrepaso corto con `aunori-rebote` (6.6 %) o con el toque de §1.8. Lo grande se desliza sin rebote: paneles, menús, ventanas, escritorios y el fondo. Nada de `OutBack`, `OutElastic` ni resortes que oscilen.
6. **Una sola fuente de tiempos:** `tema/tema.json` (`curvas`, `tiempos_ms` y `esperas_ms`). Hyprland, el shell, el bloqueo, SDDM y Plymouth leen de ahí; ningún archivo escribe un tiempo a mano. Única excepción: los micromovimientos de los indicadores (§5.4).
7. **Movimiento reducido** (Ajustes › Accesibilidad): todo pasa a fundidos de 150 ms con `aunori-calma`, sin deslizamientos, escalas, cascadas, partículas ni desenfoque de transición.
8. **El toque de Aunori** (`Toque.qml`, el mismo en todo el sistema).
   - **Puntero encima:** luz, no tamaño. El control aclara su fondo o su borde (las rejillas de apps, el muelle y las tarjetas grandes además se acercan un poco).
   - **Pulsar:** se hunde a 0.96 en `pulsar` con `aunori-calma`.
   - **Soltar:** sube a 1 + amplitud en `rebote_sube` (`aunori-entra`) y se asienta en `rebote_asienta` (`aunori-calma`). La amplitud mueve el borde unos 1.2 px, sea cual sea el tamaño: 3 % en un botón redondo, 1.5 % en un mosaico.
   - **Luz del toque:** donde se pulsó se enciende una luz radial suave que apenas se abre y se apaga (`Onda`).
   - **Cambio de estado:** lo que viaja poco se asienta con `aunori-rebote` (la perilla, la gota del escritorio, la palomita); lo que viaja lejos (la píldora de un segmentado o de unas pestañas) llega con `aunori-entra`, para no pasarse del borde. Lo encendido se ilumina. Nunca anillos que crecen fuera del control.
   - **Lograr algo** (marcar una casilla, tachar una misión o una tarea): la casilla se enciende por dentro (`Onda`) y late una vez con el toque (`latir`); nunca chispas. Las partículas de §7.1 quedan para quitar, agregar o descartar algo con un gesto.
   - **Al abrir un panel, todo aparece ya en su sitio:** lo que llega leído un instante después (brillo, perfil, luz nocturna) se coloca sin animarse hasta `asentar`. Solo se anima lo que cambia mientras la persona mira, y solo suena lo que ella pulsó.

---

## 2. Curvas

| Curva | Bézier | Para qué |
|---|---|---|
| `aunori-entra` | `(0.20, 0.00, 0.20, 1.00)` | Lo que llega: arranca de inmediato y frena con suavidad |
| `aunori-sale` | `(0.40, 0.00, 1.00, 1.00)` | Lo que se va: sale limpio, sin estorbar |
| `aunori-calma` | `(0.40, 0.00, 0.20, 1.00)` | Fundidos, cambios de estado, movimiento reducido |
| `aunori-rebote` | `(0.32, 1.45, 0.60, 1.00)` | Lo pequeño que llega o cambia de lugar: se pasa 6.6 % una sola vez y se asienta |

`entra`, `sale` y `calma` cumplen `y ∈ [0, 1]`; `rebote` se pasa una vez y nunca oscila. Con movimiento reducido, `rebote` es `calma`. Una prueba revisa que ningún archivo use otra curva (salvo `Linear` en el seguimiento del puntero y `InOutQuad` en el fundido del fondo).

---

## 3. Tiempos

### 3.1 Transiciones (`tiempos_ms`)

| Clave | ms | Curva | Qué |
|---|---|---|---|
| `abrir_ventana` | 380 | rebote | Ventana nueva: `popin 86%` en `abrir_ventana` × 1.15, se asienta con `aunori-rebote` como los paneles (§5.1); su opacidad llega antes, en × 0.55 con `aunori-entra` |
| `cerrar_ventana` | 200 | sale | Ventana que se cierra: `popin 90%` en × 0.86, todo junto. También cierre de paneles (× 1.2) |
| `mover_ventana` | 320 | entra | Reacomodo del mosaico y ventana enviada a otro escritorio |
| `escritorio` | 380 | entra | Deslizamiento entre escritorios y grupos |
| `entorno` | 300 | calma | Fundido cruzado al cambiar de entorno; el deslizamiento vuelve a los 30 ms |
| `especial` | 360 | entra / sale | Escritorio especial: baja desde arriba |
| `capas` | 220 | entra / sale | Capas del shell que anima Hyprland |
| `borde` | 300 | calma | Color del borde de las ventanas (sin giro) |
| `paneles` | 300 | entra | Abrir un panel o menú |
| `avisos` | 250 | entra / sale | Banners de avisos |
| `banner_barra` | 210 | entra | Banner de una zona de la barra |
| `lateral` | 300 | entra | Barra lateral entra o sale; su contenido cambia en 150 |
| `hover` · `pulsar` | 120 · 80 | calma | Respuesta del puntero y escala táctil |
| `cascada` | 480 | entra | Cada pieza de Inicio; separación de 60 ms entre piezas |
| `tema` | 600 | calma | Cambio de paisaje, de variante o paso de la hora (`03` §3.2) |
| `fondo` | 4000 | InOutQuad | Cambio de hora o clima del fondo |
| `inicio_sesion` | 680 | entra | Entrada del escritorio (§6.4) |
| `bloquear` · `desbloquear` | 500 · 300 | entra · calma | La pantalla de bloqueo llega y se va (§6.3); el velo que descubre el escritorio (§6.5) |
| `salir` | 400 | calma | Fundido final antes de apagar, reiniciar o cerrar sesión (§6.6) |
| `reducido` | 150 | calma | Todo, con movimiento reducido |

### 3.2 Esperas (`esperas_ms`)

| Clave | ms | Qué |
|---|---|---|
| `aviso` | 5000 | Un banner normal se va solo |
| `indicador` | 1500 | Volumen o brillo, tras el último cambio |
| `vista_previa` | 400 | Vista previa al dejar el puntero sobre el muelle o la barra lateral |
| `banner_barra` | 400 | Espera antes de abrir un banner de la barra; 150 ms de gracia al salir |
| `pulsacion_larga` | 600 | Pulsación larga en una zona vacía de Inicio |
| `revertir_pantallas` | 15 000 | Cuenta atrás de Confirmar pantallas |
| `selector_muestra` | 1 200 | El selector de entornos se ve tras `Super + Ctrl + ↑/↓` (el cambio ya ocurrió) |
| `hover_abrir` | 280 | Pausa antes de abrir el menú de entornos o el calendario al pasar el puntero por la barra |
| `hover_cerrar` | 450 | Gracia para llegar de la barra al panel abierto así, antes de cerrarlo |
| `asentar` | 500 | Un control recién abierto se asienta: hasta entonces su estado aparece ya en su sitio, sin animarse (§1.8) |
| `racha` | 70 000 | Lo mínimo entre dos rachas del fondo (`03` §6.5); la siguiente llega entre 1 y 3.2 veces esto después |
| `racha_dura` | 9 000 | Lo que dura una racha del fondo, ±40 % |
| `idioma_titulo` | 1 800 | Cada idioma del título «Choose your language» de la bienvenida, antes de pasar al siguiente (`09` §6.1) |
| `isla_muestra` · `isla_letra` | 1 400 · 45 | Una píldora de la isla se queda, como poco, `isla_muestra`; una frase larga, 45 ms por letra. Son esperas, no animaciones: en Modo lite duran lo mismo |
| `oferta` | 6 000 | Lo que la isla ofrece al copiar un enlace, una fecha o una dirección (`05` §2.2) |
| `fila_queda` | 1 100 | La fila de Ajustes a la que se llegó sigue iluminada un momento |
| `asistente_respuesta` | 8 000 | La tarjeta del asistente se va sola tras la respuesta, o tras terminar de hablar (`05` §20) |
| `asistente_pildora` | 3 000 | La píldora del dictado muestra lo escrito, o por qué se pausó (`05` §20) |
| `asistente_callada` | 3 000 | La tarjeta se va antes si solo cumplió una orden: el efecto ya se nota (`13` §10.7) |
| `asistente_sin_querer` | 600 | Un Enter recién salida la pregunta, escribiendo, no cuenta como «sí» (`13` §11.1) |
| `bloqueo_pantallas` | 60 000 | Bloqueada y sin tocar nada, las pantallas se apagan |
| `bloqueo_agenda` | 300 000 | El bloqueo vuelve a mirar qué sigue hoy |
| `bloqueo_fin` | 200 | Tras abrir, el último mensaje sale antes de cerrar el proceso |
| `bloqueo_tecla` | 900 | La tecla que enciende las pantallas cuenta como escrita solo si enseguida viene otra (§6.3) |
| `bloqueo_duda` | 4 000 | Con el velo del bloqueo puesto y sin noticias, la interfaz le pregunta a Hyprland si de verdad está bloqueado (§6.5) |
| `cuenta` | 1 000 | Un paso de una cuenta atrás que se lee (la espera del bloqueo) |
| `paso_lento` | 90 | Cada paso de lo diminuto que se mueve sin parar: las barritas de la música, el punto de «Grabando» (`Vaiven`). Con una animación normal, la barra entera se redibujaría a la frecuencia del monitor mientras suene algo |
| `paso_suave` | 33 | Cada paso de una luz que respira mientras se ve (el halo de lo urgente en Inicio, con `Vaiven`): 30 por segundo, como el fondo vivo. Se ve continuo; a 240 Hz, ese halo solo gastaba 23 W de gráfica |

### 3.3 Detalles (`detalles_ms`)

Tiempos finos que `03` fija junto a cada pieza. Se reúnen aquí para que también salgan de `tema.json`.

| Clave | ms | Qué |
|---|---|---|
| `interruptor` | 300 | La perilla se desliza y el segmentado mueve su indicador (`03` §8.3–8.4), con `aunori-entra` |
| `entrada_pausa` · `entrada_piezas` | 200 · 480 | Barra, barra lateral y muelle esperan y luego entran al llegar al escritorio (§6.4) |
| `editar` | 380 | Inicio se aparta y el editor sube en el modo editar (`09` §2) |
| `latido` | 800 | Parpadeo lento de algo en curso: grabación, piezas en el modo editar; el punto de privacidad (micrófono, cámara), solo tres veces al encenderse |
| `parpadeo` | 450 | Parpadeo rápido de una espera: mosaico pedido sin confirmar |
| `crecer` | 180 | Un panel o un buscador crece cuando llega más contenido |
| `voz` | 70 | La onda, el orbe y la luz del asistente siguen la voz, sílaba por sílaba |
| `contenido` · `desvanecer` | 150 · 200 | Un contenido cambia; algo se desvanece al cambiar de modo |
| `apagado_escalon` | 45 | Retraso entre botones del menú de apagado, al llegar (uno a uno) y al recogerse |
| `cuenta_atras` | 1000 | La barra de una cuenta atrás avanza un segundo |
| `fila_resalta` | 250 | La fila de Ajustes a la que se llegó se ilumina |
| `sacudida` | 50 | Contraseña rechazada en el diálogo de permiso: ±6 px, tres veces |
| `recorrido` · `anillo` · `anillo_pausa` | 420 · 1200 · 1000 | El hueco del recorrido se mueve; su anillo late y descansa (`09` §6.2) |
| `halo_seguir` | 150 | El halo sigue al puntero (`03` §6.1), suavizado lineal |
| `halo_aparecer` | 450 | El filo y el halo se encienden o se apagan |
| `halo_volver` | 220 | El halo vuelve de 1.8× tras pulsar |
| `estela` | 220 | Cada punto de la estela se apaga |
| `barrido` | 1200 | La franja que cruza una barra de datos (`03` §8.6) |
| `deslizador_envio` | 30 | Un envío como mucho cada 30 ms al arrastrar (`03` §8.5) |
| `inclinacion_seguir` · `inclinacion_volver` | 80 · 450 | Inclinación de los widgets (`03` §6.3) |
| `brillo_ficha` | 700 | El brillo que cruza una ficha (`03` §9.4) |
| `lupa` | 160 | La lupa del muelle sigue al puntero (`05` §8) |
| `respirar` | 2000 | Media respiración de la luz detrás del emblema al apagar |
| `onda` · `onda_larga` | 900 · 1100 | Luz de un toque: se enciende donde se pulsó, apenas se abre y se apaga (`Onda`); la larga, el reflejo que cruza un aviso al llegar |
| `golpe` · `golpe_vuelve` | 300 · 640 | El salto del ícono del muelle al abrir una app: sube con `entra` y aterriza con `rebote` |
| `rebote_sube` · `rebote_asienta` | 140 · 380 | El toque (§1.8): al soltar, sube a 1 + amplitud y se asienta |
| `pildora_entra` · `pildora_sale` | 400 · 480 | La píldora de la isla aparece y se va |
| `mota` · `mota_azar` | 2200 · 1400 | Viaje del polvo de luz del deslizador: base más azar por mota |
| `atmosfera` | 900 | El fondo toma el color del entorno o elemento activo |
| `cambio_estilo` | 1850 | Ola que pasa de un estilo de fondo a otro (Seda, Velo, Flujo, Bruma) |
| `racha_sube` · `racha_baja` | 2600 · 5600 | Una racha del fondo llega y se calma (`03` §6.5), con `aunori-calma` |
| `lite` · `lite_sale` · `lite_paso` | 96 · 32 · 16 | Modo lite (§5.5): lo que se abre llega en unos 6 cuadros y se va en 2, uno cada `lite_paso` como mucho |

### 3.4 Llegada (`llegada_ms`)

Tiempos pausados de la pantalla de llegada «¿Qué haremos hoy?» (`05` §19, §6.4), todos en `tema.json` › `llegada_ms`. Con movimiento reducido, las claves `*_paso` y `*_pausa` pasan a `0` y todas las demás a `reducido` (150 ms).

| Clave | ms | Qué |
|---|---|---|
| `negro` · `fondo` | 1500 · 2400 | Velo inicial y asentado suave del fondo |
| `meta` · `meta_pausa` | 1500 · 400 | Saludo y fecha |
| `letra` · `letra_pausa` · `letra_paso` | 1500 · 600 · 48 | Pregunta «¿Qué haremos hoy?» letra por letra |
| `tarjeta` · `tarjeta_pausa` · `tarjeta_paso` | 1100 · 1500 · 120 | Cascada de tarjetas de entornos |
| `lista_pausa` · `viva_pausa` | 2000 · 3400 | Teclado listo · lupa activa |
| `estado` · `submenu` | 600 · 900 | Tarjeta elegida/apagada · despliegue del menú pequeño |
| `opcion` · `opcion_pausa` · `opcion_paso` | 800 · 200 · 110 | Opciones del menú en cascada |
| `salir` · `velo` | 1000 · 2200 | Salida del selector y aclarado del velo al entrar |
| `escritorio` · `escritorio_pausa` | 1300 · 900 | Entrada del escritorio tras elegir |
| `chispas_fin_pausa` · `pistas` | 3600 · 1400 | Apagado final de la onda de chispas · pistas de teclas |

### 3.5 Hyprland sereno (`sereno_hypr`)

Sin movimiento reducido, las ventanas, escritorios y capas de Hyprland usan estas curvas y tiempos en lugar de los de §2 y §3.1: la misma calma del modo sereno del shell. Con movimiento reducido, los de siempre.

| Curva serena | Bézier |
|---|---|
| `entra` | (0.16, 1.0, 0.30, 1.0) |
| `sale` | (0.30, 0.0, 0.70, 1.0) |
| `calma` | (0.20, 1.0, 0.32, 1.0) |

| Clave serena | ms |
|---|---|
| `abrir_ventana` · `cerrar_ventana` · `mover_ventana` | 450 · 280 · 390 |
| `escritorio` · `entorno` · `especial` | 450 · 380 · 420 |
| `capas` · `borde` | 280 · 420 |

---

## 4. Dirección

### 4.1 Regla

Para cualquier cambio de un lugar A a un lugar B en una pantalla: **si B está a la derecha de A en el mapa, B entra por la derecha y A sale por la izquierda; si está a la izquierda, al revés.** No hay excepciones.

| Cómo se llega | Cómo se ve |
|---|---|
| Escritorio siguiente o anterior (tecla, 3 dedos, número de la barra) | Deslizamiento según la posición |
| Inicio (`Super + 0`) | Entra por la izquierda |
| Abrir algo desde Inicio | Va a Libre: entra por la derecha |
| Otro grupo (barra, ficha, vista de grupos) | Según la posición del grupo en la barra |
| Ventana enviada a otro escritorio y seguida | La vista y la ventana viajan juntas |
| Un grupo se queda vacío y se cierra solo | Vuelve a Inicio: entra por la izquierda |
| **Cambiar de entorno** | **Fundido cruzado** de 300 ms: no es moverse por la franja, es cambiar de franja |
| Conectar o desconectar una pantalla | Fundido, sin deslizar |
| Escritorio especial | Baja desde arriba y sube al irse |

### 4.2 Lo que acompaña al cambio

En el mismo sentido y con el mismo tiempo:
- la gota de la barra se desliza hacia el grupo o escritorio nuevo;
- el número de escritorio de la barra cambia deslizándose;
- la barra lateral entra desde el borde izquierdo al llegar a un grupo, sale hacia la izquierda al ir a Inicio o a Libre y, entre dos grupos, se queda y solo cambia su contenido con un fundido de 150 ms.

---

## 5. Superficies

### 5.1 Familias de apertura

Una pieza común (`Emergente.qml`) anima todos los paneles: **nace de su origen**. Al abrir, crece de `escala_min` a 1 y se traslada de `desplazamiento` a 0 en `paneles` × 1.3 (520 ms) y se asienta con `aunori-rebote`, un solo sobrepaso medido; la opacidad llega antes, en `contenido` (240 ms), y **lo de dentro aparece un instante después del vidrio** (`contenido = luz × 1.7 − 0.7`). Al cerrar, recorrido y opacidad juntos en `cerrar_ventana` × 1.2 (240 ms) con `aunori-sale`. El desenfoque de Hyprland aparece con la forma todavía pequeña y crece con ella: no se enciende de golpe sobre el panel hecho.

| Familia | `escala_min` | Desplazamiento | Origen | Superficies |
|---|---|---|---|---|
| Desde la barra | 0.90 | −14 px (baja) | Borde superior, bajo su botón | Calendario, barra de captura, Centro de control, Notificaciones, Atajos, selector de entorno |
| Banners de la barra | 0.92 | −12 px | Bajo la zona que se señala | Banner de medios, de estado, de reloj, de la cápsula viva |
| Centradas | 0.92 | 0 | Centro | Ajustes, Todas las apps, Lanzador, Emoji, Portapapeles, Pantallas, formularios y confirmaciones |
| Desde el muelle | 0.90 | +14 px (sube) | Borde inferior, sobre su ícono | Pila de carpetas, menú de una app |
| Desde la barra lateral | 0.92 | 0 | Borde izquierdo, junto a la ficha | Menú de un elemento |
| Desde una ficha | 0.14 | 0 | La ficha pulsada | Tarjeta del elemento |
| Desde el puntero | 0.92 | 0 | El punto del clic | Menús de clic derecho |
| Transformación del muelle | Del tamaño del muelle al del editor | — | El muelle | Editor de Inicio: 380 ms al entrar, 260 ms al volver |

Las escalas mínimas dejan ver de dónde nace cada panel sin que «salte» desde lejos: crece un 8–10 % mientras baja (o sube) unos píxeles y se asienta. Solo la tarjeta de un elemento crece de verdad, porque nace de su ficha.

- **Avisos:** bajan 26 px desde la barra creciendo de 0.88 a 1 en `avisos` × 2.2 (550 ms) y se asientan con `aunori-rebote`; el vidrio llega en `contenido` y lo de dentro después. Se van subiendo y achicándose en `avisos` × 1.2 con `aunori-sale`. Al llegar o irse uno, los demás se deslizan a su sitio en `avisos` × 1.6 con `aunori-entra`, sin saltar. Hyprland no anima su capa (03 §5.3).
- **Menús de clic derecho:** crecen de 0.92 desde lo pulsado en `paneles` con `aunori-rebote`; la luz llega en `contenido`; se cierran juntos en `capas` con `aunori-sale`.

### 5.2 Cascadas

| Dónde | Separación | Cada pieza |
|---|---|---|
| Inicio al llegar | 60 ms | 480 ms, desde 26 px abajo, escala 0.96 → 1, desenfoque 0.5 → 0 (se apaga al terminar) |
| Menú de apagado | 45 ms | `paneles`, desde 18 px abajo, escala 0.86 → 1, y se asienta con `aunori-rebote`; la opacidad llega en el primer 60 % del recorrido. El primero sale con el clic |
| Listas de un panel | 20 ms, solo las primeras 8 filas | 220 ms, desde 8 px abajo |

### 5.3 Paneles que cambian de tamaño

Cuando un panel abierto cambia de contenido (pestañas de Ajustes, detalle de un mosaico del Centro de control, vista Mes ↔ Semana del Calendario), su alto se anima en 300 ms con `aunori-entra` y el contenido nuevo hace un fundido de 150 ms. Nunca salta de golpe.

### 5.4 Indicadores de volumen y brillo

- **Forma**: una cápsula de vidrio de 64 × 264 px con el valor arriba; dentro, una pista hundida donde el relleno crece como cápsula, con el ícono abajo.
- **Entrada** desde el borde derecho: 480 ms, `aunori-entra`, de +40 px a 0, escala 0.94 → 1, desenfoque 6 → 0 px; la opacidad llega en 220 ms, para que la primera pulsación se vea al instante.
- **Salida** a los 1.5 s: 500 ms, `aunori-sale`, de 0 a +16 px, escala 1 → 0.96, desenfoque 0 → 8 px. La capa del desenfoque solo existe mientras entra o sale.
- **El relleno sigue el valor sin escalones:** los pasos se empalman (240 ms, a lo más 900 px/s), aunque la tecla se repita cada 40 ms; lo que va pegado a la punta (halo, labio) sigue al relleno ya animado, sin animación propia que se quede atrás. Las teclas dan un paso relativo directo, sin cargar el motor (07 §5).
- **Micromovimientos** (excepción a la regla de `tema.json`; `CuerpoIndicador.qml` entero queda fuera de la prueba), en cada pulsación, solo luz (§1.8). La **energía** sube a 1 en 90 ms y se apaga en 1.2 s con `aunori-calma`; con la tecla pulsada se queda encendida y al soltar se apaga despacio. Enciende:
  - el labio de luz en la punta del relleno (dentro de la cápsula, sin desenfoque que se recorte en cuadro), que crece 10 px;
  - un **halo** detrás de la pista (110 × 90 px, `brillo_fin` → `acento2`) que sigue a la punta, ilumina el vidrio alrededor del valor y se derrama fuera de la cápsula, crece 18 % con la energía y respira despacio (3.2 s) mientras el indicador se ve;
  - el número, que crece 6 % y, en temas oscuros, se aclara hacia `brillo_fin`;
  - una franja suave (blanco 0.26) que recorre el relleno en 0.9 s con `aunori-calma`, hacia la punta al subir y desde la punta al bajar; con la tecla pulsada vuelve a salir cada ~0.4 s. Cuatro motas suben muy despacio dentro del relleno.
  - **Nunca chispas** ni brillitos que saltan. Nada se estira; la entrada se asienta con `aunori-rebote` y, al pedir más en 0 % o 100 %, la cápsula late una vez con el toque (§1.8).

### 5.5 En Modo lite: pasos contados (`Pasos.qml`)

Una animación normal dibuja a la frecuencia del monitor: a 240 Hz, 125 cuadros para abrir un panel. En Modo lite (`03` §6.6) lo que se abre hace el mismo recorrido de su familia (§5.1) en **unos seis cuadros** (`lite`, 96 ms) y se va en **dos** (`lite_sale`, 32 ms), uno cada `lite_paso` (16 ms) como mucho, sea cual sea el monitor.

- **Sin rebote:** frena al llegar (`x · (2 − x)`), nunca se pasa.
- **Manda el reloj:** en un equipo lento salen menos cuadros, no una animación más larga. El viaje empieza en el primer cuadro, y uno que se atrasa cuenta por tres como mucho: se alarga un poco en vez de llegar de un salto.
- **De un panel a otro,** el nuevo aparece de una vez: con gráfica de verdad, esos cuadros costaban más de lo que se ahorra.
- **Dónde:** paneles, Todas las apps, menús de clic derecho, avisos e indicador, que van en una ventana de su tamaño. Lo que ocupa la pantalla entera (menú de apagado, Ajustes, la llegada, la vista de grupos) y lo que mueve Hyprland (escritorios y ventanas) sigue de golpe: ahí cada cuadro cuesta la pantalla entera.
- **De golpe también** con batería al 20 % o menos, movimiento reducido o un juego a la vista (`Tema.conPasos`).

---

## 6. Ciclo de vida: del encendido al apagado

Toda la cadena comparte **el mismo color de fondo** (`fondo` del paisaje y la hora) y **la misma imagen del fondo**. Así nunca hay un destello negro ni un salto entre una pantalla y la siguiente.

### 6.1 Arranque (Plymouth)

- **La paleta es la de la hora:** el tema lleva dentro las paletas que pueden tocar y la tabla del ritmo (qué paisaje a cada hora de cada día); al encender, al reiniciar y al apagar, `sistema/arranque/momento` elige la suya con el reloj. El initramfs solo se rehace cuando la persona cambia algo (paisaje, variante, imagen, ritmo, idioma o teclado), con corriente y cuando el cambio se quedó dos horas (`08` §2, `arranque-tema`); antes se rehacía hasta cinco veces al día. Si se apaga mientras se rehace, el equipo espera y lo dice.
- **En todas las pantallas:** cada una a su resolución y con su propia escala (75 a 300 %); si se conecta o se quita una mientras se escribe la contraseña, se acomoda sin perder lo escrito. Con una GPU NVIDIA al mando de las pantallas, su controlador se carga dentro del initramfs antes de pedir la contraseña; sin él solo se veía en la que encendió el firmware, y muy pequeña.
- **Lo que no se toca:** al volver de hibernar ese controlador **no** se carga antes (impediría recuperar la sesión), y el núcleo LTS se queda sin él a propósito: es la entrada de respaldo. Se apaga una vez con `aunori.video=0` en la línea del núcleo, o para siempre creando `/etc/aunori/sin-video-temprano`.
- Pantalla `fondo` con el emblema de Aunori al centro (un sol sobre dos olas, en degradado `acento → acento2`, 96 px).
- El campo de la contraseña es el vidrio de la sesión (`03` §5.1): velo lechoso y contorno de luz todo alrededor.
- Bajo el emblema, una línea fina de progreso que se llena en degradado; nunca texto de systemd.
- **Contraseña del disco:** el campo aparece bajo el emblema con un fundido de 300 ms y dice con qué teclado se escribe. Cada carácter es un punto que aparece en 120 ms. Bloq Mayús se avisa. Al aceptar dice «Desbloqueando…» mientras comprueba. Contraseña rechazada: el campo se desplaza ±6 px tres veces en 300 ms con `aunori-calma` (sin sobrepaso, nunca un rebote), la línea dice «Contraseña incorrecta» y debajo dónde se cambia el teclado. Tras tres fallos se vuelve a pedir (antes el equipo se quedaba ahí) y sin esperar: `sistema/arranque/reintento` quita a systemd las malas que había guardado, que si no probaba antes de preguntar, a 2 s cada una, y lo que se escribiera entretanto se perdía. A cambio, solo en ese arranque, el llavero puede pedir su contraseña. Al volver de hibernar no hay prisa: `sistema/arranque/hibernada` (`08` §5.6).
- **Lo que diga el sistema** (batería vacía, cargador conectado) sale traducido, en el lugar del campo.
- **Al terminar**, el último cuadro se queda hasta que la sesión pinta el suyo: nunca hay un destello negro en medio.

### 6.2 Pantalla de entrada (SDDM)

Solo aparece al cerrar la sesión o si el inicio automático está apagado (`08`). Es un tema QML propio, generado desde la paleta activa, y corre sobre un Hyprland sin atajos ni aplicaciones (`sistema/sddm/aunori/hyprland.lua`).

- **Tiene su propio respaldo** (`sistema/sddm/aunori/pantalla`, lo que SDDM corre como compositor). SDDM 0.21 solo cae a Xorg si el programa no existe: si se cierra con error se queda en negro para siempre, y si no contesta lo repite cada 15 s. Por eso `pantalla` prueba uno tras otro: **Hyprland**, **niri** si está el módulo `niri` y **KWin** si está Plasma. Cada uno arranca en una carpeta aparte y SDDM no se entera de él hasta que contesta (y, en niri, hasta que tiene una pantalla): nunca se le entrega uno que no sirve. Con Hyprland sano no se nota ni tarda más.
- **Si se cae ya abierto** (al conectar un monitor, por ejemplo), `pantalla` lo anota y pide reiniciar `sddm.service`: vuelve en un par de segundos con el siguiente de la lista, durante 10 min. Solo si nadie tiene una sesión abierta, y no más de tres veces en dos minutos. Se lo permite una regla de polkit que solo vale para la cuenta `sddm`, esa unidad y ese verbo.

- **En varias pantallas:** cada una a su tamaño. La tarjeta está en la principal y en la que tenga el teclado; las demás muestran el fondo y el reloj. Si se desconecta una, el teclado pasa a la que queda.

- **Composición:** el fondo actual (`fondo-actual.png`, que `aunori-sesion` manda cada hora, o en el siguiente cuarto si aún no hay ninguno) desenfocado; reloj grande arriba (Nunito 700, 92 px); al centro, una tarjeta de vidrio con la foto o inicial de la cuenta, el nombre, el campo de contraseña y el **selector de sesión**: una píldora «Aunori ▾» bajo el campo. Abajo, a la derecha, apagar y reiniciar.
- **Selector de sesión:** viene elegida **Aunori**, sea cual sea la última que se usó. La **sesión de respaldo** solo viene elegida si lo dice Ajustes › Sistema › «Al encender, entrar a» (`05` §16): es una salida, no un sitio donde quedarse sin querer. Al abrir la píldora baja una lista corta: **Aunori** y **Sesión de respaldo** (`02` §5.1). Si hay otro escritorio completo, el que sea, está en **Otros escritorios**, que se despliega ahí mismo, y nunca viene elegido; si no lo hay, esa línea no aparece. No salen las sesiones que llegan de rebote con un programa: «Hyprland» y «Niri» a secas, ni un «Plasma» sin paneles (`plasma-workspace` llega con algunas apps de KDE, y hasta la 0.1.0 llegaba con Aunori); Plasma cuenta como escritorio si está `plasma-desktop`. Sin el módulo `niri`, a la vista queda **Hyprland** (que es Aunori), y viene elegida la última que se usó. Si no quedara ninguna, salen todas. Con la sesión de respaldo elegida, la píldora se marca en `aviso`, para que no se quede ahí sin querer.
- **Al aparecer:** el fondo entra de `fondo` a la imagen en 680 ms; reloj, tarjeta y botones entran en cascada (60 ms, 480 ms, desde 16 px abajo).
- **Contraseña rechazada:** el mismo desplazamiento de §6.1, el borde del campo pasa a `error` y aparece la línea «Contraseña incorrecta». Bloq Mayús se avisa en la tarjeta.
- **Al aceptar:** la tarjeta baja a escala 0.96 y se desvanece en 300 ms; el desenfoque del fondo baja a 0 en el mismo tiempo, y un velo `fondo` cubre todo en 200 ms. El escritorio arranca desde ese mismo velo (§6.4).

### 6.3 Bloqueo

La pantalla de bloqueo es de Aunori (`shell/bloqueo.qml`, un proceso aparte de la interfaz: `08` §5.6). Todo sale de `tema.json` y de la paleta de la hora.

- **El mismo paisaje del escritorio, vivo:** `Escena`, con la misma semilla del día, el mismo sol y el mismo clima. Un velo suave de `fondo` (42 % arriba, 16 % al medio, 46 % abajo) deja leer el reloj y las esquinas sobre cualquier paisaje. Se queda quieto en ahorro de energía, sin efectos y con las pantallas apagadas.
- **En la pantalla que se usa,** el reloj (`reloj_bloqueo`), la fecha y el clima, y la tarjeta para entrar. **En las demás, solo el reloj.** Al mover el puntero o escribir en otra, la tarjeta se muda allá con lo que se llevaba escrito.
- **Tarjeta** de vidrio esmerilado, 400 de ancho y radio 34: retrato (`~/.face`, o la inicial en un círculo del paisaje), saludo con el nombre, campo de 340 × 50 con el ojo para ver lo escrito y el botón de entrar. Con varias distribuciones de teclado, una píldora dice cuál está puesta y la cambia al tocarla.
- **Debajo,** solo si hay algo que decir: lo que sigue hoy en la agenda, y lo que suena con sus controles. **En las esquinas:** batería y red a la izquierda; Suspender y Apagar a la derecha (Apagar pregunta).
- **El vidrio** no pide desenfoque al compositor (tras el bloqueo no hay nada): `Esmerilado` toma el trozo de paisaje que tiene detrás.
- **Reparto:** la tarjeta siempre cabe entera, con sitio para su aviso. Si falta alto, el reloj se achica hasta la mitad; si aún falta, se guarda lo que sigue hoy y después la música. En una pantalla grande sin escala todo crece con ella.
- **Lo que contesta:**
  - Comprobando: el botón gira; el campo no acepta otra vuelta hasta la respuesta.
  - Incorrecta: la tarjeta tiembla (`sacudida`), el campo se vacía y lo dice debajo. Antes del fallo que obliga a esperar, avisa de ello.
  - Demasiados intentos: cuenta atrás con los minutos que faltan (los pone `pam_faillock`).
  - Bloq Mayús activado: se dice debajo del campo.
- **Las pantallas se apagan** al minuto sin tocar nada (`bloqueo_pantallas`). La tecla que las enciende no cuenta como contraseña si se queda sola; si detrás viene el resto, cuenta entera. Un clic con las pantallas apagadas solo las enciende.
- **Entra** en 500 ms (`bloquear`): el paisaje aparece desde `fondo` y las piezas llegan en cascada desde 16 px más abajo. **Sale** en 300 ms (`desbloquear`): las piezas suben y se van, y el escritorio se descubre (§6.5). Cada punto de la contraseña llega con rebote en `golpe`.
- **Tres estilos** a elegir en Apariencia, con su miniatura (`05` §17).
- **Respaldo:** si no pudiera abrirse, entra `hyprlock` con el paisaje, la hora y el campo, sin nada que pueda fallar.

### 6.4 Entrada al escritorio

1. Velo `fondo` a opacidad 1 (continúa el de SDDM o el de Plymouth).
2. **Entrada directa** (si «Elegir entorno al entrar» está apagado o en la bienvenida):
   - **Fondo:** escala 1.04 → 1 y velo 1 → 0, en 680 ms con `aunori-entra`.
   - **Barras y muelle**, a la vez que el fondo: entran desde su borde (la barra baja 12 px, el muelle sube 12 px, la lateral entra 12 px desde la izquierda), en 480 ms, empezando a los 200 ms.
   - **Inicio:** cascada de §5.2, empezando a los 320 ms. Todo termina antes de 1.3 s.
3. **Con pantalla de llegada («¿Qué haremos hoy?», `05` §19):**
   - El velo inicial se retira en `negro` (1.5 s) y el fondo se asienta en `fondo` (2.4 s) con el velo oscuro y las chispas del shader (`Chispas.qml`), que se mecen despacio y responden al puntero y a la tarjeta elegida.
   - Al elegir: una onda serena se abre desde el punto elegido mientras el velo se aclara (`velo`, 2.2 s), el escritorio aparece en `escritorio` (1.3 s tras `escritorio_pausa`) y el fondo vuelve a su posición sin paralaje.
4. Al terminar, CPU en reposo.

### 6.5 Volver de suspender o hibernar

El bloqueo (o la contraseña del disco, tras hibernar) aparece primero. Al entrar, sin cascada: el escritorio se muestra tal como estaba, con un fundido de 300 ms (`desbloquear`) desde el velo.

**El velo** es una capa de la interfaz del mismo `fondo` con que empieza y termina la pantalla de bloqueo. La puerta lo pide antes de bloquear y el bloqueo dice cuándo ya tapa, cuándo se está abriendo y cuándo terminó; por eso el relevo no se nota en ningún sentido. Si el bloqueo no llega a taparse o se va sin avisar, la interfaz le pregunta a Hyprland y lo retira (`bloqueo_duda`). Mientras está puesto, la interfaz no dibuja nada.

### 6.6 Apagar, reiniciar y cerrar sesión

1. En el menú de apagado, al elegir: los demás botones se recogen hacia el elegido (cascada inversa de 45 ms, `desvanecer`, escala 1 → 0.8 y fundido). El elegido crece a 1.12 con su aura, y la orden sale en cuanto terminan de recogerse.
2. Velo `fondo` que cubre todo en 400 ms (`salir`), con el emblema de Aunori apareciendo al centro y una palabra debajo: «Apagando», «Reiniciando» o «Cerrando sesión».
3. Se pide la orden al sistema. **El total nunca pasa de 600 ms** desde el clic.
4. **Plymouth de apagado** muestra el mismo emblema sobre el mismo `fondo`: la pantalla no cambia hasta que el equipo se apaga.
5. Si una app pide guardar algo, el velo se retira en 300 ms y aparece el aviso del sistema; no se apaga a la fuerza.

---

## 7. Interacción fina

### 7.1 Partículas

| Cuándo | Cuántas | Hacia dónde |
|---|---|---|
| Quitar un widget | 26 | Suben de 30 a 110 px y se abren ±40 px |
| Quitar un elemento | 22 | Igual |
| Borrar un atajo | 18 | Igual |
| **Descartar un aviso con el gesto** | 16 | Siguen la dirección del gesto, ±30 px |
| Agregar un widget o un elemento | 14 | Se dispersan ±60 px a los lados y ±45 px en vertical |
| Fijar una app | 12 | Igual que agregar |

- **Partícula:** círculo de 5 px con degradado radial (blanco 0.95 → `brillo_fin` 0.90 al 40 % → `acento` 0 al 72 %) y resplandor de 8 px.
- **Vida:** escala inicial 0.6–1.9 y final 0; 520–900 ms, retraso 0–90 ms, `aunori-entra`.
- **Lo quitado** se va con ellas: opacidad 1 → 0, desenfoque 0 → 8 px, escala 1 → 0.9, en 220 ms con `aunori-sale`.
- Ráfaga finita: el sistema de partículas se detiene al vaciarse. Sin partículas con efectos `ninguno` o movimiento reducido.

### 7.2 Arrastrar y atraer

- Empieza al moverse 6 px con el botón izquierdo; nunca sobre un botón o un campo.
- La pieza levantada: sombra 0 26 60 de `sombra` a 0.6, anillo de 1 px de `acento2` a 0.55, sigue al puntero sin retraso, cursor de mano cerrada, y la **estela de luz** de `03` §6.1.
- Las demás se reacomodan en 220 ms con `aunori-entra`.
- **Atracción:** a 36 px o menos del hueco, la pieza se enciende (anillo de 2 px de `acento2` a 0.85, resplandor de 34 px).
- **Soltar:** se acomoda en 200 ms y el cambio queda con Deshacer. **Esc** la devuelve a su lugar sin registrar nada.
- Ejes: widgets y muelle en horizontal; barra lateral en vertical.

### 7.3 Voltear un widget

`rotateY` 0° → 90° en 170 ms (`aunori-sale`), cambio de cara, −90° → 0° en 210 ms (`aunori-entra`). Perspectiva 900 px. Con movimiento reducido, fundido de 150 ms.

### 7.4 Inclinación y fondo de luz

Ver `03` §6.3 y §6.5.

### 7.5 Gestos del touchpad

- **3 dedos a los lados:** escritorio anterior o siguiente. **El contenido sigue al dedo** mientras se desliza y, al soltar, termina el recorrido con `aunori-entra` en el tiempo que falta (o vuelve si no pasó de un tercio).
- **3 dedos arriba:** vista de grupos. **Abajo:** escritorio especial.
- **Avisos:** deslizar un banner 120 px hacia la derecha lo descarta (con partículas); 30 px hacia arriba lo guarda en el centro de avisos sin descartarlo.

---

## 8. Rendimiento del movimiento

1. **En reposo, nada se mueve.** Ninguna animación en bucle, salvo el latido de una ficha cuyo elemento está en clase (un pulso cada 2 s que se detiene fuera de la hora de clase).
2. **Ningún `MultiEffect` en una animación infinita.** Desenfoque y sombras animadas solo en transiciones finitas; al terminar, se apagan (`enabled: false`).
3. **Las capas del shell no se animan dos veces:** Hyprland lleva `no_anim` en ellas y las anima QML, salvo avisos (`slide top`) y vista de grupos (`fade`).
4. **60 cuadros por segundo** en todas las transiciones con efectos `fuerte`, en la pantalla interna y en la externa a la vez.
5. **Encima de un juego, nada se anima** (`08` §3.2): con el juego a la vista en la pantalla que se usa, todo aparece en un cuadro, sin los pasos del Modo lite (§5.5).

---

## 9. Comprobaciones

- Cada transición de §4.1 entra por el lado correcto, de todas las formas de llegar (tecla, gesto, clic, vista de grupos).
- Abrir y cerrar un panel cinco veces rápido no deja nada a medias ni bloquea el teclado.
- Cambiar de entorno es un fundido de 300 ms y el siguiente cambio de escritorio vuelve a deslizar.
- Ninguna curva fuera de las tres (más `Linear` y `InOutQuad` donde se dijo); ningún tiempo escrito a mano fuera de `tema.json`.
- Encender → contraseña del disco → escritorio: sin un solo destello de otro color (grabado en video y revisado cuadro a cuadro).
- Cerrar sesión → SDDM → sesión de respaldo → cerrar → SDDM → Aunori: el selector funciona y marca el respaldo.
- La pantalla de entrada sale aunque Hyprland no exista, se cierre con error, no conteste o se caiga ya abierto (`pruebas/f18-respaldo/`).
- Apagar desde el menú: menos de 600 ms hasta la orden; el emblema se mantiene hasta que se apaga.
- Con movimiento reducido: solo fundidos de 150 ms, en Hyprland, el shell, el bloqueo y SDDM. Las animaciones que no terminan (barras de lo que suena, avisos que laten) se quedan quietas.
- Con efectos `fuerte` y sin tocar nada 60 s: CPU del shell menor al 1 %.
- Un gesto de 3 dedos a medias sigue al dedo y vuelve si no pasa de un tercio.

---

## 10. En resumen

- **Al encender, entrada directa** tras la contraseña del disco (una sola contraseña). SDDM, con el selector de sesión, aparece al cerrar sesión.
- **Emblema de Aunori:** un sol sobre dos olas (`shell/iconos/emblema.svg`), en los colores del paisaje.
- **Gestos en los avisos:** derecha descarta, arriba guarda.
- **Cascada en las listas** de los paneles: solo las primeras 8 filas.
