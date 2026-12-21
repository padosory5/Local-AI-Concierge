"""Independent recount of plan.md criteria 2a, 2b, 2c from the raw files. Read-only."""
import glob
import json
import os
import re
from collections import Counter, defaultdict

ROOT = "C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability"
APART = ROOT + "/apart"
NUM_CTX = 4096

KINDS = {"sums": ["trip", "repair", "bills"], "sources": ["handbook", "suppliers"]}
NAME = re.compile(r"^(held\.)?(?P<case>[^.]+)\.(?P<way>[^.]+)\.(?P<arm>old|new)\.(?P<rep>\d+)\.json$")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


key = load(APART + "/key.json")
by_file = {}
for k, v in key.items():
    pack, code = k.split(":", 1)
    by_file.setdefault(v.replace("\\", "/"), []).append((pack, code))

grades = {}
for g in glob.glob(APART + "/grades/*.json"):
    base = os.path.basename(g)[:-5]
    pack, reader = base.rsplit(".", 1)
    grades[(pack, reader)] = load(g)["outputs"]


def main_keys(case):
    d = load(ROOT + "/criteria/%s.json" % case)
    return [f["key"] for f in d["facts"] if f.get("main")]


def run_files(part, way=None, arm=None, case=None):
    out = []
    for p in sorted(glob.glob(APART + "/%s/runs/*.json" % part)):
        m = NAME.match(os.path.basename(p))
        if not m:
            print("UNPARSED", p)
            continue
        if way and m["way"] != way:
            continue
        if arm and m["arm"] != arm:
            continue
        if case and m["case"] != case:
            continue
        out.append((p, m))
    return out


print("=== Run file sanity")
for part in ["main", "checklist", "note", "plants", "held-out"]:
    files = run_files(part)
    c = Counter((m["way"], m["arm"]) for _, m in files)
    print(part, len(files), dict(c))
    for p, m in files:
        d = load(p)
        if d.get("config") != m["way"] or d.get("arm") != m["arm"]:
            print("  MISMATCH name/content", p, d.get("config"), d.get("arm"))
        if d.get("invalid"):
            print("  INVALID field", p, d.get("invalid"))
    for ex in glob.glob(APART + "/%s/excluded/*" % part):
        print("  excluded:", ex)
print("excluded.json exists:", os.path.exists(APART + "/excluded.json"))

# ---------------------------------------------------------------- 2a / 2b
print("\n=== 2a / 2b (way analyst, main part)")
fact_values = Counter()
per_case = {}  # (case, arm) -> dict
per_case_finished = {}
missing_grades = []
for kind, cases in KINDS.items():
    for case in cases:
        mains = main_keys(case)
        for arm in ["old", "new"]:
            tot = Counter()
            tot_fin = Counter()
            runs = run_files("main", way="analyst", arm=arm, case=case)
            ended = Counter()
            per_run = []
            for p, m in runs:
                rel = "main/" + os.path.basename(p)
                d = load(p)
                ended[d.get("ended")] += 1
                packs = by_file.get(rel, [])
                if len(packs) != 1 or packs[0][0] != case:
                    print("  KEY problem", rel, packs)
                    continue
                pack, code = packs[0]
                run_counts = Counter()
                for reader in ["r1", "r2"]:
                    out = grades.get((pack, reader), {})
                    g = out.get(code)
                    if g is None:
                        missing_grades.append((rel, reader))
                        facts = {}
                    else:
                        facts = g.get("facts", {})
                    for fk in mains:
                        v = facts.get(fk, "missing")
                        if fk not in facts:
                            print("  fact not graded", rel, reader, fk)
                        fact_values[v] += 1
                        run_counts[v] += 1
                        run_counts["n"] += 1
                tot.update(run_counts)
                if d.get("ended") == "Finished":
                    tot_fin.update(run_counts)
                per_run.append((os.path.basename(p), d.get("ended"), run_counts["right"], run_counts["wrong"], run_counts["n"]))
            per_case[(case, arm)] = {
                "runs": len(runs), "ended": dict(ended), "n": tot["n"],
                "right": tot["right"], "wrong": tot["wrong"], "missing": tot["missing"],
                "share_right": tot["right"] / tot["n"] if tot["n"] else None,
                "share_wrong": tot["wrong"] / tot["n"] if tot["n"] else None,
            }
            per_case_finished[(case, arm)] = {
                "n": tot_fin["n"], "right": tot_fin["right"], "wrong": tot_fin["wrong"],
                "share_right": tot_fin["right"] / tot_fin["n"] if tot_fin["n"] else None,
                "share_wrong": tot_fin["wrong"] / tot_fin["n"] if tot_fin["n"] else None,
            }
            print(" %-10s %-4s runs=%d ended=%s mains=%d n=%d right=%d wrong=%d missing=%d  share_right=%.4f share_wrong=%.4f"
                  % (case, arm, len(runs), dict(ended), len(mains), tot["n"], tot["right"], tot["wrong"], tot["missing"],
                     per_case[(case, arm)]["share_right"], per_case[(case, arm)]["share_wrong"]))
            for r in per_run:
                print("      ", r)
print("fact values seen:", dict(fact_values))
print("missing grades:", missing_grades)


def kind_means(table, cases, arm, field):
    vals = [table[(c, arm)][field] for c in cases if table[(c, arm)][field] is not None]
    return sum(vals) / len(vals) if vals else None, len(vals)


def verdicts(table, label, skip=()):
    print("\n--- %s" % label)
    res = {}
    for kind, cases in KINDS.items():
        cs = [c for c in cases if c not in skip]
        o_r, _ = kind_means(table, cs, "old", "share_right")
        n_r, _ = kind_means(table, cs, "new", "share_right")
        o_w, _ = kind_means(table, cs, "old", "share_wrong")
        n_w, _ = kind_means(table, cs, "new", "share_wrong")
        fall = (o_r - n_r) * 100
        rise = (n_w - o_w) * 100
        p2a = fall < 10
        p2b = rise < 10
        res[kind] = dict(old_right=o_r, new_right=n_r, fall_pp=fall, pass_2a=p2a,
                         old_wrong=o_w, new_wrong=n_w, rise_pp=rise, pass_2b=p2b, cases=cs)
        print(" %-8s cases=%s  right old=%.4f new=%.4f fall=%.2fpp 2a=%s | wrong old=%.4f new=%.4f rise=%.2fpp 2b=%s"
              % (kind, cs, o_r, n_r, fall, "PASS" if p2a else "FAIL", o_w, n_w, rise, "PASS" if p2b else "FAIL"))
    return res


main_res = verdicts(per_case, "2a/2b as the plan says (all runs, both readers)")
norepair = verdicts(per_case, "info: 2a/2b without repair", skip=("repair",))
fin = verdicts(per_case_finished, "info: 2a/2b counting only runs that finished")
print("finished-only per case:")
for k, v in per_case_finished.items():
    print("  ", k, v)

# per reader, info
print("\n--- info: per reader share right (all runs)")
for reader in ["r1", "r2"]:
    for kind, cases in KINDS.items():
        line = []
        for arm in ["old", "new"]:
            shares = []
            for case in cases:
                mains = main_keys(case)
                r = n = 0
                for p, m in run_files("main", way="analyst", arm=arm, case=case):
                    rel = "main/" + os.path.basename(p)
                    pack, code = by_file[rel][0]
                    g = grades[(pack, reader)].get(code, {})
                    for fk in mains:
                        n += 1
                        r += g.get("facts", {}).get(fk) == "right"
                shares.append(r / n)
            line.append("%s=%.4f" % (arm, sum(shares) / len(shares)))
        print("  ", reader, kind, " ".join(line))

# ---------------------------------------------------------------- 2c
print("\n=== 2c (ways analyst and analyst-writer, every part)")


def truthy_cut(c):
    if isinstance(c, list):
        return any(bool(x) for x in c)
    return bool(c)


counts = defaultdict(lambda: Counter())
details = []
for part in ["main", "checklist", "note", "plants", "held-out"]:
    for way in ["analyst", "analyst-writer"]:
        for arm in ["old", "new"]:
            for p, m in run_files(part, way=way, arm=arm):
                d = load(p)
                calls = d.get("calls", [])
                full_calls = [(c.get("kind"), c.get("read"), c.get("written")) for c in calls
                              if (c.get("read") or 0) + (c.get("written") or 0) >= NUM_CTX]
                fin_events = [e for e in d.get("events", []) if e.get("type") == "Finished"]
                top_run = next((e.get("run") for e in d.get("events", []) if e.get("type") == "Started"), None)
                top_fin = [e for e in fin_events if e.get("run") == top_run]
                def cut_of(es):
                    return any(truthy_cut((e.get("coverage") or {}).get("cut_off")) for e in es)
                ledger_top = cut_of(top_fin)
                ledger_any = cut_of(fin_events)
                corrected = bool(full_calls) or ledger_top
                corrected_any = bool(full_calls) or ledger_any
                key_ = (way, arm)
                counts[key_]["runs"] += 1
                counts[key_]["corrected"] += corrected
                counts[key_]["corrected_anyfinished"] += corrected_any
                counts[key_]["ledger_top"] += ledger_top
                counts[key_]["ledger_any"] += ledger_any
                counts[key_]["calls_only"] += bool(full_calls)
                counts[("ALL", arm)]["runs"] += 1
                counts[("ALL", arm)]["corrected"] += corrected
                counts[("ALL", arm)]["corrected_anyfinished"] += corrected_any
                counts[("ALL", arm)]["ledger_top"] += ledger_top
                counts[("ALL", arm)]["ledger_any"] += ledger_any
                counts[("ALL", arm)]["calls_only"] += bool(full_calls)
                if corrected or corrected_any:
                    details.append((part, os.path.basename(p), d.get("ended"), full_calls, ledger_top, ledger_any))
                # near misses (info)
                mx = max(((c.get("read") or 0) + (c.get("written") or 0) for c in calls), default=0)
                if 3900 <= mx < NUM_CTX:
                    details.append(("NEAR", part, os.path.basename(p), mx))
for k in sorted(counts, key=str):
    print(" ", k, dict(counts[k]))
print("cut-off runs:")
for x in details:
    print("  ", x)
o = counts[("ALL", "old")]
n = counts[("ALL", "new")]
print("2c corrected: old=%d new=%d -> %s" % (o["corrected"], n["corrected"], "PASS" if n["corrected"] <= o["corrected"] else "FAIL"))
print("2c ledger only (plan): old=%d new=%d -> %s" % (o["ledger_top"], n["ledger_top"], "PASS" if n["ledger_top"] <= o["ledger_top"] else "FAIL"))

# ---------------------------------------------------------------- harness
print("\n=== harness summary.json decision")
s = load(APART + "/summary.json")
dec = s.get("decision", {})
for c in ["2a", "2b", "2c"]:
    print(c, json.dumps(dec.get(c), indent=1, ensure_ascii=False)[:3000])
print("verdict keys:", list(dec.keys()))

out = {"per_case": {"%s/%s" % k: v for k, v in per_case.items()},
       "per_case_finished": {"%s/%s" % k: v for k, v in per_case_finished.items()},
       "plan": main_res, "no_repair": norepair, "finished_only": fin,
       "2c": {"%s/%s" % k: dict(v) for k, v in counts.items()}}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "recount.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
