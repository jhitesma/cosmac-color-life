#!/usr/bin/env python3
"""LIFE-3 PCB from the schem.py netlist, with KiCad's pcbnew Python API.

    python3 variants/tms9918/hw/pcb.py place  OUT.kicad_pcb     footprints placed, nets assigned, no tracks
    python3 variants/tms9918/hw/pcb.py dsn    IN.kicad_pcb OUT.dsn
    python3 variants/tms9918/hw/pcb.py ses    IN.kicad_pcb IN.ses OUT.kicad_pcb   import routes, pour GND, fill
    python3 variants/tms9918/hw/pcb.py check  IN.kicad_pcb     every pad's net equals the schematic's

Pad numbers are the physical pin numbers used in schem.py, so every net in the
schematic lands on the same pin on the board. `make pcb` runs the whole flow."""
import os, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import schem                                     # P (parts, nets), TYPES

FP = '/usr/share/kicad/footprints'
MM = pcbnew.FromMM
W, H = 202.0, 120.0                              # board outline, mm

def fp_for(ref, p):
    t = p['type']
    dip = {'CDP1802': 'DIP-40_W15.24mm_Socket', 'TMS9918A': 'DIP-40_W15.24mm_Socket', '62256': 'DIP-28_W15.24mm_Socket',
           '2716': 'DIP-24_W15.24mm_Socket', '74HCT373': 'DIP-20_W7.62mm_Socket', '74HCT245': 'DIP-20_W7.62mm_Socket',
           '74HCT244': 'DIP-20_W7.62mm_Socket', 'TMS4464': 'DIP-18_W7.62mm_Socket', 'MM74C922': 'DIP-18_W7.62mm_Socket',
           '74HCT139': 'DIP-16_W7.62mm_Socket', '74HCT32': 'DIP-14_W7.62mm_Socket', '74HCT04': 'DIP-14_W7.62mm_Socket',
           '74HCT74': 'DIP-14_W7.62mm_Socket'}
    if t in dip: return 'Package_DIP', dip[t]
    if t == '7805': return 'Package_TO_SOT_THT', 'TO-220-3_Vertical'
    if t == 'NPN': return 'Package_TO_SOT_THT', 'TO-92_Inline_Wide'
    if t == 'SIP9': return 'Resistor_THT', 'R_Array_SIP9'
    if t == 'CONN4': return 'Connector_Molex', 'Molex_KK-396_A-41791-0004_1x04_P3.96mm_Vertical'
    if t == 'CONN8': return 'Connector_PinHeader_2.54mm', 'PinHeader_1x08_P2.54mm_Vertical'
    k = ref.rstrip('0123456789')
    if k == 'R': return 'Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal'
    if k == 'Y': return 'Crystal', 'Crystal_HC49-U_Vertical'
    if k == 'D': return 'Diode_THT', 'D_DO-35_SOD27_P7.62mm_Horizontal'
    if k == 'SW': return 'Button_Switch_THT', 'SW_PUSH_6mm'
    if k == 'C':
        v = p['value']
        if v.startswith('100 µF'): return 'Capacitor_THT', 'CP_Radial_D6.3mm_P2.50mm'
        if v.startswith('10 µF'): return 'Capacitor_THT', 'CP_Radial_Tantal_D5.0mm_P5.00mm'
        return 'Capacitor_THT', 'C_Disc_D5.0mm_W2.5mm_P5.00mm'
    raise ValueError(ref)

# Placement: (x, y) of pad 1 in mm, rotation in degrees. ICs lie with pin 1 at
# the lower left (rotation 90), so they read left to right with the notch on the left.
PLACE = {
  # CPU and memory, top row
  'U1':  (14, 40, 90), 'U4': (70, 40, 90), 'U3': (100, 40, 90), 'U5': (136, 40, 90),
  # glue logic and keypad encoder, middle row
  'U10': (14, 66, 90), 'U6': (38, 66, 90), 'U7': (64, 66, 90), 'U8': (88, 66, 90), 'U14': (112, 66, 90),
  'J2':  (142, 66, 90), 'C4': (118, 76, 0), 'C5': (128, 76, 0),
  # video, bottom row: VRAM beside the VDP's AD/RD pins, the bus buffer beside its CD pins
  'U11': (14, 108, 90), 'U12': (42, 108, 90), 'U13': (70, 108, 90), 'U2': (100, 108, 90), 'U9': (156, 108, 90),
  'Y1':  (90, 84, 0), 'C2': (80, 78, 0), 'C3': (80, 86, 0), 'C8': (152, 86, 0),
  # reset and pull-ups, along the top edge
  'R1':  (14, 12, 0), 'C1': (30, 12, 0), 'D1': (40, 12, 0), 'SW17': (54, 8, 0),
  'RN1': (70, 12, 0), 'RN2': (100, 12, 0), 'C9': (62, 18, 0),
  # power and video out, right edge
  'J1':  (194, 32, 90), 'U15': (176, 12, 0), 'C6': (174, 22, 0), 'C7': (176, 38, 0),
  'R2':  (174, 46, 0), 'Q1': (188, 54, 0), 'R3': (174, 62, 0), 'R4': (174, 70, 0),
}
SOCKET_Z = 3.0                                   # mm the IC sits above the board in its socket
HOLES = [(4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)]

def power_pins(typ):
    """'VDD 40 · VCC 16 · VSS 20' -> {40:'+5V', 16:'+5V', 20:'GND'}"""
    out = {}
    for item in schem.TYPES[typ]['P'].split(' · '):
        if not item: continue
        name, *nums = item.replace(',', ' ').split()
        for n in nums:
            out[int(n)] = '+5V' if name in ('VCC', 'VDD') else 'GND' if name in ('VSS', 'GND') else 'NC'
    return out

def load(lib, name):
    return pcbnew.FootprintLoad(os.path.join(FP, lib + '.pretty'), name)

def place(out):
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(2)
    nets = {}
    def net(n):
        if n not in nets:
            ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni
        return nets[n]
    byp = {c: at.split() for c, at in schem.BYP if len(at.split()) == 3}   # C10 -> ['U1', 'VDD', '40']
    extra = {}
    for ref, p in schem.P.items():
        lib, name = fp_for(ref, p)
        f = load(lib, name)
        f.SetReference(ref); f.SetValue(p['value'])
        if name.startswith('DIP-') and name.endswith('_Socket'):
            # the socket's 3D model is empty: seat the IC's own model in it, for the renders
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = '${KICAD10_3DMODEL_DIR}/Package_DIP.3dshapes/' + name[:-len('_Socket')] + '.step'
            m.m_Offset = pcbnew.VECTOR3D(0, 0, SOCKET_Z)
            f.Models().append(m)
        if ref not in PLACE and ref not in byp: raise SystemExit(f'no placement for {ref}')
        x, y, rot = PLACE.get(ref, (0, 0, 0))
        f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        f.SetOrientationDegrees(rot)
        for pad in f.Pads():
            num = pad.GetNumber()
            if not num.isdigit(): continue
            n = p['nets'].get(int(num)) or power_pins(p['type']).get(int(num))
            if n is None: raise SystemExit(f'{ref} pad {num} not in netlist')
            if n != 'NC': pad.SetNet(net(n))
        b.Add(f)
    # each bypass capacitor sits beside its IC's supply pin: above a top-row pin, below a bottom-row one
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    for c, (ic, _, pin) in byp.items():
        f = fps[ic]; pad = f.FindPadByNumber(pin); pp = pad.GetPosition()
        top = pp.y < f.GetPosition().y - MM(1)
        cx = pcbnew.ToMM(pp.x) - 2.5; cy = pcbnew.ToMM(pp.y) + (-5 if top else 5)
        fps[c].SetPosition(pcbnew.VECTOR2I(MM(cx), MM(cy))); fps[c].SetOrientationDegrees(0)
    for i, (x, y) in enumerate(HOLES):
        h = load('MountingHole', 'MountingHole_3.2mm_M3'); h.SetReference(f'H{i+1}'); h.Reference().SetVisible(False)
        h.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); b.Add(h)
    # outline
    pts = [(0, 0), (W, 0), (W, H), (0, H), (0, 0)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0))); s.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1))); s.SetWidth(MM(0.1)); b.Add(s)
    pcbnew.SaveBoard(out, b)
    return b

POWER = ('+5V', 'GND', '+9V')

def rules(b):
    """Track widths and clearances: 0.25 mm signals, 0.6 mm power, 0.2 mm clearance."""
    ds = b.GetDesignSettings(); ns = ds.m_NetSettings
    d = ns.GetDefaultNetclass()
    d.SetTrackWidth(MM(0.25)); d.SetClearance(MM(0.2)); d.SetViaDiameter(MM(0.8)); d.SetViaDrill(MM(0.4))
    pw = pcbnew.NETCLASS('Power')
    pw.SetTrackWidth(MM(0.6)); pw.SetClearance(MM(0.25)); pw.SetViaDiameter(MM(1.0)); pw.SetViaDrill(MM(0.5))
    ns.SetNetclass('Power', pw)
    for n in POWER: ns.SetNetclassPatternAssignment(n, 'Power')
    ns.RecomputeEffectiveNetclasses()
    b.SynchronizeNetsAndNetClasses(True)

def widen(b):
    """Freerouting necks a few tracks down to 0.15 mm between pads; put them back to their class width."""
    n = 0
    for t in b.GetTracks():
        if t.GetClass() != 'PCB_TRACK': continue
        want = MM(0.6) if t.GetNetname() in POWER else MM(0.25)
        if t.GetWidth() < want: t.SetWidth(want); n += 1
    return n

def ground_pour(b):
    gnd = b.FindNet('GND')
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd)
        z.SetLocalClearance(MM(0.3)); z.SetMinThickness(MM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefSpokeWidth(MM(0.5)); z.SetThermalReliefGap(MM(0.4))
        ol = z.Outline(); ol.NewOutline()
        for x, y in ((0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)):
            ol.Append(MM(x), MM(y))
        b.Add(z)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'place':
        b = place(sys.argv[2]); print('placed', len(b.GetFootprints()), 'footprints,', b.GetNetCount(), 'nets')
    elif cmd == 'dsn':
        b = pcbnew.LoadBoard(sys.argv[2]); rules(b)
        assert pcbnew.ExportSpecctraDSN(b, sys.argv[3]), 'DSN export failed'
        print('exported', sys.argv[3])
    elif cmd == 'ses':
        b = pcbnew.LoadBoard(sys.argv[2]); rules(b)
        assert pcbnew.ImportSpecctraSES(b, sys.argv[3]), 'SES import failed'
        print('widened', widen(b), 'necked-down tracks')
        # GND pads are also wired by tracks, so a thermal with one spoke is still a solid joint
        b.GetDesignSettings().m_MinResolvedSpokes = 1
        ground_pour(b)
        pcbnew.SaveBoard(sys.argv[4], b)
        print('routed board', sys.argv[4], len(b.GetTracks()), 'tracks and vias')
    elif cmd == 'check':
        b = pcbnew.LoadBoard(sys.argv[2]); bad = n = 0
        for f in b.GetFootprints():
            p = schem.P.get(f.GetReference())
            if not p: continue
            for pad in f.Pads():
                if not pad.GetNumber().isdigit(): continue
                k = int(pad.GetNumber())
                want = p['nets'].get(k) or power_pins(p['type']).get(k); got = pad.GetNetname() or 'NC'
                n += 1
                if want != got: bad += 1; print('MISMATCH', f.GetReference(), k, want, got)
        print(f'{n} pads match the schematic netlist' if not bad else f'{bad} of {n} pads differ')
        sys.exit(1 if bad else 0)
