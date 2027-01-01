# Micro Maze in the 7T library: VGA from a Tiny Tapeout micro tile

![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

An endless maze scrolling to the left across a VGA display, from 55 flip-flops and about 300
gates in a Tiny Tapeout micro tile, 86.40 x 68.04 um of IHP sg13cmos5l. This repository is the
[ttgf26e Micro Maze](https://github.com/kdp1965/ttgf26e-um-pettit-micro-maze) hardened in
[Michael Bell's seven-track standard cell library](https://github.com/MichaelBell/ihp-cmos5l-7t)
(`sg13cmos5l7t`) instead of the PDK's cells, with a block LFSR and a second mixing round added
on 2026-12-30. It is the third 7T design of the
[7T projects tile](https://github.com/kdp1965/ttihp27a-um-pettit-7t-projects), which carries it
in its lower right micro slot under select code 00. Nothing here is submitted on its own.

![The display](docs/maze.png)

The maze is the one of `10 PRINT CHR$(205.5+RND(1)); : GOTO 10`, a grid of cells that each show
one of the two diagonals. Nothing of it is stored. Which diagonal a cell shows is a hash of its
column, its row and the block of the strip it belongs to, and a 16-bit LFSR names the block and
steps once the picture has scrolled through, so the strip repeats only after ten days. The
picture moves because the counter that tracks the beam's place in it wraps one clock early once
a frame. The inputs select the two colours, the size of the cells and one of four mazes.
[The datasheet](docs/info.md) describes the hash, the scrolling, the block, the timing and the
pins.

**[Open the gf180mcu version in the VGA Playground](https://vga-playground.com/?repo=https://github.com/kdp1965/ttgf26e-um-pettit-micro-maze)**:
the ttgf26e design running in the browser, with its Verilog beside it. That version hashes the
column and the row only, once, so its maze repeats every 13 seconds and shows the chevrons the
second mixing round removed.

## The 7T port

The design is synchronous with a synchronous reset, so nothing had to change for the library.
The port is a matter of the flow:

- The directory `lib/` holds the sg13cmos5l7t library as its Build SCL workflow published it.
- The target `make -C harden pdk` overlays the library on the shuttle's PDK in `pdk/`.
- The script `harden/def_template_7t.py` rebuilds the micro tile's floorplan template on the
  library's seven-track rows.
- The Makefile in `harden/` runs LibreLane with `--manual-pdk --scl sg13cmos5l7t`, the way the
  MicroCPU and ADPCM ports are built.

The recipe in `src/config.json` is ABC's area strategy, a placement density of 80%, a 20 ns
clock, a hold uncertainty of 0.05 ns in the SDC, no delay cells, a one-cluster clock tree and no
clock non-default rule. The t2 run, the macro the projects tile carries:

| Measure | Value | Notes |
| :------------------ | :------------------------------------ | :---------------------------------------------- |
| Synthesized | 354 cells, 3448 um2 | 55 flip-flops |
| After the flow | 417 cells, 3750 um2 | 75.3% of the 4979 um2 core |
| Router | 111, 94, 68, 0 violations | Four iterations |
| Hold / setup slack | +0.133 ns / +10.6 ns | Fast corner / slow corner at 20 ns |
| Checks | signoff counts 0, precheck passed | The container's pin and strap check OK |
| Gate level | 0 mismatches over six frames | Two power-up seeds |

The log `HARDEN.md` records the runs, including the measurements behind the block LFSR and the
second mixing round.

## Building and testing

1. Running `make -C test` simulates the RTL with the cocotb bench: every clock of the outputs
   against the model in `tools/maze.py` for six frames, then the block step across the LFSR's
   first step.
2. Running `make -C test GATES=yes` puts the same first test on a hardened netlist copied to
   `test/gate_level_netlist.v`, with the library's Verilog models and pseudo-random power-up
   values from `GL_INIT_SEED`.
3. Running `make -C fpga` builds the design for the Tiny Tapeout FPGA breakout (iCE40UP5K, the
   FabricFox pinout) with the OSS CAD Suite, and `make -C fpga upload PORT=<port>` copies the
   bitstream to the board.
4. Running `make -C harden harden TAG=<tag>` hardens the design locally in the LibreLane dev
   shell. The targets `gate`, `gl` and `precheck` of the same Makefile, with `RUN=runs/<tag>`,
   run the container's micro tile check, the gate-level bench on the run's netlist, and the
   shuttle's precheck.

The gds workflow runs the harden on a GitHub runner in the shell of `flake.nix` and publishes
the run through `custom_gds`; the docs, test and fpga workflows run the other three steps.

## Repository layout

| Path | Contents |
| :------------ | :----------------------------------------------------------------------------- |
| `src/` | `tt_um_pettit_micro_maze.v`, the design (module `tt_um_pettit_micro_maze_7t`), its LibreLane configuration and SDC |
| `docs/` | The datasheet `info.md` and its pictures |
| `tools/maze.py` | The clock-for-clock model of the chip, and a frame as a PNG |
| `test/` | The cocotb bench, at RTL and at gate level |
| `fpga/` | The FPGA breakout's top, pin file and Makefile |
| `harden/` | The local LibreLane flow with the 7T library, and its runs |
| `lib/` | The sg13cmos5l7t library as published |
| `HARDEN.md` | The harden log |
