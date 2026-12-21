"""The web way's semantically empty or thinned answers, over every kept record. Read-only.

- Finished runs whose answer is the engine's fallback "What each page says is listed below."
  (every point of the form was dropped, or the form held none: execution.py, _from_web);
- runs where the step "Left out N points" was told, and how many points;
- page notes that were "NOTHING RELEVANT" (execution._sift returns no lines), per layout;
- runs that failed "The search found pages, and none of them could be opened or said anything".
"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from census import purpose  # noqa: E402
from explore import SETS, records  # noqa: E402

FALLBACK = "What each page says is listed below."
LEFT = re.compile(r"Left out (\d+) points? of the answer")

if __name__ == "__main__":
    for name in SETS:
        fallback, left_runs, left_points, web_runs, none_rel, notes, failed_none = (collections.Counter() for _ in range(7))
        examples = []
        for f, r in records(name):
            cfg = str(r.get("config") or "?")
            layout = str(r.get("layout") or r.get("arm") or "")
            key = (cfg, layout) if layout else (cfg,)
            calls = r.get("calls") or []
            if not any(purpose(c) == "web answer form" for c in calls) and "Failed" != r["ended"]:
                continue
            web_runs[key] += 1
            for c in calls:
                if purpose(c) == "page note":
                    notes[key] += 1
                    if "NOTHING RELEVANT" in str(c.get("reply") or "").upper():
                        none_rel[key] += 1
            for e in r.get("events") or []:
                m = LEFT.search(str(e.get("text") or ""))
                if m:
                    left_runs[key] += 1
                    left_points[key] += int(m.group(1))
            if r["ended"] == "Finished" and FALLBACK in str(r.get("final") or ""):
                # the fallback stands where the answer would be: in a chain it is inside the first step's part
                fallback[key] += 1
                examples.append(f"{f.name}")
            if r["ended"] == "Failed" and "none of them could be opened or said anything" in str(r.get("why") or ""):
                failed_none[key] += 1
        print(f"== {name}")
        print("   runs with a web answer form (or failed):", dict(web_runs))
        print("   page notes:", dict(notes), " NOTHING RELEVANT:", dict(none_rel))
        print("   runs where points were left out:", dict(left_runs), " points left out:", dict(left_points))
        print("   Finished with the fallback line:", dict(fallback), examples[:10])
        print("   Failed: none could be opened or said anything:", dict(failed_none))
