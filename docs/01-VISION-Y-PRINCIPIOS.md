# 01 — Visión y principios

## 1. La visión en una frase

**Aunori es un escritorio que se acomoda a lo que vas a hacer:** eliges en qué entorno estás (estudiar, trabajar, descansar) y el equipo entero se prepara, con calma, calidez y claridad. Todo se ve, todo se puede cambiar a la vista y nada se pierde.

---

## 2. Para quién es

- **Primero, para quien lo construye.** Una persona que estudia y trabaja en proyectos, en una laptop con una pantalla externa a veces. Necesita pasar de una materia a otra, de un proyecto a otro, sin perder el hilo, y ver lo mismo en la PC y en el teléfono.
- **Después, para cualquiera.** Como dotfile, Aunori no lleva materias, nombres ni rutas de nadie. Quien lo instala empieza en blanco y lo llena con sus propios entornos.
- **No hace falta saber de Linux para usarlo.** Todo lo que se configura tiene su página en Ajustes o su (+) en pantalla. La terminal es opcional.
- **Tiene que ser intuitivo.** Quien lo instala por primera vez debe entender, sin manual, cómo crear un entorno, agregar una materia o un proyecto y cambiar de uno a otro. Si algo necesita explicación, el diseño se corrige; no se agrega texto.

---

## 3. Cómo se siente

| Sensación | Qué significa en la práctica |
|---|---|
| **Calma** | Nada parpadea, nada rebota, nada interrumpe sin motivo. En reposo nada se mueve. Los avisos se van solos; No molestar se respeta |
| **Calidez** | Colores cálidos, en cinco paisajes que cambian con la hora, del día al atardecer y la noche. Un fondo de luz que cambia con la hora y el clima. Sonidos suaves de madera y campana |
| **Claridad** | Cada cosa está en un solo lugar y se entiende sin leer un manual. Una barra, un nivel. Los errores se explican donde ocurren |
| **Respuesta** | Todo gesto responde: el puntero ilumina, pulsar hunde, arrastrar atrae. Nunca se espera a una animación |
| **Confianza** | Lo que se cambia se puede deshacer. Lo que se borra va a la papelera. Lo delicado se confirma. Ninguna contraseña queda en un registro |

---

## 4. Lo que hace distinto a Aunori

1. **Entornos, no carpetas sueltas.** Aunori empieza con uno solo, **Personal**, y cada quien agrega los suyos desde plantillas que son cascarones con sugerencias: **Escuela**, **Trabajo**, **Medios**, **Juegos** o **Vacía**. Cada entorno se crea, se renombra, se edita, se pausa, se archiva y se borra desde la interfaz. Cada entorno trae sus escritorios, sus apps en el muelle, sus materias o proyectos en la barra lateral, su perfil de energía y sus avisos. Cambiar de entorno es cambiar de contexto completo, en un fundido de 300 ms (`06`).
2. **Vidrio con luz.** Las superficies dejan ver el fondo desenfocado y se iluminan en los bordes, al estilo de HarmonyOS 7, pintadas con la paleta de Aunori (`03`).
3. **Un fondo vivo.** Luz, color y forma que dibuja el propio sistema: orbes, cintas de seda y el sol, que cruza el cielo con la hora real y cambia con el clima (`03` §6.5, `05` §18).
4. **Todo se personaliza a la vista.** Modo editar, (+) transparentes al final de lo que se puede llenar, menús «Editar…» y panel de Atajos. Cada cambio se guarda al momento y se puede deshacer (`09`).
5. **Solo el escritorio.** Todo se hace con un clic, un atajo o una fila de Ajustes, y cada cambio pasa por la orden `aunori`, con registro y Deshacer.
6. **Lo mismo en la PC y en el teléfono.** Calendario, tareas, archivos de cada materia o proyecto y avisos de correo importantes se sincronizan con Google. Google es la herramienta de sincronización; Aunori no depende de él para funcionar (`12`).

---

## 5. Los cuatro pilares

| Pilar | Qué promete | Documentos |
|---|---|---|
| **Organización** | Entornos, elementos (materias, proyectos, colecciones), grupos de escritorios y un calendario que manda | `06`, `12` |
| **Estética funcional** | Bonito y útil a la vez: cada adorno sirve para algo | `03`, `04`, `05` |
| **Personalización a la vista** | Cambiar sin archivos, con Deshacer | `09` |
| **Compartible y seguro** | Instalador, módulos, nada personal, root con lista cerrada | `08`, `10` |

---

## 6. Principios que no se rompen

Cada pieza nueva se revisa contra esta lista antes de construirse.

### 6.1 Organización y datos
1. **Nada fijo en el código.** Materias, proyectos, colecciones, apps, pantallas, distribución del teclado: todo son datos o se detecta. La escuela es una plantilla más.
2. **Un solo modelo de escritorios** para todo: cada cosa en la que se trabaja abre su grupo (`06`).
3. **Todo lo que se crea se puede editar y borrar** desde la interfaz: entornos, materias, proyectos, colecciones, apps del muelle, fichas de la barra lateral, widgets y atajos. Nada viene amarrado.
4. **Nada se pierde.** Pausar y archivar no borran. Borrar manda a la papelera (`gio trash`). Cada cambio hecho a la vista ofrece Deshacer.
5. **Una sola fuente de verdad por dato.** Cada dato vive en un solo archivo de `~/.config/aunori/` y quien lo necesita lo lee de ahí. Nadie guarda copias que se desincronicen.

### 6.2 Uso
6. **Teclado y ratón por igual.** Todo lo que se hace con el ratón tiene camino por teclado, y al revés. El foco de teclado siempre se ve.
7. **Nunca se espera a una animación.** Toda animación se interrumpe; el teclado nunca queda bloqueado (`04`).
8. **Un panel a la vez.** Abrir uno cierra el anterior. Esc o un clic fuera cierran lo que está abierto.
9. **Los errores se explican donde ocurren,** con lo que hay que hacer. Lo que el equipo no puede hacer se marca «No disponible», con el motivo, en lugar de esconderse.
10. **Funciona sin cuentas y sin red.** Google y la red agregan; nunca son requisito para usar el escritorio.

### 6.3 Aspecto
11. **Funcional y estético.** Nada plano en superficies grandes; nada de íconos grises de un trazo en lo principal; ninguna barra sin diseño (`03` §2).
12. **Lo funcional va primero; lo visual es la piel.** Cada adorno tiene que servir para algo: orientar, confirmar, avisar.
13. **Cero colores escritos a mano.** Todo color sale de un token del tema (`03`). Se comprueba con una prueba automática.
14. **El contraste no se negocia.** Mínimos WCAG comprobados en todos los paisajes y a toda hora.

### 6.4 Rendimiento
15. **En reposo, nada se mueve.** Ninguna animación en bucle; CPU del shell en reposo **menor a 1 %**; memoria del shell **menor a 500 MB**.
16. **Estado por eventos, no por consultas periódicas.** El shell escucha a PipeWire, UPower, NetworkManager, BlueZ, MPRIS, Hyprland y los archivos de estado.

### 6.5 Seguridad y respeto
17. **Lo delicado se confirma.** Lo que no se puede deshacer, o se lleva datos, se confirma en la misma línea antes de hacerse (`07` §3).
18. **Las contraseñas solo se escriben en su formulario.** El de Ajustes o el diálogo de permisos del shell; ningún registro las guarda.
19. **Root solo por `aunori-raiz`,** con una lista cerrada de acciones y su regla de polkit. Nunca se escriben registros del controlador embebido (EC).
20. **No molesta en las pruebas.** Ninguna prueba hace sonar las bocinas ni apaga Wi-Fi, Bluetooth o pantallas sin un temporizador que lo revierta.
21. **Nada personal en el repositorio.** Ni nombres, ni rutas `/home/…`, ni coordenadas, ni cuentas, ni claves. Lo comprueba `pruebas/portabilidad.sh`.

### 6.6 Construcción
22. **Diseño antes de código.** Cada pieza se diseña en estos documentos y se aprueba antes de escribirse.
23. **Una pieza a la vez, probada en vivo.** No se pasa a la siguiente hasta que la anterior cumple sus criterios en el equipo real.
24. **Cada componente en su archivo.** Un componente QML nuevo nunca va en línea dentro de otro (`11`).

---

## 7. Lo que Aunori no es

- **No es un escritorio genérico** con íconos en una cuadrícula. Su unidad es el entorno, no la carpeta.
- **No es una copia de HarmonyOS.** Toma su lenguaje visual (luz, vidrio, profundidad, respuesta); no copia marcas, logotipos, fuentes, imágenes ni sonidos de Huawei.
- **No depende de la nube.** Google sincroniza; si falta, todo sigue funcionando con los datos locales.
- **No es un tablero de control del hardware.** Lo del equipo (energía, ventiladores, reposo) se decide solo, con un árbitro, y se explica; no se pide micro-gestionarlo.
- **No es para una sola persona.** La primera instalación es de quien lo construye, pero todo lo personal vive fuera del repositorio.

---

## 8. Un día con Aunori

Para fijar la visión en algo concreto. Los detalles están en `06`.

1. **7:40.** Se enciende la laptop. Tras la contraseña del disco, la pantalla de entrada (con el tema de Aunori y el fondo al amanecer) ofrece Hyprland; se escribe la contraseña y la tarjeta se funde con el escritorio. Aunori abre **Escuela**, el último entorno usado (esta persona lo agregó desde su plantilla; el primer día solo había «Personal»). En Inicio: saludo, la próxima clase (Álgebra, 8:00, en 20 min) y dos entregas de la semana.
2. **7:55.** Aviso discreto: «Álgebra en 5 min». Un clic en la ficha **ALG** de la barra lateral abre su grupo: Dolphin en la carpeta de la materia y Obsidian en sus apuntes, en el escritorio 1.
3. **9:30.** Termina la clase. Una tarea nueva se anota desde el teléfono en Google Tasks, en la lista de Álgebra. Al momento aparece en la ficha de la materia y en Inicio.
4. **14:00.** `Super + ↓`, «Proyectos», soltar. Fundido de 300 ms: otro muelle, otras fichas, otro perfil de energía. Los escritorios de Escuela siguen abiertos, ocultos.
5. **16:10.** Abre el grupo del proyecto de Radio desde la barra lateral y pone No molestar una hora desde el Centro de control.
6. **21:00.** `Super + ↓`, «Juegos»: Steam en su grupo, modo Juego de energía y No molestar. La música que sonaba sigue en la cápsula de la barra, venga del entorno que venga. Calendario: mañana entrega a las 10:00; el teléfono lo sabe también.
7. **23:30.** Se cierra la tapa sin monitor: suspende y, a los pocos minutos, hiberna. En la funda, el equipo está apagado y frío.

---

## 9. En resumen

- **Al entrar se abre el último entorno usado.**
- **Modular:** en el primer arranque solo hay «Personal»; los demás se agregan desde plantillas (Escuela, Trabajo, Medios, Juegos, Vacía), y todo se puede editar y borrar.
