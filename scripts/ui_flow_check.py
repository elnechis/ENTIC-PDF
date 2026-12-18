"""Prueba de humo de la interfaz: usa cada herramienta con archivos reales.

No sustituye a las pruebas unitarias; sirve para comprobar que la ventana,
los workers y los estados visuales funcionan de extremo a extremo.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from pdfusion.app import create_application
from pdfusion.core import normalize_signature_image
from pdfusion.ui.main_window import MainWindow
from tests.conftest import (
    make_image_heavy_pdf,
    make_text_pdf,
    make_transparent_signature_png,
)


def wait_until(app: QApplication, condition, timeout: float = 30.0) -> None:
    start = time.monotonic()
    while not condition():
        app.processEvents()
        time.sleep(0.02)
        if time.monotonic() - start > timeout:
            raise TimeoutError("La tarea de interfaz no terminó a tiempo")
    for _ in range(3):
        app.processEvents()


def main() -> int:
    work = ROOT / ".tmp" / "ui-flow"
    work.mkdir(parents=True, exist_ok=True)
    shots = ROOT / ".tmp" / "shots-dynamic"
    shots.mkdir(parents=True, exist_ok=True)
    pdf1 = make_text_pdf(work / "contrato.pdf", pages=3, label="Contrato")
    pdf2 = make_text_pdf(work / "anexo.pdf", pages=2, label="Anexo")
    image_pdf = make_image_heavy_pdf(work / "imagenes.pdf")
    pfx = ROOT / ".tmp" / "signproto" / "cert.pfx"
    if not pfx.exists():
        print("Falta el certificado de prueba .tmp/signproto/cert.pfx")
        return 2

    warnings: list[tuple[str, str]] = []
    original_warning = QMessageBox.warning
    original_critical = QMessageBox.critical
    QMessageBox.warning = staticmethod(  # type: ignore[assignment]
        lambda parent, title, text, *args, **kwargs: warnings.append((title, text))
        or QMessageBox.StandardButton.Ok
    )
    QMessageBox.critical = staticmethod(  # type: ignore[assignment]
        lambda parent, title, text, *args, **kwargs: warnings.append((title, text))
        or QMessageBox.StandardButton.Ok
    )

    app = create_application(sys.argv[:1])
    window = MainWindow()
    window.show()
    app.processEvents()
    try:
        # ------------------------------------------------------------------ unir
        merge = window._pages[0]
        window._select_page(0)
        merge._add_paths([str(pdf1), str(pdf2)])
        wait_until(app, lambda: len(merge._files) == 2 and bool(merge.output_field.text()))
        merge.output_field.setText(str(work / "unido-ui.pdf"))
        app.processEvents()
        window.grab().save(str(shots / "01-unir-lleno.png"))
        merge.action_bar.button.click()
        wait_until(app, lambda: not merge._busy and merge.result_card.isVisible())
        assert (work / "unido-ui.pdf").exists()
        app.processEvents()
        window.grab().save(str(shots / "01-unir-resultado.png"))
        print("OK unir")

        # --------------------------------------------------------------- dividir
        split = window._pages[1]
        window._select_page(1)
        split.file_field.set_path(str(pdf1))
        app.processEvents()
        split.ranges_edit.setText("1, 3")
        app.processEvents()
        window.grab().save(str(shots / "02-dividir-lleno.png"))
        split.action_bar.button.click()
        wait_until(app, lambda: not split._busy and split.result_card.isVisible())
        assert len(list(work.glob("contrato_seleccion*.pdf"))) == 1
        app.processEvents()
        window.grab().save(str(shots / "02-dividir-resultado.png"))
        print("OK dividir")

        # ----------------------------------------------------------------- firmar
        sign = window._pages[2]
        window._select_page(2)
        sign.file_field.set_path(str(pdf1))
        wait_until(app, lambda: sign.placement.has_page())
        raw_signature = make_transparent_signature_png()
        sign.canvas.set_image_png(normalize_signature_image(raw_signature))
        wait_until(app, lambda: sign._signature_png is not None)
        sign.output_field.setText(str(work / "firmado-ui.pdf"))
        sign.remember_check.setChecked(True)
        app.processEvents()
        sign.scroll_area.verticalScrollBar().setValue(240)
        app.processEvents()
        window.grab().save(str(shots / "03-firmar-lleno.png"))
        sign.action_bar.button.click()
        wait_until(app, lambda: not sign._busy and sign.result_card.isVisible())
        assert (work / "firmado-ui.pdf").exists()
        app.processEvents()
        sign.scroll_area.verticalScrollBar().setValue(0)
        app.processEvents()
        window.grab().save(str(shots / "03-firmar-resultado.png"))
        print("OK firmar visual")

        # ------------------------------------------------- firma con certificado
        sign.tabs.setCurrentIndex(1)
        app.processEvents()
        sign.cert_field.setText(str(pfx))
        sign.cert_password.edit.setText("clave123")
        sign.signer_name_edit.setText("Ana Perez")
        sign.reason_edit.setText("Aprobación de prueba")
        sign.output_field.setText(str(work / "firmado-cert-ui.pdf"))
        app.processEvents()
        sign.scroll_area.verticalScrollBar().setValue(220)
        app.processEvents()
        window.grab().save(str(shots / "03-firmar-cert-lleno.png"))
        sign.action_bar.button.click()
        wait_until(app, lambda: not sign._busy and sign.result_card.isVisible())
        assert (work / "firmado-cert-ui.pdf").exists()
        print("OK firmar certificado")

        # ---------------------------------------------------------------- desbloquear
        from pypdf import PdfWriter

        encrypted = work / "protegido.pdf"
        writer = PdfWriter(clone_from=str(pdf1))
        writer.encrypt(user_password="secreto", owner_password="admin", algorithm="AES-256")
        with open(encrypted, "wb") as handle:
            writer.write(handle)
        unlock = window._pages[3]
        window._select_page(3)
        unlock.file_field.set_path(str(encrypted))
        wait_until(app, lambda: unlock._summary is not None and unlock._summary.locked)
        unlock.password_field.edit.setText("secreto")
        unlock.output_field.setText(str(work / "desbloqueado-ui.pdf"))
        app.processEvents()
        window.grab().save(str(shots / "04-desbloquear-lleno.png"))
        unlock.action_bar.button.click()
        wait_until(app, lambda: not unlock._busy and unlock.result_card.isVisible())
        assert (work / "desbloqueado-ui.pdf").exists()
        app.processEvents()
        window.grab().save(str(shots / "04-desbloquear-resultado.png"))
        print("OK desbloquear")

        # ---------------------------------------------------------------- comprimir
        compress = window._pages[4]
        window._select_page(4)
        compress.file_field.set_path(str(image_pdf))
        wait_until(app, lambda: compress._summary is not None)
        compress.output_field.setText(str(work / "comprimido-ui.pdf"))
        app.processEvents()
        window.grab().save(str(shots / "05-comprimir-lleno.png"))
        compress.action_bar.button.click()
        wait_until(app, lambda: not compress._busy and compress.result_card.isVisible())
        output = work / "comprimido-ui.pdf"
        assert output.exists()
        assert output.stat().st_size < image_pdf.stat().st_size
        compress.scroll_area.verticalScrollBar().setValue(0)
        app.processEvents()
        window.grab().save(str(shots / "05-comprimir-resultado.png"))
        print("OK comprimir")

        if warnings:
            print("Avisos durante el recorrido:")
            for title, text in warnings:
                print(f"  - {title}: {text}")
            return 1
        print("Recorrido completo sin avisos.")
        return 0
    finally:
        QMessageBox.warning = original_warning
        QMessageBox.critical = original_critical
        window.close()


if __name__ == "__main__":
    raise SystemExit(main())
