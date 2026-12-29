"""Contact sheets for the phase-8 review, from tools/tour.py runs of the English and the original disc.

    python -X utf8 tools/qasheets.py scenes EN_TOUR JP_TOUR OUT [RUN ..]
    python -X utf8 tools/qasheets.py sprites OUT      from tools/gfxcover.py's records in work/qa/cover

Every sheet is a pair, the English disc on the left and the original on the right.
scenes: three frames a sheet, twice their size (six at 1:1 came back "unreadable"), OUT/<run>_<n>.png (`bar@rule` is bar.rule). The frames are
chosen by the sprites with text on the screen (tools/debug/drawn.lua) until every one of the run's was seen, then spread
over the rest of the run. The original's side shows the same frame numbers: the game runs the same clock, so twins are
close. Runs in ONLY_SPRITES show the same screens with another rank, host or phrase: the sprite sheets hold those.
titles_<n>.png: the 27 title cards.
sprites: every redrawn sprite where a tour showed it, enlarged, with a little of the screen around it, labelled with its
English from gfx/text.tsv; the original's sprite of the same number beside it: OUT/sprites_<block>_<n>.png.
"""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import gfx
import gfxcover
import tour
from PIL import Image, ImageDraw, ImageStat

ROOT = Path(__file__).resolve().parents[1]
CAP = {"attract_rank_up": 24, "attract_rank_down": 24, "results_lost": 18, "attract_games": 6, "ending": 6, "ending@full": 36,
       "title": 6, "menu": 6}
FIRST = {"title": 100, "menu": 1200, "results_lost": 1880, "attract_games": 1250, "attract_rank_up": 1800,
         "attract_rank_down": 11500}
ONLY_SPRITES = re.compile(r"@(rank|seed)\d+$")
BACK, GAP = (40, 0, 40), 8
GAME_FRAMES = 3400  # tools/debug/scenes.tsv: the 27 minigames; their title cards stand still at TITLE_AT
TITLE_AT = 2070
SPRITE_PAGE = 760, 900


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


def frames_sheet(tours, shots, path):
    """shots: [(run, frame)], one below the other; tours side by side."""
    page = Image.new("RGB", (1280 + GAP, 484 * len(shots) - 4), BACK)
    for side, folder in enumerate(tours):
        for k, (run, frame) in enumerate(shots):
            source = folder / run / f"f{frame:06d}.png"
            if source.exists():
                shot = Image.open(source).convert("RGB")
                shot = shot.resize((640, 480), Image.NEAREST if shot.size == (320, 240) else Image.LANCZOS)
                page.paste(shot, (side * (640 + GAP), k * 484))
    page.save(path)


def scene_sheets(tours, out, sizes, every, run):
    frames = picked(tours[0] / run, sizes, every)
    for n in range(0, len(frames), 3):
        # a dot for the @: vqa.py drops the reviewer's answers for ids with an @
        frames_sheet(tours, [(run, f) for f in frames[n:n + 3]], out / f"{run.replace('@', '.')}_{n // 3 + 1:02d}.png")
    return run, len(frames)


def labels():
    """{(block, sprite): English} from gfx/text.tsv and the rank names."""
    out = {(name, spec[6] + r): rank for name, spec in gfx.RANK_TABLES.items() for r, rank in enumerate(gfx.ranks())}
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


def sprite_sheets(out):
    cover, (width, height) = ROOT / "work/qa/cover", SPRITE_PAGE
    hits = [json.loads((cover / f"{d}.json").read_text(encoding="utf-8"))["hits"] for d in ("en", "jp")]
    text, blocks, pages = labels(), {}, 0
    for key in hits[0]:
        name, number = key.split()
        if name not in gfx.TITLES or (name, int(number)) in text:  # the title words have sheets of their own
            blocks.setdefault(name, []).append(int(number))
    for name, numbers in sorted(blocks.items()):
        cells, x, y, row = [[]], 4, 4, 0
        for i in sorted(numbers):
            pair = hits[0][f"{name} {i}"], hits[1].get(f"{name} {i}")
            if any(hit and hit["x"] is None for hit in pair):
                size = 320, 240
            else:
                big = [max(hit[k] for hit in pair if hit) for k in ("w", "h")]
                size = min(max(big[0] + 16, 48), 320), min(big[1] + 12, 240)
            zoom = 3 if size[0] <= 160 else 2
            w, h = max(size[0] * zoom, 150), size[1] * zoom + 16
            if x + w > width and x > 4:
                x, y, row = 4, y + row, 0
            if y + h > height and cells[-1]:
                cells.append([])
                x, y, row = 4, 4, 0
            cells[-1].append((i, pair, size, zoom, x, y))
            x, row = x + w + 8, max(row, h + 4)
        for n, page in enumerate(cells, 1):
            img = Image.new("RGB", (2 * width + GAP, max(y + size[1] * zoom + 20 for _, _, size, zoom, _, y in page)), BACK)
            draw = ImageDraw.Draw(img)
            for i, pair, size, zoom, x, y in page:
                for side, hit in enumerate(pair):
                    label = f"{i} {text.get((name, i), '')}" if not side else f"{i}" if hit else f"{i} not shown"
                    at = x + side * (width + GAP)
                    draw.text((at, y), label.replace("¥", "yen sign").encode("ascii", "replace").decode(), fill=(255, 255, 0))
                    if hit:
                        img.paste(crop(hit, size, zoom), (at, y + 14))
            img.save(out / f"sprites_{name}_{n:02d}.png")
        pages += len(cells)
    return pages


def main(argv):
    if argv[:1] == ["scenes"] and len(argv) >= 4:
        tours, out, names = [Path(p).resolve() for p in argv[1:3]], Path(argv[3]), argv[4:]
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.png"):
            if not names and not old.name.startswith(("sprites_", "quiz-text_")) or old.name[:-7] in [n.replace("@", ".") for n in names]:
                old.unlink()
        if not names:
            games = [(name, TITLE_AT) for name, _, frames in tour.table("scenes.tsv") if int(frames) == GAME_FRAMES]
            for n in range(0, len(games), 3):
                frames_sheet(tours, games[n:n + 3], out / f"titles_{n // 3 + 1:02d}.png")
        names = names or sorted(d.name for d in tours[0].iterdir() if (d / "done").exists()
                                and not ONLY_SPRITES.search(d.name))
        sizes, every = alike("en")
        with ProcessPoolExecutor(max_workers=6) as pool:
            done = list(pool.map(partial(scene_sheets, tours, out, sizes, every), names))
        empty = [s for s, n in done if not n]
        print(f"{sum(n for _, n in done)} frames of {len(done)} runs" + (f"; nothing for {empty}" if empty else ""))
        return bool(empty)
    if argv[:1] == ["sprites"] and len(argv) == 2:
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("sprites_*.png"):
            old.unlink()
        print(sprite_sheets(out), "sprite sheets")
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
