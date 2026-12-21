"""Write board.json (placement + nets) for the Adom bridge's kicad_build_board.
Usage: python tools/board.py tools/remote-v1.netlist.json board.json"""
import json, sys
W, H = 30, 78  # board size, mm
OX, OY = (297 - W) / 2, (210 - H) / 2  # centres the board on the A4 page
P = {  # ref: (x, y, rotation, side), mm from the board's top-left corner, +y down
 'U1': (15, 9.5, 0, 'top'),
 'C5': (13.4, 19.6, 90, 'top'), 'C4': (15.4, 19.6, 90, 'top'), 'L1': (17.6, 19.6, 90, 'top'),
 'C3': (19.7, 19.6, 90, 'top'), 'C6': (21.8, 19.6, 90, 'top'),
 # touch strip on the left edge: four nested chevrons at 5 mm pitch
 'TS1': (3.25, 25.6, 0, 'top'), 'TS2': (3.25, 30.6, 0, 'top'), 'TS3': (3.25, 35.6, 0, 'top'), 'TS4': (3.25, 40.6, 0, 'top'),
    # side wheel: upright encoder whose 20 mm wheel overhangs the right edge by 2 mm, shaft at (22, 30.5)
 'ENC1': (19.5, 38, 90, 'top'),
 'SW5': (27, 41.5, 0, 'top'),
 # D-pad around (15, 47); OK in the middle
 'SW1': (15, 47, 0, 'top'), 'SW2': (15, 43, 0, 'top'), 'SW6': (15, 51, 0, 'top'),
 'SW7': (10.4, 47, 90, 'top'), 'SW8': (19.6, 47, 90, 'top'),
 'SW9': (8, 57, 0, 'top'), 'SW10': (22, 57, 0, 'top'),
 'D2': (5, 62.5, 0, 'top'), 'R4': (5, 65, 0, 'top'),
 'D1': (25, 62.5, 0, 'top'), 'R9': (25, 65, 0, 'top'),
 # USB: ESD array on the right, next to the D+/D- run up the right edge; CC resistors on the left
 'U4': (24.5, 70, 0, 'top'), 'R1': (6, 69.5, 0, 'top'), 'R2': (6, 71.3, 0, 'top'),
 'J1': (15, 74.4, 0, 'top'),
 # back
 'J3': (15, 22, 90, 'bottom'), 'SW4': (25, 67.4, 0, 'bottom'),
 'U2': (7, 46.5, 0, 'bottom'), 'R3': (5, 51, 0, 'bottom'), 'C1': (3.8, 46.5, 90, 'bottom'),
 'C2': (10.6, 43.8, 0, 'bottom'),
 'Q1': (22, 46.5, 0, 'bottom'), 'D3': (24.8, 52, 90, 'bottom'), 'R5': (27.2, 52.5, 90, 'bottom'),
 'R12': (9, 41, 0, 'bottom'), 'R13': (12, 41, 0, 'bottom'), 'R14': (18, 41, 0, 'bottom'), 'R15': (21, 41, 0, 'bottom'),
 'J2': (15, 51.8, 180, 'bottom'),
}

def main():
    s = json.load(open(sys.argv[1]))
    fp = {p['ref']: p.get('footprint') for p in s['parts']}
    fp.update({'U4': 'Package_TO_SOT_SMD:SOT-23-6', 'U2': 'Package_TO_SOT_SMD:SOT-23-5',
               'Q1': 'Package_TO_SOT_SMD:SOT-23', 'U1': 'RF_Module:Raytac_MDBT50Q'})
    parts = [dict(ref=p['ref'], footprint=fp[p['ref']], x=P[p['ref']][0] + OX, y=P[p['ref']][1] + OY,
                  rotation=P[p['ref']][2], side=P[p['ref']][3], comment=p['comment']) for p in s['parts']]
    spec = dict(pcbPath=s['schPath'].replace('.kicad_sch', '.kicad_pcb'), frame='kicad', layers=2,
                outline=dict(rect=[OX, OY, W, H], cornerRadius=6), parts=parts, nets=s['nets'])
    json.dump(spec, open(sys.argv[2], 'w'))
    print(len(parts), 'parts', len(s['nets']), 'nets')


if __name__ == '__main__':
    main()
