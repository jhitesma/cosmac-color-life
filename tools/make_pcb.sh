#!/usr/bin/env bash
# A LIFE unit's PCB flow: place from the netlist, autoroute with Freerouting, import
# (single-sided: top-layer runs become wire jumpers), pour ground, check every
# pad against the netlist, DRC (fails on any error or unconnected net), then
# fab files and 3D renders. The unit's hw/board.py names the files.
#   Usage: [PCB_BOARD=name] tools/make_pcb.sh HWDIR double|single OUTDIR BUILDDIR
#   (PCB_BOARD picks one board of a unit whose hw/board.py lists several in BOARDS)
set -eo pipefail
HW=$1; STYLE=$2; OUT=$3; B=$4
export PCB_STYLE=$STYLE PCB_HW=$HW
PY=${PY:-python3}
N=$($PY -c "import sys, os; sys.path.insert(0, '$HW'); import board; b = os.environ.get('PCB_BOARD'); print(board.BOARDS[b]['NAME'] if b else board.NAME)")
q() { grep -v -E 'wxApp|swig/python' || true; }
mkdir -p "$OUT" "$B"
if [ -z "$PCB_REEXPORT" ]; then          # PCB_REEXPORT=1: keep the routed board, redo the checks and outputs
$PY tools/pcb.py place "$B/$N-placed.kicad_pcb" 2>&1 | q
$PY tools/pcb.py dsn "$B/$N-placed.kicad_pcb" "$B/$N.dsn" 2>&1 | q
# Freerouting: analytics off; single-sided jumpers are costly, no automatic neck-down
COST=$([ "$STYLE" = single ] && echo 120 || echo 50)
(cd "$B" && freerouting -de $N.dsn -do $N.ses --router.autorouter.max_passes=40 \
   --router.scoring.via_costs=$COST --router.automatic_neckdown=false \
   --usage_and_diagnostic_data.disable_analytics=true > freerouting.log 2>&1)
grep -E "Optimization was completed" "$B/freerouting.log" | sed 's/.*\] //' || true
$PY tools/pcb.py ses "$B/$N-placed.kicad_pcb" "$B/$N.ses" "$OUT/$N.kicad_pcb" 2>&1 | q
fi
$PY tools/pcb.py check "$OUT/$N.kicad_pcb" 2>&1 | q
kicad-cli pcb drc --severity-error --exit-code-violations --format json -o "$B/drc.json" "$OUT/$N.kicad_pcb"
rm -rf "$B/gerbers" && mkdir -p "$B/gerbers"
if [ "$STYLE" = single ]; then
  LAYERS=B.Cu,B.Mask,F.Silkscreen,Edge.Cuts
  # toner transfer: the bottom copper as seen from the component side; the transfer flips it
  kicad-cli pcb export pdf --layers B.Cu,Edge.Cuts --mode-single --black-and-white --drill-shape-opt 1 \
    --scale 1 -o "$OUT/$N-etch-bottom.pdf" "$OUT/$N.kicad_pcb" > /dev/null
  cp "$OUT/$N-etch-bottom.pdf" "$OUT/$N-jumpers.csv" "$B/gerbers/"
else
  LAYERS=F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,Edge.Cuts
  rm -f "$OUT/$N-etch-bottom.pdf" "$OUT/$N-jumpers.csv"
fi
kicad-cli pcb export gerbers --layers $LAYERS -o "$B/gerbers/" "$OUT/$N.kicad_pcb" > /dev/null
kicad-cli pcb export drill --excellon-separate-th --generate-map -o "$B/gerbers/" "$OUT/$N.kicad_pcb" > /dev/null
(cd "$B" && rm -f $N-gerbers.zip && $PY -c "import shutil; shutil.make_archive('$N-gerbers', 'zip', 'gerbers')")
cp "$B/$N-gerbers.zip" "$OUT/"
M=$($PY tools/fetch_3dmodels.py "$OUT/$N.kicad_pcb" 2>/dev/null)
for v in "angle:top:--quality high --rotate -30,0,0 --perspective --zoom 1.3" \
         "top:top:--quality basic --zoom 1.4" "bottom:bottom:--quality basic --zoom 1.4"; do
  n=${v%%:*}; r=${v#*:}; side=${r%%:*}; opts=${r#*:}
  KICAD10_3DMODEL_DIR=$M kicad-cli pcb render --side $side --width 1600 --height 960 --background opaque \
    $opts -o "$OUT/$N-$n.jpg" "$OUT/$N.kicad_pcb" > /dev/null
done
echo "PCB ($STYLE): $OUT/$N.kicad_pcb"; cat "$OUT/$N-board.json"
