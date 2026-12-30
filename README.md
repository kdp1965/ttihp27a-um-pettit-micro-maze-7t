# Micro Maze against the sg13cmos5l7t library

The [ttgf26e Micro Maze micro tile](https://github.com/kdp1965/ttgf26e-um-pettit-micro-maze)
hardened on IHP sg13cmos5l in [Michael Bell's seven-track standard cell
library](https://github.com/MichaelBell/ihp-cmos5l-7t) instead of the PDK's cells, as the
third 7T design of Ken's 7T projects tile
([ttihp27a-um-pettit-7t-projects](https://github.com/kdp1965/ttihp27a-um-pettit-7t-projects):
its lower right micro slot, selected with `uio_in[7:6]` = 00). The design synthesizes to
2223 um2 in the 7T cells, 45% of the micro tile's core. The library is in `lib/` as its
Build SCL workflow published it; `make -C harden pdk` overlays it on the shuttle's PDK, the
micro tile's floorplan template is rebuilt on the library's CoreSite7T rows
(`harden/def_template_7t.py`) and `harden/Makefile` runs LibreLane with `--manual-pdk --scl
sg13cmos5l7t`, the MicroCPU and ADPCM ports' way. The pins and the tests are the ttgf26e repository's, the top module renamed
`tt_um_pettit_micro_maze_7t`; the design has a block LFSR and a second mixing round since
2026-12-30 (below); HARDEN.md is the log. Nothing here is submitted on its own: the projects tile carries it.

---

![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

# Micro Maze: VGA in a Tiny Tapeout micro tile

An endless maze scrolling to the left across a VGA display, from 38 flip-flops and about 180
gates in a Tiny Tapeout **micro tile** (`tiles: "micro"`, with only `clk`, `rst_n`, `ui_in` and
`uo_out`): here 86.40 x 68.04 um of IHP sg13cmos5l in the seven-track cells. The top module is
`tt_um_pettit_micro_maze_7t`.

![The display](docs/maze.png)

**[Open it in the VGA Playground](https://vga-playground.com/?repo=https://github.com/kdp1965/ttgf26e-um-pettit-micro-maze)**: the design running in the browser, with its Verilog beside it.

It is the maze of `10 PRINT CHR$(205.5+RND(1)); : GOTO 10`: a grid of cells, each with one of the
two diagonals. Nothing of it is stored: which diagonal a cell has is a hash of its column, its
row and the block of the strip the column is in, named by a 16-bit LFSR that steps once the
picture has scrolled through (the strip repeats after ten days). It moves because the counter
that says where in the picture the beam is wraps one clock early once a frame. The inputs select
the two colours, the size of the cells and one of four mazes. [The datasheet](docs/info.md) has
the details. The gf180mcu design hashed the column and the row only, once: its maze repeated
every 13 seconds and was all chevrons; the block LFSR and a second mixing round came with the 7T
port (2026-12-30).

| | |
|---|---|
| `src/` | `tt_um_pettit_micro_maze.v`, the design |
| `tools/maze.py` | A model of the chip, clock for clock, and a frame as a PNG |
| `test/` | cocotb bench: every clock against the model (`make`, or `make GATES=yes` on the hardened netlist) |
| `fpga/` | The design on the Tiny Tapeout FPGA breakout: `make`, `make upload` |
| `harden/` | Local LibreLane harden with the 7T library: `make pdk`, `make harden TAG=t1`, `make gate RUN=runs/t1` (the container's check), `make gl RUN=runs/t1`, `make precheck RUN=runs/t1` |
| `lib/` | The sg13cmos5l7t library as published |
