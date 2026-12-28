"""A break between two terms, and an assignment the user puts away (27 December 2026).

The user, on their own Home a few days after their quarter ended: "the last quarter assignments that I missed are still being displayed as
pass due date. Since the quarter is over it should'nt display the older courses anymore. Once winter quarter starts the autumn quarter
courses should drop and winter courses should display only. During breaks it shouldn't display any assignments on it. Also I want to be able
to click assignments where I can ignore them." The cause was a rule of Noir's own: the newest term that had begun was the one that is now
until the next one began, over or not. Everything here is made up."""

import json
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from concierge import notices
from concierge.connections import NOT_LISTED, Connections, canvas_whole, terms
from concierge.connections.shape import moment
from tests.test_course_reader import home
from tests.test_gradescope_check import MATH, Home, Site, course_page, pasted_as, pasted_then_signed_in, row, stamp
from tests.test_terms import read_whole

OVER = datetime(2026, 12, 27, 18, 0, tzinfo=timezone.utc)  # a few days after the made-up autumn's last day, and before anything has begun
# A school that opens a quarter's courses a year before they are taught, as told of by its course site.
AUTUMN = {"name": "Autumn 2026", "start": "2025-09-30T08:00:00Z", "end": "2026-12-23T08:00:00Z"}
WINTER = {"name": "Winter 2027", "start": "2026-01-04T08:00:00Z", "end": "2027-03-24T08:00:00Z"}
TRAINING = {"name": "2026-2027 Safety training", "start": "2026-03-30T07:00:00Z", "end": "2027-09-28T07:00:00Z"}


def at(text):
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def how(told, now, **flags):
    """What each term is said to be, and the break there is. `flags`: what the listing knows of a term's work, by its key."""
    known = [{**term, **flags.get(term["key"].replace("-", "_"), {})} for term in terms.gather(told)]
    between = terms.lull(known, now)
    return {one["name"]: "+".join(word for word in ("current", "past", "coming") if one[word]) for one in terms.listed(known, now)}, between


# ---------------------------------------------------------------- when a term is over, with the next still to begin


def test_a_term_is_over_from_its_last_day_and_nothing_is_now_until_the_next_begins():
    told = [WINTER, AUTUMN, TRAINING]
    assert how(told, at("2026-12-22T12:00:00")) == ({"Winter 2027": "coming", "Autumn 2026": "current", "2026-2027 Safety training": ""}, None)
    said, between = how(told, OVER)
    assert said == {"Winter 2027": "coming", "Autumn 2026": "past", "2026-2027 Safety training": ""}
    # What comes next is named, with no first day where the day its place gives is not the day it is taught.
    assert between == {"over": {"key": "2026-fall", "name": "Autumn 2026"}, "next": {"key": "2027-winter", "name": "Winter 2027", "begins": ""}}
    assert how(told, at("2027-01-04T12:00:00")) == ({"Winter 2027": "current", "Autumn 2026": "past", "2026-2027 Safety training": ""}, None)
    dated = {**WINTER, "start": "2027-01-04T08:00:00Z"}
    later = {"name": "Spring 2027", "start": "2027-03-29T07:00:00Z", "end": "2027-06-11T07:00:00Z"}
    assert how([later, AUTUMN, dated], OVER)[1]["next"] == {"key": "2027-winter", "name": "Winter 2027", "begins": "2027-01-04T08:00:00Z"}  # the first of two to come
    assert how([AUTUMN], OVER)[1] == {"over": {"key": "2026-fall", "name": "Autumn 2026"}, "next": None}
    assert how([WINTER], OVER) == ({"Winter 2027": "current"}, None) and how([], OVER) == ({}, None)  # one to come and none before it is no break


def test_a_term_is_not_over_while_its_work_is_still_to_come_unless_its_day_and_its_site_both_say_so():
    # Some schools end a term with its last class, and its finals come after.
    assert how([WINTER, AUTUMN], OVER, **{"2026_fall": {"soon": True}})[1] is None
    closed = {**AUTUMN, "closed": True}
    assert how([WINTER, closed], OVER, **{"2026_fall": {"soon": True}})[1]["over"]["name"] == "Autumn 2026"  # a thing dated wrongly is no work of a term that is over by both
    # The site's own word that every course of it is over is enough by itself, before its last day too; and not over work still to come.
    open_still = {"name": "Autumn 2026", "start": "2026-09-30T07:00:00Z", "end": "2027-01-10T08:00:00Z"}
    assert how([open_still], OVER)[1] is None and how([{**open_still, "closed": True}], OVER)[1] is not None
    assert how([{**open_still, "closed": True}], OVER, **{"2026_fall": {"soon": True}})[1] is None
    assert terms.gather([{"name": "Fall 2026"}, closed])[0]["closed"] is True and "closed" not in terms.gather([{"name": "Fall 2026"}, AUTUMN])[0]


def test_a_term_told_by_its_name_alone_is_over_only_once_it_is_late_for_one_and_nothing_was_due_in_it_for_a_week():
    told = [{"name": "Fall 2026"}]
    assert how(told, at("2026-12-24T12:00:00"))[1] is None and how(told, at("2026-12-25T12:00:00"))[1]["over"]["name"] == "Fall 2026"
    for held in ({"lately": True}, {"soon": True}):
        assert how(told, OVER, **{"2026_fall": held})[1] is None
    # One with a last day of its own goes by that and not by its name.
    assert how([{"name": "Fall 2026", "end": "2027-01-20T00:00:00Z"}], OVER)[1] is None
    ends = {name: [day for day in ("2027-04-30", "2027-05-01", "2027-06-20", "2027-06-21", "2027-09-05", "2027-09-06") if how([{"name": name}], at(f"{day}T12:00:00"))[1]][0] for name in ("Winter 2027", "Spring 2027", "Summer 2027")}
    assert ends == {"Winter 2027": "2027-05-01", "Spring 2027": "2027-06-21", "Summer 2027": "2027-09-06"}  # a winter term runs to April at some schools
    assert how([{"name": "Default Term"}], OVER)[1] is None  # and one nothing can place is never said to be over


def test_a_reading_says_of_each_term_whether_the_site_calls_every_course_of_it_over():
    reading = lambda *courses: {"version": 1, "site": "https://canvas.school.test", "kind": "canvas", "courses": [{"id": str(n), "code": f"CIVE 31{n}", "groups": [], **one} for n, one in enumerate(courses)]}  # noqa: E731
    fall, spring = {"term": "Fall 2026"}, {"term": "Spring 2026"}
    closed = lambda *courses: {one["name"]: one.get("closed", False) for one in canvas_whole.terms_of(reading(*courses))}  # noqa: E731
    assert closed({**fall, "over": True}, {**fall, "over": True}, {**spring, "skipped": "past"}) == {"Fall 2026": True, "Spring 2026": True}
    assert closed({**fall, "over": True}, fall) == {"Fall 2026": False}  # one course still going holds it open
    assert closed({"term": "Autumn 2026", "over": True}, fall) == {"Autumn 2026": False, "Fall 2026": False}  # however the site writes its name


# ---------------------------------------------------------------- the listing in a break


def ended(made):
    """The made-up courses of the term that is now, as a school that has just closed it tells them."""
    for one in made["courses"][:3]:
        one.update(term="Autumn 2026", term_start=AUTUMN["start"], term_end=AUTUMN["end"], over=True)
    made["courses"][:] = [one for one in made["courses"] if one["id"] != "5"]
    made["courses"].append({"id": "9", "name": "Electronics", "code": "ELEC 110", "term": "Winter 2027", "term_start": WINTER["start"], "term_end": WINTER["end"], "syllabus": "", "enrollments": [], "weighted": False, "modules": [],
                            "groups": [{"id": "91", "name": "Homework", "weight": 0, "assignments": [{"id": "90", "name": "Homework 1", "due_at": "2026-12-31T23:59:00Z", "points_possible": 10, "submission_types": ["online_upload"],
                                                                                                    "html_url": "https://canvas.practice.example/courses/9/assignments/90", "submission": {"workflow_state": "unsubmitted"}}]}]})


def test_what_was_missed_in_a_quarter_that_is_over_leaves_the_list_and_stays_under_its_quarter(tmp_path):
    mine = read_whole(tmp_path, now=OVER, change=ended)
    due = mine.listing()["due"]
    assert due["between"] == {"over": {"key": "2026-fall", "name": "Autumn 2026"}, "next": {"key": "2027-winter", "name": "Winter 2027", "begins": ""}}
    assert [one["title"] for one in due["items"]] == ["Homework 1"] and due["items"][0]["coming"] == "2027-winter" and due["undated"] == []
    missed = {one["title"]: one for one in due["rest"]}["Lab report 3"]
    assert missed["state"] == "missing" and missed["past"] == "2026-fall"  # not lost: it is where a look back finds it
    assert [(one["name"], one["current"], one["past"], one["coming"]) for one in due["terms"]] == [("Winter 2027", False, False, True), ("Autumn 2026", False, True, False), ("Spring 2026", False, True, False)]
    assert {one["course"]: one.get("past") for one in due["standing"]} == {"BIO 201": "2026-fall", "MATH 240": "2026-fall", "ENGL 110": "2026-fall", "CHEM 142": "2026-spring"}
    assert mine.mark(missed["id"], True)["why"] == NOT_LISTED
    # It is kept, so a window opened with nothing read again says the same.
    assert home(tmp_path, now=OVER)[0].listing()["due"]["between"] == due["between"]


def test_once_the_next_quarter_begins_only_its_courses_are_listed(tmp_path):
    mine = read_whole(tmp_path, now=at("2027-01-04T18:00:00"), change=ended)
    due = mine.listing()["due"]
    assert "between" not in due and [(one["name"], one["current"]) for one in due["terms"]][0] == ("Winter 2027", True)
    assert {one["course"] for one in due["items"]} == {"ELEC 110"} and not due["items"][0].get("coming")
    assert {one["past"] for one in due["rest"]} == {"2026-fall"}


def test_a_term_known_only_by_a_checked_places_name_for_it_is_held_open_by_its_own_work(tmp_path):
    """A place checked course by course keeps the term with the course and not with each thing: its work held no term open."""
    site = Site()
    site.pages["/courses/101"] = course_page(row("Essay 1", stamp(-2), "No Submission"))
    site.pages["/courses/102"] = course_page(row("Final project", stamp(8), "No Submission"))
    here = Home(tmp_path, site=site)
    here.sign_in()
    here.later(24 * 6)  # 27 December: late for a fall term, and its final project is due on the 29th
    assert "between" not in here.here.listing()["due"] and "Essay 1" in {one["title"] for one in here.due()}
    here.later(24 * 4)  # the 31st: due two days ago, so it may still be that nobody has put up what comes next
    assert "between" not in here.here.listing()["due"]
    here.later(24 * 8)
    due = here.here.listing()["due"]
    assert due["between"]["over"]["name"] == "Fall 2026" and due["items"] == [] and {one["past"] for one in due["rest"]} >= {"2026-fall"}


@pytest.mark.parametrize("change", [lambda one: one.update(state="handed_in"), lambda one: one.update(due="2027-01-12T08:00:00Z"), lambda one: one.update(kind="event"), lambda one: None])
def test_only_work_still_to_do_before_long_holds_a_term_open_past_its_last_day(tmp_path, change):
    """Not what is handed in or put away, not a thing dated weeks after the term, and no class meeting."""
    def made_of(made):
        ended(made)
        for one in made["courses"][:3]:
            one.pop("over")  # by its last day alone
            one["groups"] = []
        made["courses"][1]["groups"] = [{"id": "21", "name": "Homework", "weight": 0, "assignments": [{"id": "77", "name": "Course reflection", "due_at": "2027-01-02T23:59:00Z", "points_possible": 1, "submission_types": ["online_text_entry"], "submission": {"workflow_state": "unsubmitted"}}]}]
    mine = read_whole(tmp_path, now=OVER, change=made_of)
    listing = mine.listing()["due"]
    stray = next(one for one in listing["items"] if one["title"] == "Course reflection")
    assert "between" not in listing
    held = next(one for one in mine._state["canvas"]["items"] if one["title"] == "Course reflection")
    before = dict(held)
    change(held)
    if held == before:
        assert mine.ignore(stray["id"], True)["ok"]
    assert mine.listing()["due"]["between"]["over"]["name"] == "Autumn 2026"


def test_a_thing_whose_place_names_no_term_goes_by_its_day(tmp_path):
    """A calendar link says no term: what it lists from before a break, or from before the term that is now, is of the one that is over."""
    def beside(mine, *days):
        for n, day in enumerate(days):
            mine._state["canvas"]["items"].append({"id": f"canvas:feed:x{n}", "source": "canvas", "title": f"Worksheet {n}", "course": "NURS 210", "due": day, "day": len(day) == 10, "kind": "assignment", "link": "", "state": ""})
        due = mine.listing()["due"]
        return {one["title"]: one.get("past", "") for one in [*due["items"], *due["rest"]] if one["title"].startswith("Worksheet")}
    mine = read_whole(tmp_path / "a", now=OVER, change=ended)
    today = OVER.astimezone().date()
    assert beside(mine, "2026-12-18", (today - timedelta(days=1)).isoformat(), today.isoformat(), "2027-01-06") == {"Worksheet 0": "2026-fall", "Worksheet 1": "2026-fall", "Worksheet 2": "", "Worksheet 3": ""}
    mine = read_whole(tmp_path / "b", now=at("2027-01-05T18:00:00"), change=ended)
    assert beside(mine, "2026-12-28", "2027-01-02", "2027-01-08") == {"Worksheet 0": "2026-fall", "Worksheet 1": "", "Worksheet 2": ""}  # the winter that is now began on the 1st, by its name
    # Where no term is told of at all, nothing is said of one.
    alone, _, _ = home(tmp_path / "c", now=OVER)
    assert alone.connect("canvas", "feed", {"link": "https://canvas.school.test/feeds/calendars/user_x.ics"})["ok"] in (True, False)
    assert "between" not in alone.listing()["due"]


def test_a_grade_whose_place_names_no_term_is_the_ended_terms_in_a_break(tmp_path):
    mine = read_whole(tmp_path, now=OVER, change=ended)
    mine._state["canvas"]["standing"].append({"course": "NURS 210", "score": "88.0", "grade": "B+", "term": ""})
    assert {one["course"]: one.get("past") for one in mine.listing()["due"]["standing"]}["NURS 210"] == "2026-fall"


# ---------------------------------------------------------------- an assignment the user puts away


def by_title(listing):
    due = listing["due"]
    return {one["title"]: one for one in [*due["items"], *due["undated"], *due["rest"]]}


def test_a_thing_put_away_says_so_until_it_is_taken_back_and_outlives_a_restart(tmp_path):
    mine = read_whole(tmp_path)
    path = tmp_path / "connections.json"
    assert "marks" not in json.loads(path.read_text(encoding="utf-8"))  # a file with nothing chosen is as it always was
    lab = by_title(mine.listing())["Lab report 3"]
    before = next(one for one in mine.listing()["due"]["standing"] if one["course"] == "BIO 201")
    done = mine.ignore(lab["id"], True)
    assert done["ok"] and by_title(done["listing"])["Lab report 3"]["ignored"] is True and "ticked" not in by_title(done["listing"])["Lab report 3"]
    assert [title for title, one in by_title(done["listing"]).items() if one.get("ignored")] == ["Lab report 3"]
    assert next(one for one in done["listing"]["due"]["standing"] if one["course"] == "BIO 201") == before  # its score counts as it did
    assert json.loads(path.read_text(encoding="utf-8"))["marks"]["ignored"] == {lab["id"]: moment(mine._now())}
    again, _, _ = home(tmp_path, now=mine._now())
    assert by_title(again.listing())["Lab report 3"]["ignored"] is True and "ignored" not in json.dumps(again._state["canvas"]["items"])
    back = again.ignore(lab["id"], False)
    assert again.mark(lab["id"], False)["ok"] and back["ok"] and "ignored" not in by_title(back["listing"])["Lab report 3"] and "marks" not in json.loads(path.read_text(encoding="utf-8"))


def test_a_file_with_a_choice_of_another_kind_says_nothing_of_this_one(tmp_path):
    mine = read_whole(tmp_path)
    assert mine.series("canvas", "BIO 201", "Lecture", "hide")["ok"]
    assert "ignored" not in json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]


def test_a_thing_put_away_in_its_term_is_only_an_old_thing_once_the_term_is_over(tmp_path):
    mine = read_whole(tmp_path, now=OVER, change=ended)
    mine._marks["ignored"][by_title(mine.listing())["Lab report 3"]["id"]] = "2026-12-20T00:00:00Z"
    old = by_title(mine.listing())["Lab report 3"]
    assert old["past"] == "2026-fall" and "ignored" not in old


def test_what_can_be_put_away_and_what_cannot(tmp_path):
    here = Connections(practice=True, now=lambda: datetime(2026, 12, 23, 9, 0, tzinfo=timezone.utc))
    assert here.connect("canvas", "feed", {"link": "https://canvas.practice.example/feeds/calendars/user_x.ics"})["ok"] and here.connect("gradescope", "check", {"agreed": True})["ok"]
    due = here.listing()["due"]
    event = next(one for one in due["items"] if one["sort"] == "event")
    past = next(one for one in due["rest"] if one.get("past"))
    for ident in (event["id"], past["id"], "nothing", "", None, 5):
        refused = here.ignore(ident, True)
        assert refused["ok"] is False and refused["why"] == NOT_LISTED and refused["listing"]["due"] == due
    loose = due["undated"][0]
    assert here.ignore(loose["id"], True)["ok"] and next(one for one in here.listing()["due"]["undated"] if one["id"] == loose["id"])["ignored"] is True  # one with no date can be


def test_a_row_of_two_places_is_put_away_under_both_and_so_is_the_same_thing_under_another_id(tmp_path):
    site = Site()
    here = Home(tmp_path, site=site, state={"canvas": {"way": "feed", "values": {}, "since": "2026-12-21T18:00:00Z", "found": "", "checked": "2026-12-21T18:00:00Z", "error": "",
                                                       "items": [{"id": "canvas:feed:event-assignment-9", "source": "canvas", "title": "Problem set 9", "course": "MATH 240", "due": (here_day := stamp(0).split()[0]), "day": True, "kind": "assignment", "link": "", "state": ""}]}})
    assert here_day
    here.sign_in()
    shown = by_title(here.here.listing())["Problem set 9"]
    assert shown["source"] == "canvas" and len(shown["merged"]) == 1
    assert here.here.ignore(shown["id"], True)["ok"] and set(here.here._marks["ignored"]) == {shown["id"], *shown["merged"]}
    here.here._state["canvas"]["items"] = []  # the calendar stops listing it: the other place's own row is put away still
    alone = by_title(here.here.listing())["Problem set 9"]
    assert alone["source"] == "gradescope" and alone["ignored"] is True
    # Its instructor moves its date, and a namesake comes: the ids move with them, and what the user said goes along.
    site.pages["/courses/102"] = course_page(row("Problem set 9", stamp(3), "No Submission"), MATH[1], row("Problem set 9", stamp(9), "No Submission"))
    here.later(4)
    here.here.check()
    assert [one["due"][:10] for one in here.due() if one["title"] == "Problem set 9" and one.get("ignored")] == [] or len([one for one in here.due() if one.get("ignored")]) == 1
    here.here.disconnect("gradescope")
    assert not [ident for ident in here.here._marks["ignored"] if ident.startswith("gradescope:")]


def test_one_put_away_before_a_second_place_listed_it_stays_away_when_the_first_stops(tmp_path):
    here = Home(tmp_path)
    here.sign_in()
    own = by_title(here.here.listing())["Problem set 9"]["id"]
    assert here.here.ignore(own, True)["ok"]
    here.here._state["canvas"] = {"way": "feed", "values": {}, "since": "2026-12-21T18:00:00Z", "found": "", "checked": "2026-12-21T18:00:00Z", "error": "",
                                  "items": [{"id": "canvas:feed:event-assignment-9", "source": "canvas", "title": "Problem set 9", "course": "MATH 240", "due": stamp(0).split()[0], "day": True, "kind": "assignment", "link": "", "state": ""}]}
    here.here._spread()  # as at every read
    assert set(here.here._marks["ignored"]) == {own, "canvas:feed:event-assignment-9"}


def test_what_was_put_away_in_a_check_is_put_away_in_a_list_pasted_under_another_name_and_the_other_way_round(tmp_path):
    (tmp_path / "a").mkdir()
    here = Home(tmp_path / "a")
    here.sign_in()
    assert here.here.ignore(by_title(here.here.listing())["Problem set 10"]["id"], True)["ok"]
    here.here.paste("gradescope", "Linear Algebra", f"Problem set 10\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(7)}\nProblem set 9\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(0)}", keep=True)
    shown = by_title(here.here.listing())
    assert shown["Problem set 10"]["course"] == "Linear Algebra" and shown["Problem set 10"]["ignored"] is True and "ignored" not in shown["Problem set 9"] and "ticked" not in shown["Problem set 10"]
    (tmp_path / "b").mkdir()
    # The other way round: put away on a pasted list, with its tick taken off again, and then read by the check.
    def first(home):
        lab = home.due()[0]["id"]
        home.here.mark(lab, False)
        assert home.here.ignore(lab, True)["ok"]
    checked = pasted_then_signed_in(tmp_path / "b", first)
    assert [(one["title"], one["course"]) for one in checked.due() if one.get("ignored")] == [("Lab report 3", "BIO 201")]


def test_what_was_put_away_follows_its_thing_when_the_way_in_changes(tmp_path):
    here = Home(tmp_path)
    here.here.paste("gradescope", "BIO 201", "Name\tStatus\tReleased\tDue\nLab report 3\tNo Submission\tDec 12\tDec 24 at 11:59PM\nField notes\tNo Submission\tDec 12\tDec 26 at 11:59PM", keep=True)
    lab = by_title(here.here.listing())["Lab report 3"]
    assert here.here.ignore(lab["id"], True)["ok"]
    here.here.paste("gradescope", "BIO201", "Name\tStatus\tReleased\tDue\nLab report 3\tNo Submission\tDec 12\tDec 24 at 11:59PM\nQuiz 5\tNo Submission\tDec 12\tDec 27 at 11:59PM", keep=True)
    assert [title for title, one in by_title(here.here.listing()).items() if one.get("ignored")] == ["Lab report 3"]
    here.here.paste("gradescope", "BIO 201", "Name\tStatus\tReleased\tDue\nQuiz 5\tNo Submission\tDec 12\tDec 27 at 11:59PM", keep=True)
    assert here.here._marks["ignored"] == {}  # what the list holds no more is said of nothing


def test_one_left_out_of_a_reading_once_keeps_the_users_word_and_a_file_changed_by_hand_stops_nothing(tmp_path):
    mine = read_whole(tmp_path)
    lab = by_title(mine.listing())["Lab report 3"]["id"]
    assert mine.ignore(lab, True)["ok"]
    had = {one["id"]: one["due"] for one in mine._state["canvas"]["items"]}
    mine._keep_marks("canvas", had, {ident: day for ident, day in had.items() if ident != lab})
    assert lab in mine._marks["ignored"] and lab in mine._marks["gone"]
    mine._now = lambda: datetime(2027, 6, 1, tzinfo=timezone.utc)
    mine._keep_marks("canvas", {}, {})
    assert mine._marks["ignored"] == {} and mine._marks["gone"] == {}  # and is let go of long after
    # Where a place knows its things by name, one that comes back due at another time may be another thing.
    for back, kept in (("2026-12-20", ["gradescope:x"]), ("2027-01-20", [])):
        mine._marks["ignored"], mine._marks["gone"] = {"gradescope:x": "2026-12-19T00:00:00Z"}, {}
        mine._keep_marks("gradescope", {"gradescope:x": "2026-12-20"}, {})
        mine._keep_marks("gradescope", {}, {"gradescope:x": back})
        assert list(mine._marks["ignored"]) == kept
    path = tmp_path / "connections.json"
    for odd in ("words", ["x"], {"canvas:1": 5, "x": "2026-12-01T00:00:00Z"}):
        kept = json.loads(path.read_text(encoding="utf-8"))
        kept.setdefault("marks", {})["ignored"] = odd
        kept["connections"]["canvas"]["items"][0]["ignored"] = True  # what a listing works out is never read back
        path.write_text(json.dumps(kept), encoding="utf-8")
        again, _, _ = home(tmp_path)
        assert "ignored" not in json.dumps(again.listing()["due"]["items"] + again.listing()["due"]["rest"]) and again.listing()["due"]["items"] and all(isinstance(when, str) for when in again._marks["ignored"].values())


def test_no_more_is_kept_than_there_is_room_for(tmp_path, monkeypatch):
    import concierge.connections as connections

    monkeypatch.setattr(connections, "MAX_MARKS", 2)
    mine = read_whole(tmp_path)
    clock = [mine._now()]
    mine._now = lambda: clock[0]
    for title in ("Lab report 3", "Problem set 9", "Quiz 6"):
        clock[0] += timedelta(minutes=1)
        assert mine.ignore(by_title(mine.listing())[title]["id"], True)["ok"]
    assert [title for title, one in by_title(mine.listing()).items() if one.get("ignored")] == ["Problem set 9", "Quiz 6"]  # the oldest goes first


def test_the_windows_call_puts_a_thing_away(tmp_path):
    from concierge.ui.workspace import Bridge
    from concierge.ui.workspace.saved import SavedWorkspace

    mine = read_whole(tmp_path)
    bridge = Bridge(SavedWorkspace(None), connections=mine)
    lab = by_title(mine.listing())["Lab report 3"]["id"]
    assert by_title(bridge.ignore_thing(lab, 1)["listing"])["Lab report 3"]["ignored"] is True
    assert "ignored" not in by_title(bridge.ignore_thing(lab, 0)["listing"])["Lab report 3"]


# ---------------------------------------------------------------- what is told with nobody looking


def test_nothing_put_away_is_told_and_a_term_that_has_just_ended_still_tells_its_last_grades(tmp_path):
    mine = read_whole(tmp_path, now=OVER, change=ended)
    said = moment(OVER - timedelta(hours=2))
    for one in mine._state["canvas"]["items"]:
        if one["title"] in ("Homework 1", "Lab report 3"):
            one["first"] = said
        if one["title"] == "Lab report 2":
            one["posted"] = said
    mine._state["canvas"]["items"].append({**next(one for one in mine._state["canvas"]["items"] if one["title"] == "Lab report 2"), "id": "canvas:assignment:700", "title": "Old lab", "course": "CHEM 142", "term": "Spring 2026", "posted": said})  # of a term long over: no news
    told = notices.news(mine.listing(), OVER)
    assert [(one["kind"], one["title"]) for one in told] == [("work", "Homework 1"), ("grade", "Lab report 2")]  # and not what was first seen of the term that is over
    assert mine.ignore(by_title(mine.listing())["Homework 1"]["id"], True)["ok"]
    listing = mine.listing()
    assert [one["title"] for one in notices.news(listing, OVER)] == ["Lab report 2"]
    for odd in ("x", {"over": "x"}, {"over": {}}, {}):  # a break that is no break, in a file or a listing changed by hand
        listing["due"]["between"] = odd
        assert notices.news(listing, OVER) == []


# ---------------------------------------------------------------- in the window


def moved(listing, by):
    """A listing made on the test's own day, as if made now: the page works out what is due by the computer's clock."""
    def shift(value):
        if isinstance(value, dict):
            return {key: shift(one) for key, one in value.items()}
        if isinstance(value, list):
            return [shift(one) for one in value]
        if isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\d(T\d\d:\d\d:\d\dZ)?", value):
            day = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return moment(day + by) if "T" in value else (day + timedelta(days=by.days)).date().isoformat()
        return value
    return shift(listing)


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    node = shutil.which("node")
    if not node:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    now = datetime.now(timezone.utc)

    def bare(made):
        ended(made)
        made["courses"].pop()

    def dated(made):
        ended(made)
        made["courses"][-1]["term_start"] = "2027-01-04T08:00:00Z"

    def still_going(made):
        ended(made)
        for one in made["courses"][:3]:
            one.pop("over")  # by the site's word it goes on, and its work is still to come

    listings = {name: moved(read_whole(tmp_path_factory.mktemp(name), now=OVER, change=change).listing(), now - OVER) for name, change in (("rest", ended), ("bare", bare), ("dated", dated))}
    listings["before"] = moved(read_whole(tmp_path_factory.mktemp("before"), now=OVER, change=still_going).listing(), now - OVER)
    going = Connections(practice=True).connect("canvas", "own", {"address": "https://canvas.practice.example", "agreed": True})["listing"]
    lab = next(one for one in going["due"]["items"] if one["title"] == "Lab report 3")
    play = tmp_path_factory.mktemp("break") / "play.json"
    play.write_text(json.dumps({**listings, "now_on": going, "lab": lab["id"], "now": moment(now)}), encoding="utf-8")
    done = subprocess.run([node, str(Path(__file__).with_name("workspace_break.js")), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_home_lists_no_assignment_in_a_break_and_says_which_term_is_over(played):
    rest = played["rest"]["home"]
    assert rest["say"] == "Nothing needs you.Autumn 2026 is over." and rest["week"] == "Winter 2027's courses show here once it begins."
    assert rest["rows"] == [] and rest["badge"] == "" and rest["offers"] == 0 and rest["hidden"] == [] and rest["needs"] == 0 and rest["news"] == []
    # That something is due before long all the same is a number and a way there, and not the thing.
    assert rest["empty"] == "No assignments are listed between terms.1 thing is still due in the next 7 days" and played["rest"]["count"] == "0 due"
    assert rest["stands"] == [] and rest["side"] == "Where you standYour Autumn 2026 courses are over.See your Autumn 2026 grades"
    assert played["rest"]["spaces"] == ["ELEC 110"]
    # With a class that repeats, one hidden, a website's news, and no work of the term listed anywhere: none of it on Home in a break.
    crowded, going = played["crowded"], played["crowdedGoing"]
    assert crowded["offers"] == 0 and crowded["hidden"] == [] and crowded["news"] == [] and crowded["side"] == "Where you standYour Autumn 2026 courses are over."
    assert going["offers"] == 1 and going["hidden"] == ["Hidden from Home: Lecture, BIO 201 (3)Show again"] and "A website's news" in going["news"]  # and one hidden with nothing left to show is not said
    assert played["bare"]["home"]["week"] == "Your next courses show here once your school lists them." and played["bare"]["home"]["empty"] == "No assignments are listed between terms."
    assert re.fullmatch(r"Winter 2027 begins on \w+day \d+ \w{3}, and its courses show here then\.", played["dated"])


def test_the_term_that_is_over_is_one_press_away_with_its_grades_and_the_one_to_come_is_listed_by_itself(played):
    back, ahead, soon = played["rest"]["back"], played["rest"]["ahead"], played["rest"]["soon"]
    assert back["route"] == "coursework" and back["term"] == "Autumn 2026" and back["courses"] == ["BIO 201", "ENGL 110", "MATH 240"] and set(back["says"]) == {"Final grade", "Finished"}
    assert "Ignore" not in back["acts"] and "Mark done" not in back["acts"]
    assert played["rest"]["menu"] == [["Winter 2027", "coming up", False], ["-", "", False], ["Autumn 2026", "", True], ["Spring 2026", "", False]]
    for one in (ahead, soon):
        assert one["term"] == "Winter 2027" and one["heads"] == ["Winter 2027coming up"] and one["courses"] == ["ELEC 110"] and one["open"] == "Homework 1"
    assert soon["route"] == "coursework"
    left = played["rest"]["left"]  # a thing of the term was open when it ended
    assert left["was"] == "Lab report 3" and left["term"] == "Winter 2027" and left["open"] == "Homework 1"
    bare = played["bare"]["work"]
    assert bare["term"] == "Between terms" and bare["courses"] == [] and bare["quiet"] == ["Autumn 2026 is over."]
    assert bare["detail"] == ["Autumn 2026 is over. Your next courses show here once your school lists them."] and played["bare"]["back"]["term"] == "Autumn 2026"


def test_a_last_grade_posted_in_the_break_is_said_once_and_leads_to_its_thing(played):
    grade = played["rest"]["grade"]
    assert grade["toasts"] == ["Grade posted today: Lab report 2 in BIO 201."] and grade["home"] == ["Grade posted: Lab report 2"]
    assert "Final grade · 1 new grade" in grade["opened"]["says"] and grade["opened"]["term"] == "Autumn 2026" and grade["opened"]["open"] == "Lab report 2"


def test_home_says_no_more_of_work_about_a_thing_that_was_put_away(played):
    tasks = played["tasks"]
    assert played["restTasks"] == ["Tidy my notes"]  # nor of a draft about a thing of the term that is over
    assert tasks["ids"] == [True, True] and tasks["before"] == ["Draft: Essay draft", "Tidy my notes"] and tasks["after"] == ["Tidy my notes"]
    assert tasks["asked"] == ["Draft: Essay draft"]  # an agent's own question is asked all the same: work waits on it


def test_an_assignment_is_ignored_from_home_with_one_press_and_said_where_it_went(played):
    before, away = played["home"], played["away"]
    assert played["sums"] == {"counted": [1, 1], "began": "Winter 2027's courses show here once it begins.", "soon": 1, "websites": [True, False]}
    assert before["say"].startswith(("1 thing is overdue.", "2 things are overdue.")) and "Lab report 3" in [row.replace("New", "").strip()[:12] for row in before["rows"]]
    assert not any(row.startswith("Lab report 3") for row in away["home"]["rows"]) and len(away["home"]["rows"]) == len(before["rows"]) - 1
    assert int(away["home"]["badge"].split()[0]) == int(before["badge"].split()[0]) - 1 and "Lab report 3" not in away["home"]["week"]
    assert away["toasts"] == ["Noir ignores Lab report 3. It stays on the Assignments page, under Ignored."]


def test_on_the_assignments_page_it_stands_folded_under_ignored_and_can_be_taken_back(played):
    away, taken = played["away"], played["taken"]
    assert away["work"]["groups"][-1] == "Ignored1" or "Ignored1" in away["work"]["groups"]
    assert "Lab report 3" not in away["work"]["rows"] and away["row"].startswith("Lab report 3") and away["open"]["open"] == "Lab report 3"
    assert "Ignored" in away["open"]["on"] and "Start on it" not in away["open"]["acts"] and "Lab report 3" not in away["toHand"]
    assert "Ignored1" not in taken["groups"] and taken["open"] == "Lab report 3" and "Ignore" in taken["acts"] and "Start on it" in taken["acts"]
    assert any(row.startswith("Lab report 3") for row in played["takenHome"]["rows"]) and played["no"] == "It is not listed any more."
    assert not any(word in away["row"] for word in ("Missing", "Not handed in")) and re.search(r"\d+ \w{3}", away["row"])  # its day, as in the other groups of what is owed
    assert played["noParts"] == ["To do1", "Ignored1"]  # and so in a course that lists no parts of its grade
    assert not any(one.startswith("Ignored") for one in played["after"])  # handed in after all, it is with the rest of its part


def test_only_what_is_still_to_be_done_can_be_ignored(played):
    assert played["can"] == {"owed": True, "graded": False, "handed": False, "past": False, "event": False, "away": True}
    assert played["fresh"] == [True, False]
