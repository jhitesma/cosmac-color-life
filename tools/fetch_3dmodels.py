#!/usr/bin/env python3
"""Fetch only the KiCad 3D models a board uses, for `kicad-cli pcb render`.
The full kicad-packages3D library is several GB; a board needs a few dozen files.

    python3 tools/fetch_3dmodels.py BOARD.kicad_pcb [CACHE_DIR]

Prints the cache directory; point KICAD10_3DMODEL_DIR at it when rendering.
Models come from KiCad's own repository (CC-BY-SA 4.0 with exception) and are
cached under ~/.cache, not committed."""
import os, re, sys, urllib.request

BASE = 'https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/'

def main():
    board = sys.argv[1]
    cache = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser('~/.cache/kicad-3dmodels')
    text = open(board, encoding='utf-8').read()
    paths = sorted(set(re.findall(r'\(model "\$\{KICAD\d*_3DMODEL_DIR\}/([^"]+)"', text)))
    got = 0
    for rel in paths:
        dst = os.path.join(cache, rel)
        if os.path.exists(dst) and os.path.getsize(dst) > 0: continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        req = urllib.request.Request(BASE + rel, headers={'User-Agent': 'cosmac-color-life model fetch'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r, open(dst + '.part', 'wb') as f: f.write(r.read())
            os.replace(dst + '.part', dst); got += 1
        except Exception as e:
            print(f'warning: {rel}: {e}', file=sys.stderr)
    print(f'{len(paths)} models, {got} fetched', file=sys.stderr)
    print(cache)

if __name__ == '__main__':
    main()
