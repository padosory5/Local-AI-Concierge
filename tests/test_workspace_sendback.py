"""What the window sends back (R1, milestone 2), played end to end: the engine's real events for a
result are heard by the page's own store.js (played with Node by workspace_sendback.js), the result is
sent back with a note, and the brief the store hands the engine is the version's `answer`, never the
text it showed. The version sent back is recorded on the run (`sentBack`) and on the version it makes
(`from`), every version is kept, and all of it is there when the workspace is opened again. A version
with nothing of the model's goes back as the task and the note, with why. Where Node isn't installed
these tests are skipped."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from concierge.execution import NOT_SENT
from tests.test_execution import Model
from tests.test_coverage import given
from tests.test_r1_ends import papers
from tests.test_sendback import NOTE, WAYS, earlier_in, not_sent_steps, said, text_way, wanted_in

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_sendback.js")
STARTER = {"text": "writer", "documents": "analyst", "web": "scout"}  # the starter agent that works each way


def node(tmp_path, asked):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    question = tmp_path / "asked-sendback.json"
    question.write_text(json.dumps(asked), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(question)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def kept_whole(played):
    # Saved and opened again, every run and version is as it was: the version sent back, where each came from, the model's words.
    assert played["reopened"] == {key: played[key] for key in ("status", "runs", "versions")}


def same_task(fresh, back):
    # A send-back goes with the task as it was first given, the same agent, and the same material, each as allowed as before.
    assert (back["task"], back["agent"], back["resources"]) == (fresh["task"], fresh["agent"], fresh["resources"])


@pytest.mark.parametrize("way", list(STARTER))
def test_the_window_sends_back_the_models_own_answer_and_records_which_version(tmp_path, way):
    first, heard_first, _ = WAYS[way](tmp_path)
    answer = first["answer"]
    # The engine given what the window is to send: the version's answer and the note.
    second, heard_second, asked = WAYS[way](tmp_path, note=NOTE, before=answer)
    played = node(tmp_path, {"key": STARTER[way], "first": heard_first, "note": NOTE, "second": heard_second})
    assert played["sent"] == {"ok": True}
    fresh, back = played["briefs"]
    assert fresh["before"] == "" and "before_why" not in fresh  # a first run sends back nothing
    # What the window sent is what the engine was played with: the model's own words, and the note as written.
    assert (back["note"], back["before"]) == (NOTE, answer) and "before_why" not in back
    assert back["before"] != first["text"]  # the text the version showed, code's lines and all, is not sent
    same_task(fresh, back)
    assert earlier_in(asked) == answer.strip() and wanted_in(asked) == NOTE
    (run1, run2), (v1, v2) = played["runs"], played["versions"]
    # Which version was sent back, on the run and on the version it made; every version kept as it was.
    assert run1.get("sentBack") is None and run2["sentBack"] == v1["id"] and run2["note"] == NOTE
    assert (v1["state"], v1["text"], v1["answer"], v1["sources"], v1.get("from")) == ("earlier", first["text"], answer, first["sources"], None)
    assert (v2["state"], v2["text"], v2["answer"], v2["sources"], v2["from"], v2["note"]) == ("review", second["text"], second["answer"], second["sources"], v1["id"], NOTE)
    kept_whole(played)


def lease(tmp_path, model, title="When does the lease end?", **sent):
    return given(model, capabilities=["documents"], resources=[papers(tmp_path)], title=title, description="", **sent)


def code_wrote(tmp_path, **sent):
    return lease(tmp_path, Model(), title="Quantum chromodynamics", **sent)  # no passage found: code's sentence, no model


def excerpt_numbers_only(tmp_path, **sent):
    return lease(tmp_path, Model(form={"answer": "[1]", "used": [1]}), **sent)  # the model's, emptied by clean_answer


def made_before_r1(tmp_path, **sent):
    done, heard, _ = text_way(tmp_path, **sent)
    if not sent:  # the first version, as a Finished told before R1 made it: no `answer`, no `code_wrote`
        heard = [{key: one for key, one in event.items() if key not in ("answer", "code_wrote")} for event in heard]
    return done, heard


@pytest.mark.parametrize("reason, play", [("code", code_wrote), ("no_words", excerpt_numbers_only), ("older", made_before_r1)])
def test_a_version_with_nothing_of_the_models_goes_back_as_the_task_and_the_note_with_why(tmp_path, reason, play):
    first, heard_first = play(tmp_path)
    second, heard_second = play(tmp_path, note=NOTE, before="", before_why=reason)
    played = node(tmp_path, {"key": "analyst" if play is not made_before_r1 else "writer", "first": heard_first, "note": NOTE, "second": heard_second})
    fresh, back = played["briefs"]
    assert (back["note"], back["before"], back["before_why"]) == (NOTE, "", reason)
    same_task(fresh, back)
    # The engine, given that, says why as the run's first step; whatever a model is then asked holds the task, its material
    # and the note, and no earlier version (tests/test_sendback.py holds it to the first run's messages, the note added).
    assert [event["text"] for event in not_sent_steps(heard_second)] == [NOT_SENT[reason]]
    (_, run2), (v1, v2) = played["runs"], played["versions"]
    assert run2["sentBack"] == v1["id"] and v2["from"] == v1["id"] and v1["state"] == "earlier"
    if reason == "older":
        assert "answer" not in v1 and v1["text"] == first["text"]
    else:
        assert v1["answer"] == "" and bool(v1.get("code_wrote")) is (reason == "code")
    kept_whole(played)


def test_a_send_back_that_is_stopped_puts_the_version_back_with_everything_it_holds(tmp_path):
    first, heard_first, _ = text_way(tmp_path)
    played = node(tmp_path, {"key": "writer", "first": heard_first, "note": NOTE, "second": [{"type": "Stopped"}]})
    (_, run2), (v1,) = played["runs"], played["versions"]
    assert run2["state"] == "stopped" and run2["sentBack"] == v1["id"]
    assert (v1["state"], v1["answer"], v1["text"]) == ("review", first["answer"], first["text"])
    kept_whole(played)


def test_none_of_codes_lines_reach_the_model_through_the_window_in_any_way(tmp_path):
    # The design's own acceptance (section 8): for each way, what stands under YOUR EARLIER RESULT holds no line of code's.
    for way in STARTER:
        first, heard_first, _ = WAYS[way](tmp_path)
        played = node(tmp_path, {"key": STARTER[way], "first": heard_first, "note": NOTE, "second": []})
        back = played["briefs"][1]
        _, _, asked = WAYS[way](tmp_path, note=back["note"], before=back["before"])
        code = [line.strip() for line in first["text"].splitlines() if line.strip() and line.strip() not in first["answer"]]
        assert code and not [line for line in code if line in (earlier_in(asked) or "")], way
        assert "YOUR EARLIER RESULT" in said(asked)


def answered(tmp_path, words, **sent):
    """A Writer run whose answer is `words`: what it finished with, and the engine's own events for it."""
    done, heard, _ = text_way(tmp_path, model=Model(pieces=(words,)), **sent)
    return done, heard


ALL = "The fare is 88 dollars and the hotel is 140 dollars a night."
FAILED = {"type": "Failed", "text": "The built-in model stopped answering. Try again in a moment.", "stage": "write", "cause": "unreachable"}


def test_a_version_made_by_a_send_back_goes_back_with_its_own_answer_and_the_chain_is_kept(tmp_path):
    first, heard_first = answered(tmp_path, ALL)
    second, heard_second = answered(tmp_path, "The fare is 88 dollars.", note="Shorter.", before=first["answer"])
    third, heard_third = answered(tmp_path, "88 dollars.", note="Shorter still.", before=second["answer"])
    played = node(tmp_path, {"key": "writer", "first": heard_first,
                             "then": [{"note": "Shorter.", "events": heard_second}, {"note": "Shorter still.", "events": heard_third}]})
    fresh, once, twice = played["briefs"]
    # The second send-back takes the version the first one made, and sends that version's own words.
    assert (once["before"], twice["before"]) == (first["answer"], second["answer"])
    same_task(fresh, once)
    same_task(fresh, twice)
    (run1, run2, run3), (v1, v2, v3) = played["runs"], played["versions"]
    assert (run1.get("sentBack"), run2["sentBack"], run3["sentBack"]) == (None, v1["id"], v2["id"])
    assert (v1.get("from"), v2["from"], v3["from"]) == (None, v1["id"], v2["id"])
    # Every version kept, each with what it showed, the model's words and its sources, as the engine told them.
    assert [one["state"] for one in (v1, v2, v3)] == ["earlier", "earlier", "review"]
    assert [(one["text"], one["answer"], one["sources"]) for one in (v1, v2, v3)] == [(done["text"], done["answer"], done["sources"]) for done in (first, second, third)]
    kept_whole(played)


def test_a_send_back_that_is_stopped_and_sent_back_again_takes_the_same_version_both_times(tmp_path):
    first, heard_first = answered(tmp_path, ALL)
    second, heard_second = answered(tmp_path, "The fare is 88 dollars.", note="Shorter.", before=first["answer"])
    played = node(tmp_path, {"key": "writer", "first": heard_first,
                             "then": [{"note": NOTE, "events": [{"type": "Stopped"}]}, {"note": "Shorter.", "events": heard_second}]})
    _, stopped, again = played["briefs"]
    assert stopped["before"] == again["before"] == first["answer"]
    (_, run2, run3), (v1, v2) = played["runs"], played["versions"]
    assert (run2["state"], run2["sentBack"], run3["sentBack"]) == ("stopped", v1["id"], v1["id"])
    assert (v1["state"], v2["state"], v2["from"], v2["answer"]) == ("earlier", "review", v1["id"], second["answer"])
    kept_whole(played)


def test_a_send_back_the_engine_refuses_leaves_no_run_and_the_version_as_it_was(tmp_path):
    first, heard_first = answered(tmp_path, ALL)
    played = node(tmp_path, {"key": "writer", "first": heard_first, "then": [{"note": NOTE, "refuse": True}]})
    assert played["answers"] == [{"ok": False, "why": "The engine would not take it."}]
    assert played["briefs"][1]["before"] == first["answer"]  # handed over, and not taken
    (run1,), (v1,) = played["runs"], played["versions"]
    assert run1.get("sentBack") is None and played["status"] == "review"
    assert (v1["state"], v1["text"], v1["answer"], v1.get("from")) == ("review", first["text"], first["answer"], None)
    kept_whole(played)


@pytest.mark.parametrize("ended", [FAILED, {"type": "Stopped"}], ids=["failed", "stopped"])
def test_a_send_back_that_does_not_finish_puts_its_version_back_and_a_fresh_start_is_refused(tmp_path, ended):
    # R1's rule 2 (milestone 3): a send-back that failed or was stopped puts the version it took back in review, so a
    # fresh start (Try again, Start: no note) is refused, handing the engine nothing; Send back on it again is the way on.
    first, heard_first = answered(tmp_path, ALL)
    second, heard_second = answered(tmp_path, "The fare is 88 dollars.", note="Shorter.", before=first["answer"])
    played = node(tmp_path, {"key": "writer", "first": heard_first,
                             "then": [{"note": NOTE, "events": [ended]}, {"note": "", "events": []}, {"note": "Shorter.", "events": heard_second}]})
    assert played["answers"][1] == {"ok": False, "why": "Its result waits for your review. Approve it, or send it back with a note."}
    fresh, sent, again = played["briefs"]  # the refused start was never handed over
    assert (sent["note"], sent["before"]) == (NOTE, first["answer"]) and (again["note"], again["before"]) == ("Shorter.", first["answer"])
    same_task(fresh, again)
    (_, run2, run3), (v1, v2) = played["runs"], played["versions"]
    assert run2["state"] == ended["type"].lower() and run2["sentBack"] == run3["sentBack"] == v1["id"]
    assert (v1["state"], v2["state"], v2["from"], v2["answer"]) == ("earlier", "review", v1["id"], second["answer"])
    kept_whole(played)
