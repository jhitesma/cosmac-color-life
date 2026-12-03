# Outstanding questions

Open concerns, ranked by severity. Resolved items stay, with a
**Decided/Resolved YYYY-MM-DD:** line, so the reasoning and alternatives
remain visible. Tiers: 🔴 blocks work or makes a design wrong · 🟠 must be
settled before building hardware · 🟡 open decision · ⚪ minor / cosmetic.

## 🔴 Blocking

### Q-01 · Dev container not yet built anywhere
The Dockerfile (KiCad 10 PPA, Temurin 25, desktop-lite) and post-create
(native Claude Code install, Freerouting jar) were written without a Docker
build to test them; only the JSON and shell syntax were checked. The first
build in VS Code is the real test.
**Action:** rebuild in VS Code and run `make tools`; fix anything that fails.
Consider a CI job that builds the container on changes to `.devcontainer/`.
**Until resolved:** treat the PCB toolchain as unverified.
**Progress 2026-12-02:** the container built and `make tools` reported every
tool present (KiCad 10.0.8, pcbnew 10.0.8, Temurin 25, Freerouting installed,
Claude Code 2.1.197). Rebuilding now to adopt the native self-updating Claude
Code install; re-run `make tools` after the rebuild to confirm.
**Resolved 2026-12-02:** after the rebuild `make tools` reports KiCad 10.0.8,
pcbnew 10.0.8, Temurin 25, Freerouting, and the native Claude Code 2.1.334.

## 🟠 Before building hardware

### Q-02 · LIFE-1: 1864 pixel output delay unknown
The CDP1864C data sheet doesn't give the delay between a DMA byte and its
pixels on screen. Rev B's two-stage colour latch takes its byte boundary from
the 74LS161 pixel counter, preset by JP1.
**Action:** set JP1 at bring-up on a prototype (or find timing in another RCA
document, e.g. an application note or a COSMAC VIP/Telmac schematic).
**Until resolved:** colours may land up to a few pixels off their cells.

### Q-03 · LIFE-1: video levels calculated, not measured
220 Ω / 470 Ω from 74LS outputs into 75 Ω gives roughly 0.6 V / 0.35 V on
typical 74LS figures.
**Action:** measure on a prototype; trim the resistors or add emitter followers.

### Q-04 · No gate-level timing simulation
The emulator checks system behaviour (Life, display contents, 1864 sync
rules), not the netlist's gates and propagation delays.
**Action:** decide whether a logic simulation of the colour board is worth it
before any LIFE-1 hardware is built.

## 🟡 Open decisions

### Q-05 · LIFE-2: CDP1870 (composite NTSC) or CDP1876 (RGB)?
_Next up (2026-12-02): LIFE-2 is the next unit to build; settle this and Q-06 first._
The 1870 gives composite NTSC for any TV; the 1876 RGB bond-out suits the
built-in monitor and needs no chroma crystal.
**Action:** choose before writing the LIFE-2 schematic.
**Decided 2026-12-02 (user):** CDP1870, NTSC composite on an RCA jack like
LIFE-3 (7.15909 MHz chroma crystal, twice the subcarrier, per RCA Fig. 1A). Character memory is RAM loaded from the
ROM at power-on (COMX-35 style), not a second character EPROM. No extra
showcase features for now: LIFE-2 follows the shared rules only.

### Q-06 · LIFE-2: cells invisible on a matching background
With full-brightness VIS backgrounds and no /BCKGND output, green cells vanish
on the green background and age 3–4 cells on red. The 1864 design avoided this
with half-level backgrounds.
**Action:** keep the spec as is, or have the ROM skip a background that matches
a cell colour.
**Decided 2026-12-02 (user):** dithered dead cells. The VIS background is
black; each dead cell is drawn as a 50 % checker glyph in the selected
background colour, a "half-level" background like LIFE-1's, so solid live cells
always stand out and key 2 still steps blue/black/green/red.

### Q-07 · LIFE-3: form factor for the PCB
Self-contained unit (CPU, ROM, RAM, TMS9918A, keypad interface on one board)
or an 1802/Mini bus card like dmadole's 1802-Mini-9918-Video?
**Action:** decide before laying out the board.
**Decided/Resolved 2026-12-02:** self-contained single-board unit in a cabinet
like LIFE-1 (CDP1802, 2716 ROM, 62256 RAM, TMS9918A with 8x TMS4116 VRAM, 74C922
keypad), using dmadole's card only as the VDP-interfacing *reference*. The
hardware is authored as `hw/schem.py` (SVG sheets + BOM + connectivity check,
web-integrated exactly like LIFE-1) for this phase; the KiCad routed PCB is a
separate later phase (see Q-10).

### Q-10 · LIFE-3: build scope and 9918A showcase features
**Decided/Resolved 2026-12-02:** build the software stack first (ROM, cycle-
counted emulator, tests, web page, `hw/schem.py` netlist, site integration);
KiCad schematic + Freerouting PCB come later. The emulator is autonomous-VDP
(no DMA, no 1864-style sync rules); it counts illegal VDP register writes in
`vdpErr` (tests require 0), mirroring LIFE-1's `syncErr`. Showcase features, all
chosen to "drive the TMS like a 1980 demo coder with modern knowledge":
(1) fine 15-colour age ramp, each age 1-15 a distinct hue, on reserved **key 4**
(default keeps the 6-bucket rule so "the rules all three follow" holds);
(2) generation counter drawn with **hardware sprites** floating over the field,
so no live cell is carved out (key 0 toggles sprite visibility);
(3) **coloured border frame** — dead cells are opaque background (key 2 cycles
blue/black/green/red), backdrop register R7 is a distinct frame colour.
Work is on branch `life-3-tms9918`; emulator core committed, rest TODO.

### Q-11 · LIFE-3: generation speed and fine-ramp visibility
The ROM computes ~1.55 s per generation (64 x 48 = 4x LIFE-1's cells; LIFE-1
is ~1.06 s/gen). The fine 15-colour ramp (key 4) uses every VDP colour, so the
ages that match the current background (blue 4, black 1, green 12, red 6) vanish
against it, as in Q-06.
**Action:** decide whether to speed up COMPUTE (a showcase-worthy optimisation,
e.g. skipping quiet rows or a table-driven neighbour count) and whether the fine
ramp should skip the background colour.

### Q-12 · LIFE-3: video RAM part
The 2026-12-02 plan said 8× TMS4116, which also need +12 V and −5 V with
sequencing. dmadole's card runs the 9918A from +5 V with two 64K×4 DRAMs.
**Decided 2026-12-02:** 2× TMS4464 like dmadole's proven card (16 KB of each
used); a 74HCT244 puts write data from AD onto DQ, /G = R/W inverted. +5 V only.

### Q-13 · LIFE-3 Rev A: bring-up items
Rev A is designed from data sheets, not built. To check on a prototype:
video level from the R2/Q1/R4 stage (calculated ~1 V p-p into 75 Ω); the
/CSW high time between back-to-back OUT 2s (8.4 µs against TI's 8 µs minimum,
about 5 % margin); TMS4464 write timing with the 9918A (copied from dmadole's
working card, not analysed against the 4464's late-write timing).
**Action:** measure at bring-up; consider a scope check of /CSW and R/W.

### Q-14 · LIFE-3: revision tag name
`rev-a`/`rev-b` are LIFE-1's. LIFE-3 Rev A needs a tag that doesn't collide
(e.g. `life3-rev-a`), and possibly LIFE-1's renamed for symmetry.
**Action:** choose a naming scheme before tagging LIFE-3 Rev A.
**Decided 2026-12-02:** `life3-rev-a` (pushed); LIFE-1 keeps `rev-a`/`rev-b`.
LIFE-2 will use `life2-rev-a`.

### Q-16 · LIFE-3 PCB: single-sided home-etch version
**Decided 2026-12-02 (user):** period design rules for a home etcher (thick
tracks, big pads); board size is not a constraint; ship a two-sided board with
those rules now and keep working on a single-sided board with a reasonable
number of wire jumpers. Connectors split: J1 power (KK 2-pin), J3 composite
video (RCA, our own footprint and model from Same Sky's RCJ-04 sheet), J2
keypad (KK 8-pin), all on the right edge.
**Progress 2026-12-02:** two-sided board, 258 × 181 mm, 157 vias, DRC clean.
Single-sided routes completely but with ~135 jumpers, many long; next: pin
and gate swapping (swap_opt.py) and per-layer cost to keep jumpers short.
**Progress 2026-12-02 (later):** swaps in schem.SWAPS (RAM, EPROM with a
matching scrambled image life3-eprom.bin, DRAM, latch/buffer channels, gates,
'139/'74 halves, keypad cable order) + IC flips, chosen by swap_opt.py
(greedy; straight-line crossings 835 -> 623). Top layer as thin "wire" layer
(Specctra layer_rule) at 6x trace cost keeps jumpers short (median ~20 mm).
Result: complete, DRC-clean single-sided board with 136 jumpers (190 wire
runs) - still too many (user: 155 "pretty unreasonable"). Routers tried:
Freerouting 2.6 (best so far); WeaveEngine 1.0.2 from source (aarch64 has no
binary; triangle built from git) did worse: 272/289 routed in 10 min, as it
ignores the thin-wire layer rule. Zap (hosted) not tried: uploads the board.
**Open:** smarter swap/placement search (annealing, row order), try
KiCadRoutingTools (MIT, has swappable-net support), CMOS EPROM to drop the
data-bus pull-ups, or accept a jumper-bundle style.
**Decided 2026-12-02 (user):** OK to submit the board to Zap (hosted router,
mutual-solutions/zap-mcp) and to try other routers. Parked until LIFE-2 is
built: all three units get built first, then fine-tuning resumes here.
**Until resolved:** the page shows the two-sided board; the single-sided one
lives in hw/pcb-single, not published.

### Q-15 · LIFE-3 PCB: first routed board, refinements open
**Progress 2026-12-02:** `make pcb` gives a 202 × 120 mm 2-layer through-hole
board, fully routed by Freerouting (0 unconnected), GND poured both layers,
DRC 0 errors, every pad matching the netlist; Gerbers + drill exported.
Built straight from the netlist: there is no KiCad schematic (.kicad_sch)
yet, so KiCad's schematic-parity check is not run (pcb.py check stands in).
**Progress 2026-12-02:** 3D renders (angled, top, bottom) and the Gerber zip
are on the LIFE-3 page. KiCad has no 3D model for the KK-396 connector (J1),
so it shows as its outline.
**Open:** ground stitching vias between the two pours; hand review of the
autorouted clock and crystal traces; whether to generate a .kicad_sch; board
size against the cabinet; silkscreen labels (keypad header pin-out, J1).

### Q-17 · LIFE-2 Rev A: data sheet gaps and bring-up items
Built from RCA's VIS data sheet (1982 CMOS data book pp. 295-311). It leaves
open:
- **/PREDISPLAY's rising edge.** The sheet says only that it falls one line
  before the display. The emulator holds it low to the end of the display (lines
  35-227), as MAME's CDP1869 model does, and the ROM's upload waits for that rising
  edge. If the real chip released it at the start of the display, the upload would
  write during the picture: check on a prototype (scope /PRD against /DISPLAY), or
  in a COMX-35/Telmac TMC-600 service manual.
- **Dot order within a character.** CDB5 is taken as the leftmost dot. The
  symmetric glyphs don't care; the counter digits would come out mirrored.
- **Video levels.** The LUM + CHROM + /COMPSYNC sum follows Fig. 1A with
  trimmers RV1 and RV2, set at bring-up; nothing is measured.
- **Strobe overlap.** U9 (page memory separator) and U12's PMOFF both come from
  PMSEL; check for a few ns of bus fight at the start of a CPU write to page memory.
**Action:** settle the first item before any LIFE-2 board is built.
**Resolved 2026-12-02 (first item):** /PREDISPLAY stays low from one line
before the display to the end of it. RCA's own code relies on this: the
character-load and clear-screen routines in ICAN-6953, "An Introduction to the
Video Interface System (VIS) Devices" (SSD-280 RCA LSI Products Applications,
Jan 1982, p. 186 on; listing on pdf p. 191), put `B1 *` ("WAIT FOR
NON-DISPLAY") right before each page or character memory write, which only works
if EF1 is held for the whole display. ICAN-7032 adds that PREDISPLAY "may be
connected to either the interrupt or a flag input", and the Emma 02 COMX-35
notes (emma02.hobby-site.com/comx_video.html, comx_iomap.html) list EF1 as
"Display / Non display period" with 1574 free machine cycles a frame on NTSC,
the same as our 70 lines x 22.5. The emulator and ROM already assume this.
The other items stay open.

### Q-18 · LIFE-2 PCB: first routed board
**Progress 2026-12-03:** the PCB flow is now shared (`tools/pcb.py`,
`tools/make_pcb.sh`; each unit's size and placement in `hw/board.py`; LIFE-3's
placement reproduces exactly). `make pcb2` gives a 258 × 199 mm two-sided board,
fully routed by Freerouting (158 vias), GND poured both sides, 436 pads matching
the netlist, DRC 0 errors, Gerbers and 3D renders on the LIFE-2 page.
**Open:** KiCad has no through-hole trimmer capacitor or 3D models for the Piher
trimmers (C5 uses a 7.5 mm disc footprint); a single-sided LIFE-2 board (after
Q-16's lessons); hand review of the two oscillators' routing.

### Q-19 · Modern, easy-to-build boards for LIFE-0 and LIFE-3
**Raised 2026-12-03 (user):** besides the period boards, a version of LIFE-0
and LIFE-3 that is easy to manufacture and source today, since those are the
two the user may build (LIFE-0 first: the CDP1861 is the one video chip on hand).
**Action:** a second board style in tools/pcb.py: standard board-house rules
(about 0.25 mm tracks, 0.2 mm clearance, plated holes, small board), current
parts where pin-compatible (AT28C16 EEPROM for the 2716, a CMOS 6264/62256
such as the AS6C6264/AS6C62256, a 3.579545 MHz can oscillator halved where
the period crystal is hard to find), a DC barrel jack, ICSP-free (EEPROM in a
socket). Keep the netlist the same where possible so the ROM and tests hold.
**Decided 2026-12-03 (user):** LIFE-0's modern board takes a 3.579545 MHz
oscillator can halved by a 74HC74 (1.79 MHz, listed in the 1861 data sheet)
instead of the 1.76064 MHz crystal: a netlist change for the modern board only.
**Progress 2026-12-03:** LIFE-0 modern board done (LIFE_NETLIST=modern, hw/board.py
`modern`): 140 × 106 mm, 0.25/0.2 mm rules, 29 vias, 230 pads, DRC clean; its BOM is
on the page. **Open:** LIFE-3 modern. Its TMS4464 VRAM is obsolete; current
TMS9918A designs use a 32K SRAM with address latches in place of DRAM (e.g.
J.B. Langston's TMS9918A card). Needs a netlist of its own; to scope with the user.
**Progress 2026-12-03 (LIFE-0 Rev C):** the oscillator can is gone; the modern LIFE-0
board now uses dmadole's Pierce clock (Q-20) and carries the keypad: 140 × 114 mm,
38 vias, 270 pads, DRC clean. LIFE-0 modern is done; LIFE-3 modern is the open half.

### Q-20 · LIFE-0: open items (Rev C now)
- Speed: 2.0 s per generation (2048 cells in half the CPU time). A faster
  COMPUTE (e.g. byte-wise neighbour counting with lookup tables) is a candidate.
- Video levels: **Resolved 2026-12-03 (Rev B):** the AVI ELF II's network,
  proven with the 1861: 2.2 kΩ from VIDEO and from /COMP SYNC, 1 kΩ to ground.
- Crystal: **Resolved 2026-12-03 (user pointed at the AVI ELF II):** the modern
  board copies the AVI ELF II's clock exactly: 3.579545 MHz crystal in a two-gate
  74LS00 oscillator (470 Ω bias, 18 pF; must be LS), ÷2 in a 74HC74 (must be HC),
  10 kΩ pull-up and 330 pF on CLOCK; the 1861's /CLK from the flip-flop's /Q
  rather than the 1802's XTAL pin, as on the AVI board. The period board keeps the
  data sheet's 1.76064 MHz crystal on the 1802's oscillator (as on the VIP).
  **Superseded 2026-12-03 (Rev C, user):** the ELF II clock is fragile (two-gate
  LS oscillator that needs LS; LS-level output that needs an HC divider: the user
  was bitten by exactly that). The modern board now uses dmadole's 1802/Mini Pixie
  card clock: a Pierce oscillator on one unbuffered inverter (74HCU04; 1M, 2 x
  18 pF, 3.579545 MHz) and a 74HC74 (a CD4013B is only rated 3.5 MHz at 5 V);
  Q -> 1802 CLOCK, /Q -> 1861 /CLK. All-CMOS path; no pull-up or 330 pF.
- Keypad: **Decided 2026-12-03 (user), Rev C:** a 74C922 hex keypad wired as on
  the ELF II (INP 4, EF4 = key held; N2 inverted enables it), so the ROM runs the
  same on the user's ELF II (type the key, press INPUT). Keys 3-F reserved.
- First hardware check: run the ROM image from RAM on the user's ELF II with an
  1861 (Rev C keys work there: type the key, press INPUT). Not done yet.
- The ELF II clock discussion is the groups.io cosmacelf thread "PCBs available"
  (topic 107028494, Sept 2024, starting from the user's own clock trouble); there is
  no separate clock thread. groups.io blocks automated fetches, so the user saves
  pages for us (HTML reads better than a PDF capture).
  **Progress 2026-12-03:** messages 21-40 (PDF). The points made there: on the AVI ELF II schematic R36 pulls up the 74HC74's D
  input, where the CLK input needed it (the 74LS00 can't reach a CMOS high); either
  add 10 kΩ on the 74HC74's CLK or use a 74LS74 (or a 74HCT74); buffered gates
  (74HC00) are poor crystal oscillators and unbuffered CMOS (4069, 74HCU04) good; a
  CD4013 is only rated 3.5 MHz; 680 Ω suits an LS oscillator better than 470 Ω. One
  poster's LS/HC combinations: 74HC74 + 74HC00 boots at both 3.58 and 8 MHz but
  wasn't stable for Pixie video. All of this supports Rev C's all-CMOS clock
  (74HCU04 Pierce, 74HC74). For the ELF II test run, the user's own board may still
  have the R36 problem.
  **Progress 2026-12-03:** messages 41-60 (saved as HTML, which reads cleanly). The
  AVI ELF II fix that came out of it: R30 and R36 to 2.2 kΩ, C10 330 pF -> 47 pF, and a
  74LS00 + 74LS74 as designed (a 74HC74 needs a 2.2 kΩ pull-up on its CLK, or use a
  74HCT74 and drop the pull-ups). David Madole found that a 74HC74 behind a weak
  74LS00 skips and adds cycles. On the user's board 2.2 kΩ helped but wasn't enough,
  so they planned to order a 74LS74. One poster still did best with 74HC00 + 74HC74.
  David also noted the ELF II oscillator is meant for series-cut crystals, while
  colour-burst crystals are parallel-cut, so it runs a little slow. Our Pierce
  oscillator is a parallel-resonant circuit (2 x 18 pF load), so it runs at the marked
  frequency. Nothing here changes Rev C.
  **Progress 2026-12-03:** messages 61-106 read; thread done. Lee Hart and David
  Madole: TTL crystal oscillators are brand- and batch-sensitive (newer 74LS00s often
  won't oscillate; pre-1990 7400s do); if the TTL design is kept, 820 Ω feedback and
  0.1 µF between the gates; otherwise a 74HCU04 + 74HC74 or a can oscillator. The
  user's ELF II clock was fixed in Dec 2024 with 1970s 7400s. Then (Jan 2025) the user
  was building dmadole's AVI1861 (GAL-based 1861 replacement; "I don't have any real
  1861's"), with solder bridges to fix; outcome not in the thread.
- **Raised 2026-12-03 (from the thread):** David Madole: "The Elf II cannot drive a
  75-ohm input". Our LIFE-0 video network is the ELF II's (2.2 kΩ + 2.2 kΩ, 1 kΩ to
  ground). Unloaded: sync 0 V, black 1.19 V, white 2.38 V; into a 75 Ω monitor about
  0.15 V black and 0.30 V white, far below 1 V p-p. R6's BOM note ("level holds with
  or without the monitor's 75 Ω") is wrong. **Open:** add a buffer (e.g. an emitter
  follower with a 75 Ω back-termination) to both LIFE-0 boards, or document a
  high-impedance input only. Check LIFE-1/2/3's video outputs the same way.
  **Resolved 2026-12-03 (Rev D, user OK'd):** both LIFE-0 boards get the LIFE-2/LIFE-3
  output stage: mixer 2.0 kΩ (VIDEO) / 2.2 kΩ (/COMP SYNC) / 1.2 kΩ to ground into the
  base of a 2N3904 emitter follower (Q1), 470 Ω emitter load (R7), 75 Ω to the jack (R8).
  Calculated: into 75 Ω sync 0 / black 0.30 / white 0.96 V; high-impedance input 0 / 0.61
  / 2.0 V; the 1861 sees about the same load as the ELF II network. Not measured: check at
  bring-up with the AVI1861 (the 1861's or CD4014's high level under ~1 mA load sets white).
  Boards re-routed: period 97 vias, modern 38 vias, DRC clean. Tagged life0-rev-d.
  Other units: LIFE-2 and LIFE-3 already had this stage; LIFE-1 drives an RGB monitor's
  75 Ω inputs directly from 74LS outputs through 220 Ω / 470 Ω (Q-03, already open).
- **Resolved 2026-12-03 (user):** no real CDP1861 (near impossible to find); the user
  has several working AVI1861s (dmadole/AVI1861: drop-in 24-pin DIP with two 22V10
  PLDs, 74HC4040, CD4014 shift register). The first ELF II test and a LIFE-0 build
  use an AVI1861 in the 1861 socket. Differences from the CDP1861 to keep in mind:
  rev B1 makes an 8-line vertical sync (the 1861 makes 16); the CD4014 gives a
  CMOS-strength dot output like the 1861's, but the sync comes from a PLD (stronger).
  Neither changes the ROM's interrupt or DMA timing.
**Until resolved:** LIFE-0 is the build candidate; nothing here has been built or
measured, only emulated and DRC-checked.

### Q-21 · LIFE-1 PCB
**Progress 2026-12-03:** one board with 42 ICs at the period home-etch rules
(0.8 mm tracks, 0.5 mm clearance, big pads, nothing between IC pins) did not
route: Freerouting stalled near 47 unrouted at SPREAD 1.12 and again at 1.25.
With the user's OK the netlist became Rev C: the same circuit on two boards,
the computer board (60 parts) and the colour board (54), joined pin for pin by
a 40-way ribbon, J3 to J4 (2 +5 V, 3 GND, 35 signals). tools/pcb.py now builds
several boards per unit (BOARDS in hw/board.py, PCB_BOARD picks one).
Still not routed at those rules: computer board 12 unrouted after 40 passes,
colour board about 15.
**Open (user):** loosen the rules for LIFE-1's board-house boards (e.g. 0.3-0.4 mm
tracks with one track between IC pins, as 1979 commercial boards did), or keep
them and try a hand-guided placement / longer routing / a third board.
Rev C is not tagged until its boards route.
**Decided 2026-12-03 (user):** board-house rules for LIFE-1 (0.3 mm tracks, one
between IC pins, 0.25 mm clearance, library pads), like 1979 commercial boards.
**Resolved 2026-12-03:** both Rev C boards route at board-house rules: computer
board 258 × 197 mm, 130 vias, 523 pads; colour board 237 × 148 mm, 119 vias,
483 pads; DRC 0 errors each. Tagged rev-c.

### Q-22 · COSMAC VDP: a modern, general-purpose video card for the 1802
**Moved 2026-12-03 (user):** the card has its own repo,
jhitesma/cosmac-vdp, with `cards/cosmac-vdp/` history kept by subtree split.
Its open items continue in that repo's `plans/outstanding-questions.md`; this
entry stays as history.
**Raised 2026-12-02 (user):** besides period video chips, a modern video
option for 1802 systems in general, not tuned only for Life, with resolution
switchable on the fly (resolution vs speed).
**Decided 2026-12-02 (user):** connect through a **generic header** (several
of the user's own 1802 systems need it), not the 1802/Mini bus. Platform for
v1: **RP2350B** (HSTX DVI, PIO bus capture, 48 GPIO, e.g. Pimoroni Pico Plus
2); an FPGA build (e.g. Tang Nano 20K) stays a possible second implementation
of the same spec. ESP32-S3 (VGA only, shared PSRAM bandwidth), STM32H7
(external HDMI transmitter and SDRAM) and Raspberry Pi boards (boot time,
GPIO jitter) were considered and set aside.
**Progress 2026-12-02:** `cards/cosmac-vdp/SPEC.md` v0.1 draft: fixed
640 × 480 DVI output, two layers (bitmap, text, tile) with independent H/V
scale ×1–×16 and 1–8 bpp, 256-entry palette, two auto-stepping VRAM pointers,
blitter, shadowed registers with commit at vertical blank, 20-pin header with
open-drain /INT and /FLAG, two I/O ports (default 5 and 6).
**Decided 2026-12-02 (user):** target hosts are the user's original PE Elf,
the AVI Elf II reproduction (no BASIC/Math board, none planned) and an 1802
Membership Card. Modules: Waveshare RP2350-Tiny (RP2350A, 28 GPIO with 8 on
pads, no PSRAM, about 256 KiB VRAM) for breadboard bring-up now; Waveshare
Core2350B2 (RP2350B, 8 MB PSRAM) for the card itself. Default ports moved to
**2 and 3**: the Elf decodes port 4 from N2 alone and the Membership Card's
LED port also uses N2, so ports 4-7 collide. Spec §3.3 lists per-host
adapters and EF choices.
**Decided 2026-12-02 (user):** bring-up module is a bare **Core2350B1**
(2 MB PSRAM, ordered; no USB adapter): USB, BOOTSEL and RUN wired from
header P2 on the breadboard. 2 MB covers every spec mode. The RP2350-Tiny is
no longer needed.
**Progress 2026-12-02:** bring-up wiring (`cards/cosmac-vdp/bringup/`,
netlist + SVG + BRINGUP.md: USB, BOOTSEL and RUN on P2; GPIO 12-19 through
270 Ω to an HDMI breakout) and firmware skeleton (`cards/cosmac-vdp/firmware/`:
640 × 480 60 Hz RGB332 DVI from HSTX, test pattern, moving box, LED, status
over USB serial). `make vdp-fw` builds it with Pico SDK 2.3.1 (now in the dev
container); `make test` runs the pattern test and wiring check on the host.
Untested on hardware until the board arrives.
**Open:** confirm the Membership Card's 30-pin header assignments (does it
carry N0-N2, TPB, MRD and the data bus?) and the AVI Elf II's port decoding
from their schematics; whether port 3 (N0) disturbs an 1861 on these hosts;
user review of the spec; then the JS reference model and
conformance tests, RP2350 firmware (Pico SDK and ARM toolchain into the dev
container), schematic and PCB. Sprites, sound and keyboard input are
reserved for v0.2. The user may have FPGA boards on hand (not yet identified).

### Q-23 · LIFE-4: a modern unit on the COSMAC VDP
**Decided 2026-12-03 (user):** a fifth unit, LIFE-4, built around the COSMAC
VDP and on its own branch (`life-4-vdp`), to be dropped if the card proves
not viable. No period rules: modern parts and every trick, still an 1802,
overclocked (Harris CDP1802ACE; retrotechnology.com's speed tests show 10 MHz
at 4.3-5 V and 12 MHz on some parts at a full 5.0 V). Choices: the 1802's
clock comes from the card's CLKOUT, switchable at run time (key 6:
1.8/3.2/5/8/10/12 MHz); the field is switchable at run time (key 5:
320 × 232 or 160 × 116); hardware is a host board with the real card on J1,
not a copy of the card.
**Progress 2026-12-03:** ROM, emulator, tests and page done
(`variants/cosmac-vdp/`). The emulator runs the card's reference model,
vendored unmodified. All tests pass: Life against the reference, every
cell's age on screen, whole frames, 260 generations (every birth slot
reused), keys. Speed at 12 MHz: about 1.5 s per generation at 320 × 232 once
the soup settles (2.7 s for the dense first ones), 0.4 s at 160 × 116.
**Open, for the cosmac-vdp repo (not changed from here):**
- SPEC v0.2 has CLKOUT (J1 pin 20, "optional, off by default") but no
  register to set it. LIFE-4 assumes register 0x0F CLKOUT, frequency in
  100 kHz units, **running at 3.2 MHz from power-on** (the host has no other
  clock), kept through CTRL.RESET and /CLEAR, changed without runt pulses
  (the 1802 is static, so a stretched pulse is harmless).
- SPEC §3.2 promises back-to-back accesses only up to a 6.4 MHz 1802.
  LIFE-4 at 12 MHz needs one every 1.33 µs (two machine cycles), and INP
  data valid well before TPB, about 500 ns after N at 12 MHz.
**Decided 2026-12-03 (user):** merged to `main` and pushed, so LIFE-4 is on
the published site, marked "software · card untested".
**Progress 2026-12-03 (user asked):** both proposals filed on the card's
repo: jhitesma/cosmac-vdp#1 (CLKOUT register 0x0F, running from power-on)
and jhitesma/cosmac-vdp#2 (bus timing to 12 MHz). LIFE-4 follows whatever
that repo decides.
**Open, LIFE-4 hardware (after the card works):** host board: 1802ACE,
70 ns flash ROM, 55 ns SRAM, 74C922 keypad, J1. Reset must hold the 1802
until CLKOUT runs (the card's firmware takes some milliseconds to boot):
consider a reset from the card, or a longer RC. Decide whether a crystal
oscillator fallback (jumper) is worth having.
**Progress 2026-12-03 (user asked):** host board drawn and routed to see how a
modern layout comes out, before the card exists (`variants/cosmac-vdp/hw/`,
`make pcb4`). User: SMD and any modern choices; keypad off the board on a header.
Choices made: SMD on the top side (74HC SOIC, 0603), the 1802 in a DIP socket,
SST39SF010A flash in a PLCC socket (A15/A16 low), AS6C62256 SOIC RAM, USB-C
power-only (5.1 kΩ CC, 750 mA PTC), MAX811 reset (140 ms min), '245 data
buffer for ports 2/3 and '244 + 33 Ω on N0–N2/MRD/TPB into the ribbon,
74LVC1G17 Schmitt on the clock, JP1 picks CLKOUT or a 3.58 MHz oscillator
(the fallback asked about above), /INT and card /CLEAR on open solder jumpers.
110 × 80 mm, two layers, 0.2/0.15 mm rules, 150 vias, DRC clean, pads match.
Open: whether the card has CLKOUT running within the MAX811's 140 ms; the PLCC
and 7 × 5 mm oscillator have no KiCad 3D model (plain blocks in the renders).
**Progress 2026-12-03:** the cosmac-vdp agent reviewed #1 and #2 (accept, for
SPEC v0.3; clock steps "nearest within ~2%"; CAPS bit for CLKOUT; spec guarantees
a measured rate, and the card reports the host clock it is verified at, which
LIFE-4's ROM should then cap key 6 to). Replied on both from the CDP1802 data
sheet (File 1305.2): reset clears I/N/Q/IE while held, but X, P, R(0) are reset
by the 9-clock initialization cycle after CLEAR rises, and Fig. 24 asks for the
clock running before release. Proposed: the spec promises CLKOUT within 100 ms of
+5 V on J1, and hosts hold CLEAR longer (LIFE-4: MAX811, 140 ms min), so J1 is
unchanged. Also corrected: at 5 V the 1802A/AC are rated 3.2 MHz and the BC 5 MHz;
6.4 MHz is the 1802A at 10 V. LIFE-4 to-do after v0.3: vendor refresh, drop the
CardVDP subclass, read CAPS and the verified-clock field, cap key 6.
**Open, speed:** the 1802's time splits roughly 1/3 drawing changes, 2/3
Life. The next large gain would be skipping bytes whose neighbourhood did
not change in the last generation (ash and still lifes); the rolling sums
still have to be built for them.

### Q-24 · A shared keypad for all units
**Raised 2026-12-03 (user):** one keypad for every unit, mechanical keyboard
switches and caps in a 3D-printed case, on a cable. LIFE-0, LIFE-1, LIFE-2 and
LIFE-4 already share a pinout on their 8-way keypad header: rows Y1–Y4 on pins
1–4, columns X1–X4 on 5–8 (key k at row k÷4, column k mod 4). LIFE-0, LIFE-2,
LIFE-3 and LIFE-4 use a Molex KK 8-pin; LIFE-1's is a plain 8-pin header.
**Open:** LIFE-3's J2 was reordered by its pin-swap optimiser (swaps.json
'J2 pins': Y1 Y2 Y3 X4 X3 X1 X2 Y4), so a shared keypad would need its own cable
for LIFE-3. Decide whether to pin LIFE-3's J2 back to the common order (drop
that swap group and reroute) and whether LIFE-1 moves to a KK header. Also
open: the keypad's own design (switch type, diodes not needed with the 74C922,
cable length, legends in the COSMAC layout).

## ⚪ Minor

### Q-08 · Custom domain HTTPS
**Decided/Resolved 2026-12-02:** cosmac-life.hitesman.com serves HTTPS once
GitHub issued the certificate. Chrome may show a stale "unsafe" warning for a
while; it clears on its own.

### Q-09 · Revision tags
**Decided/Resolved 2026-12-02:** `rev-a` and `rev-b` were pushed by hand (the
session proxy refused tag pushes). Future tags may need the same.
