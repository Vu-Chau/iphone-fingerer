#!/bin/sh
# production.sh : write the JLCPCB order files into ../../production/pcb (run from hardware/remote-v1).
# Gerbers in Protel names with KiCad's JLCPCB-compatible defaults, Excellon drill in mm (PTH and NPTH
# separate), zipped for upload; plus the BOM, the LCSC cart file and a board render.
set -e
K="${KICAD_CLI:-$LOCALAPPDATA/Programs/KiCad/10.0/bin/kicad-cli.exe}"
OUT=../../production/pcb
G=$OUT/gerbers
rm -rf "$G"; mkdir -p "$G"
"$K" pcb drc --refill-zones --save-board --severity-error --exit-code-violations -o "$OUT/drc.txt" remote-v1.kicad_pcb >/dev/null
"$K" pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts \
    --no-x2 --subtract-soldermask -o "$G/" remote-v1.kicad_pcb >/dev/null
"$K" pcb export drill --format excellon --drill-origin absolute --excellon-units mm --excellon-separate-th \
    --excellon-zeros-format decimal --generate-map --map-format gerberx2 -o "$G/" remote-v1.kicad_pcb >/dev/null
rm -f "$OUT/remote-v1-jlcpcb.zip"
python -c "import zipfile,os,sys; g=sys.argv[1]; z=zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED); [z.write(os.path.join(g,f),f) for f in sorted(os.listdir(g))]; z.close()" "$G" "$OUT/remote-v1-jlcpcb.zip"
python tools/bom.py >/dev/null
cp bom.csv lcsc-cart.csv "$OUT/"
"$(dirname "$K")/python.exe" tools/jlc.py >/dev/null 2>&1   # JLCPCB assembly BOM and CPL
"$K" pcb render --side top --quality high --width 1200 --height 1600 -o "$OUT/board-top.png" remote-v1.kicad_pcb >/dev/null
"$K" pcb render --side bottom --quality high --width 1200 --height 1600 -o "$OUT/board-bottom.png" remote-v1.kicad_pcb >/dev/null
ls "$G" "$OUT"
