#!/usr/bin/env python3
"""Build the GitHub Pages site into dist/.
dist/index.html          comparison landing page (site/index.html)
dist/cdp1864/index.html  LIFE-1 unit: page template + emulator + ROM + schematic, one file"""
import json, os, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def p(*a): return os.path.join(ROOT, *a)

def build_cdp1864():
    b = p('build', 'cdp1864')
    rom = json.load(open(os.path.join(b, 'rom.json')))
    sch = json.load(open(os.path.join(b, 'schem.json')))
    sch = {k: sch[k] for k in ('svgs', 'titles', 'bom', 'netlist', 'nnets')}
    core = open(p('variants', 'cdp1864', 'emu', 'core.js')).read()
    core = core.replace("if (typeof module !== 'undefined') module.exports = LIFE1;", "")
    s = open(p('variants', 'cdp1864', 'web', 'page.html')).read()
    esc = lambda o: json.dumps(o).replace('</', '<\\/')
    lst = rom['listing']
    s = (s.replace('%%CORE%%', core).replace('%%ROM%%', json.dumps(rom['rom'])).replace('%%SYMS%%', json.dumps(rom['syms']))
          .replace('%%LISTING%%', esc(lst)).replace('%%USED%%', str(rom['used'])).replace('%%SCHEM%%', esc(sch)))
    s = s.replace('<main class="band"><div class="wrap">',
                  '<main class="band"><div class="wrap"><p style="margin:0 0 14px"><a href="../" style="color:inherit">← All three video options</a></p>', 1)
    assert '%%' not in s, 'unfilled placeholder'
    out = p('dist', 'cdp1864'); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'index.html'), 'w').write(s)
    return len(s)

if __name__ == '__main__':
    shutil.rmtree(p('dist'), ignore_errors=True); os.makedirs(p('dist'))
    n = build_cdp1864()
    if os.path.exists(p('site', 'index.html')):
        shutil.copy(p('site', 'index.html'), p('dist', 'index.html'))
    open(p('dist', '.nojekyll'), 'w').close()
    print(f'dist/cdp1864/index.html {n} bytes')
