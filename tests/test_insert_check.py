"""The phase 7 check and the leftover-stroke check fail on what they exist to catch."""
import gfx
import insert_check
import markers


def test_write_outside_the_allowed_ranges_fails(tmp_path):
    original = insert_check.entries(insert_check.ROOT / "work/disc/tree/TATASALA.BIN")
    assert not insert_check.archive(original, original, tmp_path)
    built = list(original)
    built[20] = bytes([built[20][0] ^ 1]) + built[20][1:]  # code of entry 020, before its sprite list
    built[0] = bytes([built[0][0] ^ 1]) + built[0][1:]  # an entry the build never touches
    said = insert_check.archive(original, built, tmp_path)
    assert [p[:9] for p in said] == ["entry 000", "entry 020"], said


def test_changed_audio_sector_fails(tmp_path):
    video, audio = bytes([1, 0, 0x08, 0] * 2) + bytes(2328), bytes([1, 1, 0x64, 1] * 2) + bytes(2328)
    for name, data in (("old", video + audio), ("good", video[:8] + b"x" + video[9:] + audio),
                       ("bad", video + audio[:8] + b"x" + audio[9:])):
        (tmp_path / name).write_bytes(data)
    assert not insert_check.movie(tmp_path / "old", tmp_path / "good", tmp_path / "good")
    assert "audio" in insert_check.movie(tmp_path / "old", tmp_path / "bad", tmp_path / "bad")[0]


def test_leftover_stroke_fails():
    rows = gfx.read_rows("text.tsv")
    assert not gfx.leftovers(rows)
    row = next(r for r in rows if (r["block"], r["sprites"]) == ("002z", "36"))
    short = {**row, "opts": "keep clear=20,14,64,29:13 rect=14,12,76,32 size=20"}  # the first try: outline left behind
    assert gfx.leftovers([short])


def test_every_script_entry_has_a_range():
    assert {entry for entry, _, _ in markers.scripts()} == {29, 165}
