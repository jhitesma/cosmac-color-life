// LIFE-0 machine: CDP1802 CPU, CDP1861 video display controller ("Pixie", NTSC, 262 lines,
// black and white), hex keypad (74C922 on INP 4, key held on EF4, as on the ELF II), Q LED. After RCA's CDP1861C data sheet.
// Cycle counting is in machine cycles (8 clocks). Every instruction is 2 cycles,
// long branches/skips and NOP are 3; each DMA byte and the interrupt cycle is 1.
// The 1861 is locked to the CPU: 14 machine cycles a line, 8 of them DMA in the 128
// display lines. As on LIFE-1, the emulator counts in syncErr every event that would
// make a real chip lose its place: a DMA burst arriving while the CPU is mid-instruction
// (an interrupt routine of the wrong length) or a 3-cycle instruction in the display.
const LIFE0 = (() => {
  const CLOCK = 1760640;            // Hz: the data sheet's 1.76064 MHz crystal (60 Hz fields)
  const LINE = 14, LINES = 262, FRAME = LINE * LINES;   // 63.6 us lines
  const DS = 80, DL = 128;          // first displayed line, displayed lines (Fig. 4)
  const ISR_CYCLES = 29;            // data sheet: S3 interrupt response to first DMA

  class Machine {
    constructor(rom) {
      this.rom = new Uint8Array(2048); this.rom.set(rom);
      this.ram = new Uint8Array(2048);           // 6264 with CE2 = A11: 2 KB used, 0800-0FFF (repeats)
      this.r = new Uint16Array(16);
      this.frame = new Uint8Array(64 * DL);      // 1 = lit dot, 0 = dark, per display line
      this.key = -1;                             // key held on the pad, -1 none
      this.total = 0; this.instr = 0;
      this.powered = false;
      this.onFrame = null;
    }
    powerOn() {
      for (let i = 0; i < 2048; i++) this.ram[i] = Math.random() * 256 | 0;
      this.reset(); this.powered = true;
    }
    powerOff() { this.powered = false; this.frame.fill(0); }
    reset() {
      this.r.fill(0); this.p = 0; this.x = 0; this.d = 0; this.df = 0; this.t = 0;
      this.ie = 1; this.q = 0; this.idle = false;
      this.disp = false;
      this.fc = 0;                // cycle within field
      this.dmaNext = -1;          // cycle of the next DMA burst (locked to the interrupt)
      this.dmaRow = 0;            // display line of that burst
      this.intDone = false;
      this.syncErr = 0;
      this.frame.fill(0);
    }
    // Memory: A11 low selects the 2716 (0000-07FF), A11 high the RAM (0800-0FFF); both repeat
    // through the 64K, since only A0-A11 are decoded.
    read(a) { return (a & 0x800) ? this.ram[a & 0x7FF] : this.rom[a & 0x7FF]; }
    write(a, v) { if (a & 0x800) this.ram[a & 0x7FF] = v; }
    // 1861 wired as in its data sheet (Fig. 5): N0 to DISP ON, N1 to DISP OFF. Any I/O
    // instruction with N0 set enables the display; one with N1 set disables it.
    io(n) {
      if ((n & 3) === 3) this.syncErr++;                  // both at once: undefined, never used
      else if (n & 1) this.disp = true;
      else if (n & 2) this.disp = false;
    }
    inp(n) {
      this.io(n);
      if (n === 4) return this.key >= 0 ? 0xF0 | this.key : 0xFF;   // keypad: N2 enables the 74C922
      return 0xFF;                                       // nothing else drives the bus on input
    }
    out(n) { this.io(n); }
    ef(n) {
      const line = (this.fc / LINE) | 0;
      if (n === 1) return this.disp && ((line >= DS - 4 && line < DS) || (line >= DS + DL - 4 && line < DS + DL));  // EFX
      if (n === 4) return this.key >= 0;                                         // key held (74C922 DA)
      return false;
    }
    tick(c) {
      this.fc += c; this.total += c;
      if (this.fc >= FRAME) {
        if (!this.shown) this.frame.fill(0);
        this.fc -= FRAME; this.intDone = false; this.shown = false;
        if (this.onFrame) this.onFrame();
        this.frameReady = true;
      }
    }
    // The 1861's interrupt and DMA requests, checked between instructions. In lock, the
    // first burst comes exactly ISR_CYCLES after the S3 cycle, then one every line.
    bus() {
      for (;;) {
        if (this.dmaNext >= 0 && this.total >= this.dmaNext) {
          if (this.total > this.dmaNext) this.syncErr++;          // CPU was mid-instruction
          const y = this.dmaRow;
          for (let b = 0; b < 8; b++) {
            const a = this.r[0], v = this.read(a);
            this.r[0] = (a + 1) & 0xFFFF;
            for (let px = 0; px < 8; px++) this.frame[y * 64 + b * 8 + px] = (v >> (7 - px)) & 1;
            this.tick(1);
          }
          this.shown = true;
          this.dmaRow++;
          this.dmaNext = this.dmaRow < DL ? this.dmaNext + LINE : -1;
          continue;
        }
        const line = (this.fc / LINE) | 0;
        if (this.disp && this.ie && !this.intDone && line >= DS - 2 && line < DS) {
          this.intDone = true;
          this.t = (this.x << 4) | this.p; this.p = 1; this.x = 2; this.ie = 0; this.idle = false;
          this.tick(1);
          this.dmaNext = this.total + ISR_CYCLES; this.dmaRow = 0;
          continue;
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
          else { const v = this.inp(n - 8); this.write(r[this.x], v); this.d = v; }   // 68 (undefined): INP with N = 0, as Emma 02
          break;
        case 0x7: this.op7(n); break;
        case 0x8: this.d = r[n] & 0xFF; break;
        case 0x9: this.d = r[n] >> 8; break;
        case 0xA: r[n] = (r[n] & 0xFF00) | this.d; break;
        case 0xB: r[n] = (r[n] & 0x00FF) | (this.d << 8); break;
        case 0xC: {
          c = 3;
          if (this.dmaNext >= 0 && this.dmaRow > 0) this.syncErr++;   // 3-cycle instruction in the display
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
  return { Machine, CLOCK, FRAME, DL, LINE, DS, LINES };
})();
if (typeof module !== 'undefined') module.exports = LIFE0;
