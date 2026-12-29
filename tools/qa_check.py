"""Phase-8 check: exit 0 only when the disc in build/ was seen on screen, whole, and passed.

    python -X utf8 tools/qa_check.py

- smoke: a cold boot reaches the title;
- sprites: every redrawn sprite was on screen in a tour of this very disc (tools/gfxcover.py);
- places: labels rest on the screen where the original's rest (tools/gfxplace.py);
- quiz: every question was on screen, its pixels are the font's, its text is the script's; textcover.py finds no string
  that was never read (tools/quiztour.py check);
- centring: labels centred in the original are centred on the same spot, labels aligned left start where the original's
  start; the text inside bubbles, badges and keys is measured on screenshots with inkbox.py;
- verdicts: qa_gate.py, every contact sheet of this disc has a passing verdict.
The tours, sheets and verdicts come from tools/qa_round.py. The parts run at the same time (about a minute).
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import gfx
import gfxcover

ROOT = Path(__file__).resolve().parents[1]
TOLERANCE = 5  # px, across: the widest miss a word drawn to another width and tilt makes
TOLERANCE_EDGE = 8  # px, for labels aligned to one side: a kana starts up to 7 px inside its cell
INSIDE = {  # sprite: the box its text is centred in, inside the sprite
    "002z 36": (12, 18, 80, 16), "026z 69": (6, 3, 36, 13), "146z 23": (25, 11, 88, 42), "146z 24": (25, 11, 88, 42),
    "151z 17": (5, 4, 98, 24)}
CHECKS = {
    "smoke": ["tools/skillrun.py", "emu.py", "build/salaryman_en.cue", "--out", "work/qa/smoke", "--route",
              "tools/routes/boot.txt", "--smoke"],
    "sprites": ["tools/gfxcover.py", "en", "work/qa/raw"],
    "places": ["tools/gfxplace.py", "work/qa/raw", "work/qa/raw_jp"],
    "quiz": ["tools/quiztour.py", "check"],
    "verdicts": ["tools/skillrun.py", "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts"],
}


def span(sprite):
    columns = np.nonzero((sprite.pixels > 0).any(0))[0]
    return sprite.x + int(columns.min()), sprite.x + int(columns.max())


def off_centre():
    """Rows whose English does not stand where the original's text stands."""
    blocks, out, count = {}, [], 0
    for row in gfx.read_rows("text.tsv"):
        opts, ids = gfx.options(row["opts"]), row["sprites"].split("+")
        if row["en"] == "=" or "keep" in opts or "rect" in opts or len(ids) > 1:
            continue
        name, i = row["block"], int(ids[0])
        if name not in blocks:
            blocks[name] = [gfx.Block(gfxcover.raw_block(gfxcover.DISCS[d], name)).sprites for d in ("jp", "en")]
        old, new = (span(sprites[i]) for sprites in blocks[name])
        edge = {"l": 0, "r": 1}.get(opts.get("align"))
        if "w" in opts and "mid" not in opts and edge is None:
            edge = 0  # w= sets a new width from the left edge
        miss = (sum(new) - sum(old)) / 2 if edge is None else new[edge] - old[edge]
        count += 1
        if abs(miss) > (TOLERANCE if edge is None else TOLERANCE_EDGE):
            out.append(f"{name} {i} {row['en']!r}: {miss:+} px from the original's place")
    return out, count


def boxes():
    """inkbox.py on the screenshots that show the sprites of INSIDE."""
    hits, out = json.loads((gfxcover.OUT / "en.json").read_text(encoding="utf-8"))["hits"], []
    for key, (x, y, w, h) in INSIDE.items():
        hit = hits[key]
        done = subprocess.run([sys.executable, "-X", "utf8", "tools/skillrun.py", "inkbox.py", hit["frame"],
                               f"{hit['x'] + x},{hit['y'] + y},{w},{h}", "--diff", "60"],  # the shot can be half faded in
                              cwd=ROOT, capture_output=True, text=True)
        if done.returncode or "left 0" in done.stdout or "right 0" in done.stdout:  # 0: the box holds more than text
            out.append(f"{key} in {hit['frame']}: {(done.stdout + done.stderr).strip()}")
    return out


def main():
    def run(name):
        done = subprocess.run([sys.executable, "-X", "utf8", *CHECKS[name]], cwd=ROOT, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        return name, done.returncode, (done.stdout + done.stderr).strip()
    with ThreadPoolExecutor(len(CHECKS)) as pool:
        results = list(pool.map(run, CHECKS))
    misses, count = off_centre()
    misses += boxes()
    results.append(("centring", len(misses), "\n".join(misses) or f"{count} labels and {len(INSIDE)} boxes in place"))
    for name, code, text in results:
        print(f"[{'FAIL' if code else 'ok'}] {name}: " + "\n    ".join(text.splitlines()[-12:]))
    return any(code for _, code, _ in results)


if __name__ == "__main__":
    sys.exit(main())
