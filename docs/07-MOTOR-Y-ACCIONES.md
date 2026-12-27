# 07 — Motor y acciones

El motor es **la única puerta de los cambios** (`02` §1). Este documento fija la orden `aunori`, el contrato de cada acción, lo que se confirma, el catálogo, el registro y Deshacer, y cómo guarda los datos.

---

## 1. La orden `aunori`

```text
aunori <área> <orden> [argumentos] [--json] [--origen shell|atajo|sesion|cli|asistente] [--simular]
```

- **`--json`:** responde `{"ok": bool, "mensaje": str, "datos": {…}}`. El shell siempre la usa.
- **`--origen`:** quién lo pide; queda en el registro (§5). Por omisión, `cli`.
- **`--simular`:** valida y dice qué haría, sin cambiar nada; también `accion deshacer`. Lo usan las pruebas, el asistente antes de hacer cada orden (`13` §5.3) y quien quiera ver qué cambiaría.
- **`--confirmado`:** la persona ya confirmó; sin ella, `aunori respaldo clave` no muestra la clave en una terminal. **`--arrastre`:** un paso intermedio de un deslizador; se aplica y verifica pero no se registra (§5). **`--antes=<n>`:** dónde estaba el deslizador antes de arrastrarlo; al llegar el valor final, lo que se ve ya cambió, y sin esto Deshacer volvería a lo mismo.
- **`mensaje`** está en el idioma de Aunori, dice lo que pasó y, si falló, qué hacer: «No encontré la red “Casa”. Revisa el nombre o acércate al router».
- **Código de salida:** 0 si `ok`, 1 si falló la acción, 2 si la orden está mal escrita.
- **Lecturas** (`estado`, `listar`) no cambian nada y no se registran. Las que hacen algo sin cambiar el sistema (una captura, abrir la terminal del lugar) se declaran con `lectura(...)`: salen aparte en el catálogo (`lecturas`), respetan `--simular` y, si las pide el asistente, quedan en el registro.
- El área `accion` tiene `listar [n]`, `deshacer [id]` y `catalogo`. Las órdenes del instalador (`instalacion`, `hardware`) también pasan por `aunori`, fuera del catálogo. Igual el área `hypr`: `aunori hypr pantallas` (detecta y escribe `pantallas.json`) y `aunori hypr generar [--sin-aplicar]` (escribe `~/.cache/aunori/hypr/datos.lua` y llama a `AUNORI.recargar()`). Toda acción de apariencia y cada paso de `aunori-sesion` la regeneran, así los bordes siguen la hora.

### 1.1 Áreas

| Área | Órdenes |
|---|---|
| `red` | avion, conectar, olvidar, vpn, vpn-importar (queda apagada y sin conectarse sola), vpn-quitar, wifi (lectura: vpn-elegir, el archivo con el selector) |
| `bt` | conectar, desconectar, emparejar, encendido, olvidar (por su nombre o por lo que es: «audífonos») |
| `sonido` | entrada, microfono, salida, silenciar, vol, vol-entrada |
| `pantalla` | ajustar (escala, resolución, Hz, lado y giro), brillo (de la que tiene el foco o de la que se nombre), interna, luz-teclado, luz-horario, luz-intensidad, luz-nocturna, modo, principal (lectura: brillos, conservar, regresar) |
| `energia` | automatico, boton, hibernar-tras, inactividad, no-dormir, perfil, siguiente, tapa |
| `sesion` | apagar, bloquear, hibernar, reiniciar, salir, suspender (salir, reiniciar y apagar aceptan `reabrir` o `limpio`; lectura: retomar, descartar) |
| `avisos` | borrar, no-molestar, no-molestar-horario |
| `ventana` | cerrar, completa, division, especial, flotar, ir, maximizar, mover (`13` §5.10) |
| `escritorio` | cerrar-todo, ir, pasar |
| `panel` | abrir, ajustes, cerrar |
| `temporizador` | poner, quitar |
| `entrada` | arranque, numlock, raton, repeticion, teclado, touchpad (natural, toque, escribiendo, raton: se apaga con un ratón conectado) |
| `atajos` | activar, agregar, quitar, restaurar, tecla, usar (lectura: choca) |
| `alm` | abrir (una memoria conectada: la monta y la enseña), expulsar (el disco entero: desmonta todas sus particiones, cierra lo cifrado y le quita la corriente; si algo lo usa, dice qué app), limpiar |
| `entorno` | archivar, borrar, crear, desarchivar, editar, entrar, inicio, pausar, sembrar, widget (lectura: aqui, archivos, editor, listar, terminal) |
| `elemento` | agregar, arranque, calificar, descalificar, editar, horario, ordenar, quitar |
| `grupo` | cerrar, empezar, ir, mover, nuevo |
| `agenda` | agregar, borrar, editar (lectura: proximo, lo que sigue hoy) |
| `tareas` | agregar, borrar, editar, hecha |
| `notas` | agregar, cambiar |
| `misiones` | agregar, borrar, hecha, nota |
| `correo` | preparar (nunca envía) |
| `archivos` | crear, carpeta, mover, renombrar, copiar (`13` §5.9); lectura: recientes |
| `recordatorios` | activos, clases, entregas, eventos (lectura: proximos) |
| `cuentas` | cliente, conectar, conflicto-descartar, desconectar, ical, servicio, vincular |
| `enlace` | abrir, carpetas, conectar, desconectar, faltantes (lectura: carpetas-ya, hoy, sincronizar) |
| `apariencia` | atmosfera, bloqueo, boton, clima, diario, fondo, hora, imagen, imagen-paleta, luz, mosaicos, paisaje, profundidad, reducido, ritmo, simple, sonidos, sugerencias (las de la isla al copiar), teclado_brillo, transparencia, variante (lectura: elegir-imagen) |
| `apps` | abrir, avisos, cerrar, inicio, instalar, ir, predeterminada, quitar (instalar y quitar abren una terminal a la vista, `13` §5.11) |
| `web` | abrir, buscar, recordar |
| `musica` | control, poner, volumen |
| `biografia` | anotar, cambiar, historia, idea (las arma el asistente, `13` §8.3) |
| `encargo` | aplicar, descartar |
| `asistente` | Ajustes › Asistente (`13` §13); `encendido` lo apaga entero (`13` §13.1) |
| `priv` | cortafuegos-activar, recientes |
| `fecha` | formato, ntp, zona |
| `acc` | ajustar |
| `sis` | actualizar, aunori, encender, modulo, preparar, quitar (las que piden contraseña, y quitar, abren una terminal a la vista, que dice cómo terminó) |
| `ajustes` | apoyo, bienvenida, idioma, llegada, recorrido |
| `clima` | olvidar, ubicar (lectura: actualizar, estado) |
| `respaldo` | activar, carpetas, cuando, destino (lecturas que hacen algo: ahora, detener, elegir, recuperar, usar-clave, clave-guardada; solo leen: estado, versiones, archivos, clave) |
| `juegos` | instalar, jugar, modo, sincronizar |
| `captura` | color, editar, grabar, pantalla, qr, texto, ventana, zona |
| `accion` | El registro: listar, deshacer, catálogo |

**El lugar de ahora, para scripts y apps.** `aunori entorno aqui --json` dice el entorno, el elemento, su carpeta, la ruta de su `CONTEXTO <nombre>.md` (`contexto_md`, `13` §8) y sus pendientes; en Libre, `libre: true` y la carpeta personal. `aunori entorno terminal|editor|archivos [app]` abre esa app en esa carpeta con las variables `AUNORI_ENTORNO`, `AUNORI_ELEMENTO`, `AUNORI_CARPETA`, `AUNORI_PROYECTO` y `AUNORI_CONTEXTO_MD` (en Libre, solo `AUNORI_LIBRE=1`). El muelle y los atajos las usan para que la terminal, el editor y el administrador de archivos nazcan en la carpeta del lugar. El editor recibe `--profile <entorno>` solo si ese perfil ya existe en él: un perfil nuevo vendría vacío, sin extensiones ni ajustes.

---

## 2. El contrato de una acción

1. **Validar** la orden y sus valores. Si algo falta o no sirve: `ok: false` con el motivo y qué hacer.
2. **Guardar el estado anterior** (para Deshacer).
3. **Aplicar.**
4. **Verificar** que quedó aplicado, leyendo el estado real del sistema. Si no, `ok: false`: **nunca dice «hecho» sin comprobarlo.**
5. **Registrar** (§5).

**Reglas de implementación:**
- Cada acción es una función con su identificador, su validación y su forma de deshacerse, declarados juntos en el catálogo (`motor/aunori/acciones.py`). No hay acción fuera del catálogo.
- **Tiempo:** una acción responde en menos de 1 s, o devuelve al momento «en curso» y avisa al terminar (instalar, actualizar, sincronizar).
- **Errores esperados** (red caída, dispositivo que no responde) se explican; **errores inesperados** se registran completos en el diario y la persona ve «Algo falló al <acción>. Detalle en Ajustes › Sistema › Registro».
- Una acción que necesita root la pide a `aunori-raiz` (`08` §2); nunca usa `sudo`.

---

## 3. Lo delicado

- **Lo que se puede deshacer** se hace al primer clic y queda en el registro con Deshacer (§5): volumen, brillo, No molestar, perfil, paisaje, abrir un elemento, crear un evento.
- **Lo que no se puede deshacer, o se lleva datos,** se confirma en la misma línea de la interfaz antes de pedirlo al motor: olvidar una red, cambiar pantallas (con reversión), borrar un entorno o elemento, apagar o reiniciar, desconectar una cuenta con sus datos, restaurar una instantánea. Las marcadas `inocua` (abrir una app, ir a un lugar) no se deshacen, pero tampoco cambian nada: no se confirman. Puede depender del valor: vaciar las miniaturas es inocuo, porque se rehacen solas; vaciar la papelera, no. Con `pedir` además de `inocua` (apagar, hibernar, cerrar un grupo) se pregunta, pero nada se pierde: cada app pide guardar. `pedir_si` decide con el valor: cerrar una ventana no pregunta; cerrar cinco, sí.
- **Contraseñas:** se escriben en su formulario (red, 802.1X) o en el diálogo de permisos del shell; el registro nunca las guarda (se tapan antes de anotar).

---

## 4. Catálogo

Cada acción se declara en su módulo con `accion(...)`; `aunori accion catalogo` las lista con su orden y su resumen. Las áreas y sus órdenes están en §1.1.

- **Los aparatos se nombran como se habla** (`dispositivos.py`): «laptop», «la otra», «mis audífonos», o el identificador exacto. Si varios coinciden, se enlistan; si ninguno, dice los que hay.
- **`avisar(valor, origen)`:** lo que la persona debe saber además del resultado («la más cercana a 150 % es 160 %»). Va al final del `mensaje` y en `datos.aviso`. Con el origen se puede callar lo que solo importa a quien habla («sin micrófono no puedo oírte»).
- **`nota`:** una línea para el catálogo del asistente cuando el `uso` no alcanza («sin nombrarla, la que tiene el foco»). No se ve en ningún otro lado.
- **`persona`:** solo la hace la persona, desde su página o la terminal; no entra en el catálogo del asistente. Son las que lo apagan o lo quitan (`13` §13.1).
- **`mientras`** (solo en `lectura`): espera a la persona o tarda. El asistente la deja corriendo y dice esa frase («Elige la zona.»).

---

## 5. Registro y Deshacer

- **Registro:** `~/.local/state/aunori/acciones.log`, una línea JSON por acción: hora, identificador, valor nuevo, valor anterior, origen y resultado. Rota a los 5 MB, guarda 3.
- **Se ve** en Ajustes › Sistema › Registro, con filtros y «Deshacer» en cada línea que se pueda.
- **Deshacer:**
  - toda acción que se puede deshacer guarda su valor anterior;
  - tareas, agenda, entornos y elementos se guardan enteros, pero el registro anota **solo lo que cambió**: se puede deshacer algo aunque después haya habido otros cambios, y lo demás no se toca. Si eso mismo cambió después, lo dice. También si dejaría algo suelto: un entorno que ya tiene elementos no se deshace sin deshacer antes esos elementos;
  - al deshacer un borrado con carpetas, la carpeta vuelve de la papelera con lo que tenía;
  - `aunori accion deshacer [<id del registro>]` deshace la última (o esa);
  - el aviso de cada cambio hecho a la vista lleva Deshacer durante 10 s; después, queda en el registro;
  - lo que no se puede deshacer (formatear, vaciar la papelera) lo dice antes de hacerse.
- **Lo que no se registra:** lecturas, y los cambios de volumen y brillo continuos (solo el valor final de cada arrastre).
- **Las teclas de volumen, silencio, micrófono, brillo y música** las hace la interfaz al momento (`teclas volumen ±5`, `teclas medios siguiente`; PipeWire, `Brillo.qml` y `Medios.qml`), sin lanzar nada: al sostenerlas llegan 25 pasos por segundo y cada uno parte del anterior. No se registran: son como un arrastre. Subir el volumen también quita el silencio. Sin la interfaz, el atajo usa la orden directa (`wpctl`, `brightnessctl`).

---

## 6. Datos y estado

- **Solo el motor escribe** en `~/.config/aunori/` (`02` §4.3), siempre de forma atómica y con `version`.
- **Migraciones:** al leer una versión anterior, el motor la migra, deja copia en `~/.local/state/aunori/copias/` y lo anota.
- **Varios a la vez** (`compartido.py`): la interfaz, un atajo, el asistente, la sesión y Google cambian los mismos archivos, cada quien en su proceso. Una orden que toca datos espera a que termine la anterior (2.5 s como mucho); las que pueden tardar (red, Bluetooth, cuentas, respaldo…) no esperan ni hacen esperar. Y al guardar, si el archivo cambió desde que se leyó, se juntan las tres versiones por campo y por `id`: nadie borra lo que otro acaba de guardar. Si los dos cambiaron lo mismo, queda lo del último.
- **Limpieza:** al entrar a la sesión se quitan los archivos a medio escribir de Aunori con más de una hora y, en `copias/`, lo que pase de las 5 más nuevas de cada tipo (`datos.limpiar`).
- **Archivos de estado** para el shell (en `$XDG_RUNTIME_DIR/aunori/`): `energia.json` (perfil y motivo), `sesion.json` (entorno por pantalla, grupos), `cuentas.json` (sincronización). El shell los vigila; nunca pregunta en bucle.
- **Validación:** cada archivo tiene su esquema (`plantillas/esquemas/`). Un archivo dañado no rompe el escritorio: se usa la última copia buena y se avisa con «Restaurar» o «Ver detalle».

---

## 7. Servicios de sesión

| Servicio | Qué hace | Cuándo corre |
|---|---|---|
| `aunori-shell` | Quickshell con la configuración de Aunori | Siempre en Hyprland |
| `aunori-bloqueo` | La pantalla de bloqueo (`08` §5.6) | Solo con la sesión bloqueada; lo abre `aunori-bloquear` |
| `aunori-sesion` | Reloj del fondo y del paisaje, clima, color por hora (cada 15 min), árbitro de energía, compartir pantalla, eventos de pantallas | Siempre en Hyprland |
| `aunori-portapapeles` | Historial del portapapeles, con el filtro de contraseñas | Siempre en Hyprland |
| `aunori-sincronizar` | Google (Calendar, Tasks, Drive y avisos de Gmail) y, si se conecta, Aunori web y sus carpetas (`12`) | Solo con alguna cuenta o servidor conectado |

Cada servicio se reinicia solo si falla (3 veces en 1 min como máximo) y, si no puede, avisa una vez.

---

## 8. Comprobaciones

- Toda acción del catálogo tiene prueba de validar → aplicar → verificar → deshacer (con `--simular` donde aplicar no es seguro en una prueba).
- Ningún control de Ajustes ni mosaico del Centro de control cambia algo sin pasar por una acción del catálogo (prueba que cruza la interfaz con el catálogo). La misma prueba comprueba que todo se le puede pedir al asistente (`13` §16).
- La tabla de §1.1 coincide con `aunori accion catalogo`.
- Un `entornos.json` dañado a propósito: el escritorio arranca con la última copia buena y avisa.
- El tiempo de una acción libre, del clic al cambio visible, es menor a 150 ms.

---

## 9. En resumen

- **Deshacer** en el aviso durante 10 s; después, desde el registro.
- **Borrar un entorno o elemento se confirma** y va a la papelera; vaciar la papelera se hace a mano.
