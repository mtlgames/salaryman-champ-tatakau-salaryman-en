"""One round of phase-8 QA for the disc in build/: tours, quiz questions, contact sheets, the reviewer's chunks.

    python -X utf8 tools/qa_round.py [--jobs 6]      tours of both discs (runs of an unchanged disc are skipped), then:
    python -X utf8 tools/qa_round.py sheets          sheets, manifest and chunks from the tours there are

Afterwards the review agent looks at the sheets, and its answers go to work/qa/verdicts:
    python -X utf8 tools/skillrun.py vqa.py codex <chunk files> --verdicts work/qa/verdicts --brief docs/visual-qa-brief.md
           --glossary glossary.md --jp work/qa/tour_jp
Then tools/qa_check.py.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import cardview

ROOT = Path(__file__).resolve().parents[1]
DISC = "build/salaryman_en.bin"
TOUR = ["--extra", "2000", "--play", "mash,slow", "--cases"]


def run(*args):
    print("+", *args, flush=True)
    if code := subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode:
        sys.exit(f"{args[0]} exited {code}")


def tours(jobs):
    jobs = ["--jobs", str(jobs)]
    run("tools/tour.py", "build/salaryman_en.cue", "work/qa/raw", *TOUR, *jobs)
    run("tools/quiztour.py", "run", "en", *jobs)
    run("tools/tour.py", "jp", "work/qa/raw_jp", *TOUR, *jobs)


def card_title(outs):
    """The save's title in the console's own card browser, from the cards the tours saved."""
    for tour, out in zip(("raw", "raw_jp"), outs):
        folder = ROOT / "work/qa/card" / tour
        cardview.view(ROOT / "work/qa" / tour / "options_save@new/memcard1.mcd", folder)
        shutil.copyfile(folder / "final.png", ROOT / out / "card-title_01.png")


def sheets():
    run("tools/gfxcover.py", "en", "work/qa/raw")
    run("tools/gfxcover.py", "jp", "work/qa/raw_jp")
    run("tools/quiztour.py", "check")
    outs = "work/qa/tour", "work/qa/tour_jp"
    run("tools/qasheets.py", "scenes", "work/qa/raw", "work/qa/raw_jp", *outs)
    run("tools/qasheets.py", "sprites", *outs)
    run("tools/quiztour.py", "sheets", outs[0])
    card_title(outs)
    chunks = ROOT / "work/qa/chunks"
    for old in chunks.glob("chunk_*.txt"):
        old.unlink()
    gate = "tools/skillrun.py", "qa_gate.py"
    run(*gate, "init", "work/qa/manifest.tsv", "work/qa/tour", "--glob", "*.png", "--build", DISC)
    run(*gate, "todo", "work/qa/manifest.tsv", "work/qa/verdicts", "--size", "32", "--out-dir", "work/qa/chunks")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("part", nargs="?", choices=["sheets"])
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    if not a.part:
        tours(a.jobs)
    sheets()
