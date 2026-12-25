// SPDX-License-Identifier: GPL-3.0-or-later
// El fondo de luz de Aunori: nada figurativo, nunca formas geométricas exactas.
// Todo gira en torno a la luz sedosa, las curvas orgánicas, el color hondo y los brillos vivos:
//   0 = Seda  (original de Aunori: dos cintas de luz finas con filos brillantes y polvo de brillos)
//   1 = Velo  (velos verticales de seda translúcida con pliegues finos y brillos que ascienden)
//   2 = Flujo (cintas de seda en corriente diagonal con estelas líquidas y brillos a favor del flujo)
//   3 = Bruma (nebulosa aterciopelada de luz, hilos de seda finísimos y constelación de brillos)
// Transición en tiempo real entre estilos: ola orgánica de luz y brillos que disuelve el estilo
// anterior mientras dibuja el nuevo sobre el lienzo (estiloAnt -> estilo según trans 0..1).
// Cada tema respira a su manera (su «aliento», 03 §6.5), encima del estilo:
//   Ámbar  brasas de luz que suben muy despacio desde un charco de sol
//   Flor   destellos alargados que caen como pétalos sobre una franja de bruma rosada
//   Bosque rayos de luz que se mecen, con motas que solo brillan dentro de un rayo
//   Mar    un horizonte: bajo él, olas largas de luz y un camino de destellos bajo el sol o la luna
// El viento (03 §6.5): casi siempre calma, con pocas partículas; de vez en cuando una racha (rafaga 0–1)
// las hace aparecer una a una y, si corre viento, las arrastra (desvio: cuánto empujó, acumulado,
// para que nada salte) y mece las cintas y los rayos.
// Reactividad al clima (opcional):
//  -1 = sin reactividad · 0 = soleado · 1 = nublado · 2 = lluvioso · 3 = tormenta (en automático)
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
    float gris;         // clima: matiza la saturación del cielo
    float semilla;
    float fuerza;       // intensidad según nivel de efectos
    float estilo;       // 0 seda · 1 velo · 2 flujo · 3 bruma
    float climaTipo;    // -1 sin · 0 soleado · 1 nublado · 2 lluvioso · 3 tormenta
    float estiloAnt;    // estilo anterior durante una transición en vivo
    float trans;        // 0..1 progreso de la transición orgánica dibujada
    float sereno;       // 1 atmósfera serena (cielo limpio + partículas pastel)
    float manana;       // 0..1 por las mañanas (5:30–10:30); hoy sin uso en el shader
    float pBrasas;      // aliento del tema: 1 el suyo, 0 los demás (Ámbar · Flor · Bosque · Mar)
    float pPetalos;
    float pRayos;
    float pMarea;
    float rafaga;       // 0 calma · 1 racha: cuántas partículas del aliento se ven
    float desvio;       // lo que el viento ya empujó (crece solo mientras sopla)
    float calma;        // 1 Modo simple: solo el cielo y su luz difusa, sin cintas, disco ni partículas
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
    vec4 cArriba;       // cielo de los temas con aliento: arriba, en medio y el horizonte encendido
    vec4 cMedio;
    vec4 cHorizonte;
};
//INCLUIR

// cuánto pesa el aliento del tema (0–1); con él, el polvo de brillos de los estilos baja
float kAliento = 0.0;
float kPolvo = 1.0;
const float HORIZONTE = 0.66;   // la línea del mar (0 arriba, 1 abajo)

float gauss(vec2 p, vec2 c, float r) { vec2 d = p - c; return exp(-dot(d, d) / (r * r)); }

// Cinta de luz de Aunori: una banda fina de lado a lado que ondula despacio y se tuerce a lo
// largo; cuerpo suave y dos filos brillantes, más fina (y con filos más vivos) donde gira de canto
vec3 cinta(vec2 p, float y0, float amp, float fr, float fase, float gr, vec3 ca, vec3 cb, float fu) {
    fase += desvio * 1.6;   // con viento, la seda corre y se mece un poco más
    float y = y0 + amp * sin(p.x * fr + fase) + amp * 0.45 * sin(p.x * fr * 2.1 - fase * 1.3);
    float d = p.y - y;
    float giro = sin(p.x * fr * 0.62 + fase * 0.7);
    float w = gr * (0.28 + 0.72 * abs(giro));
    float cuerpo = exp(-pow(d / w, 2.0));
    float filo = exp(-pow((abs(d) - w * 0.85) / (w * 0.16 + 0.0015), 2.0)) * (1.0 - abs(giro) * 0.7);
    return mix(ca, cb, 0.5 + 0.5 * giro) * (cuerpo * 0.30 + filo * 0.42) * fu;
}

// Lámina traslúcida suave bajo una ola de luz
vec3 lamina(vec2 p, float asp, float base, float amp, float k, float fase, vec3 c, float fu) {
    float x = p.x / asp;
    float y = base + 0.010 * sin(t * 0.03 + fase) + amp * (0.85 + 0.15 * sin(t * 0.04 + fase))
              * (sin(k * x - t * 0.045 + fase) + 0.5 * sin(k * 1.7 * x - t * 0.07 + fase * 0.6 + 2.0));
    float d = p.y - y;
    float cuerpo = smoothstep(-0.006, 0.008, d) * exp(-max(d, 0.0) / 0.16);
    float cresta = exp(-(d * d) / 0.000024);
    float bordes = smoothstep(-0.05, 0.3, x) * smoothstep(1.1, 0.7, x);
    return c * (cuerpo * 0.10 + cresta * 0.35) * bordes * fu;
}

// Velo de seda vertical: evoluciona la cinta original en cortinas ascendentes etéreas
vec3 veloSeda(vec2 uv, float T, float cx, float ancho, float amp, float fase, vec3 ca, vec3 cb, float fu) {
    float y = uv.y;
    float curva = cx
        + amp * sin(y * 3.2 - T * 0.065 + fase)
        + amp * 0.42 * cos(y * 5.8 + T * 0.045 + fase * 1.6);
    float d = uv.x - curva;
    float giro = 0.5 + 0.5 * cos(y * 4.2 - T * 0.05 + fase);
    float w = ancho * (0.55 + 0.45 * giro);
    float cuerpo = exp(-pow(d / w, 2.0)) * (0.45 + 0.55 * smoothstep(-w * 1.4, w * 0.3, d));
    float filo = exp(-pow((d - w * 0.18) / (w * 0.22), 2.0)) * 0.55 * (0.4 + 0.6 * giro);
    float hilos = 0.84 + 0.16 * cos(d * 95.0 + y * 4.0);
    float aura = exp(-pow(d / (w * 2.6), 2.0)) * 0.18;
    float vert = smoothstep(0.0, 0.26, y) * smoothstep(1.02, 0.22, y);
    vec3 c = mix(ca, cb, smoothstep(0.12, 0.88, y));
    return c * (cuerpo * 0.44 * hilos + filo + aura) * vert * fu;
}

// Hilo de seda finísimo y perfectamente fluido
vec3 hiloSeda(vec2 uv, float T, float baseY, float amp, float freq, float fase, float grosor, vec3 ca, vec3 cb, float fu) {
    float x = uv.x;
    float resp = 0.85 + 0.15 * sin(T * 0.04 + fase);
    float y = baseY + amp * resp * (sin(x * freq - T * 0.055 + fase)
              + 0.38 * sin(x * freq * 1.85 + T * 0.038 + fase * 1.4 + 1.1)
              + 0.16 * cos(x * freq * 2.9 - T * 0.025 + fase * 0.7));
    float d = abs(uv.y - y);
    float nucleo = exp(-pow(d / grosor, 2.0));
    float estela = exp(-pow(d / (grosor * 6.5), 2.0)) * 0.22;
    float bordes = smoothstep(0.0, 0.20, x) * smoothstep(1.0, 0.80, x);
    float pulso = 0.70 + 0.30 * sin(x * 5.0 - T * 0.09 + fase);
    vec3 c = mix(ca, cb, smoothstep(0.08, 0.92, x));
    return c * (nucleo * 0.55 + estela) * bordes * pulso * fu;
}

// Brillos orgánicos flotando (polvo de luz y bokeh suave)
vec3 brillos(vec2 uv, float asp, float escala, vec2 deriva, float radio, float fuerza_, float zona, vec3 ca, vec3 cb, float semilla_) {
    vec2 q = vec2(uv.x * asp, uv.y) * escala + deriva * t;
    vec2 i = floor(q), f = fract(q);
    vec3 acum = vec3(0.0);
    for (int dy = -1; dy <= 1; dy++)
    for (int dx = -1; dx <= 1; dx++) {
        vec2 c = i + vec2(float(dx), float(dy));
        float h = hash(c + semilla_);
        if (h < 0.55) continue;
        vec2 o = vec2(hash(c + 3.125 + semilla_), hash(c + 7.75 + semilla_));
        o += 0.18 * vec2(sin(t * 0.21 + h * 40.0), cos(t * 0.17 + h * 23.0));
        vec2 d = (vec2(dx, dy) + o - f) / escala;
        float r = radio * (0.5 + h);
        float e = exp(-dot(d, d) / (r * r));
        float vida = sin(t * (0.10 + 0.25 * h) + h * 60.0);
        vida = smoothstep(0.0, 1.0, vida) * vida;
        acum += mix(ca, cb, hash(c + 11.0)) * e * max(vida, 0.0);
    }
    float banda = mix(1.0, exp(-pow((uv.y - 0.68) / 0.20, 2.0)), zona);
    return acum * banda * fuerza_ * kPolvo;
}

// Evalúa la capa de luz y brillos de cualquiera de los 4 estilos
vec3 capaEstilo(int est, vec2 uv, vec2 p, float asp, float T, float dia, float fo, vec3 bc1, vec3 bc2) {
    vec3 outC = vec3(0.0);
    if (est == 1) {
        // 1 · Velo
        outC += veloSeda(uv, T, 0.22, 0.082, 0.085, semilla + 0.4, cinta1.rgb, o2.rgb, fuerza * (0.58 + 0.22 * dia));
        outC += veloSeda(uv, T, 0.52, 0.095, 0.095, semilla + 2.3, cinta2.rgb, o3.rgb, fuerza * (0.62 + 0.22 * dia));
        outC += veloSeda(uv, T, 0.78, 0.075, 0.080, semilla + 4.6, o3.rgb, cinta1.rgb, fuerza * (0.54 + 0.20 * dia));
        outC += brillos(uv, asp, 30.0, vec2(0.014, 0.055), 0.0024, fuerza * 1.15, 0.0, bc1, bc2, 3.0);
        outC += brillos(uv, asp, 16.0, vec2(-0.010, 0.036), 0.0036, fuerza * 0.62, 0.0, bc2, mix(sol_.rgb, cinta1.rgb, 0.5), 14.0);
        outC += brillos(uv, asp, 5.8, vec2(0.005, 0.014), 0.0220, fuerza * 0.14, 0.0, o1.rgb, o3.rgb, 27.0);
    } else if (est == 2) {
        // 2 · Flujo
        float ang = -0.32;
        mat2 rot = mat2(cos(ang), -sin(ang), sin(ang), cos(ang));
        vec2 pr = rot * (p - vec2(asp * 0.5, 0.5)) + vec2(asp * 0.5, 0.5);
        outC += lamina(pr, asp, 0.54, 0.045, 3.2, semilla + 0.8, mix(cinta2.rgb, o3.rgb, 0.55), fuerza * (0.55 + 0.25 * dia));
        outC += cinta(pr, 0.42, 0.05, 1.7, T * 0.05 + semilla, 0.030, o2.rgb, o1.rgb, fuerza * (0.90 + 0.15 * dia));
        outC += cinta(pr, 0.56, 0.04, 2.2, -T * 0.04 + 2.4 + semilla, 0.024, o1.rgb, o3.rgb, fuerza * (0.66 + 0.12 * dia));
        outC += cinta(pr, 0.67, 0.03, 2.8, T * 0.035 + 4.1 + semilla, 0.016, o3.rgb, o2.rgb, fuerza * (0.48 + 0.10 * dia));
        outC += brillos(uv, asp, 32.0, vec2(0.095, -0.042), 0.0023, fuerza * 1.18, 0.35, bc1, bc2, 5.0);
        outC += brillos(uv, asp, 17.0, vec2(0.055, -0.025), 0.0034, fuerza * 0.60, 0.25, bc2, bc1, 17.0);
        outC += brillos(uv, asp, 6.0, vec2(0.018, -0.008), 0.0210, fuerza * 0.12, 0.15, o1.rgb, o3.rgb, 31.0);
    } else if (est == 3) {
        // 3 · Bruma
        vec2 q = vec2(uv.x * asp * 1.05 + T * 0.012, uv.y * 1.30 - T * 0.008);
        vec2 w1 = vec2(fbm(q + vec2(2.1, 4.3)), fbm(q + vec2(6.4, 1.5)));
        vec2 w2 = vec2(fbm(q + w1 * 1.2 + vec2(0.7, 3.2) - T * 0.010), fbm(q + w1 * 1.0 + vec2(4.1, 7.2)));
        float neb1 = smoothstep(0.32, 0.82, fbm(q + w2 * 1.1));
        float neb2 = smoothstep(0.38, 0.86, fbm(q * 1.35 - w1 * 0.80 + vec2(3.3, 1.8)));
        float centro = exp(-pow((uv.y - 0.56) / 0.42, 2.0));
        outC += mix(o1.rgb, cinta1.rgb, neb2) * neb1 * 0.24 * centro * fo;
        outC += mix(o3.rgb, cinta2.rgb, neb1) * neb2 * 0.22 * centro * fo;
        outC += hiloSeda(uv, T, 0.48, 0.075, 3.2, semilla + 0.8, 0.0055, cinta1.rgb, sol_.rgb, fuerza * 0.52);
        outC += hiloSeda(uv, T, 0.62, 0.085, 2.6, semilla + 2.9, 0.0075, cinta2.rgb, o3.rgb, fuerza * 0.56);
        outC += hiloSeda(uv, T, 0.74, 0.055, 3.9, semilla + 4.7, 0.0045, o3.rgb, cinta1.rgb, fuerza * 0.44);
        outC += brillos(uv, asp, 34.0, vec2(0.032, -0.016), 0.0022, fuerza * 1.25, 0.0, bc1, bc2, 2.0);
        outC += brillos(uv, asp, 17.0, vec2(-0.020, 0.014), 0.0036, fuerza * 0.75, 0.0, bc2, sol_.rgb, 11.0);
        outC += brillos(uv, asp, 5.2, vec2(0.008, -0.006), 0.0260, fuerza * 0.18, 0.0, o1.rgb, o3.rgb, 23.0);
    } else {
        // 0 · Seda (original de Aunori)
        // dos cintas de luz: acento2 → acento, y acento → enlace (con aliento quedan al 52 % y suben
        // un 10 %: a 0.44 y 0.53 del alto, como en la maqueta)
        outC += cinta(p, 0.54, 0.05, 1.6, T * 0.05 + semilla, 0.030, o2.rgb, o1.rgb, fuerza * (0.92 + 0.16 * dia));
        outC += cinta(p, 0.63, 0.04, 2.1, -T * 0.04 + 2.0 + semilla, 0.022, o1.rgb, o3.rgb, fuerza * (0.64 + 0.11 * dia));
        outC += brillos(uv, asp, 34.0, vec2(0.10, -0.03), 0.0022, fuerza * 1.10, 0.92, bc1, bc2, 1.0);
        outC += brillos(uv, asp, 18.0, vec2(0.05, -0.015), 0.0030, fuerza * 0.55, 0.80, bc2, bc1, 9.0);
        outC += brillos(uv, asp, 6.0, vec2(0.012, -0.005), 0.0200, fuerza * 0.10, 0.20, o2.rgb, o3.rgb, 21.0);
    }
    return outC;
}

// El cielo a la altura y (0 arriba, 1 abajo), con la atmósfera serena; de noche, el color
// hondo del propio tema (antes era un azul fijo, y todas las noches se parecían)
vec3 saturar(vec3 c, float k) { float l = dot(c, vec3(0.299, 0.587, 0.114)); return max(mix(vec3(l), c, k), 0.0); }
// el color del ocaso: el acento con la luz tibia; en el Mar, su coral (enlace)
vec3 ocaso() { return mix(mix(o1.rgb, o3.rgb, pMarea), calido.rgb, 0.3); }

// El cielo de los temas con aliento: hondo arriba y encendido en el horizonte con el color del
// tema (la última luz, el alba rosada, la luz verde del bosque, el horizonte del mar); de noche, hondo
vec3 cieloTema(float y) {
    float alto = 1.0 - y;
    // al salir y al ponerse, el horizonte se enciende con el acento del tema y la luz tibia
    vec3 hor = saturar(mix(cHorizonte.rgb, ocaso() * 0.80, 0.72 * crep), 1.15 + 0.55 * crep);
    vec3 top = cArriba.rgb * mix(1.0, 0.58, noche);
    vec3 mid = cMedio.rgb * mix(1.0, 0.50, noche);
    hor = mix(hor, cMedio.rgb * 0.75, noche * 0.55) * mix(1.0, 0.62, noche);
    vec3 col = mix(hor, mid, smoothstep(0.0, 0.32, alto));
    return mix(col, top, smoothstep(0.30, 0.95, alto));
}

vec3 cieloEn(float y) {
    if (kAliento > 0.999) return cieloTema(y);
    vec3 col = mix(cielo0.rgb, cielo1.rgb, smoothstep(0.0, 0.6, y));
    col = mix(col, cielo2.rgb, smoothstep(0.55, 1.0, y));
    if (sereno > 0.5) {
        vec3 topDia = mix(cielo0.rgb * 1.18, o4.rgb * 0.34, 0.26);
        vec3 midDia = mix(cielo1.rgb * 1.15, mix(o4.rgb, o1.rgb, 0.35) * 0.42, 0.46);
        vec3 botDia = mix(cielo2.rgb * 1.10, mix(o1.rgb, o2.rgb, 0.35) * 0.52, 0.44 + 0.38 * crep);
        vec3 cieloDia = mix(topDia, midDia, smoothstep(0.04, 0.58, y));
        cieloDia = mix(cieloDia, botDia, smoothstep(0.56, 1.0, y));

        vec3 topNoc = cielo0.rgb * 0.80 + luna.rgb * 0.012;
        vec3 midNoc = mix(cielo1.rgb * 1.04, mix(o1.rgb, o3.rgb, 0.30) * 0.30, 0.20);
        vec3 botNoc = mix(cielo2.rgb * 1.05, mix(o1.rgb, calido.rgb, 0.35) * 0.34, 0.28 + 0.35 * crep);
        vec3 cieloNoc = mix(topNoc, midNoc, smoothstep(0.04, 0.66, y));
        cieloNoc = mix(cieloNoc, botNoc, smoothstep(0.64, 1.0, y));

        col = mix(col, mix(cieloDia, cieloNoc, noche * 0.80), 0.90);
    } else {
        col *= mix(1.0, 0.78, noche);
    }
    return kAliento > 0.001 ? mix(col, cieloTema(y), kAliento) : col;
}

// ═══════════════════ EL ALIENTO DE CADA TEMA ═══════════════════
// Ámbar · brasas de luz que suben muy despacio, más juntas abajo, desde un charco de sol
vec3 brasas(vec2 uv, float asp, float T, vec3 brillo) {
    vec3 acc = vec3(0.0);
    for (int l = 0; l < 3; l++) {
        float fl = float(l), esc = 7.0 + fl * 6.0;
        vec2 q = vec2(uv.x * asp, uv.y) * esc + vec2(-desvio * (0.8 + 0.3 * fl), T * (0.10 + 0.05 * fl)) * vec2(esc, 1.0);
        vec2 i = floor(q), f = fract(q);
        for (int dy = -1; dy <= 1; dy++)
        for (int dx = -1; dx <= 1; dx++) {
            vec2 c = i + vec2(float(dx), float(dy));
            float h = hash(c + fl * 7.125 + semilla);
            float umbral = mix(0.975, 0.865, rafaga);   // en calma, unas pocas; en racha, todas
            if (h < umbral) continue;
            float aparece = smoothstep(umbral, umbral + 0.02, h);
            vec2 o = vec2(hash(c + 3.125), hash(c + 8.25));
            o.x += 0.22 * sin(T * 0.35 + h * 40.0);
            float d = length((vec2(float(dx), float(dy)) + o - f) / esc * vec2(1.0, 0.6));
            float r = (0.0028 + 0.0022 * fract(h * 9.1)) * (1.4 - fl * 0.25);
            float vida = 0.55 + 0.45 * sin(T * (0.5 + h) + h * 60.0);
            acc += mix(o1.rgb, o2.rgb, fract(h * 5.7)) * (exp(-pow(d / r, 2.0)) * 0.9 + exp(-pow(d / (r * 3.5), 2.0)) * 0.30) * vida * (0.45 + 0.2 * fl) * aparece;
        }
    }
    float pozo = gauss(vec2(uv.x * asp, uv.y), vec2(0.12 * asp, 1.05), 0.75);
    return acc * smoothstep(-0.05, 0.85, uv.y) + brillo * pozo * 0.20;
}

// Flor · destellos alargados que caen como pétalos, sin prisa, y una franja de bruma rosada
vec3 petalos(vec2 uv, float asp, float T, vec3 brillo) {
    vec3 acc = vec3(0.0);
    for (int l = 0; l < 2; l++) {
        float fl = float(l), esc = 5.0 + fl * 4.0;
        vec2 q = vec2(uv.x * asp, uv.y) * esc - (vec2(0.018, 0.027) * T + vec2(desvio, desvio * 0.12)) * (1.0 + 0.3 * fl) * esc;
        vec2 i = floor(q), f = fract(q);
        for (int dy = -1; dy <= 1; dy++)
        for (int dx = -1; dx <= 1; dx++) {
            vec2 c = i + vec2(float(dx), float(dy));
            float h = hash(c + 4.375 + fl * 3.25 + semilla);
            float umbral = mix(0.968, 0.785, rafaga);   // en calma, unos pocos; en racha, caen muchos
            if (h < umbral) continue;
            float aparece = smoothstep(umbral, umbral + 0.03, h);
            vec2 o = vec2(hash(c + 1.875), hash(c + 5.25)) + 0.10 * vec2(sin(T * 0.3 + h * 20.0), 0.0);
            vec2 d = (vec2(float(dx), float(dy)) + o - f) / esc;
            float a = h * 6.2831 + (T * 0.15 + desvio * 9.0) * (h - 0.5);   // con viento giran más
            d = mat2(cos(a), -sin(a), sin(a), cos(a)) * d;
            float r = 0.010 + 0.010 * fract(h * 3.7);
            float e = length(d / vec2(r, r * 0.42));
            float luzP = exp(-e * e) * 0.55 + exp(-e * e * 0.12) * 0.10;
            vec3 colP = mix(mix(o1.rgb, o2.rgb, fract(h * 7.0)), o3.rgb, step(0.92, fract(h * 11.0)));
            acc += colP * luzP * (0.65 + 0.35 * sin(T * 0.4 + h * 30.0)) * aparece;
        }
    }
    float franja = exp(-pow((uv.y - 0.74) / 0.16, 2.0)) * (0.55 + 0.45 * fbm(vec2(uv.x * asp * 1.6 - T * 0.02, uv.y * 3.0)));
    return acc + brillo * franja * 0.20;
}

// Bosque · rayos de luz entre las hojas que se mecen despacio (llegan de donde está el sol),
// motas doradas que solo brillan dentro de un rayo y luz moteada abajo
vec3 rayos(vec2 uv, float asp, float T, vec3 luz) {
    vec2 p = vec2(uv.x * asp, uv.y);
    vec2 d = p - vec2(mix(0.22, solX, 0.6) * asp, -0.35);
    float ang = atan(d.x, d.y);
    float mece = 0.035 * sin(T * 0.11) + 0.015 * sin(T * 0.07 + 1.0) + 0.022 * sin(desvio * 7.0);   // el viento mece las hojas
    float r = smoothstep(0.62, 1.0, 0.5 + 0.5 * sin((ang + mece) * 19.0 + 1.3)) * 0.55
            + smoothstep(0.70, 1.0, 0.5 + 0.5 * sin((ang + mece * 1.5) * 31.0 + 4.1)) * 0.40
            + smoothstep(0.75, 1.0, 0.5 + 0.5 * sin((ang - mece) * 47.0 + 2.2)) * 0.25;
    r *= 0.55 + 0.45 * ruido(vec2(ang * 9.0, T * 0.04));
    r *= smoothstep(1.7, 0.25, length(d)) * smoothstep(-0.1, 0.5, 1.2 - uv.y);
    vec3 acc = mix(o2.rgb, luz, 0.45) * r * 0.27;
    vec2 q = p * 16.0 + vec2(T * 0.05 - desvio * 16.0, T * 0.035);
    vec2 i = floor(q), f = fract(q);
    vec3 m = vec3(0.0);
    for (int dy = -1; dy <= 1; dy++)
    for (int dx = -1; dx <= 1; dx++) {
        vec2 c = i + vec2(float(dx), float(dy));
        float h = hash(c + 9.875 + semilla);
        float umbral = mix(0.90, 0.68, rafaga);
        if (h < umbral) continue;
        float aparece = smoothstep(umbral, umbral + 0.03, h);
        vec2 o = vec2(hash(c + 2.25), hash(c + 7.75)) + 0.15 * vec2(sin(T * 0.25 + h * 17.0), cos(T * 0.2 + h * 23.0));
        float dd = length((vec2(float(dx), float(dy)) + o - f) / 16.0);
        m += mix(o2.rgb, luz, 0.6) * exp(-pow(dd / 0.0022, 2.0)) * (0.6 + 0.4 * sin(T * 0.6 + h * 50.0)) * aparece;
    }
    float moteado = smoothstep(0.55, 0.85, fbm(vec2(p.x * 3.0 + 0.4 * sin(T * 0.08), p.y * 5.0 - T * 0.01))) * smoothstep(0.55, 1.0, uv.y);
    return acc + m * (0.15 + r * 3.2) + o1.rgb * moteado * 0.10;
}

// Mar · bajo el horizonte el agua toma el cielo (más honda abajo); olas largas de luz que respiran,
// espuma en trozos y un camino de destellos bajo el sol o la luna. Devuelve el color ya mezclado.
vec3 marea(vec2 uv, float asp, float T, vec3 col, float peso, vec3 luz, vec3 brillo) {
    float hz = HORIZONTE;
    vec3 acc = vec3(0.0);
    if (uv.y > hz) {
        float prof = (uv.y - hz) / (1.0 - hz);
        vec3 agua = mix(cieloEn(hz) * 0.78, cieloEn(0.05) * 0.62, smoothstep(0.0, 1.0, prof));
        col = mix(col, agua, 0.62 * peso);
        for (int k = 0; k < 7; k++) {
            float fk = float(k);
            float yb = hz + 0.016 * fk + 0.0058 * fk * fk;
            float amp = 0.002 + 0.0020 * fk;
            float y = yb + amp * sin(uv.x * asp * (3.2 - fk * 0.25) + T * (0.22 + 0.03 * fk) + fk * 1.7)
                         + amp * 0.5 * sin(uv.x * asp * 7.3 - T * 0.27 + fk * 2.1);
            float dd = uv.y - y;
            float cresta = exp(-pow(dd / (0.0016 + 0.0010 * fk), 2.0));
            float trozos = smoothstep(mix(0.55, 0.40, rafaga), 0.85, ruido(vec2(uv.x * asp * (6.0 + fk * 1.5) - (T * 0.05 + desvio * 2.0) * (1.0 + fk * 0.2), fk * 7.3)));
            acc += mix(o2.rgb, luz, 0.4) * cresta * trozos * (0.035 + 0.018 * fk);
            float g = ruido(vec2(uv.x * asp * (90.0 - fk * 8.0) + T * 0.7, fk * 13.0 + T * 0.35));
            float camino = exp(-pow((uv.x - solX) * asp / (0.07 + 0.05 * prof), 2.0));
            acc += luz * cresta * pow(g, 9.0) * (0.15 + 1.6 * camino) * (0.55 + 0.45 * rafaga);
        }
        float b = ruido(vec2(uv.x * asp * 140.0, uv.y * 600.0 - T * 1.4));
        acc += luz * pow(b, 14.0) * exp(-pow((uv.x - solX) * asp / 0.06, 2.0)) * 1.1 * (1.0 - prof * 0.6);
        acc += brillo * exp(-pow((uv.x - solX) * asp / (0.10 + 0.10 * prof), 2.0)) * (1.0 - prof) * 0.10;
    }
    acc += brillo * (exp(-pow((uv.y - hz) / 0.008, 2.0)) * 0.18 + exp(-pow((uv.y - hz) / 0.07, 2.0)) * 0.09);
    return col + acc * peso * fuerza;
}

// Partículas y estrellas suaves en tonos pastel (cian, perla, rosa y miel) con halo sereno
vec3 particulasPastel(vec2 uv, float asp, float T, float escala, float tam, float fuerza_, vec3 cA, vec3 cB, vec3 cC, float sem) {
    vec2 q = vec2(uv.x * asp, uv.y) * escala + vec2(0.012, -0.008) * T;
    vec2 i = floor(q), f = fract(q);
    vec3 acum = vec3(0.0);
    for (int dy = -1; dy <= 1; dy++)
    for (int dx = -1; dx <= 1; dx++) {
        vec2 c = i + vec2(float(dx), float(dy));
        float h = hash(c + sem);
        if (h < 0.78) continue;
        vec2 o = vec2(hash(c + 2.75 + sem), hash(c + 6.875 + sem));
        o += 0.14 * vec2(sin(T * 0.18 + h * 35.0), cos(T * 0.15 + h * 21.0));
        vec2 d = (vec2(dx, dy) + o - f) / escala;
        float dist = length(d);
        float r = tam * (0.55 + 0.95 * fract(h * 13.7));
        float nucleo = exp(-pow(dist / r, 2.0));
        float halo = exp(-pow(dist / (r * 2.8), 2.0)) * 0.36;
        float resp = 0.58 + 0.42 * sin(T * (0.28 + 0.55 * h) + h * 50.0);
        float selector = hash(c + 15.25 + sem);
        vec3 colP = (selector < 0.42) ? cA : (selector < 0.74) ? cB : cC;
        acum += colP * (nucleo * 0.92 + halo) * resp;
    }
    return acum * fuerza_;
}

// Clima: bruma de luz que vela el cielo (nada figurativo: solo luz y color)
vec3 neblinaClima(vec2 uv, float asp, float T, vec3 cA, vec3 cB, float dens) {
    vec2 q = vec2(uv.x * asp * 1.25 - T * 0.020, uv.y * 2.1);
    vec2 warp = vec2(fbm(q + vec2(1.4, 2.8)), fbm(q + vec2(5.7, 1.2) - T * 0.012));
    float n1 = smoothstep(0.38, 0.78, fbm(q + warp * 0.85));
    float n2 = smoothstep(0.44, 0.82, fbm(q * 1.8 - vec2(T * 0.028, -0.8) + warp * 0.45));
    float cielo = smoothstep(0.92, 0.05, uv.y);
    vec3 c = mix(cA, cB, n2);
    return c * (n1 * 0.30 + n2 * 0.20) * cielo * dens;
}

void main() {
    vec2 uvBase = qt_TexCoord0;
    float asp = tam.x / tam.y;
    float T = t + semilla * 13.0;
    int est = int(floor(estilo + 0.5));
    int estAnt = int(floor(estiloAnt + 0.5));
    int cli = int(floor(climaTipo + 0.5)); // -1 sin · 0 soleado · 1 nublado · 2 lluvioso · 3 tormenta
    float dia = 1.0 - noche;
    float fo = fuerza * (0.55 + 0.45 * dia);

    vec2 uv = uvBase;
    vec2 p = vec2(uv.x * asp, uv.y);

    // el aliento del tema y, en el Mar, lo que queda bajo el horizonte
    float pesoAliento = clamp(pBrasas + pPetalos + pRayos + pMarea, 0.0, 1.0);
    kAliento = pesoAliento;
    kPolvo = mix(1.0, 0.55, pesoAliento) * (0.62 + 0.38 * rafaga);   // en calma, el polvo también baja
    float kCintas = mix(1.0, 0.52, pesoAliento) * (1.0 - calma);   // con aliento, la seda queda discreta y deja hablar al tema
    // y sube un poco, al centro del cielo: abajo queda el horizonte encendido (o el mar)
    vec2 uvE = uv + vec2(0.0, 0.10 * pesoAliento);
    vec2 pE = vec2(uvE.x * asp, uvE.y);
    float bajoMar = (1.0 - calma) * pMarea * smoothstep(HORIZONTE - 0.006, HORIZONTE + 0.006, uv.y);

    // cielo en degradado hondo con atmósfera serena, en la familia de color del tema
    vec3 col = cieloEn(uv.y);

    // orbes de luz difusa que derivan muy despacio
    vec2 a1 = vec2(asp * (0.18 + 0.07 * sin(T * 0.021)), 0.28 + 0.08 * cos(T * 0.017));
    vec2 a2 = vec2(asp * (0.80 + 0.06 * cos(T * 0.015 + 1.0)), 0.22 + 0.07 * sin(T * 0.019 + 2.0));
    vec2 a3 = vec2(asp * (0.62 + 0.09 * sin(T * 0.012 + 4.0)), 0.80 + 0.06 * cos(T * 0.014));
    vec2 a4 = vec2(asp * (0.30 + 0.08 * cos(T * 0.010 + 3.0)), 0.88 + 0.05 * sin(T * 0.016 + 1.0));
    float poNuevo = (est == 1) ? 0.72 : (est == 3) ? 0.76 : 1.0;
    float poViejo = (estAnt == 1) ? 0.72 : (estAnt == 3) ? 0.76 : 1.0;
    float pesoOrbes = mix(poViejo, poNuevo, clamp(trans, 0.0, 1.0)) * (sereno > 0.5 ? 0.76 : 1.0) * mix(1.0, 0.40, pesoAliento);
    col += o1.rgb * (gauss(p, a1, 0.30) * 0.34 + gauss(p, a1, 0.70) * 0.10) * fo * pesoOrbes;
    col += o2.rgb * (gauss(p, a2, 0.24) * 0.22 + gauss(p, a2, 0.60) * 0.07) * fo * pesoOrbes;
    col += o3.rgb * (gauss(p, a3, 0.32) * 0.28 + gauss(p, a3, 0.75) * 0.09) * fo * pesoOrbes;
    col += o4.rgb * (gauss(p, a4, 0.26) * 0.24 + gauss(p, a4, 0.60) * 0.07) * fo * pesoOrbes;

    // el sol o la luna: halo amplio y disco suave
    float velado = (cli == -1) ? 0.0 : (cli == 1) ? 0.52 : (cli >= 2) ? 0.76 : 0.0;
    float soleadoExtra = (cli == 0) ? 0.10 : 0.0;
    // en el Mar el astro baja hasta tocar el horizonte (no hasta el borde de abajo): al salir y al
    // ponerse se ve sobre la línea del agua, con su camino de destellos
    float solYv = mix(solY, 0.22 + (solY - 0.22) * ((HORIZONTE - 0.022 - 0.22) / 0.56), pMarea);
    vec2 s = vec2(solX * asp, solYv);
    float halo = (gauss(p, s, 0.30) * 0.6 + gauss(p, s, 0.09) * 0.4) * (0.22 + 0.18 * crep + soleadoExtra) * (1.0 - velado * 0.62) * (1.0 - bajoMar * 0.6);
    vec3 cs = mix(sol_.rgb, calido.rgb, crep * 0.7);
    vec3 astro = mix(cs, luna.rgb, noche);
    col += astro * halo * mix(1.0, 0.35, noche);
    float r = mix(0.052, 0.036, noche);
    float disco = smoothstep(r, r * 0.52, length(p - s)) * (1.0 - bajoMar) * (1.0 - calma);   // en el Mar, el astro se esconde tras el horizonte
    float corona = exp(-pow(max(length(p - s) - r * 0.6, 0.0) / (r * 0.9), 2.0));
    col = mix(col, astro, disco * (1.0 - velado * 0.70) * 0.90);
    col += astro * corona * (0.16 + soleadoExtra * 0.30) * (1.0 - velado * 0.60) * (1.0 - bajoMar) * (1.0 - calma);

    // atardecer y amanecer: sube del horizonte una luz tibia (con aliento, del color del tema y
    // más fuerte bajo el sol)
    vec3 resplandor = mix(mix(o1.rgb, o2.rgb, 0.5), ocaso(), crep * 0.7) * mix(1.0, 0.45, noche);
    col += calido.rgb * crep * (sereno > 0.5 ? 0.13 : 0.22) * smoothstep(0.35, 1.0, uv.y) * (0.6 + 0.4 * gauss(p, vec2(s.x, 1.0), 0.9)) * (1.0 - pesoAliento);
    col += resplandor * crep * smoothstep(0.58, 1.0, uv.y) * (0.35 + 0.65 * gauss(vec2(p.x, 0.0), vec2(s.x, 0.0), 0.7)) * 0.16 * pesoAliento;

    // el aliento del tema; solo un tema sin aliento propio (Cielo) conserva la constelación pastel
    bool viva = calma < 0.5;
    if (viva && pMarea > 0.01) col = marea(uv, asp, T, col, pMarea, astro, resplandor);
    if (viva && pBrasas > 0.01) col += brasas(uv, asp, T, resplandor) * pBrasas * fuerza * (0.75 + 0.25 * dia);
    if (viva && pPetalos > 0.01) col += petalos(uv, asp, T, resplandor) * pPetalos * fuerza * (0.70 + 0.30 * dia);
    if (viva && pRayos > 0.01) col += rayos(uv, asp, T, astro) * pRayos * fo;
    if (viva && sereno > 0.5 && pesoAliento < 0.99) {
        // Constelación de partículas pastel redondas de distintos tamaños en armonía con el tema
        float sinAliento = 1.0 - pesoAliento;
        vec3 cContraste = mix(o3.rgb, vec3(0.42, 0.94, 1.0), 0.42);
        vec3 cPerla = mix(sol_.rgb, vec3(1.0), 0.50);
        vec3 cTema = mix(o1.rgb, cinta1.rgb, 0.45);
        col += particulasPastel(uv, asp, T, 7.8, 0.0062, fuerza * 0.74 * sinAliento, cContraste, cPerla, cTema, 12.375);
        col += particulasPastel(uv, asp, T, 14.5, 0.0036, fuerza * 0.60 * sinAliento, cPerla, cContraste, cinta1.rgb, 29.75);
        col += particulasPastel(uv, asp, T, 24.0, 0.0020, fuerza * 0.33 * sinAliento, cContraste, cPerla, cTema, 47.25);
    }

    vec3 bc1 = mix(cinta1.rgb, vec3(1.0), 0.45);
    vec3 bc2 = mix(o3.rgb, vec3(1.0), 0.35);

    // ═══════════════════ ESTILO ACTUAL O TRANSICIÓN ORGÁNICA DIBUJADA EN VIVO ═══════════════════
#ifdef QUIETA
    // Modo lite: un estilo nunca se funde con otro. Sin esas dos copias de los cuatro estilos, compilado ocupa mucho menos
    if (viva) col += capaEstilo(est, uvE, pE, asp, T, dia, fo, bc1, bc2) * kCintas;
#else
    if (!viva) {
        // nada: el cielo ya está
    } else if (trans >= 0.999 || est == estAnt) {
        col += capaEstilo(est, uvE, pE, asp, T, dia, fo, bc1, bc2) * kCintas;
    } else {
        float tr = smoothstep(0.0, 1.0, clamp(trans, 0.0, 1.0));
        // ola sedosa orgánica que recorre la pantalla dibujando el nuevo estilo mientras disuelve el anterior
        float onda = (fbm(vec2(uvE.x * 2.2 - T * 0.06, uvE.y * 2.2 + semilla)) - 0.5) * 0.26;
        float frente = uv.x * 0.70 + (1.0 - uv.y) * 0.30 + onda;
        float pos = mix(-0.34, 1.34, tr);
        float wNuevo = smoothstep(pos + 0.24, pos - 0.22, frente);
        float wViejo = smoothstep(pos - 0.22, pos + 0.26, frente);
        // leve deriva al dibujarse/deshacerse para sentir movimiento vivo de pincel de luz
        vec2 uvViejo = uvE + vec2(0.025 * tr, -0.018 * tr) * (1.0 - wViejo);
        vec2 pViejo = vec2(uvViejo.x * asp, uvViejo.y);
        vec2 uvNuevo = uvE + vec2(-0.022 * (1.0 - tr), 0.015 * (1.0 - tr)) * (1.0 - wNuevo);
        vec2 pNuevo = vec2(uvNuevo.x * asp, uvNuevo.y);
        vec3 cViejo = capaEstilo(estAnt, uvViejo, pViejo, asp, T, dia, fo, bc1, bc2);
        vec3 cNuevo = capaEstilo(est, uvNuevo, pNuevo, asp, T, dia, fo, bc1, bc2);
        col += (cViejo * wViejo + cNuevo * wNuevo) * kCintas;
        // estela luminosa de seda y lluvia de brillos en el frente que dibuja el nuevo fondo
        float pulso = sin(tr * 3.14159265);
        float estela = exp(-pow((frente - pos) / 0.13, 2.0)) * pulso;
        col += mix(cinta1.rgb, sol_.rgb, 0.45) * estela * 0.24 * fuerza;
        col += brillos(uv, asp, 26.0, vec2(0.14, -0.06), 0.0032, fuerza * estela * 1.40, 0.0, sol_.rgb, bc1, 79.0);
    }
#endif

    // estrellas finas de noche (ocultas bajo lluvia o tormenta)
    float visEst = (cli >= 2) ? 0.0 : (cli == 1 ? 0.25 : 1.0);
    if (noche > 0.05 && visEst > 0.01) {
        vec2 g = uv * vec2(asp, 1.0) * 70.0;
        vec2 i = floor(g), f = fract(g) - 0.5;
        float h = hash(i + 7.0);
        if (h > 0.950) {
            vec2 o = vec2(hash(i + 1.3), hash(i + 5.1)) - 0.5;
            float e = exp(-dot(f - o * 0.7, f - o * 0.7) * 260.0);
            float tit = 0.65 + 0.35 * sin(T * (0.25 + h) + h * 40.0);
            col += luna.rgb * e * tit * noche * visEst * smoothstep(0.88, 0.12, uv.y) * 0.85 * (1.0 - bajoMar);
        }
    }

    // ═══════════════════ REACTIVIDAD DE CLIMA (100% luz y bruma orgánica) ═══════════════════
    if (cli == 0) {
        col += mix(sol_.rgb, calido.rgb, 0.35) * gauss(p, s, 0.65) * 0.08 * dia * fuerza;
        if (viva) col += brillos(uv, asp, 28.0, vec2(0.03, -0.012), 0.0022, fuerza * 0.38 * dia, 0.0, sol_.rgb, bc1, 41.0);
    }
    if (cli >= 1) {
        vec3 nA = mix(cielo1.rgb, vec3(0.76), 0.24);
        vec3 nB = mix(cinta1.rgb, vec3(0.84), 0.42);
        float dens = (cli == 1) ? 0.52 : (cli == 2) ? 0.58 : 0.85;
        col = mix(col, col * 0.92 + nA * 0.12, (cli == 3 ? 0.28 : 0.14));
        col += neblinaClima(uvBase, asp, T, nA, nB, dens * fuerza);
    }
    if (cli == 3) {
        // tormenta: un pulso de luz lento dentro de la bruma, sin rayos dibujados
        float pulso = pow(0.5 + 0.5 * sin(T * 0.45 + sin(T * 0.21) * 2.2), 20.0);
        float zonaBruma = smoothstep(0.70, 0.05, uv.y) * (0.35 + 0.65 * fbm(vec2(uv.x * 2.2 - T * 0.035, uv.y * 2.8)));
        col += mix(luna.rgb, o3.rgb, 0.35) * pulso * zonaBruma * 0.40 * fuerza;
    }

    if (cli >= 1) {
        float l = dot(col, vec3(0.299, 0.587, 0.114));
        col = mix(col, vec3(l) * 0.95, gris * 0.42);
    }

    float v = length((uv - 0.5) * vec2(1.0, 0.85));
    col *= mix(1.0, 0.80, smoothstep(0.35, 0.85, v));
    col += (hash(uv * tam) - 0.5) / 255.0 * 2.0;

    fragColor = vec4(clamp(col, 0.0, 1.0), 1.0) * qt_Opacity;
}
