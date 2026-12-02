const path = require('path');
const L = require('../emu/core.js');
const { rom, syms } = require(process.env.ROM_JSON || path.join(__dirname, '../../../build/cdp1869-vis/rom.json'));
const m = new L.Machine(rom);
m.powerOn();
const V = 0x3F80, AGEC = 0x0000, AGEN = 0x0400, NC = 40 * 24;   // RAM offsets (RAM starts at 8000)
const gen = () => m.ram[V + 5] * 1000 + m.ram[V + 6] * 100 + m.ram[V + 7] * 10 + m.ram[V + 8];
// Expected colour index (R*4 + B*2 + G) for each age: the six bands all units follow.
const GREEN = 1, BLUE = 2, CYAN = 3, RED = 4, YELLOW = 5, MAGENTA = 6, WHITE = 7, BLACK = 0;
const COL = [0, GREEN, YELLOW, RED, RED, MAGENTA, MAGENTA, MAGENTA, MAGENTA, ...Array(7).fill(CYAN), WHITE];
const MONO = [0, ...Array(16).fill(WHITE)];
const BACK = [BLUE, BLACK, GREEN, RED];

function ref(a) {
  const o = new Uint8Array(NC);
  for (let y = 0; y < 24; y++) for (let x = 0; x < 40; x++) {
    let n = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) if (dx || dy)
      n += a[((y + dy + 24) % 24) * 40 + (x + dx + 40) % 40] ? 1 : 0;
    const age = a[y * 40 + x];
    o[y * 40 + x] = age ? (n === 2 || n === 3 ? Math.min(age + 1, 16) : 0) : (n === 3 ? 1 : 0);
  }
  return o;
}
function runUntil(fn, maxCycles = 2e8) {
  const end = m.total + maxCycles;
  while (m.total < end) { m.step(); if (fn()) return true; }
  return false;
}
const atCompute = () => m.r[m.p] === syms.COMPUTE && m.p === 3;
let fails = 0;
const check = (c, msg) => { if (!c) { fails++; console.log('FAIL', msg); } else console.log('ok  ', msg); };

// Glyph dots, independent of the ROM's table: solid, checker, 5 x 7 digits in a 6 x 8 cell.
const FONT = [[14,17,19,21,25,17,14],[4,12,4,4,4,4,14],[14,17,1,2,4,8,31],[31,2,4,2,1,17,14],[2,6,10,18,31,2,2],
              [31,16,30,1,1,17,14],[6,8,16,30,17,17,14],[31,1,2,4,8,8,8],[14,17,17,14,17,17,14],[14,17,17,15,1,2,12]];
const solid = () => true;
const checker = (gx, gy) => ((gx + gy) & 1) === 0;
const digit = d => (gx, gy) => gy >= 1 && gx < 5 && ((FONT[d][gy - 1] >> (4 - gx)) & 1) === 1;
const digitsNow = () => [m.ram[V + 5], m.ram[V + 6], m.ram[V + 7], m.ram[V + 8]];

// Compare the emulated picture with the ages, character by character, dot by dot.
// Live cell: solid in its age colour. Dead cell: checker in the background colour.
// Counter: white digits in the four top-left cells. Dots that are off show black.
function checkPicture(tab, label, digs) {
  const ages = m.ram.slice(AGEC, AGEC + NC), bg = BACK[m.ram[V + 12]];
  let pix = 0, bad = 0, cbad = 0, first = '';
  for (let y = 0; y < L.H; y++) for (let x = 0; x < L.W; x++) {
    const r = y >> 3, c = (x / 6) | 0, gx = x % 6, gy = y & 7, a = ages[r * 40 + c];
    const inCounter = digs && r === 0 && c < 4;
    const [shape, col] = inCounter ? [digit(digs[c]), WHITE] : a ? [solid, tab[a]] : [checker, bg];
    const want = shape(gx, gy) ? col : BLACK;
    pix++;
    if (m.frame[y * L.W + x] !== want) { bad++; if (inCounter) cbad++; if (!first) first = ` first at ${x},${y}: ${m.frame[y * L.W + x]} want ${want}`; }
  }
  check(bad === 0, `${label} (${pix} dots, ${bad} wrong, ${cbad} in the counter)${first}`);
}
// COMPUTE starts once the new page is home; let the VIS show a frame of it.
function settle() { runUntil(atCompute); m.frameReady = false; runUntil(() => m.frameReady); m.frameReady = false; runUntil(() => m.frameReady); }

// 1. power on: VIS set up, character memory loaded, first soup
check(runUntil(atCompute), 'reaches COMPUTE');
const a0 = m.ram.slice(AGEC, AGEC + NC);
const live = a0.reduce((s, v) => s + (v ? 1 : 0), 0);
check(gen() === 0 && live > 180 && live < 400, `gen 0000, soup has ${live} live cells`);
check(a0.every(v => v === 0 || v === 1), 'soup ages are 0/1');
check(m.cmd === 0x80 && !m.dispOff && m.fmt === 0x80C8 && (m.tone & 0x80),
      'VIS set up: 40 x 24, double page, 8-line, display on, black background, tone and noise off');
check(m.ram[V + 13] === 1 && m.hma === 960, 'first picture drawn into page 1 and made home');

// 2. generations match the reference
let okAll = true; const t0 = m.total, G = 12;
for (let g = 0; g < G; g++) {
  runUntil(atCompute);
  const prev = gen(), cur = m.ram.slice(AGEC, AGEC + NC);
  if (!runUntil(() => gen() !== prev)) { okAll = false; console.log('no gen'); break; }
  const nxt = m.ram.slice(AGEN, AGEN + NC), r = ref(cur);
  const bad = r.findIndex((v, i) => v !== nxt[i]);
  if (bad >= 0) { okAll = false; console.log('mismatch gen', gen(), 'cell', bad, r[bad], nxt[bad]); break; }
}
const secs = (m.total - t0) / G / (L.CLOCK / 8);
check(okAll, `${G} generations match reference Life (${secs.toFixed(2)} s/gen at 2.835 MHz)`);

// 3. the picture: every cell its age colour on the half-tone blue background, counter on top
settle();
checkPicture(COL, 'display matches ages and counter', digitsNow());
for (let i = 0; i < 18; i++) { const g = gen(); runUntil(() => gen() !== g); }   // let ages build up
settle();
const seen = new Set(m.ram.slice(AGEC, AGEC + NC).filter(a => a > 0).map(a => COL[a]));
checkPicture(COL, `older field: ${seen.size} of the 6 age colours on screen`, digitsNow());

// 4. keys
function press(k) { m.key = k; m.run(L.FRAME * 6); m.key = -1; m.run(L.FRAME * 2); }
for (const [i, name] of [[1, 'black'], [2, 'green'], [3, 'red'], [0, 'blue']]) {
  press(2); check(m.ram[V + 12] === i, `key 2 steps the background to ${name}`);
  settle(); checkPicture(COL, `${name} half-tone background on screen at once`, digitsNow());
}
press(0); settle();
check(m.ram[V + 3] === 0, 'key 0 hides the counter');
checkPicture(COL, 'field shows fully with the counter hidden', null);
const g1 = gen(); runUntil(() => gen() !== g1); check(gen() === (g1 + 1) % 10000, 'counter keeps counting while hidden');
press(3); check(m.ram[V + 4] === 1, 'key 3 sets no-colour mode');
settle(); checkPicture(MONO, 'every live cell white', null);
press(3); press(1); runUntil(atCompute);
check(gen() === 0, 'key 1 makes a new soup, counter back to 0000');
press(0); settle(); check(m.ram[V + 3] === 1, 'key 0 shows the counter again');
checkPicture(COL, 'counter back over the new soup', digitsNow());
press(4); press(9); check(true, 'keys 4 and 9 ignored without crash');

// 5. counter rolls over 9999 -> 0000
runUntil(atCompute); m.ram.set([9, 9, 9, 9], V + 5); runUntil(() => m.p === 3 && m.r[3] === syms.COPY);
check(gen() === 0, `counter 9999 -> 0000 (got ${gen()})`);

// 6. the VIS rule: page and character memory only outside the display
const f = m.visFirst;
check(m.visErr === 0, `no page/character memory access during the display (${m.visErr})` +
      (f ? ` first at PC ${f.pc.toString(16)} addr ${f.addr.toString(16)} line ${f.line}` : ''));
console.log(fails ? `${fails} FAILED` : 'ALL PASS', 'instructions', m.instr);
process.exit(fails ? 1 : 0);
