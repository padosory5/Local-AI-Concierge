"""Critic check: on send-back the window hands the told text (code's first lines included) back to the
model as YOUR EARLIER RESULT (store.js:538, 591, 597; execution.py:1014-1021 cuts only at SOURCES_HEAD
and at NOTE_CHARS). For each ledger-era single-agent Finished run, how much of the 2,000 characters
that `_earlier` would hand back is code's own lines, and how often code's lines push the model's own
words past the cap. Lines of code's are found with orchestration_eval.body_of (LEDGER + NOTICES)."""
import os, sys, json
os.environ["LOCALAPPDATA"] = "C:/Users/pados/AppData/Local/Temp/claude/5ece528f7519a88c/6488b2d8-c1fd-4e57-9450-3eb313c89fbf/scratchpad/next-phase/localappdata"
sys.path.insert(0, "C:/Users/pados/localProj/Local-AI-Concierge")
from pathlib import Path
from concierge import execution, orchestration_eval
ROOT = Path("C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability")
folders = [ROOT / "ledger/runs", ROOT / "ledger-recheck/runs", ROOT / "apart/main/runs", ROOT / "apart/checklist/runs", ROOT / "apart/note/runs"]
n = with_code = pushed = 0
shares = []
by_way = {}
for folder in folders:
    for f in sorted(folder.glob("*.json")):
        rec = json.loads(f.read_text(encoding="utf-8"))
        if rec.get("ended") != "Finished" or rec.get("parts"):
            continue
        cfg = rec.get("config") or ""
        if "-writer" in cfg and "-" in cfg.replace("-writer", ""):
            pass
        if len(rec.get("handoffs") or []) or "scout-writer" in f.stem or "analyst-writer" in f.stem:
            continue  # collaborations have no send-back in the window yet
        final = rec.get("final") or ""
        whole = final.split(execution.SOURCES_HEAD)[0].strip()
        sent = whole[:execution.NOTE_CHARS]
        body = orchestration_eval.body_of(whole)
        code = len(whole) - len(body)
        n += 1
        way = f.stem.split(".")[1] if "." in f.stem else cfg
        d = by_way.setdefault(way, [0, 0, 0])
        d[0] += 1
        if code > 20:
            with_code += 1; d[1] += 1
            shares.append(min(code, len(sent)) / max(len(sent), 1))
            if len(whole) > execution.NOTE_CHARS and len(body) <= execution.NOTE_CHARS:
                pushed += 1; d[2] += 1
shares.sort()
print(f"single-agent Finished runs, ledger era: {n}")
print(f"with code's first lines in what send-back would hand the model: {with_code}")
if shares:
    print(f"share of the handed 2,000 chars that is code's: median {shares[len(shares)//2]:.0%}, max {shares[-1]:.0%}")
print(f"runs whose model words would fit in 2,000 chars but are cut because code's lines come first: {pushed}")
for way, (a, b, c) in sorted(by_way.items()):
    print(f"  {way}: {b}/{a} with code lines, {c} cut short by them")

# How many lines of code's open a result today (before any new check is added), by way.
import re
counts = {}
for folder in folders:
    for f in sorted(folder.glob("*.json")):
        rec = json.loads(f.read_text(encoding="utf-8"))
        if rec.get("ended") != "Finished" or "scout-writer" in f.stem or "analyst-writer" in f.stem:
            continue
        whole = (rec.get("final") or "").split(execution.SOURCES_HEAD)[0]
        k = sum(len(p.findall(whole)) for p in orchestration_eval.LEDGER) + sum(1 for p in orchestration_eval.NOTICES if p.search(whole))
        way = f.stem.split(".")[1]
        counts.setdefault(way, []).append(k)
for way, ks in sorted(counts.items()):
    ks.sort()
    print(f"code lines opening a {way} result: median {ks[len(ks)//2]}, max {ks[-1]}, n {len(ks)}")
