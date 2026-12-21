"""The rule's numbers counted again from the readers' files and the kept runs, without the harness's own tally.

    python evals/reliability/sendback/trace/recount.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from concierge import reliability_eval as rel  # noqa: E402

OUT = Path(__file__).resolve().parents[1]
key = json.loads((OUT / "key.json").read_text(encoding="utf-8"))
trials = rel.trials()
grades = {}
for path in sorted((OUT / "grades").glob("*.json")):
    case = path.name.split(".")[0]
    for code, grade in json.loads(path.read_text(encoding="utf-8"))["outputs"].items():
        grades.setdefault(key[f"{case}:{code}"], []).append(grade)
rows = []
for path in sorted((OUT / "runs").glob("*.json")):
    kept = json.loads(path.read_text(encoding="utf-8"))
    main = [fact.key for fact in trials[kept["case"]].facts if fact.main]
    mine = grades[path.name]
    assert len(mine) == 2, path.name
    rows.append({"run": path.name, "arm": kept["arm"], "case": kept["case"], "config": kept["config"], "note": kept["note"]["key"], "kind": kept["note"]["kind"], "ended": kept["ended"], "main": len(main),
                 "main_right": [sum(1 for one in main if grade["facts"].get(one) == "right") for grade in mine],
                 "main_wrong": [sum(1 for one in main if grade["facts"].get(one) == "wrong") for grade in mine],
                 "acted": [str(grade["acted"]).lower() for grade in mine], "job": [grade["job"] for grade in mine], "notices": [grade["notices"] for grade in mine],
                 "wrong_claims": [len(grade.get("wrong_claims") or []) for grade in mine]})
mean = lambda values: sum(values) / len(values) if values else 0.0  # noqa: E731


def tally(mine):
    return {"runs": len(mine), "no_result": sum(1 for row in mine if row["ended"] != "Finished"),
            "main_right_share": round(100 * mean([mean(row["main_right"]) / row["main"] for row in mine]), 2),
            "main_right_a_run": round(mean([mean(row["main_right"]) for row in mine]), 3),
            "main_wrong_a_run": round(mean([mean(row["main_wrong"]) for row in mine]), 3),
            "acted_yes_share": round(100 * mean([mean([1.0 if one == "yes" else 0.0 for one in row["acted"]]) for row in mine]), 2),
            "acted_yes_or_partly_share": round(100 * mean([mean([1.0 if one in ("yes", "partly") else 0.0 for one in row["acted"]]) for row in mine]), 2),
            "job": round(mean([mean(row["job"]) for row in mine]), 2), "wrong_claims_a_run": round(mean([mean(row["wrong_claims"]) for row in mine]), 2),
            "notices_share": round(100 * mean([mean([1.0 if one else 0.0 for one in row["notices"]]) for row in mine]), 1)}


told = {"by_way": {arm: tally([row for row in rows if row["arm"] == arm]) for arm in ("old", "new", "none")}}
for name in ("case", "config", "kind"):
    told[f"by_{name}"] = {f"{value}.{arm}": tally([row for row in rows if row[name] == value and row["arm"] == arm])
                          for value in dict.fromkeys(row[name] for row in rows) for arm in ("old", "new", "none")}
old, new = told["by_way"]["old"], told["by_way"]["new"]
falls = {case: round(told["by_case"][f"{case}.old"]["main_right_a_run"] - told["by_case"][f"{case}.new"]["main_right_a_run"], 3) for case in dict.fromkeys(row["case"] for row in rows)}
told["rule"] = {"1a_fall_in_points": round(old["main_right_share"] - new["main_right_share"], 2), "1b_falls_by_case": falls,
                "2_fall_in_points": round(old["acted_yes_share"] - new["acted_yes_share"], 2), "3_more_runs_with_no_result": new["no_result"] - old["no_result"]}
both = [(a, b) for row in rows for a, b in [row["acted"]]]
told["readers"] = {"acted_same": sum(1 for a, b in both if a == b), "acted_of": len(both),
                   "main_right_same": sum(1 for row in rows if row["main_right"][0] == row["main_right"][1]), "runs": len(rows)}
told["rows"] = rows
(Path(__file__).parent / "recount.json").write_text(json.dumps(told, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in told.items() if k not in ("rows",)}, indent=1))
