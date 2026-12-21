"""Step 3 of the school pilot, as built: the real engine and built-in model reading a long text
whole, on the made-up lecture of notes_probe.py.

    python engine_play.py            # the lecture as a text file, twice, and once as a captions file

The brief is the one the window sends for the shipped "Lecture notes" skill: its words as the
task, `reads` all of it, and one list gathered from every part. Code counts which of the 25
planted things the notes hold, as the probe did. Nothing of the user's is read, no plan is asked
anything, and the data folder is a temporary one.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2]))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-school-step-3-")

import notes_probe as probe  # noqa: E402

from concierge import execution, orchestration_eval as base, skills  # noqa: E402

WAIT = 600
ONLY = sys.argv[1:]  # which plays, by name; none, and all are played


def as_captions(text: str) -> str:
    """The same words as a captions file with its numbering and times: three seconds a line."""
    rows = ["WEBVTT", ""]
    clock = lambda seconds: f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}.000"  # noqa: E731
    for at, line in enumerate(text.strip().split("\n")):
        rows += [str(at + 1), f"{clock(at * 3)} --> {clock(at * 3 + 3)}", line, ""]
    return "\n".join(rows)


def play(runtime, heard: list, run: str, skill: dict, file: Path, **more) -> dict:
    del heard[:]
    began = time.time()
    brief = {"run": run, "agent": dict(base.WRITER), "task": {"title": skill["ask"], "description": ""}, "reads": skill["reads"], "gather": skill["gather"],
             "resources": [{"name": file.name, "kind": "file", "where": str(file), "allowed": True}], **more}
    verdict = runtime.start(brief)
    if not verdict.get("ok"):
        return {"ended": "Refused", "why": verdict.get("why", "")}
    while time.time() - began < WAIT and not any(event["type"] in ("Finished", "Incomplete", "Failed", "Stopped") for event in list(heard)):
        time.sleep(0.1)
    last = dict(heard[-1])
    last.pop("ledger", None)
    started = next((event for event in heard if event["type"] == "Started"), {})
    return {"ended": last["type"], "wall": round(time.time() - began, 1), "seconds": last.get("seconds"), "parts": last.get("parts"),
            "stages": [one["label"] for one in started.get("stages", [])], "steps": [(event.get("at"), event["text"]) for event in heard if event["type"] == "Step"],
            "text": last.get("text", ""), "answer": last.get("answer", ""), "why": last.get("why", ""),
            "sources": [(one.get("name"), one.get("read"), one.get("words"), one.get("parts")) for one in (last.get("coverage") or {}).get("sources", [])],
            "said": (last.get("coverage") or {}).get("said", []), "used": last.get("used")}


def main() -> None:
    skill = next(one for one in skills.listing()["skills"] if one["id"] == "lecture-notes")
    text = probe.lecture()
    heard, lock = [], threading.Lock()

    def tell(event: dict) -> None:
        with lock:
            heard.append(event)

    runtime = execution.Runtime(tell, web_allowed=lambda: False)
    state = runtime.state()
    if not state["connected"]:
        raise SystemExit(state["why"])
    record = {"when": time.strftime("%Y-%m-%d %H:%M"), "skill": skill, "lecture": {"words": len(text.split()), "characters": len(text)}, "plays": []}
    with tempfile.TemporaryDirectory() as scratch:
        plain = Path(scratch) / "Lecture 9 transcript.txt"
        plain.write_text(text, encoding="utf-8")
        captions = Path(scratch) / "Lecture 9 captions.vtt"
        captions.write_text(as_captions(text), encoding="utf-8")
        for name, file, more in (("text-1", plain, {}), ("text-2", plain, {}), ("captions", captions, {}),
                                 ("sent-back", plain, {"note": "Shorter: at most three points a part.", "before": "## Earlier\n- Something."})):
            if ONLY and name not in ONLY:
                continue
            ran = play(runtime, heard, name, skill, file, **more)
            ran["what"] = name
            ran["counted"] = probe.counted(ran.get("answer") or "")
            (HERE / f"built-notes-{name}.md").write_text(ran.get("text") or ran.get("why") or "", encoding="utf-8")
            record["plays"].append(ran)
            counted = ran["counted"]
            print(f"{name}: {ran['ended']} in {ran.get('wall')} s, {ran.get('parts')} parts, {counted['held']} of {counted['of']} (to do {counted['to do']} of {counted['of to do']}), "
                  f"{counted['words']} words; missing {counted['missing']}")
            print("   stages:", ran.get("stages"), "| read:", ran.get("sources"))
            print("   first lines:", (ran.get("text") or ran.get("why") or "")[:420].replace("\n", " | "))
    (HERE / ("engine_play.json" if not ONLY else "engine_play-some.json")).write_text(json.dumps(record, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
