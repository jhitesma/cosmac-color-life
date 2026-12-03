const path = require('path');
const L = require('../emu/core.js');
const { rom, syms } = require(process.env.ROM_JSON || path.join(__dirname, '../../../build/cdp1861/rom.json'));
const m = new L.Machine(rom);
m.powerOn();
const V = 0x780, CUR = 0x200, NXT = 0x300;       // RAM offsets (RAM starts at 0800)
const gen = () => m.ram[V + 6] * 1000 + m.ram[V + 7] * 100 + m.ram[V + 8] * 10 + m.ram[V + 9];
const cells = off => { const a = new Uint8Array(2048); for (let i = 0; i < 2048; i++) a[i] = (m.ram[off + (i >> 3)] >> (7 - (i & 7))) & 1; return a; };

function ref(a) {
  const o = new Uint8Array(2048);
  for (let y = 0; y < 32; y++) for (let x = 0; x < 64; x++) {
    let n = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) if (dx || dy)
      n += a[((y + dy + 32) % 32) * 64 + (x + dx + 64) % 64];
    const alive = a[y * 64 + x];
    o[y * 64 + x] = (n === 3 || (alive && n === 2)) ? 1 : 0;
  }
  return o;
}
function runUntil(fn, maxCycles = 2e8) {
  const end = m.total + maxCycles;
  while (m.total < end) { m.bus(); m.step(); if (fn()) return true; }
  return false;
}
const atCompute = () => m.r[m.p] === syms.COMPUTE && m.p === 3;
let fails = 0;
const check = (c, msg) => { if (!c) { fails++; console.log('FAIL', msg); } else console.log('ok  ', msg); };

// The counter: a dark 17 x 7 box at the top left, lit 3 x 5 digits at x = 1, 5, 9, 13, rows 1-5.
const FONT = [[7,5,5,5,7],[2,6,2,2,7],[7,1,7,4,7],[7,1,3,1,7],[5,5,7,1,1],[7,4,7,1,7],[7,4,7,5,7],[7,1,1,2,2],[7,5,7,5,7],[7,5,7,1,7]];
function counterDot(digs, x, y) {
  if (x > 16 || y > 6) return -1;
  if (y < 1 || y > 5 || x === 0 || (x - 1) % 4 === 3) return 0;
  const k = (x - 1) >> 2, gx = (x - 1) & 3;
  return (FONT[digs[k]][y - 1] >> (2 - gx)) & 1;
}
const digitsNow = () => [m.ram[V + 6], m.ram[V + 7], m.ram[V + 8], m.ram[V + 9]];

// Compare the picture with CUR, dot by dot: each cell row is 4 display lines.
function checkPicture(label, digs) {
  const c = cells(CUR), inv = m.ram[V + 5] ? 1 : 0;
  let bad = 0, cbad = 0, first = '';
  for (let line = 0; line < 128; line++) for (let x = 0; x < 64; x++) {
    const y = line >> 2, cd = digs ? counterDot(digs, x, y) : -1;
    const want = cd >= 0 ? cd : c[y * 64 + x] ^ inv;
    if (m.frame[line * 64 + x] !== want) { bad++; if (cd >= 0) cbad++; if (!first) first = ` first at ${x},${line}: ${m.frame[line * 64 + x]} want ${want}`; }
  }
  check(bad === 0, `${label} (8192 dots, ${bad} wrong, ${cbad} in the counter)${first}`);
}
// The new bitmap goes on show when COMPUTE starts; let the 1861 draw a frame of it.
function settle() { runUntil(atCompute); for (let i = 0; i < 2; i++) { m.frameReady = false; runUntil(() => m.frameReady); } }

// 1. power on
check(runUntil(atCompute), 'reaches COMPUTE');
const a0 = cells(CUR), live = a0.reduce((s, v) => s + v, 0);
check(gen() === 0 && live > 350 && live < 700, `gen 0000, soup has ${live} live cells of 2048`);
check(m.disp, 'display on (INP 1, N0 -> DISP ON)');

// 2. generations match the reference
let okAll = true; const t0 = m.total, G = 10;
for (let g = 0; g < G; g++) {
  runUntil(atCompute);
  const prev = gen(), cur = cells(CUR);
  if (!runUntil(() => gen() !== prev)) { okAll = false; console.log('no gen'); break; }
  const nxt = cells(NXT), r = ref(cur), bad = r.findIndex((v, i) => v !== nxt[i]);
  if (bad >= 0) { okAll = false; console.log('mismatch gen', gen(), 'cell', bad % 64, bad >> 6, r[bad], nxt[bad]); break; }
}
const secs = (m.total - t0) / G / (L.CLOCK / 8);
check(okAll, `${G} generations match reference Life (${secs.toFixed(2)} s/gen at 1.76 MHz)`);
const q0 = m.q; { const g = gen(); runUntil(() => gen() !== g); } check(m.q !== q0, 'Q toggles every generation');

// 3. the picture
settle(); checkPicture('display matches the field, counter box on top', digitsNow());

// 4. keypad: a key held = EF4 low, its code on INP 4 (as on the ELF II)
function press(k) { m.key = k; m.run(L.FRAME * 8); m.key = -1; m.run(L.FRAME * 12); }   // 200 ms apart, as a hand would
press(2); check(m.ram[V + 5] === 0xFF, 'key 2 inverts');
settle(); checkPicture('inverted picture on screen at once', digitsNow());
press(2); press(0); check(m.ram[V + 4] === 0, 'key 0 hides the counter');
settle(); checkPicture('field shows fully with the counter hidden', null);
const g1 = gen(); runUntil(() => gen() !== g1); check(gen() === (g1 + 1) % 10000, 'counter keeps counting while hidden');
press(1); runUntil(atCompute); check(gen() === 0, 'key 1 makes a new soup, counter back to 0000');
press(0); settle(); check(m.ram[V + 4] === 1, 'key 0 shows the counter again');
checkPicture('counter back over the new soup', digitsNow());
{ const show = m.ram[V + 4], inv = m.ram[V + 5], g = gen();
  press(3); press(15); runUntil(() => gen() !== g);
  check(m.ram[V + 4] === show && m.ram[V + 5] === inv && m.ram[V + 3] === 0, 'keys 3 and F are read and ignored'); }

// 5. counter rolls over 9999 -> 0000
runUntil(atCompute); m.ram.set([9, 9, 9, 9], V + 6); runUntil(() => m.p === 3 && m.r[3] === syms.COPY);
check(gen() === 0, `counter 9999 -> 0000 (got ${gen()})`);

// 6. the 1861 rules: 29 cycles to the first DMA, no 3-cycle instruction in the display
check(m.syncErr === 0, `1861 stays in lock: no sync errors (${m.syncErr})`);
console.log(fails ? `${fails} FAILED` : 'ALL PASS', 'instructions', m.instr);
process.exit(fails ? 1 : 0);
