# SPDX-License-Identifier: GPL-3.0-or-later
"""La palabra clave (13 §10.5): despertar al asistente diciendo su nombre, sin tecla.

Aquí está lo que no depende del micrófono: qué palabra, si un texto empieza con ella (con tolerancia
para cómo la escribe Whisper) y cuándo se pausa la escucha. El hilo que escucha vive en el servicio.
"""

from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path
from typing import Any, Callable

from . import asistente, base, idioma, sonando as medios
from .base import escribir_atomico, xdg_dir

SALUDOS = ("oye", "oya", "oiga", "hoy", "oy", "hola", "hey", "ey", "ok", "okay", "hi")   # «oye, Asistente…» también despierta (Whisper oye «hoy»)
PAUSAS_FABRICA = ("medios", "ahorro", "bluetooth")


def la_palabra(aj: dict[str, Any]) -> str:
    p = str((aj.get("palabra") or {}).get("palabra") or "").strip()
    return p or str(aj.get("nombre") or "Asistente")


def _distancia(a: str, b: str) -> int:
    if a == b:
        return 0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _parecida(oida: str, buscada: str) -> bool:
    """Suena igual («Nory» y «Norri» son «Nori»); o, en palabras de 5 letras o más, a una letra de distancia
    («asistenta» sí, «asistir» no)."""
    oida, buscada = (re.sub(r"(.)\1+", r"\1", x.replace("y", "i")) for x in (oida, buscada))
    return oida == buscada or (len(buscada) >= 5 and _distancia(oida, buscada) <= 1)


def coincide(texto: str, palabra: str, hasta: int = 0) -> tuple[bool, str]:
    """¿El texto empieza con la palabra (tras un saludo, si lo hay)? Devuelve (sí o no, lo que sigue).
    «hasta»: también si va tras esas palabras (cuando el sonido ya se pareció al nombre)."""
    buscadas = asistente.plano(palabra).split()
    crudas = texto.split()
    oidas = [asistente.plano(w) for w in crudas]
    if not buscadas or not oidas:
        return False, ""
    k = len(buscadas)
    for i in range(max(hasta, oidas[0] in SALUDOS) + 1):   # la palabra puede empezar con un saludo («hey Jarvis»)
        if len(oidas) - i >= k and all(_parecida(o, b) for o, b in zip(oidas[i:i + k], buscadas)):
            return True, " ".join(crudas[i + k:]).lstrip(" ,.;:-—").strip()
    return False, ""


def _suena(w: str) -> str:
    """Una palabra como suena, más o menos: «Nolly», «Nory» y «nori» quedan casi igual."""
    w = re.sub(r"[^\w]", "", asistente.plano(w)).replace("ll", "l").replace("y", "i").replace("h", "").replace("v", "b").replace("z", "s")
    return re.sub(r"(.)\1+", r"\1", w)


def casi(oida: str, pal: str) -> bool:
    """¿Pudo ser el nombre, mal escrito por el oído? Una letra de más, de menos o cambiada («Mori», «Nuri», «Nolly»)."""
    a, b = _suena(oida), _suena(pal)
    return bool(a and b) and len(b) >= 3 and _distancia(a, b) <= (1 if len(b) < 7 else 2)


def solo_nombre(texto: str, pal: str) -> bool:
    """«Nori.», «oye, Nori», «Nori, Nori»: lo llamó y nada más."""
    oidas, k = [w for w in asistente.plano(texto).split() if w not in SALUDOS], len(asistente.plano(pal).split())
    return bool(oidas) and len(oidas) % k == 0 and all(casi(" ".join(oidas[i:i + k]), pal) for i in range(0, len(oidas), k))


def lo_nombra(texto: str, pal: str) -> bool:
    """¿Lo llamó al empezar o al terminar la frase? «Cierra eso, Nori»."""
    p, b = asistente.plano(texto).split(), asistente.plano(pal).split()
    return coincide(texto, pal)[0] or len(p) > len(b) and all(_parecida(x, y) for x, y in zip(p[-len(b):], b))


def sin_nombre(texto: str, pal: str, seguro: bool, comunes: Any = ()) -> str:
    """La frase sin el nombre del principio, aunque el oído lo haya escrito mal. «seguro»: el sonido ya dijo que
    ahí va su nombre, así que la primera palabra, si va aparte («Naughty. ¿Cómo…?»), es él. «comunes»: palabras
    que no lo son, aunque vayan ahí («No, mejor…»)."""
    crudas = texto.split()
    i = 1 if len(crudas) > 1 and asistente.plano(crudas[0]) in SALUDOS else 0
    if i >= len(crudas) or len(asistente.plano(pal).split()) != 1:
        return texto
    w = crudas[i]
    if asistente.plano(w) in comunes:
        return texto
    aparte = w[-1] in ".,;:!?…"
    inicial = _suena(w)[:1] in ({"n", "m"} if _suena(pal)[:1] in ("n", "m") else {_suena(pal)[:1]})
    if casi(w, pal) and (seguro or aparte) or seguro and aparte and inicial and len(_suena(w)) <= len(_suena(pal)) + 3:
        return " ".join(crudas[i + 1:]).lstrip(" ,.;:-—").strip()
    return texto


# ── El nombre aprendido ──────────────────────────────────────────────────────────────────

MUESTRAS = 5                    # 3 con voz normal y 2 bajito
ANTES, DESPUES = 0.5, 0.2       # segundos que rodean la voz en cada muestra
# distancia a las muestras (0 es idéntico): hasta la primera despierta sin más; hasta la segunda, Whisper desempata
LIMITES = {"baja": (0.08, 0.13), "normal": (0.10, 0.17), "alta": (0.13, 0.21)}
NO_SE_PARECE = 0.25             # al aprender: una muestra tan distinta de las demás se repite


def archivo() -> Path:
    return xdg_dir("XDG_DATA_HOME", ".local/share") / "aunori" / "asistente" / "nombre.json"


def aprendido(aj: dict[str, Any]) -> dict[str, Any] | None:
    """Lo aprendido, si es del nombre que tiene ahora y está el modelo que lo compara."""
    from . import natural
    try:
        d = json.loads(archivo().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    bien = isinstance(d, dict) and d.get("muestras") and d.get("palabra") == asistente.plano(la_palabra(aj))
    return d if bien and natural.hay_nombre() else None


def guardar_aprendido(palabra: str, muestras: list[Any], dura: float) -> None:
    archivo().parent.mkdir(parents=True, exist_ok=True)
    escribir_atomico(archivo(), json.dumps({"_que": "Rasgos del sonido del nombre (docs/13 §10.5); no es audio.",
                                            "palabra": asistente.plano(palabra), "dura": round(dura, 2),
                                            "muestras": muestras}, ensure_ascii=False), modo=0o600)


def olvidar() -> bool:
    habia = archivo().is_file()
    archivo().unlink(missing_ok=True)
    return habia


def como_muestra(trozo: bytes, pausa: float) -> bytes:
    """Un trozo del Segmentador, sin casi todo el silencio del final: lo que se guarda como muestra."""
    return trozo[:len(trozo) - int(max(0.0, pausa - DESPUES) * 16000) * 2]


def principio(trozo: bytes) -> bytes:
    """Donde iría el nombre: lo de antes y 1,5 s desde que empezó la voz."""
    return trozo[:int((ANTES + 1.5) * 16000) * 2]


def parecido(distancias: list[float], aj: dict[str, Any]) -> str:
    """«sí», «quizá» (que desempate Whisper) o «no», con el promedio de las tres muestras más cercanas."""
    cerca = sorted(distancias)[:3]
    if not cerca:
        return "no"
    d = sum(cerca) / len(cerca)
    seguro, dudoso = LIMITES.get(str((aj.get("palabra") or {}).get("sensibilidad") or "normal"), LIMITES["normal"])
    return "sí" if d <= seguro else "quizá" if d <= dudoso else "no"


# ── Cuándo no escucha ────────────────────────────────────────────────────────────────────

def sonando() -> bool:
    """¿Algo suena (un video, una canción)? Por una bocina, podría decir el nombre."""
    return "Playing" in medios.estados().values()


def ahorrando() -> bool:
    """¿Hay que cuidar la batería? El perfil de ahorro con la laptop enchufada no cuenta."""
    from . import oido
    return not oido.con_corriente() and base.perfiles_energia()[0] == "power-saver"


_JUEGOS: dict[str, Any] = {"hasta": 0.0, "lista": []}


def jugando() -> bool:
    from . import juegos
    v = asistente.ventana_info()
    if not v:
        return False
    if time.monotonic() > _JUEGOS["hasta"]:      # la biblioteca se relee cada 5 minutos, no cada vez
        try:
            _JUEGOS.update(hasta=time.monotonic() + 300, lista=juegos.listar())
        except (OSError, ValueError):
            _JUEGOS.update(hasta=time.monotonic() + 300, lista=[])
    return juegos.de_ventana(v["clase"], v["titulo"], _JUEGOS["lista"]) is not None


def microfono_bluetooth() -> bool:
    """¿El micrófono es de unos audífonos Bluetooth? Abrirlo los pasa a modo llamada: mono, y muchos pausan la música."""
    try:
        r = subprocess.run(["pactl", "get-default-source"], capture_output=True, text=True, timeout=2)
        return r.stdout.startswith("bluez")
    except (OSError, subprocess.TimeoutExpired):
        return False


COMPROBAR: dict[str, Callable[[], bool]] = {"bluetooth": lambda: microfono_bluetooth(), "medios": sonando, "ahorro": ahorrando, "juego": jugando}


def pausas(aj: dict[str, Any], con_nombre: bool = False) -> list[str]:
    """Con el nombre aprendido, un video ya no despierta al asistente: «medios» sobra. Se queda si la
    persona lo puso a mano, o con micrófono Bluetooth (abrirlo dejaría la música como de teléfono)."""
    p = (aj.get("palabra") or {}).get("pausas")
    lista = list(p) if isinstance(p, list) else list(PAUSAS_FABRICA)
    if con_nombre and "medios" in lista:
        propias = asistente._leer_json(asistente._personal() / "ajustes.json").get("palabra") or {}
        if "pausas" not in propias and "con_musica" not in propias and not microfono_bluetooth():
            lista.remove("medios")
    return lista


def pausada(aj: dict[str, Any], comprobar: dict[str, Callable[[], bool]] | None = None, con_nombre: bool = False) -> str:
    """Por qué no escucha ahora («medios», «ahorro», «bluetooth», «juego»), o «» si escucha."""
    c = comprobar or COMPROBAR
    return next((x for x in pausas(aj, con_nombre) if x in c and c[x]() and not (x == "medios" and _aun_con_musica(aj, c))), "")


def motivo(pausa: str) -> str:
    """Por qué no escucha su nombre, en palabras."""
    return {"ahorro": lambda: idioma.t("No escucho mi nombre para cuidar la batería. Conecta el cargador o usa Super + Espacio."),
            "bluetooth": lambda: idioma.t("No escucho mi nombre: tu micrófono es Bluetooth, y tenerlo abierto deja la música en mono y la corta. Usa Super + Espacio o conecta otro micrófono."),
            "medios": lambda: idioma.t("No escucho mi nombre mientras suena algo por la bocina. Usa Super + Espacio."),
            "juego": lambda: idioma.t("No escucho mi nombre mientras juegas. Usa Super + Espacio.")}.get(pausa, lambda: "")()


def _aun_con_musica(aj: dict[str, Any], c: dict[str, Callable[[], bool]]) -> bool:
    """Con audífonos el micrófono no oye la música: su nombre se sigue escuchando (`palabra.con_musica`)."""
    v = (aj.get("palabra") or {}).get("con_musica") or "audifonos"
    return v == "siempre" or v != "no" and c.get("audifonos", medios.con_audifonos)()


def con_musica(aj: dict[str, Any], con_nombre: bool = False) -> str:
    """Qué pasa con la música, para Ajustes: «siempre», «audifonos» o «no»."""
    v = (aj.get("palabra") or {}).get("con_musica")
    return "siempre" if "medios" not in pausas(aj, con_nombre) else v if v in ("siempre", "no") else "audifonos"
