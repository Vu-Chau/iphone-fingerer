"""symgen.py : write remote-v1.kicad_sym with the E73 module, the SIQ-02FVS3 dial and the
MSK13C02 switch (simple box symbols, all pins passive)."""
import os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'remote-v1.kicad_sym')
E = '(effects (font (size 1.27 1.27)))'
EH = '(effects (font (size 1.27 1.27)) (hide yes))'


def sym(name, ref, fp, descr, left, right, width=12.7):
    n = max(len(left), len(right))
    h = (n + 1) * 2.54 / 2
    h = round(h / 1.27) * 1.27
    out = [f'\t(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
           f'\t\t(property "Reference" "{ref}" (at 0 {h + 1.27:g} 0) {E})',
           f'\t\t(property "Value" "{name}" (at 0 {-h - 1.27:g} 0) {E})',
           f'\t\t(property "Footprint" "{fp}" (at 0 0 0) {EH})',
           f'\t\t(property "Datasheet" "" (at 0 0 0) {EH})',
           f'\t\t(property "Description" "{descr}" (at 0 0 0) {EH})',
           f'\t\t(symbol "{name}_0_1" (rectangle (start {-width / 2:g} {h:g}) (end {width / 2:g} {-h:g}) '
           f'(stroke (width 0.254) (type default)) (fill (type background))))',
           f'\t\t(symbol "{name}_1_1"']
    for side, pins in ((-1, left), (1, right)):
        for i, (num, pname) in enumerate(pins):
            y = h - 2.54 * (i + 1)
            if pname is None:
                continue
            x = side * (width / 2 + 5.08)
            ang = 0 if side < 0 else 180
            out.append(f'\t\t\t(pin passive line (at {x:g} {y:g} {ang}) (length 5.08) '
                       f'(name "{pname}" {E}) (number "{num}" {E}))')
    out.append('\t\t)\n\t)')
    return '\n'.join(out)


E73 = {1: 'P1.11', 2: 'P1.10', 3: 'P0.03/AIN1', 4: 'P0.28/AIN4', 5: 'GND', 6: 'P1.13', 7: 'P0.02/AIN0',
       8: 'P0.29/AIN5', 9: 'P0.31/AIN7', 10: 'P0.30/AIN6', 11: 'P0.00/XL1', 12: 'P0.26', 13: 'P0.01/XL2',
       14: 'P0.06', 15: 'P0.05/AIN3', 16: 'P0.08', 17: 'P1.09', 18: 'P0.04/AIN2', 19: 'VCC', 20: 'P0.12',
       21: 'GND', 22: 'P0.07', 23: 'VDDH', 24: 'GND', 25: 'DCCH', 26: 'P0.18/RESET', 27: 'VBUS', 28: 'P0.15',
       29: 'D-', 30: 'P0.17', 31: 'D+', 32: 'P0.20', 33: 'P0.13', 34: 'P0.22', 35: 'P0.24', 36: 'P1.00',
       37: 'SWDIO', 38: 'P1.02', 39: 'SWDCLK', 40: 'P1.04', 41: 'P0.09/NFC1', 42: 'P1.06', 43: 'P0.10/NFC2'}
power = [19, 23, 25, 27, 29, 31, 26, 37, 39, 5, 21, 24]
left = [(n, E73[n]) for n in power]
right = [(n, E73[n]) for n in sorted(E73) if n not in power]
syms = [sym('E73-2G4M08S1C', 'U', 'remote-v1:Ebyte_E73-2G4M08S1C',
            'Ebyte nRF52840 module, PCB antenna', left, right, 17.78),
        sym('SIQ-02FVS3', 'ENC', 'remote-v1:Dial_SIQ-02FVS3', 'Flat thumb dial encoder with push switch',
            [('A', 'A'), ('C', 'C'), ('B', 'B')], [('S', 'PUSH'), ('1', 'MNT'), ('2', 'MNT'), ('3', 'MNT'),
                                                ('4', 'MNT'), ('5', 'MNT'), ('6', 'MNT')]),
        sym('MSK13C02', 'SW', 'remote-v1:Switch_Slide_MSK13C02', 'SP3T side slide switch, pin 3 common',
            [('3', 'COM')], [('1', 'T1'), ('2', 'T2'), ('4', 'T3'), ('5', 'MNT'), ('6', 'MNT')]),
        sym('K3-1346S', 'SW', 'remote-v1:Switch_Slide_K3-1346S',
            'SP3T side slide switch, 13 mm body, 4 mm lever; pin 2 common: joins 1, 3 or 4',
            [('2', 'COM')], [('1', 'T1'), ('3', 'T2'), ('4', 'T3')])]
# nRF52840 SuperMini (nice!nano v2 pinout), viewed from the top with USB-C up: pins 1-12 down the
# left (P0.06 ... P1.06), 13-24 up the right (P0.09 ... RAW), as nicekeyboards.com/docs/nice-nano/pinout-schematic
NN = ['P0.06', 'P0.08', 'GND', 'GND', 'P0.17', 'P0.20', 'P0.22', 'P0.24', 'P1.00', 'P0.11', 'P1.04', 'P1.06',
      'P0.09', 'P0.10', 'P1.11', 'P1.13', 'P1.15', 'P0.02', 'P0.29', 'P0.31', 'VCC', 'RST', 'GND', 'RAW']
syms.append(sym('nRF52840_SuperMini', 'U', 'remote-v1:nRF52840_SuperMini_SMD',
                'nRF52840 SuperMini / nice!nano v2: USB-C, Li-ion charger, 3.3 V regulator; RAW = battery +',
                [(str(i + 1), NN[i]) for i in range(12)], [(str(i + 13), NN[i + 12]) for i in range(12)], 15.24))
open(OUT, 'w', encoding='utf-8', newline='\n').write(
    '(kicad_symbol_lib\n\t(version 20241209)\n\t(generator "claude_symgen")\n\t(generator_version "10.0")\n'
    + '\n'.join(syms) + '\n)\n')
print('wrote', OUT)
