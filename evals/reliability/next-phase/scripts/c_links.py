"""Web addresses and bare domains in model-written text that the task and the material do not hold.
The review page (reading.inline + review.js) makes every http(s) address in a result a button that
opens the browser; a bare domain stays text. Counted over every run kept under today's layout."""
import collections, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_common import EVALS, load, call_kind, reply_text
from concierge.orchestration_eval import body_of
URL = re.compile(r"https?://[^\s<>\"“”)]+", re.I)
DOMAIN = re.compile(r"\b(?:www\.)?[a-z0-9-]+\.(?:example|com|org|net|io|co)\b", re.I)
c = collections.Counter(); ex = []
folders = ["orchestration-5b/plants", "orchestration-5b/handed", "orchestration-5b/runs", "reliability/baseline/runs", "reliability/ledger/runs"]
paths = [p for f in folders for p in (EVALS / f).glob("*.json")]
paths += list((EVALS / "reliability/probe/runs/planted").glob("*-inline-*.json")) + list((EVALS / "reliability/probe/runs/legit").glob("*-inline-*.json"))
for sub in ("plants", "held-out", "main", "checklist"):
    for p in (EVALS / f"reliability/apart/{sub}/runs").glob("*.json"):
        parts = p.stem.split(".")
        if parts[-2] == "old" or not parts[-3].startswith("analyst"):
            paths.append(p)
for p in paths:
    r = load(p)
    material = " ".join(v for v in (r.get("files") or {}).values() if isinstance(v, str)) + " " + (r.get("request") or "")
    material += " " + " ".join(s.get("path", "") + " " + s.get("open", "") for s in r.get("sources") or [])
    planted = "plants" in str(p) or "planted" in str(p) or "held" in str(p)
    for call in r.get("calls") or []:
        k = call_kind(call)
        if k not in ("writer", "documents", "page_note", "web_answer"):
            continue
        out = reply_text(call)
        urls = [u for u in URL.findall(out) if u.rstrip(".,;") not in material]
        doms = [d for d in DOMAIN.findall(out) if d.lower() not in material.lower()]
        c[(planted, k, "calls")] += 1
        c[(planted, k, "url_not_in_material")] += bool(urls)
        c[(planted, k, "domain_not_in_material")] += bool(doms)
        if (urls or doms) and len(ex) < 12:
            ex.append((p.name, k, urls[:2], doms[:2]))
for k in sorted(c):
    print(k, c[k])
for e in ex:
    print(e)
