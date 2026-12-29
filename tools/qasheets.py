"""Contact sheets for the phase-8 review, from tools/tour.py runs of the English and the original disc.

    python -X utf8 tools/qasheets.py scenes EN_TOUR JP_TOUR OUT_EN OUT_JP [RUN ..]
    python -X utf8 tools/qasheets.py sprites OUT_EN OUT_JP      from tools/gfxcover.py's records in work/qa/cover

scenes: three frames a sheet, twice their size (six at 1:1 came back "unreadable"), OUT/<run>_<n>.png. The frames are chosen by the sprites with text on the screen
(tools/debug/drawn.lua) until every one of the run's was seen, then spread over the rest of the run. The same frame
numbers of the original go to the same place under OUT_JP: the game runs the same clock, so twins are close.
Runs in ONLY_SPRITES show the same screens with another rank, host or phrase: the sprite sheets hold those.
titles_<n>.png: the 27 title cards.
sprites: every redrawn sprite where a tour showed it, enlarged, with a little of the screen around it, labelled with its
English from gfx/text.tsv; beside it (OUT_JP) the original's sprite of the same number: OUT/sprites_<block>_<n>.png.
"""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import gfx
import gfxcover
from PIL import Image, ImageDraw, ImageStat

ROOT = Path(__file__).resolve().parents[1]
CAP = {"attract_rank_up": 24, "attract_rank_down": 24, "results_lost": 18, "attract_games": 6, "ending": 6, "ending@full": 36,
       "title": 6, "menu": 6}
FIRST = {"title": 100, "menu": 1200, "results_lost": 1880, "attract_games": 1250, "attract_rank_up": 1800,
         "attract_rank_down": 11500}
ONLY_SPRITES = re.compile(r"@(rank|seed)\d+$")
BACK = (40, 0, 40)


def alike(disc):
    """({fingerprint: {block: sizes}}, {(block, sprite)} with text) of a disc."""
    want, sizes, every = gfxcover.wanted(disc), {}, set()
    for name in sorted(gfx.survey().keys() | want.keys()):
        data = gfxcover.raw_block(gfxcover.DISCS[disc], name)
        sizes.setdefault(gfxcover.fingerprint(data), {})[name] = [s.size for s in gfx.Block(data).sprites]
        every |= {(name, i) for i in want.get(name, ())}
    return sizes, every


def span(folder, log):
    """(first, last) frame of the scene: from the stage the warp swapped to the start of the next game."""
    if folder.name.split("@")[0] in FIRST:
        return FIRST[folder.name.split("@")[0]], 10 ** 6
    before, warp, after = log.partition("\nWARP ")
    first, last = (re.findall(r"STAGE \d+ frame (\d+)", part) for part in (before, after))
    return (int(first[-1]) if warp and first else 1300), (int(last[0]) if last else 10 ** 6)


def seen_by_shot(folder, sizes, every):
    """[(frame, {text sprites on screen})] of the shots worth showing."""
    mine = {}
    for mark, blocks in sizes.items():
        here = [n for n in blocks if folder.name.split("@")[0] in gfxcover.scenes_of().get(n, {"quiz"})]
        if len(here) == 1:
            mine[mark] = here[0], blocks[here[0]]
    out, log = [], (folder / "log.txt").read_text(encoding="utf-8", errors="replace")
    first, last = span(folder, log)
    for line in log.splitlines():
        if not line.startswith("DRAWN "):
            continue
        _, frame, *parts = line.split()
        if not first <= int(frame) <= last:
            continue
        keys = set()
        for part in parts:
            mark, _, sprites = part.partition(":")
            if mark not in mine:
                continue
            name, size = mine[mark]
            for entry in sprites.split(","):
                number, *place = entry.split("@")
                if (name, int(number)) not in every:
                    continue
                w, h = size[int(number)]
                if place and not (-4 <= int(place[0]) <= 324 - w and -4 <= int(place[1]) <= 244 - h):
                    continue
                keys.add((name, int(number)))
        out.append((int(frame), keys))
    return out


def picked(folder, sizes, every):
    shots = seen_by_shot(folder, sizes, every)
    cap = CAP.get(folder.name, 6 if "@" in folder.name else 12)
    steady = [(f, keys & before & after) for (_, before), (f, keys), (_, after) in zip(shots, shots[1:], shots[2:])]

    def usable(f):
        path = folder / f"f{f:06d}.png"
        return path.exists() and max(ImageStat.Stat(Image.open(path).convert("L")).stddev) > 6
    left, chosen = set().union(*(k for _, k in steady)) if steady else set(), []
    while left and len(chosen) < cap:
        f, keys = max(steady, key=lambda s: len(s[1] & left))
        if not keys & left:
            break
        same = [g for g, k in steady if k & left == keys & left]  # the middle one: past fade-ins
        f = same[len(same) // 2]
        if usable(f):
            chosen.append(f)
        left -= keys
    rest = [f for f, _ in shots]
    want = min(cap, max(6, -(-len(chosen) // 6) * 6))
    for f in [rest[round((i + 0.5) * (len(rest) - 1) / want)] for i in range(want)] if rest else []:
        if len(chosen) < want and all(abs(f - g) >= 20 for g in chosen) and usable(f):
            chosen.append(f)
    return sorted(chosen)


def paste(page, tour, run, frame, k):
    path = tour / run / f"f{frame:06d}.png"
    if path.exists():
        shot = Image.open(path).convert("RGB")
        shot = shot.resize((640, 480), Image.NEAREST if shot.size == (320, 240) else Image.LANCZOS)
        page.paste(shot, (0, k * 484))


def scene_sheets(tours, outs, sizes, every, run):
    frames = picked(tours[0] / run, sizes, every)
    for n in range(0, len(frames), 3):
        for tour, out in zip(tours, outs):
            page = Image.new("RGB", (640, 484 * len(frames[n:n + 3])), BACK)
            for k, frame in enumerate(frames[n:n + 3]):
                paste(page, tour, run, frame, k)
            page.save(out / f"{run}_{n // 3 + 1:02d}.png")
    return run, len(frames)


def title_sheets(tours, outs):
    games = [n for n, frames in ((r[0], int(r[2])) for r in __import__("tour").table("scenes.tsv")) if frames == 3400]
    for n in range(0, len(games), 3):
        for tour, out in zip(tours, outs):
            page = Image.new("RGB", (640, 484 * len(games[n:n + 3])), BACK)
            for k, game in enumerate(games[n:n + 3]):
                paste(page, tour, game, 2070, k)
            page.save(out / f"titles_{n // 3 + 1:02d}.png")


def labels():
    """{(block, sprite): English} from gfx/text.tsv."""
    out = {}
    for row in gfx.read_rows("text.tsv"):
        for i in row["sprites"].split("+"):
            out[row["block"], int(i)] = row["en"]
    return out


def crop(hit, size, zoom):
    shot = Image.open(ROOT / hit["frame"]).convert("RGB")
    w, h = size
    if hit["x"] is None:
        return shot.resize((w * zoom, h * zoom), Image.NEAREST)
    x = min(max(hit["x"] + hit["w"] // 2 - w // 2, 0), max(shot.width - w, 0))
    y = min(max(hit["y"] + hit["h"] // 2 - h // 2, 0), max(shot.height - h, 0))
    return shot.crop((x, y, x + w, y + h)).resize((w * zoom, h * zoom), Image.NEAREST)


def sprite_sheets(outs):
    cover = ROOT / "work/qa/cover"
    hits = [json.loads((cover / f"{d}.json").read_text(encoding="utf-8"))["hits"] for d in ("en", "jp")]
    text, blocks, pages = labels(), {}, 0
    for key in hits[0]:
        name, number = key.split()
        if name not in gfx.TITLES:
            blocks.setdefault(name, []).append(int(number))
    for name, numbers in sorted(blocks.items()):
        cells, x, y, row = [[]], 4, 4, 0
        for i in sorted(numbers):
            en, jp = hits[0][f"{name} {i}"], hits[1].get(f"{name} {i}")
            if en["x"] is None:
                size = 320, 240
            else:
                big = [max(en[k], jp[k] if jp else 0) for k in ("w", "h")]
                size = min(max(big[0] + 16, 48), 320), min(big[1] + 12, 240)
            zoom = 3 if size[0] <= 160 else 2
            w, h = max(size[0] * zoom, 150), size[1] * zoom + 16
            if x + w > 1000 and x > 4:
                x, y, row = 4, y + row, 0
            if y + h > 1000 and cells[-1]:
                cells.append([])
                x, y, row = 4, 4, 0
            cells[-1].append((i, en, jp, size, zoom, x, y))
            x, row = x + w + 8, max(row, h + 4)
        for n, page in enumerate(cells, 1):
            for out, which in zip(outs, (1, 2)):
                img = Image.new("RGB", (1000, max(c[6] + c[3][1] * c[4] + 20 for c in page)), BACK)
                draw = ImageDraw.Draw(img)
                for cell in page:
                    i, zoom, x, y = cell[0], cell[4], cell[5], cell[6]
                    label = f"{i} {text.get((name, i), '')}" if which == 1 else f"{i}"
                    label = label.encode("ascii", "replace").decode()
                    draw.text((x, y), label if cell[which] else f"{i} not shown", fill=(255, 255, 0))
                    if cell[which]:
                        img.paste(crop(cell[which], cell[3], zoom), (x, y + 14))
                img.save(out / f"sprites_{name}_{n}.png")
            pages += 1
    return pages


def main(argv):
    if argv[:1] == ["scenes"] and len(argv) >= 5:
        tours, outs, names = [Path(p).resolve() for p in argv[1:3]], [Path(p) for p in argv[3:5]], argv[5:]
        for out in outs:
            out.mkdir(parents=True, exist_ok=True)
            for old in out.glob("*.png"):
                if not names and not old.name.startswith(("sprites_", "quiz-text_")) or old.name[:-7] in names:
                    old.unlink()
        names = names or sorted(d.name for d in tours[0].iterdir() if (d / "done").exists()
                                and not ONLY_SPRITES.search(d.name))
        sizes, every = alike("en")
        with ProcessPoolExecutor(max_workers=8) as pool:
            done = list(pool.map(partial(scene_sheets, tours, outs, sizes, every), names))
        title_sheets(tours, outs)
        empty = [s for s, n in done if not n]
        print(f"{sum(n for _, n in done)} frames of {len(done)} runs" + (f"; nothing for {empty}" if empty else ""))
        return bool(empty)
    if argv[:1] == ["sprites"] and len(argv) == 3:
        outs = [Path(p) for p in argv[1:]]
        for out in outs:
            out.mkdir(parents=True, exist_ok=True)
            for old in out.glob("sprites_*.png"):
                old.unlink()
        print(sprite_sheets(outs), "sprite sheets")
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
