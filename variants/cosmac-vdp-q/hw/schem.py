#!/usr/bin/env python3
"""LIFE-5 wiring -> SVG schematic, BOM and connectivity check.
LIFE-5 has no board of its own: it is a stock 32K AVI ELF II running the program from
RAM, and a COSMAC VDP card that only listens to the 1802's Q line (the card's Q
terminal). This draws how they were connected for the first hardware run (2026-12-11/12):
the card's stage 1 build (a Waveshare Core2350B RP2350B module, HDMI out) and an interim
level-shifter breakout (TXS0108E) carrying Q to the card and cosmac-loader's two EF lines
back to the ELF. The card's stage 2 bus card carries the same three lines through a
74LVC245A (Q in) and 74LVC06A open-drain gates (EF out); see jhitesma/cosmac-vdp,
bringup/BREAKOUT.md and bringup/BUSCARD.md.

Pin numbers were checked against: TI TXS0108E data sheet (SCES642L, PW package, Table
4-1); the AVI ELF II main board schematic (AVIELF2v1-Sch.pdf, bus connectors P1-P5) as
used by cosmac-vdp's bus card; Waveshare's Core2350B pinout (pads named by GPIO number).
The breakout and the module carry their own decoupling capacitors."""
import json, html, collections, sys, os

def T(left, right, power):
    return {'L': left, 'R': right, 'P': power}

TYPES = {
 'TXS0108E': T([(2,'VCCA'),(1,'A1'),(3,'A2'),(4,'A3'),(5,'A4'),(6,'A5'),(7,'A6'),(8,'A7'),(9,'A8'),(10,'OE')],
               [(19,'VCCB'),(20,'B1'),(18,'B2'),(17,'B3'),(16,'B4'),(15,'B5'),(14,'B6'),(13,'B7'),(12,'B8'),(11,'GND')], ''),
 'CORE2350B': T([('3V','3V3 OUT'),('VB','VBUS'),('G','GND')],
                [('4','GPIO4'),('5','GPIO5'),('6','GPIO6'),('11','GPIO11')], 'HSTX GPIO 12–19 to HDMI, USB-C power: stage 1'),
 'ELFSLOT': T([(2,'+5V'),(4,'+5V'),(80,'GND'),(82,'GND')],
              [(74,'/EF3'),(66,'/EF1'),(18,'Q')], '86-pin bus slot, even row'),
 'USBC': T([('VBUS','VBUS')], [('GND','GND')], ''),
}
KICAD = {}

P = {}      # ref -> dict(type, value, desc, nets{pin:net})
def part(ref, typ, value, desc, nets):
    assert ref not in P, ref
    P[ref] = dict(type=typ, value=value, desc=desc, nets=nets)

part('J1', 'ELFSLOT', 'AVI ELF II slot', 'Any free bus slot of a stock AVI ELF II (32 KB RAM, CDP1861 removed: it drives /EF1). Pin 2n is the n-th contact of the even row from the +5 V end', {
  2:'+5V', 4:'+5V', 80:'GND', 82:'GND', 74:'/EF3', 66:'/EF1', 18:'Q'})
part('U1', 'TXS0108E', 'WCMCU-0108 (TXS0108E)', 'Level-shifter breakout, 3.3 V A side to the module, 5 V B side to the ELF; OE driven by the card. Screen each board before use (several were dead)', {
  2:'+3V3', 1:'LCLK', 3:'LDAT', 4:'QIN', 5:'NC', 6:'NC', 7:'NC', 8:'NC', 9:'NC', 10:'LOE',
  19:'+5V', 20:'/EF3', 18:'/EF1', 17:'Q', 16:'NC', 15:'NC', 14:'NC', 13:'NC', 12:'NC', 11:'GND'})
part('U2', 'CORE2350B', 'COSMAC VDP, stage 1', 'The card: Waveshare Core2350B (RP2350B) with HDMI out, firmware cosmac_vdp_txb.uf2. GPIO 4/5 drive the loader\'s clock and data, GPIO 6 reads Q, GPIO 11 enables U1', {
  '3V':'+3V3', 'VB':'VBUS', 'G':'GND', '4':'LCLK', '5':'LDAT', '6':'QIN', '11':'LOE'})
part('J2', 'USBC', 'USB-C', 'The card\'s USB: power, its console, and the cosmac-loader port that loads LIFE-5 into the ELF', {
  'VBUS':'VBUS', 'GND':'GND'})

BYP = []
EXTRA = [dict(qty=1, refs='—', part='AVI ELF II', desc='Stock, 32 KB RAM, toggle switches, IN button and hex display; CDP1861 removed while loading and running'),
         dict(qty=1, refs='—', part='Jumper wires', desc='About 11 short hook-up wires, under 15 cm, between the breakout, the module and the ELF II slot'),
         dict(qty=1, refs='—', part='HDMI monitor and cable', desc='Any monitor that takes 640 × 480 at 60 Hz'),
         dict(qty=1, refs='—', part='PC', desc='cosmac-loader (cosmac-load or its web page), clock EF3, data EF1: loads life.hex into the ELF over the card\'s USB')]
SHEETS = [('1', 'The ELF II, the breakout and the card', [['J1'], ['U1'], ['U2', 'J2']])]
POWER_NETS = ('+5V', 'GND', 'VBUS', '+3V3')
REV = 'As built, 2026-12-11'
TITLE = 'LIFE-5 wiring'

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
    if BYP and num == '4':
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
    rows += EXTRA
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
