// SPDX-License-Identifier: GPL-3.0-or-later
// Índice de Ajustes (05 §16, condición 5): las 20 páginas y cada fila con sus sinónimos, para que
// el buscador las encuentre sin cargar las páginas. pruebas/f11-ajustes cruza este índice con los
// títulos de las filas de cada Pag*.qml.
.pragma library

var PAGINAS = [
    { id: "red", titulo: "Red", icono: "wifi", archivo: "Red" },
    { id: "bt", titulo: "Bluetooth", icono: "bluetooth", archivo: "Bluetooth" },
    { id: "sonido", titulo: "Sonido", icono: "volumen", archivo: "Sonido" },
    { id: "pantallas", titulo: "Pantallas", icono: "pantalla", archivo: "Pantallas" },
    { id: "apariencia", titulo: "Apariencia", icono: "sol", archivo: "Apariencia" },
    { id: "entornos", titulo: "Entornos", icono: "casa", archivo: "Entornos" },
    { id: "avisos", titulo: "Notificaciones", icono: "campana", archivo: "Avisos" },
    { id: "teclado", titulo: "Teclado y atajos", icono: "teclado", archivo: "Teclado" },
    { id: "raton", titulo: "Ratón y touchpad", icono: "dedo", archivo: "Raton" },
    { id: "apps", titulo: "Apps", icono: "apps", archivo: "Apps" },
    { id: "energia", titulo: "Energía", icono: "bateria", archivo: "Energia" },
    { id: "almacenamiento", titulo: "Almacenamiento", icono: "carpeta", archivo: "Almacenamiento" },
    { id: "impresoras", titulo: "Impresoras", icono: "archivo", archivo: "Impresoras" },
    { id: "privacidad", titulo: "Privacidad y seguridad", icono: "candado", archivo: "Privacidad" },
    { id: "fecha", titulo: "Fecha e idioma", icono: "calendario", archivo: "Fecha" },
    { id: "accesibilidad", titulo: "Accesibilidad", icono: "ojo", archivo: "Accesibilidad" },
    { id: "respaldo", titulo: "Respaldo", icono: "escudo", archivo: "Respaldo" },
    { id: "sistema", titulo: "Sistema", icono: "ajustes", archivo: "Sistema" },
    { id: "cuentas", titulo: "Cuentas", icono: "cara", archivo: "Cuentas" },
    { id: "asistente", titulo: "Asistente", icono: "microfono", archivo: "Asistente" }
]

// [página, título de la fila (igual al de su Fila), sinónimos]
var FILAS = [
    ["asistente", "Usar el asistente", "asistente ia inteligencia artificial apagar encender desactivar activar quitar nori"],
    ["asistente", "Nombre", "asistente nombre llamar presentar ia voz"],
    ["asistente", "Teclas", "asistente super espacio tecla hablar dictar atajo"],
    ["asistente", "Voz", "asistente voz hablar respuesta en voz alta piper sintetizador"],
    ["asistente", "Escuchar las voces", "asistente voz muestra escuchar probar bajar descargar"],
    ["asistente", "Velocidad de la voz", "asistente voz velocidad rápida lenta"],
    ["asistente", "Al cumplir una orden", "asistente voz tono callar silencio orden confirmar listo"],
    ["asistente", "Hablarle encima lo calla", "asistente interrumpir callar parar hablar encima prioridad voz"],
    ["asistente", "Sonidos al escuchar", "asistente sonido nota campanita señal escuchar empezar terminar"],
    ["asistente", "Luz arriba de la pantalla", "asistente luz borde señal animación color escuchar contestar"],
    ["asistente", "Claude Code en voz alta", "asistente voz leer respuesta claude code terminal escuchar"],
    ["asistente", "IA preferida", "asistente ia inteligencia claude antigravity opencode deepseek cerebro modelo"],
    ["asistente", "Conocer tu agenda y tus tareas", "asistente agenda tareas notas eventos privacidad datos lugares"],
    ["asistente", "Conocer tu equipo", "asistente pantallas redes bluetooth volumen batería privacidad datos aparatos"],
    ["asistente", "Guardar lo que escribe", "asistente encargo archivos código documentos revisar permiso guardar"],
    ["asistente", "Documentos nuevos", "asistente documento archivo word excel libreoffice odt docx crear"],
    ["asistente", "Preparar correos en", "asistente correo email gmail outlook borrador escribir"],
    ["asistente", "Ver la ventana activa", "asistente privacidad ventana título contexto"],
    ["asistente", "Leer archivos", "asistente privacidad leer archivos documentos carpeta permiso word pdf"],
    ["asistente", "Ver la pantalla", "asistente privacidad captura pantalla ventana ver imagen error"],
    ["asistente", "Modo juego", "asistente juego jugar videojuego compañero consejos guía spoilers"],
    ["asistente", "Despertar con su nombre", "asistente palabra clave despertar nombre manos libres micrófono"],
    ["asistente", "Oír su nombre con música", "asistente palabra nombre música audífonos bocina escuchar"],
    ["asistente", "Enseñarle mi voz", "asistente voz nombre aprender timbre reconocer llamar entrenar gritar"],
    ["asistente", "Sensibilidad", "asistente palabra clave nombre despertar sensibilidad parecido"],
    ["asistente", "Seguir la conversación", "asistente conversación seguir hablar escuchar otra vez continuar"],
    ["asistente", "Pausar lo que suena", "asistente pausar música video medios escuchar hablar silencio"],
    ["asistente", "Reconocer la voz", "asistente micrófono whisper oído transcribir reconocimiento modelo"],
    ["asistente", "Modelo y esfuerzo", "asistente ia claude haiku antigravity gemini opencode deepseek pensar máximo rápido"],
    ["asistente", "Con qué reconoce", "asistente whisper gráfica nvidia procesador rápido lento aceleración"],
    ["asistente", "Mantener cargado", "asistente memoria modelo rápido cargado whisper"],
    ["asistente", "Signos hablados", "asistente dictado dictar punto coma signos escribir"],
    ["asistente", "Guardar las conversaciones", "asistente bitácora conversaciones historial registro markdown"],
    ["asistente", "Cuánto tiempo", "asistente bitácora días borrar conversaciones viejas"],
    ["asistente", "Quitar del equipo", "asistente ia desinstalar eliminar borrar modelos voces liberar espacio"],
    ["red", "Wi-Fi", "wifi inalámbrica internet red conexión"],
    ["red", "Red por cable", "ethernet cable red conectada puerto"],
    ["red", "Modo avión", "avion radios desconectar todo"],
    ["red", "Redes", "conectar contraseña red wifi disponible olvidar"],
    ["red", "VPN", "vpn wireguard openvpn túnel privada importar quitar"],
    ["bt", "Bluetooth", "bt inalámbrico audífonos"],
    ["bt", "Dejar que otros lo vean", "visible descubrible detectable nombre teléfono"],
    ["bt", "Aparatos", "vincular emparejar conectar audífonos bocina ratón teclado control mando teléfono olvidar dispositivos"],
    ["sonido", "Suena por", "salida bocinas audífonos altavoz monitor dispositivo de salida"],
    ["sonido", "Volumen", "volumen sonido fuerte bajo"],
    ["sonido", "Silenciar", "silencio mudo sin sonido"],
    ["sonido", "Escucha con", "entrada micrófono mic grabar dispositivo de entrada"],
    ["sonido", "Volumen del micrófono", "micrófono ganancia entrada voz"],
    ["sonido", "Silenciar el micrófono", "mute micrófono callar"],
    ["sonido", "Prueba el micrófono", "micrófono probar nivel me oyen no se oye"],
    ["sonido", "Volumen de cada app", "volumen de una app música navegador mezclador"],
    ["sonido", "Sonidos del sistema", "efectos sonido avisos clic"],
    ["pantallas", "Brillo", "brillo luz pantalla oscuro"],
    ["pantallas", "Luz nocturna", "luz azul noche cálida filtro"],
    ["pantallas", "Intensidad", "luz nocturna intensidad cálida kelvin filtro"],
    ["pantallas", "Encender sola", "luz nocturna horario sol atardecer encender sola programar"],
    ["pantallas", "Horas", "luz nocturna horario desde hasta horas"],
    ["pantallas", "Encender un rato", "luz nocturna temporizador apagar hasta mañana minutos"],
    ["pantallas", "Varias pantallas", "monitor externo duplicar extender proyector hdmi segunda"],
    ["pantallas", "Pantalla principal", "monitor principal primera cuál empieza sesión ventanas"],
    ["pantallas", "Resolución", "resolución tamaño pantalla monitor píxeles"],
    ["pantallas", "Frecuencia", "hz hercios frecuencia refresco fluido 144 240"],
    ["pantallas", "Escala", "escala tamaño textos zoom hidpi"],
    ["pantallas", "Orientación", "girar rotar vertical horizontal orientación monitor de lado al revés"],
    ["pantallas", "Dónde está", "posición lado izquierda derecha arriba abajo acomodar monitor"],
    ["apariencia", "Botones rápidos", "centro de control mosaicos botones"],
    ["apariencia", "Tema", "fondo paisaje colores ámbar flor bosque mar cielo"],
    ["apariencia", "Cambia cada día", "paisaje diario vuelta"],
    ["apariencia", "Los colores siguen la hora", "hora día noche tema automático"],
    ["apariencia", "Acento", "variante color acento"],
    ["apariencia", "Modo simple", "simple sencillo minimalista limpio sobrio tranquilo menos ordenado"],
    ["apariencia", "Modo lite", "lite ligero rendimiento sin animaciones equipo modesto lento gráfica gpu batería ahorrar"],
    ["apariencia", "Efectos", "luz brillo efectos animaciones desenfoque"],
    ["apariencia", "Fondo vivo", "fondo vivo movimiento animado orbes cintas seda profundidad"],
    ["apariencia", "Sugerencias al copiar", "copiar enlace fecha dirección mapa agendar isla píldora ofrecer portapapeles"],
    ["apariencia", "Transparencia", "opacidad transparente ventanas vidrio kitty menús paneles barra muelle"],
    ["apariencia", "Pantalla de bloqueo", "bloqueo reloj estilo candado"],
    ["apariencia", "Botones de la barra", "barra superior atajos apagado portapapeles botón"],
    ["entornos", "Tus entornos", "entorno escuela trabajo personal pausar archivar editar borrar"],
    ["entornos", "Entorno nuevo", "crear agregar entorno"],
    ["entornos", "Elegir entorno al entrar", "qué haremos hoy selector inicio sesión entrar arranque último entorno pantalla de llegada"],
    ["entornos", "Verlo ahora", "vista previa qué haremos hoy selector probar"],
    ["avisos", "No molestar", "silencio no molestar notificaciones concentración"],
    ["avisos", "Programar un horario", "no molestar horario noche dormir silencio automático cada día"],
    ["avisos", "Horas de silencio", "no molestar horas noche desde hasta"],
    ["avisos", "Recordatorios", "recordatorio recordar avisar antes evento clase entrega examen agenda calendario"],
    ["avisos", "Eventos", "recordatorio eventos minutos antes google calendar"],
    ["avisos", "Clases", "recordatorio clases horario materia minutos antes"],
    ["avisos", "Entregas", "recordatorio entregas tareas pendientes hora día"],
    ["avisos", "Sonidos de los avisos", "sonido aviso notificación volumen captura"],
    ["avisos", "Apps que avisan", "silenciar app notificaciones banner"],
    ["teclado", "Distribución", "idioma teclado latam español us layout"],
    ["teclado", "Al desbloquear el disco", "cifrado disco luks arranque contraseña teclado distribución"],
    ["teclado", "Repetición de teclas", "repetir velocidad retardo tecla"],
    ["teclado", "Luz del teclado", "rgb luz color retroiluminación brillo teclado tema"],
    ["teclado", "Bloq Num al iniciar", "numlock números teclado numérico"],
    ["teclado", "Atajos", "atajos teclas combinaciones super"],
    ["raton", "Sensibilidad", "velocidad puntero ratón mouse"],
    ["raton", "Aceleración plana", "aceleración plana juegos precisión puntero raw flat"],
    ["raton", "Rueda al revés", "rueda invertida scroll natural ratón mouse"],
    ["raton", "Para zurdos", "zurdo izquierda botones invertidos mano izquierda"],
    ["raton", "Desplazamiento natural", "scroll invertido natural dos dedos"],
    ["raton", "Tocar para hacer clic", "tap clic toque touchpad"],
    ["raton", "Desactivar al escribir", "palma escribir touchpad"],
    ["raton", "Apagar con un ratón conectado", "touchpad desactivar deshabilitar apagar mouse usb externo"],
    ["apps", "Apps predeterminadas", "abrir con navegador correo pdf imágenes video música predeterminado"],
    ["apps", "Abrir al iniciar sesión", "inicio automático arranque autostart"],
    ["energia", "Perfil de energía", "ahorro de batería normal máximo rendimiento equilibrado juego"],
    ["energia", "Batería", "carga porcentaje batería"],
    ["energia", "No dormir", "despierto mantener encendido película descarga"],
    ["energia", "Atenuar la pantalla", "oscurecer inactivo"],
    ["energia", "Apagar la pantalla", "pantalla negra inactivo dpms"],
    ["energia", "Suspender", "dormir reposo inactivo suspensión"],
    ["energia", "Suspender enchufado", "dormir reposo corriente cargador escritorio"],
    ["energia", "Tapa de la laptop", "tapa cerrar suspender hibernar nada reposo"],
    ["energia", "Botón de encendido", "boton encendido apagar suspender hibernar nada"],
    ["energia", "Hibernar tras", "hibernar modo shutdown platform minutos suspender"],
    ["energia", "Diario del reposo", "diario historial reposo sueño suspender hibernar"],
    ["energia", "Modo juegos", "fortnite easy anti-cheat eac núcleo kernel antitrampas jugar"],
    ["almacenamiento", "Discos", "disco espacio usb memoria expulsar montar"],
    ["almacenamiento", "Liberar espacio", "limpiar papelera miniaturas caché"],
    ["impresoras", "Impresoras", "imprimir impresora cups escáner"],
    ["privacidad", "Bloquear tras", "bloqueo automático contraseña inactivo"],
    ["privacidad", "Recientes y portapapeles", "historial borrar recientes portapapeles privacidad"],
    ["privacidad", "Cortafuegos", "firewall seguridad puertos ufw activar"],
    ["fecha", "Hora automática", "ntp sincronizar hora internet"],
    ["fecha", "Zona horaria", "zona horario país ciudad"],
    ["fecha", "Ciudad del clima", "clima ciudad ubicación tiempo"],
    ["fecha", "Reloj de 24 horas", "24h formato hora am pm"],
    ["fecha", "La semana empieza en", "lunes domingo calendario"],
    ["fecha", "Temperatura en", "grados celsius fahrenheit clima unidades"],
    ["fecha", "Idioma", "idioma español lengua región locale"],
    ["accesibilidad", "Lupa", "zoom ampliar aumentar lupa"],
    ["accesibilidad", "Tamaño del texto", "letra grande fuente texto"],
    ["accesibilidad", "Tamaño del cursor", "puntero cursor grande"],
    ["accesibilidad", "Más contraste", "contraste ver mejor vidrio"],
    ["accesibilidad", "Movimiento reducido", "animaciones mareo menos movimiento"],
    ["sistema", "Este equipo", "información procesador memoria versión acerca de"],
    ["sistema", "Actualizar el sistema", "actualizar pacman paquetes actualización"],
    ["sistema", "Actualizar Aunori", "actualizar version nueva github novedades"],
    ["sistema", "Programas por uso", "programas estudiar oficina programar jugar foto video instalar agregar para que"],
    ["sistema", "Módulos", "modulos instalar agregar raiz arranque reposo guardian hibernar nvidia asistente juegos teclado niri respaldo"],
    ["sistema", "Sesión de respaldo", "respaldo sesion niri emergencia falla reparar no abre"],
    ["sistema", "Al encender, entrar a", "sesion respaldo niri encender arrancar predeterminada entrada"],
    ["respaldo", "Respaldo", "respaldo copia seguridad restic backup versiones"],
    ["respaldo", "Qué respaldar", "respaldo carpetas documentos imagenes escritorio datos"],
    ["respaldo", "Dónde", "respaldo destino disco externo drive carpeta"],
    ["respaldo", "Cuándo", "respaldo programado diario semanal manual"],
    ["respaldo", "Respaldar ahora", "respaldo copiar ahora backup"],
    ["respaldo", "Recuperar…", "recuperar archivo borrado version anterior restaurar"],
    ["respaldo", "Clave del respaldo", "clave contraseña respaldo"],
    ["sistema", "Bienvenida", "bienvenida asistente primer uso inicio"],
    ["sistema", "Recorrido", "recorrido tour guia ensename"],
    ["sistema", "Preguntar por el recorrido al entrar", "recorrido tutorial al entrar inicio preguntar no volver a mostrar"],
    ["sistema", "Aunori", "acerca de aunori version licencia libre"],
    ["sistema", "Código y novedades", "codigo fuente github repositorio novedades cambios"],
    ["sistema", "Videos", "videos youtube primeros pasos tutorial"],
    ["sistema", "Apoyar a Aunori", "apoyar donar donacion ko-fi kofi cafe creador"],
    ["sistema", "Recordar el apoyo", "apoyo ko-fi kofi recordar aviso no volver a mostrar"],
    ["sistema", "Registro", "registro historial acciones diario"],
    ["cuentas", "Cuenta de Google", "google cuenta conectar sincronizar cliente"],
    ["cuentas", "Calendar", "google calendario eventos citas agenda"],
    ["cuentas", "Tasks", "google tareas pendientes entregas"],
    ["cuentas", "Drive", "google drive archivos carpetas nube rclone"],
    ["cuentas", "Gmail", "google correo gmail avisos importante"],
    ["cuentas", "Aunori web", "aunori web pagina telefono tablet servidor propio enlace conectar tailscale"],
    ["cuentas", "También tus carpetas", "carpetas archivos copiar proyectos materias servidor aunori web sincronizar respaldo"],
    ["cuentas", "Conflictos", "conflictos sincronizacion google resolver"],
    ["cuentas", "Desconectar Google", "quitar cuenta cerrar sesion google"],
    ["cuentas", "Dirección iCal secreta", "ical calendario solo lectura ics"]
]

// ¿Esta fila no se ve en este equipo? Sin batería, una de Energía; sin el módulo «niri», las de su sesión; y con el
// asistente apagado o sin instalar, su página se queda en estas (13 §13.1)
var DEL_ASISTENTE_APAGADO = ["Usar el asistente", "Quitar del equipo"]
var DE_LA_SESION_DE_RESPALDO = ["Sesión de respaldo", "Al encender, entrar a"]
function ocultas(est) {
    var a = est.asistente || {}, m = (est.modulos || []).filter(function (x) { return x.id === "asistente" })[0]
    var puesto = !m || m.puesto, listo = puesto && a.apagado !== true
    return function (f) {
        if (f[0] === "asistente") return !listo && !(puesto && DEL_ASISTENTE_APAGADO.indexOf(f[1]) >= 0)
        if (f[1] === "Suspender enchufado") return !est.bateria
        return DE_LA_SESION_DE_RESPALDO.indexOf(f[1]) >= 0 && !(est.sesion_respaldo || {}).puesta
    }
}

function _plano(s) { return (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase() }

// «oculta»: dice si este equipo no muestra una fila. Primero las que se llaman así; luego, las de sus sinónimos
function buscar(q, fnT, oculta) {
    var t = _plano(q).trim()
    if (!t) return []
    var palabras = t.split(/\s+/), porOrden = [[], [], [], []]
    for (var k = 0; k < PAGINAS.length; k++) {
        var pag = PAGINAS[k], suTitulo = fnT ? fnT(pag.titulo) : pag.titulo, plano = _plano(suTitulo + " " + pag.titulo)
        if (palabras.every(function (w) { return plano.indexOf(w) >= 0 })) porOrden[0].push({ id: pag.id, titulo: pag.titulo, icono: pag.icono })   // la página misma
    }
    for (var i = 0; i < FILAS.length; i++) {
        var f = FILAS[i]
        if (oculta && oculta(f)) continue
        var p = null
        for (var j = 0; j < PAGINAS.length; j++) if (PAGINAS[j].id === f[0]) p = PAGINAS[j]
        var tit = fnT ? fnT(p.titulo) : p.titulo
        var fila = fnT ? fnT(f[1]) : f[1]
        var sin = fnT ? fnT(f[2]) : f[2]
        var texto = _plano(f[1] + " " + f[2] + " " + p.titulo + (fnT ? " " + fila + " " + sin + " " + tit : ""))
        if (!palabras.every(function (w) { return texto.indexOf(w) >= 0 })) continue
        var nombre = _plano(fila + " " + f[1])
        var lugar = nombre.indexOf(t) === 0 ? 1 : palabras.every(function (w) { return nombre.indexOf(w) >= 0 }) ? 2 : 3
        porOrden[lugar].push({ id: p.id, titulo: tit, icono: p.icono, fila: fila, filaClave: f[1] })
    }
    return porOrden[0].concat(porOrden[1], porOrden[2], porOrden[3])
}
