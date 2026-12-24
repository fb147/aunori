// SPDX-License-Identifier: GPL-3.0-or-later
// «¿Qué haremos hoy?» (05 §19): el velo y las chispas de luz sobre el fondo mientras se elige. Cada
// chispa vive en una celda de una rejilla que cubre la pantalla (movida al azar dentro de su celda)
// y todo lo suyo sale de un hash de la celda: dónde está, cuándo sale a flote, su brillo, su tamaño.
// Así no hay nada que mover en la CPU: el shader busca, para cada píxel, las chispas de las celdas
// vecinas. Lo que las aparta de su sitio (el oleaje, el puntero, la onda al entrar) es una
// deformación suave que se puede invertir: el píxel se lleva de vuelta al espacio de la rejilla
// para saber qué celdas mirar. Las que rodean la tarjeta elegida son otra familia, en anillos que
// giran enteros: se buscan por el ángulo. Suma de luz (como «lighter»): el alfa solo lo pone el velo.
#version 440
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 tam;           // px lógicos
    float t;            // ms desde que empezó la llegada
    float celda;        // lado de la celda, px
    float velo;         // 0–1: el velo oscuro (más en los bordes)
    float chispas;      // 0–1: las chispas (0 con movimiento reducido o sin efectos)
    float junta;        // 0–1: cuánto se juntan alrededor de la tarjeta elegida
    float tinte;        // 0–1: la marea del color del entorno
    float tEntrar;      // ms en que se entró; < 0 todavía no
    vec4 raton;         // xy: el puntero (suavizado: deja estela) · z: fuerza
    vec4 rect;          // la tarjeta elegida: x, y, ancho, alto
    vec4 origen;        // xy: de dónde sale la onda al entrar
    vec4 colBase;       // el polvo de luz del fondo
    vec4 colEnt;        // el color del entorno elegido (aclarado)
    vec4 colBrillo;     // brillo_fin
    vec4 colVelo;       // velo
};
//INCLUIR

const float TAU = 6.2831853;
const float ANILLOS = 3.0;
const float CUBOS = 110.0;

vec4 h4(vec2 c) { return vec4(hash(c), hash(c + 17.25), hash(c + 41.75), hash(c + 73.125)); }

// la chispa: un núcleo blanco, brillo_fin, su color y un destello fino de cuatro puntas
vec3 chispa(vec2 d, float z, vec3 glow) {
    float R = 0.5 * z;
    float r = length(d) / R;
    if (r >= 1.0) return vec3(0.0);
    vec3 b = colBrillo.rgb * 0.75;
    vec3 c = r < 0.10 ? mix(vec3(0.9), b, r / 0.10)
           : r < 0.34 ? mix(b, glow * 0.26, (r - 0.10) / 0.24)
           : mix(glow * 0.26, vec3(0.0), (r - 0.34) / 0.66);
    float L = 0.26 * z, g = 0.022 * z, th = max(g, 0.5), k = min(1.0, g / 0.5);
    float sx = max(0.0, 1.0 - abs(d.x) / L) * max(0.0, 1.0 - abs(d.y) / th);
    float sy = max(0.0, 1.0 - abs(d.y) / L) * max(0.0, 1.0 - abs(d.x) / th);
    return c + vec3(0.55 * k * max(sx, sy));
}

// el puntero aparta el agua: hasta 52 px, en 190 px a la redonda
vec2 empuje(vec2 p, vec2 m, float s) {
    vec2 v = p - m;
    float d = length(v);
    if (s <= 0.0 || d >= 190.0 || d < 0.5) return vec2(0.0);
    float f = 1.0 - d / 190.0;
    return v / d * (f * f * 52.0 * s);
}
// el inverso: dónde estaba la chispa que el puntero dejó en q (para saber qué celdas mirar)
vec2 sinEmpuje(vec2 q, vec2 m, float s) {
    vec2 v = q - m;
    float dq = length(v);
    if (s <= 0.0 || dq >= 190.0 || dq < 0.01) return q;
    float d = dq;
    for (int i = 0; i < 4; i++) {
        float f = 1.0 - d / 190.0;
        float g = d + 52.0 * s * f * f - dq, dg = 1.0 - 104.0 * s / 190.0 * f;
        d = clamp(d - g / dg, 0.0, 190.0);
    }
    return m + v / dq * d;
}

// la onda al entrar: cada chispa se aleja de lo elegido con una velocidad que se apaga (0.982 por cuadro)
float recorrido(float ms) { return (1.0 - pow(0.982, max(0.0, ms) / 16.667)) / 0.018; }
float alejar(float d, float A) { return A * (0.5 + 0.9 * min(1.0, 420.0 / max(d, 1.0))); }
float sinAlejar(float dq, float A) {   // d tal que d + alejar(d) = dq (es creciente)
    float d = dq - 1.4 * A;
    if (d <= 420.0) return max(d, 0.0);
    float b = dq - 0.5 * A;
    return 0.5 * (b + sqrt(max(0.0, b * b - 4.0 * 378.0 * A)));
}

void main() {
    vec2 uv = qt_TexCoord0;
    vec2 q = uv * tam;
    float T = t;

    // el velo: más claro al centro (un poco arriba), más oscuro hacia los bordes
    vec2 e = vec2((uv.x - 0.5) / 1.2, (uv.y - 0.46) / 0.95);
    float rho = length(e);
    float va = velo * (rho < 0.58 ? mix(0.26, 0.56, rho / 0.58) : mix(0.56, 0.76, min(1.0, (rho - 0.58) / 0.42)));

    vec3 luz = vec3(0.0);
    if (chispas > 0.001) {
        bool entrando = tEntrar >= 0.0;
        float te = T - tEntrar;
        float Amed = 1.9 * recorrido(te - 100.0);
        // el píxel, de vuelta al espacio de la rejilla
        vec2 q0 = q;
        if (entrando) {
            vec2 v = q - origen.xy;
            float dq = length(v);
            if (dq > 0.01) q0 = origen.xy + v / dq * sinAlejar(dq, Amed);
        } else {
            q0 = sinEmpuje(q, raton.xy, raton.z);
        }
        vec2 c0 = floor(q0 / celda);
        int n = entrando ? 2 : 1;
        bool flotando = T < 7000.0;
        int arriba = flotando ? n + 1 : n;     // al salir a flote vienen de hasta 60 px más abajo
        // hasta dónde puede estar una chispa de su casa (oleaje, salir a flote, lo que no se invierte de la onda)
        float alcance = (entrando ? 95.0 : 45.0) + (flotando ? 60.0 : 0.0);
        for (int j = -3; j <= 2; j++) {        // límites fijos (GLSL ES 1.0): lo que sobra se salta
            for (int i = -2; i <= 2; i++) {
                if (j < -arriba || j > n || i < -n || i > n) continue;
                vec2 c = c0 + vec2(float(i), float(j));
                vec4 a = h4(c);
                vec2 casa = (c + 0.1 + 0.8 * a.xy) * celda;
                if (casa.x < -40.0 || casa.y < -40.0 || casa.x > tam.x + 40.0 || casa.y > tam.y + 40.0) continue;
                if (length(q0 - casa) > alcance) continue;
                vec4 b = h4(c + 101.75), m = h4(c + 233.875);
                float ph = a.z * TAU, w = 0.6 + 0.8 * a.w;
                float ta = 0.16 + 0.40 * b.x, ts = 0.30 + 0.55 * b.y, ret = 300.0 + 2600.0 * b.z;
                float tau = 16.667 / (0.010 + 0.012 * b.w);
                bool orbita = m.y < 0.30;
                bool tinta = orbita || m.z < 0.45;
                // sale a flote desde su sitio, despacio
                float vida = T - ret;
                float dy = vida < 0.0 ? 20.0 + 40.0 * m.x : (20.0 + 40.0 * m.x) * exp(-vida / tau);
                float aR = 0.10 * (1.0 - exp(-ret / 555.0));
                float tit = 0.8 + 0.2 * sin(T * 0.0011 * w + ph);
                float al = vida < 0.0 ? 0.10 * (1.0 - exp(-T / 555.0)) : ta * tit + (aR - ta * tit) * exp(-vida / 555.0);
                float s = vida < 0.0 ? 0.18 : ts + (0.18 - ts) * exp(-vida / 667.0);
                // al elegir un entorno: las del anillo se van, las demás bajan a la mitad
                float pj = smoothstep(0.0, 1.0, clamp(junta * 1.35 - m.w * 0.35, 0.0, 1.0));
                al *= orbita ? 1.0 - pj : mix(1.0, 0.5, junta);
                // el oleaje: una ola larga que cruza, más un vaivén propio
                vec2 p = casa + vec2(sin(T * 0.00017 * w + ph) * 9.0,
                                     sin(casa.x * 0.0032 - T * 0.00042) * 13.0 + sin(T * 0.00021 * w + ph) * 5.0 + dy);
                if (entrando) {
                    float r2 = 200.0 * hash(c + 311.25);
                    float A = 1.9 * (0.9 + 0.2 * hash(c + 377.125)) * recorrido(te - r2);
                    vec2 v = p - origen.xy;
                    float d = max(length(v), 0.01);
                    float ang = atan(v.y, v.x) + (hash(c + 419.875) - 0.5) * 0.2;
                    p += vec2(cos(ang), sin(ang)) * alejar(d, A);
                    float vv = te - r2;
                    float meta = vv < 900.0 ? ta * 0.75 : max(0.0, ta * 0.75 * (1.0 - (vv - 900.0) / 2100.0));
                    al = meta + (al - meta) * exp(-max(te, 0.0) / 410.0);
                    s = 0.16 + (s - 0.16) * exp(-max(te, 0.0) / 1100.0);
                } else {
                    p += empuje(p, raton.xy, raton.z);
                }
                if (al < 0.004) continue;
                float marea = tinta ? smoothstep(m.x * 0.85, m.x * 0.85 + 0.15, tinte) : 0.0;
                luz += al * chispa(q - p, s * 26.0, mix(colBase.rgb, colEnt.rgb, marea));
            }
        }
        // las que rodean la tarjeta elegida: anillos que giran enteros, buscados por el ángulo
        if (junta > 0.001) {
            vec2 C = rect.xy + 0.5 * rect.zw;
            vec2 R = vec2(rect.z * 0.86, rect.w * 0.70);
            vec2 u = (q - C) / R;
            float th = atan(u.y, u.x);
            for (int l = 0; l < 3; l++) {
                float fl = float(l);
                float vel = 0.00010 * (0.7 + 0.3 * fl);
                float phi = th - T * vel;
                float b0 = floor(phi / TAU * CUBOS);
                for (int k = -2; k <= 2; k++) {
                    float bb = mod(b0 + float(k), CUBOS);
                    vec2 id = vec2(bb, fl + 500.0);
                    vec4 a = h4(id), m = h4(id + 61.3);
                    float g = (bb + 0.2 + 0.6 * a.x) / CUBOS * TAU + T * vel;
                    float rr = 60.0 * a.y;
                    float pj = smoothstep(0.0, 1.0, clamp(junta * 1.35 - m.w * 0.35, 0.0, 1.0));
                    float sc = mix(1.8 + 1.8 * m.x, 1.0, pj);
                    float ta = 0.16 + 0.40 * a.z, ph = a.w * TAU;
                    float al = pj * min(1.0, ta * 1.3) * (0.8 + 0.2 * sin(T * 0.0011 * (0.6 + 0.8 * m.y) + ph));
                    float s = 0.30 + 0.55 * m.z;
                    vec2 radio = vec2(R.x + rr, R.y + rr * 0.5) * sc;
                    if (entrando) {
                        float A = 1.9 * (0.9 + 0.2 * m.y) * recorrido(te - 200.0 * m.x);
                        radio *= 1.0 + A * 1.3 / max(R.x, 1.0);   // a escala: el ángulo no cambia
                        float vv = te - 200.0 * m.x;
                        float meta = vv < 900.0 ? ta * 0.75 : max(0.0, ta * 0.75 * (1.0 - (vv - 900.0) / 2100.0));
                        al = meta * pj + (al - meta * pj) * exp(-max(te, 0.0) / 410.0);
                        s = 0.16 + (s - 0.16) * exp(-max(te, 0.0) / 1100.0);
                    }
                    if (al < 0.004) continue;
                    vec2 p = C + vec2(cos(g), sin(g)) * radio;
                    float marea = smoothstep(m.x * 0.85, m.x * 0.85 + 0.15, tinte);
                    luz += al * chispa(q - p, s * 26.0, mix(colBase.rgb, colEnt.rgb, marea));
                }
            }
        }
        luz *= chispas;
    }
    // premultiplicado: el velo oscurece lo de abajo y la luz se suma encima
    fragColor = vec4(colVelo.rgb * va + luz, va) * qt_Opacity;
}
