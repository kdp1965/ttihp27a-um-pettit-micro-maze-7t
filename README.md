![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

# Micro Maze: VGA in a Tiny Tapeout micro tile

An endless maze scrolling to the left across a VGA display, from 38 flip-flops and about 180
gates in the experimental gf180mcu **micro tile** (151.20 x 66.64 um; `tiles: "micro"`, with only
`clk`, `rst_n`, `ui_in` and `uo_out`). The top module is `tt_um_pettit_micro_maze`.

![The display](docs/maze.png)

**[Open it in the VGA Playground](https://vga-playground.com/?repo=https://github.com/kdp1965/ttgf26e-um-pettit-micro-maze)**: the design running in the browser, with its Verilog beside it.

It is the maze of `10 PRINT CHR$(205.5+RND(1)); : GOTO 10`: a grid of cells, each with one of the
two diagonals. Nothing of it is stored: which diagonal a cell has is a hash of its column and its
row. It moves because the counter that says where in the picture the beam is wraps one clock
early once a frame. The inputs select the two colours, the size of the cells and one of four
mazes. [The datasheet](docs/info.md) has the details.

| | |
|---|---|
| `src/` | `tt_um_pettit_micro_maze.v`, the design |
| `tools/maze.py` | A model of the chip, clock for clock, and a frame as a PNG |
| `test/` | cocotb bench: every clock against the model (`make`, or `make GATES=yes` on the hardened netlist) |
| `fpga/` | The design on the Tiny Tapeout FPGA breakout: `make`, `make upload` |
| `harden/` | Local LibreLane harden: `make harden TAG=r1`, then `make promote RUN=runs/r1` |
| `local_build/` | The hardened GDS, LEF and netlist that the `gds` workflow publishes and prechecks |
