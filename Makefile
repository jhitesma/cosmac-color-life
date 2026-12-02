# cosmac-color-life — build, test and site
PY ?= python3
NODE ?= node
B := build/cdp1864
B2 := build/cdp1869-vis
B3 := build/tms9918

.PHONY: all rom schematic test site clean
all: test site

$(B) $(B2) $(B3):
	mkdir -p $@

rom: $(B) $(B2) $(B3)
	$(PY) tools/asm1802.py variants/cdp1864/rom/life.asm $(B)/rom.json
	$(PY) tools/asm1802.py variants/cdp1869-vis/rom/life.asm $(B2)/rom.json
	$(PY) tools/asm1802.py variants/tms9918/rom/life.asm $(B3)/rom.json

schematic: $(B) $(B2) $(B3)
	$(PY) variants/cdp1864/hw/schem.py $(B)/schem.json
	$(PY) variants/cdp1869-vis/hw/schem.py $(B2)/schem.json
	$(PY) variants/tms9918/hw/schem.py $(B3)/schem.json

test: rom schematic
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

# LIFE-3 PCBs (need KiCad + Freerouting): see variants/tms9918/hw/make_pcb.sh.
# `make pcb` is the two-sided board shown on the page; `make pcb-single` the
# single-sided home-etch version with wire jumpers. Freerouting is not
# deterministic: each run is a different, equally valid routing.
.PHONY: pcb pcb-single
pcb: schematic
	variants/tms9918/hw/make_pcb.sh double variants/tms9918/hw/pcb $(B3)/pcb-double
pcb-single: schematic
	variants/tms9918/hw/make_pcb.sh single variants/tms9918/hw/pcb-single $(B3)/pcb-single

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
	@echo "playwright:  $$(playwright --version 2>/dev/null || echo 'not installed')"
