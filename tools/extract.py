"""Extract the original character text. See docs/re/text.md for the field layout."""
import argparse
import json
import re
import struct
from pathlib import Path

import check_rom
from build import ORIGINAL, ROOT
from tbl import Table

JP_TABLE = ROOT / "tbl/jp.tbl"
SCRIPT = ROOT / "script"
ARCHIVE_LBA = 150
RESULTS = (0x80, 0x94, 0x9C, 0xB0, 0xB8, 0xC4, 0xD8, 0xE8, 0xEC, 0xF4, 0x108, 0x117)
QUIZ_FIELDS = ("line 1", "line 2", "line 3", "correct answer", "wrong answer 1", "wrong answer 2")


def original_blocks():
    """Read the two uncompressed entries directly from the supported MODE2/2352 track."""
    check_rom.check()
    with ORIGINAL.open("rb") as disc:
        def sector(index):
            disc.seek((ARCHIVE_LBA + index) * 2352 + 24)
            return disc.read(2048)

        directory = sector(0)
        blocks = {}
        for entry in (29, 165):
            offset, size = struct.unpack_from("<II", directory, entry * 8)
            if offset % 2048 or size % 2048:
                raise ValueError(f"unaligned entry {entry}")
            blocks[entry] = b"".join(sector(i) for i in range(offset // 2048, (offset + size) // 2048))
        return blocks


def fields(entry):
    """Yield offset, capacity including NUL, box, context and optional quiz id."""
    if entry == 29:
        yield 0x1D0, 43, "save", "Memory card title", None
        return
    for start, end in zip(RESULTS, RESULTS[1:]):
        yield start, end - start, "result", "Keep %s arguments in order", None
    for i in range(1, 8):
        players = ", ".join(str(p + 1) for p in range(3) if i & (1 << p))
        yield 0x6664 + (i - 1) * 17, 17, "winner", f"First place: player(s) {players}", None
    for i in range(10):
        yield 0x66DC + i * 3, 3, "digit", "Win count", None
    for i in range(73):
        yield 0x6B24 + i * 11, 11, "rank", f"Rank {i}", None
    for question in range(236):
        for i, role in enumerate(QUIZ_FIELDS):
            offset = 0x1003C + (question * 6 + i) * 31
            yield offset, 31, "question" if i < 3 else "answer", role, question


def extract(blocks, table, lang="en"):
    if not re.fullmatch("[a-z]{2,3}", lang) or lang in {"id", "jp", "max", "box"}:
        raise ValueError(f"invalid target language {lang!r}")
    docs = {}
    for entry, block in blocks.items():
        for offset, size, box, notes, question in fields(entry):
            key = f"{entry:03}_{offset:05X}"
            raw = block[offset:offset + size]
            text, nul, padding = raw.partition(b"\0")
            if len(raw) != size or not nul or any(padding):
                raise ValueError(f"{key}: missing terminator, truncated field or nonzero padding")
            jp, _ = table.decode(text, length=len(text))
            status = "new" if jp else "empty"
            if re.fullmatch("(%s)+", jp):
                status = "format"
            row = {"id": key, "offset": offset, "max": size - 1, "box": box}
            if question is not None:
                row["question"] = question
            row.update({"notes": notes, "jp": jp, lang: "", "status": status})
            name = "quiz" if question is not None else box
            doc = docs.setdefault(name, {"entry": entry, "entries": []})
            doc["entries"].append(row)
    return docs


def dump(docs, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, doc in docs.items():
        path = folder / f"{name}.json"
        try:
            with path.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(doc, out, ensure_ascii=False, indent=1)
                out.write("\n")
        except FileExistsError:
            print(f"kept existing {path}")
        else:
            print(f"wrote {len(doc['entries'])} fields to {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", default="en", help="target language column")
    parser.add_argument("--out", type=Path, default=SCRIPT, help="write missing files only")
    args = parser.parse_args()
    dump(extract(original_blocks(), Table.load(JP_TABLE), args.lang), args.out)


if __name__ == "__main__":
    main()
