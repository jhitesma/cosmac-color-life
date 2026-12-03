"""LIFE-0 boards for tools/pcb.py, in two builds (PCB_BOARD picks one):

  period  the 1978 board: home-etch rules, the 1.76064 MHz crystal, 2716 and 6264
  modern  the board to make today: board-house rules (0.25 mm tracks, 0.2 mm clearance,
          library pads), compact, the modern netlist (LIFE_NETLIST=modern: the AVI ELF II's
          3.579545 MHz Pierce oscillator on a 74HCU04, after dmadole's 1802/Mini Pixie card,
          halved by a 74HC74, AT28C16, AS6C6264, barrel jack)

Both: memory along the top, CPU and 1861 below, keypad encoder, reset and Q LED along
the front edge, power in and video out at the right edge."""

BOARDS = {
  'period': dict(
    NAME='life0', W0=140.0, H0=130.0, SPREAD=1.12,
    FOOTPRINTS={'Y1': ('Crystal', 'Crystal_HC18-U_Vertical'), 'D2': ('LED_THT', 'LED_D5.0mm')},
    PLACE={
      'U5':  (20, 40, 90), 'U4': (60, 40, 90), 'U3': (96, 40, 90),
      'U1':  (20, 86, 90), 'U2': (78, 86, 90),
      'RN2': (22, 56, 0), 'RN1': (48, 60, 0),
      'Y1':  (20, 96, 0), 'R1': (20, 102, 0), 'C1': (34, 96, 0), 'C2': (34, 102, 0),
      'R2':  (92, 96, 0), 'C3': (106, 96, 0), 'D1': (92, 102, 0), 'SW4': (106, 104, 0),
      'U9':  (46, 116, 90), 'U10': (70, 116, 90), 'C6': (54, 124, 0), 'C7': (62, 124, 0),
      'R5':  (90, 108, 0), 'D2': (96, 116, 0), 'J3': (134, 112, 90),
      'R3':  (112, 80, 0), 'R4': (112, 88, 0), 'R6': (112, 72, 0), 'J2': (140, 84, 180),
      'Q1':  (125, 78, 0), 'R7': (112, 64, 0), 'R8': (125, 90, 90),
      'U6':  (122, 12, 0), 'C4': (122, 24, 0), 'C5': (132, 30, 0), 'J1': (134, 22, 90),
    }),
  'modern': dict(
    NAME='life0-modern', NETLIST='modern', W0=140.0, H0=114.0, SPREAD=1.0,
    SIG_W=0.25, PWR_W=0.5, CLR=0.2, VIA=(0.6, 0.3), PADS='library',
    FOOTPRINTS={'D2': ('LED_THT', 'LED_D5.0mm')},
    EDGE=[],                                     # the jack is placed by hand: its opening on the edge
    PLACE={
      'U5':  (10, 36, 90), 'U4': (50, 36, 90), 'U3': (84, 36, 90),
      'U1':  (10, 80, 90), 'U2': (64, 80, 90), 'U8': (100, 62, 90), 'U7': (100, 80, 90),
      'Y1':  (120, 66, 0), 'R1': (106, 42, 0), 'C1': (126, 60, 0), 'C2': (124, 74, 0),
      'R6':  (124, 104, 90),
      'RN2': (12, 48, 0), 'RN1': (36, 50, 0),
      'U9':  (10, 106, 90), 'C6': (34, 106, 0), 'C7': (34, 100, 0), 'J3': (98, 108, 0),
      'SW4': (46, 102, 0), 'R5': (66, 96, 0), 'D2': (60, 106, 0),
      'R2':  (82, 88, 0), 'C3': (96, 88, 0), 'D1': (82, 94, 0),
      'R3':  (104, 94, 0), 'R4': (104, 100, 0), 'J2': (140, 84, 180),
      'Q1':  (118, 86, 0), 'R7': (119, 109, 0), 'R8': (118, 90, 0),
      'U6':  (116, 10, 0), 'C4': (116, 22, 0), 'C5': (126, 30, 0), 'J1': (126, 50, 180),
    }),
}
