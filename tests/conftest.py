"""Builds small synthetic .sswprm projects that mimic the Saal Design Software format."""

from __future__ import annotations

import io
import shutil
import zipfile

import pytest
from PIL import Image

from sswprm2pdf import archive

COVER_UID = "AAAAAAAA-0000-0000-0000-000000000001"
BOOK_UID = "BBBBBBBB-0000-0000-0000-000000000002"

SVG_HEAD = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<svg version="1.1" viewBox="0 0 {vw} {vh}" width="{wmm}mm" height="{hmm}mm" '
    'preserveAspectRatio="none" {extra} '
    'xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
    'xmlns:ws="http://www.saal-digital.de/photoProductOrderSoftware">\n'
)


def jpeg(color: tuple[int, int, int], size=(60, 40)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "JPEG", quality=95)
    return buf.getvalue()


def cover_svg() -> str:
    # 291 x 216 mm cover: 18 mm spine strip on the left, photo on the front.
    return SVG_HEAD.format(vw=2910, vh=2160, wmm=291, hmm=216, extra='ws:pageType="cover"') + (
        '<defs><clipPath id="c0"><rect x="180" y="0" width="2730" height="2160"/></clipPath></defs>\n'
        '<g><rect x="0" y="0" width="2910" height="2160" style="fill:#ffffff"/>\n'
        '<image x="180" y="0" width="2730" height="2160" xlink:href="../images/red.jpg" '
        'preserveAspectRatio="none" clip-path="url(#c0)"/></g></svg>\n'
    )


def spread_svg(image: str, rotate: bool = False) -> str:
    # 594 x 210 mm spread; photo on the right half, optionally rotated as Saal does.
    transform = ' transform="translate(5940, 0) rotate(90, 0, 0)"' if rotate else ""
    x, y, w, h = ("0", "0", "2100", "2970") if rotate else ("2970", "0", "2970", "2100")
    return SVG_HEAD.format(vw=5940, vh=2100, wmm=594, hmm=210, extra="") + (
        '<defs><clipPath id="c1"><rect x="2970" y="0" width="2970" height="2100"/></clipPath></defs>\n'
        '<g><rect x="0" y="0" width="5940" height="2100" style="fill:#ffffff"/>\n'
        f'<g clip-path="url(#c1)"><image x="{x}" y="{y}" width="{w}" height="{h}" '
        f'xlink:href="../images/{image}" preserveAspectRatio="none"{transform}/></g></g></svg>\n'
    )


PROJECT_XML = f"""<multiProject version="d4.7.386" uid="X">
  <name>Test Book</name>
  <project uid="{COVER_UID}"><numPages>1</numPages></project>
  <project uid="{BOOK_UID}"><numPages>6</numPages></project>
</multiProject>
"""


def write_project(path, prefix: bytes = b"SW") -> None:
    members = {
        "project.xml": PROJECT_XML.encode(),
        "images/red.jpg": jpeg((255, 0, 0)),
        "images/green.jpg": jpeg((0, 255, 0)),
        "images/blue.jpg": jpeg((0, 0, 255)),
        f"{COVER_UID}/0.svg": cover_svg().encode(),
        # deliberately written out of order and with a two-digit name to test numeric sorting
        f"{BOOK_UID}/10.svg": spread_svg("blue.jpg").encode(),
        f"{BOOK_UID}/00.svg": spread_svg("green.jpg").encode(),
        f"{BOOK_UID}/02.svg": spread_svg("red.jpg", rotate=True).encode(),
    }
    with archive.signatures(prefix):
        with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as zf:
            for name, data in members.items():
                zf.writestr(name, data)


@pytest.fixture
def project(tmp_path):
    path = tmp_path / "Test Book.sswprm"
    write_project(path)
    return path


@pytest.fixture
def pk_project(tmp_path):
    path = tmp_path / "Plain Zip.sswprm"
    write_project(path, prefix=b"PK")
    return path


requires_rsvg = pytest.mark.skipif(shutil.which("rsvg-convert") is None, reason="rsvg-convert not installed")
