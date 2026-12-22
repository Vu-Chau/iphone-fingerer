# EasyEDA tooling (rev 4)

Rev 4 is drawn in EasyEDA Pro 4.1.128, installed at `E:\easyeda-pro` (official installer, kept at
`E:\Installers\easyeda-pro\`). It runs in half-offline mode, so no sign-in is needed.

## Main route: the built-in CLI

EasyEDA Pro ships with a command-line tool (`E:\easyeda-pro\easyeda-pro.exe`, since 4.1.70). Its docs are in
`E:\easyeda-pro\docs\` (`cli-for-ai.md`, `easyeda-cli.md`, `easyeda-format.md`). The tool drives the window the owner
has open, so they can watch changes live. Run it from Git Bash, because PowerShell does not capture its output.

- `easyeda-pro.exe session list` shows the open windows and their session IDs.
- `easyeda-pro.exe invoke --session <id> --code-file <script.js>` runs a script against the `eda.*` API.
- `easyeda-pro.exe doc api --search <word>`, `--class-name <class>` and `--method-name <method>` search the
  API reference for the installed version.
- `easyeda-pro.exe activate` brings the window to the front.

## Fallback: the official API Skill and the Run API Gateway

Use these if the CLI hits a problem.

- API Skill (from the easyeda organisation): https://github.com/easyeda/easyeda-api-skill
- JLCPCB guide to AI PCB design with EasyEDA: https://jlcpcb.com/blog/ai-pcb-design-easyeda

As of 22 December 2026, the owner has enabled the Run API Gateway extension in EasyEDA. The skill and its bridge
server are not set up. Use official EasyEDA tools only, with no community add-ons (owner, 22 Dec). Install any new
software on E:.

## All checks in one command

`python hardware/tools/easyeda_check.py` runs the schematic check (warnings included), the detailed PCB check and a
net-for-net comparison of the two, and prints one result. Run it after every change to the schematic or the board.
It exits 0 when nothing is found, 1 when something needs fixing and 2 when a check could not run. Put a command after
`--` to run it only on a pass, for example the export. Set `EASYEDA_PRO` to the program's path, or pass `--exe`.
The two sections below explain the calls behind it.

These checks cannot judge layout quality. After routing, also look for right-angle or sharp corners, detours, loose
trace ends, thin supply traces, and labels that are mirrored, covered or on a pad. Read bottom labels in the
exported Gerber, flipped: the editor draws the back as seen through the board, so correct text looks mirrored there.
In this version, bottom text needs its mirror flag off to print correctly.

## Design check from the command line

`eda.pcb_Drc.checkDetailed({includeGroups: true})` runs the full design check in the background and returns
every violation (rule name, type, objects, position), the same list as the DRC panel. `eda.pcb_Drc.check(...)`
returns only a short error tree. The JLCPCB DFM check (`eda.pcb_Dfm`) is not available in this offline setup.
The owner does not want any tool that takes over the screen, mouse or keyboard, so read results this way.
Run `checkDetailed` against the active rule set after every board change and before calling a board ready,
and report its total. If a report covers errors only (`check()`), say so.

## Schematic check from the command line

`eda.sch_Drc.check(true, false, true)` returns every schematic violation, warnings included, with its rule and
parts. Run it after every schematic change, as well as the PCB check above. The PCB check does not cover it.
On 22 December 2026 it listed 100 warnings: 98 `OBJECTOUTSIDESHEET` (parts and wires drawn off the A4 sheet),
1 `CHECKFLOATPIN` (19 unused pins) and 1 `SHOWDANDLING` (the battery net `VCELL` had one pin). All were fixed
in the schematic and no rule was changed: everything moved onto the sheet, the unused pins got no-connect
marks, and the battery was added as `BT1`. `BT1` stands for the cell's wires on the BAT pads. It is left out of
the BOM and the board. The 93 part pins kept their nets and match the board.
`BT1` borrows a 2-pin connector symbol (C124375), so it shows that part number. Do not order it. Renaming it
raises an `ATTRMATCHCODE` warning, and the API would not clear the part number.
