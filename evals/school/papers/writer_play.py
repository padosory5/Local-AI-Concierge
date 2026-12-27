"""Does the Writer do better when it is shown a homework's pages, and not only its words?

    python writer_play.py            # four drafts, side by side: each plan, with the pages and without

The made-up homework (homework.pdf) is drafted through Noir's own engine (`execution.Runtime`, a brief with `draft`) on the
ChatGPT plan and on the Claude plan, once as it is built and once with the Writer kept from seeing pictures, which is how
every draft was written until 24 December 2026. The answers were worked out by hand before any run (`SHEET`) and are looked
for by pattern: one run a cell, code's own count, nobody read them blind. Nothing of the user's is sent, and the data folder
is a temporary one.

By hand: the 12 V source sees 2 k + (6 k || 3 k) = 4 k, so 3 mA; the pair has 6 V, so R2 carries 1 mA and R3 takes 6 V squared
over 3 k = 12 mW. v(2) = 6 mA.s/4 uF x (1 - 1/e) = 948 V; v at the end = 1500 V. The four ratios are about 455 to 513, so
near 500 ohm.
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
sys.path.insert(0, str(HERE.parents[2]))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-school-papers-")

from concierge import execution  # noqa: E402
from concierge.accounts import CLAUDE_CODE, CODEX  # noqa: E402
from concierge.connections import paper  # noqa: E402
from concierge.plans import Plans  # noqa: E402

PAPER = HERE / "homework.pdf"
SHEET = {"2-1 current through R2, 1 mA": (0, r"\b1(?:\.0+)?\s*(?:\\?,|\\ )?\s*(?:\\(?:text|mathrm)\{\s*)?mA"), "2-1 power in R3, 12 mW": (0, r"\b12(?:\.0+)?\s*(?:\\?,|\\ )?\s*(?:\\(?:text|mathrm)\{\s*)?mW|0\.012\s*W"),
         "2-2 (a) 948 V": (1, r"\b94[89](?:\.\d+)?\b|\b950\b"), "2-2 (b) 1500 V": (1, r"\b1[,\s]?500\b|\b1\.5\s*(?:\\?,)?\s*(?:\\text\{\s*)?kV"),
         "2-3 about 500 ohm": (2, r"\b(?:49\d|50\d)\b|\b0\.5\s*k")}
WAIT = 330


def one(plans: Plans, key: str, sees: bool) -> dict:
    heard, done = [], threading.Event()

    def tell(event: dict) -> None:
        heard.append(event)
        if event["type"] in ("Finished", "Incomplete", "Failed", "Stopped"):
            done.set()

    runtime = execution.Runtime(tell, web_allowed=lambda: False, plans=plans)
    if not sees:
        made = plans.writer

        class Kept:  # the same plans, whose writer says it can't be shown a picture
            def __getattr__(self, name):
                return getattr(plans, name)

            def writer(self, *args, **more):
                writer = made(*args, **more)
                writer.sees = False
                return writer

        runtime.plans = Kept()
    labels = [each["label"] for each in paper.read(PAPER)["questions"]]
    brief = {"run": f"{key}-{'pages' if sees else 'words'}", "agent": {"id": "w", "name": "Writer", "role": "Writes", "instructions": "Write plainly.", "capabilities": ["text"], "execution": "assist", "model": key},
             "task": {"title": "Homework 2", "description": ""}, "resources": [{"name": "homework.pdf", "kind": "file", "where": str(PAPER), "allowed": True}],
             "draft": {"since": "", "until": "", "questions": labels}}
    began = time.time()
    verdict = runtime.start(brief)
    if not verdict.get("ok"):
        return {"key": key, "pages": sees, "ended": "Refused", "why": verdict.get("why")}
    done.wait(WAIT)
    last = heard[-1]
    parts = (last.get("draft") or {}).get("parts", [])
    held = {name: bool(at < len(parts) and re.search(pattern, parts[at]["answer"])) for name, (at, pattern) in SHEET.items()}
    return {"key": key, "pages": sees, "ended": last["type"], "why": last.get("text", "") if last["type"] == "Failed" else "", "seconds": round(time.time() - began, 1), "plan": last.get("plan"), "held": held, "right": sum(held.values()),
            "parts": [{name: part[name] for name in ("part", "answer", "needs", "unsure", "why")} for part in parts], "flags": (last.get("draft") or {}).get("flags", []),
            "steps": [event["text"] for event in heard if event["type"] == "Step"]}


def main() -> None:
    plans = Plans()
    for app in (CODEX, CLAUDE_CODE):
        listing = plans.use(app, True)  # in the temporary data folder only
    keys = []
    for plan in listing["plans"]:
        if plan["signed_in"] and plan["models"]:
            keys.append(next((model["key"] for model in plan["models"] if "sonnet" in model["key"]), plan["models"][0]["key"]))
    told: list[dict] = []
    # One plan's two drafts one after the other, the two plans side by side: a run takes its turn at the model within one engine only.
    works = [threading.Thread(target=lambda key=key: told.extend(one(plans, key, sees) for sees in (False, True))) for key in keys]
    for work in works:
        work.start()
    for work in works:
        work.join()
    record = {"when": time.strftime("%Y-%m-%d %H:%M"), "paper": PAPER.name, "runs": sorted(told, key=lambda run: (run["key"], run["pages"]))}
    (HERE / "writer_play.json").write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
    for run in record["runs"]:
        print(run["key"], "pages" if run["pages"] else "words only", run["ended"], run.get("why") or "", run.get("seconds"), f"{run.get('right')}/5", {name: value for name, value in (run.get("plan") or {}).items() if name in ("read", "written")}, "| flags:", [flag["kind"] for flag in run.get("flags", [])])
        for part in run.get("parts", []):
            print("   ", part["part"], "| unsure" if part["unsure"] else "|", part["answer"][:170].replace("\n", " / "), "|", part["why"][:120])


if __name__ == "__main__":
    main()
