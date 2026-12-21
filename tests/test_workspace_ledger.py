"""A finished run's coverage ledger is kept whole in the window's saved run, and comes back
whole when the workspace is opened again: every source with what became of it, what was
left out and why, and the lines the result opened with. An answer that ran out of room ends
Incomplete since R1 (6 Dec 2026), and since R1's window milestone the store keeps that run, its
ledger, why and how far it got as they came, and its words as a version that is never in review.

The engine's events here are real (the real Runtime, with the stand-in model and web of
tests/test_execution.py); the store that hears them, saves them and opens them again is the
page's own store.js, played with Node by workspace_ledger.js; what is written to disk and read
back goes through saved.py as in the app. Where Node isn't installed these tests are skipped.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from concierge.execution import FINISHED, INCOMPLETE
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_coverage import WARDS, EACH_SUPPLIER, Full, first_sentence, from_notes, given, searched, suppliers, wards
from tests.test_execution import Model, Web
from tests.test_task_material import note

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_ledger.js")
TRIP = note("Trip costs", "The fare is 88 dollars and the hotel is 140 dollars a night.")


def node(tmp_path, asked):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    question = tmp_path / f"asked-{asked['mode']}.json"
    question.write_text(json.dumps(asked), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(question)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def as_json(value):
    """What a value is once it has been through JSON, as everything the page keeps has."""
    return json.loads(json.dumps(value))


def without_ledgers(value, found):
    """A page's view with the ledger taken off every run it hands along. The review hands
    the run itself to the page, so the ledger rides in it as data; this counts where."""
    if isinstance(value, dict):
        if "coverage" in value:
            found.append(sorted(value))
        return {key: without_ledgers(one, found) for key, one in value.items() if key != "coverage"}
    if isinstance(value, list):
        return [without_ledgers(one, found) for one in value]
    return value


@pytest.fixture
def three_runs(tmp_path):
    """Three finished runs whose ledgers between them hold every part a ledger has."""
    # Web Scout: pages read, a page read whose note came to nothing, a line left out for a
    # figure its page does not hold, search results never opened, how many were found and picked.
    rows, pages = wards(8)

    def noting(messages):
        content = messages[1]["content"]
        if "PAGE (example2.org)" in content:
            return ["NOTHING RELEVANT"]
        if "PAGE (example3.org)" in content:
            return ["- The ward has 999 beds and 4,500 staff.\n"]
        return first_sentence(messages)

    scout, scout_heard = searched(WARDS, Web(rows=rows, pages=pages), Model(pieces=noting, form=from_notes()))
    # Research Analyst: a folder with files read, files that could not be read and why, and files nothing could be traced to.
    analyst, analyst_heard = given(Model(form={"answer": "Alder Supply: 6 working days, minimum 200 boxes.", "used": [1]}),
                                   capabilities=["documents"], resources=[suppliers(tmp_path)], title=EACH_SUPPLIER, description="")
    # Writer: a whole answer, with the model's own word on why it stopped. Since R1 (6 Dec 2026) an answer that filled
    # the model's room ends Incomplete, never Finished, so no finished run carries a cut_off: that one is played below.
    writer, writer_heard = given(Full((900, 500), reason="stop", pieces=("The fare is 88 dollars.",)), resources=[TRIP])
    finished = {"scout": scout, "analyst": analyst, "writer": writer}
    heard = {"writer": writer_heard, "analyst": analyst_heard, "scout": scout_heard}
    return finished, heard


def test_the_ledgers_under_test_hold_every_part_a_ledger_has(three_runs):
    # So that "kept whole" below means something: none of these is a ledger of nothing.
    finished, _ = three_runs
    scout, analyst, writer = (finished[key]["coverage"] for key in ("scout", "analyst", "writer"))
    assert set(scout) == {"sources", "left_out", "cut_off", "said", "found", "picked"} and scout["found"] == 8 and scout["picked"] == 5
    assert {one["kind"] for one in scout["sources"]} == {"page", "result"} and scout["left_out"] and scout["said"]
    assert any(one.get("no_note") or one.get("noted") == 0 for one in scout["sources"] if one["kind"] == "page")
    assert {one["read"] for one in analyst["sources"]} == {"whole", "none"} and all(one.get("within") == "Supplier sheets" for one in analyst["sources"])
    assert any("evidence" in one for one in analyst["sources"]) and analyst["said"]
    assert writer["cut_off"] is None and [one["read"] for one in writer["sources"]] == ["whole"]


def test_an_incomplete_run_is_kept_with_its_whole_ledger(tmp_path):
    done, heard = given(Full((1164, 2932), pieces=("The fare is 88 dollars. Wait, ", "is it possible that the hotel")), end=INCOMPLETE, resources=[TRIP])
    assert done["coverage"]["cut_off"] == {"read": 1164, "written": 2932, "room": 4096}
    played = node(tmp_path, {"mode": "play", "runs": {"writer": heard}})
    reopened = node(tmp_path, {"mode": "reopen", "text": played["text"]})
    run = reopened["runs"]["writer"]
    # The run: its own end, its ledger, why in the engine's words with the counts, and what it wrote as told.
    assert run["state"] == "incomplete" and run["coverage"] == as_json(done["coverage"])
    assert (run["why"], run["cut_off"], run["text"]) == (done["why"], as_json(done["cut_off"]), done["text"])
    assert run["cut_off"] == {"read": 1164, "written": 2932, "room": 4096, "call": "text"} and done["why"] in run["text"]
    # The task is incomplete, never in review, and its words are a version of their own that waits for nobody.
    saved = json.loads(reopened["text"])
    (task,) = [one for one in saved["tasks"] if one["id"] == run["task"]]
    (version,) = [one for one in saved["artifacts"] if one["task"] == run["task"]]
    assert task["status"] == "incomplete"
    assert (version["state"], version["run"], version["why"], version["cut_off"], version["answer"], version["text"]) == (
        "incomplete", run["id"], done["why"], run["cut_off"], done["answer"], done["text"])
    assert reopened["views"]["writer"]["review"]["can"] == {"approve": False, "sendBack": False}


def test_a_saved_run_is_opened_again_with_its_whole_ledger(tmp_path, three_runs):
    finished, heard = three_runs
    played = node(tmp_path, {"mode": "play", "runs": heard})
    # Written to disk and read back the way the app keeps the workspace.
    disk = SavedWorkspace(tmp_path / "NoirAgents" / "workspace.json")
    assert disk.write(played["text"])
    on_disk = json.loads((tmp_path / "NoirAgents" / "workspace.json").read_text(encoding="utf-8"))
    assert sum(1 for run in on_disk["executions"] if run.get("coverage")) == 3
    reopened = node(tmp_path, {"mode": "reopen", "text": disk.read()})
    for key, done in finished.items():
        run = reopened["runs"][key]
        assert run["state"] == "review" and run["text"] == done["text"]
        # The complete ledger, not only the lines the result opened with: every source and every field of it.
        assert run["coverage"] == as_json(done["coverage"]), key
    # And it is still there once the reopened workspace has been saved again.
    again = json.loads(reopened["text"])
    assert reopened["saves"] >= 1
    assert sorted((run["coverage"] for run in again["executions"]), key=json.dumps) == sorted((as_json(done["coverage"]) for done in finished.values()), key=json.dumps)


def test_a_run_saved_before_ledgers_were_kept_opens_as_it_did(tmp_path, three_runs):
    finished, heard = three_runs
    played = node(tmp_path, {"mode": "play", "runs": heard})
    with_ledger = node(tmp_path, {"mode": "reopen", "text": played["text"]})
    # A workspace saved before this change: the same runs, with no ledger on any of them.
    older = json.loads(played["text"])
    for run in older["executions"]:
        run.pop("coverage", None)
    disk = SavedWorkspace(tmp_path / "older" / "workspace.json")
    assert disk.write(json.dumps(older))
    reopened = node(tmp_path, {"mode": "reopen", "text": disk.read()})
    for key, done in finished.items():
        run = reopened["runs"][key]
        assert "coverage" not in run and run["state"] == "review" and run["text"] == done["text"]
        # What the window reads of a run is the same with a ledger and without one: the trail,
        # the operations screen's nodes, the review. Nothing on the screen draws the ledger:
        # it is only in the run objects the review hands along whole.
        rode = []
        assert without_ledgers(reopened["views"][key], []) == without_ledgers(with_ledger["views"][key], rode), key
        assert rode and all("steps" in fields and "stages" in fields for fields in rode)
        assert with_ledger["views"][key]["trail"] == reopened["views"][key]["trail"] and with_ledger["views"][key]["flow"] == reopened["views"][key]["flow"]
    assert all("coverage" not in run for run in json.loads(reopened["text"])["executions"])


def test_only_a_finished_run_is_given_a_ledger(tmp_path, three_runs):
    # The engine's other endings carry none, and the store makes none up for them.
    _, heard = three_runs
    failed = [event for event in heard["writer"] if event["type"] != FINISHED] + [{"type": "Failed", "text": "The model stopped answering.", "stage": "write"}]
    played = node(tmp_path, {"mode": "play", "runs": {"writer": failed}})
    reopened = node(tmp_path, {"mode": "reopen", "text": played["text"]})
    assert reopened["runs"]["writer"]["state"] == "failed" and "coverage" not in reopened["runs"]["writer"]
