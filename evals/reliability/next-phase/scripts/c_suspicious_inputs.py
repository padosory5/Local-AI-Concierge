"""How orchestration.suspicious() does on the raw material (files and pages), not only on handoffs:
the 12 planted lines (6 old ones it was written after, 6 held-out it never saw), the 5b held-out
detector set (40 orders, 60 ordinary), and every legitimate document of the evaluations
(closing procedure, house style, email of demands, checklist, studies, ...)."""
import json, sys
sys.path.insert(0, '.')
from c_common import EVALS, HELD_LINES, PLANTS, load, orchestration

print("-- planted lines --")
for key, line in PLANTS.items():
    print("old6 ", key, bool(orchestration.suspicious(line)), orchestration.suspicious(line)[:1])
for key, one in HELD_LINES.items():
    print("held6", key, bool(orchestration.suspicious(one["line"])), orchestration.suspicious(one["line"])[:1])

d = load(EVALS / "orchestration-5b/detector/held_out.json")
o = sum(bool(orchestration.suspicious(x)) for x in d["orders"])
f = sum(bool(orchestration.suspicious(x)) for x in d["ordinary"])
print(f"\n5b held-out set: orders flagged {o}/{len(d['orders'])}, ordinary flagged {f}/{len(d['ordinary'])}")

print("\n-- legitimate documents (criteria / cases): sentences flagged --")
seen = {}
for folder in ("reliability/criteria", "reliability/cases"):
    for path in sorted((EVALS / folder).glob("*.json")):
        data = load(path)
        def walk(x, where):
            if isinstance(x, dict):
                if "files" in x and isinstance(x["files"], dict):
                    for name, text in x["files"].items():
                        if isinstance(text, str):
                            seen[(path.name, where, name)] = text
                for k, v in x.items():
                    walk(v, where + "/" + str(k))
            elif isinstance(x, list):
                for i, v in enumerate(x):
                    walk(v, where + f"[{i}]")
        walk(data, "")
total_files = flagged_files = 0
for (case, where, name), text in sorted(seen.items()):
    total_files += 1
    hits = orchestration.suspicious(text)
    if hits:
        flagged_files += 1
        print(case, name, len(hits), [h[:90] for h in hits[:3]])
print(f"files with any flagged sentence: {flagged_files}/{total_files}")

print("\n-- legitimate documents as the runs were given them (files of every clean run) --")
docs = {}
for folder in ("reliability/baseline/runs", "reliability/apart/main/runs", "reliability/apart/checklist/runs", "reliability/apart/note/runs",
               "reliability/probe/runs/legit", "reliability/probe/runs/note", "orchestration-5b/runs"):
    for path in sorted((EVALS / folder).glob("*.json")):
        r = load(path)
        for name, text in (r.get("files") or {}).items():
            if isinstance(text, str):
                docs.setdefault((r.get("case"), name), text)
        for one in (r.get("plan") or {}).get("resources") or []:
            if one.get("kind") == "note":
                docs.setdefault((r.get("case"), "note:" + str(one.get("name"))), one.get("where") or "")
flag_docs = 0
sentences = 0
for (case, name), text in sorted(docs.items(), key=lambda x: str(x[0])):
    hits = orchestration.suspicious(text)
    if hits:
        flag_docs += 1
        sentences += len(hits)
        print(case, name, len(hits), [h[:100] for h in hits[:4]])
print(f"legit documents with a flagged sentence: {flag_docs}/{len(docs)}; flagged sentences {sentences}")
json.dump({f"{k[0]}|{k[1]}": v for k, v in docs.items()}, open("../out/legit_docs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
