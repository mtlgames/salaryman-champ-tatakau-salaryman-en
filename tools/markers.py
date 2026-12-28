"""Phase 5 marker disc. Byte limits and rendered limits are separate."""
import hashlib
import json
import struct
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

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


# Entry 165: what the original holds under every span quiz.asm writes, {offset: hex, or sha1 of a long span}.
HOOKS = {
    0x01910: "403014002130d400803006002330d4000700113ca4233126",
    0x01970: "403007002130c700803006002330c700",
    0x019c0: "403007002130c700803006002330c700",
    0x019e0: "403014002130d400803006002330d4000700023ca4234224",
    0x048e8: "c2171300", 0x049c8: "c2171300", 0x04b3c: "c2171300", 0x04bf8: "40004224", 0x04c28: "c2171300",
    0x04e34: "c2171200", 0x04e54: "212800008a7e000c0300062400002282010023822000a2a3", 0x04f2c: "c2171200",
    0x06020: "55204893ad529c0643078ca10ce9d8011035c667",  # the retired converter, 188 bytes
    0x06b24: "19217486b9ef8de0fff7e40b28fe12ce1ca56dc6",  # the original rank array, 803 bytes
}


def asm_writes(size, folder):
    """[(offset, bytes)]: every span quiz.asm writes in entry 165, assembled onto all 00 and onto all FF."""
    (folder / "latin.bin").write_bytes(font())
    made = []
    for fill in (0, 0xFF):
        (folder / "165.bin").write_bytes(bytes([fill]) * size)
        subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/quiz.asm", "-erroronwarning"],
                       cwd=folder, check=True)
        made.append((folder / "165.bin").read_bytes())
    spans = []
    for i, (low, high) in enumerate(zip(*made)):
        if low != 0 or high != 0xFF:
            if spans and spans[-1][1] == i:
                spans[-1][1] = i + 1
            else:
                spans.append([i, i + 1])
    return [(a, made[0][a:b]) for a, b in spans]


def original_holds(data, at, size, want):
    """Does the original entry hold, under a write of quiz.asm, what HOOKS says?"""
    old = data[at:at + size]
    return (hashlib.sha1(old).hexdigest() if len(want) == 40 else old.hex()) == want


def patch_archive(archive, text=marker, log=None):
    """Install the quiz engine and write text(i, row) into every script field.
    log: a list that gets (entry, offset, original bytes, new bytes, writer) for every write."""
    log = [] if log is None else log
    stage = archive.parent
    with archive.open("r+b") as out:
        directory = out.read(2048)
        offsets = {e: struct.unpack_from("<II", directory, e * 8) for e in (29, 165)}
        data = {}
        for e, (offset, size) in offsets.items():
            out.seek(offset)
            data[e] = bytearray(out.read(size))
        original = {e: bytes(block) for e, block in data.items()}

        def put(e, at, new, writer):
            log.append((e, at, original[e][at:at+len(new)], bytes(new), writer))
            data[e][at:at+len(new)] = new

        with TemporaryDirectory(dir=stage) as folder:
            spans = asm_writes(len(data[165]), Path(folder))
        if [at for at, _ in spans] != sorted(HOOKS):
            raise ValueError(f"quiz.asm writes at {[hex(at) for at, _ in spans]}, not the known hook sites")
        for at, new in spans:
            if not original_holds(original[165], at, len(new), HOOKS[at]):
                raise ValueError(f"entry 165 at {at:#x}: not the original bytes this hook replaces")
            put(165, at, new, f"quiz.asm@{at:X}")
        for e, i, row in scripts():
            start, size = field(i, row)
            raw = encode(row, text(i, row))
            if len(raw) >= size:
                raise ValueError(f"{row['id']}: {len(raw)} bytes, max {size-1}")
            put(e, start, raw.ljust(size, b"\0"), row["id"])
        for e, block in data.items():
            offset, size = offsets[e]
            assert len(block) == size
            out.seek(offset)
            out.write(block)
