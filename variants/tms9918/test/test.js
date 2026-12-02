const path = require('path');
const L = require('../emu/core.js');
const { rom, syms } = require(process.env.ROM_JSON || path.join(__dirname, '../../../build/tms9918/rom.json'));
const m = new L.Machine(rom);
m.powerOn();
const V = 0x7F80, AGEC = 0x0000, AGEN = 0x0C00, NC = 64 * 48;   // RAM offsets (RAM starts at 8000)
const gen = () => m.ram[V + 5] * 1000 + m.ram[V + 6] * 100 + m.ram[V + 7] * 10 + m.ram[V + 8];
const COL = [0, 2, 11, 8, 8, 13, 13, 13, 13, 7, 7, 7, 7, 7, 7, 7, 15];
const FINE = [0, 2, 3, 11, 10, 9, 8, 6, 13, 5, 4, 7, 12, 1, 14, 15, 15];
const MONO = [0, ...Array(16).fill(15)];

function ref(a) {
  const o = new Uint8Array(NC);
  for (let y = 0; y < 48; y++) for (let x = 0; x < 64; x++) {
    let n = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) if (dx || dy)
      n += a[((y + dy + 48) % 48) * 64 + (x + dx + 64) % 64] ? 1 : 0;
    const age = a[y * 64 + x];
    o[y * 64 + x] = age ? (n === 2 || n === 3 ? Math.min(age + 1, 16) : 0) : (n === 3 ? 1 : 0);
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

// The counter: sprites 0/1 white at (6,6) and (22,6), shadows one pixel down-right.
const FONT = [[14,17,19,21,25,17,14],[4,12,4,4,4,4,14],[14,17,1,2,4,8,31],[31,2,4,2,1,17,14],[2,6,10,18,31,2,2],
              [31,16,30,1,1,17,14],[6,8,16,30,17,17,14],[31,1,2,4,8,8,8],[14,17,17,14,17,17,14],[14,17,17,15,1,2,12]];
const glyphOn = (d, gx, gy) => gx >= 0 && gx < 5 && gy >= 0 && gy < 14 && ((FONT[d][gy >> 1] >> (4 - gx)) & 1);
const digitsNow = () => [m.ram[V + 5], m.ram[V + 6], m.ram[V + 7], m.ram[V + 8]];
// What the counter puts on pixel (x, y): 15 (digit), 1 (shadow) or -1 (nothing)
function counterPix(digs, x, y) {
  for (const [ox, oy, c] of [[0, 0, 15], [1, 1, 1]]) {
    const k = (x - 6 - ox) >> 3, gx = (x - 6 - ox) - k * 8 - 1, gy = y - 7 - oy;
    if (x - 6 - ox >= 0 && k < 4 && glyphOn(digs[k], gx, gy)) return c;
  }
  return -1;
}

// Compare the emulated picture with the ages, cell by cell, pixel by pixel.
function checkPicture(tab, label, digs) {
  const ages = m.ram.slice(AGEC, AGEC + NC), bg = L.BACK[m.ram[V + 12]];
  let pix = 0, bad = 0, cbad = 0, first = '';
  for (let y = 0; y < 192; y++) for (let x = 0; x < 256; x++) {
    const a = ages[(y >> 2) * 64 + (x >> 2)], cell = a ? tab[a] : bg;
    const sp = digs ? counterPix(digs, x, y) : -1, want = sp >= 0 ? sp : cell;
    pix++;
    if (m.frame[y * 256 + x] !== want) { bad++; if (sp >= 0) cbad++; if (!first) first = ` first at ${x},${y}: ${m.frame[y * 256 + x]} want ${want}`; }
  }
  check(bad === 0, `${label} (${pix} px, ${bad} wrong, ${cbad} in the counter)${first}`);
}
// After COMPUTE begins the next upload has been made; let the VDP draw a frame of it.
function settle() { runUntil(atCompute); m.frameReady = false; runUntil(() => m.frameReady); }

// 1. power on: VDP set up, first soup
check(runUntil(atCompute), 'reaches COMPUTE');
const a0 = m.ram.slice(AGEC, AGEC + NC);
const live = a0.reduce((s, v) => s + (v ? 1 : 0), 0);
check(gen() === 0 && live > 600 && live < 1250, `gen 0000, soup has ${live} live cells`);
check(a0.every(v => v === 0 || v === 1), 'soup ages are 0/1');
check(Array.from(m.regs).join() === [0x00, 0xEA, 0x00, 0x00, 0x01, 0x20, 0x03, 0x0E].join(),
      'VDP registers: multicolour, display on, /INT on, 16x16 sprites, grey border');
let nbad = 0;
for (let r = 0; r < 24; r++) for (let c = 0; c < 32; c++) if (m.vram[r * 32 + c] !== c + (r >> 2) * 32) nbad++;
check(nbad === 0, 'name table holds the multicolour layout');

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
check(okAll, `${G} generations match reference Life (${secs.toFixed(2)} s/gen at 1.79 MHz)`);

// 3. the picture: every cell its age colour, counter sprites with shadow over the field
settle();
checkPicture(COL, 'display matches ages and counter', digitsNow());

// 4. keys
function press(k) { m.key = k; m.run(L.FRAME * 6); m.key = -1; m.run(L.FRAME * 2); }
press(2); check(m.ram[V + 12] === 1, 'key 2 steps the background');
settle(); checkPicture(COL, 'background black on screen at once', digitsNow());
press(0); settle();
check(m.ram[V + 3] === 0 && m.vram[0x1000] === 0xD0, 'key 0 hides the counter sprites');
checkPicture(COL, 'field shows fully with the counter hidden', null);
const g1 = gen(); runUntil(() => gen() !== g1); check(gen() === (g1 + 1) % 10000, 'counter keeps counting while hidden');
press(3); check(m.ram[V + 4] === 1, 'key 3 sets no-colour mode');
settle(); checkPicture(MONO, 'every live cell white', null);
press(3); press(4); check(m.ram[V + 13] === 1, 'key 4 turns on the fine age ramp');
for (let i = 0; i < 18; i++) { const g = gen(); runUntil(() => gen() !== g); }   // let ages build up
settle(); checkPicture(FINE, 'fine ramp: each age 1-15 its own colour', null);
const seen = new Set(m.ram.slice(AGEC, AGEC + NC).filter(a => a > 0 && a < 16));
check(seen.size >= 10, `fine ramp shows ${seen.size} different ages on screen`);
press(4); press(1); runUntil(atCompute);
check(gen() === 0, 'key 1 makes a new soup, counter back to 0000');
press(0); settle(); check(m.ram[V + 3] === 1, 'key 0 shows the counter again');
checkPicture(COL, 'counter back over the new soup', digitsNow());
press(9); check(true, 'key 9 ignored without crash');

// 5. counter rolls over 9999 -> 0000
runUntil(atCompute); m.ram.set([9, 9, 9, 9], V + 5); runUntil(() => m.p === 3 && m.r[3] === syms.COPY);
check(gen() === 0, `counter 9999 -> 0000 (got ${gen()})`);
check(m.vdpErr === 0, `VDP protocol clean: no illegal register writes (${m.vdpErr})`);
console.log(fails ? `${fails} FAILED` : 'ALL PASS', 'instructions', m.instr);
process.exit(fails ? 1 : 0);
