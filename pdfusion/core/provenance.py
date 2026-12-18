"""Marca invisible de procedencia para los PDF creados o editados por ENTIC-PDF.

La marca se guarda en el diccionario de información del PDF (clave
``/ENTICPDF``), además de ``Producer`` y ``Keywords``. No dibuja nada sobre las
páginas ni modifica el contenido visible, y no incluye datos personales del
usuario: solo la versión de la aplicación, la operación realizada, la fecha UTC
y un identificador aleatorio del archivo de salida.

Formato del token::

    ENTIC-PDF/<versión>/<operación>/<uuid>/<fecha-UTC>

La marca es metadatos de procedencia, no un mecanismo DRM: otras herramientas
pueden eliminarla o reescribir el PDF.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import re
import uuid
from pathlib import Path

import pymupdf

from .. import __version__

APP_MARK = "ENTIC-PDF"
MARK_KEYWORD = "ENTIC-PDF:editado"
MARK_INFO_KEY = "ENTICPDF"

_OPERATION_SAFE = re.compile(r"[^A-Za-z0-9_.-]+")


@dataclass(frozen=True)
class PdfProvenance:
    """Datos de la marca invisible incrustada en un PDF."""

    app: str
    version: str
    operation: str
    mark_id: str
    edited_at: str

    @property
    def token(self) -> str:
        return (
            f"{self.app}/{self.version}/{self.operation}/"
            f"{self.mark_id}/{self.edited_at}"
        )


def new_provenance(operation: str) -> PdfProvenance:
    """Crea una marca nueva para una salida concreta."""

    op = _OPERATION_SAFE.sub("_", (operation or "edit").strip()) or "edit"
    edited_at = (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )
    return PdfProvenance(
        app=APP_MARK,
        version=__version__,
        operation=op,
        mark_id=str(uuid.uuid4()),
        edited_at=edited_at,
    )


def _info_xref(doc: "pymupdf.Document") -> int | None:
    kind, value = doc.xref_get_key(-1, "Info")
    if kind != "xref" or not value:
        return None
    try:
        return int(value.split()[0])
    except (TypeError, ValueError):
        return None


def _pdf_string(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return f"({escaped})"


def mark_pdf_document(doc: "pymupdf.Document", operation: str) -> PdfProvenance:
    """Aplica la marca invisible a un documento PyMuPDF abierto antes de guardar."""

    provenance = new_provenance(operation)
    metadata = dict(doc.metadata or {})
    metadata["producer"] = f"{APP_MARK} {__version__}"
    if not str(metadata.get("creator") or "").strip():
        metadata["creator"] = f"{APP_MARK} {__version__}"
    keywords = [
        item.strip()
        for item in str(metadata.get("keywords") or "").split(",")
        if item.strip() and item.strip() != MARK_KEYWORD
    ]
    keywords.append(MARK_KEYWORD)
    metadata["keywords"] = ", ".join(keywords)
    doc.set_metadata(metadata)

    info_xref = _info_xref(doc)
    if info_xref is not None:
        doc.xref_set_key(info_xref, MARK_INFO_KEY, _pdf_string(provenance.token))
    else:  # pragma: no cover - set_metadata normalmente crea /Info
        doc.set_xml_metadata(
            '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
            '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
            '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
            '<rdf:Description rdf:about="" '
            'xmlns:enticpdf="urn:entic-pdf:provenance:1.0">'
            f"<enticpdf:Mark>{provenance.token}</enticpdf:Mark>"
            "</rdf:Description></rdf:RDF></x:xmpmeta>"
            '<?xpacket end="w"?>'
        )
    return provenance


def mark_pdf_file(path: str | Path, operation: str) -> PdfProvenance:
    """Añade la marca a un PDF existente mediante una actualización incremental.

    La actualización incremental conserva las firmas digitales que ya tuviera
    el documento, porque no reescribe las revisiones anteriores.
    """

    target = Path(path)
    doc = pymupdf.open(target)
    try:
        provenance = mark_pdf_document(doc, operation)
        doc.saveIncr()
        return provenance
    finally:
        doc.close()


def _parse_token(raw: str) -> PdfProvenance | None:
    token = raw.strip()
    parts = token.split("/")
    if len(parts) == 4:
        app, version, operation, mark_id = parts
        edited_at = ""
    elif len(parts) == 5:
        app, version, operation, mark_id, edited_at = parts
    else:
        return None
    if app != APP_MARK:
        return None
    return PdfProvenance(
        app=app,
        version=version,
        operation=operation,
        mark_id=mark_id,
        edited_at=edited_at,
    )


def get_pdf_provenance(path: str | Path) -> PdfProvenance | None:
    """Devuelve la marca invisible de un PDF, o ``None`` si no la tiene."""

    try:
        doc = pymupdf.open(Path(path))
    except Exception:
        return None
    try:
        info_xref = _info_xref(doc)
        if info_xref is not None:
            kind, value = doc.xref_get_key(info_xref, MARK_INFO_KEY)
            if kind == "string" and value:
                provenance = _parse_token(value)
                if provenance is not None:
                    return provenance
        xml = doc.get_xml_metadata() or ""
        if "enticpdf:Mark" in xml:
            match = re.search(r"<enticpdf:Mark>([^<]+)</enticpdf:Mark>", xml)
            if match:
                provenance = _parse_token(match.group(1))
                if provenance is not None:
                    return provenance
        metadata = doc.metadata or {}
        if MARK_KEYWORD in str(metadata.get("keywords") or ""):
            return PdfProvenance(
                app=APP_MARK,
                version="",
                operation="",
                mark_id="",
                edited_at="",
            )
        return None
    except Exception:
        return None
    finally:
        doc.close()
