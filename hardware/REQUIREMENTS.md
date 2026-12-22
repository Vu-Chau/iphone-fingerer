# Swiper remote: hardware requirements

This is the living requirements document for the swiper remote PCB. It is updated and
committed every time a decision changes (owner, 21 December 2026). Commits stay local on
The owner's PC and are not pushed.

Last updated: 21 December 2026.

## What it is for

A small wireless remote that scrolls and swipes an iPhone. The owner hangs the phone overhead
while lying in bed and holds the remote like a TV remote, so the arms can stay stretched
out. It works with TikTok, Instagram and other apps through iOS AssistiveTouch, as the
Windows prototype in `iPhoneButtonRemote/` proved.

## User requirements

| # | Requirement | Source |
|---|---|---|
| U1 | Keep the cost down. | Owner, 21 Dec |
| U2 | Rechargeable battery, charged over USB-C. | Owner, 21 Dec |
| U3 | Low power: ideally about a year per charge. A bigger battery is acceptable. | Owner, 21 Dec |
| U4 | A scroll wheel like a small mouse wheel. Light clicks are fine (owner, 22 Dec): the SIQ-02FVS3 dial has 15 detents a turn. | Owner, 21 and 22 Dec |
| U5 | Small and light enough to hold comfortably while lying in bed. | Owner, 21 Dec |
| U6 | Both a touch strip and the wheel. | Owner, 21 Dec |
| U7 | A 3-position switch: strip only, both, wheel only. | Owner, 21 Dec |
| U8 | The strip and the wheel on opposite sides of the board, not side by side. | Owner, 21 Dec |
| U9 | The wheel at the right edge of the board, turning on its side and poking out of the edge. | Owner, 21 Dec |
| U10 | Four direction buttons (D-pad). | Owner, 21 Dec |
| U11 | Keep A and B as extra custom buttons. A slightly longer board is fine for this. | Owner, 21 Dec |
| U12 | Silkscreen markings for the wheel and the strip, and an aesthetic touch overall. | Owner, 21 Dec |
| U13 | The board sits neatly centred in the drawings. | Owner, 21 Dec |
| U14 | Not tied to ESP32; any chip is fine. | Owner, 21 Dec |
| U15 | Buy every part from LCSC where possible. Weigh performance against cost: pay more only when the performance gain clearly outweighs it; if the gain is small, take the cheaper part. | Owner, 21 Dec |

The owner has a spare 3.7 V 160 mAh LiPo (LJ 402030-160) to use first.

## Design decisions

| Area | Decision | Why |
|---|---|---|
| Chip | nRF52840 SuperMini (nice!nano v2 compatible, QSZNTEC) soldered flat on a carrier board (rev 3, 21 December 2026; rev 2 used the Ebyte E73, rev 1 the Raytac MDBT50Q-1MV2). | The owner chose it: about A$7 on AliExpress, comes with a UF2 bootloader, USB-C, a Li-ion charger and a 3.3 V regulator, so the carrier needs none of them. ESP32-C3 was rejected for battery life. |
| Battery life | About 3 to 4 months on the 160 mAh cell. A 400 to 500 mAh cell (for example a 502535) gives about a year. | Estimate, to be measured on the dev board. |
| Charger | On the SuperMini (charges at about 100 mA). | No charger parts on the carrier. |
| Power path | On the SuperMini. The cell connects to its RAW (B+) pin. | |
| USB | The SuperMini's own USB-C, at the bottom edge of the board. | Charging and firmware updates. |
| Battery level | Read by the SuperMini on P0.04 (AIN2, its own divider; not usable for anything else). | |
| Wheel | SIQ-02FVS3 flat thumb dial (HanElectricity C41430892): 15 clicks a turn, press to click. Knob about 14.4 mm, centre at board (26.0, 31.0), so it overhangs the right edge by about 3.2 mm. The press is wired in parallel with D-pad OK. | The owner chose it 21 December 2026: no printed wheel or axle, low, LCSC stock, US$1.81. |
| Touch strip | Four nested chevron pads at 5 mm pitch, covered by solder mask, sensed by timing: one drive pin (TOUCH_DRV) charges each pad through its own 1 MΩ resistor (R20 to R23) and the pad's pin times how long it takes to rise. | The SuperMini brings out only three analog pins, so the strip uses ordinary GPIO timing (as Arduino's CapacitiveSensor does) instead of the analog front end. |
| Mode switch | K3-1346S-L1 SP3T side slide with a 4 mm lever (was MSK13C02; PAD / ALL / WHL) on one pin: one end position ties it to ground, the other to VDD, the middle leaves it open. Firmware reads it with the pull-up and then the pull-down. | One pin instead of two, no pull-up resistors and no standing current. |
| D-pad | Five Omron B3U-1000P-size buttons (up, down, left, right, OK) in a ring. | U10. Small so the cross fits. Full-size buttons would add about 8 mm of length. |
| A and B | Two full-size TS-1187A buttons below the D-pad, free for custom actions. | U11. |
| LEDs | Red fault LED D1 (2.2 kΩ, about 0.6 mA) and blue status LED D2 (1 kΩ, about 0.4 mA) at the top edge, each driven by a GPIO and off unless firmware lights them. The SuperMini also has a charge LED (lit only while charging) and a user LED on P0.15. | The owner asked for low-power fault LEDs that can be turned off (21 December 2026). |
| Back | Flat for the glued battery: no parts across board y 1 to 50.5. The battery plug J2 (about 5.5 mm tall) and the bare-lead pads J4 sit behind the SuperMini. | The owner glues the cell flat to the back. |
| Battery connection | JST-PH plug J2 and two flat solder pads J4 (+ and −) wired in parallel, both labelled. | The owner's spare 160 mAh cell has bare leads; a 500 mAh cell can still plug in. |
| Firmware loading | Over USB-C: the SuperMini ships with a UF2 bootloader. Double-tap reset (front, between A and B) enters it. No SWD pads on the carrier. | No programmer needed. |
| Clock | As on the SuperMini. | |

## Board

- 30 × 78 mm, 2 layers, 6 mm corner radius, centred on the A4 drawing page.
- Front, top to bottom (rev 3): fault and status LEDs at the top edge, the strip on the left edge with
  its four 1 MΩ resistors, the thumb dial on the right edge, the D-pad, the mode switch on the right
  edge, A, reset and B, then the SuperMini with its USB-C at the bottom edge.
- Back: flat battery zone (y 1 to 50.5) with the SWIPER logo, then the battery plug J2 and the
  bare-lead pads J4 behind the module.
- Silkscreen: part numbers are hidden. The front has a SWIPE frame, SCROLL with arrows, the D-pad ring
  with arrows, MODE with PAD / ALL / WHL, A, B and RST. The back marks + at J2 and + / − at J4 and says rev 3.

## Routing (rev 1)

The owner asked for the board to be routed two ways so they can be compared (21 December 2026):

- **Copy A, `remote-v1-fr.kicad_pcb`:** routed by Freerouting 2.4.1, then reviewed. Two corner
  ground pins of the module were joined by hand. Result: all nets connected, DRC clean apart
  from the USB-C silkscreen note and one starved thermal on the mode-switch placeholder.
- **Copy B, `remote-v1-hand.kicad_pcb`:** routed by my own router (`tools/maze.py`), with the
  USB pair and the CC1 escape joined by hand first. Every signal is connected with no clearance
  errors, but 5 small ground patches (around the module's decoupling capacitors, its corner
  ground pins and the mode switch) do not join the main ground yet. It uses about 250 vias,
  130 of them for ground.
- **Recommendation: copy A.** It is complete and DRC-clean with 69 vias. Copy B would need
  signal traces moved near the module before its ground is whole.
- Rev 2 (below) started from copy A's outline, zones and silkscreen and replaced both copies.

Rules used for both:

| Rule | Value | Why |
|---|---|---|
| Signal traces | 0.2 mm, 0.2 mm clearance | Standard 2-layer fab |
| Power class (VBUS, VBAT, VSYS, VDD, DCCH, GND) | 0.3 mm, 0.6/0.3 mm vias | Charge current is about 150 mA. 0.4 mm could not leave the module's 0.8 mm pin pitch. |
| USB class (USB_DP, USB_DN) | 0.25 mm | Full-speed USB tolerates the long run up the right edge. |
| Minimum trace | 0.127 mm | Allows Freerouting's neck-downs at fine-pitch pads. JLCPCB's 2-layer minimum. |
| Antenna keep-out | No copper in the top 5 mm of the board, both layers | Keeps the module's antenna clear. |
| Touch keep-out | No ground pour under or around the touch strip | Ground there would swamp the finger's signal. |
| Ground pour | Both layers, below the antenna keep-out. Surface-mount pads connect solid, through-hole pads with spokes. | Return path and shielding. Solid pads keep the small capacitor grounds joined. |

The USB protection chip (U4) sits to the right of USB-C so D+ and D- run up the right edge,
and the CC resistors sit on the left.

Freerouting is the official v2.4.1 Windows release (GitHub, SHA-256 checked), unpacked
without installing. Adom's own installer for it failed with a Windows installer error.
Copy B's steps: `tools/geom.py` (KiCad's python) dumps the copper, `tools/maze.py` routes it,
`tools/place.py` writes the tracks, then `tools/pour.py`, DRC, `tools/prune.py` to drop
dangling stitching vias, and `tools/islands.py` to find unjoined ground.

Copy A's steps: `tools/specctra.py export`, Freerouting, `tools/specctra.py import`,
`tools/pour.py`, then `kicad-cli pcb drc --refill-zones`.

## Rev 3: SuperMini carrier (21 December 2026)

The owner switched to the nRF52840 SuperMini (AliExpress 1005006019812115, nice!nano v2 compatible). The
board is now a carrier: the module is soldered flat at the bottom with its USB-C at the bottom edge,
and the controls sit above it. The E73, USB-C, charger, power path, regulator parts and SWD pads are gone.

- **Module footprint:** `remote-v1:nRF52840_SuperMini_SMD` (the name is kept from the first version), 24
  **plated through-holes** (1.0 mm drill, 1.7 mm pad), 2.54 mm pitch, rows 15.24 mm apart. The owner pointed out on
  22 December 2026 that the SuperMini has plain plated through-holes, not castellated edges (the listing
  photos confirm it), so the flat SMD pads were replaced. **Mounting:** push 2.54 mm header pins (the strips
  that come with the module) up through the carrier and the module, slide the plastic spacer off so the
  module sits flat on the carrier, solder both sides, and trim the stubs flush on the back and on top of the
  module. The pins sit at y 46 to 74, below the cell, which ends by y 42. The module stays flat, so its height
  and the case are unchanged.
- **JLCPCB assembly (22 December 2026):** The owner has JLCPCB assembly free and few soldering tools, so JLCPCB
  solders every top-side part: R12, R13, R20 to R23, R30, R31, D1, D2, Q1, SW1, SW2, SW4 to SW11 and the dial
  ENC1 (22 parts, 10 types, all in JLCPCB's assembly library and in stock). This keeps the same dial and
  slide switches, so feel and height are unchanged, instead of swapping to through-hole parts. Q1 moved from
  the back to the top at (3, 48.5), rotated 90, beside the power switch, so every assembled part is on one
  side. The owner hand-solders only the SuperMini (through-hole) and the battery wires on the J4 pads; J2 is
  optional. `tools/jlc.py` writes `jlc-bom.csv` and `jlc-cpl.csv`. It fits each part's rotation and centre
  to JLCPCB's own (LCSC/EasyEDA) footprint, holes included, from saved copies in `tools/easyeda/`. The red
  LED's and the slide switch's library pin numbers are mapped to ours (the LED numbers its anode 1; the
  switch numbers from the other end). If JLCPCB asks for edge rails because the dial and levers overhang,
  accept them.
- **Reflow heat check (22 December 2026):** the dial's datasheet (LCSC C41430892) marks the "3" suffix as the
  reflow-soldering version, rated for a 250 °C peak for 3 s at most, 40 s at most above 230 °C and preheat
  at 150 to 180 °C for up to 120 s; hand soldering is 250 °C for 3 s. A normal lead-free profile peaks at
  about 235 to 250 °C, so it fits with little margin. The K3-1346S sheet gives no heat rating; its base is
  LCP, a reflow-grade plastic, and the part is in JLCPCB's SMT library. The order carries a remark asking for
  a gentle peak.
  Order with Economic PCBA, top side, tooling holes added by JLCPCB, and placement confirmation on.
  Pinout from nicekeyboards.com (nice!nano v2). The 18 × 33 mm outline and the pin rows' offset from the
  USB end follow the Pro Micro form factor: **measure the real board before ordering the PCB.**
- **Placement (board mm, top-left origin):** module centre (15, 60.2), USB end at the bottom edge,
  antenna end at y 45. Touch strip x 0.6 to 5.9, y 4.2 to 26; dial centre (26.5, 13), knob overhanging the right edge by 3.7 mm (moved 0.5 mm out on 21 December 2026 so it stands proud without an O-ring; its rim-side tab pads are trimmed to keep 0.5 mm copper-to-edge, and its base reaches 0.35 mm past the edge); D-pad centre
  (15, 29); mode switch SW5 (30, 29.3) and power switch SW11 (0, 62) (see "Switches" below); A (8, 39), B (22, 39), reset (15, 39.6); LEDs D1 (11.5, 3.6) and D2
  (14.6, 3.6). Back: J2 (15, 56), opening toward the cell; J4 pads at (12.75 and 17.25, 64.5), + at x 12.75 (the silk was wrong until the 21 December review).
- **Antenna:** no copper on either layer at x 9.6 to 20.4, y 41.8 to 51.5 (rule area). The glued cell
  must end by y 42, so a cell **no longer than 40 mm**: the 403048 (48 mm) would sit behind the antenna and
  detune it, so the 500 mAh choice is now the 503035 (5 × 30 × 35 mm). The owner's spare 402030 fits.
- **Result:** every net routed, DRC 0 violations and 0 unconnected; schematic net check clean.

| Net | SuperMini pin | nRF pin |
|---|---|---|
| BTN_OK (dial press too) | 5 | P0.17 |
| BTN_DOWN / BTN_UP / BTN_RIGHT / BTN_B | 6 / 7 / 8 / 9 | P0.20 / P0.22 / P0.24 / P1.00 |
| MODE / ENC_B / ENC_A | 10 / 11 / 12 | P0.11 / P1.04 / P1.06 |
| BTN_A / BTN_LEFT | 13 / 14 | P0.09 / P0.10 (NFC pins: set UICR NFCPINS to GPIO) |
| TOUCH4 / TOUCH3 / TOUCH2 / TOUCH1 | 15 / 16 / 17 / 18 | P1.11 / P1.13 / P1.15 / P0.02 |
| TOUCH_DRV | 19 | P0.29 |
| LED_FAULT / LED_STATUS | 20 / 1 | P0.31 / P0.06 |
| VCC (3.3 V) / RST / GND / RAW (battery +) | 21 / 22 / 3, 4, 23 / 24 | |
| Spare | 2 | P0.08 |

VCC is the SuperMini's switched 3.3 V (P0.13 turns it off): keep it on, because the dial pull-ups
and the mode switch use it.

### Pre-order review (21 December 2026)

The owner asked for independent expert reviews before ordering. Four separate reviewers checked the power path
and pinout, the layout and JLCPCB manufacturability, every footprint against its datasheet, and the
mechanics and case fit. Fixed on the board:

- **J4 battery + and − silk were swapped** (pad 1 = + is at x 12.75). Fixed.
- **Dial footprint came from the wrong library entry** (C2925423 instead of the ordered C41430892): its
  locating holes were 0.8 mm instead of 1.6 mm and it had four tabs the part doesn't have. Rebuilt
  from C41430892: four signal pads, two mounting tabs at the knob end (grounded), two 1.6 mm holes.
- **Slide switch pegs were mirrored** and 0.25 mm off. Moved to the maker's positions; the lever now
  stands the full 4 mm proud.
- **Reverse-battery guard added:** Q1 AO3401A P-MOSFET (LCSC C15127; on top since 22 December) between the cell
  (VCELL) and the power switch (VSW), gate to ground. A backwards cell does nothing while USB is unplugged;
  charging still works. With USB in and the switch on, the charger could still drive a reversed cell, so
  meter the cell before the first USB connection.
- **Antenna keep-out** extended 2.5 mm toward the controls, a back-silk line marks where the cell must end
  (y 41.3), and about 30 ground stitching vias added
  (`tools/stitch.py`, at least 5.5 mm apart) so the pour has no long unstitched fingers.
- **Module pads:** first extended for an iron, then replaced on 22 December by plated through-holes (see the
  Rev 3 module bullet).
- **Thermal spokes** on all ground pads (easier hand soldering); VCELL and VSW moved to the Power class;
  library silk widened to 0.15 mm.

Checked and fine: the pinout against the nice!nano v2, NFC pins, touch timing, encoder and LED values,
JLCPCB limits (tracks, vias, holes, edge clearance), the flat back under the cell, and part clearances.

### Switches: bigger levers and a power switch (owner, 21 December 2026)

The owner found the MSK13C02 too small and asked for an on/off switch. Both switches are now the
**K3-1346S-L1** (Korean Hroparts, LCSC C223853, US$0.14, 685 in stock): SP3T side slide, body
13 × 3.5 × 3.4 mm, lever 1.5 × 1.5 mm sticking 4 mm out from the body face, 2 mm a step (4 mm end to
end), lever centre about 2.3 mm above the board. Footprint pad 2 sits on the common leg (the leg beside
the 4 mm gap on the +5 mm peg's side in the maker's drawing; LCSC's own numbering calls it pin 3), and the
lever joins it to pad 1, 3 or 4. The footprint origin is the centre of the lever-side body face, which sits on the board edge.

- **Mode, SW5 at (30, 29.3):** right edge below the dial; lever out to the right. Pin 2 = MODE, pin 1 =
  GND, pin 4 = VCC, pin 3 open (middle = ALL). Silk "PAD ALL WHL" beside it.
- **Power, SW11 at (0, 62), rotated 180:** left edge beside the module; lever out to the left. The cell
  (J2/J4 +, net VCELL) goes to pins 3 and 4, and pin 2 feeds the SuperMini's RAW (VBAT). Slid to the
  pin-1 end (toward the USB end) it is **off**; the other two positions are on. Silk "ON" above, "OFF" below.
  Check the direction with a meter on the first board.
- **Charging is cut while the switch is off**, because the SuperMini's charger feeds the cell through RAW.
  Switch on to charge. This is how the nice!nano documents its own power switch.

## Rev 2: E73 module and thumb dial (21 December 2026, superseded by rev 3)

The owner approved switching to the Ebyte E73-2G4M08S1C and the SIQ-02FVS3 dial. `remote-v1.kicad_pcb`
is now the rev 2 board; the rev 1 copies (`-fr`, `-hand`) are in git history.

- **Module:** 13 × 18 mm, board (8.5 to 21.5, 1 to 19), antenna at the top edge. Only its
  castellated edge pads are used, plus inner ground pad 24, so it can be hand-soldered (pad 24
  is optional). XL1/XL2 (P0.00, P0.01) are left free for a 32 kHz crystal later.
- **Routing:** `tools/route.sh` rebuilds the board from copy A's outline and zones
  (`tools/rebuild.py`), dresses it, hands ground to Freerouting as a normal net (`tools/nopour.py`)
  so every ground pad gets a real trace, then pours and joins ground islands. Result: every net
  connected, 0 unconnected, DRC clean apart from the two USB-C silkscreen-at-edge notes.
- **Antenna keep-out:** no tracks or vias above board y 4.4; the pour starts at y 5.
- **Footprints:** `tools/fpgen.py` draws the E73, the dial and the MSK13C02 from the
  JLCEDA/EasyEDA library pad data. `tools/symgen.py` writes their symbols to `remote-v1.kicad_sym`.

### Rev 2 back side (21 December 2026, superseded by rev 3)

- Battery zone on the back: board y 20.2 to 69.8, full width (49.6 mm for a 48 mm cell), enforced
  by the "Battery zone" rule area in `tools/pour.py`. Only traces, tented vias and silkscreen are there.
- Under the module (back, y 6 to 20): SWD pads J3 at the left edge, bare-lead pads J4 (+ nearer the
  cell), the charger row (C1, U2, R3, C2), plug J2 opening toward the cell, then Q1, D3, R5.
- Front: R12/R13 left of the mode switch at y 40.2, reset SW4 between A and B at (15, 57).
- `remote-v1.step` is the exported board for the case.

### Rev 2 design review (the owner asked, 21 December 2026; the decoupling, charger and USB rows no longer apply in rev 3, where the SuperMini carries them)

| Check | Finding | Action |
|---|---|---|
| Module decoupling | VDDH 4.7 µF (C3), VBUS 4.7 µF (C6), DCCH → 10 µH (L1) → VDD with 4.7 µF (C4) and 100 nF (C5): the nRF52840 high-voltage reference values. Rev 2 turns C3 to C6 so their ground ends face the main pour. | Done. Confirm in the E73 datasheet that it has no inductor of its own on DCCH; if it does, fit 0 Ω for L1. |
| Charger | MCP73831 input 4.7 µF (C1) and output 4.7 µF (C2), as its datasheet asks. | None. |
| USB D+/D- | Full-speed USB (12 Mb/s). D+ 74.9 mm, D- 83.2 mm (8 mm apart, about 0.05 ns: under 0.1% of a bit). 90 Ω pairs are needed for high-speed USB; on a 1.6 mm two-layer board they would need about 1 mm wide traces. ESD array U4 sits at the connector. | None for this speed. A 4-layer board would be needed for true 90 Ω. |
| Charger heat | At 150 mA the MCP73831 drops at most 5 V − 3.0 V = 2 V, so 0.3 W, falling to about 0.2 W for most of the charge. That warms a SOT-23-5 by roughly 45 to 70 °C, and the chip throttles its own current if it gets hot. Its ground pin joins the pour solid. | Keep R3 at 6.8 kΩ (do not raise the current). |
| Battery safety | Use a cell with its own protection board (over-charge, over-discharge, short). The charger stops at 4.2 V. Generic JST-PH cells disagree on polarity, and a reversed plug would damage the charger. | Silkscreen marks + at J2 pin 1 and + and − at J4; check the cell's red wire goes to +. The cell is glued over flat copper only, with a Kapton layer under it; the charger sits under the module, away from the cell. |

## Wheel height and button clearance (21 December 2026, settled by rev 2)

The owner found the side wheel too tall and too close to the buttons. With the PEC11R upright
encoder (15 mm shaft), the 20 mm wheel sits about 15 to 20 mm above the board. Seen from above,
the wheel covers board x 12 to 30 and y 20.5 to 40.5. That leaves it about 1 mm from the D-pad
UP button (y 41.75) and over the mode switch (y 41.5), so a thumb on UP or the switch meets the
wheel's rim.

Options:

| Option | Height | Feel | Stock | Cost to the design |
|---|---|---|---|---|
| A. Flat edge thumbwheel: Alps EC05E1220401 (C116648), a 5 mm SMD hollow-shaft encoder with a thin 12 to 14 mm wheel lying flat, its rim 2 to 3 mm past the right edge | a few mm (drawing to confirm) | 12 light detents (1.6 mN·m), not fully smooth | 7337 at JLCPCB, about US$1 | New footprint, small wheel part |
| B. Smooth magnetic wheel: a free-spinning flat wheel with a magnet on a pin, read by a magnetic sensor under it | about 3 mm | Fully smooth, no wear | Sensors in stock | Custom wheel and pin; most sensors draw milliamps, so battery life needs duty cycling |
| C. Mouse-style upright wheel half sunk in an edge notch, on a right-angle encoder | about 5 to 6 mm | Smooth right-angle encoders (PEC09 "F-N") are not in stock; in-stock ones click | Low | Notch and new footprint |
| D. Keep PEC11R with a short knob | 10 mm or more | Smooth | 42 in stock | Still tall and over the buttons |

Recommended: A, moved so the wheel's edge is at least 5 mm from every button, unless the light
detents are a deal-breaker, in which case B.

### Smooth wheel and 500 mAh battery (21 December 2026)

The owner wants a smooth, rubber-tyred wheel and asked about option B and a 500 mAh cell.

- **Short-shaft smooth encoders are not in stock.** Bourns PEC11L (short shaft, C143799, 1445 in
  stock) only comes with detents in stock; the smooth PEC11R has a 15 mm minimum shaft. A rubber
  tyre softens the grip but does not remove detents. A mechanical encoder can also rest with a
  contact closed, which drains current through its pull-up unless the firmware works around it.
- **Option B sensor: TI TMAG5273A1QDBVR** (C3716049, 19,615 at JLCPCB, about US$3.34, SOT-23-6,
  I2C, 1.7 to 3.6 V). From its datasheet (SLYS045B): 5 nA asleep, 2.3 mA while measuring, and a
  wake-up-and-sleep mode that checks the field on its own at 1 ms to 20 s intervals (about 1.2 µA
  at 5 s, roughly 156 to 240 µA at 1 ms) and raises an interrupt when the field crosses a threshold.
- **Plan for B:** a flat 3D-printed wheel with a silicone O-ring tyre and a small diametric
  magnet (about 6 × 2 mm) in its hub, spinning on a 2 mm pin through the board. The sensor sits
  under the hub. The rim sticks 2 to 3 mm past the right edge, about 3 to 4 mm above the board.
- **Power with B (estimate):** sensor checks the wheel about 10 to 20 times a second while idle
  (about 2 to 5 µA) and wakes the nRF on movement; while scrolling it reads about 200 times a
  second (about 50 µA). That adds roughly 0.1 mAh a day against the existing budget of about
  1.5 mAh a day, so under 10% off battery life. The first few degrees of a flick from rest may
  be missed until the interrupt fires.
- **Battery:** a 500 mAh cell gives about 9 to 11 months with B (3 to 4 months on 160 mAh,
  scaled). In stock: Core Electronics CE06793, 500 mAh LiPo with protection, 6.7 × 25 × 40 mm,
  3-pin JST-PH (the third pin is a thermistor), AU$6.70. It needs a 3-pin PH connector for J2
  (polarity checked against the cell before plugging in) and R3 changed to 2.2 kΩ. It is 2.7 mm
  thicker than the 160 mAh cell, so the case grows by that much.
- **Recommendation:** B with the 500 mAh cell, pending the owner's confirmation.

### Main chip options (checked at JLCPCB/LCSC, 21 December 2026)

| Option | Where | Price each (1 pc) | Stock | Trade-offs |
|---|---|---|---|---|
| Raytac MDBT50Q-1MV2 (current) | LCSC "other suppliers" (3 to 5 days) or JLCPCB pre-order (about 8 days) | about US$17 to 21 | 0 in LCSC's own stock; 360 at other suppliers | No redraw |
| **Ebyte E73-2G4M08S1C**, nRF52840, PCB antenna, 18 × 13 mm | LCSC/JLCPCB C356849 | US$7.75 | 258 | Same chip, keeps native USB; new footprint and re-route |
| Ebyte E73-2G4M08S1CX, as above with an IPEX antenna socket | C2764963 | US$6.34 | 434 | Needs a separate antenna and cable; poor fit for a small remote |
| Ebyte E73-2G4M04S1B, nRF52832, 28.7 × 17.5 mm | C411306 | US$6.74 | 286 | No USB, so firmware updates only over SWD or Bluetooth; larger and not cheaper |
| Bare nRF52840-QIAA (aQFN-73, 7 × 7 mm) | C190794 | US$6.66 | 35,072 | Plus crystals, RF matching and an antenna to design and tune; no module certification; very fine-pitch package |
| Bare nRF52833-QDAA (QFN-40) | C2895249 | US$6.34 | 16,259 | Same RF work as above; keeps USB, less memory |
| Bare nRF52832-QFAA (QFN-48) | C77540 | US$5.07 | 11,360 | Same RF work, and no USB |
| Holyiot, Minew, Fanstel nRF52840 modules | not stocked at LCSC/JLCPCB (Minew MS88SF3 C20416747 shows 0) | n/a | 0 | n/a |

Recommendation: the Ebyte E73-2G4M08S1C. It is the cheapest in-stock nRF52840 module, about
US$10 cheaper than the Raytac, and a bare chip saves under US$1 while adding RF design work.
Its datasheet must be checked during the redraw for the battery (high-voltage) input and USB pins.

### Wheel and battery sourcing

- LCSC sells no LiPo cells (its rechargeable battery category holds only large lead-acid packs),
  no magnets and no O-rings. These come from elsewhere, choosing on value as in U15.
- **Battery:** a generic 503035 cell (5 × 30 × 35 mm, about 500 mAh) with a protection board and
  a 2-pin JST-PH lead. It matches the 30 mm board width, keeps the 2-pin connector and is thinner
  than the 6.7 mm Core Electronics cell. Retail listings run from about €3.40 (Laskakit,
  excluding VAT) upward; marketplace listings are often cheaper. A 403040 (4 × 30 × 40 mm, about
  500 mAh) is thinner still if the case length allows. Check the plug polarity on arrival.
- **Wheel parts:** a 6 × 2 mm diametrically magnetised NdFeB disc, a small silicone or
  nitrile O-ring for the tyre, and a 2 mm steel pin, from a marketplace seller. The wheel hub
  is 3D printed.

### BOM and cost (rev 3, 21 December 2026)

`tools/bom.py` writes `remote-v1/bom.csv` (every part, seller, order quantity, unit price, stock and
A$ line total) and `remote-v1/lcsc-cart.csv` (upload at lcsc.com, "Upload a BOM") from the schematic
source. It stops if a schematic part has no price entry. **Rerun it and commit the result with every
design change** (owner, 21 December 2026). Prices are from the sellers' pages on 21 December 2026, at A$1 = US$0.65.

| Item | Seller | Cost (A$) |
|---|---|---|
| SuperMini nRF52840 | AliExpress, ICBbuy Shop Store | 6.93 listed (the owner has a cheaper deal), free shipping |
| Dial (2, one spare), 5 slide switches, buttons, plug, LEDs, resistors, P-FET at minimum order quantities | LCSC | 12.85 |
| LCSC shipping | LCSC | about 10 to 15 (est.) |
| 5 bare PCBs | JLCPCB | about 3, plus about 3 to 5 shipping (est.) |
| **Total, on the spare 160 mAh cell** | | **about 36 to 43** |
| 500 mAh 503035 cell, JST-PH (later; no longer than 40 mm, for the antenna) | eBay AU | about 18.50 with postage |
| **Total with the 500 mAh cell** | | **about 54 to 61** |

The first board is hand-soldered (JLCPCB assembly fees alone would pass A$50).

## Manufacturing at JLCPCB

The board is checked against JLCPCB's limits for a 2-layer, 1 oz board at standard price
(jlcpcb.com/capabilities/pcb-capabilities, read 21 December 2026). The limits are in each
board's setup (`.kicad_pro`) and in `remote-v1*.kicad_dru` for the rules the setup cannot hold.

| Rule | JLCPCB limit | This board |
|---|---|---|
| Track width and gap | 0.10 mm | 0.2 mm signals, 0.3 mm power, 0.127 mm only at Freerouting neck-downs |
| Via | 0.15 mm hole, 0.25 mm pad; 0.3 mm hole avoids the small-via surcharge | 0.3 mm hole, 0.6 mm pad |
| Copper to board edge | 0.2 mm | 0.5 mm |
| Plated hole to track | 0.28 mm | 0.28 mm rule |
| Via hole to track, NPTH to track | 0.2 mm | 0.2 mm rule |
| SMD pad to pad, other nets | 0.15 mm | 0.15 mm rule |
| Plated annular ring | 0.18 mm minimum | 0.18 mm rule |
| Silkscreen | text at least 1.0 mm high, lines 0.15 mm, 0.15 mm from pads | `tools/dress.py` labels at 1.0 mm |

Copy A passes with these rules: 0 errors and 0 unconnected. The only notes left are the
USB-C outline crossing the board edge, which is how that connector mounts. The mode switch's
ground pad joins the pour solid to avoid a one-spoke thermal.

Parts are tracked in `remote-v1/bom.csv` (see "BOM and cost"). Every LCSC part is in stock on
21 December 2026; the SuperMini comes from AliExpress.

## Case

The owner asked for a 3D-printable case on 21 December 2026: comfortable in one hand while lying in
bed, good-looking, printed in PETG or PLA, two shells with openings for every control.
Redone the same day for each board change; it now fits rev 3, the carrier for an nRF52840
SuperMini (commit 93c4428).

| Area | Decision | Why |
|---|---|---|
| Tool | FreeCAD 26.3 with the KiCad StepUp workbench, driven by a Python script (`case/swiper_case.py`) | Free, parametric, industrial-style CAD that the owner can open and edit, and it reads KiCad's STEP directly. Chosen over CadQuery for the live, clickable model. |
| Source of sizes | Every dimension is a named cell in the `Params` sheet of `case/swiper-case.FCStd`. Change a cell, run the script, and the whole case rebuilds. | Easy to adjust after a test print. |
| Board reference | `remote-v1.kicad_pcb` exported by `kicad-cli pcb export step --user-origin 133.5x144mm` to `case/board/remote-v2.step` (origin at the board's bottom-left corner). Since commit 5577edb it includes the dial (LCSC's model), the MSK13C02 and a SuperMini stand-in; only the A/B buttons and the JST socket still use the case's own stand-in blocks. | The case is checked against the real parts. |
| Size | 34.2 × 82.2 × 17.5 mm. Outer corners 4 mm radius. | Board 30 × 78 mm, 0.3 mm gap, 1.8 mm walls. The 6.7 mm battery pocket and the 4.9 mm deck height set the depth. The corners are tighter than the board's 6 mm so a square 30 mm cell fits at the antenna end. |
| Split | Two shells meeting at the board's top surface. The bottom shell has a 1.6 mm lip with snap bumps; the top shell has a matching rebate. No screws. | The board has no mounting holes. It is clamped between eight posts in the top shell and ledges in the bottom shell. |
| Deck | Underside 4.9 mm above the carrier, 1.4 mm thick. | The SuperMini model is 4.45 mm tall with its USB-C and the dial 4.0 mm. The 0.45 mm clearance allows for the deck sagging up to about 0.3 mm where it bridges the cavity in printing; 0.25 mm (tried at 17.3 mm) was too tight for FDM. Recheck when the SuperMini is measured. |
| SuperMini | USB-C opening (9.6 × 3.8 mm) in the bottom end wall at x 15, centred 2.85 mm above the carrier. A thin window (0.6 mm of plastic, 12 × 14 mm, board y 58 to 72) in the top over the module, so its own charge and user LEDs glow through. | The module's USB-C is flush with the board's bottom edge. The LED positions on the module are not known, so the window is large and adjustable (`win_y0`, `win_y1`). |
| Dial | Window in the right wall around the SIQ-02FVS3 knob (14.38 mm, 2.3 mm thick, 1.7 to 4.0 mm above the board, centre (26.5, 13), moved 0.5 mm out in board commit cf31125), open from 0.7 to 4.4 mm, in a 1.5 mm thumb recess. The knob can wear a rubber tyre up to 1.5 mm thick: a silicone O-ring, 13 mm inside diameter × 1.5 mm, stretched about 10% over the rim, or a TPU 95A band printed on the same printer. The window leaves 0.4 mm around the tyre. Bare, the knob stands 1.6 mm proud of the side wall and 3.1 mm proud of the recess; with the tyre, 3.1 and 4.6 mm. A pocket in the wall clears the dial's 1.7 mm base, which reaches 0.35 mm past the board edge. | The bare knob is hard plastic; the tyre gives a soft, grippy feel (owner, 21 Dec). The tyre is 1.5 mm or less radially and narrower than the 2.3 mm knob, so only the window radius changes (`dial_tyre`; 0 for no tyre). Sizes from LCSC's 3D model, which shows a plain 2.3 mm wide rim with no groove, so an O-ring is held only by its stretch and may need a drop of glue; check the real rim. |
| Touch strip | Straight-walled groove 6.5 mm wide (to board x 6.2) and 5.5 mm deep, open to the left edge and out through the top end, running from the top of the case to board y 33.5, just above the A button, where a straight 1 mm wall closes it. 0.8 mm of plastic over the pads, touching the board. A solid wall about 1 mm thick rises from the floor to the deck, so the groove never opens into the case. An engraved border (0.6 mm wide, 0.2 mm deep, rounded corners) on the groove floor marks the touch area, board x -0.3 to 5.6, y 4 to 26.3. | The pads are sensed through the plastic, so they need a thin skin with no air gap; a flat top would put 6 mm of plastic over them. Straight walls and the full length are for finger comfort (owner, 21 Dec); the pads only cover y 4.2 to 25.7. The border prints as a recess in the floor's top layer; where it crosses the pads it only thins the skin to 0.6 mm. A fully flat top would need copper-tape pads under the deck instead. |
| Buttons | Seven printed caps with flanges under the deck: the D-pad around (15, 29), A at (8, 39) and B at (22, 39). They stand 1.2 mm above the deck. | The B3U and TS-1187A switches sit too low to reach through the deck. |
| Labels | Engraved into the top, 0.4 mm deep, Arial Bold: "A" and "B" (3 mm cap height) 6 mm below their buttons; WHL (toward the dial) and PAD (toward the USB) at the ends of the mode-switch travel, right-aligned near the right edge; ON and OFF (OFF at the USB end) by the power switch near the left edge (2.2 mm cap height); a 3.4 mm charge bolt by the USB-C end at (15, 75). The touch-strip border is the only mark in the groove. The middle mode position (ALL) is unlabelled. | The owner wants engraving (21 Dec). Strokes stay over 0.4 mm at these sizes, and 0.4 mm deep prints cleanly on the top surface; no text on the thin touch skin. The switch ends follow the board silk "PAD ALL WHL"; check the direction on the first board. |
| Reset | 1.6 mm pin hole in the deck over the reset button at (15, 39.6), for the double-tap bootloader reset. | A hole avoids accidental resets; a nub between A and B would be pressed by mistake. |
| Status LEDs | 1.6 mm light holes over red D1 (11.5, 3.6) and blue D2 (14.6, 3.6). | |
| Switches | Two K3-1346S-L1 side slides. Their 1.5 mm levers stick out 1.9 mm past the walls, 1.55 to 3.05 mm above the board. Each sits in a 6.3 mm notch (4 mm travel plus the lever, 0.4 mm clearance each side) that is open down to the split, so the top shell drops on over the lever. Mode switch SW5 is in the right wall at board y 29.3, power switch SW11 in the left wall at y 62. Two guard ribs, 1.2 mm wide and 2 mm proud, flank the power lever (y 57.6 to 58.8 and 65.2 to 66.4). A 2.5 × 8 mm boss over each switch body holds it 0.2 mm above. The left post at y 60 moved to y 51.5 to clear SW11. | Board commits 7e22010 and e7604fb. The ribs stop the power switch being knocked in a pocket. |
| Battery | Pocket 30 × 40 × 6.7 mm (plus 0.3 mm swell), board y 1 to 41, 1.0 mm under the flat back, with a 4 mm rib across the floor at its USB end (gaps either side of J2 for the leads). It takes any cell up to 30 × 40 × 6.7 mm: the 503035, the spare 402030 and the Core Electronics PiJuice 500 mAh (25 × 40 × 6.7). The cell must end by board y 42 (back silk line at 41.3) for antenna clearance, so the 403048 is out. Cells are soldered to J4 and their leads run past J2. Foam fills the space around and under smaller cells; put Kapton or foam on the back first. | Owner, 21 December 2026: flexible battery choice, solder rather than plug. Board commit e7604fb limits the cell length for the antenna. |
| Review fixes (21 Dec) | Cap flanges sit 0.4 mm below the deck (`flange_gap`), so a sagging deck can't hold a switch down. Flanges are 0.4 mm wide, so neighbouring D-pad caps don't touch. Two 1.2 mm ribs hang 2.5 mm under the deck at board x 4.6 and 25.4, cutting the printed bridge to under 20 mm. Five 0.4 mm snap bumps sit clear of every opening: left at y 45 and 72, right at y 40 and 60, plus one on the antenna-end wall. A 3 × 0.6 mm pry notch is on the USB end. Crush ribs, 0.25 mm proud, locate the board: two per side and one stop at the antenna end. USB-C plug pocket: 12.6 × 7 mm with R3 corners, leaving 0.3 mm in front of the receptacle and opening through the top edge. The thumb recess is no wider than the window and also cuts the lip. A ledge under the dial overhang reaches 1.3 mm above the board. A 4 mm rib across the pocket floor stops the cell before J2. | Independent mechanical review of the case, plus the board thread's review. |
| Printing | Bambu Lab P1S/P2S, 0.4 mm nozzle, PLA or PETG, 0.2 mm layers (0.16 for a finer top), 3 walls, 15% infill, no supports, elephant-foot compensation 0.1 mm, 4 mm brim on the caps. Print files are in `production/case/` (PRINT.md). Top shell on its open face, so the 0.8 mm touch skin is the first layers on the plate and the deck bridges above; bottom shell on its floor; caps upside down. | Every face either sits on the plate, bridges, or slopes at 45° or steeper; the window over the dial and the USB-C opening are short bridges. |
| FDM tolerances | Lip to rebate 0.2 mm per side; caps 0.25 mm per side in their holes; board 0.3 mm from the walls; dial window 0.4 mm around the knob. Thinnest parts: lip 0.8 mm and the wall outside the rebate 0.8 mm (two lines each), touch skin 0.8 mm (four layers), LED window skin 0.6 mm (three layers), webs between D-pad holes 0.8 mm. Reset and LED holes 1.6 mm (print about 1.4 mm; a paperclip is 1 mm). Snap bumps 0.3 mm. | Typical FDM accuracy is ±0.1 to 0.2 mm. If the shells are too tight, set `fit` to 0.25; if caps stick, raise `cap_clr`. PLA snaps are stiffer than PETG: if they crack, set `snap` to 0.2. |

Live editing: The owner keeps one FreeCAD window open (owner, 21 December 2026: no closing and reopening).
`case/live_link.py`, run once inside FreeCAD, lets Claude rebuild the case in that window. With
`SWIPER_STEP_SECONDS` set, the build pauses after each feature so it can be watched, and
`SWIPER_FRESH=1` starts from a blank document (the owner asked for about 3 seconds per step).
`SWIPER_KEEP=1` keeps edited Params values through a fresh rebuild.

Files: `case/swiper_case.py` (the model), `case/swiper-case.FCStd` (open in FreeCAD),
`case/stl/` (ready to slice), `case/swiper-case.step`, `case/renders/`, and
`case/render_views.py` (saves the renders from the open FreeCAD window). The script reports any
board part that touches the case; rev 2 has none.

Things the case check found: nothing on the rev 3 board touches the case, checked against the
full 3D models of commit 5577edb. The SuperMini's model is still an estimate; measure it before
printing.

## Firmware notes

- Buttons use the nRF's internal pull-ups and pull to ground.
- Pins: see the Rev 3 table. Touch: drive TOUCH_DRV high and time each TOUCHn rising through its 1 MΩ
  (GPIOTE + TIMER capture), then discharge; a finger adds a few pF and lengthens the time.
- LEDs: drive LED_FAULT / LED_STATUS high to light them; leave them low otherwise.
- Mode switch: read MODE with the pull-up on, then the pull-down on. Low both times = one end,
  high both times = the other end, following the pull = middle (ALL). Map which end is PAD on
  the first board.
- Mode switch: sample it briefly, then turn off both pulls and disconnect the input until the next poll.
  Left on, the pull-up draws about 250 µA at one end.
- Never turn the SuperMini's external power (P0.13 / VCC) off: the dial pull-ups and the mode switch use it.
- Send the wheel and strip as pointer drags, not wheel counts, as the prototype found.

## Open items

Before the first power-up:

- Check the cell's polarity with a meter before plugging or soldering it (JST-PH packs vary). Q1
  protects the board, but a reversed cell won't run it.
- Fit the header pins with the plastic spacer removed so the module sits flat, and trim the stubs flush
  on the back (they sit below the cell area, but keep the back smooth).
- Make sure no charge-boost jumper is bridged on the SuperMini (100 mA default suits the switch and cell),
  and that the cell has its own protection board (the module has no low-voltage cut-off).
- Run the cell's leads out sideways (x below 9.6 or above 20.4), not across the antenna end (y 41.8 to
  51.5). The JST plug J2 opens toward the cell, so its plug and leads sit near the antenna: prefer the J4
  pads with side-dressed leads, and test the range with the cell fitted.
- Check that the dial's and switches' plastic pegs don't stick out of the back; clip them flush before
  gluing the cell.

Still open:

- Measure the SuperMini when it arrives (outline, pin rows' distance from the USB end, height) and
  adjust `remote-v1.pretty/nRF52840_SuperMini_SMD.kicad_mod` before ordering the PCB.
- Check whether this SuperMini has an always-on power LED; if so, remove its resistor to save battery.
- Test the touch-strip timing and BLE range with the cell glued behind the antenna end.
- Case: find where the SuperMini's LEDs sit and shrink the thin window to match; print a test and check the fit.

## How the design files are made

- `remote-v1/tools/remote-v1.netlist.json` is the source of the schematic. `schgen.py`
  turns it into `remote-v1.kicad_sch`, and `check.py` compares kicad-cli's netlist with it.
- `remote-v1/tools/board.py` holds the placement and board size. Rev 1 was built by Adom's
  bridge (`kicad_build_board`); rev 2 is rebuilt without it by `tools/route.sh` (see Rev 2).
- `remote-v1/tools/dress.py` adds the chevron pads, labels, frames and logo. It is safe to
  run more than once.
