"""Understanding an extracted project: page order and page geometry."""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

SVG_NS = "{http://www.w3.org/2000/svg}"
WS_NS = "{http://www.saal-digital.de/photoProductOrderSoftware}"


@dataclass(frozen=True)
class Page:
    svg: str
    """Path of the page's SVG inside the extracted project."""
    width_mm: float
    height_mm: float
    is_cover: bool
    content_box: tuple[float, float, float, float] | None
    """Union of the photo clip areas as fractions (x0, y0, x1, y1) of the page, if any."""

    def crop_box(self, keep_spine: bool = False) -> tuple[float, float, float, float] | None:
        """Fractional crop for output: covers are trimmed to their photo area (drops the spine)."""
        if self.is_cover and not keep_spine:
            return self.content_box
        return None


def _mm(value: str) -> float:
    m = re.fullmatch(r"\s*([0-9.]+)\s*(mm|cm|in|pt|px)?\s*", value)
    if not m:
        raise ValueError(f"unsupported SVG length: {value!r}")
    number, unit = float(m.group(1)), m.group(2) or "px"
    return number * {"mm": 1, "cm": 10, "in": 25.4, "pt": 25.4 / 72, "px": 25.4 / 96}[unit]


def read_page(svg_path: str) -> Page:
    root = ET.parse(svg_path).getroot()
    vx, vy, vw, vh = (float(v) for v in root.get("viewBox").replace(",", " ").split())
    width_mm, height_mm = _mm(root.get("width")), _mm(root.get("height"))
    is_cover = root.get(f"{WS_NS}pageType") == "cover"

    boxes = []
    for clip in root.iter(f"{SVG_NS}clipPath"):
        for rect in clip.iter(f"{SVG_NS}rect"):
            x, y = float(rect.get("x", 0)), float(rect.get("y", 0))
            boxes.append((x, y, x + float(rect.get("width", 0)), y + float(rect.get("height", 0))))
    content = None
    if boxes:
        x0 = max(vx, min(b[0] for b in boxes))
        y0 = max(vy, min(b[1] for b in boxes))
        x1 = min(vx + vw, max(b[2] for b in boxes))
        y1 = min(vy + vh, max(b[3] for b in boxes))
        if x1 > x0 and y1 > y0:
            content = ((x0 - vx) / vw, (y0 - vy) / vh, (x1 - vx) / vw, (y1 - vy) / vh)
    return Page(svg_path, width_mm, height_mm, is_cover, content)


def _page_number(filename: str) -> int:
    digits = re.sub(r"\D", "", filename)
    return int(digits) if digits else 0


def list_pages(root: str) -> list[Page]:
    """All pages of the project, covers first, then sub-projects in project.xml order."""
    order: list[str] = []
    manifest = os.path.join(root, "project.xml")
    if os.path.exists(manifest):
        order = [p.get("uid") for p in ET.parse(manifest).getroot().iter("project") if p.get("uid")]
    dirs = sorted(
        d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)) and d != "images"
    )
    order = [u for u in order if u in dirs] + [d for d in dirs if d not in order]

    pages: list[Page] = []
    for uid in order:
        folder = os.path.join(root, uid)
        svgs = sorted((f for f in os.listdir(folder) if f.endswith(".svg")), key=_page_number)
        pages += [read_page(os.path.join(folder, f)) for f in svgs]
    return [p for p in pages if p.is_cover] + [p for p in pages if not p.is_cover]
