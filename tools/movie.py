"""English captions in the opening movie (docs/re/movies.md).

    python -X utf8 tools/movie.py build              work/disc/tree/OPENING.STR + gfx/movie.tsv -> work/movie/OPENING.STR
    python -X utf8 tools/movie.py sheet OUT.png N..  original | English frames (numbers from 1; A-B/STEP for a range)
    python -X utf8 tools/movie.py check              every caption row has English and the built movie is current

Only the 16 x 16 blocks a caption touches are encoded again, each in the quality of its own frame. The lettering
follows the original's moves; the picture under a caption comes from a frame without it, or is filled in from around it.
"""
import hashlib
import re
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import mdec

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "work/disc/tree/OPENING.STR"
OUT = ROOT / "work/movie/OPENING.STR"
W, H, SCALE = 320, 240, 4
TITAN, LILITA = "TitanOne-Regular.ttf", "LilitaOne-Regular.ttf"
WHITE, BLACK = (255, 255, 255), (12, 12, 12)


def rows():
    lines = (ROOT / "gfx/movie.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return {(shot, int(line)): en for shot, line, _, en in (row.split("\t") for row in lines)}


# ---- frames --------------------------------------------------------------------------------------------------------

@lru_cache(None)
def movie():
    data = SOURCE.read_bytes()
    return data, mdec.frames(data)


@lru_cache(64)
def original(n):
    """Frame n (from 1) as float RGB."""
    data, shots = movie()
    return mdec.to_rgb(*mdec.planes(*mdec.parse(mdec.frame(data, shots[n - 1]), W * H // 256 * 6), W, H)).astype(np.float32)


def fill_in(img, mask, grow=2):
    """Paint the masked pixels from their surroundings."""
    mask = cv2.dilate(mask.astype(np.uint8), np.ones((2 * grow + 1,) * 2, np.uint8))
    out = cv2.inpaint(np.clip(img, 0, 255).astype(np.uint8), mask, 4, cv2.INPAINT_TELEA).astype(np.float32)
    return np.where(mask[..., None] > 0, out, img)


def fade(frame, before, after):
    """How much of `before` is left in a cross-fade to `after`."""
    d = (before - after).reshape(-1)
    return float(np.clip(((frame - after).reshape(-1) @ d) / max(d @ d, 1), 0, 1))


def shifted(mask, dx, dy=0):
    return cv2.warpAffine(mask.astype(np.uint8), np.float32([[1, 0, dx], [0, 1, dy]]), (W, H)) > 0


# ---- lettering -----------------------------------------------------------------------------------------------------

def layer(lines, size, fills, rings, font=TITAN, lead=1.1, angle=0, width=300, align="c", room=None):
    """RGBA picture (premultiplied, float 0..1 alpha) of some lines; each at most `width` wide.
    fills: a colour per line, or a list of colours for a top-to-bottom ramp. rings: (radius, colour), widest first."""
    s = SCALE
    pad = max([r for r, _ in rings] or [0]) + 2
    f = ImageFont.truetype(str(ROOT / "fonts" / font), round(size * s))
    top, bottom = f.getbbox("HE")[1], f.getbbox("HE")[3]
    step = (bottom - top) * lead + pad * s
    masks = []
    for line in lines:
        length = round(f.getlength(line)) + 8
        im = Image.new("L", (length, round(size * s * 1.5)), 0)
        ImageDraw.Draw(im).text((4, 0), line, font=f, fill=255)
        a = np.asarray(im)
        most = round((width - 2 * pad) * s)
        masks.append(cv2.resize(a, (most, a.shape[0]), interpolation=cv2.INTER_AREA) if length > most else a)
    w = (room or max(m.shape[1] for m in masks) / s + 2 * pad)
    w = int(np.ceil(w)) * s
    h = int(np.ceil((step * (len(lines) - 1) + (bottom - top) * 1.35) / s + 2 * pad)) * s
    colour, ink = np.zeros((h, w, 3), np.float32), np.zeros((h, w), bool)
    for n, m in enumerate(masks):
        y = round(pad * s + n * step) - top
        x = {"c": (w - m.shape[1]) // 2, "l": round(pad * s)}[align]
        a, b = max(0, y), min(h, y + m.shape[0])
        solid = np.zeros((h, w), bool)
        solid[a:b, x:x + m.shape[1]] = m[a - y:b - y] > 127
        fill = fills[n % len(fills)]
        if isinstance(fill, list):
            t = np.clip((np.arange(h) - y - top) / (bottom - top), 0, 1) * (len(fill) - 1)
            at = np.floor(t).astype(int)
            c = np.array(fill, np.float32)
            ramp = c[at] + (c[np.minimum(at + 1, len(fill) - 1)] - c[at]) * (t - at)[:, None]
            colour[solid] = np.broadcast_to(ramp[:, None], colour.shape)[solid]
        else:
            colour[solid] = fill
        ink |= solid
    alpha = ink.astype(np.float32)
    dist = cv2.distanceTransform((~ink).astype(np.uint8), cv2.DIST_L2, 5)
    for r, c in rings:
        colour[(dist <= r * s) & ~ink] = c
        alpha[dist <= r * s] = 1
    out = np.dstack([colour * alpha[..., None], alpha])
    out = cv2.resize(out, (w // s, h // s), interpolation=cv2.INTER_AREA)
    if angle:
        out = turned(out, angle, 1, grow=True)
    return out


def turned(art, angle, scale, grow=False):
    h, w = art.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, scale)
    c, s = abs(m[0, 0]), abs(m[0, 1])
    nw, nh = int(np.ceil(h * s + w * c)), int(np.ceil(h * c + w * s))
    m[:, 2] += (nw - w) / 2, (nh - h) / 2
    return cv2.warpAffine(art, m, (nw, nh), flags=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)


def put(img, art, cx, cy, hide=None):
    """Lay a picture over the frame, centred on (cx, cy). hide: pixels that stay in front of it."""
    h, w = art.shape[:2]
    x0, y0 = round(cx - w / 2), round(cy - h / 2)
    out = img.copy()
    a, b, c, d = max(0, y0), min(H, y0 + h), max(0, x0), min(W, x0 + w)
    if a >= b or c >= d:
        return out
    part = art[a - y0:b - y0, c - x0:d - x0]
    alpha = part[..., 3:].copy()
    rgb = part[..., :3].copy()
    if hide is not None:
        open_ = 1 - hide[a:b, c:d, None].astype(np.float32)
        alpha, rgb = alpha * open_, rgb * open_
    out[a:b, c:d] = out[a:b, c:d] * (1 - alpha) + rgb
    return out


# ---- shots ---------------------------------------------------------------------------------------------------------

SPIN = [(250, 2.6), (190, 2.2), (130, 1.8), (70, 1.4), (24, 1.12)]  # angle, size while a shout spins in


def shout(plate, art, first, still, last, cy=120):
    """Frames first..still-1 spin in, still..last hold."""
    out = {}
    for n in range(first, last + 1):
        angle, size = SPIN[max(0, n - still + len(SPIN))] if n < still else (0, 1)
        out[n] = put(plate, turned(art, angle, size) if n < still else art, 160, cy)
    return out


def crossfade(out, before, frames, after):
    """Frames where `before` (edited) dissolves into `after`: add the change in the share that is left."""
    change = out[before] - original(before)
    after = original(after) if isinstance(after, int) else after
    for n in frames:
        out[n] = original(n) + fade(original(n), original(before), after) * change


def uncovered(frames, letter, spare=None):
    """A face without its caption: every pixel from the frames where no letter is near it, the median of those.
    letter(rgb) marks the letters; frames: {number: size of the letters}. Never seen: from `spare`, or filled in."""
    seen = []
    for n, size in frames.items():
        img = original(n)
        reach = 2 * round(7 * size) + 1
        near = cv2.morphologyEx(letter(img).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        near = cv2.dilate(near, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (reach, reach)))
        seen.append(np.where(near[..., None] > 0, np.nan, img))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        plate = np.nanmedian(np.stack(seen), 0)
    hidden = np.isnan(plate[..., 0])
    if spare is None:
        return fill_in(np.nan_to_num(plate), hidden, 1)
    for c in range(3):  # `spare` comes from a dissolve: match its tones first
        a, b = np.polyfit(spare[..., c][~hidden], plate[..., c][~hidden], 1)
        plate[..., c][hidden] = np.clip(a * spare[..., c][hidden] + b, 0, 255)
    return plate.astype(np.float32)


SPINNING = [2.6, 2.2, 1.8, 1.4, 1.12]


def shot_faces(en):
    red = layer([en["chief", 1], en["chief", 2]], 52, [(250, 0, 0)], [(5, BLACK), (4, WHITE)], angle=5, width=318, lead=1.25)
    green = layer([en["head", 1], en["head", 2]], 52, [(48, 152, 24)], [(5, BLACK), (4, WHITE)], angle=-5, width=318, lead=1.25)
    blue = layer([en["fight", 1]], 64, [(0, 20, 250)], [(5, BLACK), (4, WHITE)], width=318)
    out = shout(original(184), red, 185, 190, 198)
    crossfade(out, 198, (199, 200), 201)
    second = uncovered(dict(zip(range(202, 218), SPINNING + [1] * 11)),
                       lambda f: (f[..., 1] > 118) & (f[..., 1] < 184) & (f[..., 2] < 62) & (f[..., 0] < 92), original(201))
    out.update(shout(second, green, 202, 207, 217))
    plate = uncovered(dict(zip(range(222, 236), SPINNING + [1] * 9)),
                      lambda f: (f[..., 2] > 215) & (f[..., 1] < 52) & (f[..., 0] < 60))
    third = shout(plate, blue, 221, 227, 235)
    crossfade(out, 217, (218, 219, 220), plate)
    out.update(third)
    # 220 already shows a trace of the third face only; 236 dissolves into the stairs
    crossfade(out, 235, (236,), 237)
    return out


def shot_stairs(en):
    """Two lines over the climbing race; the first slides in, the second is typed."""
    ramp = [[(20, 8, 0), (90, 40, 0), (230, 130, 20), (60, 25, 0), (10, 5, 0)]]
    rings = [(4.5, BLACK), (3.5, (255, 235, 0)), (1, (120, 90, 0))]
    first = layer([en["stairs", 1]], 33, ramp, rings, width=312)
    words = en["stairs", 2].split(" ")
    out = {}
    still = {1: (160, 75), 2: (160, 149)}
    left = {237: 294, 238: 264, 239: 220, 240: 164, 241: 90, 242: 28}  # where the first line starts while it slides in
    for n in range(237, 266):
        img = original(n)
        band = np.zeros((H, W), bool)
        band[48:102, max(0, left.get(n, 0) - 6):] = True
        if n >= 245:
            band[120:182] = True
        dark = (img.max(-1) < 150) | ((img[..., 0] > 90) & (img[..., 2] < 60) & (img[..., 1] < 0.72 * img[..., 0]))
        img = fill_in(img, dark & band, 5)
        dx = max(0, left.get(n, 0) - 4)
        img = put(img, first, still[1][0] + dx, still[1][1])
        shown = 0 if n < 245 else 1 if n < 250 else 2 if n < 255 else 3
        if shown:
            whole = layer([" ".join(words)], 33, ramp, rings, width=312)
            part = layer([" ".join(words[:shown])], 33, ramp, rings, width=312, align="l", room=whole.shape[1])
            img = put(img, part if shown < len(words) else whole, *still[2])
        out[n] = img
    return out


GROUPS = {
    # caption: header box, slogan box, frames with the slogan and the header at rest and uncovered (they give the
    # letters' shape), first and last frame, first frame of the slogan, header colours, slogan colours
    "mash": dict(head=(10, 24, 172, 52), text=(130, 68, 320, 162), rest=range(293, 310), shape=range(279, 285), span=(266, 309), slogan=278,
                 ramp=[(255, 240, 90), (240, 130, 20), (215, 20, 10)], fills=[(20, 20, 20), (225, 20, 20), (140, 30, 150)]),
    "pick": dict(head=(20, 16, 184, 48), text=(124, 74, 320, 164), rest=range(336, 351), shape=range(323, 330), span=(315, 350), slogan=324,
                 ramp=[(225, 255, 150), (110, 205, 60), (20, 130, 20)], fills=[(20, 20, 20), (30, 150, 30), (110, 120, 125)]),
    "timing": dict(head=(12, 14, 268, 44), text=(110, 72, 320, 152), rest=range(384, 399), shape=range(367, 378), span=(356, 399), slogan=368,
                   ramp=[(235, 255, 255), (110, 215, 240), (20, 150, 215)], fills=[(20, 20, 20), (30, 80, 200), (120, 40, 160)]),
}


def still_letters(frames, box, limit=16):
    """Mask of the pixels that stay the same while the picture behind them moves."""
    stack = np.stack([original(n) for n in frames])
    calm = stack.std(0).max(-1) < limit
    calm = cv2.morphologyEx(calm.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
    x0, y0, x1, y1 = box
    out = np.zeros((H, W), bool)
    out[y0:y1, x0:x1] = calm[y0:y1, x0:x1]
    return out, np.median(stack, 0)


def track(img, template, mask, moves):
    """The move (dx, dy) that fits the lettering best, or None when it isn't in the frame. Also the misfit."""
    ys, xs = np.nonzero(mask)
    best = (1e9, None)
    for dx, dy in moves:
        x, y = xs + dx, ys + dy
        ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
        if ok.mean() < 0.06:
            continue
        miss = np.abs(img[y[ok], x[ok]] - template[ys[ok], xs[ok]]).mean() + 14 * (1 - ok.mean())
        best = min(best, (miss, (dx, dy)))
    return best


def shot_group(en, name):
    g = GROUPS[name]
    text, picture = still_letters(g["rest"], g["text"], 26)
    head, title_picture = still_letters(g["shape"], g["head"], 20)
    x0, y0, x1, y1 = g["text"]
    title = layer([en[name, 0]], 24, [g["ramp"]], [(2.5, BLACK), (1.4, WHITE)], width=g["head"][2] - g["head"][0] + 60, align="l")
    slogan = layer([en[name, n] for n in (1, 2, 3)], 23, g["fills"], [(3.4, WHITE)], font=LILITA, width=x1 - x0,
                   lead=1.12, align="l")
    at_text = (x0 + slogan.shape[1] / 2 + 4, (y0 + y1) / 2 + 1)
    at_head = (g["head"][0] + title.shape[1] / 2, (g["head"][1] + g["head"][3]) / 2)
    side = [(dx, 0) for dx in range(-330, 331)]
    rise = {315: 176, 316: 157, 317: 135, 318: 104, 319: 80, 320: 51, 321: 25}  # "pick" comes up from below
    out = {}
    for n in range(g["span"][0], g["span"][1] + 1):
        frame = img = original(n)
        found, still = [], n >= g["shape"][0]
        miss, move = (0, (0, 0)) if still else track(
            frame, title_picture, head,
            side if name != "pick" else [(dx, rise[n] + dy) for dx in range(-3, 4) for dy in range(-9, 10)] if n in rise else [])
        if move is not None and (miss < 75 or n in rise):
            found.append((head, title, at_head, move))
        if n >= g["slogan"]:
            miss, move = (0, (0, 0)) if n >= g["rest"][0] else track(frame, picture, text, side)
            if move is not None and miss < 75:
                found.append((text, slogan, at_text, move))
        hide = np.zeros((H, W), bool)
        if still and n > g["shape"][-1]:  # the figure stands in front of the title: keep what covers its letters
            gone = head & (np.abs(frame - title_picture).mean(-1) > 45)
            gone = cv2.morphologyEx(gone.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            if gone.sum() > 40:
                hide = cv2.morphologyEx(gone, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
                hide = cv2.dilate(hide, np.ones((3, 3), np.uint8)) > 0
        for mask, _, _, (dx, dy) in found:
            img = fill_in(img, shifted(mask, dx, dy) & ~hide, 3)
        img = np.where(hide[..., None], frame, img)
        for mask, art, (cx, cy), (dx, dy) in found:
            img = put(img, art, cx + dx, cy + dy, hide if mask is head else None)
        out[n] = img
    return out


def shot_quiz(en):
    title = layer([en["quiz", 0]], 30, [[(255, 245, 120), (250, 190, 30), (190, 110, 0)]], [(2.6, BLACK), (1.2, (110, 60, 0))],
                  width=280)
    rings = [(4, BLACK), (3, (255, 250, 215))]
    one = layer([en["quiz", 1]], 27, [(25, 25, 20)], rings, font=LILITA, width=316)
    two = layer([en["quiz", 2]], 27, [(25, 25, 20)], rings, font=LILITA, width=316)
    lines = {1: (one, 66, -1), 2: (two, 99, 1)}
    clean = original(411)
    out = {}
    for n in range(406, 449):
        img = original(n)
        gold = (img[..., 0] > 150) & (img[..., 1] > 90) & (img[..., 2] < 0.55 * img[..., 0])
        size = {406: 2.3, 407: 1.75, 408: 1.35, 409: 1.12}.get(n, 1)
        limit = {406: 100, 407: 78, 408: 62, 409: 52}.get(n, 44)
        gold[limit:] = False
        if n < 406 + 4:  # the big title covers the screen: take the picture from the clean frame
            img = np.where(cv2.dilate(gold.astype(np.uint8), np.ones((19, 19), np.uint8))[..., None] > 0, clean, img)
            under = clean
            gold = (under[..., 0] > 150) & (under[..., 1] > 90) & (under[..., 2] < 0.55 * under[..., 0])
            gold[44:] = False
        img = fill_in(img, gold, 4)
        if n >= 412:
            changed = np.abs(original(n) - clean).max(-1) > 24
            band = np.zeros((H, W), bool)
            band[50:117] = True
            changed = cv2.morphologyEx((changed & band).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
            changed = cv2.dilate(changed, np.ones((5, 5), np.uint8)) > 0
            img = np.where(changed[..., None], clean, img)
        img = put(img, turned(title, 0, size) if size != 1 else title, 160, 27 + (size - 1) * 24)
        away = max(0, 416 - n) * 80
        if n >= 412:
            for art, y, way in lines.values():
                img = put(img, art, 160 + way * away, y)
        out[n] = img
    crossfade(out, 448, (449, 450, 451), 452)
    return out


def shot_count(en):
    frame = original(491)
    top, end = [layer([en["count", n]], 46, [[(255, 255, 255), (235, 245, 250), (150, 200, 215)]],
                      [(4, BLACK), (1.5, (120, 160, 175))], width=310, angle=4) for n in (1, 2)]
    pale = (frame.min(-1) > 125) | (frame.max(-1) < 70)
    pale[78:148, 60:235] = False  # the number stays
    pale = cv2.morphologyEx(pale.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)) > 0
    pale[78:148, 60:235] = False
    done = put(put(fill_in(frame, pale, 4), top, 160, 42), end, 160, 192)
    out = {}
    for n in range(488, 493):
        shown = np.abs(original(n) - frame).mean(-1) < 45  # 488 and 489 still show pieces of the face before it
        if n < 490:
            shown = cv2.morphologyEx(shown.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)) > 0
            shown[75 if n == 488 else 150:, 0 if n == 488 else 125:] = False
        else:
            shown[:] = True
        out[n] = np.where(shown[..., None], done, original(n))
    return out


SHOTS = [("faces", shot_faces), ("stairs", shot_stairs), ("quiz", shot_quiz), ("count", shot_count)]


def draw(job):
    """[(frame number, new frame bytes)] of one shot"""
    name = job
    en = rows()
    made = shot_group(en, name) if name in GROUPS else dict(SHOTS)[name](en)
    data, shots = movie()
    out = []
    for n, img in sorted(made.items()):
        old = original(n)
        img = np.clip(np.rint(img), 0, 255)
        mask = np.abs(img - old).max(-1) > 3
        if mask.any():
            sectors = shots[n - 1]
            out.append((n, mdec.replace(mdec.frame(data, sectors), img, mask, W, H, len(sectors) * mdec.CHUNK)))
    return out


def stamp():
    h = hashlib.sha1()
    for p in [Path(__file__), ROOT / "tools/mdec.py", ROOT / "gfx/movie.tsv", ROOT / "fonts" / TITAN, ROOT / "fonts" / LILITA]:
        h.update(p.read_bytes())
    return h.hexdigest()


def build():
    """Write the English movie (kept while nothing it depends on changes). Returns its path."""
    mark = OUT.with_suffix(".stamp")
    if OUT.exists() and mark.exists() and mark.read_text() == stamp():
        return OUT
    data, shots = movie()
    new = bytearray(data)
    count = 0
    with ProcessPoolExecutor(7) as pool:
        for made in pool.map(draw, [*GROUPS, *(name for name, _ in SHOTS)]):
            for n, frame in made:
                mdec.put(new, shots[n - 1], frame)
                count += 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(new)
    changed = sum(new[i:i + mdec.SECTOR] != data[i:i + mdec.SECTOR] for i in range(0, len(data), mdec.SECTOR))
    print(f"{count} frames redrawn, {changed} of {len(data) // mdec.SECTOR} sectors changed")
    mark.write_text(stamp())
    return OUT


def check():
    problems = [f"gfx/movie.tsv {key}: no English" for key, en in rows().items() if not en.strip()]
    if len(OUT.read_bytes() if build() else b"") != SOURCE.stat().st_size:
        problems.append("the movie changed its length")
    return problems


def numbers(args):
    for arg in args:
        m = re.fullmatch(r"(\d+)(?:-(\d+)(?:/(\d+))?)?", arg)
        yield from range(int(m[1]), int(m[2] or m[1]) + 1, int(m[3] or 1))


def sheet(path, args, cols=4):
    new = OUT.read_bytes()
    _, shots = movie()
    picked = list(numbers(args))
    out = Image.new("RGB", (cols * 484, -(-len(picked) // cols) * 182))
    for i, n in enumerate(picked):
        img = mdec.to_rgb(*mdec.planes(*mdec.parse(mdec.frame(new, shots[n - 1]), W * H // 256 * 6), W, H))
        x, y = i % cols * 484, i // cols * 182
        for k, a in enumerate((original(n).astype(np.uint8), img)):
            out.paste(Image.fromarray(a).resize((240, 180)), (x + k * 241, y))
        ImageDraw.Draw(out).text((x + 3, y + 3), str(n), fill=(255, 255, 0), stroke_width=1, stroke_fill=(0, 0, 0))
    out.save(path)


def main(argv):
    if argv == ["build"]:
        build()
    elif argv[:1] == ["sheet"] and len(argv) > 2:
        sheet(argv[1], argv[2:])
    elif argv == ["check"]:
        problems = check()
        print("\n".join(problems + [f"{len(problems)} problems"]))
        return bool(problems)
    else:
        sys.exit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
