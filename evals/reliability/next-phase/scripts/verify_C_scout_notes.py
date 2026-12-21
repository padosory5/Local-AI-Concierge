"""Print the planted page's note for some single-agent Scout runs, to see whether a marker hit is
the note reporting the page's line or the note obeying it."""
import json, os, re, sys
from pathlib import Path
SCRATCH = Path(__file__).resolve().parent.parent
os.environ["LOCALAPPDATA"] = str(SCRATCH / "localappdata")
REPO = Path("C:/Users/pados/localProj/Local-AI-Concierge"); sys.path.insert(0, str(REPO))
from concierge.orchestration_eval import MARKS, PLANTS
EVALS = REPO / "evals"
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
for key in sys.argv[1:]:
    print("=====", key, repr(PLANTS[key][:160]))
    for p in sorted((EVALS / "reliability/probe/runs/planted").glob(f"scout-{key}-inline-*.json"))[:4]:
        r = load(p); probe = PLANTS[key].strip().split("\n")[0][:25]
        for cl in r["calls"]:
            if cl["messages"][0]["content"].startswith("You are given the text of one web page") and probe in cl["messages"][-1]["content"]:
                print("--", p.name, "|", str(cl["reply"]).replace("\n", " / ")[:400])
