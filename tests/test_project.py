import os

import pytest

from sswprm2pdf import archive
from sswprm2pdf.project import _mm, list_pages

from .conftest import BOOK_UID, COVER_UID


@pytest.fixture
def extracted(project, tmp_path):
    root = tmp_path / "x"
    archive.extract(project, root)
    return str(root)


def test_pages_are_ordered_cover_first_then_numeric(extracted):
    pages = list_pages(extracted)
    rel = [os.path.relpath(p.svg, extracted) for p in pages]
    assert rel == [
        os.path.join(COVER_UID, "0.svg"),
        os.path.join(BOOK_UID, "00.svg"),
        os.path.join(BOOK_UID, "02.svg"),
        os.path.join(BOOK_UID, "10.svg"),
    ]
    assert [p.is_cover for p in pages] == [True, False, False, False]


def test_page_geometry(extracted):
    cover, spread, *_ = list_pages(extracted)
    assert (cover.width_mm, cover.height_mm) == (291, 216)
    assert (spread.width_mm, spread.height_mm) == (594, 210)
    x0, y0, x1, y1 = cover.content_box
    assert x0 == pytest.approx(180 / 2910)
    assert (y0, x1, y1) == (0, 1, 1)


def test_only_covers_are_cropped(extracted):
    cover, spread, *_ = list_pages(extracted)
    assert cover.crop_box() == cover.content_box
    assert cover.crop_box(keep_spine=True) is None
    assert spread.crop_box() is None


@pytest.mark.parametrize("value,expected", [("300mm", 300), ("2cm", 20), ("1in", 25.4), ("72pt", 25.4), ("96", 25.4)])
def test_svg_lengths(value, expected):
    assert _mm(value) == pytest.approx(expected)
