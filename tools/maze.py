#!/usr/bin/env python3
# SPDX-FileCopyrightText: © 2026 Ken Pettit
# SPDX-License-Identifier: Apache-2.0
"""Micro Maze: the reference model of src/tt_um_pettit_micro_maze.v, clock
for clock, and pictures of it.

    maze.py frame out.png [ui] [frames]   the visible picture after so many frames, in its colours
"""
import struct
import sys
import zlib

M = (1 << 11) - 1


def rol(w, k):
    return ((w << k) | (w >> (11 - k))) & M


def slash(col, row, seed=0):
    """which diagonal the cell has: 1 is /, 0 is \\"""
    s0, s1 = seed & 1, seed >> 1
    x = (row << 6 | col) ^ (s1 << 10 | s0 << 5 | s1 << 1 | s0)
    y = x ^ (rol(x, 1) | rol(x, 4)) ^ rol(x, 7)
    b = [y >> i & 1 for i in range(11)]
    return b[3] ^ (b[0] & b[5]) ^ ((b[2] | b[9]) & b[6]) ^ (b[10] & b[7])


def pixel(px, py, ui=0):
    """1 where the picture has a line"""
    big = ui >> 5 & 1
    if big:
        col, row, u, v = px >> 4 & ~1, py >> 4 & ~1, px >> 2 & 7, py >> 2 & 7
    else:
        col, row, u, v = px >> 4, py >> 4, px >> 1 & 7, py >> 1 & 7
    a = 7 - u if slash(col, row, ui >> 6) else u
    return 1 if (a - v) & 7 < 2 else 0


FG = ((1, 1, 3), (3, 3, 3), (3, 3, 0), (0, 3, 0))   # ui_in[1:0]: light blue, white, yellow, green
BG = ((0, 0, 2), (0, 0, 0), (0, 1, 0), (1, 0, 0))   # ui_in[3:2]: blue, black, dark green, dark red


class Model:
    """uo_out for every clock"""

    def __init__(self):
        self.reset()

    def reset(self):
        self.hc = self.vc = self.px = 0
        self.out = 0

    def step(self, ui=0):
        """one rising edge with ui_in = ui; returns uo_out after it"""
        hold = ui >> 4 & 1
        hc, vc, px = self.hc, self.vc, self.px
        h_end, v_end = hc == 799, vc == 524
        vs_n = 0 if vc in (490, 491) else 1
        hs_n = 0 if 656 <= hc < 752 else 1
        r = g = b = 0
        if hc < 640 and vc < 480:
            r, g, b = FG[ui & 3] if pixel(px, vc & 511, ui) else BG[ui >> 2 & 3]
        self.out = (hs_n << 7 | (b & 1) << 6 | (g & 1) << 5 | (r & 1) << 4 | vs_n << 3
                    | (b >> 1) << 2 | (g >> 1) << 1 | r >> 1)

        px_wrap = px == 799 or (px == 798 and v_end and not hold)
        self.hc = 0 if h_end else hc + 1
        if h_end:
            self.vc = 0 if v_end else vc + 1
        self.px = 0 if px_wrap else px + 1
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
    (1: the maze's colour).  Stepping the model for n frames gives the same."""
    dx = 0 if ui >> 4 & 1 else n
    return [[pixel((x + dx) % 800, y, ui) for x in range(640)] for y in range(480)]


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "frame":
        ui = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0
        n = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        fg, bg = FG[ui & 3], BG[ui >> 2 & 3]
        png(sys.argv[2], [[fg if p else bg for p in r] for r in frame(n, ui)])
    else:
        sys.exit(__doc__)
