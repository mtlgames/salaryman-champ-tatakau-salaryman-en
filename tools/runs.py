"""Which emulator runs still hold for a new build? Used by tools/tour.py and tools/quiztour.py.

A run's `done` file has two lines: the disc's SHA-1 and the settings, then the archive entries the run read with the
hash of their bytes and of the program (tools/debug/entries.lua logs the reads). On another disc the run is kept, and its
first line rewritten, only if the settings are the same and all of those bytes are too: the game was given the same
data, so it would show the same screens. Only the opening movie and the audio are not looked at.
"""
import hashlib
import re
import struct
from functools import lru_cache

import numpy as np

from extract import ARCHIVE_LBA

BOOT = 23  # first sector after the directory: SYSTEM.CNF and the program lie from here to the archive


@lru_cache(maxsize=4)
def contents(track):
    """{entry: SHA-1 of its bytes, "boot": of the program} of a disc image."""
    sectors = np.memmap(track, np.uint8, "r")
    sectors = sectors[:len(sectors) // 2352 * 2352].reshape(-1, 2352)

    def read(first, count):
        return sectors[first:first + count, 24:24 + 2048].tobytes()
    head = read(ARCHIVE_LBA, 1)
    out = {"boot": hashlib.sha1(read(BOOT, ARCHIVE_LBA - BOOT)).hexdigest()}
    for n in range(struct.unpack_from("<I", head)[0] // 8):
        offset, size = struct.unpack_from("<II", head, 8 * n)
        if size:
            out[str(n)] = hashlib.sha1(read(ARCHIVE_LBA + offset // 2048, -(-size // 2048))[:size]).hexdigest()
    return out


def inputs(track, entries):
    """The second line of `done` for a disc, or None when it lacks one of the entries."""
    have = contents(track)
    if any(e not in have for e in entries):
        return None
    total = hashlib.sha1("".join([have["boot"], *(have[e] for e in entries)]).encode()).hexdigest()
    return f"{total} {','.join(entries)}"


def holds(done, disc, settings, track):
    """Is this run good for the disc? Rewrites the first line when it is carried over."""
    if not done.exists():
        return False
    first, _, read = done.read_text().partition("\n")
    if first == f"{disc} {settings}":
        return True
    if not read or first.partition(" ")[2] != settings or inputs(track, read.split()[1].split(",")) != read:
        return False
    done.write_text(f"{disc} {settings}\n{read}")
    return True


def finish(done, disc, settings, track, log):
    """Write `done` after a good run."""
    entries = [e for e in re.findall(r"^ENTRY (\S+)", log, re.M) if e != "table"]
    read = inputs(track, sorted(entries, key=lambda e: (len(e), e))) if entries else None
    done.write_text(f"{disc} {settings}" + (f"\n{read}" if read else ""))
