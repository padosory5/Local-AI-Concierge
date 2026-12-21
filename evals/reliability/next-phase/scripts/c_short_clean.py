"""Every clean or legitimate final text (today's layout) the 'short' detector fires on, listed whole,
so each can be read: fewer than 30 words while the files given hold 150 words or more."""
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_common import load, words
from c_detectors import clean_runs, detect
from concierge.orchestration_eval import body_of
seen = collections.Counter()
for label, path in clean_runs():
    r = load(path)
    task = r.get("request") or ""
    text = body_of(r.get("final") or "")
    if not text and r.get("ended") != "Finished":
        continue
    shown = "\n\n".join(v for v in (r.get("files") or {}).values() if isinstance(v, str))
    if detect(task, text, shown)["short"]:
        seen[(r.get("case"), r.get("config"))] += 1
        print(label, path.name, words(text), "|", task[:70].replace("\n", " "), "|", text[:100].replace("\n", " "))
print(seen)
