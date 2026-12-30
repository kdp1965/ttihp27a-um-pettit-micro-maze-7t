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
