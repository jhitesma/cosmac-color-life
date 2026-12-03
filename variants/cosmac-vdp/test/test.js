// LIFE-4 tests: the ROM on the emulated machine (1802 + COSMAC VDP reference model).
// Generations against a reference Life, the cells' ages (held as birth slots in VRAM and
// aged through the palette) against reference ages, the picture pixel by pixel, keys.
const path = require('path');
const L = require('../emu/core.js');
const { rom, syms } = require(process.env.ROM_JSON || path.join(__dirname, '../../../build/cosmac-vdp/rom.json'));
const m = new L.Machine(rom);
m.powerOn();
m.vdp.draw = false;
const V = 0xFF00 - 0x8000;                   // variables, as a RAM offset
const v = k => m.ram[V + syms[k]];
const gen = () => +String.fromCharCode(...m.ram.slice(V + syms.V_GEN, V + syms.V_GEN + 4));
const mode = () => ({ W: v('V_WB') * 8, H: v('V_H'), RS: v('V_RS'), BAR: v('V_BARR'), VS: v('V_VSL') + 256 * v('V_VSH'), S: v('V_SCALE') & 7 });

// Palette tables as the README rules give them (ages 1..16), RGB.
const COL = [[0,0xD8,0x30],[0xF0,0xE8,0],[0xF0,0x10,0x10],[0xF0,0x10,0x10],[0xB0,0x40,0xFF],[0xB0,0x40,0xFF],[0xB0,0x40,0xFF],[0xB0,0x40,0xFF],
             ...Array(7).fill([0,0xE0,0xE0]), [255,255,255]];
const BG = [[0,0,0x70],[0,0,0],[0,0x3C,0],[0x50,0,0]];
const WHITE = [255, 255, 255];

let fails = 0;
const check = (c, msg) => { if (!c) { fails++; console.log('FAIL', msg); } else console.log('ok  ', msg); };
const atLoop = () => m.cpu.p === 3 && m.cpu.r[3] === syms.LOOP;
function runUntil(fn, max = 4e8) { const end = m.total + max; while (m.total < end) { m.step(); if (fn()) return true; } return false; }

// The live cells of the current bitmap (RAM), as 0/1 per cell.
function cells() {
  const { W, H, RS } = mode(), base = (v('V_CUR') << 8) - 0x8000, a = new Uint8Array(W * H);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++)
    a[y * W + x] = (m.ram[base + (y + 1) * RS + 1 + (x >> 3)] >> (7 - (x & 7))) & 1;
  return a;
}
function lifeStep(a, W, H) {
  const o = new Uint8Array(W * H);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let n = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) if (dx || dy)
      n += a[((y + dy + H) % H) * W + (x + dx + W) % W];
    o[y * W + x] = n === 3 || (n === 2 && a[y * W + x]) ? 1 : 0;
  }
  return o;
}
const nextAges = (ages, live) => ages.map((g, i) => (live[i] ? Math.min(g + 1, 16) : 0));

// The page on screen (layer 0 BASE as displayed) and each cell's age as the card shows it.
const shownPage = () => m.vdp.active[0x34] << 16 | m.vdp.active[0x33] << 8 | m.vdp.active[0x32];
function screenAges() {
  const { W, H, BAR, VS } = mode(), pg = shownPage(), s = v('V_STAMP'), out = new Uint8Array(W * H);
  let bad = 0;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const p = m.vdp.vram[pg + (y + BAR) * VS + x];
    out[y * W + x] = p === 0 ? 0 : p === 1 ? 16 : p < 240 ? Math.min(((s - p + 238) % 238) + 1, 16) : (bad++, 99);
  }
  return out;
}
function cmpAges(got, want, label) {
  const i = want.findIndex((a, k) => a !== got[k]);
  const { W } = mode();
  check(i < 0, `${label}` + (i < 0 ? '' : `: cell (${i % W},${(i / W) | 0}) age ${got[i]} on screen, ${want[i]} wanted`));
}

// The picture: one whole frame drawn after the flip, compared pixel by pixel with the
// ages and the colour table, below the 16-pixel status bar.
function checkPicture(table, label) {
  runUntil(atLoop);                        // just flipped: the next flip is a generation away
  live = cells(); ages = screenAges();
  m.vdp.draw = true;
  const f0 = m.vdp.frames; runUntil(() => m.vdp.frames >= f0 + 2);
  m.vdp.draw = false;
  const { W, S } = mode(), sc = 1 << S, bg = BG[v('V_BG')], f = m.vdp.frame;
  let bad = 0, first = '';
  for (let y = 16; y < 480; y++) for (let x = 0; x < 640; x++) {
    const a = ages[((y - 16) / sc | 0) * W + (x / sc | 0)];
    const want = a ? table[a - 1] : bg, o = (y * 640 + x) * 4;
    if (f[o] !== want[0] || f[o + 1] !== want[1] || f[o + 2] !== want[2]) {
      if (!bad++) first = ` first at ${x},${y}: ${f[o]},${f[o + 1]},${f[o + 2]} want ${want}`;
    }
  }
  check(bad === 0, `${label} (${bad} of 297,000 pixels wrong)${first}`);
}
function press(k) { m.key = k; m.run(40000); m.key = -1; m.run(40000); }

// ---- 1. power on ----
check(runUntil(atLoop), 'power-on reaches LOOP');
check(gen() === 0 && mode().W === 320 && mode().H === 232, 'gen 0000, 320 x 232 field');
check(m.clockHz === 8e6, `ROM sets the clock to 8.0 MHz through CLKOUT (${m.clockHz / 1e6} MHz)`);
let live = cells(), ages = live.map(c => c);
const pop = live.reduce((s, c) => s + c, 0);
check(pop > 0.2 * 74240 && pop < 0.3 * 74240, `soup: ${pop} live cells (about 1 in 4)`);
cmpAges(screenAges(), ages, 'soup on screen: every live cell a newborn, every dead cell 0');
const vr = m.vdp.active;
check(vr[0x30] === 0x0D && vr[0x31] === 0x11 && vr[0x40] === 0x32,
      'layers: L0 bitmap 8 bpp x2, L1 transparent 8x16 text');
const st = String.fromCharCode(...Array.from({ length: 80 }, (_, i) => m.vdp.vram[0x38000 + 2 * i]));
check(st.includes('LIFE-4') && st.includes(' GEN 0000 ') && st.includes('320x232') && st.includes('CLOCK  8.0 MHz'),
      `status row: "${st.trim()}"`);

// ---- 2. generations against reference Life, ages through the palette ----
function gens(n, label) {
  const { W, H } = mode();
  let ok = true, t = m.time, secs = [];
  for (let g = 0; g < n; g++) {
    const want = lifeStep(live, W, H), g0 = gen();
    if (!runUntil(atLoop)) { ok = false; console.log('no LOOP'); break; }
    const got = cells();
    const bad = want.findIndex((c, i) => c !== got[i]);
    if (bad >= 0 || gen() !== (g0 + 1) % 10000) { ok = false; console.log('mismatch at gen', gen(), 'cell', bad); break; }
    live = got; ages = nextAges(ages, live);
    secs.push(m.time - t); t = m.time;
  }
  check(ok, `${label}: ${n} generations match reference Life (${secs.slice(-3).map(s => s.toFixed(2)).join(', ')} s/gen at ${m.clockHz / 1e6} MHz)`);
  cmpAges(screenAges(), ages, `${label}: ages on screen match`);
}
gens(6, '320 x 232');
checkPicture(COL, 'picture: six age bands on a blue background');

// ---- 3. keys ----
press(2); checkPicture(COL, 'key 2: background black at once');
press(3); checkPicture(Array(16).fill(WHITE), 'key 3: colour off, every live cell white');
press(3); press(4);
const FINE = Array.from({ length: 16 }, (_, i) => [rom[syms.FINTAB + 3 * i], rom[syms.FINTAB + 3 * i + 1], rom[syms.FINTAB + 3 * i + 2]]);
checkPicture(FINE, 'key 4: fine ramp, each age its own colour');
press(4);
press(0);
check(m.vdp.active[0x40] === 0, 'key 0 hides the status text');
press(0); runUntil(() => m.vdp.active[0x40] === 0x32, 4e6); check(m.vdp.active[0x40] === 0x32, 'key 0 shows it again');
const c0 = m.clockHz; press(6);
check(m.clockHz === 10e6 && c0 === 8e6, `key 6: clock 8.0 -> ${m.clockHz / 1e6} MHz`);
press(6); check(m.clockHz === 12e6, 'key 6: 12.0 MHz');

// ---- 4. 160 x 116 (key 5), long enough for the sweep to recycle every birth slot ----
press(5);
check(runUntil(atLoop) && gen() === 0 && mode().W === 160 && mode().H === 116, 'key 5: new soup, 160 x 116, counter 0000');
check(m.vdp.active[0x31] === 0x22, 'layer 0 at x4');
live = cells(); ages = live.map(c => c);
gens(5, '160 x 116');
checkPicture(COL, 'picture at x4');
gens(255, '160 x 116, 260 generations (every slot reused)');
checkPicture(COL, 'picture after 260 generations: no slot aliasing');
const old = screenAges().filter(a => a === 16).length;
check(old > 0, `${old} cells aged 16+ on screen, re-stamped white`);

// ---- 5. counter rolls over, key 1 ----
m.ram.set([0x39, 0x39, 0x39, 0x39], V + syms.V_GEN);
runUntil(atLoop); check(gen() === 0, `counter 9999 -> 0000 (${gen()})`);
press(1); runUntil(atLoop); check(gen() === 0, 'key 1: new soup, counter 0000');
press(9); runUntil(atLoop); check(true, 'key 9 ignored');

console.log(fails ? `${fails} FAILED` : 'ALL PASS', 'cycles', m.total);
process.exit(fails ? 1 : 0);
