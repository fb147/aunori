// SPDX-License-Identifier: GPL-3.0-or-later
// El fondo de luz: un cielo en degradado del
// tema, orbes de luz difusa que derivan muy despacio, dos estelas de seda (haces de hilos finos con
// resplandor), el sol que cruza el cielo con la hora (y la luna de noche, con pocas estrellas) y un
// grano finísimo contra el bandeado. Nada figurativo: solo luz, color y forma. «t» avanza unas
// pocas veces por segundo y todo se mueve con periodos de minutos. y va de 0 (arriba) a 1 (abajo).
#version 440
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 tam;
    float t;            // segundos (lento)
    float solX;         // 0–1 a lo ancho
    float solY;         // 0 arriba, 1 abajo
    float noche;        // 0 día · 1 noche
    float crep;         // 0 · 1 en el amanecer y el atardecer
    float gris;         // nubes: le quita color al cielo
    float semilla;
    float fuerza;       // cuánto color ponen orbes y estelas (efectos)
    vec4 cielo0;        // arriba
    vec4 cielo1;        // en medio
    vec4 cielo2;        // abajo
    vec4 o1;
    vec4 o2;
    vec4 o3;
    vec4 o4;
    vec4 cinta1;
    vec4 cinta2;
    vec4 sol_;
    vec4 luna;
    vec4 calido;
};
//INCLUIR

float gauss(vec2 p, vec2 c, float r) { vec2 d = p - c; return exp(-dot(d, d) / (r * r)); }

// una cinta de seda: una banda que se tuerce a lo largo (su ancho visible es |cos| del giro), con la
// cara iluminada donde mira de frente, un filo brillante donde se pone de canto y hilos finos dentro
vec3 cinta(vec2 p, float asp, float base, float amp, float k, float fase, float ancho, float giro, vec3 ca, vec3 cb, float fu) {
    float x = p.x / asp;
    // marea en calma: la ola viaja de izquierda a derecha, respira (sube y baja su amplitud) y toda la
    // cinta se mece arriba y abajo, con periodos de uno a tres minutos
    float respira = 0.80 + 0.20 * sin(t * 0.045 + fase);
    float mece = 0.012 * sin(t * 0.035 + fase * 2.0);
    float centro = base + mece + amp * respira * (sin(k * x - t * 0.055 + fase) + 0.4 * sin(k * 2.1 * x - t * 0.083 + fase * 1.2 + 1.3));
    float tw = giro * x * 6.2832 + fase * 0.7;
    float abre = abs(cos(tw));
    float punta = smoothstep(0.0, 0.35, x) * smoothstep(1.12, 0.62, x);   // se afina en las puntas
    float w = ancho * (0.08 + 0.92 * abre) * punta;
    float d = (p.y - centro) / max(w, 0.0005);                 // −1 … 1 dentro de la banda
    float dentro = smoothstep(1.0, 0.82, abs(d)) * smoothstep(0.0, 0.25, punta);
    float cara = 0.35 + 0.65 * abre;                            // de frente, más luz
    float sombreado = 0.55 + 0.45 * (1.0 - d * d) * cara;      // redondeada como tela
    float canto = pow(1.0 - abre, 6.0) * 1.4 * punta;                  // de canto: un filo brillante
    float hilos = 0.5 + 0.5 * cos(d * 22.0 + x * 3.0);         // trama fina
    vec3 c = mix(ca, cb, smoothstep(0.0, 1.0, x + 0.15 * sin(tw)));
    float a = dentro * (sombreado * (0.94 + 0.06 * hilos) + canto) * (0.30 + 0.70 * abre + canto);
    float halo = exp(-pow((p.y - centro) / (ancho * 2.8), 2.0)) * 0.10 * smoothstep(0.0, 0.4, x) * smoothstep(1.1, 0.6, x);
    return c * (a * 0.55 + halo) * fu;
}

// una lámina traslúcida bajo una ola: como agua quieta vista de lado; su cresta lleva un filo de luz
vec3 lamina(vec2 p, float asp, float base, float amp, float k, float fase, vec3 c, float fu) {
    float x = p.x / asp;
    float y = base + 0.010 * sin(t * 0.03 + fase) + amp * (0.85 + 0.15 * sin(t * 0.04 + fase))
              * (sin(k * x - t * 0.045 + fase) + 0.5 * sin(k * 1.7 * x - t * 0.07 + fase * 0.6 + 2.0));
    float d = p.y - y;                                         // > 0: debajo de la cresta
    float cuerpo = smoothstep(-0.004, 0.006, d) * exp(-max(d, 0.0) / 0.16);
    float cresta = exp(-(d * d) / 0.000012);
    float bordes = smoothstep(-0.05, 0.3, x) * smoothstep(1.1, 0.7, x);
    return c * (cuerpo * 0.10 + cresta * 0.35) * bordes * fu;
}

// brillos que flotan: una capa de puntos en una rejilla que deriva; cada uno aparece y se desvanece
// a su ritmo y se mece apenas. «zona» los junta cerca de la onda.
vec3 brillos(vec2 uv, float asp, float escala, vec2 deriva, float radio, float fuerza_, float zona, vec3 ca, vec3 cb, float semilla_) {
    vec2 q = vec2(uv.x * asp, uv.y) * escala + deriva * t;
    vec2 i = floor(q), f = fract(q);
    vec3 acum = vec3(0.0);
    for (int dy = -1; dy <= 1; dy++)
    for (int dx = -1; dx <= 1; dx++) {
        vec2 c = i + vec2(float(dx), float(dy));
        float h = hash(c + semilla_);
        if (h < 0.55) continue;                                // no todas las celdas tienen brillo
        vec2 o = vec2(hash(c + 3.1 + semilla_), hash(c + 7.7 + semilla_));
        o += 0.18 * vec2(sin(t * 0.21 + h * 40.0), cos(t * 0.17 + h * 23.0));   // se mece
        vec2 d = (vec2(dx, dy) + o - f) / escala;
        float r = radio * (0.5 + h);
        float e = exp(-dot(d, d) / (r * r));
        float vida = sin(t * (0.10 + 0.25 * h) + h * 60.0);    // aparece y se desvanece
        vida = smoothstep(0.0, 1.0, vida) * vida;
        acum += mix(ca, cb, hash(c + 11.0)) * e * max(vida, 0.0);
    }
    float banda = mix(1.0, exp(-pow((uv.y - 0.68) / 0.20, 2.0)), zona);
    return acum * banda * fuerza_;
}

void main() {
    vec2 uv = qt_TexCoord0;
    float asp = tam.x / tam.y;
    vec2 p = vec2(uv.x * asp, uv.y);
    float T = t + semilla * 13.0;

    // cielo
    vec3 col = mix(cielo0.rgb, cielo1.rgb, smoothstep(0.0, 0.6, uv.y));
    col = mix(col, cielo2.rgb, smoothstep(0.55, 1.0, uv.y));

    // orbes: lagos de luz de color que derivan (periodos de 3 a 8 minutos)
    float dia = 1.0 - noche;
    float fo = fuerza * (0.55 + 0.45 * dia);
    vec2 a1 = vec2(asp * (0.18 + 0.07 * sin(T * 0.021)), 0.28 + 0.08 * cos(T * 0.017));
    vec2 a2 = vec2(asp * (0.80 + 0.06 * cos(T * 0.015 + 1.0)), 0.22 + 0.07 * sin(T * 0.019 + 2.0));
    vec2 a3 = vec2(asp * (0.62 + 0.09 * sin(T * 0.012 + 4.0)), 0.80 + 0.06 * cos(T * 0.014));
    vec2 a4 = vec2(asp * (0.30 + 0.08 * cos(T * 0.010 + 3.0)), 0.88 + 0.05 * sin(T * 0.016 + 1.0));
    // luz aditiva sobre el fondo hondo: núcleo concentrado y falda amplia
    col += o1.rgb * (gauss(p, a1, 0.30) * 0.34 + gauss(p, a1, 0.70) * 0.10) * fo;
    col += o2.rgb * (gauss(p, a2, 0.24) * 0.22 + gauss(p, a2, 0.60) * 0.07) * fo;
    col += o3.rgb * (gauss(p, a3, 0.32) * 0.28 + gauss(p, a3, 0.75) * 0.09) * fo;
    col += o4.rgb * (gauss(p, a4, 0.26) * 0.24 + gauss(p, a4, 0.60) * 0.07) * fo;

    // el sol (o la luna): halo amplio, disco suave
    vec2 s = vec2(solX * asp, solY);
    float halo = (gauss(p, s, 0.30) * 0.6 + gauss(p, s, 0.09) * 0.4) * (0.22 + 0.18 * crep) * (1.0 - gris * 0.6);
    vec3 cs = mix(sol_.rgb, calido.rgb, crep * 0.7);
    vec3 astro = mix(cs, luna.rgb, noche);
    col += astro * halo * mix(1.0, 0.35, noche);
    float r = mix(0.055, 0.038, noche);
    float disco = smoothstep(r, r * 0.55, length(p - s));
    float corona = exp(-pow(max(length(p - s) - r * 0.6, 0.0) / (r * 0.9), 2.0));
    col = mix(col, astro, disco * (1.0 - gris * 0.5) * 0.92);
    col += astro * corona * 0.18 * (1.0 - gris * 0.5);

    // atardecer y amanecer: una luz tibia que sube del horizonte
    col += calido.rgb * crep * 0.22 * smoothstep(0.35, 1.0, uv.y) * (0.6 + 0.4 * gauss(p, vec2(s.x, 1.0), 0.9));

    // la lámina de agua, detrás de las cintas
    col += lamina(p, asp, 0.70, 0.050, 3.0, semilla, mix(cinta2.rgb, o3.rgb, 0.5), fuerza * (0.7 + 0.3 * dia));
    col += lamina(p, asp, 0.76, 0.035, 4.2, semilla + 2.5, mix(cinta1.rgb, o2.rgb, 0.4), fuerza * (0.5 + 0.2 * dia));

    // cintas de seda (se mecen como marea en calma)
    col += cinta(p, asp, 0.64, 0.085, 4.6, T * 0.018 + semilla, 0.055, 0.55, cinta1.rgb, cinta2.rgb, fuerza * (0.75 + 0.35 * dia));
    col += cinta(p, asp, 0.72, 0.060, 3.4, -T * 0.013 + 2.0 + semilla, 0.032, 0.8, cinta2.rgb, o3.rgb, fuerza * (0.45 + 0.25 * dia));

    // brillos: polvo fino cerca de la onda y unos pocos grandes, desenfocados, al fondo
    vec3 bc1 = mix(cinta1.rgb, vec3(1.0), 0.45), bc2 = mix(o3.rgb, vec3(1.0), 0.35);
    col += brillos(uv, asp, 34.0, vec2(0.10, -0.03), 0.0022, fuerza * 1.10, 0.92, bc1, bc2, 1.0);
    col += brillos(uv, asp, 18.0, vec2(0.05, -0.015), 0.0030, fuerza * 0.55, 0.80, bc2, bc1, 9.0);
    col += brillos(uv, asp, 6.0, vec2(0.012, -0.005), 0.0200, fuerza * 0.10, 0.20, o2.rgb, o3.rgb, 21.0);

    // estrellas: pocas, finas, de noche; titilan apenas
    if (noche > 0.05) {
        vec2 g = uv * vec2(asp, 1.0) * 70.0;
        vec2 i = floor(g), f = fract(g) - 0.5;
        float h = hash(i + 7.0);
        if (h > 0.955) {
            vec2 o = vec2(hash(i + 1.3), hash(i + 5.1)) - 0.5;
            float e = exp(-dot(f - o * 0.7, f - o * 0.7) * 260.0);
            float tit = 0.65 + 0.35 * sin(T * (0.25 + h) + h * 40.0);
            col += luna.rgb * e * tit * noche * (1.0 - gris) * smoothstep(0.85, 0.15, uv.y) * 0.75;
        }
    }

    // nubes: el cielo pierde color
    float l = dot(col, vec3(0.299, 0.587, 0.114));
    col = mix(col, vec3(l) * 0.95, gris * 0.55);

    // viñeta suave y grano fijo contra el bandeado
    float v = length((uv - 0.5) * vec2(1.0, 0.85));
    col *= mix(1.0, 0.80, smoothstep(0.35, 0.85, v));
    col += (hash(uv * tam) - 0.5) / 255.0 * 2.0;

    fragColor = vec4(clamp(col, 0.0, 1.0), 1.0) * qt_Opacity;
}
