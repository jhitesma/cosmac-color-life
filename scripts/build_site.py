#!/usr/bin/env python3
"""Build the GitHub Pages site into dist/.
dist/index.html          comparison landing page (site/index.html)
dist/cdp1861/index.html  LIFE-0 unit: page template + emulator + ROM + schematic, one file
dist/cdp1864/index.html  LIFE-1 unit: page template + emulator + ROM + schematic, one file
dist/cdp1869-vis/index.html  LIFE-2 unit, the same way
dist/tms9918/index.html  LIFE-3 unit, the same way
dist/cosmac-vdp/index.html  LIFE-4 unit (COSMAC VDP), the same way, the card's model bundled in
dist/cosmac-vdp-q/index.html  LIFE-5 unit (an ELF II and the card's Q terminal), the same way, plus life.hex"""
import json, os, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def p(*a): return os.path.join(ROOT, *a)

def build_variant(name, glob, need_schem=True):
    b = p('build', name)
    rom = json.load(open(os.path.join(b, 'rom.json')))
    sch = None
    if need_schem or os.path.exists(os.path.join(b, 'schem.json')):
        sch = json.load(open(os.path.join(b, 'schem.json')))
        sch = {k: sch[k] for k in ('svgs', 'titles', 'bom', 'netlist', 'nnets')}
    mod = os.path.join(b, 'schem-modern.json')            # a modern build's BOM, when the unit has one
    modern = json.load(open(mod))['bom'] if os.path.exists(mod) else None
    core = open(p('variants', name, 'emu', 'core.js')).read()
    core = core.replace(f"if (typeof module !== 'undefined') module.exports = {glob};", "")
    bundle = p('build', 'cosmac-vdp', 'vdpmodel.js')      # LIFE-4, LIFE-5: the COSMAC VDP reference model goes first
    if 'VDPMODEL' in core:
        core = open(bundle).read().replace("if (typeof module !== 'undefined') module.exports = VDPMODEL;", "") + core
    s = open(p('variants', name, 'web', 'page.html')).read()
    esc = lambda o: json.dumps(o).replace('</', '<\\/')
    lst = rom['listing']
    s = (s.replace('%%CORE%%', core).replace('%%ROM%%', json.dumps(rom['rom'])).replace('%%SYMS%%', json.dumps(rom['syms']))
          .replace('%%LISTING%%', esc(lst)).replace('%%USED%%', str(rom['used'])).replace('%%SCHEM%%', esc(sch)).replace('%%MODERNBOM%%', esc(modern)))
    pcbdir = p('variants', name, 'hw', 'pcb')            # board renders, fab files and facts, when the unit has a PCB
    facts = [os.path.join(pcbdir, f) for f in (os.listdir(pcbdir) if os.path.isdir(pcbdir) else []) if f.endswith('-board.json')]
    boards = [json.load(open(f)) for f in sorted(facts)]       # a unit on several boards gets a list
    s = s.replace('%%BOARD%%', esc(boards[0] if len(boards) == 1 else boards or None))
    s = s.replace('<main class="band"><div class="wrap">',
                  '<main class="band"><div class="wrap"><p style="margin:0 0 14px"><a href="../" style="color:inherit">← All units</a></p>', 1)
    assert '%%' not in s, 'unfilled placeholder'
    out = p('dist', name); os.makedirs(out, exist_ok=True)
    if os.path.isdir(pcbdir):
        for f in os.listdir(pcbdir):
            if f.endswith(('.jpg', '.zip', '.pdf', '.csv')): shutil.copy(os.path.join(pcbdir, f), out)
    img = os.path.join(b, f'life{glob[-1]}-eprom.bin')        # EPROM image to program, when pins are swapped
    if os.path.exists(img): shutil.copy(img, out)
    hexf = os.path.join(b, 'life.hex')                         # LIFE-5: Intel HEX for cosmac-loader
    if os.path.exists(hexf): shutil.copy(hexf, out)
    open(os.path.join(out, 'index.html'), 'w').write(s)
    return len(s)

if __name__ == '__main__':
    shutil.rmtree(p('dist'), ignore_errors=True); os.makedirs(p('dist'))
    sizes = {'cdp1861': build_variant('cdp1861', 'LIFE0'),
             'cdp1864': build_variant('cdp1864', 'LIFE1'),
             'cdp1869-vis': build_variant('cdp1869-vis', 'LIFE2'),
             'tms9918': build_variant('tms9918', 'LIFE3'),
             'cosmac-vdp': build_variant('cosmac-vdp', 'LIFE4'),
             'cosmac-vdp-q': build_variant('cosmac-vdp-q', 'LIFE5')}
    if os.path.exists(p('site', 'index.html')):
        shutil.copy(p('site', 'index.html'), p('dist', 'index.html'))
    open(p('dist', '.nojekyll'), 'w').close()
    for k, n in sizes.items(): print(f'dist/{k}/index.html {n} bytes')
