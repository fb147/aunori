# Privacy

*[Leer en español](#privacidad)*

Aunori is a desktop that runs entirely on your computer. It has no server, no user accounts of its own and no telemetry: the Aunori project never receives any of your data.

## What leaves your computer

Only what the services you use need:

- **Weather:** the city you choose (approximate coordinates) goes to Open-Meteo to get the forecast.
- **Google, only if you connect it:** Aunori talks directly from your computer to Google, with the OAuth client you register in your own Google Cloud project. Nothing passes through anyone else.

## Google data

Aunori only asks for the services you turn on:

| Service | Permission | What for |
|---|---|---|
| Calendar | Read and write events; read the list of calendars | Show your events in Aunori and create or move them from it |
| Tasks | Read and write tasks | Keep your to-dos the same on your computer and your phone |
| Drive | Drive access | Sync only the folders you link (the reduced permission can't see files uploaded from your phone) |
| Gmail | Metadata only (sender, subject, labels) | Notify you of important mail; the content of your messages is never read |

What comes from Google stays on your computer (`~/.config/aunori`, `~/.local/state/aunori` and your linked folders). The access key is kept in your system keyring, never in a file. It is not shared with anyone, not used for advertising and not used to train AI models. Aunori's use and transfer of information received from Google APIs adheres to the [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), including the Limited Use requirements.

## Disconnecting

**Settings › Accounts › Disconnect Google** removes the key from the keyring and stops syncing. Your local copies stay, and nothing is deleted in Google. You can also remove access at any time from <https://myaccount.google.com/permissions>.

## Contact

Questions about privacy: open an issue at <https://github.com/fb147/aunori/issues>.

---

# Privacidad

Aunori es un escritorio que funciona entero en tu computadora. No tiene servidor, ni cuentas propias, ni telemetría: el proyecto Aunori nunca recibe tus datos.

## Qué sale de tu computadora

Solo lo que necesitan los servicios que usas:

- **Clima:** la ciudad que eliges (coordenadas aproximadas) va a Open-Meteo para traer el pronóstico.
- **Google, solo si lo conectas:** Aunori habla directo desde tu computadora con Google, con el cliente de OAuth que registras en tu propio proyecto de Google Cloud. Nada pasa por nadie más.

## Datos de Google

Aunori solo pide los servicios que enciendes:

| Servicio | Permiso | Para qué |
|---|---|---|
| Calendar | Leer y escribir eventos; leer la lista de calendarios | Ver tus eventos en Aunori y crearlos o moverlos desde ahí |
| Tasks | Leer y escribir tareas | Tener tus pendientes iguales en la computadora y en el teléfono |
| Drive | Acceso a Drive | Sincronizar solo las carpetas que vinculas (el permiso reducido no ve lo que subes desde el teléfono) |
| Gmail | Solo metadatos (remitente, asunto, etiquetas) | Avisarte del correo importante; nunca se lee el contenido de tus correos |

Lo que llega de Google se queda en tu computadora (`~/.config/aunori`, `~/.local/state/aunori` y tus carpetas vinculadas). La llave de acceso se guarda en el llavero del sistema, nunca en un archivo. No se comparte con nadie, no se usa para publicidad ni para entrenar modelos de IA. El uso y la transferencia que Aunori hace de la información recibida de las API de Google cumple la [Política de datos de usuario de los servicios de las API de Google](https://developers.google.com/terms/api-services-user-data-policy), incluidos los requisitos de uso limitado.

## Desconectar

**Ajustes › Cuentas › Desconectar Google** borra la llave del llavero y deja de sincronizar. Tus copias locales se quedan y nada se borra en Google. También puedes quitar el acceso cuando quieras en <https://myaccount.google.com/permissions>.

## Contacto

Preguntas sobre privacidad: abre un «issue» en <https://github.com/fb147/aunori/issues>.
