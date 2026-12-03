#!/usr/bin/env python3
"""LIFE-1 netlist -> SVG schematic sheets, BOM and connectivity check.
Parts are drawn as pin-numbered boxes with net labels (net-label style):
pins with the same net name are connected. Power pins are listed under each box."""
import json, html, collections, sys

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
 'CDP1864': T([(2,'/CLK IN'),(38,'/CLR IN'),(35,'TPA'),(34,'TPB'),(5,'SC1'),(6,'SC0'),(7,'/MRD'),(19,'N0'),(17,'N2'),
               (15,'BUS0'),(14,'BUS1'),(13,'BUS2'),(12,'BUS3'),(11,'BUS4'),(10,'BUS5'),(9,'BUS6'),(8,'BUS7'),
               (23,'R DATA'),(22,'G DATA'),(21,'B DATA'),(16,'/CON'),(1,'INLACE'),(4,'AOE'),(33,'EVS')],
              [(3,'/CLR OUT'),(36,'/INT'),(37,'/DMA0'),(18,'/EF'),(29,'RED'),(27,'GREEN'),(28,'BLUE'),(30,'/C SYNC'),
               (31,'H SYNC'),(32,'V SYNC'),(24,'ALT'),(25,'BURST'),(26,'/BCKGND'),(39,'AUD')],
              'VDD 40 · VSS 20'),
 '2716': T([(8,'A0'),(7,'A1'),(6,'A2'),(5,'A3'),(4,'A4'),(3,'A5'),(2,'A6'),(1,'A7'),(23,'A8'),(22,'A9'),(19,'A10'),
            (18,'/CE'),(20,'/OE'),(21,'VPP')],
           [(9,'O0'),(10,'O1'),(11,'O2'),(13,'O3'),(14,'O4'),(15,'O5'),(16,'O6'),(17,'O7')], 'VCC 24 · GND 12'),
 '2114': T([(5,'A0'),(6,'A1'),(7,'A2'),(4,'A3'),(3,'A4'),(2,'A5'),(1,'A6'),(17,'A7'),(16,'A8'),(15,'A9'),(8,'/CS'),(10,'/WE')],
           [(14,'I/O1'),(13,'I/O2'),(12,'I/O3'),(11,'I/O4')], 'VCC 18 · GND 9'),
 '74LS373': T([(3,'1D'),(4,'2D'),(7,'3D'),(8,'4D'),(13,'5D'),(14,'6D'),(17,'7D'),(18,'8D'),(11,'G'),(1,'/OC')],
              [(2,'1Q'),(5,'2Q'),(6,'3Q'),(9,'4Q'),(12,'5Q'),(15,'6Q'),(16,'7Q'),(19,'8Q')], 'VCC 20 · GND 10'),
 '74LS374': T([(3,'1D'),(4,'2D'),(7,'3D'),(8,'4D'),(13,'5D'),(14,'6D'),(17,'7D'),(18,'8D'),(11,'CLK'),(1,'/OC')],
              [(2,'1Q'),(5,'2Q'),(6,'3Q'),(9,'4Q'),(12,'5Q'),(15,'6Q'),(16,'7Q'),(19,'8Q')], 'VCC 20 · GND 10'),
 '74LS138': T([(1,'A'),(2,'B'),(3,'C'),(6,'G1'),(4,'/G2A'),(5,'/G2B')],
              [(15,'/Y0'),(14,'/Y1'),(13,'/Y2'),(12,'/Y3'),(11,'/Y4'),(10,'/Y5'),(9,'/Y6'),(7,'/Y7')], 'VCC 16 · GND 8'),
 '74LS139': T([(1,'/1G'),(2,'1A'),(3,'1B'),(15,'/2G'),(14,'2A'),(13,'2B')],
              [(4,'/1Y0'),(5,'/1Y1'),(6,'/1Y2'),(7,'/1Y3'),(12,'/2Y0'),(11,'/2Y1'),(10,'/2Y2'),(9,'/2Y3')], 'VCC 16 · GND 8'),
 '74LS244': T([(1,'/1G'),(2,'1A1'),(4,'1A2'),(6,'1A3'),(8,'1A4'),(19,'/2G'),(11,'2A1'),(13,'2A2'),(15,'2A3'),(17,'2A4')],
              [(18,'1Y1'),(16,'1Y2'),(14,'1Y3'),(12,'1Y4'),(9,'2Y1'),(7,'2Y2'),(5,'2Y3'),(3,'2Y4')], 'VCC 20 · GND 10'),
 '74LS161': T([(2,'CLK'),(1,'/CLR'),(9,'/LOAD'),(7,'ENP'),(10,'ENT'),(3,'A'),(4,'B'),(5,'C'),(6,'D')],
              [(14,'QA'),(13,'QB'),(12,'QC'),(11,'QD'),(15,'RCO')], 'VCC 16 · GND 8'),
 '74LS153': T([(14,'A'),(2,'B'),(1,'/1G'),(6,'1C0'),(5,'1C1'),(4,'1C2'),(3,'1C3'),(15,'/2G'),(10,'2C0'),(11,'2C1'),(12,'2C2'),(13,'2C3')],
              [(7,'1Y'),(9,'2Y')], 'VCC 16 · GND 8'),
 '74LS08': T([(1,'1A'),(2,'1B'),(4,'2A'),(5,'2B'),(9,'3A'),(10,'3B'),(12,'4A'),(13,'4B')],
             [(3,'1Y'),(6,'2Y'),(8,'3Y'),(11,'4Y')], 'VCC 14 · GND 7'),
 '74LS32': T([(1,'1A'),(2,'1B'),(4,'2A'),(5,'2B'),(9,'3A'),(10,'3B'),(12,'4A'),(13,'4B')],
             [(3,'1Y'),(6,'2Y'),(8,'3Y'),(11,'4Y')], 'VCC 14 · GND 7'),
 '74LS04': T([(1,'1A'),(3,'2A'),(5,'3A'),(9,'4A'),(11,'5A'),(13,'6A')],
             [(2,'1Y'),(4,'2Y'),(6,'3Y'),(8,'4Y'),(10,'5Y'),(12,'6Y')], 'VCC 14 · GND 7'),
 '74LS11': T([(1,'1A'),(2,'1B'),(13,'1C'),(3,'2A'),(4,'2B'),(5,'2C'),(9,'3A'),(10,'3B'),(11,'3C')],
             [(12,'1Y'),(6,'2Y'),(8,'3Y')], 'VCC 14 · GND 7'),
 '74LS10': T([(1,'1A'),(2,'1B'),(13,'1C'),(3,'2A'),(4,'2B'),(5,'2C'),(9,'3A'),(10,'3B'),(11,'3C')],
             [(12,'/1Y'),(6,'/2Y'),(8,'/3Y')], 'VCC 14 · GND 7'),
 '74LS74': T([(2,'1D'),(3,'1CLK'),(1,'/1CLR'),(4,'/1PRE'),(12,'2D'),(11,'2CLK'),(13,'/2CLR'),(10,'/2PRE')],
             [(5,'1Q'),(6,'/1Q'),(9,'2Q'),(8,'/2Q')], 'VCC 14 · GND 7'),
 'CD4049': T([(3,'A'),(5,'B'),(7,'C'),(9,'D'),(11,'E'),(14,'F')],
             [(2,'/A'),(4,'/B'),(6,'/C'),(10,'/D'),(12,'/E'),(15,'/F')], 'VDD 1 · VSS 8 · NC 13, 16'),
 'MM74C922': T([(1,'Y1'),(2,'Y2'),(3,'Y3'),(4,'Y4'),(11,'X1'),(10,'X2'),(8,'X3'),(7,'X4'),(5,'OSC'),(6,'KBM'),(13,'/OE')],
               [(17,'A'),(16,'B'),(15,'C'),(14,'D'),(12,'DA')], 'VCC 18 · GND 9'),
 'LM323K': T([(1,'IN')],[(2,'OUT')],'GND 3 (case)'),
 '2PIN': T([(1,'1')],[(2,'2')],''),
 'CONN8': T([(1,'1'),(2,'2'),(3,'3'),(4,'4'),(5,'5'),(6,'6'),(7,'7'),(8,'8')],[],''),
 'CONN40': T([(i,str(i)) for i in range(1,41,2)],[(i,str(i)) for i in range(2,41,2)],''),
 'JP4': T([(1,'1'),(3,'3'),(5,'5'),(7,'7')],[(2,'2'),(4,'4'),(6,'6'),(8,'8')],''),
 'SIP9': T([(1,'COM')],[(2,'2'),(3,'3'),(4,'4'),(5,'5'),(6,'6'),(7,'7'),(8,'8'),(9,'9')],''),
}

P = {}      # ref -> dict(type, value, desc, nets{pin:net})
def part(ref, typ, value, desc, nets):
    P[ref] = dict(type=typ, value=value, desc=desc, nets=nets)

BUS = [f'BUS{i}' for i in range(8)]
A = [f'A{i}' for i in range(16)]

# ---------------- sheet 1: CPU, clock, reset, video ----------------
part('U1', 'CDP1802', 'CDP1802ACE', 'CPU, 8-bit CMOS', {
  1:'CLK0', 39:'XTAL', 3:'/CLEAR', 2:'+5V', 36:'/INT', 37:'/DMAOUT', 38:'/DMAIN', 24:'/EF1', 23:'/EF2', 22:'/EF3', 21:'/EF4',
  **{15-i: BUS[i] for i in range(8)}, **{25+i: A[i] for i in range(8)},
  34:'TPA', 33:'TPB', 7:'/MRD', 35:'/MWR', 5:'SC1', 6:'SC0', 19:'N0', 18:'N1', 17:'N2', 4:'NC'})
part('Y1', '2PIN', '1.75 MHz', 'Crystal, HC-6/U, parallel resonant', {1:'CLK0', 2:'XTAL'})
part('R1', '2PIN', '10 MΩ', 'Oscillator feedback', {1:'CLK0', 2:'XTAL'})
part('C1', '2PIN', '22 pF', 'Oscillator load', {1:'CLK0', 2:'GND'})
part('C2', '2PIN', '22 pF', 'Oscillator load', {1:'XTAL', 2:'GND'})
part('U11', 'CD4049', 'CD4049UBE', 'CMOS inverting buffer: colour-board clock; EF3 at full CMOS level', {
  3:'XTAL', 2:'CLK', 5:'KDA', 4:'/EF3', 7:'GND', 6:'NC', 9:'GND', 10:'NC', 11:'GND', 12:'NC', 14:'GND', 15:'NC'})
part('U2', 'CDP1864', 'CDP1864CE', 'COS/MOS PAL colour TV interface, 312-line non-interlaced', {
  2:'XTAL', 38:'/RESET', 35:'TPA', 34:'TPB', 5:'SC1', 6:'SC0', 7:'/MRD', 19:'N0', 17:'N2',
  **{15-i: BUS[i] for i in range(8)}, 23:'+5V', 22:'+5V', 21:'+5V', 16:'GND', 1:'GND', 24:'NC', 4:'GND',
  3:'/CLEAR', 36:'/INT', 37:'/DMAOUT', 18:'/EF1', 29:'V_RED', 27:'V_GRN', 28:'V_BLU', 30:'/CSYNC',
  31:'NC', 32:'NC', 33:'GND', 25:'NC', 26:'/BCKGND', 39:'NC'})
part('R2', '2PIN', '10 kΩ', 'Power-on reset', {1:'+5V', 2:'/RESET'})
part('C3', '2PIN', '10 µF 16 V', 'Power-on reset, tantalum', {1:'/RESET', 2:'GND'})
part('D1', '2PIN', '1N4148', 'Reset discharge diode', {1:'+5V', 2:'/RESET'})
part('SW17', '2PIN', 'Pushbutton', 'Service reset, inside rear cover', {1:'/RESET', 2:'GND'})
part('R3', '2PIN', '10 kΩ', 'Pull-up', {1:'+5V', 2:'/DMAIN'})
part('R4', '2PIN', '10 kΩ', 'Pull-up', {1:'+5V', 2:'/EF2'})
part('R5', '2PIN', '10 kΩ', 'Pull-up', {1:'+5V', 2:'/EF4'})
part('RN1', 'SIP9', '10 kΩ × 8', 'Bussed SIP, data bus pull-ups (TTL highs into CMOS)', {1:'+5V', **{2+i: BUS[i] for i in range(8)}})

# ---------------- sheet 2: address latch, decode, ROM, RAM ----------------
part('U4', '74LS373', '74LS373', 'Octal latch, high address byte', {
  3:A[0], 4:A[1], 7:A[2], 8:A[3], 13:A[4], 14:A[5], 17:A[6], 18:A[7], 11:'TPA', 1:'GND',
  2:A[8], 5:A[9], 6:A[10], 9:A[11], 12:A[12], 15:A[13], 16:A[14], 19:A[15]})
part('U5', '74LS138', '74LS138', 'Memory decode, 4 KB blocks', {
  1:A[12], 2:A[13], 3:A[14], 6:'+5V', 4:A[15], 5:'GND', 15:'/ROMSEL', 14:'/RAMSEL', 13:'/COLSEL',
  12:'NC', 11:'NC', 10:'NC', 9:'NC', 7:'NC'})
part('U7', '74LS138', '74LS138', 'Output decode, same terms as the 1864: /STEP = /MRD·N0·/N2', {
  1:'N0', 2:'N2', 3:'GND', 6:'+5V', 4:'/MRD', 5:'GND', 15:'NC', 14:'/STEP', 13:'NC', 12:'NC', 11:'NC', 10:'NC', 9:'NC', 7:'NC'})
part('U39', '74LS138', '74LS138', 'Input decode: /INP2 = MRD·N=2', {
  1:'N0', 2:'N1', 3:'N2', 6:'/MRD', 4:'GND', 5:'GND', 15:'NC', 14:'NC', 13:'/INP2', 12:'NC', 11:'NC', 10:'NC', 9:'NC', 7:'NC'})
part('U9', '74LS32', '74LS32', 'Quad OR: RAM strobe; active display', {
  1:'/RAMSEL', 2:'/MEMSTB', 3:'/RAMSTB', 4:'PIX', 5:'BCK', 6:'ACT', 9:'GND', 10:'GND', 8:'NC', 12:'GND', 13:'GND', 11:'NC'})
part('U42', '74LS32', '74LS32', 'Colour RAM write enables: lane select OR MWR', {
  1:'/LA0', 2:'/MWR', 3:'/LW0', 4:'/LA1', 5:'/MWR', 6:'/LW1', 9:'/LA2', 10:'/MWR', 8:'/LW2', 12:'/LA3', 13:'/MWR', 11:'/LW3'})
part('U6', '74LS139', '74LS139', 'RAM bank select; colour lane select', {
  1:'/RAMSTB', 2:A[10], 3:A[11], 15:'/COLSEL', 14:A[3], 13:A[4],
  4:'/RB0', 5:'/RB1', 6:'/RB2', 7:'/RB3', 12:'/LA0', 11:'/LA1', 10:'/LA2', 9:'/LA3'})
part('U3', '2716', '2716', '2 KB UV EPROM, Life ROM', {
  8:A[0], 7:A[1], 6:A[2], 5:A[3], 4:A[4], 3:A[5], 2:A[6], 1:A[7], 23:A[8], 22:A[9], 19:A[10],
  18:'/ROMSEL', 20:'/MRD', 21:'+5V', 9:BUS[0], 10:BUS[1], 11:BUS[2], 13:BUS[3], 14:BUS[4], 15:BUS[5], 16:BUS[6], 17:BUS[7]})
RAMA = {5:A[0], 6:A[1], 7:A[2], 4:A[3], 3:A[4], 2:A[5], 1:A[6], 17:A[7], 16:A[8], 15:A[9], 10:'/MWR'}
for bank in range(4):
    lo, hi = f'U{12+2*bank}', f'U{13+2*bank}'
    base = 0x1000 + bank * 0x400
    part(lo, '2114', '2114L', f'1K×4 static RAM, {base:04X}–{base+0x3FF:04X} D0–D3',
         {**RAMA, 8:f'/RB{bank}', 14:BUS[0], 13:BUS[1], 12:BUS[2], 11:BUS[3]})
    part(hi, '2114', '2114L', f'1K×4 static RAM, {base:04X}–{base+0x3FF:04X} D4–D7',
         {**RAMA, 8:f'/RB{bank}', 14:BUS[4], 13:BUS[5], 12:BUS[6], 11:BUS[7]})

# ---------------- sheet 3: colour expansion board ----------------
CRA = {5:A[0], 6:A[1], 7:A[2], 4:A[6], 3:A[7], 2:A[8], 1:A[9], 17:A[10], 16:'GND', 15:'GND', 10:'/MWR'}
for ln in range(4):
    part(f'U{20+ln}', '2114', '2114L', f'Colour RAM lane {ln} (pixels {2*ln}–{2*ln+1} of each byte)',
         {**CRA, 8:f'/CSC{ln}', 14:f'L{ln}R', 13:f'L{ln}G', 12:f'L{ln}B', 11:f'L{ln}L'})
part('U8', '74LS08', '74LS08', 'Colour RAM chip selects: write lane OR DMA', {
  1:'/LW0', 2:'/DMA', 3:'/CSC0', 4:'/LW1', 5:'/DMA', 6:'/CSC1', 9:'/LW2', 10:'/DMA', 8:'/CSC2', 12:'/LW3', 13:'/DMA', 11:'/CSC3'})
for k, (l1, l2) in enumerate([(0, 1), (2, 3)]):
    part(f'U{24+k}', '74LS244', '74LS244', f'Write buffers, data bus → lanes {l1} and {l2}', {
      1:f'/LA{l1}', 2:BUS[0], 4:BUS[1], 6:BUS[2], 8:BUS[3], 18:f'L{l1}R', 16:f'L{l1}G', 14:f'L{l1}B', 12:f'L{l1}L',
      19:f'/LA{l2}', 11:BUS[0], 13:BUS[1], 15:BUS[2], 17:BUS[3], 9:f'L{l2}R', 7:f'L{l2}G', 5:f'L{l2}B', 3:f'L{l2}L'})
    part(f'U{40+k}', '74LS374', '74LS374', f'Colour latch stage 2 (on-screen byte boundary), lanes {l1} and {l2}', {
      1:'GND', 11:'PX2',
      3:f'C{l1}R', 4:f'C{l1}G', 7:f'C{l1}B', 8:f'C{l1}L', 13:f'C{l2}R', 14:f'C{l2}G', 17:f'C{l2}B', 18:f'C{l2}L',
      2:f'D{l1}R', 5:f'D{l1}G', 6:f'D{l1}B', 9:f'D{l1}L', 12:f'D{l2}R', 15:f'D{l2}G', 16:f'D{l2}B', 19:f'D{l2}L'})
    part(f'U{26+k}', '74LS374', '74LS374', f'Colour latch stage 1 (end of DMA TPB), lanes {l1} and {l2}', {
      1:'GND', 11:'/DMAL',
      3:f'L{l1}R', 4:f'L{l1}G', 7:f'L{l1}B', 8:f'L{l1}L', 13:f'L{l2}R', 14:f'L{l2}G', 17:f'L{l2}B', 18:f'L{l2}L',
      2:f'C{l1}R', 5:f'C{l1}G', 6:f'C{l1}B', 9:f'C{l1}L', 12:f'C{l2}R', 15:f'C{l2}G', 16:f'C{l2}B', 19:f'C{l2}L'})
part('U36', '74LS10', '74LS10', 'DMA byte strobe: TPB · SC1 · /SC0', {
  1:'TPB', 2:'SC1', 13:'/SC0', 12:'/DMAL', 3:'GND', 4:'GND', 5:'GND', 6:'NC', 9:'GND', 10:'GND', 11:'GND', 8:'NC'})
part('U33', '74LS139', '74LS139', 'Shadow background decode; DMA state decode', {
  1:'GND', 2:'BGQ0', 3:'BGQ1', 4:'/BGBLU', 5:'NC', 6:'/BGGRN', 7:'/BGRED',
  15:'GND', 14:'SC0', 13:'SC1', 12:'NC', 11:'NC', 10:'/DMA', 9:'NC'})
part('U28', '74LS161', '74LS161', 'Pixel counter: reloaded each DMA byte; QC rising marks the on-screen byte boundary', {
  2:'CLK', 1:'+5V', 9:'/DMAL', 7:'+5V', 10:'+5V', 3:'PH0', 4:'PH1', 5:'PH2', 6:'PH3',
  14:'NC', 13:'PX1', 12:'PX2', 11:'NC', 15:'NC'})
part('JP1', 'JP4', '2×4 header', 'Pixel phase preset (set at bring-up)', {
  1:'PH0', 3:'PH1', 5:'PH2', 7:'PH3', 2:'GND', 4:'GND', 6:'GND', 8:'GND'})
part('RN2', 'SIP9', '4.7 kΩ × 8', 'Bussed SIP, phase preset pull-ups (4 used)', {
  1:'+5V', 2:'PH0', 3:'PH1', 4:'PH2', 5:'PH3', 6:'NC', 7:'NC', 8:'NC', 9:'NC'})
part('U29', '74LS153', '74LS153', 'Lane select: red, green (inputs rotated two lanes)', {
  14:'PX1', 2:'PX2', 1:'GND', 15:'GND', 6:'D2R', 5:'D3R', 4:'D0R', 3:'D1R', 10:'D2G', 11:'D3G', 12:'D0G', 13:'D1G', 7:'LR', 9:'LG'})
part('U30', '74LS153', '74LS153', 'Lane select: blue, LIT (inputs rotated two lanes)', {
  14:'PX1', 2:'PX2', 1:'GND', 15:'GND', 6:'D2B', 5:'D3B', 4:'D0B', 3:'D1B', 10:'D2L', 11:'D3L', 12:'D0L', 13:'D1L', 7:'LB', 9:'LL'})
part('U31', '74LS11', '74LS11', 'Pixel-on detect (1864 R·G·B, foreground is white); memory strobe', {
  1:'V_RED', 2:'V_GRN', 13:'V_BLU', 12:'PIX', 3:'/MRD', 4:'/MWR', 5:'+5V', 6:'/MEMSTB', 9:'GND', 10:'GND', 11:'GND', 8:'NC'})
part('U32', '74LS74', '74LS74', 'Shadow background counter (follows OUT 1)', {
  2:'/BGQ0', 3:'/STEP', 1:'/CLEAR', 4:'+5V', 5:'BGQ0', 6:'/BGQ0',
  12:'/BGQ1', 11:'/BGQ0', 13:'/CLEAR', 10:'+5V', 9:'BGQ1', 8:'/BGQ1'})
part('U10', '74LS04', '74LS04', 'Hex inverter', {
  1:'/BCKGND', 2:'BCK', 3:'SC0', 4:'/SC0', 5:'S', 6:'/S', 9:'/BGBLU', 8:'BGB', 11:'/BGGRN', 10:'BGG', 13:'/BGRED', 12:'BGR'})
part('U34', '74LS08', '74LS08', 'Foreground gating: S = PIX·LIT, lane RGB · S', {
  1:'PIX', 2:'LL', 3:'S', 4:'S', 5:'LR', 6:'FGR', 9:'S', 10:'LG', 8:'FGG', 12:'S', 13:'LB', 11:'FGB'})
part('U35', '74LS08', '74LS08', 'Background gating, off in blanking: BGEN = /S·ACT', {
  1:'/S', 2:'ACT', 3:'BGEN', 4:'BGEN', 5:'BGR', 6:'BGRO', 9:'BGEN', 10:'BGG', 8:'BGGO', 12:'BGEN', 13:'BGB', 11:'BGBO'})
for i, (ref, val, src, dst) in enumerate([('R10','220 Ω','FGR','VID_R'),('R11','470 Ω','BGRO','VID_R'),('R12','220 Ω','FGG','VID_G'),
                                          ('R13','470 Ω','BGGO','VID_G'),('R14','220 Ω','FGB','VID_B'),('R15','470 Ω','BGBO','VID_B')]):
    part(ref, '2PIN', val, 'Video mixer, foreground' if val.startswith('220') else 'Video mixer, background at about half level', {1:src, 2:dst})


# ---------------- Rev C: two boards joined by a 40-way ribbon ----------------
# The computer board (sheets 1, 2, 4) and the colour expansion board (sheet 3) meet at
# J3 and J4, 2 x 20 headers wired pin for pin. Grounds sit between the signal groups.
LINK = ['+5V', 'GND', 'BUS0', 'BUS1', 'BUS2', 'BUS3', 'A0', 'A1', 'A2', 'A6', 'A7', 'A8', 'A9', 'A10',
        '/MRD', '/MWR', '/MEMSTB', 'TPB', 'SC0', 'SC1', 'GND', 'CLK', '/LA0', '/LA1', '/LA2', '/LA3',
        '/STEP', '/CLEAR', 'V_RED', 'V_GRN', 'V_BLU', '/BCKGND', 'PIX', 'BCK', 'ACT', 'GND', 'VID_R', 'VID_G', 'VID_B', '+5V']
assert len(LINK) == 40 and len(set(LINK)) == 37

# ---------------- sheet 4: keypad, power, monitor ----------------
part('U37', 'MM74C922', 'MM74C922N', '16-key encoder with debounce', {
  1:'KY1', 2:'KY2', 3:'KY3', 4:'KY4', 11:'KX1', 10:'KX2', 8:'KX3', 7:'KX4', 5:'KOSC', 6:'KKBM', 13:'/INP2',
  17:BUS[0], 16:BUS[1], 15:BUS[2], 14:BUS[3], 12:'KDA'})
part('C4', '2PIN', '0.1 µF', 'Keypad scan oscillator', {1:'KOSC', 2:'GND'})
part('C5', '2PIN', '1 µF', 'Key-bounce mask', {1:'KKBM', 2:'GND'})
part('J2', 'CONN8', '8-pin header', 'To front-panel keypad SW1–SW16 (key k at row k÷4, column k mod 4)', {
  1:'KY1', 2:'KY2', 3:'KY3', 4:'KY4', 5:'KX1', 6:'KX2', 7:'KX3', 8:'KX4'})
part('U38', 'LM323K', 'LM323K', '+5 V 3 A regulator, TO-3 on rear heatsink', {1:'+9V', 2:'+5V'})
part('C6', '2PIN', '2.2 µF 25 V', 'Regulator input, tantalum', {1:'+9V', 2:'GND'})
part('C7', '2PIN', '100 µF 10 V', 'Bulk decoupling, +5 V', {1:'+5V', 2:'GND'})
part('J1', 'CONN8', '8-pin 0.156" header', 'To monitor chassis: 1 +9V, 2 GND, 3 R, 4 G, 5 B, 6 /CSYNC, 7 GND, 8 polarising key', {
  1:'+9V', 2:'GND', 3:'VID_R', 4:'VID_G', 5:'VID_B', 6:'/CSYNC', 7:'GND', 8:'NC'})

part('J3', 'CONN40', '2 × 20 header', 'Computer board end of the 40-way ribbon to the colour board (pin 1 = +5 V)', {i+1: n for i, n in enumerate(LINK)})
part('J4', 'CONN40', '2 × 20 header', 'Colour board end of the 40-way ribbon, wired pin for pin with J3', {i+1: n for i, n in enumerate(LINK)})

BYP = []
_n = 10
for ref in sorted([r for r in P if r.startswith('U') and r != 'U38'], key=lambda r: int(r[1:])):
    pins = [('VDD 40', ref)] if ref != 'U1' else [('VDD 40', 'U1'), ('VCC 16', 'U1')]
    if ref == 'U2': pins = [('VDD 40', 'U2')]
    for pin, r in pins:
        lab = TYPES[P[r]['type']]['P'].split(' · ')[0] if r not in ('U1', 'U2') else pin
        part(f'C{_n}', '2PIN', '0.1 µF', 'Ceramic disc bypass, at the IC supply pin', {1:'+5V', 2:'GND'})
        BYP.append((f'C{_n}', f'{r} {lab}')); _n += 1
part('C8', '2PIN', '10 µF 16 V', 'Tantalum, bulk at the main RAM array', {1:'+5V', 2:'GND'})
part('C9', '2PIN', '10 µF 16 V', 'Tantalum, bulk on the colour board', {1:'+5V', 2:'GND'})
BYP += [('C8', 'RAM bulk'), ('C9', 'colour bulk'), ('C7', 'U38 out')]

SHEETS = [
  ('1', 'CPU, clock, reset and video', [['U1'], ['U2'], ['U11', 'Y1', 'R1', 'C1', 'C2', 'R2', 'C3', 'D1', 'SW17', 'R3', 'R4', 'R5', 'RN1']]),
  ('2', 'Address latch, decoding, ROM and RAM', [['U4', 'U5', 'U7', 'U39'], ['U9', 'U6', 'U3'], ['U12', 'U14', 'U16', 'U18'], ['U13', 'U15', 'U17', 'U19']]),
  ('3', 'Colour expansion board (its own board, on the ribbon at J4)', [['J4', 'U20', 'U21', 'U22', 'U23'], ['U42', 'U8', 'U24', 'U25', 'U36'], ['U26', 'U27', 'U40', 'U41'], ['U33', 'U32'],
                                    ['U28', 'JP1', 'RN2', 'U29', 'U30'], ['U31', 'U10', 'U34', 'U35', 'R10', 'R11', 'R12', 'R13', 'R14', 'R15']]),
  ('4', 'Keypad, power, decoupling, monitor and colour board connectors', [['U37', 'C4', 'C5', 'J3'], ['J2', 'U38', 'C6', 'J1']]),
]

# ---------------- connectivity check ----------------
def check():
    cnt = collections.defaultdict(list)
    for ref, p in P.items():
        names = {n for n, _ in TYPES[p['type']]['L'] + TYPES[p['type']]['R']}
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
        if 'µF' in p['value'] and not p['value'].startswith('0.'):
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
        cls = 'nt pw' if net in ('+5V', 'GND', '+9V') else 'nt'
        o.append(f'<text class="{cls}" x="{xx}" y="{cy+3.5}" text-anchor="{anc}">{esc(net)}</text>')
    return '\n'.join(o), 34

def sym(ref, x, y):
    p = P[ref]; t = TYPES[p['type']]
    if p['type'] == '2PIN': return sym2(ref, x, y)
    L, R = t['L'], t['R']
    small = p['type'] in ('2PIN',)
    rows = max(len(L), len(R), 1)
    h = rows * PIN + 12
    bx = x + LAB + STUB
    out = []
    out.append(f'<text class="rf" x="{bx}" y="{y-20}">{esc(ref)}</text><text class="vl" x="{bx}" y="{y-6}">{esc(p["value"])}</text>')
    out.append(f'<rect class="bx" x="{bx}" y="{y}" width="{BOXW}" height="{h}"/>')
    for side, pins in (('L', L), ('R', R)):
        for i, (num, name) in enumerate(pins):
            py = y + 6 + PIN * i + PIN / 2 + (rows - len(pins)) * PIN / 2 * 0
            net = p['nets'][num]
            if side == 'L':
                x0, x1 = bx - STUB, bx
                out.append(f'<line class="pn" x1="{x0}" y1="{py}" x2="{x1}" y2="{py}"/>')
                out.append(f'<text class="nm" x="{bx+5}" y="{py+3.5}">{esc(name)}</text>')
                out.append(f'<text class="no" x="{x1-3}" y="{py-3}" text-anchor="end">{num}</text>')
                if net == 'NC': out.append(f'<text class="nc" x="{x0-3}" y="{py+3.5}" text-anchor="end">×</text>')
                else: out.append(f'<text class="nt{" pw" if net in ("+5V","GND","+9V") else ""}" x="{x0-3}" y="{py+3.5}" text-anchor="end">{esc(net)}</text>')
            else:
                x0, x1 = bx + BOXW, bx + BOXW + STUB
                out.append(f'<line class="pn" x1="{x0}" y1="{py}" x2="{x1}" y2="{py}"/>')
                out.append(f'<text class="nm" x="{x0-5}" y="{py+3.5}" text-anchor="end">{esc(name)}</text>')
                out.append(f'<text class="no" x="{x0+3}" y="{py-3}">{num}</text>')
                if net == 'NC': out.append(f'<text class="nc" x="{x1+3}" y="{py+3.5}">×</text>')
                else: out.append(f'<text class="nt{" pw" if net in ("+5V","GND","+9V") else ""}" x="{x1+3}" y="{py+3.5}">{esc(net)}</text>')
    foot = t['P']
    fy = y + h + 13
    if foot: out.append(f'<text class="vl" x="{bx}" y="{fy}">{esc(foot)}</text>'); fy += 13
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
            f'<text class="rf" x="8" y="19">LIFE-1 colour Life unit</text><text class="vl" x="328" y="19">Rev C</text>'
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
        key = (p['value'], p['desc'] if not p['desc'].startswith(('1K×4 static RAM', 'Colour RAM lane')) else p['desc'].split(',')[0].split(' lane')[0])
        if p['type'] == '2114': key = (p['value'], 'Colour RAM' if 'Colour' in p['desc'] else 'Main RAM')
        groups.setdefault(key, []).append(ref)
    rows = []
    for (val, desc), refs in groups.items():
        if val == '2114L':
            desc = ('1K×4 static RAM, colour RAM lanes 0–3' if desc == 'Colour RAM' else '1K×4 static RAM, 4 KB main memory at 1000–1FFF')
        def rng(rs):
            out=[]; pre=lambda r:r.rstrip('0123456789'); num=lambda r:int(r[len(pre(r)):])
            i=0
            while i < len(rs):
                j=i
                while j+1 < len(rs) and pre(rs[j+1])==pre(rs[i]) and num(rs[j+1])==num(rs[j])+1: j+=1
                out.append(rs[i] if j-i<2 else f'{rs[i]}–{rs[j]}') if j-i!=1 else out.extend([rs[i],rs[j]])
                i=j+1
            return ', '.join(out)
        rows.append(dict(qty=len(refs), refs=rng(refs), part=val, desc=desc))
    # supporting items
    ics = [r for r in P if r.startswith('U')]
    sizes = collections.Counter()
    pins = {'CDP1802':40,'CDP1864':40,'2716':24,'2114':18,'MM74C922':18,'74LS373':20,'74LS374':20,'74LS244':20,
            '74LS138':16,'74LS139':16,'74LS161':16,'74LS153':16,'CD4049':16,'74LS08':14,'74LS32':14,'74LS04':14,'74LS11':14,'74LS10':14,'74LS74':14}
    for r in ics:
        if P[r]['type'] in pins: sizes[pins[P[r]['type']]] += 1
    for n in sorted(sizes, reverse=True):
        rows.append(dict(qty=sizes[n], refs='—', part=f'{n}-pin DIP socket', desc='Low-profile socket'))
    rows += [dict(qty=16, refs='SW1–SW16', part='Key switch', desc='Front-panel keypad, keycaps 0–F (COSMAC layout)'),
             dict(qty=1, refs='—', part='Heatsink', desc='TO-3, for U38 on the rear panel'),
             dict(qty=1, refs='—', part='Monitor chassis', desc='13" PAL-standard colour monitor (15.625 kHz, 50 Hz), analogue RGB into 75 Ω, composite sync, +9 V 1.5 A low-voltage winding'),
             dict(qty=1, refs='—', part='Ribbon cable', desc='40-way, 0.05" pitch, about 15 cm, with two 2 × 20 IDC sockets: J3 to J4'),
             dict(qty=2, refs='—', part='PCB', desc='Double-sided boards: the computer board, and the colour board beside it behind the side panel')]
    return rows

if __name__ == '__main__':
    cnt, single = check()
    if single:
        for n, v in single.items(): print('SINGLE', n, v)
    svgs = [sheet(*s) for s in SHEETS]
    rows = bom()
    netlist = '\n'.join(f'{n:<9} {" ".join(sorted(v, key=lambda s:(s.split(".")[0].rstrip("0123456789"), int("".join(c for c in s.split(".")[0] if c.isdigit()) or 0), int(s.split(".")[1]))))}'
                        for n, v in sorted(cnt.items()))
    json.dump({'svgs': svgs, 'titles': [f'Sheet {s[0]}: {s[1]}' for s in SHEETS], 'bom': rows, 'netlist': netlist,
               'nparts': len(P), 'nnets': len(cnt)}, open(sys.argv[1] if len(sys.argv) > 1 else 'schem.json', 'w'))
    print('parts', len(P), 'nets', len(cnt), 'single-pin nets', len(single), 'BOM lines', len(rows))
