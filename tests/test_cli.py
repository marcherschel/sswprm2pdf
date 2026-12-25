import pypdf
import pytest

from sswprm2pdf.cli import main

from .conftest import requires_rsvg


def colour_at(page, fx, fy):
    image = page.images[0].image.convert("RGB")
    return image.getpixel((int(fx * (image.width - 1)), int(fy * image.height)))


def is_close(rgb, expected, tol=40):
    return all(abs(a - b) <= tol for a, b in zip(rgb, expected))


@requires_rsvg
def test_end_to_end_both_variants(project, tmp_path):
    out = tmp_path / "out"
    assert main([str(project), "-o", str(out), "-j", "2", "--large-dpi", "40", "--small-dpi", "20"]) == 0

    large = pypdf.PdfReader(out / "Test Book - Clean.pdf")
    small = pypdf.PdfReader(out / "Test Book - Clean (small).pdf")
    assert len(large.pages) == len(small.pages) == 4
    assert large.metadata.title == "Test Book"

    # cover: spine strip cropped away -> 273 mm wide, entirely red
    cover = large.pages[0]
    assert float(cover.mediabox.width) == pytest.approx(273 / 25.4 * 72, abs=0.5)
    assert is_close(colour_at(cover, 0.02, 0.5), (255, 0, 0))

    # spreads in numeric order: green, red (rotated), blue; left half stays white
    for page, expected in zip(large.pages[1:], [(0, 255, 0), (255, 0, 0), (0, 0, 255)]):
        assert float(page.mediabox.width) == pytest.approx(594 / 25.4 * 72, abs=0.5)
        assert is_close(colour_at(page, 0.75, 0.5), expected)
        assert is_close(colour_at(page, 0.25, 0.5), (255, 255, 255))

    # small variant has fewer pixels
    assert small.pages[1].images[0].image.width < large.pages[1].images[0].image.width


@requires_rsvg
def test_keep_spine_and_single_variant(project, tmp_path):
    assert main([str(project), "-o", str(tmp_path), "-v", "small", "--small-dpi", "20", "--keep-spine"]) == 0
    assert not (tmp_path / "Test Book - Clean.pdf").exists()
    cover = pypdf.PdfReader(tmp_path / "Test Book - Clean (small).pdf").pages[0]
    assert float(cover.mediabox.width) == pytest.approx(291 / 25.4 * 72, abs=0.5)
    assert is_close(colour_at(cover, 0.01, 0.5), (255, 255, 255))


def test_bad_input_returns_error(tmp_path, capsys):
    bogus = tmp_path / "bogus.sswprm"
    bogus.write_bytes(b"nope")
    assert main([str(bogus), "-o", str(tmp_path)]) == 1
    assert "not a Saal Design Software project" in capsys.readouterr().err


def test_missing_file_returns_error(tmp_path):
    assert main([str(tmp_path / "missing.sswprm")]) == 1
