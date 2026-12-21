"""What Canvas hands a task (the school pilot, step 4): an assignment's, quiz's or discussion's own
instructions, read with one GET when the user asks for them, from the address they gave and nowhere
else. Played on the same made-up Canvas as tests/test_connections.py; nothing leaves the computer."""
import json

import pytest

from concierge.connections import CATALOG, NOT_BY_THIS_WAY, MemoryKeys, canvas
from concierge.connections.shape import DONE, EXCUSED, HANDED_IN, ConnectionProblem, Reach
from tests.test_connections import BASE, NOW, ROWS, TOKEN, Reply, School, made, row

THINGS = {
    ("1", "assignments", "1"): {"name": "Lab report 3", "due_at": "2026-12-17T23:59:00Z", "points_possible": 20,
                                "description": "<h2>What to do</h2><p>Write up the <b>titration</b> lab.</p><ul><li>Three pages at most.</li><li>Cite the manual &amp; one paper.</li></ul>"
                                               "<script>alert('never read')</script><p>Hand it in as a PDF.</p>"},
    ("2", "quizzes", "7"): {"title": "Quiz 6", "due_at": None, "description": "<p>Chapters 4 and 5.</p>"},
    ("3", "discussion_topics", "9"): {"title": "Week 12 discussion", "message": "<p>Reply to two classmates.</p>",
                                      "assignment": {"due_at": "2026-12-22T17:00:00Z", "points_possible": 5}},
    ("1", "assignments", "4"): {"name": "Reading log", "description": ""},
}


class Instructed(School):
    """The made-up Canvas, which also keeps each thing's own record."""

    def __call__(self, url, headers=None, params=None):
        if self.instead is not None:
            return super().__call__(url, headers, params)
        for (course, kind, ident), told in THINGS.items():
            if url == f"{self.base}/api/v1/courses/{course}/{kind}/{ident}":
                self.asked.append({"url": url, "headers": dict(headers or {}), "params": dict(params or {})})
                if (headers or {}).get("Authorization") != f"Bearer {TOKEN}":
                    return Reply({"errors": [{"message": "Invalid access token."}]}, 401)
                return Reply(told)
        return super().__call__(url, headers, params)


@pytest.fixture
def school(tmp_path):
    place = Instructed()
    here = made(tmp_path, place, MemoryKeys())
    assert here.connect("canvas", "token", {"address": BASE, "token": TOKEN})["ok"] is True
    place.asked.clear()
    return here, place


def test_an_assignment_quiz_or_discussion_carries_where_its_instructions_are_and_nothing_else_does():
    rows = [row(1, 1, "Lab report 3", "2026-12-17T23:59:00Z"), row(7, 2, "Quiz 6", "2026-12-20T14:00:00Z", kind="quiz"),
            row(9, 3, "Week 12 discussion", "2026-12-22T17:00:00Z", kind="discussion_topic"), row(5, 1, "Lab safety day", "2026-12-22", kind="calendar_event"),
            row(6, 1, "Bring goggles", "2026-12-23", kind="planner_note"), {**row(8, 1, "Odd one", "2026-12-24T10:00:00Z"), "course_id": None}]
    items = canvas.from_planner(rows, {"1": "BIO 201", "2": "Calculus II", "3": "English"}, BASE, NOW)
    assert [one.get("ref", "") for one in items] == ["1/assignments/1", "2/quizzes/7", "3/discussion_topics/9", "", "", ""]  # an id that isn't one is no ref


def test_what_can_be_handed_over_is_listed_on_asking_with_what_is_done_left_out(school):
    here, place = school
    told = here.material("canvas")
    assert told["ok"] is True and place.asked and all(one["url"].startswith(f"{BASE}/api/v1/") for one in place.asked)
    assert all(one["headers"] == {"Authorization": f"Bearer {TOKEN}"} for one in place.asked)
    # By each thing's ref and state, not its title: a title is shown with its spaces closed up, so titles never matched.
    items = canvas.from_planner(ROWS, {"1": "BIO 201", "2": "Calculus II", "3": "English", "9": "Elsewhere"}, BASE, NOW)
    settled = {one["ref"] for one in items if one.get("ref") and one["state"] in (HANDED_IN, EXCUSED, DONE)}
    listed = {one["id"] for one in told["items"]}
    assert settled and not settled & listed and listed and all(one["id"].count("/") == 2 and one["minutes"] == 0 for one in told["items"]) and len(told["items"]) <= canvas.LISTED


def test_one_things_instructions_are_one_get_from_the_address_given_with_its_words_kept_apart(school):
    here, place = school
    here._path = None  # as a practice run keeps them: the words come back, nothing is written
    got = here.fetch("canvas", "1/assignments/1")
    assert [one["url"] for one in place.asked] == [f"{BASE}/api/v1/courses/1/assignments/1"] and place.asked[0]["headers"] == {"Authorization": f"Bearer {TOKEN}"}
    assert got["ok"] is True and got["name"] == "Lab report 3 instructions" and got["what"] == "Instructions" and got["from"] == "Canvas" and got["kind"] == "note"
    lines = got["text"].splitlines()
    assert lines[0] == "Lab report 3" and lines[1].startswith("Due ") and lines[2] == "Points: 20"
    body = got["text"].split("\n\n", 1)[1]
    assert "What to do" in body and "Write up the titration lab." in body and "- Three pages at most." in body and "- Cite the manual & one paper." in body
    assert "alert" not in got["text"] and "<" not in got["text"] and "Hand it in as a PDF." in body


def test_a_quiz_and_a_graded_discussion_are_read_from_their_own_records(school):
    here, place = school
    here._path = None
    quiz = here.fetch("canvas", "2/quizzes/7")
    assert quiz["ok"] and quiz["text"].splitlines()[0] == "Quiz 6" and quiz["text"].split("\n\n", 1)[1] == "Chapters 4 and 5."  # no date given: none said
    talk = here.fetch("canvas", "3/discussion_topics/9")
    assert talk["ok"] and talk["text"].splitlines()[1].startswith("Due ") and talk["text"].splitlines()[2] == "Points: 5" and talk["text"].endswith("Reply to two classmates.")


def test_a_pasted_link_is_read_for_its_ids_only_and_one_for_another_site_is_never_asked(school):
    here, place = school
    here._path = None
    assert here.fetch("canvas", f"{BASE}/courses/1/assignments/1?module_item_id=3")["ok"] is True
    assert [one["url"] for one in place.asked] == [f"{BASE}/api/v1/courses/1/assignments/1"]  # the link itself was not fetched
    place.asked.clear()
    assert here.fetch("canvas", "https://elsewhere.test/courses/1/assignments/1") == {"ok": False, "why": canvas.ANOTHER_SITE.format(host="canvas.school.test")}
    assert here.fetch("canvas", f"{BASE}/courses/1/files/3") == {"ok": False, "why": canvas.NOT_A_THING}
    assert here.fetch("canvas", "not a link") == {"ok": False, "why": canvas.NOT_A_THING}
    assert place.asked == []


def test_where_a_school_keeps_tokens_from_students_the_form_says_to_use_the_calendar_link():
    # Found in the first real try (20 Dec 2026): the user's school limits making tokens, and the form said nothing about it.
    token = next(one for one in canvas.DECLARATION.ways if one.key == canvas.TOKEN)
    assert "use the Calendar link instead" in token.note and "administrators" in token.note


def test_the_due_line_is_a_plain_date_with_the_time_apart_from_it():
    # Measured (evals/school/step-4/date_probe.py, 20 Dec 2026): from "Due Tue 22 Dec 2026, 23:59" the built-in
    # model named the 23rd in 4 of 8 tries, the time's 23 taken for the day; from "Due 2026-12-22 at 23:59 (a Tuesday)", 8 of 8 right.
    from datetime import datetime, timezone

    moment = datetime(2026, 12, 22, 14, 59, tzinfo=timezone.utc)
    local = moment.astimezone()
    assert canvas._said("2026-12-22T14:59:00Z") == f"{local:%Y-%m-%d} at {local:%H:%M} (a {canvas.WEEKDAYS[local.weekday()]})"
    assert canvas._said("2026-12-22") == "2026-12-22 (a Tuesday)" and canvas._said("") == "" and canvas._said(None) == ""
    assert canvas.WEEKDAYS == ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def test_a_thing_with_no_instructions_or_gone_is_said_and_a_refused_token_is_still_said_as_one(school):
    here, place = school
    assert here.fetch("canvas", "1/assignments/4") == {"ok": False, "why": canvas.NO_INSTRUCTIONS.format(name="Reading log")}
    assert here.fetch("canvas", "1/assignments/99") == {"ok": False, "why": canvas.THING_GONE}
    place.instead = Reply({"errors": [{"message": "Invalid access token."}]}, 401)
    assert here.fetch("canvas", "1/assignments/1")["why"] == canvas.REFUSED


def test_fetched_instructions_are_kept_as_a_file_beside_the_settings_never_written_over(school, tmp_path):
    here, _ = school
    first, again = here.fetch("canvas", "1/assignments/1"), here.fetch("canvas", "1/assignments/1")
    assert first["kind"] == "file" and first["path"] == again["path"] and first["path"].endswith("Lab report 3 instructions.txt")
    assert open(first["path"], encoding="utf-8").read().startswith("Lab report 3\nDue ")
    assert TOKEN not in open(first["path"], encoding="utf-8").read() and TOKEN not in json.dumps(first)


def test_by_its_calendar_link_canvas_hands_a_task_nothing_and_says_so(tmp_path):
    here = made(tmp_path, School(), MemoryKeys())
    here._state["canvas"] = {"way": "feed", "values": {"link": f"{BASE}/feeds/calendars/user_x.ics"}, "since": "", "items": []}
    state = next(one for one in here.listing()["connections"] if one["key"] == "canvas")["state"]
    assert state["gives"] is False and state["due"] is True
    why = NOT_BY_THIS_WAY.format(name="Canvas", way="calendar link")
    assert here.material("canvas") == {"ok": False, "why": why} and here.fetch("canvas", "1/assignments/1") == {"ok": False, "why": why}
    assert CATALOG["canvas"].way("feed").gives is False and CATALOG["canvas"].way("token").gives is True


def test_a_practice_run_hands_made_up_instructions_and_asks_nobody():
    from concierge.connections import Connections

    practice = Connections(practice=True)
    practice.connect("canvas", "token", {"address": "canvas.school.test", "token": "made-up"})
    listed = practice.material("canvas")
    assert listed["ok"] and listed["items"]
    got = practice.fetch("canvas", listed["items"][0]["id"])
    assert got["ok"] and got["kind"] == "note" and "made up for a practice run" in got["text"]


def test_the_reader_never_raises_on_odd_instructions():
    for odd in (None, "", 5, "<p>", "<<>>", "<li>one<li>two", "&nbsp;" * 3, "<script>x" * 4):
        assert isinstance(canvas._paragraphs(odd), str)
    with pytest.raises(ConnectionProblem):
        canvas.fetch("token", "1/assignments/1", Reach(values={"address": BASE, "token": TOKEN}, now=NOW, door=lambda *a, **k: Reply(["not", "a", "record"])))
