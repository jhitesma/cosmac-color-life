// LIFE-2 machine: CDP1802 CPU, RCA CDP1869 + CDP1870 video interface system (VIS, NTSC),
// 74C922 keypad. After the RCA data sheet (CMOS Microprocessors, Memories and Peripherals,
// 1982, "CDP1869, CDP1870, CDP1876 Video Interface System").
// The VIS refreshes the screen by itself from page memory (character codes, F800-FFFF on the
// CPU bus) through character memory (6 x 8 dot glyphs plus two colour bits, F400-F7FF), so
// there is no DMA. Both memories reach the CPU only outside the display: during the 192
// display lines the 1869 gives no PMSEL/CMSEL/PMWR/CMWR, so a write is lost and a read
// floats. The emulator counts each such access in visErr; the tests require 0.
// The 1869 command registers (OUT 4-7) take their data from the address bus, i.e. the value
// of R(X) itself; OUT 3 sends M(R(X)) on the data bus to the 1870.
// The CPU runs on the 1870's CPUCLK (dot clock / 2 = 2.835 MHz): a 63.5 us line is 22.5
// machine cycles and a 262-line frame 5895. Cycle counting is in machine cycles (8 clocks):
// every instruction is 2, long branches/skips and NOP 3.
const LIFE2 = (() => {
  const CLOCK = 2835000;                 // Hz: 5.67 MHz dot crystal / 2 (1870 CPUCLK)
  const LINE2 = 45;                      // a line is 45 half machine cycles (360 dots / 16)
  const LINES = 262, FRAME = LINES * LINE2 / 2;   // 5895 machine cycles, 60.115 Hz
  const DISP0 = 36, DISP1 = 228;         // display lines 36-227 (Fig. 4C); /PREDISPLAY low from 35 to the
                                         // end of the display, as RCA's ICAN-6953 code relies on
  const W = 240, H = 192;                // 40 x 24 characters of 6 x 8 dots
  // Table 5 colours, index = R*4 + B*2 + G. Fully saturated in the chip; softened a little
  // here the way a composite NTSC set shows them.
  const PAL = [[0,0,0],[40,205,70],[52,74,232],[64,214,226],[226,60,52],[238,222,76],[212,72,210],[244,244,244]];
  const CNAME = ['black','green','blue','cyan','red','yellow','magenta','white'];

  class Machine {
    constructor(rom) {
      this.rom = new Uint8Array(2048); this.rom.set(rom);
      this.ram = new Uint8Array(16384);          // 8000-BFFF, 62256 static RAM (A14 low)
      this.pmem = new Uint8Array(2048);          // page memory: 6116, F800-FFFF
      this.cmem = new Uint8Array(1024);          // character memory: 6116 (1 KB used), F400-F7FF
      this.r = new Uint16Array(16);
      this.frame = new Uint8Array(W * H);        // colour index per dot
      this.key = -1;
      this.total = 0; this.instr = 0;
      this.powered = false;
      this.onFrame = null;
      this.cmd = 0; this.cmdNext = 0; this.dispOff = false; this.tone = 0x0080; this.fmt = 0x80C8;
      this.pma = 0; this.hma = 0; this.homeShown = 0;
    }
    powerOn() {
      for (const a of [this.ram, this.pmem, this.cmem]) for (let i = 0; i < a.length; i++) a[i] = Math.random() * 256 | 0;
      this.reset(); this.powered = true;
      // The VIS has no reset input: its registers power up holding anything.
      this.cmd = Math.random() * 256 | 0; this.cmdNext = this.cmd; this.dispOff = (this.cmd & 0x10) !== 0;
      this.tone = Math.random() * 65536 | 0; this.fmt = Math.random() * 65536 | 0;
      this.pma = Math.random() * 2048 | 0; this.hma = (Math.random() * 512 | 0) << 2; this.homeShown = this.hma;
      this.frame.fill(0);
    }
    powerOff() { this.powered = false; this.frame.fill(0); }
    reset() {                                    // the 1802's reset; the VIS keeps its state
      this.r.fill(0); this.p = 0; this.x = 0; this.d = 0; this.df = 0; this.t = 0;
      this.ie = 1; this.q = 0; this.idle = false;
      this.fc = 0; this.at = 0; this.visErr = 0; this.visFirst = null;
    }
    line(c) { return Math.floor(c * 2 / LINE2) % LINES; }
    displaying(c) { const l = this.line(c); return !this.dispOff && l >= DISP0 && l < DISP1; }
    vis(a, w) {                                  // an access to page or character memory
      if (this.displaying(this.at)) {
        this.visErr++;
        if (!this.visFirst) this.visFirst = { pc: this.r[this.p], addr: a, write: w, line: this.line(this.at) };
        return false;
      }
      return true;
    }
    pmAddr(a) { return a & ((this.fmt & 0x40) ? 0x7FF : 0x3FF); }       // PMA10 only in double-page mode
    cmAddr(a) {                                  // character = page-memory data, line = MA0-2
      const pa = (this.fmt & 1) ? this.pma : a;  // CMEM ACCESS MODE: the OUT 6 address picks the character
      return ((this.pmem[this.pmAddr(pa)] & 0x7F) << 3) | (a & 7);
    }
    read(a) {
      a &= 0xFFFF;
      if (a < 0x8000) return this.rom[a & 0x7FF];                         // ROM mirrors in 0000-7FFF
      if (a < 0xC000) return this.ram[a & 0x3FFF];
      if (a >= 0xF800) return this.vis(a, false) ? this.pmem[this.pmAddr(a)] : 0xFF;
      if (a >= 0xF400) return this.vis(a, false) ? this.cmem[this.cmAddr(a)] : 0xFF;
      return 0xFF;                                                         // C000-F3FF: nothing
    }
    write(a, v) {
      a &= 0xFFFF;
      if (a >= 0x8000 && a < 0xC000) this.ram[a & 0x3FFF] = v;
      else if (a >= 0xF800) { if (this.vis(a, true)) this.pmem[this.pmAddr(a)] = v; }
      else if (a >= 0xF400) { if (this.vis(a, true)) this.cmem[this.cmAddr(a)] = v; }
    }
    inp(n) {
      if (n === 1) return this.key >= 0 ? 0xF0 | this.key : 0xFF;          // 69: keypad
      return 0xFF;
    }
    // OUT 3: data bus -> 1870 command register (DISP OFF takes effect at the end of the frame).
    // OUT 4-7: the 16-bit address on the bus -> 1869 tone, format/noise, PMA and home registers.
    out(n, v, a) {
      if (n === 3) { this.cmdNext = v; this.cmd = (this.cmd & 0x10) | (v & ~0x10); }
      else if (n === 4) this.tone = a;
      else if (n === 5) this.fmt = a;
      else if (n === 6) this.pma = a & 0x7FF;
      else if (n === 7) this.hma = a & 0x7FC;
    }
    ef(n) {
      if (n === 1) { const l = this.line(this.at); return !this.dispOff && l >= DISP0 - 1 && l < DISP1; }  // /PREDISPLAY
      if (n === 3) return this.key >= 0;                                   // EF3: key held
      return false;
    }
    tick(c) {
      const before = this.line(this.fc);
      this.total += c; this.fc += c;
      if (this.fc >= FRAME) {                    // end of frame: DISP OFF changes now
        this.fc -= FRAME;
        this.cmd = this.cmdNext; this.dispOff = (this.cmd & 0x10) !== 0;
      }
      const now = this.line(this.fc);
      if (now !== before) {
        if (now === DISP0) this.homeShown = this.hma;                      // home address reloads for the frame
        if (now === DISP1) {
          this.render(); this.frameReady = true;
          if (this.onFrame) this.onFrame();
        }
      }
    }
    // Draw one frame as the 1870 would. Formats: 40 or 20 characters a row (FRES HORZ),
    // 24 or 12 rows (FRES VERT); 6 x 8 matrix. Dots: CDB5 is the leftmost of the six.
    render() {
      const f = this.frame, cmd = this.cmd, bkg = ((cmd & 4) ? 4 : 0) | ((cmd & 2) ? 2 : 0) | (cmd & 1);
      if (this.dispOff) { f.fill(bkg); return; }
      const cols = (cmd & 0x80) ? 40 : 20, rows = (this.fmt & 0x80) ? 24 : 12;
      const sx = 40 / cols, sy = 24 / rows, colb = (cmd >> 5) & 3, cfc = cmd & 8;
      const size = (this.fmt & 0x40) ? 1920 : 960;
      for (let y = 0; y < H; y++) {
        const row = Math.floor(y / (8 * sy)), ln = Math.floor(y / sy) & 7;
        for (let col = 0; col < cols; col++) {
          const pb = this.pmem[(this.homeShown + row * cols + col) % size];
          const cb = this.cmem[((pb & 0x7F) << 3) | ln], pcb = pb >> 7, c0 = (cb >> 6) & 1, c1 = cb >> 7;
          let R, B, G;                                                     // Table 3
          if (colb === 0) { R = c0; B = c1; G = pcb; }
          else if (colb === 1) { R = c0; B = pcb; G = c1; }
          else { R = pcb; B = c0; G = c1; }
          const dot = cfc ? bkg : (R << 2) | (B << 1) | G;                 // CFC: tone-on-tone, shown as background hue
          for (let i = 0; i < 6 * sx; i++) {
            const on = (cb >> (5 - Math.floor(i / sx))) & 1;
            f[y * W + col * 6 * sx + i] = on ? dot : bkg;
          }
        }
      }
    }
    run(cycles) {
      const end = this.total + cycles;
      while (this.total < end) this.step();
    }
    step() {
      this.at = this.fc + 1;                     // memory and EF are sampled in the second machine cycle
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
          else if (n < 8) { this.out(n, this.read(r[this.x]), r[this.x]); r[this.x] = (r[this.x] + 1) & 0xFFFF; }
          else { const v = this.inp(n - 8); this.write(r[this.x], v); this.d = v; }   // 68 (undefined): INP with N = 0, as Emma 02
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
        case 6: { const cc = this.d & 1; this.d = (this.d >> 1) | (this.df << 7); this.df = cc; break; }
        case 7: { const s = this.d - m() - (1 - this.df); this.d = s & 255; this.df = s >= 0 ? 1 : 0; break; }
        case 8: this.write(r[X], this.t); break;
        case 9: this.t = (X << 4) | P; this.write(r[2], this.t); this.x = P; r[2] = (r[2] - 1) & 0xFFFF; break;
        case 10: this.q = 0; break;
        case 11: this.q = 1; break;
        case 12: { const s = this.read(r[P]) + this.d + this.df; r[P] = (r[P] + 1) & 0xFFFF; this.d = s & 255; this.df = s >> 8; break; }
        case 13: { const s = this.read(r[P]) - this.d - (1 - this.df); r[P] = (r[P] + 1) & 0xFFFF; this.d = s & 255; this.df = s >= 0 ? 1 : 0; break; }
        case 14: { const cc = this.d >> 7; this.d = ((this.d << 1) | this.df) & 255; this.df = cc; break; }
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
  return { Machine, CLOCK, FRAME, LINES, LINE2, DISP0, DISP1, W, H, PAL, CNAME };
})();
if (typeof module !== 'undefined') module.exports = LIFE2;
