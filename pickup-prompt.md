I'm picking up the cosmac-color-life project (Conway's Life on theoretical
CDP1802 machines: LIFE-0 CDP1861 "Pixie" (black and white), LIFE-1 CDP1864,
LIFE-2 CDP1869/1870 VIS, LIFE-3 TMS9918A).
Before we do anything else, read these files in order:

1. CLAUDE.md — commands, layout and the rules that matter
2. README.md — the units, the shared Life behaviour, build instructions
3. plans/outstanding-questions.md — concerns ranked by severity (Q-19, Q-20,
   Q-16 are the live ones for this project; Q-22 belongs to a parallel session)

Then summarize:

- Where we left off (last commit: 0173af3 on main, plus this wrap-up commit;
  make test: pass). All four units are built and live on the site with ROM,
  emulator, tests, schematic, BOM and routed KiCad boards. This session added
  LIFE-2 (now Rev B), LIFE-0 (Rev C: period board + modern board, ELF II-style
  74C922 keypad on INP 4 / EF4, modern clock = dmadole's 74HCU04 Pierce
  oscillator + 74HC74), LIFE-1 Rev C (two boards on a 40-way ribbon, routed at
  board-house rules), a shared PCB flow (tools/pcb.py, tools/make_pcb.sh,
  per-unit hw/board.py with BOARDS/PCB_BOARD/PARTIAL/NETLIST, PCB_REEXPORT=1),
  and fixed a reversed reset diode on the LIFE-2/LIFE-3 boards (diodes are now
  numbered 1 = K everywhere).
- Carry-over:
  - LIFE-0 is the unit the user will build (they own an ELF II with an 1861).
    Next real-world step: run build/cdp1861 ROM image on their ELF II from RAM.
    Open: 2.0 s/gen speed, video levels unmeasured, an unread groups.io
    thread on the ELF II clock (Q-20).
  - LIFE-3 modern board (Q-19): TMS4464 VRAM is obsolete; scope an SRAM +
    address-latch VRAM (as on J.B. Langston's TMS9918A card) with the user
    before drawing anything — it is a separate netlist.
  - LIFE-3 single-sided home-etch board (Q-16): 136 jumpers is too many; user
    OK'd trying Zap (hosted) and KiCadRoutingTools, or a smarter swap search.
- A parallel Claude session pushes COSMAC VDP card work (cards/, Q-22) to main.
  Always fetch and merge origin/main before pushing; never force-push.
- The first thing I should be ready to discuss: which of the three carry-over
  items to take next, and for LIFE-0, what the user wants to check on the ELF II
  first.

Don't propose code yet. After your summary, ask me how to proceed.
