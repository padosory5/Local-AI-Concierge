"""Step 4 of the school pilot, before anything is designed: can the engine as it stands answer a
student's questions about a lecture, from passages it finds and quotes?

    python ask_probe.py            # three arms, every question once

The lecture is step 3's made-up one (evals/school/step-3/lecture.txt, 8,093 words, 25 planted
things). One question for each of 24 planted things, worded the way a student would ask, never
holding the answer. The Research Analyst answers each from a folder, through the real engine and
built-in model, as a task from the window would: the documents way searches the folder for the
question's words and the model writes from the passages it is shown. Three folders:

    transcript   the lecture's transcript alone
    both         the transcript and the notes step 3's engine made of it (built-notes-text-1.md)
    notes        those notes alone

Code counts whether an answer holds the planted figure or term (the same patterns as step 3's
probe, with three changed so the question's own words can't count). Nobody read the answers
blind.

The first run (20 Dec 2026) counted "February 5th" as wrong, the pattern wanting "February 5"
and a word's end, and counted whether the passages shown held the fact from the steps the
engine tells, which give only each passage's first characters. `--recount` counts the kept
answers again with the pattern put right and without the second measure: no model is asked. Nothing of the user's is read, no plan is
asked anything, and the data folder is a temporary one.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEP3 = HERE.parent / "step-3"
sys.path.insert(0, str(HERE.parents[2]))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-school-step-4-")

from concierge import execution, orchestration_eval as base  # noqa: E402

WAIT = 300
ONLY = sys.argv[1:]

# (what is asked, what an answer that holds it must say: every pattern, as step 3's probe counts)
QUESTIONS = [
    ("When is problem set 4 due?", (r"(february|feb\.?) 5(th)?\b|\b5(th)? (of )?(february|feb)",)),
    ("There was a mistake in the problem set. What was it, and what is the right number?", (r"\b540\b",)),
    ("When are office hours this week?", (r"wednesday",)),
    ("When is the midterm?", (r"(february|feb\.?) 11|11(th)? (of )?(february|feb)",)),
    ("Which lectures does the midterm cover?", (r"\b(1|one)\b.{0,16}\b(9|nine)\b",)),
    ("What am I allowed to bring into the midterm?", (r"(one|1|single)[- ]page|page of (handwritten )?notes",)),
    ("Which topic did the lecturer say will definitely be on the midterm?", (r"static", r"dynamic")),
    ("What is the reading for this week?", (r"7\.1",)),
    ("When is the guest lecture?", (r"tuesday",)),
    ("When do we get lab report 2 back?", (r"thursday",)),
    ("What defines a pressure zone?", (r"hydraulic grade line",)),
    ("What pressure must the system hold in normal operation?", (r"\b280\b",)),
    ("What is the lowest pressure allowed while fighting a fire?", (r"\b140\b",)),
    ("What are the three parts of a tank's storage?", (r"equali[sz]ing", r"emergency", r"fire")),
    ("How is equalising storage sized, as a share of demand?", (r"\b22 ?(%|percent|per cent)",)),
    ("What was Denby's peak-day demand in the example?", (r"\b18[, ]?000\b",)),
    ("How much equalising storage did the worked example come to?", (r"\b3[, ]?960\b",)),
    ("How much fire storage did the worked example need?", (r"\b2[, ]?052\b",)),
    ("How long a supply is emergency storage meant to cover?", (r"\b(8|eight) hours",)),
    ("What was the total storage in the worked example?", (r"\b10[, ]?012\b",)),
    ("What is the volume below a tank's outlet called?", (r"dead storage",)),
    ("What was Zone B's top water level?", (r"171\.5",)),
    ("How long can water sit in a tank before it is a problem?", (r"\b72\b",)),
    ("What stops an elevated tank from overflowing?", (r"altitude valve",)),
]


def holds(text: str, patterns) -> bool:
    return all(re.search(pattern, text, re.I) for pattern in patterns)


def ask(runtime, heard: list, run: str, question: str, folder: Path) -> dict:
    del heard[:]
    began = time.time()
    brief = {"run": run, "agent": dict(base.ANALYST), "task": {"title": question, "description": ""},
             "resources": [{"name": folder.name, "kind": "folder", "where": str(folder), "allowed": True}]}
    verdict = runtime.start(brief)
    if not verdict.get("ok"):
        return {"ended": "Refused", "why": verdict.get("why", "")}
    while time.time() - began < WAIT and not any(event["type"] in ("Finished", "Incomplete", "Failed", "Stopped") for event in list(heard)):
        time.sleep(0.05)
    last = dict(heard[-1])
    shown = " ".join(item.get("text", "") for event in heard if event["type"] == "Step"
                     for item in ((event.get("detail") or {}).get("items") or []) if (event.get("detail") or {}).get("kind") == "passages")
    return {"ended": last["type"], "seconds": last.get("seconds"), "wall": round(time.time() - began, 1),
            "answer": last.get("answer", ""), "text": last.get("text", ""), "code_wrote": bool(last.get("code_wrote")),
            "sources": [(one.get("path") or one.get("file") or one.get("name"), (one.get("quote") or "")[:300]) for one in last.get("sources") or []],
            "shown": shown}


def tally(rows: list) -> dict:
    return {"right": sum(row["right"] for row in rows), "nothing_found": sum(row["code_wrote"] for row in rows), "of": len(rows),
            "seconds": round(sum(row.get("seconds") or 0 for row in rows) / len(rows), 1), "rows": rows}


def recount() -> None:
    """The kept answers counted again with today's patterns, and nothing asked of a model."""
    path = HERE / "ask_probe.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    patterns = dict(QUESTIONS)
    for arm, one in record["arms"].items():
        for row in one["rows"]:
            row.pop("shown", None)
            row.pop("in_passages", None)
            row["right"] = holds(row.get("answer", "") or row.get("text", ""), patterns[row["question"]])
        record["arms"][arm] = tally(one["rows"])
    record["recounted"] = ("Counted again from the kept answers with the pattern for 5 February put right (it wanted a word's end after the 5, "
                           "and 'February 5th' was counted wrong), and without the count of passages shown, which read only each passage's first characters.")
    path.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
    for arm, one in record["arms"].items():
        print(arm, {key: value for key, value in one.items() if key != "rows"}, [row["question"] for row in one["rows"] if not row["right"]])


def main() -> None:
    if ONLY == ["--recount"]:
        return recount()
    lecture = (STEP3 / "lecture.txt").read_text(encoding="utf-8")
    notes = (STEP3 / "built-notes-text-1.md").read_text(encoding="utf-8")
    heard, lock = [], threading.Lock()

    def tell(event: dict) -> None:
        with lock:
            heard.append(event)

    runtime = execution.Runtime(tell, web_allowed=lambda: False)
    state = runtime.state()
    if not state["connected"]:
        raise SystemExit(state["why"])
    record = {"when": time.strftime("%Y-%m-%d %H:%M"), "lecture_words": len(lecture.split()), "notes_words": len(notes.split()), "arms": {}}
    scratch = Path(tempfile.mkdtemp(prefix="noir-ask-"))
    try:
        arms = {"transcript": {"Lecture 9 transcript.txt": lecture},
                "both": {"Lecture 9 transcript.txt": lecture, "Lecture 9 notes.md": notes},
                "notes": {"Lecture 9 notes.md": notes}}
        for arm, files in arms.items():
            if ONLY and arm not in ONLY:
                continue
            folder = scratch / arm / "Water supply"
            folder.mkdir(parents=True)
            for name, text in files.items():
                (folder / name).write_text(text, encoding="utf-8")
            rows = []
            for number, (question, patterns) in enumerate(QUESTIONS, 1):
                got = ask(runtime, heard, f"ask-{arm}-{number}", question, folder)
                got.pop("shown", None)
                got.update(question=question, right=holds(got.get("answer", "") or got.get("text", ""), patterns))
                rows.append(got)
                print(f"{arm:10} {number:2} {'RIGHT' if got['right'] else 'wrong'} {got.get('seconds')}s  {question}", flush=True)
            record["arms"][arm] = tally(rows)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    (HERE / ("ask_probe.json" if not ONLY else f"ask_probe-{'-'.join(ONLY)}.json")).write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
    for arm, one in record["arms"].items():
        print(arm, {key: value for key, value in one.items() if key != "rows"})


if __name__ == "__main__":
    main()
