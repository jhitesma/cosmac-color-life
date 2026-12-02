#!/usr/bin/env python3
"""Pin tables from the installed KiCad symbol libraries, to cross-check the
hand-written part types in variants/*/hw/schem.py.

    python3 tools/kicad_pins.py 74LS139 HM62256BLP ...     print number -> name

As a module: pins(symbol) -> {number: name} or None when KiCad (or the symbol)
is not installed, so checks can skip cleanly outside the dev container."""
import glob, os, re, sys

LIBDIRS = ['/usr/share/kicad/symbols', '/usr/share/kicad/library']
_cache = {}

def _libtext():
    if 'all' not in _cache:
        files = [f for d in LIBDIRS for f in glob.glob(os.path.join(d, '*.kicad_sym'))]
        _cache['all'] = {os.path.basename(f): open(f, encoding='utf-8').read() for f in files}
    return _cache['all']

def _block(text, name):
    """The (symbol "name" ...) block, by paren matching."""
    i = text.find(f'(symbol "{name}"')
    if i < 0: return None
    depth = 0
    for j in range(i, len(text)):
        c = text[j]
        if c == '(': depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0: return text[i:j + 1]
    return None

def pins(name):
    for text in _libtext().values():
        b = _block(text, name)
        if not b: continue
        out = {}
        m = re.search(r'\(extends "([^"]+)"\)', b)
        if m: out.update(pins(m.group(1)) or {})
        for pm in re.finditer(r'\(pin \w+ \w+.*?\(name "([^"]*)".*?\(number "([^"]*)"', b, re.S):
            out[pm.group(2)] = pm.group(1).replace('~{', '/').replace('}', '')
        return out
    return None

if __name__ == '__main__':
    for n in sys.argv[1:]:
        p = pins(n)
        print(n, 'not found' if p is None else
              ' '.join(f'{k}:{v}' for k, v in sorted(p.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0)))
