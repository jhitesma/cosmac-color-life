# cosmac-color-life — build, test and site
PY ?= python3
NODE ?= node
B := build/cdp1864
B3 := build/tms9918

.PHONY: all rom schematic test site clean
all: test site

$(B) $(B3):
	mkdir -p $@

rom: $(B) $(B3)
	$(PY) tools/asm1802.py variants/cdp1864/rom/life.asm $(B)/rom.json
	$(PY) tools/asm1802.py variants/tms9918/rom/life.asm $(B3)/rom.json

schematic: $(B) $(B3)
	$(PY) variants/cdp1864/hw/schem.py $(B)/schem.json
	$(PY) variants/tms9918/hw/schem.py $(B3)/schem.json

test: rom schematic
	$(NODE) variants/cdp1864/test/test.js
	$(NODE) variants/tms9918/test/test.js

site: rom schematic
	$(PY) scripts/build_site.py

clean:
	rm -rf build dist

.PHONY: serve
serve: site
	$(PY) -m http.server -d dist 8000

# LIFE-3 PCB: place from the netlist, autoroute with Freerouting, pour ground,
# DRC (fails on any error or unconnected net), then Gerbers and drill files.
# Needs KiCad and Freerouting (dev container). Freerouting is not deterministic,
# so each run gives a different, equally valid routing; commit the one you keep.
PCB3 := variants/tms9918/hw/pcb
.PHONY: pcb
pcb: schematic
	mkdir -p $(PCB3) $(B3)/gerbers
	$(PY) variants/tms9918/hw/pcb.py place $(B3)/life3-placed.kicad_pcb
	$(PY) variants/tms9918/hw/pcb.py dsn $(B3)/life3-placed.kicad_pcb $(B3)/life3.dsn
	cd $(B3) && freerouting -de life3.dsn -do life3.ses -mp 60 > freerouting.log 2>&1
	$(PY) variants/tms9918/hw/pcb.py ses $(B3)/life3-placed.kicad_pcb $(B3)/life3.ses $(PCB3)/life3.kicad_pcb
	$(PY) variants/tms9918/hw/pcb.py check $(PCB3)/life3.kicad_pcb
	kicad-cli pcb drc --severity-error --exit-code-violations --format json -o $(B3)/drc.json $(PCB3)/life3.kicad_pcb
	rm -rf $(B3)/gerbers && mkdir -p $(B3)/gerbers
	kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts -o $(B3)/gerbers/ $(PCB3)/life3.kicad_pcb
	kicad-cli pcb export drill --excellon-separate-th --generate-map -o $(B3)/gerbers/ $(PCB3)/life3.kicad_pcb
	cd $(B3) && rm -f life3-gerbers.zip && python3 -c "import shutil; shutil.make_archive('life3-gerbers', 'zip', 'gerbers')"
	cp $(B3)/life3-gerbers.zip $(PCB3)/
	M=$$($(PY) tools/fetch_3dmodels.py $(PCB3)/life3.kicad_pcb) && \
	for v in "angle:top:--quality high --rotate -30,0,0 --perspective --zoom 1.3" "top:top:--quality basic --zoom 1.4" "bottom:bottom:--quality basic --zoom 1.4"; do \
	  n=$${v%%:*}; r=$${v#*:}; side=$${r%%:*}; opts=$${r#*:}; \
	  KICAD10_3DMODEL_DIR=$$M kicad-cli pcb render --side $$side --width 1600 --height 960 \
	    --background opaque $$opts -o $(PCB3)/life3-$$n.jpg $(PCB3)/life3.kicad_pcb > /dev/null || exit 1; \
	done
	@echo "PCB: $(PCB3)/life3.kicad_pcb, renders and Gerbers in $(PCB3)/"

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
