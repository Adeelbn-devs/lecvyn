"""Text extraction for uploaded study resources."""
import io

from pypdf import PdfReader

from . import config


def _ocr_pdf_pages(file_data: bytes, page_numbers: list[int]) -> dict[int, str]:
    try:
        import pymupdf
        import pytesseract
        from PIL import Image
    except ImportError as error:
        raise RuntimeError(
            "Scanned PDF OCR needs the packages in requirements.txt. "
            "Install them with: pip install -r requirements.txt"
        ) from error

    extracted = {}
    try:
        with pymupdf.open(stream=file_data, filetype="pdf") as document:
            for page_number in page_numbers:
                pixmap = document[page_number].get_pixmap(
                    matrix=pymupdf.Matrix(2, 2),
                    alpha=False,
                )
                with Image.open(io.BytesIO(pixmap.tobytes("png"))) as image:
                    extracted[page_number] = pytesseract.image_to_string(
                        image,
                        lang=config.OCR_LANG,
                    ).strip()
    except pytesseract.TesseractNotFoundError as error:
        raise RuntimeError(
            "Tesseract OCR is not installed or is not on PATH. Install Tesseract OCR, "
            "then restart the app."
        ) from error
    except pytesseract.TesseractError as error:
        raise RuntimeError(
            f"Tesseract OCR failed. Check that OCR_LANG={config.OCR_LANG!r} is installed. "
            f"Details: {error}"
        ) from error
    return extracted


def _extract_pdf_text(file_data: bytes) -> str:
    pages = PdfReader(io.BytesIO(file_data)).pages
    page_texts = [(page.extract_text() or "").strip() for page in pages]
    pages_needing_ocr = [
        page_number
        for page_number, text in enumerate(page_texts)
        if not text
    ]

    if pages_needing_ocr:
        page_texts_by_number = _ocr_pdf_pages(file_data, pages_needing_ocr)
        for page_number, text in page_texts_by_number.items():
            page_texts[page_number] = text

    return "\n\n".join(text for text in page_texts if text).strip()


def extract_resource_text(filename: str, file_data: bytes) -> str:
    if filename.lower().endswith(".pdf"):
        return _extract_pdf_text(file_data)
    if filename.lower().endswith(".txt"):
        return file_data.decode("utf-8-sig").strip()
    raise ValueError("Only PDF and TXT documents are supported.")
