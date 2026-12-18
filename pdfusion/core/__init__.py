"""Operaciones de PDF sin dependencias de la interfaz gráfica."""

from .compression import (
    COMPRESSION_PROFILES,
    CompressionProfile,
    compress_pdf,
    resolve_compression_profile,
)
from .errors import (
    IncorrectPasswordError,
    InvalidPdfError,
    OutputPathError,
    PageRangeError,
    PasswordRequiredError,
    PdfFusionError,
    SignatureError,
)
from .pdf_ops import (
    OperationResult,
    PageGroup,
    PdfInfo,
    get_pdf_info,
    has_pdf_signatures,
    merge_pdfs,
    parse_page_ranges,
    remove_password,
    render_page_png,
    split_pdf,
)
from .provenance import (
    PdfProvenance,
    get_pdf_provenance,
    mark_pdf_document,
    mark_pdf_file,
)
from .signing import (
    VisualPlacement,
    normalize_signature_image,
    sign_pdf_certificate,
    sign_pdf_visual,
)
from .utils import human_size, unique_path

__all__ = [
    "COMPRESSION_PROFILES",
    "CompressionProfile",
    "IncorrectPasswordError",
    "InvalidPdfError",
    "OperationResult",
    "OutputPathError",
    "PageGroup",
    "PageRangeError",
    "PasswordRequiredError",
    "PdfFusionError",
    "PdfInfo",
    "PdfProvenance",
    "SignatureError",
    "VisualPlacement",
    "compress_pdf",
    "get_pdf_info",
    "get_pdf_provenance",
    "has_pdf_signatures",
    "human_size",
    "mark_pdf_document",
    "mark_pdf_file",
    "merge_pdfs",
    "normalize_signature_image",
    "parse_page_ranges",
    "remove_password",
    "render_page_png",
    "resolve_compression_profile",
    "sign_pdf_certificate",
    "sign_pdf_visual",
    "split_pdf",
    "unique_path",
]
