// SPDX-License-Identifier: GPL-3.0-or-later
// Vidrio del Modo lite (03 §5.5), todo en una pasada: el fondo ya borroso bajo el relleno, el velo lechoso, el tinte del
// tema, la luz de arriba, el contorno con su refracción y, por fuera, la sombra. Los colores llegan ya multiplicados por
// su alfa.
#version 440
layout(location = 0) in vec2 punto;
layout(location = 1) in vec2 lugar;
layout(location = 0) out vec4 fragColor;
//INCLUIR
layout(binding = 1) uniform sampler2D fondo;

float orilla(vec2 p, vec2 m) {     // a cuántos puntos del borde redondeado: negativo, dentro
    vec2 q = abs(p) - m + radio;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radio;
}
vec3 encima(vec3 c, vec4 k) { return c * (1.0 - k.a) + k.rgb; }

void main() {
    vec2 m = tam * 0.5, u = punto / tam + 0.5;
    float d = orilla(punto, m), dentro = clamp(0.5 - d * densidad, 0.0, 1.0);

    vec3 c = encima(texture(fondo, lugar).rgb, relleno);
    c = encima(c, velo);
    c = encima(c, u.x < 0.55 ? mix(tinteA, tinteB, u.x / 0.55) : mix(tinteB, tinteC, (u.x - 0.55) / 0.45));
    c = encima(c, luz * max(0.0, 1.0 - u.y / 0.45));

    // el contorno: un punto de ancho, y por dentro una banda tenue de cuatro
    float k = u.y < 0.3 ? mix(fuerza.x, fuerza.y, u.y / 0.3)
            : u.y < 0.7 ? mix(fuerza.y, fuerza.z, (u.y - 0.3) / 0.4) : mix(fuerza.z, fuerza.w, (u.y - 0.7) / 0.3);
    float raya = clamp((d + 1.0) * densidad + 0.5, 0.0, 1.0), banda = clamp(d + 5.0, 0.0, 1.0) * refraccion;
    c = mix(c, borde.rgb, k * max(raya, banda));
    // el filo de luz de arriba, sobre el tramo recto
    c = encima(c, filo * clamp(1.0 - abs(u.x - 0.5) * 2.17, 0.0, 1.0) * clamp((1.0 - punto.y - m.y) * densidad + 0.5, 0.0, 1.0));

    // la sombra, solo por fuera: una amplia que cae un poco y otra corta que lo asienta
    float a = clamp(1.0 - (orilla(punto - vec2(0.0, caida), m) + 10.0) / (10.0 + alcance - caida), 0.0, 1.0);
    float b = clamp(1.0 - (d + 1.0) / 6.0, 0.0, 1.0);
    a = sombra.a * a * a * (3.0 - 2.0 * a);
    a += (1.0 - a) * sombra.a * 0.8 * b * b;
    fragColor = (vec4(c, 1.0) * dentro + vec4(sombra.rgb * a, a) * (1.0 - dentro)) * qt_Opacity;
}
