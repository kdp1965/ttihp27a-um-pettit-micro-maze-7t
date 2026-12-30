#!/usr/bin/env python3
# SPDX-FileCopyrightText: © 2026 Ken Pettit
# SPDX-License-Identifier: Apache-2.0
"""Micro Maze: the reference model of src/tt_um_pettit_micro_maze.v, clock
for clock, and pictures of it (the 7T port's design: the block LFSR and the
two-round hash of 2026-12-30).

    maze.py frame out.png [ui] [frames]   the visible picture after so many frames, in its colours
"""
import struct
import sys
import zlib

M = (1 << 11) - 1


def rol(w, k):
    return ((w << k) | (w >> (11 - k))) & M


LFSR0 = 0xACE1                       # the block LFSR at reset


def lfsr_next(s):
    """one step of the 16-bit block LFSR (x^16 + x^14 + x^13 + x^11 + 1)"""
    fb = (s >> 15 ^ s >> 13 ^ s >> 12 ^ s >> 10) & 1
    return (s << 1 | fb) & 0xFFFF


def slash(col, row, seed=0, blk=0):
    """which diagonal the cell has: 1 is /, 0 is \\; blk is the block's low 11 LFSR bits"""
    s0, s1 = seed & 1, seed >> 1
    x = (row << 6 | col) ^ (s1 << 10 | s0 << 5 | s1 << 1 | s0) ^ (blk & M)
    y = x ^ (rol(x, 7) | rol(x, 8)) ^ rol(x, 2)
    z = y ^ (rol(y, 1) & rol(y, 7))
    b = [z >> i & 1 for i in range(11)]
    return b[5] ^ (b[3] & b[9]) ^ ((b[6] | b[10]) & b[2]) ^ (b[8] & b[7])


def pixel(px, py, ui=0, blk=0):
    """1 where the picture has a line"""
    big = ui >> 5 & 1
    if big:
        col, row, u, v = px >> 4 & ~1, py >> 4 & ~1, px >> 2 & 7, py >> 2 & 7
    else:
        col, row, u, v = px >> 4, py >> 4, px >> 1 & 7, py >> 1 & 7
    a = 7 - u if slash(col, row, ui >> 6, blk) else u
    return 1 if (a - v) & 7 < 2 else 0


FG = ((1, 1, 3), (3, 3, 3), (3, 3, 0), (0, 3, 0))   # ui_in[1:0]: light blue, white, yellow, green
BG = ((0, 0, 2), (0, 0, 0), (0, 1, 0), (1, 0, 0))   # ui_in[3:2]: blue, black, dark green, dark red


class Model:
    """uo_out for every clock"""

    def __init__(self):
        self.reset()

    def reset(self):
        self.hc = self.vc = self.px = 0
        self.wrapped = 0                 # px wrapped in this line: the next block from here on
        self.lfsr = LFSR0
        self.out = 0

    def step(self, ui=0):
        """one rising edge with ui_in = ui; returns uo_out after it"""
        hold = ui >> 4 & 1
        hc, vc, px = self.hc, self.vc, self.px
        h_end, v_end = hc == 799, vc == 524
        vs_n = 0 if vc in (490, 491) else 1
        hs_n = 0 if 656 <= hc < 752 else 1
        blk = lfsr_next(self.lfsr) if self.wrapped else self.lfsr
        r = g = b = 0
        if hc < 640 and vc < 480:
            r, g, b = FG[ui & 3] if pixel(px, vc & 511, ui, blk) else BG[ui >> 2 & 3]
        self.out = (hs_n << 7 | (b & 1) << 6 | (g & 1) << 5 | (r & 1) << 4 | vs_n << 3
                    | (b >> 1) << 2 | (g >> 1) << 1 | r >> 1)

        px_wrap = px == 799 or (px == 798 and v_end and not hold)
        self.hc = 0 if h_end else hc + 1
        if h_end:
            self.vc = 0 if v_end else vc + 1
        self.px = 0 if px_wrap else px + 1
        if px_wrap and h_end and self.wrapped:      # the line that wrapped twice: the next block
            self.lfsr = lfsr_next(self.lfsr)
        self.wrapped = 0 if h_end else 1 if px_wrap else self.wrapped
        return self.out


def png(path, rows):
    """rows of (r, g, b), each 0..3, as an 8-bit RGB PNG"""
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\0" + bytes(c * 85 for p in r for c in p) for r in rows)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def frame(n, ui=0):
    """the 640 x 480 picture of frame n (0 is the first after reset), as rows of 0/1
    (1: the maze's colour).  Stepping the model for n frames gives the same.  The
    picture moves a pixel a frame and has scrolled through after 799 (the last line of
    the frame that starts at 798 wraps twice): then the LFSR has stepped and the whole
    picture is the next block; before that, the pixels past the wrap are."""
    dx = 0 if ui >> 4 & 1 else n
    lfsr = LFSR0
    for _ in range(dx // 799):
        lfsr = lfsr_next(lfsr)
    p0, nxt = dx % 799, lfsr_next(lfsr)
    return [[pixel((x + p0) % 800, y, ui, nxt if x + p0 >= 800 else lfsr) for x in range(640)] for y in range(480)]


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "frame":
        ui = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0
        n = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        fg, bg = FG[ui & 3], BG[ui >> 2 & 3]
        png(sys.argv[2], [[fg if p else bg for p in r] for r in frame(n, ui)])
    else:
        sys.exit(__doc__)
