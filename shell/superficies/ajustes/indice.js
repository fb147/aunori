// SPDX-License-Identifier: GPL-3.0-or-later
// Índice de Ajustes (05 §16, condición 5): las 18 páginas y cada fila con sus sinónimos, para que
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
    { id: "sistema", titulo: "Sistema", icono: "ajustes", archivo: "Sistema" },
    { id: "cuentas", titulo: "Cuentas", icono: "cara", archivo: "Cuentas" }
]

// [página, título de la fila (igual al de su Fila), sinónimos]
var FILAS = [
    ["red", "Wi-Fi", "wifi inalámbrica internet red conexión"],
    ["red", "Red por cable", "ethernet cable red conectada puerto"],
    ["red", "Modo avión", "avion radios desconectar todo"],
    ["red", "Redes", "conectar contraseña red wifi disponible olvidar"],
    ["red", "VPN", "vpn wireguard openvpn túnel privada importar quitar"],
    ["bt", "Bluetooth", "bt inalámbrico audífonos"],
    ["bt", "Dispositivos", "emparejar conectar audífonos bocina ratón teclado mando olvidar"],
    ["sonido", "Salida", "bocinas audífonos altavoz dispositivo de salida"],
    ["sonido", "Volumen", "volumen sonido fuerte bajo"],
    ["sonido", "Silenciar", "silencio mudo sin sonido"],
    ["sonido", "Entrada", "micrófono mic grabar dispositivo de entrada"],
    ["sonido", "Volumen del micrófono", "micrófono ganancia entrada voz"],
    ["sonido", "Silenciar el micrófono", "mute micrófono callar"],
    ["sonido", "Sonidos del sistema", "efectos sonido avisos clic"],
    ["pantallas", "Brillo", "brillo luz pantalla oscuro"],
    ["pantallas", "Luz nocturna", "luz azul noche cálida filtro"],
    ["pantallas", "Intensidad", "luz nocturna intensidad cálida kelvin filtro"],
    ["pantallas", "Encender sola", "luz nocturna horario sol atardecer encender sola programar"],
    ["pantallas", "Horas", "luz nocturna horario desde hasta horas"],
    ["pantallas", "Encender un rato", "luz nocturna temporizador apagar hasta mañana minutos"],
    ["pantallas", "Varias pantallas", "monitor externo duplicar extender proyector hdmi segunda"],
    ["pantallas", "Resolución", "resolución tamaño pantalla monitor píxeles"],
    ["pantallas", "Frecuencia", "hz hercios frecuencia refresco fluido 144 240"],
    ["pantallas", "Escala", "escala tamaño textos zoom hidpi"],
    ["pantallas", "Dónde está", "posición lado izquierda derecha arriba abajo acomodar monitor"],
    ["apariencia", "Botones rápidos", "centro de control mosaicos botones"],
    ["apariencia", "Tema", "fondo paisaje colores ámbar flor bosque mar cielo"],
    ["apariencia", "Cambia cada día", "paisaje diario vuelta"],
    ["apariencia", "Los colores siguen la hora", "hora día noche tema automático"],
    ["apariencia", "Acento", "variante color acento"],
    ["apariencia", "Modo lite", "lite ligero rendimiento sin animaciones equipo modesto lento gráfica gpu batería ahorrar"],
    ["apariencia", "Efectos", "luz brillo efectos animaciones desenfoque"],
    ["apariencia", "Fondo vivo", "fondo vivo movimiento animado orbes cintas seda profundidad"],
    ["apariencia", "Transparencia", "opacidad transparente ventanas vidrio kitty menús paneles barra muelle"],
    ["apariencia", "Pantalla de bloqueo", "bloqueo reloj estilo candado"],
    ["apariencia", "Botones de la barra", "barra superior atajos apagado portapapeles botón"],
    ["entornos", "Tus entornos", "entorno escuela trabajo personal pausar archivar editar borrar"],
    ["entornos", "Entorno nuevo", "crear agregar entorno"],
    ["entornos", "Elegir entorno al entrar", "qué haremos hoy selector inicio sesión entrar arranque último entorno pantalla de llegada"],
    ["entornos", "Verlo ahora", "vista previa qué haremos hoy selector probar"],
    ["avisos", "No molestar", "silencio no molestar notificaciones concentración"],
    ["avisos", "Programar", "no molestar horario noche dormir silencio automático cada día"],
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
    ["apps", "Apps predeterminadas", "abrir con navegador correo pdf imágenes video música predeterminado"],
    ["apps", "Abrir al iniciar sesión", "inicio automático arranque autostart"],
    ["energia", "Perfil de energía", "ahorro de batería normal máximo rendimiento equilibrado juego"],
    ["energia", "Batería", "carga porcentaje batería"],
    ["energia", "No dormir", "despierto mantener encendido película descarga"],
    ["energia", "Atenuar la pantalla", "oscurecer inactivo"],
    ["energia", "Apagar la pantalla", "pantalla negra inactivo dpms"],
    ["energia", "Suspender", "dormir reposo inactivo suspensión"],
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
    ["fecha", "Idioma", "idioma español lengua región locale"],
    ["accesibilidad", "Lupa", "zoom ampliar aumentar lupa"],
    ["accesibilidad", "Tamaño del texto", "letra grande fuente texto"],
    ["accesibilidad", "Tamaño del cursor", "puntero cursor grande"],
    ["accesibilidad", "Más contraste", "contraste ver mejor vidrio"],
    ["accesibilidad", "Movimiento reducido", "animaciones mareo menos movimiento"],
    ["sistema", "Este equipo", "información procesador memoria versión acerca de"],
    ["sistema", "Actualizar el sistema", "actualizar pacman paquetes actualización"],
    ["sistema", "Respaldo", "respaldo copia seguridad restic backup versiones"],
    ["sistema", "Qué respaldar", "respaldo carpetas documentos imagenes escritorio datos"],
    ["sistema", "Dónde", "respaldo destino disco externo drive carpeta"],
    ["sistema", "Cuándo", "respaldo programado diario semanal manual"],
    ["sistema", "Respaldar ahora", "respaldo copiar ahora backup"],
    ["sistema", "Recuperar…", "recuperar archivo borrado version anterior restaurar"],
    ["sistema", "Clave del respaldo", "clave contraseña respaldo"],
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
    ["cuentas", "Conflictos", "conflictos sincronizacion google resolver"],
    ["cuentas", "Desconectar Google", "quitar cuenta cerrar sesion google"],
    ["cuentas", "Dirección iCal secreta", "ical calendario solo lectura ics"]
]

function _plano(s) { return (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase() }

function buscar(q, fnT) {
    var t = _plano(q).trim()
    if (!t) return []
    var res = []
    for (var i = 0; i < FILAS.length; i++) {
        var f = FILAS[i]
        var p = null
        for (var j = 0; j < PAGINAS.length; j++) if (PAGINAS[j].id === f[0]) p = PAGINAS[j]
        var tit = fnT ? fnT(p.titulo) : p.titulo
        var fila = fnT ? fnT(f[1]) : f[1]
        var sin = fnT ? fnT(f[2]) : f[2]
        var texto = _plano(f[1] + " " + f[2] + " " + p.titulo + (fnT ? " " + fila + " " + sin + " " + tit : ""))
        if (t.split(/\s+/).every(function (w) { return texto.indexOf(w) >= 0 }))
            res.push({ id: p.id, titulo: tit, icono: p.icono, fila: fila, filaClave: f[1] })
    }
    return res
}
