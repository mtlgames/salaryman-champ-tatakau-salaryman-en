"""Phase 3: a fresh, unedited rebuild must preserve all raw sectors."""
import filecmp

import pytest

import build


@pytest.mark.slow
def test_disc_identity(tmp_path):
    build.rebuild(tmp_path)
    assert filecmp.cmp(build.ORIGINAL, tmp_path / build.IMAGE, shallow=False)
    assert (tmp_path / build.CUE).read_text().split() == [
        "FILE", f'"{build.IMAGE}"', "BINARY", "TRACK", "01", "MODE2/2352",
        "INDEX", "01", "00:00:00",
    ]
