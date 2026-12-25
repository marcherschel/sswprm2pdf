"""Reading .sswprm archives.

A .sswprm file is a (ZIP64) ZIP archive in which the "PK" record signatures
are replaced by "SW". Python's zipfile reads the signatures from module-level
constants, so we swap them in for the duration of an operation.
"""

from __future__ import annotations

import os
import threading
import zipfile
from contextlib import contextmanager
from typing import Iterator

_LOCK = threading.RLock()
_NAMES = ("stringCentralDir", "stringFileHeader", "stringEndArchive64")
_SUFFIXES = (b"\001\002", b"\003\004", b"\006\006")


class NotAProjectError(ValueError):
    """The file is neither an SW- nor a PK-signed ZIP archive."""


@contextmanager
def signatures(prefix: bytes) -> Iterator[None]:
    """Temporarily make zipfile use ``prefix`` (b"SW" or b"PK") for record signatures."""
    with _LOCK:
        saved = {n: getattr(zipfile, n) for n in _NAMES}
        try:
            for name, suffix in zip(_NAMES, _SUFFIXES):
                setattr(zipfile, name, prefix + suffix)
            yield
        finally:
            for name, value in saved.items():
                setattr(zipfile, name, value)


def detect_prefix(path: str | os.PathLike) -> bytes:
    with open(path, "rb") as f:
        magic = f.read(4)
    for prefix in (b"SW", b"PK"):
        if magic == prefix + b"\003\004":
            return prefix
    raise NotAProjectError(f"{path}: not a Saal Design Software project (.sswprm)")


def extract(path: str | os.PathLike, dest: str | os.PathLike) -> list[str]:
    """Extract the project archive to ``dest`` and return the member names."""
    prefix = detect_prefix(path)
    with signatures(prefix):
        with zipfile.ZipFile(path) as zf:
            zf.extractall(dest)
            return zf.namelist()
