# 03 — Sistema de diseño

Cómo se ve Aunori: color, material, luz, letra, formas, controles, íconos y sonidos. El movimiento está en `04`; cada superficie, con sus medidas, en `05`.

**Regla de este documento:** Aunori es funcional y también estético. Nada se entrega plano.

---

## 1. Referencia: HarmonyOS 7 con los colores de Aunori

Fuente: la página oficial de HarmonyOS 7, revisada el 5 de diciembre de 2026. Se toma su **lenguaje** (luz, vidrio, profundidad, respuesta); no se copian marcas, logotipos, fuentes, imágenes ni sonidos.

| HarmonyOS 7 | Qué es allí | Qué hace Aunori | Sección |
|---|---|---|---|
| Luz inmersiva | Superficies de vidrio que dejan ver el fondo y brillan en los bordes | **Vidrio con luz** en toda superficie del shell | §5 |
| La luz sigue al dedo | Brillo que sigue al toque | **Luz del puntero** sobre barras, paneles, muelle y tarjetas | §6.1 |
| Partículas de luz | Partículas al borrar o soltar | **Partículas** al quitar y agregar en el modo editar | `04` §6 |
| Gravedad del halo | Lo arrastrado se atrae a su lugar | **Atracción** al ordenar | `04` §6 |
| Tarjetas espaciales | Tarjetas con profundidad | **Inclinación** de los widgets de Inicio, hasta 4° | §6.3 |
| Fondo espacial | Fondo por capas que se mueve | **Fondo de luz** que vive con la hora y el clima | §6.5 |
| Tarjeta que gira | El reverso muestra ajustes | **Voltear** un widget en el modo editar | `09` |
| Cinta iridiscente | Cinta de luz multicolor | **Línea iridiscente** en el borde del vidrio elevado | §5.1 |
| Todo gesto responde | Tocar, pulsar, arrastrar, deslizar | **Respuesta a cada gesto** | §2, regla 5 |
| Estela de luz al arrastrar | Al arrastrar un ícono, la luz traza una estela tras el dedo | Estela breve tras la pieza arrastrada | §6.1 |
| Notificación que se disuelve | Al descartarla se vuelve partículas de luz | El aviso descartado con un gesto se deshace en partículas | `04` §6 |
| Reloj del bloqueo con estilos | Se desliza para cambiar el estilo del reloj y el fondo | El bloqueo ofrece varios estilos de reloj espacial; se eligen en Apariencia | `05` |
| Calendario con detalles de temporada | Muñecos de nieve, hojas caídas | El calendario y el fondo muestran la estación (hojas en otoño, lluvia en temporada de lluvias, flores en primavera) | `05` |

La página describe estas funciones, pero no da tiempos, colores ni medidas: los valores de este documento son propios.

No se toman: la cámara espacial de la galería ni los temas que se generan al momento (en su lugar, cinco paisajes medidos que siguen la hora).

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

**Un solo estilo:** no hay tema claro, ni siquiera de día. Hay un solo estilo, el de Aunori, que se ve en **cinco temas** (Ámbar, Flor, Bosque, Mar y Cielo; en el código siguen sus ids de antes: `tierra`, `pradera`, `bosque`, `mar`, `montana`, y en la interfaz a veces se les dice «paisaje»). Cada tema cambia **con la hora**: día, atardecer, noche y amanecer, en degradado continuo (§3.2.2). Puede quedarse fijo o **cambiar cada día** (§3.2.1).

Todo es siempre oscuro: las paletas comparten una misma escalera de luminosidad OKLCH (neutros casi grises con un matiz leve, sin tonos de barro; acentos limpios y vivos), y ni el tema ni la hora la tocan. Por eso cambiar de tema o de hora nunca cambia la legibilidad. **Ámbar es el de fábrica.** La paleta se genera en OKLCH (luminosidad, croma, matiz por tema) y se acepta solo con «fallos de contraste: 0».

En la tabla, cada columna es la paleta **de día** de su paisaje. La columna **Noche** no es un paisaje: es el color de destino de la fase de noche (§3.2.2). Generador: `tema/generar_paletas.py`.

| Token | Ámbar | Flor | Bosque | Noche (fase) | Mar | Cielo |
|---|---|---|---|---|---|---|
| `fondo` | `#140e0a` | `#140d0e` | `#0b110e` | `#0e0f16` | `#091114` | `#0c0f16` |
| `ventana` | `#1e1712` | `#1f1617` | `#121a16` | `#161721` | `#0f1a1e` | `#141820` |
| `boton` | `#2b221d` | `#2c2122` | `#1d2722` | `#222330` | `#1a272c` | `#1f252f` |
| `boton_hover` | `#372d26` | `#382b2d` | `#27322c` | `#2c2e3c` | `#233238` | `#292f3b` |
| `encabezado` | `#3f2818` | `#412429` | `#193426` | `#282a4a` | `#093341` | `#202e47` |
| `borde_sutil` | `#43362e` | `#443436` | `#2f3d35` | `#363849` | `#2a3c44` | `#323947` |
| `vidrio` | `#18120e` | `#191112` | `#0e1511` | `#12131b` | `#0c1519` | `#10131a` |
| `vidrio_elevado` | `#221b16` | `#23191b` | `#161f1a` | `#1a1b26` | `#131e23` | `#181d25` |
| `velo` | `#0c0705` | `#0c0707` | `#050907` | `#07080e` | `#04090c` | `#06080d` |
| `sombra` | `#070402` | `#080304` | `#020503` | `#04040a` | `#010508` | `#030409` |
| `tinte` | `#fdf1e9` | `#ffeff1` | `#eaf7f0` | `#f1f2ff` | `#e6f7fe` | `#edf4ff` |
| `texto_vivo` | `#fef5ef` | `#fff4f5` | `#f0f9f4` | `#f5f6ff` | `#edf9fe` | `#f2f7ff` |
| `texto_fuerte` | `#f7f1ed` | `#f8f0f1` | `#eef4f0` | `#f1f2fa` | `#ecf4f7` | `#eff3f9` |
| `texto` | `#eae1dc` | `#ebe0e1` | `#dce5e0` | `#e0e2ee` | `#dae5ea` | `#dee3ed` |
| `texto_secundario` | `#b2a79f` | `#b3a5a7` | `#a1ada6` | `#a6a8b8` | `#9dacb3` | `#a3aab6` |
| `texto_tenue` | `#807771` | `#817577` | `#727c76` | `#767884` | `#6f7b80` | `#737983` |
| `acento` | `#ef773b` | `#f0738f` | `#49ca81` | `#9798f9` | `#00c3db` | `#5c9eff` |
| `acento_hover` | `#ff8e59` | `#ff8ca3` | `#6bdc98` | `#acaeff` | `#4fd5eb` | `#7fb3ff` |
| `acento_pulsado` | `#d76120` | `#d85e7a` | `#2ab36c` | `#8382e2` | `#00abc0` | `#4688e8` |
| `acento2` | `#fac55c` | `#ffc299` | `#ceea6c` | `#d4d8fc` | `#8df1db` | `#cbbbff` |
| `sobre_acento` | `#140e0a` | `#140d0e` | `#0b110e` | `#0e0f16` | `#091114` | `#0c0f16` |
| `enlace` | `#56ccd2` | `#b6adf3` | `#69cee6` | `#64d1d7` | `#96b2fb` | `#67d2cc` |
| `visitado` | `#dc8ab1` | `#cf94c9` | `#c499ce` | `#d297cc` | `#cb95ce` | `#d993ca` |
| `exito` | `#6ccd83` | `#6ccd83` | `#6ccd83` | `#6ccd83` | `#6ccd83` | `#6ccd83` |
| `aviso` | `#f9b64f` | `#f9b64f` | `#f9b64f` | `#f9b64f` | `#f9b64f` | `#f9b64f` |
| `error` | `#f06c65` | `#f06c65` | `#f06c65` | `#f06c65` | `#f06c65` | `#f06c65` |
| `brillo_fin` | `#ffe8c0` | `#ffe6d5` | `#e5f3be` | `#e7eaff` | `#b9fbeb` | `#ece7ff` |
| `osd_inicio` | `#fef9f6` | `#fff8f9` | `#f6fcf8` | `#f9faff` | `#f4fbfe` | `#f7faff` |
| `osd_fin` | `#e9ddd5` | `#eadbdd` | `#d7e3dc` | `#dcdeef` | `#d3e3ea` | `#d9e0ed` |
| `especular` | `#fef5ef` | `#fff4f5` | `#f0f9f4` | `#f5f6ff` | `#edf9fe` | `#f2f7ff` |
| `borde_vidrio` | `#fcf1ea` | `#feeff1` | `#ebf7f0` | `#f1f2ff` | `#e7f6fd` | `#edf4ff` |
| `isla` | `#0e0906` | `#0f0809` | `#060c08` | `#090911` | `#050b0f` | `#070a10` |
| `chip_tablero` | `#110c08` | `#120b0c` | `#090f0b` | `#0c0d14` | `#070f12` | `#0a0d13` |

| Paisaje | Lema (se muestra en el selector) | Lo que pone en el fondo (§3.6) |
|---|---|---|
| **Ámbar** | Naranja y oro sobre grafito tibio. Cálido y sereno, el de siempre. | Luz de tarde |
| **Flor** | Rosa y durazno sobre ciruela honda. Suave y luminoso. | Pétalos de luz |
| **Bosque** | Esmeralda y brote sobre verde hondo. Vivo y fresco. | Brillo de hojas |
| **Mar** | Turquesa y espuma sobre azul abismo. Limpio y amplio. | Corriente de luz |
| **Cielo** | Azul y lavanda sobre pizarra nocturna. Alto y claro. | Aurora alta |

La fase **Noche** no tiene lema propio: es índigo y luz de luna sobre cielo de medianoche, y llega a cualquier paisaje al caer el sol, con más estrellas en el cielo.

#### 3.2.1 Paisaje del día

En Apariencia, «Paisaje»: **cambia cada día** (de fábrica) o **uno fijo**.

- **Cada día:** recorre los temas elegidos en orden (Ámbar → Flor → Bosque → Mar → Cielo → Ámbar). Se pueden quitar paisajes de la vuelta.
- **Cuándo cambia:** a las 4:00, o en el primer desbloqueo después de las 4:00 si el equipo estaba en uso. Nunca a media sesión mientras se trabaja.
- **Cómo:** con el cambio de tema completo de §11, en un fundido de 600 ms. Avisa «Hoy: Bosque», con Deshacer (que deja el de ayer hasta mañana).

#### 3.2.2 La hora: día, atardecer, noche y amanecer

Cada token se calcula a partir de la paleta de día del paisaje y de la **altura del sol** (por la ubicación aproximada; sin ubicación, la salida a las 7:00 y la puesta a las 19:00 de la zona horaria).

| Fase | Altura del sol | Qué cambia (siempre en OKLCH, sin tocar la luminosidad) |
|---|---|---|
| **Día** | más de 6° | La paleta de día del paisaje, tal cual |
| **Amanecer y atardecer** | entre −6° y 6° | `acento` y `acento2` **giran su tono** hasta un 35 % hacia ámbar y coral (matiz 50°), conservando su croma: una mezcla directa pasaba por el gris en los paisajes fríos; `tinte`, `especular` y `borde_vidrio` se entibian hacia el matiz 60°. En el atardecer el cielo del fondo se vuelve naranja y rosa |
| **Noche** | menos de −6° | Los neutros (`fondo`, `ventana`, `vidrio`, `velo`, `isla`…) toman el matiz de la columna Noche al 50 %; los acentos pierden el 15 % de su croma y se mezclan un 25 % hacia los de Noche |

- **Degradado continuo.** Entre fases no hay saltos: la mezcla sigue a la altura del sol. Se recalcula **cada 15 minutos**, y cada paso se aplica con el fundido de 600 ms; un paso es tan pequeño que no se nota. Entre pasos nada se mueve (principio de reposo).
- **Qué sigue a la hora:** el shell, los bordes de Hyprland y kitty. GTK, Qt, SDDM, Plymouth, el cursor y las carpetas solo cambian con el paisaje, una vez al día.
- **Contraste:** el generador revisa cada paisaje en los 96 pasos del día (uno cada 15 min). Solo se acepta con «fallos de contraste: 0».
- Interruptor en Apariencia: «Los colores siguen la hora» (encendido de fábrica).

### 3.3 Dos variantes de acento por tema

Cambian solo `acento`, sus estados y `acento2`.

| Variante | Ámbar | Flor | Bosque | Noche (fase) | Mar | Cielo |
|---|---|---|---|---|---|---|
| 1 | Brasa `#f26b59 → #ffc48a` | Orquídea `#d677c3 → #ffbebd` | Jade `#3ac8a4 → #b2eb93` | Ciruela `#c480d4 → #dcd1f4` | Laguna `#35c9c2 → #abeeb8` | Índigo `#838bf9 → #e9b7eb` |
| 2 | Miel `#ee9733 → #ecd877` | Durazno `#f28569 → #f7cd87` | Lima `#9ed24d → #f0e07f` | Aurora `#5ad0ac → #d3d3fe` | Abismo `#46a6ef → #79e5eb` | Alba `#47b7f1 → #93e5e4` |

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
| Cinco tonos, de claro a hondo (solo para la lámina de `generar_paletas.py --revisar`) | `#e3b47d` `#d78951` `#b36139` `#7c3e2f` `#44241f` | `#f2a999` `#df7e82` `#b5596d` `#793b52` `#412330` | `#78d1c0` `#46b68c` `#318f5a` `#2f5f32` `#20341b` | `#cdafec` `#a090e3` `#7070bf` `#414e84` `#222d47` | `#82c7f0` `#25afd2` `#008a9b` `#005f63` `#023536` | `#b5b7f7` `#7e9be9` `#4b7bc0` `#245682` `#153045` |
| Tinte del cielo (fuerza) | `#c96a35` (0.00) | `#9aa070` (0.10) | `#4b8660` (0.12) | `#4f5279` (0.22) | `#305673` (0.16) | `#86a2c0` (0.08) |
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
| Código, terminal, glifos | JetBrainsMono Nerd Font | — | — |

- **Cifras siempre tabulares** (`font.features: { "tnum": 1 }`) en relojes, porcentajes y contadores, para que no bailen.
- Paquetes: `ttf-nunito` (oficial) y `ttf-jetbrains-mono-nerd`.
- La escala se fija en estos ocho tamaños; ningún componente inventa otro.

---

## 5. Material: vidrio con luz

### 5.1 Capas de una superficie de vidrio (`Vidrio.qml`), de abajo arriba

1. **Relleno:** `vidrio` con `alfaVidrio`, o `vidrio_elevado` con `alfaElevado` (§5.2), sobre el desenfoque de Hyprland.
2. **Borde de 1 px:** `borde_vidrio` a 0.16, o `acento` a 0.55 si está activa.
3. **Filo especular superior (1 px):** degradado horizontal transparente → `especular` con alfa `brillo` → transparente, recortado `radio × 0.55` a cada lado. Con el puntero encima o activa sube a `min(0.48, brillo × 1.65)`.
4. **Reflejo inferior (solo elevado, 1 px):** transparente → `acento2` con alfa `brillo × 0.45` → transparente.
5. **Velo de luz (solo elevado):** degradado vertical de `tinte` a 0.07 arriba a transparente al 42 % de la altura.
6. **Línea iridiscente (solo elevado, 1 px arriba)**, multiplicada por `luz`: 6 % `acento` 0 · 24 % `acento` 0.55 · 44 % `acento2` 0.60 · 64 % `enlace` 0.50 · 80 % `visitado` 0.45 · 94 % `visitado` 0.
7. **Luz del puntero** (§6.1).
8. **Sombra (solo flotante):** `sombra` a 0.35, desenfoque 0.8, desplazamiento vertical 8 px, estática.

Todas las capas son estáticas: rectángulos con degradado. Nada de efectos en bucle.

### 5.2 Niveles de efectos

Se eligen en Ajustes › Apariencia («Luz y movimiento»). `fuerte` es el preferido.

| Nivel | `alfaVidrio` | `alfaElevado` | `halo` | `brillo` | `borde_vidrio` | Factor `luz` |
|---|---|---|---|---|---|---|
| `fuerte` | 0.28 | 0.54 | 0.24 | 0.30 | 0.16 | 1.0 |
| `equilibrado` | 0.54 | 0.62 | 0.17 | 0.22 | 0.16 | 0.75 |
| `suave` | 0.66 | 0.74 | 0.09 | 0.13 | 0.16 | 0.5 |
| `ninguno` | 0.96 | 0.97 | 0 | 0 | 0.12 | 0 |

- **Transparencia, una sola para todo** (Ajustes › Apariencia › Transparencia, de 0 a 40, de fábrica 32: el número es el de las ventanas inactivas). Cada papel tiene la suya de fábrica (tabla de abajo) y el control las mueve juntas, en proporción: con 32 quedan como en la tabla; con 0, todo opaco. Los alfas de cada nivel son el **piso**: el vidrio nunca queda más transparente que `alfaVidrio` (barra lateral y tarjetas), `alfaVidrio − 0.08` (barra y muelle) ni `alfaElevado` (lo que flota); con `ninguno`, todo opaco.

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
blur = { enabled = true, size = 4, passes = 2, new_optimizations = true, ignore_opacity = true,
         xray = false, noise = 0.015, contrast = 1.04, brightness = 0.96, vibrancy = 0.16 }
```

Ligero a propósito: con 8 × 3, a través de una ventana al 70–80 % el paisaje se volvía un tinte liso y la transparencia no se notaba; con 4 × 2 se ven el sol, las cintas y las ventanas de atrás, y el texto sigue nítido.

Cada capa del shell lleva `blur = true` e `ignore_alpha = 0.20`, y `no_anim = true` (las anima QML, para no animar dos veces). Excepciones: los avisos entran con `slide top` y la vista de grupos con `fade`.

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
| Ventanas de apps | Transparentes con desenfoque: con el ajuste de fábrica, 32, las inactivas al 68 % de opacidad y la activa al 95 %, kitty incluida (opaca por dentro); video, juegos, diseño y pantalla completa siempre opacos |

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

El fondo es **luz, color y forma**, nada figurativo: un cielo en degradado del tema sobre un fondo hondo; cuatro **orbes** de luz difusa (acento, acento2, enlace y una mezcla con visitado) que derivan con periodos de 3 a 8 minutos; dos **cintas de seda** que se tuercen a lo largo (cara iluminada de frente, filo brillante de canto, una trama finísima dentro) y se mecen como una **marea en calma** (la ola viaja de izquierda a derecha, su amplitud respira y la cinta sube y baja, con periodos de uno a tres minutos); detrás, dos **láminas** traslúcidas como agua vista de lado, con un filo de luz en la cresta; **brillos** que flotan (polvo fino y unos pocos grandes y desenfocados, en tres capas a distinta velocidad para dar profundidad), más juntos cerca de la onda, que derivan despacio, se mecen y aparecen y se desvanecen cada uno a su ritmo; y **el sol**, que cruza el cielo con la hora: sale a la izquierda a las 7:00 y se pone a la derecha a las 19:00, con su altura según el sol real; de noche lo sustituye la luna, con unas pocas estrellas que apenas titilan. En el amanecer y el atardecer sube del horizonte una luz tibia; con nubes, el cielo pierde color. Viñeta suave y un grano fijo contra el bandeado. Todo en un shader (`shell/superficies/fondo/shaders/luz.frag`).

No sigue al puntero. Mientras se ve (Inicio o un escritorio sin ventanas) su tiempo avanza 30 veces por segundo según el reloj real y se pinta a media resolución, ampliado con suavizado; con ventanas encima, con el perfil Ahorro, con movimiento reducido o sin efectos, se queda quieto. Interruptor: «Fondo vivo» (clave `profundidad`). Las miniaturas de los temas son este mismo fondo, quieto, a mediodía.

---

## 7. Formas y espacios

| Qué | Valor |
|---|---|
| Ventanas de Hyprland | Radio 18, `rounding_power` 3.2, borde 2 px degradado `acento → acento2` a 45°, huecos 5 (dentro) y 10 (fuera), sombra `fondo` alfa `88`, alcance 12, potencia 3 |
| Barra lateral | Zona reservada 72 px |
| Muelle | Zona reservada 78 px |
| Paneles | Radio 22 |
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
- **Íconos nítidos:** se decodifican a su tamaño × la densidad de la pantalla, sin mipmap (`IconoImagen`, `IconoApp`).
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

Cápsula de 38 px de alto (radio 19). El relleno es otra cápsula que crece con la punta redonda y recorta su propia luz. Relleno en degradado: volumen `acento → acento2`, brillo `acento2 → brillo_fin`. Luz radial en la punta (70 × 61 px; 0.35 en reposo, 0.70 con el puntero, 0.95 al arrastrar), filo superior de 1 px. Arrastre en vivo (un envío cada 70 ms), clic en cualquier punto, rueda ±5.

### 8.6 Barras de datos

Recursos, batería, progreso de copias y descargas, calificaciones:
- **Pista:** 8 px, radio 4, `tinte` a 0.08, sombra interior de `sombra` a 0.6.
- **Relleno:** `acento → acento2` con resplandor de 10 px de `acento` a 0.55 × `luz`.
- **Barrido:** una franja blanca a 0.45 cruza el relleno en 1.2 s cuando cambia el valor y al entrar el puntero. **Nunca en bucle.**
- **Estados:** batería bajo 20 % o disco sobre 90 % → `aviso → error`; cargando → `exito`.

### 8.7 Campos de texto

Alto 36, radio 12, fondo `boton`, borde `borde_sutil`; con foco, borde `acento2` y el anillo de foco de §8.1. Error: borde `error` y el mensaje debajo, en `error`, diciendo qué hacer.

### 8.8 Teclas dibujadas

Para mostrar atajos: texto 10.5 px peso 600, separación 2 × 6, radio 6, degradado vertical `tinte` 0.20 → 0.07, borde `tinte` a 0.22, sombra 0 2 0 de `sombra` a 0.55. En la captura de combinaciones crecen a 14 px con radio 9.

### 8.9 Estados vacíos

Nunca texto suelto: tarjeta de vidrio con ícono en degradado (caja de 64, radio 20), título de 21 px, una línea que explica y de 1 a 3 botones (el primero, principal). Los textos exactos están en `09`.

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

La cápsula de rendimiento de la barra dice el perfil con su ícono: `hoja` Ahorro, `pulso` Equilibrado, `rayo` Rendimiento y `mando` Juego. En degradado, como los demás; en `aviso` cuando la CPU está muy caliente o al tope.

### 9.4 Fichas de elementos

Degradado a 160° del color del elemento (78 % con blanco → el color al 50 % → 78 % con negro). Sigla blanca, peso 700, tamaño 0.3 × el lado. Filo blanco de 1 px a 0.30 arriba, oscuro a 0.20 abajo, sombra 0 3 8. Con el puntero, un brillo a 115° la cruza en 700 ms. Sin clase hoy: saturación 0.55 y brillo 0.9 (nunca gris).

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

Desde Editar Inicio › Tema y fondo, Ajustes › Apariencia, el cambio diario (§3.2.1) o `aunori apariencia tema <id> [--variante 0|1|2]`. Todas llaman a la misma acción.

1. El motor valida, guarda el tema anterior y escribe `ajustes.json → apariencia`.
2. **Shell:** toma una imagen de la pantalla, cambia los tokens debajo y la desvanece en 600 ms con `aunori-calma`.
3. **Hyprland:** bordes y sombra en caliente (`hyprctl eval`), con su animación de 300 ms; cursor con `hyprctl setcursor`.
4. **kitty:** se reescribe su archivo de colores y cada kitty abierta recarga al momento.
5. **GTK y Qt/KDE:** se reescriben sus archivos; las apps lo toman al volver a abrirse.
6. **Sistema** (con el módulo `raiz`, en segundo plano): carpetas de Papirus, SDDM y Plymouth.
7. **Bloqueo:** se regenera la configuración de `hyprlock`.
8. **Aviso** «Tema Mar aplicado», con Deshacer.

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

- **Cielo** usa el id interno `montana` (y Ámbar `tierra`, Flor `pradera`).
- **Un solo estilo, siempre oscuro:** sin tema claro; cinco paisajes (Ámbar, Flor, Bosque, Mar y Cielo) que siguen la hora, con atardeceres, y pueden cambiar cada día.
- **Medidas base:** la escala de letra de §4, radio de 22 px y cuadrícula de 4 px.
