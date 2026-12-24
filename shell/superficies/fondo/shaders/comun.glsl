// Ruido de valor y fbm (compartido; compilar.sh lo antepone a cada shader)
// El azar de una celda lo piden también sus vecinas, y tiene que salirles idéntico: lo que se le suma va en octavos, que son
// exactos en coma flotante. Con décimas, cada vecina redondeaba distinto y las luces de su borde se veían partidas.
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ruido(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p) {
    float v = 0.0, a = 0.5;
    mat2 r = mat2(0.8, 0.6, -0.6, 0.8);
    for (int i = 0; i < 6; i++) { v += a * ruido(p); p = r * p * 2.02 + vec2(1.7, 9.2); a *= 0.5; }
    return v;
}
