# LIFE-3: TMS9918A

TI's video display processor on two 1802 I/O ports (2 = VRAM data, 3 =
control/status, N0 on MODE), with its interrupt polled on EF1, after dmadole's
1802-Mini-9918-Video card. Multicolour mode gives a 64 × 48 field of
4 × 4-pixel blocks, each its own colour from 15. The VDP refreshes from its
own 16 KB, so there is no DMA and no sync rule for the 1802 to keep.

- `rom/life.asm` Life ROM. Builds the pattern table in RAM and streams it at
  vertical blank; the generation counter is four hardware sprites (two
  16 × 16 digit pairs plus their drop shadows, the VDP's per-line limit).
  Key 4 toggles a fine 15-colour age ramp.
- `emu/core.js` 1802 + TMS9918A (registers, VRAM ports, multicolour, sprites
  with priority and the four-per-line limit) + keypad. `vdpErr` counts illegal
  register writes; the tests require 0.
- `web/page.html` the unit's page: CRT with the VDP border, keypad, 1802 and
  VDP registers, live VRAM map, per-routine profile, manual.
- `test/test.js` generations against a reference Life, pixel-exact picture
  checks for every mode and the counter, keys.
- `hw/schem.py` Rev A netlist -> schematic sheets, BOM, connectivity check,
  and a pin-number cross-check against the KiCad symbol libraries
  (`tools/kicad_pins.py`) when KiCad is installed. TMS9918A and TMS4464 pins
  are from TI's data manual and data book. Two TMS4464 DRAMs for VRAM, after
  dmadole's card; 74HCT glue for TTL-to-CMOS levels.
- `hw/pcb.py` + `hw/pcb/life3.kicad_pcb` the KiCad board, built from the same
  netlist and autorouted by Freerouting (`make pcb`).
