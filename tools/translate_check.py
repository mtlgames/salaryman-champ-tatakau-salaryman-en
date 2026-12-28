"""Phase 6 check: script, graphics text, movie captions and the story review. Exit 0 only when all four pass.

    python -X utf8 tools/translate_check.py

The story verdicts live in work/qa/story/ (not in git): on a fresh clone the last step fails until the review is redone.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = {
    "script": ["tools/batches.py", "check"],
    "graphics text": ["tools/gfx.py", "check"],
    "movie captions": ["tools/movie.py", "check"],
    "story review": ["tools/skillrun.py", "qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
}


def main():
    running = {name: subprocess.Popen([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, text=True, encoding="utf-8") for name, step in STEPS.items()}
    failed = 0
    for name, process in running.items():
        out = process.communicate()[0].strip().splitlines()
        failed += process.returncode != 0
        print(f"{'ok  ' if process.returncode == 0 else 'FAIL'} {name}: {out[-1] if out else ''}")
        if process.returncode:
            print("\n".join(out[-20:]))
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
