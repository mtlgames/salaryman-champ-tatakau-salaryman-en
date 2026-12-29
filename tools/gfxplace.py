"""Does each redrawn label stand on the screen where the original's label stands? From the draw logs of both tours.

    python -X utf8 tools/gfxplace.py work/qa/raw work/qa/raw_jp

Some sprites are placed by the pivot in their record, others by their left top corner (object flag 0x10): a label
redrawn narrower stays centred in the first kind and slides left in the second, which the sprite files don't show.
For every label the places where it rested (the same spot in two shots of a run) are compared: one of the English places
must match one of the original's in the same scene, by the edge or centre its row aligns to. Exit 1 on a miss.
Rows with opts `keep` or `rect` hold the original's picture and size. A label that never rested on both discs is
counted, not judged. MOVED holds the ones placed otherwise on purpose.
"""
import argparse
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

import gfx
import gfxcover

ACROSS, DOWN = 8, 12  # px: other letter shapes, descenders, a line less
COLUMNS = {"005z": 96, "036z": 96}  # drawn once per player, this far apart: which player gets which stamp differs per run
MOVED = {  # placed otherwise on purpose, or never standing still: looked at on the sheets
    **{("002z", i): "slides across the screen" for i in (12, 13, 14, 25, 26)},
    **{("021z", i): "GAME OVER has its own layout" for i in range(5)},
    **{("126z", i): "the speech's pieces have their own spacing (SPEECH_CODE)" for i in range(5, 35)}}


def ink(sprite):
    """(left, right, top, bottom) of what is drawn, or None."""
    across, down = ((sprite.pixels > 0).any(axis).nonzero()[0] for axis in (0, 1))
    return (int(across[0]), int(across[-1]), int(down[0]), int(down[-1])) if len(across) else None


def inks(disc):
    out = {}
    for name in gfx.survey():
        data = gfxcover.raw_block(gfxcover.DISCS[disc], name)
        out.setdefault(gfxcover.fingerprint(data), {})[name] = [ink(s) for s in gfx.Block(data).sprites]
    return out


def rests(marks, folder):
    """{(block, sprite): places where its ink rested} of one run."""
    scene, out = folder.name.split("@")[0], {}
    for line in (folder / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith("DRAWN "):
            continue
        for part in line.split()[2:]:
            mark, _, sprites = part.partition(":")
            here = [n for n in marks.get(mark, ()) if scene in gfxcover.scenes_of().get(n, {"quiz"})]
            if len(here) != 1:
                continue
            boxes = marks[mark][here[0]]
            for entry in sprites.split(","):
                i, *at = entry.split("@")
                if at and int(i) < len(boxes) and boxes[int(i)]:
                    left, right, top, bottom = boxes[int(i)]
                    x, y = int(at[0]), int(at[1])
                    out.setdefault((here[0], int(i)), Counter())[x + left, x + right, y + top, y + bottom] += 1
    return scene, {key: {p for p, n in places.items() if n > 1} for key, places in out.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("english", type=Path)
    ap.add_argument("original", type=Path)
    a = ap.parse_args()
    names = [d.name for d in sorted(a.english.iterdir()) if (d / "done").exists() and (a.original / d.name / "done").exists()]
    found = []
    with ProcessPoolExecutor(max_workers=6) as pool:
        for disc, tour in (("en", a.english), ("jp", a.original)):
            where = {}
            for scene, places in pool.map(partial(rests, inks(disc)), [tour / n for n in names], chunksize=4):
                for (block, i), spots in places.items():
                    where.setdefault((block, i, scene), set()).update(spots)
            found.append(where)
    wrong, judged, labels = [], set(), 0
    for row in gfx.read_rows("text.tsv"):
        opts = gfx.options(row["opts"])
        if row["en"] == "=" or "keep" in opts or "rect" in opts:
            continue
        for i in map(int, row["sprites"].split("+")):
            labels += 1
            block, edge = row["block"], {"l": 0, "r": 1}.get(opts.get("align"))
            for key in [k for k in found[0] if k[:2] == (block, i) and found[0][k] and found[1].get(k)]:
                en, jp = (np.array(sorted(f[key])) for f in found)
                x = [p[:, edge] if edge is not None else p[:, :2].mean(1) for p in (en, jp)]
                y = [p[:, 2] if "rot" in opts else p[:, 2:].mean(1) for p in (en, jp)]  # rot: a column, from the top
                across, down = (np.abs(np.subtract.outer(*v)) for v in (x, y))
                if step := COLUMNS.get(block):
                    across = np.minimum(across % step, step - across % step)
                judged.add((block, i))
                if not ((across <= ACROSS) & (down <= DOWN)).any() and (block, i) not in MOVED:
                    n = np.unravel_index((across + down).argmin(), across.shape)
                    wrong.append(f"{block} {i} {row['en']!r} in {key[2]}: ink at {en[n[0]].tolist()}, the original's at "
                                 f"{jp[n[1]].tolist()} (left, right, top, bottom)")
    print("\n".join(wrong))
    print(f"{len(names)} runs: {len(judged)} of {labels} labels rested on both discs, {len(wrong)} out of place")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
