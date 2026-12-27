"""A term's lectures read Panopto's own way (24 December 2026): each course's own folder found by its name on the
user's one yes, asked about only where several fit equally well, its lectures listed and their captions fetched as
they come, and nothing of another term's read.

The course site is a practice run's made-up one, read by a real Connections from the helper's own files; Panopto is
the stand-in of its own tests, which refuses what Panopto's own description doesn't allow. No test reaches the
internet, opens a browser or touches the computer's real password store, and no model is asked anything.
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from concierge.browser.host import Host
from concierge.connections import CATALOG, FILE_GONE, NOT_CONNECTED, NOT_FETCHED, Connections, canvas_whole, finding, panopto, terms
from concierge.connections.shape import moment
from concierge.ui.workspace import Bridge
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_coursework import Folders
from tests.test_panopto import SRT, TYPED, Reply, browser, lecture, listening, port, until  # noqa: F401  (port is a fixture)
from tests.test_terms import NOW, read_whole

TERM, BEFORE = terms.practice_names(NOW)  # "Fall 2026" and "Spring 2026", as the made-up course site says them
NEXT = terms.practice_next(NOW)
BIO, BIO_OLD, MATH, MATH_TOO, CHEM, INNER = (f"{n}{n}{n}{n}{n}{n}{n}{n}-{n}{n}{n}{n}-4{n}{n}{n}-8{n}{n}{n}-{n}{n}{n}{n}{n}{n}{n}{n}{n}{n}{n}{n}" for n in "abcdef")
ids = iter(range(1, 10_000))


class School(Folders):
    """The made-up Panopto of a school whose folders are named as a course site names its courses."""

    def __init__(self, **folders):
        super().__init__()
        self.lectures, self.folders, self.names = {}, {}, {}

    def __call__(self, method, url, headers=None, params=None, data=None, cookies=None):
        if url.endswith("/users/me/sessions/viewed") and self.instead is None:  # this student has watched everything there is
            self.asked.append({"method": method, "url": url, "headers": dict(headers or {}), "params": dict(params or {}), "data": {}, "cookies": {}})
            return Reply({"Results": list(self.lectures.values()) if not (params or {}).get("pageNumber") else []})
        return super().__call__(method, url, headers, params, data, cookies)

    def folder(self, ident, name, above="", inside=""):
        self.names[ident], self.folders[ident] = name, []
        if above:
            self.above[ident] = above
        if inside:
            self.inside.setdefault(inside, []).append(ident)
        return self

    def record(self, folder, name, days_ago=2, minutes=50, captions=True):
        """One lecture put up in a folder, so many days before the tests' own now."""
        ident = f"{next(ids):08d}-0000-4000-8000-000000000000"
        made = lecture(ident, name, minutes, 0, **({} if captions else {"captions": None}))
        made["StartTime"] = moment(NOW - timedelta(days=days_ago))
        self.lectures[ident] = dict(made, FolderDetails={"Id": folder, "Name": self.names[folder]})
        self.folders[folder].insert(0, ident)
        return ident


@pytest.fixture
def quiet(monkeypatch):
    """What Noir starts behind the window is left for the test to do, so nothing is asked twice or half-way."""
    real, begun = threading.Thread.start, []
    monkeypatch.setattr(threading.Thread, "start", lambda self: begun.append(self._args) if self.name == "noir-gather" else real(self))
    return begun


class Student:
    """One made-up student: a course site read whole, and a Panopto they sign in to."""

    def __init__(self, tmp_path, door, port, change=None):  # noqa: F811
        self.now, self.door, self.path, self.port = NOW, door, tmp_path / "connections.json", port
        self.here = read_whole(tmp_path, change=change)
        self.here._get, self.here._now = door, lambda: self.now

    def sign_in(self, look=True):
        done = self.here.connect("panopto", "client", dict(TYPED))
        assert done["ok"] is True, done
        status, _ = browser(f"http://127.0.0.1:{self.port}/redirect?code=made-up-code-5521&state={parse_qs(urlsplit(done['open']).query)['state'][0]}")
        assert status == 200 and until(lambda: not listening(self.port))
        if look:
            self.look()
        return self

    def look(self):
        self.here.gather("panopto")
        return self

    def state(self):
        return next(one for one in self.here.listing()["connections"] if one["key"] == "panopto")["state"]

    def follows(self):
        return {one["course"]: one for one in self.state().get("follows", [])}

    def looked(self):
        return {one["course"]: one["choices"] for one in self.state()["looked"]}

    def rows(self, course="BIO 201"):
        places = self.here.lectures(course)["places"]
        return places[0]["items"] if places else []

    def files(self, course="BIO 201"):
        folder = self.path.parent / "fetched" / "panopto" / course
        return sorted(one.name for one in folder.iterdir()) if folder.is_dir() else []

    def reach(self):
        """What a place's own code is handed for one question, as the app hands it."""
        held = []
        self.here._handed("panopto", lambda place, way, reach: held.append(reach) or {"ok": True})
        return held[0]

    def searched(self):
        return [one["params"]["searchQuery"] for one in self.door.calls("/folders/search")]


@pytest.fixture
def student(tmp_path, port, quiet):  # noqa: F811
    made = Student(tmp_path, School().folder(BIO, f"BIO 201 {TERM}").folder(BIO_OLD, f"BIO 201 {BEFORE}"), port)
    yield made
    made.here.stop()


# ---------------------------------------------------------------- which folder is a course's


def course(name="BIO 201 A", full="BIO 201 A Au 26: Introductory Biology", term="Autumn 2026"):
    return {"name": name, "full": full, "term": term, "start": ""}


@pytest.mark.parametrize("folder, fits", [
    ("BIO 201 A Au 26: Introductory Biology", (True, 4)), ("BIO-201-A-Au26", (True, 4)), ("bio201a autumn 2026", (True, 4)), ("2026-autumn-BIO-201-A", (True, 4)),
    ("BIO 201 A Lab videos Au 26", (True, 3)), ("BIO 201 Fall 2026", (True, 2)), ("Introductory Biology (Autumn 2026)", (True, 0)),
    ("BIO 201 A", (False, 4)), ("BIO 201 lectures", (False, 2)), ("Introductory Biology", (False, 0)),
    # Another term's, another section's, another course's.
    ("BIO 201 A Wi 26", None), ("BIO 201 A Spring 2026", None), ("BIO 201 B Au 26", None), ("BIO 201 AB Au 26", None), ("BIO 2011 A Au 26", None), ("BIO 20 Au 26", None), ("XBIO 201 A Au 26", None),
    ("Biology", None), ("Advanced Introductory Biology", None), ("", None),
])
def test_a_folder_is_a_courses_by_its_code_as_whole_words_and_never_another_terms_or_sections(folder, fits):
    assert finding.fit(course(), {"name": folder}) == fits


def test_a_course_that_names_no_section_takes_no_sections_folder_by_itself_and_the_folder_above_can_say_the_term():
    mine = course("BIO 201", "Introductory Biology", "Winter 2027")
    assert finding.fit(mine, {"name": "BIO 201 Winter 2027"}) == (True, 4) and finding.fit(mine, {"name": "BIO 201 B Winter 2027"}) == (True, 1)
    assert finding.fit(mine, {"name": "BIO 201L Winter 2027"}) is None and finding.fit(mine, {"name": "BIO 205 Genetics"}) is None
    assert finding.fit(mine, {"name": "BIO 201", "parent": "Winter 2027"}) == (True, 4) and finding.fit(mine, {"name": "BIO 201", "parent": "Autumn 2026"}) is None
    # Another section's folder is the user's to choose, even where it is the only one and has this term's lectures.
    group = {"id": "1", "name": "BIO 201 B Winter 2027"}
    assert finding.pick(mine, [group], lambda one: True) == {"choices": [group]} and finding.pick(mine, [group], lambda one: False) == {}
    # What a place is asked for, in turn: the code, the code with no section, the title. Never a title too short to name anything.
    assert finding.words_for(course()) == ["BIO 201 A", "BIO 201", "introductory biology"] and finding.words_for(course("ART 5", "Art", "")) == ["ART 5"]
    assert finding.without_section("E L 110") == "" and finding.without_section("E L 110 A") == "E L 110" and finding.without_section("CSC 163 001") == "CSC 163" and finding.without_section("Intro to C") == ""


def test_a_course_whose_short_name_carries_its_term_is_asked_for_without_it_and_a_number_is_no_section_of_a_lettered_course():
    mine = course("BIO 201 A Wi 27", "BIO 201 A Wi 27: Introductory Biology", "Winter 2027")
    assert finding.words_for(mine) == ["BIO 201 A", "BIO 201", "introductory biology"] and finding.without_section("BIO 201 A Wi 27") == "BIO 201"
    assert finding.fit(mine, {"name": "BIO 201 A Winter 2027"}) == (True, 4)
    assert finding.fit(mine, {"name": "BIO 201 Lecture 01 Winter 2027"}) == (True, 2) and finding.fit(mine, {"name": "BIO 201 Section B Winter 2027"}) is None
    assert finding.fit(course("BIO 201 001", "", "Winter 2027"), {"name": "BIO 201 Section 002 Winter 2027"}) is None


def test_a_room_with_a_number_is_no_other_course_and_another_course_is():
    assert finding.fit(course("BIO 201 A", "", "Winter 2027"), {"name": "BIO 201 Kane 120 Winter 2027"}) == (True, 2)
    assert finding.fit(course("BIO 201 A", "", "Winter 2027"), {"name": "BIO 201 A Kane 120 Winter 2027"})[1] > 1
    assert finding.fit(course("BIO 201 A", "", "Winter 2027"), {"name": "CHEM 142 BIO 201 Winter 2027"}) == (True, 1)


def test_a_small_word_after_a_courses_code_is_no_section_of_it():
    mine = course("BIO 201", "Introductory Biology", "Winter 2027")
    for name in ("BIO 201 by week Winter 2027", "BIO 201 in class Winter 2027", "BIO 201 hw videos Winter 2027"):
        assert finding.fit(mine, {"name": name})[1] > 1, name
    assert finding.fit(mine, {"name": "BIO 201 B Winter 2027"}) == (True, 1)


def test_a_term_whose_beginning_is_only_guessed_says_so_and_a_folder_that_names_no_term_is_then_theirs_to_choose():
    mine = Connections(practice=True, now=lambda: datetime(2027, 3, 28, tzinfo=timezone.utc))
    for start, guessed in (("2026-03-30T00:00:00Z", True), ("2027-03-29T00:00:00Z", False)):  # a year's date where the quarter's own should stand, and its own
        mine._state["canvas"] = {"way": "own", "named": [{"course": "MATH 240", "term": "Spring 2027", "full": ""}], "terms": [{"name": "Winter 2027", "key": "2027-winter", "start": "2027-01-04T00:00:00Z", "end": "2027-03-26T00:00:00Z"}, {"name": "Spring 2027", "key": "2027-spring", "start": start, "end": ""}]}
        (studied,) = [one for one in mine._studied() if one["name"] == "MATH 240"]
        assert bool(studied.get("guessed")) is guessed, start
        group = {"id": "1", "name": "MATH 240"}
        assert finding.pick(studied, [group], lambda one: True) == ({"choices": [group]} if guessed else {"found": group})


def test_a_short_title_names_no_folder_and_only_a_few_folders_are_ever_looked_into():
    art = course("ART 5", "ART 5: Clay", "Winter 2027")
    assert finding.fit(art, {"name": "Clay Winter 2027"}) is None and finding.fit(art, {"name": "ART 5 Winter 2027"}) == (True, 4)
    looked = []
    many = [{"id": str(n), "name": f"BIO 201 A Au 26 part {n}"} for n in range(finding.MAX_LOOKED + 5)]
    assert finding.pick(course(), many, lambda one: looked.append(one["id"]) or False) == {} and len(looked) == finding.MAX_LOOKED


def test_the_folder_that_says_the_term_is_taken_and_one_that_says_none_only_with_this_terms_lectures_in_it():
    mine, now = course(), [{"id": "1", "name": "BIO 201 A"}, {"id": "2", "name": "BIO 201 A Au 26"}]
    never = lambda one: pytest.fail("looked into a folder it had no need to")  # noqa: E731
    assert finding.pick(mine, now, never) == {"found": now[1]}
    assert finding.pick(mine, now[:1], lambda one: True) == {"found": now[0]} and finding.pick(mine, now[:1], lambda one: False) == {}
    # Two that say the term as closely: the one in use, else both are the user's to choose between.
    two = [{"id": "1", "name": "BIO 201 A Au 26 Lab"}, {"id": "2", "name": "BIO 201 A Au 26 Class"}]
    assert finding.pick(mine, two, lambda one: one["id"] == "2") == {"found": two[1]} and finding.pick(mine, two, lambda one: True) == {"choices": two} and finding.pick(mine, two, lambda one: False) == {}
    # The closest name first: a folder named for the course and nothing else before one of its lab videos.
    assert finding.pick(mine, [two[0], now[1]], never) == {"found": now[1]}
    # A title alone is no name to take a folder by unless this term's lectures are in it.
    title = [{"id": "3", "name": "Introductory Biology (Autumn 2026)"}]
    assert finding.pick(mine, title, lambda one: False) == {} and finding.pick(mine, title, lambda one: True) == {"found": title[0]}


def test_a_terms_lectures_begin_a_little_before_the_term_and_some_months_back_where_no_term_is_known():
    now = datetime(2026, 12, 24, tzinfo=timezone.utc)
    assert finding.since(course(term="Winter 2027"), now) == "2026-12-18T00:00:00Z"  # by its season: January, less two weeks
    assert finding.since({**course(term="Winter 2027"), "start": "2027-01-04T08:00:00Z"}, now) == "2026-12-21T08:00:00Z"
    assert finding.since({**course(term="Winter 2027"), "start": "2026-01-04T08:00:00Z"}, now) == "2026-12-18T00:00:00Z"  # a day a year early is when it can be opened, not taught
    assert finding.since(course(term=""), now) == "2026-07-27T00:00:00Z" and finding.since(course(term="Default Term"), now) == "2026-07-27T00:00:00Z"


# ---------------------------------------------------------------- one yes, and every course of the term


def test_the_form_says_what_is_found_and_signing_in_finds_each_courses_folder_and_reads_its_captions(student):
    place = CATALOG["panopto"]
    assert "finds each course's folder" in place.gives.finds and "Never the video" in place.gives.finds and place.ways[0].title
    door = student.door
    newest, older = door.record(BIO, "Lecture 20: Membrane transport II", 1, captions=False), door.record(BIO, "Lecture 19: Membrane transport I", 3)
    door.record(BIO_OLD, "Lecture 1, last spring", 260)
    student.sign_in()
    assert student.state()["finds"] is True and student.state()["finding"] is False
    told = student.follows()
    assert set(told) == {"BIO 201"} and told["BIO 201"]["groups"] == [f"BIO 201 {TERM}"] and told["BIO 201"]["auto"] is True and (told["BIO 201"]["count"], told["BIO 201"]["none"]) == (1, 1)
    assert [(one["id"], one["name"], one["minutes"], one["state"]) for one in student.rows()] == [(newest, "Lecture 20: Membrane transport II", 50, "none"), (older, "Lecture 19: Membrane transport I", 50, "read")]
    assert "no captions" in student.rows()[0]["why"] and student.rows()[1]["at"] == door.lectures[older]["StartTime"].replace(".000Z", "Z")
    (name,) = student.files()
    assert name.endswith("Lecture 19 Membrane transport I.srt")
    # The courses with none yet are said, and so is that nothing fits them; the finished course's is never looked for.
    assert set(student.looked()) == {"MATH 240", "ENGL 110", "CHEM 238"} and not any(student.looked().values())
    assert "CHEM 142" not in " ".join(student.searched())
    assert "introductory biology" not in student.searched()  # its code was enough: no more is asked for one that is found
    # Only the courses' names went as words, and nothing but the sign-in was ever a POST.
    assert set(student.searched()) <= {"BIO 201", "MATH 240", "ENGL 110", "CHEM 238", "introductory biology", "calculus ii", "college writing", "organic chemistry"}
    assert all(one["method"] == "GET" for one in door.asked if "/oauth2/" not in one["url"])


def test_a_folder_is_listed_by_a_sort_panopto_has_and_the_folders_inside_it_too(student):
    door = student.door.folder(INNER, "Quiz section videos", inside=BIO).folder(CHEM, "BIO 201 [Assignments]", inside=BIO)
    door.record(BIO, "Lecture 4", 3), door.record(INNER, "Section 2", 2), door.record(CHEM, "A student's own recording", 1)
    student.sign_in()
    # The newest first whichever folder holds it; never where students hand in recordings of their own.
    assert [one["name"] for one in student.rows()] == ["Section 2", "Lecture 4"] and len(student.files()) == 2
    assert not door.calls(f"/folders/{CHEM}/")
    assert {one["params"]["sortField"] for one in door.calls("/sessions") if "/folders/" in one["url"]} == {"CreatedDate"}


def test_a_lecture_in_two_folders_is_one_and_a_folder_with_no_name_is_not_asked_for(student):
    door = student.door.folder(INNER, "Section A", inside=BIO)
    old = door.record(BIO, "Lecture 1", 9)
    new = door.record(INNER, "Lecture 2", 2)
    door.folders[INNER].append(old)  # the same lecture, in the folder inside too
    student.sign_in()
    assert [one["id"] for one in student.rows()] == [new, old] and len(door.calls("GenerateSRT")) == 2  # each fetched once
    reach = student.reach()
    assert [one["id"] for one in panopto.within("client", BIO, reach)["items"]] == [new, old]  # the newest first, whichever folder it is in
    asked = len(door.asked)
    assert panopto.search("client", "  ", reach) == [] and len(door.asked) == asked


def test_the_folder_above_says_the_term_where_the_course_folders_own_name_does_not(student):
    door = student.door
    del door.names[BIO], door.names[BIO_OLD]
    door.folder(MATH, "BIO 201", above=BEFORE).folder(MATH_TOO, "BIO 201", above=TERM)
    student.sign_in()
    assert [one["id"] for one in student.here._state["panopto"]["follows"]["bio201"]["groups"]] == [MATH_TOO]


def test_a_lecture_with_no_day_is_listed_all_the_same(student):
    ident = student.door.record(BIO, "Lecture 3", 2)
    student.door.lectures[ident]["StartTime"] = None
    student.sign_in()
    assert [(one["name"], one["at"], one["state"]) for one in student.rows()] == [("Lecture 3", "", "read")]


def test_a_folder_used_again_every_year_gives_this_terms_lectures_only(tmp_path, port, quiet):  # noqa: F811
    door = School().folder(BIO, "BIO 201")
    for days, name in ((2, "Lecture 20"), (30, "Lecture 8"), (400, "Lecture 20, a year ago"), (380, "Lecture 24, a year ago")):
        door.record(BIO, name, days)
    student = Student(tmp_path, door, port).sign_in()
    assert [one["name"] for one in student.rows()] == ["Lecture 20", "Lecture 8"] and len(student.files()) == 2
    fetched = [one["url"].rsplit("/", 1)[-1] for one in door.calls("/api/v1/sessions/")]
    assert len(fetched) == 2  # nothing of the years before was even asked for
    # Chosen by hand, a folder is read whole: the user said which.
    assert student.here.follow("panopto", "BIO 201", [{"id": BIO, "name": "BIO 201"}], now=False)["ok"]
    student.look()
    assert len(student.rows()) == 4 and student.follows()["BIO 201"]["auto"] is False


def test_last_years_folder_alone_is_not_taken_and_this_terms_is_once_it_is_made(tmp_path, port, quiet):  # noqa: F811
    door = School().folder(BIO, "BIO 201")
    door.record(BIO, "Lecture 1, a year ago", 400)
    student = Student(tmp_path, door, port).sign_in()
    assert student.follows() == {} and "BIO 201" in student.looked()
    door.folder(BIO_OLD, f"BIO 201 {TERM}")
    student.look()
    # It says the course and the term, so it is the course's with nothing in it yet; the lecture that then comes is news.
    assert student.follows()["BIO 201"]["groups"] == [f"BIO 201 {TERM}"] and student.rows() == [] and "BIO 201" not in student.looked()
    student.now += timedelta(hours=3)
    door.record(BIO_OLD, "Lecture 1: Water", 0)
    student.look()
    assert [one["name"] for one in student.follows()["BIO 201"]["fresh"]] == ["Lecture 1: Water"]


def test_where_two_folders_fit_as_well_the_user_is_asked_and_their_choice_stands(student):
    door = student.door.folder(MATH, f"MATH 240 {TERM}: Section videos").folder(MATH_TOO, f"MATH 240 {TERM}: Class recordings")
    door.record(MATH, "Section 6", 3), door.record(MATH_TOO, "Class 14", 2)
    student.sign_in()
    assert student.looked()["MATH 240"] == [f"MATH 240 {TERM}: Section videos", f"MATH 240 {TERM}: Class recordings"] and "MATH 240" not in student.follows()
    # What is offered to choose from: the ones named for the course first, then the folders of what was watched.
    offered = student.here.groups("panopto", "MATH 240")["groups"]
    assert [one["name"] for one in offered[:2]] == student.looked()["MATH 240"]
    assert student.here.follow("panopto", "MATH 240", [offered[1]], now=False)["ok"] is True
    assert "MATH 240" not in student.looked() and "CHEM 238" in student.looked()  # answered: it is not asked about any more, at once
    student.look()
    assert student.follows()["MATH 240"]["groups"] == [f"MATH 240 {TERM}: Class recordings"] and student.follows()["MATH 240"]["auto"] is False and "MATH 240" not in student.looked()
    assert [one["name"] for one in student.rows("MATH 240")] == ["Class 14"]


def test_where_the_search_shows_nothing_the_folders_of_what_was_watched_are_looked_among(student):
    door = student.door
    door.record(BIO, "Lecture 19", 3)
    door.searchable = False  # this account isn't shown the search
    student.sign_in()
    assert student.follows()["BIO 201"]["groups"] == [f"BIO 201 {TERM}"] and [one["name"] for one in student.rows()] == ["Lecture 19"]
    assert len(door.calls("/viewed")) == 2  # what was watched is asked for once for all the courses: a page, and one that brings nothing new


# ---------------------------------------------------------------- as the term goes on


def test_a_lecture_put_up_since_the_last_look_is_news_once_and_everything_at_the_first_look_is_none(student):
    door = student.door
    door.record(BIO, "Lecture 18", 5), door.record(BIO, "Lecture 19", 3)
    student.sign_in()
    assert student.follows()["BIO 201"]["fresh"] == []
    student.now += timedelta(hours=3)
    new = door.record(BIO, "Lecture 20", 0, captions=False)
    student.look()
    (fresh,) = student.follows()["BIO 201"]["fresh"]
    assert fresh == {"id": new, "name": "Lecture 20", "at": door.lectures[new]["StartTime"], "seen": moment(student.now), "words": False}
    # Its captions come the next day: the same lecture, seen when it was first seen, now with words.
    first = student.now
    student.now += timedelta(hours=25)
    door.lectures[new] = dict(lecture(new, "Lecture 20", 50, 0), StartTime=door.lectures[new]["StartTime"], FolderDetails={"Id": BIO, "Name": "BIO 201"})
    student.look()
    (fresh,) = student.follows()["BIO 201"]["fresh"]
    assert fresh["seen"] == moment(first) and fresh["words"] is True and student.follows()["BIO 201"]["count"] == 3
    student.now += timedelta(days=4)
    assert student.follows()["BIO 201"]["fresh"] == []  # no longer fresh, and still listed
    assert len(student.rows()) == 3


def test_where_only_what_was_watched_is_listed_one_watched_since_is_no_news(student):
    door = student.door
    door.record(BIO, "Lecture 18", 5)
    door.shut.add(BIO)  # this account isn't shown the folder: only what it has watched there
    student.sign_in()
    assert student.follows()["BIO 201"]["partly"] is True and [one["name"] for one in student.rows()] == ["Lecture 18"]
    door.record(BIO, "Lecture 17", 7)
    student.now += timedelta(hours=3)
    student.look()
    assert len(student.rows()) == 2 and student.follows()["BIO 201"]["fresh"] == []


def test_a_lecture_taken_down_stays_only_where_noir_has_its_words(student):
    door = student.door
    kept, gone = door.record(BIO, "Lecture 18", 5), door.record(BIO, "Lecture 19", 3, captions=False)
    student.sign_in()
    door.folders[BIO] = []
    student.look()
    (row,) = student.rows()
    assert (row["id"], row["minutes"]) == (kept, 50) and row["at"] == door.lectures[kept]["StartTime"].replace(".000Z", "Z") and gone not in student.path.read_text(encoding="utf-8").split('"rows"')[-1]


def test_a_course_the_user_stops_is_not_found_again_until_they_choose_its_folder_or_ask_for_all_again(student):
    student.door.record(BIO, "Lecture 19", 3)
    student.sign_in()
    assert student.here.unfollow("panopto", "bio 201")["ok"] is True
    before = len(student.searched())
    student.look()
    assert student.follows() == {} and "BIO 201" not in student.looked() and "BIO 201" not in student.searched()[before:]
    assert len(student.files()) == 1  # what was fetched stays
    assert student.here.follow("panopto", "BIO 201", [{"id": BIO, "name": f"BIO 201 {TERM}"}], now=False)["ok"]
    student.look()
    assert student.follows()["BIO 201"]["count"] == 1
    # Stopped, and then every course asked for again: that one too.
    student.here.unfollow("panopto", "BIO 201")
    assert student.here.find("panopto", True)["ok"] is True
    student.look()
    assert student.follows()["BIO 201"]["auto"] is True


def test_the_end_of_finding_forgets_what_noir_found_and_keeps_what_the_user_chose(student):
    door = student.door.folder(MATH, "Calculus with the evening class")
    door.record(BIO, "Lecture 19", 3), door.record(MATH, "Class 14", 2)
    student.sign_in()
    student.here.follow("panopto", "MATH 240", [{"id": MATH, "name": "Calculus with the evening class"}], now=False)
    student.look()
    assert set(student.follows()) == {"BIO 201", "MATH 240"}
    done = student.here.find("panopto", False)
    assert done["ok"] is True and set(student.follows()) == {"MATH 240"} and student.state()["finds"] is False and student.state()["looked"] == []
    before = len(door.calls("/folders/search"))
    student.look()
    assert len(door.calls("/folders/search")) == before and len(student.files()) == 1


def test_a_place_connected_before_there_was_a_yes_to_give_finds_nothing_until_it_is_given(student, quiet):
    student.door.record(BIO, "Lecture 19", 3)
    student.sign_in(look=False)
    kept = json.loads(student.path.read_text(encoding="utf-8"))
    del kept["connections"]["panopto"]["finds"]  # as a build before this one left it
    student.path.write_text(json.dumps(kept), encoding="utf-8")
    here = Connections(path=student.path, keys=student.here._keys, get=student.door, now=lambda: student.now, helper=student.here._helper)
    student.here = here
    student.look()
    assert student.state()["finds"] is False and student.follows() == {} and student.searched() == []
    # Signed in again it is still not given: only its own button, or the form that says it, is the yes.
    assert here.sign_in("panopto")["ok"] is True and here._signing["panopto"]["finds"] is None
    here.stop_connecting("panopto")
    del quiet[:]
    assert here.find("panopto", True)["ok"] is True and quiet == [("panopto",)]
    student.look()
    assert set(student.follows()) == {"BIO 201"}
    assert here.find("canvas", True)["ok"] is False and here.find("nowhere", True)["ok"] is False
    here.disconnect("panopto")
    assert here.find("panopto", True)["why"] == NOT_CONNECTED.format(name="Panopto")


def test_signed_in_again_what_was_found_and_stopped_stands_and_finding_goes_on(student):
    student.door.record(BIO, "Lecture 19", 3)
    student.sign_in()
    student.here.unfollow("panopto", "ENGL 110")
    student.here._state["panopto"]["skip"] = ["engl110"]
    student.door.good.clear()  # Panopto stops taking the pass, and the one that renews it
    student.door.renewing = None
    student.now += timedelta(hours=3)
    student.look()
    assert student.state()["out"] is True
    student.door.codes.add("made-up-code-5521")
    done = student.here.sign_in("panopto")
    browser(f"http://127.0.0.1:{student.port}/redirect?code=made-up-code-5521&state={parse_qs(urlsplit(done['open']).query)['state'][0]}")
    student.door.record(BIO, "Lecture 20", 0)
    student.look()
    assert student.state()["finds"] is True and student.state()["error"] == "" and student.follows()["BIO 201"]["count"] == 2
    assert student.here._state["panopto"]["skip"] == ["engl110"]


def test_a_course_of_a_term_that_is_over_is_looked_in_no_more_and_the_next_terms_is_found_when_it_comes(student):
    door = student.door
    door.record(BIO, "Lecture 28: Review", 3)
    student.sign_in()
    assert set(student.follows()) == {"BIO 201"} and "CHEM 238" in student.looked()
    # The next term begins: its course's folder is made, and the one before is over.
    student.now = NOW + timedelta(days=45)
    door.folder(CHEM, f"CHEM 238 {NEXT}")
    made, _ = canvas_whole.practice(NOW)
    host = Host(student.path.parent / "school", lambda message: None, clock=lambda: moment(student.now))
    for one in made["courses"]:
        if one["id"] in ("1", "5"):
            one = {**one, **({"skipped": "past", "groups": [], "term_end": moment(NOW + timedelta(days=20))} if one["id"] == "1" else {"term_start": moment(NOW + timedelta(days=30))})}
            host.hear({"type": "course", "site": made["site"], "course": one})
    host.hear({"type": "read", "site": made["site"], "kind": "canvas", "listed": ["1", "5"]})
    student.here.check("canvas")
    door.record(BIO, "A talk recorded after the term", -44)
    asked = len(door.calls(f"/folders/{BIO}/"))
    student.look()
    assert student.follows()["CHEM 238"]["groups"] == [f"CHEM 238 {NEXT}"]
    assert len(door.calls(f"/folders/{BIO}/")) == asked and [one["name"] for one in student.rows()] == ["Lecture 28: Review"]  # listed as it was, and nothing more asked for


def test_a_course_that_is_over_is_never_looked_for(student):
    named = student.here._state["canvas"]["named"]
    assert [one["course"] for one in named] == ["BIO 201", "MATH 240", "ENGL 110", "CHEM 238"]  # not the one handed over by its name alone, its term long over
    named.append({"course": "PHIL 101", "full": "Logic", "term": BEFORE})  # nor one whose work was read whole to the end of a term that is over
    student.sign_in()
    assert "PHIL 101" not in student.searched() and "CHEM 142" not in student.searched() and "MATH 240" in student.searched()


def test_a_folder_found_with_nothing_in_it_gives_way_to_a_closer_one_made_later(student):
    door = student.door
    del door.names[BIO]
    door.folder(INNER, f"BIO 201 {TERM} archive")
    student.sign_in()
    assert student.follows()["BIO 201"]["groups"] == [f"BIO 201 {TERM} archive"]
    door.folder(BIO, f"BIO 201 {TERM}").record(BIO, "Lecture 1", 1)
    student.look()
    assert student.follows()["BIO 201"]["groups"] == [f"BIO 201 {TERM}"] and [one["name"] for one in student.rows()] == ["Lecture 1"]


def test_ended_while_the_folders_are_looked_for_nothing_is_kept_up_with(student):
    door, here = student.door, student.here
    door.record(BIO, "Lecture 1", 1)
    student.sign_in(look=False)
    plain = type(door).__call__

    class Ending(type(door)):
        def __call__(self, method, url, *more, **rest):
            if "/folders/search" in url:
                here.find("panopto", False)
            return plain(self, method, url, *more, **rest)

    door.__class__ = Ending
    student.look()
    assert student.follows() == {} and student.state()["finds"] is False and student.state()["looked"] == []


def test_a_course_first_seen_at_a_reading_is_looked_for_at_once_and_one_looked_for_waits_for_the_next_look(student, quiet):
    student.sign_in()
    del quiet[:]
    student.here.check("canvas")
    assert quiet == []  # every course was looked for already
    student.here._state["canvas"]["named"].append({"course": "PHIL 101", "full": "Logic", "term": TERM})
    student.here._look_for_new()
    assert quiet == [("panopto",)]


def test_panopto_in_trouble_is_said_and_leaves_what_was_found_as_it_was(student):
    student.door.record(BIO, "Lecture 19", 3)
    student.sign_in()
    student.door.instead = lambda asked: type("Busy", (), {"status_code": 503, "headers": {}, "text": "", "cookies": {}, "json": lambda self: {}})()
    asked = len(student.searched())
    student.look()
    assert len(student.searched()) == asked + 1  # one course's folder was asked for, and no other's: the place is in trouble
    state = student.state()
    assert state["find_error"] == panopto.TROUBLED.format(host="school.panopto.test") and state["error"] == "" and set(student.follows()) == {"BIO 201"} and state["follows"][0]["error"]
    student.door.instead = None
    student.look()
    assert student.state()["find_error"] == "" and student.follows()["BIO 201"]["error"] == ""


# ---------------------------------------------------------------- where Panopto is, and what a page is told


def test_the_schools_panopto_is_told_by_the_links_in_its_courses_and_never_panoptos_own_pages(tmp_path):
    def linked(made):
        made["courses"][0]["modules"] = []
        made["courses"][0]["syllabus"] = '<p>Recordings: <a href="https://School.Hosted.Panopto.com/Panopto/Pages/Sessions/List.aspx">here</a>, help at https://support.panopto.com/s/</p>'
        made["courses"][1]["pages"] = [{"title": "Home", "url": "home", "front": True, "body": '<iframe src="https://school.hosted.panopto.com/Panopto/Pages/Embed.aspx?id=1"></iframe><a href="https://howtovideos.hosted.panopto.com/x">x</a>'}]
        made["courses"][2]["syllabus"] = '<a href="https://other.hosted.panopto.eu/x">x</a> <a href="https://panopto.com.evil.test/x">x</a> <a href="https://notpanopto.com/x">x</a>'
        made["courses"][3]["syllabus"] = '<a href="https://old.hosted.panopto.com/x">x</a> <a href="https://old.hosted.panopto.com/y">y</a>'

    def helped(made):  # only the lecture site's own help, and names that only look like its own
        for one in made["courses"]:
            one["modules"], one["syllabus"], one["pages"], one["tabs"] = [], '<a href="https://howtovideos.hosted.panopto.com/x">x</a> <a href="https://panopto.com.evil.test/x">x</a> <a href="https://my-panopto.test/x">x</a>', [], []

    (tmp_path / "none").mkdir()
    none = read_whole(tmp_path / "none", change=helped)
    assert "found" not in next(one for one in none.listing()["connections"] if one["key"] == "panopto")["ways"][0]["settings"][0]
    mine = read_whole(tmp_path, change=linked)
    ways = next(one for one in mine.listing()["connections"] if one["key"] == "panopto")["ways"]
    assert [one.get("found") for one in ways[0]["settings"]] == [{"host": "school.hosted.panopto.com", "from": "Canvas"}, None, None]
    # The course of the term before is handed over by its name alone, and its links are no word on where the school's is.
    assert "old.hosted.panopto.com" not in mine._state["canvas"]["hosts"]
    mine.disconnect("canvas")
    assert "found" not in next(one for one in mine.listing()["connections"] if one["key"] == "panopto")["ways"][0]["settings"][0]


def test_one_lecture_is_handed_over_by_its_file_and_said_when_there_is_none(student):
    ident, bare = student.door.record(BIO, "Lecture 19", 3), student.door.record(BIO, "Lecture 20", 1, captions=False)
    student.sign_in()
    got = student.here.lecture("panopto", "BIO  201", ident)
    assert got["ok"] is True and got["kind"] == "file" and Path(got["path"]).read_bytes().decode("utf-8") == SRT.lstrip("\ufeff") and (got["name"], got["minutes"], got["from"], got["what"]) == ("Lecture 19", 50, "Panopto", "Captions")
    assert student.here.lecture("panopto", "BIO 201", bare) == {"ok": False, "why": NOT_FETCHED} == student.here.lecture("panopto", "MATH 240", ident) == student.here.lecture("nowhere", "BIO 201", ident)
    Path(got["path"]).unlink()
    assert student.here.lecture("panopto", "BIO 201", ident) == {"ok": False, "why": FILE_GONE.format(name="Lecture 19")}
    assert student.here.lectures("ENGL 110") == {"ok": True, "places": []}


def test_what_an_earlier_build_kept_is_listed_by_its_files_and_a_file_changed_by_hand_stops_nothing(student):
    ident = student.door.record(BIO, "Lecture 19", 3)
    student.sign_in()
    kept = json.loads(student.path.read_text(encoding="utf-8"))
    mine = kept["connections"]["panopto"]["follows"]["bio201"]
    day = mine["got"][ident]["file"][:10]
    for name in ("rows", "auto", "from", "term"):
        del mine[name]
    student.path.write_text(json.dumps(kept), encoding="utf-8")
    open_again = lambda: Connections(path=student.path, keys=student.here._keys, get=student.door, now=lambda: student.now, helper=student.here._helper)  # noqa: E731
    student.here = open_again()
    assert [(one["name"], one["at"], one["minutes"], one["state"]) for one in student.rows()] == [("Lecture 19", day, 0, "read")]
    student.door.record(BIO, "Lecture 20", 1, captions=False)
    student.look()  # listed whole at the next look, and none of it is news
    assert [one["name"] for one in student.rows()] == ["Lecture 20", "Lecture 19"] and student.rows()[1]["minutes"] == 50 and student.follows()["BIO 201"]["fresh"] == []
    for spoil in ({"rows": 7}, {"rows": {ident: "x", "b": {"name": 3, "at": [], "minutes": "9", "seen": None}}}, {"auto": "yes"}, {"from": 4, "auto": True, "term": []}):
        kept["connections"]["panopto"]["follows"]["bio201"] = {**mine, **spoil}
        kept["connections"]["panopto"].update({"looked": {"x": 1, "math240": {"course": "MATH 240", "choices": ["x", {"id": 3}]}}, "skip": [1, "engl110"], "finds": True})
        kept["connections"]["canvas"].update({"named": ["x", {"course": 4}, {"course": "BIO 201", "full": 1, "term": None}], "hosts": {"a": "b", "school.hosted.panopto.com": 2}})
        student.path.write_text(json.dumps(kept), encoding="utf-8")
        student.here = open_again()
        assert student.state()["finds"] is True and isinstance(student.rows(), list)
        student.look()
        assert student.follows()["BIO 201"]["count"] == 1


def test_the_window_asks_for_a_courses_lectures_and_gives_the_yes_through_the_bridge(student, tmp_path):
    ident = student.door.record(BIO, "Lecture 19", 3)
    student.sign_in()
    bridge = Bridge(SavedWorkspace(tmp_path / "workspace.json"), connections=student.here)
    assert [one["id"] for one in bridge.course_lectures("BIO 201")["places"][0]["items"]] == [ident]
    assert bridge.lecture_material("panopto", "BIO 201", ident)["kind"] == "file"
    assert bridge.find_lectures("panopto", False)["listing"]["connections"][1]["state"]["finds"] is False
    assert bridge.place_groups("panopto", "BIO 201")["groups"][0]["name"] == f"BIO 201 {TERM}"


def test_a_practice_run_finds_the_made_up_courses_folder_asks_about_two_and_keeps_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "practice"))
    here = Connections(practice=True)
    state = lambda: next(one for one in here.listing()["connections"] if one["key"] == "panopto")["state"]  # noqa: E731
    assert here.connect("panopto", "client", {"address": "x.panopto.test", "client": "x", "secret": "y"})["ok"] and "follows" not in state()  # no course is known yet
    assert here.connect("canvas", "own", {"address": "practice.school.test", "agreed": True})["ok"]
    assert [(one["course"], one["count"], one["none"], one["folder"]) for one in state()["follows"]] == [("BIO 201", 7, 1, "")]  # found as soon as the course was read
    assert {one["course"]: len(one["choices"]) for one in state()["looked"]} == {"MATH 240": 2, "ENGL 110": 0, "CHEM 238": 0}
    rows = here.lectures("BIO 201")["places"][0]["items"]
    assert [one["state"] for one in rows] == ["none"] + ["read"] * 7
    got = here.lecture("panopto", "BIO 201", rows[1]["id"])
    assert got["kind"] == "note" and "00:00" not in got["text"] and "made-up lecture" in got["text"]
    assert here.find("panopto", False)["ok"] and "follows" not in state() and here.find("panopto", True)["ok"] and len(state()["follows"]) == 1
    assert not (tmp_path / "practice").exists()


def test_connected_while_a_window_is_open_the_lectures_come_with_nobody_asking(tmp_path, port):  # noqa: F811
    # With the threads the app really starts: the sign-in comes back, and the rest happens behind the window.
    door = School().folder(BIO, f"BIO 201 {TERM}")
    door.record(BIO, "Lecture 19", 3)
    student = Student(tmp_path, door, port)
    told = []
    student.here.hear(told.append)
    try:
        student.sign_in(look=False)
        assert until(lambda: student.follows().get("BIO 201", {}).get("count") == 1, 10)
        assert any(one["state"].get("follows") for listing in told for one in listing["connections"])
    finally:
        student.here.stop()


# ---------------------------------------------------------------- what the review of 26 December 2026 found


def test_a_course_of_the_same_name_next_term_is_looked_for_afresh_and_not_shown_last_terms_lectures(student):
    door = student.door
    door.record(BIO, "Lecture 1", 30)
    student.sign_in()
    assert student.here._state["panopto"]["follows"]["bio201"]["term"] == TERM
    told = student.here._state["panopto"]["follows"]["bio201"]
    told["term"] = BEFORE  # as it stands when a term has turned: found for the course as it was taken before
    student.look()
    now = student.here._state["panopto"]["follows"]["bio201"]
    assert now["term"] == TERM and now["since"] >= told["since"] and [one["name"] for one in student.rows()] == ["Lecture 1"]
    assert student.files()  # what was fetched before stays where it was put


def test_a_first_look_that_failed_is_not_the_look_everything_is_there_at(student):
    door = student.door
    for n in range(3):
        door.record(BIO, f"Lecture {n + 1}", 20 - n)
    student.sign_in(look=False)
    real = panopto.DECLARATION.within
    calls = []

    def within(way, group, reach):
        calls.append(group)
        if len(calls) == 1:
            raise panopto.ConnectionProblem("Panopto is having trouble just now.")
        return real(way, group, reach)

    place = CATALOG["panopto"]
    object.__setattr__(place, "within", within)
    try:
        student.look()
        student.now = NOW + timedelta(hours=3)
        student.look()
    finally:
        object.__setattr__(place, "within", real)
    assert len(student.rows()) == 3 and [one["seen"] for one in student.rows()] == ["", "", ""]  # a term's lectures are no news


def test_a_lecture_with_no_captions_is_asked_for_again_though_the_clock_was_ahead_when_it_was_looked_at(student):
    door = student.door
    new = door.record(BIO, "Lecture 1", 3, captions=False)
    student.sign_in()
    assert student.rows()[0]["state"] == "none"
    student.here._state["panopto"]["follows"]["bio201"]["none"][new]["when"] = moment(NOW + timedelta(days=365))
    student.now = NOW + timedelta(days=3)
    door.lectures[new]["Urls"]["CaptionDownloadUrl"] = lecture(new, "Lecture 1", 50, 0)["Urls"]["CaptionDownloadUrl"]
    student.look()
    assert student.rows()[0]["state"] == "read"


def test_where_only_a_terms_name_says_when_it_began_a_folder_that_names_no_term_is_asked_about():
    group = {"id": "1", "name": "MATH 240"}
    mine = {"name": "MATH 240", "full": "MATH 240: Linear Algebra", "term": "Spring 2027", "start": "2027-01-01T00:00:00Z"}
    assert finding.pick({**mine, "guessed": True}, [group], lambda one: True) == {"choices": [group]}
    assert finding.pick(mine, [group], lambda one: True) == {"found": group}
    assert finding.pick({**mine, "guessed": True}, [{**group, "name": "MATH 240 Spring 2027"}], lambda one: True)["found"]["name"] == "MATH 240 Spring 2027"


def test_closing_noir_does_not_wait_for_a_place_that_is_slow_to_answer_a_sign_in(student):
    import time

    here, over = student.here, threading.Event()
    here._signing["panopto"] = {"wait": type("Slow", (), {"close": lambda self: over.wait(5)})()}
    begun = time.monotonic()
    here.stop()
    assert time.monotonic() - begun < 1
    over.set()
