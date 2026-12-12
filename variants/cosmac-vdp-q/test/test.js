// LIFE-5 tests: the program on the emulated ELF II, drawn by the COSMAC VDP's Q terminal
// (the card's reference model, vendored). Each generation against a reference Life, each
// cell on the card's picture against it (dead cells in the background, live ones in the
// colour-map index their age gives: 1-8 by birth generation through the rotating map,
// 9 aqua from age 9, 10 white from 16), the birth slots wrapping, the keys, and that the
// card decodes every byte at 4800 baud with no framing error. The picture is read from
// VRAM; the card's lines aren't drawn (time). The same checks run in jhitesma/cosmac-vdp
// (model/test/life5.test.js), and LIFE-5 ran on a real ELF II and card on 2026-12-12.
const path = require('path');
const L = require('../emu/core.js');
const { rom, syms: S } = require(process.env.ROM_JSON || path.join(__dirname, '../../../build/cosmac-vdp-q/rom.json'));
const V = S.VARS;

let fails = 0;
const check = (c, msg) => { if (!c) { fails++; console.log('FAIL', msg); } else console.log('ok  ', msg); };
class Stop extends Error {}
const must = (c, msg) => { if (!c) { fails++; console.log('FAIL', msg); throw new Stop(msg); } };

function elf() { const e = new L.Elf(rom); e.draw = false; return e; }
const gen = e => +String.fromCharCode(...e.mem.slice(V + S.V_GEN, V + S.V_GEN + 4));
const cells = e => {
  const hi = e.mem[V + S.V_CUR], a = new Uint8Array(2048);
  for (let y = 0; y < 32; y++) for (let x = 0; x < 64; x++)
    a[y * 64 + x] = (e.mem[(hi << 8) + (y + 1) * 10 + 1 + (x >> 3)] >> (7 - (x & 7))) & 1;
  return a;
};
const life = a => {
  const o = new Uint8Array(2048);
  for (let y = 0; y < 32; y++) for (let x = 0; x < 64; x++) {
    let n = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++)
      if (dx || dy) n += a[((y + dy + 32) % 32) * 64 + (x + dx + 64) % 64];
    o[y * 64 + x] = n === 3 || (n === 2 && a[y * 64 + x]) ? 1 : 0;
  }
  return o;
};
// a cell's index on the card: its centre pixel in the 4 bpp ReGIS picture at VRAM 0x10000
const index = (e, x, y) => {
  const px = x * 10 + 5, py = y * 15 + 7;
  return (e.vdp.vram[0x10000 + py * 320 + (px >> 1)] >> (px & 1 ? 0 : 4)) & 15;
};
const atLoop = e => e.cpu.p === 3 && e.cpu.r[3] === S.LOOP;
function until(e, f, maxUs = 60e6) {
  const end = e.us() + maxUs;
  while (e.us() < end) { e.step(); if (f()) return true; }
  return false;
}
function nextGen(e) {                                 // to the end of a generation's sending
  must(until(e, () => atLoop(e)), 'reaches LOOP');
  e.qterm.poll(e.us() + 10000);                       // the last byte decoded
}
function pictureOk(e, cur, ages) {
  const phase = e.mem[V + S.V_PHASE];
  for (let i = 0; i < 2048; i++) {
    let want = 0;
    if (cur[i]) want = ages[i] <= 8 ? (((phase - (ages[i] - 1)) % 8) + 8) % 8 + 1 : ages[i] < 16 ? 9 : 10;
    const got = index(e, i % 64, i >> 6);
    if (got !== want) return `gen ${gen(e)} cell (${i % 64},${i >> 6}): index ${got}, want ${want} (age ${ages[i]})`;
  }
  return '';
}
function run(e, gens, label) {
  nextGen(e);                                         // the soup, as generation 0
  let cur = cells(e), ages = cur.slice(), bad = pictureOk(e, cur, ages), t = e.time, secs = [];
  for (let g = 1; g <= gens && !bad; g++) {
    nextGen(e);
    const now = cells(e);
    const want = life(cur), i = want.findIndex((c, k) => c !== now[k]);
    if (i >= 0) { bad = `generation ${gen(e)}: cell (${i % 64},${i >> 6}) is not Life's`; break; }
    if (gen(e) !== g) { bad = `counter ${gen(e)}, want ${g}`; break; }
    ages = ages.map((a, k) => (now[k] ? a + 1 : 0));
    cur = now;
    bad = pictureOk(e, cur, ages);
    secs.push(e.time - t); t = e.time;
  }
  check(!bad, `${label}: ${gens} generations match reference Life, every cell in its age colour on the card` +
    (bad ? `: ${bad}` : ` (${secs.slice(-3).map(s => s.toFixed(2)).join(', ')} s/gen)`));
  check(e.qterm.serial.errors === 0 && e.qterm.serial.baud === 4800,
    `${label}: the card decodes Q at ${e.qterm.serial.baud} baud, ${e.qterm.serial.errors} framing errors`);
  return { cur, ages };
}
const row0 = e => String.fromCharCode(...Array.from({ length: 4 }, (_, x) => e.vdp.vram[x * 2]));

try {
  // ---- 1. forty generations, ages through the colour map ----
  let e = elf();
  const { ages } = run(e, 40, 'power-on');
  check(ages.some(a => a >= 9 && a < 16) && ages.some(a => a >= 16), 'some cells aqua (9-15), some white (16+)');
  check(row0(e) === '0040', `counter on the card's text layer: "${row0(e)}"`);
  check(e.display === 0x40, `hex display shows its last two digits: ${e.display.toString(16)}`);

  // ---- 2. birth slots wrap from 254 to 1 ----
  e = elf();
  must(until(e, () => e.cpu.p === 3 && e.cpu.r[3] === S.SENDGEN), 'reaches SENDGEN');
  e.mem[V + S.V_SLOT] = 250;                          // SENDGEN reads it next
  run(e, 20, 'slots 250-254 then 1-');

  // ---- 3. keys: a digit on the switches, then IN ----
  e = elf();
  const regis = e.qterm.regis;
  const press = k => {
    e.switches = k; e.inHeld = true;
    e.run(Math.round(L.CLOCK_HZ / 8 * 0.3));          // held 0.3 s: a poll sees it
    e.inHeld = false;
    e.run(Math.round(L.CLOCK_HZ / 8 * 0.1));
  };
  const white = i => regis.map[i].every(c => c === 100);
  nextGen(e); nextGen(e); nextGen(e);
  press(3); nextGen(e);
  check([1, 2, 3, 4, 5, 6, 7, 8, 9, 10].every(white), 'key 3: colour off, every live index white');
  press(3); nextGen(e);
  check(!white(9), 'key 3 again: colour back (aqua)');
  const bg = regis.map[0].join();
  press(2); nextGen(e);
  check(regis.map[0].join() !== bg && regis.map[0].every(c => c === 0), 'key 2: background blue -> black');
  press(0); nextGen(e);
  check(row0(e) === '    ', 'key 0: counter hidden');
  press(0); nextGen(e);
  check(/^\d{4}$/.test(row0(e)), `key 0 again: counter shown (${row0(e)})`);
  press(9); nextGen(e);
  check(/^\d{4}$/.test(row0(e)) && e.qterm.serial.errors === 0, 'key 9: reserved, ignored');
  must(until(e, () => e.cpu.p === 3 && e.cpu.r[3] === S.ROWLP), 'reaches ROWLP');
  press(1);                                           // asked for while the engine runs
  run(e, 2, 'key 1: new soup');
  check(gen(e) === 2, 'key 1: the counter started again from 0000');
} catch (err) {
  if (!(err instanceof Stop)) throw err;
}
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
process.exit(fails ? 1 : 0);
