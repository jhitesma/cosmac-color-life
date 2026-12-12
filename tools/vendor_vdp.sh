#!/bin/sh
# Copy the COSMAC VDP reference model (CPU, card, fonts, the Q terminal with ReGIS, the
# test-bench machine) from a cosmac-vdp checkout into variants/cosmac-vdp/emu/vdp/,
# unmodified, and record the commit. LIFE-4 and LIFE-5 both use it.
set -e
SRC=${1:?usage: tools/vendor_vdp.sh PATH-TO-COSMAC-VDP-CHECKOUT}
DST=$(dirname "$0")/../variants/cosmac-vdp/emu/vdp
C=$(git -C "$SRC" rev-parse HEAD)
cp "$SRC"/model/cpu1802.js "$SRC"/model/vdp.js "$SRC"/model/fonts.js "$SRC"/model/regis.js \
   "$SRC"/model/qterm.js "$SRC"/model/machine.js "$SRC"/LICENSE "$DST"/
cat > "$DST"/SOURCE <<EOT
Vendored from https://github.com/jhitesma/cosmac-vdp at commit $C
(model/cpu1802.js, model/vdp.js, model/fonts.js, model/regis.js, model/qterm.js,
model/machine.js, LICENSE), unmodified.
The card's spec and reference model live in that repo; do not edit these
copies. Refresh with: tools/vendor_vdp.sh PATH-TO-COSMAC-VDP-CHECKOUT
EOT
echo "vendored cosmac-vdp $C"
