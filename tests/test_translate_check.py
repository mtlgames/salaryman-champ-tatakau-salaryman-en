"""The phase-6 check must not pass on a review of older text, with a chapter nobody reviewed, or with an answer missing."""
import hashlib
import json
import shutil

import batches
import pytest
import translate_check

SYNOPSIS = translate_check.ROOT / "docs/synopsis.md"
SCRIPT_STEP = translate_check.STEPS["script"]
LAST = "04_session_questions_winners_and_ranks"


def write_manifest(folder):
    """One row per chapter file, as `qa_gate.py init` writes them."""
    rows = [f"{p.stem}\t{p.as_posix()}\t{hashlib.sha1(p.read_bytes()).hexdigest()}\t1.0\n"
            for p in sorted((folder / "chapters").glob("*.txt"))]
    (folder / "manifest.tsv").write_text("".join(rows), encoding="utf-8", newline="\n")
    return rows


@pytest.fixture
def story(tmp_path, monkeypatch):
    """A review of the script as it stands, and a copy of the script to edit. main() runs only the story comparisons:
    the other steps read the real script and verdicts, so a failure here can't come from them."""
    folder = tmp_path / "story"
    batches.chapters(SYNOPSIS, folder / "chapters")
    write_manifest(folder)
    shutil.copytree(batches.SCRIPT, tmp_path / "script")
    monkeypatch.setattr(batches, "SCRIPT", tmp_path / "script")
    monkeypatch.setattr(translate_check, "STORY", folder)
    monkeypatch.setattr(translate_check, "STEPS", {})
    return folder


def edit(name, wanted, old, new):
    path = batches.SCRIPT / name
    doc = json.loads(path.read_text(encoding="utf-8"))
    entry = next(e for e in doc["entries"] if wanted(e))
    assert old in entry["en"]
    entry["en"] = entry["en"].replace(old, new)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def edit_answer(en):
    edit("quiz.json", lambda e: e["question"] == 0 and e["notes"] == "correct answer", "361", en)


def stale(folder):
    return translate_check.stale_chapters(translate_check.current_chapters()[0], folder / "chapters")


def manifest(folder):
    return translate_check.manifest_problems(translate_check.current_chapters()[0], folder)


def test_unchanged_script_matches_its_review(story):
    assert stale(story) == manifest(story) == []
    assert not translate_check.main()


def test_answer_changed_after_the_review_fails(story):
    edit_answer("360")
    assert stale(story) == ["01_quiz_1.txt: the text changed after the review"]
    assert translate_check.main()


def test_missing_and_extra_chapters_fail(story):
    (story / "chapters/01_quiz_1.txt").rename(story / "chapters/09_old.txt")
    assert stale(story) == ["01_quiz_1.txt: not reviewed", "09_old.txt: reviewed, but no longer a chapter"]
    assert translate_check.main()


def test_changed_chapter_without_a_manifest_row_fails(story, capsys):
    """The chapters were written again after an edit, but the changed one was left out of the review."""
    edit("result.json", lambda e: batches.entry_key(e) == "165_0009C", "with how many wins?", "how many wins?")
    batches.chapters(SYNOPSIS, story / "chapters")
    rows = write_manifest(story)
    (story / "manifest.tsv").write_text("".join(r for r in rows if not r.startswith(LAST)), encoding="utf-8")
    assert stale(story) == []
    assert manifest(story) == [f"manifest.tsv: {LAST}: no row"]
    assert translate_check.main()
    assert f"{LAST}: no row" in capsys.readouterr().out


def test_changed_chapter_with_its_old_manifest_row_fails(story):
    edit_answer("360")
    batches.chapters(SYNOPSIS, story / "chapters")
    assert stale(story) == []
    assert manifest(story) == ["manifest.tsv: 01_quiz_1: the hash is not the current text's"]
    assert translate_check.main()


@pytest.mark.parametrize("change, problem", [
    (lambda rows: [], "no row"),
    (lambda rows: rows + rows[-1:], "2 rows"),
    (lambda rows: rows[:-1] + [rows[-1].replace(LAST, "05_old", 1)], "no row"),
    (lambda rows: rows[:-1] + [rows[-1].replace(f"/{LAST}.txt", "/01_quiz_1.txt")], "wrong path"),
    (lambda rows: rows[:-1] + [rows[-1].rsplit("\t", 1)[0] + "\n"], "incomplete row"),
], ids=["empty", "duplicate", "renamed", "path", "no time"])
def test_manifest_that_does_not_match_the_chapters_fails(story, change, problem):
    (story / "manifest.tsv").write_text("".join(change(write_manifest(story))), encoding="utf-8")
    assert any(p.startswith(f"manifest.tsv: {LAST}: {problem}") for p in manifest(story))
    assert translate_check.main()


def test_missing_manifest_fails(story):
    (story / "manifest.tsv").unlink()
    assert manifest(story) == ["manifest.tsv: missing"]
    assert translate_check.main()


def test_blank_answer_fails_the_script_step(story, capsys):
    assert SCRIPT_STEP == ["tools/batches.py", "lint"]
    assert batches.main(SCRIPT_STEP[1:]) in (0, None)
    edit_answer("")
    capsys.readouterr()
    assert batches.main(SCRIPT_STEP[1:]) == 1
    assert "Q000A: no English" in capsys.readouterr().out
