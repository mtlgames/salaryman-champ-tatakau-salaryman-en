"""Build and verify a local English patch. Adapted from translate-retro-game/assets/release.py.

    python -X utf8 tools/release.py --version 1.0

An identical rerun verifies the same files. Use --force to replace a different local package.
"""
import argparse
import filecmp
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

import build
import check_rom

ROOT = build.ROOT
ORIGINAL = build.ORIGINAL
BUILT = ROOT / "build" / build.IMAGE
QA = ROOT / "work/qa"
README = ROOT / "docs/release/README.md"
PY = [sys.executable, "-X", "utf8"]


def run(*cmd):
    print("+", *cmd, flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)


def sums(path):
    crc, sha = 0, hashlib.sha1()
    with path.open("rb") as f:
        while chunk := f.read(1 << 24):
            crc = zlib.crc32(chunk, crc)
            sha.update(chunk)
    return f"{path.stat().st_size:,} bytes, CRC32 {crc:08X}, SHA-1 {sha.hexdigest()}"


def tour(digest):
    # insert_check already compared every story row and hash to freshly generated chapters.
    manifest = QA / "manifest.tsv"
    for required in (manifest, QA / "story/manifest.tsv"):
        if not required.is_file() or not required.stat().st_size:
            sys.exit(f"Missing QA manifest: {required}")
    for m in sorted(QA.rglob("manifest.tsv")):
        record = m.with_suffix(".tsv.build")
        if record.exists() or m == manifest:
            sha, name = record.read_text(encoding="utf-8").strip().split("\t")
            if (m.parent / name).resolve() != BUILT.resolve() or sha != digest:
                sys.exit(f"{record} is for a different build")
        run(*PY, "tools/skillrun.py", "qa_gate.py", "check", m, m.parent / "verdicts")
    scope = subprocess.check_output([*PY, "tools/skillrun.py", "qa_gate.py", "scope", manifest],
                                    cwd=ROOT, text=True)
    if scope.strip():
        sys.exit(f"Re-tour required:\n{scope}")


def documents(scripts):
    sys.path.append(str(scripts / "hooks"))
    from guard_bash import PLACEHOLDER, page_shots
    if problem := page_shots(ROOT):
        sys.exit(problem)
    for path in (ROOT / "docs/polish.md", ROOT / "docs/bugs.md"):
        notes = path.read_text(encoding="utf-8")
        if issue := re.search(r"(?m)^\s*[-*]\s*\[ \].*$", notes):
            sys.exit(f"{path}: {issue.group().strip()}")
    with ORIGINAL.open("rb") as f:
        md5 = hashlib.file_digest(f, "md5").hexdigest()
    for path in (README, ROOT / "README.md"):
        text = path.read_text(encoding="utf-8")
        expected = "{BASE}" if path == README else sums(ORIGINAL)
        if PLACEHOLDER.search(text) or expected not in text or md5 not in text:
            sys.exit(f"Check placeholders and original hashes in {path}")


def playtests(digest, notes, chapters):
    """Require a completed route per current story chapter on this BIN."""
    for chapter in chapters:
        row = f"| {digest} | {chapter} |"
        if not any(line.startswith(row) and line[len(row):].strip(" |") for line in notes.splitlines()):
            sys.exit(f"Missing playtest for {chapter} on {digest} in docs/bugs.md")


def gates(scripts):
    check_rom.check()
    # insert_check runs the tests and strict lint, builds --english, and compares unpacked discs.
    # It runs jp_left and boxes on the actual fields. Its EXE, overlay range and script checks
    # reject debug code and marker text. The warp is an external emulator script.
    run(*PY, "tools/insert_check.py")
    # Cold boot without Lua warps, sprite coverage, placements, quiz pixels and textcover.
    run(*PY, "tools/qa_check.py")
    with BUILT.open("rb") as f:
        digest = hashlib.file_digest(f, "sha1").hexdigest()
    tour(digest)
    documents(scripts)
    chapters = (QA / "story/manifest.tsv").read_text(encoding="utf-8").splitlines()
    playtests(digest, (ROOT / "docs/bugs.md").read_text(encoding="utf-8"),
              [line.split("\t")[0] for line in chapters])


def make_patch(scripts, patch):
    exe = next((str(p) for p in (ROOT / "tools/xdelta3").glob("xdelta3*.exe")), None) or shutil.which("xdelta3")
    if not exe:
        sys.exit("Run tools/skillrun.py fetch_emu.py xdelta3 first")
    size = str(ORIGINAL.stat().st_size)
    # Match across the whole track. Omit the local source and target paths from the header.
    # Use the template's coarse index even for this small disc to limit peak memory after QA.
    run(exe, "-e", "-9", "-A=", "-B", size, "-W", "67108864", "-I", "0",
        "-C", "16,8,4,128,16,64,128", "-s", ORIGINAL, BUILT, patch)
    with tempfile.TemporaryDirectory() as tmp:
        clean, out = Path(tmp) / "clean.bin", Path(tmp) / "out.bin"
        shutil.copyfile(ORIGINAL, clean)
        run(exe, "-d", "-B", size, "-s", clean, patch, out)
        if not filecmp.cmp(out, BUILT, shallow=False):
            sys.exit("Patched disc differs from the tested English BIN")
    run(*PY, scripts / "patchaudit.py", ORIGINAL, patch, "--built", BUILT, "--max-carry", "16", "--xdelta", exe)


def make_zip(patch, version):
    text = README.read_text(encoding="utf-8")
    for key, value in (("VERSION", version), ("BASE", sums(ORIGINAL)), ("PATCHED", sums(BUILT))):
        if "{" + key + "}" not in text:
            sys.exit(f"Missing {key} in {README}")
        text = text.replace("{" + key + "}", value)
    if re.search(r"\{[A-Z][A-Z0-9_]*\}|@[A-Z][A-Z0-9_]*@", text):
        sys.exit("Unfilled placeholder in ZIP README")
    archive = patch.with_suffix(".zip")
    contents = {patch.name: patch.read_bytes(), "README.md": text.encode("utf-8")}
    with zipfile.ZipFile(archive, "w") as z:
        for name, data in contents.items():
            z.writestr(zipfile.ZipInfo(name), data)  # fixed timestamps for repeatable packages
    with zipfile.ZipFile(archive) as z:
        if z.namelist() != list(contents) or any(z.read(name) != data for name, data in contents.items()):
            sys.exit("ZIP does not contain exactly the verified patch and README")
    return archive


def main():
    from skill import SCRIPTS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+\.[0-9]+", args.version):
        parser.error("Expected X.Y")
    scripts = Path(SCRIPTS)
    gates(scripts)
    dest = ROOT / "release"
    dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        patch = Path(tmp) / f"Salaryman_Champ_EN_v{args.version}.xdelta"
        make_patch(scripts, patch)
        archive = make_zip(patch, args.version)
        outputs = {p: dest / p.name for p in (patch, archive)}
        for p, target in outputs.items():
            if target.exists() and not args.force and not filecmp.cmp(p, target, shallow=False):
                sys.exit(f"{target} differs. Use a new version or --force")
        for p, target in outputs.items():
            p.replace(target)
            print(target.relative_to(ROOT), sums(target))
    print("Verified English BIN", sums(BUILT))


if __name__ == "__main__":
    main()
