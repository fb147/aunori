# 11 — Calidad y pruebas

Cómo se sabe que algo está terminado, cómo se prueba sin molestar, qué límites de rendimiento se cumplen y qué errores se evitan.

**Definición de terminado:** una pieza está terminada cuando **pasa sus criterios de aceptación en vivo, en el equipo real**, con sus pruebas automáticas en verde, y alguien la revisó viéndola. «Compila» o «la prueba pasa» no basta.

---

## 1. Cómo se hace cada pieza

```text
diseño en docs → prototipo (si es visual) → código → prueba automática
     → revisión en vivo con sus criterios → commit → siguiente pieza
```

1. **Diseño:** la pieza está en estos documentos, sin dudas abiertas que la afecten.
2. **Prototipo visual** (superficies nuevas): una captura o un QML suelto para ver medidas y colores antes de integrarlo.
3. **Código:** archivos chicos (QML de menos de ~400 líneas; un componente por archivo). La interfaz no se recarga al guardar: se reinicia `aunori-shell`, o se pide con `AUNORI_EN_VIVO=1` en el entorno del servicio (`systemctl --user edit --runtime aunori-shell`). De fábrica va apagado para que una actualización a medias no cargue una mezcla.
4. **Prueba automática** de la pieza (§3).
5. **Revisión en vivo:** cada criterio de su ficha, uno por uno, en el equipo, con ratón y con teclado, en una y dos pantallas.
6. **Commit**, con lo que se hizo y lo que se probó.

Una sola persona implementa a la vez sobre el repositorio.

---

## 2. Reglas de las pruebas

1. **Nunca sonar por las bocinas.** Las pruebas de sonido usan un sumidero nulo de PipeWire o `--simular`.
2. **Nunca dejar al equipo sin red, Bluetooth o pantalla.** Todo lo que los apague lleva un temporizador de `systemd --user` que lo revierte, aunque la prueba muera.
3. **Resguardar y restaurar.** Cada prueba guarda el estado que toca (ajustes, entornos, atajos, perfil, volumen) y lo devuelve al terminar, pase o falle.
4. **Datos ficticios.** Las pruebas crean sus elementos y entornos en carpetas temporales, nunca usan los reales.
5. **`wtype` solo con foco comprobado.** Antes de escribir, la prueba confirma que la superficie respondió por IPC y tiene el foco; si no, se detiene (si no, el texto termina en otra ventana).
6. **Nada de `sed -i` en QML** ni de borrar con `rm -rf`: archivos temporales en la carpeta de la prueba, y la papelera para lo demás.

---

## 3. Tipos de prueba

| Tipo | Qué cubre | Cuándo corre |
|---|---|---|
| **Unitarias del motor** | Cada acción: validar, aplicar (con `--simular` donde no es seguro), verificar, deshacer. Migraciones de cada JSON | En cada commit que toque el motor |
| **De superficie** | Cada superficie por IPC: se abre, se cierra por cada vía, responde al teclado, lee el estado de su pantalla | En cada commit que toque el shell |
| **Diseño** | `revisar_diseno.py` abre cada superficie y el revisor del shell busca textos cortados, fuera de su caja o encimados y sombras que no caben en su ventana (0) | En cada commit que toque el shell |
| **De flujo** | Recorridos completos: el día de `06` §7, el modo editar, la bienvenida, el ciclo de una tarea con Google | Antes de cada versión |
| **Estáticas** | Colores escritos a mano (0), curvas fuera de las tres (0), tiempos fuera de `tema.json` (0), archivos QML de más de 400 líneas (0), datos compartidos (`Estado.x`, `Tema.x`…) que nadie declara (0), `parent.parent` sin id (0), apps abiertas dentro del servicio que las pide (0; `02` §6), textos que dicen «tus» o «usuario» (0), portabilidad | En cada commit |
| **Contraste** | Cinco paisajes × 96 pasos de hora × variantes: 0 fallos WCAG | Al cambiar una paleta |
| **Rendimiento** | §4 | Antes de cada versión |
| **Reposo** | Las de `08` §10, con el equipo físico | Al tocar el sistema, y después de cada actualización del kernel o de la GPU |
| **Manual («tentón»)** | Una persona toca todo durante 30 min buscando romperlo | Antes de cada versión |
| **Intuición** | Una persona que nunca vio Aunori cumple 4 tareas sin ayuda (`09` §9) | Antes de 1.0 |

Las pruebas viven en `pruebas/`, una carpeta por área (`pruebas/f05-hypr/…`), con un `todo.sh` que las corre en orden y resume «N de M».

---

## 4. Límites de rendimiento

| Qué | Límite |
|---|---|
| CPU del shell en reposo (60 s sin tocar, efectos `fuerte`) | < 1 % |
| Memoria del shell | < 500 MB (con el reparto de `MALLOC_CONF` y los atlas chicos del servicio, unos 400 en dos pantallas) |
| Transiciones | 60 cuadros por segundo en la pantalla interna y la externa a la vez |
| Acción libre, del clic al cambio visible | < 150 ms |
| Abrir un panel (primer cuadro) | < 50 ms |
| Entrada al escritorio completa | < 1.3 s |
| Arranque del shell (de cero a barras visibles) | < 1 s |
| Errores QML en el diario | 0 |
| Consultas periódicas | Ninguna, salvo el widget Sistema mientras se ve y el reloj. En los servicios, solo baratas: `powerprofilesctl` y otros programas de Python cuestan 70 ms cada vez; por el bus son 2 |

Se miden con `pruebas/f16-publicacion/rendimiento.sh`.

**La primera imagen de una ventana es la cara.** Qt le aparta entonces a esa ventana un atlas del tamaño de la pantalla: 16 MB o más para un ícono. El servicio lo deja en 512 × 512 (`QSG_ATLAS_*`), y lo que mida más de 128 puntos va suelto. Se nota sobre todo en el Modo lite, donde cada vidrio usa la imagen del fondo borroso.

**Un panel crea solo lo que se ve.** Una página de detalle, un formulario, los botones de edición o el círculo de hoy van en un `Loader` que se activa al pedirlos: crearlos escondidos era tres cuartas partes del Centro de control y un tercio del calendario. Y al abrirse no pregunta otra vez lo que se acaba de preguntar.

**El Modo lite nunca gasta más que antes** (`03` §6.6). Antes y después de tocarlo se corre `pruebas/f16-publicacion/consumo.py`: procesador de Hyprland, de la interfaz y de todo el equipo por cada acción (abrir y cerrar paneles, pasar de uno a otro, un aviso, el indicador, cambiar de escritorio, mover y abrir ventanas), en reposo, y la memoria. Se mide en una máquina virtual sin aceleración, el peor caso, y en un equipo con gráfica. En la virtual los milisegundos cambian con lo que haga el equipo de afuera: cuentan más los ciclos (`--ciclos`, con `perf`). Entre un encendido y otro la misma versión varía hasta un 5 %, así que una diferencia chica solo cuenta si se repite alternando las dos. La memoria se compara con la interfaz recién encendida en las dos.

**En reposo, nada se dibuja.** `qs -c aunori ipc call revisor cuadros empezar` y, unos segundos después, `… cuadros leer` dicen cuántos cuadros por segundo dibujó cada ventana visible del shell (`todas` incluye las que no dibujaron). Sin tocar nada y con el fondo vivo quieto, solo la barra dibuja: un cuadro cada 5 s, al medir la cápsula de Rendimiento.

**Lo que respira va a pasos** (`Vaiven`), nunca con una animación infinita en una ventana que siempre está a la vista: a 240 Hz, un solo halo en Inicio redibujaba la pantalla entera 240 veces por segundo y gastaba 23 W. `pruebas/f16-publicacion/reposo.sh` lo comprueba sin sesión, con una tarea inventada para mañana.

**La última medición** (27 de diciembre de 2026, 0.2.0): antes y después de quitar Plasma y de los programas por uso, en la misma máquina virtual (6 hilos, 4 GB, 1920 × 1080) y con la misma escena. Milisegundos de procesador de Hyprland + la interfaz por acción:

| | Normal, antes | Normal, después | Modo lite, antes | Modo lite, después |
|---|---|---|---|---|
| Abrir y cerrar paneles | 80 | 82 | 34 | 33 |
| Pasar de un panel a otro | 123 | 104 | 62 | 44 |
| Un aviso | 123 | 106 | 78 | 20 |
| Indicador de volumen | 94 | 94 | 13 | 16 |
| Cambiar de escritorio | 44 | 35 | 6 | 6 |
| Mover una ventana | 15 | 10 | 1 | 1 |
| Abrir una ventana | 29 | 25 | 16 | 18 |
| En reposo, por segundo | 2.1 | 2.4 | 1.3 | 1.1 |

Las diferencias de unos milisegundos cambian entre una corrida y otra: no hay nada que cueste más. Las dos filas dudosas (paneles e indicador) se repitieron alternando las dos versiones; así salió que «Todas las apps» creaba en cada una un «+» que casi nunca se ve, y se corrigió. Memoria propia de la interfaz con el uso: de 156 a 160 MB antes, de 150 a 155 después. **Medir con la pantalla encendida:** apagada por inactividad, Hyprland no dibuja y todo parece gratis. **Fugas:** cada panel abierto y cerrado 210 veces; sube al estrenar cada uno, mientras Qt guarda letras e imágenes, y después queda igual a las 70, 140 y 210 veces (unos 190 MB con todos estrenados). Se compara contra esa meseta, no contra la interfaz recién abierta.

---

## 5. Errores que se evitan

### 5.1 Quickshell, Hyprland y el equipo

1. **Un componente QML en su propio archivo.** En línea, Quickshell no lo resuelve al recargar («X is not a type»), y los nombres chocan.
2. **Nunca `sed -i` sobre QML:** rompe el vigilante de archivos. Escribir de forma atómica o reiniciar el servicio.
3. **Estado por eventos, sin consultas pesadas:** pasar a los módulos nativos bajó la CPU en reposo de ~14 % a ~0.03–0.4 %.
4. **Nada de `MultiEffect` en animaciones infinitas:** uno girando a 240 Hz disparó CPU y memoria de video.
5. **Pantallas independientes de punta a punta:** barra, barra lateral, muelle e Inicio deben leer el estado de **su** pantalla; cambiar una sola rompe a las demás.
6. **Un solo árbitro escribe el perfil de energía.** Los demás piden.
7. **Un solo implementador a la vez.** Dos cambios a la vez en los mismos archivos generan regresiones.
8. **La fuente del paquete oficial** (`ttf-nunito`), nunca de una carpeta local.
9. **Hyprland 0.57 en Lua:** `hyprctl eval`, no `keyword`; escritorios con números fijos, no `name:`, para que la dirección de la animación sea predecible.
10. **`wtype` escribe donde esté el foco:** comprobar el foco antes (§2.5).
11. **Lo que se destruye estando a la vista no se entera de que dejó de verse:** un `Binding` deja puesto lo último que escribió y ningún «cambió» se dispara. Lo que se crea al pedirlo y enciende algo (buscar redes, escuchar el micrófono) lo apaga también en su `Component.onDestruction`; y si puede haber dos a la vez, la que sigue a la vista lo vuelve a encender.

### 5.2 El código y las pruebas

11. **Sin criterios, una superficie no funciona.** Hacen falta medidas fijas y casos límite (muchos grupos, nueve escritorios, dos pantallas): cada superficie tiene su ficha con medidas y criterios (`05`) y no se da por buena sin recorrerlos.
12. **Nada de archivos gigantes.** Una superficie de mil líneas mezcla todo y un cambio rompe otra cosa: una carpeta por superficie y un límite de tamaño (§3, estáticas).
13. **Ningún color escrito a mano:** cambiar de tema dejaría restos. Hay 0, con prueba.
14. **Ningún tiempo escrito a mano:** una sola fuente y una prueba, para que no se desincronicen.
15. **Ningún dato de una persona dentro del código** (nombre, ciudad, pantallas, carpeta de la nube): detección, bienvenida y prueba de portabilidad.
16. **Probar el día completo, no solo las partes.** Cada pieza puede pasar su prueba y el uso real fallar en las uniones: hay pruebas de flujo (§3) y el día de `06` §7 se recorre antes de cada versión.
17. **Nada se construye con dudas abiertas:** primero se escribe en estos documentos.

---

## 6. Revisión antes de cada versión

Corta, en un solo resumen:

- Todas las pruebas en verde, y estáticas en 0.
- Lo que se probó en vivo y cómo salió; lo que falló y cómo se resolvió.
- Commit y `CHANGELOG.md`; si se tocó el sistema, instantánea de snapper.

Los límites de §4 y los 30 min de «tentón» se hacen antes de cada versión.

---

## 7. En resumen

- **Prueba de intuición:** alguien que nunca vio Aunori resuelve una lista de tareas solo con el recorrido, sin ayuda.
- **Límite de 400 líneas** por archivo QML.
