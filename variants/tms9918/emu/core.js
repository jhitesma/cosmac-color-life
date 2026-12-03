// LIFE-3 machine: CDP1802 CPU, TMS9918A video display processor (NTSC), 74C922 keypad.
// The VDP is autonomous: it refreshes 256 x 192 from its own 16 KB VRAM, so there is no DMA
// and none of the 1864's sync rules. The 1802 talks to it over two I/O ports and polls the
// VDP's vertical-blank interrupt on EF1, after dmadole's 1802-Mini-9918-Video card.
// Multicolour mode gives a 64 x 48 field of 4 x 4 blocks; the generation counter is drawn
// with hardware sprites so no live cell is ever covered.
// Cycle counting is in machine cycles (8 clocks): every instruction is 2 cycles, long
// branches/skips and NOP are 3. Video runs on its own clock, one frame every FRAME cycles.
const LIFE3 = (() => {
  const CLOCK = 1789773;                 // Hz: 10.738635 MHz VDP crystal / 6 (CPUCLK / 2)
  const FRAME = Math.round(CLOCK / 8 / 60);   // machine cycles per 60 Hz NTSC frame
  const W = 256, H = 192;                // active display
  // TMS9918A fixed palette, RGB (0 and 1 both render black; 0 is "transparent")
  const PAL = [[0,0,0],[0,0,0],[33,200,66],[94,220,120],[84,85,237],[125,118,252],[212,82,77],[66,235,245],
               [252,85,84],[255,121,120],[212,193,84],[230,206,128],[33,176,59],[201,91,186],[204,204,204],[255,255,255]];
  const BACK = [4, 1, 12, 6];            // background step: blue, black, green, red (palette nibbles)
  const BGN = {4:'blue', 1:'black', 12:'green', 6:'red'};

  class Machine {
    constructor(rom) {
      this.rom = new Uint8Array(2048); this.rom.set(rom);
      this.ram = new Uint8Array(32768);          // 8000-FFFF, 62256 static RAM
      this.vram = new Uint8Array(16384);         // VDP's own DRAM, not on the CPU bus
      this.r = new Uint16Array(16);
      this.regs = new Uint8Array(8);             // VDP write-only registers R0-R7
      this.frame = new Uint8Array(W * H);        // palette index per pixel
      this.key = -1;
      this.total = 0; this.instr = 0;
      this.powered = false;
      this.onFrame = null;
    }
    powerOn() {
      for (let i = 0; i < 32768; i++) this.ram[i] = Math.random() * 256 | 0;
      for (let i = 0; i < 16384; i++) this.vram[i] = Math.random() * 256 | 0;
      this.reset(); this.powered = true;
    }
    powerOff() { this.powered = false; this.frame.fill(1); }
    reset() {
      this.r.fill(0); this.p = 0; this.x = 0; this.d = 0; this.df = 0; this.t = 0;
      this.ie = 1; this.q = 0; this.idle = false;
      this.regs.fill(0);
      this.vaddr = 0; this.vlatch = 0; this.vfirst = true;   // VDP address auto-increment + byte-pair latch
      this.status = 0; this.vblank = false;
      this.fc = 0; this.vdpErr = 0;
      this.frame.fill(1);
    }
    read(a) {
      a &= 0xFFFF;
      return a < 0x8000 ? this.rom[a & 0x7FF] : this.ram[a & 0x7FFF];   // ROM mirrors in 0000-7FFF
    }
    write(a, v) {
      a &= 0xFFFF;
      if (a >= 0x8000) this.ram[a & 0x7FFF] = v;
    }
    // I/O: INP 1 keypad, ports 2/3 are the VDP (MODE = N0). Writing the register port is a
    // two-byte sequence; the second byte's top bits say register-write (80|n) or address-setup.
    inp(n) {
      if (n === 1) return this.key >= 0 ? 0xF0 | this.key : 0xFF;           // 69: keypad
      if (n === 2) { const v = this.vram[this.vaddr]; this.vaddr = (this.vaddr + 1) & 0x3FFF; this.vfirst = true; return v; }
      if (n === 3) { const v = this.status; this.status &= 0x3F; this.vblank = false; this.vfirst = true; return v; }  // status read clears INT
      return 0xFF;
    }
    out(n, v) {
      if (n === 2) { this.vram[this.vaddr] = v; this.vaddr = (this.vaddr + 1) & 0x3FFF; this.vfirst = true; }   // 62: VRAM data
      else if (n === 3) {                                                   // 63: register / address port
        if (this.vfirst) { this.vlatch = v; this.vfirst = false; }
        else {
          this.vfirst = true;
          if (v & 0x80) { if (v & 0x78) this.vdpErr++; else this.regs[v & 7] = this.vlatch; }   // register write (reg 0-7 only)
          else this.vaddr = ((v & 0x3F) << 8) | this.vlatch;               // VRAM address setup (bit6 = write)
        }
      }
    }
    ef(n) {
      if (n === 1) return this.vblank && (this.regs[1] & 0x20) !== 0;       // EF1: VDP /INT, when vblank flag set and IE on
      if (n === 3) return this.key >= 0;                                    // EF3: key held
      return false;
    }
    tick(c) {
      this.total += c; this.fc += c;
      if (this.fc >= FRAME) {
        this.fc -= FRAME; this.status |= 0x80; this.vblank = true;         // start of vertical blank
        this.render(); this.frameReady = true;
        if (this.onFrame) this.onFrame();
      }
    }
    // Draw one video frame from VRAM exactly as the VDP would: multicolour field, then sprites.
    render() {
      const bd = this.regs[7] & 0x0F, f = this.frame, vr = this.vram;
      if ((this.regs[1] & 0x40) === 0) { f.fill(bd); return; }             // BLANK bit clear: whole screen = backdrop
      const nameBase = (this.regs[2] & 0x0F) * 0x400, patBase = (this.regs[4] & 0x07) * 0x800;
      for (let sy = 0; sy < H; sy++) {
        const r = sy >> 3, rowbyte = (r & 3) * 2 + ((sy >> 2) & 1), row = sy * W;
        for (let sx = 0; sx < W; sx++) {
          const c = sx >> 3;
          const name = vr[(nameBase + r * 32 + c) & 0x3FFF];
          const b = vr[(patBase + name * 8 + rowbyte) & 0x3FFF];
          const nib = (sx & 4) ? (b & 0x0F) : (b >> 4);                    // left 4x4 = high nibble, right = low
          f[row + sx] = nib ? nib : bd;
        }
      }
      this.sprites();
    }
    // Single-colour sprites, 8x8 or 16x16 (R1 bit 1), optionally magnified x2 (R1 bit 0).
    // Y = 0xD0 ends the list; the VDP shows at most four sprites on a line and lower-numbered
    // sprites win. Colour 0 is transparent; the top bit of the colour byte is early-clock.
    sprites() {
      const satb = (this.regs[5] & 0x7F) * 0x80, spgt = (this.regs[6] & 0x07) * 0x800;
      const big = (this.regs[1] & 2) !== 0, mag = (this.regs[1] & 1) ? 2 : 1;
      const size = big ? 16 : 8, f = this.frame, vr = this.vram, perLine = new Uint8Array(H);
      const drawn = new Uint8Array(W * H);                 // a pixel already set by a higher-priority sprite
      for (let s = 0; s < 32; s++) {
        const o = (satb + s * 4) & 0x3FFF, Y = vr[o];
        if (Y === 0xD0) break;
        let y = (Y + 1) & 0xFF; if (y >= 0xE0) y -= 256;
        let x = vr[(o + 1) & 0x3FFF]; const pat = vr[(o + 2) & 0x3FFF] & (big ? 0xFC : 0xFF), cb = vr[(o + 3) & 0x3FFF];
        const col = cb & 0x0F; if (cb & 0x80) x -= 32;
        const pbase = spgt + pat * 8;
        for (let dy = 0; dy < size * mag; dy++) {
          const py = y + dy; if (py < 0 || py >= H) continue;
          if (perLine[py] >= 4) continue;                                  // fifth sprite on the line is dropped
          perLine[py]++;
          if (col === 0) continue;
          const row = (dy / mag) | 0;
          const bits = (vr[(pbase + row) & 0x3FFF] << 8) | (big ? vr[(pbase + 16 + row) & 0x3FFF] : 0);
          for (let dx = 0; dx < size * mag; dx++) {
            if (!((bits >> (15 - ((dx / mag) | 0))) & 1)) continue;
            const px = x + dx; if (px < 0 || px >= W) continue;
            const i = py * W + px; if (drawn[i]) continue;
            f[i] = col; drawn[i] = 1;
          }
        }
      }
    }
    run(cycles) {
      const end = this.total + cycles;
      while (this.total < end) this.step();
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
  return { Machine, CLOCK, FRAME, W, H, PAL, BACK, BGN };
})();
if (typeof module !== 'undefined') module.exports = LIFE3;
