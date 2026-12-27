"""Gradescope checked for the user (the school pilot, 21 December 2026): they sign in on
Gradescope's own page, in a window Noir opens, and code then reads their courses' lists of
assignments when Noir opens and every few hours. Held here: nothing opens until they have
agreed; no password is ever on this side, and the sign-in the page was given is kept in the
password store and nowhere else; only the list of courses and each course's own page are
asked for, each with a GET, at Gradescope's own address; only an assignment's name, due
date and whether it was handed in are kept; being signed out, or turned away, is said and
not worked around; and what a place lists for the first time is marked as new.

Gradescope is played by a stand-in whose pages are built the way the real ones are read to be
(`Site`), the sign-in window by `Window`, and no test reaches the internet."""

import json
import re
import sys
import threading
import time
import types
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit

import keyring
import pytest
import requests
from keyring.backend import KeyringBackend

import concierge.connections as connections
from concierge.connections import (AGREE_FIRST, CATALOG, CHECK_SECONDS, KEPT_GONE_DAYS, KEY_STORE, NO_STORE, NO_WINDOW, NOBODY_CAME, NOT_KNOWN, NOT_TAKEN, PART_CHARS, PARTS, Connections,
                                   MemoryKeys, PasswordStore, gradescope)
from concierge.connections.shape import HANDED_IN, NOT_HANDED_IN, NOTHING, ConnectionProblem, Reach, SignedOut, TurnedAway, item, moment

NOW = datetime(2026, 12, 21, 18, 0, tzinfo=timezone.utc)
BASE = gradescope.SITE
SESSION = "made-up-session-7f3a"
COOKIES = [{"name": "_gradescope_session", "value": SESSION, "domain": "www.gradescope.com"}, {"name": "signed_token", "value": "made-up-token", "domain": ".gradescope.com"}]


def stamp(days: float, hour: int = 23, minute: int = 59, zone: str = "-0800") -> str:
    """A moment as Gradescope's own markup writes it, so many days from the test's now."""
    return f"{(NOW + timedelta(days=days)).date().isoformat()} {hour:02d}:{minute:02d}:00 {zone}"


def due_of(days: float, hour: int = 23, minute: int = 59, zone: int = -8) -> str:
    """The same moment as an item keeps it."""
    day = (NOW + timedelta(days=days)).date()
    return moment(datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone(timedelta(hours=zone))))


def pasted_as(days: float, hour: int = 23, minute: int = 59) -> str:
    """The moment `stamp(days, hour, minute)` is, as a pasted list writes it: in this computer's own time, which is how a
    paste is read. Written in the page's own zone, these tests held only on a computer in that zone."""
    when = datetime.fromisoformat(due_of(days, hour, minute).replace("Z", "+00:00")).astimezone()
    return f"{when:%b %d} at {when:%I:%M%p}"


def row(name: str, due: str | None = "", status: str = "No Submission", *, link: str = "", button: bool = False, late: str = "", words: str = "") -> str:
    """One assignment's row. Its name is a link once handed in, a button while it can be, and plain words otherwise."""
    head = f'<a href="{link}">{name}</a>' if link else f'<button class="js-submitAssignment" data-assignment-id="77">{name}</button>' if button else name
    chart = ""
    if due:
        chart = (f'<div class="submissionTimeChart"><time class="submissionTimeChart--releaseDate" datetime="{stamp(-9, 9, 0)}">Dec 12</time>'
                 f'<time class="submissionTimeChart--dueDate" datetime="{due}">Due</time>'
                 + (f'<time class="submissionTimeChart--dueDate" datetime="{late}">Late Due Date</time>' if late else "") + "</div>")
    return (f'<tr role="row"><th scope="row" class="table--primaryLink">{head}</th><td class="submissionStatus"><div class="submissionStatus--text">{status}</div></td>'
            f"<td>{chart}{words}</td></tr>")


UPLOAD = ('<div class="dropzonePreview"><table class="dropzonePreview--table"><thead><tr class="dropzonePreview--fileNameHeader"><th>Name</th><th>Size</th></tr></thead>'
          '<tbody><tr><td>essay.pdf</td><td>12 KB</td></tr><tr><th scope="row">notes.txt</th><td>1 KB</td></tr></tbody></table></div>')


def course_page(*rows: str) -> str:
    return ('<html><head><title>Course</title><script>var x = "<tr><th>not a row</th><td>x</td></tr>";</script></head><body><nav><a href="/account">Courses</a><a href="/logout">Log Out</a></nav>'
            '<table id="assignments-student-table"><thead><tr><th>Name</th><th>Status</th><th>Released</th><th>Due (PST)</th></tr></thead><tbody>'
            + "".join(rows) + '</tbody></table>' + UPLOAD + '<tr role="row"><td>a row with no name</td></tr></body></html>')


def box(ident: str, short: str, full: str, count: int | None = 3) -> str:
    said = "" if count is None else f'<div class="courseBox--assignments">{count} assignment{"" if count == 1 else "s"}</div>'
    return f'<a class="courseBox" href="/courses/{ident}"><h3 class="courseBox--shortname">{short}</h3><div class="courseBox--name">{full}</div>{said}</a>'


def account_page(terms: list, staff: list = (), heading: str = "Your Courses") -> str:
    """The page that lists the courses: under each term's heading, a box for each course."""
    def listed(what):
        return "".join(f'<div class="courseList--term">{term}</div><div class="courseList--coursesForTerm">{"".join(box(*one) for one in boxes)}</div>' for term, boxes in what)

    mine = f'<h1 class="pageHeading">{heading}</h1><div class="courseList">{listed(terms)}</div>'
    theirs = f'<h1 class="pageHeading">Instructor Courses</h1><div class="courseList">{listed(staff)}</div><button class="js-createNewCourse">Create a new course</button>' if staff else ""
    return f'<html><body><nav><a href="/courses/9999">a course in the menu</a><a href="/logout">Log Out</a></nav><div id="account-show">{theirs}{mine}</div></body></html>'


LOGIN_PAGE = '<html><body><form action="/login" method="post"><input type="email" name="session[email]"><input type="password" name="session[password]"></form></body></html>'
PERSON_PAGE = "<html><head><title>Just a moment...</title></head><body>Verify you are human to go on.</body></html>"


class Reply:
    def __init__(self, code: int = 200, text: str = "", headers: dict | None = None, cookies: dict | None = None):
        self.status_code, self.text, self.headers, self.cookies = code, text, headers or {}, cookies or {}


BIO = [row("Lab report 3", stamp(-2), "No Submission"), row("Pre-lab questions 4", stamp(1, 17, 0), "No Submission", button=True),
       row("Field notes", stamp(6), "Submitted", link="/courses/101/assignments/5/submissions/900"), row("Quiz 5", stamp(3), "8.0 / 10.0", link="/courses/101/assignments/6/submissions/901"),
       row("Reading for week 9", None, "No Submission")]
MATH = [row("Problem set 9", stamp(0), "No Submission", button=True), row("Problem set 10", stamp(7), "No Submission")]


class Site:
    """A made-up Gradescope. It answers only to the sign-in it gave, sends anyone else to its sign-in page, and writes down
    everything it is asked: the address, and what came with it."""

    def __init__(self, base: str = BASE):
        self.base, self.session, self.asked, self.answers, self.fresh, self.also = base, SESSION, [], {}, {}, set()
        self.terms = [("Fall 2026", [("101", "BIO 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra")])]
        self.staff = []
        self.pages = {"/courses/101": course_page(*BIO), "/courses/102": course_page(*MATH)}

    def get(self, url, headers=None, params=None):
        self.asked.append((url, dict(headers or {})))
        path = urlsplit(url).path
        if path in self.answers:
            answer = self.answers[path]
            return answer(headers or {}) if callable(answer) else answer
        if not {f"_gradescope_session={one}" for one in {self.session, *self.also}} & set((headers or {}).get("Cookie", "").split("; ")):
            return Reply(302, "", {"Location": "/login"})
        if path == "/account":
            return Reply(200, account_page(self.terms, self.staff), cookies=dict(self.fresh))
        return Reply(200, self.pages[path]) if path in self.pages else Reply(404, "Page not Found")

    def paths(self) -> list[str]:
        return [urlsplit(url).path for url, _ in self.asked]


def reading(site: Site, session: str = SESSION, kept: dict | None = None) -> dict:
    """One check, as Noir's connections make it."""
    reach = Reach(values={}, now=NOW, door=site.get, keep=lambda slot, value: (kept if kept is not None else {}).__setitem__(slot, value))
    return gradescope.read("check", {"address": site.base, "session": json.dumps({"_gradescope_session": session})}, NOW, site.get, reach)


# ---------------------------------------------------------------- the declaration


def test_the_way_says_what_the_code_does_before_anything_opens():
    place = CATALOG["gradescope"]
    way = place.way("check")
    assert way.window and way.signs_in and way.holds == ("session",) and way.states and way.due and way.news and not way.gives and place.beside
    said = " ".join(text for _, text in way.consent.told)
    assert "name, due date, whether it's handed in, and its score once a grade is posted" in said and "never the password" in said and "password store" in said
    assert "brings in the PDF an instructor attached to work you haven't handed in" in said and "never opens an assignment or a submission, or changes anything" in said
    assert "What it reads stays on this computer" in said and "prove you're human" in said and "doesn't try to get past it" in said
    assert f"every {CHECK_SECONDS // 3600} hours" in said and "Never while it is closed" in said
    assert way.consent.warning == "Gradescope's terms don't allow reading its pages with a program. Other student tools do it, but it's your account, so the choice is yours."
    assert way.consent.agree == "I understand, and I want Noir to check for me" and way.consent.go == "Open Gradescope's sign-in"
    assert "terms" in way.note and "Pasting a list needs no sign-in" in way.note
    assert [setting.slot for setting in way.settings] == ["address"] and way.settings[0].usual == BASE  # nothing is typed for nearly everyone


def test_the_check_says_what_it_is_and_only_ever_asks():
    text = Path(gradescope.__file__).read_text(encoding="utf-8")
    assert "NoirAgents" in gradescope.USER_AGENT and not re.search(r"mozilla|chrome|safari|gecko|webkit", gradescope.USER_AGENT, re.I)  # never a browser's name
    assert set(re.findall(r"requests\.(\w+)\(", text)) == {"get"}  # every request a GET: nothing is posted, put or deleted
    assert text.count("requests.get(") == text.count("allow_redirects=False")  # and none is ever sent on by itself
    assert "allow_redirects=False" in text and not re.search(r"\bpassword\b.*=|session\[password\]", text.split('"""', 2)[2])  # no password is ever handled here


@pytest.mark.parametrize("typed, address", [
    ("", BASE), ("www.gradescope.com", BASE), ("https://www.gradescope.com/courses/123?x=1", BASE), ("https://www.gradescope.ca/", "https://www.gradescope.ca"),
    ("gradescope.com.au", "https://gradescope.com.au"), ("http://127.0.0.1:8123/login", "http://127.0.0.1:8123"),
])
def test_only_gradescopes_own_addresses_are_signed_in_to(typed, address):
    assert gradescope.address_of(typed) == address


@pytest.mark.parametrize("typed, why", [
    ("https://example.com", gradescope.NOT_AN_ADDRESS), ("https://www.gradescope.com.example.com", gradescope.NOT_AN_ADDRESS), ("https://gradescope.com@example.com", gradescope.NOT_AN_ADDRESS),
    ("https://notgradescope.com", gradescope.NOT_AN_ADDRESS), ("ftp://www.gradescope.com", gradescope.NOT_AN_ADDRESS), ("https://www.gradescope.com:port", gradescope.NOT_AN_ADDRESS),
    ("http://www.gradescope.com", gradescope.NOT_SECURE), ("http://localhost:8123", gradescope.NOT_AN_ADDRESS),
    ("https://someone@www.gradescope.com", gradescope.NOT_AN_ADDRESS), ("https://someone:made-up@www.gradescope.com", gradescope.NOT_AN_ADDRESS),  # no name or word rides in an address
])
def test_any_other_address_is_refused(typed, why):
    with pytest.raises(ConnectionProblem) as told:
        gradescope.address_of(typed)
    assert str(told.value) == why


# ---------------------------------------------------------------- reading the pages


def test_the_courses_are_the_ones_the_user_is_a_student_in_of_the_newest_terms():
    page = account_page([("Spring 2026", [("90", "CHEM 101", "General Chemistry")]), ("Winter 2027", [("301", "BIO 202", "Cell Biology", 0)]),
                         ("Fall 2026", [("101", "BIO 201", "Introductory Biology", 12), ("102", " MATH   240 ", "Linear Algebra", None)]), ("Fall 2025", [("80", "ENGL 100", "Writing")])],
                        staff=[("Fall 2026", [("555", "BIO 101", "A course they teach")])], heading="Student Courses")
    found = gradescope.courses_in(page)
    # Newest first whatever the page's order; the term finishing and the one starting are both read, and older ones are not.
    # With each, how many assignments its box says it has: none where the box says nothing.
    assert found["courses"] == [{"id": "301", "short": "BIO 202", "full": "Cell Biology", "term": "Winter 2027", "said": 0},
                                {"id": "101", "short": "BIO 201", "full": "Introductory Biology", "term": "Fall 2026", "said": 12},
                                {"id": "102", "short": "MATH 240", "full": "Linear Algebra", "term": "Fall 2026", "said": None}]
    assert found["older"] == 2 and found["staff"] == 1 and found["signed"] is True and found["login"] is False
    assert all(one["id"] != "9999" for one in found["courses"])  # a link to a course elsewhere on the page is no course of theirs


def test_no_more_courses_are_read_at_one_check_than_the_most_and_terms_it_cannot_place_stay_in_the_pages_order():
    many = gradescope.courses_in(account_page([("Fall 2026", [(str(100 + n), f"C {n}", f"Course {n}") for n in range(gradescope.MAX_COURSES + 5)])]))
    assert len(many["courses"]) == gradescope.MAX_COURSES and many["older"] == 5
    odd = gradescope.courses_in(account_page([("Term B", [("2", "B 1", "B")]), ("Term A", [("1", "A 1", "A")]), ("Term C", [("3", "C 1", "C")])]))
    assert [one["id"] for one in odd["courses"]] == ["2", "1"] and odd["older"] == 1


def test_a_page_that_is_a_sign_in_or_nothing_like_the_list_is_told_apart():
    assert gradescope.courses_in(LOGIN_PAGE) == {"signed": False, "login": True, "courses": [], "older": 0, "staff": 0}
    assert gradescope.courses_in("<html><body><p>Something else entirely</p></body></html>")["signed"] is False
    empty = gradescope.courses_in('<html><body><a href="/logout">Log Out</a><h1>Your Courses</h1><p>You are not enrolled in any courses.</p></body></html>')
    assert empty["signed"] is True and empty["courses"] == []  # signed in, with no course yet


def test_an_assignments_name_its_due_date_and_where_it_stands_are_read_and_nothing_else():
    read = gradescope.assignments_in(course_page(*BIO), NOW)
    assert read["rows"] == [("Lab report 3", datetime.fromisoformat(due_of(-2).replace("Z", "+00:00")).astimezone(timezone(timedelta(hours=-8))), NOT_HANDED_IN),
                            ("Pre-lab questions 4", datetime.fromisoformat(due_of(1, 17, 0).replace("Z", "+00:00")), NOT_HANDED_IN),
                            ("Field notes", datetime.fromisoformat(due_of(6).replace("Z", "+00:00")), HANDED_IN),
                            ("Quiz 5", datetime.fromisoformat(due_of(3).replace("Z", "+00:00")), HANDED_IN)]  # a score says it was handed in, and is not kept
    assert read["left"] == 1 and read["signed"] is True and read["login"] is False  # a name with no due date is left out and counted
    assert "8.0" not in repr(read) and "submissions" not in repr(read) and "not a row" not in repr(read)


@pytest.mark.parametrize("status, link, button, state", [
    ("No Submission", "", False, NOT_HANDED_IN), ("Not Submitted", "", True, NOT_HANDED_IN), ("Submitted", "", False, HANDED_IN), ("Submitted Late", "", False, HANDED_IN),
    ("Graded", "", False, HANDED_IN), ("9 / 10", "", False, HANDED_IN), ("Late 7.5 / 10.0", "", False, HANDED_IN),
    ("", "/courses/101/assignments/5/submissions/900", False, HANDED_IN),  # no word for it, and its name leads to what was handed in
    ("", "/courses/101/assignments/5", False, NOTHING), ("Ungraded", "", False, NOTHING), ("Something new", "", True, NOTHING),  # not known: never guessed as handed in
])
def test_where_an_assignment_stands_is_its_status_and_never_a_guess(status, link, button, state):
    (one,) = gradescope.assignments_in(course_page(row("Essay", stamp(2), status, link=link, button=button)), NOW)["rows"]
    assert one[0] == "Essay" and one[2] == state


def test_the_due_date_is_the_first_one_marked_so_and_a_rows_words_serve_where_the_markup_gives_none():
    late = gradescope.assignments_in(course_page(row("Essay", stamp(2), late=stamp(4))), NOW)["rows"]
    assert moment(late[0][1]) == due_of(2)  # the second is the late due date
    worded = gradescope.assignments_in(course_page(row("Essay", None, words="Released: Dec 1 at 9:00AM Due: Dec 23 at 11:59PM Late Due Date: Dec 26 at 5:00PM")), NOW)["rows"]
    assert worded[0][1] == datetime(2026, 12, 23, 23, 59).astimezone()  # read as a pasted row's words are, on this computer's own clock
    odd = gradescope.assignments_in(course_page(row("Essay", "the 23rd, probably")), NOW)
    assert odd["rows"] == [] and odd["left"] == 1


@pytest.mark.parametrize("written, read", [
    ("2026-12-22 23:59:00 -0800", "2026-12-23T07:59:00Z"), ("2026-12-22T23:59:00-08:00", "2026-12-23T07:59:00Z"), ("2026-12-22 23:59:00 UTC", "2026-12-22T23:59:00Z"),
    ("2026-12-22T23:59:00.000Z", "2026-12-22T23:59:00Z"), ("2026-12-22 23:59 +0530", "2026-12-22T18:29:00Z"), (" 2026-12-22 08:00:00 +0000 ", "2026-12-22T08:00:00Z"),
])
def test_a_moment_in_the_markup_is_read_with_its_own_zone(written, read):
    assert moment(gradescope._stamp(written, NOW)) == read


@pytest.mark.parametrize("written", ["", "soon", "2026-13-40 23:59:00 -0800", "2026-12-22 25:00:00", "1969-12-31 23:59:00 +0000", "9999-01-01 00:00:00 +0000", "2026-12-22 23:59:00 -0800 and more"])
def test_what_is_no_moment_is_none(written):
    assert gradescope._stamp(written, NOW) is None


def test_a_moment_with_no_zone_is_this_computers_own_time():
    assert gradescope._stamp("2026-12-22 23:59:00", NOW) == datetime(2026, 12, 22, 23, 59).astimezone()


def test_a_page_nested_deep_or_broken_is_still_read_and_one_nested_absurdly_deep_reads_as_nothing():
    deep = "<div>" * 100 + course_page(row("Essay", stamp(2))) + "</div>" * 100
    assert [one[0] for one in gradescope.assignments_in(deep, NOW)["rows"]] == ["Essay"]
    absurd = gradescope.assignments_in("<div>" * 5000 + course_page(row("Essay", stamp(2))) + "</div>" * 5000, NOW)  # no page of anyone's: nothing read, and nothing breaks
    assert absurd["rows"] == [] and gradescope.courses_in("<span>" * 5000 + account_page([("Fall 2026", [("1", "A", "B")])]))["courses"] == []
    broken = "<table><tr><th>Essay<td>No Submission<td><time class='submissionTimeChart--dueDate' datetime='" + stamp(2) + "'>x</time><tr><th>Quiz<td>Submitted<td><time class=submissionTimeChart--dueDate datetime='" + stamp(3) + "'>"
    assert [(one[0], one[2]) for one in gradescope.assignments_in(broken, NOW)["rows"]] == [("Essay", NOT_HANDED_IN), ("Quiz", HANDED_IN)]


# ---------------------------------------------------------------- one check


def test_a_check_asks_for_the_list_of_courses_and_each_courses_page_and_nothing_else():
    site = Site()
    read = reading(site)
    assert site.paths() == ["/account", "/courses/101", "/courses/102"]
    for url, headers in site.asked:
        assert url.startswith(f"{BASE}/") and headers == {"Cookie": f"_gradescope_session={SESSION}", "User-Agent": gradescope.USER_AGENT, "Accept": "text/html"}
    assert read["courses"] == [{"id": "101", "name": "BIO 201", "full": "Introductory Biology", "term": "Fall 2026", "left": 1},
                               {"id": "102", "name": "MATH 240", "full": "Linear Algebra", "term": "Fall 2026", "left": 0}]
    assert [(one["id"], one["title"], one["course"], one["due"], one["day"], one["state"], one["link"], one["own"], one["kind"]) for one in read["items"]] == [
        ("gradescope:bio201:lab report 3", "Lab report 3", "BIO 201", due_of(-2), False, NOT_HANDED_IN, f"{BASE}/courses/101", "101", "assignment"),
        ("gradescope:math240:problem set 9", "Problem set 9", "MATH 240", due_of(0), False, NOT_HANDED_IN, f"{BASE}/courses/102", "102", "assignment"),
        ("gradescope:bio201:pre lab questions 4", "Pre-lab questions 4", "BIO 201", due_of(1, 17, 0), False, NOT_HANDED_IN, f"{BASE}/courses/101", "101", "assignment"),
        ("gradescope:bio201:quiz 5", "Quiz 5", "BIO 201", due_of(3), False, HANDED_IN, f"{BASE}/courses/101", "101", "assignment"),
        ("gradescope:bio201:field notes", "Field notes", "BIO 201", due_of(6), False, HANDED_IN, f"{BASE}/courses/101", "101", "assignment"),
        ("gradescope:math240:problem set 10", "Problem set 10", "MATH 240", due_of(7), False, NOT_HANDED_IN, f"{BASE}/courses/102", "102", "assignment")]
    # No way to a submission is in anything that is kept; Open leads to the course's own page. A score is kept as two tidied numbers.
    assert not re.search(r"8\.0|submissions|assignments/", json.dumps(read))
    assert set(read["items"][0]) == {"id", "source", "title", "course", "due", "day", "kind", "link", "state", "own"}


def test_a_checked_thing_is_known_by_the_same_id_as_the_same_thing_pasted():
    site = Site()
    pasted = gradescope.read_list("Lab report 3\tNo Submission\tDec 12 at 9:00AM\tDec 19 at 11:59PM\nQuiz 5\tSubmitted\tDec 12\tDec 24 at 11:59PM", "BIO 201", NOW)
    checked = {one["id"] for one in reading(site)["items"]}
    assert {one["id"] for one in pasted["items"]} == {"gradescope:bio201:lab report 3", "gradescope:bio201:quiz 5"} <= checked


def test_two_of_one_name_are_told_apart_by_their_days_as_pasted_ones_are():
    site = Site()
    site.pages["/courses/102"] = course_page(row("Quiz", stamp(1)), row("Quiz", stamp(8)), row("Problem set 9", stamp(0)))
    ids = [one["id"] for one in reading(site)["items"] if one["own"] == "102"]
    assert ids == ["gradescope:math240:problem set 9", f"gradescope:math240:quiz:{(NOW + timedelta(days=1)).date()}", f"gradescope:math240:quiz:{(NOW + timedelta(days=8)).date()}"] or \
        sorted(ids)[0] == "gradescope:math240:problem set 9" and len(set(ids)) == 3 and all(":quiz:" in one for one in sorted(ids)[1:])


def test_two_courses_of_one_short_name_are_told_apart_so_their_things_share_no_id():
    site = Site()
    site.terms = [("Fall 2026", [("101", "BIO 201", "Introductory Biology")]), ("Spring 2026", [("55", "bio  201", "Introductory Biology, last time")])]
    site.pages["/courses/55"] = course_page(row("Lab report 3", stamp(-1)))
    read = reading(site)
    assert [one["name"] for one in read["courses"]] == ["BIO 201 · Fall 2026", "bio 201 · Spring 2026"]
    assert len({one["id"] for one in read["items"]}) == len(read["items"]) and {one["course"] for one in read["items"]} == {"BIO 201 · Fall 2026", "bio 201 · Spring 2026"}


def test_a_sign_in_gradescope_changed_as_it_answered_is_the_one_kept():
    site, kept = Site(), {}
    site.fresh = {"_gradescope_session": "a-newer-session", "_ga": "GA1.2.3", "bad name": "x", "odd": "a;b"}
    site.answers["/courses/101"] = lambda headers: Reply(200, course_page(*BIO)) if "_gradescope_session=a-newer-session" in headers["Cookie"] else Reply(302, "", {"Location": "/login"})
    site.answers["/courses/102"] = site.answers["/courses/101"]
    assert len(reading(site, kept=kept)["items"]) == 8  # the newer one was sent on at once, and each course answered to it
    assert json.loads(kept["session"]) == {"_gradescope_session": "a-newer-session"}  # no tracker's cookie, and nothing a header can't carry
    unchanged = {}
    reading(Site(), kept=unchanged)
    assert unchanged == {}  # nothing changed: nothing is written


@pytest.mark.parametrize("answer", [Reply(401, '{"error": "You must be logged in to access this page."}'), Reply(302, "", {"Location": "/login"}),
                                    Reply(302, "", {"Location": "https://www.gradescope.com/login?next=account"}), Reply(200, LOGIN_PAGE)])
def test_a_sign_in_gradescope_no_longer_takes_is_said_as_that(answer):
    site = Site()
    site.answers["/account"] = answer
    with pytest.raises(SignedOut) as told:
        reading(site)
    assert str(told.value) == gradescope.SIGN_IN_AGAIN and site.paths() == ["/account"]  # one request, and nothing tried after it


@pytest.mark.parametrize("answer", [Reply(403, "Forbidden"), Reply(200, PERSON_PAGE), Reply(503, PERSON_PAGE)])
def test_being_turned_away_or_asked_to_prove_a_person_ends_the_check_and_nothing_gets_past_it(answer):
    site = Site()
    site.answers["/account"] = answer
    with pytest.raises(TurnedAway) as told:
        reading(site)
    assert str(told.value) == gradescope.TURNED_AWAY and "doesn't try to get past" in str(told.value) and site.paths() == ["/account"]
    later = Site()  # and the same from a course's page, part way through: the rest is not asked for
    later.answers["/courses/101"] = answer
    with pytest.raises(TurnedAway):
        reading(later)
    assert later.paths() == ["/account", "/courses/101"]


@pytest.mark.parametrize("answer, why", [
    (Reply(429, ""), gradescope.BUSY), (Reply(500, "oops"), gradescope.TROUBLED.format(code=500)), (Reply(200, "<html><body>Maintenance</body></html>"), gradescope.NOT_AS_EXPECTED),
    (Reply(404, "Page not Found"), gradescope.NOT_AS_EXPECTED), (Reply(302, "", {"Location": "https://elsewhere.example/account"}), gradescope.MOVED.format(to="elsewhere.example")),
    (Reply(302, "", {"Location": "https://www.gradescope.com.elsewhere.example/account"}), gradescope.MOVED.format(to="www.gradescope.com.elsewhere.example")),
])
def test_every_other_trouble_is_said_and_the_sign_in_is_never_carried_to_another_site(answer, why):
    site = Site()
    site.answers["/account"] = answer
    with pytest.raises(ConnectionProblem) as told:
        reading(site)
    assert str(told.value) == why and not isinstance(told.value, (SignedOut, TurnedAway))
    assert all(url.startswith(f"{BASE}/") for url, _ in site.asked) and len(site.asked) == 1


@pytest.mark.parametrize("fault, why", [(requests.Timeout("slow"), gradescope.TOO_SLOW.format(host="www.gradescope.com")), (requests.ConnectionError("down"), gradescope.UNREACHED.format(host="www.gradescope.com"))])
def test_not_being_answered_is_said_with_the_host_alone(fault, why):
    def get(url, headers=None, params=None):
        raise fault

    with pytest.raises(ConnectionProblem) as told:
        gradescope.read("check", {"session": json.dumps({"_gradescope_session": SESSION})}, NOW, get)
    assert str(told.value) == why and SESSION not in str(told.value)


def test_a_redirect_that_stays_at_gradescope_is_followed_a_few_times_and_no_further():
    site = Site()
    site.answers["/account"] = Reply(302, "", {"Location": "/"})
    site.answers["/"] = lambda headers: Reply(200, account_page(site.terms))
    assert len(reading(site)["courses"]) == 2 and site.paths()[:2] == ["/account", "/"]
    loop = Site()
    loop.answers["/account"] = Reply(302, "", {"Location": "/account"})
    with pytest.raises(ConnectionProblem) as told:
        reading(loop)
    assert str(told.value) == gradescope.NOT_AS_EXPECTED and len(loop.asked) == gradescope.HOPS + 1


def test_a_course_whose_page_cannot_be_read_is_said_and_the_rest_are_still_read():
    site = Site()
    site.answers["/courses/101"] = Reply(404, "Page not Found")
    read = reading(site)
    assert read["courses"][0] == {"id": "101", "name": "BIO 201", "full": "Introductory Biology", "term": "Fall 2026", "unread": True}
    assert {one["own"] for one in read["items"]} == {"102"}
    site.answers["/courses/102"] = Reply(200, "<html><body>Nothing like a list</body></html>")
    with pytest.raises(ConnectionProblem) as told:  # none of them: Gradescope's pages are no longer what Noir reads, and nothing is guessed
        reading(site)
    assert str(told.value) == gradescope.NOT_AS_EXPECTED


def test_a_courses_page_that_is_the_sign_in_page_means_signed_out_and_never_an_empty_course():
    site = Site()
    site.answers["/courses/102"] = Reply(200, LOGIN_PAGE)  # the sign-in ended between one page and the next
    with pytest.raises(SignedOut) as told:
        reading(site)
    assert str(told.value) == gradescope.SIGN_IN_AGAIN and site.paths() == ["/account", "/courses/101", "/courses/102"]


def test_a_course_the_page_lists_twice_is_one_course():
    page = account_page([("Fall 2026", [("101", "BIO 201", "Introductory Biology"), ("101", "BIO 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra")])])
    assert [one["id"] for one in gradescope.courses_in(page)["courses"]] == ["101", "102"]


def test_with_no_sign_in_kept_nothing_is_asked_at_all():
    site = Site()
    for kept in ("", "not json", json.dumps(["a list"]), json.dumps({"_ga": "only a tracker's"}), json.dumps({"x": "a b"})):
        with pytest.raises(SignedOut):
            gradescope.read("check", {"address": BASE, "session": kept}, NOW, site.get)
    assert site.asked == []


# ---------------------------------------------------------------- the sign-in the window holds, tried


def test_only_gradescopes_own_cookies_are_tried_and_kept_and_never_a_trackers():
    site = Site()
    held = COOKIES + [{"name": "_ga", "value": "GA1.2.3", "domain": ".gradescope.com"}, {"name": "idp_session", "value": "the-schools-own", "domain": "idp.school.example"},
                      {"name": "tld", "value": "x", "domain": "com"}, {"name": "empty", "value": "", "domain": "www.gradescope.com"}, {"name": "odd", "value": "a b", "domain": "www.gradescope.com"},
                      "not a cookie", {"name": 5, "value": "x", "domain": "www.gradescope.com"},
                      # Under the sign-in's own names, from somewhere else: another site's, a look-alike's, and one set for every site of an ending.
                      {"name": "_gradescope_session", "value": "another-sites", "domain": "idp.school.example"}, {"name": "signed_token", "value": "a-look-alikes", "domain": "notgradescope.com"},
                      {"name": "remember_me", "value": "for-every-dot-com", "domain": "com"}]
    done = gradescope.finish("check", held, Reach(values={"address": BASE}, now=NOW, door=site.get))
    assert done == {"found": "2 courses", "secrets": {"session": json.dumps({"_gradescope_session": SESSION, "signed_token": "made-up-token"}, separators=(",", ":"), sort_keys=True)}}
    assert site.paths() == ["/account"] and site.asked[0][1]["Cookie"] == f"_gradescope_session={SESSION}; signed_token=made-up-token"
    assert "the-schools-own" not in json.dumps(done) and "GA1" not in json.dumps(done)


def test_cookies_that_are_no_sign_in_yet_say_so_and_a_sign_in_too_large_to_keep_is_refused():
    site = Site()
    with pytest.raises(SignedOut):
        gradescope.finish("check", [], Reach(values={"address": BASE}, now=NOW, door=site.get))
    assert site.asked == []  # with none of Gradescope's own, nothing is asked
    with pytest.raises(SignedOut):
        gradescope.finish("check", [{"name": "_gradescope_session", "value": "not-yet", "domain": "www.gradescope.com"}], Reach(values={"address": BASE}, now=NOW, door=site.get))
    site.session = "x" * 7000
    big = [{"name": "_gradescope_session", "value": site.session, "domain": "www.gradescope.com"}, {"name": "signed_token", "value": "y" * 7000, "domain": ".gradescope.com"}]
    with pytest.raises(ConnectionProblem) as told:
        gradescope.finish("check", big, Reach(values={"address": BASE}, now=NOW, door=site.get))
    assert str(told.value) == gradescope.TOO_BIG


@pytest.mark.parametrize("url, how", [
    (f"{BASE}/account", "sure"), (f"{BASE}/courses/101", "sure"), (f"{BASE}/", "maybe"), (BASE, "maybe"), (f"{BASE}/account/edit#x", "sure"),
    (f"{BASE}/login", ""), (f"{BASE}/login?next=/account", ""), (f"{BASE}/saml/callback", ""), (f"{BASE}/auth/google", ""), (f"{BASE}/users/password/new", ""),
    ("https://idp.school.example/sso?return=https://www.gradescope.com/account", ""), ("https://www.gradescope.com.example.com/account", ""), ("http://www.gradescope.com/account", ""), ("", ""),
])
def test_only_a_page_of_gradescopes_own_past_its_sign_in_is_worth_trying(url, how):
    assert gradescope.arrived("check", {"address": BASE}, url) == how


def test_beginning_asks_gradescope_nothing_and_names_its_own_sign_in_page():
    assert gradescope.begin("check", {"address": "www.gradescope.ca"}, "a-state") == {"values": {"address": "https://www.gradescope.ca"}, "open": "https://www.gradescope.ca/login"}
    with pytest.raises(ConnectionProblem):
        gradescope.begin("check", {"address": "https://example.com"}, "a-state")


# ---------------------------------------------------------------- Noir's connections, and the window


class Window:
    """The sign-in window, played: the pages it reaches are told as the real one tells them."""

    def __init__(self, name, address, on_page, on_closed):
        self.name, self.address, self.on_page, self.on_closed, self.closed, self.shown = name, address, on_page, on_closed, False, 0

    def close(self):
        self.closed = True

    def show(self):
        self.shown += 1

    def reaches(self, url, cookies=()):
        self.on_page(url, lambda: list(cookies))


class Home:
    def __init__(self, tmp_path, site=None, keys=None, state=None):
        self.site, self.keys, self.path, self.now, self.windows, self.told = site or Site(), keys or MemoryKeys(), tmp_path / "connections.json", NOW, [], []
        if state:
            self.path.write_text(json.dumps({"version": 1, "connections": state}), encoding="utf-8")
        self.here = Connections(self.path, self.keys, self.site.get, lambda: self.now, opener=self.opener)
        self.here.hear(self.told.append)

    def opener(self, name, address, on_page, on_closed):
        self.windows.append(Window(name, address, on_page, on_closed))
        return self.windows[-1]

    def card(self) -> dict:
        return next(one for one in self.here.listing()["connections"] if one["key"] == "gradescope")["state"]

    def sign_in(self, cookies=COOKIES):
        assert self.here.connect("gradescope", "check", {"agreed": True})["ok"] is True
        self.windows[-1].reaches(f"{BASE}/account", cookies)
        return self.card()

    def later(self, hours: float = 3):
        self.now = self.now + timedelta(hours=hours)

    def due(self) -> list[dict]:
        return self.here.listing()["due"]["items"]

    def on_disk(self) -> str:
        return self.path.read_text(encoding="utf-8") if self.path.exists() else ""


def canvas_state(*things) -> dict:
    """A Canvas connected by its calendar link, with what it last read: kept as its own file keeps it."""
    return {"canvas": {"way": "feed", "values": {}, "since": moment(NOW), "found": "", "checked": moment(NOW), "error": "", "items": list(things)}}


def test_nothing_opens_and_nothing_is_asked_until_the_user_has_agreed(tmp_path):
    home = Home(tmp_path)
    for values in ({}, {"agreed": False}, {"agreed": "yes"}, {"agreed": 1}, None):
        assert home.here.connect("gradescope", "check", values) == {"ok": False, "why": AGREE_FIRST}
    assert home.windows == [] and home.site.asked == [] and home.keys.held == {} and not home.path.exists() and home.card()["signing"] is None


def test_agreed_gradescopes_own_sign_in_page_opens_in_a_window_and_nothing_is_kept_while_it_waits(tmp_path):
    home = Home(tmp_path)
    done = home.here.connect("gradescope", "check", {"agreed": True})
    assert {name: value for name, value in done.items() if name != "listing"} == {"ok": True, "waiting": True, "window": True}  # no address for the page to have
    (window,) = home.windows
    assert (window.name, window.address) == ("Gradescope", f"{BASE}/login") and not window.closed
    assert home.card()["connected"] is False and home.card()["signing"] == {"way": "check", "waiting": True, "why": "", "window": True}
    assert BASE not in json.dumps(done["listing"]["connections"][2]["state"]) and home.site.asked == [] and home.keys.held == {} and not home.path.exists()
    # The school's own sign-in on the way, Gradescope's sign-in page, and a page of Gradescope's with no sign-in yet: nothing is kept, and the wait goes on.
    window.reaches("https://idp.school.example/sso", [{"name": "idp", "value": "the-schools-own", "domain": "idp.school.example"}])
    window.reaches(f"{BASE}/login")
    assert home.site.asked == []  # neither was worth asking Gradescope about
    window.reaches(f"{BASE}/", [{"name": "_gradescope_session", "value": "signed-out", "domain": "www.gradescope.com"}])
    assert home.site.paths() == ["/account"] and home.card()["signing"]["waiting"] is True and home.keys.held == {} and not window.closed


def test_once_signed_in_the_sign_in_is_in_the_password_store_only_the_window_closes_and_the_courses_are_read_at_once(tmp_path):
    home = Home(tmp_path)
    state = home.sign_in()
    assert home.windows[0].closed and state["signing"] is None
    assert state["connected"] is True and state["way"] == "check" and state["label"] == "Check it for me" and state["shown"] == {"address": "www.gradescope.com"}
    assert state["window"] is True and state["signs_in"] is True and state["states"] is True and state["due"] is True and state["out"] is False and state["stopped"] is False
    assert state["checked"] == moment(NOW) and state["count"] == 6 and state["error"] == "" and state["every"] == CHECK_SECONDS
    assert state["courses"] == [{"id": "101", "name": "BIO 201", "full": "Introductory Biology", "term": "Fall 2026", "unread": False, "left": 1, "count": 4, "goes": None},
                                {"id": "102", "name": "MATH 240", "full": "Linear Algebra", "term": "Fall 2026", "unread": False, "left": 0, "count": 2, "goes": None}]
    kept = json.dumps({"_gradescope_session": SESSION, "signed_token": "made-up-token"}, separators=(",", ":"), sort_keys=True)
    assert home.keys.held == {"gradescope:session": kept}
    for secret in (SESSION, "made-up-token"):
        assert secret not in home.on_disk() and secret not in json.dumps(home.here.listing()) and secret not in json.dumps(home.told)
    saved = json.loads(home.on_disk())["connections"]["gradescope"]
    assert saved["values"] == {"address": BASE} and saved["agreed"] == moment(NOW) and len(saved["items"]) == 6  # when they agreed is kept with it
    assert home.site.paths() == ["/account", "/account", "/courses/101", "/courses/102"]  # the sign-in tried, then one check
    assert home.told and home.told[-1]["connections"][2]["state"]["connected"] is True  # the window is told without asking


def test_a_page_reached_while_the_sign_in_is_being_tried_is_tried_after_it(tmp_path):
    home, tries = Home(tmp_path), []

    def account(headers):
        tries.append(headers["Cookie"])
        if len(tries) == 1:  # while the first try waits on Gradescope, the window reaches the signed-in page
            home.windows[0].reaches(f"{BASE}/account", COOKIES)
            return Reply(302, "", {"Location": "/login"})
        return Reply(200, account_page(home.site.terms))

    home.site.answers["/account"] = account
    home.here.connect("gradescope", "check", {"agreed": True})
    home.windows[0].reaches(f"{BASE}/", [{"name": "_gradescope_session", "value": "signed-out", "domain": "www.gradescope.com"}])
    assert home.card()["connected"] is True and tries[0] == "_gradescope_session=signed-out" and SESSION in tries[1] and home.windows[0].closed


def test_signed_in_on_the_page_with_a_sign_in_gradescope_wont_take_from_noir_ends_it_with_why(tmp_path):
    home = Home(tmp_path)
    home.site.answers["/account"] = Reply(401, "")
    home.here.connect("gradescope", "check", {"agreed": True})
    home.windows[0].reaches(f"{BASE}/courses/101", COOKIES)
    state = home.card()
    assert state["connected"] is False and state["signing"] == {"way": "check", "waiting": False, "why": NOT_TAKEN.format(name="Gradescope"), "window": True}
    assert home.windows[0].closed and home.keys.held == {} and not home.path.exists()


@pytest.mark.parametrize("answer, why", [(Reply(403, ""), gradescope.TURNED_AWAY), (Reply(200, PERSON_PAGE), gradescope.TURNED_AWAY), (Reply(500, ""), gradescope.TROUBLED.format(code=500))])
def test_a_sign_in_that_is_turned_away_keeps_nothing_and_says_why(tmp_path, answer, why):
    home = Home(tmp_path)
    home.site.answers["/account"] = answer
    home.here.connect("gradescope", "check", {"agreed": True})
    home.windows[0].reaches(f"{BASE}/account", COOKIES)
    assert home.card()["signing"]["why"] == why and home.card()["connected"] is False and home.windows[0].closed and home.keys.held == {} and not home.path.exists()


def test_closing_the_window_or_stopping_the_wait_ends_it_with_nothing_kept(tmp_path):
    home = Home(tmp_path)
    home.here.connect("gradescope", "check", {"agreed": True})
    home.windows[0].on_closed()  # the user shut it themself
    assert home.card()["signing"] is None and home.card()["connected"] is False and home.keys.held == {} and len(home.told) == 1
    home.windows[0].reaches(f"{BASE}/account", COOKIES)  # a page that comes after is nobody's
    assert home.card()["connected"] is False and home.site.asked == []
    home.here.connect("gradescope", "check", {"agreed": True})
    assert home.here.sign_in("gradescope")["window"] is True and home.windows[1].shown == 1 and len(home.windows) == 2  # asked for again, the same window is brought forward
    assert "open" not in home.here.sign_in("gradescope")
    home.here.stop_connecting("gradescope")
    assert home.windows[1].closed and home.card()["signing"] is None and home.keys.held == {}


def test_nobody_signing_in_in_time_ends_the_wait_and_closes_the_window(tmp_path, monkeypatch):
    monkeypatch.setattr(connections, "SIGN_IN_SECONDS", 0.05)
    home = Home(tmp_path)
    home.here.connect("gradescope", "check", {"agreed": True})
    for _ in range(100):
        if home.windows[0].closed:
            break
        connections.threading.Event().wait(0.02)
    assert home.windows[0].closed and home.card()["signing"] == {"way": "check", "waiting": False, "why": NOBODY_CAME.format(name="Gradescope"), "window": True}
    assert home.keys.held == {} and not home.path.exists()


def test_with_no_window_to_open_or_one_that_fails_nothing_is_begun(tmp_path):
    none = Connections(tmp_path / "a.json", MemoryKeys(), Site().get, lambda: NOW)
    assert none.connect("gradescope", "check", {"agreed": True}) == {"ok": False, "why": NO_WINDOW.format(name="Gradescope")}

    def broken(*told):
        raise RuntimeError("no display")

    fails = Connections(tmp_path / "b.json", MemoryKeys(), Site().get, lambda: NOW, opener=broken)
    assert fails.connect("gradescope", "check", {"agreed": True}) == {"ok": False, "why": NO_WINDOW.format(name="Gradescope")}
    assert next(one for one in fails.listing()["connections"] if one["key"] == "gradescope")["state"]["signing"] is None


def test_a_password_store_that_refuses_means_nothing_is_kept(tmp_path):
    class Refuses(MemoryKeys):
        def set(self, name, value):
            raise RuntimeError("locked")

    home = Home(tmp_path, keys=Refuses())
    home.here.connect("gradescope", "check", {"agreed": True})
    home.windows[0].reaches(f"{BASE}/account", COOKIES)
    assert home.card()["signing"]["why"] == NO_STORE and home.card()["connected"] is False and not home.path.exists() and home.windows[0].closed


def test_another_gradescope_is_signed_in_to_at_its_own_address_and_any_other_site_is_refused(tmp_path):
    home = Home(tmp_path, Site("https://www.gradescope.ca"))
    assert home.here.connect("gradescope", "check", {"agreed": True, "address": "https://example.com"}) == {"ok": False, "why": gradescope.NOT_AN_ADDRESS}
    assert home.windows == []
    home.here.connect("gradescope", "check", {"agreed": True, "address": " gradescope.ca "})
    assert home.windows[0].address == "https://gradescope.ca/login"


# ---------------------------------------------------------------- read on the timer


def test_signed_out_is_said_on_the_card_and_nothing_is_tried_again_until_the_user_asks_or_signs_in(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    before = len(home.site.asked)
    home.site.session = "a-session-noir-does-not-have"  # Gradescope ended the one Noir kept
    home.later()
    home.here.check()
    state = home.card()
    assert state["out"] is True and state["error"] == gradescope.SIGN_IN_AGAIN and state["connected"] is True and state["checked"] == moment(NOW) and state["count"] == 6
    assert home.here.listing()["due"]["sources"] == [{"key": "gradescope", "name": "Gradescope", "way": "Check it for me", "states": True, "checked": moment(NOW),
                                                     "error": gradescope.SIGN_IN_AGAIN, "pasted": False, "beside": True, "out": True}]
    assert len(home.site.asked) == before + 1 and len(home.due()) == 6  # what was read before is still listed
    home.later()
    home.here.check()
    home.here.check("gradescope")
    assert len(home.site.asked) == before + 1  # on the timer it is left alone
    home.here.check("gradescope", asked=True)
    assert len(home.site.asked) == before + 2 and home.card()["out"] is True  # asked for, it is tried once
    # Signing in again needs no agreeing again, keeps what was read, and what was posted meanwhile is told as new.
    home.site.pages["/courses/102"] = course_page(*MATH, row("Problem set 11", stamp(9)))
    assert home.here.sign_in("gradescope")["window"] is True and len(home.windows) == 2
    assert home.card()["count"] == 6 and home.card()["out"] is True  # as it was, until the sign-in has worked
    home.windows[1].reaches(f"{BASE}/account", [{"name": "_gradescope_session", "value": "a-session-noir-does-not-have", "domain": "www.gradescope.com"}])
    state = home.card()
    assert state["out"] is False and state["error"] == "" and state["count"] == 7 and state["checked"] == moment(home.now)
    assert {one["title"]: one["first"] for one in home.due() if one["first"]} == {"Problem set 11": moment(home.now)}
    assert json.loads(home.on_disk())["connections"]["gradescope"]["agreed"] == moment(NOW)


def test_turned_away_noir_stops_checking_until_the_user_asks(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    before = len(home.site.asked)
    home.site.answers["/account"] = Reply(200, PERSON_PAGE)
    home.later()
    home.here.check()
    state = home.card()
    assert state["stopped"] is True and state["out"] is False and state["error"] == gradescope.TURNED_AWAY and state["count"] == 6 and len(home.site.asked) == before + 1
    (source,) = home.here.listing()["due"]["sources"]
    assert source["stopped"] is True and "out" not in source and source["error"] == gradescope.TURNED_AWAY  # Home is told, so it can say so over the list
    for _ in range(3):
        home.later()
        home.here.check()
    assert len(home.site.asked) == before + 1  # nothing is tried again by itself
    del home.site.answers["/account"]
    home.here.check("gradescope", asked=True)
    assert home.card()["stopped"] is False and home.card()["error"] == "" and home.card()["checked"] == moment(home.now)
    assert "stopped" not in home.here.listing()["due"]["sources"][0]


def test_any_other_trouble_keeps_the_last_list_says_why_and_is_tried_again_on_the_timer(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.site.answers["/account"] = Reply(500, "")
    home.later()
    home.here.check()
    assert home.card()["error"] == gradescope.TROUBLED.format(code=500) and home.card()["out"] is False and home.card()["stopped"] is False and len(home.due()) == 6
    del home.site.answers["/account"]
    home.later()
    home.here.check()
    assert home.card()["error"] == "" and home.card()["checked"] == moment(home.now)


def test_a_sign_in_gone_from_the_password_store_wants_signing_in_again(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.keys.held.clear()
    home.here._held.clear()
    before = len(home.site.asked)
    home.later()
    home.here.check()
    assert home.card()["out"] is True and home.card()["error"] == gradescope.SIGN_IN_AGAIN and len(home.site.asked) == before


def test_a_changed_sign_in_reaches_the_password_store_and_serves_the_next_check(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.site.fresh = {"_gradescope_session": "a-newer-session"}
    home.site.also.add("a-newer-session")
    home.later()
    home.here.check()
    assert home.card()["error"] == "" and json.loads(home.keys.held["gradescope:session"])["_gradescope_session"] == "a-newer-session" and "a-newer-session" not in home.on_disk()
    home.site.session, home.site.fresh, home.site.also = "a-newer-session", {}, set()  # the older one is no longer taken
    home.later()
    home.here.check()
    assert home.card()["error"] == "" and home.card()["checked"] == moment(home.now)


# ---------------------------------------------------------------- what is new


def test_what_is_listed_for_the_first_time_is_marked_with_when_and_never_at_the_first_read(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    assert all(one["first"] == "" for one in home.due())  # where it starts: nothing in the first read is news
    home.site.pages["/courses/102"] = course_page(*MATH, row("Problem set 11", stamp(9)))
    home.later()
    home.here.check()
    seen = moment(home.now)
    assert {one["title"]: one["first"] for one in home.due() if one["first"]} == {"Problem set 11": seen}
    home.later()
    home.here.check()
    assert {one["title"]: one["first"] for one in home.due() if one["first"]} == {"Problem set 11": seen}  # kept from then on
    assert seen in home.on_disk()


def test_a_course_whose_page_could_not_be_read_keeps_what_was_read_of_it_and_nothing_of_it_is_new_when_it_is_back(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.site.answers["/courses/101"] = Reply(404, "")
    home.later()
    home.here.check()
    assert home.card()["courses"][0]["unread"] is True and home.card()["courses"][0]["count"] == 4 and len(home.due()) == 6 and home.card()["error"] == ""
    del home.site.answers["/courses/101"]
    home.later()
    home.here.check()
    assert home.card()["courses"][0]["unread"] is False and all(one["first"] == "" for one in home.due()) and len(home.due()) == 6


def test_a_course_read_for_the_first_time_is_where_that_course_starts_and_what_is_posted_in_it_later_is_news(tmp_path):
    home = Home(tmp_path)
    home.site.answers["/courses/101"] = Reply(404, "")  # one course's page can't be read when the user signs in
    home.sign_in()
    assert home.card()["courses"][0]["unread"] is True and len(home.due()) == 2
    del home.site.answers["/courses/101"]
    home.site.terms = [("Fall 2026", [("101", "BIO 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra"), ("103", "CHEM 101", "General Chemistry")])]  # and a course is joined
    home.site.pages["/courses/103"] = course_page(row("Stoichiometry worksheet", stamp(2)), row("Titration lab", stamp(4)))
    home.later()
    home.here.check()
    assert len(home.due()) == 8 and all(one["first"] == "" for one in home.due())  # a whole course's list at once is no news
    home.site.pages["/courses/103"] = course_page(row("Stoichiometry worksheet", stamp(2)), row("Titration lab", stamp(4)), row("Buffers quiz", stamp(6)))
    home.site.pages["/courses/101"] = course_page(*BIO, row("Lab report 4", stamp(8)))
    home.later()
    home.here.check()
    assert {one["title"]: one["first"] for one in home.due() if one["first"]} == {"Buffers quiz": moment(home.now), "Lab report 4": moment(home.now)}


def test_a_course_with_nothing_dated_yet_was_still_read_so_its_first_assignment_is_news(tmp_path):
    home = Home(tmp_path)
    home.site.pages["/courses/102"] = course_page(row("Syllabus quiz", None))
    home.sign_in()
    assert home.card()["courses"][1] == {"id": "102", "name": "MATH 240", "full": "Linear Algebra", "term": "Fall 2026", "unread": False, "left": 1, "count": 0, "goes": None}
    home.site.pages["/courses/102"] = course_page(row("Syllabus quiz", None), row("Problem set 1", stamp(5)))
    home.later()
    home.here.check()
    assert {one["title"]: one["first"] for one in home.due() if one["first"]} == {"Problem set 1": moment(home.now)}


# ---------------------------------------------------------------- beside the course site


def on_canvas(title: str, days: float, hour: int = 23, minute: int = 59, course: str = "BIO 201", state: str = "", ident: str = "") -> dict:
    day = (NOW + timedelta(days=days)).date()
    return item("canvas", ident or f"feed:{title}", title, datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone(timedelta(hours=-8))), course=course, kind="assignment", state=state)


def test_a_thing_both_places_list_is_one_row_with_gradescopes_word_on_whether_it_was_handed_in(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Lab report 3", -2), on_canvas("FIELD notes", 6), on_canvas("Quiz 5", 4), on_canvas("Midterm", 5)))
    home.sign_in()
    rows = {one["title"]: one for one in home.due()}
    # Same course, name and day: Canvas's row, with Gradescope beside it. The calendar can't tell what was handed in; Gradescope can.
    lab = rows["Lab report 3"]
    assert lab["source"] == "canvas" and lab["also"] == ["Gradescope"] and lab["merged"] == ["gradescope:bio201:lab report 3"] and lab["state"] == NOT_HANDED_IN and lab["ticks"] is True
    assert rows["FIELD notes"]["state"] == HANDED_IN and rows["FIELD notes"]["also"] == ["Gradescope"] and "ticks" not in rows["FIELD notes"]
    # Dated differently, both rows stay and each says where else it is: a wrong pair would hide real work.
    quizzes = [one for one in home.due() if one["title"] == "Quiz 5"]
    assert sorted(one["source"] for one in quizzes) == ["canvas", "gradescope"] and all(one["twin"] for one in quizzes)
    assert rows["Midterm"]["source"] == "canvas" and "also" not in rows["Midterm"]
    # Its own rows: not handed in is Gradescope's word alone, so the user may tick Done; what it says is handed in needs none.
    own = {one["title"]: one for one in home.due() if one["source"] == "gradescope"}
    assert own["Pre-lab questions 4"]["ticks"] is True and own["Pre-lab questions 4"]["of"] == "canvas" and own["Problem set 9"]["ticks"] is True and "of" not in own["Problem set 9"]
    assert len(home.due()) == 4 + 6 - 2
    assert "ticks" not in home.on_disk() and "merged" not in home.on_disk()  # worked out at each listing, never kept


def test_a_new_thing_is_new_on_whichever_row_it_is_shown(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Problem set 11", 9, course="MATH 240")))
    home.sign_in()
    home.site.pages["/courses/102"] = course_page(*MATH, row("Problem set 11", stamp(9)))
    home.later()
    home.here.check("gradescope")
    (new,) = [one for one in home.due() if one.get("first")]
    assert new["source"] == "canvas" and new["title"] == "Problem set 11" and new["also"] == ["Gradescope"] and new["first"] == moment(home.now)


def test_a_tick_on_a_checked_thing_is_kept_and_goes_when_gradescope_no_longer_lists_it(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    assert home.here.mark("gradescope:bio201:lab report 3", True)["ok"] is True
    assert next(one for one in home.due() if one["title"] == "Lab report 3")["ticked"] is True
    home.later()
    home.here.check()
    assert next(one for one in home.due() if one["title"] == "Lab report 3")["ticked"] is True
    home.site.pages["/courses/101"] = course_page(*BIO[1:])
    home.later()
    home.here.check()
    assert "gradescope:bio201:lab report 3" in json.loads(home.on_disk())["marks"]["done"]  # one check without it is no reason to forget the tick
    home.later(24 * (KEPT_GONE_DAYS + 1))
    home.here.check()
    assert "marks" not in json.loads(home.on_disk()) or json.loads(home.on_disk())["marks"]["done"] == {}


# ---------------------------------------------------------------- which of the user's courses each is


def test_a_course_another_place_names_the_same_way_goes_with_it_by_itself_and_any_other_is_asked_about(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Essay", 3, course="bio201"), on_canvas("Proofs", 4, course="Linear Algebra"), on_canvas("Reading", 5, course="BIO 2010")))
    home.site.terms = [("Fall 2026", [("101", "BIO 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra"), ("103", "BIO 20", "Biology, the short one")])]
    home.site.pages["/courses/103"] = course_page(row("Worksheet", stamp(2)))
    state = home.sign_in()
    goes = {course["name"]: course["goes"] for course in state["courses"]}
    # By its short name, however the spaces and capitals are written; by its full name; and never by a name that is only alike.
    assert goes == {"BIO 201": {"course": "bio201", "of": "canvas", "auto": True}, "MATH 240": {"course": "Linear Algebra", "of": "canvas", "auto": True}, "BIO 20": None}
    listed = {one["title"]: (one["course"], one.get("of"), one["id"]) for one in home.due() if one["source"] == "gradescope"}
    assert listed["Problem set 9"] == ("Linear Algebra", "canvas", "gradescope:math240:problem set 9")  # under the user's course; known by its own
    assert listed["Lab report 3"][:2] == ("bio201", "canvas") and listed["Worksheet"] == ("BIO 20", None, "gradescope:bio20:worksheet")
    assert json.loads(home.on_disk())["connections"]["gradescope"]["items"][0]["course"] in ("BIO 201", "MATH 240", "BIO 20")  # kept under its own name


def test_the_users_own_choice_of_course_is_kept_changes_no_id_and_can_be_taken_back(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Problem set 9", 0, course="Math for engineers")))
    home.sign_in()
    assert home.card()["courses"][1]["goes"] is None and [one["source"] for one in home.due() if one["title"] == "Problem set 9"] == ["canvas", "gradescope"]
    home.here.mark("gradescope:math240:problem set 10", True)
    done = home.here.goes("gradescope", "102", "  Math for   engineers ", "canvas")
    assert done["ok"] is True and home.card()["courses"][1]["goes"] == {"course": "Math for engineers", "of": "canvas", "auto": False}
    (one,) = [one for one in home.due() if one["title"] == "Problem set 9"]  # now one course, so one row
    assert one["source"] == "canvas" and one["also"] == ["Gradescope"] and one["state"] == NOT_HANDED_IN
    ten = next(one for one in home.due() if one["title"] == "Problem set 10")
    assert ten["id"] == "gradescope:math240:problem set 10" and ten["course"] == "Math for engineers" and ten["of"] == "canvas" and ten["ticked"] is True  # the tick stayed
    assert json.loads(home.on_disk())["connections"]["gradescope"]["goes"] == {"102": {"course": "Math for engineers", "of": "canvas"}}
    home.later()
    home.here.check()
    assert home.card()["courses"][1]["goes"]["course"] == "Math for engineers"  # kept across a check
    home.here.goes("gradescope", "102")  # a course of its own, by the user's word
    assert home.card()["courses"][1]["goes"] == {"course": "", "of": "", "auto": False} and len([one for one in home.due() if one["title"] == "Problem set 9"]) == 2
    assert home.here.goes("gradescope", "9999", "Anything", "canvas")["ok"] is False and home.here.goes("canvas", "102", "x")["why"] == NOT_KNOWN and home.here.goes("nowhere", "1")["ok"] is False
    home.here.goes("gradescope", "102", "Math for engineers", "gradescope")  # a place is never its own other place
    assert home.card()["courses"][1]["goes"] == {"course": "Math for engineers", "of": "", "auto": False}


def test_a_choice_for_a_course_gradescope_no_longer_lists_goes_with_it(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Essay", 3, course="Biology")))
    home.sign_in()
    home.here.goes("gradescope", "101", "Biology", "canvas")
    home.site.terms = [("Fall 2026", [("102", "MATH 240", "Linear Algebra")])]
    home.later()
    home.here.check()
    assert json.loads(home.on_disk())["connections"]["gradescope"]["goes"] == {} and [course["id"] for course in home.card()["courses"]] == ["102"]


# ---------------------------------------------------------------- the two ways, one at a time


def test_a_pasted_list_takes_the_checks_place_said_first_and_the_sign_in_is_forgotten(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    pasted = "Lab report 3\tNo Submission\tDec 12 at 9:00AM\tDec 19 at 11:59PM"
    preview = home.here.paste("gradescope", "BIO 201", pasted)
    assert preview["ok"] is True and preview["ends"] == "Check it for me" and home.card()["way"] == "check" and "gradescope:session" in home.keys.held  # read only: nothing changed
    kept = home.here.paste("gradescope", "BIO 201", pasted, keep=True)
    state = home.card()
    assert kept["ok"] is True and state["way"] == "paste" and state["pasted"] is True and state["window"] is False and state["courses"] == [] and state["count"] == 1
    assert home.keys.held == {} and SESSION not in home.on_disk() and [one["title"] for one in home.due()] == ["Lab report 3"]
    before = len(home.site.asked)
    home.later()
    home.here.check(asked=True)
    assert len(home.site.asked) == before  # a pasted list reaches nothing
    assert home.here.paste("gradescope", "BIO 201", pasted)["ends"] == ""


def test_signing_in_takes_the_pasted_lists_place_once_it_has_worked(tmp_path):
    home = Home(tmp_path)
    home.here.paste("gradescope", "BIO 201", "Lab report 3\tNo Submission\tDec 12 at 9:00AM\tDec 19 at 11:59PM\nOld worksheet\tSubmitted\tDec 1\tDec 20 at 5:00PM", keep=True)
    home.here.mark("gradescope:bio201:lab report 3", True)
    home.here.connect("gradescope", "check", {"agreed": True})
    assert home.card()["way"] == "paste" and home.card()["count"] == 2  # as it was, while the window waits
    home.windows[0].reaches(f"{BASE}/account", COOKIES)
    state = home.card()
    assert state["way"] == "check" and state["lists"] == [] and state["count"] == 6
    assert next(one for one in home.due() if one["title"] == "Lab report 3")["ticked"] is True  # the same thing by the same id: its tick stayed
    assert "Old worksheet" not in home.on_disk()
    assert all(one["first"] == "" for one in home.due())  # the first check is where it starts: nothing the paste lacked is called new


def test_signing_in_over_a_pasted_list_passes_nothing_of_the_list_off_as_what_the_check_read(tmp_path):
    home = Home(tmp_path)
    home.here.paste("gradescope", "BIO 201", "Lab report 3\tNo Submission\tDec 12 at 9:00AM\tDec 19 at 11:59PM", keep=True)
    home.here.connect("gradescope", "check", {"agreed": True})
    home.site.answers["/courses/101"] = home.site.answers["/courses/102"] = Reply(500, "trouble")  # signed in, and then the first check can't read a page
    home.windows[0].reaches(f"{BASE}/account", COOKIES)
    state = home.card()
    assert state["way"] == "check" and state["error"] == gradescope.TROUBLED.format(code=500)
    assert state["count"] == 0 and state["checked"] == "" and home.due() == []  # not the pasted list as the check's, nor its time as "last checked"


def test_a_place_that_tells_news_without_courses_of_its_own_starts_at_its_first_read_too(tmp_path, monkeypatch):
    place = CATALOG["gradescope"]
    monkeypatch.setitem(CATALOG, "gradescope", replace(place, read=lambda *given: place.read(*given)["items"]))  # a plain list, as a place with no courses hands back
    home = Home(tmp_path)
    home.sign_in()
    assert home.card()["count"] == 6 and all(one["first"] == "" for one in home.due())  # the first read is where it starts
    home.site.pages["/courses/102"] = course_page(*MATH, row("Problem set 11", stamp(9)))
    home.later()
    home.here.check()
    assert {one["title"]: one["first"] for one in home.due() if one["first"]} == {"Problem set 11": moment(home.now)}


def test_signing_out_forgets_the_sign_in_and_what_was_read(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.here.mark("gradescope:bio201:lab report 3", True)
    home.here.disconnect("gradescope")
    assert home.keys.held == {} and home.card()["connected"] is False and home.due() == [] and "gradescope" not in home.on_disk()
    before = len(home.site.asked)
    home.here.check(asked=True)
    assert len(home.site.asked) == before  # and nothing at Gradescope was asked to end anything: every request there is a GET


# ---------------------------------------------------------------- what is kept, and a file changed by hand


def test_a_sign_in_longer_than_one_entry_of_the_password_store_is_kept_in_several():
    class Store(KeyringBackend):
        priority = 1

        def __init__(self):
            self.held = {}

        def get_password(self, service, username):
            return self.held.get((service, username))

        def set_password(self, service, username, password):
            assert len(password) <= 1280  # what Windows' own store takes
            self.held[(service, username)] = password

        def delete_password(self, service, username):
            if (service, username) not in self.held:
                raise keyring.errors.PasswordDeleteError("nothing there")
            del self.held[(service, username)]

    before, store = keyring.get_keyring(), Store()
    keyring.set_keyring(store)
    try:
        keys, long = PasswordStore(), "s" * (PART_CHARS * 2 + 345)
        keys.set("gradescope:session", long)
        assert keys.get("gradescope:session") == long
        assert store.held[(KEY_STORE, "gradescope:session")] == f"{PARTS}3" and sorted(len(value) for value in store.held.values()) == [len(PARTS) + 1, 345, PART_CHARS, PART_CHARS]
        keys.set("gradescope:session", "short now")  # a shorter one takes its place, and no part of the old one is left
        assert store.held == {(KEY_STORE, "gradescope:session"): "short now"} and keys.get("gradescope:session") == "short now"
        keys.set("gradescope:session", long)
        del store.held[(KEY_STORE, "gradescope:session#2")]
        assert keys.get("gradescope:session") == ""  # with a part gone there is no sign-in: never half of one
        keys.forget("gradescope:session")
        assert store.held == {}
        keys.set("x", f"{PARTS}2")  # a secret that happens to read like the count is kept in parts too, and comes back whole
        assert keys.get("x") == f"{PARTS}2"
        with pytest.raises(ValueError):
            keys.set("y", "z" * (PART_CHARS * 40))
    finally:
        keyring.set_keyring(before)


def test_a_file_changed_by_hand_never_stops_the_window(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    kept = json.loads(home.on_disk())
    kept["connections"]["gradescope"].update({"courses": [{"id": "101", "name": "BIO 201", "full": 5, "term": None, "left": "many", "unread": "yes"}, {"id": 7, "name": "x"}, "junk", {"id": "9", "name": ""}],
                                              "goes": {"101": {"course": 5, "of": ["canvas"]}, "102": "junk", 3: {}}, "agreed": ["x"], "out": "yes"})
    kept["connections"]["gradescope"]["items"][0].update({"own": 101, "first": "x"})
    kept["connections"]["gradescope"]["items"][1]["first"] = ["yesterday"]
    home.path.write_text(json.dumps(kept), encoding="utf-8")
    again = Connections(home.path, home.keys, home.site.get, lambda: NOW, opener=home.opener)
    state = next(one for one in again.listing()["connections"] if one["key"] == "gradescope")["state"]
    assert state["courses"] == [{"id": "101", "name": "BIO 201", "full": "", "term": "", "unread": False, "left": 0, "count": state["courses"][0]["count"], "goes": {"course": "", "of": "", "auto": False}}]
    assert len(again.listing()["due"]["items"]) == 4  # the two it couldn't make sense of are passed over
    assert again.sign_in("gradescope")["ok"] is True  # and a sign-in again still opens, what it agreed to being unreadable


def test_other_folders_keep_what_they_were_no_new_field_where_nothing_was_chosen(tmp_path):
    home = Home(tmp_path)
    home.here.paste("gradescope", "BIO 201", "Lab report 3\tNo Submission\tDec 12 at 9:00AM\tDec 19 at 11:59PM", keep=True)
    kept = json.loads(home.on_disk())["connections"]["gradescope"]
    assert set(kept) == {"way", "values", "since", "found", "checked", "error", "items", "lists"}  # a pasted place's file is as it always was


# ---------------------------------------------------------------- a practice run, the app's side and the window


def test_a_practice_run_signs_in_at_once_to_a_made_up_gradescope_and_keeps_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    here = Connections(practice=True)
    assert here.connect("gradescope", "check", {}) == {"ok": False, "why": AGREE_FIRST}  # agreed to first, in a practice run too
    done = here.connect("gradescope", "check", {"agreed": True})
    assert done["ok"] is True and done["found"] == "3 courses" and "waiting" not in done
    state = next(one for one in done["listing"]["connections"] if one["key"] == "gradescope")["state"]
    assert state["connected"] is True and [course["name"] for course in state["courses"]] == ["BIO 201", "MATH 240", "CHEM 142"] and state["count"] == 9  # what it lists with a date: the exams with none are told apart
    # The course of the term before is kept under its term, off this term's lists (23 December 2026).
    due = done["listing"]["due"]
    assert [(term["current"], term["past"]) for term in due["terms"]] == [(True, False), (False, True)] and "CHEM 142" not in {one["course"] for one in [*due["items"], *due["undated"]]}
    assert {one["title"] for one in due["rest"] if one.get("past")} == {"Problem set 6", "Lab safety quiz", "Extra credit reflection", "Final"}
    assert list(tmp_path.iterdir()) == [] and isinstance(here._keys, MemoryKeys)
    assert {one["state"] for one in done["listing"]["due"]["items"]} == {HANDED_IN, NOT_HANDED_IN}
    # A made-up grade and a made-up exam with no date, so a practice run shows both. Only a practice run tells a grade as
    # just posted at its first read: it is there to show what one looks like (a real place's first read tells none).
    graded = [one for one in done["listing"]["due"]["items"] if one.get("graded")]
    assert [one["title"] for one in graded] == ["Problem set 8"] and graded[0]["posted"].startswith("20")
    assert [(one["title"], one["due"], one["sort"], one.get("graded"), one["posted"] == graded[0]["posted"]) for one in done["listing"]["due"]["undated"]] == [("Midterm 1", "", "exam", True, True)] * 2 + [("Midterm 2", "", "exam", True, True)]  # one course's, then the other's two


def test_the_apps_side_never_hands_the_page_the_sign_ins_address(tmp_path):
    from concierge.ui.workspace import Bridge
    from concierge.ui.workspace.saved import SavedWorkspace

    home = Home(tmp_path)
    opened = []
    bridge = Bridge(SavedWorkspace(None), connections=home.here)
    bridge.open_link = lambda address: opened.append(address) or True
    done = bridge.connect("gradescope", "check", {"agreed": True})
    assert done["waiting"] is True and done["window"] is True and "open" not in done and "opened" not in done and opened == []  # no browser: the window is Noir's own
    assert "login" not in json.dumps(done) and home.windows[0].address.endswith("/login")
    assert "open" not in bridge.sign_in_place("gradescope") and opened == []
    home.windows[0].reaches(f"{BASE}/account", COOKIES)
    assert bridge.match_course("gradescope", "102", "Algebra", "")["ok"] is True
    before = len(home.site.asked)
    home.site.session = "ended"
    bridge.check_connections()
    bridge.check_connections()
    bridge.check_connections(True)  # every place read again, pressed for somewhere else
    bridge.check_connections(True, "canvas")
    assert len(home.site.asked) == before + 1  # as the window opens, a place that wants a sign-in is left alone
    bridge.check_connections(True, "gradescope")
    assert len(home.site.asked) == before + 2  # pressed for, it is tried


class Events:
    def __init__(self):
        self.loaded, self.closed = [], []

    def __iadd__(self, run):  # pragma: no cover - not used: each event is its own list
        return self


class Hears(list):
    def __iadd__(self, run):
        self.append(run)
        return self


def test_the_sign_in_window_is_the_places_own_page_with_its_address_in_the_title_and_none_of_the_apps_side(monkeypatch):
    from concierge.ui import workspace

    made = []

    class Made:
        def __init__(self, title, url, **more):
            self.title, self.url, self.more, self.cleared, self.destroyed, self.shown = title, url, more, 0, 0, 0
            self.events = types.SimpleNamespace(loaded=Hears(), closed=Hears())

        def get_current_url(self):
            return self.url

        def set_title(self, title):
            self.title = title

        def get_cookies(self):
            jar = SimpleCookie()
            jar["_gradescope_session"] = SESSION
            jar["_gradescope_session"]["domain"] = "www.gradescope.com"
            jar["_gradescope_session"]["httponly"] = True
            return [jar]

        def clear_cookies(self):
            self.cleared += 1

        def destroy(self):
            self.destroyed += 1

        def restore(self):
            self.shown += 1

        def show(self):
            self.shown += 1

    def create_window(title, url, **more):
        made.append(Made(title, url, **more))
        return made[-1]

    monkeypatch.setitem(sys.modules, "webview", types.SimpleNamespace(create_window=create_window, screens=[types.SimpleNamespace(x=0, y=0, width=1600, height=900, frame=None)]))
    pages, closed = [], []
    handle = workspace.sign_in_window("Gradescope", f"{BASE}/login", lambda url, cookies: pages.append((url, cookies())), lambda: closed.append(True))
    (window,) = made
    assert window.title == "Gradescope's own page · https://www.gradescope.com/login" and window.url == f"{BASE}/login"
    assert "js_api" not in window.more and set(window.more) == {"width", "height", "x", "y", "min_size", "text_select"}  # nothing of the app's side is the page's to call
    window.url = f"{BASE}/account?next=x#top"
    window.events.loaded[0]()
    assert window.title == "Gradescope's own page · https://www.gradescope.com/account"  # where it is, and nothing that was asked of it
    assert pages == [(f"{BASE}/account?next=x#top", [{"name": "_gradescope_session", "value": SESSION, "domain": "www.gradescope.com"}])]
    window.events.closed[0]()
    assert closed == [True]
    handle.show()
    assert window.shown == 2
    handle.close()
    for _ in range(100):
        if window.destroyed:
            break
        connections.threading.Event().wait(0.02)
    assert window.cleared == 1 and window.destroyed == 1  # nothing of the sign-in stays in the window's own keeping
    assert workspace.shown_address("https://idp.school.example/a/very/long/path/" + "x" * 200).startswith("https://idp.school.example/a/very/long/path/") and len(workspace.shown_address("https://a.example/" + "x" * 200)) == workspace.MAX_SHOWN_ADDRESS
    assert workspace.shown_address("") == "" and workspace.shown_address("about:blank") == ""


# ---------------------------------------------------------------- what an independent review found (21 December 2026)


class Slow(Site):
    """A made-up Gradescope whose answer to one page waits until the test lets it go, so something can happen while a check is under way."""

    def __init__(self, at: str = "/courses/102"):
        super().__init__()
        self.at, self.reached, self.go = at, threading.Event(), threading.Event()

    def get(self, url, headers=None, params=None):
        if urlsplit(url).path == self.at and not self.go.is_set():
            self.reached.set()
            assert self.go.wait(10)
        return super().get(url, headers, params)


def during_a_check(home, act) -> None:
    """Start a check that the user asked for, do something while Gradescope is still answering, and let the check end."""
    checking = threading.Thread(target=lambda: home.here.check("gradescope", asked=True), daemon=True)
    checking.start()
    assert home.site.reached.wait(10)
    act()
    home.site.go.set()
    checking.join(10)
    assert not checking.is_alive()


def test_a_sign_in_gradescope_changes_during_a_check_is_not_kept_once_the_user_has_signed_out(tmp_path):
    home = Home(tmp_path, site=Slow())
    home.site.go.set()
    home.sign_in()
    home.site.go.clear(), home.site.reached.clear()
    home.site.fresh, home.site.also = {"_gradescope_session": "a-newer-session"}, {"a-newer-session"}  # changed as it answers
    during_a_check(home, lambda: home.here.disconnect("gradescope"))
    assert home.keys.held == {} and home.card()["connected"] is False and "gradescope" not in home.on_disk()


def test_nor_once_a_pasted_list_has_taken_the_checks_place(tmp_path):
    home = Home(tmp_path, site=Slow())
    home.site.go.set()
    home.sign_in()
    home.site.go.clear(), home.site.reached.clear()
    home.site.fresh, home.site.also = {"_gradescope_session": "a-newer-session"}, {"a-newer-session"}
    during_a_check(home, lambda: home.here.paste("gradescope", "BIO 201", "Lab report 3\tNo Submission\tDec 12 at 9:00AM\tDec 19 at 11:59PM", keep=True))
    assert home.keys.held == {} and home.card()["way"] == "paste"


class SlowForTheOld(Site):
    """A made-up Gradescope that answers a sign-in that has ended only when the test lets it: with its sign-in page, and a cookie of nobody's."""

    def __init__(self):
        super().__init__()
        self.old, self.reached, self.go = None, threading.Event(), threading.Event()

    def get(self, url, headers=None, params=None):
        if self.old and f"_gradescope_session={self.old}" in (headers or {}).get("Cookie", ""):
            self.asked.append((url, dict(headers or {})))
            self.reached.set()
            assert self.go.wait(10)
            return Reply(302, "", {"Location": "/login"}, cookies={"_gradescope_session": "an-anonymous-one"})
        return super().get(url, headers, params)


def test_a_check_begun_with_the_old_sign_in_changes_nothing_of_a_sign_in_made_meanwhile(tmp_path):
    home = Home(tmp_path, site=SlowForTheOld())
    home.sign_in()
    home.site.session, home.site.old = "the-new-session", SESSION  # the old sign-in has ended at Gradescope
    checking = threading.Thread(target=lambda: home.here.check("gradescope", asked=True), daemon=True)
    checking.start()
    assert home.site.reached.wait(10)  # a check with the old sign-in is under way

    def signs_in_again():
        assert home.here.sign_in("gradescope")["ok"] is True
        home.windows[-1].reaches(f"{BASE}/account", [{"name": "_gradescope_session", "value": "the-new-session", "domain": "www.gradescope.com"}])

    signing = threading.Thread(target=signs_in_again, daemon=True)
    signing.start()
    for _ in range(200):  # the new sign-in is kept; its own first check waits for the one under way
        if "the-new-session" in home.keys.held.get("gradescope:session", ""):
            break
        time.sleep(0.02)
    assert "the-new-session" in home.keys.held.get("gradescope:session", "")
    home.site.go.set()
    checking.join(10), signing.join(10)
    assert not checking.is_alive() and not signing.is_alive()
    state = home.card()
    assert json.loads(home.keys.held["gradescope:session"]) == {"_gradescope_session": "the-new-session"}
    assert state["out"] is False and state["error"] == "" and state["count"] == 6


@pytest.mark.parametrize("typed", ["https://evil.example\\.gradescope.com", "https://evil.example\\@www.gradescope.com", "https://www.gradescope.com\\.evil.example", "https://www.gradescope.com\t.evil.example",
                                   "https://www.gradescope.com%2f.evil.example", "https://www.grade scope.com", "https://www.gradescope.com.", "https://-.gradescope.com", "https://[::1]"])
def test_an_address_two_readers_could_take_two_ways_is_no_address(typed):
    with pytest.raises(ConnectionProblem) as told:
        gradescope.address_of(typed)
    assert str(told.value) == gradescope.NOT_AN_ADDRESS


def test_such_an_address_in_a_file_changed_by_hand_is_never_asked_anything(tmp_path):
    asked = []
    state = {"gradescope": {"way": "check", "values": {"address": "https://evil.example\\.gradescope.com"}, "since": moment(NOW), "found": "", "checked": "", "error": "", "items": []}}
    home = Home(tmp_path, state=state)
    home.keys.set("gradescope:session", json.dumps({"_gradescope_session": SESSION}))
    home.here._get = lambda url, headers=None, params=None: asked.append(url)
    home.here.check("gradescope", asked=True)
    assert asked == [] and home.card()["error"] == gradescope.NOT_AN_ADDRESS


def test_ticks_on_a_pasted_list_filed_under_the_course_sites_name_stay_when_the_check_takes_its_place(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Midterm", 4, course="BIO 201A: Introductory Biology")))
    home.site.terms = [("Fall 2026", [("101", "BIO 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra")])]
    pasted = f"Lab report 3\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(-2)}\nPre-lab questions 4\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(1, 17, 0)}"
    assert home.here.paste("gradescope", "BIO 201A: Introductory Biology", pasted, of="canvas", keep=True)["ok"] is True
    ticked = [one["id"] for one in home.due() if one["title"] == "Lab report 3"]
    assert ticked and not ticked[0].startswith("gradescope:bio201:")  # filed under the course site's name, as the sheet offers first
    home.here.mark(ticked[0], True)
    home.sign_in()
    now = {one["title"]: one for one in home.due()}
    assert now["Lab report 3"]["id"] == "gradescope:bio201:lab report 3" and now["Lab report 3"]["ticked"] is True  # the same thing, under the name Gradescope gives its course
    assert "ticked" not in now["Pre-lab questions 4"] and "was" not in json.loads(home.on_disk())["connections"]["gradescope"]


def test_the_tick_waits_for_the_first_check_that_can_be_read(tmp_path):
    home = Home(tmp_path)
    pasted = f"Lab report 3\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(-2)}"
    home.here.paste("gradescope", "Biology with Dr. Okafor", pasted, keep=True)
    home.here.mark(home.due()[0]["id"], True)
    home.here.connect("gradescope", "check", {"agreed": True})
    home.site.answers["/courses/101"] = home.site.answers["/courses/102"] = Reply(500, "trouble")
    home.windows[0].reaches(f"{BASE}/account", COOKIES)
    assert home.due() == []
    home.site.answers.clear()
    home.later()
    home.here.check()
    assert next(one for one in home.due() if one["title"] == "Lab report 3")["ticked"] is True
    assert all(one["first"] == "" for one in home.due())  # and the first check that could be read is where it starts


def test_ticks_stay_when_a_pasted_list_takes_the_checks_place_under_another_name_for_the_course(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Midterm", 4, course="BIO 201A: Introductory Biology")))
    home.sign_in()
    home.here.goes("gradescope", "101", "BIO 201A: Introductory Biology", "canvas")
    home.here.mark("gradescope:bio201:lab report 3", True)
    pasted = f"Lab report 3\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(-2)}\nPre-lab questions 4\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(1, 17, 0)}"
    assert home.here.paste("gradescope", "BIO 201A: Introductory Biology", pasted, of="canvas", keep=True)["ok"] is True
    now = {one["title"]: one for one in home.due()}
    assert now["Lab report 3"]["ticked"] is True and "ticked" not in now["Pre-lab questions 4"]


def test_a_second_course_of_the_same_short_name_makes_nothing_new_and_drops_no_tick(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.here.mark("gradescope:bio201:lab report 3", True)
    home.site.terms = [("Winter 2027", [("205", "BIO 201", "Introductory Biology II")]), ("Fall 2026", [("101", "BIO 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra")])]
    home.site.pages["/courses/205"] = course_page(row("Syllabus quiz", stamp(12)))
    home.later()
    home.here.check()
    rows = {one["title"]: one for one in home.due()}
    assert rows["Lab report 3"]["id"] != "gradescope:bio201:lab report 3" and rows["Lab report 3"]["ticked"] is True  # its id moved with its course's name; the thing is the same
    assert [title for title, one in rows.items() if one["first"]] == []  # nothing of the first course is news, and the second is read for the first time
    home.site.terms = [("Fall 2026", [("101", "BIO 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra")])]  # and gone again
    home.later()
    home.here.check()
    rows = {one["title"]: one for one in home.due()}
    assert rows["Lab report 3"]["id"] == "gradescope:bio201:lab report 3" and rows["Lab report 3"]["ticked"] is True and not any(one["first"] for one in rows.values())


def test_a_second_assignment_of_a_name_is_the_only_news_and_the_first_keeps_its_tick(tmp_path):
    home = Home(tmp_path)
    home.site.pages["/courses/102"] = course_page(row("Quiz", stamp(1)))
    home.sign_in()
    home.here.mark("gradescope:math240:quiz", True)
    home.site.pages["/courses/102"] = course_page(row("Quiz", stamp(1)), row("Quiz", stamp(8)))
    home.later()
    home.here.check()
    first, second = sorted((one for one in home.due() if one["title"] == "Quiz"), key=lambda one: one["due"])
    assert (first.get("ticked"), first["first"]) == (True, "") and (second.get("ticked"), second["first"]) == (None, moment(home.now))
    seen = second["first"]
    home.site.pages["/courses/102"] = course_page(row("Quiz", stamp(1)), row("Quiz", stamp(10)))  # the second one's date moves
    home.here.mark(second["id"], True)
    home.later()
    home.here.check()
    first, second = sorted((one for one in home.due() if one["title"] == "Quiz"), key=lambda one: one["due"])
    assert (first.get("ticked"), first["first"]) == (True, "") and (second.get("ticked"), second["first"]) == (True, seen)  # the same thing on another day: first seen when it was


def test_a_course_renamed_at_gradescope_makes_nothing_new(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.here.mark("gradescope:bio201:lab report 3", True)
    home.site.terms = [("Fall 2026", [("101", "BIOL 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra")])]
    home.later()
    home.here.check()
    rows = {one["title"]: one for one in home.due()}
    assert rows["Lab report 3"]["id"] == "gradescope:biol201:lab report 3" and rows["Lab report 3"]["ticked"] is True and not any(one["first"] for one in rows.values())


def test_a_signed_in_page_that_lists_no_course_is_said_and_empties_nothing(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.here.mark("gradescope:bio201:lab report 3", True)
    home.site.answers["/account"] = Reply(200, '<html><body><nav><a href="/logout">Log Out</a></nav><h1>We have updated our terms</h1><button>Accept</button></body></html>')
    home.later()
    home.here.check()
    state = home.card()
    assert state["error"] == gradescope.NO_COURSES and state["count"] == 6 and len(state["courses"]) == 2 and home.site.paths()[-1] == "/account"
    assert next(one for one in home.due() if one["title"] == "Lab report 3")["ticked"] is True


def test_signing_in_where_no_course_is_listed_says_so_and_never_nothing_is_due(tmp_path):
    home = Home(tmp_path)
    home.site.terms = []
    state = home.sign_in()
    assert state["connected"] is True and state["error"] == gradescope.NO_COURSES and state["checked"] == "" and state["count"] == 0


def test_a_courses_page_with_nothing_on_it_where_there_were_things_is_not_taken_for_an_empty_course(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.here.mark("gradescope:bio201:lab report 3", True)
    home.site.pages["/courses/101"] = '<html><body><nav><a href="/logout">Log Out</a></nav><h1>Something else</h1></body></html>'
    home.later()
    home.here.check()
    state = home.card()
    bio = next(one for one in state["courses"] if one["id"] == "101")
    assert bio["unread"] is True and bio["count"] == 4 and state["count"] == 6 and state["error"] == ""
    assert next(one for one in home.due() if one["title"] == "Lab report 3")["ticked"] is True
    home.site.pages["/courses/101"] = course_page(row("Lab report 4", stamp(9)))  # a page with rows again is the course's list, whatever went
    home.later()
    home.here.check()
    assert [one["title"] for one in home.due() if one.get("own") == "101"] == ["Lab report 4"] and next(one for one in home.card()["courses"] if one["id"] == "101")["unread"] is False


def test_a_course_that_never_had_anything_is_an_empty_course(tmp_path):
    home = Home(tmp_path, site=with_counts(Site(), c102=0))
    home.site.pages["/courses/102"] = course_page()
    home.sign_in()
    math = next(one for one in home.card()["courses"] if one["id"] == "102")
    assert math["unread"] is False and math["count"] == 0


@pytest.mark.parametrize("trouble, mark", [(Reply(403, "Forbidden"), "stopped"), (Reply(302, "", {"Location": "/login"}), "out")])
def test_left_alone_stays_left_alone_when_the_one_asked_try_fails_another_way(tmp_path, trouble, mark):
    home = Home(tmp_path)
    home.sign_in()
    home.site.answers["/account"] = trouble
    home.later()
    home.here.check()
    assert home.card()[mark] is True
    home.site.answers["/account"] = Reply(429, "slow down")
    home.here.check("gradescope", asked=True)  # the user asks once, and Gradescope is busy
    state = home.card()
    assert state["error"] == gradescope.BUSY and state[mark] is True
    before = len(home.site.asked)
    home.later()
    home.here.check()
    assert len(home.site.asked) == before  # still not asked by itself
    home.site.answers.clear()
    home.here.check("gradescope", asked=True)
    state = home.card()
    assert state["error"] == "" and state["out"] is False and state["stopped"] is False


def test_only_the_place_asked_about_is_tried_when_it_is_left_alone(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Midterm", 4, course="BIO 201")))
    home.sign_in()
    home.site.answers["/account"] = Reply(403, "Forbidden")
    home.later()
    home.here.check()
    before = len(home.site.asked)
    home.here.check(asked=True)  # every place read again, pressed for somewhere else: no one asked about this one
    home.here.check("canvas", asked=True)
    assert len(home.site.asked) == before and home.card()["stopped"] is True
    home.here.check("gradescope", asked=True)
    assert len(home.site.asked) == before + 1


def test_only_the_cookies_that_are_the_sign_in_are_kept_whatever_else_gradescopes_pages_set(tmp_path):
    home = Home(tmp_path)
    others = ["OptanonConsent", "__cf_bm", "cf_clearance", "__hstc", "_clck", "_clsk", "_mkto_trk", "_pk_id.3.1fff", "_uetsid", "apt.uid", "apt.sid", "hubspotutk", "_ga", "_fbp", "AWSALB", "datadome"]
    home.sign_in(COOKIES + [{"name": name, "value": "made-up", "domain": ".gradescope.com"} for name in others])
    assert set(json.loads(home.keys.held["gradescope:session"])) == {"_gradescope_session", "signed_token"}
    sent = {pair.split("=")[0] for _, headers in home.site.asked for pair in headers["Cookie"].split("; ")}
    assert sent == {"_gradescope_session", "signed_token"}  # nor was any other ever sent from here
    home.site.fresh = {"_gradescope_session": "a-newer-session", "cf_clearance": "passed-a-check", "_clck": "x"}
    home.site.also.add("a-newer-session")
    home.later()
    home.here.check()
    assert json.loads(home.keys.held["gradescope:session"]) == {"_gradescope_session": "a-newer-session", "signed_token": "made-up-token"}


NOT_THE_SIGN_IN = ["gs_login_token", "ai_session", "rl_session", "ab.storage.sessionId.7f", "_parsely_session", "rbzsessionid", "fp_token_7c6a", "_gd_session", "ad_session_id", "tracking_token",
                   "xsrf_token", "aws-waf-token", "cf_clearance", "cf_chl_session", "__cf_bm", "datadome_session", "_px3_token", "ak_bmsc_session", "incap_ses_token", "captcha_session",
                   "challenge_token", "human_token", "recaptcha_token", "turnstile_token", "reese84_token", "_abck_session", "remember_user_token", "_ga", "AMP_TOKEN"]


@pytest.mark.parametrize("name", NOT_THE_SIGN_IN)
def test_only_the_sign_ins_own_cookies_are_ever_tried_whatever_another_one_is_called(tmp_path, name):
    # A tracker's, a page's own token, one that says a check for a person was passed: by a name nobody can tell them
    # from a part of the sign-in, so none is tried, even where the sign-in's own are not taken without it.
    class Needs(Site):
        def get(self, url, headers=None, params=None):
            if f"{name}=the-other-one" not in (headers or {}).get("Cookie", ""):
                self.asked.append((url, dict(headers or {})))
                return Reply(302, "", {"Location": "/login"})
            return super().get(url, headers, params)

    other = [{"name": name, "value": "the-other-one", "domain": ".gradescope.com"}]
    home = Home(tmp_path, site=Needs())
    state = home.sign_in(COOKIES + other)
    assert state["connected"] is False and state["signing"]["why"] == NOT_TAKEN.format(name="Gradescope") and "gradescope:session" not in home.keys.held
    assert [(urlsplit(url).path, asked["Cookie"]) for url, asked in home.site.asked] == [("/account", f"_gradescope_session={SESSION}; signed_token=made-up-token")]  # asked once
    (tmp_path / "taken").mkdir()
    taken = Home(tmp_path / "taken")
    assert taken.sign_in(COOKIES + other)["connected"] is True and set(json.loads(taken.keys.held["gradescope:session"])) == {"_gradescope_session", "signed_token"}
    assert not any("the-other-one" in asked.get("Cookie", "") for _, asked in taken.site.asked)


def test_a_kept_sign_in_with_anything_else_in_it_is_asked_with_the_sign_in_alone(tmp_path):
    site = Site()
    held = json.dumps({"_gradescope_session": SESSION, "ad_session_id": "x", "cf_clearance": "passed"})
    gradescope.read("check", {"address": BASE, "session": held}, NOW, site.get, Reach(values={}, now=NOW, door=site.get))
    assert {asked["Cookie"] for _, asked in site.asked} == {f"_gradescope_session={SESSION}"}


def test_a_redirect_to_another_page_of_gradescopes_is_not_followed(tmp_path):
    site = Site()
    site.answers["/courses/101"] = Reply(302, "", {"Location": "/courses/101/assignments/5/submissions/900"})
    site.answers["/courses/102"] = Reply(301, "", {"Location": "/courses/102/"})  # the same page, written another way
    site.pages["/courses/102/"] = site.pages["/courses/102"]
    found = reading(site)
    assert site.paths() == ["/account", "/courses/101", "/courses/102", "/courses/102/"]  # no submission was ever asked for
    assert [(one["id"], one.get("unread", False)) for one in found["courses"]] == [("101", True), ("102", False)]
    site.answers["/account"] = Reply(302, "", {"Location": "/courses/101"})
    with pytest.raises(ConnectionProblem) as told:
        reading(site)
    assert str(told.value) == gradescope.NOT_AS_EXPECTED and not isinstance(told.value, (SignedOut, TurnedAway))


@pytest.mark.parametrize("text", ["1969-12-31 00:00:00", "1970-01-01 00:00:00", "1900-01-01 00:00:00", "0001-01-01 00:00:00", "9999-12-31 23:59:59"])
def test_a_moment_no_clock_can_place_is_no_due_date_and_stops_nothing(text):
    assert gradescope._stamp(text, NOW) is None
    found = gradescope.assignments_in(course_page(row("Odd one", text), row("Problem set 9", stamp(0))), NOW)
    assert [name for name, _, _ in found["rows"]] == ["Problem set 9"] and found["left"] == 1


@pytest.mark.parametrize("address", ["https://[", "http://[::1", 7, ["https://www.gradescope.com"], None])
def test_an_address_in_the_file_that_is_no_address_stops_no_listing(tmp_path, address):
    state = {"gradescope": {"way": "check", "values": {"address": address}, "since": moment(NOW), "found": "", "checked": "", "error": "", "items": []},
             "canvas": {"way": "feed", "values": {"address": address}, "since": moment(NOW), "found": "", "checked": "", "error": "", "items": []}}
    home = Home(tmp_path, state=state)
    listing = home.here.listing()
    assert [one["key"] for one in listing["connections"]] == ["canvas", "panopto", "gradescope"]
    home.here.check(asked=True)
    assert home.here.listing()["due"]["items"] == []


def test_the_windows_title_says_whose_page_it_is_only_on_that_places_own_pages(monkeypatch):
    from concierge.ui import workspace

    made = []

    class Made:
        def __init__(self, title, url, **more):
            self.title, self.url, self.events = title, url, types.SimpleNamespace(loaded=Hears(), closed=Hears())

        def get_current_url(self):
            return self.url

        def set_title(self, title):
            self.title = title

        def get_cookies(self):
            return []

    monkeypatch.setitem(sys.modules, "webview", types.SimpleNamespace(create_window=lambda title, url, **more: made.append(Made(title, url, **more)) or made[-1],
                                                                      screens=[types.SimpleNamespace(x=0, y=0, width=1600, height=900, frame=None)]))
    workspace.sign_in_window("Gradescope", "https://www.gradescope.com/login", lambda url, cookies: None, lambda: None)
    (window,) = made
    assert window.title == "Gradescope's own page · https://www.gradescope.com/login"
    window.url = "https://idp.school.example/sso/login?next=x"
    window.events.loaded[0]()
    assert window.title == "Signing in to Gradescope · now on https://idp.school.example/sso/login"  # a school's own sign-in is not called Gradescope's page
    window.url = "https://www.gradescope.com.account.secure.sign-in.session.verify.student.portal.id.another-site-altogether.example/login"
    window.events.loaded[0]()
    assert "own page" not in window.title and "another-site-altogether.example" in window.title  # the end of a long name is the site: never the part cut off
    window.url = "https://www.gradescope.com/account"
    window.events.loaded[0]()
    assert window.title == "Gradescope's own page · https://www.gradescope.com/account"


def test_the_sign_in_window_goes_when_noirs_own_window_closes():
    from concierge.ui import workspace

    text = (Path(workspace.__file__)).read_text(encoding="utf-8")
    main = text[text.index("def main("):]
    assert "window.events.closed += bridge._connections.stop" in main  # else the program went on with only Gradescope's page, and Noir couldn't be opened again


def test_what_a_sign_in_page_hands_out_is_never_kept_in_the_sign_ins_place(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.site.answers["/account"] = Reply(302, "", {"Location": "/login"}, cookies={"_gradescope_session": "nobodys"})  # for a moment Gradescope takes nobody
    home.later()
    home.here.check()
    assert home.card()["out"] is True and json.loads(home.keys.held["gradescope:session"])["_gradescope_session"] == SESSION
    home.site.answers.clear()
    home.here.check("gradescope", asked=True)
    assert home.card()["out"] is False and home.card()["error"] == ""  # the sign-in Noir kept was still the one


def test_turned_away_and_then_shown_the_sign_in_page_it_needs_a_sign_in_and_is_no_longer_called_stopped(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.site.answers["/account"] = Reply(403, "Forbidden")
    home.later()
    home.here.check()
    home.site.answers["/account"] = Reply(302, "", {"Location": "/login"})
    home.here.check("gradescope", asked=True)
    state = home.card()
    assert state["out"] is True and state["stopped"] is False and state["error"] == gradescope.SIGN_IN_AGAIN


def test_a_course_whose_page_now_lists_only_names_with_no_due_date_was_read(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.site.pages["/courses/102"] = course_page(row("Problem set 12", None))
    home.later()
    home.here.check()
    math = next(one for one in home.card()["courses"] if one["id"] == "102")
    assert math["unread"] is False and math["count"] == 0 and math["left"] == 1  # a page with rows is the course's list: what it no longer dates is gone


def test_a_tick_from_a_pasted_list_is_never_guessed_between_two_things_nor_put_on_another_day(tmp_path):
    home = Home(tmp_path)
    home.site.pages["/courses/101"] = course_page(row("Homework 1", stamp(-2)), row("Essay", stamp(5)))
    home.site.pages["/courses/102"] = course_page(row("Homework 1", stamp(-2)))
    pasted = f"Homework 1\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(-2)}\nEssay\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(4)}"
    home.here.paste("gradescope", "My Tuesday class", pasted, keep=True)
    for one in home.due():
        home.here.mark(one["id"], True)
    home.sign_in()
    assert [one["title"] for one in home.due() if one.get("ticked")] == []  # two courses have a Homework 1 due then, and the Essay is due another day


def test_only_a_pasted_thing_is_followed_by_its_name_and_due_alone():
    from concierge.connections import _followed

    gone, came = on_canvas("Quiz 3", 2, ident="feed:one"), on_canvas("Quiz 3 retake", 2, ident="feed:other")
    assert _followed([gone], [came]) == {}  # a course site's ids are its own: one thing gone and another come at the same hour are two things
    pasted = {**gone, "pasted": moment(NOW)}
    assert _followed([pasted], [came]) == {came["id"]: pasted}
    assert _followed([pasted], [came, on_canvas("Quiz 3", 2, ident="feed:third")]) == {}  # never a guess between two


def test_a_thing_gone_from_one_course_is_not_taken_for_one_that_came_in_another(tmp_path):
    home = Home(tmp_path)
    home.site.pages["/courses/101"] = course_page(row("Homework 1", stamp(4)), row("Essay", stamp(5)))
    home.sign_in()
    (old,) = [one for one in home.due() if one["title"] == "Homework 1"]
    home.here.mark(old["id"], True)
    # At one check the first course's is taken down and the other course posts one of the same name, due at the same moment.
    home.site.pages["/courses/101"] = course_page(row("Essay", stamp(5)))
    home.site.pages["/courses/102"] = course_page(*MATH, row("Homework 1", stamp(4)))
    home.later()
    home.here.check()
    (new,) = [one for one in home.due() if one["title"] == "Homework 1"]
    assert new["id"] != old["id"] and not new.get("ticked") and new["first"] == moment(home.now)  # another course's: new, and nobody ticked it


# ---------------------------------------------------------------- what a second review found in those fixes (21 December 2026)


def with_counts(site: Site, **counts) -> Site:
    """The same made-up Gradescope, each course's box saying how many assignments it has (None: its box says nothing)."""
    site.terms = [(term, [(*one[:3], counts.get(f"c{one[0]}", 3)) for one in boxes]) for term, boxes in site.terms]
    return site


SOMETHING_ELSE = '<html><body><nav><a href="/logout">Log Out</a></nav><h1>Before you go on</h1><p>Please read the new terms.</p></body></html>'
ODD_ROWS = ('<html><body><nav><a href="/logout">Log Out</a></nav><table id="assignments-student-table"><thead><tr><th>Name</th><th>Status</th></tr></thead>'
            '<tbody><tr><td>Homework 1</td><td>No Submission</td><td>a date in some new place</td></tr></tbody></table></body></html>')


def test_when_no_courses_page_can_be_read_it_is_said_and_the_last_check_stands(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    first = home.card()
    home.site.pages["/courses/101"] = home.site.pages["/courses/102"] = SOMETHING_ELSE  # signed in, and every course's page is something else
    for _ in range(3):
        home.later()
        home.here.check()
    state = home.card()
    assert state["error"] == gradescope.NOT_AS_EXPECTED and state["checked"] == first["checked"] and state["count"] == 6  # never a quiet, fresh "nothing new"
    assert next(one for one in home.here.listing()["due"]["sources"] if one["key"] == "gradescope")["error"] == gradescope.NOT_AS_EXPECTED


OTHER_TABLE = SOMETHING_ELSE.replace("</body>", '<table class="layout"><tr><th>Terms</th><th>Since</th></tr></table>' + UPLOAD + "</body>")
SHELL = '<html><body><nav><a href="/logout">Log Out</a></nav><div id="assignments-student-table" data-react-class="AssignmentsTable"></div><table id="assignments-student-table"></table></body></html>'


@pytest.mark.parametrize("page, count, unread", [(SOMETHING_ELSE, 3, True), (SOMETHING_ELSE, None, True), (SOMETHING_ELSE, 0, False), (ODD_ROWS, 3, True), (ODD_ROWS, None, True), (ODD_ROWS, 0, True),
                                                 ("EMPTY", 3, True), ("EMPTY", None, False), ("EMPTY", 0, False), (OTHER_TABLE, 3, True), (OTHER_TABLE, None, True), (OTHER_TABLE, 0, False),
                                                 (SHELL, 3, True), (SHELL, 0, False)])
def test_a_page_nothing_was_read_from_is_an_empty_course_only_where_gradescope_itself_says_so(tmp_path, page, count, unread):
    # Where the course's box says how many assignments it has, that decides: none is an empty course, and some with
    # nothing read is a page that couldn't be read (a list filled in by a script, a page shown in its place). Where the
    # box says nothing, only the course's own list with no row in it is an empty course. Rows of that list Noir can't
    # read are never "nothing", and no other table on the page counts for anything.
    home = Home(tmp_path, site=with_counts(Site(), c102=count))
    home.site.pages["/courses/102"] = course_page() if page == "EMPTY" else page
    home.sign_in()
    math = next(one for one in home.card()["courses"] if one["id"] == "102")
    assert math["unread"] is unread and math["count"] == 0 and home.card()["error"] == ""


def test_a_course_whose_assignments_were_all_taken_down_lists_none(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.here.mark("gradescope:math240:problem set 9", True)
    home.site.pages["/courses/102"] = course_page()  # its own list, with nothing left on it, and its box says so
    with_counts(home.site, c102=0)
    home.later()
    home.here.check()
    math = next(one for one in home.card()["courses"] if one["id"] == "102")
    assert math["unread"] is False and math["count"] == 0 and [one["title"] for one in home.due() if one.get("own") == "102"] == []
    home.site.pages["/courses/102"] = course_page(row("Problem set 9", stamp(9)))  # put up again a week later under the same name, for another day: another thing, and not done
    with_counts(home.site, c102=1)
    home.later()
    home.here.check()
    back = next(one for one in home.due() if one["title"] == "Problem set 9")
    assert not back.get("ticked") and "gradescope:math240:problem set 9" not in json.loads(home.on_disk()).get("marks", {}).get("done", {})


def test_ticks_on_every_course_stay_when_the_lists_are_pasted_one_course_after_another(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    for title in ("Lab report 3", "Problem set 9", "Problem set 10"):
        home.here.mark(next(one for one in home.due() if one["title"] == title)["id"], True)

    def pasted(*rows):
        return "\n".join(f"{name}\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(days)}" for name, days in rows)

    home.here.paste("gradescope", "BIO 201", pasted(("Lab report 3", -2)), keep=True)  # the check ends here, and only this course is listed yet
    assert home.card()["way"] == "paste" and [one["title"] for one in home.due() if one.get("ticked")] == ["Lab report 3"]
    home.here.paste("gradescope", "MATH 240", pasted(("Problem set 9", 0), ("Problem set 10", 7)), keep=True)
    assert sorted(one["title"] for one in home.due() if one.get("ticked")) == ["Lab report 3", "Problem set 10", "Problem set 9"]
    assert "was" not in json.loads(home.on_disk())["connections"]["gradescope"]  # nothing is kept aside once each has its thing


def pasted_then_signed_in(tmp_path, first):
    """A list pasted under the user's own name for the course, one thing ticked, then a sign-in whose first check goes as
    `first` sets it up. Under another name the thing's id is another, so only what was kept aside can carry its tick."""
    home = Home(tmp_path)
    home.site.pages["/courses/101"] = course_page(row("Lab report 3", stamp(4)), row("Essay", stamp(6)))
    home.here.paste("gradescope", "My Tuesday class", f"Lab report 3\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(4)}", keep=True)
    home.here.mark(home.due()[0]["id"], True)
    first(home)
    home.here.connect("gradescope", "check", {"agreed": True})
    home.windows[-1].reaches(f"{BASE}/account", COOKIES)
    return home


def ticked(home) -> list:
    return sorted((one["title"], one["course"]) for one in home.due() if one.get("ticked"))


def test_a_tick_from_a_pasted_list_waits_for_the_check_that_reads_its_course(tmp_path):
    home = pasted_then_signed_in(tmp_path, lambda home: home.site.answers.__setitem__("/courses/101", Reply(404, "Page not Found")))
    assert home.card()["error"] == "" and ticked(home) == []  # the other course was read, this one's page wasn't
    home.site.answers.clear()
    home.later()
    home.here.check()
    assert ticked(home) == [("Lab report 3", "BIO 201")] and "was" not in json.loads(home.on_disk())["connections"]["gradescope"]


def test_a_tick_from_a_pasted_list_is_not_put_on_another_courses_thing_while_its_own_course_is_unread(tmp_path):
    def first(home):
        home.site.answers["/courses/101"] = Reply(404, "Page not Found")
        home.site.pages["/courses/102"] = course_page(*MATH, row("Lab report 3", stamp(4)))  # the same name, due at the same minute, in another course

    home = pasted_then_signed_in(tmp_path, first)
    assert ticked(home) == []
    home.site.answers.clear()
    home.later()
    home.here.check()
    assert ticked(home) == [] and "was" not in json.loads(home.on_disk())["connections"]["gradescope"]  # two answer to it now: never a guess between them


def test_a_tick_from_a_pasted_list_is_kept_through_a_first_check_that_fails_and_a_sign_in_again(tmp_path):
    home = pasted_then_signed_in(tmp_path, lambda home: home.site.answers.__setitem__("/courses/101", Reply(500, "trouble")))
    assert home.card()["error"] == gradescope.TROUBLED.format(code=500)
    home.site.answers["/account"] = Reply(302, "", {"Location": "/login"})  # then the sign-in ends
    home.later()
    home.here.check()
    assert home.card()["out"] is True
    home.site.answers.clear()
    home.here.connect("gradescope", "check", {"agreed": True})
    home.windows[-1].reaches(f"{BASE}/account", COOKIES)
    assert ticked(home) == [("Lab report 3", "BIO 201")]


def test_what_a_courses_page_hands_out_as_it_sends_noir_to_the_sign_in_is_not_kept(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.site.answers["/courses/102"] = Reply(302, "", {"Location": "/login"}, cookies={"_gradescope_session": "nobodys"})
    home.later()
    home.here.check()
    assert home.card()["out"] is True and json.loads(home.keys.held["gradescope:session"])["_gradescope_session"] == SESSION


@pytest.mark.parametrize("was", [5, True, 1.5, "words", {"a": 1}, [5, "x", None, {"id": 7}]])
def test_things_kept_aside_that_a_file_changed_by_hand_makes_nonsense_of_stop_no_check(tmp_path, was):
    home = Home(tmp_path)
    home.sign_in()
    told = json.loads(home.on_disk())
    told["connections"]["gradescope"]["was"] = was
    home.path.write_text(json.dumps(told), encoding="utf-8")
    again = Home(tmp_path, site=home.site, keys=home.keys)
    again.later()
    again.here.check()
    assert again.card()["error"] == "" and again.card()["count"] == 6 and "was" not in json.loads(again.on_disk())["connections"]["gradescope"]


def test_an_address_no_reader_can_take_is_no_address_and_a_port_is_never_kept_for_gradescopes_own():
    for text in ("https://[", "https://www.gradescope.com\uff0fx", "www.gradescope.com:8443", "https://www.gradescope.com:80"):
        with pytest.raises(ConnectionProblem) as told:
            gradescope.address_of(text)
        assert str(told.value) == gradescope.NOT_AN_ADDRESS, text
    assert gradescope.address_of("www.gradescope.com:443") == "https://www.gradescope.com"  # the usual port is no part of where it is
    assert gradescope.arrived("check", {"address": gradescope.address_of("www.gradescope.com:443")}, "https://www.gradescope.com/account") == "sure"
    assert gradescope.address_of("http://127.0.0.1:8123/login") == "http://127.0.0.1:8123"  # a stand-in on this computer keeps its own


def test_the_windows_title_says_nothing_after_now_on_where_there_is_no_address():
    from concierge.ui import workspace

    for url in ("about:blank", "", None, "data:text/html,hello"):
        assert workspace._title("Gradescope", BASE, url) == "Signing in to Gradescope"


def test_a_tick_waiting_for_its_courses_list_stays_when_another_courses_list_is_taken_away(tmp_path):
    home = Home(tmp_path)
    home.site.terms = [("Fall 2026", [("101", "BIO 201", "Introductory Biology"), ("102", "MATH 240", "Linear Algebra"), ("103", "CHEM 110", "Chemistry")])]
    home.site.pages["/courses/103"] = course_page(row("Titration lab", stamp(3)))
    home.sign_in()
    for title in ("Problem set 9", "Titration lab"):
        home.here.mark(next(one for one in home.due() if one["title"] == title)["id"], True)

    def pasted(name, days):
        return f"{name}\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(days)}"

    home.here.paste("gradescope", "BIO 201", pasted("Lab report 3", -2), keep=True)
    home.here.paste("gradescope", "CHEM 110", pasted("Titration lab", 3), keep=True)
    kept = json.loads(home.on_disk())["connections"]["gradescope"]
    assert [one["title"] for one in kept["was"]] == ["Problem set 9"] and all("ticks" not in one and "ticked" not in one for one in kept["was"])  # as a thing is kept, not as it was listed
    home.here.unpaste("gradescope", "BIO 201")  # one course's list goes: the tick waiting for another course's stays
    home.here.paste("gradescope", "MATH 240", pasted("Problem set 9", 0), keep=True)
    assert sorted(one["title"] for one in home.due() if one.get("ticked")) == ["Problem set 9", "Titration lab"]


@pytest.mark.parametrize("value", ["a b", "x; evil=1", "x\r\nInjected: 1", 'quo"ted', "comma,ed", "back\\slash", ""])
def test_a_sign_in_cookie_whose_value_no_header_can_carry_is_never_sent_kept_or_taken(tmp_path, value):
    home = Home(tmp_path)
    state = home.sign_in([COOKIES[0], {"name": "signed_token", "value": value, "domain": ".gradescope.com"}])
    assert state["connected"] is True and json.loads(home.keys.held["gradescope:session"]) == {"_gradescope_session": SESSION}
    home.site.fresh = {"signed_token": value}  # and as Gradescope answers a check with one
    home.later()
    home.here.check()
    assert json.loads(home.keys.held["gradescope:session"]) == {"_gradescope_session": SESSION}
    assert {asked["Cookie"] for _, asked in home.site.asked} == {f"_gradescope_session={SESSION}"}


def test_a_course_with_only_undated_names_was_read_even_beside_a_row_noir_cant_read(tmp_path):
    page = ('<html><body><nav><a href="/logout">Log Out</a></nav><table id="assignments-student-table"><thead><tr><th>Name</th><th>Status</th></tr></thead><tbody>'
            + row("Reading for week 9", None) + "<tr><td>a row built some other way</td><td>No Submission</td></tr></tbody></table></body></html>")
    home = Home(tmp_path)
    home.site.pages["/courses/102"] = page
    home.sign_in()
    math = next(one for one in home.card()["courses"] if one["id"] == "102")
    assert math["unread"] is False and math["left"] == 1 and math["count"] == 0  # something was read from it: a name with no due date


@pytest.mark.parametrize("was", [5, True, "words", {"a": 1}, [5, "x", None, {"id": 7}]])
def test_nonsense_kept_aside_in_a_file_changed_by_hand_is_gone_once_the_file_is_opened_and_written(tmp_path, was):
    home = Home(tmp_path)
    home.sign_in()
    told = json.loads(home.on_disk())
    told["connections"]["gradescope"]["was"] = was
    home.path.write_text(json.dumps(told), encoding="utf-8")
    again = Home(tmp_path, site=home.site, keys=home.keys)
    again.here.mark(again.due()[0]["id"], True)  # anything that writes the file: nothing was asked of Gradescope
    assert "was" not in json.loads(again.on_disk())["connections"]["gradescope"]


# ---------------------------------------------------------------- what a third read found in the second review's fixes (21 December 2026)


def test_a_term_of_courses_with_nothing_posted_yet_is_read_and_the_first_thing_posted_is_new(tmp_path):
    home = Home(tmp_path, site=with_counts(Site(), c101=0, c102=0))
    home.site.pages["/courses/101"] = home.site.pages["/courses/102"] = course_page()  # the list with no row, and the hand-in dialog's own table beside it
    state = home.sign_in()
    assert state["connected"] is True and state["error"] == "" and state["count"] == 0 and [(one["unread"], one["left"]) for one in state["courses"]] == [(False, 0), (False, 0)]
    home.site.pages["/courses/102"] = course_page(row("Problem set 1", stamp(5)))
    with_counts(home.site, c101=0, c102=1)
    home.later()
    home.here.check()
    (posted,) = home.due()
    assert posted["title"] == "Problem set 1" and posted["first"] == moment(home.now)  # the course was read before, empty: this is news


def test_the_hand_in_dialogs_rows_are_no_assignments_and_no_rows_noir_cant_read():
    read = gradescope.assignments_in(course_page(row("Essay", stamp(3))), NOW)
    assert [name for name, _, _ in read["rows"]] == ["Essay"] and read["left"] == 0 and read["odd"] == 0 and read["table"] is True
    none = gradescope.assignments_in(course_page(), NOW)
    assert none["rows"] == [] and none["left"] == 0 and none["odd"] == 0 and none["table"] is True
    # With no list of that name on the page, rows are read wherever they are, as before: the page may have changed its names.
    # With no list of that name on the page, rows are read wherever they are, each only if it is marked as an assignment's:
    # the page may have changed its names, and the dialog's own rows are still no assignments.
    moved = gradescope.assignments_in(course_page(row("Essay", stamp(3)), row("Reading", None, button=True), row("A name and nothing else", None)).replace('id="assignments-student-table"', 'id="some-new-name"'), NOW)
    assert [name for name, _, _ in moved["rows"]] == ["Essay"] and moved["left"] == 1 and moved["table"] is False and moved["odd"] == 0 and moved["signed"] is True
    # A row with no name, where the page has no list of that name, is not a row of the course's list that couldn't be read.
    bare = gradescope.assignments_in('<html><body><a href="/logout">Log Out</a><table><tr><th scope="row"></th><td>12 KB</td></tr></table></body></html>', NOW)
    assert bare["odd"] == 0 and bare["table"] is False and bare["rows"] == [] and bare["left"] == 0


def test_a_page_with_the_courses_own_list_is_a_courses_page_though_nothing_on_it_says_how_to_sign_out(tmp_path):
    assert gradescope.assignments_in(course_page().replace('<a href="/logout">Log Out</a>', ""), NOW)["signed"] is True
    home = Home(tmp_path, site=with_counts(Site(), c102=0))
    home.site.pages["/courses/102"] = course_page().replace('<a href="/logout">Log Out</a>', "")  # the list, no row in it, and its box says none
    home.sign_in()
    math = next(one for one in home.card()["courses"] if one["id"] == "102")
    assert math["unread"] is False and math["count"] == 0 and home.card()["error"] == ""


def test_a_tick_is_put_on_neither_of_two_pasted_things_that_answer_to_it_under_another_name(tmp_path):
    home = Home(tmp_path)
    home.site.pages["/courses/101"] = course_page(row("Homework 1", stamp(4)), row("Essay", stamp(5)))
    home.sign_in()
    home.here.mark("gradescope:bio201:homework 1", True)
    home.here.paste("gradescope", "My Tuesday biology", f"Homework 1 (written)\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(4)}\nHomework 1 (code)\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(4)}", keep=True)
    assert [one["title"] for one in home.due() if one.get("ticked")] == []  # two pasted things answer to that name and hour: never a guess between them


@pytest.mark.parametrize("page", [OTHER_TABLE, SHELL, "EMPTY"])
def test_a_page_with_a_table_and_nothing_read_keeps_the_courses_things_where_its_box_says_it_has_some(tmp_path, page):
    home = Home(tmp_path)
    home.sign_in()
    home.here.mark("gradescope:bio201:lab report 3", True)
    home.site.pages["/courses/101"] = course_page() if page == "EMPTY" else page
    home.later()
    home.here.check()
    bio = next(one for one in home.card()["courses"] if one["id"] == "101")
    assert bio["unread"] is True and bio["count"] == 4 and next(one for one in home.due() if one["title"] == "Lab report 3")["ticked"] is True
    home.site.pages["/courses/102"] = home.site.pages["/courses/101"]  # and with every course like that, it is said
    first = home.card()["checked"]
    home.later()
    home.here.check()
    assert home.card()["error"] == gradescope.NOT_AS_EXPECTED and home.card()["checked"] == first and home.card()["count"] == 6


def test_a_sign_in_page_with_a_table_in_it_at_a_courses_address_means_signed_out(tmp_path):
    home = Home(tmp_path)
    home.sign_in()
    home.site.pages["/courses/102"] = LOGIN_PAGE.replace("</form>", "</form><table><tr><th>Sign in with</th><th>your school</th></tr></table>")
    home.later()
    home.here.check()
    assert home.card()["out"] is True and home.card()["error"] == gradescope.SIGN_IN_AGAIN and home.card()["count"] == 6


def test_a_tick_goes_to_its_thing_on_a_list_pasted_under_another_name_for_a_course_never_matched(tmp_path):
    home = Home(tmp_path, state=canvas_state(on_canvas("Midterm", 4, course="BIO 201 A Au 26: Introductory Biology")))
    home.sign_in()  # nothing names the two alike, and the user never said which course Gradescope's BIO 201 is
    home.here.mark("gradescope:bio201:lab report 3", True)
    done = home.here.paste("gradescope", "BIO 201 A Au 26: Introductory Biology", f"Lab report 3\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(-2)}\nField notes\tSubmitted\tDec 12 at 9:00AM\t{pasted_as(6)}",
                           of="canvas", keep=True)
    assert done["ok"] is True
    now = {one["title"]: one for one in home.due()}
    assert now["Lab report 3"]["ticked"] is True and "ticked" not in now["Field notes"] and "was" not in json.loads(home.on_disk())["connections"]["gradescope"]


def test_a_tick_is_not_put_on_another_courses_thing_of_that_name_and_hour_pasted_under_any_name(tmp_path):
    home = Home(tmp_path)
    home.site.pages["/courses/101"] = course_page(row("Homework 1", stamp(4)), row("Essay", stamp(5)))
    home.site.pages["/courses/102"] = course_page(*MATH, row("Homework 1", stamp(4)))
    home.sign_in()
    home.here.mark(next(one for one in home.due() if one["title"] == "Homework 1" and one["own"] == "102")["id"], True)  # the one in MATH 240
    home.here.paste("gradescope", "My Tuesday biology", f"Homework 1\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(4)}", keep=True)  # and the other course's list is pasted
    assert [one["title"] for one in home.due() if one.get("ticked")] == []  # two things answered to that name and hour: never a guess between them
    home.here.paste("gradescope", "MATH 240", f"Homework 1\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(4)}", keep=True)
    assert [(one["title"], one["course"]) for one in home.due() if one.get("ticked")] == [("Homework 1", "MATH 240")]


def test_what_was_kept_aside_stays_through_a_second_change_of_way(tmp_path):
    # Checked, a thing of one course ticked, another course's list pasted, then signed in again with the first course unread.
    home = Home(tmp_path)
    home.sign_in()
    home.here.mark("gradescope:math240:problem set 10", True)
    home.here.paste("gradescope", "BIO 201", f"Lab report 3\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(-2)}", keep=True)
    home.site.answers["/courses/102"] = Reply(404, "Page not Found")
    home.here.connect("gradescope", "check", {"agreed": True})
    home.windows[-1].reaches(f"{BASE}/account", COOKIES)
    assert home.card()["way"] == "check" and [one["title"] for one in home.due() if one.get("ticked")] == []
    home.site.answers.clear()
    home.later()
    home.here.check()
    assert [one["title"] for one in home.due() if one.get("ticked")] == ["Problem set 10"]
    # And the other way round: pasted under the user's own name and ticked, signed in with that course unread, another list pasted.
    (tmp_path / "other").mkdir()
    other = pasted_then_signed_in(tmp_path / "other", lambda home: home.site.answers.__setitem__("/courses/101", Reply(404, "Page not Found")))
    other.here.paste("gradescope", "MATH 240", f"Problem set 9\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(0)}", keep=True)
    other.here.paste("gradescope", "My Tuesday class", f"Lab report 3\tNo Submission\tDec 12 at 9:00AM\t{pasted_as(4)}", keep=True)
    assert ticked(other) == [("Lab report 3", "My Tuesday class")]
