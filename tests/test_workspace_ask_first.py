"""Drafts that are always asked for (the user, 24 December 2026, offered drafts that start by themselves: "Always ask me
first"): "Draft it" beside a thing on Home, asked about once for each course; the question the window asks as it is closed for the
first time; Settings' two lines; and where a pressed notice leads.

The page's own scripts, app.js included, are played with Node by workspace_ask_first.js on a listing the engine's own practice
Connections made and on the real engine's events for a draft; where Node isn't installed those tests are skipped."""

import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from concierge.connections import Connections
from tests.test_drafting import asked, drafted, lectures
from tests.test_plan_runs import ABOUT, KEY
from tests.test_task_material import note
from tests.test_workspace_drafts import strip

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_ask_first.js")
FRESH, SECOND, THIRD = "Essay draft", "Essay outline", "Essay notes"
CLOCK = "Keep Noir running by the clock"


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    root = tmp_path_factory.mktemp("ask-first")
    listing = Connections(practice=True).connect("canvas", "own", {"address": "canvas.school.test", "agreed": True})["listing"]
    items = listing["due"]["items"]
    essay = next(one for one in items if one["title"] == FRESH)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Posted just now: the essay, and a quiz, which is told as new and never offered a draft. And two more pieces of work in the essay's course.
    essay["first"] = next(one for one in items if one["title"] == "Quiz 6")["first"] = stamp
    due = datetime.fromisoformat(essay["due"].replace("Z", "+00:00"))
    items += [{**essay, "id": f"canvas:assignment:{n}", "ref": f"3/assignments/{n}", "title": title, "first": "", "due": f"{due + timedelta(hours=n - 90):%Y-%m-%dT%H:%M:%SZ}"} for n, title in ((91, SECOND), (92, THIRD))]
    _, _, events = drafted(asked([note("Instructions", "1. Say hello."), lectures(root)]))
    play = root / "play.json"
    play.write_text(json.dumps({"listing": listing, "events": strip(events), "fresh": FRESH, "freshId": essay["id"], "second": SECOND, "third": THIRD, "about": ABOUT,
                                "here": {"here": True, "why": "", "keep": None, "starts": False}}), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


# ---------------------------------------------------------------- one press, from Home


def test_what_was_just_posted_has_its_draft_one_press_away_and_an_exam_never_has(played):
    before = played["before"]
    assert before["route"] == "home" and before["news"] == [[f"{FRESH} was posted", ["Draft it"]]]  # Quiz 6 was posted too, and has no such button
    rows = before["rows"]
    # Work still to hand in, whose instructions its place hands over: Draft it. An exam or a survey: given to an agent with the form, as before.
    assert all(rows[one]["buttons"][0] == "Draft it" and "Start on it" not in rows[one]["buttons"] for one in (FRESH, SECOND, "Problem set 9", "Lab report 3"))
    assert "Draft it" not in rows["Quiz 6"]["buttons"] and "Start on it" in rows["Quiz 6"]["buttons"]
    assert not {"Draft it", "Start on it"} & set(rows["Reading response"]["buttons"])  # handed in already
    assert before["spaces"] == 0


def test_a_course_with_no_space_is_asked_about_and_a_no_makes_nothing(played):
    said = played["noSpace"]
    assert [one["title"] for one in said["confirms"]] == ["Make a Space for ENGL 110?"] and said["confirms"][0]["yes"] == "Make it"
    assert "Nothing at your school changes." in said["confirms"][0]["text"] and (said["spaces"], said["briefs"], said["fetched"]) == (0, 0, 0)


def test_the_first_press_in_a_course_says_what_goes_where_and_a_no_starts_nothing(played):
    said = played["refused"]
    assert [one["title"] for one in said["confirms"]] == ["Make a Space for ENGL 110?", f"Draft {FRESH}?"] and said["spaces"] == ["ENGL 110"]
    text = said["confirms"][1]["text"]
    assert "Writer will be given, in ENGL 110: its instructions as Canvas shows them." in text and "They go to OpenAI, where Made-up model writes the draft in one call, through your ChatGPT plan." in text
    assert "Nothing is handed in." in text and text.endswith("After this, Draft it starts at once in ENGL 110.")
    assert (said["briefs"], said["fetched"], said["drafts"], said["route"]) == (0, 0, 0, "home")


def test_a_yes_drafts_it_once_however_often_it_is_pressed_and_home_says_so(played):
    said = played["started"]
    assert [one["title"] for one in said["confirms"]] == [f"Draft {FRESH}?"] and (said["briefs"], said["drafts"], said["asked"]) == (1, 1, 2)  # what it asks was read once for the no and once for this
    assert said["fetched"] == [["canvas", "3/assignments/5"]] and said["brief"]["agent"]["model"] == KEY and "draft" in said["brief"]
    assert [one["name"] for one in said["brief"]["resources"]] == ["Instructions 3/assignments/5"] and said["brief"]["resources"][0]["allowed"] is True
    assert said["toasts"] == [f"Writer is drafting {FRESH}. It waits here for you to check."]
    assert said["route"] == "home" and said["news"] == [] and said["rows"][FRESH]["noir"] == ["Being drafted"]  # nothing to press twice
    assert "Draft it" not in said["rows"][FRESH]["buttons"]


def test_once_written_it_waits_on_home_and_the_app_side_is_told_what_it_was_of(played):
    said = played["drafted"]
    assert said["rows"][FRESH]["noir"] == ["Draft ready"] and any(FRESH in one for one in said["needs"])
    assert said["told"] == {"id": "canvas:assignment:5", "title": FRESH}


def test_the_next_draft_in_that_course_is_one_press_and_another_model_is_asked_about_again(played):
    assert played["next"] == {"confirms": [], "briefs": 2, "title": f"A first draft of {SECOND}, for ENGL 110.", "route": "home"}
    assert played["elsewhere"] == {"confirms": ["Make a Space for MATH 240?", "Draft Problem set 9?"], "briefs": 2}  # another course has its own yes
    assert played["moved"] == {"confirms": [f"Draft {THIRD}?"], "briefs": 2}
    assert played["otherWork"] == {"ran": 1, "plan": KEY, "confirms": [f"Draft {FRESH}?"], "briefs": 1}  # nor is other work done there on that plan


def test_what_can_be_drafted_is_work_still_to_hand_in_with_no_draft_yet(played):
    can = played["can"]
    assert {title for title, yes in can.items() if yes} == {"Lab report 3", "Problem set 9", THIRD}
    assert can["Reading response"] is False and can["Quiz 6"] is False and can[FRESH] is False and can["Problem set 8"] is False


def test_where_one_press_cant_draft_the_thing_opens_and_says_why(played):
    none = played["noPlan"]
    assert none["route"] == "coursework" and none["title"] == FRESH and "The draft (on)" in none["tabs"] and none["briefs"] == 0
    assert any("runs on this computer, where the model can't" in one for one in none["quiet"])
    hidden = played["hidden"]  # words hidden in its instructions are read by the user first: nothing is drafted past them
    assert hidden["route"] == "coursework" and "What it asks (on)" in hidden["tabs"] and (hidden["briefs"], hidden["drafts"]) == (0, 0)
    assert hidden["toasts"] == ["Its instructions hold text that is hidden on the page. Read it first."] and hidden["confirms"] == ["Make a Space for ENGL 110?"]
    no = played["engineSaysNo"]
    assert no["route"] == "coursework" and "The draft (on)" in no["tabs"] and "The plan is signed out." in no["quiet"] and no["drafts"] == 0 and no["toasts"] == []


# ---------------------------------------------------------------- closing the window


def test_the_question_as_the_window_closes_says_what_goes_on_and_hands_over_the_answer(played):
    said = played["closing"]
    assert said["said"] is True and said["title"] == "Keep Noir running by the clock?"
    assert said["body"][0] == ("It goes on reading Canvas as it does now, and Windows tells you when work or a grade is posted. "
                               "Nothing is drafted or handed in unless you press.")
    assert "Settings" in said["body"][1] and "to quit" in said["body"][1]
    assert said["actions"] == ["Close Noir", "Keep it running"] and said["primary"] == ["Keep it running"] and said["answers"] == [False, True]


def test_settings_has_the_two_switches_and_the_second_waits_on_the_first(played):
    told = played["settings"]
    assert told["sets"] == ["Your school", "The AI that does the work", "When you close the window", "Kept on this computer"]
    first, second = told["before"]
    assert (first["words"], first["on"], first["off"]) == (CLOCK, False, False) and "Nothing is drafted unless you press." in first["small"]
    assert (second["words"], second["on"], second["off"], second["small"]) == ("Start with Windows", False, True, "Turn on the line above first.")
    assert [(one["on"], one["off"]) for one in told["kept"]] == [(True, False), (False, False)]
    # Windows said no: the switch goes back, with why.
    assert [one["on"] for one in told["refused"]] == [True, False] and told["toasts"] == ["Windows didn't let Noir set that. Nothing was changed."]
    assert told["calls"] == [[True, None], [None, True]]
    assert "When you close the window" not in told["elsewhere"]  # a practice run, or another system: nothing offered that can't be done


def test_a_pressed_notice_leads_to_its_thing_or_home_and_only_a_drafts_run_is_told_of(played):
    said = played["noticed"]
    assert (said["thing"]["route"], said["thing"]["title"]) == ("coursework", FRESH) and said["home"] == "home"
    assert (said["next"]["route"], said["next"]["title"]) == ("coursework", SECOND)  # the page was already up, on another thing
    assert said["other"] is None and said["unknown"] is None
