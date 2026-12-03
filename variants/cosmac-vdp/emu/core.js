// LIFE-4 machine: CDP1802ACE, 32 KB ROM, 32 KB RAM, 74C922 keypad, and the COSMAC VDP card
// (640 x 480 DVI) on ports 2/3, its /FLAG on EF1. The CPU and the card are the COSMAC VDP
// reference model, vendored unmodified from jhitesma/cosmac-vdp (emu/vdp/, bundled by
// tools/bundle_vdp.py): this file only wires them into a machine, as the host board does.
//
// The 1802's clock comes from the card's CLKOUT pin. SPEC v0.2 has CLKOUT (J1 pin 20) but no
// register to set it; LIFE-4 assumes the register proposed in plans/outstanding-questions.md
// (Q-23): 0x0F CLKOUT, frequency in 100 kHz units, running at 3.2 MHz from power-on. The
// CardVDP subclass below adds just that register. The 1802 is static, so a clock change
// only has to avoid runt pulses; here it takes effect at the next instruction.
//
// Time: every machine cycle is 8 clocks at the current clock, converted exactly to the
// card's 25.175 MHz pixel clocks (integer arithmetic), so video and CPU never drift.
const LIFE4 = (() => {
  const VM = typeof VDPMODEL !== 'undefined' ? VDPMODEL : require('../../../build/cosmac-vdp/vdpmodel.js');
  const DOT_HZ = 25175000;
  const REG_CLKOUT = 0x0F;               // proposed (Q-23)
  const CLK_POWERON = 32;                // 3.2 MHz: safe for any CDP1802A at 5 V
  const W = VM.W, H = VM.H;

  class CardVDP extends VM.VDP {
    constructor(o) { super(o); this.clkout = CLK_POWERON; this.onClock = null; this.draw = true; }
    writeReg(a, v) {
      if (a === REG_CLKOUT) { this.clkout = v; if (this.onClock) this.onClock(v); return; }
      super.writeReg(a, v);
    }
    readReg(a) { return a === REG_CLKOUT ? this.clkout : super.readReg(a); }
    // Drawing the 640 x 480 frame is most of the emulator's work; tests switch it off
    // between the frames they look at. It changes nothing else the card does.
    renderLine(sy) { if (this.draw) super.renderLine(sy); }
  }

  class Machine {
    constructor(rom) {
      this.rom = new Uint8Array(32768); this.rom.set(rom);
      this.ram = new Uint8Array(32768);          // 8000-FFFF
      this.vdp = new CardVDP();
      this.key = -1;                             // keypad: held key 0-15, or -1
      this.total = 0;                            // machine cycles since power-on
      this.time = 0;                             // seconds since power-on
      this.acc = 0;
      this.io = null;                            // optional (kind, port, value) trace hook
      this.vdp.onClock = v => this.setClock(v);
      const ram = this.ram, rom_ = this.rom, vdp = this.vdp;
      this.cpu = new VM.CPU1802({
        read: a => (a & 0x8000 ? ram[a & 0x7FFF] : rom_[a]),
        write: (a, v) => { if (a & 0x8000) ram[a & 0x7FFF] = v; },
        out: (n, v) => { vdp.out(n, v); if (this.io) this.io('out', n, v); },
        inp: n => {
          let v = vdp.inp(n);
          if (n === 1) v = this.key >= 0 ? 0xF0 | this.key : 0xFF;    // 74C922 on INP 1
          if (v === undefined) v = 0xFF;
          if (this.io) this.io('inp', n, v);
          return v;
        },
        ef: n => (n === 1 ? vdp.flag() : n === 3 ? this.key >= 0 : false),
      });
      this.setClock(CLK_POWERON);
    }
    setClock(units) {
      // CLKOUT 0 would stop the 1802 (it is static and simply waits); the emulator keeps
      // the last clock instead so the page cannot hang.
      if (units > 0) { this.clockHz = units * 100000; this.acc = 0; }
    }
    powerOn() {
      for (let i = 0; i < 32768; i++) this.ram[i] = Math.random() * 256 | 0;
      this.vdp.powerOn();
      this.vdp.clkout = CLK_POWERON; this.setClock(CLK_POWERON);
      this.cpu.reset(); this.cpu.r[0] = 0;
      this.total = 0; this.time = 0;
    }
    get p() { return this.cpu.p; }
    get r() { return this.cpu.r; }
    step() {
      const c = this.cpu.step();
      this.total += c;
      this.time += c * 8 / this.clockHz;
      this.acc += c * 8 * DOT_HZ;
      const dots = Math.floor(this.acc / this.clockHz);
      this.acc -= dots * this.clockHz;
      this.vdp.advance(dots);
      return c;
    }
    run(cycles) { const end = this.total + cycles; while (this.total < end) this.step(); }
  }

  return { Machine, CardVDP, VM, W, H, DOT_HZ, REG_CLKOUT, CLK_POWERON,
           CLOCKS: [18, 32, 50, 80, 100, 120] };
})();
if (typeof module !== 'undefined') module.exports = LIFE4;
