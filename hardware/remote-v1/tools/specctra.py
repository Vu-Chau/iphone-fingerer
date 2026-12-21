"""specctra.py export|import board.kicad_pcb file : DSN export / SES import, run with KiCad's python.exe."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[2])
if sys.argv[1] == 'export':
    print('export', pcbnew.ExportSpecctraDSN(b, sys.argv[3]))
else:
    print('import', pcbnew.ImportSpecctraSES(b, sys.argv[3]))
    pcbnew.SaveBoard(sys.argv[2], b)
