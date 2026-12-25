import io

import pypdf
import pytest
from PIL import Image

from sswprm2pdf.pdf import PdfWriter


def test_writes_valid_pdf_with_physical_page_sizes():
    buf = io.BytesIO()
    with PdfWriter(buf, title="Grüße – Book") as pdf:
        pdf.add_image_page(Image.new("RGB", (300, 200), "red"), 297, 210)
        pdf.add_image_page(Image.new("RGB", (100, 100), "blue"), 100, 100)

    reader = pypdf.PdfReader(io.BytesIO(buf.getvalue()))
    assert len(reader.pages) == 2
    assert float(reader.pages[0].mediabox.width) == pytest.approx(297 / 25.4 * 72, abs=0.01)
    assert float(reader.pages[0].mediabox.height) == pytest.approx(210 / 25.4 * 72, abs=0.01)
    assert reader.metadata.title == "Grüße – Book"

    image = reader.pages[0].images[0].image
    assert image.size == (300, 200)
    r, g, b = image.convert("RGB").getpixel((150, 100))
    assert r > 200 and g < 50 and b < 50


def test_pdf_not_finalised_on_error():
    buf = io.BytesIO()
    with pytest.raises(RuntimeError):
        with PdfWriter(buf) as pdf:
            pdf.add_image_page(Image.new("RGB", (10, 10)), 10, 10)
            raise RuntimeError("boom")
    assert b"%%EOF" not in buf.getvalue()
