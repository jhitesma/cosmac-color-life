# COSMAC Colour Life

Conway's Life in colour on theoretical CDP1802 machines, each built around a
different video chip. Every machine gets a real 1802 ROM, a cycle-counted
emulator that runs in the browser, a schematic and a bill of materials.

| Unit   | Video                              | Life field | Status                         |
|--------|------------------------------------|------------|--------------------------------|
| LIFE-0 | CDP1861 "Pixie" (NTSC, black and white) | 64 × 32 | Rev D: ROM, emulator, schematic, BOM, period and modern KiCad boards |
| LIFE-1 | CDP1864C + 74LS colour board (PAL) | 32 × 24    | Rev C: ROM, emulator, schematic, BOM, two KiCad boards |
| LIFE-2 | CDP1869/1870 VIS (NTSC)            | 40 × 24    | Rev B: ROM, emulator, schematic, BOM, routed KiCad PCB |
| LIFE-3 | TMS9918A (NTSC) / 9929A (PAL)      | 64 × 48    | Rev C: ROM, emulator, schematic, BOM, routed KiCad PCB |
| LIFE-4 | COSMAC VDP (DVI, modern), 1802ACE at up to 12 MHz | 320 × 232 or 160 × 116 | ROM and emulator on the card's reference model; card untested; host board (SMD) drawn and routed, not built |

The site, with the comparison and all the running units, is published to
GitHub Pages from `main`. LIFE-4 depends on the COSMAC VDP card, which has
not run on hardware yet; its hardware waits for the card.

## The rules the colour units follow

The unit powers on and runs Life from ROM. Cells are coloured by age:
1 green, 2 yellow, 3–4 red, 5–8 violet, 9–15 aqua, 16+ white. Keypad:

- `0` shows or hides the generation counter (it keeps counting)
- `1` starts a new random soup and resets the counter to 0000
- `2` steps the background: blue, black, green, red
- `3` toggles colour; with colour off every live cell is white (from the next generation)

Keys 4–F are read and reserved for future features such as starting patterns.
On LIFE-2 the VIS's full-strength colours would hide a cell on a matching
background, so the background is drawn as a half-tone checker in dead cells.
LIFE-3 uses key 4 for a fine age ramp (every age 1–15 its own colour); the
six-band rule above stays the default.

LIFE-4 drops the period rules and uses every modern trick: bit-sliced Life,
cell ages kept in the palette, double buffering with the card's blitter, and
a CDP1802ACE clocked by the card. It keeps the rules above (instantly: they
are palette writes), and adds key 4 (fine ramp, as LIFE-3), key 5 (field
320 × 232 or 160 × 116) and key 6 (clock 1.8, 3.2, 5, 8, 10, 12 MHz).

LIFE-0 is black and white: no ages, keys 0 and 1 as above, key 2 inverts the
picture, and key 3 is reserved. Its keypad is wired as on the ELF II (INP 4,
EF4).

## Related

The COSMAC VDP, a modern DVI video card for any 1802 system, started here and
now has its own repo: [jhitesma/cosmac-vdp](https://github.com/jhitesma/cosmac-vdp).

## Building

The dev container (VS Code with the Dev Containers extension, or GitHub
Codespaces) has everything: Python, Node 20, KiCad 10 with its libraries and
`kicad-cli`, Java and the Freerouting autorouter, Playwright with headless
Chromium for page screenshots (`make shots`), a browser desktop on port
6080 for the KiCad GUI (password `vscode`), and Claude Code. The first build
takes a while because of KiCad.

Claude Code is the native, self-updating install (in `~/.local/bin`), so it
stays on the newest release. Its login, settings and history live in the
`claude-code-config` Docker volume (`CLAUDE_CONFIG_DIR=/home/vscode/.claude`),
shared with any other dev container that mounts the same volume, and kept
across rebuilds. Run `claude` and log in once.

Without the container, install Python 3.10+ and Node 20 for the ROM, emulator
and site work, then:

```sh
make test    # assemble the ROM, check the netlist, run the emulator tests
make site    # build the Pages site into dist/
make serve   # preview it on http://localhost:8000
make shots   # screenshot every page into build/shots/ (Playwright)
make tools   # show toolchain versions
```

## Layout

```
tools/asm1802.py          two-pass 1802 assembler (short-branch page checks)
tools/pcb.py, make_pcb.sh KiCad board flow shared by the units (hw/board.py: size, placement)
variants/cdp1861/         LIFE-0: same layout
variants/cdp1864/         LIFE-1
  rom/life.asm            Life ROM, 1802 assembly
  emu/core.js             1802 + CDP1864 + colour board + keypad emulator
  hw/schem.py             netlist -> schematic sheets, BOM, connectivity check
  web/page.html           page template (cabinet, CRT renderer, manual)
  test/test.js            emulator tests against a reference Life
variants/cdp1869-vis/     LIFE-2: same layout as LIFE-1
variants/tms9918/         LIFE-3: same layout as LIFE-1
variants/cosmac-vdp/      LIFE-4: rom/, emu/ (emu/vdp/ is the card's reference model,
                          vendored unmodified; tools/vendor_vdp.sh, tools/bundle_vdp.py), hw/ (modern
                          SMD host board, `make pcb4`), web/, test/
scripts/build_site.py     builds dist/ for GitHub Pages
site/index.html           comparison landing page
```

## Revisions

Hardware revisions are tagged: `rev-a` is LIFE-1 as first designed,
`rev-b` is LIFE-1 corrected against RCA's CDP1864C data sheet (PAL timing,
control codes, the 29-cycle interrupt rule, blanking, decoupling), and `rev-c`
is the same circuit split over a computer board and a colour board. LIFE-0, LIFE-2
and LIFE-3 are tagged `life0-rev-a`, `life2-rev-a`, `life3-rev-a`, ... Commit
messages list what changed and why.

## Data sheets

The designs follow the RCA CDP1802, CDP1861C, CDP1864C and CDP1869/1870/1876
data sheets and TI's TMS9918A documentation. They are referenced, not included.

## Status

These machines are theoretical: real, period parts in designs that were
never built. LIFE-1 Rev B has not been prototyped. The 1864's pixel output
delay is not in its data sheet, so the colour timing has a jumper (JP1) to
set at bring-up.
