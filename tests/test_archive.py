import zipfile

import pytest

from sswprm2pdf import archive


def test_sw_signed_archive_is_detected_and_extracted(project, tmp_path):
    assert open(project, "rb").read(4) == b"SW\x03\x04"
    assert archive.detect_prefix(project) == b"SW"
    names = archive.extract(project, tmp_path / "out")
    assert "project.xml" in names
    assert (tmp_path / "out" / "images" / "red.jpg").exists()


def test_plain_zip_is_accepted(pk_project, tmp_path):
    assert archive.detect_prefix(pk_project) == b"PK"
    archive.extract(pk_project, tmp_path / "out")
    assert (tmp_path / "out" / "project.xml").exists()


def test_zipfile_signatures_are_restored(project, tmp_path):
    archive.extract(project, tmp_path / "out")
    assert zipfile.stringFileHeader == b"PK\003\004"
    assert zipfile.stringCentralDir == b"PK\001\002"
    assert zipfile.stringEndArchive64 == b"PK\006\006"


def test_non_project_is_rejected(tmp_path):
    bogus = tmp_path / "bogus.sswprm"
    bogus.write_bytes(b"%PDF-1.4 not a project")
    with pytest.raises(archive.NotAProjectError):
        archive.extract(bogus, tmp_path / "out")
