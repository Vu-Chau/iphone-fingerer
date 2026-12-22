# Ordering the swiper remote, rev 3

All prices were read from the sellers' pages on 21 December 2026, at A$1 = US$0.65. Shipping marked "est." is
an estimate, so check it at checkout.

## Before you pay for the PCBs: measure the SuperMini

The SuperMini footprint and its 3D model are **estimates** taken from the Pro Micro / nice!nano form factor.
Order the SuperMini first, or check one you already have, and measure:

1. Outline: about 18 × 33 mm.
2. Pin pitch (2.54 mm) and the distance between the two pin rows (15.24 mm, centre to centre).
3. The distance from the USB-end edge to the first pin's centre (the footprint assumes 3.81 mm).
4. Where the antenna sits. The board keeps x 9.6 to 20.4, y 41.8 to 51.5 clear: that's the far end, away from the USB.
5. Any pads or holes on its underside that would touch the carrier's copper.
6. Its height including the USB-C. It mounts through-hole on header pins, lying flat.

If anything differs, send the numbers and the footprint gets fixed before the order. Everything else
on the board has been checked against datasheets.

## 1. Bare PCBs: JLCPCB

Upload `pcb/remote-v1-jlcpcb.zip` at jlcpcb.com ("Order now", "Add gerber file"). It detects these settings
from the files; check them:

| Setting | Choice |
|---|---|
| Layers | 2 |
| Size | 30 × 78 mm (detected) |
| Quantity | 5 |
| Thickness | 1.6 mm |
| Surface finish | HASL (with lead) is cheapest; lead-free HASL is fine too |
| Colour | any (green is cheapest and fastest) |
| PCB Assembly | **on** (see below), or off to hand-solder everything |
| Everything else | default |

Cost: about US$2 for 5 boards, plus about A$3 to 5 for Global Standard Direct shipping (est.).

### PCB Assembly (JLCPCB solders the small parts)

Turn on "PCB Assembly" and choose:

| Setting | Choice |
|---|---|
| PCBA Type | Economic |
| Assembly Side | Top Side (every assembled part is on top) |
| PCBA Qty | 2 (or 5; each extra board only adds part cost) |
| Tooling holes | Added by JLCPCB |
| Confirm Parts Placement | Yes (an engineer checks the rotations before soldering) |

Then upload `pcb/jlc-bom.csv` as the BOM and `pcb/jlc-cpl.csv` as the CPL ("Pick and place").

- **JLCPCB solders (22 parts, 10 part types, all in their assembly library and in stock on 22 December
  2026):** the resistors, both LEDs, Q1, the eight buttons, the thumb dial ENC1 and both slide switches SW5
  and SW11. All are Economic-assembly parts. The B3U-1000P button (C231329), the blue LED (C965807), the dial
  (C41430892) and the slide switch (C223853) are Extended parts, which usually carry a small loading fee each.
- In the order's remark box, paste: "ENC1 (SIQ-02FVS3) and SW5/SW11 (K3-1346S) are plastic parts. Please keep
  the reflow peak at or below 245 °C, and no more than 40 s above 230 °C." The dial is a reflow-rated version,
  but its limit (250 °C for 3 s) is close to a normal lead-free peak.
- The dial and the switch levers hang over the board edge. If JLCPCB's review asks for edge rails, accept
  them (a small fee; snap the rails off afterwards).
- **You solder by hand:** only the SuperMini (through-hole header pins) and the battery wires onto the J4
  pads on the back. J2, the JST-PH plug on the back, is optional and left out of assembly so the order stays
  one-sided. With assembly on, you don't need the LCSC order below at all, unless you want J2.
- In the placement preview, check that the LEDs' cathode marks and Q1's pin 1 match the board silk, and that
  the dial and both switch levers point out over the board edge.
  `hardware/remote-v1/tools/jlc.py` fitted each rotation to JLCPCB's own footprints.

## 2. Parts: LCSC

Upload `pcb/lcsc-cart.csv` at lcsc.com, "Upload a BOM". The quantities are already raised to each part's
minimum order. You get enough for one board plus spares, and two of the dial.

| Ref | Part | LCSC | Order | A$ |
|---|---|---|---|---|
| ENC1 | SIQ-02FVS3 thumb dial (one spare) | C41430892 | 2 | 5.57 |
| SW5, SW11 | K3-1346S-L1 slide switch (mode and power) | C223853 | 5 | 1.04 |
| SW1, 2, 4, 6, 7, 8 | B3U-1000P button (D-pad, reset) | C231329 | 10 | 1.81 |
| SW9, SW10 | TS-1187A button (A, B) | C318884 | 20 | 0.61 |
| J2 | JST-PH 2-pin SMD battery plug | C54582899 | 10 | 0.65 |
| Q1 | AO3401A reverse-battery P-MOSFET | C15127 | 5 | 0.61 |
| D1 | red 0603 LED | C2286 | 100 | 1.18 |
| D2 | blue 0603 LED | C965807 | 100 | 0.66 |
| R12, R13, R20–R23 | 1 MΩ 0603 | C22935 | 100 | 0.25 |
| R30 | 2.2 kΩ 0603 | C4190 | 100 | 0.23 |
| R31 | 1 kΩ 0603 | C21190 | 100 | 0.23 |

Parts: about A$12.85, plus about A$10 to 15 shipping (est.).

## 3. Module: AliExpress

| Part | Seller | Link | A$ |
|---|---|---|---|
| nRF52840 SuperMini (nice!nano v2 compatible) | ICBbuy Shop Store | https://www.aliexpress.com/item/1005006019812115.html | 6.93 (6.58 each for 2+), free shipping |

## 4. Battery (optional, later)

Start on the spare 160 mAh 402030 cell. For about a year of use, a 500 mAh cell no longer than 40 mm
keeps the antenna clear:

| Part | Seller | Link | A$ |
|---|---|---|---|
| LiPo 503035, 500 mAh, JST-PH | eBay AU | https://www.ebay.com.au/itm/237199137295 | about 18.50 with postage |

## Total, landed

| | A$ |
|---|---|
| PCBs + shipping | about 6 to 8 |
| LCSC parts + shipping | about 23 to 28 |
| SuperMini | about 7 |
| **Total on the spare cell** | **about 36 to 43** |
| With the 500 mAh cell | about 54 to 61 |

## 5. Case

Open `case/swiper-case-plate.3mf` in Bambu Studio and print it. It holds the top and bottom shells and the
seven button caps, laid out on one plate. `case/PRINT.md` has the settings, and the separate STLs are there too.
The case matches the final board: open notches for both switch levers, guard ribs around the power switch,
a pocket for the USB-C plug, and a 30 × 40 mm battery pocket that stops short of the antenna.

## First build: checks

The full list is under "Open items" in `hardware/REQUIREMENTS.md`.

1. With assembly on, the boards arrive with everything fitted except the SuperMini and the battery.
1. The SuperMini mounts through-hole. Push its 2.54 mm header pins up through the carrier and the module, slide the black plastic spacer off so the module lies flat, then solder both sides and trim the stubs flush. Use the strips that come with it, or any 2.54 mm male header.
2. Before connecting the cell, and before the first USB connection, meter its polarity: JST-PH packs vary. The back silk marks + beside J2 pin 1 and beside the + pad of J4.
3. Make sure the SuperMini has no charge-boost jumper bridged, and that the cell has its own protection board.
4. Run the cell's leads out sideways, not across the antenna end. The J4 solder pads are the better choice for that.
5. Clip any plastic pegs of the dial and switches that stick out of the back, then glue the cell.
6. Charging works only with the power switch ON.
