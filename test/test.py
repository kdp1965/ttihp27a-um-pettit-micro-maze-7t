# SPDX-FileCopyrightText: © 2026 Ken Pettit
# SPDX-License-Identifier: Apache-2.0
"""Every clock of uo_out against tools/maze.py's model: two frames and a
little more (the picture moves at the end of a frame), then a frame and more
in other colours with big cells, a frame held, and two frames of the other
mazes and colours, then the VGA timing.  Then, at RTL, the block step: the
counters set to the frame that starts at pixel 797 (the 798th frame after
reset) and three frames checked, over the line that wraps twice and the LFSR
step; at gate level the registers have no names, and the step is 336 million
clocks away."""
import os
import random
import sys

import cocotb
from cocotb.clock import Clock
from cocotb.handle import HierarchyObject
from cocotb.triggers import ClockCycles, FallingEdge, Timer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import maze  # noqa: E402

FRAME = 800 * 525


async def init_flops(dut):
    """Gate level: every flop of the netlist still X gets a pseudo-random power-up value
    (GL_INIT_SEED, default 1; 0 = all zeros), a nanosecond before the first clock edge.  A
    synchronous reset that ABC folds into a flop's own cone (D = q & !q under reset) never
    clears X in four-state simulation, although every real power-up value does: the
    TTLC-lite's fetch counter stayed X forever (ttihp27a-um-pettit-7t-projects, HARDEN.md),
    and a bench that passes without this does so by the luck of its logic's shape.  The 7T
    cells' `reg Q` takes the deposit and so does the PDK cells' UDP-driven Q (the PDK shmoo's
    34 flops, s3); at RTL there is no Q pin and nothing happens.  Idempotent: a flop that
    already has a value is left alone."""
    if os.environ.get("GATES") != "yes":
        return
    seed = int(os.environ.get("GL_INIT_SEED", "1"))
    rnd = random.Random(seed)
    n = 0

    def walk(h):
        nonlocal n
        for c in h:
            try:
                q = c.Q
            except AttributeError:
                if isinstance(c, HierarchyObject):
                    walk(c)                 # a sub-tile of a container
                continue
            try:
                if not q.value.is_resolvable:
                    q.value = rnd.getrandbits(1) if seed else 0
                    n += 1
            except Exception:
                pass

    walk(dut.user_project)
    if n:
        await Timer(1, unit="ns")       # the values settle through the logic before the first edge
        dut._log.info("gate level: %d flops initialized (seed %d)", n, seed)


@cocotb.test()
async def test_maze(dut):
    dut.ui_in.value = 0
    dut.rst_n.value = 0
    await init_flops(dut)               # gate level: the netlist's power-up values
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())
    await ClockCycles(dut.clk, 5)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1

    m = maze.Model()
    bad = 0
    n = 0
    hs = []                      # clocks at which HSYNC and VSYNC fall
    vs = []
    last = 0x88
    lit = 0
    for ui, clocks in ((0, 2 * FRAME + 5000), (0x25, FRAME + 3000), (0x1B, FRAME), (0x4E, FRAME), (0x86, FRAME + 5000)):
        dut.ui_in.value = ui
        for _ in range(clocks):
            await FallingEdge(dut.clk)
            want = m.step(ui)
            got = int(dut.uo_out.value)
            if got != want:
                bad += 1
                if bad <= 10:
                    dut._log.error("clock %d: uo_out %02x, model %02x" % (n, got, want))
            if last & 0x80 and not got & 0x80:
                hs.append(n)
            if last & 0x08 and not got & 0x08:
                vs.append(n)
            lit += 1 if got & 0x77 else 0
            last = got
            n += 1
    dut._log.info("%d clocks checked, %d mismatches; %d pixels not black" % (n, bad, lit))
    assert bad == 0
    # the timing: a line is 800 clocks and a frame 525 lines, whatever the picture does
    assert len(hs) > 1500 and all(b - a == 800 for a, b in zip(hs, hs[1:])), "HSYNC period"
    assert len(vs) >= 3 and all(b - a == FRAME for a, b in zip(vs, vs[1:])), "VSYNC period"
    assert lit > 100000


async def run_frames(dut, m, settings, log):
    """every clock against the model, as test_maze: returns (clocks, mismatches)"""
    bad = n = 0
    for ui, clocks in settings:
        dut.ui_in.value = ui
        for _ in range(clocks):
            await FallingEdge(dut.clk)
            want = m.step(ui)
            got = int(dut.uo_out.value)
            if got != want:
                bad += 1
                if bad <= 10:
                    log.error("clock %d: uo_out %02x, model %02x" % (n, got, want))
            n += 1
    return n, bad


@cocotb.test(skip=os.environ.get("GATES") == "yes")
async def test_block_step(dut):
    dut.ui_in.value = 0
    dut.rst_n.value = 0
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())
    await ClockCycles(dut.clk, 5)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1
    await FallingEdge(dut.clk)
    # the state at the start of the frame whose first pixel is 797: two frames on, the
    # last line wraps twice and the LFSR steps; the model set the same way
    m = maze.Model()
    dut.user_project.hc.value = 0
    dut.user_project.vc.value = 0
    dut.user_project.px.value = 797
    dut.user_project.wrapped.value = 0
    m.hc = m.vc = 0
    m.px = 797
    m.wrapped = 0
    lfsr0 = int(dut.user_project.lfsr.value)
    assert lfsr0 == maze.LFSR0 and m.lfsr == maze.LFSR0
    n, bad = await run_frames(dut, m, ((0, 3 * FRAME + 1000), (0x25, 2000)), dut._log)
    dut._log.info("%d clocks over the block step: %d mismatches; LFSR %04x -> %04x" % (n, bad, lfsr0, int(dut.user_project.lfsr.value)))
    assert bad == 0
    assert int(dut.user_project.lfsr.value) == maze.lfsr_next(maze.LFSR0), "the LFSR did not step once"
    assert int(dut.user_project.px.value) != 797
