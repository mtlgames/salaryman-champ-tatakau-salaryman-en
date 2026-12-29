"""Sheets of every sprite the translation does not touch, to look for Japanese the survey missed (docs/re/graphics.md).

    python -X utf8 tools/untouched.py OUT [BLOCK ..]

Each sprite is shown twice: in its own palette, then with its colours spread evenly from black to white. The second view
shows shapes that are hard to see in the first: the phase-1 survey sheets showed the quiz's giant 問題 (166z 6-7) nearly
black on black, and it was read as an empty picture. Small sprites are enlarged.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import gfx

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 1400, 1400


def spread(block, sprite):
    """The sprite with the palette indices it uses spread over the grey scale, darkest first."""
    used = np.unique(sprite.pixels)
    colours = np.array(block.colours(sprite), np.int32)
    colours = np.vstack([colours, np.zeros((256 - len(colours), 3), np.int32)]) if len(colours) < 256 else colours
    order = sorted((int(i) for i in used if i), key=lambda i: (int(colours[i] @ (3, 6, 1)), i))
    grey = np.zeros(256, np.uint8)
    for n, i in enumerate(order):
        grey[i] = 60 + 195 * n // max(len(order) - 1, 1) if len(order) > 1 else 255
    return Image.fromarray(grey[sprite.pixels]).convert("RGB")


def cells(name):
    block, done, seen = gfx.load(name), gfx.covered().get(name, set()), set()
    for i, sprite in enumerate(block.sprites):
        w, h = sprite.size
        key = sprite.pixels.tobytes()
        if i in done or w * h < 80 or key in seen or len(np.unique(sprite.pixels)) < 2:
            continue
        seen.add(key)
        zoom = 1 if max(w, h) > 110 else 2 if max(w, h) > 40 else 3
        yield i, [p.resize((w * zoom, h * zoom), Image.NEAREST) for p in (gfx.to_image(block, sprite), spread(block, sprite))]


def pages(items):
    page = Image.new("RGB", (WIDTH, HEIGHT), (60, 0, 60))
    draw, x, y, row = ImageDraw.Draw(page), 0, 0, 0
    for i, (a, b) in items:
        w, h = max(a.width + b.width + 4, 24), a.height + 14
        if x + w > WIDTH and x:
            x, y, row = 0, y + row, 0
        if y + h > HEIGHT:
            yield page.crop((0, 0, WIDTH, y))
            page = Image.new("RGB", (WIDTH, HEIGHT), (60, 0, 60))
            draw, x, y, row = ImageDraw.Draw(page), 0, 0, 0
        draw.text((x, y), str(i), fill=(255, 255, 0))
        page.paste(a, (x, y + 12))
        page.paste(b, (x + a.width + 2, y + 12))
        x, row = x + w + 10, max(row, h)
    if x or y:
        yield page.crop((0, 0, WIDTH, y + row))


def write(out, name):
    for n, page in enumerate(pages(cells(name)), 1):
        page.save(out / f"{name}_{n}.png")


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    out = Path(argv[0])
    out.mkdir(parents=True, exist_ok=True)
    names = argv[1:] or sorted(p.stem for p in (ROOT / "work/unpacked").glob("*z.bin"))
    with ProcessPoolExecutor(max_workers=6) as pool:
        list(pool.map(partial(write, out), names))
    print(f"{len(list(out.glob('*.png')))} sheets in {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
