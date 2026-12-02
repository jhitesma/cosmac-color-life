I'm picking up the cosmac-color-life project (Conway's Life on theoretical
CDP1802 machines: LIFE-1 CDP1864, LIFE-2 CDP1869/1870 VIS, LIFE-3 TMS9918A).
Before we do anything else, read these files in order:

1. CLAUDE.md — commands, layout and the rules that matter
2. README.md — the units, the shared Life behaviour, build instructions
3. plans/outstanding-questions.md — concerns ranked by severity
4. variants/tms9918/ — LIFE-3, the most recent and complete unit: use it as
   the pattern for LIFE-2 (rom/, emu/, test/, web/, hw/schem.py, hw/pcb.py,
   hw/make_pcb.sh, and how scripts/build_site.py and site/index.html take it in)

Then summarize:

- Where we left off (last commit: 4f3512a on main and life-3-tms9918;
  make test: pass). LIFE-3 is built end to end and live on the site: ROM,
  cycle-counted emulator, tests, page, schematic/BOM (Rev A, tagged
  life3-rev-a), and a two-sided KiCad PCB with period home-etch design rules
  (`make pcb`). Its hardware changed after the tag (connectors split into
  J1 power / J3 RCA video / J2 keypad; pin and gate swaps in
  hw/swaps.json with a scrambled EPROM image) — it still needs a
  `life3-rev-b` tag unless that was added at wrap-up.
- Next job: build LIFE-2 (CDP1869/1870 VIS) to the same level as LIFE-3, so
  all three units exist before any more fine-tuning. Open decisions first:
  Q-05 (CDP1870 composite vs CDP1876 RGB) and Q-06 (cells vanishing on a
  matching background). LIFE-2's revision tags will be `life2-rev-a`, ...
- Parked until after LIFE-2 (Q-16): the single-sided LIFE-3 board
  (`make pcb-single`) routes cleanly but needs 136 wire jumpers — too many.
  The user has OK'd submitting the board to the hosted Zap router
  (mutual-solutions/zap-mcp) and trying KiCadRoutingTools; also a smarter
  swap/placement search. WeaveEngine was tried and did worse.

The first thing I should be ready to discuss: the LIFE-2 plan — the VIS
chip choice (Q-05), its memory map and I/O (page memory, character memory,
the 1869's OUT/INP codes and its EF/interrupt timing), the 40 × 24 field,
how it meets "the rules all three follow" (README), and the order of work
(ROM + emulator + tests first, then page, schematic, PCB), with the
data sheets to fetch (RCA CDP1869/1870/1876) — referenced, not committed.

Don't propose code yet. After your summary, ask me how to proceed.
