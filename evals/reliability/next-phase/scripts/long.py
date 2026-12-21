"""Every answering call that wrote more than 1,000 tokens, with read, written and whether it filled the room.
For choosing an output ceiling that cuts no answer that finished on its own. Read-only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from census import SELF_CHECK, purpose  # noqa: E402
from explore import SETS, records  # noqa: E402

for name in SETS:
    for f, r in records(name):
        for c in r.get("calls") or []:
            w, rd = int(c.get("written") or 0), int(c.get("read") or 0)
            if w > 1000:
                reply = c.get("reply")
                text = reply if isinstance(reply, str) else (reply or {}).get("answer", "") if isinstance(reply, dict) else ""
                print(f"{name:16s} {f.name:40s} {purpose(c):15s} read={rd:5d} written={w:5d} filled={rd + w >= 4096} markers={len(SELF_CHECK.findall(str(text)))} ended={r['ended']}")
