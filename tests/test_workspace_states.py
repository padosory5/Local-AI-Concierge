"""R1's third milestone (6 December 2026): the window's states, played step by step.

The page's own store.js, reading.js, blocks.js, review.js and ops.js are played with Node by
workspace_states.js through the sequences of evals/reliability/r1-design.md section 8, on the
engine's real events where an end is the engine's (a result, one that ran out of room) and the
engine's own words where it fails. After every step the harness hands back where the task, its runs
and its versions stand, and what the task's block, the review page's bar, Operations and Home offer;
and at every step these hold, or the step names what broke:
  at most one version of a task is in review, and a task in review has exactly one to review;
  a task with no version in review is never said to be in review, and none with one is anything else
  but a cancelled one;
  a cancelled task stays cancelled;
  with no run going, saving and opening the workspace again changes nothing.
Where Node isn't installed these tests are skipped.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from concierge.execution import INCOMPLETE
from tests.test_coverage import Full, given
from tests.test_execution import Model
from tests.test_task_material import note

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_states.js")
TRIP = note("Trip costs", "The fare is 88 dollars and the hotel is 140 dollars a night.")
WAITS = "Its result waits for your review. Approve it, or send it back with a note."
NOTHING = "Nothing waits for your review."
AFTER_CANCEL = "It ended after the task was cancelled."
CLOSED = "Noir was closed while this was running."
FAILED = {"type": "Failed", "text": "The built-in model stopped answering. Try again in a moment.", "stage": "write", "cause": "unreachable",
          "used": {"calls": 1, "read": 300, "written": 12}}
STOPPED = {"type": "Stopped"}


def play(tmp_path, steps, key="writer", older=None, page=False, drawn=False):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    asked = {"key": key, "steps": steps, "page": page, "drawn": drawn, **({"older": older} if older is not None else {})}
    question = tmp_path / "asked-states.json"
    question.write_text(json.dumps(asked), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(question)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    played = json.loads(done.stdout)
    # The rules that hold of the workspace as it is opened, and at every step of every sequence.
    assert played["openedWrong"] == [], played["openedWrong"]
    for at, step in enumerate(played["steps"]):
        assert step["wrong"] == [], (at, step["did"], step["wrong"])
    return played["steps"], played


def finished(words="The fare is 88 dollars and the hotel is 140 dollars a night.", **sent):
    """The engine's own events for a Writer run that finished with `words`."""
    _, heard = given(Model(pieces=(words,)), resources=[TRIP], **sent)
    return heard


def ran_out(**sent):
    """The engine's own events for a Writer run whose answer filled the model's room."""
    done, heard = given(Full((1164, 2932), pieces=("The fare is 88 dollars. Wait, ", "is it possible that the hotel")), end=INCOMPLETE, resources=[TRIP], **sent)
    return done, heard


def hear(events, run=None):
    return {"do": "hear", "events": events, **({"run": run} if run else {})}


def versions(step):
    return {one["name"]: one for one in step["versions"]}


def runs(step):
    return {one["name"]: one for one in step["runs"]}


FIRST = [{"do": "run", "key": "writer"}, hear(finished())]


# ------------------------------------------------------------ an incomplete answer, first and in a send-back

def test_an_incomplete_first_answer_is_its_own_state_kept_whole_and_never_for_approval(tmp_path):
    done, heard = ran_out()
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear(heard), {"do": "reopen"}])
    for step in steps[1:]:  # as heard, and opened again
        assert step["status"] == "incomplete" and step["inReview"] is None
        (run,) = step["runs"]
        assert (run["state"], run["why"], run["cut_off"], run["text"], run["coverage"]) == ("incomplete", done["why"], done["cut_off"], done["text"], True)
        (version,) = step["versions"]
        assert (version["state"], version["why"], version["answer"], version["text"]) == ("incomplete", done["why"], done["answer"], done["text"])
        assert version["standing"] == {"key": "incomplete", "words": "Incomplete", "tone": "wait"} and version["shownInOutputs"]
        # Never put up for approval anywhere: not on the review page, its node, Operations or Home.
        assert step["review"]["can"] == {"approve": False, "sendBack": False} and step["review"]["retry"] and step["review"]["opens"] == "v1"
        assert "Approve" not in step["bar"] and {"Try again", "Try again with a note"} <= set(step["bar"])
        assert step["reviewNode"]["r1"] == {"status": "skipped", "line": "Not for approval"} and step["standing"]["r1"] == "Incomplete"
        assert step["inHand"] == [] and step["attention"] == [{"kind": "incomplete", "why": "Incomplete: ran out of room"}]
        assert step["stats"]["incomplete"] == 1 and step["stats"]["review"] == 0 and step["agentNow"] == "Ran out of room"
        assert [one["label"] for one in step["block"]] == ["Try again", "Try again with a note", "Read it"]
        assert [(one["label"], one["disabled"]) for one in step["cards"]] == [("Open", False), ("Try again", False)]
        assert done["why"] in step["barWords"]


def test_an_incomplete_runs_card_opens_on_its_own_version_and_tries_again_while_the_task_is_incomplete(tmp_path):
    _, heard = ran_out()
    steps, played = play(tmp_path, [{"do": "run", "key": "writer"}, hear(heard),
                                    {"do": "press", "where": "cards", "label": "Open"},
                                    {"do": "press", "where": "cards", "label": "Try again"},
                                    hear(finished("The fare is 88 dollars."))])
    # Open goes to the review page on the incomplete run's own version, not on the one the page would choose.
    v1 = next(one for one in played["closed"]["artifacts"] if one["state"] == "incomplete")
    assert steps[2]["reviews"] == [{"task": v1["task"], "version": v1["id"]}]
    # Try again is a fresh run with no note: nothing of the unfinished version goes.
    assert steps[3]["answer"] == {"pressed": True, "why": ""} and steps[3]["status"] == "running"
    assert (played["briefs"][1]["note"], played["briefs"][1]["before"]) == ("", "") and "before_why" not in played["briefs"][1]
    last = steps[4]
    assert last["status"] == "review" and last["inReview"] == "v2" and versions(last)["v1"]["state"] == "incomplete"
    # Once a version waits for review, the old incomplete card offers no Try again: only Open, on its own version.
    assert [one["label"] for one in last["cards"] if one["run"] == "r1"] == ["Open"] and last["inHand"] == ["r2"]
    assert last["review"]["opens"] == "v2" and last["reviewOf"]["v1"]["standing"] == "incomplete" and not last["reviewOf"]["v1"]["can"]["approve"]
    assert versions(last)["v1"]["standing"]["tone"] == "off"


def test_try_again_with_a_note_after_an_incomplete_answer_sends_the_task_and_the_note_only(tmp_path):
    _, heard = ran_out()
    steps, played = play(tmp_path, [{"do": "run", "key": "writer"}, hear(heard),
                                    {"do": "press", "where": "block", "label": "Try again with a note"},
                                    {"do": "dialog", "note": "Only the total, please."}])
    assert steps[2]["dialogs"] == ["Try again with a note"]
    assert steps[3]["answer"] is True and steps[3]["status"] == "running"
    brief = played["briefs"][1]
    assert (brief["note"], brief["before"]) == ("Only the total, please.", "") and "before_why" not in brief
    assert runs(steps[3])["r2"]["sentBack"] is None and runs(steps[3])["r2"]["note"] == "Only the total, please."


def test_a_note_goes_with_a_fresh_start_only_where_the_task_is_incomplete(tmp_path):
    steps, played = play(tmp_path, [{"do": "run", "key": "writer"}, hear([FAILED]), {"do": "start", "note": "Shorter."}, {"do": "start"}])
    assert steps[2]["answer"] == {"ok": False, "why": "Only an incomplete task is tried again with a note."} and steps[2]["status"] == "failed"
    assert steps[3]["answer"] == {"ok": True} and len(played["briefs"]) == 2 and played["briefs"][1]["note"] == ""


def test_an_incomplete_send_back_puts_version_1_back_and_sending_it_back_again_makes_version_3_from_it(tmp_path):
    first = finished()
    _, cut = ran_out(note="Shorter.", before="The fare is 88 dollars and the hotel is 140 dollars a night.")
    third = finished("88 dollars, and 140 a night.", note="Shorter.", before="The fare is 88 dollars and the hotel is 140 dollars a night.")
    steps, played = play(tmp_path, [{"do": "run", "key": "writer"}, hear(first), {"do": "sendBack", "note": "Shorter."}, hear(cut),
                                    {"do": "start"}, {"do": "sendBack", "note": "Shorter."}, hear(third)])
    after = steps[3]
    assert after["status"] == "review" and after["inReview"] == "v1" and after["rewrite"] == "r2"
    v = versions(after)
    assert (v["v1"]["state"], v["v2"]["state"], v["v2"]["from"]) == ("review", "incomplete", "v1")
    assert v["v2"]["standing"] == {"key": "incomplete", "words": "Incomplete", "tone": "off"}  # history: version 1 is the one to decide on
    assert after["attention"] == [{"kind": "review", "why": "Ready for your review. The rewrite you asked for ran out of room"}]
    assert after["review"]["opens"] == "v1" and after["review"]["rewrite"] == {"state": "incomplete", "note": "Shorter.", "error": ""}
    assert "The rewrite you asked for ran out of room" in after["barWords"] and after["bars"]["v2"][-1] == "Version 1 waits for your review."
    assert after["inHand"] == ["r1"] and after["standing"]["r2"] == "Incomplete" and [one["label"] for one in after["cards"]] == ["Open"]
    # No Try again after a send-back that did not finish: a fresh start is refused, and Send back again is the way on, its note in the box.
    assert steps[4]["answer"] == {"ok": False, "why": WAITS} and "Try again" not in steps[4]["bar"]
    assert "[Shorter.]" in after["barWords"] and "your note is in the box" in after["barWords"]
    last = steps[6]
    v = versions(last)
    assert (v["v1"]["state"], v["v2"]["state"], v["v3"]["state"], v["v3"]["from"]) == ("earlier", "incomplete", "review", "v1")
    assert last["review"]["previous"] == "Version 1" and last["review"]["sentBack"][0] == "Shorter."
    briefs = played["briefs"]
    assert [brief["before"] for brief in briefs[1:]] == [first[-1]["answer"]] * 2


# ------------------------------------------------------------ stopped and failed send-backs, and a fresh start refused

@pytest.mark.parametrize("ended", [STOPPED, FAILED], ids=["stopped", "failed"])
def test_a_send_back_that_does_not_finish_refuses_start_and_try_again_and_approve_marks_the_run_that_made_it(tmp_path, ended):
    steps, played = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, hear([ended]), {"do": "start"},
                                            {"do": "press", "where": "cards", "label": "Try again"}, {"do": "approve"}])
    back = steps[3]
    assert back["status"] == "review" and back["inReview"] == "v1" and runs(back)["r2"]["state"] == ended["type"].lower()
    assert back["canStart"] == {"ok": False, "why": WAITS} and back["inHand"] == ["r1"]
    assert not [one for one in back["cards"] if one["label"] == "Try again"] and steps[5]["answer"] == {"pressed": False}
    assert steps[4]["answer"] == {"ok": False, "why": WAITS} and len(played["briefs"]) == 2
    if ended is FAILED:
        assert runs(back)["r2"]["cause"] == "unreachable" and back["attention"][0]["why"].startswith("Ready for your review. The rewrite you asked for failed:")
    done = steps[6]
    assert done["answer"] == {"ok": True} and done["status"] == "completed"
    assert (runs(done)["r1"]["state"], runs(done)["r2"]["state"]) == ("done", ended["type"].lower())
    assert versions(done)["v1"]["state"] == "approved" and done["standing"]["r1"] == "Approved"


@pytest.mark.parametrize("ended", ["finished", "incomplete", "failed", "stopped"])
def test_a_send_backs_end_heard_before_the_engine_answers_its_start(tmp_path, ended):
    # The version taken is marked before the engine answers, so an end that comes first finds it taken and puts it back.
    events = {"finished": finished("The fare is 88 dollars.", note="Shorter.", before="x"), "incomplete": ran_out(note="Shorter.", before="x")[1],
              "failed": [FAILED], "stopped": [STOPPED]}[ended]
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter.", "early": events}])
    end = steps[-1]
    assert end["answer"] == {"ok": True} and end["status"] == "review" and runs(end)["r2"]["ended"]
    v = versions(end)
    if ended == "finished":
        assert (end["inReview"], v["v1"]["state"], v["v2"]["state"]) == ("v2", "earlier", "review")
    else:
        assert end["inReview"] == "v1" and v["v1"]["state"] == "review" and end["rewrite"] == "r2"


def test_two_versions_can_no_longer_come_into_review(tmp_path):
    # Today's fault 2: a stopped send-back, then a fresh start, used to finish a second version into review beside the first.
    steps, played = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, hear([STOPPED]), {"do": "start"}])
    assert steps[-1]["answer"]["ok"] is False and [one["state"] for one in steps[-1]["versions"]] == ["review"]


# ------------------------------------------------------------ cancel, and an end that comes after it

@pytest.mark.parametrize("late", ["finished", "incomplete", "failed", "stopped"])
def test_an_end_that_arrives_after_cancel_leaves_the_task_cancelled_and_makes_no_version(tmp_path, late):
    events = {"finished": finished("The fare is 88 dollars.", note="Shorter.", before="x"), "incomplete": ran_out(note="Shorter.", before="x")[1],
              "failed": [FAILED], "stopped": [STOPPED]}[late]
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, {"do": "cancel"}, hear(events)])
    end = steps[-1]
    assert end["status"] == "cancelled" and end["inReview"] is None
    r2 = runs(end)["r2"]
    assert r2["state"] == "stopped" and r2["steps"][-1] == AFTER_CANCEL
    if late in ("finished", "incomplete"):
        assert r2["text"] == events[-1]["text"]  # what it wrote stays on the run's record
    # No version is made, and the one sent back is as it was: waiting for nobody, read as Cancelled, never To review.
    assert [one["name"] for one in end["versions"]] == ["v1"] and versions(end)["v1"]["state"] == "review"
    assert versions(end)["v1"]["standing"]["key"] == "cancelled" and end["reviewNode"]["r1"] == {"status": "skipped", "line": "Cancelled"}
    assert end["inHand"] == [] and end["attention"] == [] and "Approve" not in end["bar"] and end["review"]["can"]["approve"] is False


def test_cancel_during_a_fresh_run_then_a_late_finish_makes_no_version(tmp_path):
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, {"do": "cancel"}, hear(finished())])
    assert steps[-1]["status"] == "cancelled" and steps[-1]["versions"] == [] and runs(steps[-1])["r1"]["state"] == "stopped"


def test_an_incomplete_task_can_be_cancelled_and_keeps_its_version_labelled(tmp_path):
    _, heard = ran_out()
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear(heard), {"do": "cancel"}])
    end = steps[-1]
    assert end["status"] == "cancelled" and versions(end)["v1"]["standing"]["words"] == "Incomplete" and end["attention"] == []


@pytest.mark.parametrize("sent_back", [False, True], ids=["fresh", "send-back"])
def test_cancel_then_the_window_closed_before_the_end_arrives(tmp_path, sent_back):
    start = FIRST + [{"do": "sendBack", "note": "Shorter."}] if sent_back else [{"do": "run", "key": "writer"}]
    steps, _ = play(tmp_path, start + [{"do": "cancel"}, {"do": "reopen"}])
    end = steps[-1]
    last = end["runs"][-1]
    assert end["status"] == "cancelled" and last["state"] == "stopped" and last["error"] == CLOSED and last["steps"][-1] == AFTER_CANCEL
    assert [one["state"] for one in end["versions"]] == (["review"] if sent_back else [])


# ------------------------------------------------------------ the window closed

def test_the_window_closed_during_a_send_back_puts_its_version_back_in_review(tmp_path):
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, {"do": "reopen"}])
    end = steps[-1]
    assert end["status"] == "review" and end["inReview"] == "v1" and runs(end)["r2"]["state"] == "stopped" and runs(end)["r2"]["error"] == CLOSED
    assert versions(end)["v1"]["shownInOutputs"] and end["inHand"] == ["r1"] and end["review"]["rewrite"]["state"] == "stopped"


def test_the_window_closed_during_a_fresh_run_gives_the_task_back(tmp_path):
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, {"do": "reopen"}])
    assert steps[-1]["status"] == "assigned" and runs(steps[-1])["r1"]["error"] == CLOSED


# ------------------------------------------------------------ deleting

@pytest.mark.parametrize("late, status", [("finished", "review"), ("incomplete", "incomplete"), ("failed", "failed"), ("stopped", "assigned")])
def test_the_version_sent_back_deleted_during_its_rewrite(tmp_path, late, status):
    events = {"finished": finished("The fare is 88 dollars.", note="Shorter.", before="x"), "incomplete": ran_out(note="Shorter.", before="x")[1],
              "failed": [FAILED], "stopped": [STOPPED]}[late]
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, {"do": "deleteVersion", "version": "v1"}, hear(events)])
    end = steps[-1]
    assert end["status"] == status and end["inReview"] == ("v2" if late == "finished" else None)


def test_the_version_in_review_deleted_leaves_nothing_to_approve_or_send_back(tmp_path):
    # Today's fault 7: Approve then approved the version that had been sent back.
    second = finished("The fare is 88 dollars.", note="Shorter.", before="x")
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, hear(second), {"do": "deleteVersion", "version": "v2"},
                                       {"do": "approve"}, {"do": "sendBack", "note": "Again."}])
    gone = steps[4]
    assert gone["status"] == "assigned" and gone["inReview"] is None and versions(gone)["v1"]["state"] == "earlier"
    assert steps[5]["answer"] == {"ok": False, "why": NOTHING} and steps[6]["answer"] == {"ok": False, "why": NOTHING}
    assert versions(steps[6])["v1"]["state"] == "earlier" and steps[6]["status"] == "assigned"


def test_a_task_deleted_during_a_send_back_keeps_its_version_in_the_outputs_reading_kept(tmp_path):
    steps, played = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, {"do": "deleteTask"}])
    end = steps[-1]
    assert end.get("gone") and end["runs"] == []
    (v1,) = end["versions"]
    assert v1["state"] == "review" and v1["standing"] == {"key": "kept", "words": "Kept", "tone": "off"} and v1["shownInOutputs"]


# ------------------------------------------------------------ an agent removed or deleted

@pytest.mark.parametrize("how", ["removeAgent", "deleteAgent"])
@pytest.mark.parametrize("ended", ["incomplete", "failed"])
def test_an_incomplete_or_failed_task_whose_agent_goes_is_created_again_and_can_be_given_to_someone(tmp_path, how, ended):
    events = ran_out()[1] if ended == "incomplete" else [FAILED]
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear(events), {"do": how}, {"do": "assign", "key": "analyst"}])
    assert steps[2]["status"] == "created" and steps[3]["answer"] == {"ok": True} and steps[3]["status"] == "assigned"
    # Given to someone else, the task is started from its block, and nothing waits on the user. An incomplete run's card
    # offers Try again only while its task is incomplete (a failed run's card keeps today's rule: whenever a start is allowed).
    assert [one["label"] for one in steps[3]["block"]] == ["Start"] and steps[3]["attention"] == []
    if ended == "incomplete":  # a deleted agent's runs go with it; a removed one's stay as history
        assert [one["label"] for one in steps[3]["cards"]] == (["Open"] if how == "removeAgent" else [])


@pytest.mark.parametrize("how", ["removeAgent", "deleteAgent"])
def test_an_agent_removed_or_deleted_during_a_send_back_returns_the_task_to_review(tmp_path, how):
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, {"do": how}])
    end = steps[-1]
    assert end["status"] == "review" and end["inReview"] == "v1"
    if how == "removeAgent":
        assert runs(end)["r2"]["state"] == "stopped" and "was removed from" in runs(end)["r2"]["error"]
    else:
        assert end["runs"] == []


def test_an_agent_removed_during_a_fresh_run_gives_the_task_back_created(tmp_path):
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, {"do": "removeAgent"}, hear(finished(), "r1")])
    assert steps[1]["status"] == "created" and runs(steps[1])["r1"]["state"] == "stopped"
    assert steps[2]["status"] == "created" and steps[2]["versions"] == []  # its end, heard later, changes nothing


@pytest.mark.parametrize("sent_back", [False, True], ids=["run", "send-back"])
def test_a_sample_agent_cleared(tmp_path, sent_back):
    work = [{"do": "sample"}, {"do": "start"}] + ([hear(finished()), {"do": "sendBack", "note": "Shorter."}] if sent_back else [])
    steps, _ = play(tmp_path, work + [{"do": "clearSample"}])
    end = steps[-1]
    assert end["status"] == ("review" if sent_back else "created") and end["runs"] == []
    assert end["inReview"] == ("v1" if sent_back else None)


# ------------------------------------------------------------ the review page

def test_a_completed_task_with_a_newer_incomplete_version_opens_on_the_approved_one(tmp_path):
    _, cut = ran_out(note="Shorter.", before="x")
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, hear(cut), {"do": "approve"}])
    end = steps[-1]
    assert end["status"] == "completed" and end["review"]["opens"] == "v1" and end["review"]["first"] == "v1"
    assert end["reviewOf"]["v2"] == {"shown": "v2", "standing": "incomplete", "words": "Incomplete", "can": {"approve": False, "sendBack": False}, "retry": False}
    assert end["bars"]["v2"][-1] == "Version 1 was approved." and "Try again" not in end["bars"]["v2"]


def test_send_back_says_what_will_be_sent(tmp_path):
    steps, _ = play(tmp_path, FIRST)
    assert "writes it again from this version and your note" in steps[-1]["barWords"]
    # A version saved before R1 kept no answer: only the task and the note go, and the box says so.
    older_heard = [{key: one for key, one in event.items() if key not in ("answer", "code_wrote")} for event in finished()]
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear(older_heard)])
    words = steps[-1]["barWords"]
    assert steps[-1]["review"]["sends"] == {"before": "", "before_why": "older"}
    assert "starts again from the task and your note, since this version was saved before Noir kept the model's own words" in words
    assert "writes it again from this version" not in words


# ------------------------------------------------------------ older saved files

def older(tmp_path, change):
    """A workspace saved by the window as it was before this milestone, changed as `change` says."""
    _, played = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, hear(finished("The fare is 88 dollars.", note="Shorter.", before="x"))])
    saved = {"version": 1, **played["closed"], "workflows": [], "events": [], "layouts": {}, "prefs": {"pinned": False},
             "starter": {"at": 1, "keys": ["writer", "analyst", "scout"]}, "intro": None}
    task = next(one for one in saved["tasks"] if any(it["task"] == one["id"] for it in saved["artifacts"]))
    v1, v2 = [one for one in saved["artifacts"] if one["task"] == task["id"]]
    change(task, v1, v2)
    return saved, task


@pytest.mark.parametrize("was", ["failed", "created", "assigned"])
def test_an_older_task_with_a_version_in_review_but_not_in_review_opens_in_review(tmp_path, was):
    def change(task, v1, v2):
        task["status"] = was
    saved, task = older(tmp_path, change)
    steps, played = play(tmp_path, [{"do": "approve"}], key="writer", older=saved)
    opened = next(one for one in played["opened"]["tasks"] if one["id"] == task["id"])
    assert opened["status"] == "review"
    assert steps[0]["answer"] == {"ok": True} and steps[0]["status"] == "completed"


def test_two_older_versions_in_review_keep_the_newer(tmp_path):
    def change(task, v1, v2):
        v1["state"] = "review"
    saved, task = older(tmp_path, change)
    _, played = play(tmp_path, [], key="writer", older=saved)
    assert [one["state"] for one in played["opened"]["artifacts"] if one["task"] == task["id"]] == ["earlier", "review"]


def test_a_completed_older_task_with_a_version_still_in_review(tmp_path):
    def change(task, v1, v2):
        task["status"], v1["state"], v2["state"] = "completed", "review", "approved"
    saved, task = older(tmp_path, change)
    _, played = play(tmp_path, [], key="writer", older=saved)
    assert [one["state"] for one in played["opened"]["artifacts"] if one["task"] == task["id"]] == ["earlier", "approved"]
    assert next(one for one in played["opened"]["tasks"] if one["id"] == task["id"])["status"] == "completed"


def test_an_older_file_with_nothing_to_put_right_opens_unchanged(tmp_path):
    saved, _ = older(tmp_path, lambda task, v1, v2: None)
    _, played = play(tmp_path, [], key="writer", older=saved)
    assert played["opened"] == {key: saved[key] for key in played["opened"]}


# ------------------------------------------------------------ what the review of this milestone found (17 December 2026)
#
# Four fresh reviewers read the milestone as built; each fault below was played here first, failing, and then fixed.

NOBODY = "Nobody is assigned to this task now, so it can't be sent back. It can still be approved."
SEND = [{"do": "press", "where": "bar", "label": "Send back"}, {"do": "write", "note": "Shorter."}, {"do": "press", "where": "note", "label": "Send back"}]


def labels(page):
    return [one["label"] for one in page["bar"]]


@pytest.mark.parametrize("ended", ["finished", "incomplete", "failed", "stopped"])
def test_after_send_back_on_the_review_page_it_opens_on_the_version_to_review_once_the_rewrite_is_over(tmp_path, ended):
    # The page held the version sent back for good: once version 2 was ready it still showed version 1, with no Approve.
    events = {"finished": finished("The fare is 88 dollars.", note="Shorter.", before="x"), "incomplete": ran_out(note="Shorter.", before="x")[1],
              "failed": [FAILED], "stopped": [STOPPED]}[ended]
    steps, played = play(tmp_path, FIRST + SEND + [hear(events)], page=True)
    writing, over = steps[-2], steps[-1]
    assert played["briefs"][1]["note"] == "Shorter." and writing["status"] == "running"
    # While it is written again the version sent back stays on the page, with Stop and nothing to decide.
    assert writing["onPage"]["version"] == "v1" and "Approve" not in labels(writing["onPage"]) and "Stop" in labels(writing["onPage"])
    if ended == "finished":
        assert over["onPage"]["version"] == "v2" and over["onPage"]["status"] == "To review"
    else:  # the rewrite did not finish: the version sent back is the one to review again, and the page says why
        assert over["onPage"]["version"] == "v1" and over["onPage"]["status"] == "To review"
        assert any("The rewrite you asked for" in one for one in over["onPage"]["banners"])
    assert {"Send back", "Approve"} <= set(labels(over["onPage"]))


def test_the_version_sent_back_stays_on_the_page_while_it_is_rewritten_whatever_newer_version_there_is(tmp_path):
    # A newer incomplete version is the newest, and with nothing in review the page would open on it during the rewrite.
    _, cut = ran_out(note="Shorter.", before="x")
    again = [{"do": "press", "where": "bar", "label": "Send back"}, {"do": "press", "where": "note", "label": "Send back"}]
    steps, played = play(tmp_path, FIRST + SEND + [hear(cut)] + again + [hear(finished("The fare is 88 dollars.", note="Shorter.", before="x"))], page=True)
    opened, writing, over = steps[-3], steps[-2], steps[-1]
    assert opened["onPage"]["box"] == "Shorter."  # the note of the rewrite that ran out is in the box
    assert writing["status"] == "running" and writing["onPage"]["version"] == "v1" and played["briefs"][2]["note"] == "Shorter."
    assert over["onPage"]["version"] == "v3" and over["inReview"] == "v3" and {"Send back", "Approve"} <= set(labels(over["onPage"]))


def test_a_version_picked_by_the_user_during_the_rewrite_stays_picked_when_it_is_over(tmp_path):
    # Letting go of the version held is only for the version held: a tab the user chose meanwhile is theirs.
    _, cut = ran_out(note="Shorter.", before="x")
    again = [{"do": "press", "where": "bar", "label": "Send back"}, {"do": "press", "where": "note", "label": "Send back"}]
    pick = {"do": "press", "where": "page", "label": "Version 2 · incomplete"}
    steps, _ = play(tmp_path, FIRST + SEND + [hear(cut)] + again + [pick, hear(finished("The fare is 88 dollars.", note="Shorter.", before="x"))], page=True)
    assert steps[-2]["onPage"]["version"] == "v2" and steps[-1]["onPage"]["version"] == "v2"


def test_with_the_note_box_open_there_is_one_try_again_and_it_needs_a_note(tmp_path):
    # Two buttons said Try again, and the one at the top refused to start once the box was open.
    _, heard = ran_out()
    steps, played = play(tmp_path, [{"do": "run", "key": "writer"}, hear(heard),
                                    {"do": "press", "where": "bar", "label": "Try again with a note"},
                                    {"do": "press", "where": "bar", "label": "Try again"},
                                    {"do": "write", "note": "Only the total."},
                                    {"do": "press", "where": "note", "label": "Try again"}], page=True)
    shut, opened, empty, started = steps[1]["onPage"], steps[2]["onPage"], steps[3], steps[5]
    assert labels(shut)[-2:] == ["Try again", "Try again with a note"]
    assert labels(opened).count("Try again") == 1 and opened["note"] == ["Cancel", "Try again"]
    assert empty["toasts"] == ["Say what should be different."] and empty["status"] == "incomplete" and len(played["briefs"]) == 2
    assert started["status"] == "running" and (played["briefs"][1]["note"], played["briefs"][1]["before"]) == ("Only the total.", "")


def test_try_again_with_the_box_shut_starts_with_no_note(tmp_path):
    _, heard = ran_out()
    steps, played = play(tmp_path, [{"do": "run", "key": "writer"}, hear(heard), {"do": "press", "where": "bar", "label": "Try again"}], page=True)
    assert steps[-1]["status"] == "running" and played["briefs"][1]["note"] == ""


AFTER = {"finished": "It finished after the task was cancelled, so nothing was put up for review.",
         "incomplete": "It ran out of room after the task was cancelled, so what it wrote was not kept as a version.",
         "failed": FAILED["text"], "stopped": "Stopped before it finished."}


@pytest.mark.parametrize("late", ["finished", "incomplete", "failed", "stopped"])
@pytest.mark.parametrize("sent_back", [False, True], ids=["run", "send-back"])
def test_a_run_that_ended_after_cancel_says_how_it_ended_and_never_that_it_stopped_before_it_finished(tmp_path, late, sent_back):
    # The engine had said Finished, and the card and the task's panel said "Stopped before it finished."
    sent = {"note": "Shorter.", "before": "x"} if sent_back else {}
    events = {"finished": finished("The fare is 88 dollars.", **sent), "incomplete": ran_out(**sent)[1], "failed": [FAILED], "stopped": [STOPPED]}[late]
    start = FIRST + [{"do": "sendBack", "note": "Shorter."}] if sent_back else [{"do": "run", "key": "writer"}]
    steps, _ = play(tmp_path, start + [{"do": "cancel"}, hear(events), {"do": "reopen"}])
    name = "r2" if sent_back else "r1"
    for end in steps[-2:]:  # as heard, and opened again
        assert end["status"] == "cancelled"
        run = runs(end)[name]
        # Why is on the run's record, which is what the task's panel reads; only a run the engine really stopped has none.
        assert run["state"] == "stopped" and run["error"] == ("" if late == "stopped" else AFTER[late]) and run["steps"][-1] == AFTER_CANCEL
        (card,) = [one for one in end["says"] if one["run"] == name]
        assert card["text"] == AFTER[late]
        # Its foot names no stage: the sentence that it ended after Cancel is not one.
        assert card["foot"] == "Cancelled" and AFTER_CANCEL not in card["foot"]


def test_the_introductions_step_shows_the_run_that_made_the_result_it_shows(tmp_path):
    # After a rewrite ran out of room the card gave version 1 the rewrite's time.
    _, cut = ran_out(note="Shorter.", before="x")
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, hear(cut)])
    assert steps[1]["intro"] == {"state": "done", "run": "r1", "result": "v1"}
    assert steps[-1]["intro"] == {"state": "done", "run": "r1", "result": "v1"}


def test_a_finished_cards_foot_keeps_its_words_and_its_buttons_apart(tmp_path):
    # The buttons were wrapped in a span, which the foot's own rule for its words squeezed to half the card and clipped.
    _, heard = ran_out()
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear(heard)])
    (card,) = steps[-1]["says"]
    assert card["tags"][0] == "span" and "span" not in card["tags"][1:]
    css = (Path(__file__).parent.parent / "concierge/ui/workspace/web/noir.css").read_text(encoding="utf-8")
    assert ".outc-foot span {" in css  # the rule the words need, which nothing else in the foot may fall under


@pytest.mark.parametrize("which", ["in review", "earlier"])
def test_a_run_whose_result_was_deleted_is_never_said_to_be_approved(tmp_path, which):
    second = [{"do": "sendBack", "note": "Shorter."}, hear(finished("The fare is 88 dollars.", note="Shorter.", before="x"))]
    steps, _ = play(tmp_path, FIRST + (second if which == "earlier" else []) + [{"do": "deleteVersion", "version": "v1"}])
    end = steps[-1]
    assert end["standing"]["r1"] == "Result deleted" and end["reviewNode"]["r1"] == {"status": "skipped", "line": "Result deleted"}
    (card,) = [one for one in end["says"] if one["run"] == "r1"]
    assert (card["text"], card["foot"]) == ("Its result was deleted.", "Result deleted")
    assert "r1" not in end["inHand"]


def test_an_approved_result_deleted_later_still_reads_approved(tmp_path):
    steps, _ = play(tmp_path, FIRST + [{"do": "approve"}, {"do": "deleteVersion", "version": "v1"}])
    assert steps[-1]["standing"]["r1"] == "Approved" and steps[-1]["status"] == "completed"


@pytest.mark.parametrize("how", ["removeAgent", "deleteAgent"])
def test_a_task_in_review_with_nobody_assigned_says_it_can_be_approved_and_not_sent_back(tmp_path, how):
    # The banner said "Send it back again", and Send back answered "Assign an agent first.", which can't be done.
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, {"do": how}, {"do": "sendBack", "note": "Again."}, {"do": "approve"}])
    gone = steps[3]
    assert gone["status"] == "review" and gone["review"]["can"] == {"approve": True, "sendBack": False}
    back = next(one for one in gone["onPage"]["bar"] if one["label"] == "Send back")
    assert back["disabled"] and back["title"] == NOBODY
    assert "Send it back again" not in gone["barWords"] and "Assign an agent first" not in gone["barWords"]
    if how == "removeAgent":  # its run is still on record, so the page says what became of the rewrite
        assert "Nobody is assigned to this task now, so it can be approved but not sent back." in gone["barWords"]
    assert steps[4]["answer"] == {"ok": False, "why": NOBODY} and steps[4]["status"] == "review"
    assert steps[5]["answer"] == {"ok": True} and steps[5]["status"] == "completed"


# ------------------------------------------------------------ older saved files the review found still stuck

def saved_from(tmp_path, steps):
    """A workspace file as the window saves it, after `steps`."""
    _, played = play(tmp_path, steps)
    saved = {"version": 1, **played["closed"], "workflows": [], "events": [], "layouts": {}, "prefs": {"pinned": False},
             "starter": {"at": 1, "keys": ["writer", "analyst", "scout"]}, "intro": None}
    task = next(one for one in saved["tasks"] if any(it["task"] == one["id"] for it in saved["executions"]))
    return saved, task


def opened_task(played, task):
    return next(one for one in played["opened"]["tasks"] if one["id"] == task["id"])


@pytest.mark.parametrize("assigned", [True, False])
def test_an_older_task_in_review_with_no_version_in_review_is_given_back(tmp_path, assigned):
    # The earlier window's fault 7, as it saved it: the version in review deleted, the task left in review. Under this
    # milestone's rule a start is refused while a task is in review, so it opened with no way on but Cancel or Delete.
    saved, task = older(tmp_path, lambda task, v1, v2: None)
    saved["artifacts"] = [one for one in saved["artifacts"] if not (one["task"] == task["id"] and one["state"] == "review")]
    if not assigned:
        saved["assignments"] = [one for one in saved["assignments"] if one["task"] != task["id"]]
    steps, played = play(tmp_path, [{"do": "approve"}] + ([{"do": "start"}] if assigned else [{"do": "assign", "key": "analyst"}]), key="writer", older=saved)
    assert opened_task(played, task)["status"] == ("assigned" if assigned else "created")
    assert steps[0]["answer"] == {"ok": False, "why": NOTHING}
    assert steps[1]["answer"]["ok"] is True and steps[1]["status"] == ("running" if assigned else "assigned")


@pytest.mark.parametrize("was", ["failed", "assigned", "incomplete"])
def test_an_older_task_whose_agent_went_after_it_failed_can_be_given_to_someone_again(tmp_path, was):
    # Fault 6, as saved: a failed task with nobody assigned could not be given to anyone, started or cancelled.
    saved, task = saved_from(tmp_path, [{"do": "run", "key": "writer"}, hear([FAILED])])
    saved["assignments"] = [one for one in saved["assignments"] if one["task"] != task["id"]]
    next(one for one in saved["tasks"] if one["id"] == task["id"])["status"] = was
    steps, played = play(tmp_path, [{"do": "assign", "key": "analyst"}], key="writer", older=saved)
    assert opened_task(played, task)["status"] == "created"
    assert steps[0]["answer"] == {"ok": True} and steps[0]["status"] == "assigned"


@pytest.mark.parametrize("assigned", [True, False])
@pytest.mark.parametrize("sent_back", [False, True], ids=["run", "send-back"])
def test_an_older_task_left_running_with_no_run_is_given_back(tmp_path, assigned, sent_back):
    # Fault 6 again: the earlier window's Clear sample data left a sample agent's task running with no run.
    saved, task = saved_from(tmp_path, (FIRST + [{"do": "sendBack", "note": "Shorter."}]) if sent_back else [{"do": "run", "key": "writer"}])
    going = next(one for one in saved["executions"] if one["task"] == task["id"] and not one["ended"])
    saved["executions"].remove(going)
    if not assigned:
        saved["assignments"] = [one for one in saved["assignments"] if one["task"] != task["id"]]
    _, played = play(tmp_path, [], key="writer", older=saved)
    assert opened_task(played, task)["status"] == ("assigned" if assigned else "created")


def test_an_older_task_left_running_with_no_run_and_a_version_in_review_opens_in_review(tmp_path):
    # The earlier window let a fresh run start beside a version in review; left running with no run, that version still waits.
    saved, task = saved_from(tmp_path, FIRST)
    next(one for one in saved["tasks"] if one["id"] == task["id"])["status"] = "running"
    steps, played = play(tmp_path, [{"do": "approve"}], key="writer", older=saved)
    assert opened_task(played, task)["status"] == "review"
    assert steps[0]["answer"] == {"ok": True} and steps[0]["status"] == "completed"


def test_clearing_sample_data_never_leaves_a_task_in_review_with_nothing_to_review(tmp_path):
    # A task of the user's own in an earlier version's sample Space keeps no result once that Space is cleared.
    steps, _ = play(tmp_path, [{"do": "sampleSpace"}, {"do": "start"}, hear(finished()), {"do": "clearSample"}, {"do": "approve"}])
    assert steps[2]["status"] == "review"
    assert steps[3]["status"] == "assigned" and steps[3]["versions"] == [] and steps[3]["inReview"] is None
    assert steps[4]["answer"] == {"ok": False, "why": NOTHING}


def before_r1(saved):
    """The same file as the window saved it before R1: no version kept the model's own words or where it came from, no run what it sent back."""
    for one in saved["artifacts"]:
        for key in ("answer", "code_wrote", "from", "why", "cut_off"):
            one.pop(key, None)
    for one in saved["executions"]:
        one.pop("sentBack", None)
    return saved


def test_a_file_saved_before_r1_opens_unchanged_and_is_read_by_number(tmp_path):
    saved, task = older(tmp_path, lambda task, v1, v2: None)
    saved = before_r1(saved)
    steps, played = play(tmp_path, [{"do": "sendBack", "note": "One line."}], key="writer", older=saved)
    assert played["opened"] == {key: saved[key] for key in played["opened"]}
    assert all("answer" not in one and "from" not in one for one in played["opened"]["artifacts"])
    # Read as it always was: what was asked of version 1 is the next version's note, and Previous is the one before.
    told = play(tmp_path, [{"do": "reopen"}], key="writer", older=saved)[0][0]["review"]
    assert told["sentBack"] == ["Shorter.", ""] and told["previous"] == "Version 1" and told["sends"] == {"before": "", "before_why": "older"}
    # Sent back under today's window, only the task and the note go, and the brief says why.
    assert steps[0]["answer"]["ok"] is True
    assert (played["briefs"][0]["before"], played["briefs"][0]["before_why"], played["briefs"][0]["note"]) == ("", "older", "One line.")


def test_an_older_version_is_not_credited_with_the_note_of_a_later_try_again(tmp_path):
    # Version 1 was saved before R1 and its rewrite deleted. The next version on file came of Try again with a note, which
    # sent nothing of version 1: its note was read as what version 1 had been sent back with.
    _, cut = ran_out()
    saved, task = saved_from(tmp_path, [{"do": "run", "key": "writer"}, hear(cut), {"do": "start", "note": "Only the total."},
                                        hear(finished("The total is 228 dollars.", note="Only the total.")), {"do": "deleteVersion", "version": "v1"}])
    (retry,) = [one for one in saved["artifacts"] if one["task"] == task["id"]]
    assert retry["note"] == "Only the total." and "from" not in retry
    first = {key: one for key, one in retry.items() if key not in ("answer", "note")} | {"id": "an-older-version", "run": "a-run-no-longer-kept", "state": "earlier", "note": "", "created": retry["created"] - 5000}
    saved["artifacts"].insert(saved["artifacts"].index(retry), first)
    steps, _ = play(tmp_path, [{"do": "reopen"}], key="writer", older=saved)
    assert steps[0]["review"]["sentBack"] == ["", ""]


# ------------------------------------------------------------ what the second review found (17 to 19 December 2026)
#
# Three more reviewers read the fixes above. Two finished, and a skeptic confirmed the findings of one; the third was cut
# off by the usage limit and left the faults it had planted that no test caught. Each fault below failed here first, and
# each planted fault that changes what the user sees fails a test now.

WEB = Path(__file__).parent.parent / "concierge" / "ui" / "workspace" / "web"
AGAIN = [{"do": "press", "where": "bar", "label": "Send back"}, {"do": "press", "where": "note", "label": "Send back"}]
GONE_SPACE = "Its Space is gone, so it can't be started. Delete it, and make the task again in a Space."
SHORTER = {"note": "Shorter.", "before": "x"}
BOX = [{"do": "press", "where": "bar", "label": "Try again with a note"}]


@pytest.mark.parametrize("which", ["in review", "earlier", "cancelled"])
def test_the_panel_of_a_run_whose_result_was_deleted_says_so_and_not_that_it_ended_without_one(tmp_path, which):
    # The card said "Its result was deleted." and the panel it opens said "The run ended without a result".
    before = {"in review": [], "earlier": [{"do": "sendBack", "note": "Shorter."}, hear(finished("The fare is 88 dollars.", **SHORTER))], "cancelled": [{"do": "cancel"}]}[which]
    steps, _ = play(tmp_path, FIRST + before + [{"do": "deleteVersion", "version": "v1"}])
    (card,) = [one for one in steps[-1]["says"] if one["run"] == "r1"]
    assert (card["text"], card["foot"], card["key"]) == ("Its result was deleted.", "Result deleted", "stopped")
    assert "Result deleted" in card["panel"] and "ended without a result" not in card["panel"]
    assert "It finished with a result, which was deleted afterwards" in card["panel"]
    # Its head said "Not reached" of a review that was reached: the result waited there until it was deleted.
    assert "Result deleted" in card["head"] and "Not reached" not in card["head"]


@pytest.mark.parametrize("ended", [FAILED, STOPPED], ids=["failed", "stopped"])
def test_a_run_that_failed_or_was_stopped_is_never_said_to_have_had_its_result_deleted(tmp_path, ended):
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear([ended])])
    end = steps[-1]
    assert end["reviewNode"]["r1"] == {"status": "skipped", "line": ""}
    (card,) = end["says"]
    assert card["key"] == ("failed" if ended is FAILED else "stopped") and "deleted" not in card["foot"] + card["text"] + card["panel"]


def test_a_version_asked_for_by_its_id_is_shown_each_time_it_is_asked_for(tmp_path):
    # Open on an incomplete run's card opened another version the second time, once a tab had been picked in between.
    _, cut = ran_out(**SHORTER)
    tab = {"do": "press", "where": "page", "label": "Version 1"}
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, hear(cut), {"do": "go", "version": "v2"}, tab, {"do": "leave"},
                                       {"do": "go", "version": "v2"}, tab, {"do": "go", "version": "v2"}], drawn=True)
    asked, picked, away, again, picked_again, on_the_page = steps[4:]
    assert (asked["onPage"]["version"], asked["onPage"]["status"]) == ("v2", "Incomplete") and picked["onPage"]["version"] == "v1" and away["onPage"] is None
    assert again["onPage"]["version"] == "v2"  # asked for again from elsewhere
    assert picked_again["onPage"]["version"] == "v1" and on_the_page["onPage"]["version"] == "v2"  # and again without leaving the page
    # The stand-in for the app does what app.js does: the review page is told which version was asked for.
    assert "window.noir.review.ask(taskId, versionId)" in (WEB / "app.js").read_text(encoding="utf-8")


def test_a_version_sent_back_from_its_own_route_is_shown_when_it_is_asked_for_again(tmp_path):
    steps, _ = play(tmp_path, FIRST + [{"do": "go", "version": "v1"}] + SEND + [hear(finished("The fare is 88 dollars.", **SHORTER)), {"do": "approve"}, {"do": "leave"},
                                       {"do": "go", "version": "v1"}], drawn=True)
    assert steps[-4]["onPage"]["version"] == "v2" and steps[-3]["onPage"]["status"] == "Approved"
    assert (steps[-1]["onPage"]["version"], steps[-1]["onPage"]["status"]) == ("v1", "An earlier version")


def test_leaving_the_review_and_coming_back_during_the_rewrite_still_shows_the_version_sent_back(tmp_path):
    # Asked for with no version named, the page is left as the user had it: the version held, then the new one.
    _, cut = ran_out(**SHORTER)
    steps, _ = play(tmp_path, FIRST + [{"do": "go"}] + SEND + [hear(cut)] + AGAIN + [{"do": "leave"}, {"do": "go"}, hear(finished("The fare is 88 dollars.", **SHORTER))], drawn=True)
    assert steps[-3]["onPage"] is None and steps[-2]["onPage"]["version"] == "v1" and steps[-2]["onPage"]["status"] == "An earlier version"
    assert steps[-1]["onPage"]["version"] == "v3"


def test_no_other_version_is_drawn_even_once_while_the_one_sent_back_is_rewritten(tmp_path):
    # Drawn as the app draws it: a newer incomplete version must not show for a moment when Send back is pressed,
    # and the draw the rewrite's end causes is already the new version.
    _, cut = ran_out(**SHORTER)
    steps, _ = play(tmp_path, FIRST + [{"do": "go"}] + SEND + [hear(cut)] + AGAIN + [hear(finished("The fare is 88 dollars.", **SHORTER))], drawn=True)
    sent, over = steps[-2], steps[-1]
    assert len(sent["drew"]) >= 2 and set(sent["drew"]) == {"v1"}
    assert over["drew"][-1] == "v3" and over["onPage"]["version"] == "v3" and over["onPage"]["status"] == "To review"


def test_the_very_first_draw_after_a_rewrite_is_over_shows_the_version_that_now_waits(tmp_path):
    # The store tells the page more than once when a run ends, so a page that let go of the version it held one
    # draw late was put right by the next draw, and looked right to a test that read only the last one.
    _, cut = ran_out(**SHORTER)
    rewrite = finished("The fare is 88 dollars.", **SHORTER)
    for events, shows in ((rewrite, "v3"), (cut, "v1")):
        before = FIRST + [{"do": "go"}] + SEND + ([hear(cut)] + AGAIN if shows == "v3" else [])
        steps, _ = play(tmp_path, before + [hear(events[:-1]), hear(events[-1:])], drawn=True)
        going, over = steps[-2], steps[-1]
        assert set(going["drew"]) <= {"v1"} and over["drew"] and set(over["drew"]) == {shows}
        assert (over["onPage"]["version"], over["onPage"]["status"]) == (shows, "To review")
    # A draw that comes while nothing changed (the app drawing again) is the same page.
    steps, _ = play(tmp_path, FIRST + [{"do": "go"}] + SEND + [hear(rewrite), {"do": "go"}], drawn=True)
    assert set(steps[-2]["drew"][-1:]) == {"v2"} and set(steps[-1]["drew"]) == {"v2"}


@pytest.mark.parametrize("ended", [FAILED, STOPPED], ids=["failed", "stopped"])
def test_a_rewrite_that_ends_before_the_engine_answers_leaves_no_box_with_a_note_the_page_no_longer_holds(tmp_path, ended):
    # The box stayed open with the note in it, and its own Send back answered "Say what should be different."
    steps, _ = play(tmp_path, FIRST + [{"do": "go"}] + SEND[:2] + [dict(SEND[2], early=[ended]), {"do": "press", "where": "bar", "label": "Send back"}], drawn=True)
    over, opened = steps[-2]["onPage"], steps[-1]["onPage"]
    assert (over["version"], over["status"], over["box"], over["note"]) == ("v1", "To review", None, [])
    assert any("your note is in the box" in one for one in over["banners"])
    assert opened["box"] == "Shorter." and opened["note"] == ["Cancel", "Send back"]  # and it is, once Send back opens it


@pytest.mark.parametrize("rewrite", ["incomplete", "finished"])
def test_the_introduction_shows_no_other_version_under_you_approved_it(tmp_path, rewrite):
    # With the approved version deleted, the card showed the incomplete or the sent-back version above "You approved it."
    events = ran_out(**SHORTER)[1] if rewrite == "incomplete" else finished("The fare is 88 dollars.", **SHORTER)
    approved = "v1" if rewrite == "incomplete" else "v2"
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, hear(events), {"do": "approve"}, {"do": "deleteVersion", "version": approved}])
    kept, gone = steps[-2], steps[-1]
    made = "r1" if rewrite == "incomplete" else "r2"
    assert kept["intro"] == {"state": "done", "run": made, "result": approved} and "You approved it." in kept["introWords"]
    assert gone["status"] == "completed" and gone["intro"] == {"state": "done", "run": made, "result": None}
    assert "You approved it." in gone["introWords"] and "The fare is" not in gone["introWords"] and "not complete" not in gone["introWords"]


@pytest.mark.parametrize("ended", ["incomplete", "failed", "stopped"])
@pytest.mark.parametrize("approved", [False, True], ids=["in review", "approved"])
def test_the_introductions_step_shows_the_run_that_made_its_result_however_the_rewrite_ended(tmp_path, ended, approved):
    events = {"incomplete": ran_out(**SHORTER)[1], "failed": [FAILED], "stopped": [STOPPED]}[ended]
    steps, _ = play(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, hear(events)] + ([{"do": "approve"}] if approved else []))
    assert steps[-1]["intro"] == {"state": "done", "run": "r1", "result": "v1"}


def test_the_introductions_step_shows_no_run_once_the_record_of_the_one_that_made_its_result_is_gone(tmp_path):
    # The newest run left is a rewrite that failed: its time is not the result's.
    saved, task = saved_from(tmp_path, FIRST + [{"do": "sendBack", "note": "Shorter."}, hear([FAILED])])
    made = next(one for one in saved["artifacts"] if one["task"] == task["id"])["run"]
    saved["executions"] = [one for one in saved["executions"] if one["id"] != made]
    steps, _ = play(tmp_path, [{"do": "refuse"}], key="writer", older=saved)
    assert steps[0]["status"] == "review" and steps[0]["intro"] == {"state": "done", "run": None, "result": "v1"}


def test_the_introduction_does_not_offer_send_back_where_nobody_is_assigned(tmp_path):
    steps, _ = play(tmp_path, FIRST + [{"do": "removeAgent"}])
    assert "open it to approve it or send it back" in steps[1]["introWords"]
    assert steps[-1]["status"] == "review" and "or send it back" not in steps[-1]["introWords"]
    assert "Nobody is assigned to it now, so it can be approved but not sent back." in steps[-1]["introWords"]


def test_the_rules_are_checked_on_the_workspace_a_reopen_step_opened(tmp_path):
    # The harness went on reading the window that was closed. A fault planted in a copy of the store (opening ends the
    # runs that were going and leaves their tasks running) must be seen at the reopen step itself.
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    web = tmp_path / "web"
    shutil.copytree(WEB, web)
    text = (web / "store.js").read_text(encoding="utf-8")
    closes = 'for (const run of state.executions) if (!run.ended) end(run, "stopped", {}, CLOSED);'
    adrift = 'const adrift = one.status === "running" && !runOf(one.id);'
    assert text.count(closes) == 1 and text.count(adrift) == 1
    planted = text.replace(closes, 'for (const run of state.executions) if (!run.ended) { run.ended = Date.now(); run.state = "stopped"; run.error = CLOSED; }').replace(adrift, "const adrift = false;")
    (web / "store.js").write_text(planted, encoding="utf-8")
    question = tmp_path / "asked-planted.json"
    question.write_text(json.dumps({"key": "writer", "steps": [{"do": "run", "key": "writer"}, {"do": "reopen"}]}), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(question)], capture_output=True, text=True, encoding="utf-8", timeout=180, env=dict(os.environ, NOIR_WEB=str(web)))
    assert done.returncode == 0, done.stderr
    reopened = json.loads(done.stdout)["steps"][1]
    assert reopened["status"] == "running" and any("is running with no run" in one for one in reopened["wrong"])


def test_clearing_sample_data_gives_a_task_nobody_holds_back_as_created(tmp_path):
    # A task of the user's own in a sample Space, given to that Space's own sample agent, in review when the samples go.
    steps, _ = play(tmp_path, [{"do": "sampleOwn"}, {"do": "start"}, hear(finished()), {"do": "clearSample"}])
    assert steps[2]["status"] == "review"
    end = steps[-1]
    assert end["status"] == "created" and end["versions"] == [] and end["inReview"] is None
    assert [one["kind"] for one in end["attention"]] == ["unassigned"]
    # Its Space went too: it is not told to assign an agent, which nobody could do there.
    assert end["canStart"] == {"ok": False, "why": GONE_SPACE}


def test_a_task_whose_space_went_with_the_sample_data_is_not_offered_a_start_that_cannot_be_made(tmp_path):
    # Start was offered, and pressing it threw: the agent's place in a Space that is gone was read.
    steps, played = play(tmp_path, [{"do": "sampleSpace"}, {"do": "start"}, hear(finished()), {"do": "clearSample"}, {"do": "start"}])
    assert steps[3]["status"] == "assigned" and steps[3]["canStart"] == {"ok": False, "why": GONE_SPACE}
    assert steps[4]["answer"] == {"ok": False, "why": GONE_SPACE} and len(played["briefs"]) == 1


@pytest.mark.parametrize("assigned", [True, False])
def test_a_hand_made_file_with_an_incomplete_task_and_a_version_in_review_opens_in_review(tmp_path, assigned):
    # No window saved this, but opened it broke a rule, and with nobody assigned a second opening changed it again.
    saved, task = saved_from(tmp_path, FIRST)
    next(one for one in saved["tasks"] if one["id"] == task["id"])["status"] = "incomplete"
    if not assigned:
        saved["assignments"] = [one for one in saved["assignments"] if one["task"] != task["id"]]
    steps, played = play(tmp_path, [{"do": "approve"}], key="writer", older=saved)
    assert opened_task(played, task)["status"] == "review"
    assert steps[0]["answer"] == {"ok": True} and steps[0]["status"] == "completed"


def test_a_note_of_only_spaces_is_no_note_and_enter_in_an_empty_box_starts_nothing(tmp_path):
    _, heard = ran_out()
    steps, played = play(tmp_path, [{"do": "run", "key": "writer"}, hear(heard)] + BOX + [{"do": "enter"}, {"do": "write", "note": "   "},
                                    {"do": "press", "where": "note", "label": "Try again"}, {"do": "enter"}], page=True)
    for at in (3, 5, 6):
        assert steps[at]["toasts"] == ["Say what should be different."] and steps[at]["status"] == "incomplete"
    assert steps[3]["answer"] == {"box": True} and len(played["briefs"]) == 1


def test_cancel_shuts_the_try_again_box_and_a_note_left_in_it_does_not_go_with_the_plain_try_again(tmp_path):
    _, heard = ran_out()
    steps, played = play(tmp_path, [{"do": "run", "key": "writer"}, hear(heard)] + BOX + [{"do": "write", "note": "Only the total."},
                                    {"do": "press", "where": "note", "label": "Cancel"}, {"do": "press", "where": "bar", "label": "Try again"}], page=True)
    shut = steps[4]["onPage"]
    assert shut["box"] is None and shut["note"] == [] and labels(shut)[-2:] == ["Try again", "Try again with a note"]
    assert steps[5]["status"] == "running" and played["briefs"][1]["note"] == ""


def test_the_windows_own_sentence_after_cancel_is_not_put_in_the_engines_mouth(tmp_path):
    # The panel of such a run titled "It ended after the task was cancelled." as what the engine said.
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, {"do": "cancel"}, hear([STOPPED])])
    (card,) = steps[-1]["says"]
    assert AFTER_CANCEL in card["panel"] and "What the engine said" not in card["panel"]
    # A step the engine did tell is still its own.
    begun = [one for one in finished() if one["type"] in ("Started", "Step")]
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear(begun), {"do": "stop"}, hear([STOPPED])])
    assert "What the engine said" in steps[-1]["says"][0]["panel"]


def test_a_run_the_user_stopped_keeps_where_it_stopped_when_its_task_is_cancelled_afterwards(tmp_path):
    # "Cancelled" at a card's foot is for a run that ended after its task was cancelled, not for one that ended before.
    begun = [one for one in finished() if one["type"] in ("Started", "Step")]
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear(begun), {"do": "stop"}, hear([STOPPED]), {"do": "cancel"}])
    stopped, cancelled = steps[-2]["says"][0]["foot"], steps[-1]["says"][0]["foot"]
    assert steps[-1]["status"] == "cancelled" and stopped.startswith("Stopped at “") and cancelled == stopped


APPROVAL = {"type": "Approval", "text": "Search the web for this?", "detail": "It will search the web.", "yes": "Search", "no": "Cancel", "way": "web",
            "stages": [{"key": "search", "label": "Search the web"}, {"key": "write", "label": "Write the answer"}]}


def test_a_run_the_user_refused_says_it_stopped_at_the_question_and_never_cancelled(tmp_path):
    steps, _ = play(tmp_path, [{"do": "run", "key": "scout"}, hear([APPROVAL]), {"do": "answer", "yes": False}, hear([STOPPED])], key="scout")
    (card,) = steps[-1]["says"]
    assert card["foot"] == "Stopped at the question" and "Nothing was done." in card["text"]


def test_send_back_with_nothing_in_review_says_so_whether_or_not_anybody_is_assigned(tmp_path):
    # "It can still be approved" would be untrue of a task with nothing to approve.
    steps, _ = play(tmp_path, FIRST + [{"do": "deleteVersion", "version": "v1"}, {"do": "removeAgent"}, {"do": "sendBack", "note": "Shorter."}])
    assert steps[-1]["status"] == "created" and steps[-1]["answer"] == {"ok": False, "why": NOTHING}


def test_the_send_back_box_goes_when_nobody_is_left_to_write_it_again(tmp_path):
    steps, _ = play(tmp_path, FIRST + SEND[:2] + [{"do": "removeAgent"}, {"do": "press", "where": "note", "label": "Send back"}], page=True)
    gone = steps[-2]["onPage"]
    assert steps[-3]["onPage"]["box"] == "Shorter." and gone["box"] is None and gone["note"] == []
    assert steps[-1]["answer"] == {"pressed": False} and steps[-1]["toasts"] == [] and steps[-1]["status"] == "review"


# ------------------------------------------------------------ what the third look found (19 December 2026)

REWRITTEN = FIRST + [{"do": "sendBack", "note": "Shorter."}, hear(finished("The fare is 88 dollars.", **SHORTER))]
ON_PAGE = lambda step: (step["onPage"]["version"], step["onPage"]["status"])  # noqa: E731


@pytest.mark.parametrize("leaves", [True, False], ids=["from elsewhere", "on the page"])
def test_review_with_no_version_named_opens_on_the_version_that_waits_and_not_a_tab_picked_earlier(tmp_path, leaves):
    # "Review" under "Ready for your review" opened the earlier version whose tab had been picked on another visit.
    steps, _ = play(tmp_path, REWRITTEN + [{"do": "go"}, {"do": "press", "where": "page", "label": "Version 1"}] + ([{"do": "leave"}] if leaves else []) + [{"do": "go"}], drawn=True)
    picked = steps[-3] if leaves else steps[-2]
    assert ON_PAGE(picked) == ("v1", "An earlier version")
    assert ON_PAGE(steps[-1]) == ("v2", "To review") and set(steps[-1]["drew"]) == {"v2"}


def test_asking_again_for_the_version_being_rewritten_keeps_it_held_so_the_page_moves_on_when_it_is_over(tmp_path):
    # Asked for by its id a second time while it was rewritten, the page let go of it and stayed on it for good.
    steps, _ = play(tmp_path, FIRST + [{"do": "go", "version": "v1"}] + SEND + [{"do": "go", "version": "v1"}, hear(finished("The fare is 88 dollars.", **SHORTER))], drawn=True)
    assert set(steps[-2]["drew"]) == {"v1"}
    assert steps[-1]["drew"][-1] == "v2" and ON_PAGE(steps[-1]) == ("v2", "To review")


@pytest.mark.parametrize("named", [True, False], ids=["by its route", "as the page's own choice"])
def test_asking_again_for_the_version_on_the_page_leaves_its_open_box_alone(tmp_path, named):
    # Open on its card, or its output's block, shut the box the user was writing in.
    there = [{"do": "go", "version": "v1"}] if named else [{"do": "go"}]
    steps, _ = play(tmp_path, FIRST + there + SEND[:2] + [{"do": "go", "version": "v1"}], drawn=True)
    assert (steps[-1]["onPage"]["version"], steps[-1]["onPage"]["box"], steps[-1]["onPage"]["note"]) == ("v1", "Shorter.", ["Cancel", "Send back"])
    _, cut = ran_out()
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear(cut)] + there + BOX + [{"do": "write", "note": "Only the fare."}, {"do": "go", "version": "v1"}], drawn=True)
    assert (steps[-1]["onPage"]["version"], steps[-1]["onPage"]["box"], steps[-1]["onPage"]["note"]) == ("v1", "Only the fare.", ["Cancel", "Try again"])


def test_another_version_asked_for_by_its_id_opens_on_its_result_and_shuts_the_box_of_the_one_left(tmp_path):
    again = [{"do": "sendBack", "note": "Shorter still."}, hear(finished("88 dollars.", note="Shorter still.", before="x"))]
    steps, _ = play(tmp_path, REWRITTEN + again + [{"do": "go", "version": "v3"}, {"do": "press", "where": "page", "label": "Before and after"},
                                                   {"do": "press", "where": "bar", "label": "Send back"}, {"do": "write", "note": "One word."}, {"do": "go", "version": "v2"}, {"do": "go"}], drawn=True)
    compared, other, back = steps[-3], steps[-2], steps[-1]
    assert "Before and after" in compared["onPage"]["pressed"] and compared["onPage"]["box"] == "One word."
    assert other["onPage"]["version"] == "v2" and "Result" in other["onPage"]["pressed"] and "Before and after" not in other["onPage"]["pressed"]
    assert (back["onPage"]["version"], back["onPage"]["box"]) == ("v3", None)


def test_a_fresh_try_that_ends_before_the_engine_answers_leaves_no_box_with_a_note_the_page_no_longer_holds(tmp_path):
    # The same race as a send-back's. The engine's own events for an answer cut before its first word: it tells no
    # words, and words are what bring a later draw, so the draw at the run's end is the last one the store asks for.
    _, cut = ran_out()
    _, again = given(Full((1164, 2932), pieces=()), end=INCOMPLETE, resources=[TRIP], note="Only the fare.")
    assert [one["type"] for one in again if one["type"] in ("Text", "Incomplete")] == ["Incomplete"]
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear(cut), {"do": "go"}] + BOX + [{"do": "write", "note": "Only the fare."}, {"do": "press", "where": "note", "label": "Try again", "early": again}], drawn=True)
    over = steps[-1]
    assert over["status"] == "incomplete" and [one["state"] for one in over["versions"]] == ["incomplete", "incomplete"]
    assert (over["onPage"]["box"], over["onPage"]["note"]) == (None, [])


def test_the_real_app_tells_the_review_page_and_draws_again_when_the_route_is_the_same():
    # The harness plays a stand-in for the app. These are the two lines of the real one that it stands in for; the
    # real window's play (evals/reliability/r1-window/after-review/real_window_round2.py) is what presses them.
    review = (WEB / "app.js").read_text(encoding="utf-8").split("const review = ")[1].split("};")[0]
    assert "window.noir.review.ask(taskId, versionId);" in review and "if (route === to) render(); else go(to);" in review


def test_the_introduction_offers_no_review_of_a_result_that_is_gone(tmp_path):
    # "Open the review" led to "This task has no result to review yet." once the approved version was deleted.
    steps, _ = play(tmp_path, FIRST + [{"do": "approve"}, {"do": "deleteVersion", "version": "v1"}])
    assert "Open the review" in steps[1]["introWords"] and "Open the review" in steps[2]["introWords"]
    assert "You approved it." in steps[-1]["introWords"] and "Open the review" not in steps[-1]["introWords"]


def test_the_panel_of_a_run_whose_unfinished_answer_was_deleted_does_not_say_it_ended_without_one(tmp_path):
    _, cut = ran_out()
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear(cut), {"do": "deleteVersion", "version": "v1"}])
    (card,) = steps[-1]["says"]
    assert card["foot"] == "Incomplete: ran out of room"
    assert "ended without a result" not in card["panel"] and "What it wrote before it ran out of room was deleted afterwards" in card["panel"]


# ------------------------------------------------------------ what a fourth reader found (19 December 2026, after checkpoint 3)

WALKED_AWAY = FIRST + [{"do": "go"}] + SEND + [{"do": "leave"}, hear(finished("The fare is 88 dollars.", **SHORTER))]


@pytest.mark.parametrize("approved", [False, True], ids=["waiting", "approved"])
def test_a_version_asked_for_by_its_id_is_shown_after_a_rewrite_the_user_walked_away_from(tmp_path, approved):
    # The page had not been drawn since the rewrite ended, so it still held the version sent back: asked for by its
    # id, it let go of it and showed the new one. The third look's change added this.
    steps, _ = play(tmp_path, WALKED_AWAY + ([{"do": "approve"}] if approved else []) + [{"do": "go", "version": "v1"}, {"do": "go", "version": "v1"}], drawn=True)
    assert ON_PAGE(steps[-2]) == ("v1", "An earlier version") and set(steps[-2]["drew"]) == {"v1"}
    assert ON_PAGE(steps[-1]) == ("v1", "An earlier version")
    # With none named it is the new one, as before.
    steps, _ = play(tmp_path, WALKED_AWAY + [{"do": "go"}], drawn=True)
    assert ON_PAGE(steps[-1]) == ("v2", "To review") and set(steps[-1]["drew"]) == {"v2"}


def test_the_new_version_opens_on_its_result_whatever_tab_the_one_sent_back_was_left_on(tmp_path):
    steps, _ = play(tmp_path, FIRST + [{"do": "go"}] + SEND + [{"do": "press", "where": "page", "label": "Before and after"}, {"do": "leave"},
                                       hear(finished("The fare is 88 dollars.", **SHORTER)), {"do": "go"}], drawn=True)
    assert ON_PAGE(steps[-4]) == ("v1", "An earlier version") and "Before and after" in steps[-4]["onPage"]["pressed"]
    assert ON_PAGE(steps[-1]) == ("v2", "To review") and "Result" in steps[-1]["onPage"]["pressed"] and "Before and after" not in steps[-1]["onPage"]["pressed"]


def test_a_box_opened_on_a_version_that_is_gone_is_not_open_on_the_next(tmp_path):
    # It stayed open, holding the note written for the deleted version, on the version a fresh run made.
    steps, _ = play(tmp_path, FIRST + [{"do": "go"}] + SEND[:2] + [{"do": "leave"}, {"do": "deleteVersion", "version": "v1"}, {"do": "start"},
                                       hear(finished("The fare is 88 dollars.")), {"do": "go"}], drawn=True)
    assert steps[4]["onPage"]["box"] == "Shorter." and steps[-1]["onPage"]["status"] == "To review" and steps[-1]["onPage"]["version"] != "v1"
    assert (steps[-1]["onPage"]["box"], steps[-1]["onPage"]["note"]) == (None, [])


@pytest.mark.parametrize("left", ["an earlier version", "an incomplete version"])
def test_the_introduction_offers_no_review_under_you_approved_it_once_the_approved_version_is_gone(tmp_path, left):
    # With another version left, "Open the review" opened that one: an earlier version, or one that ran out of room.
    _, cut = ran_out(**SHORTER)
    before = (REWRITTEN + [{"do": "approve"}, {"do": "deleteVersion", "version": "v2"}] if left == "an earlier version"
              else FIRST + [{"do": "sendBack", "note": "Shorter."}, hear(cut), {"do": "approve"}, {"do": "deleteVersion", "version": "v1"}])
    steps, _ = play(tmp_path, before)
    assert "Open the review" in steps[-2]["introWords"]
    assert "You approved it." in steps[-1]["introWords"] and "Open the review" not in steps[-1]["introWords"] and len(steps[-1]["versions"]) == 1


def test_asking_again_for_the_version_on_the_page_leaves_its_tab_alone(tmp_path):
    compare = {"do": "press", "where": "page", "label": "Before and after"}
    for named in ("v2", None):
        steps, _ = play(tmp_path, REWRITTEN + [{"do": "go"}, compare, {"do": "go", **({"version": named} if named else {})}], drawn=True)
        assert ON_PAGE(steps[-1]) == ("v2", "To review") and "Before and after" in steps[-1]["onPage"]["pressed"] and "Result" not in steps[-1]["onPage"]["pressed"]


def test_another_version_asked_for_shuts_the_try_again_box_of_the_one_left(tmp_path):
    _, cut = ran_out()
    steps, _ = play(tmp_path, [{"do": "run", "key": "writer"}, hear(cut), {"do": "start"}, hear(cut), {"do": "go", "version": "v2"}] + BOX
                    + [{"do": "write", "note": "Only the fare."}, {"do": "go", "version": "v1"}, {"do": "go", "version": "v2"}], drawn=True)
    assert (steps[-3]["onPage"]["version"], steps[-3]["onPage"]["box"]) == ("v2", "Only the fare.")
    assert (steps[-2]["onPage"]["version"], steps[-2]["onPage"]["box"], steps[-2]["onPage"]["note"]) == ("v1", None, [])
    assert (steps[-1]["onPage"]["version"], steps[-1]["onPage"]["box"]) == ("v2", None)


def test_another_version_asked_for_puts_back_what_a_comparison_was_set_against(tmp_path):
    # The comparison's own choice of "Version 2" is the second button of that name on the page, after the version's tab.
    again = [{"do": "sendBack", "note": "Shorter still."}, hear(finished("88 dollars.", note="Shorter still.", before="x"))]
    compare = {"do": "press", "where": "page", "label": "Before and after"}
    steps, _ = play(tmp_path, REWRITTEN + again + [{"do": "go", "version": "v3"}, compare, {"do": "press", "where": "page", "label": "Version 2", "nth": 1},
                                                   {"do": "go", "version": "v3"}, {"do": "go", "version": "v2"}, {"do": "go", "version": "v3"}, compare], drawn=True)
    first, chosen, same, back = steps[-6], steps[-5], steps[-4], steps[-1]
    assert "The original" in first["onPage"]["pressed"] and ON_PAGE(chosen) == ("v3", "To review")
    assert "Version 2" in chosen["onPage"]["pressed"] and "The original" not in chosen["onPage"]["pressed"]
    assert "Version 2" in same["onPage"]["pressed"]  # asked for again while it is on the page: left as it is
    assert ON_PAGE(back) == ("v3", "To review") and "The original" in back["onPage"]["pressed"] and "Version 2" not in back["onPage"]["pressed"]
