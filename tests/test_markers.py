"""Fast checks for the phase 5 marker layout and the parallel sprite tables."""
import struct

import arc
import cpt
import lz
import markers


def test_fields_fit_and_do_not_overlap():
    values, occupied = {}, set()
    for e, i, row in markers.scripts():
        key = row["id"]
        values[key] = value = markers.marker(i, row)
        start, size = markers.field(i, row)
        assert len(markers.encode(row, value)) < size, key
        for address in range(start, start+size):
            assert (e, address) not in occupied, key
            occupied.add((e, address))
        if row["box"] == "rank":
            assert 0x713B8 <= start+0x6B880 < start+size+0x6B880 <= 0x718A0
        if row["status"] == "format":
            assert row["jp"] == value
    assert len(values) == 1518
    assert len(set(values.values())) == 1518
    assert len(set(markers.font()[i:i+8] for i in range(0, 760, 8))) == 95
    rows = list(markers.widths(values))
    assert {key for key, *rest in rows} >= values.keys()
    assert len(set(key for key, *rest in rows)) == len(rows)
    assert all(len(en) <= {"save": 21, "choice": 26, "answer": 26}.get(group, 22)
               for _, group, _, en in rows)
    assert any(en == "[TA][R00] Quick broWWW" for _, _, _, en in rows)


def test_parallel_rank_tables():
    # Read the three overlay tables and the corresponding sprite banks independently.
    with arc.ARC.open("rb") as archive:
        directory = archive.read(2048)

        def entry(n):
            start, size = struct.unpack_from("<II", directory, 8*n)
            archive.seek(start)
            return archive.read(size)

        up, down, final = map(entry, (10, 12, 18))
        labels = [r["jp"] for _, _, r in markers.scripts() if r["box"] == "rank"]
        glyphs = {}
        for i, label in enumerate(labels):
            cells = struct.unpack_from("<5h", up, 0x238+12*i)
            assert struct.unpack_from("<5h", down, 0x21c+12*i) == cells
            for data, pointers, base in [(up, 0x1cb8, 0x238), (down, 0x152c, 0x21c)]:
                assert struct.unpack_from("<I", data, pointers+4*i)[0] == 0x6b880+base+12*i
            assert struct.unpack_from("<5h", final, 0x1af6+10*i) == tuple(
                x+4 if x >= 0 else 2 for x in cells)
            assert all(0 <= x < 179 for x in cells[:len(label)])
            assert cells[len(label):] == (-1,) * (5-len(label))
            for x, ch in zip(cells, label):
                assert glyphs.setdefault(x, ch) == ch
        assert len(glyphs) == 167

        def sprites(n, base):
            data = lz.decompress(entry(n))[0]
            start = cpt.chunks(data)["CPT"][0]
            return [data[start+off:start+off+w*h//2]
                    for w, h, _, _, off in cpt.sprites(data)[base:base+179]]

        assert sprites(11, 75) == sprites(13, 69) == sprites(19, 0)
