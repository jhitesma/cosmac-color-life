"""LIFE-3 board: size and placement for tools/pcb.py."""
NAME = 'life3'                                   # file prefix: life3.kicad_pcb, life3-angle.jpg, ...
W0, H0 = 230.0, 162.0                            # outline before SPREAD, mm
SPREAD = 1.12                                    # placement scale: room between rows and chips for wide tracks

# Placement: (x, y) of pad 1 in mm, rotation in degrees. ICs lie with pin 1 at the
# lower left (rotation 90). Single-sided boards are laid out around their buses, so the
# groups follow the wiring, not the block diagram:
#   top row      RAM, ROM, address latch, CPU (address pins along the top, data along the bottom)
#   middle row   glue logic; the VDP bus buffer U9 right under the CPU's data pins; keypad encoder
#   bottom row   VRAM beside the VDP's AD/RD pins (its left end); its CD pins (right end) under U9
PLACE = {
  'U5':  (14, 46, 90), 'U3': (56, 46, 90), 'U4': (92, 46, 90), 'U1': (124, 46, 90),
  'U6':  (14, 92, 90), 'U7': (40, 92, 90), 'U8': (64, 92, 90), 'U10': (100, 92, 90),
  'U9':  (140, 92, 90), 'U14': (172, 92, 90), 'C4': (174, 102, 0), 'C5': (184, 102, 0),
  'U11': (14, 146, 90), 'U12': (40, 146, 90), 'U13': (66, 146, 90), 'U2': (102, 146, 90),
  'Y1':  (92, 118, 0), 'C2': (84, 112, 0), 'C3': (84, 124, 0), 'C8': (160, 122, 0), 'C9': (176, 60, 0),
  # pull-ups beside the CPU: data bus below it, control inputs above
  'RN1': (140, 68, 0), 'RN2': (126, 18, 0),
  # reset, next to the CPU's /CLEAR pin and the VDP's /RESET
  'R1':  (112, 66, 0), 'C1': (112, 74, 0), 'D1': (100, 74, 0), 'SW17': (100, 62, 0),
  # cabinet connections on the right edge: power in, video out, keypad
  'J1':  (224, 22, 90), 'U15': (200, 12, 0), 'C6': (200, 26, 0), 'C7': (206, 36, 0),
  'R2':  (178, 126, 0), 'Q1': (196, 132, 0), 'R3': (178, 134, 0), 'R4': (178, 142, 0),
  'J3':  (230, 136, 180),
  'J2':  (224, 106, 90),
}
