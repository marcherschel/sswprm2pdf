"""Render Saal Design Software photobook projects (.sswprm) to shareable PDFs."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("sswprm2pdf")
except PackageNotFoundError:  # frozen binary without package metadata
    __version__ = "0.1.0"
