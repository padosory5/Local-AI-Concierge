"""This term's courses and the past ones, a course's whole work, whose a grade is, and what is an exam (23 December 2026).

The user, on their own school work the day the course reader was built: courses of quarters long over stood on the
Assignments page and under Grades; "I can't see my overall score still"; "the assignments for each course are not all
showing up"; and a final's bubble sheet stood under To hand in. Traced on a copy of what their Noir kept: Gradescope's
check lists the two newest terms and a thing with no date never left a list; their course site was read by its calendar
link, which tells no grade; a course's work left the page two weeks after it was due; and "FINAL BUBBLE" held no exam
word. Everything here is made up, and nothing of theirs is in it."""

from datetime import datetime, timezone

import pytest

from concierge.browser.host import Host
from concierge.connections import NOT_LISTED, Connections, canvas, canvas_whole, grading, markup, shape, sorts, terms
from tests.test_course_reader import home

NOW = datetime(2026, 12, 23, 9, 0, tzinfo=timezone.utc)
FALL = {"name": "Autumn 2026", "start": "2026-09-30T07:00:00Z", "end": "2026-12-19T08:00:00Z"}
WINTER = {"name": "Winter 2027", "start": "2027-01-04T08:00:00Z", "end": "2027-03-20T07:00:00Z"}
SPRING = {"name": "Spring 2026", "start": "2026-03-30T07:00:00Z", "end": "2026-06-12T07:00:00Z"}


def said(told, now=NOW):
    return [(row["name"], "+".join(word for word, yes in (("now", row["current"]), ("past", row["past"])) if yes)) for row in terms.listed(terms.gather(told), now)]


# ---------------------------------------------------------------- which term is now


def test_two_names_are_one_term_when_they_say_the_same_season_and_year():
    assert {terms.key_of(name) for name in ("Fall 2026", "Autumn 2026", "AUT26", "Au 26", "2026 Fall", "FA26", "autumn  '26")} == {"2026-fall"}
    assert terms.key_of("Spring 2024") == "2024-spring" and terms.key_of("SP24") == "2024-spring" and terms.key_of("Winter 2027") == "2027-winter" and terms.key_of("Summer 2026") == "2026-summer"
    assert terms.key_of("2026년 2학기") == "2026-fall" and terms.key_of("2026년 1학기") == "2026-spring"
    assert terms.key_of("Default Term") == "default term" and terms.key_of("Fallout studies 2026") == "fallout studies 2026" and terms.key_of(None) == ""
    # Told by two places, it is listed once, by the first name given, with the dates either gave.
    assert terms.gather([{"name": "Fall 2026"}, FALL]) == [{"name": "Fall 2026", "key": "2026-fall", "start": FALL["start"], "end": FALL["end"]}]
    assert terms.gather([{"name": ""}, {"start": "x"}, "nonsense", None]) == [] and terms.gather("nonsense") == []
    assert terms.made("Odd", "2026-12-01T00:00:00Z", "2026-01-01T00:00:00Z") == {"name": "Odd", "key": "odd", "start": "", "end": ""}  # dates that can't be a term's are none


def test_the_term_in_progress_is_now_and_between_two_terms_none_is():
    told = [FALL, WINTER, SPRING]
    assert said(told, datetime(2026, 11, 2, tzinfo=timezone.utc)) == [("Winter 2027", ""), ("Autumn 2026", "now"), ("Spring 2026", "past")]
    # Four days after it ended, with the next still to begin, it is over: until 27 December 2026 it stayed the one that is now, and what
    # the user had missed in it stood on Home all through the break.
    assert said(told) == [("Winter 2027", ""), ("Autumn 2026", "past"), ("Spring 2026", "past")]
    assert said(told, datetime(2027, 1, 5, tzinfo=timezone.utc)) == [("Winter 2027", "now"), ("Autumn 2026", "past"), ("Spring 2026", "past")]
    assert said([WINTER], NOW) == [("Winter 2027", "now")]  # only one to come: it is the one there is
    later = {"name": "Spring 2027", "start": "2027-03-29T07:00:00Z", "end": "2027-06-11T07:00:00Z"}
    assert said([WINTER, later], NOW) == [("Spring 2027", ""), ("Winter 2027", "now")]  # of two still to come, the first
    # A short session that began later and is over, beside a long term still going: the one going is now, and the session is past.
    year = {"name": "2026-27 Academic Year", "start": "2026-08-20T07:00:00Z", "end": "2027-06-15T07:00:00Z"}
    session = {"name": "December intensive", "start": "2026-12-01T08:00:00Z", "end": "2026-12-15T08:00:00Z"}
    assert dict(said([year, session])) == {"2026-27 Academic Year": "now", "December intensive": "past"}
    # One that has not begun is not past, though the term that is now is placed after it by its name alone.
    early = {"name": "Early start session", "start": "2026-09-01T00:00:00Z"}
    assert dict(said([{"name": "Fall 2026"}, early], datetime(2026, 8, 20, tzinfo=timezone.utc))) == {"Fall 2026": "now", "Early start session": ""}


def on(text):
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


OPENED_EARLY = {"name": "Winter 2027", "start": "2026-01-05T08:00:00Z", "end": "2027-03-27T07:00:00Z"}  # a school that opens a course a year before it is taught
SPRING_27 = {"name": "Spring 2027", "start": "2026-03-30T07:00:00Z", "end": "2027-06-12T07:00:00Z"}


def test_a_quarter_is_not_over_while_its_own_last_day_or_its_work_is_still_to_come():
    # The review of 26 December 2026: a spring course that appeared in March took winter's homework and final off the list.
    assert said([OPENED_EARLY, SPRING_27], on("2027-03-08")) == [("Spring 2027", ""), ("Winter 2027", "now")]
    assert said([OPENED_EARLY, SPRING_27], on("2027-03-29")) == [("Spring 2027", "now"), ("Winter 2027", "past")]
    # By names alone: a school with a winter term is on quarters, and its spring begins late in March and its summer in June.
    names = [{"name": "Winter 2027"}, {"name": "Spring 2027"}, {"name": "Summer 2027"}]
    now = lambda told, day: next((name for name, how in said(told, on(day)) if "now" in how), "a break")  # noqa: E731
    assert [now(names, day) for day in ("2027-01-02", "2027-03-08", "2027-04-01", "2027-06-01", "2027-06-20")] == ["Winter 2027", "Winter 2027", "Spring 2027", "Spring 2027", "Summer 2027"]
    # One with semesters is not: its spring begins in January, and its finals in May are not summer's.
    assert [now(names[1:] + [{"name": "Fall 2026"}], day) for day in ("2026-12-24", "2026-12-28", "2027-01-20", "2027-05-10", "2027-05-20")] == ["Fall 2026", "a break", "Spring 2027", "Spring 2027", "Summer 2027"]
    # Nor does one winter term of years ago put it on quarters, nor two weeks of January taken beside its semesters.
    semesters = [{"name": "Fall 2026"}, {"name": "Spring 2027"}]
    assert now([*semesters, {"name": "Winter 2024"}], "2027-02-10") == "Spring 2027" and now([*semesters, {"name": "Winter 2027", "start": "2027-01-02T00:00:00Z", "end": "2027-01-16T00:00:00Z"}], "2027-02-10") == "Spring 2027"
    assert now([*semesters, {"name": "Winter 2027"}], "2027-02-10") == "Winter 2027"
    first = lambda *among: terms.begins("Spring 2027", "", [{"name": name} for name in among]).date().isoformat()  # noqa: E731
    assert first("Winter 2027") == "2027-03-20" and first("Winter 2020") == first("Fall 2026") == "2027-01-01"
    # And whatever a name says, a term told by it alone isn't over while its work is still to come, but for a year long gone.
    busy = [{**names[0], "key": "2027-winter", "start": "", "end": "", "busy": True}, {"name": "Spring 2027", "key": "2027-spring", "start": "", "end": ""}, {"name": "Winter 2025", "key": "2025-winter", "start": "", "end": "", "busy": True}]
    assert terms.past_keys(busy, on("2027-03-24")) == {"2025-winter"}


def test_this_quarters_work_stays_on_the_list_when_the_next_quarters_course_appears(tmp_path):
    def change(made):
        work = lambda ident, name, due: {"id": ident, "name": name, "due_at": due, "points_possible": 10, "submission_types": ["online_upload"], "html_url": f"https://canvas.practice.example/courses/9/assignments/{ident}", "submission": {"workflow_state": "unsubmitted"}}  # noqa: E731
        one = lambda ident, code, term, start, end, rows: {"id": ident, "name": code, "code": code, "term": term, "term_start": start, "term_end": end, "syllabus": "", "enrollments": [{"type": "student", "computed_current_score": 91.0}], "weighted": False, "modules": [], "groups": [{"id": f"{ident}1", "name": "Homework", "weight": 0, "assignments": rows}]}  # noqa: E731
        made["courses"][:] = [one("9", "MATH 240", "Winter 2027", OPENED_EARLY["start"], OPENED_EARLY["end"], [work("90", "Homework 8", "2027-03-10T23:59:00Z"), work("91", "Final project", "2027-03-16T23:59:00Z")]),
                              one("10", "CIVE 310", "Spring 2027", SPRING_27["start"], SPRING_27["end"], [])]
    due = read_whole(tmp_path, change=change, now=on("2027-03-08T12:00")).listing()["due"]
    assert [one["title"] for one in due["items"]] == ["Homework 8", "Final project"] and not any(one.get("past") for one in [*due["items"], *due["standing"]])


def test_a_quarter_told_by_its_name_alone_is_not_over_while_its_final_is_still_to_come(tmp_path):
    def change(made):
        one = lambda ident, code, term, rows: {"id": ident, "name": code, "code": code, "term": term, "syllabus": "", "enrollments": [{"type": "student", "computed_current_score": 91.0}], "weighted": False, "modules": [], "groups": [{"id": f"{ident}1", "name": "Homework", "weight": 0, "assignments": rows}]}  # noqa: E731
        final = {"id": "91", "name": "Final project", "due_at": "2027-03-26T23:59:00Z", "points_possible": 10, "submission_types": ["online_upload"], "html_url": "https://canvas.practice.example/courses/9/assignments/91", "submission": {"workflow_state": "unsubmitted"}}
        made["courses"][:] = [one("9", "MATH 240", "Winter 2027", [final]), one("10", "CIVE 310", "Spring 2027", [])]
    mine = read_whole(tmp_path, change=change, now=on("2027-03-24T12:00"))  # its spring began on the 20th
    assert [one["title"] for one in mine.listing()["due"]["items"]] == ["Final project"]


@pytest.mark.parametrize("name, group", [("HW3_test_cases", "Homework"), ("Lab5_test_report", "Homework"), ("Midterm_review", "Homework"), ("unit_tests", ""), ("HW_exam_prep", ""), ("Project_test_plan", "")])
def test_work_about_a_test_is_work_however_its_name_is_joined(name, group):
    assert sorts.sort_of(name, "assignment", group) == sorts.TO_HAND_IN


def test_a_season_and_a_year_are_read_with_the_words_schools_put_between_them():
    # Read as no term at all, a course of "Fall Semester 2026" never met the other place's "Fall 2026", and its exams there were
    # left out of its grade with nothing said (the review of 26 December 2026).
    assert {terms.key_of(name) for name in ("Fall Semester 2026", "Fall Term 2026", "Fall 2026", "Fall Full Term 2026", "2026 Fall Semester", "Fall Session A 2026")} == {"2026-fall"}
    assert terms.key_of("Winter Quarter 2027") == "2027-winter" and terms.key_of("Summer Session I 2026") == "2026-summer" and terms.key_of("Summer Session 2 2026") == "2026-summer"
    assert terms.key_of("Fall fashion show 2026") == "fall fashion show 2026"
    assert terms.key_of("Winter 2026") == "2026-winter" and terms.order({"name": "Winter 2026", "start": "2026-12-14T00:00:00Z", "end": "2027-01-15T00:00:00Z"}) > 2026.9  # named by the December it begins in


def test_a_term_nothing_can_place_is_never_said_to_be_coming():
    told = {row["name"]: row["coming"] for row in terms.listed(terms.gather([{"name": "Default Term"}, {"name": "202710"}, FALL, WINTER]), NOW)}
    assert told == {"Default Term": False, "202710": False, "Autumn 2026": False, "Winter 2027": True}


def test_terms_told_by_name_alone_are_placed_by_their_season_and_year():
    assert said([{"name": "Fall 2026"}, {"name": "Spring 2024"}]) == [("Fall 2026", "now"), ("Spring 2024", "past")]  # the user's own two, as Gradescope names them
    assert said([{"name": "Winter 2027"}, {"name": "Fall 2026"}]) == [("Winter 2027", ""), ("Fall 2026", "now")]  # a winter that has not begun is not now, and not past
    assert said([{"name": "Winter 2027"}, {"name": "Fall 2026"}], datetime(2027, 1, 6, tzinfo=timezone.utc)) == [("Winter 2027", "now"), ("Fall 2026", "past")]
    # A fall of this year has not begun in May, though its year has.
    assert said([{"name": "Fall 2026"}, {"name": "Spring 2026"}], datetime(2026, 5, 1, tzinfo=timezone.utc)) == [("Fall 2026", ""), ("Spring 2026", "now")]
    # A name-only term and a dated one of the same season are one; a name older than the dated one that is now is past.
    assert said([FALL, {"name": "Fall 2026"}, {"name": "Spring 2024"}, WINTER], on("2026-12-10")) == [("Winter 2027", ""), ("Autumn 2026", "now"), ("Spring 2024", "past")]


def test_a_term_in_progress_is_never_past_and_one_nothing_can_place_is_never_past():
    year = {"name": "2026-27 Academic Year", "start": "2026-08-20T07:00:00Z", "end": "2027-06-15T07:00:00Z"}
    assert dict(said([year, {**FALL, "end": "2026-12-30T08:00:00Z"}, SPRING])) == {"2026-27 Academic Year": "", "Autumn 2026": "now", "Spring 2026": "past"}
    assert dict(said([{"name": "Default Term"}, FALL, SPRING], on("2026-12-10"))) == {"Default Term": "", "Autumn 2026": "now", "Spring 2026": "past"}
    assert dict(said([{"name": "Default Term"}, FALL, SPRING])) == {"Default Term": "", "Autumn 2026": "past", "Spring 2026": "past"}  # nor in a break
    assert said([{"name": "Default Term"}]) == [("Default Term", "")] and terms.now_of(terms.gather([{"name": "Default Term"}]), NOW) == ""
    assert terms.past_keys(terms.gather([FALL, SPRING, {"name": "Spring 2024"}]), on("2026-12-10")) == {"2026-spring", "2024-spring"}
    assert terms.past_keys(terms.gather([FALL, SPRING, {"name": "Spring 2024"}]), NOW) == {"2026-fall", "2026-spring", "2024-spring"}


# ---------------------------------------------------------------- what is an exam


@pytest.mark.parametrize("name", ["Statics 210 FINAL BUBBLE - F26", "MT1 BUBBLE", "Final FR", "Final Part 2", "Final (written)", "Final - multiple choice", "Final bubble sheet", "Midterm 2 Scantron",
                                  "Final 2", "final", "Final Exam"])
def test_an_exam_is_one_by_its_name_whichever_part_of_it_the_name_says(name):
    assert sorts.sort_of(name) == sorts.EXAM


@pytest.mark.parametrize("name", ["Final project", "Final draft", "Final Presentation", "Final Lab Report", "Final reflection", "Homework 7: Final cleanup", "Finalize your team", "Bubble sort homework",
                                  "Final Exam Review Worksheet", "Lab 4 - the write-up", "Final portfolio"])
def test_work_called_final_is_still_work(name):
    assert sorts.sort_of(name) == sorts.TO_HAND_IN


def test_the_places_own_words_settle_what_a_name_does_not():
    # The part of the grade it is in, where that part is the exams' own; and whether anything is handed in for it there at all.
    assert sorts.sort_of("Unit 2", "", "Exams") == sorts.EXAM and sorts.sort_of("Unit 2", "", "Midterms and Final") == sorts.EXAM and sorts.sort_of("Unit 2", "", "Tests & Quizzes (40%)") == sorts.EXAM
    assert sorts.sort_of("Lab 3", "", "Labs and quizzes") == sorts.TO_HAND_IN and sorts.sort_of("Unit 2", "", "Homework") == sorts.TO_HAND_IN
    assert sorts.sort_of("Exam 1 corrections", "", "Exams") == sorts.TO_HAND_IN  # work about an exam is still work, whatever part it is in
    assert sorts.sort_of("Clicker points", "", "Lecture", True) == sorts.OTHER and sorts.sort_of("Clicker points", "", "Lecture", False) == sorts.TO_HAND_IN
    assert sorts.sort_of("Unit 2", "", "Exams", True) == sorts.EXAM and sorts.sort_of("Attendance week 3", "", "Exams", True) == sorts.OTHER
    assert [sorts.exams_part(name) for name in ("Exams", "Quizzes", "Final Exam (30%)", "In-class exams", "Exam corrections", "Labs and quizzes", "Homework", "", None)] == [True, True, True, True, False, False, False, False, False]


# ---------------------------------------------------------------- a grade from the scores a site shows


def work(ident, score, points, **more):
    return {"id": str(ident), "points_possible": points, "submission": {"workflow_state": "graded", "score": score}, **more}


def test_noirs_sum_is_the_sites_own_arithmetic_on_the_scores_it_shows():
    labs = {"name": "Labs", "weight": 40, "assignments": [work(1, 10, 10), work(2, 5, 10), work(3, 8, 10)]}
    exams = {"name": "Exams", "weight": 60, "assignments": [work(4, 80, 100), {"id": "5", "points_possible": 100, "submission": {"workflow_state": "unsubmitted"}}]}
    weighted = {"weighted": True, "groups": [labs, exams, {"name": "Final", "weight": 0, "assignments": []}]}
    assert grading.own_sum(weighted) == {"score": "78.7", "graded": 4}  # (40 x 23/30 + 60 x 80/100) / 100
    assert grading.own_sum({**weighted, "weighted": False}) == {"score": "79.2", "graded": 4}  # every point alike: 103 of 130
    # A part with nothing graded yet takes no share: the rest are weighed among themselves, as the site does it.
    assert grading.own_sum({"weighted": True, "groups": [labs, {"name": "Exams", "weight": 60, "assignments": []}]}) == {"score": "76.7", "graded": 3}
    # A part's own rule drops its lowest, never the last one left and never one the rule keeps.
    dropping = {"weighted": True, "groups": [{**labs, "rules": {"drop_lowest": 1}}, exams]}
    assert grading.own_sum(dropping) == {"score": "84.0", "graded": 3}  # 5 of 10 dropped: 40 x 18/20 + 60 x 0.8
    assert grading.own_sum({"weighted": True, "groups": [{**labs, "rules": {"drop_lowest": 1, "never_drop": ["2"]}}, exams]}) == {"score": "78.0", "graded": 3}  # the 8 goes instead
    assert grading.own_sum({"groups": [{"assignments": [work(1, 7, 10)], "rules": {"drop_lowest": 3}}]}) == {"score": "70.0", "graded": 1}
    # The lowest is the lowest share of its points, not the fewest points: 15 of 30 goes, and 9 of 10 stays.
    assert grading.own_sum({"groups": [{"assignments": [work(1, 9, 10), work(2, 15, 30)], "rules": {"drop_lowest": 1}}]}) == {"score": "90.0", "graded": 1}
    assert grading.own_sum({"groups": [{"assignments": [work(1, 9, 10), work(2, 2, 10)], "rules": {"drop_highest": 1}}]}) == {"score": "20.0", "graded": 1}


def test_noirs_sum_counts_only_what_is_graded_and_counts():
    left_out = [work(1, 10, 10, omit=True), work(2, 10, 10, grading_type="not_graded"), {"id": "3", "points_possible": 10, "submission": {"workflow_state": "graded", "score": 3, "excused": True}},
                {"id": "4", "points_possible": 10, "submission": {"workflow_state": "submitted", "score": None}}, {"id": "5", "points_possible": None, "submission": {"workflow_state": "graded", "score": 4}},
                {"id": "6", "points_possible": 10, "submission": {"workflow_state": "graded", "score": True}}, "nonsense",
                {"id": "8", "points_possible": 10, "submission": {"workflow_state": "pending_review", "score": 2}}]  # handed in again: the score it shows is the old one's
    assert grading.own_sum({"groups": [{"assignments": left_out}]}) is None
    assert grading.own_sum({"groups": [{"assignments": [*left_out, work(7, 9, 10)]}]}) == {"score": "90.0", "graded": 1}
    assert grading.own_sum({"groups": [{"assignments": [work(1, 2, 0), work(2, 8, 10)]}]}) == {"score": "100.0", "graded": 2}  # extra credit: points earned of none possible
    assert grading.own_sum({"weighted": True, "groups": [{"weight": 0, "assignments": [work(1, 9, 10)]}]}) is None  # weights that come to nothing
    assert grading.own_sum({}) is None and grading.own_sum({"groups": "nonsense"}) is None and grading.own_sum({"groups": [None, {"assignments": "x"}]}) is None


# ---------------------------------------------------------------- the parts of the grade a syllabus lists


def parts(page):
    return [(one["name"], one["weight"]) for one in grading.weights_in(markup.blocks_of(page, ""))]


def test_a_syllabus_breakdown_is_read_where_its_parts_come_to_a_hundred():
    assert parts("<table><tr><th>Part</th><th>Share</th></tr><tr><td>Labs</td><td>30%</td></tr><tr><td>Quizzes</td><td>20%</td></tr><tr><td>Exams</td><td>50%</td></tr></table>") == [("Labs", "30"), ("Quizzes", "20"), ("Exams", "50")]
    assert parts("<ul><li>Homework: 25%</li><li>Midterm 1 - 20%</li><li>Midterm 2 - 20%</li><li>Final exam (cumulative): 30%</li><li>Participation 5% of your grade</li></ul>") == [
        ("Homework", "25"), ("Midterm 1", "20"), ("Midterm 2", "20"), ("Final exam", "30"), ("Participation", "5")]
    assert parts("<p>Homework is worth 40% of the final grade.</p><p>The midterm counts for 25%.</p><p>The final is 35%.</p>") == [("Homework", "40"), ("midterm", "25"), ("final", "35")]
    assert parts("<p>20 percent: weekly responses</p><p>80 percent: three essays</p>") == [("weekly responses", "20"), ("three essays", "80")]
    # A file's words: a line each, as a file's table comes out.
    assert grading.weights_in_text("Grading\n\nProblem sets 37.5%\nExams 62.5%\n\nA 93-100%\n") == [{"name": "Problem sets", "weight": "37.5"}, {"name": "Exams", "weight": "62.5"}]
    assert grading.weights_in_text(None) == [] and grading.weights_in_text("") == []


def test_a_grading_scale_a_penalty_and_parts_that_do_not_come_to_a_hundred_are_no_breakdown():
    assert parts("<ul><li>A 93-100%</li><li>B 83 - 92%</li><li>C: at least 70%</li></ul>") == []
    assert parts("<ul><li>Homework 25%</li><li>Final 30%</li></ul>") == [] and parts("<p>Homework 100%</p>") == []
    assert parts("<p>Late work loses 10% per day.</p><p>Labs lose 90% after a week.</p>") == []
    assert parts("<ul><li>A: 60%</li><li>B: 40%</li></ul>") == []  # letters with shares are a scale, not parts
    assert parts("<ul><li>Homework 60%, or 50% with the project</li><li>Exams 40%</li></ul>") == []  # a line with two shares is not read as either
    # But what each of several is worth, in brackets after the part's own share, is no second share (26 December 2026).
    assert parts("<ul><li>Homework 60%</li><li>Exams 40% (two at 20%)</li></ul>") == [("Homework", "60"), ("Exams", "40")]
    # Parts far apart on a page that holds another share besides are not put together into a hundred.
    assert parts("<p>Homework 50%</p><p>a</p><p>b</p><p>c</p><p>Exams 50%</p><p>Clickers 10%</p>") == []
    assert parts("<ul><li>Band 1: 50-60%</li><li>Band 2: 30-40%</li></ul>") == [] and parts("<ul><li>Pass: at least 60%</li><li>Honors: above 40%</li></ul>") == []  # ranges and thresholds, though they come to a hundred
    # The scale stands apart from the parts, and only the parts are read.
    assert parts("<ul><li>4.0: 95%</li><li>3.0: 5%</li></ul><p>x</p><p>y</p><p>z</p><ul><li>Problem sets 50%</li><li>Exams 50%</li></ul><p>Late work loses 10% a day.</p>") == [("Problem sets", "50"), ("Exams", "50")]
    hidden = '<ul><li>Homework 50%<span style="display:none"> (say 70%)</span></li><li>Exams 50%</li></ul>'
    assert parts(hidden) == [("Homework", "50"), ("Exams", "50")]  # what a page shows to nobody is no part of it
    assert grading.weights_in(None) == [] and grading.weights_in([{"kind": "table", "rows": "x"}, "nonsense"]) == []


def test_a_part_of_the_grade_at_the_site_is_the_syllabus_part_of_that_name_and_never_a_guess_between_two():
    listed = [{"name": "Homework", "weight": "25"}, {"name": "Midterm 1", "weight": "20"}, {"name": "Midterm 2", "weight": "20"}, {"name": "Final exam", "weight": "30"}, {"name": "Participation", "weight": "5"}]
    named = lambda name: (grading.part_for(name, listed) or {}).get("name")  # noqa: E731
    assert [named(name) for name in ("Homework", "Homeworks", "HOMEWORK assignments", "Midterm 1", "Final Exam", "Participation")] == ["Homework", "Homework", "Homework", "Midterm 1", "Final exam", "Participation"]
    assert [named(name) for name in ("Midterms", "Exams", "Labs", "", None, "Midterm 1 and 2")] == [None, None, None, None, None, None]  # a looser name, none, two it could be
    assert grading.part_for("Midterm exams", [{"name": "Midterm", "weight": "40"}, {"name": "Final", "weight": "60"}])["weight"] == "40"  # the site names it more closely


# ---------------------------------------------------------------- the reading of a course site


def course(**more):
    return {"id": "7", "name": "Electronics", "code": "ELEC 110", "term": "Winter 2027", "term_start": WINTER["start"], "term_end": WINTER["end"], "syllabus": "", "weighted": False,
            "enrollments": [{"type": "student", "computed_current_score": None, "computed_current_grade": None}], "groups": [], "modules": [], **more}


def reading(*courses):
    return {"version": 1, "site": "https://canvas.school.test", "kind": "canvas", "read": "2026-12-23T08:00:00Z", "helper": "0.3.0", "courses": list(courses)}


def thing(ident, name, types=("online_upload",), handed=None, due="2026-12-10T23:59:00Z", **more):
    return {"id": str(ident), "name": name, "description": "", "due_at": due, "points_possible": 10, "submission_types": list(types), "html_url": f"https://canvas.school.test/courses/7/assignments/{ident}",
            "submission": handed or {"workflow_state": "unsubmitted"}, **more}


def test_where_the_user_stands_is_the_sites_total_else_noirs_sum_and_a_final_grade_for_a_course_that_is_over():
    graded = {"workflow_state": "graded", "score": 9}
    labs = {"id": "1", "name": "Labs", "weight": 0, "assignments": [thing(1, "Lab 1", handed=graded), thing(2, "Lab 2")]}
    stand = lambda one: (canvas_whole.items_of(reading(one), NOW)["standing"] or [None])[0]  # noqa: E731
    # A course in progress shows its running total: the site's "final" one counts everything not yet graded as nothing.
    running = {"type": "student", "computed_current_score": 88.25, "computed_current_grade": "B+", "computed_final_score": 41.0, "computed_final_grade": "F"}
    assert stand(course(enrollments=[running], groups=[labs])) == {"course": "ELEC 110", "score": "88.2", "grade": "B+", "term": "Winter 2027"}
    assert stand(course(groups=[labs])) == {"course": "ELEC 110", "score": "90.0", "grade": "", "term": "Winter 2027", "sum": True, "graded": 1}
    assert stand(course(groups=[{**labs, "assignments": [thing(2, "Lab 2")]}])) is None  # nothing graded yet: no number is made up
    assert stand(course(enrollments=[{"type": "teacher"}], groups=[labs])) is None and stand(course(enrollments="nonsense", groups=[labs])) is None
    over = course(skipped="past", term="Spring 2026", enrollments=[{"type": "student", "computed_current_score": 91.0, "computed_final_score": 84.6, "computed_final_grade": "B"}])
    assert stand(over) == {"course": "ELEC 110", "score": "84.6", "grade": "B", "term": "Spring 2026", "final": True}
    assert stand(course(skipped="past", groups=[labs])) is None  # a course that is over is never summed: its work was not read


def test_each_thing_says_its_term_the_part_of_the_grade_it_is_in_and_whether_anything_is_handed_in_for_it():
    held = [thing(1, "Lab 1"), thing(2, "Final bubble", ("none",), {"workflow_state": "graded", "score": 44}), thing(3, "Paper midterm", ("on_paper",), {"workflow_state": "graded", "score": 8}),
            thing(4, "Clicker points", ("not_graded",)), thing(5, "Lab 2 demo", ("on_paper", "online_upload")), thing(6, "No word", ())]
    told = canvas_whole.items_of(reading(course(groups=[{"id": "1", "name": "Exams  and   quizzes", "weight": 0, "assignments": held}])), NOW)
    rows = {one["title"]: one for one in told["items"]}
    assert all(one["term"] == "Winter 2027" and one["group"] == "Exams and quizzes" for one in rows.values())
    assert {title for title, one in rows.items() if one.get("nothing")} == {"Final bubble", "Paper midterm", "Clicker points"}  # one that can be handed in online is work, and one with no word is not judged
    assert told["terms"] == [{"name": "Winter 2027", "start": WINTER["start"], "end": WINTER["end"]}]
    # No term dates: the course's own stand in for them. No term name: no term.
    own = canvas_whole.items_of(reading(course(term_start="", term_end="", start="2027-01-10T00:00:00Z", end="2027-03-01T00:00:00Z")), NOW)["terms"]
    assert own == [{"name": "Winter 2027", "start": "2027-01-10T00:00:00Z", "end": "2027-03-01T00:00:00Z"}]
    assert canvas_whole.items_of(reading(course(term="", groups=[{"id": "1", "name": "Labs", "assignments": [thing(1, "Lab 1")]}])), NOW)["terms"] == []


def test_a_syllabus_that_is_a_file_is_fetched_once_and_read_for_how_the_grade_is_made_up():
    link = '<p>See the <a class="instructure_file_link" href="https://canvas.school.test/courses/7/files/55/download">Syllabus W27.pdf</a> and <a href="https://canvas.school.test/courses/7/files/56/download">slides.pptx</a></p>'
    one = course(syllabus=link, groups=[{"id": "1", "name": "Homework", "weight": 0, "assignments": [thing(1, "Homework 1", due="2026-11-01T23:59:00Z")]}])
    handed = reading(one)
    assert canvas_whole.wanted_files(handed, NOW, {}) == [{"site": "https://canvas.school.test", "course": "7", "file": "55"}]  # of a kind Noir reads; never the slides
    got = {"7/55": {"name": "Syllabus W27.pdf", "text": "Grading\n\nHomework 30%\nMidterm 30%\nFinal 40%\n\nLate work loses 10% a day."}}
    assert canvas_whole.wanted_files(handed, NOW, got) == []  # asked for once
    sheet = canvas_whole.course_sheet(handed, "ELEC 110", None, got)
    assert sheet["shares"] == [{"name": "Homework", "weight": "30"}, {"name": "Midterm", "weight": "30"}, {"name": "Final", "weight": "40"}] and sheet["shares_from"] == "Syllabus W27.pdf"
    assert sheet["groups"] == [{"name": "Homework", "weight": "30", "count": 1, "by": "syllabus"}] and sheet["syllabus_files"][0]["state"] == "read" and "_text" not in sheet["syllabus_files"][0]
    asks = canvas_whole.asks(handed, "canvas:assignment:1", got)
    assert asks["group"] == {"name": "Homework", "weight": "30", "by": "syllabus"} and asks["worth"] == "about 30% of the grade so far, by the syllabus's shares"
    waiting = canvas_whole.course_sheet(handed, "ELEC 110", None, {})
    assert waiting["shares"] == [] and waiting["shares_from"] == "" and [(one["name"], one["state"]) for one in waiting["syllabus_files"]] == [("Syllabus W27.pdf", "waiting"), ("slides.pptx", "waiting")]
    # A syllabus whose own page lists the parts needs no file; a course that is over is asked for none; a file at another site is never asked for.
    on_page = course(syllabus=link + "<ul><li>Homework 50%</li><li>Exams 50%</li></ul>")
    assert canvas_whole.wanted_files(reading(on_page), NOW, {}) == [] and canvas_whole.wanted_files(reading(course(syllabus=link, skipped="past")), NOW, {}) == []
    assert canvas_whole.wanted_files(reading(course(syllabus='<a href="https://elsewhere.test/courses/7/files/55/download">Syllabus.pdf</a>')), NOW, {}) == []
    three = "".join(f'<a href="https://canvas.school.test/courses/7/files/{n}/download">Part {n}.pdf</a> ' for n in (61, 62, 63))
    assert [one["file"] for one in canvas_whole.wanted_files(reading(course(syllabus=three)), NOW, {})] == ["61", "62"]  # at most two of a syllabus's files: each shows at the site as opened
    # The site's own weights, where the course is weighted there, are the ones said: the syllabus's are shown beside them and change nothing.
    weighted = course(weighted=True, syllabus="<ul><li>Homework 50%</li><li>Exams 50%</li></ul>", groups=[{"id": "1", "name": "Homework", "weight": 35, "assignments": [thing(1, "Homework 1")]}])
    sheet = canvas_whole.course_sheet(reading(weighted), "ELEC 110")
    assert sheet["groups"] == [{"name": "Homework", "weight": "35", "count": 1}] and sheet["shares"][0] == {"name": "Homework", "weight": "50"}
    named = course(syllabus="<ul><li>Midterm 1: 20%</li><li>Everything else: 80%</li></ul>", groups=[{"id": "1", "name": "Tests", "weight": 0, "assignments": [thing(1, "Midterm 1")]}])
    assert canvas_whole.asks(reading(named), "canvas:assignment:1")["worth"] == "20% of the grade, by the syllabus"  # the syllabus names the thing itself


def test_a_course_that_is_over_says_so_and_one_that_hides_its_total_says_that():
    over = canvas_whole.course_sheet(reading(course(skipped="past", term="Spring 2026")), "ELEC 110")
    assert over["past"] is True and over["why"] == canvas_whole.PAST_COURSE and over["work"] == [] and over["standing"] is None
    hides = canvas_whole.course_sheet(reading(course(hides_total=True)), "ELEC 110")
    assert hides["hides"] is True and "past" not in hides and canvas_whole.course_sheet(reading(course()), "ELEC 110")["hides"] is False


# ---------------------------------------------------------------- the listing


def read_whole(tmp_path, now=NOW, change=None):
    """A real Connections on the helper's own files, the made-up course site read once."""
    mine, _, _ = home(tmp_path, now=now)
    assert mine.connect("canvas", "browser", {"agreed": True})["ok"]
    made, _ = canvas_whole.practice(now)
    if change:
        change(made)
    hand(tmp_path, made)
    mine.check("canvas")
    return mine


def hand(tmp_path, made, at="2026-12-23T08:30:00Z"):
    """A reading of the made-up course site, as the browser's side hands one over."""
    host = Host(tmp_path / "school", lambda message: None, clock=lambda: at)
    host.hear({"type": "hello", "version": "0.3.0", "sites": [{"site": made["site"], "kind": "canvas", "state": "read", "at": at, "why": ""}]})
    for one in made["courses"]:
        host.hear({"type": "course", "site": made["site"], "course": one})
    host.hear({"type": "read", "site": made["site"], "kind": "canvas", "listed": [one["id"] for one in made["courses"]]})


def test_what_is_due_keeps_its_two_weeks_and_the_rest_of_a_courses_work_is_listed_beside_it(tmp_path):
    mine = read_whole(tmp_path)
    due = mine.listing()["due"]
    on, rest = {one["title"] for one in due["items"]}, {one["title"]: one for one in due["rest"]}
    # What Home lists is what it always listed: from two weeks back. The midterm of three weeks ago is not on it, and is not lost either.
    assert "Midterm bubble" not in on and {"Lab report 2", "Lab report 3", "Problem set 9", "Quiz 6"} <= on
    assert set(rest) == {"Midterm bubble"} and rest["Midterm bubble"]["rest"] is True and "past" not in rest["Midterm bubble"]
    assert rest["Midterm bubble"]["sort"] == "exam" and rest["Midterm bubble"]["score"] == "44 / 50" and rest["Midterm bubble"]["term"] == "Fall 2026"
    assert not any(one.get("rest") or one.get("past") for one in [*due["items"], *due["undated"]])
    kept = mine._state["canvas"]["terms"]
    assert [one["name"] for one in kept] == ["Fall 2026", "Spring 2026", "Spring 2027"] and all(one["start"] and one["end"] for one in kept)


def test_a_course_of_a_term_that_is_over_is_off_this_terms_lists_and_under_its_own_term(tmp_path):
    mine = read_whole(tmp_path)
    due = mine.listing()["due"]
    # The term that has yet to begin is neither the one that is now nor a past one: it is coming, and so is each thing of its course.
    assert [(one["name"], one["current"], one["past"], one["coming"]) for one in due["terms"]] == [("Spring 2027", False, False, True), ("Fall 2026", True, False, False), ("Spring 2026", False, True, False)]
    assert [(one["title"], one["course"], one["coming"]) for one in due["items"] if one.get("coming")] == [("Introduction survey", "CHEM 238", "2027-spring")] and not any(one.get("coming") for one in [*due["undated"], *due["rest"]])
    stands = {one["course"]: one for one in due["standing"]}
    assert stands["CHEM 142"]["past"] == "2026-spring" and stands["CHEM 142"]["final"] is True and all("past" not in stands[name] for name in ("BIO 201", "MATH 240", "ENGL 110"))
    assert stands["MATH 240"]["sum"] is True and stands["MATH 240"]["graded"] == 1 and stands["MATH 240"]["score"] == "95.0"
    # Once the next term has begun, the one that was now is past, and its things with it: on no list of what is due, and each still to be found under its term.
    later = read_whole(tmp_path / "later", now=NOW, change=lambda made: [one.update(term_start="2026-09-01T07:00:00Z", term_end="2026-12-10T08:00:00Z") for one in made["courses"][:3]] and made["courses"].append(
        {"id": "9", "name": "Electronics", "code": "ELEC 110", "term": "Winter 2027", "term_start": "2026-12-20T08:00:00Z", "term_end": "2027-03-20T07:00:00Z", "syllabus": "", "enrollments": [], "weighted": False, "modules": [],
         "groups": [{"id": "91", "name": "Homework", "weight": 0, "assignments": [{"id": "90", "name": "Homework 1", "due_at": "2026-12-28T23:59:00Z", "points_possible": 10, "submission_types": ["online_upload"],
                                                                                 "html_url": "https://canvas.practice.example/courses/9/assignments/90", "submission": {"workflow_state": "unsubmitted"}}]}]}))
    due = later.listing()["due"]
    assert [(one["name"], one["current"], one["past"]) for one in due["terms"] if not one["coming"]] == [("Winter 2027", True, False), ("Fall 2026", False, True), ("Spring 2026", False, True)]
    assert [one["title"] for one in due["items"] if not one.get("coming")] == ["Homework 1"] and due["undated"] == []  # and the thing of the term still to come, under its own term
    assert {one["past"] for one in due["rest"]} == {"2026-fall"} and {"Problem set 9", "Lab report 3", "Midterm bubble", "Quiz 6"} <= {one["title"] for one in due["rest"]}
    assert {one["course"]: one.get("past", "") for one in due["standing"]} == {"BIO 201": "2026-fall", "MATH 240": "2026-fall", "ENGL 110": "2026-fall", "CHEM 142": "2026-spring"}


def test_a_tick_and_the_users_word_for_a_thing_reach_a_courses_older_work_and_nothing_of_a_past_term_is_ticked(tmp_path):
    mine = read_whole(tmp_path)
    old = next(one for one in mine.listing()["due"]["rest"] if one["title"] == "Midterm bubble")
    assert mine.mark(old["id"], True)["ok"] and next(one for one in mine.listing()["due"]["rest"] if one["id"] == old["id"])["ticked"] is True
    assert mine.sort_as(old["id"], "other")["ok"] and next(one for one in mine.listing()["due"]["rest"] if one["id"] == old["id"])["sort"] == "other"
    assert mine.mark(old["id"], False)["ok"] and "ticked" not in next(one for one in mine.listing()["due"]["rest"] if one["id"] == old["id"])
    both = Connections(practice=True, now=lambda: NOW)
    assert both.connect("gradescope", "check", {"agreed": True})["ok"]
    gone = next(one for one in both.listing()["due"]["rest"] if one.get("past"))
    refused = both.mark(gone["id"], True)
    assert refused["ok"] is False and refused["why"] == NOT_LISTED  # a term that is over has nothing left to do
    assert both.sort_as(gone["id"], "exam")["ok"]  # what it is can still be said


def test_gradescopes_course_of_a_term_that_is_over_is_under_its_term_and_what_it_lists_with_no_date_is_never_work_to_hand_in():
    here = Connections(practice=True, now=lambda: NOW)
    assert here.connect("gradescope", "check", {"agreed": True})["ok"]
    due = here.listing()["due"]
    assert [(one["name"], one["current"], one["past"], one["count"]) for one in due["terms"]] == [("Fall 2026", True, False, 9), ("Spring 2026", False, True, 4)]
    past = [one for one in due["rest"] if one.get("past")]
    assert {(one["title"], one["course"], one["past"], one["term"]) for one in past} == {("Problem set 6", "CHEM 142", "2026-spring", "Spring 2026"), ("Lab safety quiz", "CHEM 142", "2026-spring", "Spring 2026"),
                                                                                         ("Extra credit reflection", "CHEM 142", "2026-spring", "Spring 2026"), ("Final", "CHEM 142", "2026-spring", "Spring 2026")}
    assert "CHEM 142" not in {one["course"] for one in [*due["items"], *due["undated"]]} and all(one["term"] == "Fall 2026" for one in [*due["items"], *due["undated"]])
    final = next(one for one in past if one["title"] == "Final")
    assert final["due"] == "" and final["nothing"] is True and final["sort"] == "exam"
    loose = next(one for one in due["undated"] if one["title"] == "Midterm 1")
    assert loose["nothing"] is True and loose["sort"] == "exam"


def test_a_file_changed_by_hand_stops_no_listing(tmp_path):
    import json

    mine = read_whole(tmp_path)
    path = tmp_path / "connections.json"
    kept = json.loads(path.read_text(encoding="utf-8"))
    canvas = kept["connections"]["canvas"]
    canvas["terms"] = [{"name": 5}, "nonsense", {"name": "Fall 2026", "start": ["x"], "end": 7}, {"name": "Spring 2026", "start": "never", "end": "2026-06-12T07:00:00Z"}]
    canvas["items"][0]["term"] = 5  # a thing whose term is no word is passed over, as any thing that is not one is
    canvas["items"][1]["nothing"] = "yes"
    canvas["items"][2]["group"] = ["x"]
    canvas["standing"][0]["term"] = {"x": 1}
    canvas["standing"][1]["graded"] = "many"
    path.write_text(json.dumps(kept), encoding="utf-8")
    again, _, _ = home(tmp_path, now=NOW)
    due = again.listing()["due"]
    assert len(due["items"]) + len(due["rest"]) == len(mine.listing()["due"]["items"]) + len(mine.listing()["due"]["rest"]) - 3
    # The file's terms are what is left of them once what is no term is passed over: the coming term went with the nonsense written over it.
    assert [one["name"] for one in due["terms"]] == ["Fall 2026", "Spring 2026"] and "term" not in due["standing"][0] and "sum" not in due["standing"][1]


def test_what_the_browser_way_says_before_it_is_set_up_covers_what_was_added():
    """A file the syllabus links to is fetched now, and Canvas records that as the student opening it: said before anyone agrees."""
    from concierge.connections import canvas

    said_first = dict(canvas.CONSENT.told)
    assert "where a syllabus is a file" in said_first["What it leaves at Canvas"] and "records each as you opening the file" in said_first["What it leaves at Canvas"]
    assert "this term" in said_first["What it reads"] and "only its name, its term and your final grade" in said_first["What it reads"]
    assert "one request at a time" in said_first["How"] and "Hand anything in" in said_first["What it never does"]  # what it said before, it still says


def test_a_term_with_nothing_in_it_is_not_offered_and_an_old_calendar_event_is_not_a_courses_work(tmp_path):
    summer = {"id": "8", "name": "Field methods", "code": "GEOG 300", "term": "Summer 2026", "term_start": "2026-06-20T07:00:00Z", "term_end": "2026-08-20T07:00:00Z", "syllabus": "", "enrollments": [],
              "weighted": False, "groups": [], "modules": []}
    mine = read_whole(tmp_path, change=lambda made: made["courses"].append(summer))
    assert [one["name"] for one in mine._state["canvas"]["terms"]] == ["Fall 2026", "Spring 2026", "Spring 2027", "Summer 2026"]  # told of it,
    assert [one["name"] for one in mine.listing()["due"]["terms"]] == ["Spring 2027", "Fall 2026", "Spring 2026"]  # and not offered: nothing would be under it
    # A class meeting of three weeks ago is no part of a course's work: it left the list of what is due, and is not listed as the rest.
    held = mine._state["canvas"]["items"]
    old = {**next(one for one in held if one["title"] == "Lab report 3"), "id": "canvas:event:1", "title": "Lecture", "kind": "event", "due": "2026-12-01T18:00:00Z", "day": "2026-12-01"}
    old.pop("ref", None)
    held.append(old)
    due = mine.listing()["due"]
    assert "Lecture" not in {one["title"] for one in [*due["items"], *due["rest"], *due["undated"]]}


def test_the_term_that_is_now_is_named_even_when_nothing_of_it_is_listed_yet(tmp_path):
    """The first days of a quarter: its course is there and nothing has been posted. A page still needs the term's name to choose by."""
    def change(made):
        for one in made["courses"][:3]:
            one.update(term_start="2026-09-01T07:00:00Z", term_end="2026-12-10T08:00:00Z")
        made["courses"].append({"id": "9", "name": "Electronics", "code": "ELEC 110", "term": "Winter 2027", "term_start": "2026-12-20T08:00:00Z", "term_end": "2027-03-20T07:00:00Z", "syllabus": "", "enrollments": [],
                                "weighted": False, "modules": [], "groups": []})
        made["courses"][:] = [one for one in made["courses"] if one["id"] != "5"]  # with no course of a term still to come
    due = read_whole(tmp_path, change=change).listing()["due"]
    assert [(one["name"], one["current"], one["count"]) for one in due["terms"]][0] == ("Winter 2027", True, 0)
    assert due["items"] == [] and due["undated"] == [] and all(one.get("past") for one in due["rest"])


# ------------------------------------------------------------ a school's stamp on the courses of a term that is over (27 December 2026)

@pytest.mark.parametrize("said, own", [
    ("ARCHIVED: BIO 201 C", "BIO 201 C"), ("Archived - Stagecraft", "Stagecraft"), ("[Archived] URBS 205", "URBS 205"), ("THEA 130 (archived)", "THEA 130"), ("(ARCHIVED) ARCHIVED: PHIL 101", "PHIL 101"),
    # A course whose own name begins or ends with the word, or holds it, keeps it; and a name that is nothing else is still a name.
    ("Archived Voices of the City", "Archived Voices of the City"), ("Archived-print Conservation", "Archived-print Conservation"), ("Records: how they are archived", "Records: how they are archived"),
    ("How ARCHIVED: a history", "How ARCHIVED: a history"), ("ARCHIVED:", "ARCHIVED:"), ("  MUS 130 ", "MUS 130"), ("", "")])
def test_a_schools_word_that_a_course_is_archived_is_no_part_of_its_name(said, own):
    assert shape.own_name(said) == own


def test_a_course_goes_by_its_own_name_everywhere_once_its_school_has_archived_it(tmp_path):
    def archived(made):
        old = next(one for one in made["courses"] if one["code"] == "CHEM 142")
        old.update(code="ARCHIVED: CHEM 142", name="ARCHIVED: General Chemistry")
        next(one for one in made["courses"] if one["code"] == "ENGL 110").update(name="[Archived] College Writing")

    made = read_whole(tmp_path, change=archived)
    assert "CHEM 142" in [one["course"] for one in made.listing()["due"]["standing"]]
    past = next(one["past"] for one in made.listing()["due"]["standing"] if one["course"] == "CHEM 142")
    sheet = made.course("canvas", "CHEM 142", past)
    assert sheet["ok"] and sheet["name"] == "CHEM 142" and sheet["full"] == "General Chemistry"
    assert "College Writing" in [one["full"] for one in canvas_whole.named_in({"kind": canvas_whole.KEY, "site": "https://canvas.practice.example", "courses": [
        {"id": "3", "code": "ENGL 110", "name": "[Archived] College Writing"}]})]  # what a course's own folder of lectures is looked for by
    assert canvas._named([{"id": 7, "course_code": "ARCHIVED: BIO 201"}, {"id": 8, "name": "ARCHIVED: Cells"}]) == {"7": "BIO 201", "8": "Cells"}  # and by an access token
