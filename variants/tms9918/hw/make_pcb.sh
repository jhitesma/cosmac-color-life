#!/usr/bin/env bash
# LIFE-3 PCB flow: place from the netlist, autoroute with Freerouting, import
# (single-sided: top-layer runs become wire jumpers), pour ground, check every
# pad against the netlist, DRC (fails on any error or unconnected net), then
# fab files and 3D renders.   Usage: make_pcb.sh double|single OUTDIR BUILDDIR
set -eo pipefail
STYLE=$1; OUT=$2; B=$3
export LIFE3_PCB_STYLE=$STYLE
PY=${PY:-python3}; HW=variants/tms9918/hw
q() { grep -v -E 'wxApp|swig/python' || true; }
mkdir -p "$OUT" "$B"
$PY $HW/pcb.py place "$B/life3-placed.kicad_pcb" 2>&1 | q
$PY $HW/pcb.py dsn "$B/life3-placed.kicad_pcb" "$B/life3.dsn" 2>&1 | q
# Freerouting: analytics off; single-sided jumpers are costly, no automatic neck-down
COST=$([ "$STYLE" = single ] && echo 120 || echo 50)
(cd "$B" && freerouting -de life3.dsn -do life3.ses --router.autorouter.max_passes=40 \
   --router.scoring.via_costs=$COST --router.automatic_neckdown=false \
   --usage_and_diagnostic_data.disable_analytics=true > freerouting.log 2>&1)
grep -E "Optimization was completed" "$B/freerouting.log" | sed 's/.*\] //' || true
$PY $HW/pcb.py ses "$B/life3-placed.kicad_pcb" "$B/life3.ses" "$OUT/life3.kicad_pcb" 2>&1 | q
$PY $HW/pcb.py check "$OUT/life3.kicad_pcb" 2>&1 | q
kicad-cli pcb drc --severity-error --exit-code-violations --format json -o "$B/drc.json" "$OUT/life3.kicad_pcb"
rm -rf "$B/gerbers" && mkdir -p "$B/gerbers"
if [ "$STYLE" = single ]; then
  LAYERS=B.Cu,B.Mask,F.Silkscreen,Edge.Cuts
  # toner transfer: the bottom copper as seen from the component side; the transfer flips it
  kicad-cli pcb export pdf --layers B.Cu,Edge.Cuts --mode-single --black-and-white --drill-shape-opt 1 \
    --scale 1 -o "$OUT/life3-etch-bottom.pdf" "$OUT/life3.kicad_pcb" > /dev/null
  cp "$OUT/life3-etch-bottom.pdf" "$OUT/life3-jumpers.csv" "$B/gerbers/"
else
  LAYERS=F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,Edge.Cuts
  rm -f "$OUT/life3-etch-bottom.pdf" "$OUT/life3-jumpers.csv"
fi
kicad-cli pcb export gerbers --layers $LAYERS -o "$B/gerbers/" "$OUT/life3.kicad_pcb" > /dev/null
kicad-cli pcb export drill --excellon-separate-th --generate-map -o "$B/gerbers/" "$OUT/life3.kicad_pcb" > /dev/null
(cd "$B" && rm -f life3-gerbers.zip && $PY -c "import shutil; shutil.make_archive('life3-gerbers', 'zip', 'gerbers')")
cp "$B/life3-gerbers.zip" "$OUT/"
M=$($PY tools/fetch_3dmodels.py "$OUT/life3.kicad_pcb" 2>/dev/null)
for v in "angle:top:--quality high --rotate -30,0,0 --perspective --zoom 1.3" \
         "top:top:--quality basic --zoom 1.4" "bottom:bottom:--quality basic --zoom 1.4"; do
  n=${v%%:*}; r=${v#*:}; side=${r%%:*}; opts=${r#*:}
  KICAD10_3DMODEL_DIR=$M kicad-cli pcb render --side $side --width 1600 --height 960 --background opaque \
    $opts -o "$OUT/life3-$n.jpg" "$OUT/life3.kicad_pcb" > /dev/null
done
echo "PCB ($STYLE): $OUT/life3.kicad_pcb"; cat "$OUT/life3-board.json"
