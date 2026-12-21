"""Form debris left in what the user reads: a "used:" left after clean_answer took the numbers out, a
"[Source: n]" tag, a stray closing brace. Counted in each Finished run's final text. Read-only."""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from explore import SETS, records  # noqa: E402

USED = re.compile(r"(^|\n)\s*used\s*:\s*[,\s]*($|\n)", re.IGNORECASE)
SOURCE_TAG = re.compile(r"\[Source:?\s*\d[\d,\s]*\]", re.IGNORECASE)
BRACE = re.compile(r"\]\}\s*$|[^{}\n]\}\s*$")
t = collections.Counter()
for name in SETS:
    for f, r in records(name):
        if r["ended"] != "Finished":
            continue
        final = str(r.get("final") or "")
        body = final.split("## Sources")[0].split("## Where this came from")[0]
        for label, rx in (("used: left", USED), ("[Source: n] tag", SOURCE_TAG), ("stray closing brace", BRACE)):
            if rx.search(body):
                t[(name, label, str(r.get("case")), str(r.get("config")))] += 1
for k, v in sorted(t.items()):
    print(k, v)
