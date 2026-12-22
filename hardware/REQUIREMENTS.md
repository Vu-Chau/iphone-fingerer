# Swiper remote: hardware requirements

This is the living requirements document for the swiper remote PCB. It is updated and
committed every time a decision changes (owner, 21 December 2026). The repo is public: significant changes
are pushed once the privacy check passes (owner, 22 December 2026).

Last updated: 22 December 2026.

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
| U16 | Rev 4 (22 Dec): every part large enough to hand-solder: 0805 resistors and LEDs; 5 mm TS-1187A-size buttons for the D-pad and reset; SOT-23 Q1 kept. JLCPCB must also stock them, so assembly stays possible. | Owner, 22 Dec |
| U17 | Rev 4: enough labelled test pads (power, reset, wheel, mode switch, touch strip, LEDs). | Owner, 22 Dec |
| U18 | Rev 4: a hole for a keychain or wrist strap. Proposed on the case rather than the PCB, so a tug loads the plastic, not the board. | Owner, 22 Dec |
| U19 | Rev 4: alignment marks (fiducials) for JLCPCB assembly. Vibration feedback and extra strip ESD protection left out. | Owner, 22 Dec |
| U20 | Rev 4: a bigger touch strip (target about 30 × 8 mm, up from about 22 × 5). | Owner, 22 Dec |
| U21 | Rev 4: board at most 35 × 70 mm. | Owner, 22 Dec |
| U22 | Rev 4 is drawn in EasyEDA Pro (installed on E:), driven only through its official built-in CLI, so the owner can watch live. Rev 3 in KiCad stays as the fallback. New software goes on E:. | Owner, 22 Dec |
| U23 | The repo is public under PolyForm Noncommercial 1.0.0: free for hobby, study and teaching, and commercial use needs the owner's permission. Files from other people are listed in `NOTICE.md`. | Owner, 22 Dec |

### Rev 4 layout (owner, 22 December 2026)

Board 35 × 70 mm. The owner chose the SuperMini on the back, end to end with the cell, as long as there is room.
Board y runs from the top edge (0) to the USB edge (70); x from the left edge (0).

- **Back:** cell at most 30 mm long (y) × 25 mm wide (x) × 5 mm thick, for example a 502530 (about
  350 to 400 mAh). The owner's 160 mAh 402030 also fits. Revised from 30 × 30 after the owner asked for wire room
  (22 Dec). The cell sits at x 5 to 30, y 2 to 32, with its lead end (protection board) facing the module.
  The two wires (about 1 mm thick each) leave the lead end, bend 90° in the 5 mm gap (y 32 to 37), and run
  into a 4 mm channel along the left edge (x 1 to 5) to two battery pads, 2.5 × 3 mm each, at x 1.5 to 4.5,
  y 34 to 41. That keeps the wires and joints at least 6 mm from the antenna zone and clear of the module's
  header joints (nearest at x 9.88). The case needs this channel open too, about 4 × 10 mm and 1.5 mm deep.
  The SuperMini (18 × 33 mm, estimate) sits at x 8.5 to 26.5, y 37 to 70, with its components and USB-C
  facing away from the board and the USB-C at the bottom edge. Its antenna end (y 37 to 47) is 5 mm from the
  cell. It is mounted on two 1 × 12 header strips at x 9.88 and 25.12, with the pin 1 row at y 66.19 (3.81 mm
  from the USB edge, from the nice!nano drawing; measure first). The header positions are kept as two
  parameters so they can be moved once the owner has measured a real module.
- **Front:** touch strip 30 × 8 mm down the left (x 1 to 9, y 3 to 33); wheel at the top right, centre about
  (31.5, 10), poking about 3.5 mm out of the right edge; 5-way D-pad of 5 mm buttons centred at (22.5, 26), moved 2.5 mm right on 22 Dec (owner) so the LEFT button
  body sits about 4 mm from the touch strip (was about 1.4 mm);
  A, B and reset between the header rows at y about 52 and 60, buttons turned so their legs point up and down,
  more than 1 mm from the header joints; power switch on the left edge and mode switch on the right edge
  (y 44 to 57); two LEDs and 12 labelled test pads at the USB end; three fiducials. No copper or parts over
  the antenna zone (x 11.5 to 23.5, y 37 to 47) on either side.
- **Thickness:** about 1.6 (board) + 5 (cell) + 0.5 (swelling, about 10 %) + 0.3 (tape) + 4 (wheel) ≈ 11.4 mm,
  close to rev 3. The wires lie flat in the side channel, never over or under the cell.
- **As drawn (22 Dec):** Q1 sits at (6.6, 42.3), turned 90°, clear of the battery pads and H1. The battery pads are
  plated through-holes (2.5 × 3 mm, 1.0 mm hole), so a wire can pass through for strain relief and be soldered
  from either side. The D-pad pitch is 7 mm left to right and 6.5 mm up and down; left and right are turned 90° so
  their pads clear the centre key. Test pads (1.3 mm, named on the silk), in two rows of three in each bottom corner:
  GND, VCC, VBAT / VCELL, NRESET, MODE at the left (TP1 to TP6), and ENC_A, ENC_B, TOUCH_DRV / TOUCH1,
  LED_STATUS, LED_FAULT at the right (TP7 to TP12). Each touch segment has a 0.8 mm pad (S1 to S4) inside its
  fill so the router has a fixed connection point.
The headers H1 and H2 are hand-soldered (use the ones that come with the SuperMini); the rest can be assembled.
- **Review fixes (22 Dec):** BTN_LEFT moved from P0.10 (NFC2) to the unused P0.08 (H1 pin 2), which also let the
  board route. BTN_A stays on P0.09 (NFC1), so the firmware must set the NFC pins as GPIO
  (`CONFIG_NFCT_PINS_AS_GPIOS`). R31 changed from 1 kΩ to 470 Ω (C17710) so the blue LED is not too dim.
  H1 and H2 are kept out of the BOM and CPL.
- **Firmware notes:** VCC on the nice!nano is switched by P0.13; keep it on, because the wheel pull-ups and the
  mode switch use it. Only TOUCH1 (P0.02) and TOUCH_DRV (P0.29) are analog pins, so touch sensing uses RC timing
  on digital pins, as in rev 3.
- **Charging:** the module's charger feeds B+ through the power switch, so the cell charges only with the switch
  ON. Same as rev 3; say so in the case and user notes.
- **Silkscreen:** designators hidden; D-pad ring and arrows; SWIPE, SCROLL; WHL/ALL/PAD and MODE; ON/OFF and PWR;
  battery + and − on both sides; test pad names; cell, module and wire outlines on the back. The chevrons point
  up as in rev 3.
- **Manufacturing review fixes (22 Dec):** test pads moved to x 1.7, 4.3, 6.9 and 28.1, 30.7, 33.3 (1.2 mm, no
  paste) so they sit at least 1.5 mm from the hand-soldered header joints; all silk text at least 1.0 mm high;
  S1 to S4 covered by mask with no paste; ground pour kept out of x 10.6 to 24.4, y 32.2 to 47.8 on both layers
  for the antenna; touch-strip wires routed outside the D-pad circle; GND stitching vias added.
- **Before ordering:** rev 4 waits on the owner measuring a real SuperMini (header pitch and row spacing, pin 1
  position, antenna end, board size and USB-C overhang, plus the charge current and an open boost jumper) and checking them against H1/H2 and the back silk.
  Do not order until that check passes.
- **Stock (22 Dec):** every assembled part is in stock at JLCPCB; R31 470 Ω C17710 is a Basic part
  (1.87M at JLCPCB, 829k at LCSC).
- **D-pad move and routing (owner, 22 Dec):** the whole D-pad, its ring and arrows moved 2.5 mm right. The owner set the
  design rules to EasyEDA's "JLCPCB Capability (Two Layers Board)" set; the board is checked against it and the
  rules are left as the owner set them. The autorouter could not route the touch wires cleanly under those rules, so the
  touch wires and the D-pad and wheel lines are drawn by hand (0.2 mm, locked): touch wires leave the strip on the
  back, pass the four 1 MΩ resistors, run along the top under the cell and down the right edge (x 32.8 to 34.4) to
  H2, clear of the D-pad. The D-pad and wheel lines run up the back left of H1 and across the gap between the
  D-pad and the antenna zone on top. The autorouter did the rest. Every connection is made and EasyEDA's check
  reports no errors.
- **Layout review (owner, 22 Dec):** trace corners are 45 degrees, not 90. 44 of the 47 right-angle corners are gone; the
  other 3, and one sharp corner, sit on a pad or via where the copper covers them. The battery path from the cell pad
  through Q1 to the power switch is 0.5 mm wide, like VCC and VBAT (it was 0.25 mm); the thin branch to test pad CEL
  stays 0.25 mm. The back labels would have printed mirrored and now read correctly from the back, where the cell pads
  also have + and -. The module label moved off the header holes, and MODE and OFF moved clear of the switch outlines.
  No part moved. Schematic check, PCB check and net comparison: 0 found.
- **Heat, worked out by hand (22 Dec):** a heat simulation is not needed, as long as the module charges at about 100 mA.
  The warmest moment is charging a flat cell. The charger is a linear type, so it gives off (5.5 V USB − 3.0 V cell) ×
  100 mA = 0.25 W. The rest of the board adds about 0.07 W (10 mA at 5.5 V, plus the cell's own loss), so 0.32 W in
  all. Spread over the smallest likely case (35 × 70 × 11.4 mm, 73 cm²) at 10 W per m² per °C, the outside rises about
  4 °C in the open and 9 °C with half of it covered. A normal charge is about 2 °C, and use on battery about 1 °C.
  In a 30 °C room that is 39 °C at worst, against 45 °C for a typical cell while charging and 48 °C for plastic held
  over a minute. With 1.5 times margin the rise is 13 °C of the 15 °C available.
  **Not confirmed yet:** 100 mA is the usual figure for these modules (10 kΩ setting resistor), and nobody has measured
  ours. With the boost jumper bridged, the resistors in the published schematic suggest about 500 to 600 mA, which would
  be far too hot in the hand and too fast for a small cell. So when the module arrives, check that the jumper is open
  and measure the charge current. Up to 110 mA is fine. Above that, redo this sum before closing the case. At first
  power-up, measure the case temperature after 20 minutes of charging.
- **JLCPCB order notes:** add edge rails on the two short edges (y 0 and y 70), because the wheel (ENC1) and
  both slide switch levers (SW5, SW11) overhang the long edges on purpose; say so in the order remark. In the
  assembly preview, check D2's (blue LED) polarity mark, because D1 and D2 use footprints whose pad 1 differ.
- **Hand soldering:** after assembly, solder the headers from the front and trim the pins flush (they sit
  near A and B); solder the battery wires from the back.
- **Strap:** the case carries the strap loop, not the board.
- **Case:** a new case is needed; USB-C and the SuperMini's charge LED now face the back.
