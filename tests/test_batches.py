"""The batch tool's adapter: question wrapping, limits, ids."""
import batches


def test_wrap_keeps_every_word_inside_the_question_box():
    text = "Which Japan Railways limited express serves Kansai Airport?"
    rows = batches.wrap(text)
    assert " ".join(rows) == text
    assert len(rows) <= batches.ROWS and max(map(len, rows)) <= 22


def test_question_writes_back_into_its_three_rows():
    rows = [{"question": 7, "jp": jp, "en": "", "status": "new"} for jp in ("あ", "い", "")]
    q = batches.Question(rows)
    assert q["id"] == "Q007" and q["jp"] == "あ / い"
    q["en"] = "Short one?"
    assert [r["en"] for r in rows] == ["Short one?", "", ""]


def test_limits_reject_long_lines():
    question = {"id": "Q000", "jp": "あ", "box": "question"}
    assert not batches.width_problems(question, "word " * 9 + "end")
    assert batches.width_problems(question, "word " * 20)
    answer = {"id": "Q000A", "jp": "あ", "box": "answer"}
    assert not batches.width_problems(answer, "x" * 26) and batches.width_problems(answer, "x" * 27)
    # a template: %s takes 16 letters on screen
    template = {"id": "165_00108", "jp": "%s", "box": "result", "max": 16}
    assert not batches.width_problems(template, 'As "%s",') and batches.width_problems(template, "As the great %s")


def test_every_question_keeps_its_six_fields():
    entries = [e for path, _, rows in batches.docs() if path.stem == "quiz" for e in rows]
    keys = [batches.entry_key(e) for e in entries]
    assert len(keys) == len(set(keys)) == 236 * 4
    assert keys[:4] == ["Q000", "Q000A", "Q000B", "Q000C"]


def test_answers_of_a_question_differ():
    entries = {batches.entry_key(e): e["en"] for path, _, rows in batches.docs() if path.stem == "quiz" for e in rows}
    for n in range(236):
        answers = [entries[f"Q{n:03}{letter}"].lower() for letter in "ABC"]
        assert len(set(answers)) == 3, (n, answers)
