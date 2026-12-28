"""English captions in the opening movie, and English art in the play scenes it shows (footage.py; docs/re/movies.md).

    python -X utf8 tools/movie.py build              work/disc/tree/OPENING.STR + gfx/movie.tsv -> work/movie/OPENING.STR
    python -X utf8 tools/movie.py sheet OUT.png N..  original | English frames (numbers from 1; A-B/STEP for a range)
    python -X utf8 tools/movie.py check              every caption row has English and the built movie is current

Only the 16 x 16 blocks a caption touches are encoded again, each in the quality of its own frame. The lettering
follows the original's moves; the picture under a caption comes from a frame without it, or is filled in from around it.
"""
import hashlib
import json
import os
import re
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import footage
import gfx
import markers
import mdec
from footage import fill_in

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


def grown(mask, by):
    return cv2.dilate(mask.astype(np.uint8), np.ones((2 * by + 1,) * 2, np.uint8)) > 0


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
    out[236] = footage.apply(236, out[236], original(236))
    return out


def shot_stairs(en):
    """Two lines over the climbing race; the first slides in, the second is typed."""
    ramp = [[(20, 8, 0), (90, 40, 0), (230, 130, 20), (60, 25, 0), (10, 5, 0)]]
    rings = [(4.5, BLACK), (3.5, (255, 235, 0)), (1, (120, 90, 0))]
    first = layer([en["stairs", 1]], 49, ramp, rings, width=316)  # as tall as the Japanese: no smear is left bare
    words = en["stairs", 2].split(" ")
    out = {}
    still = {1: (160, 82), 2: (160, 154)}
    left = {237: 294, 238: 264, 239: 220, 240: 164, 241: 90, 242: 28}  # where the first line starts while it slides in
    for n in range(237, 266):
        img = original(n)
        band = np.zeros((H, W), bool)
        band[48:102, max(0, left.get(n, 0) - 6):] = True
        if n >= 245:
            band[120:182] = True
        dark = (img.max(-1) < 150) | ((img[..., 0] > 90) & (img[..., 2] < 60) & (img[..., 1] < 0.72 * img[..., 0]))
        img = footage.apply(n, fill_in(img, dark & band, 5), img, grown(dark & band, 5))
        dx = max(0, left.get(n, 0) - 4)
        img = put(img, first, still[1][0] + dx, still[1][1])
        shown = 0 if n < 245 else 1 if n < 250 else 2 if n < 255 else 3
        if shown:
            whole = layer([" ".join(words)], 49, ramp, rings, width=316)
            # the typed part is squeezed like the whole line, so that no word moves when the next one appears
            squeeze = layer([" ".join(words)], 49, ramp, rings, width=600).shape[1]
            part = layer([" ".join(words[:shown])], 49, ramp, rings, width=600, align="l", room=squeeze)
            part = cv2.resize(part, (whole.shape[1], part.shape[0]), interpolation=cv2.INTER_AREA)
            img = put(img, part if shown < len(words) else whole, *still[2])
        out[n] = img
    return out


GROUPS = {
    # caption: header box, slogan box, frames with the slogan and the header at rest and uncovered (they give the
    # letters' shape), first and last frame, first frame of the slogan, header colours, slogan colours
    "mash": dict(head=(10, 24, 172, 52), text=(130, 68, 320, 162), rest=range(293, 310), shape=range(279, 285), span=(266, 309), slogan=278,
                 ramp=[(255, 240, 90), (240, 130, 20), (215, 20, 10)], fills=[(20, 20, 20), (225, 20, 20), (140, 30, 150)]),
    "pick": dict(head=(20, 16, 184, 48), text=(124, 74, 320, 164), rest=range(336, 351), shape=range(323, 330), span=(315, 350), slogan=324,
                 ramp=[(225, 255, 150), (110, 205, 60), (20, 130, 20)],
                 fills=[(20, 20, 20), (30, 150, 30), [(110, 120, 125), (140, 45, 160)]]),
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
    title = layer([en[name, 0]], 29, [g["ramp"]], [(2.5, BLACK), (1.4, WHITE)], width=g["head"][2] - g["head"][0] + 60, align="l")
    slogan = layer([en[name, n] for n in (1, 2, 3)], 27, g["fills"], [(3.4, WHITE)], font=LILITA, width=x1 - x0,
                   lead=1.12, align="l")
    at_text = (x0 + slogan.shape[1] / 2 + 4, (y0 + y1) / 2 + 1)
    at_head = (g["head"][0] + title.shape[1] / 2, (g["head"][1] + g["head"][3]) / 2)
    side = [(dx, 0) for dx in range(-330, 331)]
    rise = {315: 176, 316: 157, 317: 135, 318: 104, 319: 80, 320: 51, 321: 25, 322: 0}  # "pick" comes up from below
    known = {324: -296}  # too little of the slogan is in the frame to find it
    out = {}
    # what stands still over the moving scenes: the line under the title, and the figure once it has landed
    letters = grown(text | head, 3)
    line, figure = (np.std(np.stack([original(n) for n in frames]), 0).max(-1) < 22 for frames in (range(g["shape"][0], g["rest"][0] + 8), g["rest"]))
    line, figure = (cv2.morphologyEx((m & ~letters).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) for m in (line, figure))
    figure = np.where(grown(head, 3), cv2.morphologyEx(figure, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8)),
                      cv2.morphologyEx(figure, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)))
    for n in range(g["span"][0], g["span"][1] + 1):
        frame = img = original(n)
        found, still = [], n >= g["shape"][0]
        miss, move = (0, (0, 0)) if still else track(
            frame, title_picture, head,
            side if name != "pick" else [(dx, rise[n] + dy) for dx in range(-3, 4) for dy in range(-9, 10)] if n in rise else [])
        if move is not None and (miss < 75 or n in rise):
            found.append((head, title, at_head, move))
        if n >= g["slogan"]:
            miss, move = (0, (known.get(n, 0), 0)) if n in known or n >= g["rest"][0] else track(frame, picture, text, side)
            if move is not None and miss < 75:
                found.append((text, slogan, at_text, move))
        hide = np.zeros((H, W), bool)
        if still and n > g["shape"][-1]:  # the figure stands in front of the title: keep what covers its letters
            gone = head & (np.abs(frame - title_picture).mean(-1) > 45)
            gone = cv2.morphologyEx(gone.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            if gone.sum() > 40:
                hide = cv2.morphologyEx(gone, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
                hide = cv2.dilate(hide, np.ones((3, 3), np.uint8)) > 0
        free = np.zeros((H, W), bool)
        for mask, _, _, (dx, dy) in found:
            img = fill_in(img, shifted(mask, dx, dy) & ~hide, 3)
            free |= grown(shifted(mask, dx, dy) & ~hide, 3)
        img = np.where(hide[..., None], frame, img)
        front = hide | (line > 0) if still else hide
        if n >= g["rest"][0]:
            front = front | (figure > 0)
        img = footage.apply(n, img, frame, free & ~front, front)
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
    scene = QuizScene()
    out = {}
    for n in range(406, 452):
        size = {406: 2.3, 407: 1.75, 408: 1.35, 409: 1.12}.get(n, 1)
        img = scene.frame(n)
        img = put(img, turned(title, 0, size) if size != 1 else title, 160, 27 + (size - 1) * 24)
        away = max(0, 416 - n) * 80
        if n >= 412:
            for art, y, way in lines.values():
                img = put(img, art, 160 + way * away, y)
        out[n] = img
    for n in (449, 450, 451):
        out[n] = scene.dissolve(n, out[n])
    return out


QUIZ = 12  # the question shown in the movie
ANSWERS = (2, 0, 1)  # the order of its answers there: red, green, blue (0 is the right one)
SHOUT_Y = {438: 40, 439: 56, 440: 92, 441: 110, 442: 98, 443: 73, 444: 62, 445: 76, 446: 96, 447: 100, 448: 87, 449: 73, 450: 73, 451: 82}


class QuizScene:
    """The recorded quiz scene, put together again from its layers: the picture without lettering, the question and
    answers in the game's own font, the "That's all!" dropping in, and the three figures in front."""

    def __init__(self):
        self.clean = original(411)
        gold = (self.clean[..., 0] > 150) & (self.clean[..., 1] > 90) & (self.clean[..., 2] < 0.55 * self.clean[..., 0])
        gold[44:] = False
        self.clean = fill_in(self.clean, gold, 4)
        self.boxes = np.zeros((H, W), bool)
        self.boxes[33:91, 113:288] = True
        self.boxes[114:200, 70:140] = True
        self.glyphs = self.lettering(self.clean) & self.boxes
        self.plate = fill_in(self.clean, self.glyphs, 1)
        words = [e["en"] for e in json.loads((ROOT / "script/quiz.json").read_text(encoding="utf-8"))["entries"] if e.get("question") == QUIZ]
        self.question, answers = words[:3], words[3:6]
        self.answers = [answers[i] for i in ANSWERS]
        self.font = markers.font()
        # the captions at rest, before the figures appear
        self.caption = grown(np.abs(original(418) - self.clean).max(-1) > 20, 2)
        self.caption[118:] = False
        self.front = {n: self.figures(n) for n in range(419, 438)}
        # the green of the letters in the footage, where nothing covers them
        self.tint = np.eye(3, dtype=np.float32), np.zeros(3, np.float32)
        art = self.shout(441, False)
        seen = (art[..., 3] > 0.97) & ~grown(self.front[437], 2) & ~self.caption
        seen[:118] = False
        self.tint = footage.tones(art[..., :3], original(441), seen)

    @staticmethod
    def lettering(img):
        """Small bright letters"""
        lum = img.mean(-1)
        return lum - cv2.medianBlur(np.clip(lum, 0, 255).astype(np.uint8), 21) > 22

    def words(self, typed=99):
        """How much of every pixel the English question and answers cover. typed: letters of the third line."""
        big = np.zeros((H, W), np.float32)
        lines = [(116, y, text) for y, text in zip((23.5, 46.0, 68.5), (*self.question[:2], self.question[2][:typed]))]
        for x, y, text in lines + [(72, y, text) for y, text in zip((117.5, 147.5, 177.5), self.answers)]:
            bits = np.zeros((16, 8 * len(text)), np.float32)
            for i, c in enumerate(text):
                rows_ = np.frombuffer(self.font[(ord(c) - 32) * 8:][:8], np.uint8)
                bits[:, 8 * i:8 * i + 8] = np.repeat(np.unpackbits(rows_[:, None], axis=1), 2, 0)
            m = np.float32([[0.9375, 0, x], [0, 0.94, y]])
            big = np.maximum(big, cv2.warpAffine(bits, m, (W, H), flags=cv2.INTER_LINEAR))
        return big[..., None]

    def text(self, n):
        typed = {406: 3, 407: 3, 408: 3, 409: 3, 410: 4, 411: 4, 412: 5, 413: 5}.get(n, 8) / 8
        return self.words(round(len(self.question[2]) * typed))

    def shout(self, n, english):
        """The green letters that drop in, as one picture"""
        out = np.zeros((H, W, 4), np.float32)
        for art, x in (("002z:21", 31.9), ("002z:22", 161.2)):
            jp, en, left, top, _ = footage.pair(art)
            part = footage.lay(en if english else jp, x, SHOUT_Y[n], 0.927, 0.94, left=left, top=top)
            out = out * (1 - part[..., 3:]) + part
        out[..., :3] = np.clip(out[..., :3] @ self.tint[0] + self.tint[1] * out[..., 3:], 0, 255)
        return out

    def figures(self, n):
        """Mask of what stands in front of the scene in frame n"""
        changed = (np.abs(original(n) - self.clean).max(-1) > (20 if n > 421 else 12)) & ~self.caption
        changed[:92] = False
        changed = cv2.morphologyEx(changed.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        whole = cv2.morphologyEx(changed, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        tall = cv2.morphologyEx(changed, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))  # up behind the caption
        return np.where(self.caption, tall, whole) > 0

    def behind(self, n, english):
        """What stands behind the figures, lettering in either language"""
        words = self.text(n)
        scene = self.plate * (1 - words) + 232 * words if english else self.clean
        if n >= 438:
            art = self.shout(n, english)
            art[:33], art[206:] = 0, 0
            scene = scene * (1 - art[..., 3:]) + art[..., :3]
        return scene

    def frame(self, n):
        """Frame n without its captions, in English"""
        scene = self.behind(n, True)
        if n < 419:
            if n > 411:
                return scene
            img = original(n).copy()  # the title is still large: keep what lies clear of it
            limit = {406: 104, 407: 84, 408: 68, 409: 58}.get(n, 50)
            img[:limit] = scene[:limit]
            return np.where(self.boxes[..., None], scene, img)
        front = self.front[min(n, 437)]
        img = fill_in(original(min(n, 448)), self.caption & front, 1)
        if n < 424:  # the figures fade in: the Japanese shows through them
            seen = front & grown(self.glyphs, 1)
            bare = fill_in(img, seen, 1)
            for x0, x1 in ((0, 107), (107, 213)):
                part = seen.copy()
                part[:, :x0], part[:, x1:] = False, False
                glyph = (self.clean - self.plate)[part]
                share = float(((img - bare)[part] * glyph).sum() / max((glyph ** 2).sum(), 1)) if part.sum() > 40 else 0
                if share > 0.04 or n < 421:  # 419 and 420 are bare shadows
                    img[:, x0:x1] = (bare + share * (scene - self.plate))[:, x0:x1]
        soft = cv2.GaussianBlur(front.astype(np.float32), (3, 3), 0.6)[..., None]
        return scene * (1 - soft) + img * soft

    def dissolve(self, n, english):
        """Frames 449-451: the shot, the bare quiz scene and the next shot over one another. english: the shot redrawn."""
        words = self.words()
        old, new = self.behind(n, False), self.behind(n, True)
        soft = cv2.GaussianBlur(self.front[437].astype(np.float32), (3, 3), 0.6)[..., None]
        shot = old * (1 - soft) + original(448) * soft  # the same shot as the original had it
        top = np.zeros((H, W), bool)
        top[:50] = True
        shot = np.where((self.caption | top)[..., None], original(448), shot)
        img = original(n)
        rows_ = slice(50, 204)
        x = np.stack([shot[rows_].ravel(), old[rows_].ravel(), original(452)[rows_].ravel(), np.ones(old[rows_].size)], 1)
        a, b, _, _ = np.linalg.lstsq(x, img[rows_].ravel(), rcond=None)[0]
        out = np.clip(img + a * (english - shot) + b * (new - old), 0, 255)
        # the first line of the question, hidden until now
        top = np.zeros((H, W), bool)
        top[20:42, 113:288] = True
        left = self.lettering(out) & top & (words[..., 0] < 0.2)
        return fill_in(out, left, 1) if left.any() else out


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
CAPTIONED = [(236, 264), *(g["span"] for g in GROUPS.values()), (406, 451)]  # shots that call footage.apply themselves


def plain():
    """The frames of recorded play without a caption, in chunks that take about as long as a captioned shot."""
    left = [n for n in footage.frames() if not any(a <= n <= b for a, b in CAPTIONED)]
    return [left[i::12] for i in range(12)]


def draw(job):
    """[(frame number, new frame bytes)] of one shot, or of a list of frames"""
    en = rows()
    if isinstance(job, list):
        made = {n: footage.apply(n, original(n), original(n)) for n in job}
    else:
        made = shot_group(en, job) if job in GROUPS else dict(SHOTS)[job](en)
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
    for p in [Path(__file__), Path(footage.__file__), ROOT / "tools/mdec.py", ROOT / "gfx/movie.tsv", footage.TABLE, ROOT / "fonts" / TITAN,
              ROOT / "fonts" / LILITA, ROOT / "script/quiz.json", ROOT / "fonts/quiz.txt", SOURCE, gfx.arc.ARC]:
        h.update(p.read_bytes())
    h.update(gfx.stamp().encode())  # the English sprites in the recorded play scenes
    return h.hexdigest()


def mark(data):
    """What the cache records: the inputs' stamp and the digest of the movie made from them."""
    return f"{stamp()} {hashlib.sha1(data).hexdigest()}"


def current():
    """Is the cached movie the one these inputs made? A stamp and a length alone would pass the original movie."""
    saved = OUT.with_suffix(".stamp")
    return OUT.exists() and saved.exists() and saved.read_text() == mark(OUT.read_bytes())


def build():
    """Write the English movie (kept while nothing it depends on changes). Returns its path."""
    if current():
        return OUT
    data, shots = movie()
    new = bytearray(data)
    count = 0
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        for made in pool.map(draw, [*GROUPS, *(name for name, _ in SHOTS), *plain()]):
            for n, frame in made:
                mdec.put(new, shots[n - 1], frame)
                count += 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(new)
    changed = sum(new[i:i + mdec.SECTOR] != data[i:i + mdec.SECTOR] for i in range(0, len(data), mdec.SECTOR))
    print(f"{count} frames redrawn, {changed} of {len(data) // mdec.SECTOR} sectors changed")
    OUT.with_suffix(".stamp").write_text(mark(new))
    return OUT


def check():
    problems = [f"gfx/movie.tsv {key}: no English" for key, en in rows().items() if not en.strip()] + footage.check()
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
