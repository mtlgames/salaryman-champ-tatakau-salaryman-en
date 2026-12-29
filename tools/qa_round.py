"""One round of phase-8 QA for the disc in build/: tours, quiz questions, contact sheets, the reviewer's chunks.

    python -X utf8 tools/qa_round.py [--jobs 6]      tours of both discs (runs that still hold are skipped), then:
    python -X utf8 tools/qa_round.py sheets          sheets, manifest and chunks from the tours there are

Afterwards the review agent looks at the sheets, and its answers go to work/qa/verdicts (no --jp: the sheets are pairs):
    python -X utf8 tools/skillrun.py vqa.py codex <chunk files> --verdicts work/qa/verdicts --brief docs/visual-qa-brief.md
           --glossary glossary.md --batch 6 --jobs 6
Then tools/qa_check.py.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cardview
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DISC = "build/salaryman_en.bin"
TOUR = ["--extra", "2000", "--play", "mash,slow", "--cases"]
OUT = "work/qa/tour"


def run(*args):
    print("+", *args, flush=True)
    if code := subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode:
        sys.exit(f"{args[0]} exited {code}")


def tours(jobs):
    jobs = ["--jobs", str(jobs)]
    run("tools/tour.py", "build/salaryman_en.cue", "work/qa/raw", *TOUR, *jobs)
    run("tools/quiztour.py", "run", "en", *jobs)
    run("tools/tour.py", "jp", "work/qa/raw_jp", *TOUR, *jobs)


def card_title():
    """The save's title in the console's own card browser, from the cards the tours saved."""
    def view(tour):
        folder = ROOT / "work/qa/card" / tour
        cardview.view(ROOT / "work/qa" / tour / "options_save@new/memcard1.mcd", folder)
        return Image.open(folder / "final.png").convert("RGB")
    with ThreadPoolExecutor(2) as pool:
        shots = list(pool.map(view, ("raw", "raw_jp")))
    page = Image.new("RGB", (shots[0].width * 2 + 8, shots[0].height), (40, 0, 40))
    for side, shot in enumerate(shots):
        page.paste(shot, (side * (shots[0].width + 8), 0))
    page.save(ROOT / OUT / "card-title_01.png")


def sheets():
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda args: run(*args), (("tools/gfxcover.py", "en", "work/qa/raw"),
                                                ("tools/gfxcover.py", "jp", "work/qa/raw_jp"),
                                                ("tools/quiztour.py", "check"))))
    run("tools/qasheets.py", "scenes", "work/qa/raw", "work/qa/raw_jp", OUT)
    run("tools/qasheets.py", "sprites", OUT)
    run("tools/quiztour.py", "sheets", OUT)
    card_title()
    for old in (ROOT / "work/qa/chunks").glob("chunk_*.txt"):
        old.unlink()
    gate = "tools/skillrun.py", "qa_gate.py"
    run(*gate, "init", "work/qa/manifest.tsv", OUT, "--glob", "*.png", "--build", DISC)
    run(*gate, "todo", "work/qa/manifest.tsv", "work/qa/verdicts", "--size", "36", "--out-dir", "work/qa/chunks")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("part", nargs="?", choices=["sheets"])
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    if not a.part:
        tours(a.jobs)
    sheets()
