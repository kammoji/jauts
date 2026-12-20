#!/usr/bin/env python3
# Copyright (C) 2026 kammoji
# SPDX-License-Identifier: GPL-3.0-or-later
"""jauts - A single-player mode patch for AUTS the ultimate stress relief game

Usage: python3 jauts.py [AUTS.EXE]

Reads your own copy of AUTS.EXE (version 1.20) and writes JAUTS.EXE next to it.
The original file is not changed.
"""
import base64, hashlib, pathlib, sys, zlib

SHA1_IN, SHA1_OUT, SIZE = '@SHA_IN@', '@SHA_OUT@', @SIZE@
DATA = """
@DATA@
"""

def main():
    src = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'AUTS.EXE')
    if not src.is_file():
        sys.exit(f'{src} not found.\n{__doc__}')
    exe = src.read_bytes()
    if hashlib.sha1(exe).hexdigest() != SHA1_IN:
        sys.exit(f'{src} is not the AUTS.EXE of version 1.20 (123,936 bytes). Nothing was written.')
    out = bytearray(exe + bytes(SIZE - len(exe)))
    data, i = zlib.decompress(base64.b64decode(DATA)), 0
    while i < len(data):
        at, n = (int.from_bytes(data[i+k:i+k+4], 'little') for k in (0, 4))
        out[at:at+n] = data[i+8:i+8+n]
        i += 8 + n
    if hashlib.sha1(out).hexdigest() != SHA1_OUT:
        sys.exit('Internal error: the result is wrong. Nothing was written.')
    dst = src.with_name('JAUTS.EXE')
    dst.write_bytes(out)
    print(f'Wrote {dst}. Have fun!')

if __name__ == '__main__':
    main()
