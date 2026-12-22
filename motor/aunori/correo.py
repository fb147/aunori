# SPDX-License-Identifier: GPL-3.0-or-later
"""Área «correo» (13 §5.8): deja un correo escrito para revisar. Nunca lo envía: eso lo pulsa la persona.

  aunori correo preparar "<para>" "<asunto>" "<texto>"

«para» puede ir vacío. Dónde se abre lo dice `correo` en los ajustes del asistente: «app» (la del equipo),
«gmail», «outlook», una dirección propia con {para}, {asunto} y {texto}, o «auto».
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote

from . import abrir, idioma, preferencias
from .acciones import accion

EN_LA_WEB = {
    "gmail": "https://mail.google.com/mail/?view=cm&fs=1&to={para}&su={asunto}&body={texto}",
    "outlook": "https://outlook.live.com/mail/0/deeplink/compose?to={para}&subject={asunto}&body={texto}",
}
MAX_DIRECCION = 7500        # más largo, los servicios de correo lo cortan sin avisar
DIRECCION = re.compile(r"[^\s@<>,;\"]+@[^\s@<>,;\"]+\.[^\s@<>,;\"]+")


def _donde() -> tuple[str, dict[str, Any]]:
    """La plantilla de la dirección y la app que la abre."""
    v = str(abrir._cfg().get("correo") or "auto")
    if v in ("auto", "app"):
        app = next((a for a in abrir.instaladas() if a["id"] == preferencias.predeterminada("correo")), None)
        if app and not app["navegador"]:
            return "mailto:{para}?subject={asunto}&body={texto}", app
        if v == "app":
            raise ValueError(idioma.t("No hay una app de correo predeterminada: elígela en Ajustes › Apps."))
        v = "gmail"
    return EN_LA_WEB.get(v, v), abrir._app_navegador()


def _validar(args: list[str]) -> dict[str, Any]:
    if len(args) != 3 or not (args[1].strip() or args[2].strip()):
        raise ValueError(idioma.t('Uso: aunori correo preparar "<para>" "<asunto>" "<texto>". «para» puede ir vacío.'))
    para = [x.strip() for x in re.split(r"[,;]", args[0]) if x.strip()]
    mala = next((x for x in para if not DIRECCION.fullmatch(x)), None)
    if mala:
        raise ValueError(idioma.t("«{para}» no es una dirección de correo: déjala vacía y la persona la pone.", para=mala))
    plantilla, app = _donde()
    # los saltos de línea se escriben «\n» en la orden: una orden es una sola línea
    texto = args[2].replace("\\n", "\n").strip()
    url = (plantilla.replace("{para}", quote(",".join(para), safe="@,")).replace("{asunto}", quote(args[1].strip()))
           .replace("{texto}", quote(texto.replace("\n", "\r\n"))))
    if len(url) > MAX_DIRECCION:
        raise ValueError(idioma.t("El correo es muy largo para prepararlo así: hazlo más corto o pídelo como documento."))
    return {"para": ", ".join(para), "asunto": args[1].strip(), "texto": texto, "url": url, "app": app}


def _preparar(v: dict[str, Any]) -> None:
    app = v["app"]
    antes = {c["address"] for c in abrir._clientes()}
    orden = abrir._orden_app(app, v["url"])
    abrir._lanzar(orden, app["clase"], None)
    abrir._esperar_nueva(antes, app, abrir.ESPERA_VENTANA)


def hablado(argv: list[str]) -> str:
    """Lo que se dice antes de preguntar (13 §10.8)."""
    para, asunto = (argv[2:] + ["", ""])[:2]
    return (idioma.t("Te preparo un correo para {para}: «{asunto}». Tú lo revisas y lo envías.", para=para, asunto=asunto) if para
            else idioma.t("Te preparo un correo: «{asunto}». Tú pones para quién, lo revisas y lo envías.", asunto=asunto))


def detalle(argv: list[str]) -> str:
    """El correo entero, para la tarjeta."""
    para, asunto, texto = (argv[2:] + ["", "", ""])[:3]
    return (idioma.t("Correo para {para}", para=para) if para else idioma.t("Correo, sin destinatario")) \
        + f"\n{asunto}\n\n" + texto.replace("\\n", "\n")


accion(id="correo.preparar", area="correo", orden="preparar", resumen="Correo listo para revisar (no lo envía)",
       uso='"<para o vacío>" "<asunto>" "<texto>"', validar=_validar, leer=lambda: None, aplicar=_preparar,
       verificar=lambda v: True, deshacible=False, inocua=True, pedir=True,
       describir=lambda v: idioma.t("«{asunto}», sin enviar", asunto=v["asunto"]) if isinstance(v, dict) else "")
