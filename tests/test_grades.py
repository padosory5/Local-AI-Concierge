"""A course's grade with every place's scores in it, and a thing both places list shown once (24 December 2026).

The user's own Noir showed a course at 99%: the course site's total of its homework alone, its three exams being
marked at another place. Everything here is a made-up course on the made-up course site of a practice run, read by a
real Connections from the helper's own files, with a second place's things put beside it as a check would have kept them.
"""
from __future__ import annotations

import copy
import json
from datetime import datetime, timedelta, timezone

import pytest

from concierge.connections import NOT_A_BREAKDOWN, NOT_A_PART, NOT_LISTED, _section_of, canvas_whole, grading, sorts, terms
from concierge.connections.shape import HANDED_IN, NOT_HANDED_IN, item, makeup_lines
from concierge.ui import workspace
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_terms import NOW, course, hand, read_whole, reading, said, thing

STAMP = "2026-12-23T09:00:00Z"
TERM = terms.practice_names(NOW)[0]
SHARES = "<p>How your grade is made up:</p><ul><li>Homework: 20%</li><li>Midterms: 40%</li><li>Final exam: 40%</li></ul>"
PARTS = [{"name": "Homework", "weight": "20"}, {"name": "Midterms", "weight": "40"}, {"name": "Final exam", "weight": "40"}]


def graded(score):
    return {"workflow_state": "graded", "score": score, "submitted_at": "2026-12-01T10:00:00Z"}


def hw(ident, name, score, points=20, days=-20, **more):
    """A piece of homework at the made-up course site, graded."""
    due = (NOW + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {**thing(ident, name, handed=graded(score) if score is not None else None, due=due), "points_possible": points, **more}


def homework_only(syllabus=SHARES, groups=None, **more):
    """The made-up calculus course as a course site that holds only its homework: a total of 99, and no exam anywhere on it."""
    def change(made):
        made["courses"][1].update({"hides_total": False, "weighted": False, "syllabus": syllabus, "enrollments": [{"type": "student", "computed_current_score": 99.0, "computed_current_grade": "A"}],
                                   "groups": groups or [{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19), hw(82, "Homework 2", 20, days=-13)]}], **more})
    return change


def scored(name, score, due="", course="MATH 240", own="102", state=HANDED_IN, **more):
    """One thing of the other place's, as its check keeps it: with a score once a grade is posted, and no date for an exam."""
    when = datetime.fromisoformat(due.replace("Z", "+00:00")) if due else None
    made = item("gradescope", f"{course.lower().replace(' ', '')}:{name.lower()}" + ("" if due else ":nodate"), name, when, course=course, state=state, graded=bool(score), score=score, nothing=not due)
    return {**made, "own": own, "first": "", **({"posted": "2026-11-20T09:00:00Z"} if score else {}), **more}


def elsewhere(mine, things, courses=(("102", "MATH 240"),)):
    """A second place beside the course site, as a check of it would have kept it."""
    mine._state["gradescope"] = {"way": "check", "values": {"address": "https://www.gradescope.com"}, "since": STAMP, "found": "", "checked": STAMP, "error": "", "agreed": STAMP, "grades": True, "goes": {},
                                 "courses": [{"id": ident, "name": name, "full": "", "term": TERM, "unread": False, "left": 0} for ident, name in courses],
                                 "items": [one for one in things if one["due"]], "loose": [one for one in things if not one["due"]]}
    return mine


EXAMS = [scored("Midterm 1", "88 / 110"), scored("Midterm 2", "99 / 110"), scored("Final", "77 / 110")]


def stands(mine, name="MATH 240"):
    return next(line for line in mine.listing()["due"]["standing"] if line["course"] == name)


def detail(mine, name="MATH 240"):
    return mine.course("canvas", name)["grade"]


# ---------------------------------------------------------------- the arithmetic


def test_a_parts_name_is_compared_by_the_thing_it_names():
    assert grading._words("Quizzes") == grading._words("Quiz") == {"quiz"} and grading._words("Classes") == {"class"} and grading._words("Essays") == {"essay"} and grading._words("Studies") == {"study"}
    assert grading._words("MT1") == {"midterm", "1"} and grading._words("HW 4") == {"homework", "4"} and grading._words("pset3") == {"problem", "set", "3"}  # a course's own short forms
    assert grading.part_for("Quiz 3", [{"name": "Quizzes", "weight": "20"}, {"name": "Exams", "weight": "80"}])["name"] == "Quizzes"


def test_a_score_is_put_in_a_part_by_its_name_else_by_what_sort_of_thing_it_is_and_never_by_a_guess_between_two():
    where = lambda title, parts=PARTS, group="": grading.place(title, sorts.sort_of(title) == sorts.EXAM, parts, group, sorts.exams_part)  # noqa: E731
    assert where("Midterm 1") == ("Midterms", "name") and where("MT2") == ("Midterms", "name") and where("Final Exam") == ("Final exam", "name") and where("HW 3") == ("Homework", "name")
    assert where("Final") == ("Final exam", "name")  # named more shortly than its part
    assert where("Exam 3") == ("", "")  # a midterm or the final: not for sharing a word with one of them
    assert where("Problem set 4") == ("Homework", "sort") and where("Worksheet 2") == ("Homework", "sort")  # the one part that is not an exam's
    three = [{"name": "Labs", "weight": "30"}, {"name": "Quizzes", "weight": "20"}, {"name": "Exams", "weight": "50"}]
    assert where("Midterm 1", three) == ("Exams", "sort") and where("Quiz 2", three) == ("Quizzes", "name")  # a midterm is no quiz
    assert where("Worksheet 2", three + [{"name": "Homework", "weight": "0"}]) == ("", "")  # two parts it could be
    assert where("Anything", three, group="Lab work") == ("Labs", "name")  # the part it is in at its place, before its own name
    assert where("Worksheet 2", [{"name": "Everything", "weight": "100"}]) == ("", "")  # one part alone says nothing of what is in it
    assert where("Exam", PARTS) == ("Final exam", "name")  # the one part its name is in; with a number it is nobody's ("Exam 3", above)


def test_the_estimate_weighs_each_part_by_its_share_among_the_parts_that_have_a_score():
    row = lambda ident, part, earned, possible, group="": {"id": ident, "part": part, "earned": earned, "possible": possible, "group": group}  # noqa: E731
    told = grading.estimate(PARTS, [row("a", "Homework", 39, 40), row("b", "Midterms", 88, 110), row("c", "Midterms", 99, 110)])
    assert told["score"] == "89.2" and told["counted"] == 3 and told["of"] == "60"  # (20 x 97.5% + 40 x 85%) / 60: the final has no score yet
    assert [(one["name"], one.get("score"), one["count"]) for one in told["parts"]] == [("Homework", "97.5", 1), ("Midterms", "85.0", 2), ("Final exam", None, 0)]
    assert grading.estimate(PARTS, [row("a", "Homework", 39, 40), row("b", "Midterms", 187, 220), row("c", "Final exam", 77, 110)])["score"] == "81.5"
    assert grading.estimate(PARTS, []) is None and grading.estimate(PARTS, [row("a", "Nothing", 1, 1)]) is None and grading.estimate([], [row("a", "Homework", 1, 1)]) is None
    # A part's own rule at the site drops among that part's own scores, and never one the rule says is kept.
    rules = {"Homework": {"drop_lowest": 1, "drop_highest": 0, "never_drop": ["b"]}}
    dropped = grading.estimate(PARTS, [row("a", "Homework", 10, 20, "Homework"), row("b", "Homework", 5, 20, "Homework"), row("c", "Homework", 20, 20, "Homework"), row("x", "Homework", 1, 20)], rules)
    assert dropped["parts"][0]["earned"] == "26" and dropped["parts"][0]["possible"] == "60" and dropped["parts"][0]["dropped"] == 1  # the 10 went, not the 5 that is kept, nor the other place's 1


def test_a_sites_own_rule_drops_the_score_whose_going_leaves_the_most():
    row = lambda ident, earned, possible: {"id": ident, "part": "Homework", "earned": earned, "possible": possible, "group": "Homework"}  # noqa: E731
    told = grading.estimate(PARTS, [row("a", 80, 100), row("b", 1, 5), row("c", 40, 100)], {"Homework": {"drop_lowest": 1}})
    assert told["parts"][0]["earned"] == "81" and told["parts"][0]["possible"] == "105"  # the 40 of 100 went, not the 1 of 5 that weighs nothing


def test_a_name_with_the_courses_own_code_in_it_is_told_by_the_rest_of_it(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only()), [scored("MATH 240 Midterm 1", "88 / 110"), scored("MATH 240 Final", "77 / 110")])
    assert [(part["name"], [row["title"] for row in part["rows"] if row.get("outside")]) for part in detail(mine)["parts"]] == [("Homework", []), ("Midterms", ["MATH 240 Midterm 1"]), ("Final exam", ["MATH 240 Final"])]
    assert {one["title"]: one["part"]["name"] for one in mine.listing()["due"]["undated"] if one.get("part")} == {"MATH 240 Midterm 1": "Midterms", "MATH 240 Final": "Final exam"}


def test_a_quiz_named_by_its_course_is_in_the_part_that_is_the_quizzes(tmp_path):
    shares = "<ul><li>Lab reports: 30%</li><li>Lab quizzes: 20%</li><li>Exams: 50%</li></ul>"
    mine = elsewhere(read_whole(tmp_path, change=homework_only(syllabus=shares)), [scored("MATH 240 Quiz", "9 / 10")])
    assert [part["name"] for part in detail(mine)["parts"] if any(row["title"] == "MATH 240 Quiz" for row in part["rows"])] == ["Lab quizzes"]
    assert next(one["part"]["name"] for one in mine.listing()["due"]["undated"] if one["title"] == "MATH 240 Quiz") == "Lab quizzes"


def test_nothing_is_drafted_for_a_thing_its_course_grades_as_an_exam_though_its_name_does_not_say_so(tmp_path):
    groups = [{"id": "21", "name": "Homework", "weight": 40, "assignments": [hw(81, "Homework 1", None, days=3)]}, {"id": "22", "name": "Assessments", "weight": 60, "assignments": [hw(82, "Unit 1", None, days=4)]}]
    mine = read_whole(tmp_path, change=homework_only(syllabus="<ul><li>Homework: 40%</li><li>Exams: 60%</li></ul>", groups=groups, weighted=True))
    rows = {one["title"]: one for one in mine.listing()["due"]["items"] if one["course"] == "MATH 240"}
    assert rows["Unit 1"]["part"]["name"] == "Exams" and rows["Unit 1"]["no_draft"] is True and "no_draft" not in rows["Homework 1"]


def test_shares_somebody_typed_are_a_breakdown_only_when_they_come_to_a_hundred():
    assert grading.shares_of([{"name": " Exams ", "weight": 60}, {"name": "Homework", "weight": "40"}]) == [{"name": "Exams", "weight": "60"}, {"name": "Homework", "weight": "40"}]
    for bad in ([{"name": "Exams", "weight": 60}], [{"name": "Exams", "weight": 60}, {"name": "exams", "weight": 40}], [{"name": "", "weight": 100}], [{"name": "A", "weight": "x"}, {"name": "B", "weight": 100}],
                [{"name": "A", "weight": -10}, {"name": "B", "weight": 110}], "Exams 100", None, [["Exams", 100]], [{"name": "A", "weight": True}]):
        assert grading.shares_of(bad) == []
    assert grading.points_of("41.5 / 50") == (41.5, 50.0) and grading.points_of("3 / 0") is None and grading.points_of("A-") is None and grading.points_of(None) is None


# ---------------------------------------------------------------- the user's own case


def test_exams_marked_at_another_place_are_counted_by_the_syllabus_shares_and_said_as_noirs_estimate(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only()), EXAMS)
    line = stands(mine)
    # Homework 39 of 40, midterms 187 of 220, the final 77 of 110: 20 x 97.5% + 40 x 85% + 40 x 70%.
    assert line["score"] == "81.5" and line["estimate"] is True and line["by"] == "syllabus" and line["grade"] == ""
    assert line["site_score"] == "99.0" and line["site_grade"] == "A"  # the site's own number is said beside it, never lost
    assert line["outside"] == 3 and line["outside_from"] == ["Gradescope"] and line["counted"] == 5 and line["unplaced"] == 0
    told = detail(mine)
    assert told["by"] == "syllabus" and told["from"] == "the syllabus" and told["estimate"] == "81.5" and told["site"] == {"score": "99.0", "grade": "A"}
    assert [(one["name"], one["weight"], one.get("score"), one["count"]) for one in told["parts"]] == [("Homework", "20", "97.5", 2), ("Midterms", "40", "85.0", 2), ("Final exam", "40", "70.0", 1)]
    exams = [row for one in told["parts"] for row in one["rows"] if row.get("outside")]
    assert [(row["title"], row["score"], row["at"], row["how"]) for row in exams] == [("Midterm 1", "88 / 110", "Gradescope", "name"), ("Midterm 2", "99 / 110", "Gradescope", "name"), ("Final", "77 / 110", "Gradescope", "name")]
    assert all(row["at"] == "Canvas" and "outside" not in row for row in told["parts"][0]["rows"])


def test_with_no_shares_anywhere_no_number_is_made_up_and_the_line_says_what_the_sites_total_leaves_out(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only(syllabus="<p>Homework every week, two midterms and a final.</p>")), EXAMS)
    line = stands(mine)
    assert line["score"] == "99.0" and line["grade"] == "A" and "estimate" not in line and line["leaves_out"] == 3 and line["needs_shares"] is True and line["outside_from"] == ["Gradescope"]
    told = detail(mine)
    assert told["parts"] == [] and told["by"] == "" and told["estimate"] == "" and len(told["unplaced"]) == 5 and told["outside"] == 3
    # The user's own word for the shares: the grade is then worked out by them.
    assert mine.set_shares("canvas", "MATH 240", [{"name": "Homework", "weight": 20}, {"name": "Midterms", "weight": 40}, {"name": "Final exam", "weight": 40}])["ok"]
    line = stands(mine)
    assert line["score"] == "81.5" and line["estimate"] is True and line["by"] == "you" and line["site_score"] == "99.0" and "leaves_out" not in line
    assert detail(mine)["yours"] is True
    # Kept with their other choices, and back after the file is read again.
    kept = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]["shares"]
    assert kept == {"math240": [{"name": "Homework", "weight": "20"}, {"name": "Midterms", "weight": "40"}, {"name": "Final exam", "weight": "40"}]}
    # Shares that don't come to a hundred are refused and change nothing; with none, their word is taken back.
    refused = mine.set_shares("canvas", "MATH 240", [{"name": "Homework", "weight": 20}, {"name": "Exams", "weight": 70}])
    assert refused["ok"] is False and refused["why"] == NOT_A_BREAKDOWN and stands(mine)["by"] == "you"
    assert mine.set_shares("canvas", "MATH 240", [])["ok"] and "estimate" not in stands(mine) and "shares" not in json.loads((tmp_path / "connections.json").read_text(encoding="utf-8")).get("marks", {})
    assert mine.set_shares("nowhere", "MATH 240", [])["ok"] is False


def test_the_users_own_shares_work_the_grade_out_even_where_every_score_is_the_sites(tmp_path):
    mine = read_whole(tmp_path, change=homework_only(groups=[{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19)]},
                                                             {"id": "22", "name": "Exams", "weight": 0, "assignments": [hw(91, "Midterm 1", 50, points=100)]}]))
    assert "estimate" not in stands(mine) and stands(mine)["score"] == "99.0"  # every score is in the site's own total, which stands
    assert detail(mine)["would"] == "65.0" and detail(mine)["estimate"] == ""  # what the syllabus's shares would make of them is not said as the grade
    assert mine.set_shares("canvas", "MATH 240", [{"name": "Homework", "weight": 50}, {"name": "Exams", "weight": 50}])["ok"]
    line = stands(mine)
    assert line["estimate"] is True and line["by"] == "you" and line["score"] == "72.5" and line["outside"] == 0 and line["site_score"] == "99.0"


def test_where_the_site_weighs_its_parts_the_other_places_scores_go_into_the_sites_own_parts(tmp_path):
    groups = [{"id": "21", "name": "Homework", "weight": 20, "assignments": [hw(81, "Homework 1", 19), hw(82, "Homework 2", 20, days=-13)]},
              {"id": "22", "name": "Midterms", "weight": 40, "assignments": []}, {"id": "23", "name": "Final exam", "weight": 40, "assignments": []},
              {"id": "24", "name": "Practice", "weight": 0, "assignments": [hw(83, "Practice sheet", 3, points=10)]}]
    mine = elsewhere(read_whole(tmp_path, change=homework_only(syllabus="", groups=groups, weighted=True)), EXAMS)
    line, told = stands(mine), detail(mine)
    assert line["score"] == "81.5" and line["by"] == "site" and line["estimate"] is True and told["by"] == "site" and told["from"] == ""
    assert [row["how"] for row in told["parts"][0]["rows"]] == ["site", "site"] and told["weightless"] == 1 and told["unplaced"] == []  # a part the site gives no weight counts for nothing, and is not "unplaced"


def test_between_the_sites_weights_and_the_syllabus_shares_the_one_with_a_part_for_the_other_places_scores_is_used(tmp_path):
    # The site weighs only what it holds (homework and labs); the syllabus has the exams too: by the site's parts the exams would be in none.
    groups = [{"id": "21", "name": "Homework", "weight": 60, "assignments": [hw(81, "Homework 1", 19)]}, {"id": "22", "name": "Labs", "weight": 40, "assignments": [hw(84, "Lab 1", 9, points=10)]}]
    syllabus = "<ul><li>Homework: 20%</li><li>Labs: 10%</li><li>Exams: 70%</li></ul>"
    mine = elsewhere(read_whole(tmp_path, change=homework_only(syllabus=syllabus, groups=groups, weighted=True)), [scored("Midterm 1", "50 / 100"), scored("Reflection", "8 / 10", "2026-12-01T20:00:00Z")])
    told = detail(mine)
    assert told["by"] == "syllabus" and [one["name"] for one in told["parts"]] == ["Homework", "Labs", "Exams"] and told["weighted"] is True
    assert [row["title"] for row in told["parts"][2]["rows"]] == ["Midterm 1"] and [row["title"] for row in told["unplaced"]] == ["Reflection"]  # homework or a lab: nobody's to guess
    assert stands(mine)["unplaced"] == 1 and stands(mine)["score"] == "63.0"  # 20 x 95% + 10 x 90% + 70 x 50%


def test_a_score_no_part_holds_is_the_users_to_place_and_their_word_can_be_taken_back(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only()), [scored("Exam 1", "88 / 110"), scored("Final", "77 / 110")])
    exam = "gradescope:math240:exam 1:nodate"
    assert stands(mine)["unplaced"] == 1 and [row["id"] for row in detail(mine)["unplaced"]] == [exam] and stands(mine)["score"] == "79.2"  # (20 x 97.5 + 40 x 70) / 60
    assert detail(mine)["choices"] == ["Homework", "Midterms", "Final exam"]
    assert mine.place_score("canvas", "MATH 240", exam, "Quizzes") == {"ok": False, "why": NOT_A_PART, "listing": mine.listing()}
    assert mine.place_score("canvas", "MATH 240", "gradescope:math240:nothing", "Midterms")["why"] == NOT_LISTED and mine.place_score("canvas", "PHIL 101", exam, "Midterms")["why"] == NOT_LISTED
    assert mine.place_score("canvas", "MATH 240", exam, "Midterms")["ok"]
    line, told = stands(mine), detail(mine)
    assert line["unplaced"] == 0 and line["score"] == "79.5" and [(row["title"], row["how"]) for row in told["parts"][1]["rows"]] == [("Exam 1", "you")]
    assert json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]["placed"] == {exam: "Midterms"}
    assert mine.place_score("canvas", "MATH 240", exam, "")["ok"] and stands(mine)["unplaced"] == 1
    # A site's own score can be moved too, and a place's choices go with the place.
    assert mine.place_score("canvas", "MATH 240", "canvas:assignment:81", "Midterms")["ok"] and mine.place_score("canvas", "MATH 240", exam, "Final exam")["ok"]
    mine.disconnect("gradescope")
    assert set(mine._marks["placed"]) == {"canvas:assignment:81"}


# ---------------------------------------------------------------- a thing both places list


def test_a_thing_both_places_list_counts_once_by_the_sites_own_score_and_the_other_places_is_said_where_it_differs(tmp_path):
    # The two places date Homework 2 differently, so on the lists it stays two rows; in the grade it is one thing.
    mine = elsewhere(read_whole(tmp_path, change=homework_only()), [scored("Homework 2", "18 / 20", "2026-12-12T07:59:00Z"), scored("Homework 1", "9.5 / 10", "2026-12-04T07:59:00Z"), *EXAMS])
    told = detail(mine)
    homework = told["parts"][0]
    assert homework["count"] == 2 and homework["earned"] == "39" and homework["possible"] == "40" and stands(mine)["score"] == "81.5"  # as with no homework at the other place at all
    assert [(row["title"], row["at"], row.get("other")) for row in homework["rows"]] == [("Homework 1", "Canvas", None), ("Homework 2", "Canvas", {"source": "gradescope", "name": "Gradescope", "score": "18 / 20"})]


def test_a_score_only_the_other_place_holds_for_a_thing_the_site_lists_goes_in_the_part_the_site_keeps_it_in(tmp_path):
    groups = [{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19)]},
              {"id": "22", "name": "Midterms", "weight": 0, "assignments": [hw(91, "Test A", None, points=100, days=-30), hw(92, "Test B", None, points=100, days=-9, omit=True)]}]
    mine = elsewhere(read_whole(tmp_path, change=homework_only(groups=groups)), [scored("Test A", "60 / 100"), scored("Test B", "10 / 100"), scored("Final", "80 / 100")])
    told = detail(mine)
    # "Test A" says nothing by its name, but the site keeps it under Midterms. "Test B" is left out of the grade by the site's own word, at either place.
    assert [(row["title"], row["how"], row["at"]) for row in told["parts"][1]["rows"]] == [("Test A", "name", "Gradescope")] and told["unplaced"] == []
    assert "Test B" not in json.dumps(told) and stands(mine)["score"] == "75.0"  # 20 x 95 + 40 x 60 + 40 x 80


def test_two_things_of_one_name_at_a_place_are_never_taken_for_the_other_places_one(tmp_path):
    groups = [{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19)]}, {"id": "22", "name": "Quizzes", "weight": 0, "assignments": [hw(85, "Quiz", 5, points=10, days=-9)]}]
    mine = elsewhere(read_whole(tmp_path, change=homework_only(groups=groups, syllabus="<ul><li>Homework: 50%</li><li>Quizzes: 50%</li></ul>")),
                     [scored("Quiz", "8 / 10", "2026-12-01T20:00:00Z"), scored("Quiz", "9 / 10", "2026-12-08T20:00:00Z")])
    told = detail(mine)
    # Which would be which is not known, so neither is the site's one: the site's own score has no other beside it. And the
    # site keeps the quizzes' scores itself, so the other place's two are not added to them, and nothing is asked.
    assert [(row["title"], row["score"], row["at"], row.get("other")) for row in told["parts"][1]["rows"]] == [("Quiz", "5 / 10", "Canvas", None)]
    assert [(row["title"], row["score"], row["at"]) for row in told["held"]] == [("Quiz", "8 / 10", "Gradescope"), ("Quiz", "9 / 10", "Gradescope")] and told["unplaced"] == []
    assert "estimate" not in stands(mine) and "leaves_out" not in stands(mine)


def test_an_exam_with_no_date_at_one_place_is_one_row_with_the_other_places_thing_of_that_name(tmp_path):
    groups = [{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19)]},
              {"id": "22", "name": "Midterms", "weight": 0, "assignments": [{**hw(91, "Midterm 1", None, points=110, days=-30), "submission_types": ["none"]}]}]
    mine = elsewhere(read_whole(tmp_path, change=homework_only(groups=groups)), EXAMS)
    due = mine.listing()["due"]
    every = [*due["items"], *due["undated"], *due["rest"]]
    midterm = [one for one in every if one["title"] == "Midterm 1"]
    # One row, the site's own, with the other place's score and the way to it there; the exams only the other place lists stay rows of their own.
    assert len(midterm) == 1 and midterm[0]["source"] == "canvas" and midterm[0]["also"] == ["Gradescope"] and midterm[0]["merged"] == ["gradescope:math240:midterm 1:nodate"]
    assert midterm[0]["graded"] is True and midterm[0]["score"] == "88 / 110" and midterm[0]["score_at"] == "gradescope" and midterm[0]["graded_at"] == "gradescope" and midterm[0]["rest"] is True
    assert midterm[0]["links"] == [{"source": "gradescope", "link": EXAMS[0]["link"]}] if EXAMS[0]["link"] else "links" not in midterm[0]
    assert sorted(one["title"] for one in due["undated"]) == ["Final", "Midterm 2"]
    told = detail(mine)
    assert [(row["title"], row["at"], row["how"], row.get("outside")) for row in told["parts"][1]["rows"]] == [("Midterm 1", "Gradescope", "name", True), ("Midterm 2", "Gradescope", "name", True)]
    assert stands(mine)["score"] == "81.0" and stands(mine)["outside"] == 3  # 20 x 95 + 40 x 85 + 40 x 70: the midterm counted once
    # Nothing worked out at a listing is kept in the file.
    kept = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["connections"]["canvas"]["items"]
    assert not any(name in one for one in kept for name in ("merged", "also", "score_at", "other_score"))


def test_with_two_of_a_name_and_no_date_nothing_is_made_one(tmp_path):
    groups = [{"id": "22", "name": "Midterms", "weight": 0, "assignments": [hw(91, "Midterm", None, days=-30), hw(92, "Midterm", None, days=-9)]}]
    mine = elsewhere(read_whole(tmp_path, change=homework_only(groups=groups)), [scored("Midterm", "88 / 110")])
    due = mine.listing()["due"]
    assert [one["title"] for one in due["undated"]] == ["Midterm"] and not any(one.get("merged") for one in [*due["items"], *due["rest"]])
    # Nor across two terms: a course taken twice has work of the same names.
    other = elsewhere(read_whole(tmp_path / "again", change=homework_only(groups=[{"id": "22", "name": "Midterms", "weight": 0, "assignments": [hw(91, "Midterm", None, days=-30)]}])), [scored("Midterm", "88 / 110")])
    other._state["gradescope"]["courses"][0]["term"] = "Spring 2026"
    assert not any(one.get("merged") for one in other.listing()["due"]["rest"])


def test_a_thing_listed_for_its_grade_just_posted_is_one_row_with_its_other_half_among_the_older_work(tmp_path):
    day = (NOW - timedelta(days=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    groups = [{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", None)]}]
    mine = elsewhere(read_whole(tmp_path, change=homework_only(groups=groups)), [scored("Homework 1", "17 / 20", day, posted=(NOW - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))])
    due = mine.listing()["due"]
    rows = [one for one in [*due["items"], *due["rest"]] if one["title"] == "Homework 1"]
    assert len(rows) == 1 and rows[0]["source"] == "canvas" and rows[0]["score"] == "17 / 20" and rows[0] in due["items"] and "rest" not in rows[0]  # on Home, for its grade, once


# ---------------------------------------------------------------- which course is which


def test_a_course_the_other_place_names_goes_with_the_sites_course_of_that_name_and_a_section(tmp_path):
    assert _section_of("BIO 201 A", "BIO 201") and _section_of("bio201 AB", "BIO 201") and _section_of("MATH 240 001", "Math 240")
    assert not _section_of("BIO 201", "BIO") and not _section_of("BIO 201 Lab section", "BIO 201") and not _section_of("BIO 2010", "BIO 201") and not _section_of("CHEM 142 A", "BIO 201")
    assert not _section_of("BIO 201 Honors", "BIO 201") and not _section_of("BIO 201 Seminar", "BIO 201")  # another course of that number, not a section of it

    def sectioned(made):
        homework_only()(made)
        made["courses"][1]["code"] = "MATH 240 A"
    mine = elsewhere(read_whole(tmp_path, change=sectioned), EXAMS)
    assert stands(mine, "MATH 240 A")["score"] == "81.5" and all(one["course"] == "MATH 240 A" for one in mine.listing()["due"]["undated"])
    card = next(one for one in mine.listing()["connections"] if one["key"] == "gradescope")["state"]["courses"][0]
    assert card["goes"] == {"course": "MATH 240 A", "of": "canvas", "auto": True}  # said on the card, and theirs to change

    def two(made):
        sectioned(made)
        made["courses"][2]["code"] = "MATH 240 B"
    twice = elsewhere(read_whole(tmp_path / "two", change=two), EXAMS)
    assert next(one for one in twice.listing()["connections"] if one["key"] == "gradescope")["state"]["courses"][0]["goes"] is None  # two sections: never a guess between them


def test_a_course_is_named_by_the_site_even_with_nothing_of_it_dated(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only(groups=[{"id": "21", "name": "Homework", "weight": 0, "assignments": []}])), EXAMS)
    assert all(one["course"] == "MATH 240" and one.get("of") == "canvas" for one in mine.listing()["due"]["undated"])
    assert stands(mine)["estimate"] is True and stands(mine)["score"] == "77.5" and stands(mine)["outside"] == 3  # the midterms' 85% and the final's 70%, share and share alike


# ---------------------------------------------------------------- what was read of a course


def test_a_course_over_by_the_sites_word_and_read_whole_shows_its_final_grade_and_its_work():
    ended = course(over=True, enrollments=[{"type": "student", "computed_current_score": 91.0, "computed_current_grade": "A-", "computed_final_score": 88.0, "computed_final_grade": "B+"}],
                   groups=[{"id": "1", "name": "Labs", "weight": 0, "assignments": [thing(1, "Lab 1", handed=graded(9))]}])
    stand = canvas_whole.items_of(reading(ended), NOW)["standing"][0]
    assert stand["score"] == "88.0" and stand["grade"] == "B+" and stand["final"] is True
    sheet = canvas_whole.course_sheet(reading(ended), "ELEC 110")
    assert sheet["over"] is True and "past" not in sheet and [one["title"] for one in sheet["work"]] == ["Lab 1"]


def test_how_the_grade_is_made_up_is_read_from_the_courses_own_pages_where_the_syllabus_tab_does_not_say():
    pages = [{"title": "Week 1", "url": "week-1", "front": False, "body": "<ul><li>Reading: 50%</li><li>Writing: 50%</li></ul>"},
             {"title": "Course syllabus", "url": "syllabus-2", "front": False, "body": "<p>Grades:</p><ul><li>Homework: 20%</li><li>Exams: 80%</li></ul>"}]
    made = course(syllabus="<p>See the syllabus page.</p>", pages=pages)
    sheet = canvas_whole.course_sheet(reading(made), "ELEC 110")
    assert sheet["shares"] == [{"name": "Homework", "weight": "20"}, {"name": "Exams", "weight": "80"}] and sheet["shares_from"] == "the page “Course syllabus”"  # the page named for the syllabus before one that is not
    front = canvas_whole.course_sheet(reading(course(pages=[*pages, {"title": "Welcome", "url": "home", "front": True, "body": "<table><tr><td>Labs</td><td>40%</td></tr><tr><td>Final</td><td>60%</td></tr></table>"}])), "ELEC 110")
    assert front["shares_from"] == "the page “Welcome”" and front["pages"] == ["Welcome", "Course syllabus", "Week 1"]  # the front page first
    # The Syllabus tab's own list, where it has one, is the one read; and words a page hides are never read as shares.
    assert canvas_whole.course_sheet(reading(course(syllabus="<ul><li>Labs: 10%</li><li>Exams: 90%</li></ul>", pages=pages)), "ELEC 110")["shares_from"] == "the syllabus"
    hidden = course(pages=[{"title": "Syllabus", "url": "s", "front": True, "body": '<ul style="display:none"><li>Homework: 20%</li><li>Exams: 80%</li></ul><p>Welcome.</p>'}, "not a page", {"title": "Empty", "body": ""}])
    assert canvas_whole.course_sheet(reading(hidden), "ELEC 110")["shares"] == []
    cells = '<table><tr><td><span style="font-size:0">Homework</span></td><td><span style="font-size:0">20%</span></td></tr><tr><td><span style="font-size:0">Exams</span></td><td><span style="font-size:0">80%</span></td></tr></table><p>Welcome.</p>'
    assert canvas_whole.course_sheet(reading(course(pages=[{"title": "Syllabus", "url": "s", "front": True, "body": cells}])), "ELEC 110")["shares"] == []  # nor in a table's cells


def test_a_courses_menu_and_where_its_work_is_handed_in_are_told_as_the_site_lists_them():
    tabs = [{"id": "home", "label": "Home", "type": "internal", "html_url": "/courses/7", "hidden": False}, {"id": "t4", "label": "Gradescope", "type": "external", "html_url": "/courses/7/external_tools/4", "hidden": False},
            {"id": "t9", "label": "Old tool", "type": "external", "html_url": "/courses/7/external_tools/9", "hidden": True}, {"id": "x", "label": "", "type": "internal"}, "not a tab"]
    work = [thing(1, "Lab 1"), thing(2, "Problem set 1", types=("external_tool",), tool="https://www.gradescope.com/launch"), thing(3, "Problem set 2", types=("external_tool",), tool="https://www.gradescope.com/launch"),
            thing(4, "Midterm", types=("on_paper",)), thing(5, "Roll call", types=("none",))]
    pages = [{"title": "Welcome", "url": "home", "front": True, "body": '<p>Videos are on <a href="https://video.school.example/course">the video site</a>.</p>'}]
    sheet = canvas_whole.course_sheet(reading(course(tabs=tabs, pages=pages, groups=[{"id": "1", "name": "Work", "weight": 0, "assignments": work}])), "ELEC 110")
    assert sheet["menu"] == [{"label": "Home", "outside": False}, {"label": "Gradescope", "outside": True}]  # a line the student is not shown is left out
    assert sheet["handed_in"] == [{"at": "tool", "host": "www.gradescope.com", "count": 2}, {"at": "nothing", "host": "", "count": 2}, {"at": "site", "host": "", "count": 1}]
    assert {"name": "the video site", "host": "video.school.example", "href": "https://video.school.example/course"} in sheet["links"]  # a site one of its own pages sends students to


def test_the_course_page_says_which_place_a_menu_line_is_and_whether_it_is_connected(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only()), EXAMS)
    sheet = mine.course("canvas", "MATH 240")
    line = next(one for one in sheet["menu"] if one["label"] == "Gradescope")
    assert line["place"] == {"key": "gradescope", "name": "Gradescope", "connected": True, "count": 3} and all("place" not in one for one in sheet["menu"] if not one["outside"])
    # A section of the course site's own that only speaks of another place is the site's own: it is no way in to that place.
    own_line = read_whole(tmp_path / "own", change=lambda made: (homework_only()(made), made["courses"][1]["tabs"].append({"id": "pages", "label": "Gradescope help", "type": "internal", "html_url": "/courses/2/pages", "hidden": False})))
    assert "place" not in next(one for one in own_line.course("canvas", "MATH 240")["menu"] if one["label"] == "Gradescope help")
    assert sheet["standing"]["estimate"] is True and sheet["grade"]["estimate"] == "81.5"
    alone = read_whole(tmp_path / "alone", change=homework_only())
    assert next(one for one in alone.course("canvas", "MATH 240")["menu"] if one["label"] == "Gradescope")["place"] == {"key": "gradescope", "name": "Gradescope", "connected": False, "count": 0}
    assert alone.course("canvas", "MATH 240")["grade"]["estimate"] == "" and "estimate" not in stands(alone)


def test_how_each_course_makes_up_its_grade_is_kept_with_the_reading_and_a_file_changed_by_hand_stops_nothing(tmp_path):
    groups = [{"id": "21", "name": "Homework", "weight": 20, "rules": {"drop_lowest": 1, "drop_highest": 0, "never_drop": [81, "x"]}, "assignments": [hw(81, "Homework 1", 19), hw(82, "Homework 2", 20, omit=True),
                                                                                                                                                 hw(86, "Survey", 1, grading_type="not_graded")]}]
    mine = read_whole(tmp_path, change=homework_only(groups=groups, weighted=True))
    kept = next(one for one in mine._state["canvas"]["makeup"] if one["course"] == "MATH 240")
    assert kept == {"course": "MATH 240", "term": TERM, "weighted": True, "shares": PARTS, "from": "the syllabus",
                    "groups": [{"name": "Homework", "weight": 20.0, "rules": {"drop_lowest": 1, "drop_highest": 0, "never_drop": ["canvas:assignment:81"]}, "out": ["canvas:assignment:82", "canvas:assignment:86"]}]}
    assert "CHEM 142" not in [one["course"] for one in mine._state["canvas"]["makeup"]]  # a course of a term long over: its work was never read
    assert makeup_lines([kept]) == [kept] and makeup_lines("x") == [] and makeup_lines([{"course": ""}, 4, {"course": "A", "groups": "x", "shares": [{"name": "P", "weight": 50}, {"name": "Q", "weight": "abc"}]}]) == [
        {"course": "A", "weighted": False, "groups": [], "shares": [], "from": ""}]
    path = tmp_path / "connections.json"
    file = json.loads(path.read_text(encoding="utf-8"))
    file["connections"]["canvas"]["makeup"] = [{"course": "MATH 240", "groups": [{"name": "Homework", "weight": "heavy", "rules": [], "out": 7}], "shares": {"a": 1}, "weighted": "yes"}, None]
    file["marks"] = {"shares": {"math240": [{"name": "Exams", "weight": 60}], "bio201": "x", 5: []}, "placed": {"a": 7, "b": "", "c": "Exams"}}
    path.write_text(json.dumps(file), encoding="utf-8")
    from tests.test_course_reader import home
    again, _, _ = home(tmp_path, now=NOW)
    assert again._marks["shares"] == {} and again._marks["placed"] == {"c": "Exams"}
    assert again.listing()["due"]["standing"] and again._state["canvas"]["makeup"] == [{"course": "MATH 240", "weighted": False, "groups": [{"name": "Homework", "weight": 0.0, "rules": {"drop_lowest": 0, "drop_highest": 0, "never_drop": []}, "out": []}], "shares": [], "from": ""}]


# ---------------------------------------------------------------- terms whose dates are not the days they are taught


WINDOWS = [{"name": "Winter 2027", "start": "2026-01-04T08:00:00Z", "end": "2027-03-24T08:00:00Z"}, {"name": "2026-2027 Safety training", "start": "2026-03-30T07:00:00Z", "end": "2027-09-28T07:00:00Z"},
           {"name": "Autumn 2026", "start": "2025-09-30T08:00:00Z", "end": "2026-12-23T08:00:00Z"}, {"name": "Fall 2026"}, {"name": "Spring 2024", "start": "2023-03-26T08:00:00Z", "end": "2025-06-12T08:00:00Z"}]


def test_a_terms_dates_far_from_the_season_its_name_says_are_not_believed():
    at = lambda text: datetime.fromisoformat(text.replace("Z", "+00:00"))  # noqa: E731
    # A school that gives each quarter the days its courses can be opened, from a year before: the quarter is the one that is now to the day
    # it ends, and over from then on; the one named for next January has not begun; and the year-long training is no quarter, in a break too.
    assert said(WINDOWS, at("2026-12-20T01:45:00Z")) == [("Winter 2027", ""), ("Autumn 2026", "now"), ("2026-2027 Safety training", ""), ("Spring 2024", "past")]
    assert said(WINDOWS, at("2026-12-24T01:45:00Z")) == [("Winter 2027", ""), ("Autumn 2026", "past"), ("2026-2027 Safety training", ""), ("Spring 2024", "past")]
    assert said(WINDOWS, at("2027-01-02T12:00:00Z"))[:2] == [("Winter 2027", "now"), ("Autumn 2026", "past")]  # by its name, once its season's first month is here
    assert said(WINDOWS, at("2026-11-02T12:00:00Z"))[:2] == [("Winter 2027", ""), ("Autumn 2026", "now")]
    # Dates near the season are believed as before, to the day.
    near = [{"name": "Autumn 2026", "start": "2026-09-30T07:00:00Z", "end": "2026-12-19T08:00:00Z"}, {"name": "Winter 2027", "start": "2027-01-04T08:00:00Z", "end": "2027-03-20T07:00:00Z"}]
    assert said(near, at("2027-01-03T12:00:00Z")) == [("Winter 2027", ""), ("Autumn 2026", "past")] and said(near, at("2027-01-05T12:00:00Z")) == [("Winter 2027", "now"), ("Autumn 2026", "past")]
    assert terms._dates({"name": "Winter 2027", "start": "2026-10-20T00:00:00Z", "end": "2027-03-20T00:00:00Z"})[0] is not None  # opened to students a couple of months early: still its own dates
    assert terms._dates({"name": "Winter 2027", "start": "2026-08-20T00:00:00Z", "end": "2027-03-20T00:00:00Z"}) == (None, datetime(2027, 3, 20, tzinfo=timezone.utc))  # opened long before it is taught: its last day is still its own
    assert terms._dates({"name": "Winter 2027", "start": "2026-08-20T00:00:00Z", "end": "2028-03-20T00:00:00Z"}) == (None, None)
    assert terms._dates({"name": "Winter 2027", "start": "", "end": "2028-03-20T00:00:00Z"}) == (None, None) and terms._dates({"name": "Winter 2027", "start": "", "end": "2027-03-20T00:00:00Z"})[1] is not None
    # Its last day by itself, only as far off as a term of that season lasts: a year away from its quarter it held the next one back.
    assert terms._dates({"name": "Autumn 2026", "start": "2025-09-30T00:00:00Z", "end": "2027-04-30T00:00:00Z"}) == (None, None)
    assert terms._dates({"name": "Default Term", "start": "2020-01-01T00:00:00Z", "end": "2030-01-01T00:00:00Z"})[0] is not None  # a name that says no season has only its dates


@pytest.mark.parametrize("term", [TERM.replace(" ", " Semester ", 1), "Default Term"])
def test_a_course_whose_term_is_written_another_way_still_counts_the_other_places_exams(tmp_path, term):
    def change(made):
        homework_only()(made)
        made["courses"][1].update(term=term, term_start="", term_end="")
    line = stands(elsewhere(read_whole(tmp_path, change=change), EXAMS))
    assert line["estimate"] is True and line["score"] == "81.5" and line["outside"] == 3  # it said 99.0 A, with nothing left out


def test_a_quarter_is_the_term_that_is_now_before_a_term_that_is_none():
    at = datetime(2026, 11, 2, 12, tzinfo=timezone.utc)
    told = [{"name": "Autumn 2026", "start": "2026-09-30T07:00:00Z", "end": "2026-12-19T08:00:00Z"}, {"name": "Orientation", "start": "2026-10-15T07:00:00Z", "end": "2027-06-01T07:00:00Z"}]
    assert said(told, at) == [("Orientation", ""), ("Autumn 2026", "now")]  # the later to begin, and no quarter: its courses stand with this term's
    assert said([told[1]], at) == [("Orientation", "now")]  # with no quarter at all, it is the one
    # A quarter whose courses can still be opened long after it was taught is over all the same, once the next one is the one that is now.
    open_still = [{"name": "Autumn 2024", "start": "2023-09-30T08:00:00Z", "end": "2025-12-23T08:00:00Z"}, {"name": "Winter 2025", "start": "2024-01-04T08:00:00Z", "end": "2026-03-24T08:00:00Z"}]
    assert said(open_still, datetime(2025, 2, 1, 12, tzinfo=timezone.utc)) == [("Winter 2025", "now"), ("Autumn 2024", "past")]


@pytest.mark.parametrize("name", ["placed", "shares"])
def test_the_new_choices_are_written_only_once_something_was_chosen(tmp_path, name):
    mine = elsewhere(read_whole(tmp_path, change=homework_only()), EXAMS)
    mine.mark(mine.listing()["due"]["items"][0]["id"], True)
    assert name not in json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]


def test_a_pair_made_by_its_day_says_the_other_places_score_where_the_two_differ_and_counts_the_sites(tmp_path):
    day = (NOW - timedelta(days=13)).strftime("%Y-%m-%dT%H:%M:%SZ")  # the day the site has Homework 2 due: the two are one row on the lists
    mine = elsewhere(read_whole(tmp_path, change=homework_only()), [scored("Homework 2", "18 / 20", day), scored("Homework 1", "9.5 / 10", (NOW - timedelta(days=20)).strftime("%Y-%m-%dT%H:%M:%SZ")), *EXAMS])
    due = mine.listing()["due"]
    rows = {one["title"]: one for one in [*due["items"], *due["rest"]] if one["title"].startswith("Homework")}
    assert len(rows) == 2 and rows["Homework 2"]["score"] == "20 / 20" and rows["Homework 2"]["other_score"] == {"source": "gradescope", "name": "Gradescope", "score": "18 / 20"} and "score_at" not in rows["Homework 2"]
    assert "other_score" not in rows["Homework 1"] and rows["Homework 1"]["score"] == "19 / 20"  # 9.5 of 10 is 19 of 20: the same score
    homework = detail(mine)["parts"][0]
    assert homework["earned"] == "39" and [row.get("other") for row in homework["rows"]] == [None, {"source": "gradescope", "name": "Gradescope", "score": "18 / 20"}] and stands(mine)["score"] == "81.5"


def test_an_estimate_takes_the_place_of_noirs_sum_and_a_course_of_a_term_that_is_over_keeps_its_estimate(tmp_path):
    hides = homework_only(hides_total=True, enrollments=[{"type": "student", "computed_current_score": None, "computed_current_grade": None}])
    mine = elsewhere(read_whole(tmp_path, change=hides), EXAMS)
    line = stands(mine)
    assert line["estimate"] is True and line["score"] == "81.5" and "sum" not in line and "graded" not in line and line["site_score"] == ""  # the site shows no total of its own: Noir's sum of its scores is not said as the site's number
    alone = stands(read_whole(tmp_path / "alone", change=hides))
    assert alone["sum"] is True and alone["score"] == "97.5" and "estimate" not in alone

    def over(made):
        homework_only()(made)
        made["courses"][1].update({"over": True, "term": "Spring 2026", "term_start": "2026-03-30T07:00:00Z", "term_end": "2026-06-12T07:00:00Z",
                                   "enrollments": [{"type": "student", "computed_current_score": 99.0, "computed_final_score": 99.0, "computed_final_grade": "A"}]})
    past = elsewhere(read_whole(tmp_path / "past", change=over), EXAMS)
    past._state["gradescope"]["courses"][0]["term"] = "Spring 2026"
    line = stands(past)
    assert line["past"] == "2026-spring" and line["final"] is True and line["estimate"] is True and line["score"] == "81.5" and line["site_score"] == "99.0"
    # Scores of the same course's name in another term are no part of it.
    past._state["gradescope"]["courses"][0]["term"] = TERM
    assert "estimate" not in stands(past) and "leaves_out" not in stands(past)


def test_a_thing_with_no_date_at_the_site_takes_the_other_places_date_and_stands_where_that_puts_it(tmp_path):
    day = (NOW + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    groups = [{"id": "22", "name": "Midterms", "weight": 0, "assignments": [{**hw(91, "Midterm 1", None, points=110), "due_at": None, "submission_types": ["none"]}]}]
    mine = elsewhere(read_whole(tmp_path, change=homework_only(groups=groups)), [scored("Midterm 1", "", day, state=NOT_HANDED_IN)])
    due = mine.listing()["due"]
    rows = [one for one in [*due["items"], *due["undated"], *due["rest"]] if one["title"] == "Midterm 1"]
    assert len(rows) == 1 and rows[0]["source"] == "canvas" and rows[0]["due"] == day and rows[0] in due["items"] and rows[0]["also"] == ["Gradescope"]  # the site's row, on the day the other place gives


def test_a_thing_the_two_places_date_differently_is_placed_and_left_out_as_the_site_has_it(tmp_path):
    # Dated on other days at the two places, so two rows on the lists: in the grade the other place's score goes by what the site says of the thing.
    groups = [{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19)]},
              {"id": "22", "name": "Midterms", "weight": 0, "assignments": [hw(91, "Test A", None, points=100, days=-30), hw(92, "Test B", None, points=100, days=-9, omit=True)]}]
    mine = elsewhere(read_whole(tmp_path, change=homework_only(groups=groups)), [scored("Test A", "60 / 100", "2026-11-20T20:00:00Z"), scored("Test B", "10 / 100", "2026-12-10T20:00:00Z"), scored("Final", "80 / 100")])
    due = mine.listing()["due"]
    assert len([one for one in [*due["items"], *due["rest"]] if one["title"] == "Test A"]) == 2  # two rows: a wrong pair would hide real work
    told = detail(mine)
    assert [(row["title"], row["at"]) for row in told["parts"][1]["rows"]] == [("Test A", "Gradescope")] and told["unplaced"] == []  # by the part the site keeps it in: its own name says nothing
    assert "Test B" not in json.dumps(told) and stands(mine)["score"] == "75.0"  # left out of the grade by the site's own word, at either place


def test_a_part_a_score_was_put_in_that_the_course_no_longer_has_is_passed_over(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only()), [scored("Exam 1", "88 / 110"), scored("Final", "77 / 110")])
    exam = "gradescope:math240:exam 1:nodate"
    assert mine.place_score("canvas", "MATH 240", exam, "Midterms")["ok"]
    assert mine.set_shares("canvas", "MATH 240", [{"name": "Homework", "weight": 30}, {"name": "Exams", "weight": 70}])["ok"]
    told = detail(mine)
    assert [(row["title"], row["how"]) for row in told["parts"][1]["rows"]] == [("Exam 1", "name"), ("Final", "sort")] and told["unplaced"] == []  # their old word names no part of these: each goes by its name, or by what it is


def test_where_a_courses_work_was_never_read_the_other_places_scores_are_said_as_not_checked_against_its_total(tmp_path):
    # The made-up course of the term before: the site handed over its name and final grade, and none of its work.
    mine = elsewhere(read_whole(tmp_path), [scored("Final", "172 / 200", course="CHEM 142", own="90"), scored("Problem set 6", "9 / 10", "2026-07-27T07:59:00Z", course="CHEM 142", own="90"),
                                           scored("Survey", "", "2026-07-20T07:59:00Z", course="CHEM 142", own="90", state=NOT_HANDED_IN),
                                           # Neither of these is that course's: the same course's name in this term, and another course.
                                           scored("Retake quiz", "8 / 10", "2026-12-01T07:59:00Z", course="CHEM 142", own="91"), scored("Lab check", "5 / 5", "2026-12-02T07:59:00Z", course="BIO 201", own="101"),
                                           scored("Essay", "18 / 20", "2026-05-02T07:59:00Z", course="PHIL 101", own="92")],  # nor this: another course of that same term
                     courses=(("90", "CHEM 142"), ("91", "CHEM 142"), ("101", "BIO 201"), ("92", "PHIL 101")))
    mine._state["gradescope"]["courses"][0]["term"] = mine._state["gradescope"]["courses"][3]["term"] = "Spring 2026"
    line = stands(mine, "CHEM 142")
    assert line["score"] == "86.2" and line["final"] is True and line["unchecked"] == 2 and line["outside_from"] == ["Gradescope"]  # the site's own number, and what can't be told of it
    assert "estimate" not in line and "leaves_out" not in line and mine.course("canvas", "CHEM 142")["grade"] is None
    assert "unchecked" not in stands(read_whole(tmp_path / "alone"), "CHEM 142")  # with no other place's score there is nothing to say


# ---------------------------------------------------------------- what the review of 26 December 2026 found


def test_an_exam_is_known_by_the_names_courses_give_one():
    assert {sorts.sort_of(name) for name in ("Quiz3", "Quiz_3", "quiz3b", "Section_quiz_2")} == {sorts.QUIZ}
    exams = ["Midterm1", "Exam2", "Test1", "Exam_2", "MATH 240 Final", "Cumulative Final", "Fall 2026 Final", "Final - Fall 2026", "Final (Fall 2026)", "The Final", "In-class final", "MATH 240 A Final Exam", "Final v2", "Comprehensive Final (in person)"]
    assert [name for name in exams if sorts.sort_of(name) != sorts.EXAM] == []
    assert sorts.sort_of("Quiz3") == sorts.QUIZ and sorts.sort_of("Pretest1") == sorts.TO_HAND_IN
    work = ["Final project", "Final draft", "Final paper", "Lab 10 final", "Final presentation", "Portfolio final", "Contest entry", "Final reflection", "Group 3 final", "Latest version", "Attestation", "Homework 3 final"]
    assert [name for name in work if sorts.sort_of(name) != sorts.TO_HAND_IN] == []
    assert sorts.bare("MATH 240 Final", "MATH 240") == "Final" and sorts.bare("Final - Fall 2026", "MATH 240") == "Final" and sorts.bare("MATH 240", "MATH 240") == "MATH 240" and sorts.bare("Homework 240", "MATH 240") == "Homework 240"


def test_a_final_that_says_its_course_is_an_exam_in_its_own_part_and_is_never_drafted(tmp_path):
    names = ["Cumulative Final", "MATH 240 Final", "Midterm2", "Homework 9"]
    due = (NOW + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
    group = [{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19), *[hw(90 + at, name, None) for at, name in enumerate(names)]]}]
    for one in group[0]["assignments"][1:]:
        one["due_at"] = due
    found = {one["title"]: one for one in read_whole(tmp_path, change=homework_only(groups=group)).listing()["due"]["items"]}
    assert {name: found[name]["sort"] for name in names} == {"Cumulative Final": "exam", "MATH 240 Final": "exam", "Midterm2": "exam", "Homework 9": "hand_in"}
    # The other place's final is counted in the final's part, and not taken for a mark the site has.
    line = stands(elsewhere(read_whole(tmp_path / "too", change=homework_only()), [scored("MATH 240 Final", "55 / 100", due="2026-12-15T18:00:00Z")]))
    assert line["estimate"] is True and line["score"] == "69.2" and line["outside"] == 1  # (20 x 97.5 + 40 x 55) / 60


def test_an_exam_is_in_no_part_that_is_another_kinds_alone():
    where = lambda title, parts: grading.place(title, sorts.sort_of(title) == sorts.EXAM, parts, "", sorts.exams_part)[0]  # noqa: E731
    parts = lambda *names: [{"name": name, "weight": str(100 // len(names))} for name in names]  # noqa: E731
    assert where("Final", parts("Homework", "Exams", "Final project")) == "Exams"  # it was put in the project for sharing its word
    assert where("Final", parts("Homework", "Midterms", "Final paper")) == "Final paper"  # with no part of the exams' it can be in, the one its name is in
    assert where("Final", parts("Homework", "Midterms")) == "" and where("Midterm 1", parts("Homework", "Final exam")) == ""
    assert where("Final", parts("Homework", "Midterms", "Final exam")) == "Final exam" and where("Midterm 1", parts("Homework", "Exams")) == "Exams"


def site_course(groups, weighted=True, **more):
    return {"weighted": weighted, "groups": [{"id": str(at), "name": name, "weight": weight, "rules": rules, "assignments": [{"id": f"{at}{n}", "points_possible": of, "submission": {"workflow_state": "graded", "score": score}} for n, (score, of) in enumerate(scores)]}
                                                for at, (name, weight, rules, scores) in enumerate(groups)], **more}


def test_a_courses_scores_are_added_up_as_its_site_adds_them():
    # Extra credit over a hundred, a bonus worth no points, and the drop that helps most.
    assert grading.own_sum(site_course([("Homework", 40, {}, [(90, 100)]), ("Exams", 60, {}, [(80, 100)]), ("Extra credit", 5, {}, [(100, 100)])]))["score"] == "89.0"
    assert grading.own_sum(site_course([("Homework", 40, {}, [(90, 100)]), ("Exams", 50, {}, [(80, 100)])]))["score"] == "84.4"  # under a hundred: the parts there are stand for the whole
    assert grading.own_sum(site_course([("Work", 0, {}, [(180, 200)]), ("Bonus", 0, {}, [(10, 0)])], weighted=False)) == {"score": "95.0", "graded": 2}
    assert grading.own_sum(site_course([("Bonus", 0, {}, [(10, 0)])], weighted=False)) is None
    drop = {"drop_lowest": 1}
    assert grading.own_sum(site_course([("Labs", 100, drop, [(80, 100), (1, 5), (40, 100)])]))["score"] == "77.1"
    assert grading.own_sum(site_course([("Labs", 100, {"drop_highest": 1}, [(80, 100), (5, 5), (40, 100)])]))["score"] == "42.9"
    assert grading.own_sum(site_course([("Labs", 100, {"drop_lowest": 5}, [(8, 10), (9, 10)])]))["score"] == "90.0"  # never the last one
    kept = grading._dropped([(80, 100, "a"), (1, 5, "b"), (40, 100, "c")], {"drop_lowest": 1, "never_drop": ["c"]}, best=True)
    assert [row[2] for row in kept] == ["a", "c"]
    weights = [{"name": "Homework", "weight": "40"}, {"name": "Exams", "weight": "60"}, {"name": "Extra credit", "weight": "5"}]
    rows = [{"id": name, "part": name, "earned": earned, "possible": 100} for name, earned in (("Homework", 90), ("Exams", 80), ("Extra credit", 100))]
    assert grading.estimate(weights, rows)["score"] == "89.0"


def test_a_part_that_says_which_scores_count_after_its_name_is_read_so():
    told = grading.weights_in_text("Homework 20%\nQuizzes (best 2 of 3) 20%\nMidterms (higher of the two counts) 30%\nFinal exam 30%")
    assert told == [{"name": "Homework", "weight": "20"}, {"name": "Quizzes", "weight": "20", "pick": "best", "count": 2, "of": "Quizzes"},
                    {"name": "Midterms", "weight": "30", "pick": "best", "count": 1, "of": "Midterms"}, {"name": "Final exam", "weight": "30"}]
    behind = grading.weights_in_text("Homework 40%\nQuizzes, best 2 of 3: 20%\nFinal exam 40%")
    assert behind[1] == {"name": "Quizzes", "weight": "20", "pick": "best", "count": 2, "of": "Quizzes"}
    # A line that only speaks of the best of something is no rule, and a dropped lowest is still that.
    plain = grading.weights_in_text("Homework (lowest two dropped) 40%\nProject (your best work) 20%\nFinal exam (on paper) 40%")
    assert plain == [{"name": "Homework", "weight": "40", "drop": 2}, {"name": "Project", "weight": "20"}, {"name": "Final exam", "weight": "40"}]


def test_the_grades_own_list_is_taken_and_never_a_rubric_that_comes_to_a_hundred_too():
    names = lambda text: [one["name"] for one in grading.weights_in_text(text)]  # noqa: E731
    # A part broken down right under it: the pieces are what each counts for.
    assert names("Homework 40%\nExams 60%\nMidterm 1 20%\nMidterm 2 20%\nFinal 20%") == ["Homework", "Midterm 1", "Midterm 2", "Final"]
    assert names("Exams 60%\nMidterm 1 20%\nMidterm 2 20%\nFinal 20%\nHomework 40%") == ["Midterm 1", "Midterm 2", "Final", "Homework"]
    assert names("Homework 20%\nQuizzes 10%\nParticipation 10%\nMidterm 20%\nFinal 40%") == ["Homework", "Quizzes", "Participation", "Midterm", "Final"]  # a coincidence of shares is no breakdown
    rubric = "Essay rubric\nThesis 25%\nEvidence 25%\nStyle 25%\nMechanics 25%"
    grade = "Grading\nHomework 40%\nMidterm 25%\nFinal 35%"
    assert names(f"{grade}\n\nWelcome.\nRead on.\nMore words.\n{rubric}") == names(f"{rubric}\nWelcome.\nRead on.\nMore words.\n{grade}") == ["Homework", "Midterm", "Final"]
    assert names(rubric) == [] and names("Each essay is graded as follows\nThesis 50%\nStyle 50%") == []
    assert names("Labs 30%\nExams 70%") == ["Labs", "Exams"]  # with no word over it, a course's own parts are enough


def test_a_page_about_one_project_is_never_the_syllabuss_shares(tmp_path):
    def change(made):
        homework_only(syllabus="<p>Welcome to the course.</p>")(made)
        made["courses"][1]["pages"] = [{"title": "Final project guidelines", "url": "final-project", "front": False, "body": "<ul><li>Proposal 20%</li><li>Report 50%</li><li>Presentation 30%</li></ul>"}]
    mine = read_whole(tmp_path, change=change)
    assert next(one for one in mine._state["canvas"]["makeup"] if one["course"] == "MATH 240")["shares"] == []


def test_a_course_that_ended_with_work_still_unmarked_shows_the_grade_so_far(tmp_path):
    exam = {**hw(83, "Final exam", None, points=200, days=-3), "submission_types": ["on_paper"]}
    groups = [{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19), exam]}]
    totals = [{"type": "student", "computed_current_score": 94.0, "computed_current_grade": "A", "computed_final_score": 56.4, "computed_final_grade": "F"}]
    line = stands(read_whole(tmp_path, change=homework_only(groups=groups, over=True, enrollments=totals)))
    assert (line["score"], line["grade"], line.get("final")) == ("94.0", "A", None)
    marked = [{**groups[0], "assignments": [groups[0]["assignments"][0], {**exam, "submission": graded(100)}]}]
    line = stands(read_whole(tmp_path / "marked", change=homework_only(groups=marked, over=True, enrollments=totals)))
    assert (line["score"], line["grade"], line["final"]) == ("56.4", "F", True)


def test_a_line_nobody_marks_keeps_no_course_from_its_final_grade(tmp_path):
    # Beside three hundred points that were marked: an attendance line that never is, and one reading that never was.
    marked = [hw(81, "Homework 1", 80, points=100), hw(82, "Final exam", 120, points=200)]
    totals = [{"type": "student", "computed_current_score": 91.0, "computed_current_grade": "A-", "computed_final_score": 62.0, "computed_final_grade": "D-"}]
    waits = {"submission": {"workflow_state": "submitted", "submitted_at": "2026-12-01T10:00:00Z"}}
    for at, (left, final) in enumerate([({**hw(83, "Attendance", None, points=100), "submission_types": ["on_paper"]}, True), ({**hw(83, "Reading response 4", None, points=5), **waits}, True), ({**hw(83, "Term paper", None, points=100), **waits}, False)]):
        line = stands(read_whole(tmp_path / str(at), change=homework_only(groups=[{"id": "21", "name": "Everything", "weight": 0, "assignments": [*marked, left]}], over=True, enrollments=totals)))
        assert (line["score"], line["grade"], bool(line.get("final"))) == (("62.0", "D-", True) if final else ("91.0", "A-", False)), left["name"]
    # By weights, what waits weighs as much as its part of the grade does.
    parts = lambda weight: [{"id": "21", "name": "Work", "weight": 100 - weight, "assignments": marked}, {"id": "22", "name": "Papers", "weight": weight, "assignments": [{**hw(83, "Term paper", None, points=10), **waits}]}]  # noqa: E731
    for weight, score in ((30, "91.0"), (4, "62.0")):
        assert stands(read_whole(tmp_path / f"w{weight}", change=homework_only(groups=parts(weight), over=True, weighted=True, enrollments=totals)))["score"] == score


def test_a_course_of_a_term_nothing_places_takes_no_scores_of_the_last_time_it_was_taken(tmp_path):
    here, before = terms.practice_names(NOW)

    def change(made):
        homework_only()(made)
        made["courses"][1].update(term="Default Term", term_start="", term_end="")
    # A column with no score there, and last term's exam of that name at the other place, are not one thing.
    apart = elsewhere(read_whole(tmp_path / "apart", change=lambda made: (change(made), made["courses"][1]["groups"][0]["assignments"].append({**hw(88, "Midterm 1", None), "due_at": None}))), [scored("Quiz 1", "9 / 10", term=here), {**scored("Midterm 1", "35 / 110", own="90", term=before), "id": "gradescope:math240:midterm 1 before:nodate"}])
    apart._state["gradescope"]["courses"] += [{"id": "90", "name": "MATH 240", "full": "", "term": before, "unread": False, "left": 0}]
    (column,) = [one for one in [*apart.listing()["due"]["undated"], *apart.listing()["due"]["items"], *apart.listing()["due"]["rest"]] if one["id"] == "canvas:assignment:88"]
    assert not column.get("merged") and not column.get("score")
    (last,) = [one for one in [*apart.listing()["due"]["undated"], *apart.listing()["due"]["rest"]] if one["id"].endswith("midterm 1 before:nodate")]
    assert not last.get("part")  # nor is last term's called by this term's list
    now = [scored("Midterm 1", "99 / 110", term=here)]
    then = [{**scored("Midterm 2", "35 / 110", own="90", term=before), "id": "gradescope:math240:midterm 2 before:nodate"}]
    mine = elsewhere(read_whole(tmp_path, change=change), now + then)
    mine._state["gradescope"]["courses"].append({"id": "90", "name": "MATH 240", "full": "", "term": before, "unread": False, "left": 0})
    line = stands(mine)
    assert line["outside"] == 1 and line["counted"] == 3 and line["score"] == "92.5"  # homework 97.5 at 20, this term's midterm 90 at 40


def taken_twice(made):
    """The made-up calculus course, and the same course a term earlier with other shares, other scores and its own grade."""
    homework_only()(made)
    now = made["courses"][1]
    old = {**now, "id": "12", "term": terms.practice_names(NOW)[1], "term_start": "", "term_end": "", "over": True, "syllabus": SHARES.replace("Homework: 20%", "Homework: 80%").replace("Midterms: 40%", "Midterms: 10%").replace("Final exam: 40%", "Final exam: 10%"),
           "enrollments": [{"type": "student", "computed_current_score": 61.0, "computed_current_grade": "D", "computed_final_score": 61.0, "computed_final_grade": "D"}], "groups": [{"id": "71", "name": "Homework", "weight": 0, "assignments": [hw(71, "Homework 1", 10, days=-200)]}]}
    made["courses"].insert(0, old)


def test_a_course_taken_twice_has_a_grade_and_a_page_for_each_term(tmp_path):
    before = terms.practice_names(NOW)[1]
    mine = elsewhere(read_whole(tmp_path, change=taken_twice), EXAMS)
    lines = {line.get("term"): line for line in mine.listing()["due"]["standing"] if line["course"] == "MATH 240"}
    assert lines[TERM]["score"] == "81.5" and lines[TERM]["estimate"] is True  # by this term's shares, though last term's course is listed first
    assert lines[before]["score"] == "61.0" and lines[before]["final"] is True and "estimate" not in lines[before]
    now, old = mine.course("canvas", "MATH 240"), mine.course("canvas", "MATH 240", terms.key_of(before))
    assert now["term"] == TERM and now["standing"]["score"] == "81.5" and [part["weight"] for part in now["grade"]["parts"]] == ["20", "40", "40"] and len(now["work"]) == 2
    assert old["term"] == before and old["standing"]["score"] == "61.0" and [one["title"] for one in old["work"]] == ["Homework 1"] and [part["weight"] for part in old["grade"]["parts"]] == ["80", "10", "10"]
    # The user's own shares are of the course as it was taken then.
    assert mine.set_shares("canvas", "MATH 240", [{"name": "Everything", "weight": 60}, {"name": "Exams", "weight": 40}], TERM)["ok"]
    assert [part["name"] for part in mine.course("canvas", "MATH 240")["grade"]["parts"]] == ["Everything", "Exams"] and [part["weight"] for part in mine.course("canvas", "MATH 240", terms.key_of(before))["grade"]["parts"]] == ["80", "10", "10"]
    assert mine.set_shares("canvas", "MATH 240", [], TERM)["ok"] and [part["weight"] for part in mine.course("canvas", "MATH 240")["grade"]["parts"]] == ["20", "40", "40"]
    # And a term's things are called by the parts of the course as it was taken then.
    mine.set_shares("canvas", "MATH 240", [{"name": "Everything", "weight": 60}, {"name": "Exams", "weight": 40}], TERM)
    assert {one["term"]: one["by"] for one in mine._parts()["math240"]} == {TERM: "you", before: "syllabus"}
    mine.set_shares("canvas", "MATH 240", [], TERM)
    # Said before a term was kept with it, their word goes when it is taken back.
    mine._marks["shares"]["math240"] = [{"name": "Everything", "weight": "60"}, {"name": "Exams", "weight": "40"}]
    assert mine.set_shares("canvas", "MATH 240", [], TERM)["ok"] and mine.course("canvas", "MATH 240")["grade"]["yours"] is False
    # And the window asks for each term's by itself.
    bridge = workspace.Bridge(SavedWorkspace(None))
    bridge._connections = mine
    assert bridge.course_whole(["canvas"], "MATH 240", terms.key_of(before))["term"] == before and bridge.course_whole(["canvas"], "MATH 240")["term"] == TERM
    assert bridge.set_shares("canvas", "MATH 240", [{"name": "All", "weight": 60}, {"name": "Exams", "weight": 40}], before)["ok"]
    assert [part["name"] for part in mine.course("canvas", "MATH 240", terms.key_of(before))["grade"]["parts"]] == ["All", "Exams"] and mine.course("canvas", "MATH 240")["grade"]["yours"] is False
    asked = []
    mine.course_pictures = lambda *told: asked.append(told) or {"ok": True, "pics": {}}
    bridge.course_pictures("canvas", "MATH 240", ["0/p1"], terms.key_of(before))
    del mine.course_pictures
    looked, real = [], mine.course
    mine.course = lambda *told: looked.append(told) or real(*told)
    mine.course_pictures("canvas", "MATH 240", ["0/p1"], terms.key_of(before))
    assert looked == [("canvas", "MATH 240", terms.key_of(before))]
    assert asked == [("canvas", "MATH 240", ["0/p1"], terms.key_of(before))]


def test_news_of_the_other_courses_is_told_when_a_course_joins(tmp_path):
    fresh = hw(84, "Homework 9", None, days=2)
    start = homework_only(groups=[{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19), hw(82, "Homework 2", None, days=-3)]}])
    later = homework_only(groups=[{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19), hw(82, "Homework 2", 20, days=-3), fresh]}])

    def without(made):
        start(made)
        del made["courses"][0]
    mine = read_whole(tmp_path, change=without)
    made, _ = canvas_whole.practice(NOW)
    later(made)
    # What an earlier way listed of the course that joins, before anything told whether it was marked: its old marks are no news either.
    listed = canvas_whole.items_of(copy.deepcopy(made), NOW)["items"]
    mine._state["canvas"]["items"] += [{key: value for key, value in one.items() if key not in ("graded", "score")} for one in listed if one["course"] == "BIO 201"]
    assert any(one.get("graded") for one in listed if one["course"] == "BIO 201")
    hand(tmp_path, made, at="2026-12-23T08:50:00Z")
    mine.check("canvas", True)
    rows = {one["title"]: one for one in [*mine.listing()["due"]["items"], *mine.listing()["due"]["rest"]]}
    assert rows["Homework 9"]["first"] == STAMP and rows["Homework 2"]["posted"] == STAMP
    assert all(not one.get("first") and not one.get("posted") for one in rows.values() if one["course"] == "BIO 201")  # the one that joined is where it starts


def test_a_score_placed_from_a_row_of_two_places_goes_by_its_name_again(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only(groups=[{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", 19), hw(85, "Midterm 1", None)]}])), [scored("Midterm 1", "88 / 110")])
    row = next(one for one in [*mine.listing()["due"]["items"], *mine.listing()["due"]["rest"]] if one["title"] == "Midterm 1")
    assert row["merged"] and mine.part_as([row["id"]], "Final exam")["ok"]
    part = lambda: next(part["name"] for part in detail(mine)["parts"] if any(each["title"] == "Midterm 1" for each in part["rows"]))  # noqa: E731
    assert part() == "Final exam" and mine.place_score("canvas", "MATH 240", row["id"], "")["ok"] and part() == "Homework"  # where its site keeps it


def test_where_only_the_other_place_has_marked_anything_the_estimate_is_still_said(tmp_path):
    nothing = homework_only(groups=[{"id": "21", "name": "Homework", "weight": 0, "assignments": [hw(81, "Homework 1", None)]}], enrollments=[{"type": "student"}])
    line = stands(elsewhere(read_whole(tmp_path, change=nothing), EXAMS))
    assert line["estimate"] is True and line["score"] == "77.5" and line["site_score"] == "" and line["outside"] == 3
