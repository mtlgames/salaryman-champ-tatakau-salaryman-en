"""Phase 4. Check both the decoder and the committed source text against the original track."""
import json
import re
import struct

import pytest

import extract
from tbl import Table


# Independent, end-exclusive ranges in the original archive entries, including NUL padding.
RANGES = {
    "save": (29, 0x1D0, 0x1FB, 1),
    "result": (165, 0x80, 0x117, 11),
    "winner": (165, 0x6664, 0x66DB, 7),
    "digit": (165, 0x66DC, 0x66FA, 10),
    "rank": (165, 0x6B24, 0x6E47, 73),
    "quiz": (165, 0x1003C, 0x1ABB4, 236 * 6),
}


@pytest.fixture(scope="module")
def blocks():
    return extract.original_blocks()


@pytest.fixture(scope="module")
def table():
    return Table.load(extract.JP_TABLE)


def test_every_field_roundtrips_and_covers_its_range(blocks, table):
    fresh = extract.extract(blocks, table)
    assert fresh.keys() == RANGES.keys()
    ids = set()
    for name, (entry, start, end, count) in RANGES.items():
        doc = json.loads((extract.SCRIPT / f"{name}.json").read_text(encoding="utf-8"))
        assert doc["entry"] == fresh[name]["entry"] == entry
        assert len(doc["entries"]) == len(fresh[name]["entries"]) == count
        cursor = start
        for row, source in zip(doc["entries"], fresh[name]["entries"], strict=True):
            key = row["id"]
            assert key == source["id"] == f"{entry:03}_{cursor:05X}"
            assert key not in ids
            ids.add(key)
            assert row["offset"] == source["offset"] == cursor
            assert row["max"] == source["max"]
            assert row.get("question") == source.get("question")
            assert "en" in row
            size = row["max"] + 1
            raw = blocks[entry][cursor:cursor + size]
            payload = raw[:raw.index(0)]
            # A hex-escaped but untranslated character could otherwise pass the roundtrip.
            assert row["jp"] == source["jp"] == payload.decode("cp932"), key
            assert table.decode(payload, length=len(payload)) == (row["jp"], len(payload))
            assert table.encode(row["jp"]) == payload, key
            assert (table.encode(row["jp"]) + b"\0").ljust(size, b"\0") == raw, key
            cursor += size
        assert cursor == end, name


def test_format_arguments_and_indexed_fields(blocks, table):
    docs = extract.extract(blocks, table)
    assert [row["jp"].count("%s") for row in docs["result"]["entries"]] == [
        0, 1, 0, 2, 2, 0, 0, 1, 0, 0, 1]
    assert [row["jp"] for row in docs["digit"]["entries"]] == list("０１２３４５６７８９")
    assert struct.unpack_from("<I", blocks[29], 0x2F48)[0] == 0x6B880 + 0x1D0
    quiz = docs["quiz"]["entries"]
    assert sum(not row["jp"] for row in quiz) == 101
    for i, row in enumerate(quiz):
        assert row["question"] == i // 6
        assert row["offset"] == 0x1003C + i * 31
        if i % 6 >= 3:
            assert row["jp"]


def test_japanese_runs_in_overlays_are_accounted_for(blocks):
    # Include unaligned strings and short labels. The seven rare kanji are a font lookup.
    run = re.compile(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){3,}\x00")
    for entry, block in blocks.items():
        for match in run.finditer(block):
            if entry == 165 and match.start() == 0x6AE4:
                assert match[0].decode("cp932") == "漱盒蛛氓椒偕澤\0"
                continue
            assert any(bank == entry and lo <= match.start() and match.end() <= hi
                       for bank, lo, hi, _ in RANGES.values()), (entry, hex(match.start()))


def test_dump_preserves_translations_and_writes_only_missing_files(tmp_path, blocks, table):
    existing = tmp_path / "save.json"
    existing.write_text('{"en":"Already translated"}', encoding="utf-8")
    extract.dump(extract.extract(blocks, table, "fr"), tmp_path)
    assert json.loads(existing.read_text(encoding="utf-8")) == {"en": "Already translated"}
    row = json.loads((tmp_path / "quiz.json").read_text(encoding="utf-8"))["entries"][0]
    assert row["fr"] == "" and "en" not in row
