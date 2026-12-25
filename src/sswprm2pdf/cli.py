"""Command line interface."""

from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .archive import NotAProjectError
from .render import RenderError, Variant, convert


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="sswprm2pdf",
        description="Render Saal Design Software photobook projects (.sswprm) to shareable PDFs.",
    )
    p.add_argument("files", nargs="+", help=".sswprm project file(s)")
    p.add_argument("-o", "--output-dir", help="output directory (default: next to each input)")
    p.add_argument(
        "-v", "--variant", choices=["both", "large", "small"], default="both",
        help="which PDFs to write (default: both)",
    )
    p.add_argument("--large-dpi", type=int, default=190, help="resolution of the large PDF (default: 190)")
    p.add_argument("--small-dpi", type=int, default=100, help="resolution of the small PDF (default: 100)")
    p.add_argument("-q", "--quality", type=int, default=88,
                   help="JPEG quality of the large PDF; the small one uses quality-6 (default: 88)")
    p.add_argument("-j", "--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2),
                   help="pages rendered in parallel (default: half the CPU cores)")
    p.add_argument("--keep-spine", action="store_true", help="don't crop the spine strip off the cover")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def variants_for(src: str, args: argparse.Namespace) -> list[Variant]:
    name = os.path.splitext(os.path.basename(src))[0]
    outdir = args.output_dir or os.path.dirname(os.path.abspath(src))
    out = []
    if args.variant in ("large", "both"):
        out.append(Variant(os.path.join(outdir, f"{name} - Clean.pdf"), args.large_dpi, args.quality))
    if args.variant in ("small", "both"):
        out.append(Variant(os.path.join(outdir, f"{name} - Clean (small).pdf"), args.small_dpi,
                           max(1, args.quality - 6)))
    return out


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not 1 <= args.quality <= 100:
        print("sswprm2pdf: --quality must be between 1 and 100", file=sys.stderr)
        return 2
    status = 0
    for src in args.files:
        try:
            convert(src, variants_for(src, args), jobs=args.jobs, keep_spine=args.keep_spine,
                    log=lambda m: print(m, flush=True))
        except (NotAProjectError, RenderError, FileNotFoundError) as exc:
            print(f"sswprm2pdf: {exc}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
