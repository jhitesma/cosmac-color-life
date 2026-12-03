I'm picking up the cosmac-color-life project (Conway's Life on theoretical
CDP1802 machines: LIFE-0 CDP1861 "Pixie" (black and white), LIFE-1 CDP1864,
LIFE-2 CDP1869/1870 VIS, LIFE-3 TMS9918A, and LIFE-4, a modern unit on the
COSMAC VDP card).
Before we do anything else, read these files in order:

1. CLAUDE.md — commands, layout and the rules that matter
2. README.md — the units, the shared Life behaviour, build instructions
3. plans/outstanding-questions.md — concerns ranked by severity (Q-23 is
   LIFE-4, Q-24 the shared keypad, both updated this session; Q-20, Q-19,
   Q-16 are the older live ones)

Then summarize:

- Where we left off (last commit: dac7eee on main, plus this wrap-up commit;
  make test: pass). This session:
  - Drew and routed LIFE-4's host board, before the card exists, to see how a
    modern layout comes out (`variants/cosmac-vdp/hw/`, `make pcb4`). User:
    SMD and any modern choices, keypad OFF the board. 110 × 80 mm, two
    layers, 0.2/0.15 mm rules, 150 vias, DRC clean, 334 pads match. 1802 in
    a DIP socket, SST39SF010A flash in a PLCC socket, SOIC RAM and 74HC
    logic, 0603 passives, USB-C power, MAX811 reset, J1 = the card's 20-pin
    header (buffered: '245 data, '244 + 33 Ω control), JP1 picks CLKOUT or a
    3.58 MHz oscillator, J3 = Molex KK 8-pin keypad header. The page shows
    schematic, BOM, renders, Gerbers, marked "draft, not built". No
    `life4-rev-a` tag yet (it's a draft; tag when it becomes real).
  - `tools/pcb.py` gained: board-chosen footprints (`FP`), lettered pads
    (USB-C), hand-placed bypass caps, plain-block 3D models (`MODELS`) where
    KiCad has none (PLCC-32, 7 × 5 mm XO). Other units' pad checks still pass.
  - The cosmac-vdp agent reviewed jhitesma/cosmac-vdp#1 (CLKOUT register)
    and #2 (12 MHz bus timing): both accepted for a SPEC v0.3 draft. We
    replied from the CDP1802 data sheet: proposed "CLKOUT within 100 ms of
    +5 V on J1", hosts hold /CLEAR longer, no J1 change; corrected the 6.4 MHz
    figure (at 5 V: 1802A/AC 3.2 MHz, BC 5 MHz; 6.4 is the 1802A at 10 V).
    LIFE-4's page had the same error; fixed.
- Carry-over:
  - Q-24: the user plans one shared keypad (mechanical switches/caps,
    3D-printed case) for every unit. LIFE-0/1/2/4 share the pinout (Y1-4 on
    pins 1-4, X1-4 on 5-8); LIFE-3's J2 was scrambled by its swap optimiser,
    and LIFE-1 uses a plain header, not KK. Decide whether to fix them, and
    design the keypad itself.
  - LIFE-4 after SPEC v0.3: vendor refresh, drop the CardVDP subclass, read
    the CAPS CLKOUT bit and the verified-host-clock field, cap key 6. Watch
    #1/#2 for their answer on the 100 ms proposal.
  - Older: LIFE-0 first hardware check on the ELF II (Q-20); LIFE-3 modern
    board VRAM (Q-19) and single-sided jumper count (Q-16).
- Fetch and merge origin/main before pushing; never force-push.
- The first thing I should be ready to discuss: the shared keypad (Q-24),
  and whether cosmac-vdp has posted SPEC v0.3 or replied to our comments.

Don't propose code yet. After your summary, ask me how to proceed.
