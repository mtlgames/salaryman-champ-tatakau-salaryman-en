"""Which redrawn sprites did a tour show? Reads the DRAWN lines tools/debug/drawn.lua logs at every shot (phase 8).

    python -X utf8 tools/gfxcover.py en|jp TOUR [TOUR ..]

TOUR: a tools/tour.py output (one folder of frames per run). The sprites come from the disc the tour ran on: `en` reads
build/salaryman_en.bin, `jp` the original dump (there the survey's sprites). A sprite counts when at least half of it was
on the screen in a shot that also exists as a picture. The shot kept is the one whose pixels are most like the sprite's
(`like`, 0-1), then the one where it stays for several in a row.
Writes work/qa/cover/<en|jp>.json: {"166z 39": {"scene", "frame", "x", "y", "w", "h", "like"}}, one shot per sprite, and
prints what was not found. docs/gfx_unshown.tsv answers for those (block, sprites, why). Exit 1 while an English sprite has
neither, when that table explains a sprite the tour did show, or when the tour ran on another disc.
A sprite can still be hidden behind another one or transparent: qasheets.py cuts each hit out for the reviewer.
"""
import argparse
import functools
import hashlib
import json
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import gfx  # first: it limits numpy's threads
import numpy as np
from PIL import Image
import lz
from extract import ARCHIVE_LBA

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/qa/cover"
UNSHOWN = ROOT / "docs/gfx_unshown.tsv"
DISCS = {"en": ROOT / "build/salaryman_en.bin", "jp": ROOT / "rom/Salaryman Champ - Tatakau Salaryman (Japan).bin"}


def raw_block(track, name):
    """A sprite block's bytes as the disc holds it."""
    with open(track, "rb") as f:
        def sector(n):
            f.seek((n + ARCHIVE_LBA) * 2352 + 24)
            return f.read(2048)
        offset, size = struct.unpack_from("<II", sector(0), 8 * int(name[:3]))
        data = b"".join(sector((offset + i) // 2048) for i in range(0, size, 2048))
    return lz.decompress(data)[0]


def fingerprint(data):
    """The sum tools/debug/drawn.lua logs for a loaded block."""
    pos = 0
    while data[pos:pos + 3] != b"CDT":
        offset, size = struct.unpack_from("<II", data, pos + 8)
        pos = offset + size
    at = struct.unpack_from("<I", data, pos + 8)[0]
    total = count = struct.unpack_from("<I", data, at)[0]
    for i in range(count):
        for b in data[at + 16 + 80 * i:at + 24 + 80 * i]:
            total = (total * 33 + b) % 2147483647
    return f"{total:08x}"


def wanted(disc):
    """{block: sprites} to find: what the translation drew, or on the original disc what the survey lists."""
    if disc == "jp":
        out = {name: set(numbers) for name, numbers in gfx.survey().items()}
    else:
        out = {name: set(numbers) for name, numbers in gfx.covered().items()}
        for row in gfx.read_rows("text.tsv"):
            if row["en"] == "=":
                out[row["block"]] -= {int(v) for v in row["sprites"].split("+")}
    out["005z"] -= set(range(4, 183))  # tower tiles, 16 px pieces of a map: judged as a whole on the result screens
    return out


def scenes_of():
    """{block: scenes that load it}"""
    out = {}
    for line in (ROOT / "docs/loads.tsv").read_text(encoding="utf-8").splitlines():
        if not line.startswith("#"):
            entry, _, scenes = line.split("\t")
            out.setdefault(entry + "z", set()).update(scenes.split(","))
    return out


# The log keeps one place for each sprite, and an idle object in the corner hides the real one: where it hangs at rest.
IDLE = {("019z", 0): ("82", "66")}


@functools.cache
def pixels_of(disc, name):
    return [s.pixels for s in gfx.Block(raw_block(DISCS[disc], name)).sprites]


@functools.lru_cache(4)
def picture(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(int)


def likeness(pixels, shot, x, y):
    """0-1: how much of the sprite the shot shows at x, y. Its palette may be another one or faded, so each palette index
    only has to have one colour there; the colours must differ from each other or from what is around the sprite."""
    h, w = pixels.shape
    top, left = max(0, -y), max(0, -x)
    part = shot[y + top:y + h, x + left:x + w]
    index = pixels[top:top + part.shape[0], left:left + part.shape[1]]
    ink = pixels > 0
    if not part.size or not (index > 0).any():
        return 0
    same, middles = 0, []
    for i in np.unique(index):
        there = part[index == i]
        middle = np.median(there, axis=0)
        if i:
            same += (abs(there - middle).max(axis=1) <= 24).sum()
        if len(there) * 20 >= index.size:
            middles.append(middle)
    if len(middles) < 2 or max(abs(a - b).max() for a in middles for b in middles) < 32:
        return 0
    return same / ink.sum()


def on_screen(folder, alike, disc):
    """{(block, sprite): (score, record)} of one run. alike: {fingerprint: {block: [(w, h)]}}; blocks with one
    fingerprint (title cards with sprites of equal size) are told apart by the scene's loads."""
    best, streak, before, sizes, loads, last = {}, {}, {}, {}, scenes_of(), 0
    for mark, blocks in alike.items():
        # the quiz picks two of the hosts 168z-190z at random
        here = [n for n in blocks if folder.name.split("@")[0] in loads.get(n, {"quiz"})]
        if len(here) == 1:  # the attract loop loads several of them: no telling, no hit
            sizes[mark] = here[0], blocks[here[0]]
    for line in (folder / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith("DRAWN "):
            continue
        _, frame, *parts = line.split()
        shot, now = folder / f"f{int(frame):06d}.png", {}
        passed, last = max(int(frame) - last, 1), int(frame)
        for part in parts:
            block, _, sprites = part.partition(":")
            if block not in sizes:
                continue
            name, size = sizes[block]
            for entry in sprites.split(","):
                number, *place = entry.split("@")
                i = int(number)
                if i >= len(size):
                    continue
                w, h = size[i]
                if place == ["0", "0"]:
                    place = IDLE.get((name, i), place)
                if place:
                    x, y = int(place[0]), int(place[1])
                    seen = max(0, min(x + w, 320) - max(x, 0)) * max(0, min(y + h, 240) - max(y, 0)) / (w * h)
                else:
                    x, y, seen = None, None, 0.75
                if seen < 0.5:
                    continue
                key = name, i
                now[key] = place
                # the third shot of a still sprite, or as near to that as it gets: past fade-ins, before it leaves
                streak[key] = streak.get(key, 0) + 1 if key in before else 1
                if before.get(key) == place and streak[key] > 8 and streak[key] % 8:
                    continue  # it has not moved: a look now and then is enough
                calm = (seen + min(streak[key], 3) + (before.get(key) == place)) / 5
                if key in best and (best[key][1]["like"] > 0.95 or 4 + calm <= best[key][0]) or not shot.exists():
                    continue
                like = 0
                if place:
                    # what scrolls is up to two frames behind the log on the picture
                    old = before.get(key) or place
                    spots = {(x - round((x - int(old[0])) * lag / passed), y - round((y - int(old[1])) * lag / passed))
                             for lag in (0, 1, 2)}
                    like, x, y = max((likeness(pixels_of(disc, name)[i], picture(shot), *spot), *spot) for spot in spots)
                if 4 * like + calm > best.get(key, (0,))[0]:
                    best[key] = 4 * like + calm, dict(scene=folder.name, frame=shot.relative_to(ROOT).as_posix(),
                                                  x=x, y=y, w=w, h=h, like=round(float(like), 2))
        before = now
    return best


def explained():
    """{(block, sprite)} of docs/gfx_unshown.tsv."""
    out = set()
    if UNSHOWN.exists():
        for line in UNSHOWN.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                name, numbers, why = line.split("\t")
                assert why.strip(), line
                for part in numbers.split():
                    lo, _, hi = part.partition("-")
                    out |= {(name, i) for i in range(int(lo), int(hi or lo) + 1)}
    return out


def runs(numbers):
    """[1, 2, 3, 7] -> "1-3 7" """
    out = []
    for i in sorted(numbers):
        if out and out[-1][1] == i - 1:
            out[-1][1] = i
        else:
            out.append([i, i])
    return " ".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


def listing(keys):
    out = {}
    for name, i in keys:
        out.setdefault(name, []).append(i)
    return [f"{name} {runs(numbers)}" for name, numbers in sorted(out.items())]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("disc", choices=DISCS)
    ap.add_argument("tours", nargs="+", type=Path)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with open(DISCS[a.disc], "rb") as f:
        digest = hashlib.file_digest(f, "sha1").hexdigest()
    want, sizes, every = wanted(a.disc), {}, set()
    for name in sorted(gfx.survey().keys() | want.keys()):
        data = raw_block(DISCS[a.disc], name)
        sprites = gfx.Block(data).sprites
        sizes.setdefault(fingerprint(data), {})[name] = [s.size for s in sprites]
        every |= {(name, i) for i in want.get(name, ()) if i < len(sprites) and (sprites[i].pixels > 0).sum() > 3}
    folders = [d.resolve() for t in a.tours for d in sorted(t.iterdir()) if (d / "done").exists()]
    if old := [d.name for d in folders if (d / "done").read_text().split()[0] != digest]:
        sys.exit(f"{len(old)} runs are of another disc: {old[:5]}")
    hits = {}
    with ProcessPoolExecutor(max_workers=8) as pool:
        for best in pool.map(on_screen, folders, [sizes] * len(folders), [a.disc] * len(folders)):
            for key, hit in best.items():
                hidden = hit[1]["x"] is not None and hit[1]["like"] < 0.15  # behind something, or not drawn after all
                if key in every and not hidden and hit[0] > hits.get(key, (0,))[0]:
                    hits[key] = hit
    (OUT / f"{a.disc}.json").write_text(json.dumps(
        {"disc": digest, "hits": {f"{n} {i}": hits[n, i][1] for n, i in sorted(hits)}}, indent=1), encoding="utf-8")
    ruled = explained() if a.disc == "en" else set()
    lost, stale = every - hits.keys() - ruled, ruled & hits.keys()
    for line in listing(lost):
        print("not found:", line)
    for line in listing(stale):
        print("docs/gfx_unshown.tsv explains a sprite the tour shows:", line)
    print(f"{a.disc}: {len(hits)} of {len(every)} sprites found, {len(every & ruled)} explained, {len(lost)} open")
    return a.disc == "en" and bool(lost or stale)


if __name__ == "__main__":
    sys.exit(main())
