# 07 — Motor y acciones

El motor es **la única puerta de los cambios** (`02` §1). Este documento fija la orden `aunori`, el contrato de cada acción, lo que se confirma, el catálogo, el registro y Deshacer, y cómo guarda los datos.

---

## 1. La orden `aunori`

```text
aunori <área> <orden> [argumentos] [--json] [--origen shell|atajo|sesion|cli] [--simular]
```

- **`--json`:** responde `{"ok": bool, "mensaje": str, "datos": {…}}`. El shell siempre la usa.
- **`--origen`:** quién lo pide; queda en el registro (§5). Por omisión, `cli`.
- **`--simular`:** valida y dice qué haría, sin cambiar nada. Lo usan las pruebas y quien quiera ver qué cambiaría.
- **`--confirmado`:** la persona ya confirmó; sin ella, `aunori respaldo clave` no muestra la clave en una terminal. **`--arrastre`:** un paso intermedio de un deslizador; se aplica y verifica pero no se registra (§5).
- **`mensaje`** está en el idioma de Aunori, dice lo que pasó y, si falló, qué hacer: «No encontré la red “Casa”. Revisa el nombre o acércate al router».
- **Código de salida:** 0 si `ok`, 1 si falló la acción, 2 si la orden está mal escrita.
- **Lecturas** (`estado`, `listar`) no cambian nada y no se registran.
- El área `accion` tiene `listar [n]`, `deshacer [id]` y `catalogo`. Las órdenes del instalador (`instalacion`, `hardware`) también pasan por `aunori`, fuera del catálogo. Igual el área `hypr`: `aunori hypr pantallas` (detecta y escribe `pantallas.json`) y `aunori hypr generar [--sin-aplicar]` (escribe `~/.cache/aunori/hypr/datos.lua` y llama a `AUNORI.recargar()`). Toda acción de apariencia y cada paso de `aunori-sesion` la regeneran, así los bordes siguen la hora.

### 1.1 Áreas

| Área | Órdenes |
|---|---|
| `red` | avion, conectar, olvidar, vpn, vpn-importar, vpn-quitar, wifi |
| `bt` | conectar, desconectar, emparejar, encendido, olvidar |
| `sonido` | entrada, microfono, salida, silenciar, vol, vol-entrada |
| `pantalla` | ajustar, brillo, interna, luz-horario, luz-intensidad, luz-nocturna, modo |
| `energia` | automatico, boton, hibernar-tras, inactividad, no-dormir, perfil, siguiente, tapa |
| `sesion` | apagar, bloquear, hibernar, reiniciar, salir, suspender (salir, reiniciar y apagar aceptan `reabrir` o `limpio`; lectura: retomar, descartar) |
| `avisos` | no-molestar, no-molestar-horario |
| `entrada` | arranque, numlock, raton, repeticion, teclado, touchpad |
| `atajos` | activar, agregar, quitar, restaurar, tecla |
| `alm` | expulsar, limpiar |
| `entorno` | archivar, borrar, crear, desarchivar, editar, entrar, inicio, pausar, sembrar, widget (lectura: aqui, archivos, editor, listar, terminal) |
| `elemento` | agregar, arranque, calificar, descalificar, editar, horario, ordenar, quitar |
| `grupo` | cerrar, empezar, ir, mover, nuevo |
| `agenda` | agregar, borrar |
| `tareas` | agregar, borrar, hecha |
| `recordatorios` | activos, clases, entregas, eventos (lectura: proximos) |
| `cuentas` | cliente, conectar, conflicto-descartar, desconectar, ical, servicio, vincular |
| `apariencia` | atmosfera, bloqueo, boton, clima, diario, fondo, hora, imagen, imagen-paleta, luz, mosaicos, paisaje, profundidad, reducido, ritmo, sonidos, teclado_brillo, transparencia, variante |
| `apps` | avisos, inicio, predeterminada |
| `priv` | cortafuegos-activar, recientes |
| `fecha` | formato, ntp, zona |
| `acc` | ajustar |
| `sis` | actualizar, instalar |
| `ajustes` | apoyo, bienvenida, idioma, llegada, recorrido |
| `clima` | olvidar, ubicar |
| `respaldo` | activar, carpetas, cuando, destino |
| `juegos` | instalar, jugar, modo, sincronizar |
| `captura` | color, editar, grabar, pantalla, qr, texto, ventana, zona |
| `accion` | El registro: listar, deshacer, catálogo |

**El lugar de ahora, para scripts y apps.** `aunori entorno aqui --json` dice el entorno, el elemento, su carpeta, su `CONTEXTO.md` y sus pendientes; en Libre, `libre: true` y la carpeta personal. `aunori entorno terminal|editor|archivos [app]` abre esa app en esa carpeta con las variables `AUNORI_ENTORNO`, `AUNORI_ELEMENTO`, `AUNORI_CARPETA`, `AUNORI_PROYECTO` y `AUNORI_CONTEXTO_MD` (en Libre, solo `AUNORI_LIBRE=1`). El muelle y los atajos las usan para que la terminal, el editor y el administrador de archivos nazcan en la carpeta del lugar. El editor recibe `--profile <entorno>` solo si ese perfil ya existe en él: un perfil nuevo vendría vacío, sin extensiones ni ajustes.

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
- **Lo que no se puede deshacer, o se lleva datos,** se confirma en la misma línea de la interfaz antes de pedirlo al motor: olvidar una red, cambiar pantallas (con reversión), borrar un entorno o elemento, apagar o reiniciar, desconectar una cuenta con sus datos, restaurar una instantánea.
- **Contraseñas:** se escriben en su formulario (red, 802.1X) o en el diálogo de permisos del shell; el registro nunca las guarda (se tapan antes de anotar).

---

## 4. Catálogo

Cada acción se declara en su módulo con `accion(...)`; `aunori accion catalogo` las lista con su orden y su resumen. Las áreas y sus órdenes están en §1.1.

---

## 5. Registro y Deshacer

- **Registro:** `~/.local/state/aunori/acciones.log`, una línea JSON por acción: hora, identificador, valor nuevo, valor anterior, origen y resultado. Rota a los 5 MB, guarda 3.
- **Se ve** en Ajustes › Sistema › Registro, con filtros y «Deshacer» en cada línea que se pueda.
- **Deshacer:**
  - toda acción que se puede deshacer guarda su valor anterior;
  - `aunori accion deshacer [<id del registro>]` deshace la última (o esa);
  - el aviso de cada cambio hecho a la vista lleva Deshacer durante 10 s; después, queda en el registro;
  - lo que no se puede deshacer (formatear, vaciar la papelera) lo dice antes de hacerse.
- **Lo que no se registra:** lecturas, y los cambios de volumen y brillo continuos (solo el valor final de cada arrastre).
- **Las teclas de volumen y brillo** (`aunori sonido vol ±N --origen atajo`, `aunori pantalla brillo ±N --origen atajo`) dan un paso relativo directo en `motor/bin/aunori`, sin cargar el motor (~35 ms en vez de ~105 ms, sin carreras con la tecla pulsada), y no se registran: son como un arrastre. Si el paso falla, sigue la acción completa, que explica el error.

---

## 6. Datos y estado

- **Solo el motor escribe** en `~/.config/aunori/` (`02` §4.3), siempre de forma atómica y con `version`.
- **Migraciones:** al leer una versión anterior, el motor la migra, deja copia en `~/.local/state/aunori/copias/` y lo anota.
- **Archivos de estado** para el shell (en `$XDG_RUNTIME_DIR/aunori/`): `energia.json` (perfil y motivo), `sesion.json` (entorno por pantalla, grupos), `cuentas.json` (sincronización). El shell los vigila; nunca pregunta en bucle.
- **Validación:** cada archivo tiene su esquema (`plantillas/esquemas/`). Un archivo dañado no rompe el escritorio: se usa la última copia buena y se avisa con «Restaurar» o «Ver detalle».

---

## 7. Servicios de sesión

| Servicio | Qué hace | Cuándo corre |
|---|---|---|
| `aunori-shell` | Quickshell con la configuración de Aunori | Siempre en Hyprland |
| `aunori-sesion` | Reloj del fondo y del paisaje, clima, color por hora (cada 15 min), árbitro de energía, compartir pantalla, eventos de pantallas | Siempre en Hyprland |
| `aunori-portapapeles` | Historial del portapapeles, con el filtro de contraseñas | Siempre en Hyprland |
| `aunori-sincronizar` | Google: Calendar, Tasks, Drive y avisos de Gmail (`12`) | Solo con alguna cuenta conectada |

Cada servicio se reinicia solo si falla (3 veces en 1 min como máximo) y, si no puede, avisa una vez.

---

## 8. Comprobaciones

- Toda acción del catálogo tiene prueba de validar → aplicar → verificar → deshacer (con `--simular` donde aplicar no es seguro en una prueba).
- Ningún control de Ajustes ni mosaico del Centro de control cambia algo sin pasar por una acción del catálogo (prueba que cruza la interfaz con el catálogo).
- La tabla de §1.1 coincide con `aunori accion catalogo`.
- Un `entornos.json` dañado a propósito: el escritorio arranca con la última copia buena y avisa.
- El tiempo de una acción libre, del clic al cambio visible, es menor a 150 ms.

---

## 9. En resumen

- **Deshacer** en el aviso durante 10 s; después, desde el registro.
- **Borrar un entorno o elemento se confirma** y va a la papelera; vaciar la papelera se hace a mano.
