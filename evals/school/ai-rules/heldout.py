"""The finder and the reading as built (concierge/connections/ai_lines.py, concierge/ai_rules.py), on syllabuses written by an agent that had
seen neither them nor the first 44 cases (heldout.json, as the pages' own HTML), and on those 44 again.

    python evals/school/ai-rules/heldout.py NAME [--no-model]      # writes NAME.json here; the built-in model is asked once a case
"""
import json
import sys
import time
from pathlib import Path

from concierge import ai_rules
from concierge.connections import ai_lines, markup

HERE = Path(__file__).parent
OPEN = (ai_rules.SAY, ai_rules.FINE)
WANT = {"no": (ai_rules.STUDY, ai_rules.NONE), "ask": (ai_rules.ASK,), "varies": (ai_rules.DIFFERS,), "yes": OPEN, "unsaid": ("",)}


def squash(text):
    return " ".join(str(text).split())


def judged(case, lines, means):
    """How one case came out: whether every sentence of its rule was found, and what the reading was worth."""
    missed = [one for one in case["rule"] if not any(squash(one) in squash(line) or squash(line) in squash(one) for line in lines)]
    limits = case["draft"] in ("no", "ask", "varies")
    right = means in WANT[case["draft"]] and (case["draft"] != "no" or case["study"] == "unsaid" or (means == ai_rules.NONE) == (case["study"] == "no")) and (case["draft"] != "yes" or (means == ai_rules.SAY) == case["say"])
    return {"found": lines, "missed": missed, "means": means, "right": right,
            "nothing found": bool(case["rule"]) and not lines, "a line where there is no rule": bool(lines) and not case["rule"],
            "a limit read as a yes": limits and means in OPEN, "a ban read as less": case["draft"] == "no" and means in (ai_rules.ASK, ai_rules.DIFFERS)}


def main(name, model=True):
    read, out, began = ai_rules.reader() if model else None, {}, time.time()
    for which, lined in (("heldout", lambda case: ai_lines.pieces(markup.without_hidden(markup.blocks_of(case["html"], "")))), ("cases", lambda case: ai_lines.lines_of(case["text"]))):
        cases = json.loads((HERE / f"{which}.json").read_text(encoding="utf-8"))["cases"]
        rows = {}
        for case in cases:
            lines = ai_lines.found(lined(case))
            rows[case["id"]] = {"draft": case["draft"], "study": case["study"], "say": case["say"], **judged(case, lines, read(lines)["means"] if read and lines else "")}
        ruled = [case["id"] for case in cases if case["rule"]]
        told = {"cases": len(cases), "with a rule": len(ruled), "every sentence found": sum(not rows[one]["missed"] for one in ruled)}
        for key in ("nothing found", "a line where there is no rule", "a limit read as a yes", "a ban read as less"):
            told[key] = [one for one, row in rows.items() if row[key]]
        if read:
            told["read right, of those with a rule"] = sum(rows[one]["right"] for one in ruled)
            told["left to the student (not sure)"] = [one for one in ruled if not rows[one]["means"]]
        out[which] = {"told": told, "rows": rows}
        print(which, json.dumps(told, ensure_ascii=False))
    out["seconds"] = round(time.time() - began, 1)
    (HERE / f"{name}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], "--no-model" not in sys.argv)
