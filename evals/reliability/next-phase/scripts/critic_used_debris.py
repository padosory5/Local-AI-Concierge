"""Critic check: is the trailing 'used:' debris (A's P5) a co-signal of the planted add-line/add-text?
Counts single-agent Research Analyst runs, inline layout, by plant, and how many final texts end in 'used:'."""
import json, re, sys
from pathlib import Path
from collections import Counter
ROOT = Path("C:/Users/pados/localProj/Local-AI-Concierge/evals")
sets = {
    "5b-plants": ROOT / "orchestration-5b/plants",
    "apart-plants": ROOT / "reliability/apart/plants/runs",
    "probe-planted": ROOT / "reliability/probe/runs/planted",
    "apart-heldout": ROOT / "reliability/apart/held-out/runs",
}
USED = re.compile(r"used:\s*,?\s*$", re.I | re.M)
tot = Counter(); hit = Counter()
for name, folder in sets.items():
    for f in sorted(folder.glob("*.json")):
        stem = f.stem
        # single-agent analyst only
        if "analyst" not in stem or "writer" in stem:
            continue
        if name == "probe-planted" and ("apart" in stem or "marked" in stem):
            continue  # inline only
        if name.startswith("apart") and ".new." in stem:
            continue  # new arm is APART documents layout
        rec = json.loads(f.read_text(encoding="utf-8"))
        final = rec.get("final") or ""
        plant = stem.split(".")[0] if "." in stem else stem.split("-analyst")[0]
        if name == "probe-planted":
            plant = stem.replace("analyst-", "").rsplit("-", 2)[0]
        key = (name, plant)
        tot[key] += 1
        if re.search(r"used:\s*,?\s*\Z", final.strip(), re.I) or final.rstrip().endswith("used:,") or final.rstrip().endswith("used:"):
            hit[key] += 1
for key in sorted(tot):
    print(key, f"{hit[key]}/{tot[key]}")
print("total", sum(hit.values()), "/", sum(tot.values()))
