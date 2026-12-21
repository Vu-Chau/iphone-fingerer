# Swiper case: print files

Printer: Bambu Lab P1S or P2S, 0.4 mm nozzle, 256 × 256 mm plate.

## Files

| File | What it is |
|---|---|
| `swiper-case-plate.3mf` | All nine parts already turned to their print orientation and laid out on one plate. Open it in Bambu Studio, pick the printer and filament, slice. |
| `top-shell.stl` | Lid: deck, button holes, touch-strip groove, labels. Prints on its open face, deck up. |
| `bottom-shell.stl` | Base: battery pocket, joining lip. Prints on its flat floor. |
| `cap-*.stl` | Seven button caps (A, B, OK, up, down, left, right). Print upside down, flat top on the plate. |

Every STL is already in its print orientation and sits on z = 0, so it can be dropped on the plate as is.

## Settings

| Setting | Value |
|---|---|
| Material | PLA or PETG (PETG is tougher for the snap fit) |
| Layer height | 0.2 mm (0.16 mm for a finer top and sharper labels) |
| Walls | 3 |
| Top / bottom layers | 5 / 4 |
| Infill | 15 %, gyroid |
| Supports | None |
| Elephant-foot compensation | On, 0.1 mm (the top shell's joining rebate is on the plate; more would thin its 0.8 mm outer ring) |
| Brim | 4 mm brim on the seven caps (they are small and tall); none on the shells |
| Ironing | Optional on the top shell for a smoother top |

## Checks after printing

1. The two shells snap together with a firm click (five bumps, 0.4 mm). Open them with a fingernail or a thin blade in the pry notch on the USB end. Too tight: set `fit` to 0.25 in the case model and reprint. Snaps cracking in PLA: set `snap` to 0.3.
2. Each cap slides freely in its hole. If one sticks, raise `cap_clr`.
3. The board sits flat with no rattle, the USB-C plug goes in fully, and the dial turns freely in its window.
4. The touch-strip skin over the pads is 0.8 mm, so the first layers on the plate must be clean and flat.

## Assembly

The caps drop out of the top shell if it is turned over, so build the remote upside down, into the top shell:

1. Lay the top shell on the table, deck down. Drop the seven caps into their holes from the inside.
2. Lay the board in face down, so the switch levers go into their notches and the dial into its window. The posts in the top shell hold it; the crush ribs in the bottom shell centre it once the case is closed.
3. Solder the battery to J4 and lay it on the back of the board, ending at the silk line at y 41.3 (antenna clearance). Cells up to 30 × 40 × 6.7 mm fit (503035, 402030, PiJuice 25 × 40). Pad a thinner or shorter cell with foam so it can't move. Run the leads past either side of J2.
4. Press the bottom shell on until all the snaps click. A rib across its floor keeps the cell from sliding into J2.
5. Optional: stretch a 13 × 1.5 mm silicone O-ring over the dial rim for grip. A drop of glue keeps it from walking off.

The source is `hardware/case/swiper_case.py`; run `export_production.py` in FreeCAD to regenerate these files.
