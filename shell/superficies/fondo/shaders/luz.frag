// SPDX-License-Identifier: GPL-3.0-or-later
// El fondo de luz de Aunori: nada figurativo, nunca formas geométricas exactas.
// Todo gira en torno a la luz sedosa, las curvas orgánicas, el color hondo y los brillos vivos:
//   0 = Seda  (original de Aunori: láminas de luz, cintas trenzadas y polvo de brillos)
//   1 = Velo  (velos verticales de seda translúcida con pliegues finos y brillos que ascienden)
//   2 = Flujo (cintas de seda en corriente diagonal con estelas líquidas y brillos a favor del flujo)
//   3 = Bruma (nebulosa aterciopelada de luz, hilos de seda finísimos y constelación de brillos)
// Transición en tiempo real entre estilos: ola orgánica de luz y brillos que disuelve el estilo
// anterior mientras dibuja el nuevo sobre el lienzo (estiloAnt -> estilo según trans 0..1).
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
    float gris;         // nubes: matiza la saturación del cielo
    float semilla;
    float fuerza;       // intensidad según nivel de efectos
    float estilo;       // 0 seda · 1 velo · 2 flujo · 3 bruma
    float climaTipo;    // -1 sin · 0 soleado · 1 nublado · 2 lluvioso · 3 tormenta
    float estiloAnt;    // estilo anterior durante una transición en vivo
    float trans;        // 0..1 progreso de la transición orgánica dibujada
    float sereno;       // 1 atmósfera serena (cielo limpio + partículas pastel)
    float manana;       // 0..1 solo por las mañanas (5:30–10:30) para neblina/nubes matutinas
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

// Cinta de seda original de Aunori: banda que se tuerce suavemente con cara iluminada,
// filo luminoso donde gira de canto e hilos finos en su trama.
vec3 cinta(vec2 p, float asp, float base, float amp, float k, float fase, float ancho, float giro, vec3 ca, vec3 cb, float fu) {
    float x = p.x / asp;
    float respira = 0.80 + 0.20 * sin(t * 0.045 + fase);
    float mece = 0.012 * sin(t * 0.035 + fase * 2.0);
    float centro = base + mece + amp * respira * (sin(k * x - t * 0.055 + fase) + 0.4 * sin(k * 2.1 * x - t * 0.083 + fase * 1.2 + 1.3));
    float tw = giro * x * 6.2832 + fase * 0.7;
    float abre = abs(cos(tw));
    float punta = smoothstep(0.0, 0.35, x) * smoothstep(1.12, 0.62, x);
    float w = ancho * (0.08 + 0.92 * abre) * punta;
    float d = (p.y - centro) / max(w, 0.0005);
    float dentro = smoothstep(1.0, 0.76, abs(d)) * smoothstep(0.0, 0.25, punta);
    float cara = 0.35 + 0.65 * abre;
    float sombreado = 0.55 + 0.45 * (1.0 - d * d) * cara;
    float canto = pow(1.0 - abre, 6.0) * 1.4 * punta;
    float hilos = 0.5 + 0.5 * cos(d * 22.0 + x * 3.0);
    vec3 c = mix(ca, cb, smoothstep(0.0, 1.0, x + 0.15 * sin(tw)));
    float a = dentro * (sombreado * (0.94 + 0.06 * hilos) + canto) * (0.30 + 0.70 * abre + canto);
    float halo = exp(-pow((p.y - centro) / (ancho * 2.8), 2.0)) * 0.10 * smoothstep(0.0, 0.4, x) * smoothstep(1.1, 0.6, x);
    return c * (a * 0.55 + halo) * fu;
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
        vec2 o = vec2(hash(c + 3.1 + semilla_), hash(c + 7.7 + semilla_));
        o += 0.18 * vec2(sin(t * 0.21 + h * 40.0), cos(t * 0.17 + h * 23.0));
        vec2 d = (vec2(dx, dy) + o - f) / escala;
        float r = radio * (0.5 + h);
        float e = exp(-dot(d, d) / (r * r));
        float vida = sin(t * (0.10 + 0.25 * h) + h * 60.0);
        vida = smoothstep(0.0, 1.0, vida) * vida;
        acum += mix(ca, cb, hash(c + 11.0)) * e * max(vida, 0.0);
    }
    float banda = mix(1.0, exp(-pow((uv.y - 0.68) / 0.20, 2.0)), zona);
    return acum * banda * fuerza_;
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
        outC += cinta(pr, asp, 0.42, 0.080, 3.8, T * 0.016 + semilla, 0.054, 0.46, cinta1.rgb, o3.rgb, fuerza * (0.68 + 0.28 * dia));
        outC += cinta(pr, asp, 0.56, 0.068, 4.4, -T * 0.014 + 2.4 + semilla, 0.038, 0.68, cinta2.rgb, cinta1.rgb, fuerza * (0.55 + 0.22 * dia));
        outC += cinta(pr, asp, 0.67, 0.050, 5.2, T * 0.011 + 4.1 + semilla, 0.022, 0.85, o3.rgb, sol_.rgb, fuerza * (0.38 + 0.18 * dia));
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
        outC += lamina(p, asp, 0.70, 0.050, 3.0, semilla, mix(cinta2.rgb, o3.rgb, 0.5), fuerza * (0.7 + 0.3 * dia));
        outC += lamina(p, asp, 0.76, 0.035, 4.2, semilla + 2.5, mix(cinta1.rgb, o2.rgb, 0.4), fuerza * (0.5 + 0.2 * dia));
        outC += cinta(p, asp, 0.64, 0.085, 4.6, T * 0.018 + semilla, 0.055, 0.55, cinta1.rgb, cinta2.rgb, fuerza * (0.75 + 0.35 * dia));
        outC += cinta(p, asp, 0.72, 0.060, 3.4, -T * 0.013 + 2.0 + semilla, 0.032, 0.8, cinta2.rgb, o3.rgb, fuerza * (0.45 + 0.25 * dia));
        outC += brillos(uv, asp, 34.0, vec2(0.10, -0.03), 0.0022, fuerza * 1.10, 0.92, bc1, bc2, 1.0);
        outC += brillos(uv, asp, 18.0, vec2(0.05, -0.015), 0.0030, fuerza * 0.55, 0.80, bc2, bc1, 9.0);
        outC += brillos(uv, asp, 6.0, vec2(0.012, -0.005), 0.0200, fuerza * 0.10, 0.20, o2.rgb, o3.rgb, 21.0);
    }
    return outC;
}

// Prototipo Atardecer (estilo Slime Rancher 2): nubes pintadas, grandes, redondas y mullidas (cero grano)
float nubeRedonda(vec2 q) {
    vec2 w = vec2(ruido(q * 0.75 + vec2(1.3, 4.1)), ruido(q * 0.75 + vec2(5.2, 2.3)));
    vec2 p = q + (w - 0.5) * 1.15;
    float base = ruido(p) * 0.72 + ruido(p * 1.85 + vec2(3.1, 1.7)) * 0.28;
    return smoothstep(0.49, 0.56, base);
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
        vec2 o = vec2(hash(c + 2.7 + sem), hash(c + 6.9 + sem));
        o += 0.14 * vec2(sin(T * 0.18 + h * 35.0), cos(T * 0.15 + h * 21.0));
        vec2 d = (vec2(dx, dy) + o - f) / escala;
        float dist = length(d);
        float r = tam * (0.55 + 0.95 * fract(h * 13.7));
        float nucleo = exp(-pow(dist / r, 2.0));
        float halo = exp(-pow(dist / (r * 2.8), 2.0)) * 0.36;
        float resp = 0.58 + 0.42 * sin(T * (0.28 + 0.55 * h) + h * 50.0);
        float selector = hash(c + 15.3 + sem);
        vec3 colP = (selector < 0.42) ? cA : (selector < 0.74) ? cB : cC;
        acum += colP * (nucleo * 0.92 + halo) * resp;
    }
    return acum * fuerza_;
}

// Estela luminosa muy suave cruzando el cielo de vez en cuando (como estrella fugaz pastel)
vec3 estelaCielo(vec2 uv, float asp, float T, vec3 cA, vec3 cB, float fu) {
    float periodo = 22.0;
    float ciclo = floor(T / periodo);
    float fase = fract(T / periodo);
    if (fase > 0.16) return vec3(0.0);
    float u = fase / 0.16;
    float y0 = 0.10 + 0.22 * hash(vec2(ciclo, 3.1));
    vec2 ini = vec2(0.05 * asp, y0);
    vec2 fin = vec2(0.75 * asp, y0 + 0.08 + 0.06 * hash(vec2(ciclo, 7.4)));
    vec2 dir = normalize(fin - ini);
    vec2 cabeza = mix(ini, fin, smoothstep(0.0, 1.0, u));
    vec2 p = vec2(uv.x * asp, uv.y);
    float proj = dot(p - cabeza, -dir);
    float perp = length((p - cabeza) + dir * clamp(proj, 0.0, 0.32));
    float cola = smoothstep(0.32, 0.0, proj) * smoothstep(-0.004, 0.008, proj);
    float grosor = mix(2.8e-3, 7.0e-4, clamp(proj / 0.32, 0.0, 1.0));
    float trazo = exp(-pow(perp / grosor, 2.0)) * cola;
    float aura = exp(-pow(perp / (grosor * 4.2), 2.0)) * cola * 0.35;
    float env = smoothstep(0.0, 0.20, u) * smoothstep(1.0, 0.55, u);
    return mix(cA, cB, clamp(proj / 0.32, 0.0, 1.0)) * (trazo + aura) * env * fu;
}

// Clima: nubes sedosas y neblina volumétrica orgánica
vec3 neblinaClima(vec2 uv, float asp, float T, vec3 cA, vec3 cB, float dens) {
    vec2 q = vec2(uv.x * asp * 1.25 - T * 0.020, uv.y * 2.1);
    vec2 warp = vec2(fbm(q + vec2(1.4, 2.8)), fbm(q + vec2(5.7, 1.2) - T * 0.012));
    float n1 = smoothstep(0.38, 0.78, fbm(q + warp * 0.85));
    float n2 = smoothstep(0.44, 0.82, fbm(q * 1.8 - vec2(T * 0.028, -0.8) + warp * 0.45));
    float cielo = smoothstep(0.92, 0.05, uv.y);
    vec3 c = mix(cA, cB, n2);
    return c * (n1 * 0.30 + n2 * 0.20) * cielo * dens;
}

// Clima: una capa de gotas de agua orgánicas escurriendo por el cristal con su rastro húmedo
// Devuelve vec4(refraccionX, refraccionY, brilloEspecular, rastroLimpio)
vec4 capaGotas(vec2 uv, float asp, float T, vec2 rejilla, float vel, float sem) {
    vec2 st = vec2(uv.x * asp, uv.y) * rejilla;
    float colId = floor(st.x);
    float despl = hash(vec2(colId, sem)) * 5.3;
    float tCol = T * vel * (0.75 + 0.50 * hash(vec2(colId, sem + 2.7))) + despl * 4.0;
    st.y -= tCol * 0.14;
    vec2 id = floor(st);
    vec2 gv = fract(st) - 0.5;
    float h = hash(id + sem);
    if (h < 0.34) return vec4(0.0);

    // avance orgánico con pequeñas pausas y resbalones por gravedad hacia abajo (+y)
    float ciclo = fract(tCol * 0.22 + h * 7.1);
    float resbala = ciclo + 0.065 * sin(ciclo * 12.56637);
    float y = mix(-0.40, 0.40, clamp(resbala, 0.0, 1.0));

    // zigzag suave natural al escurrir (nunca una línea recta rígida)
    float xBase = (hash(id + sem + 3.7) - 0.5) * 0.56;
    float wiggle = 0.34 * sin(uv.y * 12.0 + h * 23.0) * sin(uv.y * 4.5 + h * 9.0);
    float x = clamp(xBase + (0.44 - abs(xBase)) * wiggle, -0.39, 0.39);

    float escalaX = rejilla.y / rejilla.x;
    vec2 rel = gv - vec2(x, y);
    rel.x *= escalaX * 1.18;

    // forma de lágrima orgánica (más pesada y redonda abajo, más fina arriba)
    float afinado = 1.0 - 0.32 * clamp(-rel.y * 6.5, -0.35, 0.72);
    vec2 forma = vec2(rel.x / afinado, rel.y * 0.74);
    float dGota = length(forma);
    float rGota = 0.072 * (0.72 + 0.58 * hash(id + sem + 6.1));
    // se desvanece suavemente al nacer arriba y al salir abajo de la celda
    float vida = smoothstep(0.0, 0.12, ciclo) * smoothstep(1.0, 0.84, ciclo);
    float mGota = smoothstep(rGota, rGota * 0.30, dGota) * vida;

    // estela húmeda que limpia la condensación detrás de la gota (arriba: gv.y < y)
    float dxTrail = abs(gv.x - x) * escalaX * 1.18;
    float detras = smoothstep(y + 0.02, y - 0.05, gv.y) * smoothstep(-0.48, min(y, -0.10) + 0.35, gv.y);
    float rastro = smoothstep(rGota * 0.54, rGota * 0.10, dxTrail) * detras * vida;

    // micro-gotitas residuales colgadas a lo largo del caminito húmedo
    float subY = fract(gv.y * 7.5 + h * 5.0) - 0.5;
    vec2 relMicro = vec2((gv.x - x) * escalaX * 1.18, subY * 0.13);
    float dMicro = length(relMicro);
    float cercaGota = clamp((gv.y + 0.48) / max(y + 0.48, 0.08), 0.0, 1.0);
    float rMicro = rGota * 0.38 * (0.30 + 0.70 * cercaGota);
    float mMicro = smoothstep(rMicro, rMicro * 0.24, dMicro) * detras * vida;

    // refracción óptica (dobla la luz de seda detrás de cada gota)
    vec2 refr = -forma * mGota * 0.56 - relMicro * mMicro * 0.24;

    // brillo especular 3D: puntito luminoso arriba-izq + cáustica suave en la panza inferior de la gota
    float destelloSup = exp(-pow(length(forma - vec2(-rGota * 0.24, -rGota * 0.28)) / (rGota * 0.26), 2.0)) * mGota;
    float causticaInf = smoothstep(-0.02, rGota * 0.74, forma.y) * smoothstep(rGota, rGota * 0.42, dGota) * mGota;
    float borde = smoothstep(rGota * 0.54, rGota * 0.92, dGota) * mGota * 0.42;
    float brilloMicro = (exp(-pow(length(relMicro - vec2(-rMicro * 0.2, -rMicro * 0.2)) / (rMicro * 0.35), 2.0)) * 0.70
                        + smoothstep(0.0, rMicro * 0.7, relMicro.y) * 0.35) * mMicro;
    float brillo = destelloSup * 0.90 + causticaInf * 0.58 + borde * 0.32 + brilloMicro * 0.45 + rastro * 0.025;

    return vec4(refr, brillo, max(rastro, max(mGota, mMicro)));
}

// Micro-gotitas quietas de condensación sobre el cristal (se borran donde resbaló una gota grande)
vec3 gotasCondensacion(vec2 uv, float asp, float T, float sem) {
    vec2 q = vec2(uv.x * asp, uv.y) * vec2(22.0, 22.0);
    vec2 id = floor(q);
    vec2 f = fract(q) - 0.5;
    float h = hash(id + sem);
    if (h < 0.68) return vec3(0.0);
    vec2 o = vec2(hash(id + sem + 2.1), hash(id + sem + 8.3)) - 0.5;
    vec2 rel = f - o * 0.55;
    float r = 0.07 + 0.09 * hash(id + sem + 4.9);
    float d = length(vec2(rel.x, rel.y * 0.86));
    float m = smoothstep(r, r * 0.30, d);
    float brillo = (exp(-pow(length(rel - vec2(-r * 0.25, -r * 0.25)) / (r * 0.32), 2.0)) * 0.65
                   + smoothstep(0.0, r * 0.7, rel.y) * 0.35) * m;
    return vec3(-rel * m * 0.08, brillo);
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

    // En modo lluvioso / tormenta: gotas de agua escurriendo sobre el cristal con refracción real
    vec2 refrGota = vec2(0.0);
    float brilloGota = 0.0;
    float rastroLimpio = 0.0;
    if (cli >= 2) {
        float vel = (cli == 3) ? 0.95 : 0.55;
        vec4 g1 = capaGotas(uvBase, asp, T, vec2(6.5, 2.3), vel, 1.3);
        vec4 g2 = capaGotas(uvBase + vec2(0.17, 0.31), asp, T, vec2(11.5, 4.1), vel * 0.72, 7.9);
        vec3 gc = gotasCondensacion(uvBase, asp, T, 19.4);
        rastroLimpio = clamp(max(g1.w, g2.w), 0.0, 1.0);
        float condVis = 1.0 - smoothstep(0.05, 0.55, rastroLimpio);
        refrGota = (g1.xy + g2.xy * 0.75 + gc.xy * condVis) * fuerza;
        brilloGota = (g1.z + g2.z * 0.72 + gc.z * 0.48 * condVis) * fuerza;
    }

    vec2 uv = clamp(uvBase + refrGota, vec2(0.0), vec2(1.0));
    vec2 p = vec2(uv.x * asp, uv.y);

    // cielo en degradado hondo con atmósfera serena (válida para los 4 temas)
    vec3 col = mix(cielo0.rgb, cielo1.rgb, smoothstep(0.0, 0.6, uv.y));
    col = mix(col, cielo2.rgb, smoothstep(0.55, 1.0, uv.y));
    if (sereno > 0.5) {
        vec3 topDia = mix(cielo0.rgb * 1.18, o4.rgb * 0.34, 0.26);
        vec3 midDia = mix(cielo1.rgb * 1.15, mix(o4.rgb, o1.rgb, 0.35) * 0.42, 0.46);
        vec3 botDia = mix(cielo2.rgb * 1.10, mix(o1.rgb, o2.rgb, 0.35) * 0.52, 0.44 + 0.38 * crep);
        vec3 cieloDia = mix(topDia, midDia, smoothstep(0.04, 0.58, uv.y));
        cieloDia = mix(cieloDia, botDia, smoothstep(0.56, 1.0, uv.y));

        vec3 topNoc = mix(cielo0.rgb * 0.90, vec3(0.055, 0.115, 0.255), 0.36);
        vec3 midNoc = mix(cielo1.rgb * 1.05, mix(vec3(0.085, 0.185, 0.365), o3.rgb * 0.36, 0.35), 0.48);
        vec3 botNoc = mix(cielo2.rgb * 1.05, mix(o1.rgb, calido.rgb, 0.35) * 0.34, 0.28 + 0.35 * crep);
        vec3 cieloNoc = mix(topNoc, midNoc, smoothstep(0.04, 0.66, uv.y));
        cieloNoc = mix(cieloNoc, botNoc, smoothstep(0.64, 1.0, uv.y));

        col = mix(col, mix(cieloDia, cieloNoc, noche * 0.80), 0.90);
    } else {
        col *= mix(1.0, 0.78, noche);
    }

    // orbes de luz difusa que derivan muy despacio
    vec2 a1 = vec2(asp * (0.18 + 0.07 * sin(T * 0.021)), 0.28 + 0.08 * cos(T * 0.017));
    vec2 a2 = vec2(asp * (0.80 + 0.06 * cos(T * 0.015 + 1.0)), 0.22 + 0.07 * sin(T * 0.019 + 2.0));
    vec2 a3 = vec2(asp * (0.62 + 0.09 * sin(T * 0.012 + 4.0)), 0.80 + 0.06 * cos(T * 0.014));
    vec2 a4 = vec2(asp * (0.30 + 0.08 * cos(T * 0.010 + 3.0)), 0.88 + 0.05 * sin(T * 0.016 + 1.0));
    float poNuevo = (est == 1) ? 0.72 : (est == 3) ? 0.76 : 1.0;
    float poViejo = (estAnt == 1) ? 0.72 : (estAnt == 3) ? 0.76 : 1.0;
    float pesoOrbes = mix(poViejo, poNuevo, clamp(trans, 0.0, 1.0)) * (sereno > 0.5 ? 0.76 : 1.0);
    col += o1.rgb * (gauss(p, a1, 0.30) * 0.34 + gauss(p, a1, 0.70) * 0.10) * fo * pesoOrbes;
    col += o2.rgb * (gauss(p, a2, 0.24) * 0.22 + gauss(p, a2, 0.60) * 0.07) * fo * pesoOrbes;
    col += o3.rgb * (gauss(p, a3, 0.32) * 0.28 + gauss(p, a3, 0.75) * 0.09) * fo * pesoOrbes;
    col += o4.rgb * (gauss(p, a4, 0.26) * 0.24 + gauss(p, a4, 0.60) * 0.07) * fo * pesoOrbes;

    // el sol o la luna: halo amplio y disco suave
    float velado = (cli == -1) ? 0.0 : (cli == 1) ? 0.52 : (cli >= 2) ? 0.76 : 0.0;
    float soleadoExtra = (cli == 0) ? 0.10 : 0.0;
    vec2 s = vec2(solX * asp, solY);
    float halo = (gauss(p, s, 0.30) * 0.6 + gauss(p, s, 0.09) * 0.4) * (0.22 + 0.18 * crep + soleadoExtra) * (1.0 - velado * 0.62);
    vec3 cs = mix(sol_.rgb, calido.rgb, crep * 0.7);
    vec3 astro = mix(cs, luna.rgb, noche);
    col += astro * halo * mix(1.0, 0.35, noche);
    float r = mix(0.052, 0.036, noche);
    float disco = smoothstep(r, r * 0.52, length(p - s));
    float corona = exp(-pow(max(length(p - s) - r * 0.6, 0.0) / (r * 0.9), 2.0));
    col = mix(col, astro, disco * (1.0 - velado * 0.70) * 0.90);
    col += astro * corona * (0.16 + soleadoExtra * 0.30) * (1.0 - velado * 0.60);

    // atardecer y amanecer
    col += calido.rgb * crep * (sereno > 0.5 ? 0.13 : 0.22) * smoothstep(0.35, 1.0, uv.y) * (0.6 + 0.4 * gauss(p, vec2(s.x, 1.0), 0.9));

    if (sereno > 0.5) {
        // Nubes pintadas / neblina suave SOLO por las mañanas o cuando el clima lo pide (nublado/lluvia/tormenta)
        float visNube = max(manana * 0.65, (cli == 1) ? 0.92 : ((cli >= 2) ? 0.68 : 0.0));
        if (visNube > 0.01) {
            float nLejos = nubeRedonda(vec2(uv.x * asp * 1.35 - T * 0.012, uv.y * 1.75 + 0.3));
            float nCerca = nubeRedonda(vec2(uv.x * asp * 2.05 - T * 0.020 + 3.7, uv.y * 2.35 + 1.1));
            float zonaNube = smoothstep(0.0, 0.14, uv.y) * smoothstep(0.98, 0.38, uv.y);
            vec3 nubeDiaA = mix(o4.rgb, o1.rgb, 0.45) * 0.72;
            vec3 nubeDiaB = mix(cinta1.rgb, o1.rgb, 0.48) * 0.80;
            vec3 nubeNocA = mix(o3.rgb, vec3(0.24, 0.48, 0.78), 0.45) * 0.72;
            vec3 nubeNocB = mix(o3.rgb, cinta1.rgb, 0.35) * 0.82;
            vec3 colNubeA = mix(nubeDiaA, nubeNocA, noche * 0.75);
            vec3 colNubeB = mix(nubeDiaB, nubeNocB, noche * 0.75);
            col = mix(col, mix(col, colNubeA, 0.52), nLejos * zonaNube * 0.62 * visNube * fuerza);
            col = mix(col, mix(col, colNubeB, 0.40), nCerca * zonaNube * 0.45 * visNube * fuerza);
        }
        // Constelación de partículas pastel redondas de distintos tamaños en armonía con el tema
        vec3 cContraste = mix(o3.rgb, vec3(0.42, 0.94, 1.0), 0.42);
        vec3 cPerla = mix(sol_.rgb, vec3(1.0), 0.50);
        vec3 cTema = mix(o1.rgb, cinta1.rgb, 0.45);
        col += particulasPastel(uv, asp, T, 7.8, 0.0062, fuerza * 0.74, cContraste, cPerla, cTema, 12.4);
        col += particulasPastel(uv, asp, T, 14.5, 0.0036, fuerza * 0.60, cPerla, cContraste, cinta1.rgb, 29.8);
        col += particulasPastel(uv, asp, T, 24.0, 0.0020, fuerza * 0.33, cContraste, cPerla, cTema, 47.2);
        col += estelaCielo(uv, asp, T, cPerla, o1.rgb, fuerza * 0.75);
    }

    vec3 bc1 = mix(cinta1.rgb, vec3(1.0), 0.45);
    vec3 bc2 = mix(o3.rgb, vec3(1.0), 0.35);

    // ═══════════════════ ESTILO ACTUAL O TRANSICIÓN ORGÁNICA DIBUJADA EN VIVO ═══════════════════
    if (trans >= 0.999 || est == estAnt) {
        col += capaEstilo(est, uv, p, asp, T, dia, fo, bc1, bc2);
    } else {
        float tr = smoothstep(0.0, 1.0, clamp(trans, 0.0, 1.0));
        // ola sedosa orgánica que recorre la pantalla dibujando el nuevo estilo mientras disuelve el anterior
        float onda = (fbm(vec2(uv.x * 2.2 - T * 0.06, uv.y * 2.2 + semilla)) - 0.5) * 0.26;
        float frente = uv.x * 0.70 + (1.0 - uv.y) * 0.30 + onda;
        float pos = mix(-0.34, 1.34, tr);
        float wNuevo = smoothstep(pos + 0.24, pos - 0.22, frente);
        float wViejo = smoothstep(pos - 0.22, pos + 0.26, frente);
        // leve deriva al dibujarse/deshacerse para sentir movimiento vivo de pincel de luz
        vec2 uvViejo = uv + vec2(0.025 * tr, -0.018 * tr) * (1.0 - wViejo);
        vec2 pViejo = vec2(uvViejo.x * asp, uvViejo.y);
        vec2 uvNuevo = uv + vec2(-0.022 * (1.0 - tr), 0.015 * (1.0 - tr)) * (1.0 - wNuevo);
        vec2 pNuevo = vec2(uvNuevo.x * asp, uvNuevo.y);
        vec3 cViejo = capaEstilo(estAnt, uvViejo, pViejo, asp, T, dia, fo, bc1, bc2);
        vec3 cNuevo = capaEstilo(est, uvNuevo, pNuevo, asp, T, dia, fo, bc1, bc2);
        col += cViejo * wViejo + cNuevo * wNuevo;
        // estela luminosa de seda y lluvia de brillos en el frente que dibuja el nuevo fondo
        float pulso = sin(tr * 3.14159265);
        float estela = exp(-pow((frente - pos) / 0.13, 2.0)) * pulso;
        col += mix(cinta1.rgb, sol_.rgb, 0.45) * estela * 0.24 * fuerza;
        col += brillos(uv, asp, 26.0, vec2(0.14, -0.06), 0.0032, fuerza * estela * 1.40, 0.0, sol_.rgb, bc1, 79.0);
    }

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
            col += luna.rgb * e * tit * noche * visEst * smoothstep(0.88, 0.12, uv.y) * 0.85;
        }
    }

    // ═══════════════════ REACTIVIDAD DE CLIMA (100% luz y bruma orgánica) ═══════════════════
    if (cli == 0) {
        col += mix(sol_.rgb, calido.rgb, 0.35) * gauss(p, s, 0.65) * 0.08 * dia * fuerza;
        col += brillos(uv, asp, 28.0, vec2(0.03, -0.012), 0.0022, fuerza * 0.38 * dia, 0.0, sol_.rgb, bc1, 41.0);
    }
    if (cli >= 1) {
        vec3 nA = mix(cielo1.rgb, vec3(0.76), 0.24);
        vec3 nB = mix(cinta1.rgb, vec3(0.84), 0.42);
        // En lluvia, el vaho del cristal se aclara donde las gotas acaban de escurrir
        float vaho = (cli >= 2) ? (1.0 - rastroLimpio * 0.72) : 1.0;
        float dens = ((cli == 1) ? 0.52 : (cli == 2) ? 0.58 : 0.85) * vaho;
        col = mix(col, col * 0.92 + nA * 0.12, ((cli == 3 ? 0.28 : 0.14) * vaho));
        col += neblinaClima(uvBase, asp, T, nA, nB, dens * fuerza);
    }
    if (cli >= 2) {
        // Realce óptico de las gotas escurriendo: luz atrapada del tema y brillo cristalino suave
        vec3 luzGota = mix(mix(cinta1.rgb, luna.rgb, 0.55), vec3(1.0), 0.28);
        col += luzGota * brilloGota * 0.58;
        // leve contraste húmedo en el rastro recién limpiado por cada gota
        col = mix(col, col * 1.12, rastroLimpio * 0.24);
    }
    if (cli == 3) {
        float pulso = pow(0.5 + 0.5 * sin(T * 0.45 + sin(T * 0.21) * 2.2), 20.0);
        float zonaNube = smoothstep(0.70, 0.05, uv.y) * (0.35 + 0.65 * fbm(vec2(uv.x * 2.2 - T * 0.035, uv.y * 2.8)));
        col += mix(luna.rgb, o3.rgb, 0.35) * pulso * zonaNube * 0.40 * fuerza;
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
