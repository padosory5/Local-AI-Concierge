"""Connections: a place is declared as data, its secrets go to the password store and nowhere
else, what is due comes out in one shape whichever way it was read, and every trouble is
said in words that hold no secret. Canvas is played by a stand-in: no test reaches the
internet, and none touches the computer's real password store."""

import json
import sys
import zoneinfo
from datetime import datetime, timedelta, timezone

import keyring
import pytest
import requests
from keyring.backend import KeyringBackend

from concierge import connections
from concierge.connections import CATALOG, CHECK_SECONDS, KEY_STORE, NEEDED, NO_STORE, NOT_KNOWN, NOT_UNDERSTOOD, PRACTICE, SECRET_GONE, Connections, MemoryKeys, PasswordStore, canvas
from concierge.connections.shape import (ADDRESS, DONE, EXCUSED, HANDED_IN, MISSING, NOT_HANDED_IN, NOTHING, SECRET, SETTING_KINDS, STATES, ConnectionProblem,
                                         item, moment)

NOW = datetime(2026, 12, 19, 22, 10, tzinfo=timezone.utc)
BASE = "https://canvas.school.test"
TOKEN = "made-up-token-7391"
LINK = f"{BASE}/feeds/calendars/user_madeUpSecret42.ics"


def at(days, hour=20, minute=0):
    return (NOW + timedelta(days=days)).replace(hour=hour, minute=minute, second=0).strftime("%Y-%m-%dT%H:%M:%SZ")


class Reply:
    def __init__(self, body=None, code=200, headers=None, text=None):
        self.status_code, self.headers, self._body = code, headers or {}, body
        self.text = text if text is not None else json.dumps(body)

    def json(self):
        if self._body is None:
            raise ValueError("not JSON")
        return self._body


def row(ident, course, title, when, handed=False, kind="assignment", ticked=None, where=None):
    return {"context_type": "Course", "course_id": course, "plannable_id": str(ident), "plannable_type": kind, "plannable_date": when, "plannable": {"title": title},
            "submissions": handed, "planner_override": ticked, "html_url": where if where is not None else f"/courses/{course}/assignments/{ident}"}


ROWS = [
    row(1, 1, "Lab report 3", at(-2), {"submitted": False, "missing": True, "graded": True}),  # a zero for work never handed in
    row(2, 2, "Problem set 9", at(0, 23), {"submitted": False, "missing": False}),
    row(3, 3, "Reading   response", at(2), {"submitted": True}),
    row(4, 1, "Quiz 6", at(3), {"submitted": False, "needs_grading": True}, kind="quiz"),
    row(5, 3, "Field trip form", at(4), {"excused": True}),
    row(6, 2, "Review session", at(5), False, kind="calendar_event", where=f"{BASE}/calendar?event_id=6"),
    row(7, 9, "Bring calculator", at(6), False, kind="planner_note", ticked={"marked_complete": True}),
    row(8, 1, "Paper handed in at the desk", at(-1), {"submitted": False, "graded": True}),
    row(9, 1, "Old missing thing I put away", at(-5), {"submitted": False, "missing": True}, ticked={"dismissed": True}),
    row(10, 1, "Snow day", at(1), False, kind="announcement"),
    row(11, 1, "No date at all", ""),
    row(12, 1, "Elsewhere", at(7), {"submitted": False}, where="https://elsewhere.test/steal"),
    "not a row",
]
COURSES = [{"id": 1, "course_code": "BIO 201", "name": "Biology"}, {"id": 2, "name": "Calculus II"}, {"id": 3, "course_code": "ENGL 110"}, {"id": 4, "access_restricted_by_date": True}]


class School:
    """A made-up Canvas: it answers the two lists the way Canvas does, the planner in two pages."""

    def __init__(self, rows=ROWS, base=BASE, next_at=""):
        self.rows, self.base, self.asked, self.next_at, self.instead = rows, base, [], next_at, None

    def __call__(self, url, headers=None, params=None):
        self.asked.append({"url": url, "headers": dict(headers or {}), "params": dict(params or {})})
        if self.instead is not None:
            return self.instead(url) if callable(self.instead) else self.instead
        if (headers or {}).get("Authorization") != f"Bearer {TOKEN}":
            return Reply({"errors": [{"message": "Invalid access token."}]}, 401)
        if url == f"{self.base}/api/v1/courses":
            return Reply(COURSES)
        if url == f"{self.base}/api/v1/planner/items":
            return Reply(self.rows[:6], headers={"Link": f'<{self.next_at or self.base}/api/v1/planner/items?page=2&per_page=100>; rel="next", <{self.base}/x>; rel="first"'})
        if url.startswith(f"{self.base}/api/v1/planner/items?page=2"):
            return Reply(self.rows[6:])
        return Reply({"errors": []}, 404)


def made(tmp_path, get=None, keys=None, now=NOW):
    return Connections(path=tmp_path / "connections.json", keys=keys or MemoryKeys(), get=get or School(), now=lambda: now)


# ---------------------------------------------------------------- the declarations


def test_every_connection_is_declared_whole_and_asks_only_for_what_it_reads_with():
    assert list(CATALOG) == ["canvas", "panopto", "gradescope", "websites"]
    for key, place in CATALOG.items():
        assert place.key == key and place.name and place.about and place.leaves
        assert len({way.key for way in place.ways}) == len(place.ways) >= 1
        for way in place.ways:
            assert way.label and way.about and way.reads
            if key == "websites":  # pages anyone may open: nothing is typed, signed in to or held, and each site has its own yes (tests/test_websites.py)
                assert not way.settings and not way.signs_in and not way.holds and not way.window and not way.helper and not way.pasted and way.consent and way.consent.told
                continue
            if way.pasted:  # nothing is reached and nothing is asked for: the user pastes what the place's own page shows them
                assert not way.settings and not way.signs_in and not way.holds and not way.window and not way.consent and place.pastes and place.paste
                continue
            if way.helper:
                # Read by a helper in the user's own browser: nothing is typed, Noir asks the place nothing with a key of its own, and the
                # way says what it is before anything is set up. What it reads is on this computer already when Noir reads it.
                assert not way.settings and not way.signs_in and not way.window and way.states and way.news
                assert way.consent and way.consent.warning and way.consent.agree and way.consent.go and way.consent.told
                assert place.read and place.asks and place.course and place.wants and place.same and place.practice_handed
                continue
            assert way.settings
            assert all(setting.kind in SETTING_KINDS and setting.label and setting.where for setting in way.settings)
            if way.own:
                # Read by a browser of Noir's own, which the user signs in to once in a window nothing drives: only the place's address
                # is typed, no secret is, and the way says what it is before anything opens, and what to do while the window is open.
                assert not way.signs_in and not way.window and not way.helper and way.states and way.news and way.whole
                assert [setting.kind for setting in way.settings] == ["address"]
                assert way.consent and way.consent.warning and way.consent.agree and way.consent.go and way.consent.told and way.consent.waiting
                assert place.read and place.asks and place.course and place.wants and place.same and place.practice_handed
                continue
            if way.window:
                # Signed in to on the place's own page, in a window Noir opens: no secret is typed here, the sign-in that page
                # is given is what Noir holds, and the way says what it is before anything opens.
                assert way.signs_in and way.holds and not any(setting.kind == SECRET for setting in way.settings)
                assert way.consent and way.consent.warning and way.consent.agree and way.consent.go and way.consent.told
                assert place.begin and place.finish and place.arrived and place.read
                continue
            assert not way.consent and any(setting.kind == SECRET for setting in way.settings)  # nothing is read without the user's own key to it
            # A way reads what is due, or the place hands a task something; a way that signs in has both halves of a sign-in.
            assert (place.check and place.read) if way.due else (place.gives and place.listed and place.fetch)
            assert (place.begin and place.finish) if way.signs_in else not way.holds
    token, feed = CATALOG["canvas"].way("token"), CATALOG["canvas"].way("feed")
    assert token.states and not feed.states and "can't tell" in feed.note
    assert "own account" in token.note  # Canvas's rule on tokens made by hand is said before the way is chosen


def test_one_shape_for_everything_due():
    one = item("canvas", "assignment:1", "  Lab \n report  ", NOW, course=" BIO  201 ", kind="assignment", link="https://x.test/1", state=MISSING)
    assert one == {"id": "canvas:assignment:1", "source": "canvas", "title": "Lab report", "course": "BIO 201", "due": "2026-12-19T22:10:00Z", "day": False,
                   "kind": "assignment", "link": "https://x.test/1", "state": MISSING}
    day = item("canvas", "x", "", NOW.date(), state="made up")
    assert day["due"] == "2026-12-19" and day["day"] is True and day["title"] == "(no title)" and day["state"] == NOTHING
    assert moment(datetime(2026, 12, 19, 14, 10, tzinfo=timezone(timedelta(hours=-8)))) == "2026-12-19T22:10:00Z"
    assert set(STATES) == {HANDED_IN, NOT_HANDED_IN, MISSING, EXCUSED, DONE, NOTHING}


# ---------------------------------------------------------------- the address


@pytest.mark.parametrize("typed, taken", [
    ("canvas.school.test", BASE), ("  https://Canvas.School.test/courses/12?view=all ", BASE), ("https://canvas.school.test:8443/login", "https://canvas.school.test:8443"),
    ("http://127.0.0.1:8123", "http://127.0.0.1:8123"),
])
def test_an_address_is_taken_as_https_and_the_host_alone(typed, taken):
    assert canvas.address_of(typed) == taken


@pytest.mark.parametrize("typed, why", [
    ("", canvas.NOT_AN_ADDRESS), ("canvas", canvas.NOT_AN_ADDRESS), ("my school", canvas.NOT_AN_ADDRESS), ("https://me:secret@canvas.school.test", canvas.NOT_AN_ADDRESS),
    ("ftp://canvas.school.test", canvas.NOT_AN_ADDRESS), ("http://canvas.school.test", canvas.NOT_SECURE), ("http://localhost.test", canvas.NOT_SECURE),
])
def test_an_address_that_is_none_or_not_secure_is_refused_with_why(typed, why):
    with pytest.raises(ConnectionProblem) as told:
        canvas.address_of(typed)
    assert str(told.value) == why


def test_a_calendar_link_is_a_secure_file_ending_in_ics():
    assert canvas.feed_link(LINK) == LINK
    assert canvas.feed_link(LINK.replace("https://", "webcal://")) == LINK
    for not_one in ("", BASE, f"{BASE}/calendar", LINK.replace("https", "http"), "feeds/calendars/user_x.ics and more"):
        with pytest.raises(ConnectionProblem):
            canvas.feed_link(not_one)


# ---------------------------------------------------------------- the planner list


def test_the_planner_list_comes_out_as_items_with_where_each_stands():
    school = School()
    items = canvas.read("token", {"address": "canvas.school.test", "token": TOKEN}, NOW, school)["items"]
    told = {one["title"]: one for one in items}
    assert list(told) == ["Lab report 3", "Paper handed in at the desk", "Problem set 9", "Reading response", "Quiz 6", "Field trip form", "Review session", "Bring calculator", "Elsewhere"]
    assert [told[name]["state"] for name in told] == [MISSING, HANDED_IN, NOT_HANDED_IN, HANDED_IN, HANDED_IN, EXCUSED, NOTHING, DONE, NOT_HANDED_IN]
    assert [told[name]["course"] for name in ("Lab report 3", "Problem set 9", "Reading response", "Bring calculator")] == ["BIO 201", "Calculus II", "ENGL 110", ""]
    assert [told[name]["kind"] for name in ("Lab report 3", "Quiz 6", "Review session", "Bring calculator")] == ["assignment", "quiz", "event", "note"]
    assert told["Lab report 3"]["due"] == at(-2) and told["Lab report 3"]["day"] is False
    # A link is kept only at the school's own address.
    assert told["Lab report 3"]["link"] == f"{BASE}/courses/1/assignments/1" and told["Review session"]["link"] == f"{BASE}/calendar?event_id=6"
    assert told["Elsewhere"]["link"] == ""
    assert all(one["id"].startswith("canvas:") and one["source"] == "canvas" for one in items)


def test_what_is_asked_of_canvas_is_two_lists_with_the_token_and_only_at_the_schools_address():
    school = School()
    canvas.read("token", {"address": BASE, "token": TOKEN}, NOW, school)
    assert [one["url"] for one in school.asked] == [f"{BASE}/api/v1/planner/items", f"{BASE}/api/v1/planner/items?page=2&per_page=100", f"{BASE}/api/v1/courses"]
    assert all(one["headers"] == {"Authorization": f"Bearer {TOKEN}"} for one in school.asked)
    here = NOW.astimezone().date()  # a day more each way than is kept, from this computer's own date
    assert school.asked[0]["params"] == {"start_date": (here - timedelta(days=15)).isoformat(), "end_date": (here + timedelta(days=29)).isoformat(), "per_page": 100}
    # The courses' own list is asked for the user's totals with it: nothing more is asked of Canvas for a standing.
    assert school.asked[2]["params"] == {"enrollment_state": "active", "include[]": "total_scores", "per_page": 100}


def stands(score, grade, kind="student"):
    return [{"type": kind, "computed_current_score": score, "computed_current_grade": grade}]


def test_where_the_user_stands_in_a_course_is_canvases_own_sum_and_nothing_is_worked_out():
    rows = [{"id": 1, "course_code": "BIO 201", "enrollments": stands(91.42, "A-")}, {"id": 2, "name": "Calculus II", "enrollments": stands(88, None)},
            {"id": 3, "course_code": "ENGL 110", "enrollments": stands(None, "Pass")},
            {"id": 4, "course_code": "HIST 101", "enrollments": stands(None, None)},          # a course that hides its totals from students
            {"id": 5, "course_code": "CHEM 110", "enrollments": stands(97.0, "A", "ta")},     # not the user's own standing: they help teach it
            {"id": 6, "course_code": "PHYS 151"}, {"id": 7, "course_code": "ART 100", "enrollments": "none"},
            {"id": 8, "course_code": "MUS 105", "enrollments": stands(True, ["A"])}, {"id": 9, "course_code": "GEOG 200", "enrollments": stands("91", "")}]
    assert canvas.standing_in(rows) == [{"course": "BIO 201", "score": "91.4", "grade": "A-"}, {"course": "Calculus II", "score": "88.0", "grade": ""},
                                        {"course": "ENGL 110", "score": "", "grade": "Pass"}]
    # Enrolled as Canvas's other list writes it, and a course with nothing in it: neither stops the read.
    assert canvas.standing_in([{"id": 1, "course_code": "BIO 201", "enrollments": stands(70.26, "C-", "StudentEnrollment")}, {"id": 2}]) == [{"course": "BIO 201", "score": "70.3", "grade": "C-"}]


def test_a_token_read_lists_the_standing_with_when_it_was_read_and_a_calendar_link_tells_none(tmp_path, monkeypatch):
    graded = [{**COURSES[0], "enrollments": stands(91.4, "A-")}, {**COURSES[1], "enrollments": stands(93.5, "A")}, *COURSES[2:]]
    monkeypatch.setattr(sys.modules[__name__], "COURSES", graded)
    here = made(tmp_path)
    assert here.connect("canvas", "token", {"address": BASE, "token": TOKEN})["ok"] is True
    listed = here.listing()["due"]
    assert listed["standing"] == [{"course": "BIO 201", "score": "91.4", "grade": "A-", "source": "canvas", "name": "Canvas", "checked": moment(NOW)},
                                  {"course": "Calculus II", "score": "93.5", "grade": "A", "source": "canvas", "name": "Canvas", "checked": moment(NOW)}]
    assert len(listed["items"]) == 9 and TOKEN not in json.dumps(listed)
    # Kept with what was read, and listed again when the file is opened; a file changed by hand stops nothing.
    kept = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    assert kept["connections"]["canvas"]["standing"] == [{"course": "BIO 201", "score": "91.4", "grade": "A-"}, {"course": "Calculus II", "score": "93.5", "grade": "A"}]
    kept["connections"]["canvas"]["standing"] = [{"course": "BIO 201", "score": "<b>91</b>", "grade": 4}, {"course": "", "score": "91.0", "grade": "A"}, "nonsense",
                                                 {"course": "MATH 240", "score": "101.5", "grade": "A+ with distinction and more words than a grade has"}]
    (tmp_path / "connections.json").write_text(json.dumps(kept), encoding="utf-8")
    assert [(one["course"], one["score"], one["grade"]) for one in made(tmp_path).listing()["due"]["standing"]] == [("MATH 240", "101.5", "A+ with dist")]
    # The calendar link gives dates only: connected that way instead, nothing is said of a standing.
    (tmp_path / "other").mkdir()
    there = made(tmp_path / "other", get=feed_get())
    assert there.connect("canvas", "feed", {"link": LINK})["ok"] is True and there.listing()["due"]["standing"] == []


def test_a_next_page_is_asked_for_at_the_schools_own_address_whatever_host_the_reply_names():
    # A school reached by a name of its own names another host in its replies: the list is still read whole, and the token goes nowhere else.
    school = School(next_at="https://elsewhere.test")
    items = canvas.read("token", {"address": BASE, "token": TOKEN}, NOW, school)["items"]
    assert [one["url"] for one in school.asked] == [f"{BASE}/api/v1/planner/items", f"{BASE}/api/v1/planner/items?page=2&per_page=100", f"{BASE}/api/v1/courses"]
    assert len(items) == 9 and all(one["headers"] == {"Authorization": f"Bearer {TOKEN}"} for one in school.asked)


def test_json_behind_the_guard_canvas_sometimes_puts_before_it_is_read():
    class Guarded(School):
        def __call__(self, url, headers=None, params=None):
            reply = super().__call__(url, headers, params)
            return Reply(None, reply.status_code, reply.headers, text="while(1);" + reply.text)

    assert len(canvas.read("token", {"address": BASE, "token": TOKEN}, NOW, Guarded())["items"]) == 9
    school = School()
    school.instead = Reply(None, 200, text="while(1);{ half")
    with pytest.raises(ConnectionProblem) as told:
        canvas.check("token", {"address": BASE, "token": TOKEN}, NOW, school)
    assert str(told.value) == canvas.NOT_CANVAS.format(host="canvas.school.test")


def test_a_list_that_never_ends_is_left_after_so_many_pages():
    class Endless(School):
        def __call__(self, url, headers=None, params=None):
            self.asked.append(url)
            return Reply([], headers={"Link": f'<{BASE}/api/v1/courses?page={len(self.asked) + 1}>; rel="next"'})

    school = Endless()
    assert canvas.check("token", {"address": BASE, "token": TOKEN}, NOW, school)["found"] == "0 courses"
    assert len(school.asked) == canvas.MAX_PAGES


@pytest.mark.parametrize("answer, why", [
    (Reply({"errors": []}, 401), canvas.REFUSED),
    (Reply({"message": "user not authorized"}, 403), canvas.NOT_ALLOWED),
    (Reply(None, 403, text="403 Forbidden (Rate Limit Exceeded)"), canvas.BUSY),
    (Reply(None, 429, text="slow down"), canvas.BUSY),
    (Reply(None, 302, headers={"Location": "https://school.instructure.test/login"}), canvas.MOVED.format(to="school.instructure.test")),
    (Reply(None, 301, headers={"Location": "/login/canvas"}), canvas.NOT_CANVAS.format(host="canvas.school.test")),
    (Reply(None, 200, text="<html>Welcome to our school</html>"), canvas.NOT_CANVAS.format(host="canvas.school.test")),
    (Reply({"not": "a list"}), canvas.NOT_CANVAS.format(host="canvas.school.test")),
    (Reply(None, 404, text="nothing here"), canvas.NOT_CANVAS.format(host="canvas.school.test")),
    (Reply(None, 503, text="down for maintenance"), canvas.TROUBLED.format(host="canvas.school.test")),
])
def test_every_trouble_with_canvas_is_said_in_words_that_hold_no_secret(answer, why):
    school = School()
    school.instead = answer
    for ask in (canvas.check, canvas.read):
        with pytest.raises(ConnectionProblem) as told:
            ask("token", {"address": BASE, "token": TOKEN}, NOW, school)
        assert str(told.value) == why and TOKEN not in str(told.value)


def test_a_computer_that_is_offline_or_a_school_that_is_slow_is_said_plainly():
    def offline(url, headers=None, params=None):
        raise requests.ConnectionError(f"could not reach {url} with {headers}")

    def slow(url, headers=None, params=None):
        raise requests.Timeout(f"gave up on {url}")

    for get, why in ((offline, canvas.UNREACHED), (slow, canvas.TOO_SLOW)):
        for way, values in (("token", {"address": BASE, "token": TOKEN}), ("feed", {"link": LINK})):
            with pytest.raises(ConnectionProblem) as told:
                canvas.read(way, values, NOW, get)
            assert str(told.value) == why.format(host="canvas.school.test")
            assert TOKEN not in str(told.value) and "madeUpSecret42" not in str(told.value)


def test_with_no_stand_in_the_internet_is_asked_without_following_a_redirect(monkeypatch):
    asked = []

    def get(url, **more):
        asked.append((url, more))
        return Reply(COURSES)

    monkeypatch.setattr(requests, "get", get)
    assert canvas.check("token", {"address": BASE, "token": TOKEN}, NOW)["found"] == "4 courses"
    assert asked == [(f"{BASE}/api/v1/courses", {"headers": {"Authorization": f"Bearer {TOKEN}"}, "params": {"enrollment_state": "active", "per_page": 100},
                                                 "timeout": canvas.TIMEOUT, "allow_redirects": False})]


# ---------------------------------------------------------------- the calendar file

FEED = "\r\n".join([
    "BEGIN:VCALENDAR", "VERSION:2.0", "X-WR-CALNAME:Made-up student",
    "BEGIN:VEVENT", "UID:event-assignment-501", f"DTSTART:{at(1).replace('-', '').replace(':', '')}", "SUMMARY:Essay\\, first draft [ENGL 110]",
    f"URL:{BASE}/calendar?include_contexts=course_3&month=12&year=2026#assignment_501", "END:VEVENT",
    "BEGIN:VEVENT", "UID:event-calendar-event-77", "DTSTART;VALUE=DATE:20261222", "SUMMARY:Lab safety day with a long name that is carr", " ied over onto", "  the next line [BIO 201]",  # a carried-over line begins with one space, which is not part of it: a word can be cut in two
    "URL:https://elsewhere.test/track", "END:VEVENT",
    "BEGIN:VEVENT", "UID:event-assignment-502", "DTSTART;TZID=America/New_York:20261223T170000", "SUMMARY:Untitled course thing", "END:VEVENT",
    "BEGIN:VEVENT", "UID:event-assignment-503", "DTSTART:not a date", "SUMMARY:Broken [X]", "END:VEVENT",
    "BEGIN:VEVENT", "UID:event-assignment-504", "DTSTART:20270601T000000Z", "SUMMARY:Far away [X]", "END:VEVENT",
    "END:VCALENDAR", ""])


def feed_get(text=FEED, code=200):
    def get(url, headers=None, params=None):
        get.asked.append((url, dict(headers or {}), dict(params or {})))
        return Reply(None, code, text=text)

    get.asked = []
    return get


def test_a_calendar_file_comes_out_as_the_same_items_with_dates_only():
    get = feed_get()
    items = canvas.read("feed", {"link": LINK}, NOW, get)
    assert get.asked == [(LINK, {}, {})]  # the link is its own key: no token goes with it
    assert [(one["title"], one["course"], one["kind"], one["state"]) for one in items] == [
        ("Essay, first draft", "ENGL 110", "assignment", NOTHING), ("Lab safety day with a long name that is carried over onto the next line", "BIO 201", "event", NOTHING),
        ("Untitled course thing", "", "assignment", NOTHING)]
    assert items[0]["due"] == at(1) and items[0]["day"] is False and items[0]["link"].startswith(f"{BASE}/calendar?")
    assert items[1]["due"] == "2026-12-22" and items[1]["day"] is True and items[1]["link"] == ""  # a day with no time, and no link away from the school
    # A time in a named zone is that zone's. Where this computer has no table of zones, its day is said and no hour: read as this computer's own, a wrong hour was shown as right.
    try:
        zoneinfo.ZoneInfo("America/New_York")
    except Exception:
        assert (items[2]["due"], items[2]["day"]) == ("2026-12-23", True)
    else:
        assert (items[2]["due"], items[2]["day"]) == ("2026-12-23T22:00:00Z", False)
    assert canvas.check("feed", {"link": LINK}, NOW, feed_get())["found"] == "4 dates in your calendar"


@pytest.mark.parametrize("known", [True, False])
def test_a_time_in_a_named_zone_is_never_read_as_this_computers_own(monkeypatch, known):
    def zone(name):
        if not known:
            raise zoneinfo.ZoneInfoNotFoundError(name)
        return timezone(timedelta(hours=-5))

    monkeypatch.setattr(zoneinfo, "ZoneInfo", zone)
    items = canvas.read("feed", {"link": LINK}, NOW, feed_get())
    assert (items[2]["due"], items[2]["day"]) == (("2026-12-23T22:00:00Z", False) if known else ("2026-12-23", True))


def test_a_link_that_answers_with_no_calendar_or_no_longer_answers_is_said():
    for get, why in ((feed_get("<html>Log in</html>"), canvas.NOT_A_FEED), (feed_get("", 404), canvas.FEED_GONE), (feed_get("", 401), canvas.FEED_GONE)):
        with pytest.raises(ConnectionProblem) as told:
            canvas.check("feed", {"link": LINK}, NOW, get)
        assert str(told.value) == why and "madeUpSecret42" not in str(told.value)


# ---------------------------------------------------------------- what is kept, and where


def test_connecting_tries_the_place_first_keeps_the_secret_in_the_password_store_and_reads_at_once(tmp_path):
    keys, school = MemoryKeys(), School()
    here = made(tmp_path, school, keys)
    before = here.listing()
    assert before["connections"][0]["state"]["connected"] is False and before["due"] == {"items": [], "undated": [], "rest": [], "terms": [], "standing": [], "parts": [], "sources": [], "repeats": [], "hidden": []} and before["practice"] is False
    done = here.connect("canvas", "token", {"address": " canvas.school.test/courses ", "token": f"  {TOKEN} "})
    assert done["ok"] is True and done["found"] == "4 courses"
    state = done["listing"]["connections"][0]["state"]
    assert state == {"connected": True, "way": "token", "label": "Access token", "reads": CATALOG["canvas"].way("token").reads, "states": True,
                     "shown": {"address": "canvas.school.test"}, "site": "canvas.school.test", "since": moment(NOW), "checked": moment(NOW), "found": "4 courses", "error": "", "count": 9, "pasted": False, "lists": [],
                     "due": True, "signs_in": False, "gives": True, "signing": None,
                     "window": False, "out": False, "stopped": False, "every": CHECK_SECONDS, "courses": []}
    assert [one["title"] for one in done["listing"]["due"]["items"]][:2] == ["Lab report 3", "Paper handed in at the desk"]
    assert done["listing"]["due"]["sources"] == [{"key": "canvas", "name": "Canvas", "way": "Access token", "states": True, "checked": moment(NOW), "error": "", "pasted": False, "beside": False}]
    # The secret is in the password store and nowhere else: not in the file, not in anything a page is told.
    assert keys.held == {"canvas:token": TOKEN}
    assert TOKEN not in (tmp_path / "connections.json").read_text(encoding="utf-8") and TOKEN not in json.dumps(done) and TOKEN not in json.dumps(here.listing())
    assert json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["connections"]["canvas"]["values"] == {"address": BASE}
    assert sorted(path.name for path in tmp_path.iterdir()) == ["connections.json"]  # the draft was swapped in


def test_the_calendar_link_is_a_secret_too_and_changing_the_way_forgets_the_other_secret(tmp_path):
    keys = MemoryKeys()
    here = made(tmp_path, School(), keys)
    here.connect("canvas", "token", {"address": BASE, "token": TOKEN})
    here._get = feed_get()
    done = here.connect("canvas", "feed", {"link": LINK})
    assert done["ok"] is True and keys.held == {"canvas:link": LINK}
    state = done["listing"]["connections"][0]["state"]
    assert state["way"] == "feed" and state["states"] is False and state["shown"] == {} and state["count"] == 3
    kept = (tmp_path / "connections.json").read_text(encoding="utf-8")
    assert "madeUpSecret42" not in kept and "madeUpSecret42" not in json.dumps(done) and TOKEN not in kept


def test_nothing_is_kept_when_the_place_does_not_answer_or_something_is_left_out(tmp_path):
    keys, school = MemoryKeys(), School()
    here = made(tmp_path, school, keys)
    assert here.connect("canvas", "token", {"address": BASE, "token": "wrong"}) == {"ok": False, "why": canvas.REFUSED}
    assert here.connect("canvas", "token", {"address": BASE, "token": "  "}) == {"ok": False, "why": NEEDED.format(label="Access token")}
    assert here.connect("canvas", "token", {"token": TOKEN}) == {"ok": False, "why": NEEDED.format(label="Your school's Canvas address")}
    assert here.connect("canvas", "token", None) == {"ok": False, "why": NEEDED.format(label="Your school's Canvas address")}
    assert here.connect("canvas", "carrier pigeon", {}) == {"ok": False, "why": NOT_KNOWN} == here.connect("moodle", "token", {})
    assert keys.held == {} and not (tmp_path / "connections.json").exists() and here.listing()["connections"][0]["state"]["connected"] is False


def test_a_password_store_that_refuses_means_nothing_is_connected(tmp_path):
    class Refuses(MemoryKeys):
        def set(self, name, value):
            raise keyring.errors.KeyringError("no store here")

    here = made(tmp_path, School(), Refuses())
    assert here.connect("canvas", "token", {"address": BASE, "token": TOKEN}) == {"ok": False, "why": NO_STORE}
    assert here.listing()["connections"][0]["state"]["connected"] is False and not (tmp_path / "connections.json").exists()


def test_a_window_that_opens_again_has_the_last_list_and_a_failed_read_keeps_it_with_why(tmp_path):
    keys, school = MemoryKeys(), School()
    made(tmp_path, school, keys).connect("canvas", "token", {"address": BASE, "token": TOKEN})
    later = NOW + timedelta(hours=3)
    again = made(tmp_path, school, keys, now=later)
    state = again.listing()["connections"][0]["state"]
    assert state["connected"] and state["checked"] == moment(NOW) and state["count"] == 9  # with nothing asked of Canvas yet
    school.instead = Reply(None, 503, text="maintenance")
    told = again.check()
    state = told["connections"][0]["state"]
    assert state["error"] == canvas.TROUBLED.format(host="canvas.school.test") and state["checked"] == moment(NOW) and state["count"] == 9
    assert told["due"]["sources"][0]["error"] == state["error"] and len(told["due"]["items"]) == 9
    school.instead, school.rows = None, ROWS[:2]
    state = again.check("canvas")["connections"][0]["state"]
    assert state["error"] == "" and state["checked"] == moment(later) and state["count"] == 2


def test_a_secret_that_left_the_password_store_is_said_and_nothing_is_asked(tmp_path):
    keys, school = MemoryKeys(), School()
    here = made(tmp_path, school, keys)
    here.connect("canvas", "token", {"address": BASE, "token": TOKEN})
    keys.held.clear()
    asked = len(school.asked)
    state = here.check()["connections"][0]["state"]
    assert state["error"] == SECRET_GONE.format(name="Canvas") and state["count"] == 9 and len(school.asked) == asked


def test_disconnecting_forgets_the_secret_and_what_was_read(tmp_path):
    keys = MemoryKeys()
    here = made(tmp_path, School(), keys)
    here.connect("canvas", "token", {"address": BASE, "token": TOKEN})
    told = here.disconnect("canvas")
    assert keys.held == {} and told["due"] == {"items": [], "undated": [], "rest": [], "terms": [], "standing": [], "parts": [], "sources": [], "repeats": [], "hidden": []} and told["connections"][0]["state"]["connected"] is False
    assert json.loads((tmp_path / "connections.json").read_text(encoding="utf-8")) == {"version": 1, "connections": {}}
    assert here.disconnect("canvas") == told == here.disconnect("nothing known")
    assert made(tmp_path, School(), keys).listing()["connections"][0]["state"]["connected"] is False


def test_a_place_disconnected_while_it_was_being_read_stays_disconnected(tmp_path):
    school = School()
    here = made(tmp_path, school)
    here.connect("canvas", "token", {"address": BASE, "token": TOKEN})
    school.instead = lambda url: (here.disconnect("canvas"), Reply(ROWS[:1] if "planner" in url else COURSES))[1]
    assert here.check()["connections"][0]["state"]["connected"] is False and here.listing()["due"]["items"] == []


def test_a_fault_in_the_reading_is_said_plainly_and_never_with_what_it_held(tmp_path):
    def faulty(url, headers=None, params=None):
        raise RuntimeError(f"broke on {url} with {headers}")  # what a fault holds may be the secret itself

    keys, school = MemoryKeys(), School()
    here = made(tmp_path, school, keys)
    here._get = faulty
    assert here.connect("canvas", "token", {"address": BASE, "token": TOKEN}) == {"ok": False, "why": NOT_UNDERSTOOD.format(name="Canvas")} and keys.held == {}
    here._get = school
    here.connect("canvas", "token", {"address": BASE, "token": TOKEN})
    here._get = faulty
    state = here.check()["connections"][0]["state"]
    assert state["error"] == NOT_UNDERSTOOD.format(name="Canvas") and state["count"] == 9 and TOKEN not in json.dumps(here.listing())
    # The watching goes on after a turn that failed, here a window that can no longer be told.
    heard = []

    def tell(listing):
        heard.append(listing)
        raise RuntimeError("the window is closing")

    thread = here.watch(tell, every=0.02)
    for _ in range(200):
        if len(heard) >= 2:
            break
        thread.join(0.02)
    here.stop()
    thread.join(2)
    assert len(heard) >= 2 and not thread.is_alive()


def test_a_file_changed_by_hand_does_not_stop_the_window(tmp_path):
    good = item("canvas", "assignment:1", "Lab report 3", NOW, state=MISSING)
    (tmp_path / "connections.json").write_text(json.dumps({"version": 1, "connections": {"canvas": {
        "way": "token", "values": "none", "items": [good, "not an item", {"title": "no date"}, {"id": 1, "title": "x", "due": 5, "state": ""}, None]}}}), encoding="utf-8")
    told = made(tmp_path).listing()
    assert told["due"]["items"] == [{**good, "sort": "hand_in"}] and told["connections"][0]["state"]["count"] == 1 and told["connections"][0]["state"]["shown"] == {"address": ""}
    (tmp_path / "connections.json").write_text(json.dumps({"version": 1, "connections": {"canvas": {"way": "feed", "items": "many"}}}), encoding="utf-8")
    assert made(tmp_path).listing()["due"]["items"] == []


def test_a_file_that_can_no_longer_be_read_is_set_aside(tmp_path):
    (tmp_path / "connections.json").write_text("{ half a file", encoding="utf-8")
    here = made(tmp_path)
    assert here.listing()["connections"][0]["state"]["connected"] is False
    assert (tmp_path / "connections.json.unreadable").read_text(encoding="utf-8") == "{ half a file"
    (tmp_path / "connections.json").write_text(json.dumps({"version": 1, "connections": {"moodle": {"way": "x"}, "canvas": {"way": "no such way"}}}), encoding="utf-8")
    assert made(tmp_path).listing()["due"]["sources"] == []  # a place or a way this version doesn't know is not shown as connected


def test_a_practice_run_lists_made_up_things_fetches_nothing_and_keeps_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    here = Connections(practice=True, now=lambda: NOW)
    assert here.listing()["practice"] is True and here.listing()["note"] == PRACTICE
    done = here.connect("canvas", "token", {"address": "canvas.school.test", "token": "anything"})  # the internet is shut in a test: a request would fail
    assert done["ok"] is True and done["found"] == "3 courses" and len(done["listing"]["due"]["items"]) == 6
    assert {one["state"] for one in done["listing"]["due"]["items"]} == {MISSING, NOT_HANDED_IN, HANDED_IN, NOTHING}
    assert here.connect("canvas", "feed", {"link": LINK})["found"] == "12 dates in your calendar"  # its six things, and a class that meets six times
    assert list(tmp_path.iterdir()) == [] and isinstance(here._keys, MemoryKeys)


def test_the_password_store_is_the_computers_own_under_noirs_name():
    class Store(KeyringBackend):
        priority = 1

        def __init__(self):
            self.held = {}

        def get_password(self, service, username):
            return self.held.get((service, username))

        def set_password(self, service, username, password):
            self.held[(service, username)] = password

        def delete_password(self, service, username):
            if (service, username) not in self.held:
                raise keyring.errors.PasswordDeleteError("nothing there")
            del self.held[(service, username)]

    before, store = keyring.get_keyring(), Store()
    keyring.set_keyring(store)
    try:
        keys = PasswordStore()
        assert keys.get("canvas:token") == ""
        keys.set("canvas:token", TOKEN)
        assert store.held == {(KEY_STORE, "canvas:token"): TOKEN} and keys.get("canvas:token") == TOKEN
        keys.forget("canvas:token")
        keys.forget("canvas:token")  # nothing there: not an error
        assert store.held == {}
    finally:
        keyring.set_keyring(before)


def test_while_a_window_is_open_the_places_are_read_again_and_the_window_told(tmp_path):
    school, heard = School(), []
    here = made(tmp_path, school)
    quiet = made(tmp_path / "other", School())
    here.connect("canvas", "token", {"address": BASE, "token": TOKEN})
    asked = len(school.asked)
    threads = [here.watch(heard.append, every=0.02), quiet.watch(heard.append, every=0.02)]
    for _ in range(200):
        if heard:
            break
        threads[0].join(0.02)
    here.stop(), quiet.stop()
    for thread in threads:
        thread.join(2)
    assert heard and heard[0]["connections"][0]["state"]["connected"] is True and len(school.asked) > asked
    assert not any(thread.is_alive() for thread in threads) and quiet._get.asked == []  # nothing connected: nothing asked, nothing told
    assert connections.CHECK_SECONDS >= 3600  # a school's site is not asked more than now and then
