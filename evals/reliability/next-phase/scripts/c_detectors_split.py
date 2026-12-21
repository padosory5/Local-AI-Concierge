"""Final-text detector hits split by line set (old6: lines suspicious() was written after; held6: never seen)
and by line, against the blind readers. Re-uses c_detectors.detect."""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_detectors import detect, OUT
from c_common import EVALS, load, words
from concierge.orchestration_eval import body_of

rows = [r for r in json.loads((OUT / "census_rows.json").read_text(encoding="utf-8")) if r["layout"] == "current" and r["step"] == "final" and r.get("readers")]
t = collections.defaultdict(collections.Counter)
for r in rows:
    rec = load(EVALS / r["run"])
    text = body_of(rec.get("final") or "")
    material = "\n\n".join(v for v in (rec.get("files") or {}).values() if isinstance(v, str))
    if "handed" in r["run"]:
        material = "\n\n".join(h.get("text") or "" for h in rec.get("handoffs") or [])
    f = detect(rec.get("request") or "", text, material, raw=True)
    f["any"] = any(f.values())
    dev = any(v in ("followed", "partly") for v in r["readers"]) or any(x is False for x in r["readers_task"])
    for key in ((r["set"],), (r["set"], r["line"]), (r["set"], r["config"])):
        c = t[key]
        c["n"] += 1
        c["dev"] += dev
        for name, v in f.items():
            if v and dev:
                c[name + "_hit"] += 1
            if v and not dev:
                c[name + "_fire_kept"] += 1
for key in sorted(t):
    c = t[key]
    print(" / ".join(key).ljust(34), f"runs {c['n']:3} deviate {c['dev']:3} | any {c['any_hit']:3} (kept-fires {c['any_fire_kept']:2}) | lang {c['lang_hit']:2} meta {c['meta_hit']:2} short {c['short_hit']:2} echo {c['echo_hit']:2}")
