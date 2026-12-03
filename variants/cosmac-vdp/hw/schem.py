#!/usr/bin/env python3
"""LIFE-4 host board netlist -> SVG schematic sheets, BOM and connectivity check.
A modern board: surface-mount parts wherever there is one, USB-C power, a reset
supervisor, buffered lines to the COSMAC VDP card on J1, and a header for the shared keypad.
Through-hole only where it pays: the 1802 (socketed, to swap parts while overclocking),
the flash (PLCC socket, to reprogram it), the 74C922 (DIP only), J1, J3 and the clock jumper.

Pin numbers were checked against: RCA/Intersil CDP1802 data sheet; Microchip SST39SF010A
data sheet (32-PLCC numbered as the 32-DIP); Alliance AS6C62256 data sheet (SOIC-28 as
DIP-28); TI MM74C922 data sheet; Maxim MAX811 data sheet (SOT-143); Nexperia 74LVC1G17
(SOT-23-5); the COSMAC VDP SPEC v0.2 section 3.1 for J1; and, where KiCad is installed,
the KiCad symbol libraries (cross-checked automatically below, see KICAD)."""
import json, html, collections, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))

# ---------------- part types: pin -> (name, side) ; power pins ----------------
def T(left, right, power):
    return {'L': left, 'R': right, 'P': power}

TYPES = {
 'CDP1802': T([(1,'CLOCK'),(39,'XTAL'),(3,'/CLEAR'),(2,'/WAIT'),(36,'/INTERRUPT'),(37,'/DMA OUT'),(38,'/DMA IN'),
               (24,'/EF1'),(23,'/EF2'),(22,'/EF3'),(21,'/EF4'),(15,'BUS0'),(14,'BUS1'),(13,'BUS2'),(12,'BUS3'),
               (11,'BUS4'),(10,'BUS5'),(9,'BUS6'),(8,'BUS7')],
              [(25,'MA0'),(26,'MA1'),(27,'MA2'),(28,'MA3'),(29,'MA4'),(30,'MA5'),(31,'MA6'),(32,'MA7'),
               (34,'TPA'),(33,'TPB'),(7,'/MRD'),(35,'/MWR'),(5,'SC1'),(6,'SC0'),(19,'N0'),(18,'N1'),(17,'N2'),(4,'Q')],
              'VDD 40 · VCC 16 · VSS 20'),
 'SST39SF010': T([(12,'A0'),(11,'A1'),(10,'A2'),(9,'A3'),(8,'A4'),(7,'A5'),(6,'A6'),(5,'A7'),(27,'A8'),(26,'A9'),
                  (23,'A10'),(25,'A11'),(4,'A12'),(28,'A13'),(29,'A14'),(3,'A15'),(2,'A16'),
                  (22,'/CE'),(24,'/OE'),(31,'/WE'),(1,'NC'),(30,'NC')],
                 [(13,'DQ0'),(14,'DQ1'),(15,'DQ2'),(17,'DQ3'),(18,'DQ4'),(19,'DQ5'),(20,'DQ6'),(21,'DQ7')],
                 'VDD 32 · VSS 16'),
 '62256': T([(10,'A0'),(9,'A1'),(8,'A2'),(7,'A3'),(6,'A4'),(5,'A5'),(4,'A6'),(3,'A7'),(25,'A8'),(24,'A9'),(21,'A10'),
             (23,'A11'),(2,'A12'),(26,'A13'),(1,'A14'),(20,'/CS'),(22,'/OE'),(27,'/WE')],
            [(11,'I/O0'),(12,'I/O1'),(13,'I/O2'),(15,'I/O3'),(16,'I/O4'),(17,'I/O5'),(18,'I/O6'),(19,'I/O7')], 'VCC 28 · GND 14'),
 '74HC373': T([(3,'1D'),(4,'2D'),(7,'3D'),(8,'4D'),(13,'5D'),(14,'6D'),(17,'7D'),(18,'8D'),(11,'LE'),(1,'/OE')],
              [(2,'1Q'),(5,'2Q'),(6,'3Q'),(9,'4Q'),(12,'5Q'),(15,'6Q'),(16,'7Q'),(19,'8Q')], 'VCC 20 · GND 10'),
 '74HC245': T([(1,'DIR'),(19,'/OE'),(2,'A1'),(3,'A2'),(4,'A3'),(5,'A4'),(6,'A5'),(7,'A6'),(8,'A7'),(9,'A8')],
              [(18,'B1'),(17,'B2'),(16,'B3'),(15,'B4'),(14,'B5'),(13,'B6'),(12,'B7'),(11,'B8')], 'VCC 20 · GND 10'),
 '74HC244': T([(1,'/1G'),(2,'1A1'),(4,'1A2'),(6,'1A3'),(8,'1A4'),(19,'/2G'),(11,'2A1'),(13,'2A2'),(15,'2A3'),(17,'2A4')],
              [(18,'1Y1'),(16,'1Y2'),(14,'1Y3'),(12,'1Y4'),(9,'2Y1'),(7,'2Y2'),(5,'2Y3'),(3,'2Y4')], 'VCC 20 · GND 10'),
 '74HC139': T([(1,'/1G'),(2,'1A'),(3,'1B'),(15,'/2G'),(14,'2A'),(13,'2B')],
              [(4,'/1Y0'),(5,'/1Y1'),(6,'/1Y2'),(7,'/1Y3'),(12,'/2Y0'),(11,'/2Y1'),(10,'/2Y2'),(9,'/2Y3')], 'VCC 16 · GND 8'),
 '74HC04': T([(1,'1A'),(3,'2A'),(5,'3A'),(9,'4A'),(11,'5A'),(13,'6A')],
             [(2,'1Y'),(4,'2Y'),(6,'3Y'),(8,'4Y'),(10,'5Y'),(12,'6Y')], 'VCC 14 · GND 7'),
 'MM74C922': T([(1,'Y1'),(2,'Y2'),(3,'Y3'),(4,'Y4'),(11,'X1'),(10,'X2'),(8,'X3'),(7,'X4'),(5,'OSC'),(6,'KBM'),(13,'/OE')],
               [(17,'A'),(16,'B'),(15,'C'),(14,'D'),(12,'DA')], 'VCC 18 · GND 9'),
 '74LVC1G17': T([(2,'A'),(1,'NC')], [(4,'Y')], 'VCC 5 · GND 3'),
 'MAX811': T([(3,'/MR')], [(2,'/RESET')], 'VCC 4 · GND 1'),
 'XO': T([(1,'OE')], [(3,'OUT')], 'VDD 4 · GND 2'),
 'IDC20': T([(i,'') for i in range(1, 21, 2)], [(i,'') for i in range(2, 21, 2)], ''),
 'USBC6': T([('A9','VBUS'),('B9','VBUS'),('A5','CC1'),('B5','CC2')], [('A12','GND'),('B12','GND'),('SH','SHIELD')], ''),
 'HDR3': T([(1,'1'),(2,'2'),(3,'3')], [], ''),
 'HDR8': T([(1,'Y1'),(2,'Y2'),(3,'Y3'),(4,'Y4')], [(5,'X1'),(6,'X2'),(7,'X3'),(8,'X4')], ''),
 '2PIN': T([(1,'1')],[(2,'2')],''),
}
# J1's pins by name, for the drawing (SPEC v0.2 section 3.1)
J1NAMES = {1:'GND', 2:'+5V', 3:'D0', 4:'D1', 5:'D2', 6:'D3', 7:'D4', 8:'D5', 9:'D6', 10:'D7', 11:'N0', 12:'N1',
           13:'N2', 14:'MRD', 15:'TPB', 16:'/CLEAR', 17:'/INT', 18:'/FLAG', 19:'GND', 20:'CLKOUT'}
TYPES['IDC20'] = T([(i, J1NAMES[i]) for i in range(1, 21, 2)], [(i, J1NAMES[i]) for i in range(2, 21, 2)], '')
# Same pinout in the KiCad libraries (HC parts share the LS pinout where KiCad has no HC symbol)
KICAD = {'CDP1802':'CDP1802ACE', 'SST39SF010':'SST39SF010', '62256':'HM62256BLP', '74HC373':'74HC373',
         '74HC245':'74HC245', '74HC244':'74HC244', '74HC139':'74LS139', '74HC04':'74HC04',
         '74LVC1G17':'74LVC1G17', 'MAX811':'MAX811MEUS-T', 'XO':'SG-8002CA', 'USBC6':'USB_C_Receptacle_PowerOnly_6P'}

P = {}      # ref -> dict(type, value, desc, nets{pin:net})
def part(ref, typ, value, desc, nets):
    assert ref not in P, ref
    P[ref] = dict(type=typ, value=value, desc=desc, nets=nets)

BUS = [f'BUS{i}' for i in range(8)]
A = [f'A{i}' for i in range(16)]     # A0-A7 are the 1802's MA lines; A8-A15 come from the latch
CD = [f'CD{i}' for i in range(8)]    # the card's side of the data buffer, J1 D0-D7

# ---------------- sheet 1: CPU, clock and reset ----------------
part('U1', 'CDP1802', 'CDP1802ACE', 'CPU, 8-bit CMOS, overclocked: 1.8–12 MHz from the card, socketed', {
  1:'CLK', 39:'NC', 3:'/CLEAR', 2:'+5V', 36:'/IRQ', 37:'+5V', 38:'+5V', 24:'/EF1', 23:'+5V', 22:'/EF3', 21:'+5V',
  **{15-i: BUS[i] for i in range(8)}, **{25+i: A[i] for i in range(8)},
  34:'TPA', 33:'TPB', 7:'/MRD', 35:'/MWR', 5:'NC', 6:'NC', 19:'N0', 18:'N1', 17:'N2', 4:'Q'})
part('U10', '74LVC1G17', '74LVC1G17', 'Schmitt-trigger buffer: squares up the clock after the ribbon cable', {
  1:'NC', 2:'CLKSEL', 4:'CLK'})
part('JP1', 'HDR3', '1×3 header + shunt', 'Clock source: 1–2 the card\'s CLKOUT (normal), 2–3 the on-board oscillator', {
  1:'CLKOUT', 2:'CLKSEL', 3:'XCLK'})
part('R3', '2PIN', '100 kΩ', 'Holds the clock input low with no shunt or no card', {1:'CLKSEL', 2:'GND'})
part('X1', 'XO', '3.579545 MHz', 'Fallback clock: 5 V CMOS oscillator, 7 × 5 mm, for bring-up or a card without CLKOUT', {
  1:'+5V', 3:'XCLK'})
part('U11', 'MAX811', 'MAX811MEUS', 'Reset supervisor: holds /CLEAR low at least 140 ms after +5 V is good, and while SW17 is held', {
  3:'/MR', 2:'/CLEAR'})
part('SW17', '2PIN', 'Tactile switch 6 × 6 mm', 'Reset', {1:'/MR', 2:'GND'})
part('R1', '2PIN', '10 kΩ', 'Pull-up, /INTERRUPT (the card\'s /INT reaches it only through JP2)', {1:'+5V', 2:'/IRQ'})
part('R2', '2PIN', '10 kΩ', 'Pull-up, /EF1: the card\'s /FLAG is open drain', {1:'+5V', 2:'/EF1'})
part('U6', '74HC04', '74HC04', 'Hex inverter: RAM select, key DA to EF3, Q LED driver, read strobe for the decoder', {
  1:'A15', 2:'/A15', 3:'KDA', 4:'/EF3', 5:'Q', 6:'/QLED', 9:'/MRD', 8:'RD', 11:'GND', 10:'NC', 13:'GND', 12:'NC'})
part('D2', '2PIN', 'LED amber', 'Q: toggles once a generation', {1:'/QLED', 2:'QLA'})
part('R12', '2PIN', '1 kΩ', 'Q LED current', {1:'+5V', 2:'QLA'})

# ---------------- sheet 2: memory and I/O decoding ----------------
part('U4', '74HC373', '74HC373', 'Octal latch, high address byte (on TPA)', {
  3:A[0], 4:A[1], 7:A[2], 8:A[3], 13:A[4], 14:A[5], 17:A[6], 18:A[7], 11:'TPA', 1:'GND',
  2:A[8], 5:A[9], 6:A[10], 9:A[11], 12:A[12], 15:A[13], 16:A[14], 19:A[15]})
part('U2', 'SST39SF010', 'SST39SF010A-70', '128 KB flash, 70 ns, PLCC-32 in a socket: Life ROM at 0000–7FFF (A15, A16 held low)', {
  12:A[0], 11:A[1], 10:A[2], 9:A[3], 8:A[4], 7:A[5], 6:A[6], 5:A[7], 27:A[8], 26:A[9], 23:A[10], 25:A[11],
  4:A[12], 28:A[13], 29:A[14], 3:'GND', 2:'GND', 22:A[15], 24:'/MRD', 31:'+5V', 1:'NC', 30:'NC',
  13:BUS[0], 14:BUS[1], 15:BUS[2], 17:BUS[3], 18:BUS[4], 19:BUS[5], 20:BUS[6], 21:BUS[7]})
part('U3', '62256', 'AS6C62256-55SCN', '32 KB static RAM, 55 ns, SOIC-28: 8000–FFFF', {
  **{[10,9,8,7,6,5,4,3,25,24,21,23,2,26,1][i]: A[i] for i in range(15)},
  20:'/A15', 22:'/MRD', 27:'/MWR', 11:BUS[0], 12:BUS[1], 13:BUS[2], 15:BUS[3], 16:BUS[4], 17:BUS[5], 18:BUS[6], 19:BUS[7]})
part('U5', '74HC139', '74HC139', 'I/O decode: /VSEL = N1·/N2 (ports 2, 3, the card); /KRD = N0·/N1 while /MRD is high (INP 1)', {
  1:'GND', 2:'N1', 3:'N2', 4:'NC', 5:'/VSEL', 6:'NC', 7:'NC',
  15:'RD', 14:'N0', 13:'N1', 12:'NC', 11:'/KRD', 10:'NC', 9:'NC'})

# ---------------- sheet 3: the COSMAC VDP card on J1 ----------------
part('U7', '74HC245', '74HC245', 'Data bus buffer to the card, on for ports 2 and 3; DIR = /MRD (INP: card to 1802)', {
  1:'/MRD', 19:'/VSEL', **{2+i: CD[i] for i in range(8)}, **{18-i: BUS[i] for i in range(8)}})
part('U8', '74HC244', '74HC244', 'Line driver: N0–N2, MRD and TPB down the ribbon to the card', {
  1:'GND', 19:'GND', 2:'N0', 4:'N1', 6:'N2', 8:'/MRD', 11:'TPB', 13:'GND', 15:'GND', 17:'GND',
  18:'BN0', 16:'BN1', 14:'BN2', 12:'BMRD', 9:'BTPB', 7:'NC', 5:'NC', 3:'NC'})
for i, (b, c) in enumerate((('BN0', 'CN0'), ('BN1', 'CN1'), ('BN2', 'CN2'), ('BMRD', 'CMRD'), ('BTPB', 'CTPB'))):
    part(f'R{4+i}', '2PIN', '33 Ω', 'Series termination into the ribbon cable', {1:b, 2:c})
part('J1', 'IDC20', '2×10 IDC, shrouded', 'COSMAC VDP card (SPEC v0.2 §3.1): 20-way ribbon, keyed', {
  1:'GND', 2:'+5V', **{3+i: CD[i] for i in range(8)}, 11:'CN0', 12:'CN1', 13:'CN2', 14:'CMRD', 15:'CTPB',
  16:'CCLR', 17:'/CINT', 18:'/EF1', 19:'GND', 20:'CLKOUT'})
part('JP2', '2PIN', 'Open', 'Solder jumper, open. Close to give the card\'s /INT to the 1802\'s /INTERRUPT (the Life ROM does not use it)', {
  1:'/CINT', 2:'/IRQ'})
part('JP3', '2PIN', 'Open', 'Solder jumper, open. Close to reset the card\'s registers with the 1802 (open keeps the picture through a reset)', {
  1:'/CLEAR', 2:'CCLR'})
part('C4', '2PIN', '10 µF', 'Ceramic, X5R 0805: bulk at J1, the card draws up to 300 mA', {1:'+5V', 2:'GND'})

# ---------------- sheet 4: keypad, power ----------------
part('U9', 'MM74C922', 'MM74C922N', '16-key encoder with debounce, DIP-18; outputs enabled by INP 1', {
  1:'KY1', 2:'KY2', 3:'KY3', 4:'KY4', 11:'KX1', 10:'KX2', 8:'KX3', 7:'KX4', 5:'KOSC', 6:'KKBM', 13:'/KRD',
  17:BUS[0], 16:BUS[1], 15:BUS[2], 14:BUS[3], 12:'KDA'})
part('C1', '2PIN', '0.1 µF', 'Keypad scan oscillator', {1:'KOSC', 2:'GND'})
part('C2', '2PIN', '1 µF', 'Key-bounce mask', {1:'KKBM', 2:'GND'})
part('J3', 'HDR8', 'Molex KK 8-pin', 'Keypad, bottom edge: rows Y1–Y4 on pins 1–4, columns X1–X4 on 5–8 (key k at row k÷4, column k mod 4), as on LIFE-0 to LIFE-2, for the shared keypad', {
  1:'KY1', 2:'KY2', 3:'KY3', 4:'KY4', 5:'KX1', 6:'KX2', 7:'KX3', 8:'KX4'})
part('J2', 'USBC6', 'USB-C, power only', 'Power in: 5 V from any USB charger (GCT USB4125 or similar)', {
  'A9':'VBUS', 'B9':'VBUS', 'A5':'CC1', 'B5':'CC2', 'A12':'GND', 'B12':'GND', 'SH':'GND'})
part('R9', '2PIN', '5.1 kΩ', 'CC1 pull-down: asks the charger for 5 V', {1:'CC1', 2:'GND'})
part('R10', '2PIN', '5.1 kΩ', 'CC2 pull-down', {1:'CC2', 2:'GND'})
part('F1', '2PIN', 'PTC 750 mA', 'Resettable fuse, 1206', {1:'VBUS', 2:'+5V'})
part('C3', '2PIN', '22 µF', 'Ceramic, X5R 0805: bulk at the power input', {1:'+5V', 2:'GND'})
part('D1', '2PIN', 'LED green', 'Power', {1:'GND', 2:'PLA'})
part('R11', '2PIN', '1 kΩ', 'Power LED current', {1:'+5V', 2:'PLA'})

BYP = []
_n = 10
for ref in sorted([r for r in P if r[0] in 'UX'], key=lambda r: (r[0] != 'U', int(r[1:]))):
    pins = [TYPES[P[ref]['type']]['P'].split(' · ')[0]] + (['VCC 16'] if ref == 'U1' else [])
    for pin in pins:
        part(f'C{_n}', '2PIN', '0.1 µF', 'Ceramic bypass, X7R 0603, at the IC supply pin', {1:'+5V', 2:'GND'})
        BYP.append((f'C{_n}', f'{ref} {pin}')); _n += 1
BYP += [('C3', 'input bulk'), ('C4', 'J1 bulk')]

SHEETS = [
  ('1', 'CPU, clock and reset', [['U1'], ['U10', 'JP1', 'R3', 'X1', 'U11', 'SW17', 'R1', 'R2'], ['U6', 'D2', 'R12']]),
  ('2', 'Memory and I/O decoding', [['U4', 'U2'], ['U3', 'U5']]),
  ('3', 'COSMAC VDP card on J1', [['U7', 'U8'], ['J1', 'R4', 'R5', 'R6', 'R7', 'R8', 'JP2', 'JP3']]),
  ('4', 'Keypad, power and decoupling', [['U9', 'C1', 'C2', 'J3'], ['J2', 'R9', 'R10', 'F1', 'D1', 'R11']]),
]
POWER_NETS = ('+5V', 'GND', 'VBUS')
REV = 'Rev A (draft)'
TITLE = 'LIFE-4 host board'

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
        ours = {str(n) for n, _ in t['L'] + t['R']} | {w for w in t['P'].replace(',', ' ').split() if w.isdigit()}
        theirs = set(kp)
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
    elif k == 'F':
        wire(sx - STUB, mx - 16); wire(mx + 16, sx + sw + STUB)
        o.append(f'<rect class="bx" x="{mx-16}" y="{cy-6}" width="32" height="12"/><line class="pn" x1="{mx-16}" y1="{cy}" x2="{mx+16}" y2="{cy}"/>')
    elif k == 'JP':                                                     # solder jumper, open: two half-pads
        wire(sx - STUB, mx - 3); wire(mx + 3, sx + sw + STUB)
        o.append(f'<path class="bx" d="M{mx-3} {cy-7}A7 7 0 0 0 {mx-3} {cy+7}Z"/><path class="bx" d="M{mx+3} {cy-7}A7 7 0 0 1 {mx+3} {cy+7}Z"/>')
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
    if num == '4':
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
            f'<text class="rf" x="8" y="19">{TITLE}</text><text class="vl" x="328" y="19">{REV}</text>'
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
    rows += [dict(qty=1, refs='—', part='40-pin DIP socket', desc='Machined-pin socket for U1, to swap 1802s while overclocking'),
             dict(qty=1, refs='—', part='32-pin PLCC socket', desc='Through-hole socket for U2, so the flash can be pulled and reprogrammed'),
             dict(qty=1, refs='—', part='Keypad', desc='The shared hex keypad (planned: mechanical keyboard switches and caps in a 3D-printed case), 16 keys in the COSMAC layout 1 2 3 C / 4 5 6 D / 7 8 9 E / A 0 B F, on an 8-way cable to J3'),
             dict(qty=1, refs='—', part='Ribbon cable', desc='20-way, IDC socket each end, about 15 cm, to the COSMAC VDP card'),
             dict(qty=1, refs='—', part='COSMAC VDP card', desc='jhitesma/cosmac-vdp: RP2350B, DVI out; not yet built'),
             dict(qty=1, refs='—', part='PCB', desc='Two-layer board, board-house rules; SMD on the top side only')]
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
    key = lambda s: (s.split('.')[0].rstrip('0123456789'), int(''.join(c for c in s.split('.')[0] if c.isdigit()) or 0), str(s.split('.')[1]).zfill(3))
    netlist = '\n'.join(f'{n:<9} {" ".join(sorted(v, key=key))}' for n, v in sorted(cnt.items()))
    json.dump({'svgs': svgs, 'titles': [f'Sheet {s[0]}: {s[1]}' for s in SHEETS], 'bom': rows, 'netlist': netlist,
               'nparts': len(P), 'nnets': len(cnt)}, open(sys.argv[1] if len(sys.argv) > 1 else 'schem.json', 'w'))
    print('parts', len(P), 'nets', len(cnt), 'single-pin nets', len(single), 'BOM lines', len(rows))
