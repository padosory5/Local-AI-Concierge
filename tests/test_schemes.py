"""The way a grade is worked out, where a syllabus lists more than one; and a score a course site already keeps (25 December 2026).

The user asked: "Did Noir calculated the grades on the best scheme? If it read the syllabus it should know which scheme
works best for me and the grades. I shouldn't mention these kind of stuffs." A look at what their own Noir had kept showed
three things. A syllabus with two headed lists and a sentence that the higher one counts was read as its first list alone.
Two gradebooks the course site keeps whole had the other place's copies of the same marks added on top, and the user asked
to place them. And a course newly read whole had a term's old grades told as posted that day.

Everything here is made up: the made-up course site of a practice run, read by a real Connections from the helper's own
files, with a second place's things put beside it as a check would have kept them.
"""
from __future__ import annotations

import json
from datetime import timedelta

import pytest

from concierge.browser.host import Host
from concierge.connections import canvas_whole, grading, markup, terms
from concierge.connections.shape import makeup_lines, score_text
from tests.test_course_reader import home
from tests.test_grades import TERM, detail, elsewhere, graded, homework_only, hw, scored, stands
from tests.test_terms import NOW, read_whole

TWO = ("<p><b>Grading scheme 1:</b></p><ul><li>Homework: 20%</li><li>Midterm 1: 20%</li><li>Midterm 2: 20%</li><li>Final exam: 40%</li></ul>"
       "<p><b>Grading scheme 2:</b></p><ul><li>Homework: 20%</li><li>Best midterm: 30%</li><li>Final exam: 50%</li></ul>")
HIGHER = "<p>Your grade for the class is the higher of the two.</p>"
FIRST = [{"name": "Homework", "weight": "20"}, {"name": "Midterm 1", "weight": "20"}, {"name": "Midterm 2", "weight": "20"}, {"name": "Final exam", "weight": "40"}]
SECOND = [{"name": "Homework", "weight": "20"}, {"name": "Best midterm", "weight": "30", "pick": "best", "count": 1, "of": "midterm"}, {"name": "Final exam", "weight": "50"}]
ELSEWHERE = [scored("Midterm 1", "60 / 100"), scored("Midterm 2", "90 / 100"), scored("Final", "80 / 100")]


def ways(markup_text):
    return grading.schemes_in(markup.blocks_of(markup_text))


def names(found):
    return [one["name"] for one in found["schemes"]] if found else None


# ---------------------------------------------------------------- reading the ways a syllabus lists


def test_every_way_a_syllabus_lists_is_read_with_whether_the_higher_one_counts():
    assert ways(TWO + HIGHER) == {"schemes": [{"name": "Grading scheme 1", "parts": FIRST}, {"name": "Grading scheme 2", "parts": SECOND}], "rule": "best"}
    # Headed as schemes and no word on which one counts: both are read, and nothing is said of the higher.
    assert ways(TWO) == {"schemes": [{"name": "Grading scheme 1", "parts": FIRST}, {"name": "Grading scheme 2", "parts": SECOND}], "rule": ""}
    # The one list a page has is still its breakdown, as before: the first of them.
    assert grading.weights_in(markup.blocks_of(TWO + HIGHER)) == FIRST


def test_ways_set_side_by_side_in_a_table_or_typed_in_a_file_are_read_too():
    table = "<table><tr><th>Part</th><th>Option A</th><th>Option B</th></tr><tr><td>Labs</td><td>30%</td><td>20%</td></tr><tr><td>Exams</td><td>70%</td><td>80%</td></tr></table>"
    both = [{"name": "Option A", "parts": [{"name": "Labs", "weight": "30"}, {"name": "Exams", "weight": "70"}]}, {"name": "Option B", "parts": [{"name": "Labs", "weight": "20"}, {"name": "Exams", "weight": "80"}]}]
    assert ways(table) == {"schemes": both, "rule": ""}
    assert ways(table + "<p>Whichever gives you the better grade is used.</p>") == {"schemes": both, "rule": "best"}
    # A file's words, a line each.
    typed = grading.schemes_in_text("Scheme A\nHomework 30%\nExams 70%\n\nScheme B\nHomework 10%\nExams 90%\n\nWe use whichever is higher.\n")
    assert names(typed) == ["Scheme A", "Scheme B"] and typed["rule"] == "best"
    assert grading.schemes_in_text(None) is None and grading.schemes_in_text("") is None and grading.schemes_in_text("Homework 30%\nExams 70%") is None  # one way is no choice of ways
    # Lists with no heading are ways to one grade where a line beside them says the higher counts and they share a part.
    plain = "<ul><li>Homework: 40%</li><li>Exams: 60%</li></ul><p>or</p><ul><li>Homework: 20%</li><li>Exams: 80%</li></ul>"
    assert names(ways(plain + "<p>We use whichever is higher.</p>")) == ["Scheme 1", "Scheme 2"]
    assert ways(plain) is None  # nothing says they are two ways to the same grade


def test_lists_that_are_not_ways_to_the_same_grade_are_never_taken_for_them():
    apart = "<ul><li>Homework: 40%</li><li>Exams: 60%</li></ul><p>Lab section grading:</p><ul><li>Reports: 50%</li><li>Attendance: 50%</li></ul>"
    assert ways(apart) is None
    assert ways(apart + "<p>The higher of your two lab reports counts.</p>") is None  # two lists with no part in common are two things, whatever a line near them says
    # A line over each list that names no scheme is no heading of one, though the lists share a part.
    assert ways("<p>Lecture section:</p><ul><li>Homework: 40%</li><li>Exams: 60%</li></ul><p>Honors section:</p><ul><li>Homework: 20%</li><li>Exams: 80%</li></ul>") is None
    # Side by side: columns nothing calls ways are none, and neither are columns of which one does not come to a hundred.
    table = "<table><tr><th>Part</th><th>{}</th><th>{}</th></tr><tr><td>Labs</td><td>30%</td><td>20%</td></tr><tr><td>Exams</td><td>70%</td><td>{}%</td></tr></table>"
    assert ways(table.format("Lecture", "Lab", 80)) is None and ways(table.format("Option A", "Option B", 70)) is None and names(ways(table.format("Option A", "Option B", 80))) == ["Option A", "Option B"]
    assert ways("<ul><li>Homework: 40%</li><li>Exams: 60%</li></ul><p>The highest grade in the class gets a prize.</p>") is None  # one list
    # A list beside two that are headed as schemes is no third scheme.
    assert names(ways(TWO + "<p>Lab section:</p><ul><li>Reports: 50%</li><li>Attendance: 50%</li></ul>" + HIGHER)) == ["Grading scheme 1", "Grading scheme 2"]
    # More ways than Noir will weigh against each other: none is picked, rather than the first few of them.
    many = lambda count: "".join(f"<p>Option {n}:</p><ul><li>Homework: {10 * n}%</li><li>Exams: {100 - 10 * n}%</li></ul>" for n in range(1, count + 1))  # noqa: E731
    assert len(names(ways(many(grading.MAX_SCHEMES)))) == grading.MAX_SCHEMES and ways(many(grading.MAX_SCHEMES + 1)) is None
    assert ways("<p>Late work: 10% per day.</p>") is None and grading.schemes_in([]) is None and grading.schemes_in(None) is None


def test_a_parts_own_rule_is_read_from_its_line():
    read = lambda text: grading.weights_in(markup.blocks_of(text))  # noqa: E731
    assert read("<ul><li>Homework 20% (lowest dropped)</li><li>Quizzes 15%, the two lowest quizzes are dropped</li><li>Best 2 of 3 midterms 40%</li><li>Final 25%</li></ul>") == [
        {"name": "Homework", "weight": "20", "drop": 1}, {"name": "Quizzes", "weight": "15", "drop": 2},
        {"name": "Best 2 of 3 midterms", "weight": "40", "pick": "best", "count": 2, "of": "midterms"}, {"name": "Final", "weight": "25"}]
    # "Top" picks only with a number: a clicker's own name is no rule. The lower of two is a pick as the higher is.
    assert read("<ul><li>Top Hat participation 5%</li><li>Top 5 homework 20%</li><li>Lower midterm 15%</li><li>Higher midterm 25%</li><li>Final 35%</li></ul>") == [
        {"name": "Top Hat participation", "weight": "5"}, {"name": "Top 5 homework", "weight": "20", "pick": "best", "count": 5, "of": "homework"},
        {"name": "Lower midterm", "weight": "15", "pick": "worst", "count": 1, "of": "midterm"}, {"name": "Higher midterm", "weight": "25", "pick": "best", "count": 1, "of": "midterm"}, {"name": "Final", "weight": "35"}]
    assert read("<ul><li>Homework 40%, late work dropped 10% per day</li><li>Exams 60%</li></ul>") == []  # a line with two shares is no part, as before
    # A pick that names nothing to pick from is a part's name and no rule.
    assert read("<ul><li>Best 2 of 3: 40%</li><li>Final 60%</li></ul>") == [{"name": "Best 2 of 3", "weight": "40"}, {"name": "Final", "weight": "60"}]


# ---------------------------------------------------------------- the arithmetic


def test_a_part_that_picks_among_scores_counts_only_those_and_says_which_were_kept():
    row = lambda ident, part, earned, possible, group="": {"id": ident, "part": part, "earned": earned, "possible": possible, "group": group}  # noqa: E731
    told = grading.estimate(SECOND, [row("a", "Homework", 39, 40), row("b", "Best midterm", 60, 100), row("c", "Best midterm", 90, 100)])
    best = told["parts"][1]
    assert told["score"] == "93.0" and told["counted"] == 2  # (20 x 97.5% + 30 x 90%) / 50: the 60 is not in it
    assert (best["kept"], best["dropped"], best["pick"], best["take"], best["score"]) == (["c"], 1, "best", 1, "90.0")
    # Two parts that pick from the same scores (the higher midterm, and the lower): each takes its own, whichever part a score was put in.
    pair = [{"name": "Higher midterm", "weight": "30", "pick": "best", "count": 1, "of": "midterm"}, {"name": "Lower midterm", "weight": "10", "pick": "worst", "count": 1, "of": "midterm"}, {"name": "Final", "weight": "60"}]
    assert grading.siblings(pair[0], pair) == ["Higher midterm", "Lower midterm"] and grading.siblings(pair[2], pair) == ["Final"]
    both = grading.estimate(pair, [row("b", "Higher midterm", 60, 100), row("c", "Higher midterm", 90, 100)])
    assert [(one["name"], one.get("kept"), one.get("score")) for one in both["parts"]] == [("Higher midterm", ["c"], "90.0"), ("Lower midterm", ["b"], "60.0"), ("Final", [], None)] and both["score"] == "82.5"
    assert grading.place("Midterm 1", True, SECOND) == ("Best midterm", "name") and grading.place("Midterm 2", True, pair) == ("Higher midterm", "name") and grading.place("Final", True, SECOND) == ("Final exam", "name")
    # The best two of three: the two with the highest share of their points, whatever each was out of.
    two = [{"name": "Best 2 of 3 quizzes", "weight": "40", "pick": "best", "count": 2, "of": "quizzes"}, {"name": "Final", "weight": "60"}]
    of_three = grading.estimate(two, [row("a", "Best 2 of 3 quizzes", 5, 10), row("b", "Best 2 of 3 quizzes", 18, 20), row("c", "Best 2 of 3 quizzes", 8, 10)])
    assert of_three["parts"][0]["kept"] == ["b", "c"] and of_three["parts"][0]["take"] == 2 and of_three["parts"][0]["dropped"] == 1 and of_three["parts"][0]["score"] == "86.7"  # 26 of 30


def test_a_parts_own_drop_is_applied_once_and_never_on_top_of_the_sites():
    row = lambda ident, part, earned, possible, group="": {"id": ident, "part": part, "earned": earned, "possible": possible, "group": group}  # noqa: E731
    parts = [{"name": "Homework", "weight": "50", "drop": 1}, {"name": "Exams", "weight": "50"}]
    told = grading.estimate(parts, [row("a", "Homework", 5, 20), row("b", "Homework", 20, 20), row("c", "Homework", 18, 20), row("e", "Exams", 70, 100)])
    assert told["score"] == "82.5" and told["parts"][0]["kept"] == ["b", "c"] and told["parts"][0]["dropped"] == 1 and told["parts"][0]["score"] == "95.0"
    # Where the site's own rule already dropped one of that part's scores, the syllabus's same rule drops no second one.
    rules = {"Homework": {"drop_lowest": 1, "drop_highest": 0, "never_drop": []}}
    site = grading.estimate(parts, [row("a", "Homework", 5, 20, "Homework"), row("b", "Homework", 20, 20, "Homework"), row("c", "Homework", 18, 20, "Homework")], rules)
    assert site["parts"][0]["kept"] == ["b", "c"] and site["parts"][0]["dropped"] == 1
    # A part with one score keeps it: dropping the lowest of one would leave nothing to go by.
    assert grading.estimate(parts, [row("a", "Homework", 5, 20)])["parts"][0]["kept"] == ["a"]


def test_shares_somebody_kept_hold_a_parts_rule_only_where_it_is_one():
    assert grading.shares_of([{"name": "Homework", "weight": 20, "drop": 1}, {"name": "Best midterm", "weight": 30, "pick": "best", "count": 1, "of": "midterm"}, {"name": "Final", "weight": 50, "pick": "odd", "count": "x"}]) == [
        {"name": "Homework", "weight": "20", "drop": 1}, {"name": "Best midterm", "weight": "30", "pick": "best", "count": 1, "of": "midterm"}, {"name": "Final", "weight": "50"}]


def test_a_score_a_site_worked_out_to_many_decimals_is_kept_to_two():
    """A gradebook's own column of two "methods", of which the lower is dropped: one stood as 62.66666667, and was kept as
    nothing, so there was no lower one to drop."""
    assert score_text("62.66666667 / 100") == "62.67 / 100" and score_text("41.5 / 50.0") == "41.5 / 50" and score_text("8/10") == "8 / 10"
    assert score_text("62.666666667123 / 100") == "" and score_text("A-") == ""  # still only ever two numbers
    assert canvas_whole._score({"points_possible": 100, "submission": graded(62.66666667)}) == (True, "62.67 / 100")
    assert grading.points_of("62.67 / 100") == (62.67, 100.0)


# ---------------------------------------------------------------- the grade, through a real Connections


def test_the_grade_is_by_the_higher_of_the_syllabus_ways_and_says_which_and_what_the_other_gives(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only(syllabus=TWO + HIGHER)), ELSEWHERE)
    line, told = stands(mine), detail(mine)
    # Scheme 1: 20 x 97.5% + 20 x 60% + 20 x 90% + 40 x 80% = 81.5. Scheme 2: 20 x 97.5% + 30 x 90% + 50 x 80% = 86.5.
    assert line["score"] == "86.5" and line["estimate"] is True and line["by"] == "syllabus" and (line["scheme"], line["schemes"], line["best"]) == ("Grading scheme 2", 2, True)
    assert told["schemes"] == [{"name": "Grading scheme 1", "score": "81.5"}, {"name": "Grading scheme 2", "score": "86.5", "used": True}] and told["rule"] == "best" and told["scheme"] == "Grading scheme 2"
    assert [(one["name"], one["weight"], one.get("score"), one["count"]) for one in told["parts"]] == [("Homework", "20", "97.5", 2), ("Best midterm", "30", "90.0", 1), ("Final exam", "50", "80.0", 1)]
    # The midterm the rule leaves out is listed as not counted, and is not among the scores the line says it counted.
    assert [(row["title"], row.get("dropped")) for row in told["parts"][1]["rows"]] == [("Midterm 1", True), ("Midterm 2", None)]
    assert line["counted"] == 4 and line["outside"] == 2 and line["unplaced"] == 0 and told["held"] == [] and told["unplaced"] == []
    # With the scores the other way round between the ways, the other one is the higher: nothing is fixed to the second.
    other = elsewhere(read_whole(tmp_path / "other", change=homework_only(syllabus=TWO + HIGHER)), [scored("Midterm 1", "90 / 100"), scored("Midterm 2", "90 / 100"), scored("Final", "50 / 100")])
    assert (stands(other)["scheme"], stands(other)["score"]) == ("Grading scheme 1", "75.5")  # 20 x 97.5 + 40 x 90 + 40 x 50, against 20 x 97.5 + 30 x 90 + 50 x 50 = 71.5


def test_where_the_syllabus_does_not_say_which_way_counts_the_first_is_used_and_said_as_the_first(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only(syllabus=TWO)), ELSEWHERE)
    line, told = stands(mine), detail(mine)
    assert line["score"] == "81.5" and (line["scheme"], line["schemes"], line["best"]) == ("Grading scheme 1", 2, False)  # the lower of the two, and never called the higher
    assert told["schemes"] == [{"name": "Grading scheme 1", "score": "81.5", "used": True}, {"name": "Grading scheme 2", "score": "86.5"}] and told["rule"] == ""


def test_the_users_own_shares_stand_over_every_way_the_syllabus_lists(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only(syllabus=TWO + HIGHER)), ELSEWHERE)
    assert mine.set_shares("canvas", "MATH 240", [{"name": "Homework", "weight": 50}, {"name": "Exams", "weight": 50}])["ok"]
    line, told = stands(mine), detail(mine)
    assert line["by"] == "you" and not line.get("scheme") and not told.get("schemes") and not told.get("scheme")
    assert mine.set_shares("canvas", "MATH 240", [])["ok"] and stands(mine)["scheme"] == "Grading scheme 2"  # their word taken back: the syllabus's again


def test_a_part_that_counts_thirty_of_its_scores_is_kept_as_that():
    part = {"name": "Reading checks", "weight": "100", "pick": "best", "count": 30, "of": "reading check"}
    (line,) = makeup_lines([{"course": "BIO 201", "weighted": False, "groups": [], "shares": [part], "from": "the syllabus"}])
    assert line["shares"] == [part]


def test_the_ways_are_kept_with_the_reading_and_a_file_changed_by_hand_stops_nothing(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only(syllabus=TWO + HIGHER)), ELSEWHERE)
    kept = next(one for one in mine._state["canvas"]["makeup"] if one["course"] == "MATH 240")
    assert kept["schemes"] == [{"name": "Grading scheme 1", "parts": FIRST}, {"name": "Grading scheme 2", "parts": SECOND}] and kept["rule"] == "best" and kept["shares"] == FIRST
    odd = [{"course": "MATH 240", "weighted": False, "groups": [], "shares": FIRST, "from": "the syllabus", "rule": "worst",
            "schemes": ["nonsense", {"name": "", "parts": SECOND}, {"name": "No parts", "parts": "x"}, {"name": "Kept", "parts": [{**SECOND[1], "pick": "odd", "count": -3}, *SECOND[:1], SECOND[2]]}]}]
    lines = makeup_lines(odd)
    assert lines[0]["rule"] == "" and [one["name"] for one in lines[0]["schemes"]] == ["Scheme 2", "Kept"]  # a rule it doesn't know is none; what is no way is passed over, and one with no name is numbered
    assert lines[0]["schemes"][1]["parts"][0] == {"name": "Best midterm", "weight": "30"}  # and a pick that is none is not kept
    assert "schemes" not in makeup_lines([{**kept, "schemes": [kept["schemes"][0]]}])[0]  # one way is the syllabus's shares, and no choice of ways
    # The file itself, changed by hand: what is kept there is checked as it is opened, so the listing never meets it raw.
    path = tmp_path / "connections.json"
    for at, nonsense in enumerate(("x", 3, None, [], [[1, 2]], {"name": "A"}, ["x", {"name": "A", "parts": "x"}])):
        file = json.loads(path.read_text(encoding="utf-8"))
        file["connections"]["canvas"]["makeup"] = [{**kept, "schemes": nonsense, "rule": nonsense}]
        path.write_text(json.dumps(file), encoding="utf-8")
        again, _, _ = home(tmp_path, now=NOW)
        line = next(one for one in again.listing()["due"]["standing"] if one["course"] == "MATH 240")
        assert not line.get("scheme") and again.course("canvas", "MATH 240")["grade"]["by"] == "syllabus", at  # the first list still stands as the syllabus's shares


# ---------------------------------------------------------------- a score the course site already keeps


def kept_whole():
    """A gradebook the course site keeps whole: its homework, and each exam as the site's own columns."""
    return [{"id": "21", "name": "Homework", "weight": 40, "assignments": [hw(81, "Homework 1", 19), hw(82, "Homework 2", 20, days=-13)]},
            {"id": "22", "name": "Exams", "weight": 60, "assignments": [hw(85, "Midterm 1, part A", 30, points=40, days=-30), hw(86, "Midterm 1, part B", 45, points=60, days=-30)]}]


COPIES = [scored("Midterm 1", "75 / 100"), scored("Homework 1: Limits", "19 / 20", "2026-12-03T20:00:00Z"), scored("Reflection", "8 / 10", "2026-12-01T20:00:00Z")]


def test_a_score_the_other_place_holds_of_a_part_the_site_keeps_is_not_added_and_nothing_is_asked(tmp_path):
    """Seen on the user's own courses: the other place lists the same marks under its own names ("Homework 3: ..." for
    "Homework 3", a bubble sheet for an exam's multiple choice). Added on top, they made a grade that was not the course's,
    called it an estimate, and asked the user to place the ones with no part."""
    mine = elsewhere(read_whole(tmp_path, change=homework_only(syllabus="", groups=kept_whole(), weighted=True)), COPIES)
    line, told = stands(mine), detail(mine)
    assert line["score"] == "99.0" and line["grade"] == "A" and not any(name in line for name in ("estimate", "leaves_out", "unplaced", "outside"))  # the site's own total stands, and nothing is asked
    assert told["estimate"] == "" and told["unplaced"] == [] and [(one["name"], one["count"]) for one in told["parts"]] == [("Homework", 2), ("Exams", 2)]
    assert [(row["title"], row["score"], row["at"], row["how"]) for row in told["held"]] == [("Reflection", "8 / 10", "Gradescope", "held"), ("Homework 1: Limits", "19 / 20", "Gradescope", "held"), ("Midterm 1", "75 / 100", "Gradescope", "held")]
    assert not any(row.get("outside") for one in told["parts"] for row in one["rows"])
    # A score with no part of its own, where the site keeps every part: it is a mark the site has, and is not asked about.
    three = [*kept_whole(), {"id": "23", "name": "Labs", "weight": 0, "assignments": [hw(87, "Lab 1", 9, points=10)]}]
    three[0]["weight"], three[2]["weight"], three[1]["weight"] = 30, 20, 50
    every = elsewhere(read_whole(tmp_path / "every", change=homework_only(syllabus="", groups=three, weighted=True)), [scored("Reflection", "8 / 10", "2026-12-01T20:00:00Z")])
    assert [row["title"] for row in detail(every)["held"]] == ["Reflection"] and detail(every)["unplaced"] == [] and not any(name in stands(every) for name in ("estimate", "leaves_out"))
    # The syllabus's ways are not told beside a grade that is by the site's own weights.
    sited = elsewhere(read_whole(tmp_path / "sited", change=homework_only(syllabus=TWO + HIGHER, groups=kept_whole(), weighted=True)), COPIES)
    assert detail(sited)["by"] == "site" and not detail(sited).get("schemes") and not stands(sited).get("scheme")


def test_the_users_word_that_a_held_score_is_one_the_site_lacks_counts_it_and_can_be_taken_back(tmp_path):
    mine = elsewhere(read_whole(tmp_path, change=homework_only(syllabus="", groups=kept_whole(), weighted=True)), COPIES)
    assert mine.place_score("canvas", "MATH 240", "gradescope:math240:midterm 1:nodate", "Exams")["ok"]
    line, told = stands(mine), detail(mine)
    assert line["estimate"] is True and line["score"] == "84.0" and line["outside"] == 1 and line["site_score"] == "99.0"  # 40 x 97.5% + 60 x (30 + 45 + 75) / 200
    assert line["unplaced"] == 0  # the two still held are not "in no part yet": nothing is asked about them
    assert [row["title"] for row in told["parts"][1]["rows"] if row.get("outside")] == ["Midterm 1"] and [row["title"] for row in told["held"]] == ["Reflection", "Homework 1: Limits"]
    assert mine.place_score("canvas", "MATH 240", "gradescope:math240:midterm 1:nodate", "")["ok"] and "estimate" not in stands(mine)


def test_a_part_the_site_keeps_no_score_in_still_takes_the_other_places(tmp_path):
    """The case of 24 December: the site holds the homework alone, and the exams are marked elsewhere."""
    empty = [{"id": "21", "name": "Homework", "weight": 40, "assignments": [hw(81, "Homework 1", 19)]}, {"id": "22", "name": "Exams", "weight": 60, "assignments": []}]
    mine = elsewhere(read_whole(tmp_path, change=homework_only(syllabus="", groups=empty, weighted=True)), [scored("Midterm 1", "75 / 100"), scored("Homework 9", "5 / 20", "2026-12-03T20:00:00Z")])
    line, told = stands(mine), detail(mine)
    assert line["estimate"] is True and line["score"] == "83.0" and line["counted"] == 2 and line["outside"] == 1  # 40 x 95% + 60 x 75%
    assert [row["title"] for row in told["held"]] == ["Homework 9"]  # the homework is the site's own part: this one is taken for a copy, and shown as held
    # A column the site lists and never filled is no score of the site's: the other place's are counted there.
    listed = [{"id": "21", "name": "Homework", "weight": 40, "assignments": [hw(81, "Homework 1", 19)]}, {"id": "22", "name": "Exams", "weight": 60, "assignments": [hw(85, "Midterm 1", None, points=100, days=-30)]}]
    other = elsewhere(read_whole(tmp_path / "other", change=homework_only(syllabus="", groups=listed, weighted=True)), [scored("Midterm 1", "75 / 100"), scored("Midterm 2", "65 / 100")])
    assert stands(other)["score"] == "80.0" and detail(other)["held"] == [] and [row["title"] for row in detail(other)["parts"][1]["rows"]] == ["Midterm 1", "Midterm 2"]
    # The same unfilled column beside one the site did fill: the score for the thing the site lists is that thing's own, and counts,
    # where a thing the site lists nothing of that name for is taken for a copy.
    mixed = [{"id": "21", "name": "Homework", "weight": 40, "assignments": [hw(81, "Homework 1", 19)]},
             {"id": "22", "name": "Exams", "weight": 60, "assignments": [hw(85, "Midterm 1", None, points=100, days=-30), hw(86, "Midterm 2", 65, points=100, days=-12)]}]
    both = elsewhere(read_whole(tmp_path / "both", change=homework_only(syllabus="", groups=mixed, weighted=True)), [scored("Midterm 1", "75 / 100"), scored("Practice exam", "40 / 100")])
    assert stands(both)["score"] == "80.0" and [row["title"] for row in detail(both)["held"]] == ["Practice exam"]
    assert sorted(row["title"] for row in detail(both)["parts"][1]["rows"]) == ["Midterm 1", "Midterm 2"]
    # And where the two places date that thing differently, so that it stays two rows on the lists: it is still that thing's own score.
    apart = elsewhere(read_whole(tmp_path / "apart", change=homework_only(syllabus="", groups=mixed, weighted=True)), [scored("Midterm 1", "75 / 100", "2026-11-10T20:00:00Z")])
    assert stands(apart)["score"] == "80.0" and detail(apart)["held"] == [] and stands(apart)["outside"] == 1


# ---------------------------------------------------------------- what is news, and which term


def test_a_course_newly_read_whole_tells_none_of_its_old_grades_as_news(tmp_path):
    """Seen on the user's own Noir: three courses went from a name and a grade to read whole, and 163 grades were stamped
    as posted that day."""
    mine, _, _ = home(tmp_path, now=NOW)
    assert mine.connect("canvas", "browser", {"agreed": True})["ok"]
    made, _ = canvas_whole.practice(NOW)
    host = Host(tmp_path / "school", lambda message: None, clock=lambda: "2026-12-23T08:30:00Z")

    def hand(courses, at):
        host.clock = lambda: at
        host.hear({"type": "hello", "version": "0.4.0", "sites": [{"site": made["site"], "kind": "canvas", "state": "read", "at": at, "why": ""}]})
        for one in courses:
            host.hear({"type": "course", "site": made["site"], "course": one})
        host.hear({"type": "read", "site": made["site"], "kind": "canvas", "listed": [one["id"] for one in courses]})
        mine.check("canvas")
        due = mine.listing()["due"]
        return [one for one in [*due["items"], *due["undated"], *due["rest"]] if one["course"] == "MATH 240"]

    whole = made["courses"][1]
    assert whole["code"] == "MATH 240"
    by_name = [{**whole, "skipped": "past", "groups": [], "modules": []} if one is whole else one for one in made["courses"]]
    assert hand(by_name, "2026-12-23T08:30:00Z") == []  # read by its name and grade alone: none of its work
    after = hand(made["courses"], "2026-12-23T09:30:00Z")
    assert {one["title"] for one in after} >= {"Problem set 8", "Problem set 9"} and any(one.get("graded") for one in after)
    assert not any(one.get("posted") or one.get("first") for one in after)  # a term's work and old grades all at once are no news
    # A grade posted after that, on a course already read whole, still is.
    work = made["courses"][1]["groups"][0]["assignments"][0]
    work["submission"] = {"workflow_state": "graded", "score": 17, "submitted_at": "2026-12-19T20:00:00Z"}
    later = {one["title"]: one for one in hand(made["courses"], "2026-12-23T10:30:00Z")}
    assert later[work["name"]].get("posted")


def test_a_term_is_named_as_the_course_site_names_it_whichever_place_was_read_first(tmp_path):
    """The user's course site says "Autumn", the other place "Fall": one term, and the name on the page was the other place's."""
    mine = elsewhere(read_whole(tmp_path), [scored("Midterm 1", "60 / 100")])
    mine._state["gradescope"]["courses"][0]["term"] = TERM.replace("Fall", "Autumn")
    mine._state = dict(sorted(mine._state.items(), key=lambda pair: pair[0] != "gradescope"))  # the other place first in the file
    now = next(one for one in mine.listing()["due"]["terms"] if one["current"])
    assert now["name"] == TERM and terms.key_of(TERM) == terms.key_of(TERM.replace("Fall", "Autumn")) == now["key"]


def test_a_term_is_coming_only_when_it_has_not_begun_and_is_neither_now_nor_over():
    at = lambda days: (NOW + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    now, coming, over = terms.made("Fall 2026", at(-80), at(10)), terms.made("Winter 2027", at(12), at(90)), terms.made("Spring 2026", at(-300), at(-200))
    year = terms.made("Training 101", at(-100), at(200))  # no season in its name, and in progress: it stands with what is now
    told = [now, coming, over, year]
    current = terms.now_of(told, NOW)
    assert current == now["key"] and [terms.is_coming(one, current, NOW, told) for one in told] == [False, True, False, False]
    assert terms.coming_keys(told, NOW) == {coming["key"]} and terms.is_coming(coming, "", NOW, told) is False  # with no term that is now, none is "to come"
    assert [(row["name"], row["coming"]) for row in terms.listed(told, NOW) if row["coming"]] == [("Winter 2027", True)]
    # Told by name alone: a winter whose month has not come is coming; once it has, it is not.
    named = [terms.made("Fall 2026"), terms.made("Winter 2027")]
    assert terms.coming_keys(named, NOW) == {"2027-winter"} and terms.coming_keys(named, NOW.replace(year=2027, month=1, day=6)) == set()
    assert terms.coming_keys([terms.made("Winter 2027")], NOW) == set()  # the only term there is, is the one that is now


def test_a_line_about_one_part_or_about_the_students_choice_is_no_word_that_the_higher_way_counts():
    assert ways(TWO + "<p>The higher midterm counts more.</p>")["rule"] == ""
    assert ways(TWO + "<p>Tell me by week 2 which option you choose. The better one is yours to judge.</p>")["rule"] == ""
    assert ways(TWO + "<p>The better scheme counts.</p>")["rule"] == "best" and ways(TWO + "<p>Your grade is the maximum of the two.</p>")["rule"] == "best"


def test_how_homework_is_marked_said_over_the_whole_list_takes_nothing_from_it_and_a_cumulative_final_is_the_final():
    for over in ("Homework is graded on completion.", "Grading criteria", "All assignments will be graded on Gradescope."):
        told = grading.weights_in(markup.blocks_of(f"<p>{over}</p><ul><li>Homework: 40%</li><li>Midterm: 25%</li><li>Final: 35%</li></ul>", ""))
        assert [one["name"] for one in told] == ["Homework", "Midterm", "Final"], over
    assert next(one for one in grading.weights_in(markup.blocks_of("<ul><li>Best 30 of 40 reading checks: 40%</li><li>Exams: 60%</li></ul>", "")) if "count" in one)["count"] == 30
    beside = "<p>Homework is graded on completion.</p><ul><li>Homework: 40%</li><li>Midterm: 25%</li><li>Final: 35%</li></ul><p>We meet twice a week.</p><p>Bring a laptop.</p><p>Your lab grade:</p><ul><li>Prelabs: 50%</li><li>Lab reports: 50%</li></ul>"
    assert [one["name"] for one in grading.weights_in(markup.blocks_of(beside, ""))] == ["Homework", "Midterm", "Final"]
    assert grading._base({"name": "Cumulative final exam"}) == grading._base({"name": "Comprehensive final exam"}) == grading._base({"name": "Final exam"})


@pytest.mark.parametrize("line, count, of", [("Reading checks (best 30 of 40): 40%", 30, "Reading checks"), ("Labs (best 8 of 10 labs): 40%", 8, "Labs"), ("Clicker days (best 24 of 26) 40%", 24, "Clicker days"), ("Quizzes, best 2 of 3, 40%", 2, "Quizzes"), ("Quizzes (best two quiz scores): 40%", 2, "Quizzes")])
def test_which_of_a_parts_scores_count_is_read_with_the_number_its_line_gives(line, count, of):
    parts = grading.weights_in_text(f"{line}\nMidterm 20%\nFinal 40%")
    assert parts[0] == {"name": of, "weight": "40", "pick": "best", "count": count, "of": of}


@pytest.mark.parametrize("over", ["Grading criteria", "Evaluation Criteria:", "All assignments will be graded on Gradescope.", "Homework is graded on completion.", "What counts"])
def test_a_line_over_the_shares_about_how_things_are_marked_takes_nothing_from_them(over):
    three = [{"name": "Homework", "weight": "40"}, {"name": "Midterm", "weight": "25"}, {"name": "Final", "weight": "35"}]
    assert grading.weights_in_text(f"{over}\nHomework 40%\nMidterm 25%\nFinal 35%") == three
    # Nor is one part's own breakdown taken for the course's, further down.
    assert grading.weights_in_text(f"{over}\nHomework 40%\nMidterm 25%\nFinal 35%\n\nThe lab meets on Tuesdays.\nBring your notebook.\nYour lab grade:\nPrelabs 50%\nLab reports 50%") == three


def test_the_sentence_that_says_the_higher_counts_is_heard_wherever_it_stands():
    # Right over the first list, or between the two, it was set aside as a heading: the page said the syllabus doesn't say which one counts (review, 26 December 2026).
    over = "<p>Your grade is the higher of these two:</p>" + TWO
    between = TWO.replace("<p><b>Grading scheme 2:</b></p>", "<p>Whichever is higher counts.</p><p><b>Grading scheme 2:</b></p>")
    assert ways(over)["rule"] == "best" and ways(between)["rule"] == "best" and names(ways(over)) == names(ways(between)) == ["Grading scheme 1", "Grading scheme 2"]
    assert ways(TWO)["rule"] == ""
