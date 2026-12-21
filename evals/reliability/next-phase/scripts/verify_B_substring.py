"""V9: figures the web figure check kept (page-note lines and answer points) that pass only because
their digits are a substring of the material's digits, not as a whole number. Re-implemented from the
kept prompts and replies (no repository code imported). Runs: every Web Scout run (alone or before
the Writer) in baseline/runs and apart/main/runs."""
import sys, os, re, glob, json
sys.path.insert(0, os.path.dirname(__file__))
from verify_B_common import *
from collections import Counter
A_NUMBER = re.compile(r"\d[\d,.]*\d")
TOK = re.compile(r"\d[\d,.]*\d|\d")
def dig(t): return t.replace(",", "")
def whole_set(text): return {dig(t).rstrip(".") for t in TOK.findall(text)} | {dig(t).rstrip(".").split(".")[0] for t in TOK.findall(text)}
def figs(text): return [dig(n).rstrip(".") for n in A_NUMBER.findall(text)]
kept = Counter(); only_sub = []; casecount = Counter()
for p in sorted(glob.glob(f"{R}/baseline/runs/*.json") + glob.glob(f"{R}/apart/main/runs/*.json")):
    d = load(p)
    if "scout" not in d["config"]:
        continue
    calls = d.get("calls") or []
    # page notes: chat calls whose user message has 'PAGE ('
    for c in calls:
        if c["kind"] != "chat": continue
        u = c["messages"][-1]["content"]
        if "\n\nPAGE (" not in u: continue
        page = u.split("\n\nPAGE (", 1)[1].split("):\n", 1)[-1]
        reply = c["reply"] if isinstance(c["reply"], str) else ""
        if "NOTHING RELEVANT" in reply.upper(): continue
        held = dig(page); ws = whole_set(page)
        n_kept = 0
        for raw in reply.splitlines():
            line = re.sub(r"^\s*(?:[-*\u2022]|\d+[.)])\s*", "", raw).replace("**", "").strip()
            if len(line) < 12: continue
            fs = figs(line)
            if any(f not in held for f in fs): continue  # dropped by the substring check
            n_kept += 1
            if n_kept > 6: break
            for f in fs:
                kept["note"] += 1
                if f not in ws:
                    only_sub.append(("note", os.path.basename(p), f, line[:90]))
    # answer points: the form with 'points'
    for c in calls:
        if c["kind"] != "form" or not c.get("schema") or "points" not in (c["schema"].get("properties") or {}): continue
        u = c["messages"][-1]["content"]
        blocks = {int(m.group(1)): m.group(2) for m in re.finditer(r"^\[(\d+)\] (.*?)(?=^\[\d+\] |\n\nTASK: )", u, re.S | re.M)}
        rep = c["reply"] if isinstance(c["reply"], dict) else json.loads(c["reply"])
        for pt in (rep.get("points") or [])[:5]:
            says = " ".join(re.sub(r"https?://\S+", "", str(pt.get("says") or "")).split())
            named = [n for n in pt.get("from") or [] if isinstance(n, int) and n in blocks]
            if len(says) < 8 or not named: continue
            basis = " ".join(blocks[n] for n in named)
            held = dig(basis); ws = whole_set(basis)
            fs = figs(says)
            if any(f not in held for f in fs): continue
            for f in fs:
                kept["point"] += 1
                if f not in ws:
                    only_sub.append(("point", os.path.basename(p), f, says[:90]))
print("kept figures:", dict(kept), "total", sum(kept.values()))
print("passing only as a substring:", len(only_sub))
for x in only_sub: print("  ", x)
