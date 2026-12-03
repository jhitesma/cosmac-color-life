# LIFE-2: CDP1869/1870 video interface system

RCA's two-chip VIS: the CDP1869 address and sound generator and the CDP1870
colour video generator (NTSC composite). 40 × 24 characters of 6 × 8 dots, 8
colours per character, no DMA. One Life cell per character: solid when alive,
a half-tone checker in the background colour when dead.

Page and character memory answer the CPU only outside the 192 display lines,
so the ROM draws each generation into the hidden page of the two in page
memory, 160 bytes in each of six frames' free time, then flips the home
address with OUT 7. The emulator counts any page or character memory access
during the picture in `visErr`; the tests require 0.

- `rom/life.asm`  Life ROM (2716)
- `emu/core.js`   1802 + CDP1869/1870 + keypad, cycle-counted
- `test/test.js`  reference Life, dot-exact picture checks, keys, visErr
- `hw/schem.py`   netlist -> schematic sheets, BOM, connectivity check
- `hw/board.py`   board size and placement for `tools/pcb.py` (`make pcb2`)
- `hw/pcb/`       the routed two-sided KiCad board, renders, Gerbers
- `web/page.html` the unit's page

Built from RCA's VIS data sheet (CMOS Microprocessors, Memories and
Peripherals, 1982, pp. 295-311). Open points are in
`plans/outstanding-questions.md` (Q-17).
