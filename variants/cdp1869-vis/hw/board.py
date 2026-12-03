"""LIFE-2 board: size and placement for tools/pcb.py."""
NAME = 'life2'                                   # file prefix: life2.kicad_pcb, life2-angle.jpg, ...
W0, H0 = 230.0, 178.0                            # outline before SPREAD, mm
SPREAD = 1.12                                    # placement scale: room between rows and chips for wide tracks

# Placement: (x, y) of pad 1 in mm, rotation in degrees. Rotation 90 lays an IC with
# pin 1 at the lower left; 270 turns it end for end, pin 1 at the upper right, so its
# pins 1-20 face up. Laid out around the buses, as LIFE-3 is:
#   top row      RAM, ROM, address latch, CPU (address pins along the top, data along the bottom)
#   middle row   glue logic; the page-memory separator U9 right under the CPU's data pins; keypad encoder
#   bottom row   CDP1869 (its CPU pins face up, its page-memory address pins face right),
#                page memory U7 and character memory U8, then the CDP1870 (bus and character
#                data pins face up; crystals, video and timing pins face down)
#   under U3     dot oscillator below CPUCLK/XTAL DOT, chroma oscillator below XTAL CHROM,
#                video sum below LUM/CHROM/COMPSYNC; level trimmer and follower out to J3
PLACE = {
  'U6':  (14, 46, 90), 'U5': (56, 46, 90), 'U4': (92, 46, 90), 'U1': (124, 46, 90),
  'U10': (14, 92, 90), 'U11': (40, 92, 90), 'U12': (64, 92, 90),
  'U9':  (140, 92, 90), 'U13': (172, 92, 90), 'C7': (174, 102, 0), 'C8': (184, 102, 0),
  'U2':  (62, 131, 270), 'U7': (72, 146, 90), 'U8': (108, 146, 90), 'U3': (194, 131, 270),
  # pull-ups beside the CPU: data bus below it, control inputs above
  'RN1': (140, 68, 0), 'RN2': (126, 18, 0),
  # reset, next to the CPU's /CLEAR pin
  'R1':  (112, 66, 0), 'C1': (112, 74, 0), 'D1': (100, 74, 0), 'SW17': (100, 62, 0),
  # oscillators and video under the 1870
  'Y2':  (146, 157, 0), 'R6': (144, 163, 0), 'C4': (143, 170, 0), 'C5': (152, 170, 0),
  'C6':  (160, 157, 0), 'RV1': (167, 159, 0),
  'Y1':  (182, 157, 0), 'R5': (179, 163, 0), 'C2': (179, 170, 0), 'C3': (187, 170, 0),
  'RV2': (202, 138, 0), 'Q1': (206, 150, 0), 'R2': (198, 158, 0), 'R3': (198, 166, 0),
  'J3':  (230, 160, 180),
  # bulk tantalums: one among the VIS memories, one by the CPU
  'C11': (120, 114, 0), 'C12': (176, 60, 0),
  # cabinet connections on the right edge: power in, keypad, video out (J3 above)
  'J1':  (224, 22, 90), 'U14': (200, 12, 0), 'C9': (200, 26, 0), 'C10': (206, 36, 0),
  'J2':  (224, 106, 90),
}
