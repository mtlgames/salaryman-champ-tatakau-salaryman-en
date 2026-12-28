"""Phase 5 marker disc. Byte limits and rendered limits are separate."""
import json
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RANK = 0x713B8 - 0x6B880
LIMIT = {"question": 22, "answer": 26, "winner": 16, "rank": 16, "digit": 1}


def font():
    data = bytearray()
    for line in (ROOT / "fonts/quiz.txt").read_text().splitlines():
        if line.startswith("#"):
            continue
        code, bits, label = line.split()
        assert int(code, 16) == 32 + len(data) // 8 and len(bits) == 16
        glyph = bytes.fromhex(bits)
        assert not any(b & 1 for b in glyph) and (any(glyph) or code == "20")
        data.extend(glyph)
    assert len(data) == 95 * 8
    return bytes(data)


def scripts():
    for name in ("save", "result", "winner", "digit", "rank", "quiz"):
        doc = json.loads((ROOT / f"script/{name}.json").read_text(encoding="utf8"))
        for i, row in enumerate(doc["entries"]):
            yield doc["entry"], i, row


def fill(label, width):
    return (f"[{label}] Quick brown fox jumps over "[:width-1] + "W")


def marker(i, row):
    box = row["box"]
    if box == "save":
        return "[S] Salaryman Champ!!"
    if box == "result":
        return (fill("T0", 19), "[T1]%s", fill("T2", 18), "%s%s", "%s%s[T4]WW",
                fill("T5", 18), fill("T6", 14), "%s", "[T8]WW", fill("T9", 18), "[TA]%sWW")[i]
    if box == "digit":
        return str(i)
    if box in ("winner", "rank"):
        return fill(f"W{i+1}" if box == "winner" else f"R{i:02}", LIMIT[box])
    return fill(f"{i//6:03}{'123ABC'[i%6]}", LIMIT[box])


def field(i, row):
    if row["box"] == "rank":
        return RANK + 17 * i, 17
    return row["offset"], row["max"] + 1


def encode(row, value):
    if row["box"] == "save":
        # BIOS card browser expects full-width Shift-JIS.
        return "".join("　" if c == " " else chr(ord(c) + 0xfee0) for c in value).encode("cp932")
    if not value.isascii() or not value.isprintable() or value.count("%s") != row["jp"].count("%s"):
        raise ValueError(f"{row['id']}: invalid quiz string")
    if row["box"] == "result" and "%" in value.replace("%s", ""):
        raise ValueError(f"{row['id']}: unexpected conversion")
    return value.encode("ascii")


def widths(values):
    """Export actual display strings, with the widest substitution for each %s."""
    groups = {}
    for _, i, row in scripts():
        groups.setdefault(row["box"], []).append((row, values[row["id"]]))
    widest = {}
    for box in ("digit", "winner", "rank"):
        items = groups[box]
        widest[box] = (max((r["jp"] for r, _ in items), key=len), max((v for _, v in items), key=len))
    for group, items in groups.items():
        for i, (r, value) in enumerate(items):
            key, jp = r["id"], r["jp"]
            if group == "save":
                yield key, group, jp, encode(r, value).decode("cp932")
            elif group in ("winner", "digit", "rank"):
                # Winner lists and ranks also appear inside questions. Counts
                # are shown as two digits at their widest.
                times = 2 if group == "digit" else 1
                yield key, "choice", jp * times, value * times
                yield key+"#2", "result", jp * times, value * times
            elif group == "result":
                args = {1: ["winner"], 3: ["digit"]*2, 4: ["digit"]*2, 10: ["rank"]}.get(i, [])
                if i == 7:  # %s, either a winner mask or a rank
                    yield key, "choice", jp % widest["winner"][0], value % widest["winner"][1]
                    yield key+"#2", "choice", jp % widest["rank"][0], value % widest["rank"][1]
                else:
                    yield (key, "choice" if i == 3 else "result",
                           jp % tuple(widest[a][0] for a in args), value % tuple(widest[a][1] for a in args))
            else:
                yield key, group, jp, value


def patch_archive(archive, text=marker):
    """Install the quiz engine and write text(i, row) into every script field."""
    stage = archive.parent
    with archive.open("r+b") as out:
        directory = out.read(2048)
        offsets = {e: struct.unpack_from("<II", directory, e * 8) for e in (29, 165)}
        data = {}
        for e, (offset, size) in offsets.items():
            out.seek(offset)
            data[e] = bytearray(out.read(size))
        overlay = stage / "165.bin"
        overlay.write_bytes(data[165])
        latin = stage / "latin.bin"
        latin.write_bytes(font())
        subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/quiz.asm",
                        "-erroronwarning"], cwd=stage, check=True)
        data[165] = bytearray(overlay.read_bytes())
        overlay.unlink()
        latin.unlink()
        for e, i, row in scripts():
            start, size = field(i, row)
            raw = encode(row, text(i, row))
            if len(raw) >= size:
                raise ValueError(f"{row['id']}: {len(raw)} bytes, max {size-1}")
            data[e][start:start+size] = raw.ljust(size, b"\0")
        for e, block in data.items():
            offset, size = offsets[e]
            assert len(block) == size
            out.seek(offset)
            out.write(block)
