# Harden log: the Micro Maze in the 7T library

Local LibreLane 3.1.0rc1 runs (`harden/`) of `tt_um_pettit_micro_maze_7t` on the ttihp27a
micro tile in Michael Bell's sg13cmos5l7t library, the way the ADPCM and MicroCPU ports are
done (their HARDEN.md files describe the tile: 86.40 x 68.04 um, 21 seven-track rows of 168
sites, 4979 um2 of core, the two Metal2 power stripe pairs taking about 8% of it; the 7T
flop dfxtp_1 is 22.6 um2). The design is the gf180mcu Micro Maze (ttgf26e) with the module
renamed; the recipe is `src/config.json` (AREA 0, density 80, 20 ns, the hold uncertainty
at 0.05 ns in `src/tt_um_pettit_micro_maze.sdc`, no delay cells, one-cluster clock tree, no
clock NDR, slew margin 35%).

## Why this design (2026-12-30)

The third 7T design for the projects tile's lower right slot (the Micro ADPCM's port stood
in). Weighed against a port of the MicroPWM Wokwi design: the Wokwi export's `dffsr_cell`
(seven flops with both an asynchronous set and reset) has no cell in the 7T library and
Yosys refuses to legalize it (`dffs with async set and reset are not supported`), where
gf180mcu and sky130 have such cells - a change to the Wokwi design, some day. The maze is
synchronous with a synchronous reset: nothing to port.

## Synthesis

| run | strategy | um2 | cells | flops |
|---|---|---|---|---|
| (scratch, the ADPCM port's recipe) | AREA 0 | 2223 | 225 | 38 dfxtp_1 (858 um2) |

## Runs

- **t1** (2026-12-30, the recipe above, no overlay): 287 cells, 2506 um2 after buffers
  (50.3% of the core), 38 dfxtp_1, estimated wire 2421 um, router 94 83 60 0, hold +0.119 ns
  (fast corner; +0.207 typical), setup +11.4 ns (slow) at 20 ns, every signoff count 0
  (LVS, antenna, Magic DRC, slew / fanout / cap). `make gate RUN=runs/t1`: the container's
  check_micro_tile OK. `make precheck RUN=runs/t1`: passed. `make gl RUN=runs/t1` with
  GL_INIT_SEED 1 and 2: 2,533,000 clocks against the model, 0 mismatches (the RTL bench the
  same). The macro of the projects tile's lower right slot (its `macros/`, branch tall-v2).

## A longer LFSR for more randomness (2026-12-30)

Ken: "Let's extend micromaze with a longer lfsr for more randomness." Two shortcomings of the
gf180 design, measured before changing anything (`maze_hash_eval.py` / `maze_rand_eval.py`,
the session's scratch; the metric is the worst |agreement - 0.5| of the 50 x 30 window and
its halves over all lags up to 6 cells, 0.065 to 0.08 for a coin-flip field):

- the picture is 800 pixels wide and wraps: the maze repeats every 13 seconds;
- the hash is quadratic in the place bits (one round of rotate / OR / XOR, then products),
  so its differences are affine: cells four rows apart agree 68 to 74% of the time, for
  all 2048 XOR constants the place could take (worst bias 0.27 to 0.29): chevrons and
  diamonds all over the picture.

Candidates scored on the same metric: a second mixing round `z = y ^ (rol(y, d) & rol(y,
e))` before the products reaches the coin's floor (0.06 mean, 0.066 max on 12 constants);
a per-column 16-bit LFSR with quadratic row masks (`parity(state & mask(row))`) does the
same but needs two LFSR registers (the line's start state and the running one), twice the
flops, and is mask-sensitive (the worst of 20 random mask sets: 0.24). Chosen: the block
LFSR plus the second round.

- **The block**: a 16-bit maximal LFSR (x^16 + x^14 + x^13 + x^11 + 1, reset 0xACE1) names
  the 800-pixel block of the strip; its low 11 bits are XORed into the place. `wrapped`
  (one flop) remembers that `px` wrapped in this line: the pixels from there on are the
  next block's and take the LFSR's next state (an 11-bit mux). The LFSR steps on the line
  that wraps twice, the last line of the frame that starts at pixel 798 (`px_wrap & h_end &
  wrapped`): the frame starts cycle through 0 to 798, 799 frames a block, and the strip
  repeats after 65535 blocks, ten days at 60 Hz. No seam: the new block grows in from the
  right pixel by pixel.
- **The hash**: `y = x ^ (rol(x, 7) | rol(x, 8)) ^ rol(x, 2)`, `z = y ^ (rol(y, 1) &
  rol(y, 7))`, `slash = z5 ^ z3 z9 ^ (z6 | z10) z2 ^ z8 z7`: the best of 600 random
  parameter sets, verified over all 2048 constants (worst bias mean 0.067, max 0.114, four
  constants above 0.1; balance within 0.021). The old seed inputs still XOR into the place:
  four mazes.
- **The model** (`tools/maze.py`) follows: `Model` carries the LFSR and `wrapped`; `frame(n)`
  steps the LFSR n // 799 times and gives the pixels past the wrap the next state (checked
  pixel for pixel against the stepped model over frames 797 to 800). The bench's
  `test_block_step` (RTL only: the registers are set to the frame that starts at pixel
  797 and three frames checked, the LFSR 0xACE1 to 0x59C3) covers the double wrap and the
  step; `test_maze`'s six frames pass unchanged.
- **t2** (the t1 recipe): 417 cells, 3750 um2 after buffers (75.3% of the core; 3448 at
  synthesis, +1225 over t1: 17 flops 384 um2, 17 mux2 168, and ABC's +23 xnor2, +16 a21oi,
  +15 o21ai, +15 nand2, +19 inv for the wider XOR-in and the second round), router 111 94
  68 0, hold +0.133 (fast), setup +10.6 (slow) at 20 ns, every signoff count 0. `make
  gate`: check_micro_tile OK; `make precheck`: passed; `make gl` with seeds 1 and 2: the
  six frames, 0 mismatches (55 flops deposited). The projects tile's lower right macro
  since (its `macros/`, branch tall-v2). `docs/maze.png`, `maze-big.png` and the social
  preview redrawn from the new model. 75% of the core is more than the other 7T ports
  (63 to 67%); a 12-bit LFSR would give back about 130 um2 and still 15 hours of strip.
