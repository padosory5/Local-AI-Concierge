"""The operations screen: every agent's run drawn as connected nodes. A node is a stage the
engine told or planned and never one the page supposes; under it hang the things its steps
said they read or found; what the user does (the yes a run asks for, the review a result
waits for) is a node of its own.

The page's data scripts are played with Node by workspace_ops.js; where Node isn't installed
those tests are skipped. What the engine tells for it is tested in test_web_task.py."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from concierge.ui import workspace

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_ops.js")
WEB = workspace.PAGES
STATUSES = {"done", "running", "asking", "queued", "failed", "stopped", "skipped", "upcoming"}


@pytest.fixture(scope="module")
def played():
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    done = subprocess.run([NODE, str(PLAY)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def states(view):
    return [(node["key"], node["status"]) for node in view["nodes"]]


def node(view, key):
    return next(one for one in view["nodes"] if one["key"] == key)


def kids(view, key):
    return [(kid["text"], kid["status"], kid["sub"]) for kid in node(view, key)["kids"]]


def test_a_run_nobody_has_heard_of_yet_shows_no_stage(played):
    # Handed to the engine, and nothing told: no node is made up for it. Only the user's own review is known to come.
    assert states(played["web"]["handedOver"]) == [("review", "upcoming")] and played["web"]["handedOver"]["now"] == "Starting"


def test_a_question_is_the_users_node_and_shows_what_a_yes_would_set_going(played):
    asking = played["web"]["asking"]
    assert states(asking) == [("ask", "asking"), ("search", "upcoming"), ("pages", "upcoming"), ("write", "upcoming"), ("review", "upcoming")]
    ask = node(asking, "ask")
    assert ask["you"] and ask["asks"] and ask["label"] == "Search the web for this?" and ask["ticking"]
    assert played["web"]["taskWhileAsking"] == "asking"  # and the task is still never said to be running
    # Answered, the question is done with the user's own words under it; nothing else has moved, since the engine has said nothing.
    answered = played["web"]["answered"]
    assert states(answered)[:2] == [("ask", "done"), ("search", "upcoming")] and node(answered, "ask")["line"] == "You answered: Search"
    assert not node(answered, "ask")["asks"]


def test_a_stage_is_running_only_once_a_step_of_it_was_told(played):
    searched = played["web"]["searched"]
    assert states(searched) == [("ask", "done"), ("search", "running"), ("pages", "upcoming"), ("write", "upcoming"), ("review", "upcoming")]
    assert kids(searched, "search") == [("Sent “AI news December 2026”", "told", ""), ("Got 15 results", "told", "")]
    assert node(searched, "search")["ticking"] and node(searched, "search")["seconds"] is None
    assert sum(one["status"] == "running" for one in searched["nodes"]) == 1


def test_each_page_hangs_under_its_stage_and_changes_only_when_the_engine_says(played):
    web = played["web"]
    # Picked: named, and none of them started.
    assert kids(web["picked"], "pages") == [("example1.org", "upcoming", ""), ("example2.org", "upcoming", ""), ("example3.org", "upcoming", "")]
    assert node(web["picked"], "search")["status"] == "done" and node(web["picked"], "search")["seconds"] == 3.4  # by the engine's clock
    # One would not open and says why at once; one is being read; the third has not been touched.
    assert kids(web["reading"], "pages") == [("example1.org", "running", ""), ("example2.org", "upcoming", ""), ("example3.org", "skipped", "not opened: the site refused")]
    assert kids(web["second"], "pages") == [("example1.org", "done", "published 1 December 2026 · 6 lines noted"), ("example2.org", "running", ""),
                                            ("example3.org", "skipped", "not opened: the site refused")]
    # The summary has the last word on each: a page read and then found too old says so.
    assert kids(web["writing"], "pages")[1] == ("example2.org", "done", "read: older than the task asks for")
    assert node(web["writing"], "pages")["line"] == "Read 2 of 3 pages; 1 older than the task asks for"
    page = node(web["second"], "pages")["kids"][0]
    assert page["page"] and page["title"] == "AI lab opens a new centre" and page["id"] == "2.0"
    for view in web.values():
        if isinstance(view, dict):
            assert {one["status"] for one in view["nodes"]} | {kid["status"] for one in view["nodes"] for kid in one["kids"]} <= STATUSES | {"told"}


def test_a_finished_result_waits_at_the_users_review_and_approving_closes_it(played):
    finished = played["web"]["finished"]
    assert states(finished) == [("ask", "done"), ("search", "done"), ("pages", "done"), ("write", "done"), ("review", "asking")]
    assert node(finished, "review")["you"] and node(finished, "review")["line"] == "Version 1 is ready to read."
    assert node(played["web"]["approved"], "review")["status"] == "done" and node(played["web"]["approved"], "review")["line"] == "Approved"
    assert not any(one["ticking"] for one in played["web"]["approved"]["nodes"])  # nothing counts on once it is over


def test_waiting_for_the_model_is_a_node_only_when_the_engine_says_so(played):
    queued = played["docs"]["queued"]
    assert states(queued) == [("queue", "queued"), ("folder", "upcoming"), ("find", "upcoming"), ("write", "upcoming"), ("review", "upcoming")]
    assert node(queued, "queue")["label"] == "Waiting its turn" and node(queued, "queue")["line"] == "Waiting for the model: another task is using it"
    assert played["docs"]["agent"] == "waiting"
    assert "queue" not in [key for key, _ in states(played["web"]["finished"])]  # a run that never waited has no such node


def test_a_run_that_failed_shows_where_and_what_it_never_reached(played):
    # The engine never says a stage was skipped: one that a run which ended never told is "not reached", and so is the review.
    failed = played["docs"]["failed"]
    assert states(failed) == [("queue", "done"), ("folder", "done"), ("find", "failed"), ("write", "skipped"), ("review", "skipped")]
    assert kids(failed, "folder") == [("study-a.txt", "done", ""), ("study-b.txt", "done", "")]
    assert [kid[0] for kid in kids(failed, "find")] == ["study-a.txt", "study-b.txt"]
    stopped = played["text"]["stopped"]
    assert states(stopped) == [("given", "stopped"), ("write", "skipped"), ("review", "skipped")]


def test_a_run_that_gave_up_before_telling_a_step_shows_which_step_failed(played):
    # The engine says with a failure which stage it was in. A file with no words: reading what goes with the task
    # failed, and the rest was not reached. It used to read "not reached" for every step, the one that failed included.
    assert states(played["text"]["blank"]) == [("given", "failed"), ("write", "skipped"), ("review", "skipped")]
    # A folder gone while its task waited: the wait is done, reading the folder failed, the rest was not reached.
    assert states(played["docs"]["gone"]) == [("queue", "done"), ("folder", "failed"), ("find", "skipped"), ("write", "skipped"), ("review", "skipped")]
    assert sum(one["status"] == "failed" for one in played["docs"]["gone"]["nodes"]) == 1


def test_a_failure_nobody_tried_again_is_not_pushed_out_by_newer_work(played):
    # In the real window twelve approved results pushed both failed runs out of the eight shown, and Operations
    # then held no sign of them. A failure that still stands comes first; the rest is the newest, as before.
    shown = played["shown"]
    assert shown["standing"] == ["Sum up these notes.", "What did the study find?"]
    assert shown["two"] == shown["standing"] and shown["all"] and shown["plain"]
    assert shown["afterAgain"] == ["What did the study find?"]  # tried again, the old failure no longer stands
    ops = (WEB / "ops.js").read_text(encoding="utf-8")
    # Since R1 an answer that ran out of room and was not tried again stands in front the same way (`stillStands`).
    assert "reading.shown(over, MAX_FINISHED, stillStands)" in ops and "store.stillFailed(run) ||" in ops


def test_the_agents_left_the_side_list_and_what_each_is_doing_is_on_this_screen():
    css = (WEB / "noir.css").read_text(encoding="utf-8")
    app = (WEB / "app.js").read_text(encoding="utf-8")
    ops = (WEB / "ops.js").read_text(encoding="utf-8")
    # Until 22 December 2026 every agent was listed in the side list with what it was doing, and a narrow or short window had
    # rules to keep that readable. The side list is four tabs now (the user's decision), so those rules went with the list:
    # what each agent is doing is the head of its column here, on the screen the Workflow tab opens.
    assert "side-agent" not in app and "side-agent" not in css
    assert '["operations", "Workflow"]' in app and "col-state" in ops and ".col-state.asking { color: var(--attention); }" in css
    assert "agentNow" in ops  # still worked out in one place, for the screens that say it


def test_a_face_asks_only_for_the_user_and_keeps_its_beat():
    kit = (WEB / "kit.js").read_text(encoding="utf-8")
    css = (WEB / "noir.css").read_text(encoding="utf-8")
    # Waiting its turn is not asking: only a run that needs the user's yes makes a face look up.
    assert 'state === "review" ? "ask"' in kit and '"waiting" ||' not in kit
    # The working face begins where the clock is, by the length the stylesheet gives its two frames; no timer moves it.
    assert "const BEAT = 600" in kit and "animationDelay" in kit and "at-work 0.6s step-end infinite" in css
    assert len(re.findall(r"setInterval", kit)) == 1


def test_a_no_ends_the_run_at_the_question_with_what_the_user_answered(played):
    # Until the engine says it stopped, the run is neither asking nor working; then it is stopped at the user's own step, and no stage was reached.
    refusing, refused = played["docs"]["refusing"], played["docs"]["refused"]
    assert states(refusing)[0] == ("ask", "stopped") and not node(refusing, "ask")["asks"]
    assert states(refused) == [("ask", "stopped"), ("folder", "skipped"), ("find", "skipped"), ("write", "skipped"), ("review", "skipped")]
    ask = node(refused, "ask")
    assert ask["you"] and ask["label"] == "Start this task?" and ask["line"] == "You answered: Cancel" and not ask["ticking"]
    # The screen says so in those words, on the card and in the panel, and never that work was cut short.
    script = (WEB / "ops.js").read_text(encoding="utf-8")
    assert "at the question" in script and "Nothing was done." in script


def test_what_was_read_says_how_much_and_a_version_sent_back_keeps_why(played):
    text = played["text"]
    assert kids(text["writing"], "given") == [("Read the first 1,008 words of Sample introduction, of 1,738: that is what the built-in model has room for", "done", "1008 words")]
    assert kids(text["writing"], "write") == [("Loading the model into memory", "told", "")] and node(text["writing"], "write")["line"] == "Writing the answer"
    assert node(text["review"], "review")["status"] == "asking"
    assert node(text["sentBack"], "review")["status"] == "done" and node(text["sentBack"], "review")["line"] == "Sent back: Shorter still."
    # The rewrite was stopped: the version that was there is the one to review again.
    assert node(text["firstAfterStop"], "review")["status"] == "asking"


def test_a_node_is_found_again_by_its_id_and_a_record_from_before_still_names_its_pages(played):
    assert played["part"] == {"node": "pages", "kid": "example2.org", "title": "Chip maker ships AI parts", "whole": None, "none": None, "found": True, "gone": None}
    old = played["old"]
    assert states(old) == [("search", "done"), ("pages", "done"), ("write", "done"), ("review", "done")]
    assert ("example1.org", "done", "6 lines noted") in kids(old, "pages") and ("example2.org", "skipped", "not opened: no answer in time") in kids(old, "pages")


def test_the_screen_draws_runs_only_from_the_record_and_moves_nothing_itself():
    script = (WEB / "ops.js").read_text(encoding="utf-8")
    assert "reading.flow(" in script
    # No timer and no state of its own about a run: the one clock on a page is the kit's, and a status is only ever what the store heard.
    assert not re.search(r"setInterval|setTimeout|requestAnimationFrame", script)
    assert not re.search(r"\.state\s*=[^=]|\.status\s*=[^=]", script)
    assert "store.heard" not in script and "innerHTML" not in script.replace("mark.innerHTML", "")
    # It is loaded by the page after what it draws from, and the shell knows the screen and the selected step.
    page = (WEB / "index.html").read_text(encoding="utf-8")
    assert page.index("reading.js") < page.index("ops.js") < page.index("pages.js")
    assert '"operations"' in (WEB / "app.js").read_text(encoding="utf-8") and "operations" in (WEB / "pages.js").read_text(encoding="utf-8")
