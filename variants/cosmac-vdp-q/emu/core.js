// LIFE-5 machine: a stock 32K AVI ELF II at 1.79 MHz (toggle switches on INP 4, IN on EF4,
// the hex display on OUT 4, a Q LED) running LIFE-5 from RAM, and a COSMAC VDP card that
// listens to the 1802's Q line only: the card's Q terminal (its SPEC §3.5), which decodes
// serial at 4800 baud and draws the ReGIS it receives. No card on the bus, no ROM.
// The 1802, the card and its Q terminal are the COSMAC VDP reference model, vendored
// unmodified (variants/cosmac-vdp/emu/vdp/, bundled by tools/bundle_vdp.py). Its test-bench
// Machine is the ELF here, as in the card's own LIFE-5 test: each machine cycle is 8 clocks,
// converted exactly to the card's pixel clock, and every change of Q goes to the card's
// decoder with its time, so the serial timing is the 1802's own.
const LIFE5 = (() => {
  const VM = typeof VDPMODEL !== 'undefined' ? VDPMODEL : require('../../../build/cosmac-vdp/vdpmodel.js');
  const CLOCK_HZ = 3579545 / 2;          // the ELF II's 3.579545 MHz crystal, divided by 2

  class Elf {
    constructor(program) {
      this.program = Uint8Array.from(program.slice(0, 32768));
      this.switches = 0;                  // the eight toggle switches, read by INP 4
      this.inHeld = false;                // the IN button, on EF4
      this.display = 0;                   // the two hex digits, written by OUT 4
      this.draw = true;                   // render the card's picture (tests switch it off)
      this.powerOn();
    }
    // The program as cosmac-loader leaves it in RAM, then RESET and RUN. The card is
    // powered on with the ELF here; LIFE-5 resets it (ESC c) as it starts anyway.
    powerOn() {
      const host = {
        inp: n => (n === 4 ? this.switches : undefined),
        ef: n => n === 4 && this.inHeld,
        out: (n, v) => { if (n === 4) this.display = v; },
      };
      // flagEF 0 and intWired false: the card's /FLAG and /INT reach nothing (no card on the bus)
      this.m = new VM.Machine({ clockHz: CLOCK_HZ, qterm: true, host, flagEF: 0, intWired: false });
      this.m.load(this.program, 0);         // the ROM image: the program, FF in the gaps
      const vdp = this.m.vdp, render = vdp.renderLine.bind(vdp);
      vdp.renderLine = sy => { if (this.draw) render(sy); };
    }
    get mem() { return this.m.mem; }
    get cpu() { return this.m.cpu; }
    get vdp() { return this.m.vdp; }
    get qterm() { return this.m.qterm; }
    get cycles() { return this.m.cpu.cycles; }
    get time() { return this.m.cpu.cycles * 8 / CLOCK_HZ; }
    us() { return this.m.us(); }
    step() { return this.m.step(); }
    run(cycles) { this.m.run(cycles); }       // and the card decodes what Q sent meanwhile
  }

  return { Elf, VM, CLOCK_HZ };
})();
if (typeof module !== 'undefined') module.exports = LIFE5;
