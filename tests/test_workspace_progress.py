"""What an agent is doing while it works: the engine says which stage each step belongs
to, what it read and found there, and when; the window shows a stage as done or under
way only once the engine has told a step of it, and keeps the record of every run.

The page's data scripts are played with Node by workspace_progress.js; where Node isn't
installed those tests are skipped, and the ones about the engine still run."""

import json
import shutil
import subprocess
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from concierge import execution, research
from concierge.execution import APPROVAL, FINISHED, QUEUED, STARTED, STEP
from concierge.ui import workspace
from tests.test_execution import Model, Web, brief, ended, filling, page, row, started, until

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_progress.js")
WEB = workspace.PAGES


@pytest.fixture(scope="module")
def played():
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    done = subprocess.run([NODE, str(PLAY)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def states(view):
    return [(row["key"], row["state"]) for row in view["rows"]]


def steps_of(heard):
    return [event for event in heard if event["type"] == STEP]


# ------------------------------------------------------------ the engine


def test_the_engine_says_which_stages_a_run_goes_through_from_what_it_was_given():
    runtime, heard = started()
    note = {"name": "Draft", "kind": "note", "where": "Me and him goes to school.", "allowed": True}
    runtime.start(brief(resources=[note]))
    assert ended(heard)
    begun = next(event for event in heard if event["type"] == STARTED)
    assert begun["stages"] == [{"key": "given", "label": "Read what goes with the task"}, {"key": "write", "label": "Write the answer"}] and begun["at"] == 0
    # With nothing attached there is nothing to read first, so that stage is not promised.
    runtime, heard = started()
    runtime.start(brief())
    assert ended(heard)
    assert [one["key"] for one in next(event for event in heard if event["type"] == STARTED)["stages"]] == ["write"]


def test_each_step_says_its_stage_what_it_read_and_when_by_the_engines_clock():
    runtime, heard = started()
    runtime.start(brief(resources=[{"name": "Draft", "kind": "note", "where": "Me and him goes to school.", "allowed": True}]))
    assert ended(heard)
    read, write = steps_of(heard)
    assert read["stage"] == "given" and read["detail"] == {"kind": "read", "items": [{"name": "Draft", "what": "note", "words": 6}]}
    assert write["stage"] == "write" and write["detail"] == {"kind": "model", "note": execution.MODEL_NAME}
    times = [event["at"] for event in heard if event["type"] in (STARTED, STEP, FINISHED)]
    assert times == sorted(times) and all(isinstance(at, float | int) for at in times)
    assert abs(heard[-1]["at"] - heard[-1]["seconds"]) < 0.11  # the two are the same clock


def test_a_folder_is_told_by_its_files_and_what_was_found_by_its_passages(tmp_path):
    (tmp_path / "first.txt").write_text("The first study followed 120 office workers for six months.", encoding="utf-8")
    (tmp_path / "second.txt").write_text("The second study ran for a year with 48 office workers.", encoding="utf-8")
    runtime, heard = started(Model(form={"answer": "120 and 48 workers.", "used": [1, 2]}))
    asked = dict(capabilities=["documents"], resources=[{"name": "Studies", "kind": "folder", "where": str(tmp_path), "allowed": True}], title="How many office workers were in each study?", description="")
    runtime.start(brief(**asked))
    assert ended(heard)
    assert [one["key"] for one in heard[0]["stages"]] == ["folder", "find", "write"]
    folder, find, write = steps_of(heard)
    assert folder["stage"] == "folder" and folder["detail"] == {"kind": "files", "items": ["first.txt", "second.txt"], "more": 0}
    assert find["stage"] == "find" and find["detail"]["kind"] == "passages"
    assert sorted(one["file"] for one in find["detail"]["items"]) == ["first.txt", "second.txt"] and "120 office workers" in " ".join(one["text"] for one in find["detail"]["items"])
    assert write["stage"] == "write"
    # Read once: the next run says which files it rests on, and that they were read earlier.
    heard.clear()
    runtime.start(brief(run="r2", **asked))
    assert ended(heard)
    again = steps_of(heard)[0]
    assert again["text"] == "Using the 2 files in Studies, read earlier" and again["stage"] == "folder" and again["detail"]["items"] == ["first.txt", "second.txt"]


def test_a_long_folder_is_told_by_its_first_names_and_a_count(tmp_path):
    for n in range(execution.MAX_TOLD + 5):
        (tmp_path / f"note-{n:03}.txt").write_text(f"Bread recipe number {n}.", encoding="utf-8")
    runtime, heard = started(Model(form={"answer": "Bread.", "used": [1]}))
    runtime.start(brief(capabilities=["documents"], resources=[{"name": "Recipes", "kind": "folder", "where": str(tmp_path), "allowed": True}], title="Bread recipe", description=""))
    assert ended(heard)
    told = steps_of(heard)[0]["detail"]
    assert len(told["items"]) == execution.MAX_TOLD and told["more"] == 5


def test_nothing_found_is_a_step_of_its_own(tmp_path):
    (tmp_path / "a.txt").write_text("Bread recipes.", encoding="utf-8")
    runtime, heard = started(Model())
    runtime.start(brief(capabilities=["documents"], resources=[{"name": "Studies", "kind": "folder", "where": str(tmp_path), "allowed": True}], title="Quantum chromodynamics", description=""))
    assert ended(heard)
    assert [(step["text"], step["stage"]) for step in steps_of(heard)] == [("Reading the 1 file in Studies", "folder"), ("Found no passage about that", "find")]


def test_a_search_says_what_left_the_computer_and_what_came_back_and_its_time_is_the_work_not_the_wait():
    rows = [row(n) for n in range(1, execution.MAX_RESULTS_TOLD + 3)]
    web = Web(rows=rows, pages={rows[0]["href"]: page(1, "The desk helps a little.", "2026-12-01", research.PUBLISHED)})
    runtime, heard = started(Model(pieces=("- The desk helps a little.",), form=filling()), web=web, web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="unsure", title="Search the web for reviews of standing desks", description=""))
    assert until(lambda: [event["type"] for event in heard] == [APPROVAL])
    assert "at" not in heard[0]  # nothing has begun: there is no time into the work yet
    time.sleep(0.5)
    runtime.answer("r1", True)
    assert ended(heard)
    assert [one["key"] for one in heard[1]["stages"]] == ["search", "pages", "write"]
    told = steps_of(heard)
    sent, back = told[0], told[1]
    # The words that left are the search that was sent, not the task's whole sentence.
    assert sent["stage"] == "search" and sent["detail"] == {"kind": "sent", "note": "standing desk reviews"}
    assert back["stage"] == "search" and back["detail"]["kind"] == "results" and len(back["detail"]["items"]) == execution.MAX_RESULTS_TOLD and back["detail"]["more"] == 2
    assert back["detail"]["items"][0] == {"title": "Standing desk review 1", "address": "https://example1.org/desks"}
    pages = next(step for step in told if step.get("detail", {}).get("kind") == "pages")
    assert pages["stage"] == "pages" and pages["text"].startswith("Read 1 of ")
    assert pages["detail"]["items"][0] == {"title": "Standing desk review 1", "address": "https://example1.org/desks", "read": True, "went": "published 1 December 2026 \u00b7 1 line noted"}
    assert all(one["went"] == "not opened: the site refused" for one in pages["detail"]["items"][1:])
    assert told[-1]["stage"] == "write"
    assert heard[-1]["seconds"] < 0.4  # half a second was spent waiting for the yes, and is not counted as work


def test_loading_the_model_is_part_of_writing_and_writing_is_said_when_the_words_start():
    model = Model()
    model.loaded = lambda: []
    runtime, heard = started(model)
    runtime.start(brief())
    assert ended(heard)
    assert [(step["text"], step["stage"]) for step in steps_of(heard)] == [("Loading the model into memory", "write"), ("Writing the answer", "write")]
    # "Writing" comes with its first word, not before: until then it is still loading.
    kinds = [event["type"] for event in heard]
    assert kinds.index("Text") == kinds.index(STEP, kinds.index(STEP) + 1) + 1


def test_waiting_a_turn_is_a_stage_told_only_when_it_happens():
    held = Model()
    held.hold = threading.Event()
    runtime, heard = started(held)
    runtime.start(brief(run="first"))
    assert until(lambda: any(event["type"] == STEP for event in heard))
    runtime.start(brief(run="second"))
    assert until(lambda: any(event["type"] == QUEUED for event in heard))
    assert next(event for event in heard if event["type"] == QUEUED)["stage"] == "queue"
    held.hold.set()
    assert until(lambda: [event["run"] for event in heard if event["type"] == FINISHED] == ["first", "second"])


# ------------------------------------------------------------ the trail


def test_no_stage_is_shown_as_reached_before_the_engine_tells_a_step_of_it(played):
    at = played["documents"]
    assert at["handedOver"]["rows"] == [] and at["handedOver"]["now"] == "Starting"  # pressed Start: the engine has said nothing
    assert states(at["started"]) == [("folder", "next"), ("find", "next"), ("write", "next")]  # its plan, with nothing marked
    assert states(at["reading"]) == [("folder", "now"), ("find", "next"), ("write", "next")]
    assert states(at["found"]) == [("folder", "done"), ("find", "now"), ("write", "next")]
    assert states(at["writing"]) == [("folder", "done"), ("find", "done"), ("wake", "done"), ("write", "now")]
    assert states(at["finished"]) == [("folder", "done"), ("find", "done"), ("wake", "done"), ("write", "done")]
    for moment in ("started", "reading", "found", "waking", "writing"):
        assert sum(1 for row in at[moment]["rows"] if row["state"] == "now") <= 1
    assert at["reading"]["step"] == {"at": 1, "of": 3} and at["writing"]["step"] == {"at": 3, "of": 3}


def test_a_stage_that_was_not_promised_appears_when_it_happens(played):
    waking = played["documents"]["waking"]
    assert states(waking) == [("folder", "done"), ("find", "done"), ("wake", "now"), ("write", "next")]
    assert waking["now"] == "Loading the model into memory" and waking["step"] is None  # it is not one of the planned stages


def test_times_are_the_engines_and_only_the_stage_under_way_ticks(played):
    at = played["documents"]
    assert [row["seconds"] for row in at["finished"]["rows"]] == [0.4, 0, 2.5, 1.7]  # from the engine's 0.01, 0.42, 0.43, 2.9 and 4.61
    assert at["finished"]["total"] == 4.6 and at["finished"]["ticking"] is False and not any(row["ticking"] for row in at["finished"]["rows"])
    assert [row["ticking"] for row in at["writing"]["rows"]] == [False, False, False, True] and at["writing"]["ticking"] is True
    assert at["writing"]["rows"][3]["seconds"] is None  # how long it will take is not known, and not guessed


def test_what_was_read_and_found_is_kept_with_the_step(played):
    kept = played["documents"]["kept"]
    assert [(step["stage"], step["detail"]) for step in kept] == [("folder", "files"), ("find", "passages"), ("wake", ""), ("write", "model")]
    assert played["documents"]["reading"]["rows"][0]["lines"] == ["Reading the 2 files in Sample studies"]
    assert played["documents"]["agentWhile"] == "working"


def test_the_record_of_a_run_is_still_there_when_the_window_opens_again(played):
    assert played["reopened"] == {"same": True, "files": ["study-a.txt", "study-b.txt"], "passages": 2, "runs": 1}


def test_a_question_is_part_of_the_record_and_its_wait_is_not_called_work(played):
    web = played["web"]
    assert states(web["asking"]) == [("ask", "asking")] and web["asking"]["now"] == "Waiting for your answer" and web["asking"]["ticking"] is False
    assert states(web["answered"]) == [("ask", "done")] and web["answered"]["now"] == "Starting"
    assert web["answered"]["rows"][0]["lines"] == ["Search the web for this?", "You answered: Search"]
    assert states(web["searching"]) == [("ask", "done"), ("search", "now"), ("pages", "next"), ("write", "next")]
    assert web["got"]["rows"][1]["details"] == ["sent", "results"]
    # Opening the pages is a stage of its own, with how each page went as the engine said it.
    assert states(web["read"]) == [("ask", "done"), ("search", "done"), ("pages", "now"), ("write", "next")]
    assert web["read"]["rows"][2]["lines"] == ["Opening 2 pages: example.org, desks.example", "Reading example.org", "Read 1 of 2 pages"]
    assert web["read"]["rows"][2]["details"] == ["pages"] and web["read"]["rows"][1]["seconds"] == 3.3


def test_a_run_that_fails_or_is_stopped_shows_how_far_it_got(played):
    failed = played["web"]["failed"]
    assert states(failed) == [("ask", "done"), ("search", "done"), ("pages", "failed"), ("write", "unreached")] and played["web"]["task"] == "failed"
    assert states(played["stopped"]) == [("given", "done"), ("queue", "stopped"), ("write", "unreached")]
    assert states(played["saidNo"]) == [("ask", "stopped")] and played["saidNo"]["now"] == "Stopping"
    queued = played["queued"]
    assert states(queued["trail"]) == [("given", "done"), ("queue", "now"), ("write", "next")] and queued["said"] == "queued"


def test_every_run_of_a_task_stays_in_its_history(played):
    newest, before = played["history"]
    assert newest["state"] == "review" and before["state"] == "stopped" and before["rows"] == ["given:done", "queue:stopped", "write:unreached"]
    assert played["cap"] == {"kept": 300, "limit": 300, "firstGone": True, "task": "assigned"}  # the oldest records go first, past a limit


def test_a_record_from_before_stages_were_told_is_still_read(played):
    old = played["old"]
    assert [(row["label"], row["state"]) for row in old["rows"]] == [("Read the note Draft", "done"), ("Writing the answer", "done")] and old["total"] == 4.4


def test_the_page_draws_the_trail_from_the_record_and_starts_nothing():
    blocks = (WEB / "blocks.js").read_text(encoding="utf-8")
    trail = blocks[blocks.index("  function trail(run"):blocks.index("  function working(")]
    assert "reading.trail(run)" in trail and "store." not in trail  # it only draws what the record holds
    reading = (WEB / "reading.js").read_text(encoding="utf-8")
    assert "Date.now" not in reading and "setTimeout" not in reading  # what a run is said to be never depends on this side's clock
