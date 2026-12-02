# LIFE-2: CDP1869/1870 video interface system (planned)

RCA's later video system: CDP1869 address and sound generator with a CDP1870
(composite NTSC/PAL) or CDP1876 (RGB bond-out). 40 × 24 characters of 6 × 8
dots, 8 colours chosen per character, no DMA. Screen memory is only open to
the CPU between frames, so the ROM will draw into a hidden page and flip with
OUT 7.
