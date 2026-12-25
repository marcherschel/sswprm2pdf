# sswprm2pdf

Turn a photobook you designed in **Saal Design Software** into a PDF you can share
with friends and family: no watermark, the real page layout and your
full-resolution photos.

Saal's own preview export is a low-resolution image with a "Vorschau"/"Preview"
watermark burned in. The project file (`.sswprm`) already contains everything
needed to render the book properly: every spread is stored as an SVG layout
next to the original photos. `sswprm2pdf` reads that file and renders each page.

```console
$ sswprm2pdf "My Book.sswprm"
[My Book] extracting…
[My Book] rendering 46 pages at 190 dpi…
[My Book] wrote My Book - Clean.pdf (140 MB)
[My Book] wrote My Book - Clean (small).pdf (33 MB)
```

By default you get two PDFs next to the project file:

| File | Resolution | Use it for |
|---|---|---|
| `<name> - Clean.pdf` | 190 dpi | big screens, close inspection |
| `<name> - Clean (small).pdf` | 100 dpi | sending by messenger or e-mail |

Pages have the physical size of the printed book (e.g. 594 × 210 mm for a
30 × 21 cm spread), the cover comes first, and the empty spine strip is
trimmed off the cover.

## Requirements

`sswprm2pdf` uses [librsvg](https://gitlab.gnome.org/GNOME/librsvg)'s
`rsvg-convert` to render the page layouts:

```sh
brew install librsvg            # macOS
sudo apt install librsvg2-bin   # Debian / Ubuntu
```

## Installation

**Standalone binary:** download the archive for your platform from the
[latest release](https://github.com/marcherschel/sswprm2pdf/releases/latest),
unpack it and put `sswprm2pdf` somewhere on your `PATH`. On macOS, clear the
download quarantine flag once:

```sh
xattr -d com.apple.quarantine sswprm2pdf
```

**With [uv](https://docs.astral.sh/uv/):**

```sh
uv tool install git+https://github.com/marcherschel/sswprm2pdf
# or run it once without installing
uvx --from git+https://github.com/marcherschel/sswprm2pdf sswprm2pdf "My Book.sswprm"
```

The command is also available as `sswprm-to-pdf`.

## Usage

```
sswprm2pdf [options] FILE.sswprm [FILE.sswprm ...]

  -o, --output-dir DIR     write PDFs here (default: next to each input)
  -v, --variant VARIANT    both | large | small   (default: both)
  --large-dpi N            resolution of the large PDF (default: 190)
  --small-dpi N            resolution of the small PDF (default: 100)
  -q, --quality N          JPEG quality of the large PDF; small uses N-6 (default: 88)
  -j, --jobs N             pages rendered in parallel (default: half the CPU cores)
  --keep-spine             keep the spine strip on the cover
  --version                show the version
```

Examples:

```sh
sswprm2pdf ~/Downloads/*.sswprm -o ~/Desktop/books   # convert several books
sswprm2pdf Book.sswprm -v small                       # only the small PDF
sswprm2pdf Book.sswprm --large-dpi 300 -q 92          # print-quality PDF
```

Your project file is only read. Photos are unpacked to a temporary folder,
which is deleted after the conversion.

## How it works

A `.sswprm` file is a ZIP64 archive whose `PK` record signatures are replaced
by `SW`. Inside:

```
project.xml                  project metadata, sub-project order
images/<hash>.jpg            your original photos, full resolution
<cover-uid>/0.svg            cover layout (ws:pageType="cover")
<book-uid>/00.svg … 88.svg   one SVG per spread (clip paths, rotations, frames)
```

`sswprm2pdf` extracts the archive, renders every SVG with `rsvg-convert`,
trims the cover to its photo area, and writes a PDF with one JPEG per page,
using a small built-in PDF writer.

Not rendered: cover materials (wood, leather, linen…). Saal composites those
from textures in the app, and the project file only references them.

## Development

```sh
uv sync
uv run pytest
uv run sswprm2pdf --help

# standalone binary in dist/
uv run --group build pyinstaller --onefile --name sswprm2pdf packaging/entry.py
```

Releases are built by GitHub Actions when a `v*` tag is pushed: tests run on
Linux and macOS, binaries are built for Linux (x86_64, arm64), macOS (arm64,
x86_64) and Windows (x86_64), and everything is attached to a GitHub release
together with the wheel and sdist.

## Disclaimer

This is an independent project, not affiliated with or endorsed by Saal
Digital. It's meant for viewing and sharing your own photobook projects.

## License

[MIT](LICENSE)
