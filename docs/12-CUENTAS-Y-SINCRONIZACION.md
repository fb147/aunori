# 12 — Cuentas y sincronización

**Para qué:** ver lo mismo en la PC y en el teléfono (agenda, pendientes, archivos de cada elemento y avisos de correo importante) usando **Google como herramienta de sincronización**, para no construir infraestructura propia. En el teléfono no se instala nada: se usan las apps de Google de siempre.

**Reglas:**
1. **Todo funciona sin conexión y sin cuenta.** Los datos viven en el equipo (`tareas.json`, `agenda.json`, las carpetas); Google es una copia que se concilia.
2. **Cada servicio es opcional** y se enciende por separado en Ajustes › Cuentas.
3. **Las claves van al llavero del sistema**, nunca a un archivo ni al repositorio.
4. **Lo mínimo:** solo los servicios y permisos que hacen falta para esto.
5. **Del correo solo llega el aviso:** nunca su contenido.

---

## 1. Qué se sincroniza

| Servicio | Qué | Dirección | En Aunori | En el teléfono |
|---|---|---|---|---|
| **Calendar** | Eventos (y, si se quiere, el horario de clases) | Las dos | Calendario, Inicio, isla | Google Calendar |
| **Tasks** | Pendientes y entregas, **una lista por elemento** | Las dos | Tarjeta del elemento, globo de la barra lateral, widget Pendientes | Google Tasks (o Calendar, que también las muestra) |
| **Drive** | **Una carpeta por elemento** | Las dos | La carpeta del elemento, en su lugar de siempre | Google Drive |
| **Gmail** | **Solo** avisos de correo importante y un contador | Solo leer | Avisos, widget Correo | Gmail |

Nada más: ni contactos, ni fotos, ni el resto del correo.

---

## 2. Conectar

### 2.1 Por qué hace falta un «cliente» propio

Google pide que cada programa que usa sus servicios esté registrado. Aunori es un dotfile sin servidor ni empresa detrás, así que **cada persona registra el suyo**, una sola vez, en unos 10 minutos. Sirve para los cuatro servicios.

### 2.2 El asistente de Ajustes › Cuentas › Google

Pasos con enlaces directos y los campos para pegar al final. Son los mismos si la guía la lleva el asistente (`13` §5.12) y salen del mismo archivo, `plantillas/guias/google.json`; si va con él, los dos marcan el mismo paso:
1. Entrar a la consola de Google Cloud y crear un proyecto («Aunori»).
2. Activar las API de Calendar, Tasks, Drive y Gmail (las que se vayan a usar): un botón por cada una.
3. Registrar la app en «Google Auth Platform», con público «Externo», y poner en «Información de la marca» la página principal (`https://github.com/fb147/aunori`), la política de privacidad (`PRIVACY.md` del repositorio) y `github.com` en «Dominios autorizados»; con un botón que copia cada una.
4. **Publicarla** (si se queda «En pruebas», Google corta el permiso a los 7 días).
5. Crear un cliente de tipo **App de escritorio**. Google enseña su secreto una sola vez.
6. Pegar el ID y el secreto en Aunori.
7. **Conectar:** se abre el navegador; Google avisará que la app «no está verificada» (es la propia); se elige «Avanzado › Ir a Aunori» y se dan los permisos.

Al terminar, Aunori guarda la llave en el llavero, prueba cada servicio y muestra ✓ o el error con qué hacer.

### 2.3 Permisos que se piden

| Servicio | Permiso | Por qué ese |
|---|---|---|
| Calendar | Leer y escribir eventos; leer la lista de calendarios | Crear y mover eventos desde Aunori |
| Tasks | Leer y escribir tareas | Las dos direcciones |
| Drive | Acceso a Drive | El permiso reducido solo ve lo que Aunori creó, y **no vería lo que se sube desde el teléfono**; por eso hace falta el completo. Aunori solo toca las carpetas vinculadas |
| Gmail | **Solo metadatos** (remitente, asunto, etiquetas) | Para saber qué es importante sin leer el contenido de ningún correo |

Solo se piden los de los servicios encendidos.

### 2.4 Sin cuenta de Google Cloud

Opción de **solo lectura** para el calendario: la «dirección secreta en formato iCal» de cada calendario. Se ve en Aunori, pero nada se crea en Google. El asistente también guía este camino. Tasks, Drive y Gmail necesitan el cliente. Sirve cualquier `.ics` (`ical.py`): con su zona horaria, sus repeticiones, sus excepciones y varios días. Se baja cada 15 min; si uno falla, lo suyo se queda como estaba.

---

## 3. Calendar

- **Calendarios:** se eligen con casillas; cada uno conserva su color. Uno recibe lo que se crea en Aunori (se recomienda crear «Aunori» en Google).
- **Rango:** de 30 días atrás a 365 adelante.
- **Correspondencia:** evento de Aunori (`titulo`, `fecha`, `hora`, `fin`, `hasta`, `elemento`, `recordar`) ↔ evento de Google (título, inicio con zona horaria, 1 h por omisión, día completo si no tiene hora; el elemento va en una marca al final de la descripción). Un `fin` anterior a `hora` es del día siguiente (22:00 a 02:00); `hasta` es el último día de lo que dura más de uno.
- **A Google va solo lo que cambió.** Cambiar el título de un viaje no le quita la descripción, el lugar, el enlace de la reunión ni sus días.
- **Recordatorios:** `recordar` son los minutos de los recordatorios de aviso del evento (`reminders.overrides` con `popup`; los de correo no). Se conservan en los dos sentidos. Un evento con «los de siempre» (`useDefault`) no lleva `recordar`, y Aunori usa los de su calendario, que Google manda con cada lista de eventos (`defaultReminders`). Se guardan en el estado de la sincronización (`avisos_cal`). Lo que Aunori crea sin `recordar` toma en Google los de siempre del calendario, igual que en el teléfono. Los avisos los da Aunori (`05` §5).
- **Horario de clases (opcional, por hacer):** se publica en un calendario aparte, «Aunori · Clases», como eventos que se repiten cada semana del periodo. Es de un solo sentido (Aunori → Google): las clases se editan en Aunori.
- **Calendarios ajenos** de solo lectura (familia, trabajo) se ven con su color y no se editan.

---

## 4. Tasks

- **Una lista por elemento:** al agregar un elemento se ofrece «Crear la lista «Álgebra» en Google Tasks» o elegir una existente (`09` §3.2). Los pendientes sin elemento van a la lista «Aunori».
- **Correspondencia:** pendiente de Aunori (`titulo`, `notas`, `vence`, `hecho`, `tipo`: tarea o entrega) ↔ tarea de Google (título, notas, fecha, completada). Google solo guarda la **fecha** de vencimiento, sin hora: si un pendiente tiene hora, va en las notas.
- Marcar o cambiar una tarea no toca sus notas. Si pasa a otro elemento, pasa a su lista; si el elemento cambia de nombre, su lista también.
- **Entregas** son pendientes de tipo «entrega»; en Google se ven como tareas normales con «Entrega ·» al inicio del título.
- Una tarea creada en el teléfono en la lista de Álgebra aparece en la tarjeta de Álgebra y en su globo.

---

## 5. Drive

- **Una carpeta por elemento:** al vincular, Aunori crea en Drive `Aunori/<entorno>/<elemento>/` (o se elige una existente) y la sincroniza con la carpeta local del elemento.
- **Cómo:** `rclone bisync` (de los repositorios oficiales), en las dos direcciones, solo para las carpetas vinculadas. La configuración de `rclone` va cifrada y su contraseña sale del llavero.
- **Cuándo:** cada 15 min, al guardar un archivo en una carpeta vinculada (con 30 s de espera para agrupar cambios), al volver la red y con «Sincronizar ahora».
- **Conflictos:** si un archivo cambió en los dos lados, se conservan los dos («informe.pdf» y «informe (teléfono).pdf») y se avisa. Nunca se pierde una versión.
- **Borrados:** un archivo borrado en un lado va a la papelera del otro (la de Drive o `gio trash`), nunca se elimina para siempre.
- **Archivos grandes:** más de 200 MB piden confirmación la primera vez.
- **(Opcional) Fotos desde el teléfono:** al llegar fotos nuevas a la carpeta de un elemento, aviso «2 fotos nuevas en Álgebra» con **Ver**.

---

## 6. Gmail

- **Qué es «importante»:** sin leer, en la bandeja principal y con la marca «Importante» de Gmail. Se puede cambiar a «solo de estos remitentes» en Ajustes.
- **Aviso** por cada correo importante nuevo: remitente y asunto, con **Abrir** (abre ese correo en el navegador). Se agrupan si llegan varios a la vez.
- **Contador** de importantes sin leer en el widget Correo (`09` §2.4).
- **Cuándo:** cada 5 min mientras haya red (solo pregunta si hay cambios desde la última vez).
- **Nunca** se descarga el contenido de un correo.

---

## 7. Cómo funciona por dentro

- **Servicio `aunori-sincronizar`** (de usuario, solo con alguna cuenta o Aunori web conectada). Lo hace todo; el shell solo lee su estado.
- **Calendar, Tasks y Gmail** por sus API web, con la biblioteca estándar de Python (sin bibliotecas de Google ni entornos virtuales). Cada sincronización pide **solo los cambios** desde la anterior.
- **Llave:** el permiso de Google (y el secreto del cliente) se guardan en el llavero (Secret Service). El archivo `cuentas.json` solo guarda el estado: servicios encendidos, última sincronización, errores.
- **Conciliación** (Calendar y Tasks), en cada vuelta:
  1. sube los cambios locales pendientes (altas, cambios, bajas);
  2. baja los cambios remotos;
  3. aplica a `agenda.json` y `tareas.json` por su identificador;
  4. **si algo cambió en los dos lados, gana la versión de Google**; la local se guarda en `~/.local/state/aunori/conflictos/` y se avisa «Cambió en los dos lados; quedó la del teléfono» con **Ver la mía**.
  5. **en Google solo se borra lo que la persona borró aquí**: cada orden que borra algo que está en Google lo anota en `~/.local/state/aunori/borradas.json`. Lo que falta por otra razón (un archivo dañado, un respaldo viejo) vuelve de Google y se avisa;
  6. si algo falla a la mitad, lo que sí se hizo queda guardado: la vuelta siguiente sigue desde ahí y nada se duplica.
- **Las carpetas de Drive van aparte**, en su propio hilo: pueden tardar minutos y lo demás no las espera.
- **Cuándo** (Calendar y Tasks): 10 s después de un cambio local, cada 15 min, al volver la red, al despertar y con «Sincronizar ahora».
- **Sin red:** todo se hace en local y queda pendiente; al volver, sube solo.
- **Primera conexión:** baja todo el rango y **pregunta antes de subir** lo que solo estaba en Aunori («¿Subir 12 pendientes y 3 eventos?»).

---

## 8. En pantalla

- **Calendario** (`05` §9): colores por calendario, ícono discreto en lo que viene de Google, «Sincronizado hace 3 min» y «Sincronizar ahora».
- **Tarjeta del elemento** (`05` §7): pendientes con su lista, punto de Drive en la carpeta.
- **Ajustes › Cuentas:** una tarjeta por servicio con su interruptor, estado, última sincronización, último error (con «Reintentar» o «Volver a conectar») y **Desconectar**.
- **Avisos:** solo si algo falla 3 veces seguidas o el permiso caducó.
- **Isla:** mientras sincroniza no se muestra nada (es silencioso); un ícono pequeño en el Calendario lo indica.

---

## 9. Desconectar

- **Desconectar Google** borra la llave del llavero y deja de sincronizar.
- **Lo local se queda:** eventos, pendientes y archivos siguen en el equipo.
- Opción, apagada de fábrica: «Quitar también lo que solo vino de Google» (va a la papelera).
- **Nunca** se borra nada en Google al desconectar. Al volver a conectar se compara todo de nuevo: lo que se quitó aquí entre tanto vuelve.
- Lo que la persona cambia durante una vuelta (una tarea, un servicio, desconectar) se respeta: se junta con lo que llegó y sube en la vuelta siguiente, 10 s después; si se desconectó, de esa vuelta no se guarda nada.

---

## 10. Comprobaciones

- Un evento creado en el Calendario de Aunori aparece en el teléfono en menos de 1 min; uno creado en el teléfono aparece en Aunori con «Sincronizar ahora» o en 15 min.
- Una tarea en la lista «Álgebra» del teléfono sube el globo de la ficha ALG; marcarla en Aunori la marca en el teléfono.
- Un PDF guardado en la carpeta de Álgebra aparece en Drive; una foto subida desde el teléfono a esa carpeta aparece en el equipo.
- El mismo archivo cambiado en los dos lados deja dos copias y avisa.
- Sin red: crear dos eventos y una tarea, reconectar, y suben solos.
- El mismo evento editado en los dos lados: queda el de Google y el aviso ofrece «Ver la mía».
- Un correo importante produce un aviso con «Abrir»; uno normal no.
- Desconectar deja todo lo local y no toca Google.
- Ningún token, secreto ni correo en el repositorio ni en archivos sin cifrar (`pruebas/portabilidad.sh` y revisión de `~/.config/aunori`).
- Con la dirección iCal secreta, nada intenta escribir.
- Un calendario iCal que llega cortado, o una página en su lugar, no quita ningún evento: se dice en Ajustes › Cuentas y se intenta en la vuelta siguiente.

---

## 11. Aunori web (opcional)

**Para qué:** ver y subir desde el teléfono o la tablet lo que Aunori tiene en el equipo, con un servidor propio en casa. Sin servidor no cambia nada: el grupo de Ajustes › Cuentas se queda en «Conectar» y el servicio no se enciende.

- **Conectar:** en Ajustes › Cuentas › Aunori web se escribe la dirección (`https://…ts.net`, por Tailscale). El equipo pide entrar y se aprueba **una vez** desde otro aparato, con un código de seis números. Aquí no se guarda ninguna contraseña ni llave: quien reconoce al equipo es Tailscale.
- **Qué viaja, en las dos direcciones:**

| En Aunori | En Aunori web |
|---|---|
| Pendientes (`tareas.json`) | Pendientes |
| Eventos de tipo examen, de hoy en adelante | Exámenes, con sus temas y su plan |
| Elementos de Escuela | Materias (nombre, sigla, color y horario) |
| Elementos de Trabajo | Proyectos |

- El resto se queda en el equipo: otros eventos, notas, correo y los elementos de ejemplo con que nace un entorno.
- **Conciliación:** se compara lo de aquí, lo de allá y lo último que tuvieron en común, campo por campo. Si los dos cambiaron lo mismo, queda lo más reciente; lo otro sigue en el historial de la web. La primera vez, si algo ya estaba en los dos lados, queda lo de la web y lo de aquí se guarda en Conflictos.
- **Borrar:** allá solo se borra lo que la persona borró aquí; «Deshacer» lo regresa a los dos. Una materia o un proyecto quitado aquí se queda allá, y al revés: su carpeta nunca se toca.
- **Cuándo:** al momento si la web avisa, y a los 5 s de un cambio local. Sin red se anota la hora de cada cambio y sube al volver. Si algo falla, se intenta cada vez con más calma, hasta 15 min.
- **Si el servidor vuelve a una copia vieja,** lo que aquí está más nuevo sube otra vez, y nada se borra aquí por faltar allá.
- **Lo que este Aunori no entiende** (un dato de una versión más nueva) no detiene lo demás: se dice en Ajustes › Cuentas.
- **Desconectar** olvida la dirección y en qué quedó; lo de los dos lados se queda.
- **Archivos:** `~/.config/aunori/enlace.json` (la dirección) y `~/.local/state/aunori/enlace.json` (en qué quedó). Por terminal: `aunori enlace estado | hoy | sincronizar | abrir | conectar <dirección> | desconectar`.
- **Comprobaciones:** `pruebas/f13-cuentas/enlace.py`, contra una web falsa con las mismas reglas.

### 11.1 También las carpetas (opcional, apagado de fábrica)

Se enciende en Ajustes › Cuentas › «También tus carpetas».

- **Un proyecto** queda igual en los dos lados. Si allá no tiene carpeta, recibe `Proyectos/<nombre>`.
- **De una materia** solo sube lo que hay aquí y lo que cambie de eso: lo de allá puede pesar varios GB y no se baja. Quitar o mover algo en un lado no cambia el otro.
- **Lo que cambió en un lado** pasa al otro con su fecha, y la versión de antes queda en la papelera de ese lado (en la web, una por día).
- **Lo que cambió en los dos** se queda dos veces: lo de aquí conserva su nombre y lo de allá se guarda junto, con la fecha.
- **Lo que se quita** va a la papelera del otro lado. Si falta mucho de golpe (todo, o más de 10 archivos y un tercio), no se quita nada y se pregunta. Cambiar de nombre una carpeta no cuenta como perderla.
- **Nada se quita por perder una carpeta:** si la de aquí no está, no se hace nada; si la de allá no está, o la web volvió a una copia vieja, vuelve a subir.
- **No van:** lo oculto (`.git`, `.env`), los enlaces, `node_modules` y parecidas, las descargas a medias y las llaves privadas.
- **Cuándo:** se mira aquí cada 45 s, y se habla con la web solo si algo cambió en un lado o cada 15 min. Un archivo que se está guardando espera. Una subida cortada sigue donde iba.
- **Archivos:** `~/.local/state/aunori/carpetas.json` (cómo van) y `carpetas/<ficha>.json` (en qué quedó cada una). Por terminal: `aunori enlace carpetas <sí|no>`, `carpetas-ya` y `faltantes <elemento> <quitar|regresar>`.
- **Comprobaciones:** `pruebas/f13-cuentas/carpetas.py`.

### 11.2 Encargos desde Aunori web

En la página de un proyecto o una materia, Nori puede proponer «un cambio en tus archivos». La web no lo hace: lo guarda, y lo hace esta computadora cuando está encendida y tiene esa carpeta (11.1). Es un encargo de siempre (13 §12), con tres diferencias:

- **Nunca se guarda solo,** aunque en Ajustes esté así. La propuesta se manda a la web para verla desde el teléfono, y se aplica aquí al aprobarla, con Deshacer. También se puede ver y aplicar desde el aviso de esta computadora.
- **Lo que podría ejecutarse o alterar el proyecto** (oculto, con permiso de ejecución, scripts como `.sh`/`.py`/`.js`/`.ts` o archivos de compilación como `Makefile`, `Dockerfile`, `package.json`, `pyproject.toml`) no se aplica desde lejos: se revisa aquí.
- **El agente corre aislado y sin leer claves:** cuando `bwrap` está disponible, Claude Code corre en solo lectura sobre esa carpeta y `textos/` ocultando el resto de `$HOME` y los sockets de sesión, con patrones de secretos negados en `Read`, `Grep` y `Glob`, y sin permisos personales de Claude Code. Tampoco sigue enlaces simbólicos al leer ni al aplicar.

Si el archivo cambió entre la propuesta y el sí, no se aplica nada y se dice. Archivo: `~/.local/state/aunori/encargos-web.json`. **Comprobaciones:** `pruebas/f13-cuentas/encargos_web.py`.

### 11.3 Hacia dónde va cada cosa

En cada vuelta del enlace se trae lo que Aunori web ya calculó, para verlo sin abrirla (`motor/aunori/rumbo.py`, `Rumbo.qml`):

- **En Inicio, lo más urgente:** una sola cosa, bajo el saludo, con su día. Con algo para hoy o mañana tiene un halo que respira en la pantalla que se usa; nunca en rojo. Si nada urge, no está.
- **En un proyecto, «Hacia dónde va»:** su objetivo, la meta de ahora con cuántas lleva, y qué sigue. Las metas son también pendientes; ahí dejan de repetirse en la lista de al lado.
- **En las entregas:** si Nori vio que a una le falta algo, o si está lista y falta entregarla.
- **Solo se ve.** Un toque lo abre en Aunori web (`aunori enlace abrir "#/pendiente/…"`), que es donde se cambia.
- **Sin servidor no existe,** y si el servidor está apagado se ve lo último, con el día bien contado.
- **Qué baja:** pendientes, exámenes, objetivos y metas. **Qué no baja:** comidas, sueño, hábitos, personas ni la bitácora.
- **Qué sube:** los apuntes cortos que las IA dejan en `.aunori/conversaciones.jsonl` de las carpetas copiadas (11.1), para la bitácora de la web. Cada uno, una vez.

Archivo: `~/.local/state/aunori/rumbo.json`. **Comprobaciones:** `pruebas/f13-cuentas/rumbo.py`.

---

## 12. En resumen

- **Cliente propio de Google**, con el asistente guiado.
- **Permiso completo de Drive;** Aunori solo toca las carpetas vinculadas.
- **Gmail solo con metadatos:** nunca se lee un correo; solo «Abrir».
- **Horario de clases en Google:** por hacer; opcional, de un solo sentido, en su propio calendario.
- **Fotos desde el teléfono:** el aviso con **Ver**.
