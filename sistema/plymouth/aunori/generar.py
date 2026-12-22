#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""El tema de arranque de Aunori (04 §6.1): de una configuración a todo lo que lee Plymouth.

  python3 generar.py <carpeta> --config config.json   lo que usan el módulo «arranque» y aunori-raiz
  python3 generar.py <carpeta> [paisaje]              una sola paleta, para verlo o probarlo

Escribe en <carpeta>:

  aunori.plymouth, aunori.script   el tema; el bloque de datos del guion se rellena aquí
  p/<paleta>/…png                  las imágenes de cada paleta, a cada escala de ESCALAS
  momento                          qué paleta toca a cada hora: lo lee arranque-momento al encender y al
                                   apagar, así el color es el de esa hora sin rehacer el initramfs
  config.json                      la configuración, para cambiar solo una parte la próxima vez

config.json:

  {"idioma": "es", "teclado": "latam",
   "paletas": {"mar": {"fondo": "#091824", … las 11 CLAVES}, …},
   "inicio": 4, "base": 20809, "filas": [["mar", … 24 horas], …]}

«filas» es la tabla del ritmo: cada fila es un día (24 horas) y se repiten en orden desde el día «base»
(días desde 1970 en hora local; el día empieza a la hora «inicio»). aunori-raiz corre la copia de root de
este archivo (/usr/lib/aunori/plymouth) con lo que manda la sesión: aquí se valida todo.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = Path(__file__).resolve().parents[3] if len(Path(__file__).resolve().parents) > 3 else AQUI

CLAVES = ("fondo", "encabezado", "acento", "acento2", "enlace", "texto_fuerte", "texto_secundario",
          "vidrio", "error", "borde_vidrio", "brillo_fin")
# el alto de la pantalla entre 1080, en centésimas: cada pantalla usa la más cercana (aunori.script)
ESCALAS = (75, 100, 125, 150, 200, 300)
MAX_PALETAS, MAX_FILAS = 6, 12
RE_NOMBRE = re.compile(r"[a-z]{1,16}")
RE_COLOR = re.compile(r"#[0-9a-f]{6}")

TEXTOS = {
    "es": {"clave": "Contraseña del disco", "pin": "PIN de la llave", "error": "Contraseña incorrecta",
           "comprobando": "Desbloqueando…", "mayus": "Bloq Mayús está activado", "teclado": "Teclado: ",
           "ayuda": "Se cambia en Ajustes › Teclado › Al desbloquear el disco",
           "reiniciando": "Reiniciando", "apagando": "Apagando", "actualizando": "Actualizando: no apagues el equipo",
           "bateria": "Batería casi vacía: conecta el cargador\no el equipo se apagará en 10 segundos",
           "cargador": "Cargador conectado",
           "guardando": "Guardando los cambios del arranque: no apagues el equipo"},
    "en": {"clave": "Disk password", "pin": "Security key PIN", "error": "Incorrect password",
           "comprobando": "Unlocking…", "mayus": "Caps Lock is on", "teclado": "Keyboard: ",
           "ayuda": "Change in Settings › Keyboard › Disk unlock keyboard",
           "reiniciando": "Restarting", "apagando": "Shutting down", "actualizando": "Updating: keep the computer on",
           "bateria": "Battery almost empty: plug in the charger\nor the computer will turn off in 10 seconds",
           "cargador": "Charger connected",
           "guardando": "Saving the boot changes: keep the computer on"},
    "pt": {"clave": "Senha do disco", "pin": "PIN da chave", "error": "Senha incorreta",
           "comprobando": "Desbloqueando…", "mayus": "Caps Lock está ativado", "teclado": "Teclado: ",
           "ayuda": "Altere em Configurações › Teclado › Ao desbloquear o disco",
           "reiniciando": "Reiniciando", "apagando": "Desligando", "actualizando": "Atualizando: não desligue o computador",
           "bateria": "Bateria quase vazia: conecte o carregador\nou o computador será desligado em 10 segundos",
           "cargador": "Carregador conectado",
           "guardando": "Salvando as mudanças da inicialização: não desligue o computador"},
    "it": {"clave": "Password del disco", "pin": "PIN della chiave", "error": "Password errata",
           "comprobando": "Sblocco in corso…", "mayus": "Bloc Maiusc è attivo", "teclado": "Tastiera: ",
           "ayuda": "Modifica in Impostazioni › Tastiera › Allo sblocco del disco",
           "reiniciando": "Riavvio in corso", "apagando": "Spegnimento", "actualizando": "Aggiornamento: non spegnere il computer",
           "bateria": "Batteria quasi scarica: collega il caricatore\no il computer si spegnerà tra 10 secondi",
           "cargador": "Caricatore collegato",
           "guardando": "Salvataggio delle modifiche all’avvio: non spegnere il computer"},
    "ru": {"clave": "Пароль диска", "pin": "PIN-код ключа", "error": "Неверный пароль",
           "comprobando": "Разблокировка…", "mayus": "Включён Caps Lock", "teclado": "Раскладка: ",
           "ayuda": "Изменить: Настройки › Клавиатура › При разблокировке диска",
           "reiniciando": "Перезагрузка", "apagando": "Выключение", "actualizando": "Обновление: не выключайте компьютер",
           "bateria": "Батарея почти разряжена: подключите зарядное\nустройство, иначе компьютер выключится через 10 секунд",
           "cargador": "Зарядное устройство подключено",
           "guardando": "Сохраняются изменения загрузки: не выключайте компьютер"},
}
# Las distribuciones de Ajustes › Teclado (motor/aunori/bloqueo.py, XKB), con su nombre en cada idioma
TECLADOS = {
    "latam": ("Español (Latinoamérica)", "Spanish (Latin America)", "Espanhol (América Latina)", "Spagnolo (America Latina)", "Испанский (Латинская Америка)"),
    "es": ("Español (España)", "Spanish (Spain)", "Espanhol (Espanha)", "Spagnolo (Spagna)", "Испанский (Испания)"),
    "us": ("Inglés (EE. UU.)", "English (US)", "Inglês (EUA)", "Inglese (Stati Uniti)", "Английский (США)"),
    "gb": ("Inglés (Reino Unido)", "English (UK)", "Inglês (Reino Unido)", "Inglese (Regno Unito)", "Английский (Великобритания)"),
    "br": ("Portugués (Brasil)", "Portuguese (Brazil)", "Português (Brasil)", "Portoghese (Brasile)", "Португальский (Бразилия)"),
    "pt": ("Portugués", "Portuguese", "Português", "Portoghese", "Португальский"),
    "fr": ("Francés", "French", "Francês", "Francese", "Французский"),
    "de": ("Alemán", "German", "Alemão", "Tedesco", "Немецкий"),
    "it": ("Italiano", "Italian", "Italiano", "Italiano", "Итальянский"),
    "ru": ("Ruso", "Russian", "Russo", "Russo", "Русский"),
}
IDIOMAS = tuple(TEXTOS)


# ── Configuración ──────────────────────────────────────────────────────────────────────

def validar(c: object) -> dict:
    """La configuración con solo lo conocido, o ValueError. No confía en quien la mandó."""
    if not isinstance(c, dict):
        raise ValueError("la configuración no es un objeto JSON")
    idioma = c.get("idioma", "es")
    if idioma not in IDIOMAS:
        raise ValueError("idioma desconocido")
    teclado = c.get("teclado", "us")
    if not isinstance(teclado, str) or not re.fullmatch(r"[a-z]{2,10}", teclado):
        raise ValueError("distribución de teclado no válida")
    pal = c.get("paletas")
    if not isinstance(pal, dict) or not 1 <= len(pal) <= MAX_PALETAS:
        raise ValueError(f"tiene que haber de 1 a {MAX_PALETAS} paletas")
    paletas = {}
    for nombre, colores in pal.items():
        if not RE_NOMBRE.fullmatch(nombre) or not isinstance(colores, dict):
            raise ValueError("paleta no válida")
        paletas[nombre] = {}
        for k in CLAVES:
            v = colores.get(k)
            if not isinstance(v, str) or not RE_COLOR.fullmatch(v):
                raise ValueError(f"a la paleta «{nombre}» le falta «{k}» (#rrggbb)")
            paletas[nombre][k] = v
    inicio, base = c.get("inicio", 0), c.get("base", 0)
    if type(inicio) is not int or not 0 <= inicio <= 23 or type(base) is not int or not 0 <= base <= 100000:
        raise ValueError("«inicio» o «base» no válidos")
    filas = c.get("filas") or [[next(iter(paletas))] * 24]
    if (not isinstance(filas, list) or not 1 <= len(filas) <= MAX_FILAS
            or not all(isinstance(f, list) and len(f) == 24 and all(isinstance(x, str) and x in paletas for x in f) for f in filas)):
        raise ValueError(f"«filas» tiene que tener de 1 a {MAX_FILAS} días de 24 horas con paletas que existan")
    return {"idioma": idioma, "teclado": teclado, "paletas": paletas, "inicio": inicio, "base": base, "filas": filas}


def momento(c: dict) -> str:
    """La tabla del ritmo, para el guion de sh que elige la paleta (sin JSON: corre en el initramfs)."""
    return ("# Aunori: qué paleta toca a cada hora (generar.py). Lo lee arranque-momento.\n"
            f"inicio={c['inicio']}\nbase={c['base']}\nfilas={len(c['filas'])}\n"
            + "".join(f'f{i}="{" ".join(f)}"\n' for i, f in enumerate(c["filas"])))


# ── Color ──────────────────────────────────────────────────────────────────────────────

def hexa(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb(h: str) -> tuple[float, float, float]:
    return tuple(round(v / 255, 3) for v in hexa(h))   # type: ignore[return-value]


def mezcla(a, b, t: float) -> tuple[int, int, int]:
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))   # type: ignore[return-value]


# ── Dibujo (Pillow) ────────────────────────────────────────────────────────────────────

def _por_alto(w: int, h: int, f):
    """Una máscara que solo depende de la altura (0 a 1 → 0 a 1)."""
    from PIL import Image
    col = Image.new("L", (1, h))
    col.putdata([max(0, min(255, round(255 * f(y / max(1, h - 1))))) for y in range(h)])
    return col.resize((w, h))


def _por_ancho(w: int, h: int, f):
    from PIL import Image
    fila = Image.new("L", (w, 1))
    fila.putdata([max(0, min(255, round(255 * f(x / max(1, w - 1))))) for x in range(w)])
    return fila.resize((w, h))


def _capa(color, alfa):
    from PIL import Image
    im = Image.new("RGBA", alfa.size, tuple(color) + (0,))
    im.putalpha(alfa)
    return im


def _degradado(w: int, h: int, c1, c2, horizontal: bool = False):
    from PIL import Image
    n = w if horizontal else h
    tira = Image.new("RGB", (n, 1) if horizontal else (1, n))
    tira.putdata([mezcla(c1, c2, i / max(1, n - 1)) for i in range(n)])
    return tira.resize((w, h)).convert("RGBA")


def _pildora(w: int, h: int, ss: int, borde: float = 0):
    """Máscara de una píldora (o solo su contorno), a ss veces su tamaño."""
    from PIL import Image, ImageDraw
    m = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(m)
    caja = (0, 0, w * ss - 1, h * ss - 1)
    if borde:
        d.rounded_rectangle(caja, radius=h * ss // 2, outline=255, width=max(1, round(borde * ss)))
    else:
        d.rounded_rectangle(caja, radius=h * ss // 2, fill=255)
    return m


def emblema(lado: int, c1, c2):
    """El emblema: un sol sobre dos ondas de luz, como el fondo."""
    from PIL import Image, ImageDraw
    k = 4   # se dibuja al cuádruple y se reduce: bordes suaves
    L = lado * k
    m = Image.new("L", (L, L), 0)
    d = ImageDraw.Draw(m)
    g = 0.072 * L   # grosor del trazo
    r = 0.15 * L
    d.ellipse((0.5 * L - r, 0.355 * L - r, 0.5 * L + r, 0.355 * L + r), outline=255, width=round(g))
    for y0, amp, x0, x1 in ((0.675, 0.07, 0.10, 0.90), (0.84, 0.045, 0.21, 0.79)):
        for i in range(1601):   # el trazo, estampado punto a punto: liso y con las puntas redondas
            t = i / 1600
            x = (x0 + (x1 - x0) * t) * L
            y = (y0 - amp * math.sin(t * 2 * math.pi)) * L
            d.ellipse((x - g / 2, y - g / 2, x + g / 2, y + g / 2), fill=255)
    fondo = _degradado(lado, lado, c1, c2)
    fondo.putalpha(m.resize((lado, lado), Image.LANCZOS))
    return fondo


def _radial(lado: int, alfa, color):
    """Un círculo de luz: alfa y color según la distancia al centro (0 a 1)."""
    from PIL import Image
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    px, r0 = im.load(), lado / 2
    for y in range(lado):
        for x in range(lado):
            d = math.hypot(x - r0 + 0.5, y - r0 + 0.5) / r0
            if d < 1:
                px[x, y] = color(d, y / lado) + (max(0, min(255, round(alfa(d)))),)
    return im


def halo(c1, c2):
    """La luz que respira detrás del emblema: el acento, que se apaga hacia afuera."""
    return _radial(256, lambda d: 150 * (1 - d) ** 2.2, lambda d, v: mezcla(c1, c2, v))


def punta(c_acento, c_brillo):
    """La punta luminosa de la barra de avance."""
    def luz(d):
        return min(1.0, max(0.0, 1 - d / 0.45) * 0.85 + (1 - d) ** 2.4 * 0.35)
    return _radial(64, lambda d: 235 * (1 - d) ** 2.4 + 90 * max(0.0, 1 - d / 0.45) ** 2,
                   lambda d, v: mezcla(c_acento, c_brillo, luz(d)))


def orbe(color):
    """Una mota de luz, de las que flotan."""
    return _radial(48, lambda d: 155 * (1 - d) ** 2.6 + 115 * max(0.0, 1 - d / 0.40) ** 1.6, lambda d, v: tuple(color))


def punto(color, resplandor):
    """Un punto de la contraseña: el centro lleno y nítido, y un resplandor alrededor."""
    return _radial(66, lambda d: 255 * min(1.0, max(0.0, (0.43 - d) / 0.05)) if d < 0.43 else 95 * ((1 - d) / 0.57) ** 2.2,
                   lambda d, v: tuple(color) if d < 0.40 else mezcla(color, resplandor, min(1.0, (d - 0.40) / 0.2)))


def campo(w: int, h: int, vidrio, borde, acento):
    """El campo de la contraseña, con el vidrio de la sesión (03 §5.1): relleno translúcido, velo de luz
    arriba, contorno que brilla arriba y abajo, y un filo de luz en el tramo recto."""
    from PIL import Image, ImageChops
    ss = 4 if h <= 90 else 2
    W, H = w * ss, h * ss
    dentro, aro = _pildora(w, h, ss), _pildora(w, h, ss, 1)
    por = ImageChops.multiply
    im = _capa(vidrio, por(dentro, Image.new("L", (W, H), 205)))
    im = Image.alpha_composite(im, _capa(borde, por(dentro, _por_alto(W, H, lambda v: 22 / 255 * max(0.0, 1 - v / 0.46)))))
    im = Image.alpha_composite(im, _capa((255, 255, 255), por(dentro, Image.new("L", (W, H), 13))))
    im = Image.alpha_composite(im, _capa(borde, por(aro, Image.new("L", (W, H), 56))))
    im = Image.alpha_composite(im, _capa(borde, por(aro, _por_alto(
        W, H, lambda v: 0.46 - 0.76 * v if v < 0.5 else 0.08 + 0.36 * (v - 0.5)))))
    recto = (h / 2) / w   # dónde empieza y acaba el tramo recto

    def campana(u: float) -> float:
        t = (u - recto) / (1 - 2 * recto)
        return math.sin(t * math.pi) ** 1.4 if 0 < t < 1 else 0.0
    tira = _por_ancho(W, H, campana)
    im = Image.alpha_composite(im, _capa(borde, por(tira, _por_alto(W, H, lambda v: 140 / 255 if v * (H - 1) < ss else 0))))
    im = Image.alpha_composite(im, _capa(acento, por(tira, _por_alto(W, H, lambda v: 50 / 255 if v * (H - 1) > H - 1 - ss else 0))))
    return im.resize((w, h), Image.LANCZOS)


def onda(c1, c2, c3):
    """Las ondas de luz del fondo, muy tenues, para la parte baja de la pantalla. Van pequeñas: el guion las
    estira al ancho de cada pantalla (son suaves: no se nota)."""
    from PIL import Image
    w, h = 320, 120
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    # altura, amplitud, vueltas, fase, filo hacia arriba, velo hacia abajo, fuerza
    cintas = ((0.30, 0.10, 0.85, 0.15, 0.030, 0.42, 0.13, c1), (0.52, 0.08, 1.15, 0.55, 0.024, 0.34, 0.12, c3),
              (0.70, 0.06, 0.95, 0.90, 0.020, 0.30, 0.15, c2))
    for x in range(w):
        u = x / (w - 1)
        for y in range(h):
            v = y / (h - 1)
            r = g = b = a = 0.0
            for y0, amp, vueltas, fase, sube, baja, fuerza, col in cintas:
                eje = y0 + amp * math.sin(2 * math.pi * (vueltas * u + fase))
                d = v - eje
                f = fuerza * (math.exp(-(d / sube) ** 2) if d < 0 else math.exp(-(d / baja) ** 1.3))
                f *= 0.55 + 0.45 * math.sin(math.pi * (u * 0.9 + fase * 0.5)) ** 2
                r, g, b = r * (1 - f) + col[0] * f, g * (1 - f) + col[1] * f, b * (1 - f) + col[2] * f
                a = a + f - a * f
            borde = min(1.0, (1 - v) / 0.25)   # se apaga abajo: sin corte al llegar al borde de la pantalla
            if a > 0.002:
                px[x, y] = (round(min(255, r / a)), round(min(255, g / a)), round(min(255, b / a)), round(255 * a * (0.55 + 0.45 * borde)))
    return im


def imagenes(p: dict[str, str], destino: Path) -> None:
    from PIL import Image, ImageChops
    destino.mkdir(parents=True, exist_ok=True)
    a1, a2, enlace, fuerte = hexa(p["acento"]), hexa(p["acento2"]), hexa(p["enlace"]), hexa(p["texto_fuerte"])
    brillo, borde, vidrio = hexa(p["brillo_fin"]), hexa(p["borde_vidrio"]), hexa(p["vidrio"])
    halo(a1, a2).save(destino / "halo.png")
    punta(a2, brillo).save(destino / "punta.png")
    punto(brillo, a1).save(destino / "punto.png")
    for letra, color in (("a", enlace), ("b", a2), ("c", a1)):
        orbe(color).save(destino / f"mota_{letra}.png")
    onda(a1, a2, enlace).save(destino / "onda.png")
    for e in ESCALAS:
        k = e / 100
        emblema(round(96 * k), a1, a2).save(destino / f"emblema-{e}.png")
        campo(round(340 * k), round(52 * k), vidrio, borde, enlace).save(destino / f"campo-{e}.png")
        w, h = round(260 * k), max(4, round(6 * k))
        forma = _pildora(w, h, 4).resize((w, h), Image.LANCZOS)
        _capa(fuerte, ImageChops.multiply(forma, Image.new("L", (w, h), 44))).save(destino / f"pista-{e}.png")
        barra = _degradado(w, h, a1, a2, horizontal=True)
        barra.putalpha(forma)
        barra.save(destino / f"barra-{e}.png")


# ── Guion ──────────────────────────────────────────────────────────────────────────────

def _js(t: str) -> str:
    return json.dumps(t, ensure_ascii=False)


def datos(c: dict) -> str:
    """El bloque de datos del guion: textos del idioma, nombre del teclado y colores de cada paleta."""
    i = IDIOMAS.index(c["idioma"])
    t = dict(TEXTOS[c["idioma"]])
    t["teclado"] += TECLADOS.get(c["teclado"], (c["teclado"],) * len(IDIOMAS))[i]
    primera = next(iter(c["paletas"]))
    lineas = [f"PALETA = {_js(primera)};   # la cambia arranque-momento", f"BASE = {_js(primera)};"]
    lineas += [f"T.{k} = {_js(v)};" for k, v in t.items()]
    for nombre, p in c["paletas"].items():
        cielo = [round((a + b) / 2, 3) for a, b in zip(rgb(p["fondo"]), rgb(p["encabezado"]))]
        for clave, v in (("cielo", cielo), ("fondo", rgb(p["fondo"])), ("texto", rgb(p["texto_fuerte"])),
                         ("sec", rgb(p["texto_secundario"])), ("error", rgb(p["error"])), ("luz", rgb(p["acento2"]))):
            lineas.append(f'C["{nombre}"].{clave}.r = {v[0]}; C["{nombre}"].{clave}.g = {v[1]}; C["{nombre}"].{clave}.b = {v[2]};')
    return "\n".join(lineas) + "\n"


MARCA_INI, MARCA_FIN = "# ── Datos", "# ── Fin de los datos"


def guion(c: dict, plantilla: str) -> str:
    lineas = plantilla.splitlines(keepends=True)
    ini = next(i for i, l in enumerate(lineas) if l.startswith(MARCA_INI))
    fin = next(i for i, l in enumerate(lineas) if l.startswith(MARCA_FIN))
    return "".join(lineas[: ini + 1]) + datos(c) + "".join(lineas[fin:])


def generar(c: dict, destino: Path) -> None:
    c = validar(c)
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, p in c["paletas"].items():
        imagenes(p, destino / "p" / nombre)
    (destino / "aunori.script").write_text(guion(c, (AQUI / "aunori.script").read_text(encoding="utf-8")), encoding="utf-8")
    (destino / "aunori.plymouth").write_bytes((AQUI / "aunori.plymouth").read_bytes())
    (destino / "momento").write_text(momento(c), encoding="utf-8")
    (destino / "config.json").write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _de_un_paisaje(paisaje: str) -> dict:
    fuente = json.loads((REPO / "tema/paletas/fuente.json").read_text(encoding="utf-8"))
    dia = fuente["paisajes"][paisaje]["dia"]
    return {"idioma": "es", "teclado": "latam", "paletas": {paisaje: {k: dia[k] for k in CLAVES}}}


def main() -> int:
    if len(sys.argv) < 2 or (len(sys.argv) > 2 and sys.argv[2] == "--config" and len(sys.argv) != 4):
        print("Uso: generar.py <carpeta> [--config config.json | paisaje]", file=sys.stderr)
        return 2
    try:
        if len(sys.argv) == 4:
            c = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
        else:
            c = _de_un_paisaje(sys.argv[2] if len(sys.argv) > 2 else "mar")
        generar(c, Path(sys.argv[1]))
    except (ValueError, KeyError, OSError) as e:
        print(f"generar.py: {e}", file=sys.stderr)
        return 2
    print(f"Tema de arranque en {sys.argv[1]}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
