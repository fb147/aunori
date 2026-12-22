# SPDX-License-Identifier: GPL-3.0-or-later
"""Los documentos nuevos (13 §5.9): de un texto sencillo a Word, Excel u OpenDocument, sin abrir ninguna app.

El texto llega como se escribe en un chat: «# Título», «## Sección», «- viñeta», «1. paso», **negrita** y
*cursiva*. En una hoja, cada renglón es una fila y las celdas se separan con «|», tabulador o «;».
"""

from __future__ import annotations

import re
from pathlib import Path

from .base import escape_xml as escape, quoteattr_xml as quoteattr

_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_PARTES = re.compile(r"(\*\*[^*\n]+\*\*|(?<![\w*])\*[^*\s][^*\n]*\*(?![\w*]))")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
# en una hoja solo valen estas: una fórmula puede llamar a internet, y el texto lo escribió una IA
FORMULAS = {"SUM": "SUM", "SUMA": "SUM", "SOMA": "SUM", "SOMMA": "SUM", "AVERAGE": "AVERAGE", "PROMEDIO": "AVERAGE",
            "MEDIA": "AVERAGE", "MIN": "MIN", "MAX": "MAX", "COUNT": "COUNT", "CONTAR": "COUNT", "ROUND": "ROUND", "REDONDEAR": "ROUND"}


def bloques(texto: str) -> list[tuple[str, str]]:
    """(clase, texto) de cada renglón: h1, h2, h3, vineta, numero, parrafo."""
    out = []
    for l in _CONTROL.sub("", texto).replace("\r", "").split("\n"):
        s = l.strip()
        if m := re.match(r"(#{1,6})\s+(.*)", s):
            out.append((f"h{min(3, len(m.group(1)))}", m.group(2).strip("# ")))
        elif m := re.match(r"[-•*]\s+(.*)", s):
            out.append(("vineta", m.group(1)))
        elif m := re.match(r"\d{1,3}[.)]\s+(.*)", s):
            out.append(("numero", m.group(1)))
        elif s:
            out.append(("parrafo", s))
    return out


def trozos(s: str) -> list[tuple[str, bool, bool]]:
    """(texto, negrita, cursiva) de un renglón."""
    out = []
    for x in _PARTES.split(s):
        if x.startswith("**") and x.endswith("**") and len(x) > 4:
            out.append((x[2:-2], True, False))
        elif x.startswith("*") and x.endswith("*") and len(x) > 2:
            out.append((x[1:-1], False, True))
        elif x:
            out.append((x, False, False))
    return out


def filas(texto: str) -> list[list[str]]:
    out = []
    for l in _CONTROL.sub("", texto).replace("\r", "").split("\n"):
        if not l.strip() or re.fullmatch(r"[|\s:\-]+", l) and "-" in l:      # la raya de una tabla de Markdown
            continue
        s = l.strip()
        sep = "|" if "|" in s else "\t" if "\t" in l else ";" if ";" in s else None
        celdas = s.strip("|").split("|") if sep == "|" else l.split(sep) if sep else [s]
        out.append([re.sub(r"^\*\*(.+)\*\*$", r"\1", c.strip()) for c in celdas])
    return out


def _numero(c: str) -> str | None:
    s = c.replace("$", "").replace(" ", "")
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", s):
        s = s.replace(",", "")
    return s if re.fullmatch(r"-?(?:0|[1-9]\d{0,14})(?:\.\d+)?", s) else None


def _formula(c: str) -> str | None:
    """La fórmula, si es de las permitidas y solo usa celdas y números."""
    if not re.fullmatch(r"=[A-Za-z0-9:;,.()+\-*/ ]+", c):
        return None
    f = re.sub(r"[A-Za-z]+(?=\s*\()", lambda m: FORMULAS.get(m.group(0).upper(), "?"), c[1:]).upper().replace(";", ",")
    celdas = [m for m in re.finditer(r"[A-Z]+", f) if f[m.end():].lstrip()[:1] != "("]
    return None if "?" in f or any(len(m.group()) > 3 or not f[m.end():m.end() + 1].isdigit() for m in celdas) else f


def _col(i: int) -> str:
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _zip(ruta: Path, partes: list[tuple[str, str]], tipo: str = "") -> None:
    import zipfile
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        if tipo:                                   # OpenDocument: el tipo va primero y sin comprimir
            z.writestr(zipfile.ZipInfo("mimetype"), tipo, zipfile.ZIP_STORED)
        for nombre, texto in partes:
            z.writestr(nombre, texto)


# ── Word y Excel ─────────────────────────────────────────────────────────────────────────
_W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_RELS = 'xmlns="http://schemas.openxmlformats.org/package/2006/relationships"'
_TIPOS = 'xmlns="http://schemas.openxmlformats.org/package/2006/content-types"'
_BASE = '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' \
        '<Default Extension="xml" ContentType="application/xml"/>'


def docx(ruta: Path, texto: str) -> None:
    def parrafo(clase: str, s: str) -> str:
        estilo = {"h1": "Title", "h2": "Heading1", "h3": "Heading2", "vineta": "ListParagraph", "numero": "ListParagraph"}.get(clase)
        lista = {"vineta": 1, "numero": 2}.get(clase)
        p = (f'<w:pStyle w:val="{estilo}"/>' if estilo else "") \
            + (f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{lista}"/></w:numPr>' if lista else "")
        r = "".join(f'<w:r>{"<w:rPr>" + "<w:b/>" * b + "<w:i/>" * i + "</w:rPr>" if b or i else ""}'
                    f'<w:t xml:space="preserve">{escape(t)}</w:t></w:r>' for t, b, i in trozos(s))
        return f'<w:p>{f"<w:pPr>{p}</w:pPr>" if p else ""}{r}</w:p>'

    def estilo(id_: str, nombre: str, tam: int, antes: int, nivel: int | None) -> str:
        n = f'<w:outlineLvl w:val="{nivel}"/>' if nivel is not None else ""
        return (f'<w:style w:type="paragraph" w:styleId="{id_}"><w:name w:val="{nombre}"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
                f'<w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="{antes}" w:after="120"/>{n}</w:pPr><w:rPr><w:b/><w:sz w:val="{tam}"/></w:rPr></w:style>')

    def nivel(n: int, formato: str, marca: str) -> str:
        return (f'<w:abstractNum w:abstractNumId="{n}"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{formato}"/><w:lvlText w:val="{marca}"/>'
                f'<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>')
    cuerpo = "".join(parrafo(k, s) for k, s in bloques(texto)) or "<w:p/>"
    _zip(ruta, [
        ("[Content_Types].xml", _XML + f'<Types {_TIPOS}>{_BASE}' + "".join(
            f'<Override PartName="/word/{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{t}+xml"/>'
            for n, t in (("document", "document.main"), ("styles", "styles"), ("numbering", "numbering"))) + "</Types>"),
        ("_rels/.rels", _XML + f'<Relationships {_RELS}><Relationship Id="rId1" Type="{_REL}/officeDocument" Target="word/document.xml"/></Relationships>'),
        ("word/_rels/document.xml.rels", _XML + f'<Relationships {_RELS}><Relationship Id="rId1" Type="{_REL}/styles" Target="styles.xml"/>'
                                         f'<Relationship Id="rId2" Type="{_REL}/numbering" Target="numbering.xml"/></Relationships>'),
        ("word/document.xml", _XML + f'<w:document {_W}><w:body>{cuerpo}<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
                              '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>'),
        ("word/styles.xml", _XML + f'<w:styles {_W}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>'
                            '<w:sz w:val="22"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="160" w:line="259" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
                            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
                            + estilo("Title", "Title", 44, 0, None) + estilo("Heading1", "heading 1", 32, 320, 0) + estilo("Heading2", "heading 2", 26, 240, 1)
                            + '<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/><w:qFormat/>'
                              '<w:pPr><w:spacing w:after="60"/><w:ind w:left="720"/></w:pPr></w:style></w:styles>'),
        ("word/numbering.xml", _XML + f'<w:numbering {_W}>{nivel(0, "bullet", "•")}{nivel(1, "decimal", "%1.")}'
                               '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num></w:numbering>'),
    ])


def xlsx(ruta: Path, texto: str) -> None:
    def celda(f: int, i: int, c: str) -> str:
        r = f'r="{_col(i)}{f}"' + (' s="1"' if f == 1 else "")
        if (n := _numero(c)) is not None:
            return f"<c {r}><v>{n}</v></c>"
        if (x := _formula(c)) is not None:
            return f"<c {r}><f>{escape(x)}</f></c>"
        return f'<c {r} t="inlineStr"><is><t xml:space="preserve">{escape(c)}</t></is></c>' if c else ""
    t = filas(texto)
    s = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    ancho = [min(60, max(10, max((len(f[i]) for f in t if i < len(f)), default=0) + 2)) for i in range(max((len(f) for f in t), default=0))]
    cols = "<cols>" + "".join(f'<col min="{i}" max="{i}" width="{a}" customWidth="1"/>' for i, a in enumerate(ancho, 1)) + "</cols>" if ancho else ""
    _zip(ruta, [
        ("[Content_Types].xml", _XML + f"<Types {_TIPOS}>{_BASE}" + "".join(
            f'<Override PartName="/xl/{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.{k}+xml"/>'
            for n, k in (("workbook", "sheet.main"), ("worksheets/sheet1", "worksheet"), ("styles", "styles"))) + "</Types>"),
        ("_rels/.rels", _XML + f'<Relationships {_RELS}><Relationship Id="rId1" Type="{_REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>'),
        ("xl/_rels/workbook.xml.rels", _XML + f'<Relationships {_RELS}><Relationship Id="rId1" Type="{_REL}/worksheet" Target="worksheets/sheet1.xml"/>'
                                       f'<Relationship Id="rId2" Type="{_REL}/styles" Target="styles.xml"/></Relationships>'),
        ("xl/workbook.xml", _XML + f'<workbook {s} xmlns:r="{_REL}"><sheets><sheet name="Hoja1" sheetId="1" r:id="rId1"/></sheets><calcPr calcId="0" fullCalcOnLoad="1"/></workbook>'),
        ("xl/styles.xml", _XML + f'<styleSheet {s}><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
                          '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
                          '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
                          '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
                          '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs></styleSheet>'),
        ("xl/worksheets/sheet1.xml", _XML + f"<worksheet {s}>{cols}<sheetData>" + "".join(
            f'<row r="{n}">' + "".join(celda(n, i, c) for i, c in enumerate(f)) + "</row>" for n, f in enumerate(t, 1)) + "</sheetData></worksheet>"),
    ])


# ── OpenDocument (LibreOffice) ───────────────────────────────────────────────────────────
_NS = " ".join(f'xmlns:{k}="urn:oasis:names:tc:opendocument:xmlns:{v}:1.0"' for k, v in (
    ("office", "office"), ("text", "text"), ("style", "style"), ("table", "table"), ("draw", "drawing"), ("presentation", "presentation"),
    ("fo", "xsl-fo-compatible"), ("svg", "svg-compatible"))) + ' xmlns:of="urn:oasis:names:tc:opendocument:xmlns:of:1.2" office:version="1.3"'
_LETRA = '<style:style style:name="B" style:family="text"><style:text-properties fo:font-weight="bold"/></style:style>' \
         '<style:style style:name="I" style:family="text"><style:text-properties fo:font-style="italic"/></style:style>'


def _runs(s: str) -> str:
    return "".join(f'<text:span text:style-name="{"B" if b else "I"}">{escape(t)}</text:span>' if b or i else escape(t) for t, b, i in trozos(s))


def _odf(ruta: Path, clase: str, estilos: str, cuerpo: str, mas: list[tuple[str, str]] | None = None) -> None:
    tipo = f"application/vnd.oasis.opendocument.{clase}"
    dentro = {"text": "text", "spreadsheet": "spreadsheet", "presentation": "presentation"}[clase]
    partes = [("content.xml", _XML + f"<office:document-content {_NS}><office:automatic-styles>{estilos}</office:automatic-styles>"
               f"<office:body><office:{dentro}>{cuerpo}</office:{dentro}></office:body></office:document-content>"), *(mas or [])]
    m = 'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3"'
    lista = "".join(f'<manifest:file-entry manifest:full-path={quoteattr(n)} manifest:media-type="text/xml"/>' for n, _ in partes)
    _zip(ruta, [*partes, ("META-INF/manifest.xml", _XML + f'<manifest:manifest {m}><manifest:file-entry manifest:full-path="/" manifest:media-type="{tipo}"/>{lista}</manifest:manifest>')], tipo)


def _listas(bl: list[tuple[str, str]], otro) -> str:
    """Junta las viñetas y los pasos seguidos en una lista; lo demás lo arma «otro»."""
    out, i = "", 0
    while i < len(bl):
        k = bl[i][0]
        if k in ("vineta", "numero"):
            j = i
            while j < len(bl) and bl[j][0] == k:
                j += 1
            out += f'<text:list text:style-name="{"LV" if k == "vineta" else "LN"}">' + "".join(
                f"<text:list-item><text:p>{_runs(s)}</text:p></text:list-item>" for _, s in bl[i:j]) + "</text:list>"
            i = j
        else:
            out += otro(*bl[i])
            i += 1
    return out


_LISTAS = '<text:list-style style:name="LV"><text:list-level-style-bullet text:level="1" text:bullet-char="•"><style:list-level-properties text:space-before="0.6cm" text:min-label-width="0.6cm"/></text:list-level-style-bullet></text:list-style>' \
          '<text:list-style style:name="LN"><text:list-level-style-number text:level="1" style:num-format="1" style:num-suffix="."><style:list-level-properties text:space-before="0.6cm" text:min-label-width="0.6cm"/></text:list-level-style-number></text:list-style>'


def odt(ruta: Path, texto: str) -> None:
    def tit(n: str, tam: int, antes: str) -> str:
        return f'<style:style style:name="{n}" style:family="paragraph"><style:paragraph-properties fo:margin-top="{antes}" fo:margin-bottom="0.2cm" fo:keep-with-next="always"/><style:text-properties fo:font-size="{tam}pt" fo:font-weight="bold"/></style:style>'
    estilos = _LETRA + _LISTAS + tit("H1", 22, "0cm") + tit("H2", 16, "0.5cm") + tit("H3", 13, "0.4cm") \
        + '<style:style style:name="P" style:family="paragraph"><style:paragraph-properties fo:margin-bottom="0.28cm"/></style:style>'
    cuerpo = _listas(bloques(texto), lambda k, s: f'<text:h text:style-name="{k.upper()}" text:outline-level="{k[1]}">{_runs(s)}</text:h>'
                     if k[0] == "h" else f'<text:p text:style-name="P">{_runs(s)}</text:p>')
    _odf(ruta, "text", estilos, cuerpo or "<text:p/>")


def ods(ruta: Path, texto: str) -> None:
    def celda(n: int, c: str) -> str:
        e = ' table:style-name="N"' if n == 0 else ""
        if (x := _numero(c)) is not None:
            return f'<table:table-cell{e} office:value-type="float" office:value="{x}"><text:p>{x}</text:p></table:table-cell>'
        if (f := _formula(c)) is not None:
            f = re.sub(r"([A-Z]{1,3}\d+):([A-Z]{1,3}\d+)|([A-Z]{1,3}\d+)(?!\()", lambda m: f"[.{m[1]}:.{m[2]}]" if m[1] else f"[.{m[3]}]", f).replace(",", ";")
            return f'<table:table-cell{e} table:formula={quoteattr("of:=" + f)} office:value-type="float"/>'
        return f'<table:table-cell{e} office:value-type="string"><text:p>{escape(c)}</text:p></table:table-cell>' if c else "<table:table-cell/>"
    t = filas(texto) or [[""]]
    cuerpo = f'<table:table table:name="Hoja1"><table:table-column table:number-columns-repeated="{max(len(f) for f in t)}"/>' + "".join(
        "<table:table-row>" + "".join(celda(n, c) for c in f) + "</table:table-row>" for n, f in enumerate(t)) + "</table:table>"
    _odf(ruta, "spreadsheet", '<style:style style:name="N" style:family="table-cell"><style:text-properties fo:font-weight="bold"/></style:style>', cuerpo)


def odp(ruta: Path, texto: str) -> None:
    """Cada «# » o «## » empieza una diapositiva; lo demás es su contenido."""
    dias: list[tuple[str, list[tuple[str, str]]]] = []
    for k, s in bloques(texto):
        if k in ("h1", "h2") or not dias:
            dias.append((s, []) if k[0] == "h" else ("", [(k, s)]))
        else:
            dias[-1][1].append((k, s))

    def caja(y: float, alto: float, estilo: str, dentro: str) -> str:
        return f'<draw:frame draw:style-name="C" draw:text-style-name="{estilo}" svg:x="1.8cm" svg:y="{y}cm" svg:width="24.4cm" svg:height="{alto}cm" draw:layer="layout"><draw:text-box>{dentro}</draw:text-box></draw:frame>'

    def hoja(n: int, titulo: str, bl: list[tuple[str, str]]) -> str:
        otro = lambda k, s: f'<text:p text:style-name="X">{_runs(s)}</text:p>'      # noqa: E731
        return (f'<draw:page draw:name="{n}" draw:master-page-name="M">'
                + caja(1.1 if bl else 5.5, 2.6, "T", f'<text:p text:style-name="T">{_runs(titulo)}</text:p>')
                + (caja(4.2, 10.3, "X", _listas(bl, otro)) if bl else "") + "</draw:page>")
    estilos = _LETRA + _LISTAS + '<style:style style:name="C" style:family="graphic"><style:graphic-properties draw:stroke="none" draw:fill="none"/></style:style>' \
        '<style:style style:name="T" style:family="paragraph"><style:text-properties fo:font-size="36pt" fo:font-weight="bold"/></style:style>' \
        '<style:style style:name="X" style:family="paragraph"><style:paragraph-properties fo:margin-bottom="0.3cm"/><style:text-properties fo:font-size="22pt"/></style:style>'
    maestro = _XML + f'<office:document-styles {_NS}><office:automatic-styles><style:page-layout style:name="L"><style:page-layout-properties fo:page-width="28cm" fo:page-height="15.75cm" ' \
        'fo:margin-top="0cm" fo:margin-bottom="0cm" fo:margin-left="0cm" fo:margin-right="0cm" style:print-orientation="landscape"/></style:page-layout></office:automatic-styles>' \
        '<office:master-styles><style:master-page style:name="M" style:page-layout-name="L"/></office:master-styles></office:document-styles>'
    _odf(ruta, "presentation", estilos, "".join(hoja(n, t, b) for n, (t, b) in enumerate(dias or [("", [])], 1)), [("styles.xml", maestro)])


ESCRIBIR = {".docx": docx, ".xlsx": xlsx, ".odt": odt, ".ods": ods, ".odp": odp}
