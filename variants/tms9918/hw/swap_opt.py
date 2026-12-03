#!/usr/bin/env python3
"""Pin and gate swapping for LIFE-3, the way a single-sided board was laid out by hand:
interchangeable pins are given whichever signal makes the wiring cross least.

    python3 variants/tms9918/hw/swap_opt.py [ITERATIONS]

schem.SWAPS lists the groups (slots that may trade signals, e.g. the 62256's address
pins, the channels of a '245, the gates of a '32) and why each is safe. This script
places the board as tools/pcb.py does, then hill-climbs the permutations: the cost is the
number of crossings between the straight-line spanning trees of all nets, then their
total length. The result goes to swaps.json, which schem.py applies, so schematic,
BOM and board all show the swapped pins."""
import os, sys, json, math, itertools, random, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools'))
os.environ.setdefault('PCB_STYLE', 'single')
os.environ['PCB_HW'] = HERE
import schem, pcb, pcbnew

OUT = os.path.join(HERE, 'swaps.json')

def pad_positions():
    with tempfile.TemporaryDirectory() as d:
        b = pcb.place(os.path.join(d, 'p.kicad_pcb'))
        pos = {}
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetNumber().isdigit():
                    v = p.GetPosition(); pos[(f.GetReference(), int(p.GetNumber()))] = (v.x / 1e6, v.y / 1e6)
        return pos

def mst(points):
    """Prim's spanning tree over a net's pads: list of edges ((x,y),(x,y))."""
    pts = list(points)
    if len(pts) < 2: return []
    inside = [pts[0]]; dist = {i: (math.dist(pts[0], q), pts[0]) for i, q in enumerate(pts[1:], 1)}
    edges = []
    while dist:
        i = min(dist, key=lambda k: dist[k][0]); _, a = dist.pop(i)
        q = pts[i]; edges.append((a, q))
        for k in dist:
            d = math.dist(q, pts[k])
            if d < dist[k][0]: dist[k] = (d, q)
    return edges

def cross(e, f):
    (a, b), (c, d) = e, f
    if a in (c, d) or b in (c, d): return False
    o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (o(a, b, c) > 0) != (o(a, b, d) > 0) and (o(c, d, a) > 0) != (o(c, d, b) > 0)

def flipped(pos, flips):
    """Pad positions with the given ICs turned 180 degrees about their pad centre."""
    if not flips: return pos
    out = dict(pos)
    for ref in flips:
        pts = [(k, v) for k, v in pos.items() if k[0] == ref]
        xs = [v[0] for _, v in pts]; ys = [v[1] for _, v in pts]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        for k, (x, y) in pts: out[k] = (2 * cx - x, 2 * cy - y)
    return out

def nets_with(perms, pos):
    """net -> pad positions, with the given permutations applied to schem.P."""
    nets = {}
    P = schem.apply_swaps(perms, copy=True)
    for ref, p in P.items():
        pw = pcb.power_pins(p['type'])
        for pin in set(p['nets']) | set(pw):
            n = p['nets'].get(pin) or pw.get(pin)
            if n and n != 'NC' and (ref, pin) in pos: nets.setdefault(n, []).append(pos[(ref, pin)])
    return nets

def cost(perms, pos):
    edges = []
    pos = flipped(pos, perms.get('_flip', []))
    for n, pts in nets_with(perms, pos).items():
        if n in pcb.POWER: continue                          # power and ground: pour and wide tracks
        edges += [(n, e) for e in mst(pts)]
    x = sum(1 for (n1, e1), (n2, e2) in itertools.combinations(edges, 2) if n1 != n2 and cross(e1, e2))
    length = sum(math.dist(*e) for _, e in edges)
    return x, length

def main():
    iters = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    pos = pad_positions()
    perms = {g: list(range(len(slots))) for g, (slots, why) in schem.SWAPS.items()}
    perms['_flip'] = []
    ics = sorted(r for r in schem.P if r.startswith('U') and len(schem.TYPES[schem.P[r]['type']]['L'] + schem.TYPES[schem.P[r]['type']]['R']) > 3)
    best = cost(perms, pos); print('start: crossings', best[0], 'length', round(best[1]))
    for it in range(iters):
        improved = False
        for g, (slots, why) in schem.SWAPS.items():
            for i, j in itertools.combinations(range(len(slots)), 2):
                perms[g][i], perms[g][j] = perms[g][j], perms[g][i]
                c = cost(perms, pos)
                if c < best: best = c; improved = True
                else: perms[g][i], perms[g][j] = perms[g][j], perms[g][i]
        for r in ics:                                        # try each IC turned end for end
            fl = perms['_flip']; trial = dict(perms, _flip=(fl + [r]) if r not in fl else [x for x in fl if x != r])
            c = cost(trial, pos)
            if c < best: best = c; perms = trial; improved = True
        print(f'sweep {it + 1}: crossings', best[0], 'length', round(best[1]), 'flipped', perms['_flip'])
        if not improved: break
    json.dump({g: v for g, v in perms.items()}, open(OUT, 'w'), indent=1)
    print('wrote', OUT)

if __name__ == '__main__':
    main()
