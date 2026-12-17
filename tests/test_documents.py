import io

from lecvyn import documents


class FakePdfPage:
    def __init__(self, text):
        self.text = text

    def extract_text(self):
        return self.text


class FakePdfReader:
    pages = [
        FakePdfPage("Computer Networks syllabus"),
        FakePdfPage(""),
        FakePdfPage(None),
    ]

    def __init__(self, file_stream):
        self.file_stream = file_stream


def test_scanned_pdf_pages_are_ocrd_and_combined_with_selectable_text(monkeypatch):
    ocr_calls = []

    def fake_ocr(file_data, page_numbers):
        ocr_calls.append((file_data, page_numbers))
        return {1: "Unit 1: Network models", 2: "Unit 2: Data link layer"}

    monkeypatch.setattr(documents, "PdfReader", FakePdfReader)
    monkeypatch.setattr(documents, "_ocr_pdf_pages", fake_ocr)

    extracted = documents.extract_resource_text("CN Syllabus.PDF", b"pdf bytes")

    assert extracted == (
        "Computer Networks syllabus\n\n"
        "Unit 1: Network models\n\n"
        "Unit 2: Data link layer"
    )
    assert ocr_calls == [(b"pdf bytes", [1, 2])]


def test_text_pdf_does_not_require_ocr(monkeypatch):
    monkeypatch.setattr(
        documents,
        "PdfReader",
        lambda file_stream: type(
            "Reader",
            (),
            {"pages": [FakePdfPage("Selectable PDF content")]},
        )(),
    )

    def fail_if_called(*args):
        raise AssertionError("OCR should not run for pages with selectable text")

    monkeypatch.setattr(documents, "_ocr_pdf_pages", fail_if_called)

    assert documents.extract_resource_text("notes.pdf", b"pdf bytes") == "Selectable PDF content"


def test_image_only_pdf_is_rendered_and_sent_to_local_ocr(monkeypatch):
    import pymupdf
    import pytesseract
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (500, 100), "white")
    ImageDraw.Draw(image).text((10, 30), "Unit 1: Network models", fill="black")
    image_bytes = io.BytesIO()
    image.save(image_bytes, format="PNG")

    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_image(page.rect, stream=image_bytes.getvalue())
    pdf_bytes = pdf.tobytes()
    pdf.close()

    ocr_calls = []

    def fake_image_to_string(rendered_image, lang):
        ocr_calls.append((rendered_image.size, lang))
        return "Unit 1: Network models"

    monkeypatch.setattr(pytesseract, "image_to_string", fake_image_to_string)

    assert documents.extract_resource_text("scan.pdf", pdf_bytes) == "Unit 1: Network models"
    assert len(ocr_calls) == 1
    assert ocr_calls[0][0][0] > image.width
    assert ocr_calls[0][1] == "eng"


def test_txt_extraction_is_unchanged():
    assert documents.extract_resource_text("notes.txt", b"\xef\xbb\xbf  Unit 1  ") == "Unit 1"
