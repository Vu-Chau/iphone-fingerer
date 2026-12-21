"""Write board.json (placement + nets) for the Adom bridge's kicad_build_board.
Usage: python tools/board.py tools/remote-v1.netlist.json board.json"""
import json, sys
s = json.load(open(sys.argv[1]))
fp = {p['ref']: p.get('footprint') for p in s['parts']}
fp.update({'U4': 'Package_TO_SOT_SMD:SOT-23-6', 'U2': 'Package_TO_SOT_SMD:SOT-23-5',
           'Q1': 'Package_TO_SOT_SMD:SOT-23', 'U1': 'RF_Module:Raytac_MDBT50Q'})
P = {  # ref: (x, y, rotation, side), mm, +y down, board origin top-left
 'U1': (15, 9.5, 0, 'top'),
 'C5': (13.4, 19.6, 90, 'top'), 'C4': (15.4, 19.6, 90, 'top'), 'L1': (17.6, 19.6, 90, 'top'),
 'C3': (19.7, 19.6, 90, 'top'), 'C6': (21.8, 19.6, 90, 'top'),
 # wheel: shaft points left over the board slot, wheel axis at y = 31
 'ENC1': (26, 28.5, 180, 'top'),
 # touch strip (dress.py swaps in the chevron pads and moves them)
 'TS1': (3, 26, 0, 'top'), 'TS2': (3, 30.7, 0, 'top'), 'TS3': (3, 35.4, 0, 'top'), 'TS4': (3, 40.1, 0, 'top'),
 'SW5': (27, 38, 0, 'top'),
 'SW1': (10, 45.5, 0, 'top'), 'SW2': (20, 45.5, 0, 'top'),
 'D2': (5, 52.5, 0, 'top'), 'R4': (5, 55, 0, 'top'),
 'SW4': (15, 52.5, 0, 'top'),
 'D1': (25, 52.5, 0, 'top'), 'R9': (25, 55, 0, 'top'),
 'J3': (12.46, 57.5, 90, 'top'),
 'U4': (6, 61.5, 0, 'top'), 'R1': (24, 60, 0, 'top'), 'R2': (24, 62.2, 0, 'top'),
 'J1': (15, 66.4, 0, 'top'),
 'U2': (7, 46.5, 0, 'bottom'), 'R3': (5, 51, 0, 'bottom'), 'C1': (3.8, 46.5, 90, 'bottom'),
 'C2': (10.6, 43.8, 0, 'bottom'),
 'Q1': (22, 46.5, 0, 'bottom'), 'D3': (24.8, 52, 90, 'bottom'), 'R5': (27.2, 50.5, 90, 'bottom'),
 'R12': (9, 41, 0, 'bottom'), 'R13': (12, 41, 0, 'bottom'), 'R14': (18, 41, 0, 'bottom'), 'R15': (21, 41, 0, 'bottom'),
 'J2': (15, 51.8, 180, 'bottom'),
}
parts = [dict(ref=p['ref'], footprint=fp[p['ref']], x=P[p['ref']][0], y=P[p['ref']][1],
              rotation=P[p['ref']][2], side=P[p['ref']][3], comment=p['comment']) for p in s['parts']]
spec = dict(pcbPath=s['schPath'].replace('.kicad_sch', '.kicad_pcb'), frame='kicad', layers=2,
            outline=dict(rect=[0, 0, 30, 70], cornerRadius=6), parts=parts, nets=s['nets'])
json.dump(spec, open(sys.argv[2], 'w'))
print(len(parts), 'parts', len(s['nets']), 'nets')
