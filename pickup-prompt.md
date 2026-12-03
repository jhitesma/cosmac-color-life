I'm picking up the cosmac-color-life project (Conway's Life on theoretical
CDP1802 machines: LIFE-0 CDP1861 "Pixie" (black and white), LIFE-1 CDP1864,
LIFE-2 CDP1869/1870 VIS, LIFE-3 TMS9918A).
Before we do anything else, read these files in order:

1. CLAUDE.md — commands, layout and the rules that matter
2. README.md — the units, the shared Life behaviour, build instructions
3. plans/outstanding-questions.md — concerns ranked by severity (Q-20, Q-19,
   Q-16 are the live ones; Q-03 covers LIFE-1's video levels)

Then summarize:

- Where we left off (last commit: b47c145 on main, plus this wrap-up commit;
  make test: pass). This session:
  - Fixed GitHub issue #1 (now closed): the assembler rejects OUT/INP ports
    outside 1-7, and all four emulators run opcode 68 as INP 0, as Emma 02 does.
  - Read the whole groups.io cosmacelf thread "PCBs available" (topic
    107028494): it is where the ELF II clock discussion lives; there is no
    separate clock thread. The user saves pages as HTML; I strip them to text.
    Findings are in Q-20. Nothing in it changes LIFE-0's all-CMOS clock.
  - The user has no real CDP1861, only several working AVI1861s (dmadole's
    drop-in replacement). LIFE-0 will be built and tested with an AVI1861.
  - LIFE-0 Rev D (tag life0-rev-d, pushed): the ELF II-style video network
    couldn't drive a 75 Ω monitor (about 0.3 V p-p). Both boards now have a
    2N3904 emitter follower (2.0k/2.2k/1.2k mixer, 470 Ω emitter, 75 Ω out),
    as on LIFE-2/3. Calculated levels into 75 Ω: sync 0, black 0.30, white
    0.96 V. Boards re-routed, DRC clean. README table and landing page updated.
- Carry-over:
  - LIFE-0 first hardware check: run the ROM image (build/cdp1861) from RAM on
    the user's ELF II with an AVI1861 (keys: type the key, press INPUT). Its
    clock was fixed in Dec 2024 with 1970s 7400s. Later, at bring-up, measure
    Rev D's video levels.
  - LIFE-3 modern board (Q-19): TMS4464 VRAM is obsolete; scope an SRAM +
    address-latch VRAM (as on J.B. Langston's TMS9918A card) with the user
    before drawing anything.
  - LIFE-3 single-sided board (Q-16): 136 jumpers is too many; user OK'd Zap,
    KiCadRoutingTools or a smarter swap search.
- The COSMAC VDP card moved to its own repo; fetch and merge origin/main
  before pushing anyway, and never force-push.
- The first thing I should be ready to discuss: which carry-over item to take
  next, and whether the user has run the Life ROM on the ELF II yet.

Don't propose code yet. After your summary, ask me how to proceed.
