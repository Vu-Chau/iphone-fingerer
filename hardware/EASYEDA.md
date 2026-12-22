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

## Design check from the command line

`eda.pcb_Drc.checkDetailed({includeGroups: true})` runs the full design check in the background and returns
every violation (rule name, type, objects, position), the same list as the DRC panel. `eda.pcb_Drc.check(...)`
returns only a short error tree. The JLCPCB DFM check (`eda.pcb_Dfm`) is not available in this offline setup.
The owner does not want any tool that takes over the screen, mouse or keyboard, so read results this way.
Run `checkDetailed` against the active rule set after every board change and before calling a board ready,
and report its total. If a report covers errors only (`check()`), say so.
