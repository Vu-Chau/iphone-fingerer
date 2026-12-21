#!/bin/sh
# route.sh : rebuild remote-v1.kicad_pcb from copy A's outline, zones and dress, then place,
# route with Freerouting, pour and join ground islands. Run from hardware/remote-v1.
# FR is the unpacked Freerouting folder; WORK a scratch folder.
set -e
KP="$LOCALAPPDATA/Programs/KiCad/10.0/bin/python.exe"
K="$LOCALAPPDATA/Programs/KiCad/10.0/bin/kicad-cli.exe"
: "${FR:?set FR}"; : "${WORK:?set WORK}"
q() { grep -v "swig/python" || true; }
"$KP" tools/rebuild.py remote-v1.kicad_pcb 2>&1 | q
python tools/dress.py remote-v1.kicad_pcb
"$KP" tools/pour.py remote-v1.kicad_pcb 2>&1 | q
python tools/nopour.py remote-v1.kicad_pcb "$WORK/nopour.kicad_pcb"
cp remote-v1.kicad_pro "$WORK/nopour.kicad_pro"
"$KP" tools/specctra.py export "$WORK/nopour.kicad_pcb" "$WORK/board.dsn" 2>&1 | q
rm -f "$WORK/board.ses"
(cd "$WORK" && "$FR/freerouting.exe" -de board.dsn -do board.ses -mp ${MP:-100} -mt 1 --gui.enabled=false > fr.log 2>&1)
grep "Auto-routing stage completed" "$WORK/fr.log" | sed 's/.*final score/final score/'
"$KP" tools/specctra.py import remote-v1.kicad_pcb "$WORK/board.ses" 2>&1 | q
for i in 1 2 3; do
  "$K" pcb drc --severity-all --refill-zones --save-board --format json -o "$WORK/drc.json" remote-v1.kicad_pcb | grep unconnected
  "$KP" tools/islands.py remote-v1.kicad_pcb 2>&1 | q | tail -1
done
"$KP" tools/stitch.py remote-v1.kicad_pcb 2>&1 | q
"$K" pcb drc --severity-all --refill-zones --save-board --format json -o "$WORK/drc.json" remote-v1.kicad_pcb | grep -i "violations\|unconnected"
