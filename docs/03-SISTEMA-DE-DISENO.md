# 03 — Sistema de diseño

Cómo se ve Aunori: color, material, luz, letra, formas, controles, íconos y sonidos. El movimiento está en `04`; cada superficie, con sus medidas, en `05`.

**Regla de este documento:** Aunori es funcional y también estético. Nada se entrega plano.

---

## 1. El lenguaje visual de Aunori

Aunori se ve como **luz que vive detrás de vidrio**: superficies que dejan ver el fondo, brillan en los bordes, tienen profundidad y responden a cada gesto. Los tiempos, colores y medidas de este documento son propios.

| Qué hace Aunori | Sección |
|---|---|
| **Vidrio con luz** en toda superficie del shell | §5 |
| **Luz del puntero** sobre barras, paneles, muelle y tarjetas | §6.1 |
| **Partículas** al quitar y agregar en el modo editar | `04` §6 |
| **Atracción** al ordenar | `04` §6 |
| **Inclinación** de los widgets de Inicio, hasta 4° | §6.3 |
| **Fondo de luz** que vive con la hora y el clima | §6.5 |
| **Voltear** un widget en el modo editar | `09` |
| **Filo de luz** en el borde del vidrio elevado, como el de las cintas del fondo | §5.1 |
| **Respuesta a cada gesto** | §2, regla 5 |
| Estela breve tras la pieza arrastrada | §6.1 |
| El aviso descartado con un gesto se deshace en partículas | `04` §6 |
| El bloqueo ofrece varios estilos de reloj espacial; se eligen en Apariencia | `05` |
| El calendario y el fondo muestran la estación (hojas en otoño, lluvia en temporada de lluvias, flores en primavera) | `05` |

Los temas son paisajes medidos que siguen la hora. La paleta que sale de una imagen propia (§11) gira solo los matices y conserva las luminosidades y los contrastes medidos.

---

## 2. Siete reglas estéticas

1. **Nada plano en superficies grandes.** Barras, muelle, paneles, Inicio y ventanas del shell son siempre vidrio (§5). Un relleno sólido solo existe con la luz en `ninguno`.
2. **Botón principal con degradado** `acento → acento2` a 135°, texto `sobre_acento`, filo interior blanco a 0.30 y sombra de color. **Un solo botón principal por superficie.**
3. **Íconos de sistema con degradado** `brillo_fin → acento2 → acento` (§9.1). Nunca un trazo gris de un solo color en la barra, el Centro de control, el editor ni Atajos.
4. **Barras con diseño:** pista hundida, relleno en degradado con resplandor y barrido de luz (§8.6).
5. **Todo gesto responde:**

   | Gesto | Respuesta | Tiempo |
   |---|---|---|
   | Puntero encima | Se ilumina: fondo `tinte` de 0.07 a 0.14 y aparece la luz del puntero | 120 ms, `aunori-calma` |
   | Pulsar | Escala táctil: botones 0.95, fichas y mosaicos 0.92–0.96 | 80 ms |
   | Arrastrar | Se levanta, deja hueco y el destino la atrae | Umbral 6 px |
   | Deslizar (touchpad) | El contenido sigue al dedo y termina con `aunori-entra` | — |
   | Quitar o soltar | Partículas y salida desenfocada | 220 ms |

6. **Luz con medida.** El factor `luz` sale del nivel de efectos (§5.2) y multiplica todo brillo, halo, resplandor y partícula.
7. **El contraste no se negocia.** Mínimos WCAG de §3.4 comprobados en cada cambio de paleta. `texto_tenue` nunca se usa para datos.

---

## 3. Color

### 3.1 Tokens

Ningún archivo del shell escribe un color: todo sale de un token de `Tema.qml`. Como la paleta depende solo del paisaje, la variante y la altura del sol, `tema/generar_paletas.py --tablas` escribe una tabla por paisaje y variante en `~/.cache/aunori/paletas/<paisaje>-<variante>.json` (29 pasos, de −7° a 7° cada 0.5°; fuera de ese tramo la paleta ya no cambia). `Tema.qml` calcula la altura del sol y toma el paso más cercano: el shell no repite la lógica del color. Las paletas de día salen de este documento con `tema/extraer.py`. La única palabra de color permitida fuera de `Tema.qml` es `"transparent"`.

| Token | Para qué |
|---|---|
| `fondo` | Base más oscura: Plymouth, SDDM, velo de entrada, sombra de ventanas (alfa `88`) |
| `ventana` | Ventanas propias y tarjetas sin vidrio |
| `boton` · `boton_hover` | Campos y controles elevados, y su estado con el puntero |
| `encabezado` | Borde de ventanas inactivas en Hyprland |
| `borde_sutil` | Separadores y pistas apagadas |
| `vidrio` · `vidrio_elevado` | Relleno del vidrio (§5) |
| `velo` | Bajo paneles centrados y el menú de apagado |
| `sombra` | Sombras propias del shell |
| `tinte` | «Blanco» del tema: realces, hover, (+), siempre con alfa |
| `texto_vivo` · `texto_fuerte` · `texto` | Cifras grandes y títulos de la barra · títulos · texto normal |
| `texto_secundario` · `texto_tenue` | Metadatos · pistas que no hace falta leer |
| `acento` · `acento_hover` · `acento_pulsado` | Acento principal y sus estados |
| `acento2` | Segundo acento: fin de degradados, activo secundario |
| `sobre_acento` | Texto e íconos sobre `acento` o `acento2` (igual a `fondo`) |
| `enlace` · `visitado` | Enlaces, Bluetooth activo, origen de medios |
| `exito` · `aviso` · `error` | Estados |
| `brillo_fin` | Fin del degradado de brillo y de los íconos |
| `osd_inicio` · `osd_fin` | Pista del indicador vertical |
| `especular` | Filo luminoso superior del vidrio |
| `borde_vidrio` | Borde de 1 px del vidrio |
| `isla` | Isla central de la barra (alfa 0.56) |
| `chip_tablero` | Chips y botones sobre el fondo de Inicio (alfa 0.47; 0.67 con el puntero) |

### 3.2 Paisajes y hora: el color cambia con el día

**Un solo estilo:** no hay tema claro, ni siquiera de día. Hay un solo estilo, el de Aunori, que se ve en **cuatro temas** (Ámbar, Flor, Bosque y Mar; en el código siguen sus ids de antes: `tierra`, `pradera`, `bosque`, `mar`, y en la interfaz a veces se les dice «paisaje»). Hubo un quinto, **Cielo** (`montana`), que ya no se ofrece ni entra en la vuelta diaria ni en el ritmo automático: sus tablas siguen en este documento (y en `fuente.json`) para que quien ya lo tenía elegido lo conserve hasta que cambie de tema. Cada tema cambia **con la hora**: día, atardecer, noche y amanecer, en degradado continuo (§3.2.2). Puede quedarse fijo o **cambiar cada día** (§3.2.1).

**Cada tema es un momento con su emoción** y su propia familia de color, para que nunca se parezcan entre sí: **Ámbar** es hogar (la última hora de sol: madera tibia, miel y brasa), **Flor** es ternura (un amanecer de primavera: malva rosado, rosa de alba y durazno), **Bosque** es refugio (luz entre las hojas: verde hondo, esmeralda y luz dorada) y **Mar** es calma (un horizonte abierto: azul océano, turquesa y espuma, con coral en el horizonte). El fondo de cada uno respira a su manera (§6.5).

Todo es siempre oscuro: las paletas comparten una misma escalera de luminosidad OKLCH (neutros oscuros con el matiz de su tema, sin tonos de barro; acentos limpios y vivos), y ni el tema ni la hora la tocan. Por eso cambiar de tema o de hora nunca cambia la legibilidad. **Ámbar es el de fábrica.** La paleta se genera en OKLCH (luminosidad, croma, matiz por tema) y se acepta solo con «fallos de contraste: 0».

En la tabla, cada columna es la paleta **de día** de su paisaje. La columna **Noche** no es un paisaje: es el color de destino de la fase de noche (§3.2.2). Generador: `tema/generar_paletas.py`.

| Token | Ámbar | Flor | Bosque | Noche (fase) | Mar | Cielo |
|---|---|---|---|---|---|---|
| `fondo` | `#1a100b` | `#1e1119` | `#0e1912` | `#0e0f16` | `#091824` | `#0c0f16` |
| `ventana` | `#261710` | `#2a1923` | `#15241b` | `#161721` | `#0e2434` | `#141820` |
| `boton` | `#352217` | `#392531` | `#203227` | `#222330` | `#183448` | `#1f252f` |
| `boton_hover` | `#442c1f` | `#4c3242` | `#2b4234` | `#2c2e3c` | `#20435b` | `#292f3b` |
| `encabezado` | `#4d2d23` | `#4a2839` | `#25402f` | `#282a4a` | `#0e415f` | `#202e47` |
| `borde_sutil` | `#543c30` | `#563c4c` | `#344e3f` | `#363849` | `#2d4d64` | `#323947` |
| `vidrio` | `#22140d` | `#261620` | `#121f17` | `#12131b` | `#0c1f2d` | `#10131a` |
| `vidrio_elevado` | `#2f1d14` | `#36202e` | `#1b2c22` | `#1a1b26` | `#122c3e` | `#181d25` |
| `velo` | `#110906` | `#150a11` | `#070f0a` | `#07080e` | `#050f17` | `#06080d` |
| `sombra` | `#0a0402` | `#0c0509` | `#030705` | `#04040a` | `#03080e` | `#030409` |
| `tinte` | `#fff3eb` | `#fdebf3` | `#effbf1` | `#f1f2ff` | `#ebf7fd` | `#edf4ff` |
| `texto_vivo` | `#fff8f3` | `#fef7fa` | `#f5fef6` | `#f5f6ff` | `#f3fafe` | `#f2f7ff` |
| `texto_fuerte` | `#faf1eb` | `#faf1f5` | `#f0f8f1` | `#f1f2fa` | `#edf6fb` | `#eff3f9` |
| `texto` | `#ece3dc` | `#f2e3ea` | `#dfeae1` | `#e0e2ee` | `#dbe9f1` | `#dee3ed` |
| `texto_secundario` | `#bcaca1` | `#c9aab7` | `#a7baaa` | `#a6a8b8` | `#9ab9c9` | `#a3aab6` |
| `texto_tenue` | `#8b7b6f` | `#977786` | `#77897a` | `#767884` | `#688b9c` | `#737983` |
| `acento` | `#f49353` | `#f06c97` | `#57da92` | `#9798f9` | `#42cde5` | `#5c9eff` |
| `acento_hover` | `#feab72` | `#ff87ae` | `#76e8a8` | `#acaeff` | `#72dbec` | `#7fb3ff` |
| `acento_pulsado` | `#dd7b3a` | `#d95581` | `#3dc078` | `#8382e2` | `#07b6d1` | `#4688e8` |
| `acento2` | `#ffd98c` | `#ffcca1` | `#e5ec7a` | `#d4d8fc` | `#8df0da` | `#cbbbff` |
| `sobre_acento` | `#1a100b` | `#1e1119` | `#0e1912` | `#0e0f16` | `#091824` | `#0c0f16` |
| `enlace` | `#59d2e9` | `#c7a9fd` | `#62d6f5` | `#64d1d7` | `#fb9685` | `#67d2cc` |
| `visitado` | `#ee8b8f` | `#d88bd1` | `#cfa0e8` | `#d297cc` | `#be9df9` | `#d993ca` |
| `exito` | `#68d89b` | `#68d89b` | `#68d89b` | `#6ccd83` | `#68d89b` | `#6ccd83` |
| `aviso` | `#ffca6a` | `#ffca6a` | `#ffca6a` | `#f9b64f` | `#ffca6a` | `#f9b64f` |
| `error` | `#f26b7a` | `#f26b7a` | `#f26b7a` | `#f06c65` | `#f26b7a` | `#f06c65` |
| `brillo_fin` | `#ffeed2` | `#ffe7d5` | `#f9f6c2` | `#e7eaff` | `#d6f8f8` | `#ece7ff` |
| `osd_inicio` | `#fffaf6` | `#fdf7f9` | `#f7fef8` | `#f9faff` | `#f5fbfe` | `#f7faff` |
| `osd_fin` | `#eae0d8` | `#ecd7e0` | `#dce9de` | `#dcdeef` | `#d5e7f1` | `#d9e0ed` |
| `especular` | `#fff6ef` | `#fef5f9` | `#f5fef6` | `#f5f6ff` | `#f3fafe` | `#f2f7ff` |
| `borde_vidrio` | `#fbefe7` | `#fce5ef` | `#edfaef` | `#f1f2ff` | `#e9f6fc` | `#edf4ff` |
| `isla` | `#140b07` | `#1a0e15` | `#09130d` | `#090911` | `#06121b` | `#070a10` |
| `chip_tablero` | `#1a0f0a` | `#21131c` | `#0e1912` | `#0c0d14` | `#091824` | `#0a0d13` |

| Paisaje | Lema (se muestra en el selector) | Lo que pone en el fondo (§3.6) |
|---|---|---|
| **Ámbar** | Miel y brasa sobre madera tibia. Hogar. | La última hora de sol |
| **Flor** | Rosa de alba y durazno entre bruma. Ternura. | Amanecer de primavera |
| **Bosque** | Esmeralda y luz dorada entre las hojas. Refugio. | Luz entre las hojas |
| **Mar** | Turquesa y espuma sobre azul hondo. Calma. | Horizonte abierto |
| **Cielo** | Azul y lavanda sobre pizarra nocturna. Alto y claro. | Aurora alta |

La fase **Noche** no tiene lema propio: es índigo y luz de luna sobre cielo de medianoche, y llega a cualquier paisaje al caer el sol, con más estrellas en el cielo.

#### 3.2.1 Paisaje del día

En Apariencia, «Paisaje»: **cambia cada día** (de fábrica) o **uno fijo**.

- **Cada día:** recorre los temas elegidos en orden (Ámbar → Flor → Bosque → Mar → Ámbar). Se pueden quitar paisajes de la vuelta.
- **Cuándo cambia:** a las 4:00, o en el primer desbloqueo después de las 4:00 si el equipo estaba en uso. Nunca a media sesión mientras se trabaja.
- **Cómo:** con el cambio de tema completo de §11, en un fundido de 600 ms. Avisa «Hoy: Bosque», con Deshacer (que deja el de ayer hasta mañana).

#### 3.2.2 La hora: día, atardecer, noche y amanecer

Cada token se calcula a partir de la paleta de día del paisaje y de la **altura del sol** (por la ubicación aproximada; sin ubicación, la salida a las 7:00 y la puesta a las 19:00 de la zona horaria).

| Fase | Altura del sol | Qué cambia (siempre en OKLCH, sin tocar la luminosidad) |
|---|---|---|
| **Día** | más de 6° | La paleta de día del paisaje, tal cual |
| **Amanecer y atardecer** | entre −6° y 6° | `acento` y `acento2` **giran su tono** hasta un 35 % hacia ámbar y coral (matiz 50°), conservando su croma: una mezcla directa pasaba por el gris en los paisajes fríos; `tinte`, `especular` y `borde_vidrio` se entibian hacia el matiz 60°. En el atardecer el cielo del fondo se vuelve naranja y rosa |
| **Noche** | menos de −6° | Los neutros (`fondo`, `ventana`, `vidrio`, `velo`, `isla`…) toman el matiz de la columna Noche al 30 %; los acentos pierden el 15 % de su croma y se mezclan un 15 % hacia los de Noche. Así cada tema guarda su color también de noche |

- **Degradado continuo.** Entre fases no hay saltos: la mezcla sigue a la altura del sol. Se recalcula **cada 15 minutos**, y cada paso se aplica con el fundido de 600 ms; un paso es tan pequeño que no se nota. Entre pasos nada se mueve (principio de reposo).
- **Qué sigue a la hora:** el shell, los bordes de Hyprland y kitty. GTK, Qt, SDDM, Plymouth, el cursor y las carpetas solo cambian con el paisaje, una vez al día.
- **Contraste:** el generador revisa cada paisaje en los 96 pasos del día (uno cada 15 min). Solo se acepta con «fallos de contraste: 0».
- Interruptor en Apariencia: «Los colores siguen la hora» (encendido de fábrica).

### 3.3 Dos variantes de acento por tema

Cambian solo `acento`, sus estados y `acento2`.

| Variante | Ámbar | Flor | Bosque | Noche (fase) | Mar | Cielo |
|---|---|---|---|---|---|---|
| 1 | Brasa `#f26b59 → #ffc48a` | Orquídea `#d284f2 → #ffb8d6` | Jade `#3ac8a4 → #b2eb93` | Ciruela `#c480d4 → #dcd1f4` | Laguna `#35c9c2 → #abeeb8` | Índigo `#838bf9 → #e9b7eb` |
| 2 | Miel `#ee9733 → #ecd877` | Durazno `#f58a76 → #ffd98a` | Lima `#9ed24d → #f0e07f` | Aurora `#5ad0ac → #d3d3fe` | Abismo `#46a6ef → #79e5eb` | Alba `#47b7f1 → #93e5e4` |

Las variantes se aplican a la paleta de día y pasan por la hora igual que la base. La fila Noche no se usa como paisaje.

Un paisaje nuevo se agrega al generador (tono, croma y acentos) y solo se acepta con «fallos de contraste: 0». La escalera de luminosidad no se toca.

### 3.4 Contraste mínimo (WCAG)

| Par | Mínimo |
|---|---|
| `texto` sobre `fondo`, `ventana` y `boton` | 4.5 |
| `texto_secundario` sobre `ventana` · sobre `boton` | 4.5 · 3.0 |
| `texto_tenue` sobre `ventana` | 2.5 |
| `acento` sobre `fondo` y `ventana` | 3.0 |
| `sobre_acento` sobre `acento` y sobre `acento2` | 4.5 |
| `enlace` sobre `ventana` | 4.5 |
| `exito`, `aviso` y `error` sobre `ventana` | 3.0 |
| `borde_sutil` sobre `fondo` | 1.4 |
| **Peor caso del vidrio:** `texto` sobre la barra (`vidrio` a 0.54) encima del cielo más claro del fondo (13 h, `#80b2d8`) | 4.5 |
| `texto_secundario` sobre un vidrio que flota encima de una ventana en blanco (§5.1, «toma cuerpo») | 3.0 |

Las seis paletas y sus variantes pasan con 0 fallos (medido en la referencia). Se comprueba con `tema/generar_paletas.py --revisar`.

### 3.5 Colores de los elementos

Las fichas de materias, proyectos y colecciones usan 12 colores, iguales en todos los paisajes, todos con luminosidad OKLCH 0.52 (la sigla blanca se lee con contraste de 5.2 o más):

| Arcilla | Ocre | Oliva | Salvia | Jade | Turquesa | Cielo | Índigo | Lavanda | Ciruela | Rosa | Ladrillo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `#9e502b` | `#8d5e02` | `#677008` | `#427935` | `#017c59` | `#087878` | `#05729e` | `#4f64ab` | `#7458a1` | `#8d4e88` | `#9d4966` | `#a14b42` |

Un elemento nuevo toma el siguiente color libre; se cambia en su formulario.

### 3.6 Fondo, Hyprland, cursor, carpetas y terminal por paisaje

| | Ámbar | Flor | Bosque | Noche (fase) | Mar | Cielo |
|---|---|---|---|---|---|---|
| Cinco tonos, de claro a hondo (solo para la lámina de `generar_paletas.py --revisar`) | `#e3b47d` `#d78951` `#b36139` `#7c3e2f` `#44241f` | `#f2a0bc` `#c96ea3` `#824b8c` `#47346d` `#23214a` | `#78d1c0` `#46b68c` `#318f5a` `#2f5f32` `#20341b` | `#cdafec` `#a090e3` `#7070bf` `#414e84` `#222d47` | `#82c7f0` `#25afd2` `#008a9b` `#005f63` `#023536` | `#b5b7f7` `#7e9be9` `#4b7bc0` `#245682` `#153045` |
| Tinte del cielo (fuerza) | `#c96a35` (0.00) | `#a85c9e` (0.16) | `#4b8660` (0.12) | `#4f5279` (0.22) | `#305673` (0.16) | `#86a2c0` (0.08) |
| Borde activo (45°) · inactivo · sombra | `acento → acento2` · `encabezado` · `fondo` alfa `88` | igual | igual | igual | igual | igual |
| Cursor (24 px) | Bibata-Modern-Amber | Amber | Ice | Ice | Ice | Ice |
| Carpetas de Papirus | `orange` | `pink` | `green` | `violet` | `cyan` | `indigo` |

- **Columna Noche:** de ella solo se usan los tonos y el tinte del cielo como destino de la fase de noche; su cursor y sus carpetas no se usan.
- **El fondo** es abstracto (§6.5): sale de la paleta del tema (`encabezado`, `acento`, `acento2`, `enlace`, `visitado`, `brillo_fin`), no de dibujos. Los cinco tonos sirven a las miniaturas y a Plymouth.
- **Tinte del cielo:** el cielo se mezcla con el tinte en la fuerza indicada, más de noche: fuerza × (0.55 + 0.45 × (1 − luz del día)).
- **Terminal (kitty):** cada color ANSI es lo que su nombre promete (1 rojo, 2 verde, 3 amarillo, 4 azul, 5 magenta, 6 cian), calculados en OKLCH: rojo (0.66, 0.15, 28), verde (0.72, k + 0.01, 140), amarillo (0.80, 0.13, 85), azul (0.70, k, 250), magenta (0.70, k, 330), cian (0.75, 0.09, 195), con `k` = 0.10 en los paisajes cálidos (Tierra y Pradera) y 0.11 en los fríos (Bosque, Mar y Montaña); los brillantes suben L 0.08 y bajan C 0.01. `color0` = `ventana`, `color8` = `borde_sutil`, `color7` = `texto`, `color15` = `texto_fuerte`; fondo `fondo`, cursor `acento`, selección `acento_pulsado`.

---

## 4. Letra

| Uso | Fuente | Tamaño (px lógicos) | Peso |
|---|---|---|---|
| Reloj del bloqueo | Nunito | 92 | 700 |
| Saludo de Inicio | Nunito | 30 | 700 |
| Título de estado vacío | Nunito | 21 | 700 |
| Título de panel | Nunito | 17 | 700 |
| Texto de lista y controles | Nunito | 14 | 400 / 600 |
| Texto base (11 pt) | Nunito | 14.7 | 400 |
| Metadatos | Nunito | 12 | 400 |
| Teclas dibujadas | Nunito | 10.5 | 600 |
| Pregunta de llegada («¿Qué haremos hoy?») | Nunito | 48 | 800 |
| Código, terminal, glifos | JetBrainsMono Nerd Font | — | — |

- **Cifras siempre tabulares** (`font.features: { "tnum": 1 }`) en relojes, porcentajes y contadores, para que no bailen.
- Paquetes: `ttf-nunito` (oficial) y `ttf-jetbrains-mono-nerd`.
- La escala se fija en estos ocho tamaños; ningún componente inventa otro.

---

## 5. Material: vidrio con luz

### 5.1 Capas de una superficie de vidrio (`Vidrio.qml` › `VidrioCapas.qml`), de abajo arriba

1. **Relleno:** `vidrio` con `alfaVidrio`, o `vidrio_elevado` con `alfaElevado` (§5.2), sobre el desenfoque de Hyprland. **Lo que flota es esmerilado** (elevado y flotante: paneles, menús, avisos, indicadores, buscador, tarjetas): `vidrio_elevado` con `alfaTraslucido`, algo más de la mitad de relleno, para que el fondo desenfocado se vea a través; encima, un **velo lechoso** parejo (`especular` 0.05: esmerilado, no vidrio claro) y un **tinte** horizontal con los colores del tema (`acento` 0.10 → `acento2` 0.05 → `brillo_fin` 0.07, por `luz`).
   **Toma cuerpo solo sobre lo claro** (`Detras.qml`, `claridad.js`): el esmerilado se midió sobre los fondos de Aunori, y encima de una página en blanco la letra secundaria quedaba en 1.9. Al abrirse un panel, un menú, un aviso, la tarjeta del asistente o la lateral desplegada, si hay ventanas en ese escritorio se toma una muestra mínima de la zona (unos puntos, 23 ms, nunca se guarda) y el relleno sube lo justo —hasta 0.92— para conservar 3:1. Sobre algo oscuro, o sin ventanas, el vidrio es el de siempre. No es un ajuste ni cambia la transparencia elegida.
2. **Borde de 1 px:** `borde_vidrio` a 0.16, o `acento` a 0.55 si está activa. En el esmerilado lo reemplaza el **contorno de luz**: 1 px de `especular` todo alrededor, en diagonal suave, 0.46 arriba → 0.14 → 0.08 → 0.26 abajo (el borde atrapa la luz arriba y la devuelve abajo), y por dentro una **banda de refracción** de 4 px (`especular` 0.10 → 0.025 → 0.06). Con el puntero encima, ×1.25. Con alto contraste, el borde de siempre.
3. **Filo especular superior (1 px):** degradado horizontal transparente → `especular` con alfa `brillo` → transparente, recortado `radio × 0.55` a cada lado. Con el puntero encima o activa sube a `min(0.48, brillo × 1.65)`.
4. **Reflejo inferior (solo elevado, 1 px):** transparente → `acento2` con alfa `brillo × 0.45` → transparente.
5. **Velo de luz (solo elevado):** degradado vertical de `tinte` mezclado con 35 % de `acento`, a 0.10 arriba, a transparente al 45 % de la altura: la luz de la escena entra por arriba con el color del tema.
6. **Filo de luz (solo elevado, 1 px arriba)**, como el borde de las cintas del fondo y multiplicado por `luz`: 4 % `acento2` 0 · 28 % `acento2` 0.50 · 50 % `brillo_fin` 0.80 · 72 % `acento` 0.50 · 96 % `acento` 0. Su luz se derrama dos píxeles hacia dentro (al 32 % y al 12 %).
7. **Luz del puntero** (§6.1).
8. **Sombra (solo flotante), en dos capas:** la **amplia**, `sombra` a 0.40, desenfoque de 30 px, 10 px hacia abajo, separa la superficie del fondo; la **de contacto**, `sombra` a 0.34, desenfoque de 7 px, 2 px hacia abajo, la asienta. Las dos se **recortan con la forma del vidrio**: solo existen por fuera. Debajo se veían a través y lo volvían sólido (y una sombra hecha copiando el relleno lo pintaba dos veces: al 92 % quedaba al 99 %). Estáticas. Las ventanas que las llevan dejan sitio alrededor para que nunca se corten contra su borde: con menos, se ve un recuadro. La amplia pide 28 px a los lados, 18 arriba y 38 abajo; la barra y la barra lateral, que viven pegadas a su ventana, llevan la amplia recogida (`sombraCorta`: 0.30, 12 px, 3 px hacia abajo), que pide 14. Donde la ventana llega a la orilla de la pantalla no hace falta. El revisor lo calcula en cada superficie («sombra cortada», `11` §3).

Todas las capas son estáticas: rectángulos con degradado. Nada de efectos en bucle. En Modo lite, el mismo dibujo sale en una sola pasada (§5.5).

### 5.2 Niveles de efectos

Se eligen en Ajustes › Apariencia («Luz y movimiento»). `fuerte` es el preferido.

| Nivel | `alfaVidrio` | `alfaElevado` | `halo` | `brillo` | `borde_vidrio` | Factor `luz` |
|---|---|---|---|---|---|---|
| `fuerte` | 0.28 | 0.54 | 0.24 | 0.30 | 0.16 | 1.0 |
| `equilibrado` | 0.54 | 0.62 | 0.17 | 0.22 | 0.16 | 0.75 |
| `suave` | 0.66 | 0.74 | 0.09 | 0.13 | 0.16 | 0.5 |
| `ninguno` | 0.96 | 0.97 | 0 | 0 | 0.12 | 0 |

- **Transparencia, una sola para todo** (Ajustes › Apariencia › Transparencia, de 0 a 40, de fábrica 32: el número es el de las ventanas inactivas). Cada papel tiene la suya de fábrica (tabla de abajo) y el control las mueve juntas, en proporción: con 32 quedan como en la tabla; con 0, todo opaco. Los alfas de cada nivel son el **piso**: el vidrio nunca queda más transparente que `alfaVidrio` (barra lateral y tarjetas), `alfaVidrio − 0.08` (barra y muelle) ni `alfaElevado` (lo elevado que no flota). El **esmerilado** usa `alfaTraslucido = máx(alfaElevado del nivel, alfaElevado − 0.25)`, hasta 0.97: con `fuerte`, de 0.75 (transparencia 0) a 0.65 (40); con `ninguno`, opaco. **Sin desenfoque detrás** (con el desenfoque apagado; el modo juego ya no lo apaga), el esmerilado toma `alfaElevado` y la barra, la lateral y los widgets, al menos 0.62: sin desenfoque, el vidrio claro deja leer mal lo de encima. El shell lo pregunta a Hyprland tras cada cambio de escritorio o de ventanas.

| Papel | Transparencia de fábrica |
|---|---|
| Ventana activa | 5 |
| Ventanas inactivas | 32 |
| Menús, paneles, avisos y Ajustes | 8 |
| Barra lateral y tarjetas de Inicio | 62 |
| Barra superior y muelle | 62 |
- **Regla anti-apagado:** el nivel pasa solo a `ninguno` con movimiento reducido o en batería con 20 % o menos. **Nunca** por temperatura o por perfil de ahorro estando conectado.
- Con `ninguno` o movimiento reducido no hay partículas, inclinación, halos ni barridos, y el fondo se queda quieto.

### 5.3 Desenfoque de Hyprland

```lua
blur = { enabled = true, size = 5, passes = 2, new_optimizations = true, ignore_opacity = true,
         xray = false, noise = 0.015, contrast = 1.04, brightness = 0.96, vibrancy = 0.16 }
```

Ligero a propósito: con 8 × 3, a través de una ventana al 70–80 % el paisaje se volvía un tinte liso y la transparencia no se notaba; con 5 × 2 se ven el sol, las cintas y las ventanas de atrás, el texto sigue nítido y el vidrio esmerilado de lo que flota se siente esmerilado (con 4 × 2 quedaba algo claro).

Las ventanas de apps no se desenfocan (regla `aunori-sin-desenfoque`, salvo Ajustes): son transparentes, sin esmerilar; el desenfoque es solo del vidrio del shell. Cada capa del shell lleva `blur = true` e `ignore_alpha = 0.20`, y `no_anim = true` (las anima QML, para no animar dos veces). Excepción: la vista de grupos entra con `fade`. Los avisos también los anima QML (bajan desde la barra, 04 §5.1).

### 5.4 Qué superficie lleva qué

| Superficie | Material |
|---|---|
| Barra superior, barra lateral y muelle | Vidrio (capas 1–4 y 7) |
| Isla central de la barra | `isla` a 0.56 con borde `borde_vidrio` a 0.16 |
| Tarjetas y widgets de Inicio | Vidrio, con inclinación |
| Chips y botones sobre el fondo de Inicio | `chip_tablero` a 0.47 (0.67 con el puntero) |
| Paneles de la barra (Centro de control, Calendario, Notificaciones, Atajos, banners) | Vidrio elevado completo (1–8) |
| Editor de Inicio | Vidrio elevado completo, radio 26 px |
| Capas centradas (Ajustes, Todas las apps, formularios) | Vidrio elevado completo sobre `velo` |
| Menús y avisos | Vidrio elevado completo (transparencia de §5.2) |
| Recorrido de primer uso | Tarjeta de vidrio elevado; el resto, `sombra` a 0.62 |
| Ventanas de apps | Transparentes **sin desenfoque** (lo de atrás se ve tal cual; solo el vidrio del shell y Ajustes se desenfocan): con el ajuste de fábrica, 32, las inactivas al 68 % de opacidad y la activa al 95 %, kitty incluida (opaca por dentro); video, juegos, diseño y pantalla completa siempre opacos |

### 5.5 El vidrio del Modo lite (`VidrioLite.qml`)

El mismo vidrio, dibujado de una vez, para que un equipo modesto no pierda el aspecto de Aunori (§6.6):

- **Esmerilado ya hecho.** `Borroso.qml` toma el fondo de cada pantalla **una sola vez**, cuando cambia, lo reduce a 160 puntos de ancho y lo desenfoca ya chico (unos 57 KB en memoria). El vidrio estira la parte que le toca (`Lite.zona`): al dibujarlo no se desenfoca nada, ni lo hace Hyprland. Detrás se ve el fondo, no las ventanas; por eso el vidrio sí tapa la letra de lo que haya debajo.
- **Una sola pasada.** Relleno, velo lechoso, tinte, contorno de luz, filo y una sombra salen de la misma cuenta (`comun/shaders/vidrio.frag`), en lugar de siete rectángulos y dos sombras desenfocadas encimados. La transparencia es la que la persona eligió, con el nivel de efectos de Ajustes (`Tema.efVidrio`).
- **La sombra** es una, dibujada con la distancia al borde y sin desenfoque: pide 24 px alrededor (14 la recogida).
- **No sigue al puntero:** pasar por encima no lo vuelve a dibujar.
- Con alto contraste, el de capas de siempre, casi opaco. Mientras el fondo borroso no está listo (los primeros segundos), y si un shader falla, casi opaco también.

---

## 6. Luz y profundidad

### 6.1 Luz del puntero (`Halo.qml`)

| Parte | Forma | Color | Movimiento |
|---|---|---|---|
| Halo interior | Radial de 140 px | `acento` con el alfa `halo` del nivel | Sigue al puntero en 150 ms (suavizado). Al pulsar crece 1.8× en 80 ms y vuelve en 220 ms con `aunori-calma` |
| Filo encendido | Radial de 160 px recortado al borde de 1 px | `brillo_fin` a 0.75 × `luz` | Igual; aparece en 450 ms |
| Estela | Hasta 6 puntos de luz detrás de la pieza arrastrada, cada uno más chico y tenue | `acento2` a 0.35 × `luz`, bajando a 0 | Cada punto se apaga en 220 ms con `aunori-sale`; nada queda al soltar |

Al arrastrar, el halo acompaña a la pieza.

### 6.2 Profundidad por niveles

| Nivel | Qué hay | Sombra |
|---|---|---|
| 0 · Fondo | Fondo dinámico | — |
| 1 · Anclado | Barras, muelle, tarjetas de Inicio | Ninguna (vidrio) |
| 2 · Elevado | Paneles, banners, menús, editor | Sombra flotante |
| 3 · Centrado | Ajustes, Todas las apps, formularios (sobre `velo`) | Sombra flotante |
| 4 · Sistema | Permisos, Confirmar pantallas, menú de apagado, recorrido | Velo completo |

Una superficie nunca tapa a otra de su mismo nivel; abrir una cierra la anterior.

### 6.3 Inclinación de los widgets

`rotateX = −8 × dy`, `rotateY = 8 × dx` (`dx`, `dy` de −0.5 a 0.5 dentro del widget), máximo 4°. Perspectiva 900 px, elevación 2 px. Sigue al puntero en 80 ms y vuelve a plano en 450 ms con `aunori-entra`. No en el modo editar, con movimiento reducido ni con `ninguno`.

### 6.4 Sin reloj en Inicio

No hay reloj grande en Inicio: la hora la da la isla de la barra y el fondo queda a la vista.

### 6.5 Fondo de luz

El fondo es **luz, color y forma**, nada figurativo: un cielo en degradado del tema sobre un fondo hondo; cuatro **orbes** de luz difusa (acento, acento2, enlace y una mezcla con visitado) que derivan con periodos de 3 a 8 minutos; dos **cintas de luz** finas que cruzan de lado a lado (una de `acento2` a `acento`, otra de `acento` a `enlace`): cuerpo suave y dos filos brillantes, más finas y con los filos más vivos donde se tuercen de canto; ondulan como una **marea en calma**, con periodos de dos a tres minutos; **brillos** que flotan (polvo fino y unos pocos grandes y desenfocados, en tres capas a distinta velocidad para dar profundidad), más juntos cerca de la onda, que derivan despacio, se mecen y aparecen y se desvanecen cada uno a su ritmo; y **el sol**, que cruza el cielo con la hora: sale a la izquierda a las 7:00 y se pone a la derecha a las 19:00, con su altura según el sol real; de noche lo sustituye la luna, con unas pocas estrellas que apenas titilan. En el amanecer y el atardecer sube del horizonte una luz tibia. De noche el cielo es el color hondo del propio tema, no un azul común a todos. Viñeta suave y un grano fijo contra el bandeado. Todo en un shader (`shell/superficies/fondo/shaders/luz.frag`).

**El aliento de cada tema.** Encima del cielo, cada tema respira a su manera, para que transmita su emoción (§3.2) y nunca se parezca a otro:

| Tema | Emoción | Aliento |
|---|---|---|
| **Ámbar** | Hogar | Brasas de luz en `acento` y `acento2` que suben muy despacio (más juntas abajo, en tres capas) desde un charco de sol abajo a la izquierda |
| **Flor** | Ternura | Destellos alargados que caen como pétalos, sin prisa y girando apenas, sobre una franja de bruma rosada cerca del horizonte; alguno lila (`enlace`) |
| **Bosque** | Refugio | Rayos de luz entre las hojas que bajan desde donde está el sol y se mecen con periodos de uno a dos minutos; motas doradas que solo brillan al cruzar un rayo y luz moteada abajo |
| **Mar** | Calma | Un horizonte al 66 % del alto: debajo, el agua refleja el cielo (más honda abajo), olas largas de luz con espuma en trozos y un camino de destellos bajo el sol o la luna. El astro baja hasta tocar el horizonte y se esconde tras él |

**El viento.** El aliento no está siempre lleno: casi siempre hay calma, con unas pocas brasas, pétalos o motas y el polvo de brillos más tenue. Cada uno a cuatro minutos (`racha` en `04` §3.2, entre 1 y 3.2 veces) llega algo distinto: cuatro de cada diez veces, una **racha** en que van apareciendo una a una hasta llenarse (y en el Mar, más espuma y destellos); tres, **viento**: las partículas que haya se van de lado, giran, las cintas corren y se mecen, los rayos del Bosque se balancean; y tres, **nada**. Dura unos 9 s (±40 %), llega en 2.6 s y se calma en 5.6 s, con `aunori-calma`. Al abrirse una ventana, la mitad de las veces y nunca dos seguidas (25 s), un soplo corto. Nada salta: lo que el viento empuja se acumula y las partículas aparecen y se van fundiéndose. Sin rachas y siempre llenos: «¿Qué haremos hoy?», la vista previa de cada tema y la foto del bloqueo y de la entrada. Con movimiento reducido o efectos `ninguno`, calma.

Con aliento, **el cielo es el del tema**: hondo arriba (`fondo` con un 35 % de `encabezado`), `encabezado` en medio y el horizonte encendido (`encabezado` con un 30 % del acento); al salir y al ponerse el sol, el horizonte se enciende con el color del ocaso (el acento con la luz tibia; en el Mar, su coral) y de noche todo se vuelve hondo. Las cintas del estilo quedan discretas (al 52 %) y suben un 10 % del alto, los orbes bajan al 40 % y el polvo de brillos de los estilos a la mitad: el aliento es lo que se ve. Cielo, que ya no se ofrece, conserva la constelación de partículas suaves de antes. Al cambiar de tema, la escena vieja se funde con la nueva (como cualquier cambio del fondo).

**Estilos** (Ajustes › Apariencia › Estilo del fondo, clave `estilo_fondo`): la forma de la luz; el tema pone los colores y su aliento.

| Estilo | Forma |
|---|---|
| **Seda** (de fábrica) | Dos cintas de luz finas con filos brillantes y polvo de brillos: lo descrito arriba |
| **Velo** | Velos verticales de seda translúcida, con pliegues finos y brillos que ascienden |
| **Flujo** | Tres cintas de luz en corriente diagonal sobre una lámina traslúcida, con brillos a favor de la corriente |
| **Bruma** | Una nebulosa de luz aterciopelada, hilos finísimos y una constelación de brillos |
| **Imagen propia** | Una imagen elegida por la persona, con un velo oscuro suave para que el vidrio se lea |

Al cambiar de estilo, una ola de luz cruza la pantalla en 1.85 s: disuelve el estilo anterior mientras dibuja el nuevo. Con **imagen propia**, «Sacar colores de la imagen» (`imagen_paleta`) gira los matices del tema hacia los de la imagen y conserva sus luminosidades y contrastes medidos (siempre oscuro); alcanza a las apps y al teclado RGB.

**Clima** (`clima_fondo`): automático (el clima real, si hay ubicación), sin reactividad, o fijo en soleado, nublado o lluvioso. Es solo luz: con sol, más luz alrededor del sol; con nubes, lluvia o tormenta, una bruma de luz vela el cielo, el sol se apaga un poco y el cielo pierde color; la tormenta añade un pulso lento de luz dentro de la bruma. Nunca se dibujan nubes, gotas ni rayos.

**Atmósfera por entorno** (`atmosfera_entorno`, de fábrica sí): el fondo toma un matiz suave del color del entorno o elemento activo.

No sigue al puntero. Mientras se ve (Inicio o un escritorio sin ventanas) su tiempo avanza 30 veces por segundo según el reloj real. Con dos pantallas, solo en la que se usa (la del puntero o el foco); la otra se queda quieta. No se congela de golpe: al dejar de verse se frena en `atmosfera` (900 ms, `calma`) y al volver arranca igual de suave; una racha de viento a medias espera donde iba. Con el cargador se pinta a resolución completa; con batería, al 75 % y ampliado con suavizado (la imagen para el bloqueo siempre sale completa). Con ventanas encima, con el perfil Ahorro, con movimiento reducido o sin efectos, se queda quieto. Interruptor: «Fondo vivo» (clave `profundidad`). Las miniaturas de los temas son este mismo fondo, quieto, a mediodía.

### 6.6 Modo lite

Lo mínimo para la gráfica, para cualquier equipo modesto, sin dejar de parecer Aunori: vidrio ya dibujado (§5.5) y animaciones de **pocos cuadros contados** (`04` §5.5), en vez de los 60 a 90 que dibuja una a la frecuencia del monitor. Interruptor en Ajustes › Apariencia › Efectos y mosaico en el Centro de control (clave `lite`). No es el perfil Máximo rendimiento (`08` §3.1): ese da toda la potencia al procesador; el Modo lite quita trabajo visual.

| Dónde | Qué apaga |
|---|---|
| Hyprland | Animaciones (`animations.enabled = false`), desenfoque y sombras; ventanas opacas (la transparencia vale 0: nada que mezclar). Cambiar de escritorio y mover una ventana sigue siendo de golpe: cada cuadro de esas animaciones repinta la pantalla entera |
| Shell | Todo tiempo de `tiempos_ms` vale 0 (salvo `deslizador_envio`, que es el ritmo de envío y no una animación); efectos en `ninguno` (sin halos, inclinación ni brillos que se mueven); movimiento reducido (sin partículas ni bucles); fondo quieto, con un shader sin la ola entre estilos (`luz-quieta.frag.qsb`); el indicador de volumen y brillo, sin luz animada; el reloj de un aviso avanza en veinte pasos |

**Una sola ventana, del tamaño justo** (`superficies/paneles/Colgadas.qml`). Hyprland repinta la pantalla entera cada vez que una capa sale, se va o cambia de tamaño. En Modo lite, los paneles, Todas las apps, el menú de clic derecho, el indicador y los avisos de cada pantalla van en **una** ventana emergente que cuelga de la barra (`Lite.barras`) y mide lo que ocupa lo abierto: al abrir, cerrar o animar solo se repinta esa caja. Sus reglas:

- **Cerrada mide 1 × 1**, vacía y sin foco (un campo de texto con el foco seguiría dibujando su cursor). Y así se queda: quitarla repinta toda la pantalla, y volver a crearla cuesta más que abrir un panel. Solo se va cuando algo pasa a pantalla completa.
- **Solo cambia de sitio en blanco:** Hyprland la mueve en el acto, con el dibujo anterior. Al pasar de un panel a otro, o al abrir algo con un aviso ya puesto, antes sale un cuadro vacío.
- **Una y no cinco:** cada ventana, aun vacía, ocupa memoria (unos 8 MB).
- **Con algo a pantalla completa**, Hyprland esconde la barra y lo que cuelga de ella: ahí cada cosa sale en su capa de siempre, de golpe (`Lite.cuelga`).

**La regla: el Modo lite nunca gasta más que antes.** Todo cambio suyo se mide antes y después (`11` §4) y lo que suba el consumo se queda fuera.


- **Se pone solo** con batería al 20 % o menos o en el perfil Ahorro de batería (el árbitro lo anota en `energia.json` como `modo_lite`, `08` §3.3); Hyprland lo sigue al cambiar. En Ajustes se dice por qué está encendido.
- **Equipo modesto** (menos de 6 GB de memoria o 4 hilos o menos): la primera detección (`hardware.json`, `10`) lo deja encendido; después manda lo que se elija en Ajustes.
- Todo lo demás funciona igual; al apagarlo vuelve todo.
- **Nada se anima, ni en pasos,** con batería al 20 % o menos, con movimiento reducido ni encima de un juego (`Tema.conPasos`).
- **Encima de un juego** el shell deja de animar como aquí (`Tema.sinMovimiento`), solo mientras el juego está a la vista en la pantalla que se usa (`08` §3.2).

---

### 6.7 Modo simple

Menos cosas a la vista, para quien quiere un escritorio callado. **Apagado de fábrica y no quita nada:** cada cosa sigue a un toque, y al apagarlo todo vuelve como estaba. Interruptor en Ajustes › Apariencia › Efectos (clave `simple`).

| Dónde | Qué cambia | Dónde queda lo demás |
|---|---|---|
| Barra | La derecha va siempre en su nivel mínimo (`05` §2.5): red, sonido, batería y avisos | En el menú «Más» |
| Inicio | Los tres primeros widgets, en el orden que puso la persona | «Ver todo», abajo; al editar se ven todos |
| Inicio | «Editar Inicio» y las filas para agregar solo se ven al acercar el puntero o al escribir. Su lugar no cambia: nada salta. Con la lista vacía, la fila sigue a la vista | Clic derecho, dejar presionado o Super + E |
| Fondo | Solo el cielo del tema y su luz difusa, quieto: sin cintas, disco del sol, agua ni partículas (`calma` en `luz.frag`). Con imagen propia, la imagen | — |
| Vidrio | Efectos en «Suave», o «Ninguno» si así se eligió | — |

No es el Modo lite (§6.6): ese quita trabajo a la gráfica, este quita ruido a la vista. Se pueden usar juntos.

## 7. Formas y espacios

| Qué | Valor |
|---|---|
| Ventanas de Hyprland | Radio 24, `rounding_power` 4.0, borde 2 px degradado `acento → acento2` a 45°, huecos 7 (dentro) y 12 (fuera), sombra `fondo` alfa `88`, alcance 12, potencia 3 |
| Barra lateral | Zona reservada 72 px |
| Muelle | Zona reservada 78 px |
| Paneles | Radio 22 (los de la barra, 26), margen interior 20, separación entre bloques 14 |
| Editor de Inicio | Radio 26 |
| Botones | Alto 32 (mini 26), radio = mitad del alto |
| (+) transparente | Caja 46, radio 27 % |
| Menú de apagado | Botones circulares de 82 |
| **Cuadrícula** | Todo margen, separación y tamaño es múltiplo de 4 px |

### 7.1 Escala de pantalla y texto grande

Con la escala 2.0 la pantalla mide 1280 × 800 lógicos. Con Accesibilidad › Tamaño del texto, la letra crece hasta 130 %. **Ningún texto se sale de su caja, se corta a la mitad ni se encima.** Las reglas:

- **Las cajas pensadas para la letra al 100 % crecen con ella:** `Tema.ancho(px)` (paneles, avisos, recorrido, selector de entornos, tarjeta, buscador, barra de Ajustes, fichas del editor). Nunca pasan del ancho de la pantalla.
- **Un control que no cabe se acomoda, no se sale:**
  - el Segmentado pasa a varias filas si no cabe en `anchoMax` (en una Fila de Ajustes lo da la fila);
  - una fila de Ajustes o de redes baja su control debajo del título;
  - el editor achica los paisajes antes que los efectos.
- **Lo que se desplaza se desvanece en el borde** (`MascaraBordes`) en vez de cortar un widget contra el muelle. Inicio muestra una flecha cuando hay más abajo.
- **«…» solo donde es lo normal:** nombres de juegos, de redes, pistas de campos largas, la descripción de una tarjeta. Un nombre de Ajustes, un estado («Conectado») o un título de Centro de control se leen enteros.
- **Íconos nítidos:** se decodifican a un múltiplo potencia de dos de su tamaño (al menos 128 px) con mipmap, para que `QIcon` elija siempre el recurso de alta resolución y quede nítido en 1.0, 1.6, 2.0 y con la lupa (`IconoImagen`, `IconoApp`).
- **Cómo se revisa:** `pruebas/f03-tema/revisar_diseno.py` en escala 2.0, al 100 % y al 130 %, con Ajustes junto a otra ventana; el revisor no debe encontrar nada «fuera de su caja», «recortado» ni «encimados».

---

## 8. Controles

### 8.1 Botones

| Tipo | Fondo | Texto | Borde y sombra |
|---|---|---|---|
| Principal | `acento → acento2` a 135° | `sobre_acento` | Borde `tinte` a 0.30, sombra 0 4 16 de `acento` a 0.38, filo interior blanco a 0.30 |
| Secundario | `tinte` a 0.06 (0.12 con el puntero) | `texto_fuerte` | Borde `tinte` a 0.13 |
| Peligro | `error →` (`error` con 60 % de blanco) a 135° | `sobre_acento` | Como el principal, con `error` |
| Desactivado | El de su tipo a 0.45 de opacidad | — | Sin sombra |

**Foco de teclado (todos los controles):** anillo de 2 px de `acento2` más halo de 4 px de `acento` a 0.20.

### 8.2 El (+) transparente, la (−) y el ⚙

- **(+):** fondo `tinte` a 0.06, borde `tinte` a 0.20, opacidad 0.62. Con el puntero: opacidad 1, fondo `tinte` a 0.14, anillo de `acento2` a 0.45 y resplandor de 18 px de `acento` a 0.45 × `luz`. Ícono en degradado. Etiqueta al pasar el puntero, o fija si es la pista de un estado vacío («Fija aquí las apps»).
- **(−) y ⚙** (solo en el modo editar): círculos de 24 px, 8 px fuera de la esquina. (−) arriba a la izquierda, degradado `error →` blanco al 40 %; ⚙ arriba a la derecha, `tinte` 0.34 → 0.14. Con el puntero, escala 1.15.

### 8.3 Interruptor

Pista 38 × 22 de `tinte` a 0.12, borde `borde_vidrio` a 0.13. Perilla de 16 px, degradado blanco → `tinte` 0.8. Encendido: la pista toma el degradado principal y la perilla se desliza 16 px en 300 ms con `aunori-entra`.

### 8.4 Segmentado, pestañas y chips

- **Segmentado:** fondo `tinte` a 0.07, radio 12, botones de 28. El elegido lleva el degradado principal a 0.85; un indicador se desliza entre opciones. Si no cabe, pasa a varias filas (§7.1).
- **Pestañas:** alto 32, radio 16, ícono en degradado. La elegida: `acento` 0.28 → `acento2` 0.18 con anillo interior de `acento2` a 0.35.
- **Chips:** alto 32 (filtros 26), borde `borde_vidrio`; el elegido, relleno de `acento` a 0.26 con borde de `acento` a 0.55 y letra 700 (un anillo se confundía con el foco).

### 8.5 Deslizadores (volumen y brillo)

Cápsula de 38 px de alto (radio 19). El relleno es otra cápsula que crece con la punta redonda y recorta su propia luz. Relleno en degradado: volumen `acento → acento2`, brillo `acento2 → brillo_fin`. Luz radial en la punta (70 × 61 px; 0.35 en reposo, 0.62 con el puntero, 0.90 al arrastrar), filo superior de 1 px. Arrastre en vivo (un envío cada 30 ms), clic en cualquier punto, rueda ±5.

**Su luz es serena, nunca chispas.** Al cambiar el valor, la punta se enciende (`hover`) y se apaga despacio (`onda_larga`, `aunori-calma`), y su **halo** (96 × 72 px, `brillo_fin` 0.55 → `acento2` 0.22 → 0) se derrama apenas fuera de la cápsula. Mientras se arrastra, el halo respira (`respirar`) y cuatro motas de luz viajan despacio hacia la punta. Al soltar, una franja ancha (120 px, blanco 0.26) recorre el relleno una vez en `barrido` y el halo se asienta con el pulso medido del toque (`04` §1.8).

### 8.6 Barras de datos

Recursos, batería, progreso de copias y descargas, calificaciones:
- **Pista:** 8 px, radio 4, `tinte` a 0.08, sombra interior de `sombra` a 0.6.
- **Relleno:** `acento → acento2` con resplandor de 10 px de `acento` a 0.55 × `luz`.
- **Barrido:** una franja blanca a 0.45 cruza el relleno en 1.2 s cuando cambia el valor y al entrar el puntero. **Nunca en bucle:** lo que se mide cada pocos segundos no barre en cada lectura (`barre: false`); el panel de Rendimiento, al abrirse, y el widget Sistema, al entrar el puntero.
- **Estados:** batería bajo 20 % o disco sobre 90 % → `aviso → error`; cargando → `exito`.

### 8.7 Campos de texto

Alto 36, radio 12, fondo `boton`, borde `borde_sutil`; con foco, borde `acento2` y el anillo de foco de §8.1. Error: borde `error` y el mensaje debajo, en `error`, diciendo qué hacer.

### 8.8 Teclas dibujadas

Para mostrar atajos: texto 10.5 px peso 600, separación 2 × 6, radio 6, degradado vertical `tinte` 0.20 → 0.07, borde `tinte` a 0.22, sombra 0 2 0 de `sombra` a 0.55. En la captura de combinaciones crecen a 14 px con radio 9.

### 8.9 Estados vacíos

Nunca texto suelto: tarjeta de vidrio con ícono en degradado (caja de 64, radio 20), título de 21 px, una línea que explica y de 1 a 3 botones (el primero, principal). Los textos exactos están en `09`.

### 8.10 La rueda del ratón

**Una muesca avanza siempre lo mismo**, con cualquier ratón y a cualquier velocidad: 100 px, como la terminal (en algo bajito, hasta el 60 % de su alto). Todo `Flickable`, lista o cuadrícula lleva dentro `Rueda {}` (`controles/Rueda.qml`), y lo que corre de lado, `Rueda { horizontal: true }`; lo revisa `pruebas/f06-barras/rueda.sh`. En el tope, o si todo cabe, la rueda pasa a lo que haya detrás. Sin movimiento (Modo lite, movimiento reducido) salta directo.

Lo que va de paso en paso (volumen, entornos, deslizadores) cuenta muescas enteras con `Muescas` (`comun/Muescas.qml`): una rueda de alta precisión manda cada muesca en ocho partes. El touchpad no usa nada de esto: sigue a los dedos.

---

## 9. Íconos

### 9.1 De sistema

- Propios, en `shell/iconos/*.svg`: lineales, 24 × 24, trazo 1.7, extremos redondeados.
- El instalador y el cambio de tema los escriben con su degradado (`brillo_fin → acento2 → acento`, de la esquina superior izquierda a la inferior derecha) en `~/.cache/aunori/iconos/<tema>-<variante>/`. Cero efectos en tiempo real.
- En los íconos de caja y el (+), resplandor de 5 px de `acento` a 0.35 × `luz`.
- Excepciones de un color: sobre un botón principal (`sobre_acento`) y en un estado (color del estado).

### 9.2 De apps y carpetas

Papirus-Dark, con las carpetas del color del tema (`papirus-folders`, por `aunori-raiz`; sin el módulo `raiz` conservan su color). Las apps conservan su ícono.

### 9.3 Perfil de energía

La cápsula de rendimiento de la barra dice el perfil con su ícono: `hoja` Ahorro de batería, `pulso` Normal, `rayo` Máximo rendimiento y `mando` Juego. En degradado, como los demás; en `aviso` cuando la CPU está muy caliente o al tope.

### 9.4 Fichas de elementos

Degradado a 160° del color del elemento (78 % con blanco → el color al 50 % → 78 % con negro). Sigla blanca, peso 700, tamaño 0.3 × el lado. Filo blanco de 1 px a 0.30 arriba, oscuro a 0.20 abajo, sombra 0 3 8. Con el puntero crece a 1.05. Su globo de pendientes mide 18 px, arriba a la derecha: vidrio elevado, o acento si uno es para hoy. En clase, una línea de 26 × 3 px abajo se llena con ella.

---

## 10. Sonido

Diez sonidos cortos y cálidos, generados al instalar (WAV 48 kHz, 16 bits, estéreo) como tema freedesktop en `~/.local/share/sounds/aunori/`:

| Evento | Carácter |
|---|---|
| `audio-volume-change` | Tic de madera (marimba corta) |
| `message-new-instant` | Campanita |
| `dialog-error` | Golpe sordo |
| `camera-shutter` | Obturador suave |
| `power-plug` · `power-unplug` | Dos notas, 440 → 587.33 Hz, y al revés |
| `device-added` · `device-removed` | Clic que sube · que baja |
| `battery-low` | Aviso grave |
| `suspend-error` | Aviso grave doble |

Se apagan en Ajustes › Apariencia y callan con No molestar. Las pruebas nunca los reproducen por las bocinas.

---

## 11. Cambiar de tema

Desde Editar Inicio › Tema y fondo, Ajustes › Apariencia, el cambio automático o `aunori apariencia paisaje <id>` y `aunori apariencia variante <0|1|2>`. Todas llaman a la misma acción.

**Cambio automático** (Ajustes › Apariencia › Cambio automático, clave `ritmo`):

| Modo | Qué hace |
|---|---|
| **Manual** (de fábrica) | Conserva el tema y el estilo elegidos; con «Cambia cada día» encendido, el cambio diario de §3.2.1 |
| **Ciclo del día** | Mañana (6–11 h) Mar con Velo · Día (11–15 h) Bosque con Flujo · Tarde (15–18 h) Ámbar con Seda · Atardecer (18–21 h) Flor con Seda · Noche (21–6 h) Mar con Bruma |
| **Cada hora** | Al empezar cada hora, otro tema y otro estilo, en orden y sin repetir el de la hora anterior |

Cada cambio automático usa el mismo fundido que un cambio a mano.

1. El motor valida, guarda el tema anterior y escribe `ajustes.json → apariencia`.
2. **Shell:** toma una imagen de la pantalla, cambia los tokens debajo y la desvanece en 600 ms con `aunori-calma`.
3. **Hyprland:** bordes y sombra en caliente (`hyprctl eval`), con su animación de 300 ms; cursor con `hyprctl setcursor`.
4. **kitty:** se reescribe su archivo de colores y cada kitty abierta recarga al momento.
5. **GTK y Qt/KDE:** se reescriben sus archivos; las apps lo toman al volver a abrirse. **Sin nada de Plasma:** las de Qt usan `qt6ct` (la paleta, `~/.config/qt6ct/colors/Aunori.conf`, con los mismos colores que el esquema de KDE; estilo Breeze, íconos y letra), y las de KDE leen `~/.local/share/color-schemes/Aunori.colors` porque se lo dice `hypr/xdg/kdeglobals`. `kiconthemes`, que llega con Dolphin, tiñe las carpetas. «Abrir archivo» es la ventana del portal, la misma en todas las apps. Si la persona eligió otro estilo, otra letra u otra ventana en `qt6ct`, se queda lo suyo.
6. **Sistema** (con el módulo `raiz`, en segundo plano): carpetas de Papirus, SDDM y Plymouth.
7. **Bloqueo:** toma la paleta al abrirse. Se regenera la configuración de su respaldo (`hyprlock`).
8. **Aviso** «Tema Mar aplicado», con Deshacer.
9. **Teclado RGB** (si lo hay, con el módulo `teclado-rgb`): toma el color del tema con el brillo de Ajustes › Teclado. Solo se graba en la memoria del teclado si el color cambió, porque esa memoria aguanta un número limitado de escrituras.

De 1 a 7, menos de 1 s (sin contar lo de segundo plano).

---

## 12. Comprobaciones de este documento

- `tema/generar_paletas.py --revisar` → «fallos de contraste: 0».
- `pruebas/colores.sh` → «colores: 0 escritos a mano».
- `generar_paletas.py --revisar --horas` → 0 fallos en los 96 pasos de cada paisaje.
- Simulando la hora (`aunori apariencia hora 18:40 --simular`): el atardecer entibia los acentos y nada se vuelve claro.
- Los cinco paisajes y sus dos variantes, desde el editor: fundido de 600 ms, ningún color de otro tema en barra, paneles, Hyprland ni kitty; Deshacer vuelve exacto.
- Con `ninguno` y con movimiento reducido: sin partículas, inclinación, halos ni barridos, y el fondo quieto.
- Con `fuerte` y sin tocar nada 60 s: CPU del shell por debajo de 1 %.
- kitty cambia sin cerrarse y `color1…6` son rojo, verde, amarillo, azul, magenta y cian en los cinco paisajes y en las tres fases.
- Todos los tamaños de letra usados están en la escala de §4.

---

## 13. En resumen

- **Ámbar** usa el id interno `tierra` y **Flor** `pradera`; **Cielo** (`montana`) ya no se ofrece y solo lo conserva quien ya lo tenía.
- **Un solo estilo, siempre oscuro:** sin tema claro; cuatro paisajes (Ámbar, Flor, Bosque y Mar) que siguen la hora, con atardeceres, y pueden cambiar cada día.
- **Medidas base:** la escala de letra de §4, radio de 22 px y cuadrícula de 4 px.
