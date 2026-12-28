"""What one real quarter showed that no made-up course had (27 December 2026).

The user asked for every button and feature to be tried with their own sign-in. Played on their own courses, Noir read all of it and
no button broke, and what it said of the work was wrong in ways these made-up courses are shaped to show: one assignment listed twice
because a second place gives a quarter of an hour's grace past midnight, or names it its own way; optional practice called overdue; a
draft offered for a reading quiz; a graded check-in taken for a roll call; every lecture a day late; and a course's own website, linked
from its assignments alone, that was agreed to and never read. Nothing of theirs is here."""

import copy
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from concierge import coverage
from concierge.connections import CATALOG, Connections, _day, _near, alike, canvas_whole, course_key, dated, markup, panopto, websites
from concierge.connections.shape import item, moment, own_day
from tests.test_grades import EXAMS, elsewhere, homework_only, hw, scored, stands
from tests.test_taken import course as taken_course
from tests.test_terms import read_whole
from tests.test_websites import SITE, course as web_course, work as web_work

NAMES = {key: place.name for key, place in CATALOG.items()}


# ---------------------------------------------------------------- two names for one piece of work


@pytest.mark.parametrize("one, other", [
    ("Homework 5", "Homework 5: Sorting"), ("Quiz section 3", "Quiz-section 3"), ("Unit 2 HW: Plane Mirrors and Lenses", "Unit 2 HW: Plane mirror and lenses"),
    ("Unit 5 HW: Optic Properties of Glass", "Unit 5 HW: Optical Properties of Glass"), ("Lab 4 - written up", "Lab 4 - written up Fall 26"), ("Part 2 - Map & Notes", "Project Part 2 - Map & Notes"),
    ("Class 14 Recap (Field Trip 1)", "Class Recap - Field Trip 1"), ("Problem Set 03", "problem set 3"), ("BIO 201 Lab 2", "Lab 2: Osmosis"), ("과제 3", "과제 3: 미분"), ("Project proposal", "Project Proposal"),
])
def test_two_places_names_for_one_piece_of_work(one, other):
    assert alike.alike(one, other, "BIO 201") and alike.alike(other, one, "BIO 201")


@pytest.mark.parametrize("one, other", [
    ("Lab 3", "Lab 3 prelab"), ("Lab 3", "Lab 3 quiz"), ("Essay 1", "Essay 1 outline"), ("Homework 1", "Homework 11"), ("HW 1.2", "HW 12"), ("Week 3 homework", "Week 3 homework 2"), ("Homework 3", "Homework 3 corrections"),
    ("Lab 3: before you come", "Lab 3: your report"), ("Lab 4 - written up", "Lab 4 - in lab"), ("Midterm", "Midterm practice"), ("Homework 3", "Homework 4: Limits"), ("Project", "Project: the plan"), ("Reading 4", "Reading 4 quiz"),
    ("Homework 3", "Homework 3 part 2"), ("Homework 3 part 1", "Homework 3 part 2"), ("Part 4 - Slides", "Project Slides"), ("Lab 3", "Project lab 3"), ("", "Homework 1"), ("...", "..."), ("Unit 5 HW: Prisms", "Unit 5 HW: Glass"),
    ("Final paper", "Final paper on trees"), ("3", "Week 3"), ("Lab 3: Optic", "Lab 3: Optical"), ("Unit 5 HW: Optic Properties of Glass", "Unit 6 HW: Optical Properties of Glass"),
])
def test_names_that_are_two_pieces_of_work(one, other):
    assert not alike.alike(one, other, "BIO 201") and not alike.alike(other, one, "BIO 201")


def row(source, title, due, course="BIO 201", **more):
    when = datetime.fromisoformat(due).replace(tzinfo=timezone.utc) if "T" in due else datetime.fromisoformat(due).date()
    return {**item(source, title.lower(), title, when, course=course, state=more.pop("state", "")), **more}


def near(alone, others):
    return [(one["title"], other["title"]) for one, other in _near(alone, others, NAMES)]


def test_a_place_that_gives_a_quarter_of_an_hours_grace_lists_the_same_work():
    site, theirs = row("canvas", "Homework 5", "2026-11-26T07:59:59", link="https://a/", state="not_handed_in"), row("gradescope", "Homework 5: Sorting", "2026-11-26T08:15:00", link="https://b/", state="handed_in", graded=True, score="19 / 20")
    assert near([theirs], [site]) == [("Homework 5: Sorting", "Homework 5")]
    assert site["also"] == ["Gradescope"] and site["merged"] == [theirs["id"]] and site["state"] == "handed_in" and site["score"] == "19 / 20" and site["due"] == "2026-11-26T07:59:59Z"
    # The row goes by the earlier time, and says the other place's where that is another day.
    assert ("twin" in site) == (_day(site) != _day(theirs))
    same = row("canvas", "Lab 4 - report", "2026-12-05T07:59:59")
    assert near([row("gradescope", "Lab 4 - report Fall 26", "2026-12-05T07:59:00")], [same]) and "twin" not in same  # a minute apart on one day: nothing more to say
    late, early = row("canvas", "Homework 4", "2026-11-14T07:59:59"), row("gradescope", "Homework 4: Graphs", "2026-11-13T08:15:00")
    assert near([early], [late]) and late["due"] == "2026-11-13T08:15:00Z"


def test_two_are_one_only_within_a_day_and_never_by_a_guess():
    site = lambda title="Homework 5", due="2026-11-26T07:59:59", **more: row("canvas", title, due, **more)  # noqa: E731
    theirs = lambda title="Homework 5: Sorting", due="2026-11-26T08:15:00", **more: row("gradescope", title, due, **more)  # noqa: E731
    assert near([theirs()], [site()]) and not near([theirs(due="2026-11-27T07:59:59")], [site()]) and near([theirs(due="2026-11-27T07:59:58")], [site()])
    assert not near([theirs()], [site(course="MATH 240")]) and near([theirs(course="bio201")], [site()])
    assert not near([theirs(), theirs("Homework 5: Searching")], [site()])  # two there for one here: which it is, isn't known
    assert not near([theirs("Homework 5")], [site("Homework 5: Sorting"), site("Homework 5: Searching")])
    assert not near([theirs()], [site(kind="event")]) and not near([theirs(kind="event")], [site()])
    assert not near([theirs(of="canvas-elsewhere")], [site()]) and near([theirs(of="canvas")], [site()])
    assert not near([theirs(term="Spring 2026")], [site(term="Fall 2026")]) and near([theirs(term="Fall 2026")], [site(term="Autumn 2026")])
    taken = site()
    assert near([theirs()], [taken]) and not near([theirs("Homework 5: Searching")], [taken])  # a row that place is on already
    undated = {**theirs(), "due": ""}
    assert not near([undated], [site()]) and not near([theirs()], [{**site(), "due": ""}])


def test_on_the_list_and_in_the_grade_it_is_one_piece_of_work(tmp_path):
    """The other place's own names, a quarter past midnight: one row each on the list, and each score once in the grade."""
    past = lambda days: (datetime(2026, 12, 23, 8, 30, tzinfo=timezone.utc) + timedelta(days=days, minutes=16)).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    mine = elsewhere(read_whole(tmp_path, change=homework_only(groups=[{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19), hw(82, "Homework 2", 20, days=-13)]}])),
                     [scored("Homework 1: Limits", "19 / 20", past(-20)), scored("Homework 2: Rates", "18 / 20", past(-13)), *EXAMS])
    due = mine.listing()["due"]
    rows = [one for one in [*due["items"], *due["rest"]] if one["title"].startswith("Homework ") and one["course"] == "MATH 240"]
    assert sorted((one["title"], one["also"], one["score"]) for one in rows) == [("Homework 1", ["Gradescope"], "19 / 20"), ("Homework 2", ["Gradescope"], "20 / 20")]
    # One still to come is on the list of what is due, once.
    mine._state["canvas"]["items"].append({**item("canvas", "assignment:900", "Homework 9", datetime(2026, 12, 25, 7, 59, 59, tzinfo=timezone.utc), course="MATH 240", state="not_handed_in"), "term": rows[0].get("term", "")})
    mine._state["gradescope"]["items"].append({**scored("Homework 9: Areas", "", "2026-12-25T08:15:00Z", state="not_handed_in")})
    ahead = [one for one in mine.listing()["due"]["items"] if one["title"].startswith("Homework 9")]
    assert [(one["title"], one["source"], one["also"]) for one in ahead] == [("Homework 9", "canvas", ["Gradescope"])]
    told = mine.course("canvas", "MATH 240")["grade"]
    assert [(one["name"], one["count"]) for one in told["parts"]][0] == ("Homework", 2) and told["held"] == [] and stands(mine)["estimate"] is True
    assert next(one for one in rows if one["title"] == "Homework 2")["other_score"]["score"] == "18 / 20"  # where the two places disagree, both are said


def test_the_same_work_pasted_is_said_to_be_shown_once(tmp_path):
    mine = read_whole(tmp_path, change=homework_only(groups=[{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 7", None, days=4)]}]))
    when = (datetime(2026, 12, 23, 8, 30, tzinfo=timezone.utc) + timedelta(days=4, minutes=16)).astimezone()
    told = mine.paste("gradescope", "MATH 240", f"Homework 7: Series\tNo Submission\tDec 12 at 9:00AM\t{when:%b %d} at {when:%I:%M%p}", of="canvas")
    assert [one["title"] for one in told["matched"]] == ["Homework 7: Series"] and told["differ"] == []


# ---------------------------------------------------------------- what is owed, and what Noir may draft


def test_what_a_course_calls_optional_is_never_owed_and_a_quiz_by_its_part_is_never_drafted(tmp_path):
    from tests.test_taken import home_of, work

    more = "<h3>Grading</h3><ul><li>Reading quizzes: 10%</li><li>Homework: 30%</li><li>Group Check-ins: 10%</li><li>Exams: 50%</li></ul><p>Weekly quizzes are due before class on the course site.</p>"
    things = (work(11, "RQ 12", "Reading quizzes", days=2), work(12, "Homework 3", "Homework", days=2, description="<p>All of page 9.</p>"), work(13, "Ch. 7 problems", "Practice problems (optional)", days=-3),
              work(14, "Extra reading (optional)", "Homework", days=2), work(15, "Group Check in 9", "Group Check-ins", days=2), work(16, "Check-in with your TA", "Other things", days=2), work(17, "Homework 4", "Homework", days=3),
              work(18, "Group Check in 10", "Group Check-ins", days=2, submission_types=["none"]), work(19, "Course survey", "Homework", days=2), work(20, "Check 7", "Weekly quizzes", days=2), work(21, "Set of the week", "Other things", days=2))
    mine = home_of(tmp_path, taken_course(more, things), say=False)
    due = mine.listing()["due"]
    rows = {one["title"]: one for one in [*due["items"], *due["undated"], *due["rest"]]}
    assert rows["RQ 12"]["sort"] == "hand_in" and rows["RQ 12"]["no_draft"] is True and "no_draft" not in rows["Homework 3"]
    assert rows["Ch. 7 problems"]["optional"] is True and rows["Extra reading (optional)"]["optional"] is True and "optional" not in rows["Homework 3"]
    assert rows["Group Check in 9"]["sort"] == "hand_in" and rows["Check-in with your TA"]["sort"] == "other"  # a share of the grade that is handed in; and a roll call
    assert rows["Homework 4"]["bare"] is True and "bare" not in rows["Homework 3"]  # only its name and date at its place: nothing there to draft from
    assert rows["Group Check in 10"]["sort"] == "other"  # nothing is handed in for it: they were there, or not
    assert rows["Course survey"]["sort"] == "other"  # a share of the grade makes work of a check-in, and of no other form
    assert rows["Check 7"]["no_draft"] is True and "part" not in rows["Check 7"]  # a quiz by the part its site keeps it in, though the syllabus lists none
    assert "no_draft" not in rows["Set of the week"] and mine.part_as([rows["Set of the week"]["id"]], "Reading quizzes")["ok"]
    assert next(one for one in mine.listing()["due"]["items"] if one["title"] == "Set of the week")["no_draft"] is True  # and by the part the user put it in
    # The user's own word stands over each.
    for title, sort in (("RQ 12", "hand_in"), ("Extra reading (optional)", "hand_in"), ("Group Check in 9", "other")):
        assert mine.sort_as(rows[title]["id"], sort)["ok"]
    due = mine.listing()["due"]
    rows = {one["title"]: one for one in [*due["items"], *due["undated"], *due["rest"]]}
    assert "no_draft" not in rows["RQ 12"] and "optional" not in rows["Extra reading (optional)"] and rows["Group Check in 9"]["sort"] == "other"


@pytest.mark.parametrize("title, part, is_quiz", [("RQ 12", "Reading quizzes", True), ("Homework 3", "Homework and quizzes", False), ("Quiz 3 corrections", "Quizzes", False), ("Week 4", "Quizzes", True), ("RQ 12", "Reading", False), ("RQ 12", None, False)])
def test_whose_part_is_quizzes(tmp_path, title, part, is_quiz):
    assert Connections._quizzes({"title": title}, part) is is_quiz


@pytest.mark.parametrize("said, nothing", [("", True), (None, True), ("<p>&nbsp;</p>", True), ("<p>Read page 9.</p>", False), ('<a href="https://x.example/a.pdf"></a>', True), ('<p><img src="a.png"></p>', False), ('<iframe src="x"></iframe>', False)])
def test_whether_a_place_says_anything_of_what_a_thing_asks(said, nothing):
    assert canvas_whole._says_nothing({"description": said}, SITE) is nothing
    assert canvas_whole._says_nothing({"description": said, "rubric": [{"description": "Clear"}]}, SITE) is False


@pytest.mark.parametrize("score, shown", [(97.5, "97.5"), (200, "200.0"), (970.0, ""), (201, "")])
def test_a_total_that_is_no_percentage_is_not_shown_as_one(score, shown):
    line = canvas_whole._stand({"name": "Exposition", "code": "ENGL 110", "skipped": "past", "enrollments": [{"type": "student", "computed_final_score": score}]})
    assert line["score"] == shown


# ---------------------------------------------------------------- a lecture's day


@pytest.mark.parametrize("name, at, day", [
    ("BIO 201 - 2026-12-11", "2026-12-12T20:30:07Z", "2026-12-11"), ("BIO 201 - 2026-12-11", "2026-12-11T20:30:00Z", "2026-12-11"), ("BIO 201 2026.12.9", "2026-12-08T20:00:00Z", "2026-12-09"),
    ("BIO 201 - 2026-12-11", "2026-12-20T20:00:00Z", "2026-12-20"), ("Lecture 9", "2026-12-12T20:30:07Z", "2026-12-12"), ("BIO 201 - 2026-13-45", "2026-12-12T20:30:07Z", "2026-12-12"), ("Room 12026-12-11", "2026-12-12T20:30:07Z", "2026-12-12"),
])
def test_a_recording_goes_by_the_day_in_its_own_name(name, at, day):
    kept = own_day(name, at)
    assert datetime.fromisoformat(kept.replace("Z", "+00:00")).astimezone().date().isoformat() == (day if kept != at else datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone().date().isoformat())
    assert (kept == at) == (day == datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone().date().isoformat())
    assert panopto._lecture({"Id": "a", "Name": name, "StartTime": at})["when"] == kept


def test_a_day_with_no_time_and_nothing_at_all_are_handed_back_as_they_came():
    assert own_day("BIO 201 - 2026-12-11", "2026-12-12") == "2026-12-11" and own_day("BIO 201 - 2026-12-11", "2026-12-20") == "2026-12-20"
    assert own_day("BIO 201 - 2026-12-11", "") == "" and own_day(None, "2026-12-12") == "2026-12-12" and own_day("a 2026-12-11", "no day") == "no day"


def test_the_lectures_kept_for_a_course_are_listed_by_that_day_and_counted_where_its_menu_leads_to_their_place(tmp_path):
    def menu(made):
        made["courses"][0]["tabs"] = [{"id": "ext_1", "label": "Panopto Recordings", "type": "external", "html_url": "https://canvas.practice.example/x", "hidden": False}]
    mine = read_whole(tmp_path, change=menu)
    name = mine.listing()["due"]["standing"][0]["course"]
    from concierge.connections import course_key

    line = lambda: next(one for one in mine.course("canvas", name)["menu"] if one["label"] == "Panopto Recordings")["place"]  # noqa: E731
    mine._state["panopto"] = {"way": "client", "values": {}, "since": "2026-12-20T00:00:00Z", "found": "", "checked": "", "error": "", "items": [], "follows": {}}
    assert line() == {"key": "panopto", "name": "Panopto", "connected": True, "count": 0}
    rows = {ident: {"name": f"{name} - 2026-12-{day}", "at": f"2026-12-{day + 1}T20:30:00Z", "seen": "", "minutes": 52} for ident, day in (("a", 9), ("b", 11))}
    mine._state["panopto"]["follows"][course_key(name)] = {"course": name, "groups": [{"id": "g", "name": "G"}], "since": "", "got": {"a": {"name": f"{name} - 2026-12-09", "file": "x.srt", "words": 9, "when": ""}}, "none": {}, "checked": "", "error": "", "partly": False, "left": 0, "rows": rows}
    assert line()["count"] == 2
    told = mine.lectures(name)["places"][0]["items"]
    assert [datetime.fromisoformat(one["at"].replace("Z", "+00:00")).astimezone().day for one in told] == [11, 9]


# ---------------------------------------------------------------- a course's own website


def found(*links, code="MATH 240"):
    every = [web_work(str(30 + at), f"Homework {at}", (datetime(2027, 1, 15, tzinfo=timezone.utc) + timedelta(days=at)).strftime("%Y-%m-%dT%H:%M:%SZ"), f'<p>Visit the course website for the writeup: <a href="{link}">{link}</a></p>') for at, link in enumerate(links)]
    return websites.found({"version": 1, "site": SITE, "kind": "canvas", "read": "2027-01-12T22:00:00Z", "courses": [web_course("2", code, "Calculus II", *every)]}, "Canvas")


def test_a_website_named_only_in_its_assignments_is_read_from_its_own_page():
    home = "https://courses.college.example/math240/27wi/"
    one, = found(home, home + "hw/hw3.pdf", home + "resources/index.html")["sites"]
    assert one["start"] == home and one["how"] == "3 assignments lead there"
    sheets, = found("https://courses.college.example/math240/hw3.pdf")["sites"]
    assert sheets["start"] == ""  # only a sheet: nothing there is said to be the course's page
    assert found("https://files.college.example/hw/")["sites"] == [] or found("https://files.college.example/hw/")["sites"][0]["start"] == ""  # an address that doesn't name the course


@pytest.mark.parametrize("host, run", [("jupyter.college.example", True), ("math-jupyterhub.college.example", True), ("colab.research.google.com", True), ("replit.com", True), ("rstudio.college.example", True), ("notes.college.example", False), ("jupyterlab-notes-math240.example", True)])
def test_where_code_is_run_is_never_offered_as_a_course_website(host, run):
    told = found(f"https://{host}/math240/")
    assert [one["host"] for one in told["sites"]] == ([] if run else [host]) and [(one["host"], one["what"]) for one in told["shut"]] == ([(host, "where code is run")] if run else [])


# ---------------------------------------------------------------- what an answer says first


def test_an_answer_to_a_question_does_not_open_with_the_lectures_it_did_not_use():
    def ledger(question):
        one = coverage.Ledger()
        one.question = question
        for name, words in (("Lecture 1.srt", "The solenoid carries a steady current through many turns"), ("Lecture 2.srt", "Entropy never decreases inside an isolated box")):
            one.add(name, coverage.FILE, coverage.WHOLE, shown=words)
        one.trace("The solenoid carries a steady current through its turns.", "")
        return one
    assert [line[:31] for line in ledger(False).lines()] == ["Nothing in the answer could be "] and ledger(True).lines() == []
    assert [one.get("traced") for one in ledger(True).record()["sources"]] == [True, False]  # still on the run's record


def test_only_a_question_leaves_it_unsaid():
    from concierge.execution import _Run

    assert _Run({"run": "r", "question": True}).ledger.question is True and _Run({"run": "r"}).ledger.question is False


def test_a_check_in_that_counts_for_nothing_is_a_roll_call_still(tmp_path):
    from tests.test_taken import home_of, work

    mine = home_of(tmp_path, taken_course("", (work(11, "Group Check in 3", "Check-ins", days=2), work(12, "Homework 3", "Homework", days=2))), say=False)
    assert {one["title"]: one["sort"] for one in mine.listing()["due"]["items"]} == {"Group Check in 3": "other", "Homework 3": "hand_in"}


@pytest.mark.parametrize("line, want", [
    ("HW3 due Fri Jan 22", "HW3"), ("Lab3 is due Jan 22", "Lab3"), ("PS3: Series, due Jan 22", "PS3: Series"), ("Due: HW3, Jan 22", "HW3"), ("PS due Jan 22", ""), ("Covers HW1 to HW3, Jan 22", ""),
])
def test_a_name_written_as_one_word_is_read(line, want):
    """Not one "HW3" of a real course's page was read: only "HW 3" was."""
    told = dated.read([{"url": "u", "blocks": markup.blocks_of(f"<li>{line}</li>", "https://x.example/")}], datetime(2026, 12, 20, 18, tzinfo=timezone.utc), None)["things"]
    assert [(one["title"], one["due"]) for one in told] == ([(want, "2027-01-22")] if want else [])


def row_of(*cells):
    return "<tr>" + "".join(f"<td>{one}</td>" for one in cells) + "</tr>"


@pytest.mark.parametrize("cells, want", [
    # A page with the sort of thing in one column and its name in the next: "Exam" was listed as a thing its course site didn't have.
    (("Tue, Dec 15", "Exam", "Final Exam", ""), ["Final Exam"]), (("Tue, Dec 15", "Exam", "Midterm 2"), ["Midterm 2"]), (("Quiz 3", "Quiz", "Tue, Dec 15"), ["Quiz 3"]),
    (("Tue, Dec 15", "Exam", ""), ["Exam"]), (("Tue, Dec 15", "Exam", "Final Exam Review"), ["Exam"]),
    # "Mon Oct, 19" is a day where the weekday is that day's own, and nothing where it isn't or there is none.
    (("Homework", "Homework 6 (Kites)", "Due Tue Dec, 15"), ["Homework 6 Kites"]), (("Homework", "Homework 6 (Kites)", "Due Fri Dec, 15"), []), (("Homework", "Homework 6 (Kites)", "Due Dec, 15"), []),
    # The day in a cell of its own, with no heads over the columns to say so.
    (("Homework", "HW6 - Kites", "Due Tue, Dec 15"), ["HW6 - Kites"]), (("Project", "Part 2 - Sketch", "Due Tue, Dec 15"), ["Project Part 2 - Sketch"]), (("Due Tue, Dec 15", "Lab 4"), ["Lab 4"]),
    (("Lecture", "Graphs and sets", "Due Tue, Dec 15"), []), (("Homework", "HW6 - Kites", "Tue, Dec 15"), []), (("HW6 - Kites", "Due Tue, Dec 8 or Tue, Dec 15"), []),
])
def test_a_row_of_a_courses_page_is_called_by_its_name_and_not_its_sort(cells, want):
    page = {"url": "u", "blocks": markup.blocks_of(f"<table>{row_of(*cells)}</table>", "https://x.example/")}
    told = dated.read([page], datetime(2026, 12, 1, 18, tzinfo=timezone.utc), None)["things"]
    assert [one["title"] for one in told] == want and {one["due"] for one in told} <= {"2026-12-15"}


@pytest.mark.parametrize("one, other, want", [
    ("Final", "Final Exam", True), ("Exam", "Final Exam", True), ("The final examination", "FINAL", True), ("Exam", "Midterm", True), ("Midterm", "Final", False), ("Final project", "Final Exam", False), ("Final", "Homework 3", False), ("Quiz", "Final", False),
])
def test_an_exam_two_places_name_differently_is_one_on_one_day(one, other, want):
    assert dated.same(one, other, True) is want and dated.same(other, one, True) is want
    assert dated.same(one, other, False) is False  # on two days, nothing says they are one


def test_a_websites_thing_is_the_course_sites_own_when_their_names_and_day_say_so():
    mine, day = Connections(practice=True), datetime(2026, 12, 15).date()
    row = lambda title, due=day, source="canvas": item(source, title, title, due, course="STAT 220")  # noqa: E731
    match = lambda title, *there: (mine._site_match(row(title, source="websites"), {course_key("STAT 220"): list(there)}) or {}).get("title")  # noqa: E731
    assert match("Final Exam", row("Final")) == "Final" and match("PS3", row("Problem set 3")) == "Problem set 3"
    assert match("Project Part 1 - Outline", row("Part 1 - Outline")) == "Part 1 - Outline"
    assert match("Project Part 1 - Outline", row("Part 1 - Outline", datetime(2026, 12, 14).date())) is None  # another day: it may be another thing
    assert match("Homework 2 Kites", row("Homework 2: Kites"), row("Homework 2 (Kites)")) is None  # never a guess between two
    assert match("Final Exam", row("Midterm"), row("Final project")) is None


# ---------------------------------------------------------------- in the window


WORK = ["What do I have to submit, and where?", "How long should the report be?", "What is question 3 asking?", "When is it due?", "is part (b) optional", "마감이 언제예요?"]
TAUGHT = ["What is osmosis?", "How did the lecture define flux?", "Why does the current oppose the change?", "What did the professor say about graphs?", "What is the force due to gravity?"]


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    node = shutil.which("node")
    if not node:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    mine = Connections(practice=True)
    listing = mine.connect("canvas", "own", {"address": "https://canvas.practice.example", "agreed": True})["listing"]
    lab = next(one for one in listing["due"]["items"] if one["title"] == "Lab report 3")
    asks = mine.asks([lab["id"]])
    marked = copy.deepcopy(listing)
    for one in marked["due"]["items"]:
        if one["title"] == "Essay draft":
            one["optional"] = True
        elif one["title"] == "Problem set 9":
            one["bare"] = True
        elif one["title"] == "Lab report 3":
            one.update(also=["Gradescope"], merged=["gradescope:x"], twin={"name": "Canvas", "due": lab["due"], "day": False})
    assert mine.connect("panopto", "client", {"address": "https://panopto.practice.example", "client": "made-up", "secret": "made-up"})["ok"]
    mine.find("panopto", True)
    mine.gather()
    followed = mine.listing()
    course = next(one for one in followed["connections"] if one["key"] == "panopto")["state"]["follows"][0]["course"]
    play = tmp_path_factory.mktemp("real") / "play.json"
    play.write_text(json.dumps({"listing": listing, "marked": marked, "followed": followed, "course": course, "asks": asks, "lab": lab["id"], "now": moment(datetime.now(timezone.utc)), "questions": WORK + TAUGHT}), encoding="utf-8")
    done = subprocess.run([node, str(Path(__file__).with_name("workspace_real.js")), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


LECTURES = "Answers come from Lectures, with the sentence each rests on. Research Analyst runs on this computer."
ITSELF = "Answers come from what Canvas shows for it, which is kept in this Space when you first ask. Writer runs on this computer."
ADDED = "Answers come from what you added here. Writer runs on this computer."


def test_a_question_about_the_work_goes_to_what_it_asks_and_one_about_the_subject_to_the_lectures(played):
    """Asked of a real course: "What do I have to submit for this, and where?" was looked for in thirty lectures, with the answer on the same page."""
    assert dict(zip(WORK + TAUGHT, played["words"])) == {**dict.fromkeys(WORK, True), **dict.fromkeys(TAUGHT, False)}
    assert played["first"] == {"chips": ["Instructions", "Lectures"], "line": LECTURES, "facts": []}
    assert played["typed"] == {"taught": LECTURES, "work": ITSELF}  # said as it is typed, before anything is asked
    assert played["work"] == {"given": ["note"], "agent": "Writer", "fetched": 1} and played["taught"] == {"given": ["folder"], "agent": "Research Analyst", "fetched": 1}


def test_the_users_own_choice_of_what_to_answer_from_stands_and_so_does_what_they_added(played):
    assert played["chosen"] == [LECTURES, ITSELF] and played["own"] == [ADDED, ADDED]
    assert played["alone"] == {"chips": [], "line": ITSELF}  # with no folder to read, the one way there is
    assert played["silent"]["chips"] == [] and played["silent"]["line"] == LECTURES  # and where its place says nothing of it, the other


def test_how_it_is_handed_in_is_said_in_plain_words(played):
    assert played["silent"]["facts"][0].startswith("1 point \u00b7 handed in as a file, or at another site \u00b7 ")


def test_optional_work_is_listed_and_owed_by_nobody(played):
    assert played["home"]["say"] == "1 thing is overdue.This week: 1 to hand in, 1 quiz, 1 overdue."  # one to hand in, and not the optional one beside it
    assert "Optional" in played["home"]["optional"] and "Not handed in" not in played["home"]["optional"]
    assert played["counts"] == [0, 1] and played["missed"] == [0, 1, "Optional", "Handed in"]


def test_a_draft_is_offered_only_where_there_is_something_to_draft_from(played):
    assert played["home"]["bare"] == ["Start on it", "Open", "Ignore"] and played["home"]["whole"] == ["Draft it", "Open", "Ignore"]


def test_one_piece_of_work_on_two_days_says_the_other_places_day(played):
    assert "also on Canvas, due" in played["home"]["twin"] and "Canvas \u00b7 Gradescope" in played["home"]["twin"]


def test_a_course_that_is_over_is_not_said_to_want_a_space(played):
    assert played["lectures"] == [[True, True], [True, False]]


def test_a_drafts_lectures_begin_at_the_last_thing_of_its_own_kind(played):
    """A lab report was given the lectures of one day alone: a reading quiz had been due the day before."""
    assert played["since"] == ["2026-11-05", "2026-11-17", ""]
