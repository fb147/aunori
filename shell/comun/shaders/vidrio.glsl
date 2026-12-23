layout(std140, binding = 0) uniform buf {   // lo mismo en los dos: compilar.sh lo pone en «//INCLUIR»
    mat4 qt_Matrix;
    float qt_Opacity;
    float radio;
    float densidad;     // píxeles por punto
    float arriba;       // 1, o −1 con Vulkan
    vec2 caja;          // lo que se dibuja: el vidrio y el aire de su sombra
    vec2 tam;           // el vidrio
    vec4 zona;          // su ventana en la pantalla, de 0 a 1: dónde empieza y cuánto ocupa
    vec4 relleno;
    vec4 velo;
    vec4 tinteA;
    vec4 tinteB;
    vec4 tinteC;
    vec4 luz;
    vec4 borde;
    vec4 fuerza;        // la del contorno arriba, al 30 %, al 70 % y abajo
    vec4 filo;
    vec4 sombra;        // color, y su fuerza sin multiplicar
    float refraccion;
    float alcance;
    float caida;
};
