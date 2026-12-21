"""Write board.json (placement + nets) for the Adom bridge's kicad_build_board.
Usage: python tools/board.py tools/remote-v1.netlist.json board.json"""
import json, sys
W, H = 30, 78  # board size, mm
OX, OY = (297 - W) / 2, (210 - H) / 2  # centres the board on the A4 page
P = {  # ref: (x, y, rotation, side), mm from the board's top-left corner, +y down
 # nRF52840 SuperMini soldered flat at the bottom, USB-C at the bottom edge, antenna end up at y 45
 'U1': (15, 60.22, 180, 'top'),
 # controls above it, y 3 to 43
 # touch strip on the left edge: four nested chevrons at 5 mm pitch, 1 MOhm charge resistors beside it
 'TS1': (3.25, 7.6, 0, 'top'), 'TS2': (3.25, 12.6, 0, 'top'), 'TS3': (3.25, 17.6, 0, 'top'), 'TS4': (3.25, 22.6, 0, 'top'),
 # GPIO-driven LEDs along the top edge, off unless firmware lights them (about 0.5 mA each)
 'R30': (8.4, 3.6, 0, 'top'), 'D1': (11.5, 3.6, 180, 'top'), 'D2': (14.6, 3.6, 180, 'top'), 'R31': (17.7, 3.6, 0, 'top'),
 'R20': (9.5, 7, 0, 'top'), 'R21': (9.5, 10, 0, 'top'), 'R22': (9.5, 13, 0, 'top'), 'R23': (9.5, 16, 0, 'top'),
    # side dial: SIQ-02FVS3 knob centre 3.5 mm in from the right edge, so its 14.38 mm knob overhangs by
    # 3.7 mm (the owner wants it to stand out even without an O-ring); its base reaches 0.35 mm past the edge
 'ENC1': (26.5, 13, 0, 'top'), 'R12': (21.4, 21.7, 0, 'top'), 'R13': (24.4, 21.7, 0, 'top'),
    # mode slide switch K3-1346S: body face on the right edge, 1.5 mm lever sticking out 4 mm
 'SW5': (30, 29.3, 0, 'top'),
    # power switch, same part, on the left edge beside the module, lever out to the left
 'SW11': (0, 62, 180, 'top'),
 # D-pad around (15, 29); OK in the middle
 'SW1': (15, 29, 0, 'top'), 'SW2': (15, 25, 0, 'top'), 'SW6': (15, 33, 0, 'top'),
 'SW7': (10.4, 29, 90, 'top'), 'SW8': (19.6, 29, 90, 'top'),
 # A and B, reset between them (double-tap for the USB bootloader)
 'SW9': (8, 39, 0, 'top'), 'SW10': (22, 39, 0, 'top'), 'SW4': (15, 39.6, 0, 'top'),
 # back: battery plug (opening toward the cell) and bare-lead pads behind the module; the cell is
 # glued flat across y 1 to 50.5 (keep-out rule area in pour.py)
 'J2': (15, 56, 0, 'bottom'), 'J4': (15, 64.5, 0, 'bottom'),
 # reverse-battery guard: P-FET between the cell and the power switch (gate to ground), on top above the
 # power switch so JLCPCB can place it with the other top-side parts (one-sided assembly)
 'Q1': (3.0, 48.5, 90, 'top'),
}

def main():
    s = json.load(open(sys.argv[1]))
    fp = {p['ref']: p.get('footprint') for p in s['parts']}
    parts = [dict(ref=p['ref'], footprint=fp[p['ref']], x=P[p['ref']][0] + OX, y=P[p['ref']][1] + OY,
                  rotation=P[p['ref']][2], side=P[p['ref']][3], comment=p['comment']) for p in s['parts']]
    spec = dict(pcbPath=s['schPath'].replace('.kicad_sch', '.kicad_pcb'), frame='kicad', layers=2,
                outline=dict(rect=[OX, OY, W, H], cornerRadius=6), parts=parts, nets=s['nets'])
    json.dump(spec, open(sys.argv[2], 'w'))
    print(len(parts), 'parts', len(s['nets']), 'nets')


if __name__ == '__main__':
    main()
