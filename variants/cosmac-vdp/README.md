# LIFE-4: COSMAC VDP

The modern unit. A CDP1802ACE on a small host board (ROM, RAM, keypad), with
the COSMAC VDP card ([jhitesma/cosmac-vdp](https://github.com/jhitesma/cosmac-vdp))
on its 20-pin J1 header: 640 × 480 DVI, 256 KB of video memory, a 256-colour
palette, two layers, a blitter, and the 1802's clock on CLKOUT (1.8 to 12 MHz,
set by the ROM). The card has not run on hardware yet; if it does not work
out, this unit goes with it. (Built on the `life-4-vdp` branch, merged to
`main` on 2026-12-03.)

- `rom/life.asm` Life ROM (32 KB image, about 3.5 KB used). 320 × 232 cells
  (2 × 2 pixels) or 160 × 116 (4 × 4), key 5. Bit-sliced Life, 8 cells a byte.
  Each live pixel holds the palette slot of the generation its cell was born
  in; the 1802 repaints the 16 newest slots each generation, so only births
  and deaths are written to video memory. A sweep re-stamps cells aged 16+
  with slot 1 before their slot comes round again. The 1802 draws into the
  hidden page, flips it with COMMIT at vertical blank, and the blitter copies
  it to the other page. Status row (counter, field size, clock) in layer 1.
- `emu/vdp/` the card's reference model: `cpu1802.js` (checked against
  Emma 02), `vdp.js` (SPEC v0.2), `fonts.js`, copied unmodified at the commit
  in `SOURCE`. Refresh with `tools/vendor_vdp.sh PATH`; `tools/bundle_vdp.py`
  turns the ES modules into one script (`build/cosmac-vdp/vdpmodel.js`).
- `emu/core.js` the machine: ROM 0000-7FFF, RAM 8000-FFFF, keypad on INP 1
  and EF3, the card on ports 2/3 with /FLAG on EF1, and the proposed CLKOUT
  register (0x0F, 100 kHz units) that sets the 1802's clock.
- `web/page.html` the unit's page: the DVI picture, keypad, 1802 and card
  registers, the live palette, a per-routine profile, manual.
- `test/test.js` generations against a reference Life in both field sizes,
  every cell's age as the card shows it, whole frames pixel by pixel after
  keys 2, 3 and 4, 260 generations so every birth slot is reused, keys 0-6.

- `hw/schem.py` the host board's netlist, schematic and BOM; `hw/board.py` its
  placement for `tools/pcb.py`; `hw/pcb/` the routed board (`make pcb4`). A modern
  board: SMD on the top side, two layers at board-house rules, 110 × 80 mm.
  Flash in a PLCC socket, 1802 in a DIP socket, USB-C power, MAX811 reset,
  buffered ribbon to the card on J1, clock from CLKOUT or an on-board
  oscillator (JP1), and an 8-way Molex KK header (J3) for the shared keypad.

The board is drawn, not built: building it waits until the card works. See
`plans/outstanding-questions.md` Q-23 and Q-24.
