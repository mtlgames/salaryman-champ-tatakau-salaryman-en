"""Phase 7 check: the English disc is built from the current text and art, and nothing else on it changed.

    python -X utf8 tools/insert_check.py             the phase check
    python -X utf8 tools/insert_check.py --archive   what the pre-commit hook runs: no story review, no disc image

1. translate_check.py (text lint with control codes and widths, graphics, movie, story review), the fast tests, and
   docs/polish.md fully ticked.
2. build.py --english, then both discs are unpacked and compared: only TATASALA.BIN and OPENING.STR may differ;
   verify.py checks the archive, and in the movie no audio sector and no sector header changed.

--archive patches a temporary copy of work/disc/tree/TATASALA.BIN and checks it and the cached movie the same way. The
story verdicts live in work/qa/ (not in git), so they stay with the phase check.
"""
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import build
import check_rom
import english
import movie
import verify

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
TREE = ROOT / "work/disc/tree"
SHOTS = ROOT / "work/qa/markers"  # the box measuring shots of marker_check.py, not in git


def run(*args):
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode == 0


def sources():
    steps = {"translate_check": ["tools/translate_check.py"], "tests": ["-m", "pytest", "-q", "-m", "not slow", "tests"],
             "mutation tests": ["-m", "pytest", "-q", "-m", "slow", "tests/test_insert_check.py"]}
    problems = [f"{name} failed" for name, step in steps.items() if not run(*step)]
    polish = (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
    return problems + [f"docs/polish.md: not ticked: {line[6:80]}" for line in polish if line.startswith("- [ ]")]


def unpack(cue, into):
    into.mkdir()
    subprocess.run([build.TOOLS / "dumpsxiso.exe", "-x", "tree", "-s", "layout.xml", cue], cwd=into, check=True,
                   stdout=subprocess.DEVNULL)
    return {p.name: p for p in (into / "tree").iterdir()}


def movie_problems(original, built):
    if not movie.current():
        return ["work/movie/OPENING.STR: not what the current inputs make"]
    return verify.movie(original, built, movie.OUT)


def disc():
    build.rebuild(BUILD, english=True)
    with TemporaryDirectory(dir=BUILD) as temp:
        temp = Path(temp)
        old = unpack(build.ORIGINAL.with_suffix(".cue"), temp / "original")
        new = unpack(BUILD / build.CUE, temp / "built")
        if old.keys() != new.keys():
            return [f"files on the disc differ: {sorted(old.keys() ^ new.keys())}"]
        problems = [f"{name}: changed" for name in sorted(old) if name not in ("TATASALA.BIN", "OPENING.STR")
                    and old[name].read_bytes() != new[name].read_bytes()]
        problems += verify.archive(old["TATASALA.BIN"].read_bytes(), new["TATASALA.BIN"].read_bytes(),
                                   BUILD / "writes", new["SLPM_868.20"])
        return problems + movie_problems(old["OPENING.STR"], new["OPENING.STR"])


def patched():
    """The same checks on a patched copy of the unpacked archive; no disc image is written."""
    check_rom.check_tree()
    with TemporaryDirectory() as temp:
        temp = Path(temp)
        archive = temp / "TATASALA.BIN"
        shutil.copyfile(TREE / "TATASALA.BIN", archive)
        try:
            english.patch(archive, log=temp / "writes", shots=SHOTS.is_dir())
        except ValueError as error:
            return [f"the build refuses this text or art: {error}"]
        problems = verify.archive((TREE / "TATASALA.BIN").read_bytes(), archive.read_bytes(), temp / "writes",
                                  TREE / "SLPM_868.20", shots=SHOTS.is_dir())
        return problems + movie_problems(TREE / "OPENING.STR", movie.build())


def main(argv):
    if argv == ["--archive"]:
        problems = patched()
    else:
        check_rom.check_tree()
        problems = sources()
        if not problems:  # a disc from text that fails its own checks proves nothing
            problems = disc()
    print("\n".join(problems[:60]))
    print(f"insert check: {len(problems)} problems")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
