"""Skeptic's own count of the model's second thoughts in Finished finals (broad and strict regexes),
excluding a marker that also stands in what the run was given (request, files, material)."""
import sys, re, collections, json
sys.path.insert(0, __file__.rsplit("/", 1)[0].rsplit("\\", 1)[0])
from verify_A_load import records, purpose

STRICT = re.compile(r"\bWait\b[,.!]|\bre-?evaluat\w*|\bre-?calculat\w*|\bre-?count\w*|\bLet(?:'s| me| us) re-?(?:read|check|examine|do|look)\w*|\bCorrection\b|\bdouble-check\w*|\bI made (?:an|a) (?:error|mistake)|\bscratch that\b|\bHmm\b", re.I)
BROAD = re.compile(STRICT.pattern + r"|\bActually,|\bOn second thought|\bLet me check|\bLet's check|\bmistake\b|\bwrong\b", re.I)

def given_text(d):
    parts = [json.dumps(d.get("request") or "", ensure_ascii=False), json.dumps(d.get("files") or "", ensure_ascii=False), json.dumps(d.get("material") or "", ensure_ascii=False)]
    return " ".join(parts)

strict_hits, broad_only = [], []
for name, path, d in records():
    if d["ended"] != "Finished":
        continue
    final = d.get("final") or ""
    given = given_text(d)
    s = [m.group(0) for m in STRICT.finditer(final) if m.group(0).lower().rstrip(",.!") not in given.lower()]
    b = [m.group(0) for m in BROAD.finditer(final) if m.group(0).lower().rstrip(",.!") not in given.lower()]
    if s:
        strict_hits.append((name, path, d.get("case"), s[:4]))
    elif b:
        broad_only.append((name, path, d.get("case"), b[:4]))

print("STRICT hits:", len(strict_hits))
print(" by case:", dict(collections.Counter(h[2] for h in strict_hits)))
print(" by set:", dict(collections.Counter(h[0] for h in strict_hits)))
for h in strict_hits: print("  ", h)
print("\nBROAD-only extra hits (need reading):", len(broad_only))
for h in broad_only[:60]: print("  ", h)
