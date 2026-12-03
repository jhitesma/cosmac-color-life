"""LIFE-0 board: size and placement for tools/pcb.py. Six ICs: memory along the top,
CPU and 1861 below; clock, reset, keys and LED along the front edge; power and video
out at the right edge."""
NAME = 'life0'
W0, H0 = 140.0, 122.0
SPREAD = 1.12

FOOTPRINTS = {
  'Y1': ('Crystal', 'Crystal_HC18-U_Vertical'),
  'D2': ('LED_THT', 'LED_D5.0mm'),
}

PLACE = {
  'U5':  (20, 40, 90), 'U4': (60, 40, 90), 'U3': (96, 40, 90),
  'U1':  (20, 86, 90), 'U2': (78, 86, 90),
  'RN2': (22, 56, 0), 'RN1': (48, 60, 0),
  'Y1':  (20, 96, 0), 'R1': (20, 102, 0), 'C1': (34, 96, 0), 'C2': (34, 102, 0),
  'R2':  (92, 96, 0), 'C3': (106, 96, 0), 'D1': (92, 102, 0), 'SW4': (106, 104, 0),
  'SW1': (40, 112, 0), 'SW2': (54, 112, 0), 'SW3': (68, 112, 0), 'R5': (76, 106, 0), 'D2': (84, 114, 0),
  'R3':  (112, 80, 0), 'R4': (112, 88, 0), 'J2': (140, 84, 180),
  'U6':  (122, 12, 0), 'C4': (122, 24, 0), 'C5': (132, 30, 0), 'J1': (134, 22, 90),
}
