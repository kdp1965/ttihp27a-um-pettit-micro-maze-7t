## How it works

Micro Maze fills a VGA display with an endless maze that scrolls to the left. The maze is the one
drawn by a famous one-line BASIC program for the Commodore 64, which prints one of two diagonal
lines at random, forever:

    10 PRINT CHR$(205.5+RND(1)); : GOTO 10

![The display](maze.png)

The tile has no room to store a picture, so it does not store one. Two counters follow the display's
beam. From the beam's position the chip works out which maze cell it is in, which diagonal that cell
has, and whether the current pixel is on the line. It does this again for every pixel of every
frame.

The design has 55 flip-flops: 30 in three counters, 16 in a shift register that keeps the maze from
repeating, one flag and eight output registers.

### Pins

| Input | Function | Notes |
| :-------------- | :------------------------ | :------------------------------------------------ |
| `ui[1:0]` | Maze color | 0 light blue, 1 white, 2 yellow, 3 green |
| `ui[3:2]` | Background color | 0 blue, 1 black, 2 dark green, 3 dark red |
| `ui[4]` | Hold | High stops the scrolling |
| `ui[5]` | Big cells | High makes the cells 32 x 32 pixels instead of 16 x 16 |
| `ui[7:6]` | Maze select | Chooses one of four mazes |
| `uio[7:6]` | Design select | Belong to the shared tile; 00 selects Micro Maze |

The inputs can change at any time and take effect at the next pixel.

| Output | Signal | Notes |
| :------ | :----- | :------------------------------ |
| `uo[0]` | R1 | Red, upper bit |
| `uo[1]` | G1 | Green, upper bit |
| `uo[2]` | B1 | Blue, upper bit |
| `uo[3]` | VSYNC | Active low |
| `uo[4]` | R0 | Red, lower bit |
| `uo[5]` | G0 | Green, lower bit |
| `uo[6]` | B0 | Blue, lower bit |
| `uo[7]` | HSYNC | Active low |

The outputs match the [Tiny VGA Pmod](https://github.com/mole99/tiny-vga).

### Drawing a cell

Each cell is 8 x 8 squares, and a square is 2 x 2 pixels. Within a cell, `u` is the column of the
square and `v` is its row, both from 0 to 7. The pixel belongs to the maze when:

    diagonal 1, drawn as /     (7 - u - v) modulo 8 is 0 or 1
    diagonal 0, drawn as \     (u - v) modulo 8 is 0 or 1

The lines are therefore two squares thick. With big cells selected, a square is 4 x 4 pixels and the
display shows every second column and row of the maze.

![Big cells, yellow on dark green](maze-big.png)

### Choosing the diagonal

A cell must show the same diagonal in every frame, yet the maze must look random. The chip gets both
from a hash: a fixed function that scrambles the cell's position into one bit.

The position is an 11-bit word, `{row[4:0], col[5:0]}`. In the equations below, `^` is exclusive-or,
and `rol(w, k)` rotates an 11-bit word left by `k` bits:

    x = position ^ maze ^ block
    y = x ^ (rol(x, 7) | rol(x, 8)) ^ rol(x, 2)
    z = y ^ (rol(y, 1) & rol(y, 7))
    diagonal = z[5] ^ (z[3] & z[9]) ^ (z[7] & z[8])
             ^ (z[2] & (z[6] | z[10]))

The word `maze` comes from the two maze select inputs, and is 0x000, 0x021, 0x402 or 0x423. The word
`block` is the lower 11 bits of the shift register described below, 0x4E1 after reset. Changing
either one gives a different maze.

The first three cells of the top row after reset, with maze 0 selected, work out as follows:

| Column | `x` | `y` | `z` | Diagonal | Notes |
| :--------- | :-------- | :-------- | :-------- | :---------- | :----------------------------- |
| 0 | 0x4E1 | 0x6B9 | 0x2DA | 1, `/` | The position is 0, so `x` is `block` |
| 1 | 0x4E0 | 0x7BC | 0x1C5 | 0, `\` | |
| 2 | 0x4E3 | 0x4B3 | 0x5F0 | 0, `\` | |

### Scrolling

The picture is 800 pixels wide, of which the display shows 640. A line of VGA is also 800 clocks
long, including the part outside the visible area. The chip uses this to scroll without an adder.

The counter `px` gives the horizontal position in the picture. It counts from 0 to 799 and wraps, in
step with the counter `hc` that times the line. Once a frame, on the last line, `px` skips 799 and
wraps one clock early. It is then one pixel ahead for the whole next frame, so the picture has moved
one pixel to the left. The first two frames after reset show how:

| Line | `px` at `hc` = 798 | `px` at `hc` = 799 | `px` at the next `hc` = 0 | Notes |
| :---------------------- | :------- | :------- | :------- | :------------------------------ |
| Frame 0, lines 0 to 523 | 798 | 799 | 0 | |
| Frame 0, line 524 | 798 | 0 | 1 | The last line wraps one clock early |
| Frame 1, line 0 | 799 | 0 | 1 | The display now starts at pixel 1 |

This moves the maze 60 pixels a second. The hold input prevents the early wrap, so the picture stops
where it is.

### Keeping the maze from repeating

With only the position in the hash, the same 800 pixels would come around every 13 seconds. The
chip avoids this by treating the maze as a long strip of blocks, each 800 pixels wide, and giving
each block its own number in the hash.

The number comes from a 16-bit linear feedback shift register (LFSR), which starts at 0xACE1. It
shifts left, and the bit shifted in is the exclusive-or of bits 15, 13, 12 and 10. The second block
is therefore 0x59C3.

Two blocks are usually on the display at once. Pixels before `px` wraps belong to the current block,
and pixels after it belong to the next one. A flag records the wrap, and the hash then uses the
LFSR's next value. New cells therefore enter from the right with no visible seam.

After 799 frames the old block has left the display and the LFSR steps. It goes through 65,535
values, so the maze repeats after about ten days.

### Display timing

| Counter | Visible | Front porch | Sync | Back porch | Total | Notes |
| :---------------- | :----------- | :--------- | :------- | :--------- | :----------- | :-------------------------------- |
| Horizontal | 640 | 16 | 96 | 48 | 800 clocks | HSYNC is low for pixels 656 to 751 |
| Vertical | 480 | 10 | 2 | 33 | 525 lines | VSYNC is low for lines 490 and 491 |

All eight outputs pass through a register, so they appear one clock after the counters change. The
color outputs are 0 outside the visible area.

### Colors

Each color has two bits for red, green and blue.

| Code | Maze color | R, G, B | Background color | R, G, B | Notes |
| :------- | :------------- | :------------- | :---------------- | :------------- | :------------------- |
| 0 | Light blue | 01, 01, 11 | Blue | 00, 00, 10 | All inputs low |
| 1 | White | 11, 11, 11 | Black | 00, 00, 00 | |
| 2 | Yellow | 11, 11, 00 | Dark green | 00, 01, 00 | |
| 3 | Green | 00, 11, 00 | Dark red | 01, 00, 00 | |

## How to test

**In a browser.** Open the design in the
[VGA Playground](https://vga-playground.com/?repo=https://github.com/kdp1965/ttihp27a-um-pettit-micro-maze-7t).

**On the chip.** Micro Maze is one of three designs on the
[7T projects tile](https://github.com/kdp1965/ttihp27a-um-pettit-7t-projects).

1. Plug a Tiny VGA Pmod into the demo board's output port and connect a VGA monitor.
2. Run these commands on the demo board, where `tt` is the demo board object:

   ```
   from ttboard.mode import RPMode
   tt.shuttle.tt_um_pettit_7t_projects.enable()
   tt.mode = RPMode.ASIC_RP_CONTROL
   tt.reset_project(True)
   tt.uio_oe_pico.value = 0xC0
   tt.uio_in.value = 0x00
   tt.ui_in.value = 0x00
   tt.clock_project_PWM(25_175_000)
   tt.reset_project(False)
   ```

   Writing 0xC0 to `uio_oe_pico` makes the board drive `uio[7:6]`, and the 0x00 after it selects
   Micro Maze. A light blue maze on a blue background scrolls to the left.

3. Change the inputs to try the other settings. For example, `tt.ui_in.value = 0x2A` shows big
   yellow cells on dark green.

**NOTE:** The reset is synchronous. The clock must run for at least one cycle while the reset is
low. The picture after a reset is always the same.

**NOTE:** The clock does not have to be exact. At 25 MHz the display runs at 59.5 Hz instead of
59.9 Hz, which most monitors accept.

## External hardware

- A [Tiny VGA Pmod](https://github.com/mole99/tiny-vga) on the output port
- A VGA monitor
