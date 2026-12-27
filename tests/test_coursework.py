"""What the Assignments page rests on, on the engine's side: what sort of thing a course site lists, told from
its name and put right by the user; a grade a place says was posted, and when Noir first saw it; the things a
place lists with no date; and a course's lectures kept up with at a place that hands them over.

Gradescope, Canvas and Panopto are played by the stand-ins of their own tests. Nothing here reaches a real place,
and no model is asked anything.
"""

from __future__ import annotations

import json
import threading
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import requests

from concierge.connections import (
    KEPT_GONE_DAYS,
    CANT_FOLLOW, CATALOG, GATHER_MOST, GRADE_DAYS, NOT_A_SORT, NOT_CONNECTED, NOT_FOLLOWED, NOT_LISTED, PICK_A_GROUP, WHICH_COURSE, Connections, MemoryKeys, canvas, gradescope, panopto, sorts,
)
from concierge.connections.shape import HANDED_IN, NOT_HANDED_IN, moment
from tests.test_connections import BASE as SCHOOL, ROWS, TOKEN, School, at
from tests.test_connections import row as planned
from tests.test_gradescope_check import BIO, MATH, NOW, Home, Site, canvas_state, course_page, on_canvas, reading, row, stamp
from tests.test_panopto import CLIENT_SECRET, CODE, GUEST, L8, L9, SRT, Panopto, lecture, port, until  # noqa: F401  (port is a fixture)
from tests.test_panopto import Home as Lectures
from tests.test_panopto import Reply as Told


def by_title(things: list[dict]) -> dict:
    return {one["title"]: one for one in things}


def undated(home: Home) -> list[dict]:
    return home.here.listing()["due"]["undated"]


# ---------------------------------------------------------------- what sort of thing a name says it is


WORK = ["Homework 3", "HW 7: Eigenvalues", "Problem Set 4", "PS2 (written)", "Lab 5 Report", "Programming Assignment 2", "PA3 - Heaps", "Project Milestone 1", "Final Project Report",
        "Essay 2 Draft", "Reading Response 6", "Worksheet 9", "Pre-lab questions 4", "Design Doc", "Checkpoint 2 code", "Final Paper", "Final Project Presentation Slides",
        "Midterm Review Worksheet", "Exam Wrapper Reflection", "Quiz Corrections 2", "Write unit tests for the parser", "과제 3", "실습 보고서 2", "숙제 5", "기말 보고서", "Field notes", "Practice Midterm", "Mock final exam", "Sample Midterm 2", "Pre-test 3", "Pre test: vectors", "Pretest 7", "모의 시험 2"]
EXAMS = ["Midterm 1", "Midterm 2", "Final Exam", "Final", "Final (Makeup)", "Exam 2", "Midterm Exam - Version B", "MT1", "Test 3",
         "Lab Practical", "Prelim 1", "Finals", "중간고사", "기말고사", "기말 시험", "Midterm quiz"]
QUIZZES = ["Quiz 5", "Quiz 3 (in section)", "Weekly Quiz 11", "Quizzes 1-3", "퀴즈 4"]  # sat, and no exam (the user, 26 December 2026)
OTHERS = ["Midterm 1 Regrade Requests", "Attendance Week 4", "Course Survey", "Participation", "Syllabus Acknowledgement", "Academic Integrity Form", "Lecture 12 check-in",
          "Team Formation", "Extra Credit Poll", "Office Hours Sign-up", "출석 확인", "강의 평가 설문"]


def test_a_name_says_whether_a_thing_is_work_to_hand_in_an_exam_or_something_else():
    assert [name for name in WORK if sorts.sort_of(name, "assignment") != sorts.TO_HAND_IN] == []
    assert [name for name in EXAMS if sorts.sort_of(name, "assignment") != sorts.EXAM] == []
    assert [name for name in QUIZZES if sorts.sort_of(name, "assignment") != sorts.QUIZ] == [] and sorts.sort_of("Quiz 5", "event") == sorts.QUIZ
    assert [name for name in OTHERS if sorts.sort_of(name, "assignment") != sorts.OTHER] == []
    # A name no word places is work to hand in, and so is one that isn't words at all; nothing here raises.
    assert sorts.sort_of("Zeta 4", "") == sorts.TO_HAND_IN and sorts.sort_of(None) == sorts.TO_HAND_IN and sorts.sort_of(7, "assignment") == sorts.TO_HAND_IN
    assert sorts.CHOICES == (sorts.TO_HAND_IN, sorts.EXAM, sorts.QUIZ, sorts.OTHER)
    # A name typed with its marks apart (as a Mac writes Korean in a file's name) is the same name.
    apart = unicodedata.normalize("NFD", "중간고사")
    assert apart != "중간고사" and sorts.sort_of(apart, "assignment") == sorts.EXAM and sorts.sort_of(unicodedata.normalize("NFD", "출석 확인"), "assignment") == sorts.OTHER


def test_a_places_word_quiz_settles_nothing_and_a_calendar_event_is_an_exam_only_when_its_name_says_one_is_sat():
    # A course site files a pretest, a warm-up and a problem set as a quiz when they are answered in its quiz tool. Until 26 December 2026
    # that word made each an exam. How such a thing is taken is its syllabus's to say (tests/test_taken.py).
    assert sorts.sort_of("Week 6 check", "quiz") == sorts.TO_HAND_IN and sorts.sort_of("Problem Set 4", "quiz") == sorts.TO_HAND_IN and sorts.sort_of("Quiz 5", "quiz") == sorts.QUIZ
    assert [sorts.sort_of("Tut 12 Pretest", "quiz", taken=how) for how in ("homework", "quiz", "exam")] == [sorts.TO_HAND_IN, sorts.QUIZ, sorts.EXAM]
    assert sorts.sort_of("Week 7 sheet", nothing=True, taken="quiz") == sorts.QUIZ and sorts.sort_of("Chapter 3", "", "Quizzes") == sorts.QUIZ  # with nothing handed in for it, and by the part it is in
    assert sorts.sort_of("Pretest 7", "quiz", nothing=True, taken="homework") == sorts.OTHER  # nothing is handed in for it there: never work to hand in
    assert sorts.sort_of("Attendance quiz survey", "quiz", taken="exam") == sorts.OTHER  # a roll call, whatever it is filed as
    events = {"Lecture": sorts.EVENT, "Office hours": sorts.EVENT, "Midterm 2": sorts.EXAM, "Final Exam": sorts.EXAM, "Midterm review session": sorts.EVENT, "Quiz section": sorts.EVENT,
              "Exam prep Q&A": sorts.EVENT, "Final exam review lecture": sorts.EVENT, "중간고사": sorts.EXAM, "중간고사 복습": sorts.EVENT, "Project demo day": sorts.EVENT}
    assert {name: sorts.sort_of(name, "event") for name in events} == events


# ---------------------------------------------------------------- Gradescope: a grade posted, and the rows with no date


def test_a_score_or_the_word_says_a_grade_was_posted_and_the_rows_with_no_date_are_read_apart():
    page = course_page(*BIO, row("Essay 1", stamp(-3), "Graded", link="/courses/101/assignments/7/submissions/9"), row("Midterm 1", None, "41.5 / 50.0", link="/courses/101/assignments/8/submissions/3"),
                       row("Late essay", stamp(-4), "Late Submission"))
    read = gradescope.assignments_in(page, NOW)
    assert [name for name, _, _ in read["rows"]] == ["Lab report 3", "Pre-lab questions 4", "Field notes", "Quiz 5", "Essay 1", "Late essay"]
    # The score its row shows, tidied to two numbers; only "true" where the status has just the word; handed in and not graded is neither.
    assert read["scored"] == [False, False, False, "8 / 10", True, False]
    assert read["loose"] == [("Reading for week 9", NOT_HANDED_IN, False), ("Midterm 1", HANDED_IN, "41.5 / 50")] and read["left"] == 2


def test_a_check_lists_what_has_no_date_apart_and_keeps_the_score_each_row_shows(tmp_path):
    site = Site()
    site.pages["/courses/101"] = course_page(*BIO, row("Midterm 1", None, "41.5 / 50.0", link="/courses/101/assignments/8/submissions/3"), row("Midterm 1", None, "No Submission"))
    read = reading(site)
    assert by_title(read["items"])["Quiz 5"]["graded"] is True and "graded" not in by_title(read["items"])["Field notes"]
    # The user's word of 22 December 2026: Noir may read their scores. A score is the row's own two numbers, on a graded thing only.
    assert by_title(read["items"])["Quiz 5"]["score"] == "8 / 10" and "score" not in by_title(read["items"])["Field notes"]
    assert [one.get("score", "") for one in read["loose"]] == ["", "41.5 / 50", ""]
    assert [(one["id"], one["due"], one["day"], one.get("graded", False), one["own"]) for one in read["loose"]] == [
        ("gradescope:bio201:reading for week 9:nodate", "", False, False, "101"), ("gradescope:bio201:midterm 1:nodate", "", False, True, "101"),
        ("gradescope:bio201:midterm 1:nodate:2", "", False, False, "101")]
    home = Home(tmp_path, site=site)
    home.sign_in()
    listed = home.here.listing()["due"]
    assert by_title(listed["items"])["Quiz 5"]["score"] == "8 / 10" and [one.get("score", "") for one in listed["undated"] if one["title"] == "Midterm 1"] == ["41.5 / 50", ""]
    for said in (json.dumps(read), json.dumps(listed), home.on_disk()):
        assert "50.0" not in said and "/submissions/" not in said  # as two tidied numbers, and never the way to the submission


def test_a_score_is_only_ever_two_numbers_and_only_on_a_graded_thing():
    from concierge.connections.shape import item, score_text
    assert [score_text(text) for text in ("41.5 / 50.0", "9.0/10.0", " 18 / 20 ", "-2 / 10", "0 / 5")] == ["41.5 / 50", "9 / 10", "18 / 20", "-2 / 10", "0 / 5"]
    assert [score_text(text) for text in ("A-", "18", "18 / twenty", "<b>18</b> / 20", "18 / 20 points", "", None, "1234567 / 10")] == [""] * 8
    assert item("gradescope", "x", "Quiz", None, graded=True, score="18.0 / 20.0")["score"] == "18 / 20"
    assert "score" not in item("gradescope", "x", "Quiz", None, graded=False, score="18 / 20")  # no grade posted, no score
    assert "score" not in item("gradescope", "x", "Quiz", None, graded=True, score="see me")


def test_a_row_of_two_places_shows_the_score_of_the_place_that_graded_it(tmp_path):
    # Canvas's calendar lists Quiz 5 too, and can't tell a grade: the one row both make has Gradescope's score.
    home = Home(tmp_path, state=canvas_state(on_canvas("Quiz 5", 3)))  # the day Gradescope has it due
    home.sign_in()
    assert home.here.goes("gradescope", "101", "BIO 201")["ok"] is True
    row = by_title(home.due())["Quiz 5"]
    assert row["source"] == "canvas" and row["graded"] is True and row["graded_at"] == "gradescope" and row["score"] == "8 / 10"
    kept = json.loads(home.on_disk())
    assert any(one.get("score") == "8 / 10" for one in kept["connections"]["gradescope"]["items"])
    # A file changed by hand: a score that is no words stops no listing, and the thing is passed over.
    for one in kept["connections"]["gradescope"]["items"]:
        if one["title"] == "Quiz 5":
            one["score"] = ["8", "10"]
    home.path.write_text(json.dumps(kept), encoding="utf-8")
    again = Connections(home.path, home.keys, home.site.get, lambda: home.now)
    assert not by_title(again.listing()["due"]["items"])["Quiz 5"].get("graded")  # Canvas's row is left, with no grade to tell


def test_what_is_graded_at_the_first_read_is_no_news_and_a_thing_with_no_date_is_never_on_the_list_of_what_is_due(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    quiz = by_title(home.due())["Quiz 5"]
    assert quiz["graded"] is True and quiz["posted"] == "" and quiz["state"] == HANDED_IN and quiz["sort"] == "quiz"
    # A thing Gradescope lists with no date is one the instructor put up: nothing is handed in for it, so it is never work to hand in (23 December 2026).
    assert [(one["title"], one["course"], one["due"], one["sort"], one["first"], one.get("nothing")) for one in undated(home)] == [("Reading for week 9", "BIO 201", "", "other", "", True)]
    assert "Reading for week 9" not in by_title(home.due()) and all(one["due"] for one in home.due())
    kept = json.loads(home.on_disk())["connections"]["gradescope"]
    assert kept["grades"] is True and [one["title"] for one in kept["loose"]] == ["Reading for week 9"]
    assert all("sort" not in one and "sorted" not in one for one in [*kept["items"], *kept["loose"]])  # worked out at each listing, never kept


def test_a_grade_posted_since_the_last_check_is_marked_with_when_noir_first_saw_it_and_keeps_that(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.site.pages["/courses/102"] = course_page(row("Problem set 9", stamp(0), "9.5 / 10.0", link="/courses/102/assignments/1/submissions/4"), MATH[1])
    home.later(3)
    home.here.check()
    seen = moment(home.now)
    mine = by_title(home.due())
    assert (mine["Problem set 9"]["graded"], mine["Problem set 9"]["posted"], mine["Problem set 9"]["state"]) == (True, seen, HANDED_IN)
    assert mine["Quiz 5"]["posted"] == ""  # graded before Noir ever looked: still no news
    home.later(3)
    home.here.check()
    assert by_title(home.due())["Problem set 9"]["posted"] == seen  # when it was first seen, not when it was last
    # Taken down again and put back: it is news again from when it came back.
    home.site.pages["/courses/102"] = course_page(*MATH)
    home.later(3)
    home.here.check()
    assert "graded" not in by_title(home.due())["Problem set 9"] and "posted" not in by_title(home.due())["Problem set 9"]


def test_an_exam_whose_scores_are_put_up_with_no_date_is_told_as_a_grade_posted_under_the_users_own_course(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Lab report 3", -2, course="Biology 201")))
    home.sign_in()
    home.here.goes("gradescope", "101", "Biology 201", "canvas")
    home.site.pages["/courses/101"] = course_page(*BIO, row("Midterm 1", None, "41.5 / 50.0", link="/courses/101/assignments/8/submissions/3"))
    home.later(3)
    home.here.check()
    exam = by_title(undated(home))["Midterm 1"]
    assert (exam["course"], exam["of"], exam["sort"], exam["graded"], exam["posted"], exam["first"], exam["link"]) == ("Biology 201", "canvas", "exam", True, moment(home.now), moment(home.now), f"{gradescope.SITE}/courses/101")
    assert by_title(undated(home))["Reading for week 9"]["first"] == ""  # there from the start
    assert "ticks" not in exam  # nothing to tick: it is not on the list of what is due


def test_the_first_check_by_a_build_that_looks_for_grades_tells_none_of_a_terms_old_ones_as_news(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    kept = json.loads(home.on_disk())
    place = kept["connections"]["gradescope"]
    place.pop("grades"), place.pop("loose")  # as the build before kept it: no grade looked for, nothing listed without a date
    for one in place["items"]:
        one.pop("graded", None), one.pop("posted", None)
    home.path.write_text(json.dumps(kept), encoding="utf-8")
    again = Home(tmp_path, site=home.site, keys=home.keys)
    again.later(3)
    again.here.check()
    assert by_title(again.due())["Quiz 5"]["graded"] is True and by_title(again.due())["Quiz 5"]["posted"] == ""
    assert [(one["title"], one["first"]) for one in undated(again)] == [("Reading for week 9", "")]
    again.site.pages["/courses/102"] = course_page(row("Problem set 9", stamp(0), "Graded"), MATH[1])
    again.later(3)
    again.here.check()
    assert by_title(again.due())["Problem set 9"]["posted"] == moment(again.now)  # from then on, a grade is news


def test_a_course_whose_page_cant_be_read_keeps_its_things_with_no_date_and_signing_in_again_tells_nothing_twice(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.site.pages["/courses/101"] = "<html><body><a href='/logout'>Log Out</a><p>Something else is here today.</p></body></html>"
    home.later(3)
    home.here.check()
    assert [one["title"] for one in undated(home)] == ["Reading for week 9"] and next(one for one in home.card()["courses"] if one["id"] == "101")["unread"] is True
    home.site.pages["/courses/101"] = course_page(*BIO)
    home.sign_in()  # again, the same way: what was read stays, so nothing already seen is news
    home.later(3)
    home.here.check()
    assert by_title(home.due())["Quiz 5"]["posted"] == "" and [(one["title"], one["first"]) for one in undated(home)] == [("Reading for week 9", "")]
    assert json.loads(home.on_disk())["connections"]["gradescope"]["grades"] is True
    # A grade put up while Noir was signed out is news at the read that signing in again makes: Noir had looked for grades before.
    home.site.pages["/courses/102"] = course_page(row("Problem set 9", stamp(0), "9.5 / 10.0", link="/courses/102/assignments/1/submissions/4"), MATH[1])
    home.later(3)
    home.sign_in()
    assert by_title(home.due())["Problem set 9"]["posted"] == moment(home.now) and by_title(home.due())["Quiz 5"]["posted"] == ""


def test_a_row_two_places_list_carries_the_grade_the_place_that_knows_of_it_told(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Quiz 5", 3), on_canvas("Problem set 9", 0, course="MATH 240")))
    home.sign_in()
    home.site.pages["/courses/102"] = course_page(row("Problem set 9", stamp(0), "9.0 / 10.0"), MATH[1])
    home.later(3)
    home.here.check()
    mine = by_title(home.due())
    assert mine["Quiz 5"]["source"] == "canvas" and mine["Quiz 5"]["graded"] is True and mine["Quiz 5"].get("posted", "") == ""
    assert mine["Problem set 9"]["source"] == "canvas" and mine["Problem set 9"]["graded"] is True and mine["Problem set 9"]["posted"] == moment(home.now)


def test_canvas_says_a_grade_was_posted_too_and_only_one_posted_after_the_first_read_is_news(tmp_path):
    clock = [NOW]
    school = School(rows=list(ROWS))
    here = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=school, now=lambda: clock[0])
    assert here.connect("canvas", "token", {"address": SCHOOL, "token": TOKEN})["ok"] is True
    mine = by_title(here.listing()["due"]["items"])
    assert mine["Lab report 3"]["graded"] is True and mine["Lab report 3"]["posted"] == "" and "graded" not in mine["Problem set 9"]
    assert mine["Quiz 6"]["sort"] == "quiz" and mine["Review session"]["sort"] == "event" and mine["Field trip form"]["sort"] == "hand_in"
    school.rows[1] = planned(2, 2, "Problem set 9", at(0, 23), {"submitted": True, "graded": True})
    clock[0] = NOW + timedelta(hours=3)
    here.check()
    mine = by_title(here.listing()["due"]["items"])
    assert mine["Problem set 9"]["posted"] == moment(clock[0]) and mine["Lab report 3"]["posted"] == ""
    assert json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["connections"]["canvas"]["grades"] is True


# ---------------------------------------------------------------- the user's own word for what sort a thing is


def test_the_user_can_say_what_sort_of_thing_one_is_and_take_it_back(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    prelab = by_title(home.due())["Pre-lab questions 4"]
    assert prelab["sort"] == "hand_in" and "sorted" not in prelab
    done = home.here.sort_as(prelab["id"], "exam")
    assert done["ok"] is True and by_title(done["listing"]["due"]["items"])["Pre-lab questions 4"]["sort"] == "exam" and by_title(home.due())["Pre-lab questions 4"]["sorted"] is True
    assert json.loads(home.on_disk())["marks"]["sorts"] == {prelab["id"]: "exam"}
    home.later(3)
    home.here.check()
    assert by_title(home.due())["Pre-lab questions 4"]["sort"] == "exam"  # it stays while the thing is listed
    reading_ = undated(home)[0]
    assert home.here.sort_as(reading_["id"], "other")["ok"] is True and undated(home)[0]["sort"] == "other"  # one with no date, too
    assert home.here.sort_as(prelab["id"], "")["ok"] is True and by_title(home.due())["Pre-lab questions 4"]["sort"] == "hand_in" and "sorted" not in by_title(home.due())["Pre-lab questions 4"]
    assert home.here.sort_as(reading_["id"], "")["ok"] is True and "marks" not in json.loads(home.on_disk())  # with none chosen, the file is as it always was
    # With something else chosen and no sort, the file says nothing of sorts: a file an earlier build reads is as it was.
    assert home.here.mark(prelab["id"], True)["ok"] is True and sorted(json.loads(home.on_disk())["marks"]) == ["done", "hidden", "kept"]


def test_only_a_listed_thing_can_be_sorted_only_as_a_sort_there_is_and_only_a_calendar_event_as_one(tmp_path):
    event = {**on_canvas("Midterm 2", 5, ident="feed:event-calendar-event-9"), "kind": "event"}
    home = Home(tmp_path, state=canvas_state(event))
    home.sign_in()
    prelab = by_title(home.due())["Pre-lab questions 4"]
    assert home.here.sort_as("gradescope:nothing:like it", "exam")["why"] == NOT_LISTED and home.here.sort_as("", "exam")["why"] == NOT_LISTED
    for wrong in ("homework", "EXAM", "event", 7, ["exam"], {"sort": "exam"}):
        assert home.here.sort_as(prelab["id"], wrong)["why"] == NOT_A_SORT
    assert by_title(home.due())["Pre-lab questions 4"].get("sorted") is None  # and none of them was kept
    assert by_title(home.due())["Midterm 2"]["sort"] == "exam"  # by its name, though it came as a calendar event
    assert home.here.sort_as(event["id"], "event")["ok"] is True and by_title(home.due())["Midterm 2"]["sort"] == "event" and by_title(home.due())["Midterm 2"]["sorted"] is True
    # A word kept for a thing that is no calendar event is never read as "event", whatever a file changed by hand says.
    kept = json.loads(home.on_disk())
    kept["marks"]["sorts"] = {prelab["id"]: "event", event["id"]: "event", "x": "nonsense", "y": 4}
    home.path.write_text(json.dumps(kept), encoding="utf-8")
    again = Home(tmp_path, site=home.site, keys=home.keys)
    assert again.here._marks["sorts"] == {prelab["id"]: "event", event["id"]: "event"}
    assert by_title(again.due())["Pre-lab questions 4"]["sort"] == "hand_in" and "sorted" not in by_title(again.due())["Pre-lab questions 4"] and by_title(again.due())["Midterm 2"]["sort"] == "event"


def test_the_users_word_is_the_rows_under_either_places_id_and_goes_when_the_thing_is_no_longer_listed(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Lab report 3", -2)))
    home.sign_in()
    lab = by_title(home.due())["Lab report 3"]
    assert lab["source"] == "canvas" and lab["merged"] == ["gradescope:bio201:lab report 3"]
    assert home.here.sort_as(lab["id"], "other")["ok"] is True and set(home.here._marks["sorts"]) == {lab["id"], "gradescope:bio201:lab report 3"}
    home.here.disconnect("canvas")
    alone = by_title(home.due())["Lab report 3"]
    assert alone["source"] == "gradescope" and alone["sort"] == "other" and set(home.here._marks["sorts"]) == {"gradescope:bio201:lab report 3"}  # Canvas's went with Canvas
    home.site.pages["/courses/101"] = course_page(*BIO[1:])  # taken down at Gradescope
    home.later(3)
    home.here.check()
    assert set(home.here._marks["sorts"]) == {"gradescope:bio201:lab report 3"}  # one check without it is no reason to forget their word
    home.later(24 * (KEPT_GONE_DAYS + 1))
    home.here.check()
    assert home.here._marks["sorts"] == {} and "marks" not in json.loads(home.on_disk())


def test_a_things_sort_follows_it_when_its_id_moves_and_a_file_changed_by_hand_stops_nothing(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    prelab = by_title(home.due())["Pre-lab questions 4"]
    home.here.sort_as(prelab["id"], "exam")
    home.site.terms = [("Fall 2026", [("101", "BIOL 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra")])]  # the course renamed: every id of it moves
    home.later(3)
    home.here.check()
    moved = by_title(home.due())["Pre-lab questions 4"]
    assert moved["id"] != prelab["id"] and moved["sort"] == "exam" and moved["sorted"] is True
    kept = json.loads(home.on_disk())
    kept["connections"]["gradescope"]["loose"] = [7, "x", {"id": 3}, {**kept["connections"]["gradescope"]["loose"][0], "graded": "yes"}, {**kept["connections"]["gradescope"]["loose"][0], "due": "2026-12-25"},
                                                  {**kept["connections"]["gradescope"]["loose"][0], "source": "canvas"}, {**kept["connections"]["gradescope"]["loose"][0], "sort": "exam", "sorted": True}]
    kept["connections"]["gradescope"]["items"][0]["graded"] = "yes"
    kept["marks"]["sorts"] = "nonsense"
    home.path.write_text(json.dumps(kept), encoding="utf-8")
    again = Home(tmp_path, site=home.site, keys=home.keys)
    listed = again.here.listing()["due"]
    assert [(one["title"], one["sort"], one.get("sorted")) for one in listed["undated"]] == [("Reading for week 9", "other", None)]  # what a listing works out is never read back
    assert len(listed["items"]) == len(home.due()) - 1 and again.here._marks["sorts"] == {}


def test_a_place_that_is_gone_takes_its_things_with_no_date_and_the_words_for_them(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.here.sort_as(undated(home)[0]["id"], "other")
    home.here.disconnect("gradescope")
    assert undated(home) == [] and home.here._marks["sorts"] == {}


def test_the_practice_gradescope_shows_a_grade_and_an_exam_with_no_date_and_the_bridge_passes_the_users_word_on(tmp_path, monkeypatch):
    from concierge.ui.workspace import Bridge
    from concierge.ui.workspace.saved import SavedWorkspace

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    here = Connections(practice=True)
    assert here.connect("gradescope", "check", {"agreed": True})["ok"] is True
    bridge = Bridge(SavedWorkspace(None), connections=here)
    exam = bridge.connections()["due"]["undated"][0]
    assert (exam["title"], exam["sort"], exam["graded"]) == ("Midterm 1", "exam", True) and exam["posted"]  # shown as just posted, in a practice run only
    assert bridge.sort_thing(exam["id"], "other")["listing"]["due"]["undated"][0]["sort"] == "other" and bridge.sort_thing(exam["id"], "nonsense")["why"] == NOT_A_SORT
    assert list(tmp_path.iterdir()) == []


# ---------------------------------------------------------------- a course's lectures, kept up with


FOLDER, OTHER_FOLDER = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
L7, L6 = "77777777-7777-4777-8777-777777777777", "66666666-6666-4666-8666-666666666666"


# What Panopto's own description (read 24 December 2026) lets each list be sorted by. Asked by anything else, it refuses: the
# folder's list was asked by "Date" until then, which every stand-in here took.
SORTS = {"sessions": ("Name", "CreatedDate", "Relevance", "UpdatedDate"), "children": ("Name",), "search": ("Name", "Relevance")}


class Folders(Panopto):
    """The tests' made-up Panopto, with its lectures in folders it can list: one folder holds a lecture the user never watched.
    Its folders can be searched for by name (`names`) and can hold folders of their own (`inside`)."""

    def __init__(self, **more):
        super().__init__(**more)
        for one in self.lectures.values():
            one["FolderDetails"] = {"Id": FOLDER.upper(), "Name": "CIVE 310"}
        self.lectures[L7] = dict(lecture(L7, "Lecture 7: Demand", 49, 6), FolderDetails={"Id": FOLDER, "Name": "CIVE 310"})
        self.folders = {FOLDER: [L9, L8, L7, GUEST]}
        self.names, self.above, self.inside = {FOLDER: "CIVE 310"}, {}, {}
        self.shut = set()  # folders it won't list for this account
        self.searchable = True

    def __call__(self, method, url, headers=None, params=None, data=None, cookies=None):
        there = urlsplit(url)
        parts = there.path.split("/")
        if f"{there.scheme}://{there.netloc}" == self.base and parts[:5] == ["", "Panopto", "api", "v1", "folders"] and parts[-1] in SORTS and self.instead is None:
            self.asked.append({"method": method, "url": url, "headers": dict(headers or {}), "params": dict(params or {}), "data": {}, "cookies": {}})
            if (headers or {}).get("Authorization", "")[7:] not in self.good:
                return Told({"Error": {"Message": "Unauthorized"}}, 401)
            if (params or {}).get("sortField", "Name") not in SORTS[parts[-1]] or (params or {}).get("sortOrder", "Asc") not in ("Asc", "Desc"):
                return Told({"Message": "The request is invalid."}, 400)
            line = lambda ident: {"Id": ident.upper(), "Name": self.names.get(ident, ""), "ParentFolder": {"Id": "above", "Name": self.above[ident]} if ident in self.above else None}
            if parts[-1] == "search":
                words = str((params or {}).get("searchQuery") or "").casefold().split()
                return Told({"Results": [line(ident) for ident, name in self.names.items() if words and all(word in name.casefold() for word in words)]}) if self.searchable else Told({}, 403)
            if parts[-1] == "children":
                return Told({"Results": [line(ident) for ident in self.inside.get(parts[5], [])] if not (params or {}).get("pageNumber") else []})
            if parts[5] in self.shut or parts[5] not in self.folders:
                return Told({}, 403 if parts[5] in self.shut else 404)
            return Told({"Results": [self.lectures[one] for one in self.folders[parts[5]]] if not (params or {}).get("pageNumber") else []})
        return super().__call__(method, url, headers, params, data, cookies)


@pytest.fixture
def lectures(tmp_path, port):  # noqa: F811
    made = Lectures(tmp_path, door=Folders())
    made.sign_in(port)
    yield made
    made.places.stop()


def followed(home) -> dict:
    return home.state()["follows"][0]


def course_files(home) -> list[str]:
    folder = home.path.parent / "fetched" / "panopto" / "CIVE 310"
    return sorted(one.name for one in folder.iterdir()) if folder.is_dir() else []


def day_of(ident, door) -> str:
    """The day a lecture was, on this computer's own clock: what its file is named by."""
    return datetime.fromisoformat(door.lectures[ident]["StartTime"].replace("Z", "+00:00")).astimezone().date().isoformat()


def test_a_place_says_which_groups_its_things_are_kept_in_and_what_keeping_up_with_a_course_reads(lectures):
    place = next(one for one in lectures.places.listing()["connections"] if one["key"] == "panopto")
    assert place["gives"]["grouped"] == "Panopto folder" and "every lecture in the folders you choose" in place["gives"]["follows"] and "Nothing in Panopto is changed" in place["gives"]["follows"]
    assert "follows" not in place["state"]  # nothing is kept up with until the user says so
    assert lectures.places.groups("panopto") == {"ok": True, "groups": [{"id": FOLDER, "name": "CIVE 310", "count": 3}]}  # the folders of what was watched
    lectures.door.lectures[GUEST].pop("FolderDetails")  # a lecture Panopto names no folder for is in none: no nameless folder is offered
    assert lectures.places.groups("panopto") == {"ok": True, "groups": [{"id": FOLDER, "name": "CIVE 310", "count": 2}]}
    # What the way in reads is said as it is: each course's own folder, by itself, and the watched list only when it is asked for.
    assert "Your courses' own folders" in CATALOG["panopto"].way("client").reads and "when you ask for it" in CATALOG["panopto"].way("client").reads
    assert CATALOG["canvas"].within is None and CATALOG["gradescope"].groups is None and "grouped" not in next(one for one in lectures.places.listing()["connections"] if one["key"] == "canvas")["gives"]


def test_nothing_is_kept_up_with_without_a_course_a_group_a_connected_place_and_a_folder_to_keep_it_in(lectures, tmp_path, monkeypatch):
    places = lectures.places
    asked = len(lectures.door.asked)
    assert places.follow("panopto", "  ", [{"id": FOLDER, "name": "CIVE 310"}], now=False) == {"ok": False, "why": WHICH_COURSE}
    for nothing in ([], None, "x", [{"name": "no id"}], [{"id": 7}], [{"id": ""}]):
        assert places.follow("panopto", "CIVE 310", nothing, now=False) == {"ok": False, "why": PICK_A_GROUP.format(grouped="Panopto folder")}
    assert places.follow("canvas", "CIVE 310", [{"id": FOLDER}], now=False)["why"] == NOT_CONNECTED.format(name="Canvas")
    assert places.follow("nowhere", "CIVE 310", [{"id": FOLDER}], now=False)["ok"] is False
    assert places.unfollow("panopto", "CIVE 310")["why"] == NOT_FOLLOWED.format(name="Panopto")
    assert len(lectures.door.asked) == asked and "follows" not in lectures.state() and not (lectures.path.parent / "fetched").exists()
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "practice"))
    practice = Connections(practice=True)
    assert practice.connect("panopto", "client", {"address": "school.panopto.test", "client": "x", "secret": "y"})["ok"] is True
    assert practice.groups("panopto")["groups"][0]["count"] == 3
    # A practice run keeps up with a course in memory alone: there is no folder of it, and no file.
    done = practice.follow("panopto", "A made-up course", practice.groups("panopto")["groups"], now=False)
    assert done["ok"] is True and done["folder"] == "" and [one["count"] for one in next(one for one in done["listing"]["connections"] if one["key"] == "panopto")["state"]["follows"]] == [2]
    assert not (tmp_path / "practice").exists()
    school = Connections(path=tmp_path / "c" / "connections.json", keys=MemoryKeys(), get=School())
    assert school.connect("canvas", "token", {"address": SCHOOL, "token": TOKEN})["ok"] is True
    assert school.follow("canvas", "BIO 201", [{"id": "1"}], now=False) == {"ok": False, "why": CANT_FOLLOW.format(name="Canvas")}


def test_every_lecture_in_the_chosen_folder_is_fetched_once_into_the_courses_own_folder_watched_or_not(lectures):
    places, door = lectures.places, lectures.door
    done = places.follow("panopto", "CIVE  310", [{"id": FOLDER, "name": "CIVE 310"}, {"id": FOLDER, "name": "twice"}], now=False)
    folder = lectures.path.parent / "fetched" / "panopto" / "CIVE 310"
    assert done["ok"] is True and Path(done["folder"]) == folder and folder.is_dir() and course_files(lectures) == []
    assert followed(lectures) == {"course": "CIVE 310", "groups": ["CIVE 310"], "count": 0, "none": 0, "checked": "", "error": "", "partly": False, "left": 0, "folder": str(folder), "busy": False, "auto": False, "fresh": []}
    # One just after midnight in UTC and one just before: on any clock but UTC's own, one of them was another day here,
    # and a file is named by the day it was here.
    door.lectures[L7]["StartTime"], door.lectures[L8]["StartTime"] = "2026-12-14T00:30:00.000Z", "2026-12-16T23:30:00.000Z"
    places.gather()
    names = [f"{day_of(L7, door)} Lecture 7 Demand.srt", f"{day_of(L8, door)} Lecture 8 Pumps head loss.srt", f"{day_of(L9, door)} Lecture 9 Water supply networks.srt"]
    assert course_files(lectures) == sorted(names)  # each under its day and its name
    assert all((folder / name).read_bytes().decode("utf-8") == SRT.lstrip("\ufeff") for name in course_files(lectures))  # as Panopto gave them, times and all
    told = followed(lectures)
    assert (told["count"], told["none"], told["partly"], told["left"], told["error"], told["checked"]) == (3, 1, False, 0, "", moment(lectures.now))  # the guest talk has no captions
    kept = json.loads(lectures.file())["connections"]["panopto"]["follows"]["cive310"]
    assert set(kept["got"]) == {L9, L8, L7} and set(kept["none"]) == {GUEST} and all(one["file"] in course_files(lectures) and one["words"] > 0 for one in kept["got"].values())
    assert CLIENT_SECRET not in lectures.file() and "made-up-pass" not in lectures.file()
    # Looked again: the folder is listed, and nothing that was fetched or found empty is asked for again.
    before = len(door.calls("/api/v1/sessions/"))
    places.gather()
    assert len(door.calls("/api/v1/sessions/")) == before and len(course_files(lectures)) == 3
    assert all(one["method"] == "GET" for one in door.asked if "/oauth2/" not in one["url"])  # nothing in Panopto is changed


def test_a_lecture_with_no_captions_yet_is_tried_again_a_day_later_and_a_new_one_is_fetched_when_it_comes(lectures):
    places, door = lectures.places, lectures.door
    places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
    places.gather()
    lectures.now = lectures.now + timedelta(hours=3)
    door.lectures[GUEST] = dict(lecture(GUEST, "Guest talk: Site visit briefing", 35, 9), FolderDetails={"Id": FOLDER, "Name": "CIVE 310"})  # captions are there now
    door.lectures[L6] = dict(lecture(L6, "Lecture 10: Storage", 50, 0), FolderDetails={"Id": FOLDER, "Name": "CIVE 310"})
    door.folders[FOLDER].insert(0, L6)
    places.gather()
    assert followed(lectures)["count"] == 4 and followed(lectures)["none"] == 1  # the new lecture; the guest talk waits out its day
    lectures.now = lectures.now + timedelta(hours=22)
    places.gather()
    assert followed(lectures)["count"] == 5 and followed(lectures)["none"] == 0 and len(course_files(lectures)) == 5


def test_a_folder_panopto_wont_list_gives_the_lectures_watched_there_and_says_they_are_only_some(lectures):
    lectures.door.shut.add(FOLDER)
    lectures.places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
    lectures.places.gather()
    told = followed(lectures)
    assert (told["count"], told["none"], told["partly"], told["error"]) == (2, 1, True, "")  # lecture 7 was never watched, so it isn't there
    with pytest.raises(panopto.ConnectionProblem, match="isn't one of Panopto's folders"):
        panopto.within("client", "not-a-folder", None)  # nothing is asked about what is no folder's id


def test_when_panopto_stops_taking_the_sign_in_the_gathering_ends_there_and_the_card_says_so(lectures):
    places, door = lectures.places, lectures.door
    places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
    door.good.clear()
    door.renewing = None  # the pass, and the pass that renews it, taken back
    lectures.places._held.clear()
    places.gather()
    assert followed(lectures)["count"] == 0 and followed(lectures)["error"] and lectures.state()["error"] and lectures.state()["out"] is True
    assert course_files(lectures) == [] and len(door.calls("/api/v1/sessions/")) == 0  # nothing was asked for one by one


def test_every_course_kept_up_with_is_looked_at_at_a_gathering_and_one_asked_for_alone_is_looked_at_alone(lectures):
    places, door = lectures.places, lectures.door
    door.lectures[L6] = dict(lecture(L6, "Lecture 3: Vector spaces", 50, 1), FolderDetails={"Id": OTHER_FOLDER, "Name": "MATH 240"})
    door.folders[OTHER_FOLDER] = [L6]
    places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
    places.follow("panopto", "MATH 240", [{"id": OTHER_FOLDER, "name": "MATH 240"}], now=False)
    kept = lambda: {one["course"]: one["count"] for one in lectures.state()["follows"]}  # noqa: E731
    from concierge.ui.workspace import Bridge
    from concierge.ui.workspace.saved import SavedWorkspace

    Bridge(SavedWorkspace(None), connections=places).gather_course("panopto", "math240")  # one course asked for, as the window asks: the other is not looked at
    assert kept() == {"CIVE 310": 0, "MATH 240": 1} and not door.calls(f"/folders/{FOLDER}/")
    second = "99999999-9999-4999-8999-999999999999"
    door.lectures[second] = dict(lecture(second, "Lecture 4: Bases", 50, 0), FolderDetails={"Id": OTHER_FOLDER, "Name": "MATH 240"})
    door.folders[OTHER_FOLDER].insert(0, second)
    places.gather()  # with none named, every course: the first is looked at for the first time, and the second for what is new
    assert kept() == {"CIVE 310": 3, "MATH 240": 2}
    assert sorted(one.name for one in (lectures.path.parent / "fetched" / "panopto" / "MATH 240").iterdir()) == sorted([f"{day_of(L6, door)} Lecture 3 Vector spaces.srt", f"{day_of(second, door)} Lecture 4 Bases.srt"])  # each course in a folder of its own


class TakenBack(Folders):
    """A Panopto that takes the sign-in back once it has listed a folder: the pass, and the pass that renews it."""

    def __call__(self, method, url, headers=None, params=None, data=None, cookies=None):
        told = super().__call__(method, url, headers, params, data, cookies)
        if "/folders/" in url:
            self.good.clear()
            self.renewing = None
        return told


def test_a_sign_in_taken_back_part_way_ends_the_gathering_at_the_first_lecture_it_refuses(tmp_path, port):  # noqa: F811
    made = Lectures(tmp_path, door=TakenBack())
    made.sign_in(port)
    try:
        made.places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
        made.places.gather()
        # The first lecture was refused, and that ended it: none of the four is written down as one with nothing to fetch.
        assert made.state()["out"] is True and followed(made)["count"] == 0 and followed(made)["none"] == 0 and followed(made)["error"]
        assert course_files(made) == []
    finally:
        made.places.stop()


def test_stopping_keeps_what_was_fetched_and_choosing_again_fetches_nothing_twice(lectures, port):  # noqa: F811
    places, door = lectures.places, lectures.door
    places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
    assert list(json.loads(lectures.file())["connections"]["panopto"]["follows"]) == ["cive310"]  # the yes is kept at once: a window closed before the first look loses nothing
    places.gather()
    # Chosen again while it is kept up with: what was fetched stays fetched, and no lecture Noir has is asked for again.
    before = len(door.asked)
    assert places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)["ok"] is True and followed(lectures)["count"] == 3
    places.gather()
    assert not [one["url"] for one in door.asked[before:] if "/folders/" not in one["url"] and any(ident in one["url"].lower() or ident in str(one["params"]).lower() for ident in (L9, L8, L7))]
    assert places.unfollow("panopto", "cive310")["ok"] is True and "follows" not in lectures.state() and "follows" not in json.loads(lectures.file())["connections"]["panopto"]
    assert len(course_files(lectures)) == 3  # the user's material now
    places.gather()  # nothing is kept up with: nothing is asked
    asked = len(door.asked)
    places.gather()
    assert len(door.asked) == asked
    places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
    assert followed(lectures)["count"] == 0  # what was fetched before it stopped is no longer known to be this course's
    places.gather()
    assert len(course_files(lectures)) == 3  # the same captions are the same files: nothing is written twice
    # Signed in again the same way: the course is still kept up with.
    door.codes.add(CODE)
    lectures.sign_in(port)
    assert followed(lectures)["count"] == 3 and followed(lectures)["groups"] == ["CIVE 310"]


def test_at_most_so_many_are_fetched_at_one_gathering_and_a_file_changed_by_hand_stops_nothing(lectures, monkeypatch):
    import concierge.connections as connections

    monkeypatch.setattr(connections, "GATHER_MOST", 2)
    places = lectures.places
    places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
    places.gather()
    assert followed(lectures)["count"] + followed(lectures)["none"] == 2 and followed(lectures)["left"] == 2
    places.gather()
    assert followed(lectures)["count"] == 3 and followed(lectures)["none"] == 1 and followed(lectures)["left"] == 0
    kept = json.loads(lectures.file())
    kept["connections"]["panopto"]["follows"] = {"cive310": {**kept["connections"]["panopto"]["follows"]["cive310"], "groups": [7, {"id": 4}, {"id": FOLDER, "name": ["x"]}], "got": {"a": 7, L9: {"file": 3, "words": "many"}}, "none": "x", "left": "lots"},
                                                 "x": 7, "y": {"course": ""}, 4: {}}
    lectures.path.write_text(json.dumps(kept), encoding="utf-8")
    again = Lectures(lectures.path.parent, door=lectures.door, keys=lectures.keys)
    told = again.state()["follows"]
    assert [(one["course"], one["groups"], one["count"], one["none"], one["left"]) for one in told] == [("CIVE 310", [""], 1, 0, 0)]
    again.places.stop()


def test_the_bridge_passes_keeping_up_on_and_the_watch_looks_for_what_is_new_as_a_window_opens(lectures):
    from concierge.ui.workspace import Bridge
    from concierge.ui.workspace.saved import SavedWorkspace

    bridge = Bridge(SavedWorkspace(None), connections=lectures.places)
    assert bridge.place_groups("panopto")["groups"][0]["id"] == FOLDER
    done = lectures.places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
    assert done["ok"] is True and bridge.gather_course("panopto", "CIVE 310")["connections"] and followed(lectures)["count"] == 3
    assert bridge.unfollow_course("panopto", "CIVE 310")["ok"] is True
    assert bridge.follow_course("panopto", "", [])["why"] == WHICH_COURSE
    # The folders the user ticked go through as ticked, and the look begins by itself behind the window.
    went = bridge.follow_course("panopto", "MATH 240", [{"id": FOLDER, "name": "Shared lectures"}])
    assert went["ok"] is True and until(lambda: bool(lectures.state()["follows"][0]["checked"]) and not lectures.state()["follows"][0]["busy"])
    assert (lectures.state()["follows"][0]["course"], lectures.state()["follows"][0]["groups"], lectures.state()["follows"][0]["count"]) == ("MATH 240", ["Shared lectures"], 3)
    assert bridge.unfollow_course("panopto", "MATH 240")["ok"] is True
    lectures.places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
    heard = []
    thread = lectures.places.watch(heard.append, every=3600)
    for _ in range(100):
        if followed(lectures)["count"] == 3 and not followed(lectures)["busy"]:
            break
        thread.join(0.05)
    assert followed(lectures)["count"] == 3 and heard  # gathered as the window opened, and the window told


# ---------------------------------------------------------------- what an independent review found (21 December 2026)

MIDTERM = row("Midterm 1", None, "41.5 / 50.0", link="/courses/101/assignments/8/submissions/3")


def graded(home) -> dict:
    listing = home.here.listing()["due"]
    return {one["title"]: one.get("posted") for one in [*listing["items"], *listing["undated"]] if one.get("graded")}


def test_a_grade_posted_on_work_due_weeks_ago_is_told_and_stays_listed_for_some_days(tmp_path):
    # Work is often graded weeks after it was due, which is past what is listed as due: its grade was stamped and never told.
    site = Site()
    essays = lambda first, second: course_page(*BIO, row("Essay 0", stamp(-40), "15 / 20", link="/courses/101/assignments/5/submissions/9"),  # noqa: E731
                                               row("Essay 1", stamp(-20), first, link="/courses/101/assignments/7/submissions/9"), row("Essay 2", stamp(-13), second, link="/courses/101/assignments/9/submissions/9"))
    site.pages["/courses/101"] = essays("Submitted", "Submitted")
    home = Home(tmp_path, site=site)
    home.sign_in()
    assert "Essay 0" not in graded(home) and "Essay 1" not in by_title(home.due())  # graded long ago, or due long ago with no grade: neither is listed
    home.later(3)
    site.pages["/courses/101"] = essays("18 / 20", "19 / 20")
    home.here.check()
    assert graded(home)["Essay 1"] == graded(home)["Essay 2"] == moment(home.now) and "Essay 0" not in graded(home)
    essay = by_title(home.due())["Essay 1"]
    assert essay["state"] == HANDED_IN and essay["link"] == "https://www.gradescope.com/courses/101" and essay["score"] == "18 / 20" and "submissions" not in json.dumps(essay)  # its course's page: never the submission
    home.later(24 * (GRADE_DAYS - 1))
    home.here.check()
    assert set(graded(home)) >= {"Essay 1", "Essay 2"}  # still there to be read some days on, both now due longer ago than is listed
    home.later(48)
    home.here.check()
    assert "Essay 1" not in by_title(home.due()) and "Essay 2" not in by_title(home.due())  # and then they go, like anything long past


def test_a_thing_with_no_date_found_again_under_another_id_keeps_its_grade_news_and_the_users_word(tmp_path):
    site = Site()
    site.pages["/courses/101"] = course_page(*BIO, MIDTERM)
    home = Home(tmp_path, site=site)
    home.sign_in()
    exam = by_title(undated(home))["Midterm 1"]
    assert exam["graded"] is True and exam["posted"] == ""  # there from the start: no news
    home.here.sort_as(exam["id"], "other")
    home.later(3)
    home.here.check()
    # The course is renamed, so every id of it moves: the exam is the same exam.
    site.terms = [("Fall 2026", [("101", "BIOL 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra")])]
    home.later(3)
    home.here.check()
    renamed = by_title(undated(home))["Midterm 1"]
    assert renamed["id"] != exam["id"] and (renamed["posted"], renamed["sort"], renamed.get("first", "")) == ("", "other", exam.get("first", ""))
    assert by_title(undated(home))["Reading for week 9"].get("first", "") == ""  # and nothing with no date is new for it
    # A namesake course of another term appears, which moves the ids again.
    site.terms = [("Spring 2027", [("201", "BIOL 201", "Introductory Biology")]), ("Fall 2026", [("101", "BIOL 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra")])]
    site.pages["/courses/201"] = course_page(row("Lab report 1", stamp(20), "No Submission"))
    home.later(3)
    home.here.check()
    again = by_title(undated(home))["Midterm 1"]
    assert again["id"] != renamed["id"] and (again["posted"], again["sort"]) == ("", "other")


def test_a_graded_thing_given_a_date_or_losing_it_is_the_same_thing_and_no_news(tmp_path):
    site = Site()
    site.pages["/courses/101"] = course_page(*BIO, MIDTERM)
    home = Home(tmp_path, site=site)
    home.sign_in()
    home.later(3)
    home.here.check()
    site.pages["/courses/101"] = course_page(*BIO, row("Midterm 1", stamp(-1), "41.5 / 50.0", link="/courses/101/assignments/8/submissions/3"))  # its date is filled in
    home.later(3)
    home.here.check()
    assert by_title(home.due())["Midterm 1"]["posted"] == "" and by_title(home.due())["Midterm 1"].get("first", "") == "" and "Midterm 1" not in by_title(undated(home))
    site.pages["/courses/101"] = course_page(*BIO, MIDTERM)  # and taken off again
    home.later(3)
    home.here.check()
    assert by_title(undated(home))["Midterm 1"]["posted"] == "" and "Midterm 1" not in by_title(home.due())
    # A grade that does come on such a thing is still news, once.
    site.pages["/courses/101"] = course_page(*BIO, row("Midterm 1", None, "No Submission"))
    home.later(3)
    home.here.check()
    site.pages["/courses/101"] = course_page(*BIO, MIDTERM)
    home.later(3)
    home.here.check()
    assert by_title(undated(home))["Midterm 1"]["posted"] == moment(home.now)


def test_two_things_of_one_name_and_no_date_changing_places_tell_no_grade_twice(tmp_path):
    one, other = row("Participation", None, "No Submission"), row("Participation", None, "5.0 / 5.0", link="/courses/101/assignments/9/submissions/1")
    site = Site()
    site.pages["/courses/101"] = course_page(*BIO, one, other)
    home = Home(tmp_path, site=site)
    home.sign_in()
    home.later(3)
    home.here.check()
    site.pages["/courses/101"] = course_page(*BIO, other, one)  # the page lists them the other way round
    home.later(3)
    home.here.check()
    assert [each["posted"] for each in undated(home) if each["title"] == "Participation" and each.get("graded")] == [""]
    site.pages["/courses/101"] = course_page(*BIO, other, other)  # the second is graded too: that one is news
    home.later(3)
    home.here.check()
    assert sorted(each["posted"] for each in undated(home) if each["title"] == "Participation") == ["", moment(home.now)]


def test_a_row_of_both_places_keeps_the_way_to_each_and_says_which_told_of_the_grade(tmp_path):
    # The grade is Gradescope's; the row is Canvas's, whose link leads to its calendar. The way to the grade must not be lost.
    site = Site()
    home = Home(tmp_path, site=site, state=canvas_state({**on_canvas("Problem Set 9", 0, course="MATH 240"), "link": "https://canvas.school.edu/calendar?event=9"}))
    home.sign_in()
    home.later(3)
    site.pages["/courses/102"] = course_page(*[row("Problem set 9", stamp(0), "9.0 / 10.0", link="/courses/102/assignments/4/submissions/2") if "Problem set 9" in each else each for each in MATH])
    home.here.check()
    both = by_title(home.due())["Problem Set 9"]
    assert both["source"] == "canvas" and both["graded"] is True and both["posted"] == moment(home.now) and both["link"] == "https://canvas.school.edu/calendar?event=9"
    assert both["graded_at"] == "gradescope" and both["links"] == [{"source": "gradescope", "link": "https://www.gradescope.com/courses/102"}]
    assert "links" not in home.on_disk() and "graded_at" not in home.on_disk()  # worked out at each listing, never kept
    alone = by_title(home.due())["Pre-lab questions 4"]
    assert "links" not in alone and "graded_at" not in alone
    # Written into the file by hand, they are not read back as the thing's own.
    kept = json.loads(home.on_disk())
    for item in kept["connections"]["gradescope"]["items"]:
        item.update(links=[{"source": "canvas", "link": "https://elsewhere.example/x"}], graded_at="canvas")
    home.path.write_text(json.dumps(kept), encoding="utf-8")
    again = Home(tmp_path, site=site, keys=home.keys)
    assert "links" not in by_title(again.due())["Pre-lab questions 4"] and "graded_at" not in by_title(again.due())["Pre-lab questions 4"]
    assert by_title(again.due())["Problem Set 9"]["links"] == both["links"]


class Slow(Folders):
    """A Panopto that waits, at the first request whose address holds `block`, until its gate is opened."""

    def __init__(self, **more):
        super().__init__(**more)
        self.gate, self.entered, self.block = threading.Event(), threading.Event(), None

    def __call__(self, method, url, headers=None, params=None, data=None, cookies=None):
        if self.block and self.block in url.lower() and not self.gate.is_set():
            self.entered.set()
            self.gate.wait(10)
        return super().__call__(method, url, headers, params, data, cookies)


def idle(places) -> bool:
    return until(lambda: not places._one_gather.locked() and not places._wanted, 10)


def slow(tmp_path, port):  # noqa: F811
    made = Lectures(tmp_path, door=Slow())
    made.sign_in(port)
    return made, made.places, made.door


def test_a_course_followed_while_another_is_being_fetched_waits_its_turn_and_is_then_looked_at(tmp_path, port):  # noqa: F811
    made, places, door = slow(tmp_path, port)
    try:
        door.lectures[L6] = dict(lecture(L6, "Lecture 3: Vector spaces", 50, 1), FolderDetails={"Id": OTHER_FOLDER, "Name": "MATH 240"})
        door.folders[OTHER_FOLDER] = [L6]
        door.block = f"/folders/{FOLDER}/"
        assert places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}])["ok"] is True  # as the page asks: fetched at once, behind the window
        assert door.entered.wait(5)
        assert places.follow("panopto", "MATH 240", [{"id": OTHER_FOLDER, "name": "MATH 240"}])["ok"] is True
        looked = places.gather("panopto", "MATH 240")  # "Look now" on the second, while the first is at work: it comes back at once
        during = {one["course"]: one["busy"] for one in next(each for each in looked["connections"] if each["key"] == "panopto")["state"]["follows"]}
        assert during == {"CIVE 310": True, "MATH 240": True}  # the one waiting its turn says so too
        door.gate.set()
        assert idle(places)
        after = {one["course"]: (one["count"], bool(one["checked"]), one["busy"]) for one in made.state()["follows"]}
        assert after == {"CIVE 310": (3, True, False), "MATH 240": (1, True, False)}
        assert [one["params"]["pageNumber"] for one in door.calls(f"/folders/{OTHER_FOLDER}/sessions")] == [0, 1]  # asked for twice while it waited, looked at once
    finally:
        places.stop()


def test_stopping_a_course_while_its_lectures_are_fetched_asks_for_no_lecture_more(tmp_path, port):  # noqa: F811
    made, places, door = slow(tmp_path, port)
    try:
        door.block = "/api/v1/sessions/"  # the first lecture asked for one by one
        assert places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}])["ok"] is True
        assert door.entered.wait(5)
        assert places.unfollow("panopto", "CIVE 310")["ok"] is True  # "Stop reading them"
        door.gate.set()
        assert idle(places)
        assert len(door.calls("/api/v1/sessions/")) == 1 and len(course_files(made)) <= 1  # the one in hand, and none after it
        assert "follows" not in made.state()
    finally:
        places.stop()


def test_folders_chosen_again_while_the_first_choice_is_fetched_are_looked_at_once_it_has_stopped(tmp_path, port):  # noqa: F811
    made, places, door = slow(tmp_path, port)
    try:
        door.block = "/api/v1/sessions/"
        places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}])
        assert door.entered.wait(5)
        places.unfollow("panopto", "CIVE 310")
        made.now = made.now + timedelta(seconds=30)
        places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}])  # chosen again, say to tick one more folder
        door.gate.set()
        assert idle(places)
        one = followed(made)
        assert (one["count"], one["none"], bool(one["checked"]), one["busy"], one["error"]) == (3, 1, True, False, "") and len(course_files(made)) == 3
    finally:
        places.stop()


class Flaky(Folders):
    """A Panopto in trouble for some of its lectures' records, or for a folder's list: it answers 503, or not in time."""

    def __init__(self, **more):
        super().__init__(**more)
        self.failing, self.how = set(), "503"

    def __call__(self, method, url, headers=None, params=None, data=None, cookies=None):
        if any(part in url.lower() for part in self.failing):
            self.asked.append({"method": method, "url": url, "headers": dict(headers or {}), "params": dict(params or {}), "data": {}, "cookies": {}})
            if self.how == "timeout":
                raise requests.Timeout("slow")
            return Told({}, 503)
        return super().__call__(method, url, headers, params, data, cookies)


@pytest.mark.parametrize("how", ["503", "timeout"])
def test_trouble_fetching_one_lecture_is_said_and_tried_again_at_the_next_look_not_a_day_later(tmp_path, port, how):  # noqa: F811
    door = Flaky()
    door.how = how
    made = Lectures(tmp_path, door=door)
    made.sign_in(port)
    try:
        places = made.places
        places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
        door.failing = {f"/api/v1/sessions/{L8}"}
        places.gather()
        first = followed(made)
        kept = json.loads(made.file())["connections"]["panopto"]["follows"]["cive310"]
        # The others were still fetched; the one in trouble is no "lecture with no captions", and the line says what went wrong.
        assert (first["count"], first["none"], first["left"]) == (2, 1, 1) and first["error"] and L8 not in kept["none"] and set(kept["none"]) == {GUEST}
        assert made.state()["error"] == ""  # the card's own trouble is only a sign-in that ended
        door.failing = set()
        made.now = made.now + timedelta(minutes=5)
        places.gather("panopto", "CIVE 310")  # Look now
        again = followed(made)
        assert (again["count"], again["none"], again["left"], again["error"]) == (3, 1, 0, "")
    finally:
        made.places.stop()


def test_a_place_in_trouble_for_every_lecture_is_asked_for_a_few_and_no_more(tmp_path, port):  # noqa: F811
    door = Flaky()
    made = Lectures(tmp_path, door=door)
    made.sign_in(port)
    try:
        for n in range(8):
            ident = f"{n:08x}-0000-4000-8000-000000000000"
            door.lectures[ident] = dict(lecture(ident, f"Lecture {20 + n}", 50, 1), FolderDetails={"Id": FOLDER, "Name": "CIVE 310"})
            door.folders[FOLDER].append(ident)
        made.places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
        door.failing = {"/api/v1/sessions/"}
        made.places.gather()
        one = followed(made)
        assert 1 <= len(door.calls("/api/v1/sessions/")) <= 3 and (one["count"], one["none"], one["left"]) == (0, 0, 12) and one["error"]
    finally:
        made.places.stop()


def test_a_folder_panopto_is_in_trouble_listing_is_trouble_said_not_a_folder_it_wont_list(tmp_path, port):  # noqa: F811
    door = Flaky()
    made = Lectures(tmp_path, door=door)
    made.sign_in(port)
    try:
        made.places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
        door.failing = {f"/folders/{FOLDER}/"}
        made.places.gather()
        one = followed(made)
        assert one["partly"] is False and one["error"] and one["count"] == 0 and not door.calls("/api/v1/sessions/")  # nothing was fetched as "the ones you've watched"
        door.failing = set()
        made.places.gather()
        assert (followed(made)["count"], followed(made)["partly"], followed(made)["error"]) == (3, False, "")
    finally:
        made.places.stop()


def test_signed_in_again_the_courses_line_no_longer_says_to_and_its_lectures_are_looked_for_at_once(tmp_path, port):  # noqa: F811
    made, places, door = slow(tmp_path, port)
    try:
        places.follow("panopto", "CIVE 310", [{"id": FOLDER, "name": "CIVE 310"}], now=False)
        door.good.clear()
        door.renewing = None
        places._held.clear()
        places.gather()
        assert followed(made)["error"] and made.state()["out"] is True
        door.codes.add(CODE)
        door.block = f"/folders/{FOLDER}/"  # the look that the sign-in begins waits here, so what is said before it ends is seen
        made.sign_in(port)
        assert door.entered.wait(5)
        assert made.state()["error"] == "" and followed(made)["error"] == "" and followed(made)["busy"] is True  # at once: the card and the line agree
        door.gate.set()
        assert until(lambda: followed(made)["count"] == 3 and not followed(made)["busy"], 5)  # and what it missed is fetched with nobody asking
    finally:
        made.places.stop()


class Watched(Folders):
    """Thirteen lectures watched: the twelve newest are one course's, the thirteenth another's."""

    def __init__(self, **more):
        super().__init__(**more)
        self.viewed = []
        for n in range(12):
            ident = f"{n:08x}-0000-4000-8000-000000000000"
            self.lectures[ident] = dict(lecture(ident, f"BIO lecture {n}", 50, n), FolderDetails={"Id": FOLDER, "Name": "BIO 201"})
            self.viewed.append(ident)
        self.lectures[L6] = dict(lecture(L6, "MATH lecture 1", 50, 20), FolderDetails={"Id": OTHER_FOLDER, "Name": "MATH 240"})
        self.viewed.append(L6)

    def __call__(self, method, url, headers=None, params=None, data=None, cookies=None):
        if urlsplit(url).path == "/Panopto/api/v1/users/me/sessions/viewed" and (headers or {}).get("Authorization", "")[7:] in self.good:
            self.asked.append({"method": method, "url": url, "headers": dict(headers or {}), "params": dict(params or {}), "data": {}, "cookies": {}})
            page = int((params or {}).get("pageNumber") or 0)
            return Told({"Results": [self.lectures[one] for one in self.viewed[page * 10:page * 10 + 10]]})  # ten to a page
        return super().__call__(method, url, headers, params, data, cookies)


def test_the_folders_offered_are_those_of_every_lecture_watched_not_only_of_the_twelve_newest(tmp_path, port):  # noqa: F811
    made = Lectures(tmp_path, door=Watched())
    made.sign_in(port)
    try:
        told = made.places.groups("panopto")
        assert [(one["name"], one["count"]) for one in told["groups"]] == [("BIO 201", 12), ("MATH 240", 1)]
        assert [one["params"]["pageNumber"] for one in made.door.calls("/sessions/viewed")] == [0, 1, 2]  # page by page until one comes back empty, and no further
        assert len(made.places.material("panopto")["items"]) == 10 and len(made.door.calls("/sessions/viewed")) == 4  # the list to pick one lecture from is still Panopto's first page
        # A folder Panopto won't list gives what was watched there, however long ago.
        made.door.shut.add(OTHER_FOLDER)
        made.door.folders[OTHER_FOLDER] = [L6]
        made.places.follow("panopto", "MATH 240", [{"id": OTHER_FOLDER, "name": "MATH 240"}], now=False)
        made.places.gather()
        assert (followed(made)["count"], followed(made)["partly"]) == (1, True)
    finally:
        made.places.stop()
