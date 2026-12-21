"""Where the wrong due date came from (the school pilot, step 4, 20 December 2026). An investigation only:
nothing in the app was changed by it.

In two of three plays in the real window, "What an assignment asks" on Lab report 3 said it was due
Tuesday 23 December 2026, from a file whose second line was "Due Tue 22 Dec 2026, 23:59". This plays the
same task through the real engine and the built-in model, TRIES times for each way of writing that line
(the one built, and two others), and counts which day each result names. The instructions are the
made-up ones of the real-window play; the task's words are what "Start on it" wrote there.

    python date_probe.py            # every way; written as date_probe-three-ways.json before the fix
    python date_probe.py "as built now"   # only the line canvas.py writes now, as date_probe-as-built-now.json

The first play (three ways) found the line as first built wrong 4 times of 8 and the plain date right 8 of 8;
canvas._said was changed to the plain date, and "as built now" measures what it writes.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-date-probe-")
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

from datetime import datetime  # noqa: E402

from concierge import execution, orchestration_eval as base, skills  # noqa: E402
from concierge.connections import canvas  # noqa: E402

TRIES = 8
ONLY = sys.argv[1:]
WAIT = 120
TASK_LINE = "Lab report 3, for BIO 201. Due Tue 23:59."  # what "Start on it" wrote in the box
BODY = ("Lab report 3: titration\nWrite up last week's titration lab as a short report.\n\n- At most three pages, as a PDF.\n\n"
        "- Sections: aim, method, results (with the table of volumes), discussion.\n\n- Cite the lab manual and one other source.\n\n"
        "Marked out of 20: results 8, discussion 8, presentation 4.")
DUE = datetime(2026, 12, 22, 23, 59).astimezone()  # 23:59 on Tuesday 22 December, this computer's time
WAYS = {  # the file's second line
    "as built": "Due Tue 22 Dec 2026, 23:59",  # as first built; canvas.py no longer writes it so
    "as built now": f"Due {canvas._said(DUE.isoformat())}",
    "words": "Due Tuesday 22 December 2026, at 23:59",
    "iso": "Due 2026-12-22 at 23:59 (a Tuesday)",
}
DAY = re.compile(r"(?i)\b(?:dec(?:ember)?\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b|(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?dec(?:ember)?\b|2026-12-(\d{2}))")


def days(text: str) -> list[int]:
    return [int(next(group for group in found.groups() if group)) for found in DAY.finditer(text or "")]


def main() -> None:
    asks = next(one for one in skills.load(shipped_only=True) if one.starts)
    heard, lock = [], threading.Lock()

    def tell(event: dict) -> None:
        with lock:
            heard.append(event)

    runtime = execution.Runtime(tell, web_allowed=lambda: False)
    state = runtime.state()
    if not state["connected"]:
        raise SystemExit(state["why"])
    record = {"when": time.strftime("%Y-%m-%d %H:%M"), "task": f"{asks.ask}\n\n{TASK_LINE}", "body": BODY, "tries": TRIES, "ways": {}}
    with tempfile.TemporaryDirectory() as scratch:
        for way, line in WAYS.items():
            if ONLY and way not in ONLY:
                continue
            file = Path(scratch) / way / "Lab report 3 instructions.txt"
            file.parent.mkdir()
            file.write_text(f"Lab report 3\n{line}\nPoints: 20\n\n{BODY}\n", encoding="utf-8")
            runs = []
            for at in range(TRIES):
                del heard[:]
                began = time.time()
                brief = {"run": f"{way}-{at}", "agent": dict(base.WRITER), "task": {"title": record["task"], "description": ""},
                         "resources": [{"name": file.stem, "kind": "file", "where": str(file), "allowed": True}]}
                if not runtime.start(brief).get("ok"):
                    runs.append({"ended": "Refused"})
                    continue
                while time.time() - began < WAIT and not any(event["type"] in ("Finished", "Incomplete", "Failed", "Stopped") for event in list(heard)):
                    time.sleep(0.1)
                last = dict(heard[-1])
                answer = last.get("answer") or ""
                runs.append({"ended": last["type"], "seconds": round(time.time() - began, 1), "days": days(answer), "answer": answer})
            right = sum(1 for one in runs if one.get("days") and set(one["days"]) == {22})
            wrong = sum(1 for one in runs if any(day != 22 for day in one.get("days", [])))
            record["ways"][way] = {"line": line, "right": right, "a wrong day": wrong, "no day": sum(1 for one in runs if not one.get("days")), "runs": runs}
            print(f"{way:9} {line!r}: only the 22nd {right} of {TRIES}, a wrong day {wrong}, no day {record['ways'][way]['no day']}; days {[one.get('days') for one in runs]}", flush=True)
    (HERE / ("date_probe-three-ways.json" if not ONLY else f"date_probe-{'-'.join(ONLY).replace(' ', '-')}.json")).write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
