"""What the review of 26 December 2026 found in the window (evals/school/review-dec-26/reports/F-window.md), each played with Node on
listings the real Connections made: work nobody ticked under "Done", the next thing opening under a button just pressed, "Nothing needs
you" over overdue work, a box that lost its cursor while an answer was written, and a question asked twice."""

import copy
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from concierge.connections import Connections

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_found.js")


def thing(title, course, days, **more):
    at = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(days=days)
    return {"id": f"canvas:{title}:{course}", "source": "canvas", "title": title, "course": course, "due": at.strftime("%Y-%m-%dT%H:%M:%SZ"), "day": False, "kind": "assignment", "sort": "hand_in", "link": "", "state": "not_handed_in", **more}


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    whole = Connections(practice=True).connect("canvas", "own", {"address": "https://canvas.practice.example", "agreed": True})["listing"]
    feed = Connections(practice=True).connect("canvas", "feed", {"link": "https://canvas.practice.example/feeds/calendars/user_x.ics"})["listing"]
    passed = next(one for one in feed["due"]["items"] if one["sort"] == "hand_in" and one["title"] == "Lab report 3")
    passed["due"] = thing("x", "y", -2)["due"]

    calm = copy.deepcopy(whole)
    calm["due"]["items"] = [one for one in calm["due"]["items"] if one["state"] != "missing"]
    ungraded = copy.deepcopy(whole)
    ungraded["due"]["standing"] = []
    unmarked = copy.deepcopy(ungraded)
    for name in ("items", "undated", "rest"):
        for one in unmarked["due"][name]:
            for gone in ("graded", "posted", "score"):
                one.pop(gone, None)
    old = copy.deepcopy(whole)
    for one in old["due"]["items"]:  # one course's work is all weeks old, and one thing of it was never handed in
        if one["course"] == "ENGL 110":
            old["due"]["rest"].append({**one, "rest": True, "due": thing("x", "y", -30)["due"], "state": "missing" if one["title"] == "Essay draft" else "handed_in"})
    old["due"]["items"] = [one for one in old["due"]["items"] if one["course"] != "ENGL 110"]
    late = copy.deepcopy(whole)
    late["due"]["items"].append(thing("Put up late", "BIO 201", -1, first=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")))
    asked = next(one for one in whole["due"]["items"] if one["title"] == "Essay draft")

    root = tmp_path_factory.mktemp("found")
    play = root / "play.json"
    play.write_text(json.dumps({"whole": whole, "feed": feed, "passed": passed["id"], "calm": calm, "ungraded": ungraded, "unmarked": unmarked, "old": old, "only": "ENGL 110", "late": late, "asked": asked["id"], "now": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                "three": [thing("Homework 5", name, 2) for name in ("BIO 201", "MATH 240", "PHIL 101")], "lates": [thing("Homework 4", name, -2) for name in ("BIO 201", "MATH 240")]}), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_work_whose_date_passed_and_nobody_ticked_is_never_under_done(played):
    feed = played["feed"]
    assert feed["state"] == "" and "Date passed, not ticked1" in feed["groups"] and not [one for one in feed["groups"] if one.startswith("Done")]
    assert played["feed"]["says"]["BIO 201"] != "Nothing to do"
    (row,) = played["passedRow"]
    assert "Lab notebooks" in row  # it still says what part of the grade it is


def test_what_was_just_ticked_stays_open_until_another_is_chosen(played):
    ticked = played["ticked"]
    assert ticked["still"] == ticked["first"] and "Mark done" not in ticked["buttons"]  # a second press can't tick the next one
    assert ticked["after"] != ticked["first"]  # the filter pressed again shows what it holds


def test_home_never_says_nothing_needs_them_over_overdue_work(played):
    # (In the last minute of a day what was due that night is overdue too.)
    assert played["overdue"]["say"].startswith(("1 thing is overdue.", "2 things are overdue.")) and played["calm"].startswith("Nothing needs you.")


def test_the_way_to_make_every_courses_space_opens_and_a_course_with_only_lectures_can_have_one(played):
    each = played["each"]
    assert each["title"] == "A Space for each course" and each["said"] == []  # the press itself was once taken for a course's name
    assert each["lectures"] == {"title": "A Space for CHEM 142", "said": []} and each["then"] == "CHEM 142 has a Space already."


def test_a_place_that_shows_no_grade_is_not_said_to_be_unable_to(played):
    assert "Canvas shows no grade in your courses yet." in played["ungraded"] and not [one for one in played["ungraded"] if "doesn't tell Noir" in one]


    assert "Canvas shows no grade in your courses yet." in played["unmarked"] and "No grade has been read yet." not in played["unmarked"]


def test_settings_says_noir_only_reads_there_until_it_also_puts_an_answer_in_a_page(played):
    reads, fills = played["settings"]
    assert "Noir only reads there. It never hands anything in" in reads and "puts an answer in the hand-in page's box" not in reads
    assert "puts an answer in the hand-in page's box when you open it from here. It never hands anything in" in fills and "only reads there" not in fills


def test_code_and_a_table_in_an_answer_are_drawn_as_what_they_are(played):
    assert played["drawn"] == {"slanted": ["here"], "code": ["x**2"], "pre": ["for n in range(3):\n    print(n)"], "cells": ["a", "b", "1", "2"], "rows": 2}


def test_what_a_website_says_of_a_day_is_said_with_how_sure_that_is(played):
    said, unsure, dated = played["siteWords"]
    assert said == "The page says: “HW 3 due Fri”" and "can't tell its day from there any more" in unsure and "check there" in unsure
    assert dated == "Canvas gives it no date. Its course's website says: “HW 3 due Fri”"


def test_a_filter_asked_for_opens_on_what_it_holds(played):
    assert played["seeThem"] == [False, True]


def test_an_exam_whose_day_has_passed_is_not_said_to_be_due_was(played):
    assert "Due 10:00" in played["satToday"]
    assert "Due " in played["sat"] and "Due was" not in played["sat"] and "which has passed" in played["sat"]


def test_a_course_that_lacks_work_from_weeks_ago_says_so(played):
    assert played["old"]["says"]["ENGL 110"].startswith("1 not handed in")


def test_a_course_with_only_older_work_can_be_given_a_space_and_only_it_is_offered(played):
    old = played["old"]
    assert "ENGL 110" in old["missing"] and old["sheet"] == {"title": "A Space for ENGL 110", "rows": ["ENGL 110"], "yes": "Make the Space"}
    assert old["made"] == ["ENGL 110"] and old["again"] == "ENGL 110 has a Space already."


def test_something_put_up_after_its_date_says_when_that_was_once(played):
    (row,) = [one for one in played["late"] if "was due" in one]
    assert "due was" not in row


def test_until_the_places_answer_nothing_is_said_of_what_they_hold_and_they_are_asked_again(played):
    unread = played["unread"]
    assert unread["home"]["say"] == "Reading what is due…" and unread["page"] == "AssignmentsReading what is due…" and unread["then"] is True


def test_a_box_keeps_its_cursor_while_the_page_is_drawn_again(played):
    typing = played["typing"]
    assert typing["anew"] and typing["focused"] and typing["at"] == [4, 6, "forward"] and typing["words"] == "What does it"
    assert typing["composing"] and typing["afterwards"]  # a letter still being put together is never cut off
    assert typing["button"] and typing["none"]
    assert typing["unended"]  # a letter whose end was never told holds the page still no longer than its box is typed in
    assert typing["twin"] == [True, True]


def test_one_question_is_asked_once_and_what_is_typed_next_stays(played):
    twice = played["twice"]
    assert twice["asked"][0] == "What do I hand in?" and twice["bad"] == [] and twice["box"] == "And by when"
    assert twice["refused"] == {"bad": ["The built-in model isn't running."], "box": "And by when"}


def test_a_late_way_to_the_apps_side_brings_the_saved_workspace_with_it(played):
    start = played["start"]
    assert start["early"] is False and start["gone"] == {"ready": True, "kept": False}  # inside the app it waits ten seconds, then goes on
    assert start["late"] == {"kept": True, "spaces": 1} and start["preview"] is True


def test_a_saved_workspace_that_is_not_as_it_should_be_still_opens(played):
    start = played["start"]
    assert start["odd"] == {"ready": True, "spaces": 1} and start["none"] == {"ready": True, "kept": False, "why": "Noir couldn't read your saved work. Close Noir and open it again.", "saved": 0}
    assert start["shut"] == "Another program has it."


def test_each_save_has_its_number_and_a_refused_one_is_known_until_one_works(played):
    save = played["save"]
    assert save["while"] == save["after"] == [[1, 1], [2, 2], [3, 3]] and save["refused"] is True and save["then"] is False
    assert save["anew"][0] > 1000


def test_what_can_not_be_kept_is_said_on_home_and_in_the_side_list(played):
    assert played["shut"] == {"notice": ["Another program has Noir's saved work open."], "foot": True}
    assert played["full"] == {"notice": ["Your last changes couldn't be saved on this computer. Noir tries again at your next one."], "foot": True, "after": 0}


def test_a_draft_on_a_plan_needs_no_model_on_this_computer(played):
    assert played["noModel"]["here"] is False and played["noModel"]["draft"] is True and played["noModel"]["task"] == {"ok": False, "why": "Ollama isn't running."}


def test_a_name_three_courses_share_is_said_with_its_course(played):
    week = played["week"]
    assert "Homework 5 in BIO 201 is due " in week["three"] and "Homework 5 in PHIL 101" in week["three"]
    assert "Midterm 1 in BIO 201 is on " in week["sat"] and "Midterm 1 in MATH 240" in week["sat"]
    assert "Homework 4 in BIO 201 and Homework 4 in MATH 240 are overdue." in week["late"] and " in BIO 201" not in week["one"]
