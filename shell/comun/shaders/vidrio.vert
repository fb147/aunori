// SPDX-License-Identifier: GPL-3.0-or-later
// Vidrio del Modo lite (03 §5.5): cada punto sabe dónde cae en la pantalla, para mirar ahí el fondo borroso.
#version 440
layout(location = 0) in vec4 qt_Vertex;
layout(location = 1) in vec2 qt_MultiTexCoord0;
layout(location = 0) out vec2 punto;    // en puntos, desde el centro del vidrio
layout(location = 1) out vec2 lugar;    // en la pantalla, de 0 a 1
//INCLUIR
void main() {
    gl_Position = qt_Matrix * qt_Vertex;
    punto = (qt_MultiTexCoord0 - 0.5) * caja;
    lugar = zona.xy + (vec2(gl_Position.x, -gl_Position.y * arriba) * 0.5 + 0.5) * zona.zw;
}
