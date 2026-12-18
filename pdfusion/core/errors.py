"""Errores con mensajes pensados para mostrarse directamente al usuario."""


class PdfFusionError(Exception):
    """Error base de la aplicación."""


class InvalidPdfError(PdfFusionError):
    """El archivo no es un PDF válido o está dañado."""


class PasswordRequiredError(PdfFusionError):
    """El PDF está cifrado y la operación no admite contraseña."""


class IncorrectPasswordError(PdfFusionError):
    """La contraseña proporcionada no permite abrir el PDF."""


class PageRangeError(PdfFusionError):
    """El rango de páginas no es válido."""


class OutputPathError(PdfFusionError):
    """La ruta de salida no es válida."""


class SignatureError(PdfFusionError):
    """La firma o el certificado no son válidos."""
