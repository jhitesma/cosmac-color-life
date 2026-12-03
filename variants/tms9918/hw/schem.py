#!/usr/bin/env python3
"""LIFE-3 netlist -> SVG schematic sheets, BOM and connectivity check.
Parts are drawn as pin-numbered boxes with net labels (net-label style):
pins with the same net name are connected. Power pins are listed under each box.

Pin numbers were checked against: TI TMS9918A/9928A/9929A Data Manual (Nov 1982)
section 3.7.1; TI TMS4464 data sheet (MOS Memory Data Book 1984, p. 4-107);
RCA/Intersil CDP1802 data sheet; and, where KiCad is installed, the KiCad symbol
libraries (cross-checked automatically below, see KICAD)."""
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
 # TI numbering: CD0, RD0 and AD0 are the most significant bits.
 'TMS9918A': T([(24,'CD0'),(23,'CD1'),(22,'CD2'),(21,'CD3'),(20,'CD4'),(19,'CD5'),(18,'CD6'),(17,'CD7'),
                (13,'MODE'),(14,'/CSW'),(15,'/CSR'),(16,'/INT'),(34,'/RESET'),(39,'XTAL1'),(40,'XTAL2'),
                (38,'CPUCLK'),(37,'GROMCLK'),(36,'COMVID'),(35,'EXTVDP')],
               [(10,'AD0'),(9,'AD1'),(8,'AD2'),(7,'AD3'),(6,'AD4'),(5,'AD5'),(4,'AD6'),(3,'AD7'),
                (32,'RD0'),(31,'RD1'),(30,'RD2'),(29,'RD3'),(28,'RD4'),(27,'RD5'),(26,'RD6'),(25,'RD7'),
                (1,'/RAS'),(2,'/CAS'),(11,'R/W')],
               'VCC 33 · VSS 12'),
 'TMS4464': T([(14,'A0'),(13,'A1'),(12,'A2'),(11,'A3'),(8,'A4'),(7,'A5'),(6,'A6'),(10,'A7'),
               (5,'/RAS'),(16,'/CAS'),(4,'/W'),(1,'/G')],
              [(2,'DQ1'),(3,'DQ2'),(15,'DQ3'),(17,'DQ4')], 'VDD 9 · VSS 18'),
 '2716': T([(8,'A0'),(7,'A1'),(6,'A2'),(5,'A3'),(4,'A4'),(3,'A5'),(2,'A6'),(1,'A7'),(23,'A8'),(22,'A9'),(19,'A10'),
            (18,'/CE'),(20,'/OE'),(21,'VPP')],
           [(9,'O0'),(10,'O1'),(11,'O2'),(13,'O3'),(14,'O4'),(15,'O5'),(16,'O6'),(17,'O7')], 'VCC 24 · GND 12'),
 '62256': T([(10,'A0'),(9,'A1'),(8,'A2'),(7,'A3'),(6,'A4'),(5,'A5'),(4,'A6'),(3,'A7'),(25,'A8'),(24,'A9'),(21,'A10'),
             (23,'A11'),(2,'A12'),(26,'A13'),(1,'A14'),(20,'/CS'),(22,'/OE'),(27,'/WE')],
            [(11,'I/O0'),(12,'I/O1'),(13,'I/O2'),(15,'I/O3'),(16,'I/O4'),(17,'I/O5'),(18,'I/O6'),(19,'I/O7')], 'VCC 28 · GND 14'),
 '74HCT373': T([(3,'1D'),(4,'2D'),(7,'3D'),(8,'4D'),(13,'5D'),(14,'6D'),(17,'7D'),(18,'8D'),(11,'LE'),(1,'/OE')],
               [(2,'1Q'),(5,'2Q'),(6,'3Q'),(9,'4Q'),(12,'5Q'),(15,'6Q'),(16,'7Q'),(19,'8Q')], 'VCC 20 · GND 10'),
 '74HCT245': T([(1,'DIR'),(19,'/OE'),(2,'A1'),(3,'A2'),(4,'A3'),(5,'A4'),(6,'A5'),(7,'A6'),(8,'A7'),(9,'A8')],
               [(18,'B1'),(17,'B2'),(16,'B3'),(15,'B4'),(14,'B5'),(13,'B6'),(12,'B7'),(11,'B8')], 'VCC 20 · GND 10'),
 '74HCT244': T([(1,'/1G'),(2,'1A1'),(4,'1A2'),(6,'1A3'),(8,'1A4'),(19,'/2G'),(11,'2A1'),(13,'2A2'),(15,'2A3'),(17,'2A4')],
               [(18,'1Y1'),(16,'1Y2'),(14,'1Y3'),(12,'1Y4'),(9,'2Y1'),(7,'2Y2'),(5,'2Y3'),(3,'2Y4')], 'VCC 20 · GND 10'),
 '74HCT139': T([(1,'/1G'),(2,'1A'),(3,'1B'),(15,'/2G'),(14,'2A'),(13,'2B')],
               [(4,'/1Y0'),(5,'/1Y1'),(6,'/1Y2'),(7,'/1Y3'),(12,'/2Y0'),(11,'/2Y1'),(10,'/2Y2'),(9,'/2Y3')], 'VCC 16 · GND 8'),
 '74HCT32': T([(1,'1A'),(2,'1B'),(4,'2A'),(5,'2B'),(9,'3A'),(10,'3B'),(12,'4A'),(13,'4B')],
              [(3,'1Y'),(6,'2Y'),(8,'3Y'),(11,'4Y')], 'VCC 14 · GND 7'),
 '74HCT04': T([(1,'1A'),(3,'2A'),(5,'3A'),(9,'4A'),(11,'5A'),(13,'6A')],
              [(2,'1Y'),(4,'2Y'),(6,'3Y'),(8,'4Y'),(10,'5Y'),(12,'6Y')], 'VCC 14 · GND 7'),
 '74HCT74': T([(2,'1D'),(3,'1CLK'),(1,'/1CLR'),(4,'/1PRE'),(12,'2D'),(11,'2CLK'),(13,'/2CLR'),(10,'/2PRE')],
              [(5,'1Q'),(6,'/1Q'),(9,'2Q'),(8,'/2Q')], 'VCC 14 · GND 7'),
 'MM74C922': T([(1,'Y1'),(2,'Y2'),(3,'Y3'),(4,'Y4'),(11,'X1'),(10,'X2'),(8,'X3'),(7,'X4'),(5,'OSC'),(6,'KBM'),(13,'/OE')],
               [(17,'A'),(16,'B'),(15,'C'),(14,'D'),(12,'DA')], 'VCC 18 · GND 9'),
 '7805': T([(1,'IN'),(2,'GND')],[(3,'OUT')],''),
 'NPN': T([(2,'B')],[(3,'C'),(1,'E')],''),
 '2PIN': T([(1,'1')],[(2,'2')],''),
 'CONN2': T([(1,'1'),(2,'2')],[],''),
 'RCA': T([(1,'PIN')],[(2,'SLEEVE')],''),
 'CONN8': T([(1,'1'),(2,'2'),(3,'3'),(4,'4'),(5,'5'),(6,'6'),(7,'7'),(8,'8')],[],''),
 'SIP9': T([(1,'COM')],[(2,'2'),(3,'3'),(4,'4'),(5,'5'),(6,'6'),(7,'7'),(8,'8'),(9,'9')],''),
}
# Same pinout in the KiCad libraries (HCT parts share the LS pinout)
KICAD = {'CDP1802':'CDP1802ACE', '62256':'HM62256BLP', '74HCT373':'74LS373', '74HCT245':'74LS245',
         '74HCT244':'74LS244', '74HCT139':'74LS139', '74HCT32':'74LS32', '74HCT04':'74LS04', '74HCT74':'74LS74',
         '7805':'L7805', 'NPN':'2N3904'}

P = {}      # ref -> dict(type, value, desc, nets{pin:net})
def part(ref, typ, value, desc, nets):
    assert ref not in P, ref
    P[ref] = dict(type=typ, value=value, desc=desc, nets=nets)

BUS = [f'BUS{i}' for i in range(8)]
A = [f'A{i}' for i in range(16)]

# ---------------- sheet 1: CPU, clock, reset ----------------
part('U1', 'CDP1802', 'CDP1802ACE', 'CPU, 8-bit CMOS, 1.79 MHz', {
  1:'CLK', 39:'NC', 3:'/CLEAR', 2:'+5V', 36:'/IRQ', 37:'/DMAOUT', 38:'/DMAIN', 24:'/EF1', 23:'/EF2', 22:'/EF3', 21:'/EF4',
  **{15-i: BUS[i] for i in range(8)}, **{25+i: A[i] for i in range(8)},
  34:'TPA', 33:'TPB', 7:'/MRD', 35:'/MWR', 5:'NC', 6:'NC', 19:'N0', 18:'N1', 17:'N2', 4:'NC'})
part('U10', '74HCT74', '74HCT74', 'CPU clock: VDP CPUCLK 3.58 MHz ÷ 2 = 1.79 MHz, CMOS level for the 1802', {
  2:'/CLK', 3:'CPUCLK', 1:'+5V', 4:'+5V', 5:'CLK', 6:'/CLK', 12:'GND', 11:'GND', 13:'+5V', 10:'+5V', 9:'NC', 8:'NC'})
part('R1', '2PIN', '10 kΩ', 'Power-on reset', {1:'+5V', 2:'/CLEAR'})
part('C1', '2PIN', '10 µF 16 V', 'Power-on reset, tantalum', {1:'/CLEAR', 2:'GND'})
part('D1', '2PIN', '1N4148', 'Reset discharge diode', {1:'+5V', 2:'/CLEAR'})
part('SW17', '2PIN', 'Pushbutton', 'Service reset, inside rear cover', {1:'/CLEAR', 2:'GND'})
part('RN1', 'SIP9', '10 kΩ × 8', 'Bussed SIP, data bus pull-ups (2716 TTL highs into the CMOS 1802)', {1:'+5V', **{2+i: BUS[i] for i in range(8)}})
part('RN2', 'SIP9', '10 kΩ × 8', 'Bussed SIP, pull-ups: unused 1802 inputs, VDP /INT', {
  1:'+5V', 2:'/IRQ', 3:'/DMAIN', 4:'/DMAOUT', 5:'/EF2', 6:'/EF4', 7:'/VINT', 8:'NC', 9:'NC'})

# ---------------- sheet 2: address latch, ROM, RAM, I/O decode ----------------
part('U4', '74HCT373', '74HCT373', 'Octal latch, high address byte (on TPA)', {
  3:A[0], 4:A[1], 7:A[2], 8:A[3], 13:A[4], 14:A[5], 17:A[6], 18:A[7], 11:'TPA', 1:'GND',
  2:A[8], 5:A[9], 6:A[10], 9:A[11], 12:A[12], 15:A[13], 16:A[14], 19:A[15]})
part('U3', '2716', '2716', '2 KB UV EPROM, Life ROM, 0000–07FF (repeats to 7FFF)', {
  8:A[0], 7:A[1], 6:A[2], 5:A[3], 4:A[4], 3:A[5], 2:A[6], 1:A[7], 23:A[8], 22:A[9], 19:A[10],
  18:A[15], 20:'/MRD', 21:'+5V', 9:BUS[0], 10:BUS[1], 11:BUS[2], 13:BUS[3], 14:BUS[4], 15:BUS[5], 16:BUS[6], 17:BUS[7]})
part('U5', '62256', 'HM62256LP-15', '32 KB static RAM, 8000–FFFF', {
  **{[10,9,8,7,6,5,4,3,25,24,21,23,2,26,1][i]: A[i] for i in range(15)},
  20:'/A15', 22:'/MRD', 27:'/MWR', 11:BUS[0], 12:BUS[1], 13:BUS[2], 15:BUS[3], 16:BUS[4], 17:BUS[5], 18:BUS[6], 19:BUS[7]})
part('U6', '74HCT139', '74HCT139', 'I/O decode: /VSEL = N1·/N2 (ports 2, 3); /KRD = N0·/N1 in the MWR window (INP 1)', {
  1:'GND', 2:'N1', 3:'N2', 4:'NC', 5:'/VSEL', 6:'NC', 7:'NC',
  15:'/MWR', 14:'N0', 13:'N1', 12:'NC', 11:'/KRD', 10:'NC', 9:'NC'})
part('U7', '74HCT32', '74HCT32', 'VDP strobes: /CSR = /VSEL+/MWR; /CSW = /VSEL+/MRD+/TPB; /INT buffer to EF1', {
  1:'/VSEL', 2:'/MWR', 3:'/CSR', 4:'/VSEL', 5:'/MRD', 6:'/VOUT', 9:'/VOUT', 10:'/TPB', 8:'/CSW',
  12:'/VINT', 13:'GND', 11:'/EF1'})
part('U8', '74HCT04', '74HCT04', 'Hex inverter: TPB, key DA, RAM select, VRAM output-enable and write buffer', {
  1:'TPB', 2:'/TPB', 3:'KDA', 4:'/EF3', 5:'VRW', 6:'/VOE', 9:'/VOE', 8:'/VWB', 11:A[15], 10:'/A15', 13:'GND', 12:'NC'})

# ---------------- sheet 3: video ----------------
CD = [f'CD{i}' for i in range(8)]     # TI order: CD0 = bit 7
AD = [f'AD{i}' for i in range(8)]
RD = [f'RD{i}' for i in range(8)]
part('U2', 'TMS9918A', 'TMS9918ANL', 'Video display processor, NTSC composite, 16 KB VRAM', {
  **{24-i: CD[i] for i in range(8)}, 13:'N0', 14:'/CSW', 15:'/CSR', 16:'/VINT', 34:'/CLEAR',
  39:'VX1', 40:'VX2', 38:'CPUCLK', 37:'NC', 36:'VCOMP', 35:'NC',
  **{10-i: AD[i] for i in range(8)}, **{32-i: RD[i] for i in range(8)}, 1:'/VRAS', 2:'/VCAS', 11:'VRW'})
part('Y1', '2PIN', '10.738635 MHz', 'Crystal, fundamental, parallel resonant, HC-49/U', {1:'VX1', 2:'VX2'})
part('C2', '2PIN', '33 pF', 'VDP crystal load', {1:'VX1', 2:'GND'})
part('C3', '2PIN', '33 pF', 'VDP crystal load', {1:'VX2', 2:'GND'})
# VRAM: TI wires AD7 (LSB) to A0, AD6 to A1 ... AD0 to A7; the same map as dmadole's card.
VRA = {14:'AD7', 13:'AD6', 12:'AD5', 11:'AD4', 8:'AD3', 7:'AD2', 6:'AD1', 10:'AD0', 5:'/VRAS', 16:'/VCAS', 4:'VRW', 1:'/VOE'}
part('U11', 'TMS4464', 'TMS4464-15NL', '64K×4 dynamic RAM, VRAM bits RD0–RD3 (D7–D4)', {**VRA, 2:'RD0', 3:'RD1', 15:'RD2', 17:'RD3'})
part('U12', 'TMS4464', 'TMS4464-15NL', '64K×4 dynamic RAM, VRAM bits RD4–RD7 (D3–D0)', {**VRA, 2:'RD4', 3:'RD5', 15:'RD6', 17:'RD7'})
part('U13', '74HCT244', '74HCT244', 'VRAM write data: VDP AD bus onto the RAM DQ (RD) lines while R/W is low', {
  1:'/VWB', 19:'/VWB', 2:'AD7', 4:'AD6', 6:'AD5', 8:'AD4', 11:'AD0', 13:'AD1', 15:'AD2', 17:'AD3',
  18:'RD7', 16:'RD6', 14:'RD5', 12:'RD4', 9:'RD0', 7:'RD1', 5:'RD2', 3:'RD3'})
part('U9', '74HCT245', '74HCT245', 'VDP data bus buffer: TTL-level CD bus to CMOS 1802 bus; DIR = /MRD', {
  1:'/MRD', 19:'/VSEL', **{2+i: CD[7-i] for i in range(8)}, **{18-i: BUS[i] for i in range(8)}})
part('R2', '2PIN', '470 Ω', 'COMVID pull-down (TI: source-follower output)', {1:'VCOMP', 2:'GND'})
part('Q1', 'NPN', '2N3904', 'Video emitter follower', {2:'VCOMP', 3:'+5V', 1:'VEMIT'})
part('R3', '2PIN', '470 Ω', 'Emitter load', {1:'VEMIT', 2:'GND'})
part('R4', '2PIN', '75 Ω', 'Video source termination: about 1 V p-p into the monitor\'s 75 Ω', {1:'VEMIT', 2:'VIDEO'})
part('J3', 'RCA', 'RCJ-044', 'RCA jack, right angle, yellow: composite video out at the board edge (Same Sky RCJ-044)', {1:'VIDEO', 2:'GND'})

# ---------------- sheet 4: keypad, power, monitor ----------------
part('U14', 'MM74C922', 'MM74C922N', '16-key encoder with debounce; outputs enabled by INP 1', {
  1:'KY1', 2:'KY2', 3:'KY3', 4:'KY4', 11:'KX1', 10:'KX2', 8:'KX3', 7:'KX4', 5:'KOSC', 6:'KKBM', 13:'/KRD',
  17:BUS[0], 16:BUS[1], 15:BUS[2], 14:BUS[3], 12:'KDA'})
part('C4', '2PIN', '0.1 µF', 'Keypad scan oscillator', {1:'KOSC', 2:'GND'})
part('C5', '2PIN', '1 µF', 'Key-bounce mask', {1:'KKBM', 2:'GND'})
part('J2', 'CONN8', 'Molex KK 8-pin', 'Keypad, board edge: ribbon to front-panel SW1–SW16 (key k at row k÷4, column k mod 4)', {
  1:'KY1', 2:'KY2', 3:'KY3', 4:'KY4', 5:'KX1', 6:'KX2', 7:'KX3', 8:'KX4'})
part('U15', '7805', 'µA7805C', '+5 V 1 A regulator, TO-220 on a heatsink', {1:'+9V', 2:'GND', 3:'+5V'})
part('C6', '2PIN', '0.33 µF', 'Regulator input (data sheet value)', {1:'+9V', 2:'GND'})
part('C7', '2PIN', '100 µF 10 V', 'Bulk decoupling, +5 V', {1:'+5V', 2:'GND'})
part('J1', 'CONN2', 'Molex KK 2-pin', 'Power in, board edge: 1 +9 V, 2 GND, from the monitor chassis\' low-voltage winding', {
  1:'+9V', 2:'GND'})

# ---------------- pin and gate swaps ----------------
# Interchangeable pins, as a 1980 layout designer would use them to untangle a
# single-sided board. Each group: slots (tuples of (ref, pin) that move together)
# and why trading signals between them is safe. swaps.json (from swap_opt.py)
# gives the permutation per group; without it the netlist is as drawn above.
SWAPS = {
  'U5 address': ([(('U5', p),) for p in (10, 9, 8, 7, 6, 5, 4, 3, 25, 24, 21, 23, 2, 26, 1)],
                 'static RAM: any address pin may carry any address bit; it reads back what it wrote'),
  'U5 data':    ([(('U5', p),) for p in (11, 12, 13, 15, 16, 17, 18, 19)], 'static RAM: data bits likewise'),
  'VRAM address': ([(('U11', p), ('U12', p)) for p in (14, 13, 12, 11, 8, 7, 6, 10)],
                   'DRAM: the same order on both chips; rows still all refreshed, as every row bit the VDP uses still varies'),
  'VRAM data':  ([(('U11', p),) for p in (2, 3, 15, 17)] + [(('U12', p),) for p in (2, 3, 15, 17)],
                 'DRAM: any DQ pin of either chip may hold any RD bit'),
  'U13 channels': ([(('U13', a), ('U13', b)) for a, b in ((2, 18), (4, 16), (6, 14), (8, 12), (11, 9), (13, 7), (15, 5), (17, 3))],
                   "'244: all eight buffers share one enable, so any one may carry ADn to RDn"),
  'U4 channels': ([(('U4', a), ('U4', b)) for a, b in ((3, 2), (4, 5), (7, 6), (8, 9), (13, 12), (14, 15), (17, 16), (18, 19))],
                  "'373: any latch channel may carry any address bit"),
  'U9 channels': ([(('U9', a), ('U9', b)) for a, b in ((2, 18), (3, 17), (4, 16), (5, 15), (6, 14), (7, 13), (8, 12), (9, 11))],
                  "'245: any channel may carry any CD/BUS pair"),
  'RN1 pins':   ([(('RN1', p),) for p in range(2, 10)], 'bussed SIP: every resistor goes to the common pin'),
  'RN2 pins':   ([(('RN2', p),) for p in range(2, 10)], 'bussed SIP'),
  'U7 gates':   ([(('U7', a), ('U7', b), ('U7', y)) for a, b, y in ((1, 2, 3), (4, 5, 6), (9, 10, 8), (12, 13, 11))],
                 "'32: four identical OR gates"),
  **{f'U7 gate {i} inputs': ([(('U7', a),), (('U7', b),)], 'OR inputs are interchangeable')
     for i, (a, b) in enumerate(((1, 2), (4, 5), (9, 10), (12, 13)), 1)},
  'U8 gates':   ([(('U8', a), ('U8', y)) for a, y in ((1, 2), (3, 4), (5, 6), (9, 8), (11, 10), (13, 12))],
                 "'04: six identical inverters"),
  'U3 address': ([(('U3', p),) for p in (8, 7, 6, 5, 4, 3, 2, 1, 23, 22, 19)],
                 'EPROM: any address pin may take any address bit, if the ROM image is programmed to match (eprom_image)'),
  'U3 data':    ([(('U3', p),) for p in (9, 10, 11, 13, 14, 15, 16, 17)], 'EPROM: data bits likewise, image to match'),
  'U10 halves': ([tuple(('U10', p) for p in (2, 3, 1, 4, 5, 6)), tuple(('U10', p) for p in (12, 11, 13, 10, 9, 8))],
                 "'74: two identical flip-flops"),
  'U6 halves':  ([tuple(('U6', p) for p in (1, 2, 3, 4, 5, 6, 7)), tuple(('U6', p) for p in (15, 14, 13, 12, 11, 10, 9))],
                 "'139: two identical decoders"),
  'J2 pins':    ([(('J2', p),) for p in range(1, 9)], 'keypad connector: the cable to the front panel is wired to suit'),
}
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

def eprom_image(rom):
    """The 2716 image to program, given the logical ROM (2048 bytes): with the EPROM's
    address and data pins swapped, physical location and bit order follow the netlist."""
    nets = P['U3']['nets']
    apin = (8, 7, 6, 5, 4, 3, 2, 1, 23, 22, 19)            # physical A0..A10
    dpin = (9, 10, 11, 13, 14, 15, 16, 17)                 # physical O0..O7
    abit = [int(nets[p][1:]) for p in apin]                # physical bit k carries logical A<abit[k]>
    dbit = [int(nets[p][3:]) for p in dpin]                # physical O<k> drives BUS<dbit[k]>
    img = bytearray(2048)
    for phys in range(2048):
        log = sum(1 << abit[k] for k in range(11) if phys >> k & 1)
        v = rom[log]
        img[phys] = sum(1 << k for k in range(8) if v >> dbit[k] & 1)
    return bytes(img)

_swaps = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'swaps.json')
SWAPPED = json.load(open(_swaps)) if os.path.exists(_swaps) else {}
apply_swaps(SWAPPED)

BYP = []
_n = 10
for ref in sorted([r for r in P if r.startswith('U') and r != 'U15'], key=lambda r: int(r[1:])):
    pins = [TYPES[P[ref]['type']]['P'].split(' · ')[0]] + (['VCC 16'] if ref == 'U1' else [])
    for pin in pins:
        part(f'C{_n}', '2PIN', '0.1 µF', 'Ceramic disc bypass, at the IC supply pin', {1:'+5V', 2:'GND'})
        BYP.append((f'C{_n}', f'{ref} {pin}')); _n += 1
part('C8', '2PIN', '10 µF 16 V', 'Tantalum, bulk at the VDP and VRAM', {1:'+5V', 2:'GND'})
part('C9', '2PIN', '10 µF 16 V', 'Tantalum, bulk at the CPU and memory', {1:'+5V', 2:'GND'})
BYP += [('C8', 'VDP/VRAM bulk'), ('C9', 'CPU bulk'), ('C7', 'U15 out')]

SHEETS = [
  ('1', 'CPU, clock and reset', [['U1'], ['U10', 'R1', 'C1', 'D1', 'SW17', 'RN1', 'RN2']]),
  ('2', 'Address latch, ROM, RAM and I/O decoding', [['U4', 'U3'], ['U5', 'U6'], ['U7', 'U8']]),
  ('3', 'Video: TMS9918A, VRAM and output', [['U2', 'Y1', 'C2', 'C3'], ['U11', 'U12', 'U13'], ['U9', 'R2', 'Q1', 'R3', 'R4', 'J3']]),
  ('4', 'Keypad, power, decoupling and monitor connector', [['U14', 'C4', 'C5'], ['J2', 'U15', 'C6', 'J1']]),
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
            f'<text class="rf" x="8" y="19">LIFE-3 colour Life unit</text><text class="vl" x="328" y="19">Rev A</text>'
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
        if p['type'] == 'TMS4464': desc = '64K×4 dynamic RAM, the VDP\'s 16 KB video RAM (two chips, 4 bits each)'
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
    pins = {'CDP1802':40, 'TMS9918A':40, '62256':28, '2716':24, 'TMS4464':18, 'MM74C922':18, '74HCT373':20, '74HCT245':20,
            '74HCT244':20, '74HCT139':16, '74HCT32':14, '74HCT04':14, '74HCT74':14}
    sizes = collections.Counter(pins[P[r]['type']] for r in P if P[r]['type'] in pins)
    for n in sorted(sizes, reverse=True):
        rows.append(dict(qty=sizes[n], refs='—', part=f'{n}-pin DIP socket', desc='Low-profile socket'))
    rows += [dict(qty=16, refs='SW1–SW16', part='Key switch', desc='Front-panel keypad, keycaps 0–F (COSMAC layout)'),
             dict(qty=1, refs='—', part='Heatsink', desc='TO-220 clip-on, for U15'),
             dict(qty=1, refs='—', part='Monitor chassis', desc='13" NTSC colour monitor (15.734 kHz, 59.94 Hz) with a 75 Ω composite video input (RCA), +9 V 1 A low-voltage winding'),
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
    # the EPROM image to program, when the ROM has been assembled
    romj = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else 'schem.json')), 'rom.json')
    if os.path.exists(romj):
        rom = json.load(open(romj))['rom']
        img = eprom_image(rom)
        # read it back through the board's wiring, as the CPU will, and compare
        nets = P['U3']['nets']; apin = (8, 7, 6, 5, 4, 3, 2, 1, 23, 22, 19); dpin = (9, 10, 11, 13, 14, 15, 16, 17)
        for log in range(2048):
            phys = sum(1 << k for k, p in enumerate(apin) if log >> int(nets[p][1:]) & 1)
            v = img[phys]; back = sum(1 << int(nets[p][3:]) for k, p in enumerate(dpin) if v >> k & 1)
            assert back == rom[log], f'EPROM image wrong at {log:04X}'
        open(os.path.join(os.path.dirname(romj), 'life3-eprom.bin'), 'wb').write(img)
        print('EPROM image life3-eprom.bin written (read back through the wiring: matches the ROM)')
