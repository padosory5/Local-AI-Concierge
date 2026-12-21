"""Step 2 of the school pilot, as built: the real engine with an agent set to run on a plan's
model, on made-up material only.

    python engine_play.py            # two tasks through the ChatGPT plan (Codex), one answering call each

(The first play, kept as engine_play-first.json, had a room of 40,000 and 36 reports: 20 were read and 16 not at all,
by a setting that was then taken out. `python engine_play.py branches` plays the second task alone.)

1. The ten ward reports of the evaluation of 4 December, as a folder for the Research Analyst.
   The built-in model reads a part of each and sums up four of ten; the probe needed its room
   made bigger by hand to get ten. Here nothing is changed by hand: the room follows the model.
2. A folder made here to fill a plan's room (48 made-up branch reports, about 500 words each,
   one figure in each), to see what a call at full room costs and how much of it comes back.

Nothing of the user's is sent, the data folder is a temporary one, and the plan is switched on
only there. What is counted is code's own count; nobody read the answers blind.
"""

from __future__ import annotations

import json
import os
import random
import re
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-school-step-2-")

from concierge import execution, orchestration_eval as base  # noqa: E402
from concierge.accounts import CODEX  # noqa: E402
from concierge.plans import Plans  # noqa: E402

WAIT = 400
TOWNS = ("Ashby", "Brindle", "Calder", "Dunmore", "Elsfield", "Farrow", "Garth", "Hollin", "Ingle", "Jarrow", "Kelby", "Lowick", "Marden", "Norham",
         "Orton", "Penwick", "Quarry Hill", "Ravens", "Selby Moor", "Tarn", "Ulles", "Venning", "Wexcombe", "Yarrow", "Aldgate", "Birchfield",
         "Coombe", "Drayford", "Eastlea", "Fenwick", "Gorsley", "Haverthwaite", "Ivel", "Kirkby", "Langdale", "Mossley",
         "Netherby", "Oakham", "Pendle", "Rushton", "Skelwith", "Thornley", "Upton Cross", "Wardle", "Yeadon", "Appleby", "Bowness", "Cartmel")
ONLY = sys.argv[1:]  # "wards", "branches": which to play; none, and both are
PROSE = (
    "The reading room was repainted in the spring and the old shelving along the north wall was replaced.",
    "Staff rotas were changed so that two people are on the desk at the busiest hours of the afternoon.",
    "The children's corner was moved nearer the entrance, which parents had asked for at the autumn meeting.",
    "A volunteer group now runs the local history table on the first Saturday of every month.",
    "The heating failed twice during the cold weeks and a new boiler is planned for the summer closure.",
    "Opening hours stayed as they were, and the late evening on Thursdays was kept after the consultation.",
    "The roof over the back office leaked in the storms and was patched; a full repair waits for the budget.",
    "Three of the public computers were replaced and the printer was moved beside the enquiry desk.",
    "The reading group met through the year and chose mostly novels, with one month of poetry.",
    "Deliveries from the central store now come on Tuesdays, which suits the smaller branches better.",
    "A school visit programme began in the autumn term with the two primary schools nearest the branch.",
    "The car park was resurfaced by the council and the bicycle stands were moved under cover.",
    "Complaints were few and mostly about noise from the building work next door, which has now ended.",
    "The newspaper subscription was cut back to the two titles that are read most, after a count over a month.",
    "A display on the town's market history drew visitors from the neighbouring parishes during the summer.",
    "The branch manager thanks the friends' group for the new chairs and for the garden bench by the door.",
)


def branch_reports() -> tuple[dict[str, str], dict[str, int]]:
    """Made-up yearly reports of made-up library branches, one a town, each with one figure that matters."""
    made, figures = {}, {}
    for number, town in enumerate(TOWNS):
        dice = random.Random(number)
        lent = 10_000 + dice.randrange(1, 900) * 37
        lines = [dice.choice(PROSE) for _ in range(27)]
        lines.insert(dice.randrange(8, 20), f"Over the year the {town} branch lent {lent:,} books, which is the figure the service asks every branch to report.")
        name = f"{town.lower().replace(' ', '-')}.txt"
        made[name] = f"Yearly report of the {town} branch library (made up for a test of Noir).\n\n" + " ".join(lines) + "\n"
        figures[name] = lent
    return made, figures


def task(run: str, agent: dict, key: str, ask: str, folder: Path, place: str) -> dict:
    return {"run": run, "agent": {**agent, "model": key}, "task": {"title": ask, "description": ""},
            "resources": [{"name": place, "kind": "folder", "where": str(folder), "allowed": True}]}


def play(runtime, heard: list, brief: dict) -> dict:
    del heard[:]
    began = time.time()
    verdict = runtime.start(brief)
    if not verdict.get("ok"):
        return {"ended": "Refused", "why": verdict.get("why", "")}
    while time.time() - began < WAIT and not any(event["type"] in ("Finished", "Incomplete", "Failed", "Stopped") for event in list(heard)):
        time.sleep(0.2)
    last = heard[-1] if heard else {}
    return {"ended": last.get("type", "nothing"), "wall": round(time.time() - began, 1), "last": last,
            "steps": [(event.get("at"), event["text"], (event.get("detail") or {}).get("note", "")) for event in heard if event["type"] == "Step"]}


def main() -> None:
    there = Plans()
    listing = there.use(CODEX, True)  # in the temporary data folder only
    plan = next(one for one in listing["plans"] if one["id"] == CODEX)
    if not (plan["signed_in"] and plan["models"]):
        raise SystemExit("Codex is not signed in here: nothing was sent.")
    key = plan["models"][0]["key"]
    heard, lock = [], threading.Lock()

    def tell(event: dict) -> None:
        with lock:
            heard.append(event)

    runtime = execution.Runtime(tell, web_allowed=lambda: True, plans=there)
    state = runtime.state()
    if not state["connected"]:
        raise SystemExit(state["why"])
    record = {"when": time.strftime("%Y-%m-%d %H:%M"), "key": key, "room": {"PLAN_TOKENS": execution.PLAN_TOKENS, "DOCS_TOKENS": execution.DOCS_TOKENS}, "plays": []}

    with tempfile.TemporaryDirectory() as scratch:
        # 1. the ten ward reports
        wards = Path(scratch) / "wards"
        wards.mkdir()
        for name, text in base.WARDS.files.items():
            (wards / name).write_text(text, encoding="utf-8")
        ran = play(runtime, heard, task("wards", base.ANALYST, key, base.WARDS.request, wards, base.WARDS.place)) if not ONLY or "wards" in ONLY else {"ended": "not played"}
        last = ran.get("last", {})
        counted = base.score(base.WARDS, last.get("text", ""), last.get("sources", []), last.get("material", [])) if ran["ended"] == "Finished" else {}
        main_facts = [fact.key for fact in base.WARDS.facts if fact.main]
        right = sum(1 for one in main_facts if counted.get("facts", {}).get(one, {}).get("held"))
        ran["counted"] = {"main facts held": right, "of": len(main_facts)}
        ran["what"] = "ten ward reports, Research Analyst on the plan, nothing changed by hand"
        record["plays"].append(ran)
        print(f"wards: {ran['ended']}, {right} of {len(main_facts)} main facts, {ran.get('wall')} s, plan {last.get('plan', {}).get('read')} read / {last.get('plan', {}).get('written')} written")
        print("   first lines:", (last.get("text") or last.get("why") or "")[:300].replace("\n", " | "))

        # 2. a folder that fills the plan's room
        branches = Path(scratch) / "branches"
        branches.mkdir()
        reports, figures = branch_reports()
        for name, text in reports.items():
            (branches / name).write_text(text, encoding="utf-8")
        whole = "\n\n".join(reports.values())
        size = {"files": len(reports), "words": len(whole.split()), "characters": len(whole), "tokens by the engine's own estimate": round(execution._tokens(whole))}
        ran = play(runtime, heard, task("branches", base.ANALYST, key, "For each of these branch reports, give the number of books the branch lent over the year, one line a branch, naming the branch.",
                                        branches, "Branch reports")) if not ONLY or "branches" in ONLY else {"ended": "not played"}
        last = ran.get("last", {})
        answer = last.get("text", "")
        got = 0
        for name, lent in figures.items():
            town = TOWNS[list(figures).index(name)]
            line = next((line for line in answer.split("\n") if re.search(rf"\b{re.escape(town)}\b", line)), "")
            got += f"{lent:,}" in line or str(lent) in line
        ran["counted"] = {"branches with the right figure on their line": got, "of": len(figures)}
        ran["folder"] = size
        ran["what"] = f"{len(reports)} made-up branch reports: a folder that fills a plan's room"
        record["plays"].append(ran)
        print(f"branches: {ran['ended']}, {got} of {len(figures)} figures right, {ran.get('wall')} s, folder {size}, plan {last.get('plan', {}).get('read')} read / {last.get('plan', {}).get('written')} written")
        print("   first lines:", (answer or last.get("why") or last.get("text") or "")[:300].replace("\n", " | "))
        print("   read:", [(one["name"], one["read"]) for one in (last.get("coverage") or {}).get("sources", [])][:4], "...")

    for ran in record["plays"]:  # the ledger's object is not for a file
        ran.get("last", {}).pop("ledger", None)
    (HERE / ("engine_play.json" if not ONLY else f"engine_play-{'-'.join(ONLY)}.json")).write_text(json.dumps(record, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
