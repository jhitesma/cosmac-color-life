"""LIFE-4 host board for tools/pcb.py: a modern board. Board-house rules (0.2 mm tracks,
0.15 mm clearance, 0.6/0.3 mm vias), surface-mount parts on the top side, library pads.

Memory along the top (flash, RAM, decode), the 1802 across the middle with pin 1 (CLOCK)
toward J1 and the clock jumper, J1 and its line drivers at the top right where the ribbon
leaves for the card, the address latch and keypad encoder below the CPU with the keypad
header J3 at the bottom edge, and USB-C power, reset and LEDs at the bottom right."""

NAME = 'life4'
W0, H0, SPREAD = 110.0, 80.0, 1.0
SIG_W, PWR_W, CLR = 0.2, 0.5, 0.15
VIA = (0.6, 0.3)
PADS = 'library'
EDGE = []                                         # J1 and the USB jack are placed by hand

def FP(ref, p):
    """Footprint (library, name) for each part."""
    fixed = {
        'U1': ('Package_DIP', 'DIP-40_W15.24mm_Socket'),
        'U2': ('Package_LCC', 'PLCC-32_THT-Socket'),
        'U3': ('Package_SO', 'SOIC-28W_7.5x17.9mm_P1.27mm'),
        'U4': ('Package_SO', 'SOIC-20W_7.5x12.8mm_P1.27mm'),
        'U5': ('Package_SO', 'SOIC-16_3.9x9.9mm_P1.27mm'),
        'U6': ('Package_SO', 'SOIC-14_3.9x8.7mm_P1.27mm'),
        'U7': ('Package_SO', 'SOIC-20W_7.5x12.8mm_P1.27mm'),
        'U8': ('Package_SO', 'SOIC-20W_7.5x12.8mm_P1.27mm'),
        'U9': ('Package_DIP', 'DIP-18_W7.62mm'),
        'U10': ('Package_TO_SOT_SMD', 'SOT-23-5'),
        'U11': ('Package_TO_SOT_SMD', 'SOT-143'),
        'X1': ('Oscillator', 'Oscillator_SMD_SeikoEpson_SG8002CA-4Pin_7.0x5.0mm'),
        'J1': ('Connector_IDC', 'IDC-Header_2x10_P2.54mm_Vertical'),
        'J2': ('Connector_USB', 'USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal'),
        'JP1': ('Connector_PinHeader_2.54mm', 'PinHeader_1x03_P2.54mm_Vertical'),
        'J3': ('Connector_Molex', 'Molex_KK-254_AE-6410-08A_1x08_P2.54mm_Vertical'),
        'F1': ('Fuse', 'Fuse_1206_3216Metric'),
        'C3': ('Capacitor_SMD', 'C_0805_2012Metric'),
        'C4': ('Capacitor_SMD', 'C_0805_2012Metric'),
    }
    if ref in fixed: return fixed[ref]
    k = ref.rstrip('0123456789')
    return {'R': ('Resistor_SMD', 'R_0603_1608Metric'), 'C': ('Capacitor_SMD', 'C_0603_1608Metric'),
            'D': ('LED_SMD', 'LED_0603_1608Metric'),
            'SW': ('Button_Switch_SMD', 'SW_SPST_PTS645Sx43SMTR92'),
            'JP': ('Jumper', 'SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm')}.get(k)

# KiCad's 3D library has no PLCC-32 or 7 x 5 mm oscillator model: plain blocks stand in, for the renders.
# (x, y, z mm, colour), offset (dx, dy, dz) from the footprint origin; KiCad model offsets have y pointing up.
MODELS = {'U2': ((11.4, 14.0, 3.5, '0.12 0.12 0.13'), (-1.27, -5.08, 2.5)),       # flash in its socket, centred on the pads
          'X1': ((7.0, 5.0, 1.6, '0.78 0.78 0.80'), (0, 0, 0))}

PLACE = {
    # memory and decode, along the top
    'U2':  (19, 13, 0),   'U3':  (40, 18, 90),  'U5':  (57, 10, 90),  'U6':  (57, 22, 90),
    # the CPU, pin 1 at the right
    'U1':  (56, 36, 270),
    # clock: J1's CLKOUT or the oscillator, through the jumper and the Schmitt buffer
    'U10': (62, 38, 0),   'R3':  (65.5, 38, 90), 'JP1': (61, 44, 90), 'X1':  (64, 51, 0),
    # J1 and its drivers, top right; the series resistors between them
    'J1':  (70, 12, 90),  'U8':  (78, 30, 270), 'U7':  (98, 30, 270),
    'R4':  (70, 20, 0),   'R5':  (73, 20, 0),   'R6':  (76, 20, 0),   'R7':  (79, 20, 0),  'R8':  (82, 20, 0),
    'JP2': (88, 20, 0),   'JP3': (93, 20, 0),   'C4':  (103, 12, 90), 'R1':  (66, 29, 90), 'R2':  (68.5, 29, 90),
    # below the CPU: address latch, keypad encoder and the keypad header on the bottom edge
    'U4':  (20, 62, 90),  'U9':  (36, 66, 90),  'C1':  (40, 71, 0),   'C2':  (44, 71, 0),  'J3':  (30, 76, 0),
    # bottom right: USB-C power on the bottom edge, reset, LEDs
    'J2':  (85, 76.1, 0), 'R9':  (77, 68, 90),  'R10': (93, 70, 90),  'F1':  (86, 66, 0),  'C3':  (86, 62, 0),
    'D1':  (94, 63, 0),   'R11': (94, 66, 0),
    'U11': (78, 60, 0),   'SW17': (100, 52, 0),
    'D2':  (73, 47, 0),   'R12': (73, 50, 0),
    # 0.1 uF bypass capacitors, each beside its IC's supply pin
    'C10': (56, 55, 0),   'C11': (17.9, 32.5, 0), 'C12': (19, 5, 0),  'C13': (31.7, 10, 0), 'C14': (10, 58, 90),
    'C15': (49.5, 7.5, 90), 'C16': (50.8, 19.5, 90), 'C17': (103.7, 38, 0), 'C18': (83.7, 38, 0),
    'C19': (32.5, 58.4, 90), 'C20': (62, 34.5, 0), 'C21': (78, 56, 0), 'C22': (64, 56, 0),
}
