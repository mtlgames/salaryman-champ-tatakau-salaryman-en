"""Phase 6 check: script, graphics text, opening movie and the story review. Exit 0 only when all of them pass.

    python -X utf8 tools/translate_check.py

The script step is the strict lint: a blank English entry fails unless script/keep_jp.txt gives a reason. The story review
counts only for the text it read: the chapters are written again from today's script and must equal the reviewed files, and
the review's manifest must list each of them exactly once, by its id, path and hash. qa_gate.py looks only at the rows the
manifest has, so a chapter without a row would pass unreviewed.
The verdicts live in work/qa/story/ (not in git): on a fresh clone the last steps fail until the review is redone.
"""
import contextlib
import hashlib
import io
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import batches

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"
STEPS = {
    "script": ["tools/batches.py", "lint"],
    "graphics text": ["tools/gfx.py", "check"],
    "opening movie": ["tools/movie.py", "check"],
    "story review": ["tools/skillrun.py", "qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
}


def current_chapters(synopsis=ROOT / "docs/synopsis.md"):
    """Story chapters written from the script now, file name -> bytes, and what batches.py found wrong with them."""
    with tempfile.TemporaryDirectory() as folder:
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            failed = batches.chapters(synopsis, Path(folder))
        return {p.name: p.read_bytes() for p in Path(folder).glob("*.txt")}, [said.getvalue().strip()] if failed else []


def stale_chapters(now, reviewed):
    """What the reviewed story chapters lack or have too much of, against the current ones."""
    then = {p.name: p.read_bytes() for p in reviewed.glob("*.txt")} if reviewed.is_dir() else {}
    out = [f"{name}: not reviewed" for name in sorted(now.keys() - then.keys())]
    out += [f"{name}: reviewed, but no longer a chapter" for name in sorted(then.keys() - now.keys())]
    return out + [f"{name}: the text changed after the review" for name in sorted(now.keys() & then.keys()) if now[name] != then[name]]


def manifest_problems(now, story):
    """Where the review's manifest is not exactly one row per current chapter: id, path, hash, time of the last change."""
    manifest = story / "manifest.tsv"
    if not manifest.is_file():
        return ["manifest.tsv: missing"]
    rows = [line.split("\t") for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    count = Counter(row[0] for row in rows)
    chapters = {Path(name).stem: name for name in sorted(now)}
    out = [f"manifest.tsv: {i}: no row" for i in chapters if i not in count]
    out += [f"manifest.tsv: {i}: {n} rows" for i, n in count.items() if n > 1]
    for i, *rest in rows:
        if i not in chapters:
            out.append(f"manifest.tsv: {i}: not a chapter")
        elif len(rest) < 3:  # without the time, qa_gate.py takes a verdict of any age
            out.append(f"manifest.tsv: {i}: incomplete row")
        else:
            if (ROOT / rest[0]).resolve() != (story / "chapters" / chapters[i]).resolve():
                out.append(f"manifest.tsv: {i}: wrong path {rest[0]}")
            if rest[1] != hashlib.sha1(now[chapters[i]]).hexdigest():
                out.append(f"manifest.tsv: {i}: the hash is not the current text's")
    return out


def main():
    now, lost = current_chapters()
    failed = 0
    for name, bad in (("story chapters", lost + stale_chapters(now, STORY / "chapters")),
                      ("story manifest", manifest_problems(now, STORY))):
        failed += len(bad)
        print("\n".join([f"{'FAIL' if bad else 'ok  '} {name}: {len(now)} chapters, {len(bad)} problems", *bad]))
    # One at a time: the graphics and movie steps each start worker processes, and both together run out of memory.
    for name, step in STEPS.items():
        process = subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        out = process.stdout.strip().splitlines()
        failed += process.returncode != 0
        print(f"{'ok  ' if process.returncode == 0 else 'FAIL'} {name}: {out[-1] if out else ''}")
        if process.returncode:
            print("\n".join(out[-20:]))
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
