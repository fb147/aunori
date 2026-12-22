# 00 — Léeme: qué es Aunori y cómo leer estos documentos

**Aunori** es un escritorio para Linux (CachyOS o Arch) hecho sobre **Hyprland** y **Quickshell**. Organiza la vida de quien lo usa por **entornos** (estudiar, trabajar, descansar), con un aspecto propio de vidrio, luz y calidez. Se instala con una sola línea y funciona sin cuentas ni red.

Se reparte como **dotfile**: un repositorio con instalador que cualquiera puede usar en su equipo. Nada de lo que hay aquí es de una persona concreta.

Estos documentos son la **especificación de Aunori**: qué hace cada pieza, cómo se ve y se mueve, y cómo se comprueba que funciona.

---

## 1. Qué manda

1. **Estos documentos (`docs/00`–`13`) mandan sobre todo lo demás.** Si algo no está aquí, no existe en Aunori. Una pieza nueva entra primero a estos documentos y después al código.
2. **Ante una duda, se escribe aquí primero.** Cada documento termina con un resumen de lo que fija.

---

## 2. Los documentos

| # | Documento | Responde a |
|---|---|---|
| 00 | `LEEME` | Qué es Aunori y cómo leer esto |
| 01 | `VISION-Y-PRINCIPIOS` | Para qué existe, cómo se siente y qué reglas no se rompen |
| 02 | `ARQUITECTURA` | De qué piezas está hecho y cómo se comunican |
| 03 | `SISTEMA-DE-DISENO` | Cómo se ve: color, vidrio, luz, letra, formas, controles e íconos |
| 04 | `MOVIMIENTO` | Cómo se mueve: curvas, tiempos y transiciones |
| 05 | `SUPERFICIES` | Cada pieza de la pantalla: barras, muelle, paneles, banners, calendario, bloqueo… |
| 06 | `ENTORNOS-Y-ESCRITORIOS` | Cómo se organiza el trabajo y cómo es un día de uso |
| 07 | `MOTOR-Y-ACCIONES` | La orden `aunori`, sus acciones, el registro y Deshacer |
| 08 | `SISTEMA-Y-SEGURIDAD` | `aunori-raiz`, energía, NVIDIA, reposo, instantáneas |
| 09 | `PERSONALIZACION-Y-PRIMER-USO` | Modo editar, atajos y bienvenida |
| 10 | `DOTFILE-E-INSTALACION` | El repositorio, el instalador y los módulos |
| 11 | `CALIDAD-Y-PRUEBAS` | Cómo se prueba cada pieza y qué errores se evitan |
| 12 | `CUENTAS-Y-SINCRONIZACION` | Google (Calendar, Tasks, Drive y Gmail) para ver lo mismo en la PC y en el teléfono |
| 13 | `ASISTENTE` | El asistente por voz o texto: sus dos papeles, sus cerebros intercambiables y la biografía de cada lugar |

**Orden de lectura** para quien empieza: 00 → 01 → 06 → 03 → 04 → 05 → 09 → 12 → 13 → 02 → 07 → 08 → 10 → 11. Primero el qué y el cómo se usa; después el cómo está hecho.

---

## 3. Convenciones

- **Idioma.** Español neutro en toda la interfaz y en estos documentos. La interfaz no habla de «tus» cosas ni de «el usuario»: dice «Propios», «Fija aquí las apps».
- **Valores exactos.** Los tiempos van en milisegundos (`300 ms`), las medidas en píxeles lógicos (`46 px`), los colores por **token** (`acento`, `vidrio`), nunca por valor suelto. Los valores de cada token están en `03` y en `tema/paletas/`.
- **Nombres de archivo y de código** van en `monoespaciada`: `shell/modulos/Barra.qml`, `aunori entorno entrar`.
- **Referencias.** «`05` §3.2» es el documento 05, sección 3.2.
- **Criterios de aceptación.** Cada pieza de `05` dice cómo se comprueba que está terminada. Algo no está terminado porque «compila»: lo está cuando pasa sus criterios **en vivo, en el equipo**.

---

## 4. Estado

| Campo | Valor |
|---|---|
| Versión de estos documentos | Especificación completa de Aunori 0.1.0 |
| Fecha | Diciembre de 2026 |
| Qué compone Aunori | Instalador, motor Python sin dependencias, Hyprland en Lua, shell en Quickshell, temas de SDDM y Plymouth, y pruebas en `pruebas/` |
