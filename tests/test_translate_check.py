"""The phase-6 check must not pass on a review of older text, or with an answer missing."""
import json
import shutil

import batches
import pytest
import translate_check


@pytest.fixture
def edited(tmp_path, monkeypatch):
    """Chapters reviewed as the script stands; then edited(en) changes the right answer of question 0 in a copy."""
    reviewed = tmp_path / "chapters"
    batches.chapters(translate_check.ROOT / "docs/synopsis.md", reviewed)
    script = tmp_path / "script"
    shutil.copytree(batches.SCRIPT, script)
    monkeypatch.setattr(batches, "SCRIPT", script)

    def edit(en):
        path = script / "quiz.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        answer = next(e for e in doc["entries"] if e["question"] == 0 and e["notes"] == "correct answer")
        assert answer["en"] == "361"
        answer["en"] = en
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        return reviewed
    return edit


def test_unchanged_script_matches_its_review(edited):
    assert translate_check.stale_chapters(edited("361")) == []


def test_answer_changed_after_the_review_fails(edited):
    assert translate_check.stale_chapters(edited("360")) == ["01_quiz_1.txt: the text changed after the review"]


def test_missing_and_extra_chapters_fail(edited):
    reviewed = edited("361")
    (reviewed / "01_quiz_1.txt").rename(reviewed / "09_old.txt")
    assert translate_check.stale_chapters(reviewed) == ["01_quiz_1.txt: not reviewed", "09_old.txt: reviewed, but no longer a chapter"]


def test_blank_answer_fails_the_script_step(edited, capsys):
    step = translate_check.STEPS["script"]
    assert step == ["tools/batches.py", "lint"]
    assert batches.main(step[1:]) in (0, None)
    edited("")
    capsys.readouterr()
    assert batches.main(step[1:]) == 1
    assert "Q000A: no English" in capsys.readouterr().out
