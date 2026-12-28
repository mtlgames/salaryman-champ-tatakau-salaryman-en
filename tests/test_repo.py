"""The dump listed in rom.sha1 is the one in rom/ (skipped on a clone without the dump)."""
import pytest

import check_rom


def test_dump_is_the_supported_one():
    names = [line.split(None, 1)[1] for line in (check_rom.ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.startswith("#")]
    assert names
    if not all((check_rom.ROOT / n).is_file() for n in names):
        pytest.skip("no dump in rom/")
    check_rom.check()
