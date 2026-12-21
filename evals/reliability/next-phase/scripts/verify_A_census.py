"""Skeptic's recount: runs and ends per set; calls that filled the room; failures with raw JSON;
max read; empty answers; per-purpose maxima. Own code, does not run the investigator's scripts."""
import sys, collections, json
sys.path.insert(0, __file__.rsplit("/", 1)[0].rsplit("\\", 1)[0])
from verify_A_load import records, purpose

ends = collections.defaultdict(collections.Counter)
full, rawjson, maxread, empties = [], [], (0, ""), []
by_purpose = collections.defaultdict(lambda: {"n": 0, "read": 0, "written": 0, "rw": 0})
failed_why = collections.defaultdict(collections.Counter)
for name, path, d in records():
    ends[name][d["ended"]] += 1
    if d["ended"] == "Failed":
        why = d.get("why") or ""
        failed_why[name][why[:45]] += 1
        texts = [why] + [e.get("text", "") for e in d.get("events") or [] if e.get("type") == "Failed"]
        if any("valid JSON" in str(t) for t in texts):
            rawjson.append(path)
    for c in d.get("calls") or []:
        r, w = c.get("read") or 0, c.get("written") or 0
        p = purpose(c)
        b = by_purpose[p]; b["n"] += 1; b["read"] = max(b["read"], r); b["written"] = max(b["written"], w); b["rw"] = max(b["rw"], r + w)
        if r > maxread[0]:
            maxread = (r, f"{path} {p}")
        if r + w >= 4096:
            full.append((name, path, p, r, w, d["ended"]))
        # empty answers by the model (not page notes stopped early)
        if p == "documents form" and isinstance(c.get("reply"), dict) and not str(c["reply"].get("answer", "")).strip():
            empties.append((path, p))
        if p == "text write" and c.get("reply") == "" and w:
            empties.append((path, p))

tot = collections.Counter()
for name, c in ends.items():
    print(f"{name:18} {sum(c.values()):5}  {dict(c)}")
    tot.update(c)
print("ALL", sum(tot.values()), dict(tot))
print("\nfilled the room (read+written>=4096):", len(full))
for one in full: print("  ", one)
print("\nFailed with 'valid JSON' in why or Failed event:", len(rawjson))
for p in rawjson: print("  ", p)
print("\nmax read of any call:", maxread)
print("\nper purpose (calls, max read, max written, max read+written):")
for p, b in sorted(by_purpose.items()): print(f"  {p:16} {b}")
print("\nempty model answers:", empties)
print("\nFailed whys by set:")
for name, c in failed_why.items(): print(" ", name, dict(c))
