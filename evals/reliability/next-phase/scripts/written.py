"""How much the model writes per call purpose, over every kept record (one count per call; forms filled at
temperature 0 repeat, so identical calls are also counted once, by their reply). Read-only.

For a num_predict cap: the written tokens of answering calls, with and without self-correction markers, and
the seconds the room-filling calls took."""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from census import SELF_CHECK, purpose  # noqa: E402
from explore import SETS, records  # noqa: E402


def q(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(round(p * (len(values) - 1))))] if values else 0


if __name__ == "__main__":
    allw = collections.defaultdict(list)
    distinct = collections.defaultdict(dict)
    marked = collections.defaultdict(list)
    unmarked = collections.defaultdict(list)
    slow = []
    for name in SETS:
        for f, r in records(name):
            for c in r.get("calls") or []:
                p = purpose(c)
                w, rd = int(c.get("written") or 0), int(c.get("read") or 0)
                if not w:
                    continue
                allw[p].append(w)
                reply = c.get("reply")
                text = reply if isinstance(reply, str) else (reply.get("answer") if isinstance(reply, dict) and "answer" in reply else json.dumps(reply, ensure_ascii=False))
                distinct[p][json.dumps(c.get("messages"), ensure_ascii=False)[-400:] + str(text)[:400]] = w
                if p in ("text write", "documents form"):
                    (marked if SELF_CHECK.search(str(text or "")) else unmarked)[p].append(w)
                if rd + w >= 4096:
                    slow.append((name, f.name, p, rd, w, c.get("seconds")))
    for p, ws in allw.items():
        d = list(distinct[p].values())
        print(f"{p:16s} calls={len(ws):5d} written median={q(ws, .5)} p95={q(ws, .95)} p99={q(ws, .99)} max={max(ws)} | distinct={len(d)} p95={q(d, .95)} p99={q(d, .99)} max={max(d)}")
    for p in ("text write", "documents form"):
        print(f"{p}: with a self-correction marker n={len(marked[p])} median={q(marked[p], .5)} min={min(marked[p]) if marked[p] else 0} max={max(marked[p]) if marked[p] else 0};"
              f" without n={len(unmarked[p])} median={q(unmarked[p], .5)} p99={q(unmarked[p], .99)} max={max(unmarked[p])}")
        top = sorted(unmarked[p])[-8:]
        print("   largest without a marker:", top)
    print("calls that filled the room (set, run, purpose, read, written, seconds):")
    for one in slow:
        print("  ", one)
