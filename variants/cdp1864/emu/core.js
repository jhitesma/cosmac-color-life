// LIFE-1 machine: CDP1802 CPU, CDP1864 video, colour expansion board, 74C922 keypad.
// Cycle counting is in machine cycles (8 clocks). Every instruction is 2 cycles,
// long branches/skips and NOP are 3; each DMA byte and the interrupt cycle is 1.
const LIFE1 = (() => {
  const CLOCK = 1760640;            // Hz: 262 lines x 14 cycles x 8 clocks x 60 fields
  const LINE = 14, LINES = 262, FRAME = LINE * LINES;
  const DS = 40, DL = 192;          // first displayed line, displayed lines
  const BKG = [4, 0, 2, 1];         // 1864 background step: blue, black, green, red (bit0 R, bit1 G, bit2 B)

  class Machine {
    constructor(rom) {
      this.rom = new Uint8Array(2048); this.rom.set(rom);
      this.ram = new Uint8Array(4096);
      this.cram = new Uint8Array(1024);          // 4 lanes x 256 nibbles
      this.r = new Uint16Array(16);
      this.frame = new Uint8Array(64 * DL);      // colour index per pixel (0-7), 8 = blank
      this.key = -1;                             // key held on the pad, -1 none
      this.total = 0; this.instr = 0;
      this.powered = false;
      this.onFrame = null;
    }
    powerOn() {
      for (let i = 0; i < 4096; i++) this.ram[i] = Math.random() * 256 | 0;
      for (let i = 0; i < 1024; i++) this.cram[i] = Math.random() * 16 | 0;
      this.reset(); this.powered = true;
    }
    powerOff() { this.powered = false; this.frame.fill(8); }
    reset() {
      this.r.fill(0); this.p = 0; this.x = 0; this.d = 0; this.df = 0; this.t = 0;
      this.ie = 1; this.q = 0; this.idle = false;
      this.disp = false; this.bg = 0;
      this.fc = 0;                // cycle within field
      this.dmaLine = -1;          // last line whose DMA has been done
      this.intDone = false;
      this.frame.fill(8);
    }
    read(a) {
      a &= 0xFFFF;
      if (a < 0x1000) return this.rom[a & 0x7FF];
      if (a < 0x2000) return this.ram[a & 0xFFF];
      return 0xFF;                               // colour RAM is write-only; open bus
    }
    write(a, v) {
      a &= 0xFFFF;
      if (a >= 0x1000 && a < 0x2000) this.ram[a & 0xFFF] = v;
      else if (a >= 0x2000 && a < 0x3000) {
        const lane = (a >> 3) & 3, idx = (a & 7) | (((a >> 6) & 31) << 3);
        this.cram[lane * 256 + idx] = v & 15;
      }
    }
    inp(n) {
      if (n === 1) { this.disp = true; return 0xFF; }
      if (n === 2) return this.key >= 0 ? 0xF0 | this.key : 0xFF;
      return 0xFF;
    }
    out(n, v) {
      if (n === 1) this.disp = false;
      else if (n === 4) this.bg = (this.bg + 1) & 3;
    }
    ef(n) {
      const line = (this.fc / LINE) | 0;
      if (n === 1) return this.disp && ((line >= DS - 4 && line < DS) || (line >= DS + DL - 4 && line < DS + DL));
      if (n === 3) return this.key >= 0;
      return false;
    }
    // advance the clock; handles field wrap
    tick(c) {
      this.fc += c; this.total += c;
      if (this.fc >= FRAME) {
        this.fc -= FRAME; this.dmaLine = -1; this.intDone = false;
        if (this.onFrame) this.onFrame();
        this.frameReady = true;
      }
    }
    // the 1864's DMA and interrupt requests, checked between instructions
    bus() {
      for (;;) {
        const line = (this.fc / LINE) | 0, lc = this.fc - line * LINE;
        if (this.disp && line >= DS && line < DS + DL && line > this.dmaLine && lc >= 2) {
          this.dmaLine = line;
          const y = line - DS, bgc = BKG[this.bg];
          for (let b = 0; b < 8; b++) {
            const a = this.r[0], v = this.read(a);
            this.r[0] = (a + 1) & 0xFFFF;
            const idx = (a & 7) | (((a >> 6) & 31) << 3);
            for (let px = 0; px < 8; px++) {
              const nib = this.cram[(px >> 1) * 256 + idx];
              this.frame[y * 64 + b * 8 + px] = ((v >> (7 - px)) & 1) && (nib & 8) ? nib & 7 : 16 | bgc;
            }
            this.tick(1);
          }
          continue;
        }
        if (!this.disp && line >= DS && line < DS + DL && line > this.dmaLine) {
          this.dmaLine = line; this.frame.fill(8, (line - DS) * 64, (line - DS + 1) * 64);
        }
        if (this.disp && this.ie && !this.intDone && line >= DS - 2 && line < DS) {
          this.intDone = true;
          this.t = (this.x << 4) | this.p; this.p = 1; this.x = 2; this.ie = 0; this.idle = false;
          this.tick(1); continue;
        }
        return;
      }
    }
    run(cycles) {
      const end = this.total + cycles;
      while (this.total < end) { this.bus(); this.step(); }
    }
    step() {
      if (this.idle) { this.tick(1); return; }
      const r = this.r, P = this.p;
      const op = this.read(r[P]); r[P] = (r[P] + 1) & 0xFFFF;
      const n = op & 15; this.instr++;
      let c = 2;
      switch (op >> 4) {
        case 0x0: if (n === 0) this.idle = true; else this.d = this.read(r[n]); break;
        case 0x1: r[n] = (r[n] + 1) & 0xFFFF; break;
        case 0x2: r[n] = (r[n] - 1) & 0xFFFF; break;
        case 0x3: {
          const imm = this.read(r[P]); let t;
          switch (n) {
            case 0: t = true; break; case 1: t = this.q; break; case 2: t = this.d === 0; break; case 3: t = this.df; break;
            case 4: case 5: case 6: case 7: t = this.ef(n - 3); break;
            case 8: t = false; break;
            case 9: t = !this.q; break; case 10: t = this.d !== 0; break; case 11: t = !this.df; break;
            default: t = !this.ef(n - 11);
          }
          if (n === 8) r[P] = (r[P] + 1) & 0xFFFF;            // SKP
          else if (t) r[P] = (r[P] & 0xFF00) | imm; else r[P] = (r[P] + 1) & 0xFFFF;
          break;
        }
        case 0x4: this.d = this.read(r[n]); r[n] = (r[n] + 1) & 0xFFFF; break;
        case 0x5: this.write(r[n], this.d); break;
        case 0x6:
          if (n === 0) r[this.x] = (r[this.x] + 1) & 0xFFFF;
          else if (n < 8) { this.out(n, this.read(r[this.x])); r[this.x] = (r[this.x] + 1) & 0xFFFF; }
          else if (n > 8) { const v = this.inp(n - 8); this.write(r[this.x], v); this.d = v; }
          break;
        case 0x7: this.op7(n); break;
        case 0x8: this.d = r[n] & 0xFF; break;
        case 0x9: this.d = r[n] >> 8; break;
        case 0xA: r[n] = (r[n] & 0xFF00) | this.d; break;
        case 0xB: r[n] = (r[n] & 0x00FF) | (this.d << 8); break;
        case 0xC: {
          c = 3;
          if (n === 4) break;                                   // NOP
          let t;
          switch (n) {
            case 0: t = true; break;  case 1: t = this.q; break;  case 2: t = this.d === 0; break; case 3: t = !!this.df; break;
            case 5: t = !this.q; break; case 6: t = this.d !== 0; break; case 7: t = !this.df; break; case 8: t = true; break;
            case 9: t = !this.q; break; case 10: t = this.d !== 0; break; case 11: t = !this.df; break;
            case 12: t = !!this.ie; break; case 13: t = !!this.q; break; case 14: t = this.d === 0; break; case 15: t = !!this.df; break;
          }
          if (n < 4 || (n >= 9 && n <= 11)) {                   // long branch
            if (t) { const hi = this.read(r[P]), lo = this.read(r[P] + 1); r[P] = (hi << 8) | lo; }
            else r[P] = (r[P] + 2) & 0xFFFF;
          } else if (t) r[P] = (r[P] + 2) & 0xFFFF;              // long skip
          break;
        }
        case 0xD: this.p = n; break;
        case 0xE: this.x = n; break;
        case 0xF: this.opF(n); break;
      }
      this.tick(c);
    }
    op7(n) {
      const r = this.r, X = this.x, P = this.p;
      const m = () => this.read(r[X]);
      switch (n) {
        case 0: case 1: { const v = m(); r[X] = (r[X] + 1) & 0xFFFF; this.x = v >> 4; this.p = v & 15; this.ie = n === 0 ? 1 : 0; break; }
        case 2: this.d = m(); r[X] = (r[X] + 1) & 0xFFFF; break;
        case 3: this.write(r[X], this.d); r[X] = (r[X] - 1) & 0xFFFF; break;
        case 4: { const s = m() + this.d + this.df; this.d = s & 255; this.df = s >> 8; break; }
        case 5: { const s = m() - this.d - (1 - this.df); this.d = s & 255; this.df = s >= 0 ? 1 : 0; break; }
        case 6: { const c = this.d & 1; this.d = (this.d >> 1) | (this.df << 7); this.df = c; break; }
        case 7: { const s = this.d - m() - (1 - this.df); this.d = s & 255; this.df = s >= 0 ? 1 : 0; break; }
        case 8: this.write(r[X], this.t); break;
        case 9: this.t = (X << 4) | P; this.write(r[2], this.t); this.x = P; r[2] = (r[2] - 1) & 0xFFFF; break;
        case 10: this.q = 0; break;
        case 11: this.q = 1; break;
        case 12: { const s = this.read(r[P]) + this.d + this.df; r[P] = (r[P] + 1) & 0xFFFF; this.d = s & 255; this.df = s >> 8; break; }
        case 13: { const s = this.read(r[P]) - this.d - (1 - this.df); r[P] = (r[P] + 1) & 0xFFFF; this.d = s & 255; this.df = s >= 0 ? 1 : 0; break; }
        case 14: { const c = this.d >> 7; this.d = ((this.d << 1) | this.df) & 255; this.df = c; break; }
        case 15: { const s = this.d - this.read(r[P]) - (1 - this.df); r[P] = (r[P] + 1) & 0xFFFF; this.d = s & 255; this.df = s >= 0 ? 1 : 0; break; }
      }
    }
    opF(n) {
      const r = this.r, X = this.x, P = this.p;
      let m;
      if (n >= 8 && n !== 14) { m = this.read(r[P]); r[P] = (r[P] + 1) & 0xFFFF; }
      else if (n !== 6 && n !== 14) m = this.read(r[X]);
      switch (n & 7) {
        case 0: this.d = m; break;
        case 1: this.d |= m; break;
        case 2: this.d &= m; break;
        case 3: this.d ^= m; break;
        case 4: { const s = m + this.d; this.d = s & 255; this.df = s >> 8; break; }
        case 5: { const s = m - this.d; this.d = s & 255; this.df = s >= 0 ? 1 : 0; break; }
        case 6: if (n === 6) { this.df = this.d & 1; this.d >>= 1; } else { this.df = this.d >> 7; this.d = (this.d << 1) & 255; } break;
        case 7: { const s = this.d - m; this.d = s & 255; this.df = s >= 0 ? 1 : 0; break; }
      }
    }
  }
  return { Machine, CLOCK, FRAME, DL, BKG };
})();
if (typeof module !== 'undefined') module.exports = LIFE1;
