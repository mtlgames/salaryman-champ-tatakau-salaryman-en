"""The phase 7 check and the leftover-stroke check fail on what they exist to catch.

The mutations of the phase-7 review are here. Those that need a patched archive are `slow` (one build of about a
minute); insert_check.py runs this whole file."""
import hashlib
import shutil
import struct

import pytest

import check_rom
import english
import gfx
import lz
import markers
import movie
import verify

ORIGINAL = (verify.ROOT / "work/disc/tree/TATASALA.BIN").read_bytes()


def english_fields():
    return {row["id"]: english.text(i, row) for _, i, row in markers.scripts()}


def test_write_outside_the_allowed_ranges_fails(tmp_path):
    original = verify.entries(ORIGINAL)
    spans = markers.asm_writes(len(original[165]), tmp_path)
    assert not verify.ranges(original, original, spans, tmp_path)
    built = list(original)
    built[20] = bytes([built[20][0] ^ 1]) + built[20][1:]  # code of entry 020, before its sprite list
    built[0] = bytes([built[0][0] ^ 1]) + built[0][1:]  # an entry the build never touches
    said = verify.ranges(original, built, spans, tmp_path)
    assert [p[:9] for p in said] == ["entry 000", "entry 020"], said


def test_a_hole_in_the_archive_table_fails():
    assert not verify.layout(ORIGINAL, ORIGINAL)
    slots = verify.table(ORIGINAL)
    slots = slots[:165] + [(0, 0)] + slots[165:-1]  # every later entry moves up one number
    holed = b"".join(struct.pack("<II", *slot) for slot in slots) + ORIGINAL[verify.SECTOR:]
    said = verify.layout(ORIGINAL, holed)
    assert said and said[0].startswith("table slot 165: empty"), said


def test_a_stored_line_past_the_box_fails_and_stops_the_build(tmp_path, monkeypatch):
    """Q178 with "What day" moved up a line: the paragraph, and so the lint, is unchanged."""
    values = english_fields()
    assert not english.box_problems(values, shots=False)
    rows = [row for _, _, row in markers.scripts() if row.get("question") == 178][:3]
    moved = next(n for n in (1, 2) if values[rows[n]["id"]].startswith("What day"))
    values[rows[moved - 1]["id"]] += " What day"
    values[rows[moved]["id"]] = values[rows[moved]["id"]].removeprefix("What day").strip()
    said = english.box_problems(values, shots=False)
    assert said and rows[moved - 1]["id"] in said[0], said
    monkeypatch.setattr(english, "text", lambda i, row: values[row["id"]])
    archive = tmp_path / "TATASALA.BIN"
    archive.write_bytes(ORIGINAL)
    with pytest.raises(ValueError, match="past the box"):
        english.patch(archive, shots=False)
    assert archive.read_bytes() == ORIGINAL


def test_a_substituted_movie_cache_is_not_current(tmp_path, monkeypatch):
    monkeypatch.setattr(movie, "OUT", tmp_path / "OPENING.STR")
    made = bytes(range(256)) * 16
    movie.OUT.write_bytes(made)
    movie.OUT.with_suffix(".stamp").write_text(movie.mark(made))
    assert movie.current()
    movie.OUT.write_bytes(bytes(len(made)))  # same size, other content
    assert not movie.current()
    movie.OUT.with_suffix(".stamp").write_text(movie.stamp())  # a stamp that says nothing about the output
    assert not movie.current()


def test_changed_audio_sector_fails(tmp_path):
    video, audio = bytes([1, 0, 0x08, 0] * 2) + bytes(2328), bytes([1, 1, 0x64, 1] * 2) + bytes(2328)
    for name, data in (("old", video + audio), ("good", video[:8] + b"x" + video[9:] + audio),
                       ("bad", video + audio[:8] + b"x" + audio[9:])):
        (tmp_path / name).write_bytes(data)
    assert not verify.movie(tmp_path / "old", tmp_path / "good", tmp_path / "good")
    assert "audio" in verify.movie(tmp_path / "old", tmp_path / "bad", tmp_path / "bad")[0]


def test_leftover_stroke_fails():
    rows = gfx.read_rows("text.tsv")
    assert not gfx.leftovers(rows)
    row = next(r for r in rows if (r["block"], r["sprites"]) == ("002z", "36"))
    short = {**row, "opts": "keep clear=20,14,64,29:13 rect=14,12,76,32 size=20"}  # the first try: outline left behind
    assert gfx.leftovers([short])


def test_every_script_entry_has_a_range():
    assert {entry for entry, _, _ in markers.scripts()} == {29, 165}


@pytest.fixture(scope="module")
def patched(tmp_path_factory):
    folder = tmp_path_factory.mktemp("patched")
    archive = folder / "TATASALA.BIN"
    shutil.copyfile(verify.ROOT / "work/disc/tree/TATASALA.BIN", archive)
    english.patch(archive, log=folder / "writes", shots=False)
    made, cells, _ = gfx.entries()
    spans = markers.asm_writes(len(verify.entries(ORIGINAL)[165]), folder)
    return folder, verify.entries(ORIGINAL), verify.entries(archive.read_bytes()), made["005z"], cells, spans


def test_a_damaged_unpacked_disc_is_refused(tmp_path):
    (tmp_path / "TATASALA.BIN").write_bytes(ORIGINAL[:-1] + bytes([ORIGINAL[-1] ^ 1]))
    listing = tmp_path / "tree.sha1"
    listing.write_text(f"{hashlib.sha1(ORIGINAL).hexdigest()} *{(tmp_path / 'TATASALA.BIN').as_posix()}\n")
    with pytest.raises(SystemExit, match="SHA-1"):
        check_rom.check(listing)


@pytest.mark.slow
def test_a_damaged_source_sprite_fails(patched, tmp_path):
    """The review's mutation: sprite 0 of 002z, which nothing redraws, cleared before the drawings were made."""
    _, original, built, _, _, _ = patched
    block = gfx.Block(lz.decompress(built[2])[0])
    assert not verify.untouched_sprites(original, built)
    assert block.sprites[0].pixels.any() and 0 not in gfx.covered()["002z"]
    block.sprites[0].pixels[:] = 0
    damaged = list(built)
    damaged[2] = lz.compress(block.write())
    assert verify.untouched_sprites(original, damaged) == ["002z sprite 0: changed, and no row in gfx/ redraws it"]
    # and the whole-block comparison, with the drawings decoded from the original archive
    source = tmp_path / "original.bin"
    source.write_bytes(ORIGINAL)
    made = gfx.entries(["002z"], source)[0]
    assert any(p.startswith("002z") for p in verify.text_and_art(damaged, made))


@pytest.mark.slow
def test_a_wiped_tower_map_fails(patched):
    _, original, built, block, cells, _ = patched
    assert not verify.tower(original[6], (built[6], built[5]), block, cells)
    wiped = built[5][:0xE5A0] + bytes(len(built[5]) - 0xE5A0)
    assert verify.tower(original[6], (built[6], wiped), block, cells)


@pytest.mark.slow
def test_a_tower_reference_back_at_the_old_address_fails(patched):
    _, original, built, block, cells, _ = patched
    old = built[6][:0x541C] + original[6][0x541C:0x5424] + built[6][0x5424:]
    said = verify.tower(original[6], (old, built[5]), block, cells)
    assert any("tile table reference" in p for p in said), said


@pytest.mark.slow
def test_a_missing_drawing_hook_fails(patched):
    folder, original, built, _, _, spans = patched
    assert not verify.engine(original[165], built[165], spans)
    assert not verify.written(original, built, folder / "writes", folder)
    unhooked = list(built)
    unhooked[165] = built[165][:0x4E54] + original[165][0x4E54:0x4E6C] + built[165][0x4E6C:]
    assert verify.engine(original[165], unhooked[165], spans)
    assert any("165" in p for p in verify.written(original, unhooked, folder / "writes", folder))
