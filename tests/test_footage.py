"""English art in the opening movie's recorded play scenes (tools/footage.py)."""
import footage
import numpy as np
import pytest


def test_table_is_complete():
    assert footage.check() == []


def test_no_row_paints_a_frame_that_is_drawn_twice():
    import movie
    plain = sorted(n for job in movie.plain() for n in job)
    assert len(plain) == len(set(plain))
    assert not any(a <= n <= b for n in plain for a, b in movie.CAPTIONED)


def test_scenes_the_review_named_are_covered():
    """Frame, and the art that carried its Japanese; 420 is the quiz scene, redrawn by movie.QuizScene."""
    rows = {(n, row["art"]) for row in footage.rows() for n in row["frames"]}
    for want in ((638, "182z:0"), (671, "ink"), (790, "161z:10"), (879, "009z:0")):
        assert want in rows


def test_swap_replaces_the_original_sprite():
    """A play scene made of one plain colour with the original sprite on it becomes the English sprite."""
    row = next(r for r in footage.rows() if r["art"] == "101z:26" and r["frames"][0] == 720)
    jp, en, left, top, _ = footage.pair(row["art"])
    ground = np.full((footage.H, footage.W, 3), 200, np.float32)

    def scene(art):
        layer = footage.lay(art, *row["place"], left=left, top=top)
        return ground * (1 - layer[..., 3:]) + layer[..., :3]
    out = footage.swap(scene(jp), scene(jp), row, 720)
    assert np.abs(scene(jp) - scene(en)).max() > 100
    assert np.abs(out - scene(en)).mean() < 1.5


@pytest.mark.parametrize("bad", ["", "まぜる"])
def test_check_rejects_a_row_without_english(monkeypatch, bad):
    row = dict(footage.rows()[0], en=bad)
    monkeypatch.setattr(footage, "rows", lambda: [row])
    assert footage.check()
