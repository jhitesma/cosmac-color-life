# cosmac-color-life — build, test and site
PY ?= python3
NODE ?= node
B := build/cdp1864

.PHONY: all rom schematic test site clean
all: test site

$(B):
	mkdir -p $(B)

rom: $(B)
	$(PY) tools/asm1802.py variants/cdp1864/rom/life.asm $(B)/rom.json

schematic: $(B)
	$(PY) variants/cdp1864/hw/schem.py $(B)/schem.json

test: rom schematic
	$(NODE) variants/cdp1864/test/test.js

site: rom schematic
	$(PY) scripts/build_site.py

clean:
	rm -rf build dist

.PHONY: serve
serve: site
	$(PY) -m http.server -d dist 8000
