#!/usr/bin/env python3
"""LIFE-2 netlist -> SVG schematic sheets, BOM and connectivity check.
Parts are drawn as pin-numbered boxes with net labels (net-label style):
pins with the same net name are connected. Power pins are listed under each box.

Pin numbers were checked against: RCA "CDP1869, CDP1870, CDP1876 Video Interface
System" data sheet (CMOS Microprocessors, Memories and Peripherals data book, 1982,
pp. 295-311: terminal assignments and Fig. 1A system diagram); RCA/Intersil CDP1802
data sheet; Hitachi HM6116 data sheet (2K x 8 static RAM, the JEDEC 24-pin pinout the
2716 shares, with /WE on pin 21); and, where KiCad is installed, the KiCad symbol
libraries (cross-checked automatically below, see KICAD). KiCad has no CDP1869,
CDP1870 or 6116 symbol."""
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
 'CDP1869': T([(1,'TPA'),(2,'TPB'),(3,'/MRD'),(4,'/MWR'),(5,'MA0/8'),(6,'MA1/9'),(7,'MA2/10'),(8,'MA3/11'),
               (9,'MA4/12'),(10,'MA5/13'),(11,'MA6/14'),(12,'MA7/15'),(13,'N0'),(14,'N1'),(15,'N2'),
               (16,'/H SYNC'),(17,'/DISPLAY'),(18,'/ADDSTB')],
              [(35,'PMA0'),(34,'PMA1'),(33,'PMA2'),(32,'PMA3'),(31,'PMA4'),(30,'PMA5'),(29,'PMA6'),(28,'PMA7'),
               (27,'PMA8'),(26,'PMA9'),(25,'PMA10'),(22,'CMA0'),(23,'CMA1'),(24,'CMA2'),
               (39,'PMSEL'),(38,'/PMWR'),(37,'CMSEL'),(36,'/CMWR'),(21,'/N=3'),(19,'SOUND')],
              'VDD 40 · VSS 20'),
 'CDP1870': T([(19,'BUS0'),(17,'BUS1'),(15,'BUS2'),(13,'BUS3'),(11,'BUS4'),(9,'BUS5'),(7,'BUS6'),(5,'BUS7'),
               (18,'CDB0'),(16,'CDB1'),(14,'CDB2'),(12,'CDB3'),(10,'CDB4'),(8,'CDB5'),(6,'CCB0'),(4,'CCB1'),(3,'PCB'),
               (33,'TPB'),(34,'/MRD'),(32,'CMSEL'),(21,'/N=3'),(22,'/EVS'),(23,'/EHS'),(39,'PAL/NTSC')],
              [(1,'/PREDISPLAY'),(2,'/DISPLAY'),(30,'/H SYNC'),(35,'/ADDSTB'),(38,'CPUCLK'),(37,'XTAL DOT'),(36,'/XTAL DOT'),
               (24,'XTAL CHROM'),(25,'/XTAL CHROM'),(28,'LUM'),(26,'NTSC CHROM'),(27,'PAL CHROM'),(29,'/COMPSYNC'),(31,'BURST')],
              'VDD 40 · VSS 20'),
 '6116': T([(8,'A0'),(7,'A1'),(6,'A2'),(5,'A3'),(4,'A4'),(3,'A5'),(2,'A6'),(1,'A7'),(23,'A8'),(22,'A9'),(19,'A10'),
            (18,'/CS'),(20,'/OE'),(21,'/WE')],
           [(9,'I/O1'),(10,'I/O2'),(11,'I/O3'),(13,'I/O4'),(14,'I/O5'),(15,'I/O6'),(16,'I/O7'),(17,'I/O8')], 'VCC 24 · GND 12'),
 '2716': T([(8,'A0'),(7,'A1'),(6,'A2'),(5,'A3'),(4,'A4'),(3,'A5'),(2,'A6'),(1,'A7'),(23,'A8'),(22,'A9'),(19,'A10'),
            (18,'/CE'),(20,'/OE'),(21,'VPP')],
           [(9,'O0'),(10,'O1'),(11,'O2'),(13,'O3'),(14,'O4'),(15,'O5'),(16,'O6'),(17,'O7')], 'VCC 24 · GND 12'),
 '62256': T([(10,'A0'),(9,'A1'),(8,'A2'),(7,'A3'),(6,'A4'),(5,'A5'),(4,'A6'),(3,'A7'),(25,'A8'),(24,'A9'),(21,'A10'),
             (23,'A11'),(2,'A12'),(26,'A13'),(1,'A14'),(20,'/CS'),(22,'/OE'),(27,'/WE')],
            [(11,'I/O0'),(12,'I/O1'),(13,'I/O2'),(15,'I/O3'),(16,'I/O4'),(17,'I/O5'),(18,'I/O6'),(19,'I/O7')], 'VCC 28 · GND 14'),
 '74HC373': T([(3,'1D'),(4,'2D'),(7,'3D'),(8,'4D'),(13,'5D'),(14,'6D'),(17,'7D'),(18,'8D'),(11,'LE'),(1,'/OE')],
              [(2,'1Q'),(5,'2Q'),(6,'3Q'),(9,'4Q'),(12,'5Q'),(15,'6Q'),(16,'7Q'),(19,'8Q')], 'VCC 20 · GND 10'),
 '74HC245': T([(1,'DIR'),(19,'/OE'),(2,'A1'),(3,'A2'),(4,'A3'),(5,'A4'),(6,'A5'),(7,'A6'),(8,'A7'),(9,'A8')],
              [(18,'B1'),(17,'B2'),(16,'B3'),(15,'B4'),(14,'B5'),(13,'B6'),(12,'B7'),(11,'B8')], 'VCC 20 · GND 10'),
 '74HC139': T([(1,'/1G'),(2,'1A'),(3,'1B'),(15,'/2G'),(14,'2A'),(13,'2B')],
              [(4,'/1Y0'),(5,'/1Y1'),(6,'/1Y2'),(7,'/1Y3'),(12,'/2Y0'),(11,'/2Y1'),(10,'/2Y2'),(9,'/2Y3')], 'VCC 16 · GND 8'),
 '74HC02': T([(2,'1A'),(3,'1B'),(5,'2A'),(6,'2B'),(8,'3A'),(9,'3B'),(11,'4A'),(12,'4B')],
             [(1,'1Y'),(4,'2Y'),(10,'3Y'),(13,'4Y')], 'VCC 14 · GND 7'),
 '74HC04': T([(1,'1A'),(3,'2A'),(5,'3A'),(9,'4A'),(11,'5A'),(13,'6A')],
             [(2,'1Y'),(4,'2Y'),(6,'3Y'),(8,'4Y'),(10,'5Y'),(12,'6Y')], 'VCC 14 · GND 7'),
 'MM74C922': T([(1,'Y1'),(2,'Y2'),(3,'Y3'),(4,'Y4'),(11,'X1'),(10,'X2'),(8,'X3'),(7,'X4'),(5,'OSC'),(6,'KBM'),(13,'/OE')],
               [(17,'A'),(16,'B'),(15,'C'),(14,'D'),(12,'DA')], 'VCC 18 · GND 9'),
 '7805': T([(1,'IN'),(2,'GND')],[(3,'OUT')],''),
 'NPN': T([(2,'B')],[(3,'C'),(1,'E')],''),
 'POT': T([(1,'1'),(3,'3')],[(2,'W')],''),
 '2PIN': T([(1,'1')],[(2,'2')],''),
 'CONN2': T([(1,'1'),(2,'2')],[],''),
 'RCA': T([(1,'PIN')],[(2,'SLEEVE')],''),
 'CONN8': T([(1,'1'),(2,'2'),(3,'3'),(4,'4'),(5,'5'),(6,'6'),(7,'7'),(8,'8')],[],''),
 'SIP9': T([(1,'COM')],[(2,'2'),(3,'3'),(4,'4'),(5,'5'),(6,'6'),(7,'7'),(8,'8'),(9,'9')],''),
}
# Same pinout in the KiCad libraries
KICAD = {'CDP1802':'CDP1802ACE', '62256':'HM62256BLP', '74HC373':'74LS373', '74HC245':'74LS245',
         '74HC139':'74LS139', '74HC02':'74HC02', '74HC04':'74HC04', '7805':'L7805', 'NPN':'2N3904'}

P = {}      # ref -> dict(type, value, desc, nets{pin:net})
def part(ref, typ, value, desc, nets):
    assert ref not in P, ref
    P[ref] = dict(type=typ, value=value, desc=desc, nets=nets)

BUS = [f'BUS{i}' for i in range(8)]
A = [f'A{i}' for i in range(16)]
MA = [f'MA{i}' for i in range(8)]
PMA = [f'PMA{i}' for i in range(11)]
PMD = [f'PMD{i}' for i in range(8)]
CMA = [f'CMA{i}' for i in range(3)]
CDB = [f'CDB{i}' for i in range(6)]

# ---------------- sheet 1: CPU and reset ----------------
part('U1', 'CDP1802', 'CDP1802ACE', 'CPU, 8-bit CMOS, 2.835 MHz from the 1870', {
  1:'CPUCLK', 39:'NC', 3:'/CLEAR', 2:'+5V', 36:'/IRQ', 37:'/DMAOUT', 38:'/DMAIN', 24:'/PRD', 23:'/EF2', 22:'/EF3', 21:'/EF4',
  **{15-i: BUS[i] for i in range(8)}, **{25+i: MA[i] for i in range(8)},
  34:'TPA', 33:'TPB', 7:'/MRD', 35:'/MWR', 5:'NC', 6:'NC', 19:'N0', 18:'N1', 17:'N2', 4:'NC'})
part('R1', '2PIN', '10 kΩ', 'Power-on reset', {1:'+5V', 2:'/CLEAR'})
part('C1', '2PIN', '10 µF 16 V', 'Power-on reset, tantalum', {1:'/CLEAR', 2:'GND'})
part('D1', '2PIN', '1N4148', 'Reset discharge diode', {1:'+5V', 2:'/CLEAR'})
part('SW17', '2PIN', 'Pushbutton', 'Service reset, inside rear cover', {1:'/CLEAR', 2:'GND'})
part('RN1', 'SIP9', '10 kΩ × 8', 'Bussed SIP, data bus pull-ups (2716 TTL highs into the CMOS 1802)', {1:'+5V', **{2+i: BUS[i] for i in range(8)}})
part('RN2', 'SIP9', '10 kΩ × 8', 'Bussed SIP, pull-ups: unused 1802 inputs, 1870 external sync inputs', {
  1:'+5V', 2:'/IRQ', 3:'/DMAIN', 4:'/DMAOUT', 5:'/EF2', 6:'/EF4', 7:'/EVS', 8:'/EHS', 9:'NC'})

# ---------------- sheet 2: address latch, ROM, RAM, decoding ----------------
part('U4', '74HC373', '74HC373', 'Octal latch, high address byte (on TPA)', {
  **{[3,4,7,8,13,14,17,18][i]: MA[i] for i in range(8)}, 11:'TPA', 1:'GND',
  **{[2,5,6,9,12,15,16,19][i]: A[8+i] for i in range(8)}})
part('U5', '2716', '2716', '2 KB UV EPROM, Life ROM, 0000–07FF (repeats to 3FFF)', {
  **{[8,7,6,5,4,3,2,1][i]: MA[i] for i in range(8)}, 23:A[8], 22:A[9], 19:A[10],
  18:'/ROMSEL', 20:'/MRD', 21:'+5V', 9:BUS[0], 10:BUS[1], 11:BUS[2], 13:BUS[3], 14:BUS[4], 15:BUS[5], 16:BUS[6], 17:BUS[7]})
part('U6', '62256', 'HM62256LP-15', '32 KB static RAM, lower 16 KB used at 8000–BFFF', {
  **{[10,9,8,7,6,5,4,3][i]: MA[i] for i in range(8)}, **{[25,24,21,23,2,26][i]: A[8+i] for i in range(6)}, 1:'GND',
  20:'/RAMSEL', 22:'/MRD', 27:'/MWR', 11:BUS[0], 12:BUS[1], 13:BUS[2], 15:BUS[3], 16:BUS[4], 17:BUS[5], 18:BUS[6], 19:BUS[7]})
part('U10', '74HC139', '74HC139', 'Decoding: /KRD = INP 1 (N0·/N1 in the MWR window); /ROMSEL 0000–3FFF, /RAMSEL 8000–BFFF', {
  1:'/MWR', 2:'N0', 3:'N1', 4:'NC', 5:'/KRD', 6:'NC', 7:'NC',
  15:'GND', 14:A[14], 13:A[15], 12:'/ROMSEL', 11:'NC', 10:'/RAMSEL', 9:'NC'})
part('U11', '74HC04', '74HC04', 'Hex inverter: memory selects, key DA', {
  1:'PMSEL', 2:'/PMS', 3:'CMSEL', 4:'/CMS', 5:'KDA', 6:'/EF3', 9:'GND', 8:'NC', 11:'GND', 10:'NC', 13:'GND', 12:'NC'})
part('U12', '74HC02', '74HC02', 'Page/character memory outputs off while the CPU writes them: PMOFF = PMSEL·MWR, CMOFF = CMSEL·MWR', {
  2:'/PMS', 3:'/MWR', 1:'PMOFF', 5:'/CMS', 6:'/MWR', 4:'CMOFF', 8:'GND', 9:'GND', 10:'NC', 11:'GND', 12:'GND', 13:'NC'})

# ---------------- sheet 3: video ----------------
part('U2', 'CDP1869', 'CDP1869CE', 'VIS address and sound generator: page and character memory addressing, OUT 4–7 (pin 25 is CMA3/PMA10: PMA10 in double-page mode)', {
  1:'TPA', 2:'TPB', 3:'/MRD', 4:'/MWR', **{5+i: MA[i] for i in range(8)}, 13:'N0', 14:'N1', 15:'N2',
  16:'/HSYNC', 17:'/DISPLAY', 18:'/ADDSTB', 19:'NC', 21:'/N3',
  **{35-i: PMA[i] for i in range(10)}, 25:PMA[10], 22:CMA[0], 23:CMA[1], 24:CMA[2],
  39:'PMSEL', 38:'/PMWR', 37:'CMSEL', 36:'/CMWR'})
part('U3', 'CDP1870', 'CDP1870CE', 'VIS colour video generator, NTSC composite; CPU clock', {
  **{[19,17,15,13,11,9,7,5][i]: BUS[i] for i in range(8)}, **{[18,16,14,12,10,8][i]: CDB[i] for i in range(6)},
  6:'CCB0', 4:'CCB1', 3:PMD[7], 33:'TPB', 34:'/MRD', 32:'CMSEL', 21:'/N3', 22:'/EVS', 23:'/EHS', 39:'GND',
  1:'/PRD', 2:'/DISPLAY', 30:'/HSYNC', 35:'/ADDSTB', 38:'CPUCLK', 37:'DOTX', 36:'/DOTX',
  24:'CHRX', 25:'/CHRX', 28:'VSUM', 26:'CHROM', 27:'NC', 29:'/CSYNC', 31:'NC'})
part('U7', '6116', 'HM6116P-3', 'Page memory, 2K × 8: two pages of 960 character codes, F800–FFFF', {
  **{[8,7,6,5,4,3,2,1,23,22,19][i]: PMA[i] for i in range(11)},
  18:'GND', 20:'PMOFF', 21:'/PMWR', **{[9,10,11,13,14,15,16,17][i]: PMD[i] for i in range(8)}})
part('U8', '6116', 'HM6116P-3', 'Character memory, 1K × 8 used: 128 characters × 8 lines, F400–F7FF', {
  8:CMA[0], 7:CMA[1], 6:CMA[2], **{[5,4,3,2,1,23,22][i]: PMD[i] for i in range(7)}, 19:'GND',
  18:'GND', 20:'CMOFF', 21:'/CMWR', **{[9,10,11,13,14,15][i]: CDB[i] for i in range(6)}, 16:'CCB0', 17:'CCB1'})
part('U9', '74HC245', '74HC245', 'Page memory bus separator: on while PMSEL; DIR = /MRD (low: page memory to CPU)', {
  1:'/MRD', 19:'/PMS', **{2+i: BUS[i] for i in range(8)}, **{18-i: PMD[i] for i in range(8)}})
part('Y1', '2PIN', '5.67 MHz', 'Dot crystal, parallel resonant, HC-49/U (CPU clock = ÷ 2)', {1:'DOTX', 2:'/DOTX'})
part('R5', '2PIN', '22 MΩ', 'Dot oscillator bias (RCA Fig. 1A)', {1:'DOTX', 2:'/DOTX'})
part('C2', '2PIN', '20 pF', 'Dot crystal load', {1:'DOTX', 2:'GND'})
part('C3', '2PIN', '20 pF', 'Dot crystal load', {1:'/DOTX', 2:'GND'})
part('Y2', '2PIN', '7.15909 MHz', 'Chroma crystal, 2 × NTSC subcarrier, HC-49/U', {1:'CHRX', 2:'/CHRX'})
part('R6', '2PIN', '22 MΩ', 'Chroma oscillator bias (RCA Fig. 1A)', {1:'CHRX', 2:'/CHRX'})
part('C4', '2PIN', '20 pF', 'Chroma crystal load', {1:'CHRX', 2:'GND'})
part('C5', '2PIN', '5–40 pF', 'Trimmer capacitor: sets the colour subcarrier exactly (tint)', {1:'/CHRX', 2:'GND'})
part('C6', '2PIN', '120 pF', 'Chroma coupling into the video sum (RCA Fig. 1A)', {1:'CHROM', 2:'VSUM'})
part('RV1', 'POT', '10 kΩ', 'Trimmer: sync level, /COMPSYNC into the video sum', {1:'/CSYNC', 2:'VSUM', 3:'VSUM'})
part('RV2', 'POT', '10 kΩ', 'Trimmer: video level', {1:'VSUM', 2:'VLEV', 3:'GND'})
part('Q1', 'NPN', '2N3904', 'Video emitter follower', {2:'VLEV', 3:'+5V', 1:'VEMIT'})
part('R2', '2PIN', '470 Ω', 'Emitter load', {1:'VEMIT', 2:'GND'})
part('R3', '2PIN', '75 Ω', 'Video source termination', {1:'VEMIT', 2:'VIDEO'})
part('J3', 'RCA', 'RCJ-044', 'RCA jack, right angle, yellow: composite video out at the board edge (Same Sky RCJ-044)', {1:'VIDEO', 2:'GND'})

# ---------------- sheet 4: keypad, power ----------------
part('U13', 'MM74C922', 'MM74C922N', '16-key encoder with debounce; outputs enabled by INP 1', {
  1:'KY1', 2:'KY2', 3:'KY3', 4:'KY4', 11:'KX1', 10:'KX2', 8:'KX3', 7:'KX4', 5:'KOSC', 6:'KKBM', 13:'/KRD',
  17:BUS[0], 16:BUS[1], 15:BUS[2], 14:BUS[3], 12:'KDA'})
part('C7', '2PIN', '0.1 µF', 'Keypad scan oscillator', {1:'KOSC', 2:'GND'})
part('C8', '2PIN', '1 µF', 'Key-bounce mask', {1:'KKBM', 2:'GND'})
part('J2', 'CONN8', 'Molex KK 8-pin', 'Keypad, board edge: ribbon to front-panel SW1–SW16 (key k at row k÷4, column k mod 4)', {
  1:'KY1', 2:'KY2', 3:'KY3', 4:'KY4', 5:'KX1', 6:'KX2', 7:'KX3', 8:'KX4'})
part('U14', '7805', 'µA7805C', '+5 V 1 A regulator, TO-220 on a heatsink', {1:'+9V', 2:'GND', 3:'+5V'})
part('C9', '2PIN', '0.33 µF', 'Regulator input (data sheet value)', {1:'+9V', 2:'GND'})
part('C10', '2PIN', '100 µF 10 V', 'Bulk decoupling, +5 V', {1:'+5V', 2:'GND'})
part('J1', 'CONN2', 'Molex KK 2-pin', 'Power in, board edge: 1 +9 V, 2 GND, from the monitor chassis\' low-voltage winding', {
  1:'+9V', 2:'GND'})

# ---------------- pin and gate swaps ----------------
# None yet: LIFE-2 Rev A is wired as drawn. LIFE-3 shows how swaps.json and a
# scrambled EPROM image are used when a board layout calls for them.
SWAPS = {}
BASE = {r: dict(p['nets']) for r, p in P.items()}

def apply_swaps(perms, copy=False):
    """Apply {group: permutation} to the netlist as drawn (BASE). Returns the parts dict."""
    out = {r: dict(p, nets=dict(BASE.get(r, p['nets']))) for r, p in P.items()} if copy else P
    if not copy:
        for r in BASE: P[r]['nets'] = dict(BASE[r])
    for g, (slots, _) in SWAPS.items():
        perm = perms.get(g)
        if not perm: continue
        assert sorted(perm) == list(range(len(slots))), g
        vals = [tuple(out[r]['nets'][pin] for r, pin in slot) for slot in slots]
        for k, slot in enumerate(slots):
            for (r, pin), v in zip(slot, vals[perm[k]]): out[r]['nets'][pin] = v
    return out

_swaps = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'swaps.json')
SWAPPED = json.load(open(_swaps)) if os.path.exists(_swaps) else {}
apply_swaps(SWAPPED)

BYP = []
_n = 13
for ref in sorted([r for r in P if r.startswith('U') and r != 'U14'], key=lambda r: int(r[1:])):
    pins = [TYPES[P[ref]['type']]['P'].split(' · ')[0]] + (['VCC 16'] if ref == 'U1' else [])
    for pin in pins:
        part(f'C{_n}', '2PIN', '0.1 µF', 'Ceramic disc bypass, at the IC supply pin', {1:'+5V', 2:'GND'})
        BYP.append((f'C{_n}', f'{ref} {pin}')); _n += 1
part('C11', '2PIN', '10 µF 16 V', 'Tantalum, bulk at the VIS chips and their memories', {1:'+5V', 2:'GND'})
part('C12', '2PIN', '10 µF 16 V', 'Tantalum, bulk at the CPU and memory', {1:'+5V', 2:'GND'})
BYP += [('C11', 'VIS bulk'), ('C12', 'CPU bulk'), ('C10', 'U14 out')]

SHEETS = [
  ('1', 'CPU and reset', [['U1'], ['R1', 'C1', 'D1', 'SW17', 'RN1', 'RN2']]),
  ('2', 'Address latch, ROM, RAM and decoding', [['U4', 'U5'], ['U6', 'U10'], ['U11', 'U12']]),
  ('3', 'Video: VIS, page and character memory',
   [['U2', 'Y1', 'R5', 'C2', 'C3'], ['U3', 'Y2', 'R6', 'C4', 'C5'], ['U7', 'U8'], ['U9', 'C6', 'RV1', 'RV2', 'Q1', 'R2', 'R3', 'J3']]),
  ('4', 'Keypad, power, decoupling and monitor connector', [['U13', 'C7', 'C8'], ['J2', 'U14', 'C9', 'J1']]),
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
            f'<text class="rf" x="8" y="19">LIFE-2 colour Life unit</text><text class="vl" x="328" y="19">Rev A</text>'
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
    pins = {'CDP1802':40, 'CDP1869':40, 'CDP1870':40, '62256':28, '2716':24, '6116':24, 'MM74C922':18, '74HC373':20,
            '74HC245':20, '74HC139':16, '74HC02':14, '74HC04':14}
    sizes = collections.Counter(pins[P[r]['type']] for r in P if P[r]['type'] in pins)
    for n in sorted(sizes, reverse=True):
        rows.append(dict(qty=sizes[n], refs='—', part=f'{n}-pin DIP socket', desc='Low-profile socket'))
    rows += [dict(qty=16, refs='SW1–SW16', part='Key switch', desc='Front-panel keypad, keycaps 0–F (COSMAC layout)'),
             dict(qty=1, refs='—', part='Heatsink', desc='TO-220 clip-on, for U14'),
             dict(qty=1, refs='—', part='Monitor chassis', desc='13" NTSC colour monitor (15.75 kHz, 60 Hz; the VIS runs at 15.75 kHz / 60.1 Hz) with a 75 Ω composite video input (RCA), +9 V 1 A low-voltage winding'),
             dict(qty=1, refs='—', part='PCB', desc='Double-sided logic board, mounts behind the side panel')]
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
