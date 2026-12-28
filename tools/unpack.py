"""Unpack TATASALA.BIN into work/unpacked/<entry>.bin (LZ blocks decompressed, others as stored)."""
from pathlib import Path

import arc
import lz

OUT = Path(__file__).resolve().parent.parent / "work/unpacked"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    packed = 0
    for name, _, blob in arc.walk(arc.ARC.read_bytes()):
        try:
            blob, _used = lz.decompress(blob)
            packed += 1
            name += "z"
        except ValueError:
            pass
        (OUT / f"{name}.bin").write_bytes(blob)
    print(f"{OUT}: {packed} decompressed")


if __name__ == "__main__":
    main()
