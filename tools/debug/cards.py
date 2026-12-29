"""Memory cards for the card messages of the options menu (tools/debug/cases.tsv).

    python -X utf8 tools/debug/cards.py            writes work/saves/{empty,raw,full}.mcd
    python -X utf8 tools/debug/cards.py saved CARD  work/saves/saved.mcd from a card the game saved to (the memcard1.mcd
                                                    of a card_save run) and broken.mcd, the same with its save damaged

empty: formatted, no files; raw: never formatted; full: all 15 blocks taken by other games' files.
"""
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "work/saves"
FRAME, BLOCK = 128, 8192


def frame(*parts):
    data = bytearray(b"".join(parts).ljust(FRAME, b"\0"))
    for b in data[:-1]:
        data[-1] ^= b
    return bytes(data)


def card(files=0):
    """A formatted card whose first `files` blocks hold one-block files of nobody's game."""
    head = [frame(b"MC")]
    for i in range(15):
        if i < files:
            head.append(frame(b"\x51\0\0\0", (BLOCK).to_bytes(4, "little"), b"\xff\xff", b"BASLUS-00000FILE%02d" % i))
        else:
            head.append(frame(b"\xa0\0\0\0", bytes(4), b"\xff\xff"))
    head += [frame(b"\xff\xff\xff\xff", bytes(4), b"\xff\xff")] * 20
    head += [bytes(FRAME)] * 27 + [frame(b"MC")]
    data = b"".join(head)
    assert len(data) == BLOCK
    return data + bytes(15 * BLOCK)


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    if argv[:1] == ["saved"] and len(argv) == 2:
        data = Path(argv[1]).read_bytes()
        assert len(data) == 16 * BLOCK and data[FRAME + 10:FRAME + 30] == b"BISLPM-86820TATASALA", "no save of the game here"
        (OUT / "saved.mcd").write_bytes(data)
        broken = bytearray(data)
        for i in range(BLOCK + 4 * FRAME, 2 * BLOCK):  # behind the title frame and the icon
            broken[i] ^= 0x5A
        (OUT / "broken.mcd").write_bytes(broken)
        return
    if argv:
        sys.exit(__doc__)
    (OUT / "empty.mcd").write_bytes(card())
    (OUT / "full.mcd").write_bytes(card(15))
    (OUT / "raw.mcd").write_bytes(bytes(16 * BLOCK))


if __name__ == "__main__":
    main(sys.argv[1:])
