"""Step 3 of the reliability pass: a task kept apart from its material, one switch for each way
of doing a task (`execution.LAYOUT`), every switch off until the user says otherwise.

What is held here, as the user asked on 5 December 2026:
- With every switch off, every message the engine sends is byte for byte what it was at step 1
  (`tests/pinned/task_prompts_step1.json`, a copy of the pins taken before step 3 changed any
  code; `task_prompts.json` itself is written again only once a path is switched on).
- Each switch can be turned back on its own: with one on, only its own calls change, and every
  other call, of every path, is as it was.
- Where a switch is on, the material is in a turn of its own and the task alone comes last, so
  no source sentence is in the system message or in the task's turn, and with marks each piece
  stands between two lines made by code with a tag of the run.
- The coverage ledger is the same whichever layout a call has, but for how much of a source is
  read where the words that frame the material take some of the room.

Nothing here asks a model anything: the stand-in and stopped clock of test_task_prompts.py.
"""

import json
import re
from pathlib import Path

import pytest

from concierge import execution, researcher
from tests import test_task_prompts as pins
from tests.test_task_prompts import EMAIL, STUDY_A, STUDY_B, Clock

STEP1 = Path(__file__).parent / "pinned" / "task_prompts_step1.json"
WAYS = ("text", "documents", "page note", "web answer")
NOTE_OF_A_PAGE = researcher.WORKER_NOTE.format(lines=execution.NOTE_LINES)


def kind_of(call):
    """Which switch a call belongs to, read from the call as it was pinned at step 1 (every path
    inline): a page's note, the web answer's form, the documents' form, or a text task's writing
    with something given or sent back. Every other call (the search's words, the picker, the
    text copied out of a task, the weather, a handed result) belongs to none and never changes."""
    messages = call["messages"]
    if call["kind"] == "chat" and messages[0]["content"] == NOTE_OF_A_PAGE:
        return "page note"
    if call["kind"] == "form" and "points" in call["schema"]["properties"]:
        return "web answer"
    if call["kind"] == "form" and "used" in call["schema"]["properties"]:
        return "documents"
    if call["kind"] == "chat" and len(messages) == 2 and any(head in messages[1]["content"] for head in ("\n\nWHAT YOU WERE GIVEN:\n", "\n\nYOUR EARLIER RESULT:\n")):
        return "text"
    return None


def recorded(home):
    """Every path of test_task_prompts.py, with every call the model was made and every event told."""
    heard_by_play = []
    playing = pins.play

    def play(plan, web=None, look_up=None):
        model, heard = pins.Recording(), []
        runtime = execution.Runtime(heard.append, ollama=model, look_up=look_up, web_allowed=lambda: True, web=web or pins.Web())
        if "steps" in plan:
            assert pins.Coordinator(runtime).start(plan)["ok"]
            assert pins.until(lambda: any(event["run"] == plan["run"] and event["type"] in ("Finished", "Incomplete", "Failed", "Stopped") for event in heard))
        else:
            assert runtime.start(plan)["ok"]
            assert pins.ended(heard)
        mine = [event for event in heard if event["run"] == plan["run"]]
        assert mine[-1]["type"] == "Finished", mine[-1]
        heard_by_play.append(mine[-1])
        return json.loads(json.dumps(model.calls, ensure_ascii=False))

    pins.play = play
    try:
        made = pins.every_path(home)
    finally:
        pins.play = playing
    return made, dict(zip(made, heard_by_play))


@pytest.fixture
def stopped(monkeypatch):
    monkeypatch.setattr(execution, "time", Clock)
    for way in WAYS:
        monkeypatch.setitem(execution.LAYOUT, way, execution.INLINE)
    return monkeypatch


@pytest.fixture(scope="module")
def step1():
    return json.loads(STEP1.read_text(encoding="utf-8"))


def test_every_switch_is_off():
    # Nothing is switched on before the user has read the probe and said so.
    assert execution.LAYOUT == {way: execution.INLINE for way in WAYS}


def test_with_every_switch_off_every_message_is_as_it_was_at_step_1(stopped, tmp_path, step1):
    made, _ = recorded(tmp_path)
    assert sorted(made) == sorted(step1)
    for name in step1:
        assert made[name] == step1[name], name


def test_the_calls_each_switch_owns(step1):
    # So that "only its own calls change" below means something: each switch owns calls, and the
    # paths step 3 does not touch own none.
    owned = {way: sorted(name for name, calls in step1.items() if any(kind_of(call) == way for call in calls)) for way in WAYS}
    assert all(owned.values())
    untouched = sorted(name for name, calls in step1.items() if not any(kind_of(call) for call in calls))
    assert untouched == ["handoff: a result longer than the next agent reads", "text: a text to rework written in the task itself",
                         "text: the task alone (it is told the day)", "web: a price, from its service", "web: the weather, from its service"]
    assert len(step1) - len(untouched) == 18


@pytest.mark.parametrize("layout", [execution.APART, execution.MARKED])
@pytest.mark.parametrize("way", WAYS)
def test_one_switch_changes_only_its_own_calls(stopped, tmp_path, step1, way, layout):
    stopped.setitem(execution.LAYOUT, way, layout)
    made, _ = recorded(tmp_path)
    assert sorted(made) == sorted(step1)
    changed = 0
    for name, calls in step1.items():
        assert len(made[name]) == len(calls), name
        for number, (now, then) in enumerate(zip(made[name], calls), 1):
            if kind_of(then) == way:
                assert now != then, f"{name}, call {number}: the switch for {way} is on and this call is as it was"
                changed += 1
            else:
                assert now == then, f"{name}, call {number}: the switch for {way} changed a call that is not its own"
    assert changed


SOURCE_WORDS = ("120 office workers", "64 minutes less", "48 people", "38 minutes a day", "can u send me", "Keep it under 100 words", "percent of its household waste",
                "was carried", "Dear Bob, could you", "Both studies found less sitting", "Study A: people sat")


def material(call):
    return call["messages"][1]["content"].split("MATERIAL:\n", 1)[1]


@pytest.mark.parametrize("layout", [execution.APART, execution.MARKED])
def test_where_a_switch_is_on_the_task_comes_alone_after_its_material(stopped, tmp_path, step1, layout):
    for way in WAYS:
        stopped.setitem(execution.LAYOUT, way, layout)
    made, _ = recorded(tmp_path)
    seen = set()
    for name, calls in step1.items():
        for now, then in zip(made[name], calls):
            way = kind_of(then)
            if not way:
                continue
            seen.add(way)
            messages = now["messages"]
            assert [one["role"] for one in messages] == ["system", "user", "assistant", "user"], name
            assert messages[1]["content"].startswith("Here is material for a task I will give you in my next message: ") and messages[2]["content"] == execution.GOT_IT
            system, task = messages[0]["content"], messages[3]["content"]
            # No source's words in the system message or in the task's turn; all of them in the material.
            for words in SOURCE_WORDS:
                assert words not in system and words not in task, (name, words)
            before = then["messages"][0]["content"] + then["messages"][1]["content"]
            assert all(words in material(now) for words in SOURCE_WORDS if words in before), name
            # The task's own words, and what the person wants changed, only in the last turn.
            asked = re.search(r"(?:TASK|QUESTION): (.+)", then["messages"][1]["content"]).group(1)
            assert asked in task and asked not in material(now) and asked not in system, name
            for wanted in ("Shorter, please.", "Name the file for each number.", "Only the studies with numbers."):
                assert (wanted in task) == (wanted in before) and wanted not in material(now)
            # The answer's rules and the agent's own instructions stay in the system message.
            assert then["messages"][0]["content"].split("\n\n")[0] in system
            if layout == execution.MARKED:
                tag = re.search(r"· ([0-9a-f]{6})”", messages[1]["content"]).group(1)
                opened = re.findall(r"^<<< (?!end of )(.+) · ([0-9a-f]{6}) >>>$", material(now), re.M)
                closed = re.findall(r"^<<< end of (.+) · ([0-9a-f]{6}) >>>$", material(now), re.M)
                assert opened and opened == closed and {mark for _, mark in opened} == {tag}, name
            else:
                assert "<<< " not in now["messages"][1]["content"]
    assert seen == set(WAYS)


def test_marks_carry_a_tag_of_their_own_run(stopped, tmp_path):
    stopped.setitem(execution.LAYOUT, "documents", execution.MARKED)
    made, _ = recorded(tmp_path)
    tags = {re.search(r"· ([0-9a-f]{6})”", calls[0]["messages"][1]["content"]).group(1)
            for name, calls in made.items() if name.startswith("documents:")}
    assert len(tags) == 5  # one for each run, made when it starts: no source written before can carry it




def size(call):
    return execution._tokens("".join(one["content"] for one in call["messages"]))


@pytest.mark.parametrize("layout", [execution.APART, execution.MARKED])
def test_a_call_is_longer_only_by_the_words_that_frame_its_material(stopped, tmp_path, step1, layout):
    """The frame and the marks come out of the room the material had, by the engine's own count,
    so where material fills its room the call grows by little or nothing; a short note's call
    grows by the frame, about 200 tokens, or 300 to 400 with marks (5 Dec 2026)."""
    for way in WAYS:
        stopped.setitem(execution.LAYOUT, way, layout)
    made, _ = recorded(tmp_path)
    for name, calls in step1.items():
        for now, then in zip(made[name], calls):
            if kind_of(then):
                assert size(now) - size(then) <= (250 if layout == execution.APART else 420), name


RANK = {"none": 0, "part": 1, "whole": 2}
# Where marks take room a source had: each file of a long folder read for all of it, 158 or 159
# words of 171, and a searched folder's last passage left out (5 Dec 2026). Without marks, none.
READ_LESS = {execution.APART: set(),
             execution.MARKED: {"documents: a long folder, a task about all of it", "documents: a long folder searched for a question"}}


def at_home(value, home):
    text = json.dumps(value)
    return json.loads(text.replace(json.dumps(str(home))[1:-1], "HOME"))


@pytest.mark.parametrize("layout", [execution.APART, execution.MARKED])
def test_the_ledger_is_kept_whole_whichever_the_layout(stopped, tmp_path, layout):
    _, inline = recorded(tmp_path / "inline")
    for way in WAYS:
        stopped.setitem(execution.LAYOUT, way, layout)
    _, apart = recorded(tmp_path / layout)
    read_less = set()
    for name, finished in inline.items():
        before, after = finished.get("coverage"), apart[name].get("coverage")
        assert (before is None) == (after is None), name
        if before is None:
            continue
        before, after = at_home(before, tmp_path / "inline"), at_home(after, tmp_path / layout)
        # Every source is still on it, in the same order, and none is said to be read more than it was.
        assert [(one["name"], one["kind"]) for one in before["sources"]] == [(one["name"], one["kind"]) for one in after["sources"]], name
        for was, now in zip(before["sources"], after["sources"]):
            assert RANK[now["read"]] <= RANK[was["read"]], (name, was["name"])
            if now["read"] != was["read"] or now.get("words") != was.get("words"):
                read_less.add(name)
                assert now["read"] != "whole" and now.get("why"), (name, was["name"])  # read less, and why is on the record
            else:
                assert now == was, (name, was["name"])
        assert {key: value for key, value in after.items() if key != "sources"} == {key: value for key, value in before.items() if key != "sources"}, name
    assert read_less == READ_LESS[layout]
