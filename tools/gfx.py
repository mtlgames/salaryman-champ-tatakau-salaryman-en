"""English graphics text (docs/graphics-brief.md, docs/re/graphics.md).

    python -X utf8 tools/gfx.py build [BLOCK ..]     draw every row of gfx/*.tsv (or some blocks) into work/gfx/
    python -X utf8 tools/gfx.py sheet OUT [BLOCK ..] JP | EN pairs of the redrawn sprites, one PNG per block
    python -X utf8 tools/gfx.py check                every survey row is drawn or ruled kept, text fits, files current

Sources: gfx/text.tsv (sprites redrawn in place), gfx/titles.tsv (27 title cards, one sprite per word) and the rank
names in script/rank.json (five screens). Output: work/gfx/NNNz.bin (unpacked sprite blocks) and work/gfx/NNN.bin
(entries whose layout tables change); `entries()` returns the same as a dict for the build.

gfx/text.tsv columns: block, sprites, style, opts, jp, en. sprites: `12`, or `0+1` for pieces of one picture (placed
by their pivots, or side by side with opts join). en: `/` breaks the line (`//` is a slash), `{x,y,w,h}` puts back that part of the
original picture, `=` keeps the original (opts why=reason). opts, space separated:
    size=N  font size in px (shrinks to fit)      rect=x,y,w,h  text box in the canvas (default: all of it)
    w=N     new width, left edge stays            align=l|c|r   rot=90  reads top to bottom   angle=deg  tilt
    keep    draw over the original art            clear=x,y,w,h:i  fill with palette index i first (repeatable)
    wipe=x,y,w,h:i:a,b,c  turn indices a,b,c into i    over=i  draw only where the picture is index i
    oval=cx,cy,rx,ry:i  fill an ellipse           frame   stamp frame round the text
    fill=i ring=i  letter and outline colour      xmin=F  narrowest letter width allowed     font=FILE
    copy=x,y,w,h:sx,sy  cover with another part of the original (textured paper)
    smear=x,y,w,h:row   cover each column with its pixel in that row
    erase=a,b,c         repaint these palette indices from their surroundings
    base=N  capitals of the first line stand on row N (default: centred, moved up for descenders)
    mid     w= widens to both sides            grid    four pieces, 2 x 2        full  keep the sprite's size
Style `menus` writes the comma-separated words on the paper strips of a wall.
"""
import hashlib
import json
import os
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
from pathlib import Path

# OpenBLAS commits 30 MB per core in every process that loads it (600 MB here) and nothing here needs its threads:
# the drawing workers ran the machine out of memory. Set before numpy loads; child processes inherit it.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import arc  # noqa: E402
import cpt  # noqa: E402
import lz  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/gfx"
FONTS = ROOT / "fonts"
SCALE = 6  # drawing scale; the result is averaged down and snapped to the sprite's own palette
WIDE = cpt.WIDE  # a sprite this wide is stored as its left half, then its right half
MIN_XSCALE = 0.55 # narrower than this is unreadable: shorten the text or widen the sprite
TAIL = struct.pack("<18H", 0, *[1] * 16, 0).ljust(66, b"\0")  # constant end of every sprite record

LILITA, TITAN, ANTON = "LilitaOne-Regular.ttf", "TitanOne-Regular.ttf", "Anton-Regular.ttf"
NARROW, SERIF = "LiberationSansNarrow-Bold.ttf", "LiberationSerif-Bold.ttf"
BANGERS = "Bangers-Regular.ttf"
MICRO, JERSEY ="Micro5-Regular.ttf", "Jersey10-Regular.ttf"

# rings: (distance from the letter in px, palette index), widest first. fill: one index, or a top-to-bottom ramp.
STYLES = {
    "title": dict(font=TITAN, rings=[(5, 1), (3, 15), (1.2, 2)], fill=[7, 8, 9, 10, 11, 12, 13, 13]),
    "banner": dict(font=LILITA, rings=[(1.3, 3)], shadow=(1.2, 1.2, 3), fill=1),
    "ready": dict(font=TITAN, rings=[(2.6, 15)], fill=[1, 3, 5, 7, 9, 11, 13]),
    "splash": dict(font=BANGERS, rings=[], shadow=(4, 4, 14), fill=[13, 12, 12, 12, 10, 9]),
    "nogood": dict(font=TITAN, rings=[(2.6, 15)], fill=[4, 5, 6, 7, 8, 9, 10, 11]),
    "start": dict(font=TITAN, rings=[(2.6, 15)], fill=[5, 6, 8, 10, 12, 14]),
    "stop": dict(font=TITAN, rings=[(2.6, 15)], fill=[4, 5, 7, 9, 11, 14]),
    "timeup": dict(font=TITAN, rings=[(2.6, 15)], fill=[1, 3, 5, 7, 9, 11, 13]),
    "clear": dict(font=TITAN, rings=[(2.6, 15)], fill=[3, 3, 4, 5, 7, 9, 11]),
    "training": dict(font=TITAN, rings=[(2.6, 1)], fill=[3, 6, 9, 12, 15]),
    "newhire": dict(font=TITAN, rings=[(4, 1), (3, 7), (1.6, 8)], fill=2),
    "burst": dict(font=LILITA, rings=[(1.6, 1)], fill=[12, 11, 10, 9, 7, 6]),
    "rule_orange": dict(font=LILITA, rings=[(5, 1), (2, 5)], fill=[9, 10, 11, 12, 13, 14, 15]),
    "rule_green": dict(font=LILITA, rings=[(5, 1), (2, 15)], fill=[5, 6, 7, 8, 9]),
    "rule_teal": dict(font=LILITA, rings=[(5, 5), (2, 15)], fill=[9, 8, 7, 6]),
    "stamp": dict(font=ANTON, rings=[], fill=4),
    "attract_blue": dict(font=TITAN, rings=[(3, 2)], fill=[5, 4, 1, 4, 5]),
    "attract_green": dict(font=TITAN, rings=[(3.4, 3)], fill=[15, 13, 9, 4, 4, 1]),
    "games_left": dict(font=TITAN, rings=[(5, 1), (2, 15)], fill=[9, 8, 7, 6, 5, 4]),
    "place": dict(font=TITAN, rings=[(2.4, 1)], fill=15),
    "final": dict(font=TITAN, rings=[(2.8, 1)], fill=[10, 9, 8, 7, 6, 5]),
    "gameover": dict(font=TITAN, rings=[(1.6, 15)], fill=10),
    "sign_black": dict(font=NARROW, rings=[], fill="dark"),
    "comeagain": dict(font=LILITA, rings=[(1, 1)], fill=[14, 12, 10, 8, 6, 4, 2]),
    "credit": dict(font=LILITA, rings=[(2.2, 2)], fill=15),
    "credit1": dict(font=LILITA, rings=[(2.2, 1)], fill=15),
    "stamp_ring": dict(font=LILITA, rings=[(1.3, 4)], fill=1),
    "best": dict(font=LILITA, rings=[(1, 5)], fill=[10, 9, 8, 7, 6]),
    "worst": dict(font=LILITA, rings=[(1, 5)], fill=[10, 9, 8, 7, 6]),
    "key": dict(font=NARROW, rings=[], fill=1),
    "nameentry": dict(font=TITAN, rings=[(2.2, 2)], fill=[3, 5, 6, 8, 10, 11, 13, 14]),
    "best10": dict(font=LILITA, rings=[(1.8, 11)], fill=14),
    "worst10": dict(font=LILITA, rings=[(1.8, 4)], fill=10),
    "menu": dict(font=LILITA, rings=[(1, 1)], fill=13),
    "option": dict(font=TITAN, rings=[(1, 15)], shadow=(2, 2, 15), fill=5),
    "message": dict(font=LILITA, rings=[], shadow=(1, 1, 1), fill=15),
    "entry": dict(font=TITAN, rings=[(1.6, 6)], fill=7),
    "cook": dict(font=LILITA, rings=[(1.4, 7)], fill=1),
    "preview": dict(font=TITAN, rings=[(2, 3)], fill=15),
    "bubble": dict(font=NARROW, rings=[], fill="dark"),
    "name": dict(font=LILITA, rings=[(1.6, 10)], fill=1),
    "phrase": dict(font=SERIF, rings=[], fill=9),
    "checkup": dict(font=LILITA, rings=[], fill=1),
    "speech": dict(font=SERIF, rings=[(1.3, 1)], fill=8),
    "reply": dict(font=LILITA, rings=[(3, 2)], fill=6),
    "drunk": dict(font=SERIF, rings=[], fill="dark"),
    "chug": dict(font=TITAN, rings=[(1.4, 5)], fill=4),
    "quiz_a": dict(font=LILITA, rings=[(1.5, 1)], fill="dark"),
    "number": dict(font=TITAN, rings=[(2.6, 15)], fill=[1, 3, 5, 7, 9, 11, 13]),
    "question": dict(font=ANTON, rings=[(6, 1), (1.6, 2)], fill=[3, 3, 4, 5, 6, 7, 7, 6, 5, 4, 3, 3]),
    "seal": dict(font=TITAN, rings=[(2.6, 1)], fill=9),
    "smack": dict(font=BANGERS, rings=[(3, 1)], fill=9),
    "tiny": dict(font=MICRO, pixel=True, size=11, rings=[], fill="dark"),
    "small": dict(font=JERSEY, pixel=True, size=14, rings=[], fill="dark"),
    "plain": dict(font=NARROW, rings=[], fill="dark"),
    "bold": dict(font=LILITA, rings=[], fill="dark"),
    "badge": dict(font=LILITA, rings=[(1, 1)], fill="dark"),
    "ribbon": dict(font=LILITA, rings=[], fill="dark"),
    "copyright": dict(font=MICRO, pixel=True, size=11, rings=[(1, 7)], fill=5),
}


# ---- sprite blocks -------------------------------------------------------------------------------------------------

class Sprite:
    def __init__(self, pixels, x, y, palette):
        self.pixels, self.x, self.y, self.palette = pixels, x, y, palette  # pixels: uint8 array of palette indices

    @property
    def size(self):
        return self.pixels.shape[1], self.pixels.shape[0]

    @property
    def deep(self):  # 8 bits per pixel, all palettes in a row as one of 256 colours (the quiz hosts, 168z-190z)
        return self.palette >= 256


class Block:
    """A sprite block that can be written back; an unedited one comes out byte for byte the same."""

    def __init__(self, data):
        self.data = data
        self.chunks = cpt.chunks(data)
        off = self.chunks["CDT"][0]
        self.head = data[off + 4:off + 16]
        self.count = struct.unpack_from("<I", data, off)[0]
        self.palettes = cpt.palettes(data)
        self.sprites = []
        self.packed = True  # pixels follow each other in sprite order
        end = 0
        for rec, pal in zip(cpt.sprites(data), cpt.clut_ids(data)):
            w, h, x, y, at = rec
            self.packed &= at == end or w * h < 2
            end = max(end, at + (w * h if pal >= 256 else w * h // 2))
            if pal >= 256:
                pixels = np.frombuffer(data, np.uint8, w * h, self.chunks["CPT"][0] + at).copy()
            else:
                pixels = np.array(cpt.image(data, rec), dtype=np.uint8)
            self.sprites.append(Sprite(pixels.reshape(h, w), x, y, pal))

    def colours(self, sprite):
        return [c for p in self.palettes for c in p] if sprite.deep else self.palettes[sprite.palette]

    def write(self):
        if not self.packed:
            raise ValueError("shared pixels: not supported")
        pixels, table = bytearray(), bytearray()
        for s in self.sprites:
            w, h = s.size
            table += struct.pack("<HHhhIH", w, h, s.x, s.y, len(pixels), s.palette) + TAIL
            if w * h > 1:
                # VRAM is handed out in 4 x 8 px units; three originals have odd heights
                assert w % (8 if w >= WIDE else 4) == 0 and (h % 8 == 0 or h in (36, 100, 188)), (w, h)
                flat = np.concatenate([half.reshape(-1) for half in np.hsplit(s.pixels, 2)]) if w >= WIDE \
                    else s.pixels.reshape(-1)
                pixels += flat.tobytes() if s.deep else (flat[0::2] | flat[1::2] << 4).astype(np.uint8).tobytes()
        pixels += bytes(-len(pixels) % 16)  # the game finds the next chunk at offset + size, unaligned
        off, size = self.chunks["CPL"]
        parts = [(b"CPT\0", bytes(pixels)), (b"CPL\0", self.data[off:off + size]),
                 (b"CDT\0", struct.pack("<I", len(self.sprites)) + self.fix_head() + bytes(table))]
        if "ANM" in self.chunks:
            off, size = self.chunks["ANM"]
            parts.append((b"ANM\0", self.data[off:off + size]))
        out = bytearray()
        for tag, body in parts:
            out += tag + struct.pack("<III", 0, len(out) + 16, len(body)) + body
            if tag != b"ANM\0":
                out += bytes(-len(out) % 16)
        return bytes(out + b"EOF\0" + bytes(12))

    def fix_head(self):
        first = struct.unpack_from("<I", self.head)[0]
        return (struct.pack("<I", len(self.sprites)) if first == self.count else self.head[:4]) + self.head[4:]


def source(name, archive=arc.ARC):
    """Entry NNN of an original archive, NNNz decompressed. Decoded from the archive every time: a loose unpacked copy
    could be damaged, and the build and its check would both draw from the damage."""
    with open(archive, "rb") as f:
        f.seek(8 * int(name[:3]))
        offset, size = struct.unpack("<II", f.read(8))
        f.seek(offset)
        data = f.read(size)
    return lz.decompress(data)[0] if name.endswith("z") else data


def load(block, archive=arc.ARC):
    return Block(source(block, archive))


# ---- lettering -----------------------------------------------------------------------------------------------------

@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def letters(text, style, size, scale):
    """Coverage mask of one line, cropped to its ink left and right; its rows run from ascender to descender."""
    f = font(style["font"], max(1, round(size * scale)))
    up, down = f.getmetrics()
    width = int(f.getlength(text)) + 4 * scale
    img = Image.new("L", (width + 2 * scale, up + down), 0)
    draw = ImageDraw.Draw(img)
    if style.get("pixel"):
        draw.fontmode = "1"
    draw.text((scale, 0), text, font=f, fill=255)
    a = np.asarray(img)
    cols = np.nonzero(a.any(0))[0]
    return a[:, cols[0]:cols[-1] + 1] if len(cols) else a[:, :1]


@lru_cache(None)
def cap(name, size):
    """(top, bottom) of capital letters in the line image of `letters`."""
    f = font(name, size)
    box = f.getbbox("HE")
    return box[1], box[3]


def layout(en, style, size, box_w, box_h, lead, pad, align, scale, base=None):
    """Draw the lines into a box_w x box_h mask (drawing scale). Returns (mask, top row and height of each line's
    capitals, narrowest horizontal scale used)."""
    lines = [line.replace("\0", "/") for line in en.replace("//", "\0").split("/")]
    top, bottom = cap(style["font"], max(1, round(size * scale)))
    height = bottom - top
    step = round(lead * scale) if lead else round(height * 1.28 + pad * scale * 1.2)
    total = height + step * (len(lines) - 1)
    y0 = (box_h - total) // 2 if base is None else round(base * scale) - height
    mask = np.zeros((box_h, box_w), np.uint8)
    rows, narrowest = [], 1.0
    room = box_w - round(2 * pad * scale)
    drawn = [letters(line.strip(), style, size, scale) if line.strip() else None for line in lines]
    inked = [(y0 + n * step - top + ys[0], y0 + n * step - top + ys[-1] + 1)
             for n, m in enumerate(drawn) if m is not None and len(ys := np.nonzero(m.any(1))[0])]
    clipped = False
    if inked and not style.get("pixel"):  # make room for descenders under the last line
        edge = round(pad * scale)
        over = max(b for _, b in inked) - (box_h - edge)
        spare = min(a for a, _ in inked) - edge if base is None else 0
        y0 -= max(0, min(over, spare))
        clipped = over > spare + scale
    for n, line in enumerate(lines):
        rows.append((y0 + n * step, height))
        if drawn[n] is None:
            continue
        m = drawn[n]
        if m.shape[1] > room:
            narrowest = min(narrowest, room / m.shape[1])
            m = cv2.resize(m, (max(1, room), m.shape[0]), interpolation=cv2.INTER_AREA)
        x = {"l": round(pad * scale), "c": (box_w - m.shape[1]) // 2,
             "r": box_w - m.shape[1] - round(pad * scale)}[align]
        y = y0 + n * step - top
        a, b = max(0, y), min(box_h, y + m.shape[0])
        if b > a:
            part = m[a - y:b - y]
            mask[a:b, x:x + m.shape[1]] = np.maximum(mask[a:b, x:x + m.shape[1]], part)
    return mask, rows, narrowest, total + round(2 * pad * scale) <= box_h + scale and not clipped


def reach(style):
    r = max([r for r, _ in style["rings"]] or [0])
    s = style.get("shadow")
    return max(r, max(abs(s[0]), abs(s[1])) if s else 0)


def draw_text(en, style, palette, w, h, size=None, align="c", lead=None, angle=0, rot=0, frame=False, xmin=MIN_XSCALE,
              base=None):
    """(index array h x w, 0 = nothing drawn, notes). Shrinks the size until the text fits the box."""
    if rot:
        out, notes = draw_text(en, style, palette, h, w, size, align, lead, 0, 0, frame, xmin, base)
        return np.rot90(out, -1).copy(), notes
    pixel = style.get("pixel")
    scale = 1 if pixel else SCALE
    pad = reach(style)
    if frame:
        pad += 7
    size = size or style.get("size") or h
    while True:
        mask, rows, narrow, fits = layout(en, style, size, w * scale, h * scale, lead, pad, align, scale, base)
        if (fits and narrow >= xmin) or size <= 6 or pixel:
            break
        size -= 0.5
    notes = [] if fits and narrow >= xmin else [f"does not fit (size {size}, width x{narrow:.2f})"]
    ink = mask > 127
    if frame:
        m, t = round(4 * scale), round(2.4 * scale)
        edge = np.zeros_like(ink)
        edge[m:-m, m // 2:-m // 2] = True
        edge[m + t:-m - t, m // 2 + t:-m // 2 - t] = False
        ink |= edge
    if angle:
        turn = cv2.getRotationMatrix2D((w * scale / 2, h * scale / 2), angle, 1)
        ink = cv2.warpAffine(ink.astype(np.uint8) * 255, turn, (w * scale, h * scale)) > 127
    # label every subpixel with a palette index
    label = np.zeros(ink.shape, np.uint8)
    dist = cv2.distanceTransform((~ink).astype(np.uint8), cv2.DIST_L2, 5) if not ink.all() else np.zeros(ink.shape)
    if pixel:
        dist = np.where(ink, 0, np.where(cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, 1, 99))
    for r, index in style["rings"]:
        label[dist <= r * scale] = index
    if style.get("shadow"):
        dx, dy, index = style["shadow"]
        ring = max([r for r, _ in style["rings"]] or [0])
        solid = dist <= ring * scale
        move = np.zeros_like(solid)
        dx, dy = round(dx * scale), round(dy * scale)
        move[dy:, dx:] = solid[:-dy or None, :-dx or None]
        label[move & ~solid] = index
    fill = style["fill"]
    if fill == "dark":
        fill = style["dark"]
    if isinstance(fill, int):
        label[ink] = fill
        colours = None
    else:
        colours = np.zeros(ink.shape, np.float32)
        for top, height in rows:
            t = np.clip((np.arange(ink.shape[0]) - top) / max(height, 1), 0, 1)
            near = np.abs(np.arange(ink.shape[0]) - top - height / 2) <= height * 0.75
            colours[near] = t[near, None]
        label[ink] = 255
    if pixel:
        return label, notes
    rgb = np.array(palette, np.float32)
    lut = np.zeros((256, 3), np.float32)
    lut[:len(rgb)] = rgb
    img = lut[label]
    if colours is not None:
        ramp = rgb[fill]
        at = colours[ink] * (len(fill) - 1)  # ink pixels only: the whole canvas in float64 is 60 MB a step
        lo = np.floor(at).astype(int)
        hi = np.minimum(lo + 1, len(fill) - 1)
        img[ink] = ramp[lo] + (ramp[hi] - ramp[lo]) * (at - lo)[:, None]
    solid = (label != 0).astype(np.float32)
    cover = solid.reshape(h, scale, w, scale).mean((1, 3))
    total = (img * solid[..., None]).reshape(h, scale, w, scale, 3).mean((1, 3))
    mean = total / np.maximum(cover, 1e-6)[..., None]
    fake = np.array([abs(int(c[0]) - 255) < 3 and c[1] < 12 and abs(int(c[2]) - 255) < 3 for c in palette])
    d = ((mean[:, :, None, :] - rgb[None, None]) ** 2).sum(-1)
    d[..., 0] = np.inf
    d[..., fake] = np.inf
    out = d.argmin(-1).astype(np.uint8)
    out[cover < 0.5] = 0
    return out, notes


# ---- gfx/text.tsv --------------------------------------------------------------------------------------------------

def read_rows(name):
    path = ROOT / "gfx" / name
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if n == 1:
            head = line.split("\t")
            continue
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if len(cells) != len(head):
            raise SystemExit(f"{path.name}:{n}: {len(cells)} columns, not {len(head)}")
        rows.append(dict(zip(head, cells), line=n))
    return rows


def options(text):
    out = {"clear": [], "wipe": [], "oval": [], "copy": [], "smear": []}
    for item in text.split():
        key, _, value = item.partition("=")
        if key in ("clear", "wipe", "oval", "copy", "smear"):
            out[key].append(value)
        elif key in ("size", "angle", "lead", "xmin", "base"):
            out[key] = float(value)
        elif key in ("w", "rot", "over", "fill", "ring"):
            out[key] = int(value)
        elif key in ("rect", "erase"):
            out[key] = tuple(int(v) for v in value.split(","))
        elif key in ("align", "why", "font"):
            out[key] = value
        elif key in ("keep", "join", "frame", "mid", "grid", "full") and not value:
            out[key] = True
        else:
            raise SystemExit(f"unknown option {item!r}")
    return out


def ints(text):
    return [int(v) for v in text.split(",")]


def wall_menus(sprite, canvas, words, opt):
    """Paper strips on a wall (white = palette index 1): one word each, top to bottom, the words taken in turn."""
    white = cv2.morphologyEx((canvas == 1).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    found = cv2.connectedComponentsWithStats(white)[2][1:]
    strips = sorted((int(x), int(y), int(w), int(h)) for x, y, w, h, n in found if h >= 12 and w <= 24 and n > 40)
    style = {**STYLES["tiny"], "fill": opt["fill"]}
    problems = []
    for n, (x, y, w, h) in enumerate(strips):
        canvas[y:y + h, x:x + w] = 1
        if w < 7:
            continue
        art, notes = draw_text(words[n % len(words)], style, None, w, h, rot=90)
        canvas[y:y + h, x:x + w][art > 0] = art[art > 0]
        problems += notes
    sprite.pixels = canvas
    return problems


def repaint(canvas, palette, gone, corners, size):
    """Fill the pixels with palette indices `gone` from their surroundings, picture by picture inside its border."""
    rgb = np.array(palette, np.float32)
    left = [i for i in range(len(palette)) if i not in gone]
    for x, y in corners:
        part = canvas[y + 1:y + size[1] - 1, x + 1:x + size[0] - 1]
        hole = cv2.dilate(np.isin(part, gone).astype(np.uint8), np.ones((5, 5), np.uint8))  # soft edges too
        filled = cv2.inpaint(rgb[part].astype(np.uint8), hole, 9, cv2.INPAINT_TELEA).astype(np.float32)
        nearest = ((filled[:, :, None] - rgb[left]) ** 2).sum(-1).argmin(-1)
        part[hole > 0] = np.array(left, np.uint8)[nearest][hole > 0]


def trim(sprite):
    """Cut transparent margins off (the loader takes any size and keeps the pivot), so the block unpacks smaller."""
    ys, xs = np.nonzero(sprite.pixels)
    if not len(ys):
        return
    x0, y0 = int(xs[0:].min()), int(ys.min())
    w, h = multiple(int(xs.max()) + 1 - x0, 4), multiple(int(ys.max()) + 1 - y0, 8)
    if w >= WIDE:
        w = multiple(w, 8)
    old_w, old_h = sprite.size
    w, h = min(w, old_w), min(h, old_h)
    x0, y0 = min(x0, old_w - w), min(y0, old_h - h)
    sprite.pixels = sprite.pixels[y0:y0 + h, x0:x0 + w].copy()
    sprite.x, sprite.y = sprite.x + x0, sprite.y + y0


def redraw(block, row):
    """Draw one gfx/text.tsv row into the block. Returns problems."""
    opt = options(row["opts"])
    if row["en"] == "=":
        return [] if opt.get("why") else ["kept without why="]
    numbers = [int(v) for v in row["sprites"].split("+")]
    parts = [block.sprites[n] for n in numbers]
    if "w" in opt:
        assert len(parts) == 1, "w= needs a single sprite"
        s = parts[0]
        wide = np.zeros((s.size[1], opt["w"]), np.uint8)
        n = min(opt["w"], s.size[0])
        wide[:, :n] = s.pixels[:, :n]
        if "mid" in opt:
            s.x -= (opt["w"] - s.size[0]) // 2
        s.pixels = wide
    if "grid" in opt:
        w, h = parts[0].size
        at = [(i % 2 * w, i // 2 * h) for i in range(len(parts))]
    elif "join" in opt or len(parts) == 1:
        at, x = [], 0
        for s in parts:
            at.append((x, 0))
            x += s.size[0]
    else:
        x0, y0 = min(s.x for s in parts), min(s.y for s in parts)
        at = [(s.x - x0, s.y - y0) for s in parts]
    width = max(x + s.size[0] for s, (x, _) in zip(parts, at))
    height = max(y + s.size[1] for s, (_, y) in zip(parts, at))
    canvas = np.zeros((height, width), np.uint8)
    for s, (x, y) in zip(parts, at):
        canvas[y:y + s.size[1], x:x + s.size[0]] = s.pixels
    before = canvas.copy()
    if "keep" not in opt:
        canvas[:] = 0
    for item in opt["copy"]:
        area, source = item.split(":")
        (x, y, w, h), (sx, sy) = ints(area), ints(source)
        canvas[y:y + h, x:x + w] = before[sy:sy + h, sx:sx + w]
    for item in opt["smear"]:
        area, source = item.split(":")
        x, y, w, h = ints(area)
        canvas[y:y + h, x:x + w] = before[int(source), x:x + w]
    if "erase" in opt:
        repaint(canvas, block.colours(parts[0]), opt["erase"], at, parts[0].size)
    if row["style"] == "menus":
        return wall_menus(parts[0], canvas, row["en"].split(","), opt)
    for item in opt["clear"]:
        area, index = item.split(":")
        x, y, w, h = ints(area)
        canvas[y:y + h, x:x + w] = int(index)
    for item in opt["wipe"]:
        area, index, old = item.split(":")
        x, y, w, h = ints(area)
        part = canvas[y:y + h, x:x + w]
        part[np.isin(part, ints(old))] = int(index)
    for item in opt["oval"]:
        area, index = item.split(":")
        cx, cy, rx, ry = ints(area)
        yy, xx = np.mgrid[:height, :width]
        canvas[((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1] = int(index)
    style = dict(STYLES[row["style"]])
    if "fill" in opt:
        style["fill"] = opt["fill"]
        if style.get("pixel") is None and style["fill"] == "dark":
            style["dark"] = opt["fill"]
    if style["fill"] == "dark":
        return [f"style {row['style']} needs fill="]
    if "font" in opt:
        style["font"] = opt["font"]
    if "ring" in opt:
        style["rings"] = [(style["rings"][0][0], opt["ring"])]
    x, y, w, h = opt.get("rect", (0, 0, width, height))
    if x + w > width or y + h > height:
        return [f"rect ends at {x + w},{y + h}, the picture is {width}x{height}"]
    text = row["en"]
    image = re.match(r"^(.*?)\{(\d+),(\d+),(\d+),(\d+)\}(.*)$", text)
    palette = block.colours(parts[0])
    args = dict(size=opt.get("size"), align=opt.get("align", "c"), lead=opt.get("lead"), angle=opt.get("angle", 0),
                rot=opt.get("rot", 0), frame="frame" in opt, xmin=opt.get("xmin", MIN_XSCALE),
                base=opt.get("base"))
    if image:  # text, a piece of the original picture, text
        left, right = image[1].strip(), image[6].strip()
        ix, iy, iw, ih = (int(v) for v in image.groups()[1:5])
        room = w - iw - 4
        measure = [letters(t, style, args["size"] or h, SCALE).shape[1] / SCALE + 2 * reach(style) + 2 if t else 0
                   for t in (left, right)]
        room = min(room, round(sum(measure)))
        lw = round(room * measure[0] / max(1, sum(measure)))
        problems, pen = [], x
        for piece, pw in ((left, lw), (None, iw), (right, room - lw)):
            if piece is None:
                canvas[iy:iy + ih, pen + 2:pen + 2 + iw] = before[iy:iy + ih, ix:ix + iw]
                pen += iw + 4
            elif piece:
                art, notes = draw_text(piece, style, palette, pw, h, **args)
                canvas[y:y + h, pen:pen + pw][art > 0] = art[art > 0]
                problems += notes
                pen += pw
    else:
        art, problems = draw_text(text, style, palette, w, h, **args)
        area = canvas[y:y + h, x:x + w]
        put = art > 0
        if "over" in opt:
            put &= area == opt["over"]
        area[put] = art[put]
    for s, (x, y) in zip(parts, at):
        s.pixels = canvas[y:y + s.size[1], x:x + s.size[0]].copy()
        if "keep" not in opt and "full" not in opt:
            trim(s)
    return problems


# ---- title cards (entry 006 holds the glyph positions) -------------------------------------------------------------

LAYOUTS = 0x59F0  # entry 006: 28 pointers to lists of 4 s16 x, y, sprite, 0; -1 x 4 ends a list
NO_GAME = 7  # the list of a title that is on no card
OVERLAY_006 = 0x5BDD0
TITLES = [f"{n:03d}z" for n in range(33, 164, 5)]
WIDEST = 248  # a sprite of 256 px or more is stored in halves, and the title cards draw only the first
BLANK = np.zeros((1, 1), np.uint8)


def title_lists(data):
    """[(offset, [(x, y, sprite, 0)])] of the 27 lists, in the order of TITLES."""
    out = []
    for k, pointer in enumerate(struct.unpack_from(f"<{len(TITLES) + 1}I", data, LAYOUTS)):
        if k == NO_GAME:
            continue
        start = pos = pointer - OVERLAY_006
        items = []
        while True:
            rec = struct.unpack_from("<4h", data, pos)
            pos += 8
            if rec == (-1, -1, -1, -1):
                break
            items.append(rec)
        out.append((start, items))
    return out


def multiple(n, m):
    return (n + m - 1) // m * m


def title_card(block, en, slots):
    """Replace a title's glyph sprites (4 and up) with one sprite per word. Returns (records, problems)."""
    style = STYLES["title"]
    palette = block.palettes[block.sprites[4].palette]
    lines = [[w.replace("_", " ") for w in line.split()] for line in en.split("/")]
    words = sum(map(len, lines))
    problems = [] if words <= slots else [f"{words} words, {slots} slots"]
    size = {1: 60, 2: 56, 3: 48, 4: 38}[len(lines)]
    pad = reach(style)
    gap = 0.24
    wide = lambda line, s: sum(letters(w, style, s, 1).shape[1] for w in line) + (len(line) - 1) * (gap * s) + 2 * pad
    alone = lambda s: max(wide([w], s) for line in lines for w in line) + 6
    while size > 20 and (max(wide(line, size) for line in lines) > 300 or alone(size) > WIDEST):
        size -= 1
    top, bottom = cap(style["font"], round(size * SCALE))
    row = (bottom - top) / SCALE
    step = min(74, (232 - row) / max(1, len(lines) - 0.4))
    step = max(step, row * 1.3) if len(lines) > 1 else 0
    y = 120 - step * (len(lines) - 1) / 2
    records, art = [], []
    for n, line in enumerate(lines):
        total = wide(line, size)
        slack = max(0, 300 - total)
        lean = 0 if len(lines) == 1 else (n / (len(lines) - 1) - 0.5) * min(slack, 70)
        x = 160 - total / 2 + lean
        for m, word in enumerate(line):
            ink = letters(word, style, size, 1).shape[1]
            w, h = multiple(round(ink + 2 * pad + 6), 8), multiple(round(row * 1.35 + 2 * pad + 6), 8)
            img, notes = draw_text(word, style, palette, w, h, size=size, angle=2.5 if (n + m) % 2 else -2.5)
            problems += notes
            cx = x + pad + ink / 2
            records.append((round(cx), round(y), 4 + len(art), 0))
            art.append(Sprite(img, 1 - w // 2, 1 - h // 2, block.sprites[4].palette))
            trim(art[-1])
            x += ink + gap * size
        y += step
    old = len(block.sprites) - 4
    blank = [Sprite(BLANK, 1, 1, block.sprites[4].palette) for _ in range(max(0, old - len(art)))]
    block.sprites[4:] = art + blank
    return records, problems


# ---- rank names ----------------------------------------------------------------------------------------------------

def ranks():
    doc = json.loads((ROOT / "script/rank.json").read_text(encoding="utf-8"))
    return [e["en"] for e in doc["entries"]]


RANK = dict(font=NARROW, rings=[], fill=1)  # black on a white scroll
RANK_WHITE = dict(font=NARROW, rings=[(1.1, 2)], fill=13)  # white with a brown edge on the results tower
RANK_LIST = dict(font=NARROW, rings=[(1.1, 15)], fill=13)  # ranking table

# block: (table entry, table offset, record stride, slots, value added to the sprite number, blank value,
#         first glyph sprite, letter height of the scroll column)
RANK_TABLES = {
    "011z": ("010", 0x238, 12, 5, -75, -1, 75),
    "013z": ("012", 0x21C, 12, 5, -69, -1, 69),
    "019z": ("018", 0x1AF6, 10, 5, 4, 2, 0),
    "028z": ("027", 0x9C, 12, 5, 0, -1, 7),
}
GLYPHS = 179  # rank glyph sprites in each block


def rank_sprites(block, name, first):
    """One sprite per rank from `first` on; the glyph sprites left over become blanks."""
    old = block.sprites[first]
    palette, problems, art = block.palettes[old.palette], [], []
    for rank in ranks():
        if name == "028z":
            # 80 px: the player's initials follow
            img, notes = draw_text(rank, RANK_LIST, palette, 80, 16, size=13, align="l")
            sprite = Sprite(img, old.x, old.y, old.palette)
        else:  # reads top to bottom, on a column 16 px wide and 5 glyphs (80 px) tall
            img, notes = draw_text(rank, RANK, palette, 16, 80, size=13, rot=90, align="l")
            sprite = Sprite(img, old.x, old.y, old.palette)
        trim(sprite)
        problems += [f"{rank}: {n}" for n in notes]
        art.append(sprite)
    art += [Sprite(BLANK, 1, 1, old.palette) for _ in range(GLYPHS - len(art))]
    block.sprites[first:first + GLYPHS] = art
    return problems


def rank_table(data, name):
    """Point every rank's record at its one sprite."""
    _, off, stride, slots, add, blank, first = RANK_TABLES[name]
    out = bytearray(data)
    for r in range(73):
        struct.pack_into(f"<{slots}h", out, off + stride * r, first + r + add, *[blank] * (slots - 1))
    return bytes(out)


# The results tower: a 256 x 85 map of 16 px cells, each rank a step three cells wide (entry 006 holds it packed).
TOWER_MAP, TOWER_W, TOWER_PLAIN, TOWER_ROWS = 0xF238, 256, 2, 5


def tower_columns(cells):
    """[(row, column) of the first glyph] per rank, best first."""
    found = []
    for x in range(TOWER_W):
        ys = np.nonzero(cells[:, x] > 3)[0]
        if len(ys):
            found.append((int(ys[0]), x))
    return found


def tower(block, cells):
    """Draw the ranks as tiles and rewrite the map. Returns (cells, problems)."""
    cells = cells.copy()
    places = tower_columns(cells)
    names = ranks()
    assert len(places) == len(names), len(places)
    if places[0][0] > places[-1][0]:
        places.reverse()
    plain = block.sprites[TOWER_PLAIN]
    pal = block.sprites[4].palette
    palette, back = block.palettes[pal], block.palettes[plain.palette]
    recolour = np.array([min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(palette[i], c)))
                         for c in back], np.uint8)
    base = recolour[plain.pixels]
    cells[cells > 3] = TOWER_PLAIN
    tiles, order, problems = {base.tobytes(): TOWER_PLAIN}, [], []
    free = list(range(4, 4 + GLYPHS))
    for (y, x), name in zip(places, names):
        text = name.replace(" ", "/")
        lines = text.count("/") + 1
        h = 16 * min(TOWER_ROWS, lines if lines > 1 else 1)
        img, notes = draw_text(text, RANK_WHITE, palette, 48, h, size=13.5, lead=13 if lines > 1 else None)
        problems += [f"{name}: {n}" for n in notes]
        for j in range(h // 16):
            for i in range(3):
                art = img[j * 16:j * 16 + 16, i * 16:i * 16 + 16]
                tile = np.where(art > 0, art, base).astype(np.uint8)
                key = tile.tobytes()
                if key not in tiles:
                    number = free.pop(0) if free else len(block.sprites)
                    sprite = Sprite(tile, plain.x, plain.y, pal)
                    if number == len(block.sprites):
                        block.sprites.append(sprite)
                    else:
                        block.sprites[number] = sprite
                    tiles[key] = number
                    order.append(number)
                cells[y + j, x - 1 + i] = tiles[key]
    for number in free:
        block.sprites[number] = Sprite(BLANK, 1, 1, pal)
    return cells, problems


# Entry 020: seven sprites drop in, 40 px apart. げ～むお～ば～ becomes ~ GA ME (gap) OV ER ~
GAME_OVER = [(0, 4), (4, 0), (1, 1), (2, 5), (4, 2), (3, 3), (4, 4)]


# ---- everything ----------------------------------------------------------------------------------------------------

def tower_cells(archive=arc.ARC):
    raw, _ = lz.decompress(source("006", archive)[TOWER_MAP:])
    return np.frombuffer(raw, "<i2").reshape(-1, TOWER_W)


def draw_block(name, archive=arc.ARC):
    """(name, new block bytes, {"title": records, "cells": map} side data, problems)"""
    block = load(name, archive)
    problems, side = [], {}
    for row in read_rows("text.tsv"):
        if row["block"] == name:
            problems += [f"{name} {row['sprites']} {row['en']!r}: {p}" for p in redraw(block, row)]
    for row in read_rows("titles.tsv"):
        if row["block"] == name:
            lists = title_lists(source("006", archive))
            slots = len(lists[TITLES.index(name)][1])
            side["title"], notes = title_card(block, row["en"], slots)
            problems += [f"{name} {row['en']!r}: {p}" for p in notes]
    if name in RANK_TABLES:
        problems += [f"{name} {p}" for p in rank_sprites(block, name, RANK_TABLES[name][6])]
    if name == "021z":
        # the gap in GAME_OVER (a 1 x 1 blank shows as a dot here)
        block.sprites.append(Sprite(np.zeros((8, 8), np.uint8), -3, -3, block.sprites[0].palette))
    if name == "005z":
        side["cells"], notes = tower(block, tower_cells(archive))
        problems += [f"{name} {p}" for p in notes]
    return name, block.write(), side, problems


def blocks():
    names = {r["block"] for r in read_rows("text.tsv") if r["en"] != "="} | {r["block"] for r in read_rows("titles.tsv")}
    return sorted(names | set(RANK_TABLES) | {"005z"})


def entries(only=None, archive=arc.ARC):
    """({"NNNz" or "NNN": bytes} for the archive, the results-tower cells, problems). archive: the original to draw
    from."""
    names = [n for n in blocks() if not only or n in only]
    out, problems, cells = {}, [], None
    layouts = bytearray(source("006", archive))
    lists = title_lists(bytes(layouts))
    with ProcessPoolExecutor(max_workers=6) as pool:
        for name, data, side, notes in pool.map(partial(draw_block, archive=archive), names):
            out[name] = data
            problems += notes
            if "title" in side:
                start, items = lists[TITLES.index(name)]
                records = side["title"] + [(-1,) * 4] * (len(items) + 1 - len(side["title"]))
                for i, rec in enumerate(records):
                    struct.pack_into("<4h", layouts, start + 8 * i, *rec)
            cells = side.get("cells", cells)
    out["006"] = bytes(layouts)
    for name, spec in RANK_TABLES.items():
        if name in out:
            out[spec[0]] = rank_table(source(spec[0], archive), name)
    if "021z" in out:
        code = bytearray(source("020", archive))
        for slot, (old, new) in enumerate(GAME_OVER):
            at = 0x0C + 12 * slot
            assert struct.unpack_from("<h", code, at)[0] == old, slot
            struct.pack_into("<h", code, at, new)
        out["020"] = bytes(code)
    return out, cells, problems


def stamp():
    """Hash of everything the drawings depend on."""
    h = hashlib.sha1()
    for p in sorted([*(ROOT / "gfx").glob("*.tsv"), *FONTS.glob("*.ttf"), ROOT / "script/rank.json",
                     Path(__file__)]):
        h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()


def survey():
    """{block: set of sprites} listed with Japanese in docs/re/graphics.md's machine-readable list."""
    out = {}
    text = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")
    section = re.search(r"```survey\n(.*?)```", text, re.S)
    if not section:
        raise SystemExit("docs/re/graphics.md: no ```survey list")
    for line in section[1].splitlines():
        block, _, items = line.partition(" ")
        for item in items.replace(",", " ").split():
            a, _, b = item.partition("-")
            out.setdefault(block, set()).update(range(int(a), int(b or a) + 1))
    return out


def covered():
    out = {}
    for row in read_rows("text.tsv"):
        out.setdefault(row["block"], set()).update(int(v) for v in row["sprites"].split("+"))
    for row in read_rows("titles.tsv"):
        out.setdefault(row["block"], set()).update(range(4, len(load(row["block"]).sprites)))
    for name, spec in RANK_TABLES.items():
        out.setdefault(name, set()).update(range(spec[6], spec[6] + GLYPHS))
    out.setdefault("005z", set()).update(range(4, 4 + GLYPHS))
    return out


def sheet(out, only):
    out.mkdir(parents=True, exist_ok=True)
    for name in blocks():
        if only and name not in only:
            continue
        old, new = load(name), Block((OUT / f"{name}.bin").read_bytes())
        pairs = []
        for i in range(max(len(old.sprites), len(new.sprites))):
            pics = [b.sprites[i] if i < len(b.sprites) else None for b in (old, new)]
            if pics[0] and pics[1] and np.array_equal(pics[0].pixels, pics[1].pixels):
                continue
            pairs.append((i, [to_image(b, s) for b, s in zip((old, new), pics)]))
        if pairs:
            grid(pairs).save(out / f"{name}.png")


def to_image(block, sprite, ground=(70, 110, 90)):
    if sprite is None:
        return Image.new("RGB", (8, 8), ground)
    colours = np.array([ground, *block.colours(sprite)[1:]], np.uint8)
    return Image.fromarray(colours[sprite.pixels])


def grid(pairs, width=1300):
    cells, x, y, row = [], 0, 0, 0
    for i, (a, b) in pairs:
        w, h = max(a.width + b.width + 6, 24), max(a.height, b.height) + 14
        if x + w > width and x:
            x, y, row = 0, y + row, 0
        cells.append((i, a, b, x, y))
        x, row = x + w + 10, max(row, h)
    out = Image.new("RGB", (width, y + row), (40, 0, 40))
    draw = ImageDraw.Draw(out)
    for i, a, b, x, y in cells:
        draw.text((x, y), str(i), fill=(255, 255, 0))
        out.paste(a, (x, y + 12))
        out.paste(b, (x + a.width + 4, y + 12))
    return out


def build(only=None):
    made, cells, problems = entries(only)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in made.items():
        (OUT / f"{name}.bin").write_bytes(data)
    if cells is not None:
        (OUT / "tower.map").write_bytes(cells.astype("<i2").tobytes())
    if not only:
        (OUT / "stamp.txt").write_text(stamp() + "\n", encoding="utf-8")
    return problems


# Rows where original pixels may run over the edge of a cleared area: (block, sprites) -> (pixels, what they are).
# Looked at zoomed, original beside English; a different count means the row changed and must be looked at again.
ADJOINING = {
    ("009z", "0"): (1, "title logo outline next to the subtitle"),
    ("026z", "12"): (4, "laurel wreath under the stamp"),
    ("046z", "5"): (12, "station sign frame"),
    ("051z", "4"): (11, "shop awning stripes"),
    ("051z", "5"): (5, "police box sign and the flag's edge"),
    ("056z", "7"): (14, "door sign frame"),
    ("106z", "23"): (2, "folder outline"),
    ("106z", "24"): (2, "folder outline"),
    ("111z", "6"): (2, "banknote border"),
    ("121z", "10"): (9, "banner cloth shading"),
    ("156z", "9"): (4, "sleeve behind the price"),
    ("161z", "25"): (7, "paper border and tape"),
}


def cut_strokes(row, block=None):
    """Pixels outside a kept picture's clear=/wipe= areas that carry on a stroke inside them: a leftover of the
    original lettering, unless the art itself goes on there (ADJOINING). Returns the set of (x, y)."""
    opt = options(row["opts"])
    if row["en"] == "=" or row["style"] == "menus" or "keep" not in opt:
        return set()
    block = block or load(row["block"])
    before = np.hstack([block.sprites[int(n)].pixels for n in row["sprites"].split("+")])
    h, w = before.shape
    area, ink = np.zeros((h, w), bool), np.zeros((h, w), bool)
    for kind in ("clear", "wipe"):
        for item in opt[kind]:
            where, index, *old = item.split(":")
            x, y, cw, ch = ints(where)
            inside = before[y:y + ch, x:x + cw]
            area[y:y + ch, x:x + cw] = True
            ink[y:y + ch, x:x + cw] |= np.isin(inside, ints(old[0])) if old else (inside != int(index)) & (inside != 0)
    return {(int(x + dx), int(y + dy)) for y, x in zip(*np.nonzero(ink)) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
            if 0 <= y + dy < h and 0 <= x + dx < w and not area[y + dy, x + dx] and before[y + dy, x + dx] == before[y, x]}


def leftovers(rows):
    """Cut strokes by row, against ADJOINING. Two rows of one sprite (two signs) are counted together."""
    found = {}
    for row in rows:
        key = row["block"], row["sprites"]
        found[key] = found.get(key, set()) | cut_strokes(row)
    return [f"{b} {s}: {len(px)} original pixels run over the cleared area at {sorted(px)[:4]}, "
            f"{ADJOINING.get((b, s), (0,))[0]} allowed" for (b, s), px in found.items()
            if len(px) != ADJOINING.get((b, s), (0,))[0]]


def check():
    problems = leftovers(read_rows("text.tsv"))
    have = covered()
    for block, sprites in survey().items():
        missing = sorted(sprites - have.get(block, set()))
        if missing:
            problems.append(f"{block}: survey sprites with no row in gfx/: {missing}")
    if any(not n for n in ranks()):
        problems.append("script/rank.json has untranslated ranks")
    else:
        problems += entries()[2]
    return problems


def main(argv):
    if argv[:1] == ["build"]:
        problems = build(argv[1:])
    elif argv[:1] == ["sheet"] and len(argv) > 1:
        sheet(Path(argv[1]), argv[2:])
        return
    elif argv == ["check"]:
        problems = check()
    else:
        sys.exit(__doc__)
    for p in problems:
        print(p)
    print(f"{len(problems)} problems")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main(sys.argv[1:])
