"""Redrawn sprite blocks and movie frames keep the formats the game relies on (docs/re/graphics.md, movies.md)."""
import struct

import numpy as np
import pytest

import arc
import english
import gfx
import mdec
import movie


def test_original_blocks_write_back_identical():
    for name in gfx.blocks():
        data = gfx.source(name)
        assert gfx.Block(data).write() == data, name


def test_redrawn_blocks_follow_the_loader_rules():
    made, _, problems = gfx.entries()  # drawn now: work/gfx can be from an earlier build
    assert not problems
    redrawn = gfx.covered()
    for name in gfx.blocks():
        data = made[name]
        at = 0
        while data[at:at + 3] != b"EOF":  # the game steps to offset + size without aligning
            _, offset, size = struct.unpack_from("<III", data, at + 4)
            at = offset + size
            assert at < len(data) and (at % 16 == 0 or data[at:at + 3] == b"EOF"), name
        old = gfx.load(name).sprites
        for i, sprite in enumerate(gfx.Block(data).sprites):
            w, h = sprite.size
            if (w, h) == (1, 1) and i in redrawn[name] and not sprite.pixels.any():
                continue  # a glyph slot no rank uses any more
            assert (w % 4 == 0 and h % 8 == 0) or (i < len(old) and old[i].size == (w, h)), (name, i, w, h)
            assert w < 256 or name not in gfx.TITLES, f"{name} {i}: the title cards draw only its left half"


def test_every_surveyed_sprite_has_a_row():
    have = gfx.covered()
    assert not {name: left for name, ids in gfx.survey().items() if (left := ids - have.get(name, set()))}


@pytest.fixture(scope="module")
def film():
    return movie.movie()


def test_every_title_card_gets_its_own_layout_list():
    """The original list of a card places exactly the glyph sprites its block holds (phase 8 found 16 swapped)."""
    for name, (_, items) in zip(gfx.TITLES, gfx.title_lists(gfx.source("006")), strict=True):
        assert {sprite for _, _, sprite, _ in items} == set(range(4, len(gfx.load(name).sprites))), name


def test_toast_pieces_do_not_overlap():
    """The speech scene slides six pieces past, each a fixed distance behind the one before (english.SPEECH_CODE)."""
    archive = arc.ARC.read_bytes()
    offset, size = arc.table(archive)[english.SPEECH]
    code, _ = english.speech(archive[offset:offset + size])
    distance = [-struct.unpack_from("<h", code, at - english.SPEECH_AT)[0]
                for at in (0x6D500, 0x6D640, 0x6D780, 0x6D8C0, 0x6DB08)]
    sprites = gfx.Block(gfx.entries(["126z"])[0]["126z"]).sprites
    widest = [max(s.size[0] for s in sprites[first:first + 5]) for first in range(5, 35, 5)]
    assert all((a + b) / 2 + 4 <= d for a, b, d in zip(widest, widest[1:], distance)), (widest, distance)


def test_movie_frames_encode_back_identical(film):
    data, shots = film
    for n in range(5, len(shots), 150):
        raw = mdec.frame(data, shots[n])
        out = mdec.emit(*mdec.parse(raw, movie.W * movie.H // 256 * 6))
        assert out == raw[:len(out)] and not any(raw[len(out):]), n


def test_editing_a_frame_changes_only_the_masked_blocks(film):
    data, shots = film
    raw = mdec.frame(data, shots[229])
    old = movie.original(230)
    mask = np.zeros((movie.H, movie.W), bool)
    mask[64:80, 32:64] = True
    img = np.where(mask[..., None], 128, old)
    new = mdec.replace(raw, img, mask, movie.W, movie.H, len(shots[229]) * mdec.CHUNK)
    scale, before = mdec.parse(raw, 1800)
    assert mdec.parse(new, 1800)[0] == scale
    assert len(np.unique(np.nonzero((mdec.parse(new, 1800)[1] != before).any(1))[0] // 6)) <= 2


def test_every_movie_caption_has_english():
    assert all(en.strip() and en.isascii() for en in movie.rows().values())
