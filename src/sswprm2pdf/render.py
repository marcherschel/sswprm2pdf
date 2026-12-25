"""Rendering pages with rsvg-convert and assembling PDFs."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Callable

from PIL import Image

from . import archive
from .pdf import PdfWriter
from .project import Page, list_pages

Image.MAX_IMAGE_PIXELS = None  # spreads rendered at print resolution are legitimately huge


class RenderError(RuntimeError):
    pass


@dataclass(frozen=True)
class Variant:
    path: str
    dpi: int
    quality: int


def find_rsvg() -> str:
    exe = shutil.which("rsvg-convert")
    if not exe:
        raise RenderError(
            "rsvg-convert not found. Install librsvg: "
            "`brew install librsvg` (macOS) or `apt install librsvg2-bin` (Debian/Ubuntu)."
        )
    return exe


def render_svg(page: Page, root: str, out_png: str, dpi: int, rsvg: str) -> None:
    """Render one page SVG to PNG at ``dpi``.

    rsvg-convert only loads images located at or below the SVG's own directory,
    while project SVGs reference ``../images/``, so a rewritten copy is placed
    at the project root next to ``images/``.
    """
    with open(page.svg, encoding="utf-8") as f:
        text = f.read().replace("../images/", "images/")
    flat = os.path.join(root, os.path.basename(out_png) + ".svg")
    with open(flat, "w", encoding="utf-8") as f:
        f.write(text)
    proc = subprocess.run(
        [rsvg, "-d", str(dpi), "-p", str(dpi), "-b", "white", flat, "-o", out_png],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or not os.path.exists(out_png):
        raise RenderError(f"rsvg-convert failed for {page.svg}: {proc.stderr.strip()}")


def page_image(png: str, page: Page, dpi: int, keep_spine: bool) -> tuple[Image.Image, float, float]:
    """Load a rendered page, crop covers, scale to ``dpi``; returns (image, width_mm, height_mm)."""
    im = Image.open(png)
    im.load()
    w_mm, h_mm = page.width_mm, page.height_mm
    crop = page.crop_box(keep_spine)
    if crop:
        x0, y0, x1, y1 = crop
        im = im.crop((round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height)))
        w_mm *= x1 - x0
        h_mm *= y1 - y0
    target_w = max(1, round(w_mm / 25.4 * dpi))
    if im.width > target_w:
        im = im.resize((target_w, max(1, round(im.height * target_w / im.width))), Image.LANCZOS)
    return im.convert("RGB"), w_mm, h_mm


def convert(
    src: str,
    variants: list[Variant],
    *,
    jobs: int = 2,
    keep_spine: bool = False,
    log: Callable[[str], None] = lambda _msg: None,
) -> list[Page]:
    """Convert one .sswprm project into one PDF per variant."""
    if not variants:
        raise ValueError("no output variants requested")
    rsvg = find_rsvg()
    title = os.path.splitext(os.path.basename(src))[0]
    tmp = tempfile.mkdtemp(prefix="sswprm2pdf-")
    try:
        log(f"[{title}] extracting…")
        archive.extract(src, tmp)
        pages = list_pages(tmp)
        if not pages:
            raise RenderError(f"{src}: project contains no pages")

        dpi = max(v.dpi for v in variants)
        log(f"[{title}] rendering {len(pages)} pages at {dpi} dpi…")
        pngs = [os.path.join(tmp, f"page{i:04d}.png") for i in range(len(pages))]
        with ThreadPoolExecutor(max(1, jobs)) as pool:
            futures = [pool.submit(render_svg, p, tmp, png, dpi, rsvg) for p, png in zip(pages, pngs)]
            for fut in futures:
                fut.result()

        for v in variants:
            os.makedirs(os.path.dirname(os.path.abspath(v.path)), exist_ok=True)
            partial = v.path + ".part"
            with open(partial, "wb") as fp, PdfWriter(fp, title=title) as pdf:
                for page, png in zip(pages, pngs):
                    im, w_mm, h_mm = page_image(png, page, v.dpi, keep_spine)
                    pdf.add_image_page(im, w_mm, h_mm, quality=v.quality)
            os.replace(partial, v.path)
            log(f"[{title}] wrote {v.path} ({os.path.getsize(v.path) / 1e6:.0f} MB)")
        return pages
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
