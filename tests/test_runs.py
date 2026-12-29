"""tools/runs.py keeps an emulator run on a new disc only while the game would read the same bytes."""
import runs

LOG = "ENTRY table\nENTRY 0\nSCENE_OK title frame 900 (entry 9)\nENTRY 12\nENTRY 3\n"


def disc(monkeypatch, **changed):
    have = {"boot": "b", "0": "x", "3": "y", "12": "z", "40": "w"} | changed
    monkeypatch.setattr(runs, "contents", lambda track: have)


def test_a_run_holds_until_something_it_read_changes(tmp_path, monkeypatch):
    done = tmp_path / "done"
    disc(monkeypatch)
    assert not runs.holds(done, "disc1", "settings", None)
    runs.finish(done, "disc1", "settings", None, LOG)
    assert runs.holds(done, "disc1", "settings", None)
    assert not runs.holds(done, "disc1", "other settings", None)
    disc(monkeypatch, **{"40": "changed"})  # an entry the run never read
    assert runs.holds(done, "disc2", "settings", None)
    assert done.read_text().startswith("disc2 settings\n")  # the readers of `done` see the current disc
    for part in ("12", "boot"):
        disc(monkeypatch, **{part: "changed"})
        assert not runs.holds(done, "disc3", "settings", None), part


def test_a_run_with_an_unknown_read_is_never_carried_over(tmp_path, monkeypatch):
    done = tmp_path / "done"
    disc(monkeypatch)
    for log in (LOG + "ENTRY ?\n", ""):  # a read of no entry; a run without the hook
        runs.finish(done, "disc1", "settings", None, log)
        assert runs.holds(done, "disc1", "settings", None)
        assert not runs.holds(done, "disc2", "settings", None)
