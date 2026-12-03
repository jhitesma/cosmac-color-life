#!/usr/bin/env python3
"""A unit's PCB from its hw/schem.py netlist, with KiCad's pcbnew Python API. Shared by
the LIFE units: each one's hw/board.py gives the board size, file name and placement.
Two styles, chosen by PCB_STYLE: 'double' (two layers, plated holes, period rules, no
jumpers) and 'single', described here.

A single-sided board a hobbyist of 1980 could etch at home: copper on the
bottom only, 0.8 mm signal and 1.5 mm power tracks, 0.5 mm clearance, big
oval IC pads, no tracks between IC pins. Where the copper can't get through,
an insulated wire jumper on the component side does (W1, W2, ...).

How the jumpers come about: Freerouting gets two layers, but every pad exists
on the bottom only, so the top layer can be reached only through vias, which
cost a lot. Each run of top-layer track then becomes one wire jumper between
its two holes. A jumper is a footprint with two pads both numbered 1 and
"duplicate pad numbers are jumpers" set, so KiCad's connectivity, the pad
check below and DRC all see it as the wire it is.

    PCB_HW=variants/<unit>/hw pcb.py place  OUT.kicad_pcb       footprints placed, nets assigned
    PCB_HW=...                pcb.py dsn    IN.kicad_pcb OUT.dsn
    PCB_HW=...                pcb.py ses    IN.kicad_pcb IN.ses OUT.kicad_pcb   routes, jumpers, GND
    PCB_HW=...                pcb.py check  IN.kicad_pcb       every pad's net equals the schematic's

Pad numbers are the physical pin numbers used in schem.py. tools/make_pcb.sh runs the flow."""
import os, sys, json, math
import pcbnew

STYLE = os.environ.get('PCB_STYLE', 'double')
SINGLE = STYLE == 'single'

HERE = os.path.abspath(os.environ.get('PCB_HW') or sys.exit('set PCB_HW to the unit\'s hw directory'))
sys.path.insert(0, HERE)
import board                                     # NAME, W0, H0, SPREAD, PLACE (or BOARDS of them)
_B = os.environ.get('PCB_BOARD')                 # a unit on several boards, or in two builds: which one
def C(key, default=None):
    return board.BOARDS[_B].get(key, default) if _B else getattr(board, key, default)
if C('NETLIST'): os.environ['LIFE_NETLIST'] = C('NETLIST')   # e.g. LIFE-0's modern build
import schem                                     # P (parts, nets), TYPES, BYP

FP = '/usr/share/kicad/footprints'
MM = pcbnew.FromMM
SPREAD = C('SPREAD')                            # placement scale: room between rows and chips for wide tracks
W, H = round(C('W0') * SPREAD), round(C('H0') * SPREAD)   # board outline, mm
POWER = ('+5V', 'GND', '+9V')
# Design rules, mm. Default: period home-etch rules (big pads, nothing between IC pins).
# A board may set board-house rules instead (thin tracks, one between IC pins, library pads).
SIG_W, PWR_W, CLR = C('SIG_W', 0.8), C('PWR_W', 1.5), C('CLR', 0.5)
HOLE_D, HOLE_DRILL = C('VIA', (1.6, 0.8))         # vias; on a single-sided board, jumper holes for 0.6 mm wire
HOME_PADS = C('PADS', 'home') == 'home'
WIRE_W, WIRE_CLR = 0.3, 0.15                     # top layer = wires: thin and close, they are not copper
RCA_MODEL = 'RCA_SameSky_RCJ-044_Horizontal.wrl'

def dip_pins(typ):
    t = schem.TYPES[typ]
    nums = [n for n, _ in t['L'] + t['R']] + [int(w) for w in t['P'].replace(',', ' ').split() if w.isdigit()]
    return max(nums)

def fp_for(ref, p):
    t = p['type']
    if ref in (C('FOOTPRINTS') or {}): return C('FOOTPRINTS')[ref]
    if C('FP') and C('FP')(ref, p): return C('FP')(ref, p)     # a board's own footprint choice (LIFE-4: SMD)
    if t[:2] in ('CD', 'TM', 'MM', '74') or t[0].isdigit() and t not in ('2PIN', '7805'):
        n = dip_pins(t)                          # every IC is a DIP in a socket: 0.6" from 24 pins up
        return 'Package_DIP', f'DIP-{n}_W{15.24 if n >= 24 else 7.62}mm_Socket'
    if t == '7805': return 'Package_TO_SOT_THT', 'TO-220-3_Vertical'
    if t == 'LM323K': return 'Package_TO_SOT_THT', 'TO-3'
    if t == 'JP4': return 'Connector_PinHeader_2.54mm', 'PinHeader_2x04_P2.54mm_Vertical'
    if t == 'OSC14': return 'Oscillator', 'Oscillator_DIP-14'
    if t == 'INV6': return 'Package_DIP', 'DIP-14_W7.62mm_Socket'
    if t == 'JACK': return 'Connector_BarrelJack', 'BarrelJack_Horizontal'
    if t == 'NPN': return 'Package_TO_SOT_THT', 'TO-92_Inline_Wide'
    if t == 'SIP9': return 'Resistor_THT', 'R_Array_SIP9'
    if t == 'POT': return 'Potentiometer_THT', 'Potentiometer_Piher_PT-10-V10_Vertical'
    if t == 'CONN2': return 'Connector_Molex', 'Molex_KK-254_AE-6410-02A_1x02_P2.54mm_Vertical'
    if t == 'CONN8': return 'Connector_Molex', 'Molex_KK-254_AE-6410-08A_1x08_P2.54mm_Vertical'
    if t == 'RCA': return None, 'RCA'
    k = ref.rstrip('0123456789')
    if k == 'R': return 'Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal'
    if k == 'Y': return 'Crystal', 'Crystal_HC49-U_Vertical'
    if k == 'D': return 'Diode_THT', 'D_DO-35_SOD27_P7.62mm_Horizontal'
    if k == 'SW': return 'Button_Switch_THT', 'SW_PUSH_6mm'
    if k == 'C':
        v = p['value']
        if 'Trimmer' in p['desc']: return 'Capacitor_THT', 'C_Disc_D7.5mm_W5.0mm_P5.00mm'   # ceramic trimmer, 5 mm pitch
        if v.startswith('100 µF'): return 'Capacitor_THT', 'CP_Radial_D6.3mm_P2.50mm'
        if v.startswith('10 µF'): return 'Capacitor_THT', 'CP_Radial_Tantal_D5.0mm_P5.00mm'
        return 'Capacitor_THT', 'C_Disc_D5.0mm_W2.5mm_P5.00mm'
    raise ValueError(ref)

PLACE = C('PLACE')
EDGE = C('EDGE')                                 # connectors on the right edge (default: every J but an RCA jack)
SOCKET_Z = 3.0                                   # mm the IC sits above the board in its socket
HOLES = [(4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)]

# ICs turned end for end (from swaps.json, chosen by swap_opt.py) to untangle their buses
_swaps = os.path.join(HERE, 'swaps.json')
FLIPS = set(json.load(open(_swaps)).get('_flip', [])) if os.path.exists(_swaps) else set()

def flip(f):
    """Turn a footprint 180 degrees about the centre of its pads, so it keeps its place."""
    xs = [p.GetPosition().x for p in f.Pads()]; ys = [p.GetPosition().y for p in f.Pads()]
    c = pcbnew.VECTOR2I((min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2)
    f.Rotate(c, pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T))

def pad_key(num):
    """A pad's key in the netlist: the pin number, or the pad name for lettered pads (USB-C A9, SH)."""
    return int(num) if num.isdigit() else num

def power_pins(typ):
    """'VDD 40 · VCC 16 · VSS 20' -> {40:'+5V', 16:'+5V', 20:'GND'}"""
    out = {}
    for item in schem.TYPES[typ]['P'].split(' · '):
        if not item: continue
        name, *nums = item.replace(',', ' ').split()
        for n in (n for n in nums if n.isdigit()):          # 'GND 3 (case)': pad 3 is the case
            out[int(n)] = '+5V' if name in ('VCC', 'VDD') else 'GND' if name in ('VSS', 'GND') else 'NC'
    return out

def load(lib, name):
    return pcbnew.FootprintLoad(os.path.join(FP, lib + '.pretty'), name)

ALL = pcbnew.PADSTACK.ALL_LAYERS
def bottom_only():
    L = pcbnew.LSET(); L.AddLayer(pcbnew.B_Cu); L.AddLayer(pcbnew.B_Mask); return L

def set_pad(pad, shape, sx, sy, drill=None):
    pad.SetShape(ALL, shape); pad.SetSize(ALL, pcbnew.VECTOR2I(MM(sx), MM(sy)))
    if drill: pad.SetDrillSize(pcbnew.VECTOR2I(MM(drill), MM(drill)))

def home_pads(f):
    """Bottom copper only, and pads big enough to drill by hand and solder with a
    1980 iron: ovals across 0.1" rows (1.7 mm along the row, 2.6 mm across),
    2.4 mm rounds elsewhere. Drills at least 0.9 mm."""
    pads = [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    for p in pads:
        if SINGLE: p.SetLayerSet(bottom_only())
        if p.GetShape(ALL) == pcbnew.PAD_SHAPE_OVAL and p.GetDrillSizeX() != p.GetDrillSizeY():
            continue                                         # slotted pads keep their own shape
        pos = p.GetFPRelativePosition()
        others = [q.GetFPRelativePosition() - pos for q in pads if q is not p]
        near = min(others, key=lambda v: math.hypot(v.x, v.y), default=None)
        d = max(p.GetDrillSizeX(), MM(0.9)) / 1e6
        close = [v for v in others if math.hypot(v.x, v.y) <= MM(2.6)]
        if close and any(abs(v.x) > abs(v.y) for v in close) and any(abs(v.y) > abs(v.x) for v in close):
            set_pad(p, pcbnew.PAD_SHAPE_CIRCLE, 1.7, 1.7, d)    # pins on a 0.1" grid both ways (2-row header)
        elif near is not None and math.hypot(near.x, near.y) <= MM(2.6):
            along_x = abs(near.x) > abs(near.y)
            w, h = (1.7, 2.6) if along_x else (2.6, 1.7)
            cur = p.GetSize(ALL)
            set_pad(p, pcbnew.PAD_SHAPE_OVAL, max(w, cur.x / 1e6 if not along_x else 0), max(h, cur.y / 1e6 if along_x else 0), d)
        else:
            cur = p.GetSize(ALL); s = max(2.4, cur.x / 1e6, cur.y / 1e6)
            if near is not None: s = min(s, math.hypot(near.x, near.y) / 1e6 - 2 * CLR)   # never into the neighbour
            shape = pcbnew.PAD_SHAPE_RECT if p.GetShape(ALL) == pcbnew.PAD_SHAPE_RECT else pcbnew.PAD_SHAPE_CIRCLE
            set_pad(p, shape, s, s, d)

def rca_footprint(b):
    """Same Sky RCJ-04x right-angle RCA jack, drawn from the data sheet's recommended
    PCB layout (RCJ-04 series sheet, mechanical drawing p. 2). Origin on the barrel axis
    at the body's front face, which sits on the board edge; the barrel points to -x.
    Terminal 2 (sleeve): slot 1.0 x 2.5 mm at x = 4. Terminal 1 (pin): slot 2.0 x 1.0 mm at x = 8.5."""
    f = pcbnew.FOOTPRINT(b)
    f.SetFPID(pcbnew.LIB_ID('life', 'RCA_SameSky_RCJ-04x_Horizontal'))
    for num, x, slot, size in (('2', 4.0, (1.0, 2.5), (2.4, 3.6)), ('1', 8.5, (2.0, 1.0), (3.4, 2.4))):
        p = pcbnew.PAD(f); p.SetNumber(num); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetShape(ALL, pcbnew.PAD_SHAPE_OVAL); p.SetSize(ALL, pcbnew.VECTOR2I(MM(size[0]), MM(size[1])))
        p.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG); p.SetDrillSize(pcbnew.VECTOR2I(MM(slot[0]), MM(slot[1])))
        p.SetLayerSet(bottom_only()); p.SetFPRelativePosition(pcbnew.VECTOR2I(MM(x), 0))
        f.Add(p)
    def line(layer, pts, w=0.12):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            s = pcbnew.PCB_SHAPE(f); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(MM(w))
            s.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0))); s.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1))); f.Add(s)
    line(pcbnew.F_SilkS, [(0, -5.2), (10.1, -5.2), (10.1, 5.2), (0, 5.2)])
    line(pcbnew.F_Fab, [(0, -5), (10, -5), (10, 5), (0, 5), (0, -5)], 0.1)
    line(pcbnew.F_Fab, [(0, -4.15), (-9.4, -4.15), (-9.4, 4.15), (0, 4.15)], 0.1)        # the barrel, past the edge
    line(pcbnew.F_CrtYd, [(-9.6, -5.5), (10.6, -5.5), (10.6, 5.5), (-9.6, 5.5), (-9.6, -5.5)], 0.05)
    m = pcbnew.FP_3DMODEL(); m.m_Filename = '${KIPRJMOD}/3d/' + RCA_MODEL; f.Models().append(m)
    return f

def rca_model(path):
    """Our own simple VRML model of the RCJ-044: yellow 10 x 10 x 13 mm body, nickel
    barrel 8.3 mm across, 9.4 mm long, axis 8 mm above the board. KiCad VRML units are 0.1 in."""
    u = lambda v: v / 2.54
    def box(x0, x1, y0, y1, z0, z1):
        v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        return v, f
    def cyl(x0, x1, r, zc, n=24):
        v = []; f = []
        for i in range(n):
            a = 2 * math.pi * i / n; v += [(x0, r * math.cos(a), zc + r * math.sin(a)), (x1, r * math.cos(a), zc + r * math.sin(a))]
        for i in range(n):
            j = (i + 1) % n; f.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
        f.append(tuple(2 * i for i in range(n))); f.append(tuple(2 * i + 1 for i in reversed(range(n))))
        return v, f
    def shape(vf, rgb):
        v, f = vf
        pts = ', '.join(f'{u(x):.4f} {u(-y):.4f} {u(z):.4f}' for x, y, z in v)
        idx = ' '.join(' '.join(map(str, face)) + ' -1' for face in f)
        em = ' '.join(f'{float(c) * 0.45:.2f}' for c in rgb.split())
        return (f'Shape {{ appearance Appearance {{ material Material {{ diffuseColor {rgb} emissiveColor {em} specularColor 0.3 0.3 0.3 shininess 0.3 }} }}\n'
                f'  geometry IndexedFaceSet {{ solid FALSE coord Coordinate {{ point [ {pts} ] }} coordIndex [ {idx} ] }} }}\n')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as out:
        out.write('#VRML V2.0 utf8\n# RCA jack, right angle (Same Sky RCJ-044 dimensions). Drawn for the LIFE units; same licence as the repo.\n')
        out.write(shape(box(0, 10, -5, 5, 0, 13), '0.95 0.78 0.1'))
        out.write(shape(cyl(-9.4, 0, 4.15, 8.0), '0.75 0.75 0.78'))
        out.write(shape(cyl(-9.5, -7.0, 1.6, 8.0), '0.1 0.1 0.1'))                       # the hole for the plug's pin

def block_models(path):
    """Plain blocks for parts KiCad's 3D library has no model of (board.MODELS entries given as
    (x, y, z mm, 'r g b')): centred on the model origin, standing on z = 0. VRML units are 0.1 in."""
    for ref, (spec, _) in (C('MODELS') or {}).items():
        if isinstance(spec, str): continue
        sx, sy, sz, rgb = spec; u = lambda v: v / 2.54
        v = [(x, y, z) for x in (-sx / 2, sx / 2) for y in (-sy / 2, sy / 2) for z in (0, sz)]
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        pts = ', '.join(f'{u(x):.4f} {u(y):.4f} {u(z):.4f}' for x, y, z in v)
        idx = ' '.join(' '.join(map(str, fc)) + ' -1' for fc in faces)
        os.makedirs(os.path.join(path, '3d'), exist_ok=True)
        with open(os.path.join(path, '3d', f'block-{ref}.wrl'), 'w') as out:
            out.write('#VRML V2.0 utf8\n# A plain block standing in for a part with no KiCad model. Drawn for the LIFE units.\n'
                      f'Shape {{ appearance Appearance {{ material Material {{ diffuseColor {rgb} specularColor 0.2 0.2 0.2 shininess 0.2 }} }}\n'
                      f'  geometry IndexedFaceSet {{ solid FALSE coord Coordinate {{ point [ {pts} ] }} coordIndex [ {idx} ] }} }}\n')

def no_via_area(b, f, margin=0.3):
    """Keep jumper holes out from under IC sockets, connectors and other parts."""
    bb = f.GetBoundingBox(False)
    z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowTracks(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowFootprints(False)
    L = pcbnew.LSET(); L.AddLayer(pcbnew.F_Cu); L.AddLayer(pcbnew.B_Cu); z.SetLayerSet(L)
    ol = z.Outline(); ol.NewOutline()
    x0, y0, x1, y1 = bb.GetLeft() - MM(margin), bb.GetTop() - MM(margin), bb.GetRight() + MM(margin), bb.GetBottom() + MM(margin)
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): ol.Append(x, y)
    z.SetZoneName(f'no-jumpers-{f.GetReference()}')
    b.Add(z)

def edge_keepout(b, band=1.5):
    """No copper within band mm of the board edge (Freerouting otherwise routes right up to it)."""
    for x0, y0, x1, y1 in ((0, 0, W, band), (0, H - band, W, H), (0, 0, band, H), (W - band, 0, W, H)):
        z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowFootprints(False)
        L = pcbnew.LSET(); L.AddLayer(pcbnew.F_Cu); L.AddLayer(pcbnew.B_Cu); z.SetLayerSet(L)
        ol = z.Outline(); ol.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): ol.Append(MM(x), MM(y))
        z.SetZoneName('edge-keepout'); b.Add(z)

def place(out):
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(2)
    nets = {}
    def net(n):
        if n not in nets:
            ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni
        return nets[n]
    byp = {c: at.split() for c, at in schem.BYP if len(at.split()) == 3}   # C10 -> ['U1', 'VDD', '40']
    mine = set(PLACE) | {c for c, (ic, _, _) in byp.items() if ic in PLACE}
    missing = sorted(set(schem.P) - mine)
    if missing and not C('PARTIAL'):                       # only a split unit's boards may leave parts out
        raise SystemExit(f'no placement for {", ".join(missing)}')
    for ref, p in schem.P.items():
        if ref not in mine: continue                       # on another of the unit's boards
        lib, name = fp_for(ref, p)
        f = rca_footprint(b) if name == 'RCA' else load(lib, name)
        f.SetReference(ref); f.SetValue(p['value'])
        if name.startswith('DIP-') and name.endswith('_Socket'):
            # the socket's 3D model is empty: seat the IC's own model in it, for the renders
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = '${KICAD10_3DMODEL_DIR}/Package_DIP.3dshapes/' + name[:-len('_Socket')] + '.step'
            m.m_Offset = pcbnew.VECTOR3D(0, 0, SOCKET_Z)
            f.Models().append(m)
        if ref in (C('MODELS') or {}):                    # a chip seated in its socket, for the renders
            path, (dx, dy, dz) = C('MODELS')[ref]           # a library model, or (x, y, z mm, colour): a plain block
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = '${KICAD10_3DMODEL_DIR}/' + path if isinstance(path, str) else f'${{KIPRJMOD}}/3d/block-{ref}.wrl'
            m.m_Offset = pcbnew.VECTOR3D(dx, dy, dz); f.Models().append(m)
        if name != 'RCA' and HOME_PADS: home_pads(f)
        if ref not in PLACE and ref not in byp: raise SystemExit(f'no placement for {ref}')
        x, y, rot = PLACE.get(ref, (0, 0, 0))
        if p['type'] == 'RCA': x = W                       # the jack's front face sits on the board edge
        elif ref in (EDGE if EDGE is not None else [r for r in PLACE if r.startswith('J')]):
            x = W - 6; y = y * SPREAD                      # edge connectors stay at the edge
        else: x, y = x * SPREAD, y * SPREAD
        if p['type'] == 'RCA': y = y * SPREAD
        f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        f.SetOrientationDegrees(rot)
        if ref in FLIPS: flip(f)
        for pad in f.Pads():
            num = pad.GetNumber()
            if not num.isdigit() and num not in p['nets']: continue   # mounting pads and the like
            n = p['nets'].get(pad_key(num)) or power_pins(p['type']).get(pad_key(num))
            if n is None: raise SystemExit(f'{ref} pad {num} not in netlist')
            if n != 'NC': pad.SetNet(net(n))
        b.Add(f)
    # each bypass capacitor sits beside its IC's supply pin: above a top-row pin, below a bottom-row one
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    for c, (ic, _, pin) in byp.items():
        if ic not in fps or c in PLACE: continue          # a board may place a bypass capacitor itself
        f = fps[ic]; pad = f.FindPadByNumber(pin); pp = pad.GetPosition()
        top = pp.y < f.GetPosition().y - MM(1)
        cx = pcbnew.ToMM(pp.x) - 2.5; cy = pcbnew.ToMM(pp.y) + (-5.5 if top else 5.5)
        fps[c].SetPosition(pcbnew.VECTOR2I(MM(cx), MM(cy))); fps[c].SetOrientationDegrees(0)
    if SINGLE:                                  # jumper holes stay out from under parts
        for f in b.GetFootprints(): no_via_area(b, f)
    edge_keepout(b)
    for i, (x, y) in enumerate(HOLES):
        h = load('MountingHole', 'MountingHole_3.2mm_M3'); h.SetReference(f'H{i+1}'); h.Reference().SetVisible(False)
        h.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); b.Add(h)
    pts = [(0, 0), (W, 0), (W, H), (0, H), (0, 0)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0))); s.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1))); s.SetWidth(MM(0.1)); b.Add(s)
    pcbnew.SaveBoard(out, b)
    rca_model(os.path.join(os.path.dirname(os.path.abspath(out)), '3d', RCA_MODEL))
    block_models(os.path.dirname(os.path.abspath(out)))
    return b

def rules(b):
    ds = b.GetDesignSettings(); ns = ds.m_NetSettings
    ds.m_TrackMinWidth = MM(SIG_W); ds.m_MinClearance = MM(CLR)
    ds.m_MinResolvedSpokes = 1                    # GND pads are also wired by tracks
    d = ns.GetDefaultNetclass()
    d.SetTrackWidth(MM(SIG_W)); d.SetClearance(MM(CLR)); d.SetViaDiameter(MM(HOLE_D)); d.SetViaDrill(MM(HOLE_DRILL))
    pw = pcbnew.NETCLASS('Power')
    pw.SetTrackWidth(MM(PWR_W)); pw.SetClearance(MM(CLR)); pw.SetViaDiameter(MM(HOLE_D)); pw.SetViaDrill(MM(HOLE_DRILL))
    ns.SetNetclass('Power', pw)
    for n in POWER: ns.SetNetclassPatternAssignment(n, 'Power')
    ns.RecomputeEffectiveNetclasses()
    b.SynchronizeNetsAndNetClasses(True)

def widen(b):
    """Freerouting may neck tracks down between pads; put them back to their class width."""
    n = 0
    for t in b.GetTracks():
        if t.GetClass() != 'PCB_TRACK' or t.GetLayer() != pcbnew.B_Cu: continue
        want = MM(PWR_W) if t.GetNetname() in POWER else MM(SIG_W)
        if t.GetWidth() < want: t.SetWidth(want); n += 1
    return n

def jumpers(b):
    """Every connected run of top-layer track becomes wire jumpers between its holes
    (a run joining more than two holes becomes a chain of jumpers). Returns their list."""
    key = lambda v: (round(v.x / 1000), round(v.y / 1000))          # 1 µm grid
    top = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcbnew.F_Cu]
    vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
    parent = {}
    def find(a):
        while parent.setdefault(a, a) != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for t in top: parent[find(key(t.GetStart()))] = find(key(t.GetEnd()))
    groups = {}
    for v in vias:
        k = key(v.GetPosition())
        if k in parent: groups.setdefault(find(k), []).append(v)
    out = []; n = 0
    for vs in groups.values():
        # chain the holes nearest-first: a run joining three holes is one wire with a tap in the middle
        todo = vs[1:]; chain = [vs[0]]
        while todo:
            nxt = min(todo, key=lambda v: (v.GetPosition() - chain[-1].GetPosition()).EuclideanNorm()); todo.remove(nxt); chain.append(nxt)
        if len(chain) < 2: continue
        n += 1; out += make_jumper(b, f'W{n}', [v.GetPosition() for v in chain], chain[0].GetNet())
    for t in top + vias: b.Delete(t)
    return out

def make_jumper(b, ref, pts, net):
    """One wire jumper through holes at pts (two or more), drawn on the silkscreen."""
    f = pcbnew.FOOTPRINT(b); f.SetFPID(pcbnew.LIB_ID('life', 'WireJumper'))
    f.SetReference(ref); f.SetValue('wire jumper'); f.SetPosition(pts[0])
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
    for pos in pts:
        p = pcbnew.PAD(f); p.SetNumber('1'); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetShape(ALL, pcbnew.PAD_SHAPE_CIRCLE); p.SetSize(ALL, pcbnew.VECTOR2I(MM(HOLE_D), MM(HOLE_D)))
        p.SetDrillSize(pcbnew.VECTOR2I(MM(HOLE_DRILL), MM(HOLE_DRILL))); p.SetLayerSet(bottom_only())
        f.Add(p); p.SetPosition(pos); p.SetNet(net)
    for p0, p1 in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(f); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.F_SilkS); s.SetWidth(MM(0.3))
        s.SetStart(p0); s.SetEnd(p1); f.Add(s)
    f.SetDuplicatePadNumbersAreJumpers(True)
    b.Add(f)
    mm = lambda v: round(pcbnew.ToMM(v), 2)
    return [dict(ref=f'{ref}' if len(pts) == 2 else f'{ref}.{i+1}', net=net.GetNetname(), x0=mm(p0.x), y0=mm(p0.y),
                 x1=mm(p1.x), y1=mm(p1.y), length=round(pcbnew.ToMM((p1 - p0).EuclideanNorm()), 1))
            for i, (p0, p1) in enumerate(zip(pts, pts[1:]))]

def ground_pour(b):
    """GND fills the spare copper: the bottom only on the single-sided board, both sides otherwise."""
    for layer in ([pcbnew.B_Cu] if SINGLE else [pcbnew.F_Cu, pcbnew.B_Cu]):
        z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet('GND'))
        z.SetLocalClearance(MM(0.6)); z.SetMinThickness(MM(0.6))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefSpokeWidth(MM(0.8)); z.SetThermalReliefGap(MM(0.6))
        ol = z.Outline(); ol.NewOutline()
        for x, y in ((1, 1), (W - 1, 1), (W - 1, H - 1), (1, H - 1)): ol.Append(MM(x), MM(y))
        b.Add(z)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'place':
        b = place(sys.argv[2]); print('placed', len(b.GetFootprints()), 'footprints,', b.GetNetCount(), 'nets')
    elif cmd == 'dsn':
        b = pcbnew.LoadBoard(sys.argv[2]); rules(b)
        assert pcbnew.ExportSpecctraDSN(b, sys.argv[3]), 'DSN export failed'
        if SINGLE:
            # The top layer is only ever wire jumpers, so give it thin, close "tracks": the
            # copper rules apply to the bottom layer alone. Specctra layer_rule, per net class.
            d = open(sys.argv[3]).read()
            lr = f'(layer_rule F.Cu (rule (width {WIRE_W*1000:.0f}) (clearance {WIRE_CLR*1000:.0f})))'
            n = d.count('(circuit'); d = d.replace('(circuit', lr + '\n      (circuit')
            # KiCad keeps plated pads on every copper layer; for the router, component pads
            # exist on the bottom only, so the top layer is reachable through jumper holes alone.
            import re
            d = re.sub(r'(\(padstack (?!"?Via)[^\n]*\n)((?:\s*\(shape[^\n]*\n)+)',
                       lambda m: m.group(1) + ''.join(l for l in m.group(2).splitlines(True) if ' F.Cu ' not in l), d)
            # and every mm of wire costs six times a mm of copper, so jumpers stay short
            ar = ('(autoroute_settings (fanout off) (autoroute on) (postroute on) (vias on) (via_costs 120) (start_ripup_costs 100)'
                  ' (layer_rule F.Cu (active on) (preferred_direction horizontal)'
                  ' (preferred_direction_trace_costs 6.0) (against_preferred_direction_trace_costs 6.0))'
                  ' (layer_rule B.Cu (active on) (preferred_direction vertical)'
                  ' (preferred_direction_trace_costs 1.0) (against_preferred_direction_trace_costs 1.2)))')
            d = d.replace('    (boundary', '    ' + ar + '\n    (boundary', 1)        # after the layers it names
            open(sys.argv[3], 'w').write(d)
            print('top-layer wire rule and costs added to', n, 'net classes')
        print('exported', sys.argv[3])
    elif cmd == 'ses':
        b = pcbnew.LoadBoard(sys.argv[2]); rules(b)
        assert pcbnew.ImportSpecctraSES(b, sys.argv[3]), 'SES import failed'
        print('widened', widen(b), 'necked-down tracks')
        js = jumpers(b) if SINGLE else []
        ground_pour(b)
        out = sys.argv[4]
        pcbnew.SaveBoard(out, b)
        rca_model(os.path.join(os.path.dirname(os.path.abspath(out)), '3d', RCA_MODEL))
        block_models(os.path.dirname(os.path.abspath(out)))
        tracks = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
        vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
        stats = dict(style=STYLE, board=_B or '', name=C('NAME'), width_mm=W, height_mm=H,
                     layers='single-sided, bottom copper' if SINGLE else 'two layers, plated through holes', vias=len(vias), signal_mm=SIG_W, power_mm=PWR_W,
                     clearance_mm=CLR, jumpers=len({j['ref'].split('.')[0] for j in js}), jumper_wires=len(js),
                     jumper_mm=round(sum(j['length'] for j in js)),
                     tracks=len(tracks), parts=len(schem.P))
        base = os.path.splitext(out)[0]
        json.dump(stats, open(base + '-board.json', 'w'), indent=1)
        with open(base + '-jumpers.csv', 'w') as f:
            f.write('ref,net,x0_mm,y0_mm,x1_mm,y1_mm,length_mm\n')
            for j in js: f.write(f"{j['ref']},{j['net']},{j['x0']},{j['y0']},{j['x1']},{j['y1']},{j['length']}\n")
        print('routed board', out, len(tracks), 'tracks,', stats['jumpers'], 'wire jumpers,', len(js), 'wire runs')
    elif cmd == 'turn':
        # turn named two-pin parts end for end in a routed board (pads trade places, so each
        # lands on the other's copper) and give the pads the schematic's nets: used once to
        # correct diodes routed with pin 1 = anode before the netlists used KiCad's pin 1 = cathode
        b = pcbnew.LoadBoard(sys.argv[2])
        for f in b.GetFootprints():
            if f.GetReference() not in sys.argv[3:]: continue
            flip(f); p = schem.P[f.GetReference()]
            for pad in f.Pads(): pad.SetNet(b.FindNet(p['nets'][int(pad.GetNumber())]))
            print('turned', f.GetReference())
        pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[2], b)
    elif cmd == 'check':
        b = pcbnew.LoadBoard(sys.argv[2]); bad = n = 0
        for f in b.GetFootprints():
            p = schem.P.get(f.GetReference())
            if not p: continue
            for pad in f.Pads():
                if not pad.GetNumber().isdigit() and pad.GetNumber() not in p['nets']: continue
                k = pad_key(pad.GetNumber())
                want = p['nets'].get(k) or power_pins(p['type']).get(k); got = pad.GetNetname() or 'NC'
                n += 1
                if want != got: bad += 1; print('MISMATCH', f.GetReference(), k, want, got)
        top = [t for t in b.GetTracks() if t.GetLayer() == pcbnew.F_Cu or t.GetClass() == 'PCB_VIA'] if SINGLE else []
        if top: bad += 1; print(f'{len(top)} tracks or vias left on the top layer')
        print(f'{n} pads match the schematic netlist' + ('; no top copper' if SINGLE else '') if not bad else f'{bad} problems in {n} pads')
        sys.exit(1 if bad else 0)
