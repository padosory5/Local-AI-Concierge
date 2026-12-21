"""Skeptic's recount: complete form replies against their kept schema (own validator); answering calls
that wrote >1000 tokens and stopped on their own, and how many carry second thoughts; writing speed."""
import sys, re, collections, json, statistics
sys.path.insert(0, __file__.rsplit("/", 1)[0].rsplit("\\", 1)[0])
from verify_A_load import records, purpose
from verify_A_marks import STRICT

def valid(v, s):
    t = s.get("type")
    if "enum" in s and v not in s["enum"]: return False
    if t == "object":
        if not isinstance(v, dict): return False
        if any(k not in v for k in s.get("required", [])): return False
        return all(valid(v[k], sub) for k, sub in (s.get("properties") or {}).items() if k in v)
    if t == "array":
        if not isinstance(v, list): return False
        if len(v) < s.get("minItems", 0) or len(v) > s.get("maxItems", 10**9): return False
        return all(valid(x, s.get("items") or {}) for x in v)
    if t == "string": return isinstance(v, str)
    if t == "integer": return isinstance(v, int) and not isinstance(v, bool)
    if t == "number": return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == "boolean": return isinstance(v, bool)
    return True

ok = bad = noschema = broken = 0
bads = []
long_calls, speeds = [], collections.defaultdict(list)
for name, path, d in records():
    for c in d.get("calls") or []:
        p = purpose(c)
        if c.get("kind") == "form":
            if c.get("reply") is None:
                broken += 1
            elif not c.get("schema"):
                noschema += 1
            elif valid(c["reply"], c["schema"]):
                ok += 1
            else:
                bad += 1; bads.append((path, p))
        r, w = c.get("read") or 0, c.get("written") or 0
        if p in ("documents form", "text write", "web answer form") and w > 1000 and r + w < 4096:
            text = c["reply"] if isinstance(c.get("reply"), str) else json.dumps(c.get("reply"), ensure_ascii=False)
            long_calls.append((path, p, w, bool(STRICT.search(text or ""))))
        if w > 200 and c.get("seconds"):
            speeds[p].append(w / c["seconds"])
print(f"forms with schema and reply: valid {ok}, invalid {bad}; reply but no schema kept {noschema}; reply None {broken}")
for b in bads[:10]: print("  invalid:", b)
print(f"\nanswering calls >1000 written, ended on their own: {len(long_calls)}; with markers {sum(x[3] for x in long_calls)}")
for x in long_calls: print("  ", x)
print("\nwritten/seconds for calls writing >200 tokens:")
for p, v in speeds.items(): print(f"  {p:16} n={len(v)} median={statistics.median(v):.0f} min={min(v):.0f} max={max(v):.0f}")
