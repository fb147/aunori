# SPDX-License-Identifier: GPL-3.0-or-later
"""Color en OKLCH y contraste WCAG (03 §3). Sin dependencias.

OKLab de Björn Ottosson; contraste según WCAG 2.x (luminancia relativa de sRGB).
"""

from __future__ import annotations

import math


def hex_a_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def rgb_a_hex(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{round(min(1.0, max(0.0, c)) * 255):02x}" for c in rgb)


def _lineal(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gamma(c: float) -> float:
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def rgb_a_oklab(rgb):
    r, g, b = (_lineal(c) for c in rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(x) ** (1 / 3), x) for x in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklab_a_rgb(lab):
    L, a, b = lab
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (_gamma(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
            _gamma(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
            _gamma(-0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s))


def a_oklch(h: str) -> tuple[float, float, float]:
    L, a, b = rgb_a_oklab(hex_a_rgb(h))
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def _dentro(lab) -> bool:
    return all(-1e-4 <= c <= 1 + 1e-4 for c in oklab_a_rgb(lab))


def desde_oklch(L: float, C: float, H: float) -> str:
    """OKLCH → hex. Si el color cae fuera de sRGB, baja el croma (nunca la luminosidad)."""
    rad = math.radians(H)
    lo, hi = 0.0, max(C, 0.0)
    if _dentro((L, hi * math.cos(rad), hi * math.sin(rad))):
        lo = hi
    else:
        for _ in range(30):
            mid = (lo + hi) / 2
            if _dentro((L, mid * math.cos(rad), mid * math.sin(rad))):
                lo = mid
            else:
                hi = mid
    return rgb_a_hex(oklab_a_rgb((L, lo * math.cos(rad), lo * math.sin(rad))))


def mezclar_matiz(h1: float, h2: float, t: float) -> float:
    """Mezcla de matices por el camino más corto del círculo."""
    d = ((h2 - h1 + 180) % 360) - 180
    return (h1 + d * t) % 360


def luminancia(h: str) -> float:
    r, g, b = (_lineal(c) for c in hex_a_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: str, b: str) -> float:
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def sobre(frente: str, alfa: float, detras: str) -> str:
    """Color de «frente» con opacidad «alfa» sobre «detras» (composición en sRGB, como Qt)."""
    f, d = hex_a_rgb(frente), hex_a_rgb(detras)
    return rgb_a_hex(tuple(alfa * x + (1 - alfa) * y for x, y in zip(f, d)))  # type: ignore[arg-type]
