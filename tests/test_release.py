"""The release needs a route for each chapter and a patch-only ZIP bound to the actual discs."""
import zipfile

import pytest

import release


def test_playtests_need_current_build_and_all_chapters():
    notes = "| abc | first | answer confirmed |\n| def | last | results reached |"
    with pytest.raises(SystemExit, match="last"):
        release.playtests("abc", notes, ["first", "last"])
    with pytest.raises(SystemExit, match="last"):
        release.playtests("abc", notes + "\n| abc | last |  |", ["first", "last"])
    release.playtests("abc", notes + "\n| abc | last | results reached |", ["first", "last"])


def test_package(tmp_path, monkeypatch):
    original, built, patch = (tmp_path / p for p in ("jp.bin", "en.bin", "game_v1.0.xdelta"))
    original.write_bytes(b"abc")
    built.write_bytes(b"123456789")
    patch.write_bytes(b"patch")
    monkeypatch.setattr(release, "ORIGINAL", original)
    monkeypatch.setattr(release, "BUILT", built)
    archive = release.make_zip(patch, "1.0")
    first = archive.read_bytes()
    with zipfile.ZipFile(archive) as z:
        assert z.namelist() == [patch.name, "README.md"]
        assert z.read(patch.name) == patch.read_bytes()
        readme = z.read("README.md").decode()
        assert "3 bytes, CRC32 352441C2, SHA-1 a9993e364706816aba3e25717850c26c9cd0d89d" in readme
        assert "9 bytes, CRC32 CBF43926, SHA-1 f7c3bc1d808e04732adf679965ccc34ca7ae3441" in readme
        assert "Salaryman_Champ_EN_v1.0.xdelta" in readme
    assert release.make_zip(patch, "1.0").read_bytes() == first
