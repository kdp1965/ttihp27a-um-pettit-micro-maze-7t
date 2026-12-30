<!---
This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.
-->

## How it works

Micro Maze fills a VGA display with an endless maze that scrolls to the left, the way the ground
does in a side-scrolling game. It is a Tiny Tapeout **micro tile**: 86.40 x 68.04 um of IHP
sg13cmos5l, a quarter of a 1x1 tile, with only `clk`, `rst_n`, `ui_in` and `uo_out`, hardened in
Michael Bell's seven-track standard cell library (`sg13cmos5l7t`) - the gf180mcu design of
ttgf26e unchanged. The whole design is 38 flip-flops and about 180 gates, 2223 um2 of the 7T
cells. On the chip it is the lower right micro slot of the 7T projects tile
([ttihp27a-um-pettit-7t-projects](https://github.com/kdp1965/ttihp27a-um-pettit-7t-projects)),
selected with `uio_in[7:6]` = 00.

![The display](maze.png)

The maze is the one of the one-line BASIC program of the Commodore 64,

    10 PRINT CHR$(205.5+RND(1)); : GOTO 10

a grid of cells, each with one of the two diagonals, chosen at random. Here nothing of it is
stored: which diagonal a cell has is a hash of its column, its row and the block of the strip the
column is in. The 11 bits of the cell's place, with the block's bits exclusive-ored in, are mixed
twice (each bit with the OR of two others and a third, by exclusive-or, then each bit with the
AND of two others), and four small products of the result are added up. The same cell gives the
same diagonal in every frame, so the picture is steady, and two more inputs to the hash select
one of four mazes.

The picture is 800 pixels wide and scrolls to the left; what comes in from the right is the next
block of the strip. A 16-bit LFSR names the block: it steps once the whole picture has scrolled
through (every 799 frames, 13 seconds), and within a line the pixels past the picture's wrap are
hashed with its next state, so the new block grows in from the right with no seam. The strip
repeats after 65535 blocks, ten days at 60 Hz. The gf180mcu design (ttgf26e) mixed the place
once and had no block: its maze repeated every 13 seconds and, a quadratic function of the place,
had cells four rows apart agreeing 70% of the time, chevrons all over. With the second mixing
round the agreement at every lag up to six cells is within 0.07 of a coin's, for every value of
the block (the search of 2026-12-30, `tools/`).

A cell is 16 x 16 pixels: 8 x 8 squares of 2 x 2 pixels, with a diagonal two squares thick.
With `ui[5]` high the cells are 32 x 32 pixels.

![Big cells, yellow on dark green](maze-big.png)

The display is 640 x 480 at 60 Hz. Two 10-bit counters make the timing. A third, `px`, says where
in the picture the beam is: the picture is 800 pixels wide (50 columns of cells), so `px`
counts the 800 clocks of a line just as the horizontal counter does. Once a frame, in the last
line of the vertical blanking, `px` wraps one clock early, and from then on the picture is a
pixel further to the left: 60 pixels a second, with no position register and no adder. The maze
does not move up or down, so the line counter is the row. A flop remembers that `px` wrapped in
this line (the pixels from there on are the next block's), and the LFSR steps on the line that
wraps twice: the last line of the frame that starts at pixel 798.

## How to test

Select the tile (`uio_in[7:6]` = 00 on the 7T projects tile), connect a
[Tiny VGA Pmod](https://github.com/mole99/tiny-vga) to the output port and a monitor to it. Set
the clock to 25.175 MHz (25 MHz works on most monitors) and release reset. With all inputs
low the maze is light blue on blue, in cells of 16 x 16 pixels, and scrolls to the left.

| Input | |
|---|---|
| `ui[1:0]` | the colour of the maze: 0 light blue, 1 white, 2 yellow, 3 green |
| `ui[3:2]` | the colour behind it: 0 blue, 1 black, 2 dark green, 3 dark red |
| `ui[4]` | high: the maze stands still |
| `ui[5]` | high: cells of 32 x 32 pixels |
| `ui[7:6]` | one of four mazes |

The big cells are the even columns and rows of the small maze at twice the size.

`test/` compares every clock of the outputs with a model (`tools/maze.py`) for six frames, at
RTL and on the hardened netlist, and at RTL three more frames over the block step with the
counters set to the frame that starts at pixel 797. `python3 tools/maze.py frame out.png 0x2a 60` draws frame 60
with `ui_in` = 0x2a.

## External hardware

A Tiny VGA Pmod and a VGA monitor.
