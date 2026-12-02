I'm picking up the cosmac-color-life project (Conway's Life on theoretical
CDP1802 machines: LIFE-1 CDP1864, LIFE-2 CDP1869/1870 VIS, LIFE-3 TMS9918A).
Before we do anything else, read these files in order:

1. CLAUDE.md — commands, layout and the rules that matter
2. README.md — the units, the shared Life behaviour, build instructions
3. plans/outstanding-questions.md — concerns ranked by severity

Then summarize:

- Where we left off (last commit: 9722cd5; make test: pass). LIFE-1 is at
  hardware Rev B, corrected against the CDP1864C data sheet; the site is live
  at https://cosmac-life.hitesman.com/.
- The dev container (KiCad 10, Freerouting, native Claude Code with config in
  the shared `claude-code-config` volume) has not been confirmed to build yet
  (Q-01). LIFE-3 (TMS9918A) work was started inside it; check `git status` and
  `git log` for anything not yet pushed.
- LIFE-2 and LIFE-3 exist only as placeholder READMEs in `variants/`. Open
  choices: CDP1870 vs CDP1876 for LIFE-2 (Q-05), LIFE-3 board form factor (Q-07).

The first thing I should be ready to discuss: whether the dev container built
cleanly (`make tools` output), then the plan for LIFE-3's ROM, emulator,
KiCad schematic and PCB.

Don't propose code yet. After your summary, ask me how to proceed.
