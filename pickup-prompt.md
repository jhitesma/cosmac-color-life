I'm picking up the cosmac-color-life project (Conway's Life on theoretical
CDP1802 machines: LIFE-0 CDP1861 "Pixie" (black and white), LIFE-1 CDP1864,
LIFE-2 CDP1869/1870 VIS, LIFE-3 TMS9918A, and the new LIFE-4 on the modern
COSMAC VDP card).
Before we do anything else, read these files in order:

1. CLAUDE.md — commands, layout and the rules that matter
2. README.md — the units, the shared Life behaviour, build instructions
3. plans/outstanding-questions.md — concerns ranked by severity (Q-23 is
   LIFE-4, new this session; Q-20, Q-19, Q-16 are the older live ones)

Then summarize:

- Where we left off (last commit: 334427d on main, plus this wrap-up commit;
  make test: pass). This session:
  - Built LIFE-4 (`variants/cosmac-vdp/`): a modern, overclocked unit, no
    period rules. CDP1802ACE clocked by the COSMAC VDP card's CLKOUT
    (key 6: 1.8-12 MHz), field 320 × 232 or 160 × 116 (key 5). Bit-sliced
    Life, ages kept in the palette (pixels hold birth slots, 16 newest slots
    repainted per generation, a sweep re-stamps 16+ cells), only births and
    deaths written to VRAM, hidden page + COMMIT flip + blitter copy. The
    emulator runs the card's reference model, vendored unmodified
    (`emu/vdp/`, `tools/vendor_vdp.sh`, `tools/bundle_vdp.py`). Tests pass;
    about 1.5 s/gen at 12 MHz for 320 × 232, 0.4 s for 160 × 116. Page and
    landing-page column done. Merged to main and live on the site, marked
    "software · card untested". `tools/asm1802.py` gained a ROM-size
    argument and strings in `.db`.
  - Filed the two spec changes LIFE-4 needs on the card's repo:
    jhitesma/cosmac-vdp#1 (CLKOUT register 0x0F, running at 3.2 MHz from
    power-on) and #2 (bus timing for a 12 MHz 1802). LIFE-4's emulator
    assumes both.
  - `gh` is installed by hand in this container and logged in; the dev
    container's github-cli feature (already listed) brings it on the next
    rebuild. `make tools` now reports gh.
- Carry-over:
  - LIFE-4: follow cosmac-vdp#1/#2; host board waits for the card to work on
    hardware (reset must hold the 1802 until CLKOUT runs). Possible speed
    work: skip bytes whose neighbourhood didn't change last generation.
  - LIFE-0 first hardware check on the user's ELF II with an AVI1861 (Q-20).
  - LIFE-3 modern board VRAM (Q-19) and single-sided jumper count (Q-16).
- Fetch and merge origin/main before pushing; never force-push.
- The first thing I should be ready to discuss: which of these to take next,
  and whether the COSMAC VDP card has run on hardware yet.

Don't propose code yet. After your summary, ask me how to proceed.
