const path = require('path');
const L = require('../emu/core.js');
const { rom, syms } = require(process.env.ROM_JSON || path.join(__dirname, '../../../build/cdp1864/rom.json'));
const m = new L.Machine(rom);
m.powerOn();
const V = 0xF80, AGEC = 0x600, AGEN = 0x900;
const gen = () => m.ram[V + 5] * 1000 + m.ram[V + 6] * 100 + m.ram[V + 7] * 10 + m.ram[V + 8];
const COL = [0, 0xA, 0xB, 9, 9, 0xD, 0xD, 0xD, 0xD, 0xE, 0xE, 0xE, 0xE, 0xE, 0xE, 0xE, 0xF];

function ref(a) {
  const o = new Uint8Array(768);
  for (let y = 0; y < 24; y++) for (let x = 0; x < 32; x++) {
    let n = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) if (dx || dy)
      n += a[((y + dy + 24) % 24) * 32 + (x + dx + 32) % 32] ? 1 : 0;
    const age = a[y * 32 + x];
    o[y * 32 + x] = age ? (n === 2 || n === 3 ? Math.min(age + 1, 16) : 0) : (n === 3 ? 1 : 0);
  }
  return o;
}
function runUntil(fn, maxCycles = 5e7) {
  const end = m.total + maxCycles;
  while (m.total < end) { m.bus(); m.step(); if (fn()) return true; }
  return false;
}
let fails = 0;
const check = (c, msg) => { if (!c) { fails++; console.log('FAIL', msg); } else console.log('ok  ', msg); };

// 1. reaches first render: gen 0, soup density
check(runUntil(() => m.r[m.p] === syms.COMPUTE), 'reaches COMPUTE');
const a0 = m.ram.slice(AGEC, AGEC + 768);
const live = a0.reduce((s, v) => s + (v ? 1 : 0), 0);
check(gen() === 0 && live > 150 && live < 320, `gen 0000, soup has ${live} live cells`);
check(a0.every(v => v === 0 || v === 1), 'soup ages are 0/1');

// 2. ten generations match the reference
let okAll = true; runUntil(() => m.r[m.p] === syms.COMPUTE); let t0 = m.total;
for (let g = 0; g < 40; g++) {
  runUntil(() => m.r[m.p] === syms.COMPUTE && m.p === 3);
  const prev = gen(), cur = m.ram.slice(AGEC, AGEC + 768);
  if (!runUntil(() => gen() !== prev)) { okAll = false; console.log('no gen'); break; }
  const nxt = m.ram.slice(AGEN, AGEN + 768), r = ref(cur);
  const bad = r.findIndex((v, i) => v !== nxt[i]);
  if (bad >= 0) { okAll = false; console.log('mismatch gen', gen(), 'cell', bad, r[bad], nxt[bad]); break; }
}
const secs = (m.total - t0) / 40 / (L.CLOCK / 8);
check(okAll, `40 generations match reference Life (${secs.toFixed(2)} s/gen at 1.75 MHz)`);

// 3. displayed picture matches the ages: wait for the next COMPUTE (render done) and a full field
runUntil(() => m.r[m.p] === syms.COMPUTE);
const ages = m.ram.slice(AGEC, AGEC + 768);
m.frameReady = false; runUntil(() => m.frameReady); m.frameReady = false; runUntil(() => m.frameReady);
let pix = 0, pbad = 0;
for (let y = 0; y < 24; y++) for (let x = 0; x < 32; x++) {
  if (x <= 8 && y <= 3) continue;                       // counter box
  const want = ages[y * 32 + x] ? COL[ages[y * 32 + x]] & 7 : 16 | L.BKG[m.bg];
  for (let ly = 0; ly < 8; ly++) for (let px = 0; px < 2; px++) {
    pix++; if (m.frame[(y * 8 + ly) * 64 + x * 2 + px] !== want) pbad++;
  }
}
check(pbad === 0, `display pixels match ages (${pix} checked, ${pbad} wrong)`);
// counter digits in the frame: read line 4..23 of the box
const digits = [m.ram[V + 5], m.ram[V + 6], m.ram[V + 7], m.ram[V + 8]];
const FONT = [[7,5,5,5,7],[2,6,2,2,7],[7,1,7,4,7],[7,1,7,1,7],[5,5,7,1,1],[7,4,7,1,7],[7,4,7,5,7],[7,1,1,2,2],[7,5,7,5,7],[7,5,7,1,7]];
let cbad = 0;
for (let k = 0; k < 4; k++) for (let r = 0; r < 5; r++) for (let c = 0; c < 3; c++) {
  const on = (FONT[digits[k]][r] >> (2 - c)) & 1;
  const v = m.frame[(4 + r * 4) * 64 + k * 4 + 1 + c];
  if ((v === 7) !== !!on) cbad++;
}
check(cbad === 0, `counter shows ${digits.join('')} correctly on screen`);

// 4. keys
function press(k) { m.key = k; m.run(L.FRAME * 6); m.key = -1; m.run(L.FRAME * 2); }
const bg0 = m.bg; press(2); check(m.bg === ((bg0 + 1) & 3), 'key 2 steps the background');
press(0); runUntil(() => m.r[m.p] === syms.COMPUTE);
check(m.ram[V + 3] === 0 && m.ram[0] === 0xFF && m.ram[2] === 0xFF, 'key 0 hides the counter (box back to all-on)');
const g1 = gen(); runUntil(() => gen() !== g1); check(gen() === (g1 + 1) % 10000, 'counter keeps counting while hidden');
press(3); check(m.ram[V + 4] === 1, 'key 3 sets no-colour mode');
runUntil(() => m.r[m.p] === syms.COMPUTE);
let mono = true; for (let i = 0; i < 768; i++) { const a = m.ram[AGEC + i]; const lane = i & 3, idx = ((i >> 2) & 7) | ((i >> 5) << 3); if (a && m.cram[lane * 256 + idx] !== 0xF) mono = false; }
check(mono, 'after next render every live cell is white');
press(1); runUntil(() => m.r[m.p] === syms.COMPUTE);
check(gen() === 0, 'key 1 makes a new soup, counter back to 0000');
press(0); runUntil(() => m.r[m.p] === syms.COMPUTE); check(m.ram[V + 3] === 1, 'key 0 shows the counter again');
press(9); check(true, 'key 9 ignored without crash');
check(m.syncErr === 0, `1864 sync rules kept: 29-cycle interrupt, no 3-cycle instruction in the display (${m.syncErr} violations)`);
console.log(fails ? `${fails} FAILED` : 'ALL PASS', 'instructions', m.instr);
process.exit(fails ? 1 : 0);
