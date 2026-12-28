"""Phase 6 check: script, graphics text, opening movie and the story review. Exit 0 only when all of them pass.

    python -X utf8 tools/translate_check.py

The script step is the strict lint: a blank English entry fails unless script/keep_jp.txt gives a reason. The story review
counts only for the text it read: the chapters are written again from today's script and must equal the reviewed files.
The verdicts live in work/qa/story/ (not in git): on a fresh clone the last steps fail until the review is redone.
"""
import contextlib
import io
import subprocess
import sys
import tempfile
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


def stale_chapters(reviewed=STORY / "chapters", synopsis=ROOT / "docs/synopsis.md"):
    """What the reviewed story chapters lack or have too much of, against chapters written from the script now."""
    with tempfile.TemporaryDirectory() as folder:
        fresh = Path(folder)
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            failed = batches.chapters(synopsis, fresh)
        now, then = ({p.name: p.read_bytes() for p in Path(d).glob("*.txt")} if Path(d).is_dir() else {} for d in (fresh, reviewed))
    out = [said.getvalue().strip()] if failed else []
    out += [f"{name}: not reviewed" for name in sorted(now.keys() - then.keys())]
    out += [f"{name}: reviewed, but no longer a chapter" for name in sorted(then.keys() - now.keys())]
    return out + [f"{name}: the text changed after the review" for name in sorted(now.keys() & then.keys()) if now[name] != then[name]]


def main():
    running = {name: subprocess.Popen([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, text=True, encoding="utf-8") for name, step in STEPS.items()}
    stale = stale_chapters()
    print("\n".join([f"{'FAIL' if stale else 'ok  '} story chapters: {len(stale)} differ from the reviewed text", *stale]))
    failed = len(stale)
    for name, process in running.items():
        out = process.communicate()[0].strip().splitlines()
        failed += process.returncode != 0
        print(f"{'ok  ' if process.returncode == 0 else 'FAIL'} {name}: {out[-1] if out else ''}")
        if process.returncode:
            print("\n".join(out[-20:]))
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
