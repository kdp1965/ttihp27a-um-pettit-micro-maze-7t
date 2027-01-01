<!---
This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.
-->

## How it works

Micro Maze fills a VGA display with an endless maze that scrolls to the left, the way the ground
does in a side-scrolling game. The maze is the one drawn by the one-line BASIC program of the
Commodore 64, a grid of cells that each show one of the two diagonals:

    10 PRINT CHR$(205.5+RND(1)); : GOTO 10

The design is a Tiny Tapeout micro tile, 86.40 x 68.04 um of IHP sg13cmos5l, a quarter of a 1x1
tile, with only a clock, a reset, eight inputs and eight outputs. It is hardened in Michael
Bell's seven-track standard cell library, `sg13cmos5l7t`
([ihp-cmos5l-7t](https://github.com/MichaelBell/ihp-cmos5l-7t)). On the chip it occupies the
lower right micro slot of the
[7T projects tile](https://github.com/kdp1965/ttihp27a-um-pettit-7t-projects), which connects
it to the pins when its select code is 00. It is the gf180mcu Micro Maze of ttgf26e with two
additions: a 16-bit LFSR that names each 800-pixel block of the strip, and a second mixing
round in the hash.

![The display](maze.png)

Nothing of the maze is stored. The design consists of:

- Two 10-bit counters for the VGA timing, one for the pixel within the line and one for the
  line within the frame.
- A third 10-bit counter, `px`, that says where in the 800-pixel picture the beam is, and
  whose early wrap once a frame is what scrolls the picture.
- A 16-bit LFSR that names the block of the strip on the screen, and one flop that marks the
  pixels of a line that already belong to the next block.
- A hash of the cell's column, row, block and a two-bit seed that decides which diagonal the
  cell shows.
- A comparator that draws the diagonal two squares thick within the cell, and a colour
  multiplexer with four maze colours and four background colours.
- A register on the eight outputs.

In the seven-track cells the whole design is 55 flip-flops and about 300 gates.

### The maze as a hash

Which diagonal a cell shows is a function of the cell's place alone, so the same cell gives
the same diagonal in every frame and the picture is steady. The place is 11 bits, the cell's
row and column. The block's name and the seed inputs are exclusive-ored into it, and the
result goes through two mixing rounds and a few products:

1. The first round combines each bit with the OR of two rotated copies of the word and with a
   third rotated copy, by exclusive-or.
2. The second round combines each bit with the AND of two rotated copies of the first round's
   result, by exclusive-or.
3. Four small products of the second round's bits are added modulo 2. The sum is the diagonal.

The gf180mcu design had the first round only. One round is quadratic in the place bits, and
the differences of a quadratic function are affine, so cells four rows apart agreed about 70%
of the time and the maze was covered in chevrons. The second round raises the degree to four
before the products. Measured over the 50 x 30 cells of the screen, the agreement between
cells at every lag up to six cells is now within 0.07 of a coin's, for every one of the 2048
values the exclusive-ored constant can take. The two seed inputs select one of four mazes by
changing that constant.

### The scrolling picture

The picture is 800 pixels wide, 50 columns of cells, and a line of the display is 800 clocks
long. The counter `px` therefore counts the clocks of a line exactly as the horizontal counter
does, offset from it by the picture's position. Once a frame, in the last line of the vertical
blanking, `px` wraps one clock early. From then on the picture is one pixel further to the
left, so it moves 60 pixels a second with no position register and no adder. The maze never
moves up or down, so the line counter is the row directly. The hold input suppresses the early
wrap, and the picture stands still.

### The block

What comes in from the right edge as the picture scrolls is the next block of the strip. A
16-bit maximal LFSR, polynomial x^16 + x^14 + x^13 + x^11 + 1 and reset value 0xACE1, names
the block, and its low 11 bits are exclusive-ored into the place. Within a line, the pixels
past the wrap of `px` already belong to the next block, so one flop remembers that `px` wrapped
in this line and those pixels are hashed with the LFSR's next state. The new block therefore
grows in from the right pixel by pixel, with no seam. The LFSR steps on the line in which `px`
wraps twice, which is the last line of the frame whose first pixel is 798. A block lasts 799
frames, 13 seconds, and the strip repeats after 65535 blocks, ten days at 60 Hz.

### The cells

A cell is 16 x 16 pixels, drawn as 8 x 8 squares of 2 x 2 pixels, and its diagonal is two
squares thick. The big-cells input doubles everything to 32 x 32 pixels, which shows the even
columns and rows of the small maze at twice the size.

![Big cells, yellow on dark green](maze-big.png)

### The display timing

The display is 640 x 480 at 60 Hz from a 25.175 MHz clock. Both sync pulses are active low,
and the eight outputs pass through a register, so every output changes one clock after the
counters.

| Counter | Visible | Front porch | Sync | Back porch | Total | Notes |
| :------------- | :--------- | :----------- | :------- | :----------- | :----------- | :-------------------------------- |
| horizontal | 640 | 16 | 96 | 48 | 800 clocks | HSYNC low for pixels 656 to 751 |
| vertical | 480 | 10 | 2 | 33 | 525 lines | VSYNC low for lines 490 and 491 |

### The colours

The two colour inputs pick one of four maze colours and one of four background colours. Each
colour is two bits of red, green and blue, in the order `{R, G, B}`:

| Code | Maze colour | `{R, G, B}` | Background colour | `{R, G, B}` | Notes |
| :------- | :------------- | :------------- | :---------------- | :------------- | :------------------- |
| 0 | light blue | `01 01 11` | blue | `00 00 10` | The colours after reset |
| 1 | white | `11 11 11` | black | `00 00 00` | |
| 2 | yellow | `11 11 00` | dark green | `00 01 00` | |
| 3 | green | `00 11 00` | dark red | `01 00 00` | |

Outside the visible area all six colour bits are 0.

### Size on the tile

| Measure | Value | Notes |
| :------------------ | :------------------------------------ | :-------------------------------------------- |
| Flip-flops | 55 | 38 in the gf180mcu design, plus the 16 LFSR bits and the block flop |
| Synthesized | 354 cells, 3448 um2 | ABC's area script |
| After the flow | 417 cells, 3750 um2 | 75.3% of the micro tile's 4979 um2 core |
| Hold slack | +0.133 ns | The fast corner |
| Setup slack | +10.6 ns at a 20 ns clock | The slow corner |
| Signoff | Every count 0 | LVS, antenna, DRC, slew, fanout and capacitance |

## How to test

The design needs only a VGA Pmod and a monitor:

1. Select the tile. On the 7T projects tile, set the two upper bidirectional pins to 00 while
   the reset is held low.
2. Plug a [Tiny VGA Pmod](https://github.com/mole99/tiny-vga) into the output port and connect
   a VGA monitor to it.
3. Set the clock to 25.175 MHz.
4. Release the reset. With all inputs low, the maze is light blue on blue in cells of 16 x 16
   pixels and scrolls to the left.

**NOTE:** The reset is synchronous. Keep the clock running while the reset is low, for at least
one rising edge. The reset clears the three counters, the block flop and the LFSR, which
restarts at 0xACE1, so the picture after a reset is always the same.

**NOTE:** A 25 MHz clock gives a 59.5 Hz frame rate instead of 59.9 Hz, which most monitors accept. The VGA
timing itself does not depend on the exact clock.

| Input | Function | Notes |
| :-------- | :------------------------ | :------------------------------------------------ |
| `ui[1:0]` | the colour of the maze | 0 light blue, 1 white, 2 yellow, 3 green |
| `ui[3:2]` | the colour behind it | 0 blue, 1 black, 2 dark green, 3 dark red |
| `ui[4]` | hold | High: the picture stands still |
| `ui[5]` | big cells | High: cells of 32 x 32 pixels |
| `ui[7:6]` | maze select | One of four mazes |

| Output | Signal | Notes |
| :------ | :----- | :------------------------------ |
| `uo[0]` | R1 | The Tiny VGA Pmod's pinout |
| `uo[1]` | G1 | |
| `uo[2]` | B1 | |
| `uo[3]` | VSYNC | Active low |
| `uo[4]` | R0 | |
| `uo[5]` | G0 | |
| `uo[6]` | B0 | |
| `uo[7]` | HSYNC | Active low |

The inputs are read every clock, so a change takes effect at the next pixel.

### The bench and the model

The Python model `tools/maze.py` reproduces the chip clock for clock, and the cocotb bench in
`test/` compares every clock of the outputs with it:

- Running `make` in `test/` simulates the RTL. The first test checks two frames and a little more after
  reset, a frame in other colours with big cells, a frame held, two frames of the other mazes,
  and then the VGA timing, about 2.5 million clocks. The second test sets the counters to the
  frame that starts at pixel 797 and checks three frames across the line that wraps twice and
  the LFSR step, from 0xACE1 to 0x59C3.
- Running `make GATES=yes` puts the first test on the hardened netlist with the 7T library's
  Verilog models. Every flop gets a pseudo-random power-up value first, from the seed
  `GL_INIT_SEED`, because a synchronous reset never clears an X in four-state simulation. The
  block-step test is skipped at gate level, where the registers have no names.
- The command `python3 tools/maze.py frame out.png 0x2a 60` draws frame 60 with the inputs at
  0x2a as a PNG, in the selected colours.

### The FPGA breakout

Running `make` in `fpga/` builds the design for the Tiny Tapeout FPGA breakout (iCE40UP5K, the
FabricFox pinout) with the OSS CAD Suite on the path, at a 25.175 MHz target, and
`make upload PORT=<port>` there copies the bitstream to the board. The board's VGA Pmod then shows
the same picture the chip will.

## External hardware

- A Tiny VGA Pmod on the output port.
- A VGA monitor.
