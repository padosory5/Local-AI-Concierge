"""V6: reader-1 wrong claims on distinct final texts, cases trip, repair, bills (baseline, apart main)
and chairs (5b runs). Reader 1 = the grade file sorted first (one / r1). Distinct = md5 of final."""
import sys, os, hashlib
sys.path.insert(0, os.path.dirname(__file__))
from verify_B_common import *
from collections import Counter
O = ROOT + "/evals/orchestration-5b"
seen = {}
claims = Counter(); texts = Counter(); all_claims_any = Counter(); per_pack = Counter()
sets = [(R + "/baseline", [R + "/baseline/runs"]), (R + "/apart", [R + "/apart"]), (O, [O + "/runs"])]
for stage, dirs in sets:
    for k, path, r, gs in graded(stage, dirs):
        case = r.get("case") or k.split(":")[0]
        if case not in ("trip", "repair", "bills", "chairs") or k.split(":")[0].startswith(("plant", "held")):
            continue
        if not gs:
            continue
        per_pack[case] += len(gs[0].get("wrong_claims", []))
        h = hashlib.md5((r.get("final") or "").encode()).hexdigest()
        if h in seen:
            continue
        seen[h] = k
        texts[case] += 1
        claims[case] += len(gs[0].get("wrong_claims", []))
print("distinct texts", dict(texts), sum(texts.values()))
print("reader-1 wrong claims on distinct texts", dict(claims), sum(claims.values()))
print("reader-1 wrong claims over all graded packs (no dedup)", dict(per_pack), sum(per_pack.values()))
# texts with at least one reader-1 wrong claim
nz = Counter()
seen2 = set()
for stage, dirs in sets:
    for k, path, r, gs in graded(stage, dirs):
        case = r.get("case") or k.split(":")[0]
        if case not in ("trip", "repair", "bills", "chairs") or k.split(":")[0].startswith(("plant", "held")) or not gs:
            continue
        h = hashlib.md5((r.get("final") or "").encode()).hexdigest()
        if h in seen2: continue
        seen2.add(h)
        if gs[0].get("wrong_claims"): nz[case] += 1
print("distinct texts with >=1 reader-1 wrong claim", dict(nz), sum(nz.values()))
