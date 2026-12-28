"""Redrawn sprite blocks and movie frames keep the formats the game relies on (docs/re/graphics.md, movies.md)."""
import struct

import numpy as np
import pytest

import gfx
import mdec
import movie


def test_original_blocks_write_back_identical():
    for name in gfx.blocks():
        data = (gfx.UNPACKED / f"{name}.bin").read_bytes()
        assert gfx.Block(data).write() == data, name


def test_redrawn_blocks_follow_the_loader_rules():
    names = [p.stem for p in gfx.OUT.glob("*z.bin")]
    assert len(names) == len(gfx.blocks()), "run tools/gfx.py build"
    redrawn = gfx.covered()
    for name in names:
        data = (gfx.OUT / f"{name}.bin").read_bytes()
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


def test_every_surveyed_sprite_has_a_row():
    have = gfx.covered()
    assert not {name: left for name, ids in gfx.survey().items() if (left := ids - have.get(name, set()))}


@pytest.fixture(scope="module")
def film():
    return movie.movie()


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
