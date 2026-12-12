# cosmac-color-life

Conway's Life on theoretical CDP1802 machines with five video systems
(CDP1861, CDP1864, CDP1869/1870 VIS, TMS9918A, the modern COSMAC VDP) in six
units: LIFE-4 drives the VDP on the bus, LIFE-5 sends it ReGIS over Q. Each machine has a real 1802 ROM, a
cycle-counted JavaScript emulator, a generated schematic and BOM, and a web
page. The site is built into `dist/` and deployed to GitHub Pages from `main`.

## Commands

- `make test` assembles the ROM, runs the netlist connectivity check and the
  emulator tests. Run it before every commit; CI runs the same thing.
- `make site` builds `dist/`; `make serve` previews it on port 8000.
- `make shots` builds the site and screenshots every page (desktop + phone) into
  `build/shots/` with headless Chromium; fails on page errors or sideways scroll.
  Use it to check web changes by eye.
- `make pcb` (LIFE-2, LIFE-3, LIFE-4: `make pcb2`, `make pcb3`, `make pcb4`) and `make pcb-single`
  (LIFE-3) need KiCad + Freerouting and run `tools/make_pcb.sh` with
  `tools/pcb.py`; each unit's size, file prefix and placement are in its
  `hw/board.py`. The flow places from the netlist, autoroutes, pours ground,
  checks every pad against the netlist, runs DRC (fails on any error), then
  writes fab files and KiCad 3D renders (models fetched by
  `tools/fetch_3dmodels.py`). `pcb` makes the two-sided boards in `hw/pcb/`
  (shown on the pages); `pcb-single` the single-sided LIFE-3 home-etch board
  with wire jumpers in `hw/pcb-single/`. Period home-etch rules by default: 0.8 mm signal,
  1.5 mm power, 0.5 mm clearance. A board may set board-house rules in its
  board.py (LIFE-1's two boards; LIFE-0's modern build). Units on several boards
  or in two builds list them in BOARDS; `PCB_BOARD` picks one, and
  `PCB_REEXPORT=1` redoes checks and outputs without routing. Routing is not deterministic: commit the
  `hw/pcb/` result you keep.
- `make tools` prints toolchain versions (KiCad, pcbnew, Java, Freerouting,
  Playwright).
- Tools found missing mid-session go into the dev container (`.devcontainer/`)
  so they survive rebuilds, not just installed by hand.

## Layout

- `tools/asm1802.py` two-pass 1802 assembler. Short branches must stay in
  their 256-byte page; the assembler errors if one crosses. Use `.page` or a
  long branch. `;` inside `"..."` is text, not a comment; an `OUT.hex` target
  writes Intel HEX (LIFE-5's `life.hex` for cosmac-loader).
- `variants/<name>/` one machine each: `rom/`, `emu/`, `hw/`, `web/`, `test/`.
  `variants/cdp1864` is LIFE-1 (current hardware revision B).
- `variants/cosmac-vdp` is LIFE-4; `variants/cosmac-vdp-q` is LIFE-5, a
  program for a stock 32K ELF II (no board; `rom/life5.py` generates its
  tables, `make test` checks they are current). It ran on real hardware
  2026-12-12.
- The COSMAC VDP video card moved to its own repo, jhitesma/cosmac-vdp
  (2026-12-03). Its reference model (CPU, card, Q terminal, ReGIS, test-bench
  machine) is vendored unmodified in `variants/cosmac-vdp/emu/vdp/` by
  `tools/vendor_vdp.sh`; LIFE-4 and LIFE-5 both use it via `tools/bundle_vdp.py`.
- `scripts/build_site.py` inlines emulator, ROM and schematic into each
  variant's page; `site/index.html` is the comparison landing page.

## Rules that matter

- Behaviour every unit must keep (README "The rules all three follow"): age
  colours, keys 0-3, counter 0000-9999 decimal, power-on runs Life from ROM.
- The emulator tests compare generations against a reference Life. A ROM
  change is done only when they pass.
- LIFE-1 / CDP1864: follow the RCA data sheet. The interrupt routine must take
  exactly 29 cycles to the first DMA, and no 3-cycle instruction (long branch,
  long skip, NOP) may run during the 192-line display. The emulator counts
  violations in `syncErr`; tests require 0.
- Hardware: every IC pin is assigned in the netlist (`hw/schem.py`); the check
  fails on unassigned pins or single-pin nets. Real pin numbers only, checked
  against data sheets. Each IC gets a drawn 0.1 uF bypass capacitor.
- Hardware revisions get a tag (`rev-a`, `rev-b`, ...) and a commit message
  that lists what changed and why.
- Data sheets are referenced, not committed.

## Working agreement

- At session start, read `pickup-prompt.md` (if present) and scan
  `plans/outstanding-questions.md` for what's open and what's blocking.
- When a question resolves, add a `**Decided/Resolved YYYY-MM-DD:**` line to
  its entry; when a new concern surfaces, add it at the right tier.
- When the user signals end-of-session, invoke the `end-session` skill
  (`.claude/skills/end-session/`) before signing off.

## PCB work (LIFE-2, LIFE-3)

KiCad 10 is installed in the dev container with its symbol and footprint
libraries (`kicad-cli`, and `import pcbnew` in python3). Freerouting is
available as `freerouting` for autorouting via Specctra DSN/SES. A desktop for
the KiCad GUI is on forwarded port 6080 (password `vscode`). Reference design:
dmadole's 1802-Mini-9918-Video card.
