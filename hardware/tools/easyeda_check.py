#!/usr/bin/env python3
"""Run every design check on an EasyEDA Pro project with one command.

For each board in the project it runs:
  1. the schematic check, warnings included
  2. the detailed PCB check, every violation
  3. a net-for-net comparison of the schematic and the PCB

It only reads the project. Nothing is saved or changed.

Exit codes: 0 everything passed, 1 something needs fixing, 2 a check could not run.

Examples:
  python easyeda_check.py                        # the one project open in EasyEDA Pro
  python easyeda_check.py --session <id>         # one of several open projects
  python easyeda_check.py --project Foo.eprj3    # opens it hidden, then closes it
  python easyeda_check.py -- python export.py    # runs export.py only if every check passed

Needs EasyEDA Pro 4.1.118 or later (the installed desktop app and its command line) and
Python 3.8 or later. Find the app with --exe, the EASYEDA_PRO variable or PATH.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter

PASS, FAIL, NOT_RUN = 0, 1, 2

JS_OPEN = """
const uuid = __CLI__.args.uuid;
const tab = await eda.dmt_EditorControl.openDocument(uuid);
if (!tab) throw new Error('could not open document ' + uuid);
await eda.dmt_EditorControl.activateDocument(tab);
if (!(await eda.dmt_EditorControl.waitForDocumentReady(tab))) throw new Error('document not ready ' + uuid);
const cur = await eda.dmt_SelectControl.getCurrentDocumentInfo();
if (!cur || cur.uuid !== uuid) throw new Error('wrong document is active: wanted ' + uuid + ', got ' + (cur && cur.uuid));
"""

JS_READY = "return Boolean(await eda.dmt_Project.getCurrentProjectInfo() && await eda.dmt_Board.getAllBoardsInfo());"

JS_LIST = """
const slim = s => s && {uuid: s.uuid, name: s.name, pages: (s.page || []).map(p => ({uuid: p.uuid, name: p.name}))};
const cur = await eda.dmt_SelectControl.getCurrentDocumentInfo().catch(() => undefined);
const project = await eda.dmt_Project.getCurrentProjectInfo();
return {
  project: project && (project.friendlyName || project.name),
  current: cur && cur.uuid,
  boards: (await eda.dmt_Board.getAllBoardsInfo()).map(b => ({name: b.name, sch: slim(b.schematic), pcb: b.pcb && {uuid: b.pcb.uuid, name: b.pcb.name}})),
  schematics: (await eda.dmt_Schematic.getAllSchematicsInfo()).map(slim),
  pcbs: (await eda.dmt_Pcb.getAllPcbsInfo()).map(p => ({uuid: p.uuid, name: p.name})),
};
"""

JS_SCH = JS_OPEN + """
const w = await eda.sch_Document.waitForAllDocsConsistent();
if (!w || !w.ok) throw new Error('schematic did not settle' + (w && w.timeout ? ' (timeout)' : ''));
const found = await eda.sch_Drc.check(true, false, true);
if (!Array.isArray(found)) throw new Error('schematic check returned no list');
const strict = await eda.sch_Drc.check(true, false, false);
if (strict !== (found.length === 0)) throw new Error('schematic check disagrees with itself: list has ' + found.length + ', pass flag is ' + strict);
const parts = Object.values(JSON.parse(await eda.sch_Netlist.getNetlist()).components || {});
const pins = {};
for (const c of parts) for (const p of Object.values(c.pinInfoMap || {})) pins[c.props.Designator + '.' + p.number] = p.net || '';
return {parts: parts.length, pins, violations: found.map(v => ({
  level: v.type, rule: v.rule, net: v.net || '',
  ids: (v.primitives || []).map(p => p.primitiveId),
  where: (v.primitives || []).map(p => [p.designator, p.name].filter(Boolean).join('.')).filter(Boolean)}))};
"""

JS_PCB = JS_OPEN + """
const r = await eda.pcb_Drc.checkDetailed({includeGroups: true});
if (!r || !['passed', 'failed'].includes(r.state)) throw new Error('PCB check state is ' + (r && r.state));
if (r.failedItems > 0) throw new Error(r.failedItems + ' PCB rules could not be checked');
if (!Array.isArray(r.violations) || r.violations.length !== r.totalCount) throw new Error('PCB check list is incomplete: ' + (r.violations || []).length + ' of ' + r.totalCount);
if ((r.state === 'passed') !== (r.totalCount === 0)) throw new Error('PCB check disagrees with itself: ' + r.state + ' with ' + r.totalCount);
const pads = {}; let parts = 0;
for (const c of await eda.pcb_PrimitiveComponent.getAll()) {
  parts++;
  for (const p of (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId())) || []) {
    const k = (c.getState_Designator() || '(no name)') + '.' + p.getState_PadNumber();
    (pads[k] = pads[k] || []).push(p.getState_Net() || '');
  }
}
const used = new Set();
for (const kind of ['pcb_PrimitivePad', 'pcb_PrimitiveVia', 'pcb_PrimitiveLine', 'pcb_PrimitiveArc', 'pcb_PrimitivePour'])
  for (const x of await eda[kind].getAll()) if (x.getState_Net && x.getState_Net()) used.add(x.getState_Net());
return {parts, pads, nets: [...used], rules: await eda.pcb_Drc.getCurrentRuleConfigurationName(), violations: r.violations};
"""

JS_BACK = "const t = await eda.dmt_EditorControl.openDocument(__CLI__.args.uuid); if (t) await eda.dmt_EditorControl.activateDocument(t); return true;"


class NotRun(Exception):
    """A check could not run, so the result is unknown."""


class Editor:
    def __init__(self, exe, timeout):
        self.exe, self.timeout, self.session = exe, timeout, None

    def call(self, *args, wait=60):
        try:
            done = subprocess.run([self.exe, *args], capture_output=True, timeout=wait)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise NotRun(f"EasyEDA command failed: {e}")
        text = done.stdout.decode("utf-8", "replace")
        try:
            reply = json.JSONDecoder().raw_decode(text[text.index("{"):])[0]
        except ValueError:
            detail = (text + done.stderr.decode("utf-8", "replace")).strip()
            raise NotRun("EasyEDA gave no readable answer: " + detail[:300])
        if not reply.get("ok"):
            raise NotRun("EasyEDA error: " + json.dumps(reply.get("error"), ensure_ascii=False)[:400])
        return reply.get("value")

    def wait_ready(self):
        """A project just opened answers with nothing, or not at all, until it has loaded."""
        end, why = time.monotonic() + self.timeout, "no answer"
        while time.monotonic() < end:
            try:
                if self.js(JS_READY, seconds=8):
                    return
                why = "still loading"
            except NotRun as e:
                why = str(e)
            time.sleep(1)
        raise NotRun(f"the project did not load in {self.timeout} s ({why})")

    def js(self, code, seconds=None, **args):
        seconds = seconds or self.timeout
        value = self.call("invoke", "--session", self.session, "--timeout", str(seconds * 1000),
                          "--args", json.dumps(args), "--code", code, wait=seconds + 15)
        if value is None:
            raise NotRun("EasyEDA returned nothing")
        return value


def find_exe(given):
    names = [given] if given else [os.environ.get("EASYEDA_PRO"), "easyeda-pro", "lceda-pro"]
    for name in names:
        path = name and (shutil.which(name) or (name if os.path.isfile(name) else None))
        if path:
            return path
    raise NotRun("EasyEDA Pro not found. Pass --exe or set EASYEDA_PRO.")


def first(d, *keys):
    for k in keys:
        if d.get(k):
            v = d[k]
            return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return ""


def check_schematic(ed, sch):
    if not sch["pages"]:
        raise NotRun(f"schematic {sch['name']} has no pages")
    seen, pins, parts = {}, {}, 0
    for page in sch["pages"]:
        r = ed.js(JS_SCH, uuid=page["uuid"])
        pins.update(r["pins"])
        parts = max(parts, r["parts"])
        for v in r["violations"]:
            seen[json.dumps([v["level"], v["rule"], v["net"], sorted(v["ids"])])] = v
    if not pins:
        raise NotRun(f"schematic {sch['name']} gave an empty netlist")
    found = []
    for v in seen.values():
        where = ", ".join(v["where"][:12]) + (" ..." if len(v["where"]) > 12 else "")
        found.append((f"{v['level']} {v['rule']}", where + (f" [{v['net']}]" if v["net"] else "")))
    return found, pins, parts


def check_pcb(ed, pcb):
    r = ed.js(JS_PCB, uuid=pcb["uuid"])
    found = []
    for v in r["violations"]:
        kind = first(v, "errorType", "ruleTypeName", "ruleType", "type", "rule", "ruleName") or "violation"
        rule = first(v, "ruleName", "rule")
        found.append((kind + (f" / {rule}" if rule and rule != kind else ""), json.dumps(v, ensure_ascii=False)[:300]))
    return found, r


def compare(pins, board):
    """Every schematic pin against every PCB pad, then stray net names in the copper."""
    found, pads = [], board["pads"]
    sch_parts = {k.rsplit(".", 1)[0] for k in pins}
    pcb_parts = {k.rsplit(".", 1)[0] for k in pads}
    for ref in sorted(sch_parts - pcb_parts):
        found.append(("part missing on the PCB", ref))
    for ref in sorted(pcb_parts - sch_parts):
        if any(n for k, v in pads.items() if k.rsplit(".", 1)[0] == ref for n in v):
            found.append(("part missing in the schematic", ref))
    for k in sorted(set(pins) | set(pads)):
        ref = k.rsplit(".", 1)[0]
        if ref not in sch_parts or ref not in pcb_parts:
            continue
        if k not in pads:
            found.append(("pin has no pad", f"{k} ({pins[k] or 'unconnected'})"))
        elif k not in pins:
            if any(pads[k]):
                found.append(("pad has no pin", f"{k} ({'/'.join(sorted(set(pads[k])))})"))
        elif set(pads[k]) != {pins[k]}:
            on_pcb = "/".join(sorted(n or "unconnected" for n in set(pads[k])))
            found.append(("different net", f"{k}: schematic {pins[k] or 'unconnected'}, PCB {on_pcb}"))
    for net in sorted(set(board["nets"]) - set(pins.values())):
        found.append(("net only on the PCB", net))
    return found


def report(title, found, note, limit):
    print(f"\n  {title}: {'PASS' if not found else 'FAIL'}, {len(found)} found ({note})")
    for kind, n in Counter(k for k, _ in found).most_common():
        print(f"    {n:4d}  {kind}")
        for text in [t for k, t in found if k == kind][:limit]:
            print(f"            {text}")
        if n > limit:
            print(f"            ... and {n - limit} more")


def run(ed, a, out):
    info = ed.js(JS_LIST)
    boards = [b for b in info["boards"] if a.board in (None, b["name"])]
    print(f"Project: {info['project']}")
    if not boards:
        raise NotRun(f"no board named {a.board}" if a.board else "the project has no board, so there is nothing to compare")
    problems, not_run = 0, []
    if a.board is None:
        paired = {x["uuid"] for b in boards for x in (b["sch"], b["pcb"]) if x}
        for x in info["schematics"] + info["pcbs"]:
            if x["uuid"] not in paired:
                not_run.append(f"{x['name']} belongs to no board, so it was not checked")
    try:
        for b in boards:
            print(f"\nBoard: {b['name']}")
            res = out.setdefault("boards", {}).setdefault(b["name"], {})
            pins = pcb = None
            for title, key in (("Schematic check", "schematic"), ("PCB check", "pcb"), ("Schematic against PCB", "compare")):
                try:
                    if key == "schematic":
                        if not b["sch"]:
                            raise NotRun("the board has no schematic")
                        found, pins, n = check_schematic(ed, b["sch"])
                        note = f"warnings included, {n} parts"
                    elif key == "pcb":
                        if not b["pcb"]:
                            raise NotRun("the board has no PCB")
                        found, pcb = check_pcb(ed, b["pcb"])
                        note = f"all violations, rules: {pcb['rules']}"
                    else:
                        if pins is None or pcb is None:
                            raise NotRun("it needs both checks above")
                        found = compare(pins, pcb)
                        note = f"{len(pins)} pins, {len(pcb['pads'])} pads"
                except NotRun as e:
                    print(f"\n  {title}: COULD NOT RUN, {e}")
                    not_run.append(f"{b['name']}: {title}")
                    res[key] = {"ran": False, "why": str(e)}
                    continue
                report(title, found, note, a.show)
                problems += len(found)
                res[key] = {"ran": True, "total": len(found), "by_type": dict(Counter(k for k, _ in found)), "items": found}
    finally:
        if info.get("current"):
            try:
                ed.js(JS_BACK, uuid=info["current"])
            except NotRun:
                pass
    out.update(problems=problems, not_run=not_run)
    if not_run:
        print("\nRESULT: NOT CHECKED. " + "; ".join(not_run) + f". {problems} found in the checks that ran.")
        return NOT_RUN
    print(f"\nRESULT: {'FAIL, ' + str(problems) + ' to fix. Do not export production files.' if problems else 'PASS, nothing found.'}")
    return FAIL if problems else PASS


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    where = p.add_mutually_exclusive_group()
    where.add_argument("--session", help="session id from 'easyeda-pro session list'")
    where.add_argument("--project", help="project file to open hidden and close again")
    p.add_argument("--board", help="check only this board (default: all)")
    p.add_argument("--exe", help="path to easyeda-pro")
    p.add_argument("--timeout", type=int, default=180, help="seconds allowed for each check (default 180)")
    p.add_argument("--show", type=int, default=10, help="items to print for each type (default 10)")
    p.add_argument("--json", help="also write the full result to this file")
    argv = sys.argv[1:]
    then = argv[argv.index("--") + 1:] if "--" in argv else []
    a = p.parse_args(argv[:argv.index("--")] if "--" in argv else argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    out, opened, code, ed = {}, False, NOT_RUN, None
    try:
        ed = Editor(find_exe(a.exe), a.timeout)
        if a.project:
            if not os.path.isfile(a.project):
                raise NotRun(f"no such project file: {a.project}")
            value = ed.call("open", "--path", os.path.abspath(a.project), "--headless", "true", wait=a.timeout)
            ed.session = value["sessionId"] if isinstance(value, dict) else str(value)
            opened = True
        elif a.session:
            ed.session = a.session
        else:
            live = [s for s in ed.call("session", "list") if s.get("status") == "alive"]
            if len(live) != 1:
                raise NotRun(f"{len(live)} EasyEDA projects are open. Pass --session or --project." +
                             "".join(f"\n  {s['sessionId']}  {s.get('title')}" for s in live))
            ed.session = live[0]["sessionId"]
        ed.wait_ready()
        code = run(ed, a, out)
    except NotRun as e:
        print(f"\nRESULT: NOT CHECKED. {e}")
        out["error"] = str(e)
    except Exception as e:  # an unexpected answer must never look like a pass
        print(f"\nRESULT: NOT CHECKED. Unexpected {type(e).__name__}: {e}")
        out["error"] = repr(e)
        code = NOT_RUN
    finally:
        if opened:
            try:
                ed.call("session", "close", "--session", ed.session, "--destroy", "true")
            except NotRun as e:
                print(f"Note: could not close the hidden project: {e}")
    out["exit_code"] = code
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
    if then:
        sys.stdout.flush()
        if code != PASS:
            print("Not running the next command, because the checks did not pass.")
            return code
        return subprocess.run(then).returncode
    return code


if __name__ == "__main__":
    sys.exit(main())
