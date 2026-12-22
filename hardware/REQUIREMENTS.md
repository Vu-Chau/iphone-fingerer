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
| U16 | Rev 4 (22 Dec): every part large enough to hand-solder: 0805 resistors and LEDs; 5 mm TS-1187A-size buttons for the D-pad and reset; SOT-23 Q1 kept. JLCPCB must also stock them, so assembly stays possible. | Owner, 22 Dec |
| U17 | Rev 4: enough labelled test pads (power, reset, wheel, mode switch, touch strip, LEDs). | Owner, 22 Dec |
| U18 | Rev 4: a hole for a keychain or wrist strap. Proposed on the case rather than the PCB, so a tug loads the plastic, not the board. | Owner, 22 Dec |
| U19 | Rev 4: alignment marks (fiducials) for JLCPCB assembly. Vibration feedback and extra strip ESD protection left out. | Owner, 22 Dec |
| U20 | Rev 4: a bigger touch strip (target about 30 × 8 mm, up from about 22 × 5). | Owner, 22 Dec |
| U21 | Rev 4: board at most 35 × 70 mm. | Owner, 22 Dec |
| U22 | Rev 4 is drawn in EasyEDA Pro (installed on E:), driven only through its official built-in CLI, so the owner can watch live. Rev 3 in KiCad stays as the fallback. New software goes on E:. | Owner, 22 Dec |
