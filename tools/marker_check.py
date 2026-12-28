"""Rebuild, read back every ID, boot, measure the quiz and inspect a real save."""
import hashlib
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

import build
import cardview
import markers
from extract import ARCHIVE_LBA

OUT = build.ROOT / "work/qa/markers"
DISC = build.ROOT / "build"


def skill(*args):
    subprocess.run([sys.executable, "-X", "utf8", "tools/skillrun.py", *args], check=True)


def readback():
    with (DISC / build.IMAGE).open("rb") as track:
        def sector(n):
            track.seek((n + ARCHIVE_LBA) * 2352 + 24)
            return track.read(2048)

        directory = sector(0)
        blocks = {}
        for e in (29, 165):
            offset, size = struct.unpack_from("<II", directory, 8*e)
            blocks[e] = b"".join(sector((offset+i)//2048) for i in range(0, size, 2048))
    values = {}
    for e, i, row in markers.scripts():
        key = row["id"]
        value = markers.marker(i, row)
        start, size = markers.field(i, row)
        raw = blocks[e][start:start+size]
        assert raw == markers.encode(row, value).ljust(size, b"\0") and raw[-1] == 0, key
        values[key] = value
    assert len(values) == 1518
    assert blocks[165][0x6b24:0x6b24+760] == markers.font()
    with (OUT / "text.tsv").open("w", encoding="utf8", newline="\n") as out:
        for cols in markers.widths(values):
            print(*cols, sep="\t", file=out)
    print("Read back 1,518 fields and 95 glyphs from the rebuilt track.", flush=True)


def check_quiz(folder):
    """Compare the actual white pixels, including blanks and the shuffled choices."""
    log = (folder / "log.txt").read_text(encoding="ascii")
    rows = [line[6:] for line in log.splitlines() if line.startswith("ROW ")][-6:]
    assert len(rows) == 6 and "PICK " in log, folder
    if folder.name == "quiz":
        assert all(s.startswith(f"[000{k}]") for s, k in zip(rows, "123ABC")), rows
    elif folder.name == "ascii":
        assert "".join(rows).startswith("  " + "".join(map(chr, range(32, 127)))), rows
    else:
        variant = int(folder.name[-1])
        assert f"VARIANT {variant}" in log
        assert ("[T0]", "[T4]", "[T8]", "[TA]")[variant] in rows[0], rows
        assert all(rows), rows
    font = markers.font()
    with Image.open(folder / "final.png") as shot:
        def ink(x, y, width):
            return bytes(min(shot.getpixel((x+i, y+j))[:3]) > 240
                         for j in range(15) for i in range(width*8))

        def expected(s, width):
            assert len(s) <= width
            return bytes(bool(font[(ord(c)-32)*8+j//2] & (128 >> bit))
                         for j in range(15) for c in s.ljust(width) for bit in range(8))

        for i in range(3):
            assert ink(112, 32+24*i, 22) == expected(rows[i], 22), (folder, rows[i])
        assert sorted(ink(72, 124+24*i, 26) for i in range(3)) == sorted(
            expected(s, 26) for s in rows[3:]), (folder, rows[3:])
    print(f"{folder.name}: matched all six lines against the font", flush=True)


def tour(name):
    folder = OUT / name
    args = ["emu.py", DISC / build.CUE, "--out", folder, "--smoke"]
    if name == "smoke":
        skill(*args, "--route", "tools/routes/boot.txt")
        return
    args += ["--debugger", "--script", "tools/debug/warp.lua"]
    if name == "save":
        skill(*args, "--var", "SCENE='options_save'", "--script", "tools/debug/cardsave.lua",
              "--frames", "3800")
        card = folder / "memcard1.mcd"
        data = card.read_bytes()
        assert data[138:158] == b"BISLPM-86820TATASALA"
        _, i, row = next(markers.scripts())
        assert data[8196:8238] == markers.encode(row, markers.marker(i, row))
        browser = OUT / "browser"
        cardview.view(card, browser)
        with Image.open(browser / "final.png") as shot:
            assert shot.width == 640 and shot.height >= 426
            # First bracket to last exclamation point in the BIOS title strip.
            xs = [x for x in range(640) if any(min(shot.getpixel((x, y))[:3]) >= 220
                                                for y in range(390, 426))]
            assert xs and xs[0] == 74 and xs[-1] == 393, "save title missing or clipped"
        return
    args += ["--var", "SCENE='quiz'", "--script", "tools/debug/quiztrace.lua", "--frames", "3930"]
    if name == "quiz":
        args += ["--script", "tools/debug/quizview.lua", "--var", "QFIRST=0", "--var", "QLAST=0"]
    elif name == "ascii":
        args += ["--var", "TORTURE=1"]
    else:
        args += ["--var", "RESULT=" + name[-1]]
    skill(*args)
    check_quiz(folder)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    build.rebuild(DISC, marker=True)
    readback()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(tour, ["save", "smoke", "quiz", "ascii", "result0", "result1", "result2", "result3"]))
    skill("boxes.py", OUT / "text.tsv", "docs/boxes.tsv")
    with (DISC / build.IMAGE).open("rb") as track:
        print("Marker BIN SHA-1", hashlib.file_digest(track, "sha1").hexdigest())


if __name__ == "__main__":
    main()
