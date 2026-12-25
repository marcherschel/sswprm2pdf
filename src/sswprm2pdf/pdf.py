"""A minimal streaming PDF writer: one full-page JPEG per page.

Pages are written as they are added, so memory use stays at one page.
"""

from __future__ import annotations

import io
from typing import BinaryIO

from PIL import Image

PT_PER_MM = 72 / 25.4


def _text(value: str) -> bytes:
    """PDF text string as UTF-16BE hex (safe for any characters)."""
    return b"<FEFF" + value.encode("utf-16-be").hex().upper().encode() + b">"


class PdfWriter:
    def __init__(self, fp: BinaryIO, title: str | None = None):
        self._fp = fp
        self._offsets: dict[int, int] = {}
        self._page_ids: list[int] = []
        self._next_id = 3  # 1 = catalog, 2 = page tree
        self._title = title
        self._write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")

    def _write(self, data: bytes) -> None:
        self._fp.write(data)

    def _alloc(self) -> int:
        self._next_id += 1
        return self._next_id - 1

    def _obj(self, obj_id: int, body: bytes, stream: bytes | None = None) -> None:
        self._offsets[obj_id] = self._fp.tell()
        self._write(b"%d 0 obj\n" % obj_id + body)
        if stream is not None:
            self._write(b"\nstream\n" + stream + b"\nendstream")
        self._write(b"\nendobj\n")

    def add_jpeg_page(self, jpeg: bytes, px_size: tuple[int, int], width_mm: float, height_mm: float) -> None:
        w_pt, h_pt = width_mm * PT_PER_MM, height_mm * PT_PER_MM
        img_id, content_id, page_id = self._alloc(), self._alloc(), self._alloc()
        self._obj(
            img_id,
            b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB "
            b"/BitsPerComponent 8 /Filter /DCTDecode /Length %d >>" % (px_size[0], px_size[1], len(jpeg)),
            jpeg,
        )
        content = b"q %.4f 0 0 %.4f 0 0 cm /Im0 Do Q" % (w_pt, h_pt)
        self._obj(content_id, b"<< /Length %d >>" % len(content), content)
        self._obj(
            page_id,
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.4f %.4f] "
            b"/Resources << /XObject << /Im0 %d 0 R >> >> /Contents %d 0 R >>"
            % (w_pt, h_pt, img_id, content_id),
        )
        self._page_ids.append(page_id)

    def add_image_page(self, image: Image.Image, width_mm: float, height_mm: float, quality: int = 88) -> None:
        buf = io.BytesIO()
        image.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
        self.add_jpeg_page(buf.getvalue(), image.size, width_mm, height_mm)

    def close(self) -> None:
        kids = b" ".join(b"%d 0 R" % i for i in self._page_ids)
        self._obj(2, b"<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, len(self._page_ids)))
        self._obj(1, b"<< /Type /Catalog /Pages 2 0 R >>")
        info_id = None
        if self._title:
            info_id = self._alloc()
            self._obj(info_id, b"<< /Title %s /Producer (sswprm2pdf) >>" % _text(self._title))
        size = self._next_id
        xref = self._fp.tell()
        self._write(b"xref\n0 %d\n0000000000 65535 f \n" % size)
        for i in range(1, size):
            self._write(b"%010d 00000 n \n" % self._offsets[i])
        trailer = b"<< /Size %d /Root 1 0 R" % size
        if info_id:
            trailer += b" /Info %d 0 R" % info_id
        self._write(b"trailer\n" + trailer + b" >>\nstartxref\n%d\n%%%%EOF\n" % xref)

    def __enter__(self) -> "PdfWriter":
        return self

    def __exit__(self, exc_type, *_) -> None:
        if exc_type is None:
            self.close()
