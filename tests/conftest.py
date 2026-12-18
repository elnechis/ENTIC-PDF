from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import BestAvailableEncryption, pkcs12
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas


def make_text_pdf(path: Path, pages: int = 3, label: str = "Documento") -> Path:
    pdf = canvas.Canvas(str(path), pageCompression=1)
    for number in range(1, pages + 1):
        pdf.setFont("Helvetica-Bold", 20)
        pdf.drawString(72, 740, f"{label} - pagina {number}")
        pdf.setFont("Helvetica", 12)
        pdf.drawString(72, 700, f"Contenido de prueba {number} / {pages}")
        pdf.drawString(72, 680, "PDFusion suite de escritorio")
        pdf.showPage()
    pdf.save()
    return path


def make_image_heavy_pdf(path: Path) -> Path:
    """PDF con una imagen grande y ruidosa para probar la compresión con pérdida."""

    import random

    import pymupdf

    random.seed(1234)
    width, height = 1800, 1200
    image = Image.new("RGB", (width, height), (235, 240, 250))
    draw = ImageDraw.Draw(image)
    for index in range(120):
        x = random.randrange(0, width - 80)
        y = random.randrange(0, height - 80)
        radius = random.randrange(20, 90)
        color = (
            random.randrange(0, 256),
            random.randrange(0, 256),
            random.randrange(0, 256),
        )
        draw.ellipse((x, y, x + radius, y + radius), fill=color)
    noise = Image.effect_noise((width, height), 70).convert("RGB")
    image = Image.blend(image, noise, 0.35)
    buffer = __import__("io").BytesIO()
    image.save(buffer, format="JPEG", quality=95)
    data = buffer.getvalue()

    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((48, 50), "Informe con imagen de alta resolucion", fontsize=14)
    page.insert_image(pymupdf.Rect(36, 90, 576, 450), stream=data)
    doc.save(path, deflate=True)
    doc.close()
    return path


def make_transparent_signature_png() -> bytes:
    """Firma sintética: rectángulo rojo con una marca verde arriba a la izquierda."""

    import io

    image = Image.new("RGBA", (400, 160), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, 399, 159), radius=28, fill=(220, 30, 40, 255))
    draw.rectangle((0, 0, 99, 79), fill=(20, 180, 70, 255))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def sample_pdf(tmp_path: Path) -> Path:
    return make_text_pdf(tmp_path / "muestra.pdf", pages=3, label="Muestra")


@pytest.fixture
def second_pdf(tmp_path: Path) -> Path:
    return make_text_pdf(tmp_path / "anexo.pdf", pages=2, label="Anexo")


@pytest.fixture
def image_pdf(tmp_path: Path) -> Path:
    return make_image_heavy_pdf(tmp_path / "imagenes.pdf")


@pytest.fixture(scope="session")
def certificate_material(tmp_path_factory: pytest.TempPathFactory) -> dict[str, object]:
    folder = tmp_path_factory.mktemp("certificado")
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, "Ana Perez"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "PDFusion Pruebas"),
            x509.NameAttribute(NameOID.COUNTRY_NAME, "CO"),
        ]
    )
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=365))
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.EMAIL_PROTECTION]), critical=False
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    pfx_path = folder / "ana.pfx"
    pfx_path.write_bytes(
        pkcs12.serialize_key_and_certificates(
            b"Ana Perez",
            key,
            cert,
            None,
            BestAvailableEncryption(b"clave-segura"),
        )
    )
    pem_path = folder / "ana.pem"
    pem_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return {
        "pfx": pfx_path,
        "password": "clave-segura",
        "pem": pem_path,
        "cert": cert,
    }
