# Micro Maze 7T

![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

An endless maze scrolling across a VGA display, from a Tiny Tapeout micro tile, about a quarter of a
normal tile. The maze is not stored anywhere: the chip works out every pixel as the display draws
it.

![The display](docs/maze.png)

- 640 x 480 at 60 Hz, on the Tiny VGA Pmod pinout
- Four maze colors, four background colors, two cell sizes and four different mazes
- The maze repeats only after ten days
- 55 flip-flops and about 300 gates

**[Try it in your browser](https://vga-playground.com/?repo=https://github.com/kdp1965/ttihp27a-um-pettit-micro-maze-7t)**
in the VGA Playground, or **[read the datasheet](docs/info.md)** for the pins, how to run the chip
and how the maze is made.

The design uses Michael Bell's
[seven-track standard cell library](https://github.com/MichaelBell/ihp-cmos5l-7t) for IHP
sg13cmos5l. The library has not been tested in silicon, so this is not submitted as a standard micro
tile. It is one of three designs on the
[7T projects tile](https://github.com/kdp1965/ttihp27a-um-pettit-7t-projects).

## Draw a frame

The Python model of the chip saves any frame as a PNG. This draws frame 60 with the inputs at 0x2A,
which selects a yellow maze on dark green with big cells:

```
python3 tools/maze.py frame out.png 0x2a 60
```

## Simulate the hardware

The test bench needs Icarus Verilog. It compares the outputs with the Python model on every clock,
about 3.8 million in all, and takes a minute or two.

```
pip install -r test/requirements.txt
cd test
make
```

## Run it on an FPGA

The design also runs on the iCE40UP5K FPGA breakout for the Tiny Tapeout demo board. This needs the
[OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build) on your path, and `mpremote`:

```
make -C fpga upload
```

The [datasheet](docs/info.md#how-to-test) explains how to connect a monitor and start the design. On
the FPGA, enable `tt_um_pettit_micro_maze_7t` instead of the 7T projects tile.

## Harden it

The build needs a LibreLane checkout and the PDK. The comments in
[`harden/Makefile`](harden/Makefile) explain the setup.

```
make -C harden pdk                   # add the seven-track library to the PDK
make -C harden harden TAG=r1         # place and route
make -C harden gate RUN=runs/r1      # check that it fits the shared tile
make -C harden gl RUN=runs/r1        # gate-level simulation
make -C harden precheck RUN=runs/r1  # the shuttle's checks
```

The layout uses 3750 um2 of cells, 75% of the available area, and meets timing at 50 MHz, twice the
speed it needs. [`HARDEN.md`](HARDEN.md) is the full log of layout runs.

## Repository layout

| Path | Contents |
| :--- | :--- |
| `src/` | The design, `tt_um_pettit_micro_maze.v`, and its build settings |
| `docs/` | Datasheet and pictures |
| `tools/maze.py` | Python model of the chip |
| `test/` | Test bench |
| `fpga/` | FPGA breakout build |
| `harden/`, `lib/` | Layout scripts and the seven-track cell library |

Licensed under [Apache 2.0](LICENSE).
