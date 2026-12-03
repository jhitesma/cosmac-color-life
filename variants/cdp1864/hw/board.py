"""LIFE-1 boards (Rev C): sizes and placement for tools/pcb.py. Two boards joined by a
40-way ribbon, J3 to J4: the computer board, and the colour expansion board.
`PCB_BOARD=main` or `PCB_BOARD=colour` picks one.

Board-house rules (user's decision, 2026-12-03): 42 ICs would not route at the home-etch
rules the other units use, so these are laid out like 1979 commercial two-sided boards:
0.3 mm signal tracks with one track between IC pins, 1.0 mm power, 0.25 mm clearance,
the library's 1.6 mm DIP pads, 1.0 mm vias."""
HOUSE = dict(SIG_W=0.3, PWR_W=1.0, CLR=0.25, VIA=(1.0, 0.5), PADS='library')

# Placement: (x, y) of pad 1 in mm, rotation in degrees; rotation 90 lays an IC with
# pin 1 at the lower left, and lays a 2 x 20 header along the board with pin 1 at the left.
BOARDS = {
  'main': dict(
    NAME='life1-main', W0=230.0, H0=176.0, SPREAD=1.12, PARTIAL=True, **HOUSE,
    FOOTPRINTS={
      'J1': ('Connector_Molex', 'Molex_KK-396_A-41791-0008_1x08_P3.96mm_Vertical'),
      'Y1': ('Crystal', 'Crystal_HC18-U_Vertical'),
      'J3': ('Connector_PinHeader_2.54mm', 'PinHeader_2x20_P2.54mm_Vertical'),
    },
    EDGE=['J1', 'J2'],
    # A  ROM, address latch, CPU, CDP1864 (crystal under the latch)
    # B  decoders and glue, keypad encoder by its edge connector J2
    # C  program RAM, eight 2114s; J3 (the ribbon) and the LM323K along the bottom
    PLACE={
      'U3':  (14, 40, 90), 'U4': (50, 40, 90), 'U1': (82, 40, 90), 'U2': (142, 40, 90),
      'Y1':  (52, 54, 0), 'R1': (52, 60, 0), 'C1': (66, 54, 0), 'C2': (66, 60, 0),
      'RN1': (96, 52, 0), 'R3': (90, 10, 0), 'R4': (104, 10, 0), 'R5': (118, 10, 0),
      'R2':  (150, 10, 0), 'C3': (164, 10, 0), 'D1': (174, 10, 0), 'SW17': (188, 8, 0),
      'U5':  (14, 84, 90), 'U7': (36, 84, 90), 'U39': (58, 84, 90), 'U9': (80, 84, 90),
      'U6':  (102, 84, 90), 'U11': (124, 84, 90),
      'U37': (172, 84, 90), 'C4': (174, 94, 0), 'C5': (184, 94, 0),
      'U12': (14, 122, 90), 'U13': (38, 122, 90), 'U14': (62, 122, 90), 'U15': (86, 122, 90),
      'U16': (110, 122, 90), 'U17': (134, 122, 90), 'U18': (158, 122, 90), 'U19': (182, 122, 90),
      'J3':  (40, 158, 90), 'C8': (206, 100, 0),
      'U38': (150, 150, 0), 'C6': (206, 140, 0), 'C7': (214, 158, 0),
      'J1':  (224, 150, 90), 'J2': (224, 84, 90),
    }),
  'colour': dict(
    NAME='life1-colour', W0=212.0, H0=132.0, SPREAD=1.12, PARTIAL=True, **HOUSE,
    FOOTPRINTS={'J4': ('Connector_PinHeader_2.54mm', 'PinHeader_2x20_P2.54mm_Vertical')},
    EDGE=[],
    # J4 along the top; D colour RAM, write buffers and gates; E the two latch stages and
    # the pixel counter with JP1, the video mixer at the right; F lane multiplexers and gating
    PLACE={
      'J4':  (40, 14, 90), 'C9': (24, 14, 0),
      'U20': (14, 44, 90), 'U21': (38, 44, 90), 'U22': (62, 44, 90), 'U23': (86, 44, 90),
      'U24': (110, 44, 90), 'U25': (136, 44, 90), 'U8': (162, 44, 90), 'U42': (184, 44, 90),
      'U26': (14, 82, 90), 'U27': (40, 82, 90), 'U40': (66, 82, 90), 'U41': (92, 82, 90),
      'U28': (118, 82, 90), 'JP1': (142, 68, 0), 'RN2': (142, 86, 0),
      'R10': (176, 66, 0), 'R11': (176, 72, 0), 'R12': (176, 78, 0),
      'R13': (176, 84, 0), 'R14': (176, 90, 0), 'R15': (176, 96, 0),
      'U29': (14, 120, 90), 'U30': (36, 120, 90), 'U31': (58, 120, 90), 'U32': (80, 120, 90),
      'U33': (102, 120, 90), 'U34': (124, 120, 90), 'U35': (146, 120, 90), 'U36': (168, 120, 90),
      'U10': (190, 120, 90),
    }),
}
