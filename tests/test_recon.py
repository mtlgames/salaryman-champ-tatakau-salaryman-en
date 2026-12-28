"""Phase 1 check: the recorded formats hold on the unpacked disc (work/disc/tree, see AGENTS.md)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import arc  # noqa: E402
import cpt  # noqa: E402
import lz  # noqa: E402


def entries():
    data = arc.ARC.read_bytes()
    return {name: blob for name, _off, blob in arc.walk(data)}


def unpacked():
    out = {}
    for name, blob in entries().items():
        try:
            out[name] = lz.decompress(blob)[0]
        except ValueError:
            pass
    return out


def test_every_compressed_block_is_a_sprite_block():
    blocks = unpacked()
    assert len(blocks) == 111
    assert all(cpt.sprites(data) and cpt.palettes(data) for data in blocks.values())


def test_compressor_roundtrip():
    for name, data in list(unpacked().items())[:8]:
        block = lz.compress(data)
        assert lz.decompress(block)[0] == data, name
        assert len(block) <= len(entries()[name]), name


def test_quiz_and_title_text_layout():
    quiz = entries()["165"]
    assert quiz[0x1003C:0x1003C + 6].decode("cp932") == "囲碁で"
    for i in range(236):
        for field in range(6):
            raw = quiz[0x1003C + i * 186 + field * 31:][:31]
            # A short question leaves a line empty; every field is still NUL-terminated Shift-JIS.
            assert raw[-1] == 0, (i, field)
            text = raw.split(b"\0")[0].decode("cp932")
            assert text or field < 3, (i, field)
    start = quiz.find("大富豪\0".encode("cp932"))
    titles = [quiz[start + 11 * i:][:11].split(b"\0")[0].decode("cp932") for i in range(73)]
    assert titles[-1] == "借金地獄"


def test_notes_exist():
    for name in ("archive", "text", "graphics", "movies"):
        assert (ROOT / f"docs/re/{name}.md").is_file()
