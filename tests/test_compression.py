from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest

from pdfusion.core import (
    PasswordRequiredError,
    PdfFusionError,
    compress_pdf,
    resolve_compression_profile,
)
from pypdf import PdfWriter


def test_lossless_compression_is_never_larger(sample_pdf: Path, tmp_path: Path) -> None:
    output = tmp_path / "ligera.pdf"
    result = compress_pdf(sample_pdf, output, "light")
    assert output.exists()
    assert result.input_size == sample_pdf.stat().st_size
    assert result.output_size == output.stat().st_size
    assert result.output_size <= result.input_size
    assert "Muestra" in pymupdf.open(output)[0].get_text()


def test_balanced_compression_reduces_image_pdf(
    image_pdf: Path, tmp_path: Path
) -> None:
    output = tmp_path / "equilibrada.pdf"
    result = compress_pdf(image_pdf, output, "balanced")
    assert output.exists()
    assert result.output_size < result.input_size
    assert result.details["percent_saved"] > 5
    with pymupdf.open(output) as document:
        assert document.page_count == 1
        assert "Informe con imagen" in document[0].get_text()


def test_strong_compression_is_smaller_than_balanced(
    image_pdf: Path, tmp_path: Path
) -> None:
    balanced = compress_pdf(image_pdf, tmp_path / "equilibrada.pdf", "balanced")
    strong = compress_pdf(image_pdf, tmp_path / "fuerte.pdf", "strong")
    assert strong.output_size <= balanced.output_size
    assert strong.input_size == image_pdf.stat().st_size


def test_custom_profile_values(image_pdf: Path, tmp_path: Path) -> None:
    output = tmp_path / "personalizada.pdf"
    result = compress_pdf(
        image_pdf, output, "custom", dpi=90, quality=50, grayscale=True
    )
    assert output.exists()
    assert result.output_size <= result.input_size
    assert result.details["profile"] == "custom"


def test_custom_profile_validation() -> None:
    with pytest.raises(PdfFusionError):
        resolve_compression_profile("custom", dpi=20)
    with pytest.raises(PdfFusionError):
        resolve_compression_profile("custom", quality=5)
    with pytest.raises(PdfFusionError):
        resolve_compression_profile("desconocido")
    profile = resolve_compression_profile("custom", dpi=120, quality=70, grayscale=True)
    assert profile.dpi == 120 and profile.quality == 70 and profile.grayscale


def test_compression_rejects_same_path(sample_pdf: Path) -> None:
    with pytest.raises(PdfFusionError):
        compress_pdf(sample_pdf, sample_pdf, "balanced")


def test_compression_rejects_encrypted_pdf(sample_pdf: Path, tmp_path: Path) -> None:
    protected = tmp_path / "protegido.pdf"
    writer = PdfWriter(clone_from=str(sample_pdf))
    writer.encrypt(user_password="secreto", owner_password="admin", algorithm="AES-256")
    with open(protected, "wb") as handle:
        writer.write(handle)
    with pytest.raises(PasswordRequiredError):
        compress_pdf(protected, tmp_path / "salida.pdf", "balanced")


def test_output_is_not_left_behind_on_invalid_input(tmp_path: Path) -> None:
    fake = tmp_path / "falso.pdf"
    fake.write_text("no es pdf", encoding="utf-8")
    with pytest.raises(PdfFusionError):
        compress_pdf(fake, tmp_path / "salida.pdf", "light")
    assert not (tmp_path / "salida.pdf").exists()
