"""Unir, dividir, inspeccionar, renderizar y desbloquear PDF."""

from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

import pymupdf
from pypdf import PasswordType, PdfReader, PdfWriter
from pypdf.errors import DependencyError, PdfReadError

from .errors import (
    IncorrectPasswordError,
    InvalidPdfError,
    OutputPathError,
    PageRangeError,
    PasswordRequiredError,
    PdfFusionError,
)
from .provenance import mark_pdf_document, mark_pdf_file
from .utils import (
    atomic_output,
    clean_file_stem,
    unique_path,
    validate_input_pdf,
    validate_output_pdf,
)


@dataclass(frozen=True)
class PdfInfo:
    """Resumen ligero de un PDF para mostrarlo en la interfaz."""

    path: Path
    pages: int
    encrypted: bool
    locked: bool
    title: str
    file_size: int


@dataclass(frozen=True)
class OperationResult:
    """Resultado común de las herramientas."""

    outputs: tuple[Path, ...]
    pages_processed: int
    message: str
    input_size: int | None = None
    output_size: int | None = None
    details: dict[str, object] = field(default_factory=dict)

    @property
    def output(self) -> Path:
        return self.outputs[0]

    @property
    def saved_bytes(self) -> int:
        if self.input_size is None or self.output_size is None:
            return 0
        return int(self.input_size) - int(self.output_size)


@dataclass(frozen=True)
class PageGroup:
    """Grupo de páginas (0-indexadas) con la etiqueta escrita por el usuario."""

    label: str
    pages: tuple[int, ...]


def _open_pymupdf(path: Path) -> "pymupdf.Document":
    try:
        doc = pymupdf.open(path)
    except Exception as exc:
        raise InvalidPdfError(
            f"No se pudo abrir «{path.name}» como PDF. Puede estar dañado."
        ) from exc
    if not doc.is_pdf:
        doc.close()
        raise InvalidPdfError(f"«{path.name}» no es un archivo PDF.")
    return doc


def _is_encrypted_pdf(source: Path) -> bool:
    """Detecta cifrado incluso cuando la contraseña de usuario está vacía.

    PyMuPDF abre automáticamente los PDF cifrados solo con contraseña de
    propietario y en ese caso ``needs_pass`` e ``is_encrypted`` son falsos;
    pypdf sí informa correctamente de que el documento está cifrado.
    """

    try:
        return bool(PdfReader(str(source)).is_encrypted)
    except Exception:
        return False


def get_pdf_info(
    path: str | os.PathLike[str], password: str | None = None
) -> PdfInfo:
    """Lee número de páginas, cifrado y metadatos básicos."""

    source = validate_input_pdf(path)
    doc = _open_pymupdf(source)
    try:
        locked = bool(doc.needs_pass)
        encrypted = locked or _is_encrypted_pdf(source)
        if locked and password is not None:
            if not doc.authenticate(password):
                raise IncorrectPasswordError(
                    "La contraseña no es correcta. Inténtalo de nuevo."
                )
            locked = False
        if locked:
            return PdfInfo(
                path=source,
                pages=0,
                encrypted=True,
                locked=True,
                title=source.stem,
                file_size=source.stat().st_size,
            )
        meta = doc.metadata or {}
        return PdfInfo(
            path=source,
            pages=doc.page_count,
            encrypted=encrypted,
            locked=False,
            title=(meta.get("title") or source.stem).strip(),
            file_size=source.stat().st_size,
        )
    except PdfFusionError:
        raise
    except Exception as exc:
        raise InvalidPdfError(f"No se pudo leer «{source.name}»: {exc}") from exc
    finally:
        doc.close()


def has_pdf_signatures(path: str | os.PathLike[str]) -> bool:
    """Indica si el PDF contiene campos de firma digital existentes."""

    source = validate_input_pdf(path)
    try:
        doc = _open_pymupdf(source)
        try:
            if doc.get_sigflags() >= 0:
                return True
        finally:
            doc.close()
    except PdfFusionError:
        pass
    try:
        reader = PdfReader(str(source))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                pass
        fields = reader.get_fields() or {}
        return any(str(field.get("/FT", "")) == "/Sig" for field in fields.values())
    except Exception:
        return False


def render_page_png(
    path: str | os.PathLike[str],
    page_index: int = 0,
    *,
    password: str | None = None,
    target_width: int = 1100,
) -> bytes:
    """Renderiza una página como PNG (para las vistas previas)."""

    source = validate_input_pdf(path)
    doc = _open_pymupdf(source)
    try:
        if doc.needs_pass:
            if password is None or not doc.authenticate(password):
                raise PasswordRequiredError("Este PDF está protegido con contraseña.")
        if page_index < 0 or page_index >= doc.page_count:
            raise PageRangeError("La página solicitada no existe.")
        page = doc.load_page(page_index)
        width = max(float(page.rect.width), 1.0)
        zoom = max(float(target_width), 100.0) / width
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        return pix.tobytes("png")
    finally:
        doc.close()


def merge_pdfs(
    input_paths: Sequence[str | os.PathLike[str]],
    output_path: str | os.PathLike[str],
) -> OperationResult:
    """Une dos o más PDF en el orden indicado."""

    if not input_paths:
        raise PdfFusionError("Añade al menos un PDF para unir.")
    inputs = [validate_input_pdf(item) for item in input_paths]
    output = validate_output_pdf(output_path, input_paths=tuple(inputs))

    merged = pymupdf.open()
    total_pages = 0
    first_meta: dict[str, str] | None = None
    toc: list[list[object]] = []
    try:
        for index, source in enumerate(inputs):
            doc = _open_pymupdf(source)
            try:
                if doc.needs_pass:
                    raise PasswordRequiredError(
                        f"«{source.name}» está protegido con contraseña. "
                        "Quítale la contraseña antes de unirlo."
                    )
                if first_meta is None:
                    first_meta = doc.metadata or {}
                try:
                    for entry in doc.get_toc(simple=True):
                        if len(entry) >= 3 and isinstance(entry[2], int) and entry[2] > 0:
                            level = int(entry[0])
                            title = str(entry[1])
                            toc.append([level, title, entry[2] + total_pages])
                except Exception:
                    pass
                merged.insert_pdf(doc)
                total_pages += doc.page_count
            finally:
                doc.close()
        if total_pages == 0:
            raise InvalidPdfError("Los archivos seleccionados no contienen páginas.")
        if first_meta:
            merged.set_metadata(first_meta)
        if toc:
            try:
                merged.set_toc(toc)
            except Exception:
                pass
        mark_pdf_document(merged, "merge")
        with atomic_output(output) as temp_path:
            merged.save(
                temp_path,
                garbage=3,
                deflate=True,
                deflate_images=True,
                deflate_fonts=True,
                clean=True,
            )
    finally:
        merged.close()

    size = output.stat().st_size
    return OperationResult(
        outputs=(output,),
        pages_processed=total_pages,
        message=f"Se unieron {len(inputs)} archivos en un PDF de {total_pages} páginas.",
        input_size=sum(item.stat().st_size for item in inputs),
        output_size=size,
    )


_RANGE_TOKEN = re.compile(r"^(\d+)(?:\s*-\s*(\d+))?$")


def parse_page_ranges(spec: str, page_count: int) -> list[PageGroup]:
    """Interpreta «1-3, 5, 8-10» y devuelve grupos de páginas 0-indexadas."""

    if page_count <= 0:
        raise PageRangeError("El PDF no tiene páginas.")
    text = (spec or "").strip()
    if not text:
        raise PageRangeError("Escribe las páginas que quieres usar. Ejemplo: 1-3, 5.")
    if text.casefold() in {"todas", "todos", "todo", "*"}:
        return [PageGroup("todas", tuple(range(page_count)))]

    groups: list[PageGroup] = []
    for raw_part in re.split(r"[,;]", text):
        part = raw_part.strip()
        if not part:
            raise PageRangeError("Hay un elemento vacío en la lista de páginas.")
        match = _RANGE_TOKEN.match(part)
        if not match:
            raise PageRangeError(
                f"«{part}» no es un rango válido. Usa números y guiones: 1-3, 5."
            )
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) is not None else start
        if start < 1 or end < 1:
            raise PageRangeError("Las páginas empiezan en 1.")
        if start > page_count or end > page_count:
            raise PageRangeError(
                f"El PDF tiene {page_count} páginas; el rango «{part}» se sale del documento."
            )
        if start <= end:
            pages = tuple(range(start - 1, end))
        else:
            pages = tuple(range(start - 1, end - 2, -1))
        groups.append(PageGroup(part.replace(" ", ""), pages))
    return groups


def _write_selected_pages(
    source_doc: "pymupdf.Document",
    pages: Iterable[int],
    destination: Path,
) -> None:
    selected = list(pages)
    if not selected:
        raise PageRangeError("No hay páginas seleccionadas.")
    out_doc = pymupdf.open()
    try:
        for page_index in selected:
            out_doc.insert_pdf(
                source_doc, from_page=page_index, to_page=page_index, links=True
            )
        meta = source_doc.metadata or {}
        if meta:
            out_doc.set_metadata(meta)
        mark_pdf_document(out_doc, "split")
        with atomic_output(destination) as temp_path:
            out_doc.save(
                temp_path,
                garbage=3,
                deflate=True,
                deflate_images=True,
                deflate_fonts=True,
            )
    finally:
        out_doc.close()


def split_pdf(
    input_path: str | os.PathLike[str],
    output_dir: str | os.PathLike[str],
    base_name: str,
    *,
    mode: str = "selection",
    ranges: str = "",
) -> OperationResult:
    """Divide un PDF en una selección, por páginas o por rangos.

    ``mode`` admite ``"selection"`` (un PDF con las páginas indicadas),
    ``"each_page"`` (un PDF por página) y ``"ranges"`` (un PDF por cada
    grupo separado por comas).
    """

    if mode not in {"selection", "each_page", "ranges"}:
        raise PdfFusionError("Modo de división desconocido.")
    source = validate_input_pdf(input_path)
    folder = Path(output_dir).expanduser()
    if folder.exists() and not folder.is_dir():
        raise OutputPathError("La ruta de salida debe ser una carpeta.")
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise OutputPathError(f"No se pudo crear la carpeta de salida: {exc}") from exc
    stem = clean_file_stem(base_name)

    doc = _open_pymupdf(source)
    created: list[Path] = []
    try:
        if doc.needs_pass:
            raise PasswordRequiredError(
                f"«{source.name}» está protegido con contraseña. "
                "Quítale la contraseña antes de dividirlo."
            )
        total_pages = doc.page_count
        if total_pages == 0:
            raise InvalidPdfError("El PDF no contiene páginas.")

        planned: list[tuple[str, list[int]]] = []
        if mode == "selection":
            groups = parse_page_ranges(ranges, total_pages)
            selected = [page for group in groups for page in group.pages]
            planned.append((f"{stem}_seleccion", selected))
        elif mode == "each_page":
            for index in range(total_pages):
                planned.append((f"{stem}_pagina_{index + 1:03d}", [index]))
        else:
            groups = parse_page_ranges(ranges, total_pages)
            planned = [
                (f"{stem}_paginas_{group.label}", list(group.pages))
                for group in groups
            ]

        pages_processed = 0
        for planned_stem, pages in planned:
            destination = unique_path(folder, planned_stem)
            _write_selected_pages(doc, pages, destination)
            created.append(destination)
            pages_processed += len(pages)
    except Exception:
        for path in created:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    finally:
        doc.close()

    if mode == "selection":
        message = (
            f"Se extrajeron {pages_processed} páginas en un solo PDF."
        )
    elif mode == "each_page":
        message = f"Se creó un PDF por cada una de las {pages_processed} páginas."
    else:
        message = f"Se crearon {len(created)} archivos PDF a partir de los rangos."
    return OperationResult(
        outputs=tuple(created),
        pages_processed=pages_processed,
        message=message,
        input_size=source.stat().st_size,
        output_size=sum(path.stat().st_size for path in created),
    )


def remove_password(
    input_path: str | os.PathLike[str],
    password: str,
    output_path: str | os.PathLike[str],
) -> OperationResult:
    """Elimina el cifrado de un PDF tras autenticarlo con su contraseña."""

    source = validate_input_pdf(input_path)
    output = validate_output_pdf(output_path, input_paths=(source,))
    try:
        reader = PdfReader(str(source))
    except PdfReadError as exc:
        raise InvalidPdfError(f"«{source.name}» no es un PDF válido o está dañado.") from exc
    except Exception as exc:
        raise InvalidPdfError(f"No se pudo abrir «{source.name}»: {exc}") from exc

    encrypted = bool(reader.is_encrypted)
    if encrypted:
        try:
            result = reader.decrypt(password or "")
        except (DependencyError, NotImplementedError) as exc:
            raise PdfFusionError(
                "Este PDF usa un método de cifrado que no se puede procesar."
            ) from exc
        except Exception as exc:
            raise IncorrectPasswordError(
                "La contraseña no es correcta. Inténtalo de nuevo."
            ) from exc
        if result == PasswordType.NOT_DECRYPTED or not result:
            raise IncorrectPasswordError(
                "La contraseña no es correcta. Inténtalo de nuevo."
            )
    try:
        pages = len(reader.pages)
    except Exception as exc:
        if encrypted:
            raise IncorrectPasswordError(
                "No se pudo descifrar el documento con esa contraseña."
            ) from exc
        raise InvalidPdfError(f"No se pudieron leer las páginas de «{source.name}».") from exc
    if pages == 0:
        raise InvalidPdfError("El PDF no contiene páginas.")

    try:
        with atomic_output(output) as temp_path:
            if encrypted:
                writer = PdfWriter(clone_from=reader)
                writer.write(str(temp_path))
            else:
                shutil.copyfile(source, temp_path)
            mark_pdf_file(temp_path, "unlock")
    except PdfFusionError:
        raise
    except Exception as exc:
        raise PdfFusionError(f"No se pudo guardar el PDF sin contraseña: {exc}") from exc

    size = output.stat().st_size
    if encrypted:
        message = "Contraseña eliminada. El PDF se guardó sin cifrado."
    else:
        message = "El PDF no estaba protegido; se guardó una copia sin cambios."
    return OperationResult(
        outputs=(output,),
        pages_processed=pages,
        message=message,
        input_size=source.stat().st_size,
        output_size=size,
        details={"was_encrypted": encrypted},
    )
