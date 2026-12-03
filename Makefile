# cosmac-color-life — build, test and site
PY ?= python3
NODE ?= node
B0 := build/cdp1861
B := build/cdp1864
B2 := build/cdp1869-vis
B3 := build/tms9918

.PHONY: all rom schematic test site clean
all: test site

$(B0) $(B) $(B2) $(B3):
	mkdir -p $@

rom: $(B0) $(B) $(B2) $(B3)
	$(PY) tools/asm1802.py variants/cdp1861/rom/life.asm $(B0)/rom.json
	$(PY) tools/asm1802.py variants/cdp1864/rom/life.asm $(B)/rom.json
	$(PY) tools/asm1802.py variants/cdp1869-vis/rom/life.asm $(B2)/rom.json
	$(PY) tools/asm1802.py variants/tms9918/rom/life.asm $(B3)/rom.json

schematic: $(B0) $(B) $(B2) $(B3)
	$(PY) variants/cdp1861/hw/schem.py $(B0)/schem.json
	LIFE_NETLIST=modern $(PY) variants/cdp1861/hw/schem.py $(B0)/schem-modern.json
	$(PY) variants/cdp1864/hw/schem.py $(B)/schem.json
	$(PY) variants/cdp1869-vis/hw/schem.py $(B2)/schem.json
	$(PY) variants/tms9918/hw/schem.py $(B3)/schem.json

test: rom schematic vdp-test
	$(NODE) variants/cdp1861/test/test.js
	$(NODE) variants/cdp1864/test/test.js
	$(NODE) variants/cdp1869-vis/test/test.js
	$(NODE) variants/tms9918/test/test.js

site: rom schematic
	$(PY) scripts/build_site.py

clean:
	rm -rf build dist

.PHONY: serve
serve: site
	$(PY) -m http.server -d dist 8000

# PCBs (need KiCad + Freerouting): tools/make_pcb.sh, placement in each unit's hw/board.py.
# `make pcb` makes the two-sided boards shown on the pages (all four units);
# `make pcb-single` the single-sided LIFE-3 home-etch board with wire jumpers.
# Freerouting is not deterministic: each run is a different, equally valid routing.
.PHONY: pcb pcb0 pcb1 pcb2 pcb3 pcb-single
pcb: pcb0 pcb1 pcb2 pcb3
pcb0: schematic
	PCB_BOARD=period tools/make_pcb.sh variants/cdp1861/hw double variants/cdp1861/hw/pcb $(B0)/pcb-period
	PCB_BOARD=modern tools/make_pcb.sh variants/cdp1861/hw double variants/cdp1861/hw/pcb $(B0)/pcb-modern
pcb1: schematic
	PCB_BOARD=main tools/make_pcb.sh variants/cdp1864/hw double variants/cdp1864/hw/pcb $(B)/pcb-main
	PCB_BOARD=colour tools/make_pcb.sh variants/cdp1864/hw double variants/cdp1864/hw/pcb $(B)/pcb-colour
pcb2: schematic
	tools/make_pcb.sh variants/cdp1869-vis/hw double variants/cdp1869-vis/hw/pcb $(B2)/pcb-double
pcb3: schematic
	tools/make_pcb.sh variants/tms9918/hw double variants/tms9918/hw/pcb $(B3)/pcb-double
pcb-single: schematic
	tools/make_pcb.sh variants/tms9918/hw single variants/tms9918/hw/pcb-single $(B3)/pcb-single

# COSMAC VDP card (cards/cosmac-vdp). vdp-test needs only a host C compiler
# and runs in `make test`; vdp-fw needs the ARM toolchain and PICO_SDK_PATH
# (both in the dev container) and writes build/vdp/fw/cosmac_vdp.uf2.
VDP := cards/cosmac-vdp
CC ?= cc
.PHONY: vdp-test vdp-fw
vdp-test:
	mkdir -p build/vdp
	$(CC) -std=c11 -Wall -Wextra -Werror -O2 -o build/vdp/pattern_test \
	  $(VDP)/firmware/test/pattern_test.c $(VDP)/firmware/src/pattern.c
	build/vdp/pattern_test build/vdp/testpattern.ppm
	$(PY) $(VDP)/bringup/wiring.py build/vdp/wiring.svg
vdp-fw:
	cmake -S $(VDP)/firmware -B build/vdp/fw -G Ninja
	ninja -C build/vdp/fw
	@ls -l build/vdp/fw/cosmac_vdp.uf2

# Screenshots of the built site into build/shots/ (needs Playwright; see post-create)
.PHONY: shots
shots: site
	$(NODE) scripts/screenshot.js build/shots

# Report the toolchain versions (ROM/emulator and PCB tools)
.PHONY: tools
tools:
	@echo "python3:     $$($(PY) --version 2>&1)"
	@echo "node:        $$($(NODE) --version 2>&1)"
	@echo "kicad-cli:   $$(kicad-cli version 2>/dev/null || echo 'not installed')"
	@echo "pcbnew:      $$($(PY) -c 'import pcbnew; print(pcbnew.Version())' 2>/dev/null || echo 'not importable')"
	@echo "java:        $$(java -version 2>&1 | grep -i version | head -n1 || echo not installed)"
	@echo "freerouting: $$(test -f $$HOME/.local/share/freerouting/freerouting.jar && echo installed || echo 'not installed')"
	@echo "claude:      $$(claude --version 2>/dev/null || echo 'not installed')"
	@echo "arm-gcc:     $$(arm-none-eabi-gcc --version 2>/dev/null | head -n1 || echo 'not installed')"
	@echo "pico-sdk:    $${PICO_SDK_PATH:-not set}"
	@echo "playwright:  $$(playwright --version 2>/dev/null || echo 'not installed')"
