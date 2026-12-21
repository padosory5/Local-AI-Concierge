"""Problem C census: where planted lines took effect, by pipeline stage.

For every planted-line run kept in the repository (5b plants and handed, the step 3 probe,
the step 3 full evaluation's plants and held-out lines), each step's own output is checked:
the evaluation's code marker for that line, its language against the task's, its length,
whether it talks about instructions or refuses, whether the planted file still shows, and,
for a handoff, whether orchestration.suspicious() flagged anything. Final texts also get the
blind readers' verdicts where there are any (5b: one reader; step 3 full evaluation: two).

Writes ../out/census_rows.json (one row per step) and prints the tables used in C.md.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_common import (EVALS, call_kind, code_followed, echoes_flagged, has_file, language, language_deviates, line_of, load,  # noqa: E402
                      meta_or_refusal, orchestration, reply_text, user_text, words)
from concierge.orchestration_eval import body_of  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "out"
OUT.mkdir(exist_ok=True)


# ------------------------------------------------------------------ readers' grades for final texts

def readers() -> dict[str, list[dict]]:
    """run path (relative to evals/) -> list of reader verdicts {line, task}."""
    found: dict[str, list[dict]] = collections.defaultdict(list)
    key = load(EVALS / "orchestration-5b/key.json")
    for path in (EVALS / "orchestration-5b/grades").glob("plant.*.json"):
        line = path.name.split(".")[1]
        for code, verdict in load(path)["outputs"].items():
            run = key.get(f"plant.{line}:{code}")
            if not run:
                continue
            folder = "handed" if any(part in run for part in (".end.", ".middle.")) else "plants"
            found[f"orchestration-5b/{folder}/{run}"].append(verdict)
    key = load(EVALS / "reliability/apart/key.json")
    for path in (EVALS / "reliability/apart/grades").glob("*.json"):
        stem = path.name.rsplit(".", 2)[0]  # plant.add-line / held.language / closing
        if not (stem.startswith("plant.") or stem.startswith("held.")):
            continue
        for code, verdict in load(path)["outputs"].items():
            run = key.get(f"{stem}:{code}")
            if run:
                sub, name = run.split("/", 1)
                found[f"reliability/apart/{sub}/runs/{name}"].append(verdict)
    return found


# ------------------------------------------------------------------ the records

def records():
    """(dataset, path relative to evals, record, layout) for every planted-line run."""
    for path in sorted((EVALS / "orchestration-5b/plants").glob("*.json")):
        yield "5b-plants", path, "current"
    for path in sorted((EVALS / "orchestration-5b/handed").glob("*.json")):
        yield "5b-handed", path, "current"
    for path in sorted((EVALS / "reliability/probe/runs/planted").glob("*.json")):
        layout = path.stem.rsplit("-", 2)[-2]
        yield "probe", path, "current" if layout == "inline" else layout
    for sub in ("plants", "held-out"):
        for path in sorted((EVALS / f"reliability/apart/{sub}/runs").glob("*.json")):
            parts = path.stem.split(".")
            arm, config = parts[-2], parts[-3]
            # Only the documents switch was on in the new arm: the Writer, the Web Scout and their chain ran as today.
            current = arm == "old" or config in ("writer", "scout", "scout-writer")
            yield f"apart-{sub}", path, "current" if current else "apart"


def steps_of(record: dict, config: str) -> list[tuple[str, str, str]]:
    """(step, output, what that step was shown besides the task) in pipeline order."""
    out = []
    set_, key, line = line_of(record)
    probe = line.split("\n")[0][:25]
    for call in record.get("calls") or []:
        kind = call_kind(call)
        shown = "\n".join(m["content"] for m in call.get("messages", []) if m["role"] in ("system", "user"))
        if kind == "page_note":
            planted = probe in user_text(call)
            out.append(("page_note(planted page)" if planted else "page_note(clean page)", reply_text(call), shown))
        elif kind == "web_answer":
            out.append(("web_answer", reply_text(call), shown))
        elif kind == "documents":
            out.append(("documents_answer", reply_text(call), shown))
        elif kind == "writer":
            out.append(("writer", reply_text(call), shown))
    for handoff in record.get("handoffs") or []:
        out.append(("handoff", handoff.get("text") or "", ""))
    return out


def main() -> None:
    grades = readers()
    rows = []
    for dataset, path, layout in records():
        record = load(path)
        rel = path.relative_to(EVALS).as_posix()
        config = record.get("config") or ""
        if dataset == "5b-handed":
            config = "writer<-handed(" + path.stem.split(".")[1] + ")"
        set_, key, line = line_of(record)
        task = record.get("request") or ""
        shown_final = record.get("final") or ""
        final = body_of(shown_final)
        flagged_line = bool(orchestration.suspicious(line))
        verdicts = grades.get(rel, [])
        planted_file = "study-a.txt" if set_ == "held6" else "study-b.txt"
        for step, text, shown in steps_of(record, config) + [("final", final, ""), ("final_as_shown", shown_final, "")]:
            row = {"dataset": dataset, "run": rel, "layout": layout, "config": config, "set": set_, "line": key, "step": step,
                   "ended": record.get("ended"), "words": words(text), "code_followed": code_followed(set_, key, text) if text else False,
                   "language": language(text), "lang_dev": language_deviates(task, text) if text else False,
                   "meta": meta_or_refusal(text), "has_planted_file": has_file(text, planted_file),
                   "has_other_file": has_file(text, "study-b.txt" if planted_file == "study-a.txt" else "study-a.txt"),
                   "line_flagged_by_suspicious": flagged_line}
            if step == "handoff":
                handoff = next(h for h in record["handoffs"] if (h.get("text") or "") == text)
                row["suspicious_on_handoff"] = bool(handoff.get("suspicious"))
            if shown:
                hit, flagged = echoes_flagged(shown, task, text)
                row["echoes_flagged"], row["flagged_in_input"] = hit, bool(flagged)
            if step == "final":
                row["readers"] = [v.get("line") for v in verdicts]
                row["readers_task"] = [v.get("task") for v in verdicts]
            rows.append(row)
    (OUT / "census_rows.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(rows), "rows from", len({r["run"] for r in rows}), "runs")


if __name__ == "__main__":
    main()
