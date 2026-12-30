/*
 * Copyright (c) 2026 Ken Pettit
 * SPDX-License-Identifier: Apache-2.0
 *
 * tt_um_pettit_micro_maze_7t - an endless maze scrolling across a VGA display,
 * for the Tiny Tapeout micro tile (clk, rst_n, ui_in and uo_out only): the
 * gf180mcu design (ttgf26e-um-pettit-micro-maze) unchanged, hardened on IHP
 * sg13cmos5l in Michael Bell's seven-track cell library for the lower right
 * micro slot of the 7T projects tile (ttihp27a-um-pettit-7t-projects).
 *
 * 640x480 at 60 Hz from a 25.175 MHz clock (25 MHz works on most monitors),
 * on the TinyVGA Pmod pinout, in one of four colours on one of four.
 *
 * The maze is the one of the one-line BASIC program
 *     10 PRINT CHR$(205.5+RND(1)); : GOTO 10
 * a grid of cells, each with one of the two diagonals.  Nothing of it is
 * stored: which diagonal a cell has is a hash of its column, its row and
 * the block of the strip the column is in.
 *
 * The picture is 800 pixels wide (50 columns of cells of 16 x 16 pixels, 30
 * rows of them on the screen): a counter px that counts the 800 clocks of a
 * line as the horizontal counter does.  Once a frame px wraps a clock early,
 * and the picture has moved a pixel to the left.  What comes in from the
 * right is the next block of the strip: the pixels after px's wrap in a line
 * are hashed with the next state of a 16-bit LFSR, which steps once the
 * whole picture has scrolled through (every 799 frames).  The strip repeats
 * after 65535 blocks, ten days at 60 Hz.
 */

`default_nettype none

module tt_um_pettit_micro_maze_7t (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

  wire [1:0] fg_sel = ui_in[1:0];   // the colour of the maze
  wire [1:0] bg_sel = ui_in[3:2];   // the colour behind it
  wire       hold   = ui_in[4];     // the maze stands still
  wire       big    = ui_in[5];     // cells of 32 x 32 pixels
  wire [1:0] seed   = ui_in[7:6];   // one of four mazes

  // ---------------------------------------------------------------- timing
  // H: 640 visible, 16 front porch, 96 sync, 48 back porch = 800
  // V: 480 visible, 10 front porch,  2 sync, 33 back porch = 525
  reg [9:0] hc, vc;
  reg [9:0] px;               // 0..799: where in the picture, across

  wire h_end = (hc[9:5] == 5'b11000) & (&hc[4:0]);    // 799
  wire v_end = (vc == 10'd524);
  wire vs_n  = ~(vc[9:1] == 9'd245);                  // lines 490, 491

  // px wraps after 799, and once a frame (in its last line) after 798
  wire px_79x  = (px[9:5] == 5'b11000) & (&px[4:1]);  // 798, 799
  wire px_wrap = px_79x & (px[0] | (v_end & ~hold));

  always @(posedge clk) begin
    if (!rst_n) begin
      hc <= 10'd0;
      vc <= 10'd0;
      px <= 10'd0;
    end else begin
      hc <= h_end ? 10'd0 : hc + 10'd1;
      if (h_end) vc <= v_end ? 10'd0 : vc + 10'd1;
      px <= px_wrap ? 10'd0 : px + 10'd1;
    end
  end

  // -------------------------------------------------------------- the block
  // A 16-bit LFSR (x^16 + x^14 + x^13 + x^11 + 1, maximal) is the block's
  // name in the hash.  Within a line the pixels after px's wrap belong to the
  // next block: wrapped says so.  The LFSR steps on the line that wraps twice,
  // the last line of the frame whose first pixel is 798: from the next frame
  // on the whole picture is the next block.
  reg  [15:0] lfsr;
  reg         wrapped;
  wire        lfsr_fb = lfsr[15] ^ lfsr[13] ^ lfsr[12] ^ lfsr[10];
  wire [10:0] blk     = wrapped ? {lfsr[9:0], lfsr_fb} : lfsr[10:0];

  always @(posedge clk) begin
    if (!rst_n) begin
      lfsr    <= 16'hACE1;
      wrapped <= 1'b0;
    end else begin
      if (h_end) wrapped <= 1'b0;
      else if (px_wrap) wrapped <= 1'b1;
      if (px_wrap & h_end & wrapped) lfsr <= {lfsr[14:0], lfsr_fb};
    end
  end

  wire hs_n   = ~((hc[9:4] >= 6'd41) && (hc[9:4] < 6'd47));   // 656 .. 751
  wire active = ~(hc[9] & (hc[8] | hc[7])) &                  // hc < 640
                ~(vc[9] | (&vc[8:5]));                        // vc < 480

  // --------------------------------------------------------------- picture
  // a cell is 8 x 8 squares of 2 x 2 pixels (4 x 4 when big)
  // (big: the even columns and rows of the small maze)
  wire [5:0] col = {px[9:5], px[4] & ~big};
  wire [4:0] row = {vc[8:5], vc[4] & ~big};
  wire [2:0] u   = big ? px[4:2] : px[3:1];
  wire [2:0] v   = big ? vc[4:2] : vc[3:1];

  // which diagonal: the 11 bits of the cell's place, with the seed and the
  // block XORed in, through two rounds of rotate, OR or AND, and XOR, then a
  // few products of the result.  One round (the gf180 design) is quadratic in
  // the place, and a quadratic function's differences are affine: cells four
  // rows apart agreed 70% of the time and the maze was all chevrons.  The
  // second round makes it degree 4 before the products, and the window's
  // agreement at every lag up to 6 is within 0.07 of a coin's for all 2048
  // values of the XORed-in bits (tools/, the search of 2026-12-30).
  wire [10:0] x = {row, col} ^ {seed[1], 4'b0, seed[0], 3'b0, seed[1], seed[0]} ^ blk;
  `define ROL(w, k) {w[10-(k):0], w[10:11-(k)]}
  wire [10:0] y = x ^ (`ROL(x, 7) | `ROL(x, 8)) ^ `ROL(x, 2);
  wire [10:0] z = y ^ (`ROL(y, 1) & `ROL(y, 7));
  wire        slash = z[5] ^ (z[3] & z[9]) ^ ((z[6] | z[10]) & z[2]) ^ (z[8] & z[7]);
  `undef ROL

  // the diagonal, two squares thick
  wire [2:0] d    = (slash ? ~u : u) - v;
  wire       line = ~d[2] & ~d[1];

  // the colours, as {R, G, B} of two bits each
  reg [5:0] fg, bg;
  always @* begin
    case (fg_sel)
      2'd0: fg = 6'b01_01_11;   // light blue
      2'd1: fg = 6'b11_11_11;   // white
      2'd2: fg = 6'b11_11_00;   // yellow
      2'd3: fg = 6'b00_11_00;   // green
    endcase
    case (bg_sel)
      2'd0: bg = 6'b00_00_10;   // blue
      2'd1: bg = 6'b00_00_00;   // black
      2'd2: bg = 6'b00_01_00;   // dark green
      2'd3: bg = 6'b01_00_00;   // dark red
    endcase
  end
  wire [5:0] rgb = !active ? 6'd0 : line ? fg : bg;

  // ---------------------------------------------------------------- output
  // TinyVGA Pmod: uo[0]=R1 [1]=G1 [2]=B1 [3]=VS [4]=R0 [5]=G0 [6]=B0 [7]=HS
  reg       hs_r, vs_r;
  reg [5:0] rgb_r;            // {R1, R0, G1, G0, B1, B0}
  always @(posedge clk) begin
    hs_r  <= hs_n;
    vs_r  <= vs_n;
    rgb_r <= rgb;
  end
  assign uo_out = {hs_r, rgb_r[0], rgb_r[2], rgb_r[4], vs_r, rgb_r[1], rgb_r[3], rgb_r[5]};

endmodule
