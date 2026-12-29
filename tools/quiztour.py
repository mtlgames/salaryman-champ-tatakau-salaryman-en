"""Show every quiz question of a disc on the screen, compare the pixels with the font, and make sheets of the text boxes.

    python -X utf8 tools/quiztour.py run en|jp [--jobs 9]     cold boots, four questions each, into work/qa/quiz/<disc>/
    python -X utf8 tools/quiztour.py check                    the English lines against the font, then textcover.py
    python -X utf8 tools/quiztour.py sheets OUT               text boxes at twice their size, six a sheet

All 236 questions of the bank, plus the questions the game builds from finished games, with every winner, digit and rank
name (tools/debug/quizlist.lua). The first question of a boot is the training round, whose badge covers a few letters:
it is shown but never the one that counts. The save title is read in a run of the options screen.
"""
import argparse
import hashlib
import json
import struct
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import partial
from pathlib import Path

import markers
from gfxcover import DISCS
from extract import ARCHIVE_LBA
from PIL import Image, ImageDraw
from runs import finish, holds

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/qa/quiz"
RUN = [sys.executable, "-X", "utf8", str(ROOT / "tools/skillrun.py")]
BASE = 0x6B880  # where entries 29 and 165 are loaded
PER_BOOT, FRAMES = 3, 6300
BOX = (60, 26, 300, 202)  # the question and answer lines on the screen


def items():
    wins = (1, 10, 19, 27, 5, 16, 8)
    out = [f"q{i}" for i in range(236)]
    out += [f"g{v},{wins[k]},{10 * k},{k + 1},{k + 1}" for v in (0, 1) for k in range(7)]
    # the answers are the rank asked for, the one 5 further and the one 5 back: these 25 show all 73
    out += [f"g2,3,{r % 73},{r % 7 + 1},1" for block in range(5) for r in range(15 * block + 5, 15 * block + 10)]
    longest = sorted(range(73), key=lambda i: -len(ranks()[i]))[:10]
    return out + [f"g3,3,{r},1,{k % 7 + 1}" for k, r in enumerate(longest)]


def ranks():
    return [row["en"] for _, _, row in markers.scripts() if row["box"] == "rank"]


def boots():
    todo = items()
    return [["q0", *todo[i:i + PER_BOOT]] for i in range(0, len(todo), PER_BOOT)]


def address(entry, i, row, disc):
    return BASE + (markers.field(i, row)[0] if disc == "en" else row["offset"])


def first_word(disc, entry, at):
    """A word of an overlay, as the disc holds it."""
    with open(DISCS[disc], "rb") as f:
        def sector(n):
            f.seek((n + ARCHIVE_LBA) * 2352 + 24)
            return f.read(2048)
        offset, _ = struct.unpack_from("<II", sector(0), 8 * entry)
        return struct.unpack_from("<I", sector((offset + at) // 2048), (offset + at) % 2048)[0]


def lua_ranges(disc, boxes):
    spans = {}
    for entry, i, row in markers.scripts():
        if row["box"] in boxes:
            a = address(entry, i, row, disc)
            lo, hi = spans.get(row["box"], (a, a))
            spans[row["box"]] = min(lo, a), max(hi, a)
    return "{" + ",".join(f"{{{0x80000000 + lo},{0x80000000 + hi}}}" for lo, hi in spans.values()) + "}"


def boot(disc, digest, tools, job):
    name, scene, frames, more = job
    if disc == "en":  # the original never changes
        more = [*more, "--script", "tools/debug/entries.lua"]
    folder = OUT / disc / name
    done = folder / "done"
    if holds(done, digest, f"{tools} {more}", DISCS[disc]):
        return name, 0
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("f*.png"):
        old.unlink()
    done.unlink(missing_ok=True)
    cue = DISCS[disc].with_suffix(".cue")
    with open(folder / "run.log", "w", encoding="utf-8") as log:
        code = subprocess.run([*RUN, "emu.py", str(cue), "--out", str(folder), "--debugger", "--script",
                               "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", *more, "--frames", str(frames),
                               "--shot-every", "20"], cwd=ROOT, stdout=log, stderr=log).returncode
    if not code:
        finish(done, digest, f"{tools} {more}", DISCS[disc],
               (folder / "log.txt").read_text(encoding="utf-8", errors="replace"))
    return name, code


def run(disc, jobs):
    with open(DISCS[disc], "rb") as f:
        digest = hashlib.file_digest(f, "sha1").hexdigest()
    tools = hashlib.sha1(b"".join((ROOT / "tools/debug" / n).read_bytes() for n in ("warp.lua", "quizlist.lua",
                                                                                   "textread.lua"))).hexdigest()
    todo = []
    tables = lua_ranges(disc, ("digit", "winner", "rank", "result"))
    for n, asked in enumerate(boots()):
        more = ["--script", "tools/debug/quizlist.lua", "--var", f"ITEMS='{' '.join(asked)}'"]
        if any(i[0] == "g" for i in asked):
            more += ["--script", "tools/debug/textread.lua", "--var", f"READ={tables}",
                     "--var", f"GUARD={{0x6C7C0,{0x8e220054}}}"]
        todo.append((f"b{n:03d}", "quiz", FRAMES, more))
    todo.append(("save", "options_save", 3400, [
        "--sav", str(ROOT / "work/saves/empty.mcd"), "--script", "tools/debug/cardsave.lua",
        "--script", "tools/debug/textread.lua", "--var", f"READ={lua_ranges(disc, ('save',))}",
        "--var", f"GUARD={{{BASE},{first_word(disc, 29, 0)}}}"]))
    with ThreadPoolExecutor(jobs) as pool:
        bad = [name for name, code in pool.map(partial(boot, disc, digest, tools), todo) if code]
    if disc == "en":
        (OUT / disc / "strings.tsv").write_text("".join(
            f"{row['id']}\t{address(e, i, row, disc):X}\n" for e, i, row in markers.scripts()), encoding="utf-8")
    print(f"{disc}: {len(todo) - len(bad)} of {len(todo)} boots" + (f", failed: {bad}" if bad else ""))
    return bool(bad)


def drawn(folder):
    """[(item, frame, [six rows of bytes])] in the order asked."""
    out, item = [], None
    for line in (folder / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines():
        word, _, rest = line.partition(" ")
        if word == "ITEM":
            item = rest
        elif word == "DRAW":
            out.append((item, int(rest), []))
        elif word == "ROW" and out:
            out[-1][2].append(bytes.fromhex("".join(rest.split()[1:])))  # an empty line has only its number
    return out


def shots(folder, start, end):
    return [p for p in sorted(folder.glob("f[0-9]*.png")) if start < int(p.stem[1:]) < end]


def matching_shot(folder, start, end, rows, font):
    """The first shot whose question lines are the font's pixels for these strings, once each of the answers was the font's
    pixels on one of the three answer lines in this or another shot (the players' X marks cover a first letter)."""
    def expected(text, width):
        return bytes(bool(font[(c - 32) * 8 + j // 2] & (128 >> bit))
                     for j in range(15) for c in text.ljust(width) for bit in range(8))
    lines = [expected(r, 22) for r in rows[:3]]
    answers = {expected(r, 26) for r in rows[3:]}
    best, places = None, {}
    for path in shots(folder, start, end):
        shot = Image.open(path).convert("RGB")

        def ink(x, y, width):
            part = shot.crop((x, y, x + width * 8, y + 15))
            return bytes(min(p) > 240 for p in part.get_flattened_data())
        for i in range(3):
            if (line := ink(72, 124 + 24 * i, 26)) in answers:
                places[i] = line
        if not best and all(ink(112, 32 + 24 * i, 22) == lines[i] for i in range(3)):
            best = path
        if best and len(places) == len(rows[3:]) and set(places.values()) == answers:  # two answers can be equal
            return best
    return None


def look(n_asked):
    """[(item, English shot or None, frames from the draw to it, problem)] of one boot."""
    n, asked = n_asked
    folder, font, out = OUT / "en" / f"b{n:03d}", markers.font(), []
    seen = drawn(folder)
    for k, item in enumerate(asked[1:], 1):
        if k >= len(seen) or seen[k][0] != item:
            out.append((item, None, 0, "never asked"))
            continue
        _, start, rows = seen[k]
        end = seen[k + 1][1] if k + 1 < len(seen) else FRAMES
        path = matching_shot(folder, start, end, rows, font)
        out.append((item, path and path.name, int(path.stem[1:]) - start if path else 0,
                    "" if path else "no shot shows its six lines as the font draws them"))
    return out


def check():
    with open(DISCS["en"], "rb") as f:
        digest = hashlib.file_digest(f, "sha1").hexdigest()
    if any(not (OUT / "en" / f"b{n:03d}/done").exists() or not
           (OUT / "en" / f"b{n:03d}/done").read_text().startswith(digest) for n in range(len(boots()))):
        sys.exit("the English quiz runs are missing or of another disc: tools/quiztour.py run en")
    # the bank questions must read as script/quiz.json has them
    want = {}
    for _, i, row in markers.scripts():
        if row["box"] in ("question", "answer"):
            want.setdefault(f"q{i // 6}", []).append(row["en"].encode("ascii"))
    problems, record = [], {}
    with ProcessPoolExecutor(max_workers=8) as pool:
        for (n, asked), found in zip(enumerate(boots()), pool.map(look, enumerate(boots()), chunksize=4)):
            rows = {item: r for item, _, r in drawn(OUT / "en" / f"b{n:03d}")}
            for item, shot, after, problem in found:
                record[item] = [f"b{n:03d}", shot, after]
                if problem:
                    problems.append(f"{item} (b{n:03d}): {problem}")
                elif item in want and rows[item] != want[item]:
                    problems.append(f"{item}: on screen {rows[item]}, in the script {want[item]}")
    (OUT / "found.json").write_text(json.dumps(record, indent=0), encoding="utf-8")
    print("\n".join(problems[:40]))
    print(f"{len(record) - len(problems)} of {len(record)} questions match the font on screen")
    waive = ROOT / "docs/text_unshown.tsv"
    code = subprocess.run([*RUN, "textcover.py", str(OUT / "en"), str(OUT / "en/strings.tsv"),
                           *(["--waive", str(waive)] if waive.exists() else [])], cwd=ROOT).returncode
    return bool(problems or code)


def sheets(out):
    record = json.loads((OUT / "found.json").read_text(encoding="utf-8"))
    names = list(record)
    w, h = (BOX[2] - BOX[0]) * 2, (BOX[3] - BOX[1]) * 2
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("quiz-text_*.png"):
        old.unlink()
    for n in range(0, len(names), 6):
        page = Image.new("RGB", (2 * w + 8, 3 * (h + 20)), (40, 0, 40))
        draw = ImageDraw.Draw(page)
        for k, item in enumerate(names[n:n + 6]):
            boot_, shot, _ = record[item]
            x, y = k % 2 * (w + 8), k // 2 * (h + 20)
            draw.text((x + 4, y + 4), item + ("" if shot else ": not shown"), fill=(255, 255, 0))
            if shot:
                part = Image.open(OUT / "en" / boot_ / shot).convert("RGB").crop(BOX)
                page.paste(part.resize((w, h), Image.NEAREST), (x, y + 20))
        page.save(out / f"quiz-text_{n // 6 + 1:02d}.png")
    print(-(-len(names) // 6), "quiz sheets")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    p = sub.add_parser("run")
    p.add_argument("disc", choices=DISCS)
    p.add_argument("--jobs", type=int, default=9)
    sub.add_parser("check")
    p = sub.add_parser("sheets")
    p.add_argument("out", type=Path)
    a = ap.parse_args()
    return run(a.disc, a.jobs) if a.what == "run" else check() if a.what == "check" else sheets(a.out)


if __name__ == "__main__":
    sys.exit(main())
