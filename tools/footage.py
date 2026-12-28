"""English game art inside the opening movie's recorded play scenes (docs/re/movies.md). Used by tools/movie.py.

    python -X utf8 tools/footage.py fit [FIRST-LAST]   how well each row of gfx/footage.tsv lies on its frames (misfit 0..1)

gfx/footage.tsv columns: frames, art, place, opts, jp, en
    frames  `670-674`, one number, or a list `633,635-638`
    art     `086z:56` or `096z:30+31`: a sprite of the original game, replaced by the same sprite of the English game
            (tools/gfx.py), so the words are written once, in gfx/text.tsv. en says what it reads.
            `tower:x,y,w,h`: that part (in tiles) of the results staircase, with its rank titles.
            `ink`: no sprite to take. Erase the lettering in the box and write `en` there (`-`: only erase).
    place   x,y,sx,sy[,angle]: left top corner in the first frame, scale and turn. For `ink`: x,y,w,h of the box.
    opts    scroll=dx[,dy]  px per frame                 track=N   look for the sprite up to N px around the place
            slack=N         how far a pixel may be off the original sprite and still count as the sprite (default 60)
            clip=x0,y0,x1,y1  part of the frame it may touch; `follow`: it scrolls along
            below=x0,y0,x1,y1  only what lies under this line (a scene with a sloping edge covers the rest)
            top             nothing covers it           whole     paint all of the sprite, not only what differs
            own             the sprite's own colours, not measured in the frame (when most of it is hidden)
            tone=r,g,b      the footage's colour of the lettering; white stays white
            glass=A         see-through: A of the sprite (in the colour of tone=), the rest what is behind it
            mix             the scene is dissolving: add the difference between the two sprites in the share left
            ink: font= size= rot= fill=r,g,b ring=r,g,b edge= align= lead= angle= pixel
                 dark[=N] light[=N] any[=N]  which pixels are the lettering: N off the box's own colour
                 grow=N (erase this much round it)   flat (paint the box in its own colour)
"""
import re
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

import gfx

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "gfx/footage.tsv"
W, H = 320, 240
COLUMNS = ["frames", "art", "place", "opts", "jp", "en"]


# ---- table ---------------------------------------------------------------------------------------------------------

def spread(text):
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


@lru_cache(None)
def rows():
    lines = TABLE.read_text(encoding="utf-8").splitlines()
    assert lines[0].split("\t") == COLUMNS, "gfx/footage.tsv: header"
    out = []
    for n, line in enumerate(lines[1:], 2):
        if not line or line.startswith("#"):
            continue
        cells = line.split("\t")
        if len(cells) != len(COLUMNS):
            raise SystemExit(f"footage.tsv:{n}: {len(cells)} columns, not {len(COLUMNS)}")
        row = dict(zip(COLUMNS, cells), line=n)
        row["frames"] = spread(row["frames"])
        row["place"] = [float(v) for v in row["place"].split(",")]
        row["opts"] = {k: v or True for k, _, v in (item.partition("=") for item in row["opts"].split())}
        out.append(row)
    return out


def frames():
    return sorted({n for row in rows() for n in row["frames"]})


# ---- pictures ------------------------------------------------------------------------------------------------------

def fill_in(img, mask, grow=2):
    """Paint the masked pixels from their surroundings."""
    mask = cv2.dilate(mask.astype(np.uint8), np.ones((2 * grow + 1,) * 2, np.uint8))
    out = cv2.inpaint(np.clip(img, 0, 255).astype(np.uint8), mask, 4, cv2.INPAINT_TELEA).astype(np.float32)
    return np.where(mask[..., None] > 0, out, img)


@lru_cache(None)
def block(name, english):
    return gfx.Block(gfx.draw_block(name)[1]) if english else gfx.load(name)


def paint(canvas, block, sprite, x, y):
    colours = np.array([c[:3] for c in block.colours(sprite)], np.float32)
    fake = (colours[:, 0] > 252) & (colours[:, 1] < 12) & (colours[:, 2] > 252)
    solid = (sprite.pixels > 0) & ~fake[sprite.pixels]
    part = canvas[y:y + sprite.size[1], x:x + sprite.size[0]]
    part[solid] = np.dstack([colours[sprite.pixels], np.ones(solid.shape)])[solid]


@lru_cache(None)
def tower(english):
    """(block, tile map) of the results staircase"""
    if not english:
        return gfx.load("005z"), gfx.tower_cells()
    _, data, side, _ = gfx.draw_block("005z")
    return gfx.Block(data), side["cells"]


@lru_cache(None)
def pair(art):
    """(original, English, left, top, near): the sprite pictures as RGBA (alpha 0..1) on one canvas, the original's
    corner on it, and the surroundings of what differs. The sprites meet at their pivots."""
    name, _, ids = art.partition(":")
    ids = [int(v) for v in re.split(r"[+,]", ids)]
    out = []
    if name == "tower":
        x0, y0, w, h = ids
        left = top = 0
        for english in (False, True):
            tiles, cells = tower(english)
            picture = np.zeros((16 * h, 16 * w, 4), np.float32)
            for j in range(h):
                for i in range(w):
                    if cells[y0 + j, x0 + i] > 0:
                        paint(picture, tiles, tiles.sprites[cells[y0 + j, x0 + i]], 16 * i, 16 * j)
            out.append(picture)
    else:
        both = [[block(name, english).sprites[i] for i in ids] for english in (False, True)]
        # the corner of the original art stays the corner of the canvas; English art that is wider sticks out
        x0, y0 = min(s.x for s in both[0]), min(s.y for s in both[0])
        left = max(0, x0 - min(s.x for s in both[1]))
        top = max(0, y0 - min(s.y for s in both[1]))
        w = max(s.x + s.size[0] for part in both for s in part) - x0 + left
        h = max(s.y + s.size[1] for part in both for s in part) - y0 + top
        for english, sprites in zip((False, True), both):
            picture = np.zeros((h, w, 4), np.float32)
            for s in sprites:
                paint(picture, block(name, english), s, s.x - x0 + left, s.y - y0 + top)
            out.append(picture)
    near = cv2.dilate((np.abs(out[0] - out[1]).max(-1) > 0.01).astype(np.uint8), np.ones((25, 25), np.uint8))
    return out[0], out[1], left, top, near.astype(np.float32)


def lay(art, x, y, sx, sy, angle=0.0, left=0, top=0):
    """The picture on an empty frame, colours multiplied by alpha."""
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    m = np.array([[c * sx, -s * sy, 0], [s * sx, c * sy, 0]])
    m[:, 2] = np.array([x, y]) + m[:, :2] @ np.array([0.5 - left, 0.5 - top]) - 0.5
    pre = art if art.ndim == 2 else np.dstack([art[..., :3] * art[..., 3:], art[..., 3]])
    return cv2.warpAffine(pre.astype(np.float32), m.astype(np.float32), (W, H), flags=cv2.INTER_LINEAR)


def clipped(row, n):
    area, opts = np.ones((H, W), bool), row["opts"]
    if "clip" in opts:
        x0, y0, x1, y1 = (int(v) for v in opts["clip"].split(","))
        move = round(scrolled(row, n)[0] - row["place"][0]) if "follow" in opts else 0
        area[:] = False
        area[y0:y1, max(0, x0 + move):max(0, x1 + move)] = True
    if "below" in opts:
        x0, y0, x1, y1 = (float(v) for v in opts["below"].split(","))
        y, x = np.mgrid[:H, :W]
        area &= y > y0 + (x - x0) * (y1 - y0) / (x1 - x0) + 1.5
    return area


# ---- finding a sprite ----------------------------------------------------------------------------------------------

def misfit(frame, art, place, shown=None):
    """1 - correlation of the original sprite (what lies near the lettering) with the frame."""
    jp, _, left, top, near = pair(art)
    t = lay(jp, *place, left=left, top=top)
    m = (t[..., 3] > 0.97) & (lay(near, *place, left=left, top=top) > 0.5)
    if shown is not None:
        m &= shown
    if m.sum() < 25:
        return 9.0
    a, b = t[m][:, :3], frame[m]
    a, b = a - a.mean(0), b - b.mean(0)
    return 1 - float((a * b).sum() / np.sqrt((a ** 2).sum() * (b ** 2).sum() + 1e-6))


def track(frame, art, place, far, shown=None):
    """Move the place up to `far` px to where the sprite fits best."""
    step, best = 1.0, (misfit(frame, art, place, shown), list(place))
    home = list(place)
    if far > 1:
        for dy in range(-far, far + 1):
            for dx in range(-far, far + 1):
                p = [home[0] + dx, home[1] + dy, *home[2:]]
                best = min(best, (misfit(frame, art, p, shown), p))
    while step >= 0.125:
        moved = False
        for i, d in ((0, step), (0, -step), (1, step), (1, -step)):
            p = list(best[1])
            p[i] += d
            if abs(p[i] - home[i]) <= far:
                v = misfit(frame, art, p, shown)
                if v < best[0] - 1e-5:
                    best, moved = (v, p), True
        if not moved:
            step /= 2
    return best


def scrolled(row, n):
    place = list(row["place"])
    if "scroll" in row["opts"]:
        d = [float(v) for v in str(row["opts"]["scroll"]).split(",")] + [0.0]
        place[0] += d[0] * (n - row["frames"][0])
        place[1] += d[1] * (n - row["frames"][0])
    return place


def placed(row, n, frame, shown=None):
    """(misfit, place) of a sprite row in frame n"""
    opts, place = row["opts"], scrolled(row, n)
    area = clipped(row, n)
    shown = area if shown is None else shown & area
    if "track" in opts:
        return track(frame, row["art"], place, int(opts["track"]), shown)
    return misfit(frame, row["art"], place, shown), place


# ---- replacing it --------------------------------------------------------------------------------------------------

def tones(art, frame, mask):
    """(3 x 3 matrix, 3 offsets) that turn the sprite's colours into the footage's, which often shows another of the
    game's palettes. What stands in front of the sprite counts less with every round."""
    x = np.dstack([cv2.GaussianBlur(art, (3, 3), 0.6), np.ones((H, W), np.float32)])[mask].astype(np.float64)
    y = frame[mask].astype(np.float64)
    weight = np.ones(len(x))
    pull = np.diag([100.0, 100, 100, 1e-3])  # with too few colours to tell: leave them alone
    for _ in range(6):
        left = (x * weight[:, None]).T @ x + pull * weight.sum()
        right = (x * weight[:, None]).T @ y + (pull * weight.sum())[:, :3]
        fit = np.linalg.solve(left, right)
        off = np.abs(y - x @ fit).mean(1)
        weight = 1 / (1 + (off / max(12, np.median(off) * 1.5)) ** 2)
    return fit[:3].astype(np.float32), fit[3].astype(np.float32)


def share_left(old, frame, mask):
    """How much of a sprite is left in a dissolve, from its local contrast (the rest of the picture has its own)."""
    def local(img):  # not the finest detail: the footage is softer than the sprite
        return (cv2.GaussianBlur(img, (0, 0), 1.3) - cv2.GaussianBlur(img, (0, 0), 5))[mask]
    x, y = local(old), local(frame)
    return float(np.clip(1.15 * (x * y).sum() / max((x * x).sum(), 1), 0, 1))  # a sprite never lies exactly: a bit more


def swap(img, frame, row, n, free=None, front=None):
    """Put the English sprite over the original one in img. frame: the untouched frame. free: pixels img repainted
    where a caption was taken away. front: pixels something stands in front of."""
    opts, area = row["opts"], clipped(row, n)
    shown = np.ones((H, W), bool)
    if free is not None:
        shown &= ~free
    if front is not None:
        shown &= ~front
        area &= ~front
    _, place = placed(row, n, frame, shown)
    jp, en, left, top, near = pair(row["art"])
    old, new = (lay(a, *place, left=left, top=top) for a in (jp, en))
    differs = lay((np.abs(jp - en).max(-1) > 0.01).astype(np.float32), *place, left=left, top=top) > 0.02
    differs = cv2.dilate(differs.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    solid = old[..., 3] > 0.9
    seen = solid & shown & area & (lay(near, *place, left=left, top=top) > 0.5)
    if "mix" in opts:
        change = cv2.GaussianBlur(new[..., :3] - old[..., :3], (5, 5), 0.8)
        return np.where(area[..., None], img + change * share_left(old[..., :3], frame, seen & differs), img)
    if "glass" in opts:  # take the red off what is behind it, then lay the English on
        share, open_ = float(opts["glass"]), np.ones((H, W), bool) if free is None else ~free
        red = np.array([float(v) for v in opts["tone"].split(",")], np.float32)
        was, now = (cv2.GaussianBlur(p[..., 3:], (3, 3), 0.6)[..., None] * share for p in (old, new))
        behind = np.clip((img - was * red) / (1 - was), 0, 255)
        return np.where((area & open_)[..., None], behind * (1 - now) + now * red, img)
    matrix, offset = np.eye(3, dtype=np.float32), np.zeros(3, np.float32)
    if "tone" in opts:  # black (or the darkest ink) becomes this, white stays white
        dark = np.array([float(v) for v in opts["tone"].split(",")], np.float32)
        low = float(jp[..., :3][jp[..., 3] > 0].mean(-1).min())
        matrix = np.tile((255 - dark) / (255 - low) / 3, (3, 1))
        offset = dark - low * (255 - dark) / (255 - low)
    elif "own" not in opts and seen.sum() >= 25:
        matrix, offset = tones(old[..., :3], frame, seen)

    def toned(p):
        return np.clip(p[..., :3] @ matrix + offset * p[..., 3:], 0, 255)

    off = cv2.blur(np.abs(frame - toned(old)).mean(-1), (3, 3))
    hit = (off < float(opts.get("slack", 60))) | ~solid
    if "top" in opts:
        hit[:] = True
    elif solid.any():
        hit = cv2.morphologyEx(hit.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        hit = cv2.morphologyEx(hit, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
    touched = differs
    if "whole" in opts:
        touched, hit = differs | (new[..., 3] > 0.3), np.ones((H, W), bool)
    if free is not None:
        hit |= free
        touched = touched | (free & (new[..., 3] > 0.5))  # known art instead of a smear
    touched = touched & hit & area
    ground = img
    ink_was = touched & (old[..., 3] > 0.05)
    if (ink_was & (new[..., 3] < 0.97)).any():  # open in English: paint the ground behind the original's ink
        ground = fill_in(img, ink_was, 2)
    soft = cv2.GaussianBlur(toned(new), (3, 3), 0.5)
    alpha = cv2.GaussianBlur(new[..., 3], (3, 3), 0.5)[..., None]
    out = ground * (1 - alpha) + soft
    share = cv2.GaussianBlur(touched.astype(np.float32), (3, 3), 0.6)[..., None] * area[..., None]
    return img * (1 - share) + out * share


# ---- lettering without a sprite ------------------------------------------------------------------------------------

def number(value, default):
    return default if value is True else float(value)


def lettering(text, w, h, opts, line=0):
    """English drawn in a w x h box: RGBA, colours multiplied by alpha"""
    ring = "ring" in opts
    style = dict(font=opts.get("font", gfx.NARROW), rings=[(float(opts.get("edge", 1)), 2)] if ring else [], fill=1)
    palette = [(255, 0, 255), *(tuple(int(v) for v in opts.get(k, "0,0,0").split(",")) for k in ("fill", "ring"))]
    s = 4  # drawn larger and averaged down: the movie's pictures are soft
    if "pixel" in opts:
        style["pixel"], s = True, 1
    size = float(opts.get("size", h)) * s
    style["rings"] = [(r * s, i) for r, i in style["rings"]]
    art, notes = gfx.draw_text(text, style, palette, w * s, h * s, size=size, align=opts.get("align", "c"),
                               rot=int(opts.get("rot", 0)), lead=float(opts["lead"]) * s if "lead" in opts else None,
                               angle=float(opts.get("angle", 0)), xmin=0.45)
    if notes:
        raise ValueError(f"footage.tsv:{line}: {text!r} {notes}")
    solid = (art > 0).astype(np.float32)[..., None]
    return np.dstack([np.array(palette, np.float32)[art] * solid, solid]).reshape(h, s, w, s, 4).mean((1, 3))


def ink(img, row, n, front=None):
    opts = row["opts"]
    x, y, w, h = (round(v) for v in scrolled(row, n))
    a, b, c, d = max(0, y), min(H, y + h), max(0, x), min(W, x + w)
    if a >= b or c >= d:
        return img
    box = np.zeros((H, W), bool)
    box[a:b, c:d] = True
    box &= clipped(row, n)
    ground = np.median(img[box], 0)
    lum = img.mean(-1) - ground.mean()
    if "dark" in opts:
        marks = lum < -number(opts["dark"], 25)
    elif "light" in opts:
        marks = lum > number(opts["light"], 25)
    else:
        marks = np.abs(img - ground).max(-1) > number(opts.get("any", True), 40)
    keep = ~box if front is None else ~box | front
    out = np.where((box & ~keep)[..., None], ground, img) if "flat" in opts else \
        fill_in(img, marks & ~keep, int(opts.get("grow", 1)))
    if row["en"] != "-":
        full = np.zeros((H, W, 4), np.float32)
        full[a:b, c:d] = lettering(row["en"], w, h, opts, row["line"])[a - y:b - y, c - x:d - x]
        full[keep] = 0
        out = out * (1 - full[..., 3:]) + full[..., :3]
    return out


def apply(n, img, frame, free=None, front=None):
    """Frame n with every row of the table drawn into it"""
    for row in rows():
        if n in row["frames"]:
            img = ink(img, row, n, front) if row["art"] == "ink" else swap(img, frame, row, n, free, front)
    return img


def check():
    problems = []
    for row in rows():
        if not row["en"].strip() or not row["en"].isascii():
            problems.append(f"footage.tsv:{row['line']}: no English")
        if row["art"] != "ink":
            jp, en, *_ = pair(row["art"])
            if np.array_equal(jp, en):
                problems.append(f"footage.tsv:{row['line']}: {row['art']} is the same in English")
    return problems


def main(argv):
    if argv[:1] != ["fit"]:
        sys.exit(__doc__)
    import movie
    want = spread(argv[1]) if len(argv) > 1 else frames()
    for row in rows():
        if row["art"] == "ink":
            continue
        for n in row["frames"]:
            if n in want:
                bad, place = placed(row, n, movie.original(n))
                print(row["line"], n, row["art"], f"{bad:.2f}", ",".join(f"{v:.2f}" for v in place))


if __name__ == "__main__":
    main(sys.argv[1:])
