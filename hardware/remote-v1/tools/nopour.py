"""nopour.py in.kicad_pcb out.kicad_pcb : copy a board without its 'GND pour' zone, so the DSN
export hands ground to Freerouting as an ordinary net and every ground pad gets a real track."""
import sys
s = open(sys.argv[1], encoding='utf-8').read()
i = s.find('(name "GND pour")')
a = s.rfind('\n\t(zone', 0, i)
d, j = 0, a + 2
while True:
    c = s[j]
    if c == '"':
        j += 1
        while s[j] != '"': j += 2 if s[j] == '\\' else 1
    elif c == '(': d += 1
    elif c == ')':
        d -= 1
        if d == 0: break
    j += 1
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(s[:a] + s[j + 1:])
print('removed GND pour from copy')
