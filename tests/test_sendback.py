"""R1's second milestone (6 December 2026): a result sent back.

The model is given its own earlier answer (a version's `answer`), the task as it was first given
with its material read again, and the person's note as they wrote it. It is never given the text the
version showed, whose first lines were code's and whose web points each named a site. Where the
version holds nothing of the model's, only the task and the note go, and the run's first step says
why (evals/reliability/r1-design.md, section 4). Played through the real Runtime with the stand-in
model and web of tests/test_execution.py; what the window sends is played in
tests/test_workspace_sendback.py."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from concierge import research
from concierge.execution import FINISHED, NOT_SENT, NOTE_CHARS, SOURCES_HEAD, STARTED, STEP
from tests.test_coverage import WARDS, first_sentence, from_notes, given, searched, wards
from tests.test_execution import Model, Web, brief, ended, row, started
from tests.test_r1_ends import TRIP, papers
from tests.test_task_material import note

CANTEEN = note("Canteen menu", "Monday soup, Tuesday pasta, Wednesday curry, Thursday fish.")
# A note as a person may write one: lines, quotation marks, braces, another script, signs a template might take for its own.
NOTE = 'Say "88 dollars" first.\nKeep it under {20} words, and keep 이 문장 too.\n$5 & <b>no</b> tags: {answer}'
EARLIER = re.compile(r"YOUR EARLIER RESULT:\n(.*?)\n\nWHAT THE PERSON WANTS CHANGED: ", re.S)
WANTED = "WHAT THE PERSON WANTS CHANGED: "
# What a send-back adds at the end of the first run's last message, with an earlier answer and without.
EARLIER_AND_NOTE = "\n\nYOUR EARLIER RESULT:\n{answer}\n\nWHAT THE PERSON WANTS CHANGED: {note}"
NOTE_ONLY = "\n\nWHAT THE PERSON WANTS CHANGED: {note}"


def text_way(tmp_path, model=None, resources=None, **sent):
    model = model or Model(pieces=("The fare is 88 dollars and the hotel is 140 dollars a night.",))
    done, heard = given(model, resources=resources or [TRIP, CANTEEN], **sent)
    return done, heard, model.asked[-1]


def documents_way(tmp_path, model=None, **sent):
    folder = papers(tmp_path)
    (Path(folder["where"]) / "scan.png").write_bytes(b"\x89PNG\r\n\x1a\n")  # a file it can't read: a line of code's before the answer
    model = model or Model(form={"answer": "The lease ends on 31 August 2027 [1].", "used": [1]})
    done, heard = given(model, capabilities=["documents"], resources=[folder], title="When does the lease end?", description="", **sent)
    return done, heard, (model.forms[-1][0] if model.forms else [])


def web_way(tmp_path, model=None, **sent):
    rows, pages = wards(3)
    model = model or Model(pieces=first_sentence, form=from_notes())
    done, heard = searched(WARDS, Web(rows=rows + [row(9)], pages=pages), model, **sent)
    return done, heard, next(messages for messages, schema in reversed(model.forms) if "points" in schema.get("properties", {}))


def feed_way(tmp_path, model=None, **sent):
    def look_up(question, kind):
        return research.Findings(kind, text="Lisbon: 18 degrees, clear.", sources=[research.Source("https://open-meteo.com", "Open-Meteo")], when="2026-12-03T10:00")

    model = model or Model(pieces=("18 degrees and clear in Lisbon.",))
    runtime, heard = started(model, look_up=look_up, web=Web(), web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title="What is the weather in Lisbon today?", description="", **sent))
    assert ended(heard)
    return heard[-1], heard, model.asked[-1]


WAYS = {"text": text_way, "documents": documents_way, "web": web_way, "weather": feed_way}


def said(messages) -> str:
    return "\n".join(message["content"] for message in messages)


def earlier_in(messages) -> str | None:
    found = EARLIER.search(said(messages))
    return found.group(1) if found else None


def wanted_in(messages) -> str:
    """What the person wants changed, as the model reads it: from its heading to the end of that message."""
    message = next(message["content"] for message in messages if WANTED in message["content"])
    return message.split(WANTED, 1)[1]


def task_in(messages) -> str:
    return re.search(r"TASK: .*?(?=\n\n|$)", said(messages), re.S).group(0)


def not_sent_steps(heard) -> list[dict]:
    return [event for event in heard if event["type"] == STEP and event["text"] in NOT_SENT.values()]


def with_after(first, after: str) -> list[dict]:
    """The first run's messages with what a send-back adds at the end of the last of them. In every way
    that is all a send-back changes: the task, the material read again and how it answers are as they
    were, so dropping any of them on a send-back alone shows."""
    *rest, last = first
    return [*rest, {**last, "content": last["content"] + after}]


# ------------------------------------------------------------ the model's own answer, and nothing of code's

@pytest.mark.parametrize("name", list(WAYS))
def test_a_result_sent_back_gives_the_model_its_own_answer_and_none_of_codes_lines(tmp_path, name):
    way = WAYS[name]
    first, _, asked_first = way(tmp_path)
    assert first["type"] == FINISHED and first["answer"].strip()
    told, answer = first["text"], first["answer"]
    # Code's lines in what the version showed: every line of it that is not the model's. All but the weather's show some.
    code = [line.strip() for line in told.splitlines() if line.strip() and line.strip() not in answer]
    assert bool(code) is (name != "weather"), code
    # What the window sends now (store.js `sentWith`): the version's `answer`.
    again, heard, asked = way(tmp_path, note=NOTE, before=answer)
    assert again["type"] == FINISHED
    section = earlier_in(asked)
    assert section == answer.strip()[:NOTE_CHARS]
    assert not [line for line in code if line in section]
    assert SOURCES_HEAD not in section and not re.search(r"\(example\d\.org\)", section)
    # The task as it was first given, and the note as it was written, in every way.
    assert task_in(asked) == task_in(asked_first)
    assert wanted_in(asked) == NOTE
    assert not_sent_steps(heard) == []
    # And nothing else changed: the first run's messages, the task and the material read again included, with these two added at the end.
    assert asked == with_after(asked_first, EARLIER_AND_NOTE.format(answer=answer.strip()[:NOTE_CHARS], note=NOTE))


@pytest.mark.parametrize("name", ["text", "documents", "web"])
def test_what_the_window_sent_before_r1_would_have_given_the_model_codes_lines_as_its_own(tmp_path, name):
    # So the test above means something: the told text, sent as it was, puts code's lines under YOUR EARLIER RESULT.
    way = WAYS[name]
    first, _, _ = way(tmp_path)
    _, _, asked = way(tmp_path, note=NOTE, before=first["text"])
    section = earlier_in(asked)
    assert section != first["answer"].strip() and section.startswith(first["text"].split("\n")[0])


def test_the_earlier_answer_is_cut_where_it_always_was(tmp_path):
    long = " ".join(f"word{number}" for number in range(1500))
    _, _, asked = text_way(tmp_path, note="Shorter.", before=long)
    assert earlier_in(asked) == long[:NOTE_CHARS]


def test_the_note_is_given_as_written_with_only_the_blank_space_around_it_trimmed(tmp_path):
    for name, way in WAYS.items():
        _, _, asked = way(tmp_path, note="  \n" + NOTE + "\n  ", before="An earlier answer.")
        assert wanted_in(asked) == NOTE, name


def test_a_result_sent_back_reads_its_material_again_as_it_is_now(tmp_path):
    quote = tmp_path / "quote.txt"
    quote.write_text("The fare is 88 dollars.", encoding="utf-8")
    given_file = [{"name": "Quote", "kind": "file", "where": str(quote), "allowed": True}]
    first, _, asked_first = text_way(tmp_path, model=Model(pieces=("The fare is 88 dollars.",)), resources=given_file)
    quote.write_text("The fare is 95 dollars.", encoding="utf-8")
    _, _, asked = text_way(tmp_path, model=Model(pieces=("The fare is 95 dollars.",)), resources=given_file, note="Check the fare again.", before=first["answer"])
    content = said(asked)
    # The file as it is now under what it was given; the old figure only in what the model wrote before.
    assert "95 dollars" in content.split("YOUR EARLIER RESULT:")[0] and "88" not in content.split("YOUR EARLIER RESULT:")[0]
    assert earlier_in(asked) == "The fare is 88 dollars." and task_in(asked) == task_in(asked_first)
    # A folder is read again too.
    folder = papers(tmp_path)
    asked_of = dict(capabilities=["documents"], resources=[folder], title="When does the lease end?", description="")
    model = Model(form={"answer": "The lease ends on 31 August 2027.", "used": [1]})
    first, _ = given(model, **asked_of)
    (Path(folder["where"]) / "lease.txt").write_text("The lease ends on 30 June 2028. The rent is 990 dollars a month, paid on the first.", encoding="utf-8")
    given(model, note="Give the month too.", before=first["answer"], **asked_of)
    asked = model.forms[-1][0]
    assert "30 June 2028" in asked[0]["content"] and "31 August 2027" not in asked[0]["content"] and earlier_in(asked) == "The lease ends on 31 August 2027."


# ------------------------------------------------------------ nothing of the model's to send

@pytest.mark.parametrize("reason", list(NOT_SENT))
@pytest.mark.parametrize("name", ["text", "documents", "web"])
def test_a_version_with_nothing_of_the_models_sends_the_task_and_the_note_and_the_run_says_why(tmp_path, name, reason):
    _, _, asked_first = WAYS[name](tmp_path)
    done, heard, asked = WAYS[name](tmp_path, note=NOTE, before="", before_why=reason)
    assert done["type"] == FINISHED
    # The task and its material, read again, as on the first run, and the note after them: nothing else.
    assert asked == with_after(asked_first, NOTE_ONLY.format(note=NOTE))
    # Said once, as the run's first step, with no stage of its own (as a caution is): what went, and why.
    started_at = next(index for index, event in enumerate(heard) if event["type"] == STARTED)
    first_step = next(event for event in heard[started_at:] if event["type"] == STEP)
    assert first_step["text"] == NOT_SENT[reason] and "stage" not in first_step and len(not_sent_steps(heard)) == 1
    assert "YOUR EARLIER RESULT" not in said(asked) and wanted_in(asked) == NOTE
    assert "only your note went with the task" in NOT_SENT[reason]


@pytest.mark.parametrize("sent, why", [
    ({"note": NOTE, "before": "An earlier answer.", "before_why": "code"}, "an earlier answer went after all"),
    ({"note": "", "before": "", "before_why": "older"}, "Try again: no note, so nothing was sent back"),
    ({"note": NOTE, "before": "", "before_why": "a reason nobody wrote"}, "a reason the engine does not know"),
    ({"note": NOTE, "before": ""}, "no reason given, as a send-back with no earlier version always was"),
])
def test_the_run_says_why_only_where_that_is_what_happened(tmp_path, sent, why):
    done, heard, asked = text_way(tmp_path, **sent)
    assert done["type"] == FINISHED and not_sent_steps(heard) == [], why
    assert ("YOUR EARLIER RESULT" in said(asked)) is bool(sent["before"])
