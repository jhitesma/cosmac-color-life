#!/usr/bin/env python3
"""LIFE-0 netlist -> SVG schematic sheets, BOM and connectivity check.
Parts are drawn as pin-numbered boxes with net labels (net-label style):
pins with the same net name are connected. Power pins are listed under each box.

LIFE-0 is the smallest machine that runs the Life ROM: a CDP1802, a CDP1861
video display controller wired as in its data sheet (Fig. 5), one EPROM, one RAM,
an address latch and a regulator. No decoding logic: A11 picks ROM or RAM.

Pin numbers were checked against: RCA CDP1861C data sheet (terminal assignment,
Fig. 5 system diagram); RCA/Intersil CDP1802 data sheet; Hynix HY6264A (6264 8K x 8
static RAM); and the KiCad symbol libraries where KiCad is installed (see KICAD).
KiCad has no CDP1861 or 2716 symbol."""
import json, html, collections, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))

def T(left, right, power):
    return {'L': left, 'R': right, 'P': power}

TYPES = {
 'CDP1802': T([(1,'CLOCK'),(39,'XTAL'),(3,'/CLEAR'),(2,'/WAIT'),(36,'/INTERRUPT'),(37,'/DMA OUT'),(38,'/DMA IN'),
               (24,'/EF1'),(23,'/EF2'),(22,'/EF3'),(21,'/EF4'),(15,'BUS0'),(14,'BUS1'),(13,'BUS2'),(12,'BUS3'),
               (11,'BUS4'),(10,'BUS5'),(9,'BUS6'),(8,'BUS7')],
              [(25,'MA0'),(26,'MA1'),(27,'MA2'),(28,'MA3'),(29,'MA4'),(30,'MA5'),(31,'MA6'),(32,'MA7'),
               (34,'TPA'),(33,'TPB'),(7,'/MRD'),(35,'/MWR'),(5,'SC1'),(6,'SC0'),(19,'N0'),(18,'N1'),(17,'N2'),(4,'Q')],
              'VDD 40 · VCC 16 · VSS 20'),
 'CDP1861': T([(1,'/CLK'),(4,'TPA'),(5,'TPB'),(21,'SC0'),(22,'SC1'),(10,'DISP ON'),(11,'DISP OFF'),(8,'/RESET'),
               (13,'DI0'),(14,'DI1'),(15,'DI2'),(16,'DI3'),(17,'DI4'),(18,'DI5'),(19,'DI6'),(20,'DI7')],
              [(2,'/DMAO'),(3,'/INT'),(9,'/EFX'),(23,'/CLEAR'),(7,'VIDEO'),(6,'/COMP SYNC')],
              'VDD 24 · VSS 12'),
 '2716': T([(8,'A0'),(7,'A1'),(6,'A2'),(5,'A3'),(4,'A4'),(3,'A5'),(2,'A6'),(1,'A7'),(23,'A8'),(22,'A9'),(19,'A10'),
            (18,'/CE'),(20,'/OE'),(21,'VPP')],
           [(9,'O0'),(10,'O1'),(11,'O2'),(13,'O3'),(14,'O4'),(15,'O5'),(16,'O6'),(17,'O7')], 'VCC 24 · GND 12'),
 '6264': T([(10,'A0'),(9,'A1'),(8,'A2'),(7,'A3'),(6,'A4'),(5,'A5'),(4,'A6'),(3,'A7'),(25,'A8'),(24,'A9'),(21,'A10'),
            (23,'A11'),(2,'A12'),(20,'/CE1'),(26,'CE2'),(22,'/OE'),(27,'/WE')],
           [(11,'I/O0'),(12,'I/O1'),(13,'I/O2'),(15,'I/O3'),(16,'I/O4'),(17,'I/O5'),(18,'I/O6'),(19,'I/O7'),(1,'NC')],
           'VCC 28 · GND 14'),
 '74HC373': T([(3,'1D'),(4,'2D'),(7,'3D'),(8,'4D'),(13,'5D'),(14,'6D'),(17,'7D'),(18,'8D'),(11,'LE'),(1,'/OE')],
              [(2,'1Q'),(5,'2Q'),(6,'3Q'),(9,'4Q'),(12,'5Q'),(15,'6Q'),(16,'7Q'),(19,'8Q')], 'VCC 20 · GND 10'),
 '7805': T([(1,'IN'),(2,'GND')],[(3,'OUT')],''),
 '74HC74': T([(2,'1D'),(3,'1CLK'),(1,'/1CLR'),(4,'/1PRE'),(12,'2D'),(11,'2CLK'),(13,'/2CLR'),(10,'/2PRE')],
             [(5,'1Q'),(6,'/1Q'),(9,'2Q'),(8,'/2Q')], 'VCC 14 · GND 7'),
 'INV6': T([(1,'1A'),(3,'2A'),(5,'3A'),(9,'4A'),(11,'5A'),(13,'6A')],
           [(2,'1Y'),(4,'2Y'),(6,'3Y'),(8,'4Y'),(10,'5Y'),(12,'6Y')], 'VCC 14 · GND 7'),
 'MM74C922': T([(1,'Y1'),(2,'Y2'),(3,'Y3'),(4,'Y4'),(11,'X1'),(10,'X2'),(8,'X3'),(7,'X4'),(5,'OSC'),(6,'KBM'),(13,'/OE')],
               [(17,'A'),(16,'B'),(15,'C'),(14,'D'),(12,'DA')], 'VCC 18 · GND 9'),
 'CONN8': T([(1,'1'),(2,'2'),(3,'3'),(4,'4'),(5,'5'),(6,'6'),(7,'7'),(8,'8')],[],''),
 'JACK': T([(1,'TIP')],[(2,'SLEEVE'),(3,'SWITCH')],''),
 '2PIN': T([(1,'1')],[(2,'2')],''),
 'CONN2': T([(1,'1'),(2,'2')],[],''),
 'RCA': T([(1,'PIN')],[(2,'SLEEVE')],''),
 'NPN': T([(2,'B')],[(3,'C'),(1,'E')],''),
 'SIP9': T([(1,'COM')],[(2,'2'),(3,'3'),(4,'4'),(5,'5'),(6,'6'),(7,'7'),(8,'8'),(9,'9')],''),
}
KICAD = {'CDP1802':'CDP1802ACE', '6264':'HY6264AxP', '74HC373':'74LS373', '7805':'L7805', '74HC74':'74LS74', 'INV6':'74HC04', 'NPN':'2N3904'}

P = {}
def part(ref, typ, value, desc, nets):
    assert ref not in P, ref
    P[ref] = dict(type=typ, value=value, desc=desc, nets=nets)

BUS = [f'BUS{i}' for i in range(8)]
MA = [f'MA{i}' for i in range(8)]

# ---------------- sheet 1: CPU, clock, reset, video ----------------
part('U1', 'CDP1802', 'CDP1802ACE', 'CPU, 8-bit CMOS, 1.76 MHz', {
  1:'CLK', 39:'XTAL', 3:'/CLEAR', 2:'+5V', 36:'/INT', 37:'/DMAOUT', 38:'/DMAIN', 24:'/EF1', 23:'/EF2', 22:'/EF3', 21:'/EF4',
  **{15-i: BUS[i] for i in range(8)}, **{25+i: MA[i] for i in range(8)},
  34:'TPA', 33:'TPB', 7:'/MRD', 35:'/MWR', 5:'SC1', 6:'SC0', 19:'N0', 18:'N1', 17:'N2', 4:'Q'})
part('Y1', '2PIN', '1.76064 MHz', 'Crystal, parallel resonant, HC-18/U (the 1861 data sheet\'s NTSC frequency)', {1:'CLK', 2:'XTAL'})
part('R1', '2PIN', '10 MΩ', 'Oscillator feedback', {1:'CLK', 2:'XTAL'})
part('C1', '2PIN', '22 pF', 'Oscillator load', {1:'CLK', 2:'GND'})
part('C2', '2PIN', '22 pF', 'Oscillator load', {1:'XTAL', 2:'GND'})
part('U2', 'CDP1861', 'CDP1861CE', 'Video display controller ("Pixie"), NTSC, 64 × 32 format here; dmadole\'s AVI1861 replacement fits the same socket', {
  1:'XTAL', 4:'TPA', 5:'TPB', 21:'SC0', 22:'SC1', 10:'N0', 11:'N1', 8:'/RESET',
  **{13+i: BUS[i] for i in range(8)}, 2:'/DMAOUT', 3:'/INT', 9:'/EF1', 23:'/CLEAR', 7:'VID', 6:'/CSYNC'})
part('R2', '2PIN', '10 kΩ', 'Power-on reset (into the 1861\'s Schmitt trigger)', {1:'+5V', 2:'/RESET'})
part('C3', '2PIN', '10 µF 16 V', 'Power-on reset, tantalum', {1:'/RESET', 2:'GND'})
part('D1', '2PIN', '1N4148', 'Reset discharge diode', {1:'+5V', 2:'/RESET'})
part('SW4', '2PIN', 'Pushbutton', 'Reset', {1:'/RESET', 2:'GND'})
part('RN1', 'SIP9', '10 kΩ × 8', 'Bussed SIP, pull-ups: the 1861\'s open-drain /INT and /DMAO, /DMA IN, unused EF2 and EF3', {
  1:'+5V', 2:'/INT', 3:'/DMAOUT', 4:'/DMAIN', 5:'/EF2', 6:'/EF3', 7:'NC', 8:'NC', 9:'NC'})
# Video: a resistor mixer (as on the AVI ELF II, about the same load on the 1861's weak outputs)
# into an emitter follower with a 75 Ω source resistor, as on LIFE-2 and LIFE-3. The ELF II's
# bare mixer gives 2.4 V p-p unloaded but only 0.3 V into a monitor's 75 Ω. Mixer at the base:
# sync 0 V, black 1.27 V, white 2.67 V; at the monitor (75 Ω): 0 / 0.30 / 0.96 V; into a
# high-impedance input: 0 / 0.61 / 2.0 V. Sync tips cut the transistor off, so they sit at 0 V.
part('R3', '2PIN', '2.0 kΩ', 'Video mixer: dots', {1:'VID', 2:'VBASE'})
part('R4', '2PIN', '2.2 kΩ', 'Video mixer: composite sync', {1:'/CSYNC', 2:'VBASE'})
part('R6', '2PIN', '1.2 kΩ', 'Video mixer: to ground, sets the black and white levels', {1:'VBASE', 2:'GND'})
part('Q1', 'NPN', '2N3904', 'Video emitter follower: drives the monitor\'s 75 Ω', {2:'VBASE', 3:'+5V', 1:'VEMIT'})
part('R7', '2PIN', '470 Ω', 'Emitter load', {1:'VEMIT', 2:'GND'})
part('R8', '2PIN', '75 Ω', 'Video source termination: about 1 V p-p into the monitor\'s 75 Ω', {1:'VEMIT', 2:'VIDEO'})
part('J2', 'RCA', 'RCJ-044', 'RCA jack, right angle, yellow: composite video out (Same Sky RCJ-044)', {1:'VIDEO', 2:'GND'})

# ---------------- sheet 2: memory, keys, power ----------------
part('U3', '74HC373', '74HC373', 'Octal latch, high address byte (on TPA); A11 picks ROM or RAM', {
  **{[3,4,7,8,13,14,17,18][i]: MA[i] for i in range(8)}, 11:'TPA', 1:'GND',
  2:'A8', 5:'A9', 6:'A10', 9:'A11', 12:'NC', 15:'NC', 16:'NC', 19:'NC'})
part('U4', '2716', '2716', '2 KB UV EPROM, Life ROM, 0000–07FF (A11 low; AT28C16 EEPROM fits the same socket)', {
  **{[8,7,6,5,4,3,2,1][i]: MA[i] for i in range(8)}, 23:'A8', 22:'A9', 19:'A10',
  18:'A11', 20:'/MRD', 21:'+5V', 9:BUS[0], 10:BUS[1], 11:BUS[2], 13:BUS[3], 14:BUS[4], 15:BUS[5], 16:BUS[6], 17:BUS[7]})
part('U5', '6264', 'HM6264LP-15', '8 KB static RAM, 2 KB used at 0800–0FFF (CE2 = A11)', {
  **{[10,9,8,7,6,5,4,3][i]: MA[i] for i in range(8)}, 25:'A8', 24:'A9', 21:'A10', 23:'GND', 2:'GND', 1:'NC',
  20:'GND', 26:'A11', 22:'/MRD', 27:'/MWR', 11:BUS[0], 12:BUS[1], 13:BUS[2], 15:BUS[3], 16:BUS[4], 17:BUS[5], 18:BUS[6], 19:BUS[7]})
part('RN2', 'SIP9', '10 kΩ × 8', 'Bussed SIP, data bus pull-ups (2716 TTL highs into the CMOS 1802)', {1:'+5V', **{2+i: BUS[i] for i in range(8)}})
# Keypad, wired like the ELF II's: the key code is read with INP 4 and EF4 is low while a key
# is held. N2 is high only during I/O instructions 4-7, and the ROM uses only INP 4 of them.
part('U9', 'MM74C922', 'MM74C922N', '16-key encoder with debounce; outputs enabled by INP 4 (N2)', {
  1:'KY1', 2:'KY2', 3:'KY3', 4:'KY4', 11:'KX1', 10:'KX2', 8:'KX3', 7:'KX4', 5:'KOSC', 6:'KKBM', 13:'/N2',
  17:BUS[0], 16:BUS[1], 15:BUS[2], 14:BUS[3], 12:'KDA'})
part('C6', '2PIN', '0.1 µF', 'Keypad scan oscillator', {1:'KOSC', 2:'GND'})
part('C7', '2PIN', '1 µF', 'Key-bounce mask', {1:'KKBM', 2:'GND'})
part('J3', 'CONN8', 'Molex KK 8-pin', 'Keypad: ribbon to the front-panel hex keypad (key k at row k÷4, column k mod 4)', {
  1:'KY1', 2:'KY2', 3:'KY3', 4:'KY4', 5:'KX1', 6:'KX2', 7:'KX3', 8:'KX4'})
part('U10', 'INV6', 'CD4069UBE', 'Inverters: N2 to the keypad\'s /OE, key held to EF4 (four unused)', {
  1:'N2', 2:'/N2', 3:'KDA', 4:'/EF4', 5:'GND', 6:'NC', 9:'GND', 8:'NC', 11:'GND', 10:'NC', 13:'GND', 12:'NC'})
part('R5', '2PIN', '1 kΩ', 'Q LED current limit', {1:'Q', 2:'QLED'})
part('D2', '2PIN', 'LED, red', 'Q: blinks once a generation', {1:'GND', 2:'QLED'})
part('U6', '7805', 'µA7805C', '+5 V regulator, TO-220', {1:'+9V', 2:'GND', 3:'+5V'})
part('C4', '2PIN', '0.33 µF', 'Regulator input (data sheet value)', {1:'+9V', 2:'GND'})
part('C5', '2PIN', '100 µF 10 V', 'Bulk decoupling, +5 V', {1:'+5V', 2:'GND'})
part('J1', 'CONN2', 'Molex KK 2-pin', 'Power in: 1 +7 to +12 V DC, 2 GND', {1:'+9V', 2:'GND'})

# ---------------- the modern build (LIFE_NETLIST=modern) ----------------
# The same machine from parts on sale today, for the easy-to-make board: the 1.76064 MHz
# crystal is a specialist part now, so a 3.579545 MHz colour-burst oscillator can, halved
# by a 74HC74, clocks the 1802 at 1.79 MHz (a frequency the 1861 data sheet lists: 15.98 kHz
# lines, 60.99 Hz fields). The 1802's XTAL pin still clocks the 1861. An AT28C16 EEPROM and
# an AS6C6264 SRAM go in the same sockets; power comes in on a 2.1 mm barrel jack.
MODERN = os.environ.get('LIFE_NETLIST') == 'modern'
if MODERN:
    # The clock after dmadole's 1802/Mini Pixie card: the textbook Pierce oscillator, one
    # unbuffered CMOS inverter with 1M bias and the 3.579545 MHz crystal between two 18 pF
    # capacitors, then a flip-flop to toggle. It needs no particular logic family beyond the
    # inverter being UNBUFFERED (74HCU04 or CD4069UB; a buffered 74HC04 is the trap), and
    # every part is CMOS, so the 1802 sees full CMOS levels. The divider is a 74HC74 (a
    # CD4013B is only guaranteed to 3.5 MHz at 5 V). Q is the 1802's CLOCK and /Q, the
    # inverted clock, the 1861's /CLK, as on the AVI ELF II. The same 74HCU04 gives the
    # keypad's two inversions, so it replaces U10.
    for r in ('Y1', 'R1', 'C1', 'C2', 'U10'): del P[r]
    part('Y1', '2PIN', '3.579545 MHz', 'Colour-burst crystal, HC-49/U, 18 pF load (e.g. Abracon AB-3.579545MHZ-B2)', {1:'XA', 2:'XB'})
    part('U8', 'INV6', '74HCU04', 'UNBUFFERED inverters: crystal oscillator (gate 3); N2 to the keypad\'s /OE; key held to EF4', {
      1:'N2', 2:'/N2', 3:'KDA', 4:'/EF4', 5:'XA', 6:'XB', 9:'GND', 8:'NC', 11:'GND', 10:'NC', 13:'GND', 12:'NC'})
    part('R1', '2PIN', '1 MΩ', 'Oscillator bias', {1:'XA', 2:'XB'})
    part('C1', '2PIN', '18 pF', 'Crystal load', {1:'XA', 2:'GND'})
    part('C2', '2PIN', '18 pF', 'Crystal load', {1:'XB', 2:'GND'})
    part('U7', '74HC74', '74HC74', 'Divide by 2: Q = 1802 CLOCK 1.79 MHz, /Q = 1861 /CLK (other half unused)', {
      2:'/CLKD', 3:'XB', 1:'+5V', 4:'+5V', 5:'CLK', 6:'/CLKD', 12:'GND', 11:'GND', 13:'+5V', 10:'+5V', 9:'NC', 8:'NC'})
    P['U1']['nets'][39] = 'NC'
    P['U2']['nets'][1] = '/CLKD'
    P['U4'].update(value='AT28C16-15PU', desc='2 KB EEPROM, Life ROM, 0000–07FF (pin 21 is /WE, held high)')
    P['U5'].update(value='AS6C6264-55PCN', desc='8 KB static RAM, 2 KB used at 0800–0FFF (CE2 = A11)')
    del P['J1']
    part('J1', 'JACK', '2.1 mm DC jack', 'Power in, 7–12 V DC, centre positive', {1:'+9V', 2:'GND', 3:'GND'})

SWAPS = {}
BASE = {r: dict(p['nets']) for r, p in P.items()}
def apply_swaps(perms, copy=False):
    return P

BYP = []
_n = 10
for ref in sorted([r for r in P if r[0] in 'UX' and r != 'U6'], key=lambda r: (r[0], int(r[1:]))):
    pins = [TYPES[P[ref]['type']]['P'].split(' · ')[0]] + (['VCC 16'] if ref == 'U1' else [])
    for pin in pins:
        part(f'C{_n}', '2PIN', '0.1 µF', 'Ceramic disc bypass, at the IC supply pin', {1:'+5V', 2:'GND'})
        BYP.append((f'C{_n}', f'{ref} {pin}')); _n += 1
BYP += [('C5', 'U6 out')]

SHEETS = [
  ('1', 'CPU, clock, reset and video', [['U1'], ['U2'] + (['Y1', 'U8', 'R1', 'C1', 'C2', 'U7'] if MODERN else ['Y1', 'R1', 'C1', 'C2']), ['R2', 'C3', 'D1', 'SW4', 'RN1', 'R3', 'R4', 'R6', 'Q1', 'R7', 'R8', 'J2']]),
  ('2', 'Memory, keypad, power and decoupling', [['U3', 'U4'], ['U5', 'RN2'], ['U9', 'C6', 'C7'] + ([] if MODERN else ['U10']), ['J3', 'R5', 'D2', 'U6', 'C4', 'J1']]),
]
POWER_NETS = ('+5V', 'GND', '+9V')

# ---------------- checks ----------------
def check():
    cnt = collections.defaultdict(list)
    for ref, p in P.items():
        typ = TYPES[p['type']]
        pins = {n for n, _ in typ['L'] + typ['R']}
        missing = pins - set(p['nets'])
        extra = set(p['nets']) - pins
        assert not missing, (ref, 'unassigned pins', missing)
        assert not extra, (ref, 'unknown pins', extra)
        for pin, net in p['nets'].items():
            if net != 'NC': cnt[net].append(f'{ref}.{pin}')
    placed = [r for s in SHEETS for col in s[2] for r in col] + [c for c, _ in BYP]
    assert sorted(placed) == sorted(P), set(P) ^ set(placed)
    single = {n: v for n, v in cnt.items() if len(v) < 2}
    return cnt, single

def kicad_check():
    """Our pin numbers (signals + power) must be exactly the KiCad symbol's."""
    try: import kicad_pins
    except ImportError: return None
    bad = []; done = 0
    for typ, sym in KICAD.items():
        kp = kicad_pins.pins(sym)
        if kp is None: continue
        t = TYPES[typ]
        ours = {n for n, _ in t['L'] + t['R']} | {int(w) for w in t['P'].replace(',', ' ').split() if w.isdigit()}
        theirs = {int(k) for k in kp if k.isdigit()}
        if ours != theirs: bad.append((typ, sym, sorted(ours ^ theirs)))
        done += 1
    return done, bad

def esc(s): return html.escape(s)

# ---------------- drawing ----------------
PIN = 17; STUB = 24; BOXW = 112; LAB = 92; COLW = LAB + STUB + BOXW + STUB + LAB + 34
def sym2(ref, x, y):
    p = P[ref]; n1, n2 = p['nets'][1], p['nets'][2]
    cy = y + 16; sx = x + LAB + STUB; sw = BOXW; mx = sx + sw / 2
    k = ref.rstrip('0123456789')
    o = [f'<text class="rf" x="{sx}" y="{y-2}">{esc(ref)}</text><text class="vl" x="{sx+sw}" y="{y-2}" text-anchor="end">{esc(p["value"])}</text>']
    def wire(a, b): o.append(f'<line class="pn" x1="{a}" y1="{cy}" x2="{b}" y2="{cy}"/>')
    if k == 'R':
        pts = ' '.join(f'{mx-24+i*6},{cy + (0 if i in (0, 8) else (-6 if i % 2 else 6))}' for i in range(9))
        wire(sx - STUB, mx - 24); wire(mx + 24, sx + sw + STUB); o.append(f'<polyline class="bx" points="{pts}"/>')
    elif k == 'C':
        wire(sx - STUB, mx - 4); wire(mx + 4, sx + sw + STUB)
        o.append(f'<line class="bx" x1="{mx-4}" y1="{cy-10}" x2="{mx-4}" y2="{cy+10}"/>')
        if 'µF' in p['value'] and not p['value'].startswith('0.') and not p['value'].startswith('1 µF'):
            o.append(f'<path class="bx" d="M{mx+8} {cy-10}Q{mx+3} {cy} {mx+8} {cy+10}"/><text class="no" x="{mx-14}" y="{cy-6}">+</text>')
        else: o.append(f'<line class="bx" x1="{mx+4}" y1="{cy-10}" x2="{mx+4}" y2="{cy+10}"/>')
    elif k == 'Y':
        wire(sx - STUB, mx - 10); wire(mx + 10, sx + sw + STUB)
        o.append(f'<line class="bx" x1="{mx-10}" y1="{cy-9}" x2="{mx-10}" y2="{cy+9}"/><line class="bx" x1="{mx+10}" y1="{cy-9}" x2="{mx+10}" y2="{cy+9}"/><rect class="bx" x="{mx-6}" y="{cy-11}" width="12" height="22"/>')
    elif k == 'D':
        wire(sx - STUB, mx - 8); wire(mx + 8, sx + sw + STUB)          # pin 1 = cathode (bar), pin 2 = anode
        o.append(f'<path class="bx" d="M{mx+8} {cy-8}L{mx-8} {cy}L{mx+8} {cy+8}Z"/><line class="bx" x1="{mx-8}" y1="{cy-8}" x2="{mx-8}" y2="{cy+8}"/>')
    else:   # switch
        wire(sx - STUB, mx - 14); wire(mx + 14, sx + sw + STUB)
        o.append(f'<circle class="bx" cx="{mx-14}" cy="{cy}" r="2.5"/><circle class="bx" cx="{mx+14}" cy="{cy}" r="2.5"/><line class="bx" x1="{mx-12}" y1="{cy-3}" x2="{mx+13}" y2="{cy-11}"/>')
    for net, xx, anc in ((n1, sx - STUB - 3, 'end'), (n2, sx + sw + STUB + 3, 'start')):
        cls = 'nt pw' if net in POWER_NETS else 'nt'
        o.append(f'<text class="{cls}" x="{xx}" y="{cy+3.5}" text-anchor="{anc}">{esc(net)}</text>')
    return '\n'.join(o), 34

def sym(ref, x, y):
    p = P[ref]; t = TYPES[p['type']]
    if p['type'] == '2PIN': return sym2(ref, x, y)
    L, R = t['L'], t['R']
    rows = max(len(L), len(R), 1)
    h = rows * PIN + 12
    bx = x + LAB + STUB
    out = [f'<text class="rf" x="{bx}" y="{y-20}">{esc(ref)}</text><text class="vl" x="{bx}" y="{y-6}">{esc(p["value"])}</text>',
           f'<rect class="bx" x="{bx}" y="{y}" width="{BOXW}" height="{h}"/>']
    for side, pins in (('L', L), ('R', R)):
        for i, (num, name) in enumerate(pins):
            py = y + 6 + PIN * i + PIN / 2
            net = p['nets'][num]
            pw = ' pw' if net in POWER_NETS else ''
            if side == 'L':
                x0, x1 = bx - STUB, bx
                out.append(f'<line class="pn" x1="{x0}" y1="{py}" x2="{x1}" y2="{py}"/>')
                out.append(f'<text class="nm" x="{bx+5}" y="{py+3.5}">{esc(name)}</text>')
                out.append(f'<text class="no" x="{x1-3}" y="{py-3}" text-anchor="end">{num}</text>')
                out.append(f'<text class="nc" x="{x0-3}" y="{py+3.5}" text-anchor="end">×</text>' if net == 'NC'
                           else f'<text class="nt{pw}" x="{x0-3}" y="{py+3.5}" text-anchor="end">{esc(net)}</text>')
            else:
                x0, x1 = bx + BOXW, bx + BOXW + STUB
                out.append(f'<line class="pn" x1="{x0}" y1="{py}" x2="{x1}" y2="{py}"/>')
                out.append(f'<text class="nm" x="{x0-5}" y="{py+3.5}" text-anchor="end">{esc(name)}</text>')
                out.append(f'<text class="no" x="{x0+3}" y="{py-3}">{num}</text>')
                out.append(f'<text class="nc" x="{x1+3}" y="{py+3.5}">×</text>' if net == 'NC'
                           else f'<text class="nt{pw}" x="{x1+3}" y="{py+3.5}">{esc(net)}</text>')
    fy = y + h + 13
    if t['P']: out.append(f'<text class="vl" x="{bx}" y="{fy}">{esc(t["P"])}</text>'); fy += 13
    return '\n'.join(out), fy - y + 18

def sheet(num, title, cols):
    parts = []; heights = []
    x = 10
    for col in cols:
        y = 66
        for ref in col:
            s, h = sym(ref, x, y)
            parts.append(s); y += h + (22 if P[ref]['type'] == '2PIN' else 30)
        heights.append(y)
        x += COLW
    if num == str(len(SHEETS)):
        y0 = max(heights) + 10; per = 10; cw = 74
        rows = [BYP[i:i+per] for i in range(0, len(BYP), per)]
        parts.append(f'<text class="rf" x="10" y="{y0}">Decoupling</text><text class="vl" x="100" y="{y0}">one 0.1 µF ceramic at every IC supply pin, plus bulk tantalums</text>')
        y = y0 + 22
        for row in rows:
            xr = 40 + cw * len(row)
            parts.append(f'<line class="pn" x1="30" y1="{y}" x2="{xr}" y2="{y}"/><text class="nt pw" x="26" y="{y+4}" text-anchor="end">+5V</text>')
            parts.append(f'<line class="pn" x1="30" y1="{y+56}" x2="{xr}" y2="{y+56}"/><text class="nt pw" x="26" y="{y+60}" text-anchor="end">GND</text>')
            for k, (c, at) in enumerate(row):
                cx = 60 + cw * k
                pol = P[c]['value'].startswith('10')
                parts.append(f'<line class="pn" x1="{cx}" y1="{y}" x2="{cx}" y2="{y+24}"/><line class="pn" x1="{cx}" y1="{y+32}" x2="{cx}" y2="{y+56}"/>'
                             f'<line class="bx" x1="{cx-9}" y1="{y+24}" x2="{cx+9}" y2="{y+24}"/>'
                             + (f'<path class="bx" d="M{cx-9} {y+35}Q{cx} {y+28} {cx+9} {y+35}"/><text class="no" x="{cx+10}" y="{y+20}">+</text>' if pol else f'<line class="bx" x1="{cx-9}" y1="{y+32}" x2="{cx+9}" y2="{y+32}"/>')
                             + f'<circle cx="{cx}" cy="{y}" r="2" fill="currentColor"/><circle cx="{cx}" cy="{y+56}" r="2" fill="currentColor"/>'
                             f'<text class="rf" x="{cx+5}" y="{y+72}" style="font-size:11px">{esc(c)}</text><text class="vl" x="{cx+5}" y="{y+84}" style="font-size:10px">{esc(at)}</text>')
            y += 104
        heights.append(y); x = max(x, 60 + cw * per + 20)
    W = max(x, 560); H = max(heights) + 70
    head = (f'<text class="ttl" x="10" y="22">{esc(title)}</text>'
            f'<g transform="translate({W-430},{H-62})"><rect class="bx" width="420" height="54"/><line class="pn" x1="0" y1="27" x2="420" y2="27"/><line class="pn" x1="320" y1="0" x2="320" y2="54"/>'
            f'<text class="rf" x="8" y="19">LIFE-0 Life unit</text><text class="vl" x="328" y="19">Rev D</text>'
            f'<text class="vl" x="8" y="45">{esc(title)}</text><text class="vl" x="328" y="45">Sheet {num} of {len(SHEETS)}</text></g>')
    css = ('<style>svg.sch .bx{fill:none;stroke:currentColor;stroke-width:1.4}svg.sch .pn{stroke:currentColor;stroke-width:1.1}'
           'svg.sch .nm{font:11px "Share Tech Mono",monospace;fill:currentColor}svg.sch .no{font:9px "Share Tech Mono",monospace;fill:#888}'
           'svg.sch .nt{font:11px "Share Tech Mono",monospace;fill:#c8202d}svg.sch .pw{fill:#3a7d44}svg.sch .nc{font:12px sans-serif;fill:#888}'
           'svg.sch .rf{font:700 13px Archivo,sans-serif;fill:currentColor}svg.sch .vl{font:11px Archivo,sans-serif;fill:#888}'
           'svg.sch .ttl{font:700 15px Archivo,sans-serif;fill:currentColor}</style>')
    return f'<svg class="sch" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Schematic sheet {num}: {esc(title)}">{css}{head}{"".join(parts)}</svg>'

def bom():
    groups = collections.OrderedDict()
    order = lambda r: (r.rstrip('0123456789'), int(''.join(c for c in r if c.isdigit()) or 0))
    for ref in sorted(P, key=order):
        p = P[ref]
        desc = p['desc']
        groups.setdefault((p['value'], desc), []).append(ref)
    def rng(rs):
        out = []; pre = lambda r: r.rstrip('0123456789'); num = lambda r: int(r[len(pre(r)):])
        i = 0
        while i < len(rs):
            j = i
            while j + 1 < len(rs) and pre(rs[j+1]) == pre(rs[i]) and num(rs[j+1]) == num(rs[j]) + 1: j += 1
            if j - i == 1: out.extend([rs[i], rs[j]])
            else: out.append(rs[i] if j == i else f'{rs[i]}–{rs[j]}')
            i = j + 1
        return ', '.join(out)
    rows = [dict(qty=len(refs), refs=rng(refs), part=val, desc=desc) for (val, desc), refs in groups.items()]
    pins = {'CDP1802':40, 'CDP1861':24, '6264':28, '2716':24, '74HC373':20, '74HC74':14, 'INV6':14, 'MM74C922':18}
    sizes = collections.Counter(pins[P[r]['type']] for r in P if P[r]['type'] in pins)
    for n in sorted(sizes, reverse=True):
        rows.append(dict(qty=sizes[n], refs='—', part=f'{n}-pin DIP socket', desc='Low-profile socket'))
    rows += [dict(qty=16, refs='SW1–SW16', part='Key switch', desc='Front-panel hex keypad, keycaps 0–F (COSMAC layout), on a ribbon to J3'),
             dict(qty=1, refs='—', part='Heatsink', desc='TO-220 clip-on, for U6'),
             dict(qty=1, refs='—', part='Monitor', desc='Any black-and-white or colour monitor or TV with a composite video input (NTSC timing: 15.72 kHz lines, 60 Hz fields)'),
             dict(qty=1, refs='—', part='PCB', desc='Logic board')]
    return rows

if __name__ == '__main__':
    cnt, single = check()
    if single:
        for n, v in single.items(): print('SINGLE', n, v)
        sys.exit('single-pin nets')
    kc = kicad_check()
    if kc is None: print('KiCad pin cross-check skipped (KiCad not installed)')
    else:
        done, bad = kc
        for b in bad: print('KICAD MISMATCH', b)
        if bad: sys.exit('pin numbers differ from the KiCad symbols')
        print(f'KiCad pin cross-check: {done} part types match')
    svgs = [sheet(*s) for s in SHEETS]
    rows = bom()
    key = lambda s: (s.split('.')[0].rstrip('0123456789'), int(''.join(c for c in s.split('.')[0] if c.isdigit()) or 0), int(s.split('.')[1]))
    netlist = '\n'.join(f'{n:<9} {" ".join(sorted(v, key=key))}' for n, v in sorted(cnt.items()))
    json.dump({'svgs': svgs, 'titles': [f'Sheet {s[0]}: {s[1]}' for s in SHEETS], 'bom': rows, 'netlist': netlist,
               'nparts': len(P), 'nnets': len(cnt)}, open(sys.argv[1] if len(sys.argv) > 1 else 'schem.json', 'w'))
    print('parts', len(P), 'nets', len(cnt), 'single-pin nets', len(single), 'BOM lines', len(rows))
