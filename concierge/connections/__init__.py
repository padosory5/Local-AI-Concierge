"""Connections: how Noir reaches the places outside itself that hold the user's work.

They are Noir's own, never an agent's (the fourth of the rules decided on 2 December
2026): what a connection was told is kept here, its secrets in the computer's password
store and nowhere else, and a page only ever learns whether one is saved. A connection is
set up on the app's own screen, drawn from its declaration (shape.py), so nothing about
any one place, school or person is written in code or settled anywhere but in the app.

`Connections` is everything a window asks: what there is to connect and how each stands
(`listing`), `connect`, `disconnect`, and `check`, which reads each connected place again.
What was read is kept beside the settings, so a window that opens has the last list at
once, with when it was read, and says so when a later read failed.

A way in that ends at the place's own sign-in is waited for here: `connect` hands back the
sign-in's address for the user's browser and listens, on this computer only, for the
browser to come back; nothing is kept until it has, and the place took what came with it.
A place that can hand a task something to work from is asked through `material` (what it
lists) and `fetch` (one thing, kept as a file in the app's own folder): only when the user
picks, never on a timer.

A place with no allowed way in is read from what the user pastes (`paste`, one course's list
at a time, `unpaste`). What is due is then put together here, once, for every window
(`listing`): a thing two places both list is shown once, by its course, its name and its
day, and only when all three agree (`_pair`); a thing the user ticked Done in Noir says so
(`mark`); and calendar events that repeat under one name can be hidden from Home (`series`).
Those choices are the user's and Noir's alone: kept beside the connections as `marks`,
never sent to any place, and nothing at the place is changed.

A way in whose sign-in is the place's own page in a window Noir opens (`_open`) is watched
here: each page that window reaches is asked about (`_page`), the sign-in it holds is tried,
and only one the place takes is kept, in the password store. Before any of it the user must
have agreed to what the way says of itself (`AGREE_FIRST`). Such a place is then read on the
timer like any other; what it lists for the first time is marked (`first`), a course of its
own can be said to be one another place names (`goes`), and a place that turns Noir away is
not asked again until the user asks (`TurnedAway`).
"""

from __future__ import annotations

import functools
import hmac
import html
import json
import os
import re
import secrets
import socket
import threading
import time
import unicodedata
from collections import Counter
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from ..browser import FOLDER as SCHOOL, Helper, PracticeHelper
from ..browser.own import FOLDER as OWN_FOLDER, NO_BROWSER as OWN_NO_BROWSER, WHY_NOT as OWN_WHY_NOT, OwnBrowser, PracticeOwn
from . import ai_lines, alike, asked, canvas, finding, grading, gradescope, hiding, labels, markup, panopto, paper, questions, sorts, taken, terms, websites
from .course_sites import CourseSites, sound as sound_sites
from .shape import ADDRESS, DONE, EXCUSED, HANDED_IN, MAX_COURSE, MAX_TITLE, SECRET, Connection, ConnectionProblem, NothingThere, Reach, SignedOut, TurnedAway, makeup_lines, moment, own_day, standing_lines

# Every place Noir can be connected to. A place is added by its declaration and the code that reads it.
CATALOG: dict[str, Connection] = {one.key: one for one in (canvas.DECLARATION, panopto.DECLARATION, gradescope.DECLARATION, websites.DECLARATION)}

FILE_NAME = "connections.json"
VERSION = 1
KEY_STORE = "NoirAgents connections"  # the name its secrets go under in the computer's password store
READ_TRIES, READ_WAIT = 12, 0.25  # how often and how long a kept file another program has open is waited for
HELD_SHUT = "Another program is holding the file Noir keeps your connections in, so Noir couldn't read it. Nothing in it was changed, and nothing is kept until you close Noir and open it again."
KEPT_GONE_DAYS = 60  # a tick, a label or a choice outlives its thing by this long
CHECK_SECONDS = 3 * 3600  # how often a connected place is read again while a window is open
SIGN_IN_SECONDS = 600  # how long the browser is waited for after a sign-in was opened
ANSWER_SECONDS = 10  # how long one arrival at the wait may take to say what it wants
LET_GO_SECONDS = 3  # how long a new sign-in waits for a wait of Noir's own, just ended, to let go of the port
FETCHED = "fetched"  # the folder, beside the settings, where what a place handed a task is kept
MAX_FETCHED_NAME = 120
REPEATS = 3  # calendar events of one name in one course before Noir offers to hide them from Home
MAX_MARKS = 500  # Done ticks kept; the oldest go first
MAX_RULES = 100  # series hidden, or kept on purpose
SETTLED = (HANDED_IN, EXCUSED, DONE)  # nothing left to do about it, by a place's own word
WORKED_OUT = ("merged", "also", "twin", "ticked", "hidden", "merged_with", "ticks", "sort", "sorted", "links", "graded_at", "score_at", "other_score", "sort_by", "no_draft", "part", "unlisted", "ungraded", "site_due", "own_due", "site_dated", "ignored", "optional")  # put on a thing at each listing, never kept
SAID = ("done", "ignored", "sorts", "placed")  # what the user said of one thing, by its id: each goes where the thing goes
SOON_DAYS = 14  # work of a term due this many days ahead says that the term isn't over
LATELY_DAYS = 7  # and work due this many days back, of a term told by its name alone
PART_CHARS = 1000  # of one secret in one entry of the password store: Windows' takes about 1,280
PARTS = "noir-parts:"  # what the entry of a longer secret holds: how many entries it is kept in
MAX_PARTS = 16

PRACTICE = "This is a practice run: what is listed is made up, and nothing is fetched or kept."
NOT_KNOWN = "Noir doesn't know that connection."
NEEDED = "{label} is needed."
NO_STORE = "This computer's password store couldn't be reached, so Noir has nowhere safe to keep that. Nothing was saved."
SECRET_GONE = "Noir no longer has what it was given for {name}. Connect it again."
NOT_UNDERSTOOD = "Noir couldn't make sense of what {name} sent back."
PORT_BUSY = "Noir couldn't listen on this computer for {name}'s answer: another program is using port {port}. Close that program, or restart the computer, and try again."
NOBODY_CAME = "Nobody signed in to {name} within ten minutes, so Noir stopped waiting. Nothing was kept."
DECLINED = "{name} didn't sign you in. Nothing was kept."
NOT_CONNECTED = "{name} isn't connected."
NOTHING_TO_GIVE = "{name} has nothing to hand a task."
NOT_BY_THIS_WAY = "{name} is connected by its {way}, which can't hand a task anything to work from."
NOT_KEPT = "Noir couldn't keep what {name} sent on this computer. Nothing was added."
# Keeping up with a course at a place that hands things over (a lecture site's folders).
GATHER_MOST = 40  # things fetched for one course at one gathering; the rest wait for the next
RETRY_NONE_SECONDS = 24 * 3600  # how long a thing with nothing to fetch yet (a lecture with no captions) waits before it is tried again
GIVE_UP_AFTER = 3  # things in a row a place was in trouble for, after which a gathering asks it for no more this time
GRADE_DAYS = 7  # how long a thing whose grade was posted stays listed, however long ago it was due
MAX_GROUPS = 6  # groups kept up with for one course
MAX_FOLLOWS = 24  # courses kept up with at one place
MAX_LISTED = 400  # things of one followed course a page can list
FRESH_DAYS = 3  # how long a thing first listed there is told as fresh; the page says which of them is new since yesterday
WHICH_COURSE = "Say which course this is for."
PICK_A_GROUP = "Choose at least one {grouped} first."
NOT_FOLLOWED = "Noir isn't keeping up with that course at {name}."
CANT_FOLLOW = "{name} can't be kept up with by itself."
NOT_FETCHED = "Noir has nothing to read of that one."
FILE_GONE = "“{name}” is no longer in Noir's folder on this computer."
PASTE_IT = "{name} is added by pasting a course's list, not with a form."
NO_COURSE = "Choose which course this list is for."
NOTHING_PASTED = "Paste the course's list first."
NOT_READ_PASTE = "Noir couldn't make sense of what was pasted. Nothing was added."
NOT_LISTED = "That isn't on the list of what is due any more."
NOT_A_SORT = "Noir doesn't know that kind of thing."
NOT_A_BREAKDOWN = "Each part needs a name and a share, no name twice, and the shares must come to 100."
NOT_A_PART = "That is not one of this course's parts of the grade."
AGREE_FIRST = "Tick the box first: nothing opens until you have."
# What a place read by Noir's own browser needs of the user, said where what is due is listed: left on its card alone, nobody
# would see that the reading had stopped.
OWN_NEEDS = {"signed_out": "Noir's browser is no longer signed in to {name}. Sign in again and it carries on reading.",
             "stopped": "{name} turned Noir's browser away, so it stopped reading. It asks nothing more until you ask.",
             "no_browser": OWN_NO_BROWSER}
HELPER_LOOK_SECONDS = 3  # how often what the browser's helper wrote is looked at while a window is open: it is on this computer, so looking costs nothing
NOTHING_ASKED = "Noir hasn't read what this one asks."
NO_COURSE_READ = "Noir hasn't read that course whole."
MAX_ADDED_CHARS = 200_000  # of what the user added for a thing, read for its questions
PAPERS_MOST = 12  # assignments' PDFs fetched at one check; the rest wait for the next
PAPER_BACK_DAYS = 14  # one due longer ago than this is not brought in: only work there may still be something to do about
MAX_PAPERS = 300  # kept on record for one place; the oldest go first, and the files stay
NOTHING_TO_AGREE = "There is nothing new to agree to there."
NO_WINDOW = "Noir couldn't open {name}'s sign-in page in a window here. Nothing was kept."
NOT_TAKEN = "You are signed in on {name}'s page, but {name} didn't take that sign-in from Noir, so Noir can't read it for you. Nothing was kept."
# What the browser is shown when it comes back from a sign-in. Nothing of what it brought is ever written into the page.
CAME_BACK = "{name} is connected to Noir. You can close this tab."
CAME_BACK_BADLY = "That didn't work. Go back to Noir: it says why."
# Each of the next four was one sentence once ("This isn't the sign-in Noir is waiting for"): it was all a user was told whose API
# client was of the wrong type, with the card beside it still waiting as if nothing had come.
NOT_THIS_ONE = "Noir couldn't match this to the sign-in it is waiting for, so it took nothing from it. Go back to Noir: it says what to check."
TURNED_BACK = "{name} didn't sign you in. Go back to Noir: it says what to check."
OLD_TAB = "This tab is from an earlier sign-in, and Noir isn't waiting for that one any more. Go back to Noir to sign in."
ALREADY_HAS = "Noir already has this sign-in. Go back to Noir."
# And what the card says meanwhile, the wait going on: nothing that came without this sign-in's own mark is ever taken, or ends it.
BACK_TURNED = "{name} sent your browser back without signing you in."
BACK_UNKNOWN = "Your browser came back without the sign-in Noir is waiting for. Press Open the sign-in again. If it ends the same way, check this."
BACK_OLD = "An older sign-in tab came back, so Noir took nothing from it. Finish in the newest tab, or press Open the sign-in again."
TYPE_AGAIN = "To type anything again, press Stop waiting first."
SHOWED_AN_ERROR = "If {name} showed an error in place of a sign-in, check this."
GIVEN_KEPT = 8  # sign-ins of one place whose marks are remembered while Noir is open, to know an old tab by
PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Noir</title></head>'
        '<body style="font-family: system-ui, sans-serif; background: #111315; color: #e8e8e8; padding: 3rem;"><p>{words}</p></body></html>')


class PasswordStore:
    """The computer's own password store, where the model keys are kept too (cloud.py)."""

    @staticmethod
    def _parts(told: str) -> int:
        """How many entries a secret is kept in, by what its own entry holds: none for one kept whole."""
        if not told.startswith(PARTS) or not told[len(PARTS):].isdigit():
            return 0
        return min(int(told[len(PARTS):]), MAX_PARTS)

    def get(self, name: str) -> str:
        import keyring

        try:
            told = keyring.get_password(KEY_STORE, name) or ""
            if not self._parts(told):
                return told
            parts = [keyring.get_password(KEY_STORE, f"{name}#{at}") or "" for at in range(1, self._parts(told) + 1)]
            return "".join(parts) if all(parts) else ""  # with a part gone, there is no secret
        except keyring.errors.KeyringError:
            return ""

    def set(self, name: str, value: str) -> None:
        """A secret longer than one entry takes (a sign-in a place's own page was given) is kept in several."""
        import keyring

        self._forget_parts(name)
        if len(value) <= PART_CHARS and not self._parts(value):
            keyring.set_password(KEY_STORE, name, value)
            return
        parts = [value[at:at + PART_CHARS] for at in range(0, len(value), PART_CHARS)]
        if len(parts) > MAX_PARTS:
            raise ValueError("too long to keep")
        for at, part in enumerate(parts, start=1):
            keyring.set_password(KEY_STORE, f"{name}#{at}", part)
        keyring.set_password(KEY_STORE, name, f"{PARTS}{len(parts)}")

    def _forget_parts(self, name: str) -> None:
        import keyring

        try:
            count = self._parts(keyring.get_password(KEY_STORE, name) or "")
        except keyring.errors.KeyringError:
            return
        for at in range(1, count + 1):
            try:
                keyring.delete_password(KEY_STORE, f"{name}#{at}")
            except keyring.errors.KeyringError:
                pass

    def forget(self, name: str) -> None:
        import keyring

        self._forget_parts(name)
        try:
            keyring.delete_password(KEY_STORE, name)
        except keyring.errors.KeyringError:
            pass  # there was nothing saved, or no store to forget it from


class MemoryKeys:
    """Secrets held only while the program runs: a practice run, and the tests."""

    def __init__(self):
        self.held: dict[str, str] = {}

    def get(self, name: str) -> str:
        return self.held.get(name, "")

    def set(self, name: str, value: str) -> None:
        self.held[name] = value

    def forget(self, name: str) -> None:
        self.held.pop(name, None)


def connections_path() -> Path:
    """In the app's own folder, beside the workspace."""
    from ..noir import data_dir

    return data_dir() / FILE_NAME


def _utc() -> datetime:
    return datetime.now(timezone.utc)


class _OnThisComputer(HTTPServer):
    # Left at Python's usual, a second program could listen on the same port on Windows and neither would be told.
    allow_reuse_address = False


class _OnThisComputerV6(_OnThisComputer):
    address_family = socket.AF_INET6


class Wait:
    """One wait, on this computer only, for the user's browser to come back from a place's own
    sign-in. It answers one address and nothing else, to this computer alone, and writes
    nothing down: the address the browser asks for holds the code the sign-in gave."""

    def __init__(self, port: int, path: str, answer, seconds: float, late):
        self.port, self._path, self._answer, self._seconds, self._late = port, path, answer, seconds, late
        self.over = threading.Event()  # set once the port has been let go of
        self._servers: list[HTTPServer] = []
        self._timer: threading.Timer | None = None
        self._closed = False
        self._closing = threading.Lock()

    def _handler(self):
        wait = self

        class Handler(BaseHTTPRequestHandler):
            timeout = ANSWER_SECONDS  # an arrival that says nothing mustn't hold the wait

            def do_GET(self):
                asked = urlsplit(self.path)
                if asked.path != wait._path:
                    self.send_error(404)
                    return
                words, over = wait._answer({name: told[0] for name, told in parse_qs(asked.query).items() if told})
                body = PAGE.format(words=html.escape(words)).encode("utf-8")
                self.send_response(200)
                for name, value in (("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("Referrer-Policy", "no-referrer")):
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(body)
                if over:  # closed from another thread: this one is the one that is serving
                    threading.Thread(target=wait.close, name="noir-sign-in-over", daemon=True).start()

            def log_message(self, *told):
                pass  # the address asked for holds the sign-in's code: nothing of it is printed or kept

        return Handler

    def start(self) -> None:
        """Listen. An OSError means the port could not be had."""
        self._servers.append(_OnThisComputer(("127.0.0.1", self.port), self._handler()))
        try:  # a browser may look for "localhost" at the computer's other own address first
            self._servers.append(_OnThisComputerV6(("::1", self.port), self._handler()))
        except OSError:
            pass
        for server in self._servers:
            threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1}, name="noir-sign-in", daemon=True).start()
        self._clock()

    def _clock(self) -> None:
        self._timer = threading.Timer(self._seconds, self._late)
        self._timer.daemon = True
        self._timer.start()

    def again(self) -> bool:
        """The same wait, with its whole time before it once more. False when it is over."""
        with self._closing:
            if self._closed:
                return False
            if self._timer is not None:
                self._timer.cancel()
            self._clock()
        return True

    def close(self) -> None:
        with self._closing:
            if self._closed:
                return
            self._closed = True
        try:
            if self._timer is not None:
                self._timer.cancel()
            for server in self._servers:
                try:
                    server.shutdown()
                    server.server_close()
                except Exception:
                    pass
        finally:
            self.over.set()


def _rule(item: dict) -> tuple:
    """What a series of calendar events is known by: its place, its course and its name."""
    return (item.get("source", ""), item.get("course", ""), item.get("title", ""))


def _same_name(title) -> str:
    """A name as two places may write it: capitals, spaces and punctuation set aside. Not between
    two digits, where they change the number: "HW 1.2" and "HW 12" were one thing, and the one
    never handed in was shown as handed in. A letter's marks stay with it, in any script."""
    return _name_of(title if isinstance(title, str) else str(title or ""))  # a name that isn't text is never kept, but mustn't stop a listing


@functools.lru_cache(maxsize=4096)  # the same names, at every listing
def _name_of(title: str) -> str:
    out, gap = [], False
    for ch in unicodedata.normalize("NFC", title).casefold():
        if ch.isalnum() or unicodedata.category(ch).startswith("M"):
            if gap and out and out[-1].isdigit() and ch.isdigit():
                out.append(".")
            out.append(ch)
            gap = False
        else:
            gap = True
    return "".join(out)


def course_key(course) -> str:
    """A course as one course however its spaces and capitals are written ("BIO 201", "bio  201", "BIO201"), and
    nothing more: "Intro to C" and "Intro to C++" are two courses, and taken as one, one's list took the other's place."""
    return "".join(unicodedata.normalize("NFC", course if isinstance(course, str) else "").lower().split())


def _same_course(one: dict, other: dict) -> bool:
    return course_key(one.get("course", "")) == course_key(other.get("course", ""))


def _related(one: str, other: str) -> bool:
    """Two names as one thing's, the second once written with a date in it ("Reading quiz", "Reading quiz - Dec 21");
    never two whose numbers differ ("Quiz 1", "Quiz 10")."""
    short, long = sorted((one, other), key=len)
    return bool(short) and long.startswith(short) and not (short[-1].isdigit() and long[len(short):len(short) + 1].isdigit())


def _followed(before: list[dict], items: list[dict]) -> dict:
    """Things a place lists under another id than before, though they are the same things: {the id now: the thing before}.
    An id holds the course's name, and a day where two things share a name, so it moves when a course is renamed, when a
    namesake course or assignment comes or goes, and when one way in takes another's place. Each such move told every
    thing of a course as new and dropped its ticks. The same thing is one of the same course of the place's own and the
    same name, due at the same moment; else the only one of that course and name left on each side, its date having
    moved. A pasted thing, which has no course of the place's own, is known by its name and its due alone, and only when
    one thing answers to that. Never a guess between two, and never so for a place whose ids are its own (a course
    site's): there a thing gone and another come at the same hour are two things."""
    now, then = {item["id"] for item in items}, {one["id"] for one in before}
    gone, came, same = [one for one in before if one["id"] not in now], [item for item in items if item["id"] not in then], {}

    def take(old: dict, new: dict) -> None:
        same[new["id"]] = old
        gone.remove(old), came.remove(new)

    def named(one: dict) -> tuple:
        return one.get("own"), _same_name(one.get("title"))

    for old in [one for one in gone if one.get("own")]:
        fits = [new for new in came if named(new) == named(old) and new["due"] == old["due"]]
        if len(fits) == 1:
            take(old, fits[0])
    for old in [one for one in gone if one.get("own")]:
        if old in gone and len([one for one in gone if named(one) == named(old)]) == 1:
            fits = [new for new in came if named(new) == named(old)]
            if len(fits) == 1:
                take(old, fits[0])
    for old in [one for one in gone if not one.get("own") and one.get("pasted")]:
        # Among everything listed now, not only what came at this read: its thing may have been listed at an earlier one.
        fits = [new for new in items if new["due"] == old["due"] and new.get("day") == old.get("day") and _related(_same_name(new.get("title")), _same_name(old.get("title")))]
        if len(fits) == 1 and fits[0]["id"] not in same:
            same[fits[0]["id"]] = old
    return same


def _refound(before: list[dict], things: list[dict], same: dict) -> dict:
    """Things found again under another id, those with no date among them: {the id now: the thing before}. A thing with no
    date has an id that holds its course's name, like any other, so it moved when the course was renamed or a namesake
    course came or went; and one that is given a date, or loses it, moves from one list to the other. Each such move
    told an old grade as posted today and dropped the user's own word for the thing. The same thing is the only one of
    that course of the place's own and that name gone, and the only one come. Never a guess between two."""
    now, then, taken = {item["id"] for item in things}, {one["id"] for one in before}, {old["id"] for old in same.values()}
    named = lambda one: (one.get("own"), _same_name(one.get("title")))  # noqa: E731
    gone = [old for old in before if old["id"] not in now and old.get("own") and old["id"] not in taken]
    came = [new for new in things if new["id"] not in then and new["id"] not in same and new.get("own")]
    found = {}
    for old in gone:
        fits = [new for new in came if named(new) == named(old)]
        if len(fits) == 1 and len([one for one in gone if named(one) == named(old)]) == 1:
            found[fits[0]["id"]] = old
    return found


def _host_of(value) -> str:
    """An address as a page is shown it: its host alone. What is no address is shown as it is, or as nothing: it stops no listing."""
    if not isinstance(value, str):
        return ""
    try:
        return urlsplit(value).netloc or value
    except ValueError:
        return ""


def _day(item: dict) -> str:
    """The day a thing is due, on this computer's own calendar."""
    return item["due"][:10] if item.get("day") else datetime.fromisoformat(item["due"].replace("Z", "+00:00")).astimezone().date().isoformat()


def _by(item: dict) -> float:
    """When a thing is due, a day with no time being due by its end."""
    if item.get("day"):
        return datetime.fromisoformat(item["due"][:10] + "T23:59:59").astimezone().timestamp()
    return datetime.fromisoformat(item["due"].replace("Z", "+00:00")).timestamp()


def _pair(pasted: list[dict], others: list[dict], names: dict) -> tuple[list, list]:
    """A pasted thing and another place's thing are one only when the course, the name and the
    day all agree, the day and not the minute, since a calendar link drops the time of a thing
    due at 23:59. Then the other place's row stands for both, with the earlier time, and the
    word of whichever place says it is settled. A thing of the same name on another day stays
    two rows, each saying where else it is and when: a wrong pair would hide real work.
    Hands back the pairs, and what was pasted and is still a row of its own."""
    pairs, alone = [], []
    key = lambda one: (course_key(one.get("course", "")), _same_name(one["title"]))  # noqa: E731
    by_key: dict[tuple, list] = {}  # looked up, not searched: a listing is put together at every tick
    for other in others:
        if other.get("kind") != "event":
            by_key.setdefault(key(other), []).append(other)
    theirs = lambda one: [other for other in by_key.get(key(one), []) if not one.get("of") or other["source"] == one["of"]]  # noqa: E731
    same_as = lambda one: [other for other in theirs(one) if not other.get("merged_with")]  # noqa: E731
    for one in sorted(pasted, key=_by):
        match = next((other for other in same_as(one) if _day(other) == _day(one)), None)
        if match is None:
            alone.append(one)
            continue
        match["merged_with"] = True
        _join(one, match, names)
        pairs.append((one, match))
    # Where else a thing of the same name is, said only once every pair is made, and only when each place has one thing of that
    # name in all: said before, a row of both places named another assignment's date; and of a weekly one, the weeks left over
    # after one was paired were told they were each other, a week apart.
    mates = Counter(key(one) for one in pasted)
    for one in alone:
        same = theirs(one)
        if len(same) == 1 and mates[key(one)] == 1 and not same[0].get("merged_with"):
            one["twin"] = {"name": names.get(same[0]["source"], ""), "due": same[0]["due"], "day": same[0]["day"]}
            same[0]["twin"] = {"name": names.get(one["source"], ""), "due": one["due"], "day": one["day"]}
    for other in others:
        other.pop("merged_with", None)
    return pairs, alone


def _join(one: dict, match: dict, names: dict) -> None:
    """One place's thing made part of another place's row, which then stands for both: with the earlier time, the word of
    whichever place says it is settled, the way to the thing at each place, and the grade and score of whichever place
    posted one."""
    match["also"] = [*match.get("also", []), names.get(one["source"], "")]
    match["merged"] = [*match.get("merged", []), one["id"]]
    if one.get("due") and (not match.get("due") or _by(one) < _by(match)):
        match["due"], match["day"] = one["due"], one["day"]
    if match.get("state") not in SETTLED and (one.get("state") in SETTLED or not match.get("state")) and one.get("state"):
        match["state"] = one["state"]
        if one.get("pasted"):
            match["pasted"] = one["pasted"]  # where it stands is the paste's word, as it was then
        if one.get("ticks"):
            match["ticks"] = True  # where it stands is that place's word alone: the user may know better
    if one.get("first"):
        match["first"] = one["first"]  # new on the place that told of it, whichever row it is shown on
    if one.get("link") and one["link"] != match.get("link"):
        # The row's own link is its place's: the way to the thing at the other place goes with it, or a grade posted
        # there could only be opened where nothing knows of it (a calendar's entry).
        match["links"] = [*match.get("links", []), {"source": one["source"], "link": one["link"]}]
    if one.get("graded"):
        if not match.get("graded"):
            match["graded_at"] = one["source"]  # which place told of the grade
        match["graded"] = True  # a grade posted at either place is posted
        if one.get("posted") and not match.get("posted"):
            match["posted"] = one["posted"]
        if one.get("score") and not match.get("score"):
            match["score"], match["score_at"] = one["score"], one["source"]  # the score is shown where the grade is: on the one row both places make
        elif one.get("score") and not _same_score(one["score"], match["score"]):
            match["other_score"] = {"source": one["source"], "name": names.get(one["source"], ""), "score": one["score"]}  # the two places disagree: said, never settled by a guess


A_SECTION = re.compile(r"(?i)[a-z]{1,2}\d{0,2}|\d{1,3}")


def _section_of(full: str, short: str) -> bool:
    """Whether one place's name for a course is another's with its section after it ("BIO 201 A" for "BIO 201"). Only for a
    name that holds the course's number: "BIO" is not "BIO 201"."""
    words = full.split()
    return len(words) > 1 and bool(re.search(r"\d", short)) and bool(A_SECTION.fullmatch(words[-1])) and course_key(" ".join(words[:-1])) == course_key(short)


def _same_score(one: str, other: str) -> bool:
    """Whether two places' scores for one thing say the same: the same share of the points, to a tenth of a percent."""
    mine, theirs = grading.points_of(one), grading.points_of(other)
    return bool(mine and theirs) and abs(mine[0] / mine[1] - theirs[0] / theirs[1]) < 0.001 if mine and theirs else one == other


def _same_term(one: dict, other: dict, placed: dict | None = None) -> bool:
    """Two things can be one only within a term: a course taken twice has work of the same names. Two names are two terms only where
    both say which season they are of: beside a course site's "Default Term", another place's "Fall 2026" is no other term. Where that
    place has the course in two terms, it is one of them (`placed`, by course): both were it, and last term's scores were in this one's grade."""
    if not one.get("term") or not other.get("term"):
        return True
    mine, theirs = terms.key_of(one["term"]), terms.key_of(other["term"])
    if mine == theirs:
        return True
    said = [each for each in (terms.said(one["term"]), terms.said(other["term"])) if each]
    is_of = (placed or {}).get(course_key(one.get("course") or other.get("course") or ""))
    return len(said) < 2 and (not said or not is_of or said[0] == is_of)


def _across(lists: dict, beside: set, names: dict, on, placed: dict | None = None) -> None:
    """What the pairing of each list by itself leaves apart, put together (24 December 2026): a thing one place lists with
    no date (an exam whose scores were posted) and the other place's thing of that name; and a thing on today's list for
    its grade just posted whose other half is among the course's older work. A dated thing goes with one on the same day.
    One with no date goes only where each place has a single thing of that course and name: never a guess between two.
    The row both make stands where its date and its grade put it (`on`): the list of what is due, or the older work."""
    key = lambda one: (course_key(one.get("course", "")), _same_name(one["title"]))  # noqa: E731
    others: dict[tuple, list] = {}
    for name in ("items", "older", "loose"):
        for row in lists[name]:
            if row["source"] not in beside and row.get("kind") != "event":
                others.setdefault(key(row), []).append(row)
    alone = [(name, row) for name in ("items", "older", "loose") for row in lists[name] if row["source"] in beside]
    mates = Counter((row["source"], key(row)) for _, row in alone)
    where = lambda row: next(name for name in ("items", "older", "loose") if any(each is row for each in lists[name]))  # noqa: E731
    for name, one in alone:
        found = [other for other in others.get(key(one), []) if (not one.get("of") or other["source"] == one["of"]) and names.get(one["source"], "") not in other.get("also", []) and _same_term(one, other, placed)]
        match = next((other for other in found if one.get("due") and other.get("due") and _day(other) == _day(one)), None)
        if match is None and len(found) == 1 and mates[(one["source"], key(one))] == 1 and not (one.get("due") and found[0].get("due")):
            match = found[0]  # one of the two has no date, and each place has just this one thing of the name
        if match is None:
            continue
        at = where(match)
        _join(one, match, names)
        lists[name][:] = [row for row in lists[name] if row is not one]
        to = ("items" if on(match) else "older") if match.get("due") else "loose"
        if to != at:
            lists[at][:] = [row for row in lists[at] if row is not match]
            lists[to].append(match)
    # Then one piece of work each place names or dates in its own way, whichever list each half stands on.
    left = [row for name in ("items", "older") for row in lists[name] if row["source"] in beside]
    for one, match in _near(left, [row for name in ("items", "older") for row in lists[name] if row["source"] not in beside], names, placed):
        for name in ("items", "older"):
            lists[name][:] = [row for row in lists[name] if row is not one and row is not match]
        lists["items" if on(match) else "older"].append(match)
    for name in ("items", "older"):
        lists[name].sort(key=lambda item: (item["due"][:10], item["due"], item["title"]))


def _near(alone: list[dict], others: list[dict], names: dict, placed: dict | None = None) -> list[tuple[dict, dict]]:
    """What the same name on the same day leaves apart: one piece of work both places list, each in its own way (alike.py). Two are one
    only within a day of each other, and only where each is the only one of its place that fits: never a guess between two. The row both
    make goes by the earlier time, and says the other place's where that is another day (27 December 2026: 27 pieces of work of the user's
    own courses stood twice, a place's quarter of an hour past midnight being another day than the course site's 23:59)."""
    by_course: dict[str, list] = {}
    for other in others:
        if other.get("kind") != "event" and other.get("due"):
            by_course.setdefault(course_key(other.get("course", "")), []).append(other)
    fits: list[tuple[dict, list]] = []
    for one in alone:
        if one.get("due") and one.get("kind") != "event":
            fits.append((one, [other for other in by_course.get(course_key(one.get("course", "")), [])
                               if (not one.get("of") or other["source"] == one["of"]) and names.get(one["source"], "") not in other.get("also", []) and abs(_by(other) - _by(one)) < alike.WITHIN_HOURS * 3600
                               and _same_term(one, other, placed) and alike.alike(one["title"], other["title"], one.get("course", ""))]))
    wanted = Counter((one["source"], id(other)) for one, found in fits for other in found)
    pairs = []
    for one, found in fits:
        if len(found) != 1 or wanted[(one["source"], id(found[0]))] != 1:
            continue
        match = found[0]
        later = max((one, match), key=_by)
        apart = {"name": names.get(later["source"], ""), "due": later["due"], "day": later["day"]} if _day(one) != _day(match) else None
        _join(one, match, names)
        if apart:
            match["twin"] = apart
        pairs.append((one, match))
    return pairs


def _readable(item: dict, key: str) -> bool:
    """Whether a kept thing can be listed: a file changed by hand may say anything, and mustn't stop the window."""
    try:
        if item.get("source") != key or not all(isinstance(item.get(name), str) for name in ("id", "title", "due", "state")):
            return False
        if not all(isinstance(item.get(name, ""), str) for name in ("course", "kind", "link", "of", "pasted", "ref", "own", "first", "posted", "score", "term", "group", "paper", "moved", "was", "site", "said")) or not isinstance(item.get("day"), bool):
            return False
        if not isinstance(item.get("graded", False), bool) or not isinstance(item.get("nothing", False), bool):
            return False
        _by(item), _day(item)  # a year Windows' clock can't place (1900, 9999) raises its own kind of error, and is passed over too
    except Exception:
        return False
    return True


def _loose_ok(item, key: str) -> bool:
    """Whether a kept thing with no date can be listed: as `_readable`, for a thing that has no day to be placed by."""
    return (isinstance(item, dict) and item.get("source") == key and item.get("due") == "" and all(isinstance(item.get(name), str) for name in ("id", "title", "state"))
            and all(isinstance(item.get(name, ""), str) for name in ("course", "kind", "link", "own", "first", "posted", "score", "term", "group")) and isinstance(item.get("graded", False), bool)
            and isinstance(item.get("nothing", False), bool))


def _follows(told) -> dict:
    """The courses kept up with at a place, as kept: anything else in a file changed by hand is passed over."""
    def words(value, most=MAX_TITLE):
        return value[:most] if isinstance(value, str) else ""

    def had(value, names):
        return {ident: {name: (one.get(name) if isinstance(one.get(name), int) and not isinstance(one.get(name), bool) else 0) if name == "words" else words(one.get(name), 400) for name in names}
                for ident, one in value.items() if isinstance(ident, str) and isinstance(one, dict)} if isinstance(value, dict) else {}

    kept = {}
    for key, one in (told.items() if isinstance(told, dict) else ()):
        if not isinstance(key, str) or not isinstance(one, dict) or not words(one.get("course")):
            continue
        groups = [{"id": words(group.get("id")), "name": words(group.get("name"))} for group in one.get("groups") or [] if isinstance(group, dict) and words(group.get("id"))] if isinstance(one.get("groups"), list) else []
        left = one.get("left")
        kept[key] = {"course": words(one["course"], MAX_COURSE), "groups": groups[:MAX_GROUPS], "since": words(one.get("since")), "got": had(one.get("got"), ("name", "file", "words", "when")),
                     "none": had(one.get("none"), ("name", "when", "why")), "checked": words(one.get("checked")), "error": words(one.get("error"), 400), "partly": one.get("partly") is True,
                     "left": left if isinstance(left, int) and not isinstance(left, bool) else 0,
                     # Everything listed there: its name, when it was, how long it is, and when Noir first saw it, where that is news.
                     "rows": {ident: {**line, "minutes": minutes if isinstance(minutes, int) and not isinstance(minutes, bool) else 0}
                              for ident, line in had(one.get("rows"), ("name", "at", "seen")).items() for minutes in [one["rows"][ident].get("minutes")]},
                     # Found by Noir and not chosen by hand (`auto`): from which day its things are this term's, and which term that is.
                     **({"auto": True, "from": words(one.get("from")), "term": words(one.get("term"), 60)} if one.get("auto") is True else {})}
    return kept


def _looked(told) -> dict:
    """The courses whose own group was looked for and not found, as kept: when, and the ones that fit equally well."""
    words = lambda value, most=MAX_TITLE: value[:most] if isinstance(value, str) else ""  # noqa: E731
    return {key: {"course": words(one["course"], MAX_COURSE), "when": words(one.get("when")),
                  "choices": [{"id": words(each.get("id")), "name": words(each.get("name"))} for each in one["choices"] if isinstance(each, dict) and words(each.get("id"))][:MAX_GROUPS] if isinstance(one.get("choices"), list) else []}
            for key, one in told.items() if isinstance(key, str) and isinstance(one, dict) and words(one.get("course"))} if isinstance(told, dict) else {}


def _named_lines(told) -> list[dict]:
    """The courses a place read whole names, as kept: each its short name, its whole one and its term."""
    words = lambda value, most=MAX_TITLE: value[:most] if isinstance(value, str) else ""  # noqa: E731
    return [{"course": words(one["course"], MAX_COURSE), "full": words(one.get("full")), "term": words(one.get("term"), 60)} for one in told if isinstance(one, dict) and words(one.get("course")).strip()][:MAX_RULES] if isinstance(told, list) else []


def _host_lines(told) -> dict:
    return {host[:200]: n for host, n in list(told.items())[:MAX_RULES] if isinstance(host, str) and isinstance(n, int) and not isinstance(n, bool)} if isinstance(told, dict) else {}


def _lately_graded(item: dict, now: datetime) -> bool:
    """Whether a grade Noir first saw posted in the last GRADE_DAYS is this thing's. Such a thing is listed however long ago
    it was due: work is often graded weeks after it was handed in, which is further back than anything is listed, and its
    grade was written down and told to nobody."""
    if not (item.get("graded") and item.get("posted")):
        return False
    try:
        return now - datetime.fromisoformat(item["posted"].replace("Z", "+00:00")) < timedelta(days=GRADE_DAYS)
    except (ValueError, TypeError):
        return False


def _since(now: datetime) -> str:
    """The first day listed, for every place at every listing: as far back as a place is asked about, and no further, so an old
    "No Submission" doesn't stay overdue all term; and at the same moment for all, or past midnight a row both list lost the
    paste's word and showed the other place's "missing" until that place was read again."""
    return (now - timedelta(days=canvas.BACK_DAYS)).astimezone().date().isoformat()


def _list_line(told: dict) -> dict:
    """A pasted list's line as kept: when, how many and for which place; anything else in a file changed by hand is passed over."""
    count = told.get("count")
    return {"when": told.get("when") if isinstance(told.get("when"), str) else "", "count": count if isinstance(count, int) and not isinstance(count, bool) else 0,
            "of": told.get("of") if isinstance(told.get("of"), str) else ""}


def _course_line(told: dict) -> dict:
    """One of a place's own courses as kept: its number and names there, and how its last reading went."""
    left = told.get("left")
    return {"id": told["id"], "name": told["name"][:MAX_COURSE], "full": told.get("full") if isinstance(told.get("full"), str) else "",
            "term": told.get("term") if isinstance(told.get("term"), str) else "", "unread": told.get("unread") is True,
            "left": left if isinstance(left, int) and not isinstance(left, bool) else 0}


def _term_lines(told) -> list[dict]:
    """The terms a place told of, as kept: each a name and its dates as words; anything else is passed over."""
    words = lambda value: value[:60] if isinstance(value, str) else ""  # noqa: E731
    return [{"name": words(one["name"]), "start": words(one.get("start")), "end": words(one.get("end")), **({"closed": True} if one.get("closed") is True else {})} for one in told if isinstance(one, dict) and isinstance(one.get("name"), str) and one["name"].strip()][:terms.MAX_TERMS] \
        if isinstance(told, list) else []


def _paper_lines(told) -> dict:
    """The assignments' PDFs fetched from a place, as kept: anything else in a file changed by hand is passed over."""
    words = ("name", "file", "mark", "when", "course", "why")
    return {key: {name: one[name] for name in words if isinstance(one.get(name), str)} for key, one in told.items() if isinstance(key, str) and isinstance(one, dict)} if isinstance(told, dict) else {}


def _course_lines(told) -> list[dict]:
    return [_course_line(one) for one in told if isinstance(one, dict) and isinstance(one.get("id"), str) and isinstance(one.get("name"), str) and one["name"]] if isinstance(told, list) else []


class Connections(CourseSites):
    def __init__(self, path: Path | None = None, keys=None, get=None, now=None, practice: bool = False, opener=None, helper=None, own=None):
        self.practice = practice
        # What opens a place's own sign-in page in a window: opener(name, address, on_page, on_closed) -> something with close()
        # and show(). on_page(url, cookies) is told each page the window reaches, `cookies` being a call that hands back what
        # the window holds for it; on_closed() that the user shut it. None where there is no window to open.
        self._opener = opener
        self._path = None if practice else (path or connections_path())
        self._keys = keys or (MemoryKeys() if practice else PasswordStore())
        self._get = get  # a stand-in for the internet; None is the internet itself
        self._now = now or _utc
        # The helper in the user's own browser, as Noir sees it: whether it is there, and what it read (concierge/browser).
        self._helper = helper or (PracticeHelper(self._now) if practice else Helper(self._path.parent / SCHOOL, now=self._now))
        # A browser of Noir's own, which the user signs in to once and Noir then reads with by itself (concierge/browser/own.py).
        self._own = own or (PracticeOwn(self._now) if practice else OwnBrowser(self._path.parent / OWN_FOLDER, now=self._now))
        self._fills = False  # whether the helper puts answers in hand-in pages: a yes of its own, kept with the hand-ins (concierge/hand_in.py)
        self._lock = threading.RLock()  # what is kept
        self._one_check = threading.Lock()  # one read of the places at a time
        self._stop = threading.Event()
        self._asking = threading.Lock()  # one question at a time to a place the user signed in to: its pass may change with each
        self._signing: dict[str, dict] = {}  # a sign-in being waited for, or how the last one failed, by place
        self._given: dict[str, list[str]] = {}  # the marks lately given to sign-ins in the browser, by place, and the one that was taken:
        self._took: dict[str, str] = {}  # so a tab that comes back late, or is loaded again, is told what it is. In memory only, and told to no page
        self._hosts: dict[str, str] = {}  # in memory only: the host of a link kept for a place, looked at once after each change
        self._placed: dict[str, str] = {}  # which term a course is of where its site doesn't say (_placed_terms)
        self._held_shut = False  # the kept file was there and couldn't be read: it is never written over
        self._detail: dict[tuple, dict] = {}  # in memory only: how each course's grade was worked out at the last listing, for its page
        self._ai: dict[str, tuple[str, list]] = {}  # what each reading says of using AI, by the reading it was found in
        self._told_of: dict[str, tuple] = {}  # each course's syllabus by its paragraphs, by the reading it was found in, with what it was asked already
        self._held: dict[str, dict] = {}  # in memory only: each signed-in place's pass for the hour
        self._waits: list[Wait] = []  # the waits that still have a port
        self._tell = None  # who is told when something changed with nobody asking
        self._one_gather = threading.Lock()  # one gathering at a time of what the followed courses have that is new
        self._gathering: set = set()  # the (place, course) being gathered now, for a page to say so
        self._wanted: list = []  # the gatherings asked for (place, course; "" for every one), taken in turn by the one that runs
        self._waiting: set = set()  # the (place, course) waiting their turn, which a page says are being fetched too
        self._finding: set = set()  # the places being asked now which of their groups are the courses' own
        self._texts: dict[tuple, dict] = {}  # in memory only: what a practice run fetched, which keeps no file
        self._start_sites()  # the websites courses keep outside their course site (course_sites.py)
        self._state = self._read_file()
        # A tick an earlier build kept under one id of a row both places list goes under each at once: spread only at a read, it
        # came too late when that read was the one in which the other place moved or dropped the thing (the third review).
        try:
            self._spread()
        except Exception:
            pass  # a file this can't make sense of is read as it is; nothing is written until something changes
        self._let_typed()

    # ------------------------------------------------------------ what is kept

    def _read_file(self) -> dict:
        self._marks = {"done": {}, "ignored": {}, "hidden": [], "kept": [], "sorts": {}, "whole": [], "shares": {}, "placed": {}, "sites": [], "dates": {}, "gone": {}, "away": []}
        if self._path is None:
            return {}
        for tried in range(READ_TRIES):
            try:
                kept = json.loads(self._path.read_text(encoding="utf-8"))
                break
            except FileNotFoundError:
                return {}
            except OSError:
                # Another program has it open (a virus scanner, a backup). Taken for "there is none yet", everything was written over at the
                # first change (review, 26 December 2026). It is waited for a moment; after that nothing is written this time Noir is open.
                if tried + 1 == READ_TRIES:
                    self._held_shut = True
                    return {}
                time.sleep(READ_WAIT)
            except ValueError:
                kept = None
                break
        if isinstance(kept, dict) and kept.get("version") == VERSION and isinstance(kept.get("connections"), dict):
            state = {key: one for key, one in kept["connections"].items() if key in CATALOG and isinstance(one, dict) and CATALOG[key].way(one.get("way"))}
            for key, one in state.items():  # a file changed by hand mustn't stop the window: what isn't an item is passed over
                # Each setting kept as words: a list or a number where an address was stopped every listing (the third review).
                one["values"] = {slot: value for slot, value in one["values"].items() if isinstance(slot, str) and isinstance(value, str)} if isinstance(one.get("values"), dict) else {}
                items = [{name: value for name, value in item.items() if name not in WORKED_OUT} for item in one.get("items") or [] if isinstance(item, dict)] if isinstance(one.get("items"), list) else []
                one["items"] = [item for item in items if _readable(item, key)]
                if "loose" in one:
                    one["loose"] = [{name: value for name, value in item.items() if name not in WORKED_OUT} for item in one["loose"] if _loose_ok(item, key)] if isinstance(one["loose"], list) else []
                if "follows" in one:
                    one["follows"] = _follows(one["follows"])
                if "looked" in one:
                    one["looked"] = _looked(one["looked"])
                if key == websites.KEY:
                    one["sites"] = sound_sites(one.get("sites"))
                if "skip" in one:
                    one["skip"] = [name for name in one["skip"] if isinstance(name, str)][-MAX_RULES:] if isinstance(one["skip"], list) else []
                if "named" in one:
                    one["named"] = _named_lines(one["named"])
                if "hosts" in one:
                    one["hosts"] = _host_lines(one["hosts"])
                if "lists" in one:
                    one["lists"] = {course: _list_line(told) for course, told in one["lists"].items() if isinstance(course, str) and isinstance(told, dict)} if isinstance(one["lists"], dict) else {}
                if "courses" in one:
                    one["courses"] = _course_lines(one["courses"])
                if "papers" in one:
                    one["papers"] = _paper_lines(one["papers"])
                if "terms" in one:
                    one["terms"] = _term_lines(one["terms"])
                if "makeup" in one:
                    one["makeup"] = makeup_lines(one["makeup"])
                if "was" in one:
                    one["was"] = [item for item in one["was"] if isinstance(item, dict) and _readable(item, key)] if isinstance(one["was"], list) else []
                    if not one["was"]:
                        del one["was"]
                if "goes" in one:
                    one["goes"] = {ident: {"course": told.get("course") if isinstance(told.get("course"), str) else "", "of": told.get("of") if isinstance(told.get("of"), str) else ""}
                                   for ident, told in one["goes"].items() if isinstance(ident, str) and isinstance(told, dict)} if isinstance(one["goes"], dict) else {}
            marks = kept.get("marks") if isinstance(kept.get("marks"), dict) else {}
            done = marks.get("done") if isinstance(marks.get("done"), dict) else {}
            self._marks["done"] = {key: when for key, when in done.items() if isinstance(key, str) and isinstance(when, str)}
            left = marks.get("ignored") if isinstance(marks.get("ignored"), dict) else {}
            self._marks["ignored"] = {key: when for key, when in left.items() if isinstance(key, str) and isinstance(when, str)}
            chosen = marks.get("sorts") if isinstance(marks.get("sorts"), dict) else {}
            self._marks["sorts"] = {key: sort for key, sort in chosen.items() if isinstance(key, str) and sort in (*sorts.CHOICES, sorts.EVENT)}
            self._marks["away"] = hiding.sound(marks.get("away"))  # the courses the user hid
            for name in ("hidden", "kept"):
                rules = marks.get(name) if isinstance(marks.get(name), list) else []
                self._marks[name] = [list(rule) for rule in rules if isinstance(rule, list) and len(rule) == 3 and all(isinstance(part, str) for part in rule)]
            self._marks["whole"] = [ident for ident in marks.get("whole") if isinstance(ident, str)][-MAX_MARKS:] if isinstance(marks.get("whole"), list) else []
            # The course websites they were offered and left, and the rows that go by a website's date.
            self._marks["sites"] = [key for key in marks.get("sites") if isinstance(key, str)][-MAX_RULES:] if isinstance(marks.get("sites"), list) else []
            self._marks["dates"] = {ident: "site" for ident, which in marks["dates"].items() if isinstance(ident, str) and which == "site"} if isinstance(marks.get("dates"), dict) else {}
            # The user's own word on a course's grade: its parts with their shares, and which part a score is in.
            said = marks.get("shares") if isinstance(marks.get("shares"), dict) else {}
            self._marks["shares"] = {course: grading.shares_of(parts) for course, parts in list(said.items())[-MAX_RULES:] if isinstance(course, str) and grading.shares_of(parts)}
            placed = marks.get("placed") if isinstance(marks.get("placed"), dict) else {}
            self._marks["placed"] = {ident: part for ident, part in list(placed.items())[-MAX_MARKS:] if isinstance(ident, str) and isinstance(part, str) and part}
            gone = marks.get("gone") if isinstance(marks.get("gone"), dict) else {}
            self._marks["gone"] = {ident: list(told) for ident, told in list(gone.items())[-MAX_MARKS * 3:] if isinstance(ident, str) and isinstance(told, list) and len(told) == 2 and all(isinstance(one, str) for one in told)}
            return state
        try:  # not ours to throw away: set aside under another name
            self._path.replace(self._path.with_name(self._path.name + ".unreadable"))
        except OSError:
            pass
        return {}

    def _write_file(self) -> None:
        self._hosts.clear()  # what is connected changed: a kept link's host is looked at again
        if self._path is None or self._held_shut:
            return
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            draft = self._path.with_name(self._path.name + ".writing")
            kept = {"version": VERSION, "connections": self._state}
            if any(self._marks.values()):  # only once the user has chosen something: a file with none is as it always was
                kept["marks"] = {name: value for name, value in self._marks.items() if name not in ("ignored", "sorts", "whole", "shares", "placed", "sites", "dates", "gone", "away") or value}
            draft.write_text(json.dumps(kept), encoding="utf-8")
            os.replace(draft, self._path)
        except OSError:
            pass  # a full disk mustn't stop the window: what was read is still shown

    def _stand_in(self, place: Connection):
        """What stands in for the internet: a test's, a practice run's made-up place, or nothing."""
        return self._get or (place.practice(self._now()) if self.practice and place.practice else None)

    # ------------------------------------------------------------ what a window is told

    def _told(self, place: Connection) -> dict:
        one = self._state.get(place.key)
        way = place.way(one["way"]) if one else None
        # An address is shown by its host alone; a secret is never shown, nor handed to a page at all.
        shown = {setting.slot: _host_of(one["values"].get(setting.slot, "")) for setting in (way.settings if way else ()) if setting.kind != SECRET} if one else {}
        # Where the place is, by its host alone, for another way in that asks for its address: what was typed, else the host of a link kept for it.
        site = (next((host for slot, host in shown.items() if host and slot == "address"), "") or self._host_kept(place, way, one)) if one and way else ""
        signing = self._signing.get(place.key)
        gives = place.gives
        # Read by a browser of Noir's own: how it stands, and what it needs of the user in a sentence. Never anything of the sign-in.
        own = {**self._own.status(), "mark": str(hash(self._own.changed()))} if one and way and way.own else None
        needs = OWN_NEEDS.get(own["state"], "").format(name=place.name) if own else ""
        among = self._site_among(place)
        fresh = moment(self._now() - timedelta(days=FRESH_DAYS))
        return {
            "key": place.key, "name": place.name, "about": place.about, "leaves": place.leaves,
            "gives": {"what": gives.what, "listed": gives.listed, "paste": gives.paste, "placeholder": gives.placeholder,
                      # Whether a course can be kept up with here, what a group is called, and what keeping up reads.
                      **({"grouped": gives.grouped, "follows": gives.follows} if gives.grouped and place.within else {}),
                      # Whether every course's own can be found on one yes, what that does, and the button that is the yes.
                      **({"finds": gives.finds, "find": gives.find} if gives.finds and place.search else {})} if gives else None,
            "pastes": {"what": place.pastes.what, "how": place.pastes.how, "placeholder": place.pastes.placeholder, "stale": place.pastes.stale} if place.pastes else None,
            "ways": [{"key": each.key, "label": each.label, "title": each.title, "about": each.about, "reads": each.reads, "states": each.states, "note": each.note,
                      "due": each.due, "signs_in": each.signs_in, "pasted": each.pasted, "window": each.window, "helper": each.helper, "own": each.own, "offer": each.offer,
                      # What a way says of itself before it opens anything, for the page to say and the user to agree to.
                      "consent": {"title": each.consent.title, "told": [list(pair) for pair in each.consent.told], "warning": each.consent.warning,
                                  "agree": each.consent.agree, "go": each.consent.go, "waiting": each.consent.waiting} if each.consent else None,
                      "settings": [{"slot": s.slot, "label": s.label, "kind": s.kind, "where": s.where, "placeholder": s.placeholder,
                                    "before": s.before, "copy": [list(pair) for pair in s.copy], "usual": s.usual,
                                    # Its address, where the courses Noir has read already link to it: the host, and the place whose courses they are.
                                    **({"found": among} if s.kind == ADDRESS and among else {})} for s in each.settings]}
                     for each in place.ways],
            "state": {"connected": bool(one), "way": one["way"] if one else "", "label": way.label if way else "", "reads": way.reads if way else "", "states": bool(way and way.states),
                      "due": bool(way and way.due), "signs_in": bool(way and way.signs_in), "gives": bool(one and gives and place.fetch and way and way.gives),
                      "shown": shown, "site": site, "since": one.get("since", "") if one else "", "checked": one.get("checked", "") if one else "",
                      "found": one.get("found", "") if one else "", "error": (needs or one.get("error", "")) if one else "", "count": len(one.get("items", [])) if one else 0,
                      "pasted": bool(way and way.pasted), "window": bool(way and way.window),
                      # Read by the helper in the user's browser: whether it is there, how each site it reads stands, and the steps to add it.
                      # `mark` differs whenever the helper wrote a reading or a file, so a page knows to ask again what a thing asks.
                      **({"helper": {**self._helper.status(), "mark": str(hash(self._helper.changed()))}} if one and way and way.helper else {}),
                      **({"own": own} if own else {}),
                      # The trouble is that the place no longer takes the sign-in: for a place read on a timer, only when it said so.
                      "out": bool(one and one.get("error") and way and way.signs_in and (one.get("out") or not way.due)) or bool(own and own["state"] == "signed_out"),
                      "stopped": bool(one and one.get("stopped")) or bool(own and own["state"] == "stopped"),  # it turned Noir away: not asked again until the user asks
                      "every": CHECK_SECONDS if way and way.due and not way.pasted else 0,  # how often it is read again while a window is open
                      # What Noir can now also do there, which the user agreed to before it could: said beside one button, and not done until it is pressed.
                      **({"grew": {"says": way.consent.grew, "go": way.consent.grow, **({"quiet": True} if way.consent.quiet else {})}} if one and self._grew(way, one) else {}),
                      # For a place that hands out assignments' PDFs: how many were brought in from there.
                      **({"papers": sum(1 for told in (one.get("papers") or {}).values() if told.get("file"))} if one and place.paper and way and way.consent else {}),
                      # Each course's pasted list: when it was pasted and how many it held. Never what it said.
                      "lists": [{"course": course, **_list_line(told)} for course, told in sorted((one or {}).get("lists", {}).items())],
                      # The place's own courses, for one read course by course: how many things each has, and which of the user's courses it is.
                      "courses": self._courses(place.key, one) if one else [],
                      # The courses kept up with here: which groups, how much was fetched, and the folder it is kept in. Never what it says.
                      **({"follows": [{"course": told["course"], "groups": [group["name"] for group in told["groups"]], "count": len(told["got"]), "none": len(told["none"]),
                                       "checked": told["checked"], "error": told["error"], "partly": told["partly"], "left": told["left"], "auto": bool(told.get("auto")),
                                       # What was first listed there in the last days, for a page to say what is new.
                                       "fresh": [] if self._apart(told["course"], told.get("term") or "") else [{"id": ident, "name": line["name"], "at": line["at"], "seen": line["seen"], "words": ident in told["got"]} for ident, line in told.get("rows", {}).items() if line["seen"] and line["seen"] >= fresh][:MAX_GROUPS * 4],
                                       "folder": str(self._course_dir(place.key, told["course"])) if self._path else "", "busy": (place.key, ckey) in self._gathering or (place.key, ckey) in self._waiting}
                                      for ckey, told in sorted(one["follows"].items())]} if one and one.get("follows") else {}),
                      # Whether each course's own group is looked for here on the user's one yes, and the courses none was found for,
                      # with the ones that fit equally well.
                      **({"finds": bool(one.get("finds")), "finding": place.key in self._finding, "find_error": one.get("find_error", "") if isinstance(one.get("find_error", ""), str) else "",
                          "looked": [{"course": told["course"], "when": told["when"], "choices": [each["name"] for each in told["choices"]]} for _, told in sorted((one.get("looked") or {}).items())]}
                         if one and place.search and way and way.gives else {}),
                      # A sign-in being waited for, or why the last one came to nothing. Never its address, its code or what was typed.
                      # `window`, only for one in a window Noir opened: there is no browser to look in, and a window to bring forward.
                      "signing": {"way": signing["way"], "waiting": not signing.get("failed"), "why": signing.get("why", ""),
                                  # The browser came back with something else while Noir waits: what that was, and what to check.
                                  **({"back": signing["back"]} if signing.get("back") else {}),
                                  **({"window": True} if place.way(signing["way"]) and (place.way(signing["way"]).window or place.way(signing["way"]).own) else {}),
                                  # Noir's own browser, once its window is closed: the site is being asked who is there, and nothing is to do.
                                  **({"says": self._own.status()["says"]} if signing.get("cancel") and not signing.get("failed") and self._own.status()["state"] == "checking" else {})}
                      if signing else None},
        }

    def _site_among(self, place: Connection) -> dict | None:
        """Where a place is, told by the links in the courses Noir has read already: the host most of them link to, and the
        place whose courses they are. Only a host the place's own declaration says is one of its schools'."""
        found: Counter = Counter()
        source = {}
        for key, one in self._state.items() if place.site else ():
            for host, n in (one.get("hosts") or {}).items():
                if key != place.key and re.fullmatch(place.site, host) and not (place.not_site and re.fullmatch(place.not_site, host)):
                    found[host] += n
                    source.setdefault(host, CATALOG[key].name)
        host = min(found, key=lambda each: (-found[each], each)) if found else ""
        return {"host": host, "from": source[host]} if host else None

    @staticmethod
    def _grew(way, one: dict) -> bool:
        """Whether what this way does has grown since the user agreed to it."""
        kept = one.get("terms_agreed", 1)
        return bool(way and way.consent and way.consent.grew and (kept if isinstance(kept, int) and not isinstance(kept, bool) else 1) < way.consent.terms)

    def agree(self, key: str) -> dict:
        """The user's yes to what a place's way in can now also do. It is done from then on, and once now."""
        place = CATALOG.get(str(key))
        with self._lock:
            one = self._state.get(place.key) if place else None
            way = place.way(one["way"]) if one else None
            if not one or not self._grew(way, one):
                return {"ok": False, "why": NOTHING_TO_AGREE}
            one["terms_agreed"] = way.consent.terms
            self._write_file()
        self._let_typed()
        if way.helper and not self.practice:
            self._helper.want(read=True)  # the helper reads when it is asked to; Noir's own browser is asked by the check
        self.check(place.key, asked=True)
        return {"ok": True, "listing": self.listing()}

    # ------------------------------------------------------------ what the user typed there

    @staticmethod
    def _covers_typed(way, one: dict) -> bool:
        """Whether the yes the user gave to this way in covers what they typed at the place."""
        kept = one.get("terms_agreed", 1)
        return bool(way and way.whole and way.consent and way.consent.typed and isinstance(kept, int) and not isinstance(kept, bool) and kept >= way.consent.typed)

    def _let_typed(self) -> None:
        """Tell what reads a place whole whether it may hand on what the user typed there: only what is connected now, and only by that yes."""
        with self._lock:
            ways = [(CATALOG[key].way(one.get("way")), one) for key, one in self._state.items()]
            allowed = {"own": False, "helper": False}
            for way, one in ways:
                if self._covers_typed(way, one):
                    allowed["own" if way.own else "helper"] = True
        for reader, on in ((self._own, allowed["own"]), (self._helper, allowed["helper"])):
            try:
                reader.let_typed(on)
            except Exception:
                pass  # what can't be told hands on nothing

    def typed(self) -> list[dict]:
        """What the user typed at the places read whole as their own answers, newest first, each {"id", "title", "course", "when", "text",
        "asks", "place"}. Read from this computer, and only where they agreed to it. Nothing is asked of any place."""
        out = []
        for key, place in CATALOG.items():
            with self._lock:
                one = self._state.get(key)
                covered = bool(one and place.typed and self._covers_typed(place.way(one.get("way")), one))
            found = self._reading_of(key) if covered else None
            if found:
                out += [{**one, "place": place.name} for one in place.typed(found[1].key, found[2])]
        return sorted(out, key=lambda one: one["when"], reverse=True)

    def ai_rules(self) -> list[dict]:
        """What the syllabus of each course says of using AI, for concierge/ai_rules.py: of the courses read whole whose term isn't over,
        each with the place it was read at. Read from this computer; nothing is asked of any place."""
        out = []
        with self._lock:
            gone = terms.past_keys(self._terms(), self._now())
            # What other places call each course, where theirs goes with it: the user may have answered for it under that name.
            also: dict[str, list[str]] = {}
            for name, one in self._state.items():
                if CATALOG[name].beside and one.get("courses"):
                    goes = self._goes(name, one, self._named_elsewhere(name))
                    for course in one["courses"]:
                        if course["id"] in goes:
                            also.setdefault(course_key(goes[course["id"]]["course"]), []).extend(each for each in (course["name"], course["full"]) if each)
        for key, place in CATALOG.items():
            found = self._reading_of(key) if place.rules else None
            if not found:
                continue
            way, reach = found[1], found[2]
            mark = str((way.key, self._reader(way).changed(), self._sites_read))
            if self._ai.get(key, ("", []))[0] != mark or self.practice:  # a syllabus is read through once for each reading
                self._ai[key] = (mark, place.rules(way.key, reach))
            out += [{**one, "of": key, "place": one.get("at") or place.name, "also": also.get(course_key(one["course"]), [])} for one in self._ai[key][1] if terms.key_of(one["term"]) not in gone]
        return out

    def whose(self, ident: str) -> dict | None:
        """The course a listed thing is under now, every id it goes by, and the mark of its own words on AI (None where they weren't read)."""
        with self._lock:
            due = self._due()
            row = next((one for one in [*due["items"], *due["undated"], *due["rest"]] if ident == one["id"] or ident in one.get("merged", [])), None)
        if row is None:
            return None
        ids = [row["id"], *row.get("merged", [])]
        try:
            read = self.asks(ids)
            mark = (read.get("ai") or {}).get("mark", "") if read.get("ok") else None
        except Exception:  # noqa: BLE001 - what it asks can't be read just now: its words aren't known
            mark = None
        return {"course": row.get("course", ""), "ids": ids, "mark": mark}

    def _syllabuses(self) -> dict:
        """What the syllabus of each course read whole says, by the course's name: {"term", "told", "parts", "asked"}. Read through once
        for each reading; nothing is asked of any place. `asked`: what it was asked of a kind of work already."""
        out: dict[str, list] = {}
        for key, place in CATALOG.items():
            try:
                found = self._reading_of(key) if place.syllabus else None
                if not found:
                    continue
                way, reach = found[1], found[2]
                mark = str((way.key, self._reader(way).changed(), self._sites_read))
                if self._told_of.get(key, ("", []))[0] != mark or self.practice:
                    self._told_of[key] = (mark, [{**one, "asked": {}} for one in place.syllabus(way.key, reach)])
            except Exception:  # noqa: BLE001 - a reading that can't be read tells nothing of its courses, and stops no listing
                continue
            for one in self._told_of[key][1]:
                out.setdefault(course_key(one["course"]), []).append(one)
        return out

    @staticmethod
    def _placed_terms(rows: list[dict], known: list[dict], ahead: set) -> dict[str, str]:
        """For a course its site lists under a term nothing places ("Default Term"), and another place lists in more than one: which of
        those it is, the newest that has begun."""
        adrift = {course_key(row["course"]) for row in rows if row.get("course") and row.get("term") and not terms.said(row["term"])}
        among: dict[str, set] = {}
        for row in rows:
            if row.get("term") and course_key(row.get("course") or "") in adrift and terms.said(row["term"]):
                among.setdefault(course_key(row["course"]), set()).add(terms.key_of(row["term"]))
        when = {term["key"]: terms.order(term) or 0 for term in known}
        return {course: max(keys, key=lambda key: (key not in ahead, when.get(key, 0) if key not in ahead else -when.get(key, 0))) for course, keys in among.items() if len(keys) > 1}

    def _taken(self, item: dict, syllabuses: dict, of: bool = False) -> dict | None:
        """How a thing whose name leaves it in doubt is taken, by its course's syllabus (taken.read). None where nothing is in doubt.
        `of`: for a part of the grade in place of a thing (`taken.of_part`), which always says something."""
        if item.get("kind") == "event":
            return None
        title, kind, group = item["title"], item.get("kind", ""), item.get("group", "")
        mine = next((one for one in syllabuses.get(course_key(item.get("course", "")), []) if _same_term(item, one, self._placed)), None)
        if of:
            return taken.of_part(title, *((mine["told"], mine["parts"]) if mine else ()))
        if mine is None:
            return taken.read(title, kind, group)
        asked = (re.sub(r"\d+", "#", title), kind, group)  # "Pretest 7" and "Pretest 8" are asked about once
        if asked not in mine["asked"]:
            mine["asked"][asked] = taken.read(title, kind, group, mine["told"], mine["parts"])
        return mine["asked"][asked]

    def _own_shares(self, course: str, term: str = "") -> list | None:
        """The user's own shares of a course's grade: said of the course in that term, else of the course whenever it is taken."""
        said, key = self._marks["shares"], course_key(course)
        return said.get(f"{key}@{terms.key_of(term)}") or said.get(key) if term else said.get(key)

    def _parts(self) -> dict:
        """The parts of the grade each course's things are called by (labels.py), by the course's name: [{"source", "course", "term",
        and what `labels.parts_of` hands back}]. The user's own list for a course comes first, then its syllabus's, then its site's."""
        out: dict[str, list] = {}
        for key, one in self._state.items():
            for made in one.get("makeup") or []:
                course = course_key(made["course"])
                told = labels.parts_of(made, self._own_shares(made["course"], made.get("term", "")))
                if told:
                    out.setdefault(course, []).append({**told, "source": key, "course": made["course"], "term": made.get("term", "")})
        return out

    def _group_of(self, one: dict, rows: list[dict]) -> str:
        """The part of the grade a thing is in at its course's site: its own there, or, for another place's thing, the one of the site's
        thing it is named after."""
        if one.get("group"):
            return one["group"]
        course = course_key(one.get("course", ""))
        return labels.kin(one["title"], one["sort"], [row for row in rows if row.get("group") and course_key(row.get("course", "")) == course and _same_term(row, one, self._placed)]) if course else ""

    # ------------------------------------------------------------ a place's own courses

    def _named_elsewhere(self, key: str) -> dict:
        """The courses the other places name, by the rule that says when two names are one course."""
        named = {}
        for name, one in self._state.items():
            if name != key and not CATALOG[name].beside:
                # Every course the place names: by its dated work, by what it lists with no date, and by where the user stands
                # in it. By dated work alone, a course that was over, read for its grade, was no course to go with.
                for item in [*one.get("items", []), *one.get("loose", []), *standing_lines(one.get("standing"))]:
                    if item.get("course"):
                        named.setdefault(course_key(item["course"]), (item["course"], name))
        return named

    def _goes(self, key: str, one: dict, named: dict) -> dict:
        """Which of the user's courses each of a place's own courses is: the one they chose; else one another place names
        the same way, by its short name or its full one. Never a guess from a name that is only alike."""
        goes = {}
        for course in one.get("courses") or []:
            chosen = (one.get("goes") or {}).get(course["id"])
            if chosen is not None:
                goes[course["id"]] = {"course": chosen["course"], "of": chosen["of"] if chosen["of"] in self._state else "", "auto": False}
                continue
            same = next((named[course_key(name)] for name in (course["name"], course["full"]) if name and course_key(name) in named), None)
            if same is None and course["name"]:
                # A course site names a course with its section ("BIO 201 A") where the other place names the course alone:
                # the one course of that name and a section, and only where there is one. Shown on the card, and theirs to change.
                sections = [told for told in named.values() if _section_of(told[0], course["name"])]
                same = sections[0] if len(sections) == 1 else None
            if same:
                goes[course["id"]] = {"course": same[0], "of": same[1], "auto": True}
        return goes

    def _courses(self, key: str, one: dict) -> list[dict]:
        goes = self._goes(key, one, self._named_elsewhere(key))
        counted = Counter(item.get("own") for item in one.get("items", []))
        return [{**course, "count": counted.get(course["id"], 0), "goes": goes.get(course["id"])} for course in one.get("courses") or []]

    def _listed(self, key: str, one: dict, held: str = "items") -> list[dict]:
        """A place's things as they are listed: each a copy, under the course of the user's that its own course is.
        `held`: its things with a date, or ("loose") the ones it lists with none."""
        if not one.get("courses"):
            return [dict(item) for item in one.get(held, [])]
        goes = self._goes(key, one, self._named_elsewhere(key))
        ticks = held == "items" and bool(CATALOG[key].way(one["way"]) and not CATALOG[key].way(one["way"]).pasted)
        term_of = {course["id"]: course["term"] for course in one["courses"] if course.get("term")}
        listed = []
        for item in one.get(held, []):
            item, to = dict(item), goes.get(item.get("own") or "")
            if term_of.get(item.get("own") or ""):
                item["term"] = term_of[item["own"]]  # the term of its own course there, before the course is named as the user's
            if to and to["course"]:
                item["course"] = to["course"]
                if to["of"]:
                    item["of"] = to["of"]
            if ticks and item.get("state") and item["state"] not in SETTLED:
                item["ticks"] = True  # "not handed in" is the place's word alone: it can't know of what was handed in on paper
            listed.append(item)
        return listed

    def goes(self, key: str, ident: str, course: str = "", of: str = "") -> dict:
        """Say which of the user's courses one of a place's own courses is: one another place names, or, with no
        name, a course of its own. Kept beside the connection; nothing at any place is changed."""
        place = CATALOG.get(str(key))
        with self._lock:
            one = self._state.get(place.key) if place else None
            if not one or str(ident) not in {each["id"] for each in one.get("courses") or []}:
                return {"ok": False, "why": NOT_KNOWN, "listing": self.listing()}
            course = " ".join(str(course or "").split())[:MAX_COURSE]
            of = str(of or "")
            one.setdefault("goes", {})[str(ident)] = {"course": course, "of": of if course and of in self._state and of != place.key else ""}
            self._spread()
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def listing(self) -> dict:
        """Every connection there is, as declared and as it stands, and everything due that was read:
        a thing two places list shown once, what the user ticked Done, the calendar events Home
        leaves out, and the ones that repeat enough to be offered."""
        with self._lock:
            # Courses' own websites are no place to connect: they are listed as one once the user let Noir read some.
            told = [self._told(place) for place in CATALOG.values() if place.key != websites.KEY or place.key in self._state]
            due = self._due()
            sources = [{"key": one["key"], "name": one["name"], "way": one["state"]["label"], "states": one["state"]["states"], "checked": one["state"]["checked"], "error": one["state"]["error"],
                        "pasted": one["state"]["pasted"], "beside": CATALOG[one["key"]].beside, **({"out": True} if one["state"]["out"] else {}), **({"stopped": True} if one["state"]["stopped"] else {})}
                       for one in told if one["state"]["connected"] and one["state"]["due"] and one["key"] != websites.KEY]  # a place with no dates is no source of what is due
            return {"practice": self.practice, "note": PRACTICE if self.practice else HELD_SHUT if self._held_shut else "", "connections": told,
                    "due": {**hiding.without(due, self._marks["away"], self._gone()), "sources": sources}, "sites": hiding.sites_without(self.sites_told(due), self._marks["away"], self._gone())}

    def _gone(self) -> set:
        """The keys of the terms that are over, where the user hid a course and it is asked whether a row is of it."""
        return terms.past_keys(self._terms(), self._now()) if self._marks["away"] else set()

    def _apart(self, course: str, term: str = "") -> bool:
        """Whether a course is one the user hid: nothing new is looked for in it, and no file of it is opened."""
        with self._lock:
            return hiding.hides(self._marks["away"], {"course": course, "term": term if isinstance(term, str) else ""}, self._gone()) is not None

    # ------------------------------------------------------------ what is due, put together

    def _beside(self) -> set:
        """The connected places whose things are also another place's: shown on that place's row when both list them."""
        return {key for key in self._state if CATALOG[key].beside}

    def _terms(self) -> list[dict]:
        """Every term the places told of: by its dates where a place gave them, else by its name alone. The course site's
        own word for a term comes first: it is the one the user knows it by ("Autumn 2026", where another place says "Fall")."""
        told = []
        beside = self._beside()
        for _, one in sorted(self._state.items(), key=lambda pair: pair[0] in beside):
            told += [term for term in one.get("terms") or [] if isinstance(term, dict)]
            told += [{"name": course.get("term")} for course in one.get("courses") or [] if course.get("term")]
            told += [{"name": line.get("term")} for line in standing_lines(one.get("standing")) if line.get("term")]
        # Where a term's own work is still to come, it is not over.
        today = moment(self._now())[:10]
        ahead, back = moment(self._now() + timedelta(days=SOON_DAYS))[:10], moment(self._now() - timedelta(days=LATELY_DAYS))[:10]
        busy, soon, lately = set(), set(), set()
        for name, one in self._state.items():
            # A place checked course by course keeps the term with the course, not with each thing: read off the thing alone, its work never
            # held a term open, and a quarter told by it alone would have been over with a final still to hand in.
            of_course = {course["id"]: course.get("term") for course in one.get("courses") or [] if isinstance(course, dict) and course.get("id")}
            for item in (self._listed(name, one) if self._marks["away"] else one.get("items") or []):  # by the user's own name for its course, where they hid one
                term = (item.get("term") or of_course.get(item.get("own") or "")) if isinstance(item, dict) else None
                if not isinstance(term, str) or not term or item.get("kind") == "event":
                    continue
                key, day = terms.key_of(term), str(item.get("due") or "")[:10]
                if day >= today:
                    busy.add(key)
                    # Nothing is still to come in what was handed in already, or what the user ticked or put away.
                    if day <= ahead and item.get("state") not in SETTLED and not any(item.get("id") in self._marks[name] for name in ("done", "ignored")) and not hiding.hides(self._marks["away"], item, set()):
                        soon.add(key)
                elif day >= back:
                    lately.add(key)
        return [{**term, **{word: True for word, keys in (("busy", busy), ("soon", soon), ("lately", lately)) if term["key"] in keys}} for term in terms.gather(told)]

    def _by_its_day(self, known: list[dict], gone: set, between: dict | None) -> tuple[str, str] | None:
        """For a thing whose place names no term (a calendar's): the day before which it is of a term that is over, and which. In a break
        everything whose day has passed is the term's that is over; else what fell before the term that is now began is the one's before it."""
        if between:
            return self._now().astimezone().date().isoformat(), between["over"]["key"]
        current = next((term for term in known if term["key"] == terms.now_of(known, self._now())), None)
        first = terms.begins(current["name"], current["start"], known) if current else None
        before = max((term for term in known if term["key"] in gone and terms.order(term) is not None), key=terms.order, default=None)
        return (first.date().isoformat(), before["key"]) if first and before else None

    def _due(self) -> dict:
        """What is due, and everything else the places list. `items` and `undated` are what Home and the list of what is due
        show: this term's things, from two weeks back (`_since`) or with a grade just posted. `rest` is the rest, for a page
        that lists a course whole: this term's things from longer ago, and every thing of a term that is over (`past`), each
        saying its `term`. Until 23 December 2026 the things of terms long over stood among this term's, and a course's
        older work was listed nowhere."""
        names = {key: place.name for key, place in CATALOG.items()}
        now = self._now()
        since = _since(now)
        known = self._terms()
        gone, ahead, between = terms.past_keys(known, now), terms.coming_keys(known, now), terms.lull(known, now)
        by_day = self._by_its_day(known, gone, between)

        def of_past(item: dict) -> str:
            """The key of the term that is over a thing is of, or "": by its own term, else by its day."""
            if item.get("term"):
                return terms.key_of(item["term"]) if terms.key_of(item["term"]) in gone else ""
            return by_day[1] if by_day and item.get("due") and _day(item) < by_day[0] else ""

        over = lambda item: bool(of_past(item))  # noqa: E731
        coming = lambda item: bool(item.get("term")) and terms.key_of(item["term"]) in ahead  # noqa: E731
        every = [item for key, one in self._state.items() for item in self._listed(key, one)]
        # What a place lists with no date (an exam whose scores were posted, a roll call): kept apart, never on the list of what is due.
        loose = [item for key, one in self._state.items() for item in self._listed(key, one, "loose")]
        self._placed = self._placed_terms([*every, *loose, *({"course": each["course"], "term": each.get("term", "")} for one in self._state.values() for each in one.get("makeup") or [])], known, ahead)
        every, loose = self._fold_sites(every, loose)  # what a course's own website lists, on the rows other places have for it
        pasted = self._beside()
        on = lambda item: not over(item) and (_day(item) >= since or _lately_graded(item, now))  # noqa: E731

        def together(rows: list[dict]) -> list[dict]:
            others = [one for one in rows if one["source"] not in pasted]
            _, left = _pair([one for one in rows if one["source"] in pasted], others, names)
            return sorted(others + left, key=lambda item: (item["due"][:10], item["due"], item["title"]))

        # What is on the list is put together by itself, as it always was: put together with a term's older work, a name
        # that comes every week ("Reading response") was one of several, and the two places' rows for this week's no longer
        # said of each other "also on".
        items, older = together([one for one in every if on(one)]), together([one for one in every if not on(one)])
        hidden = {tuple(rule) for rule in self._marks["hidden"]}
        kept = {tuple(rule) for rule in self._marks["kept"]}
        loose = sorted(loose, key=lambda item: (item.get("course", ""), item["title"], item["id"]))
        # Then what those leave apart: a thing with no date at one place and the other place's thing of that name, and a
        # thing listed for its grade just posted whose other half is among the older work.
        _across({"items": items, "older": older, "loose": loose}, pasted, names, on, self._placed)
        undated = [one for one in loose if not over(one)]
        rest = [one for one in older if one.get("kind") != "event"] + [one for one in loose if over(one)]
        for one in rest:
            one["rest"] = True
            if over(one):
                one["past"] = of_past(one)  # the term it is of, for a page that shows one term at a time
        for one in [*items, *undated, *rest]:
            if coming(one):
                one["coming"] = terms.key_of(one["term"])  # a term that has yet to begin: its course is not one of this term's
        for one in [*items, *rest]:
            if any(ident in self._marks["done"] for ident in [one["id"], *one.get("merged", [])]):
                one["ticked"] = True  # the user's own word, in Noir: nothing at the place knows of it
        for one in [*items, *undated, *rest]:
            # What they put away: off Home and out of what is to do, and listed under its course all the same.
            if not one.get("past") and any(ident in self._marks["ignored"] for ident in [one["id"], *one.get("merged", [])]):
                one["ignored"] = True
        for one in [*items, *rest]:
            if one.get("kind") == "event" and _rule(one) in hidden:
                one["hidden"] = True
        # What sort of thing each is: the user's own word for it, else what its name and its place say (sorts.py), and where
        # those leave it in doubt (a pretest filed as a quiz), what its course's syllabus says of how it is taken (taken.py).
        chosen, placed, syllabuses, parts = self._marks["sorts"], self._marks["placed"], self._syllabuses(), self._parts()
        put = lambda one: next((placed[ident] for ident in [one["id"], *one.get("merged", [])] if ident in placed), "")  # noqa: E731
        for one in [*items, *undated, *rest]:
            mine = next((chosen[ident] for ident in [one["id"], *one.get("merged", [])] if ident in chosen), "")
            if mine == sorts.EVENT and one.get("kind") != "event":
                mine = ""  # only a calendar event can be said to be one
            part = put(one)
            how = None if mine else self._taken(one, syllabuses) if part in ("", labels.NOT_GRADED) else self._taken({**one, "title": part, "kind": "", "group": part}, syllabuses, of=True)
            one["sort"] = mine or sorts.sort_of(one["title"], one.get("kind", ""), one.get("group", ""), one.get("nothing") is True, how["as"] if how else "")
            if mine:
                one["sorted"] = True
            elif how and how["by"] != taken.NAME and one["sort"] in (sorts.TO_HAND_IN, sorts.QUIZ, sorts.EXAM):
                one["sort_by"] = {"by": how["by"], "words": how["words"]}  # what of the syllabus settled it, for a page to say
            # Counted as homework or not, what is answered in a site's quiz tool, or is a quiz by its name, is the student's to
            # answer: Noir drafts nothing for it. The user's own word that it is work to hand in stands for one that is only named so.
            if one["sort"] == sorts.TO_HAND_IN and (one.get("kind") == "quiz" or (not mine and (taken.A_QUIZ.search(one["title"]) or self._quizzes(one, one.get("group", ""))))):
                one["no_draft"] = True
            if not mine and one["sort"] != sorts.EVENT and (sorts.OPTIONAL.search(one["title"]) or sorts.OPTIONAL.search(one.get("group", ""))):
                one["optional"] = True  # its course's own word: listed on its day, and never owed
        # What the lists call each: the part of the grade it is, in the course's own words, or nothing where the course lists no part
        # for it, which is the user's to say. A class meeting is no part of a grade.
        for one in [*items, *undated, *rest]:
            part, told = put(one), next((each for each in parts.get(course_key(one.get("course", "")), []) if _same_term(one, each, self._placed)), None)
            if one["sort"] == sorts.EVENT or (not told and not part):
                continue
            if part == labels.NOT_GRADED:
                one["ungraded"] = True
                continue
            found = labels.find(sorts.bare(one["title"], one.get("course", "")), one["sort"], self._group_of(one, [*items, *undated, *rest]), told or {"by": labels.YOU, "from": "", "parts": [], "known": {}}, part)
            if found:
                one["part"] = {"name": found["label"], "weight": found["weight"], "by": labels.YOU if found["how"] == labels.YOU else told["by"]}
                # Work by its name in a part that is the exams' own by its name: what it is can't be told, so nothing is drafted for it.
                if one["sort"] == sorts.TO_HAND_IN and not one.get("sorted") and not one.get("sort_by") and sorts.exams_part(found["label"]) and not sorts.NOT_AN_EXAM.search(one["title"]):
                    one["no_draft"] = True
                # A quiz by the syllabus's own name for it ("RQ 25", of the "Reading quizzes"), counted as homework or not, is theirs to answer.
                if one["sort"] == sorts.TO_HAND_IN and not one.get("sorted") and self._quizzes(one, found["label"]):
                    one["no_draft"] = True
                # "Check-in" is a roll call by its name, but one that is handed in and is a share of the grade is work ("Group Check in 9", 10%).
                if one["sort"] == sorts.OTHER and not one.get("sorted") and not one.get("nothing") and one.get("kind") != "event" and found["weight"] and sorts.CHECK_IN.search(one["title"]):
                    one["sort"] = sorts.TO_HAND_IN
            else:
                one["unlisted"] = True
        # Calendar events of one name in one course, enough of them to be a class that repeats. Never what is to be handed in:
        # numbered assignments ("Lab 1", "Lab 2") would look the same to a count.
        repeats = Counter(_rule(one) for one in items if one.get("kind") == "event" and _rule(one) not in hidden and _rule(one) not in kept)
        counted = Counter(_rule(one) for one in items if one.get("hidden"))
        rule_of = lambda rule, n: {"source": rule[0], "name": names.get(rule[0], ""), "course": rule[1], "title": rule[2], "count": n}  # noqa: E731
        # Where the user stands in each course, from each place that says so, with when it was read. In a break, a grade whose place names no
        # term for it is the term's that is over: no course has begun since.
        of_line = lambda line: of_past(line) or (between["over"]["key"] if between and not line.get("term") else "")  # noqa: E731
        standing = [{**line, "source": key, "name": names.get(key, ""), "checked": one.get("checked") if isinstance(one.get("checked"), str) else "", **({"past": of_line(line)} if of_line(line) else {}),
                     **({"coming": terms.key_of(line["term"])} if coming(line) else {})}
                    for key, one in self._state.items() for line in standing_lines(one.get("standing"))]
        # A course's grade with every place's scores in it, by the shares of the grade's parts: where a place's own total
        # leaves scores out that another place holds (exams marked elsewhere), the line says Noir's estimate and the place's own number.
        self._detail = {}
        for line in standing:
            told = self._grade(line, [*items, *undated, *rest], names)  # a course of a term that is over too, where its work was read: its grade is no truer for being old
            if told:
                self._detail[(line["source"], course_key(line["course"]), terms.key_of(line.get("term")))] = told["detail"]
                if told["line"].get("estimate"):
                    line.pop("sum", None), line.pop("graded", None)  # the estimate takes the place of Noir's sum of the one place's scores
                line.update(told["line"])
        # A course with no grade in it yet has no line above, and how its grade is made up is still what its page shows.
        for key, one in self._state.items():
            for made in one.get("makeup") or []:
                at = (key, course_key(made["course"]), terms.key_of(made.get("term")))
                if at not in self._detail:
                    told = self._grade({"source": key, "course": made["course"], "term": made.get("term", "")}, [*items, *undated, *rest], names)
                    self._detail[at] = told["detail"] if told else None
                    if told and told["line"].get("estimate"):
                        # Its site has marked nothing yet, and another place has: the estimate is where they stand all the same.
                        line = {"course": made["course"], "score": "", "grade": "", **({"term": made["term"]} if made.get("term") else {}), "source": key, "name": names.get(key, ""), "checked": one.get("checked") if isinstance(one.get("checked"), str) else ""}
                        standing.append({**line, **({"past": of_line(line)} if of_line(line) else {}), **({"coming": terms.key_of(line["term"])} if coming(line) else {}), **told["line"]})
        # The terms a page may choose among, newest first, each with how many things and courses it has here.
        in_term = Counter(one.get("past") or terms.key_of(one["term"]) for one in [*items, *undated, *rest, *standing] if one.get("past") or one.get("term"))
        listed = [{**term, "count": in_term.get(term["key"], 0)} for term in terms.listed(known, now) if in_term.get(term["key"]) or term["current"]]
        # The parts of the grade a page may put a thing in, course by course, and whose list each is.
        lists = [{"source": each["source"], "place": names.get(each["source"], ""), "course": each["course"], "by": each["by"], "from": each["from"], "parts": labels.listed(each)} for told in parts.values() for each in told]
        return {"items": items, "undated": undated, "rest": rest, "terms": listed, "standing": standing, "parts": lists, "repeats": [rule_of(rule, n) for rule, n in sorted(repeats.items(), key=lambda pair: (-pair[1], pair[0])) if n >= REPEATS],
                "hidden": [rule_of(tuple(rule), counted.get(tuple(rule), 0)) for rule in self._marks["hidden"]], **({"between": between} if between else {})}

    @staticmethod
    def _quizzes(one: dict, part: str) -> bool:
        """Whether a part of the grade is quizzes by its name and this thing says nothing else of itself ("Homework 3" in "Homework and quizzes" does)."""
        return bool(isinstance(part, str) and taken.A_QUIZ.search(part)) and not taken.WORK.search(one["title"]) and not sorts.NOT_AN_EXAM.search(one["title"])

    def _grade(self, line: dict, rows: list[dict], names: dict) -> dict | None:
        """One course's grade with every place's scores in it (24 December 2026: a course whose exams were marked at another
        place showed 99%, the site's own total of its homework alone). The parts of the grade and their shares are, in
        order: the user's own word; else the site's weights or the syllabus's shares, whichever leaves fewer scores in no
        part. Each score is put in a part by the part it is in at its place or by its name, and a thing both places list
        counts once. Where that counts scores the site's own total does not hold, or the shares are the user's, the line
        says Noir's estimate with the site's number beside it. Where there are no shares, no number is made up: the line
        says how many scores the site's total leaves out. Hands back what the line gains, and the detail a course's page shows.

        Since 25 December 2026, from the user's own courses. A syllabus that lists more than one scheme has every one worked
        out, and the higher is the grade where the syllabus says the higher counts (else the first): Noir had read the
        first alone. And another place's score is counted only in a part that holds no score of the site's own (`held`
        otherwise, and nothing is asked about it): where a gradebook is kept at the site, the other place's scores are the
        same marks under other names, and two courses had them added a second time, with a question about each."""
        source, key = line["source"], course_key(line["course"])
        # A course taken twice has a make-up for each term: this line's own, and never the other's (review, 26 December 2026: this
        # term's grade was worked out by last term's shares, whichever of the two was listed first).
        made = next((each for each in (self._state.get(source) or {}).get("makeup") or [] if course_key(each["course"]) == key and _same_term(each, line)), None)
        if made is None:
            # Its work was never read here (a course long over, or one the site would not list the work of): whether the site's
            # total holds the scores another place shows can't be told. That is said, with how many there are, and nothing is worked out.
            held = [row for row in rows if row["source"] != source and row.get("kind") != "event" and row.get("graded") and grading.points_of(row.get("score"))
                    and course_key(row.get("course", "")) == key and _same_term(row, line, self._placed)]
            return {"line": {"unchecked": len(held), "outside_from": sorted({names.get(row["source"], "") for row in held} - {""})}, "detail": None} if held else None
        out = {ident for group in made["groups"] for ident in group["out"]}
        scored = []
        mine = [row for row in rows if row.get("kind") != "event" and course_key(row.get("course", "")) == key and _same_term(row, line, self._placed)]
        # A thing the two places date differently stays two rows on the lists, since a wrong pair would hide real work. In the
        # grade it counts once all the same, where each place lists a single thing of that name: by the site's own score where
        # the site has one, else in the part the site keeps it in. The made-up school showed it: one problem set, 19 of 20 at
        # the site and 9 of 10 at the other place, was two scores in the sum.
        named = Counter((row["source"], _same_name(row["title"])) for row in mine)
        twin_of = lambda row: next((other for other in mine if other["source"] == source and _same_name(other["title"]) == _same_name(row["title"])), None) \
            if row["source"] != source and named[(row["source"], _same_name(row["title"]))] == 1 and named[(source, _same_name(row["title"]))] == 1 else None  # noqa: E731
        others: dict[str, dict] = {}
        for row in mine:
            points = grading.points_of(row.get("score")) if row.get("graded") else None
            ids = [row["id"], *row.get("merged", [])]
            twin = twin_of(row)
            if twin is not None:
                ids += [twin["id"], *twin.get("merged", [])]
            if points is None or any(ident in out or self._marks["placed"].get(ident) == labels.NOT_GRADED for ident in ids):
                continue  # no score, or left out of the grade by the site's own word or the user's
            if twin is not None and twin.get("graded") and grading.points_of(twin.get("score")):
                if not _same_score(row["score"], twin["score"]):
                    others[twin["id"]] = {"source": row["source"], "name": names.get(row["source"], ""), "score": row["score"]}
                continue  # the site's own score for it is the one that counts, and is in the site's total already
            at = row.get("score_at") or row["source"]
            scored.append({"row": row, "ids": ids, "earned": points[0], "possible": points[1], "at": at, "outside": at != source,
                           # Another place's own thing, which the site lists nothing of that name for: where the site keeps a part's scores itself, this is one of them again.
                           "stray": row["source"] != source and twin is None,
                           "group": twin.get("group", "") if twin is not None else self._group_of(row, mine)})
        said = self._own_shares(line["course"], line.get("term", ""))
        site = [{"name": group["name"], "weight": f"{group['weight']:g}"} for group in made["groups"] if group["weight"] > 0] if made["weighted"] else []
        rules = {group["name"]: group["rules"] for group in made["groups"]}
        # An exam may be in the part that is the exams' for being one, and work in the part that is not. A quiz or a survey is in a
        # part by name alone: one the syllabus lists nothing for is the user's to place, and is in none until they have.
        sat = {sorts.EXAM: True, sorts.TO_HAND_IN: False}

        def put(parts: list[dict], by: str) -> list[dict]:
            known = {part["name"] for part in parts}
            theirs = grading.groups_to(parts, made["groups"]) if by != grading.BY_SITE else None  # which part each of the site's own is
            told = []
            for each in scored:
                chosen = next((self._marks["placed"][ident] for ident in each["ids"] if self._marks["placed"].get(ident) in known), "")
                if not chosen:  # put in a part of another of the ways the syllabus lists: in this one, the part it is there
                    chosen = next((part["name"] for part in (grading.part_for(self._marks["placed"][ident], parts) for ident in each["ids"] if ident in self._marks["placed"]) if part), "")
                if chosen:
                    part, how = chosen, grading.BY_YOU
                elif by == grading.BY_SITE and each["group"]:
                    part, how = (each["group"], grading.BY_SITE) if each["group"] in known else ("", "weightless")  # a part the site gives no weight counts for nothing there
                else:
                    part, how = grading.place(sorts.bare(each["row"]["title"], line["course"]), sat.get(each["row"].get("sort")), parts, each["group"], sorts.exams_part, theirs)
                told.append({**each, "part": part, "how": how})
            # The parts that hold a score the site itself shows. Another place's stray score is not added to one of those, and
            # where every part is one of those it belongs to none: the site keeps the whole gradebook, and this is a mark it has.
            together = {part["name"]: grading.siblings(part, parts) for part in parts}
            own = {name for each in told if each["part"] and not each["outside"] for name in together.get(each["part"], [each["part"]])}
            full = bool(parts) and all(part["name"] in own for part in parts)
            for each in told:
                if each["stray"] and each["how"] != grading.BY_YOU and (each["part"] in own or (not each["part"] and full)):
                    each["part"], each["how"] = "", "held"
            return told

        loose = lambda told: sum(1 for each in told if not each["part"] and each["how"] not in ("weightless", "held"))  # noqa: E731

        def worked(parts: list[dict], by: str, name: str = "") -> dict:
            # In the order a course goes: by the day each was due, what has no date last.
            told = sorted(put(parts, by), key=lambda each: (not each["row"].get("due"), each["row"].get("due") or "", each["row"]["title"]))
            est = grading.estimate(parts, [{"id": each["row"]["id"], "part": each["part"], "earned": each["earned"], "possible": each["possible"], "group": each["group"]} for each in told if each["part"]], rules) if parts else None
            return {"parts": parts, "by": by, "name": name, "told": told, "est": est, "loose": loose(told)}

        # Every way the syllabus lists to work the grade out: the higher is the grade where the syllabus says so, else the first.
        listed = made.get("schemes") or ([{"name": "", "parts": made["shares"]}] if made["shares"] else [])
        several = [] if said else [worked(scheme["parts"], "syllabus", scheme["name"]) for scheme in listed]
        number = lambda way: float(way["est"]["score"]) if way["est"] else -1.0  # noqa: E731
        syllabus = (max(several, key=number) if made.get("rule") == "best" else several[0]) if several else None
        ways = [worked(said, grading.BY_YOU)] if said else [way for way in (worked(site, grading.BY_SITE) if site else None, syllabus) if way]
        # The site's own weights are the gradebook the instructor keeps: the syllabus's shares are used in their place only
        # where they have a part for scores the site's parts have none for (exams marked at another place).
        holds = lambda way: sum(1 for each in way["told"] if each["outside"] and each["part"])  # noqa: E731
        chosen = max(ways, key=holds) if ways else worked([], "")
        parts, by, told, est = chosen["parts"], chosen["by"], chosen["told"], chosen["est"]
        outside = [each for each in told if each["outside"]]
        kept = {ident for one in est["parts"] for ident in one["kept"]} if est else set()
        counted = [each for each in outside if each["part"] and str(each["row"]["id"]) in kept]  # not one its part's own rule left out
        # What might count and has no part: nothing is asked about a score the site holds itself.
        apart = [each for each in outside if not each["part"] and each["how"] not in ("weightless", "held")] if parts else outside
        froms = lambda rows: sorted({names.get(each["at"], "") for each in rows} - {""})  # noqa: E731
        schemes = [{"name": way["name"], "score": way["est"]["score"] if way["est"] else "", **({"used": True} if way is chosen else {})} for way in several] if by == "syllabus" and len(several) > 1 else []
        gains: dict = {}
        if est and (by == grading.BY_YOU or counted):
            gains = {"score": est["score"], "grade": "", "estimate": True, "by": by, "counted": est["counted"], "outside": len(counted), "outside_from": froms(counted),
                     # The site's own number beside it; not Noir's sum of the site's scores, which the site itself never showed.
                     "site_score": "" if line.get("sum") else line.get("score", ""), "site_grade": "" if line.get("sum") else line.get("grade", ""), "unplaced": loose(told),
                     **({"scheme": chosen["name"], "schemes": len(schemes), "best": made.get("rule") == "best"} if schemes else {})}
        elif apart:
            gains = {"leaves_out": len(apart), "outside_from": froms(apart), "needs_shares": not parts}
        shown = lambda each: {"id": each["row"]["id"], "title": each["row"]["title"], "score": each["row"]["score"], "at": names.get(each["at"], ""), "how": each["how"], **({"outside": True} if each["outside"] else {}),  # noqa: E731
                              **({"dropped": True} if each["part"] and est and str(each["row"]["id"]) not in kept else {}),  # by the part's own rule: the lowest dropped, or only the best counting
                              **({"other": each["row"].get("other_score") or others[each["row"]["id"]]} if each["row"].get("other_score") or each["row"]["id"] in others else {})}
        line_of = lambda part: {name: value for name, value in (next((one for one in est["parts"] if one["name"] == part["name"]), None) if est else None  # noqa: E731
                                                                or {"name": part["name"], "weight": part["weight"], "count": 0, "dropped": 0}).items() if name != "kept"}
        # Where the site weighs the very shares the syllabus lists, under names of its own ("Assignments" for the "Problem sets"), a part
        # is called what the syllabus calls it, as its things are on the lists. What it is worked out from is the site's all the same.
        listed_as = (made.get("schemes") or [{}])[0].get("parts") or made["shares"]
        named = grading.groups_to(listed_as, made["groups"]) if by == grading.BY_SITE and listed_as else {}
        theirs = {one["name"]: one for one in labels.listed({"parts": listed_as})} if named else {}
        called = {part["name"]: theirs[named[part["name"]]]["label"] for part in parts if named.get(part["name"]) in theirs and abs(float(theirs[named[part["name"]]]["weight"] or 0) - float(part["weight"])) < 0.01}
        if len(set(called.values())) < len(called):
            called = {}  # two of the site's parts are one of the syllabus's: by one name, they would be told apart by nothing
        detail = {"by": by, "same": bool(parts) and len(called) == len(parts), "from": made["from"] if by == "syllabus" else "", "yours": bool(said), "weighted": made["weighted"], "syllabus": made["shares"], "syllabus_from": made["from"],
                  "parts": [{**line_of(part), **({"label": called[part["name"]]} if part["name"] in called else {}), "rows": [shown(each) for each in told if each["part"] in grading.siblings(part, parts)]} for part in parts],
                  "unplaced": [shown(each) for each in told if not each["part"] and each["how"] not in ("weightless", "held")], "weightless": sum(1 for each in told if each["how"] == "weightless"),
                  # The other place's scores that are not added: the site holds those parts' scores itself.
                  "held": [shown(each) for each in told if each["how"] == "held"],
                  "estimate": est["score"] if gains.get("estimate") else "", "would": est["score"] if est else "", "site": {"score": line.get("score", ""), "grade": line.get("grade", "")},
                  "outside": len(counted) + len(apart) if parts else len(outside), "outside_from": froms(counted or apart), "choices": [part["name"] for part in parts],
                  # Each way the syllabus lists, with what it comes to, and whether the syllabus says the higher counts.
                  **({"schemes": schemes, "scheme": chosen["name"], "rule": "best" if made.get("rule") == "best" else ""} if schemes else {})}
        return {"line": gains, "detail": detail}

    def set_shares(self, source: str, course: str, parts=None, term: str = "") -> dict:
        """The user's own word on how one course's grade is made up: its parts with their shares, which must come to a
        hundred. With no parts, their word is taken back and the site's weights or the syllabus's shares decide again.
        `term`: the one it is said of, since a course taken again may be graded another way. Kept in Noir only."""
        name = course_key(str(course or ""))
        key = f"{name}@{terms.key_of(term)}" if name and terms.key_of(term) else name
        said = grading.shares_of(parts)
        with self._lock:
            if not key or str(source) not in self._state:
                return {"ok": False, "why": NOT_KNOWN, "listing": self.listing()}
            if parts and not said:
                return {"ok": False, "why": NOT_A_BREAKDOWN, "listing": self.listing()}
            self._marks["shares"].pop(key, None)
            if not said:
                self._marks["shares"].pop(name, None)  # said before a term was kept with it
            if said:
                self._marks["shares"][key] = said
                for old in list(self._marks["shares"])[: max(0, len(self._marks["shares"]) - MAX_RULES)]:
                    self._marks["shares"].pop(old, None)
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def place_score(self, source: str, course: str, ident: str, part: str = "") -> dict:
        """Say which part of a course's grade one score is in, or with no part, leave it to its name again. Kept in Noir only."""
        ident, part = str(ident or ""), " ".join(str(part or "").split())
        with self._lock:
            due = self._due()
            # A score that is not added because the site keeps that part's scores itself can be counted in on the user's own word too.
            held = lambda detail: {row["id"] for group in [*detail["parts"], {"rows": detail["unplaced"]}, {"rows": detail["held"]}] for row in group["rows"]}  # noqa: E731
            detail = next((one for at, one in self._detail.items() if one and at[:2] == (str(source), course_key(str(course or ""))) and ident in held(one)), None)
            if not detail:
                return {"ok": False, "why": NOT_LISTED, "listing": self.listing()}
            if part and part not in detail["choices"]:
                return {"ok": False, "why": NOT_A_PART, "listing": self.listing()}
            # Under every id the row stands for, as `part_as` keeps it: with one of two left, "By its name again" changed nothing.
            row = next((one for one in [*due["items"], *due["undated"], *due["rest"]] if ident in [one["id"], *one.get("merged", [])]), {"id": ident})
            for one in {ident, row["id"], *row.get("merged", [])}:
                self._marks["placed"].pop(one, None)
            if part:
                self._marks["placed"][ident] = part
                for old in list(self._marks["placed"])[: max(0, len(self._marks["placed"]) - MAX_MARKS)]:
                    self._marks["placed"].pop(old, None)
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def mark(self, ident: str, done: bool) -> dict:
        """Tick a thing Done in Noir, or take the tick off. Only for a thing that is listed; nothing at the place changes."""
        ident = str(ident or "")
        with self._lock:
            due = self._due()
            rows = {one["id"]: one for one in [*due["items"], *due["rest"]] if not one.get("past")}  # a term that is over has nothing left to do
            listed = set(rows)
            if done:
                if ident not in listed:
                    return {"ok": False, "why": NOT_LISTED, "listing": self.listing()}
                # Under every id the row stands for: kept under one, it went when that place stopped listing the thing,
                # and the pasted thing came back as its own row, not done and overdue.
                for one in [ident, *rows[ident].get("merged", [])]:
                    self._marks["done"][one] = moment(self._now())
                self._trim()
            else:
                # A row both places list is ticked by either one's id (one may have been ticked before the two were one), so off goes every one.
                for one in [ident, *rows.get(ident, {}).get("merged", [])]:
                    self._marks["done"].pop(one, None)
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def ignore(self, ident: str, on: bool) -> dict:
        """Put a thing away, or take it back: it is not on Home, not counted as to do and not told of again, and stays listed under its
        course. The user, 27 December 2026: "I want to be able to click assignments where I can ignore them". Kept in Noir only: nothing at
        the place changes, and its score counts in the grade as it did. Not a class meeting, which is hidden by its series (`series`)."""
        ident = str(ident or "")
        with self._lock:
            due = self._due()
            row = next((one for one in [*due["items"], *due["undated"], *due["rest"]] if one["id"] == ident and not one.get("past") and one["sort"] != sorts.EVENT), None)
            if row is None:
                return {"ok": False, "why": NOT_LISTED, "listing": self.listing()}
            for one in [ident, *row.get("merged", [])]:  # under every id the row stands for, as a tick is
                self._marks["ignored"].pop(one, None)
                if on:
                    self._marks["ignored"][one] = moment(self._now())
            self._trim()
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def hide_course(self, course: str, past: str = "", on: bool = True) -> dict:
        """Hide a course from everything Noir shows by itself, or show it again (hiding.py). `past`: the term that is over it is listed under,
        or "" for one that isn't. Kept in Noir only: nothing at the place changes."""
        course, past = str(course or ""), str(past or "")
        with self._lock:
            due, rules = self._due(), self._marks["away"]
            made = hiding.named(due, course, past)
            if made is None:
                return {"ok": False, "why": hiding.NOT_THERE, "listing": self.listing()}
            gone = terms.past_keys(self._terms(), self._now())
            mine = [row for row in hiding.rows_of(due) if course_key(row.get("course", "")) == course_key(course) and (row.get("past") or "") == past]
            said = [rule for rule in (hiding.hides(rules, row, gone) for row in mine) if rule]  # every word of theirs that hides it now
            self._marks["away"] = [rule for rule in rules if rule not in said]
            if on:
                self._marks["away"] = [*self._marks["away"], {**made, "when": moment(self._now())}][-hiding.MAX_HIDDEN:]
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def sort_as(self, ident: str, sort: str = "") -> dict:
        """Say what sort of thing one is (work to hand in, an exam, a quiz, something else; a calendar event, for one that is on a
        calendar), or with no word, leave it to its name again. Kept in Noir only: nothing at the place knows of it."""
        ident, sort = str(ident or ""), str(sort or "")
        with self._lock:
            due = self._due()
            rows = {one["id"]: one for one in [*due["items"], *due["undated"], *due["rest"]]}
            if ident not in rows:
                return {"ok": False, "why": NOT_LISTED, "listing": self.listing()}
            if sort and sort not in sorts.CHOICES and not (sort == sorts.EVENT and rows[ident].get("kind") == "event"):
                return {"ok": False, "why": NOT_A_SORT, "listing": self.listing()}
            for one in [ident, *rows[ident].get("merged", [])]:  # under every id the row stands for, as a tick is
                self._marks["sorts"].pop(one, None)
                if sort:
                    self._marks["sorts"][one] = sort
            for old in list(self._marks["sorts"])[: max(0, len(self._marks["sorts"]) - MAX_MARKS)]:
                self._marks["sorts"].pop(old, None)  # the oldest go first
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def part_as(self, idents, part: str = "") -> dict:
        """Say which part of its course's grade a thing is (or several, all of one course), or that it is in none (`labels.NOT_GRADED`);
        with no part, leave it to the syllabus again. It is what the thing is called from then on, and where its score counts.
        Kept in Noir only: nothing at the place knows of it."""
        idents = [str(ident) for ident in (idents if isinstance(idents, list) else [idents]) if isinstance(ident, str) and ident][:MAX_MARKS]
        part = " ".join(str(part or "").split())
        with self._lock:
            due = self._due()
            rows = {one["id"]: one for one in [*due["items"], *due["undated"], *due["rest"]]}
            if not idents or any(ident not in rows for ident in idents):
                return {"ok": False, "why": NOT_LISTED, "listing": self.listing()}
            for ident in idents if part not in ("", labels.NOT_GRADED) else []:
                told = next((each for each in due["parts"] if course_key(each["course"]) == course_key(rows[ident].get("course", ""))), None)
                if not told or part not in {one["name"] for one in told["parts"]}:
                    return {"ok": False, "why": NOT_A_PART, "listing": self.listing()}
            for ident in idents:
                for one in [ident, *rows[ident].get("merged", [])]:  # under every id the row stands for, as a tick is
                    self._marks["placed"].pop(one, None)
                    if part:
                        self._marks["placed"][one] = part
                        self._marks["sorts"].pop(one, None)  # the part says how it is taken: an older word for that is no longer theirs
            for old in list(self._marks["placed"])[: max(0, len(self._marks["placed"]) - MAX_MARKS)]:
                self._marks["placed"].pop(old, None)
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def series(self, source: str, course: str, title: str, choice: str) -> dict:
        """Hide calendar events of one name in one course from Home, keep them on purpose, or show them again."""
        rule = [str(source or ""), " ".join(str(course or "").split())[:MAX_COURSE], " ".join(str(title or "").split())[:MAX_TITLE]]
        if rule[0] not in CATALOG or not rule[2] or choice not in ("hide", "keep", "show"):
            return {"ok": False, "why": NOT_KNOWN, "listing": self.listing()}
        with self._lock:
            for name in ("hidden", "kept"):
                self._marks[name] = [one for one in self._marks[name] if one != rule]
            # Shown again is kept on purpose, so it isn't offered for hiding the moment it is back.
            self._marks["hidden" if choice == "hide" else "kept"].append(rule)
            for name in ("hidden", "kept"):
                self._marks[name] = self._marks[name][-MAX_RULES:]
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def _trim(self) -> None:
        for name in ("done", "ignored"):
            if len(self._marks[name]) > MAX_MARKS:
                for old in sorted(self._marks[name], key=self._marks[name].get)[: len(self._marks[name]) - MAX_MARKS]:
                    self._marks[name].pop(old, None)

    def _spread(self) -> None:
        """A tick on a row two places list, put under each one's id, whichever place's row was ticked and whenever the two
        became one: kept under one alone, it went when that place stopped listing the thing, and the other came back not done.
        So for one the user put away."""
        for one in self._due()["items"]:
            ids = [one["id"], *one.get("merged", [])]
            for marks in (self._marks["done"], self._marks["ignored"]) if len(ids) > 1 else ():
                when = next((marks[ident] for ident in ids if ident in marks), None)
                if when:
                    for ident in ids:
                        marks.setdefault(ident, when)
        self._trim()

    def _keep_marks(self, key: str, had: dict, has: dict) -> None:
        """What the user said of a thing outlives a reading that left it out: one list that couldn't be read, or a course missing once from
        a page, took every tick and label with it, with nothing said (review, 26 December 2026). They are kept `KEPT_GONE_DAYS` after the thing
        was last listed. `had`, `has`: when each thing the place listed before, and lists now, is due. Where a place knows its things by name,
        one that comes back due at another time may be another thing: its tick is not put on it."""
        gone, now = self._marks["gone"], self._now()
        of = lambda name: [ident for ident in self._marks[name] if ident.startswith(f"{key}:")]  # noqa: E731
        for ident in {*of("whole"), *(ident for name in SAID for ident in of(name))}:
            if ident in has:
                left = gone.pop(ident, None)
                if left and CATALOG[key].beside and left[1] != has[ident]:
                    self._marks["done"].pop(ident, None)
                    self._marks["ignored"].pop(ident, None)
                continue
            when = gone.setdefault(ident, [moment(now), had.get(ident, "")])[0]
            try:
                long = (now - datetime.fromisoformat(when.replace("Z", "+00:00"))).total_seconds() > KEPT_GONE_DAYS * 86400
            except ValueError:
                long = True
            if long:
                for name in SAID:
                    self._marks[name].pop(ident, None)
                self._marks["whole"] = [one for one in self._marks["whole"] if one != ident]
                gone.pop(ident, None)
        for ident in [ident for ident in gone if ident.startswith(f"{key}:") and not any(ident in self._marks[name] for name in (*SAID, "whole"))]:
            gone.pop(ident)

    def _forget_marks(self, key: str, idents=None) -> None:
        """A place's choices go with it; or only those for things it no longer lists."""
        if idents is None:
            self._marks["gone"] = {ident: told for ident, told in self._marks["gone"].items() if not ident.startswith(f"{key}:")}
            for name in SAID:
                self._marks[name] = {ident: said for ident, said in self._marks[name].items() if not ident.startswith(f"{key}:")}
            self._marks["whole"] = [ident for ident in self._marks["whole"] if not ident.startswith(f"{key}:")]
            for name in ("hidden", "kept"):
                self._marks[name] = [rule for rule in self._marks[name] if rule[0] != key]
        else:
            for name in ("done", "ignored", "sorts"):
                self._marks[name] = {ident: said for ident, said in self._marks[name].items() if not ident.startswith(f"{key}:") or ident in idents}

    def _touched(self, ident) -> bool:
        """Whether the user ticked a thing done or put it away: what is kept aside for when its place lists it another way."""
        return ident in self._marks["done"] or ident in self._marks["ignored"]

    def _hand_on(self, old: str, new: str, names=("done", "ignored")) -> None:
        """What the user said of a thing under one id, said of it under another too."""
        for name in names:
            if old in self._marks[name]:
                self._marks[name].setdefault(new, self._marks[name][old])

    # ------------------------------------------------------------ a pasted list

    def paste(self, key: str, course: str, text: str, of: str = "", keep: bool = False) -> dict:
        """Read one course's pasted list: what was found, what another place lists already (shown once)
        and what it lists on another day (shown twice). Kept only when asked, in place of that course's
        list before; nothing is sent anywhere."""
        place = CATALOG.get(str(key))
        if not place or not place.paste:
            return {"ok": False, "why": NOT_KNOWN}
        course = " ".join(str(course or "").split())[:MAX_COURSE]
        of = str(of or "") if str(of or "") in CATALOG and str(of or "") != place.key else ""
        if not course:
            return {"ok": False, "why": NO_COURSE}
        if not str(text or "").strip():
            return {"ok": False, "why": NOTHING_PASTED}
        try:
            read = place.paste(str(text), course, self._now(), of)
        except ConnectionProblem as problem:
            return {"ok": False, "why": str(problem)}
        except Exception:
            return {"ok": False, "why": NOT_READ_PASTE}
        found, left = read["items"], list(read.get("left") or [])
        with self._lock:
            names = {name: one.name for name, one in CATALOG.items()}
            since = _since(self._now())
            # Read as it will be listed: what is too long past is counted and said, and paired with nothing, or the preview said
            # an old thing was "also on Canvas" and in the same breath that it wasn't listed.
            recent = [item for item in found if _day(item) >= since]
            others = [dict(item) for name, one in self._state.items() if name not in self._beside() for item in one.get("items", []) if _day(item) >= since]
            pairs, alone = _pair([dict(item) for item in recent], others, names)
            near = _near(alone, others, names)  # as the list itself will put them together
            pairs, alone = pairs + near, [one for one in alone if not any(one is each for each, _ in near)]
            held = self._state.get(place.key) or {}
            # Connected another way until now (checked for the user): a pasted list takes that way's place, and its sign-in is forgotten.
            other = place.way(held["way"]) if held and not place.way(held["way"]).pasted else None
            was = next(((name, line) for name, line in held.get("lists", {}).items() if course_key(name) == course_key(course)), None)
            told = {"ok": True, "found": len(recent), "items": [{"title": one["title"], "due": one["due"], "day": one["day"], "state": one["state"]} for one in recent],
                    "matched": [{"title": one["title"], "name": names.get(other["source"], "")} for one, other in pairs],
                    "differ": [{"title": one["title"], "name": one["twin"]["name"], "due": one["twin"]["due"], "day": one["twin"]["day"]} for one in alone if one.get("twin")],
                    "left": left[: gradescope.MAX_LEFT], "unread": len(left), "old": len(found) - len(recent), "back": canvas.BACK_DAYS,
                    # Add them takes the place of the course's list before: said first, since a second course's list pasted under the
                    # first course's name took its place, its ticks with it.
                    "replaces": {"course": was[0], "when": was[1].get("when", ""), "count": was[1].get("count", 0)} if was else None,
                    "ends": other.label if other else ""}
            if not keep:
                return told
            now = moment(self._now())
            one = None
            if other:
                # As they were listed, under the user's own names for their courses. The ticked ones are kept aside, unlisted,
                # until each one's course is pasted: lists are pasted a course at a time, and at the first one every other
                # course's ticks went.
                listed = self._listed(place.key, held)

                def alone(item: dict) -> bool:
                    # The only thing of its name and hour among everything the check listed. Only such a one may be found
                    # again by its name and hour on a list pasted under another name for its course: what is kept aside
                    # is only what was ticked, so its twin in another course would not be known of later.
                    return len([one for one in listed if one["due"] == item["due"] and one.get("day") == item.get("day")
                                and _related(_same_name(one.get("title")), _same_name(item.get("title")))]) == 1

                earlier = [item for item in held["was"] if isinstance(item, dict) and _readable(item, place.key)] if isinstance(held.get("was"), list) else []
                checked = [{**{name: value for name, value in item.items() if name not in WORKED_OUT}, "alone": alone(item)} for item in listed if self._touched(item["id"]) and _day(item) >= since]
                checked = (checked + [item for item in earlier if self._touched(item.get("id")) and item["id"] not in {one["id"] for one in checked}])[:MAX_MARKS]
                self._end_wait(place.key)
                self._forget_secrets(place)
                self._held.pop(place.key, None)
                self._state.pop(place.key)
                one = {"way": next(way.key for way in place.ways if way.pasted), "values": {}, "since": now, "found": "", "checked": "", "error": "", "items": [], "lists": {}, "was": checked}
            one = one or self._state.get(place.key) or {"way": next(way.key for way in place.ways if way.pasted), "values": {}, "since": now, "found": "", "checked": "", "error": "", "items": [], "lists": {}}
            one.setdefault("lists", {})
            aside = [item for item in one["was"] if isinstance(item, dict) and _readable(item, place.key) and _day(item) >= since] if isinstance(one.get("was"), list) else []
            checked = [item for item in aside if _same_course(item, {"course": course})]

            def fits(gone: dict) -> list:
                return [item for item in found if item["due"] == gone["due"] and item["day"] == gone.get("day") and _related(_same_name(item["title"]), _same_name(gone["title"]))]
            # A course is one course however its spaces and capitals are written: its old list goes, by either spelling, and each
            # tick on it goes to the same thing on the new one, matched by its day and time and its name. Ids were made one way
            # by an earlier Noir and another now, and every tick went at the first paste after.
            # So for the things of this course that the other way listed, which it listed under its own name for the course.
            old = [item for item in one["items"] if _same_course(item, {"course": course})] + checked
            for gone in old:
                if self._touched(gone["id"]) and gone["id"] not in {item["id"] for item in found}:
                    same = fits(gone)
                    if len(same) == 1:
                        self._hand_on(gone["id"], same[0]["id"])
            # A course the check listed under its own name, never matched with one of the user's, and now pasted under
            # another name: its ticked things are found by name and hour alone, each only if it was the only one of its
            # name and hour among everything the check listed, and only onto the one pasted thing that answers to it.
            for gone in [item for item in aside if item not in checked and item.get("alone") is True and self._touched(item["id"])]:
                same = fits(gone)
                if len(same) == 1:
                    self._hand_on(gone["id"], same[0]["id"])
                    checked.append(gone)  # it has its thing now
            one["items"] = [item for item in one["items"] if not _same_course(item, {"course": course})] + [{**item, "pasted": now} for item in found]
            one["lists"] = {**{name: line for name, line in one["lists"].items() if course_key(name) != course_key(course)}, course: {"when": now, "count": len(recent), "of": of}}
            one["checked"], one["found"], one["error"] = now, canvas.count(len(one["items"]), "assignment", "assignments"), ""
            aside = [item for item in aside if item not in checked]  # this course's have their list now
            one.pop("was", None)
            if aside:
                one["was"] = aside
            self._state[place.key] = one
            self._forget_marks(place.key, {item["id"] for item in [*one["items"], *aside]})
            self._spread()
            self._write_file()
            return {**told, "listing": self.listing()}

    def unpaste(self, key: str, course: str) -> dict:
        """Take one course's pasted list away. With none left, the place is no longer connected."""
        place = CATALOG.get(str(key))
        with self._lock:
            one = self._state.get(place.key) if place else None
            if one and any(course_key(name) == course_key(course) for name in one.get("lists", {})):
                one["lists"] = {name: told for name, told in one["lists"].items() if course_key(name) != course_key(course)}
                one["items"] = [item for item in one["items"] if not _same_course(item, {"course": course})]
                one["found"] = canvas.count(len(one["items"]), "assignment", "assignments")
                if not one["lists"]:
                    self._state.pop(place.key)
                    self._forget_marks(place.key)
                else:
                    aside = one["was"] if isinstance(one.get("was"), list) else []  # another course's ticks, still waiting for its list
                    self._forget_marks(place.key, {item["id"] for item in [*one["items"], *aside] if isinstance(item, dict) and isinstance(item.get("id"), str)})
                self._write_file()
        return self.listing()

    # ------------------------------------------------------------ what a window asks

    def connect(self, key: str, way: str, values: dict) -> dict:
        """Connect a place one way, with what the user typed. It is tried first: nothing is
        kept unless the place answered. Then what is due is read at once."""
        place = CATALOG.get(str(key))
        chosen = place.way(str(way)) if place else None
        if not chosen:
            return {"ok": False, "why": NOT_KNOWN}
        if chosen.pasted:
            return {"ok": False, "why": PASTE_IT.format(name=place.name)}
        if chosen.consent and (values or {}).get("agreed") is not True:  # nothing opens, and nothing is asked of the place, until the user has agreed
            return {"ok": False, "why": AGREE_FIRST}
        if chosen.helper:
            return self._connect_helper(place, chosen)
        given = {setting.slot: str((values or {}).get(setting.slot) or "").strip() or setting.usual for setting in chosen.settings}
        for setting in chosen.settings:
            if not given[setting.slot]:
                return {"ok": False, "why": NEEDED.format(label=setting.label)}
        if chosen.own:
            return self._connect_own(place, chosen, given, terms=chosen.consent.terms if chosen.consent else 0)
        if chosen.signs_in:
            # The form says what connecting this way does for every course: pressing it is the yes to that.
            return self._begin(place, chosen, given, agreed=moment(self._now()) if chosen.consent else "", terms=chosen.consent.terms if chosen.consent else 0, finds=bool(place.search))
        try:
            checked = place.check(chosen.key, given, self._now(), self._stand_in(place))
        except ConnectionProblem as problem:
            return {"ok": False, "why": str(problem)}
        except Exception:  # a fault in the reading: said plainly, and never with what the fault held, which may be the secret
            return {"ok": False, "why": NOT_UNDERSTOOD.format(name=place.name)}
        with self._lock:
            try:
                self._forget_secrets(place)
                for setting in chosen.settings:
                    if setting.kind == SECRET:
                        self._keys.set(f"{place.key}:{setting.slot}", checked["values"][setting.slot])
            except Exception:  # no password store on this computer, or it refused
                self._forget_secrets(place)
                return {"ok": False, "why": NO_STORE}
            self._state[place.key] = {"way": chosen.key, "values": {s.slot: checked["values"][s.slot] for s in chosen.settings if s.kind != SECRET},
                                      "since": moment(self._now()), "found": checked["found"], "checked": "", "error": "", "items": []}
            self._write_file()
        self._retire(place, chosen.key)
        self._let_typed()  # what an earlier way's yes covered goes with that way
        self.check(place.key)
        return {"ok": True, "found": checked["found"], "listing": self.listing()}

    def _retire(self, place: Connection, kept: str = "") -> None:
        """What read a place another way than the one it is connected by now (`kept`; none, once it is disconnected) reads it no more, and is
        forgotten: Noir's own browser with the sign-in in it, and the helper's program with what it read. Until 26 December 2026 only the way a
        place was last connected by was ended: a student who changed from Noir's own browser to the calendar link and then disconnected went on
        being read with their sign-in, with no card saying so (found by two reviewers)."""
        ways = [way for way in place.ways if way.key != kept]
        if any(way.helper for way in ways) and not self._helper.practice and self._helper.is_set_up():
            self._helper.remove()  # the browsers are no longer told of the helper's program, and what it read goes
            if self._fills:  # it still puts answers in hand-in pages: that was a yes of its own
                self._helper.set_up()
                self._helper.let_read(False)
        elif any(way.helper for way in ways) and self._helper.practice:
            self._helper.remove()
        if any(way.own for way in ways):
            self._own.remove()

    def _connect_helper(self, place: Connection, chosen) -> dict:
        """Connect a place by the helper in the user's own browser. Nothing is typed and nothing is asked of the place: the
        small program the helper talks to is named to the browsers, and from then on what the helper hands over is read.
        A secret this way keeps on underneath (a calendar link connected before) stays where it is."""
        done = self._helper.set_up()
        if not done.get("ok"):
            return {"ok": False, "why": done.get("why") or NOT_UNDERSTOOD.format(name=place.name)}
        self._end_wait(place.key)
        self._take_whole(place, chosen, {})
        self._retire(place, chosen.key)
        self._helper.let_read(True)  # it may have been there only to put answers in
        self.check(place.key)
        return {"ok": True, "found": "", "listing": self.listing()}

    def _take_whole(self, place: Connection, chosen, values: dict, agreed: str = "") -> None:
        """A place is connected by a way that reads it whole, in place of whichever way it was connected by: what that way
        keeps on underneath stays, a tick stays with its thing, and what was listed stays listed until the first reading."""
        with self._lock:
            before = self._state.get(place.key) or {}
            carried = {}
            for slot in chosen.holds:
                try:
                    carried[slot] = self._keys.get(f"{place.key}:{slot}") or ""
                except Exception:
                    carried[slot] = ""
            try:
                self._forget_secrets(place)
                for slot, value in carried.items():
                    if value:
                        self._keys.set(f"{place.key}:{slot}", value)
            except Exception:
                pass  # a password store that refuses costs what was kept underneath, not this way in
            self._held.pop(place.key, None)
            # A thing ticked under the id another way in knew it by is the same thing under this way's.
            if place.same:
                for name in SAID:
                    for ident, value in list(self._marks[name].items()):
                        now = place.same(ident)
                        if now and now != ident:
                            self._marks[name].setdefault(now, value)
            # What was listed stays listed until the helper's first reading is in: a list never goes blank for a change of way.
            self._state[place.key] = {"way": chosen.key, "values": dict(values), "since": moment(self._now()), "agreed": agreed or moment(self._now()), **({"terms_agreed": chosen.consent.terms} if chosen.consent else {}), "found": "", "checked": "", "error": "",
                                      "items": [item for item in before.get("items", []) if isinstance(item, dict)], **({"standing": before["standing"]} if before.get("standing") else {})}
            self._write_file()
        self._let_typed()

    # ------------------------------------------------------------ a browser of Noir's own, signed in to once

    def _connect_own(self, place: Connection, chosen, given: dict, terms: int = 0) -> dict:
        """Open the sign-in window of Noir's own browser on the place. Nothing is asked of the place, and nothing kept, until
        the user has signed in there and closed it; a place connected before stays as it was until then. `terms`: which wording
        of what this way says the user has just agreed to; 0 where the window is only opened again."""
        with self._lock:
            waiting = self._signing.get(place.key)
            if waiting and waiting.get("cancel") and not waiting.get("failed"):
                waiting = True
            else:
                waiting = False
        if waiting:  # its window is open already: brought forward, never a second one
            self._own.show()
            return {"ok": True, "waiting": True, "window": True, "listing": self.listing()}
        try:
            checked = place.check(chosen.key, given, self._now(), self._stand_in(place))  # what was typed, tidied: nothing is reached
        except ConnectionProblem as problem:
            return {"ok": False, "why": str(problem)}
        except Exception:
            return {"ok": False, "why": NOT_UNDERSTOOD.format(name=place.name)}
        self._end_wait(place.key)
        signing = {"way": chosen.key, "values": checked["values"], "agreed": moment(self._now()), "terms": terms, "why": "", "cancel": self._own.cancel}
        with self._lock:
            self._signing[place.key] = signing
        if terms and chosen.consent.typed and terms >= chosen.consent.typed:
            self._own.let_typed(True)  # the sheet just agreed to says so; a sign-in that comes to nothing takes it back
        began = self._own.sign_in(checked["values"]["address"], lambda how, why, signed: self._own_signed(place.key, signing, how, why, signed), self._say)
        with self._lock:
            still = self._signing.get(place.key)
            if not began.get("ok") and still is signing:
                self._signing.pop(place.key)
        if not began.get("ok"):
            self._let_typed()
            return {"ok": False, "why": began.get("why") or NOT_UNDERSTOOD.format(name=place.name)}
        if still is signing:
            return {"ok": True, "waiting": True, "window": True, "listing": self.listing()}
        # Answered already (a practice run's made-up browser signs in at once): connected, or said why not.
        return {"ok": False, "why": still.get("why", "")} if still and still.get("failed") else {"ok": True, "found": "", "listing": self.listing()}

    def _own_signed(self, key: str, signing: dict, how: str, why: str, signed: bool) -> None:
        """The sign-in window was closed and the place asked who is there. Signed in, the place is connected by this way and
        read; otherwise nothing is kept and the card says why."""
        place = CATALOG[key]
        with self._lock:
            given_up = self._signing.get(key) is not signing
        if given_up or not signed:
            self._let_typed()  # what an earlier yes covers, and no more
        if given_up:
            return  # nothing is kept
        if not signed:
            self._fail(key, signing, OWN_WHY_NOT.get(how) or why or NOT_UNDERSTOOD.format(name=place.name))
            return
        with self._lock:
            before = self._state.get(key) or {}
            again = before.get("way") == signing["way"] and before.get("values") == signing["values"]
        if not again:  # signed in again the same way, what is kept stays as it is
            self._take_whole(place, place.way(signing["way"]), signing["values"], signing["agreed"])
            self._retire(place, signing["way"])
        elif signing["terms"]:  # the sheet was shown and agreed to again: that yes is to today's wording
            with self._lock:
                if key in self._state:
                    self._state[key]["terms_agreed"] = signing["terms"]
                    self._write_file()
            self._let_typed()
        with self._lock:
            if self._signing.get(key) is signing:
                self._signing.pop(key)
        self.check(key)
        self._say()

    def _forget_secrets(self, place: Connection) -> None:
        for each in place.ways:
            for slot in [setting.slot for setting in each.settings if setting.kind == SECRET] + list(each.holds):
                try:
                    self._keys.forget(f"{place.key}:{slot}")
                except Exception:
                    pass

    def disconnect(self, key: str) -> dict:
        """Forget a connection: its secrets leave the password store and what was read goes with it.
        What it handed a task before stays where it was put: that is the user's material now."""
        place = CATALOG.get(str(key))
        if place and not self._held_shut:  # what is connected isn't known then, and nothing is changed: its sign-in was deleted all the same
            self._end_wait(place.key)
            with self._lock:
                self._forget_secrets(place)
                self._held.pop(place.key, None)
                for name in list(self._sites()) if place.key == websites.KEY else []:
                    self._sites_kept.drop(name)
                    self._sites_read += 1
                gone = self._state.pop(place.key, None) is not None
                if any(self._marks.values()):
                    self._forget_marks(place.key)
                    gone = True
                if gone:
                    self._write_file()
            self._retire(place)  # every way it may ever have been read by
            self._let_typed()
        return self.listing()

    # ------------------------------------------------------------ a sign-in at the place itself

    def _say(self) -> None:
        tell = self._tell
        if tell:
            try:
                tell(self.listing())
            except Exception:
                pass  # a window that is closing

    def _end_wait(self, key: str) -> None:
        with self._lock:
            signing = self._signing.pop(key, None)
        if signing:
            self._let_go(signing)

    @staticmethod
    def _let_go(signing: dict) -> None:
        """A sign-in's wait is over: its port, its clock and its window are let go of."""
        if signing.get("wait"):
            signing["wait"].close()
        if signing.get("timer"):
            signing["timer"].cancel()
        if signing.get("window") is not None:
            try:
                signing["window"].close()
            except Exception:
                pass  # a window already gone
        if signing.get("cancel"):  # the sign-in window of Noir's own browser: closed, and the site is asked nothing
            try:
                signing["cancel"]()
            except Exception:
                pass

    def _begin(self, place: Connection, way, given: dict, agreed: str = "", terms: int = 0, finds: bool | None = None) -> dict:
        """Open a way in that ends at the place's own sign-in: what was typed is looked at, and
        the browser is then waited for. Nothing is kept until it comes back and the place has
        taken what it brought; a place connected before stays as it was until then."""
        state = secrets.token_urlsafe(32)  # said to the place and expected back, so no other page can end this wait
        try:
            begun = place.begin(way.key, given, state)
        except ConnectionProblem as problem:
            return {"ok": False, "why": str(problem)}
        except Exception:
            return {"ok": False, "why": NOT_UNDERSTOOD.format(name=place.name)}
        with self._lock:
            # Pressed again with the very same typed: it is the sign-in already open, so whichever tab the user finishes in is the
            # right one. A new one each time turned the first tab away.
            going = self._signing.get(place.key) or {}
            if (going.get("wait") and not going.get("failed") and not going.get("answered") and (going["way"], going["values"], going.get("finds")) == (way.key, begun["values"], finds)
                    and going["wait"].again()):
                going.pop("back", None)
                return {"ok": True, "waiting": True, "open": going["open"], "listing": self.listing()}
        self._end_wait(place.key)
        if way.window:
            return self._open(place, way, begun, agreed, terms)
        signing = {"way": way.key, "values": begun["values"], "state": state, "open": begun["open"], "why": "", "wait": None, "finds": finds}
        with self._lock:
            self._signing[place.key] = signing
            self._given[place.key] = [*self._given.get(place.key, []), state][-GIVEN_KEPT:]
        if self.practice:  # no browser and no listening: the made-up place says yes at once
            self._answered(place.key, {"state": state, "code": "practice"})
            with self._lock:
                failed = self._signing.pop(place.key, None)
                found = "" if failed else self._state[place.key]["found"]
            if not failed and self._state[place.key].get("finds"):
                self.gather(place.key)  # nothing is really fetched, so there is nothing to wait for
            return {"ok": False, "why": failed.get("why", "")} if failed else {"ok": True, "found": found, "listing": self.listing()}
        wait = Wait(begun["port"], begun["path"], lambda query: self._answered(place.key, query), SIGN_IN_SECONDS, lambda: self._late(place.key, signing))
        try:
            self._listen(wait)
        except OSError:
            wait.close()
            with self._lock:
                if self._signing.get(place.key) is signing:
                    self._signing.pop(place.key)
            return {"ok": False, "why": PORT_BUSY.format(name=place.name, port=begun["port"])}
        signing["wait"] = wait
        return {"ok": True, "waiting": True, "open": begun["open"], "listing": self.listing()}

    def _listen(self, wait: Wait) -> None:
        """Start a wait. A wait of Noir's own that has just ended lets go of its port a moment
        after it answered the browser: a new sign-in begun in that moment waits for it, once,
        and is not told that another program has the port."""
        try:
            wait.start()
        except OSError:
            with self._lock:
                ending = [one for one in self._waits if one.port == wait.port]
            if not ending:
                raise
            for one in ending:
                one.over.wait(LET_GO_SECONDS)
            wait.start()
        finally:
            with self._lock:
                self._waits = [one for one in self._waits if not one.over.is_set()] + [wait]

    def _fail(self, key: str, signing: dict, why: str) -> None:
        with self._lock:
            if self._signing.get(key) is signing:
                self._signing[key] = {"way": signing["way"], "failed": True, "why": why}
        self._say()

    def _late(self, key: str, signing: dict) -> None:
        """Nobody came back in time: the wait is over and nothing was kept."""
        with self._lock:
            waiting = self._signing.get(key) is signing and not signing.get("answered")
        if waiting:
            place = CATALOG[key]  # an error the place shows on its own page never comes back here, and looks like nobody coming
            self._fail(key, signing, " ".join([NOBODY_CAME.format(name=place.name), *([SHOWED_AN_ERROR.format(name=place.name), place.puts_right] if place.puts_right else [])]))
            self._let_go(signing)

    # ------------------------------------------------------------ a sign-in on the place's own page, in a window Noir opens

    def _open(self, place: Connection, way, begun: dict, agreed: str, terms: int = 0) -> dict:
        """Open the place's own sign-in page in a window and watch where it goes. The password is
        typed on that page and never comes here. Nothing is kept until a page of the place's own
        holds a sign-in the place takes; a place connected before stays as it was until then."""
        signing = {"way": way.key, "values": begun["values"], "open": begun["open"], "why": "", "wait": None, "window": None, "timer": None, "agreed": agreed, "terms": terms}
        with self._lock:
            self._signing[place.key] = signing
        if self.practice:  # no window: the made-up place is signed in to at once
            self._tried(place.key, signing, lambda: place.practice_holds(begun["open"]) if place.practice_holds else [], True)
            with self._lock:
                failed = self._signing.pop(place.key, None)
                found = "" if failed else self._state[place.key]["found"]
            return {"ok": False, "why": failed.get("why", "")} if failed else {"ok": True, "found": found, "listing": self.listing()}
        handle = None
        if self._opener is not None:
            try:
                handle = self._opener(place.name, begun["open"], lambda url, cookies: self._page(place.key, signing, url, cookies), lambda: self._shut(place.key, signing))
            except Exception:
                handle = None
        if handle is None:
            with self._lock:
                if self._signing.get(place.key) is signing:
                    self._signing.pop(place.key)
            return {"ok": False, "why": NO_WINDOW.format(name=place.name)}
        timer = threading.Timer(SIGN_IN_SECONDS, lambda: self._late(place.key, signing))
        timer.daemon = True
        with self._lock:
            signing["window"], signing["timer"] = handle, timer
            over = self._signing.get(place.key) is not signing  # the window's first page settled it before this came back
        if over:
            self._let_go(signing)
        else:
            timer.start()
        return {"ok": True, "waiting": True, "window": True, "listing": self.listing()}

    def _shut(self, key: str, signing: dict) -> None:
        """The user closed the sign-in window themself: the wait is over, with nothing kept."""
        with self._lock:
            ours = self._signing.get(key) is signing and not signing.get("answered")
            if ours:
                self._signing.pop(key)
        if ours:
            if signing.get("timer"):
                signing["timer"].cancel()
            self._say()

    def _page(self, key: str, signing: dict, url: str, cookies) -> None:
        """The sign-in window reached a page. Only a page of the place's own, past its sign-in, is worth trying;
        a school's own sign-in on the way there is passed by, and nothing of it is looked at."""
        place = CATALOG[key]
        try:
            how = place.arrived(signing["way"], signing["values"], str(url or "")) if place.arrived else ""
        except Exception:
            how = ""
        if how:
            self._tried(key, signing, cookies, how == "sure")

    def _tried(self, key: str, signing: dict, cookies, sure: bool) -> None:
        """Try the sign-in the window holds. Not one yet: go on waiting. One the place takes: kept, in
        the password store and nowhere else, the window closed, and the place read at once. A page only
        someone signed in is shown, with a sign-in the place won't take from here, ends it with why."""
        place = CATALOG[key]
        way = place.way(signing["way"])
        while True:
            with self._lock:
                if self._signing.get(key) is not signing or signing.get("answered"):
                    return
                if signing.get("trying"):
                    signing["again"] = (cookies, sure)  # the page reached while one was being tried is tried after it
                    return
                signing["trying"] = True
            held, problem, done = {}, "", None
            try:
                try:
                    holds = cookies()
                except Exception:
                    holds = []  # a window on its way out
                done = place.finish(way.key, holds, Reach(values=dict(signing["values"]), now=self._now(), door=self._stand_in(place), held=held))
            except SignedOut:
                with self._lock:
                    signing["trying"] = False
                    again = signing.pop("again", None)
                if again:
                    cookies, sure = again
                    continue
                if not sure:
                    return
                problem = NOT_TAKEN.format(name=place.name)
            except ConnectionProblem as trouble:
                problem = str(trouble)
            except Exception:
                problem = NOT_UNDERSTOOD.format(name=place.name)
            break
        if problem:
            self._fail(key, signing, problem)
            self._let_go(signing)
            return
        with self._lock:
            if self._signing.get(key) is not signing:  # given up on while the place was asked
                return
            signing["answered"] = True
            try:
                self._forget_secrets(place)
                for slot in way.holds:
                    if (done.get("secrets") or {}).get(slot):
                        self._keys.set(f"{key}:{slot}", done["secrets"][slot])
            except Exception:  # no password store on this computer, or it refused
                self._forget_secrets(place)
                self._signing[key] = {"way": signing["way"], "failed": True, "why": NO_STORE}
                stored = False
            else:
                stored = True
                # Signed in again the same way, what was read before stays: else everything posted while signed out would
                # count as there from the start, and nothing of it be told as new.
                before = self._state.get(key) or {}
                if before.get("way") == way.key:
                    kept = {name: before[name] for name in ("items", "courses", "goes", "checked", "agreed", "terms_agreed", "was", "loose", "grades", "papers") if name in before}
                else:
                    # It takes another way's place (a pasted list's), and nothing of that list is passed off as what the check
                    # read. What was ticked there is kept aside, unlisted, so the first check that can be read puts each tick
                    # on the same thing: a list is often filed under the course site's name for the course, and by its id
                    # alone every tick on it went.
                    earlier = [item for item in before["was"] if isinstance(item, dict) and _readable(item, key)] if isinstance(before.get("was"), list) else []
                    aside = [dict(item) for item in [*before.get("items", []), *earlier] if self._touched(item.get("id"))][:MAX_MARKS]
                    kept = {"was": aside} if aside else {}
                now = moment(self._now())
                self._state[key] = {"way": way.key, "values": {s.slot: signing["values"][s.slot] for s in way.settings if s.kind != SECRET},
                                    "since": now, "found": done["found"], "checked": "", "error": "", "items": [], **kept,
                                    "agreed": signing.get("agreed") or kept.get("agreed") or now}
                if way.consent and signing.get("terms"):  # agreed to now, by the sheet as it reads today; signed in again, the yes is the one given before
                    self._state[key]["terms_agreed"] = signing["terms"]
                self._held[key] = {}
                self._signing.pop(key)
                self._write_file()
        self._let_go(signing)
        if stored:
            self.check(key, asked=True)
        self._say()

    def _answered(self, key: str, query: dict) -> tuple[str, bool]:
        """The browser came back. What it brought is taken only if it is the answer to the
        sign-in being waited for; then the place is asked to take it, and only then is
        anything kept. Hands back the words for the browser, and whether the wait is over."""
        place = CATALOG[key]
        with self._lock:
            signing = self._signing.get(key)
            ours = bool(signing and not signing.get("failed") and not signing.get("answered")
                        and hmac.compare_digest(str(query.get("state") or "").encode(), signing["state"].encode()))
            if ours:
                signing["answered"] = True  # one answer to one sign-in
        if not ours:
            return self._not_ours(place, str(query.get("state") or ""), bool(query.get("error"))), False
        code = str(query.get("code") or "")
        if query.get("error") or not code:
            self._fail(key, signing, f"{DECLINED.format(name=place.name)} {place.puts_right}".strip())
            return CAME_BACK_BADLY, True
        way, held = place.way(signing["way"]), {}
        try:
            done = place.finish(way.key, code, Reach(values=dict(signing["values"]), now=self._now(), door=self._stand_in(place), held=held))
        except ConnectionProblem as problem:
            self._fail(key, signing, str(problem))
            return CAME_BACK_BADLY, True
        except Exception:
            self._fail(key, signing, NOT_UNDERSTOOD.format(name=place.name))
            return CAME_BACK_BADLY, True
        with self._lock:
            if self._signing.get(key) is not signing:  # given up on while the place was asked
                return OLD_TAB, True
            try:
                self._forget_secrets(place)
                for setting in way.settings:
                    if setting.kind == SECRET:
                        self._keys.set(f"{key}:{setting.slot}", signing["values"][setting.slot])
                for slot in way.holds:
                    if (done.get("secrets") or {}).get(slot):
                        self._keys.set(f"{key}:{slot}", done["secrets"][slot])
            except Exception:  # no password store on this computer, or it refused
                self._forget_secrets(place)
                self._signing[key] = {"way": signing["way"], "failed": True, "why": NO_STORE}
                stored = False
            else:
                stored = True
                before = self._state.get(key) or {}
                self._state[key] = {"way": way.key, "values": {s.slot: signing["values"][s.slot] for s in way.settings if s.kind != SECRET},
                                    "since": moment(self._now()), "found": done["found"], "checked": "", "error": "", "items": [],
                                    # Signed in again the same way: the courses kept up with stay as they were, less the trouble
                                    # that the sign-in had ended, which their lines went on saying beside a card that said Connected.
                                    **({"follows": {ckey: {**told, "error": ""} for ckey, told in before["follows"].items()}} if before.get("way") == way.key and before.get("follows") else {}),
                                    # Whether each course's own is looked for: on the form's yes, or, signed in again, as it was.
                                    **({"finds": True} if (before.get("finds") if signing.get("finds") is None else signing["finds"]) else {}),
                                    **({name: before[name] for name in ("skip", "looked") if before.get("way") == way.key and before.get(name)})}
                again = bool(self._state[key].get("follows") or self._state[key].get("finds"))
                self._took[key] = signing["state"]
                self._held[key] = held
                self._signing.pop(key)
                self._write_file()
        self._say()
        if stored and again and not self.practice:  # and what they missed while signed out is looked for now, with nobody asking
            threading.Thread(target=self.gather, args=(key,), name="noir-gather", daemon=True).start()
        return (CAME_BACK.format(name=place.name) if stored else CAME_BACK_BADLY), True

    def _not_ours(self, place: Connection, state: str, refused: bool) -> str:
        """The browser came back with something that is not the answer waited for. Nothing is taken from it and no wait is
        ended by it, since any page the user has open could send one; what it most likely is, is said in the browser and on
        the card, in Noir's own words alone. An error a place sends back without the mark it was given is the likeliest of
        all: that is how a client made wrongly there first showed itself."""
        def same(one: str) -> bool:
            return hmac.compare_digest(one.encode(), state.encode())

        with self._lock:
            signing = self._signing.get(place.key) or {}
            if signing.get("failed"):
                return CAME_BACK_BADLY
            if signing.get("answered") and same(signing["state"]):
                return ALREADY_HAS
            if not signing and state and place.key in self._state and same(self._took.get(place.key, "")):
                return CAME_BACK.format(name=place.name)
            if any(same(one) for one in self._given.get(place.key, [])):
                words, back = OLD_TAB, BACK_OLD
            elif refused:
                words, back = TURNED_BACK.format(name=place.name), " ".join([BACK_TURNED.format(name=place.name), place.puts_right, TYPE_AGAIN])
            else:
                words, back = NOT_THIS_ONE, " ".join([BACK_UNKNOWN, place.puts_right, TYPE_AGAIN])
            news = bool(signing) and not signing.get("answered") and signing.get("back") != back
            if news:
                signing["back"] = back
        if news:
            self._say()
        return words

    def connected(self) -> bool:
        """Whether any place is connected at all."""
        return bool(self._state)

    def stop_connecting(self, key: str) -> dict:
        """Give up on a sign-in being waited for, or put away why the last one failed. What was connected before stays."""
        self._end_wait(str(key))
        return self.listing()

    def sign_in(self, key: str) -> dict:
        """A place's sign-in, opened again: the one being waited for, or a new one with what is
        kept, for a place whose sign-in ran out."""
        place = CATALOG.get(str(key))
        if not place:
            return {"ok": False, "why": NOT_KNOWN}
        with self._lock:
            signing = self._signing.get(place.key)
            if signing and not signing.get("failed") and signing.get("cancel"):  # the window of Noir's own browser, brought forward
                self._own.show()
                return {"ok": True, "waiting": True, "window": True, "listing": self.listing()}
            if signing and not signing.get("failed"):
                if place.way(signing["way"]).window:  # the window is brought forward; its address is never a page's to have
                    try:
                        signing["window"].show()
                    except Exception:
                        pass
                    return {"ok": True, "waiting": True, "window": True, "listing": self.listing()}
                if signing.get("wait"):  # opened again, it has its whole time again
                    signing["wait"].again()
                signing.pop("back", None)
                return {"ok": True, "waiting": True, "open": signing["open"], "listing": self.listing()}
            one = self._state.get(place.key)
            way = place.way(one["way"]) if one else None
            if not way or not (way.signs_in or way.own):
                return {"ok": False, "why": NOT_CONNECTED.format(name=place.name)}
            agreed = one.get("agreed", "") if isinstance(one.get("agreed", ""), str) else ""
            given = dict(one["values"])
            if way.own:  # the sign-in ran out: the window again, with nothing typed. Signed in the same way, what is kept stays, its yes included
                return self._connect_own(place, way, given)
            for setting in way.settings:
                if setting.kind == SECRET:
                    given[setting.slot] = self._keys.get(f"{place.key}:{setting.slot}")
        if any(not given.get(setting.slot) for setting in way.settings):
            return {"ok": False, "why": SECRET_GONE.format(name=place.name)}
        return self._begin(place, way, given, agreed=agreed)

    # ------------------------------------------------------------ what a place hands a task

    def _reach(self, place: Connection, one: dict) -> Reach | None:
        """What a signed-in place's code is handed: the settings with their secrets, and the
        pass held for it. None when a secret that was typed is no longer in the password store."""
        way = place.way(one["way"])
        held = self._held.setdefault(place.key, {})
        values = dict(one["values"])
        for slot in [setting.slot for setting in way.settings if setting.kind == SECRET] + list(way.holds):
            values[slot] = held.get("kept", {}).get(slot) or self._keys.get(f"{place.key}:{slot}")
        if any(not values.get(setting.slot) for setting in way.settings):
            return None

        def keep(slot: str, value: str) -> None:
            # A secret the place changed. Held here too, so a password store that refuses costs a sign-in next time, not this answer.
            # Only while the sign-in it was asked with still stands: signed out, or signed in again, while the place was
            # answering, what comes back is no longer this connection's, and kept, it put a forgotten sign-in back in the
            # password store and wrote an ended one over a new one.
            with self._lock:
                if self._held.get(place.key) is not held:
                    return
                held.setdefault("kept", {})[slot] = value
                try:
                    self._keys.set(f"{place.key}:{slot}", value)
                except Exception:
                    pass

        handed = None
        if way.whole:  # what a browser last read of this place, the user's own with the helper in it or Noir's own: on this computer already
            handed = place.practice_handed(self._now()) if self.practice and place.practice_handed else self._reader(way).handed(place.key)
            handed = self._with_sites(place.key, handed)  # and each course's own website beside it, where the user let Noir read that
        return Reach(values=values, now=self._now(), door=self._stand_in(place), held=held, keep=keep, handed=handed, apart=self._apart)

    def _host_kept(self, place: Connection, way, one: dict) -> str:
        """The host of a link kept for a connected place (a calendar's): only the host is ever said. Looked at once, and
        again after anything of the connections was written down (`_write_file`): a link changed in the same second kept the old host."""
        if place.key not in self._hosts:
            host = ""
            for slot in [*(setting.slot for setting in way.settings if setting.kind == SECRET), *way.holds]:
                try:
                    parts = urlsplit(self._keys.get(f"{place.key}:{slot}") or "")
                except Exception:
                    continue
                if parts.scheme == "https" and parts.netloc:
                    host = parts.netloc
                    break
            self._hosts[place.key] = host
        return self._hosts[place.key]

    def _reader(self, way):
        """What reads a place whole for one way in: the helper in the user's own browser, or a browser of Noir's own."""
        return self._own if way.own else self._helper

    def _handed(self, key: str, ask) -> dict:
        """One question to a place that hands tasks something, with every trouble said. A place
        that no longer takes the sign-in is marked so, and its card says it; one that answers
        again is no longer marked."""
        place = CATALOG.get(str(key))
        if not place:
            return {"ok": False, "why": NOT_KNOWN}
        with self._lock:
            one = self._state.get(place.key)
            if not one:
                return {"ok": False, "why": NOT_CONNECTED.format(name=place.name)}
            if not place.gives or not place.fetch:
                return {"ok": False, "why": NOTHING_TO_GIVE.format(name=place.name)}
            way = place.way(one["way"])
            if not way or not way.gives:
                return {"ok": False, "why": NOT_BY_THIS_WAY.format(name=place.name, way=(way.label if way else "way in").lower())}
            reach = self._reach(place, one)
        if reach is None:
            return {"ok": False, "why": SECRET_GONE.format(name=place.name)}
        answer, problem, out = None, "", False
        with self._asking:
            try:
                answer = ask(place, place.way(one["way"]), reach)
            except SignedOut as trouble:
                problem, out = str(trouble), True
            except ConnectionProblem as trouble:
                problem = str(trouble)
            except Exception:
                problem = NOT_UNDERSTOOD.format(name=place.name)
        # The card's own trouble is only that the sign-in ran out; any other trouble is this question's alone.
        stands = problem if out else "" if not problem else None
        changed = False
        with self._lock:
            now = self._state.get(place.key)
            if stands is not None and now is not None and now.get("since") == one.get("since") and now.get("error", "") != stands:
                now["error"], changed = stands, True
                self._write_file()
        if changed:
            self._say()
        return {"ok": False, "why": problem} if problem else answer

    def material(self, key: str) -> dict:
        """What a connected place lists for the user to pick from."""
        return self._handed(key, lambda place, way, reach: {"ok": True, "items": place.listed(way.key, reach) if place.listed else []})

    def fetch(self, key: str, what: str) -> dict:
        """One thing a place holds, fetched for a task: as a file in the app's own folder, with
        how much it says. `what` is an id from the place's list, or a link the user pasted.
        A practice run keeps no file and hands the words back."""
        def ask(place, way, reach):
            from ..agents.files import CAPTIONS, captions_text

            got = place.fetch(way.key, str(what or ""), reach)
            told = {"ok": True, "name": got["name"], "words": got["words"], "minutes": got.get("minutes", 0), "what": place.gives.what, "from": place.name}
            if self._path is None:
                return dict(told, kind="note", text=captions_text(got["text"]) if got["ext"] in CAPTIONS else got["text"])
            try:
                return dict(told, kind="file", path=str(self._put_away(place.key, got)))
            except OSError:
                return {"ok": False, "why": NOT_KEPT.format(name=place.name)}

        return self._handed(key, ask)

    def _put_away(self, key: str, got: dict, sub: str = "") -> Path:
        """What was fetched, as a file beside the settings (`sub`: in a course's own folder there). The
        same thing fetched again is the same file; nothing is ever written over."""
        from ..keeping import file_name

        folder = self._path.parent / FETCHED / key / sub if sub else self._path.parent / FETCHED / key
        folder.mkdir(parents=True, exist_ok=True)
        raw = got["raw"] if "raw" in got else got["text"].encode("utf-8")
        stem, number = file_name(got["name"])[:MAX_FETCHED_NAME].strip(". ") or "Fetched", 1
        while True:
            target = folder / f"{stem}{'' if number == 1 else f' ({number})'}{got['ext']}"
            if not target.exists():
                break
            if target.is_file() and target.read_bytes() == raw:
                return target
            number += 1
        draft = target.with_name(target.name + ".writing")
        draft.write_bytes(raw)
        os.replace(draft, target)
        return target

    # ------------------------------------------------------------ keeping up with a course

    def _course_dir(self, key: str, course: str) -> Path:
        """Where what is fetched for one course is kept: a folder of its own, in the app's own folder."""
        from ..keeping import file_name

        return self._path.parent / FETCHED / key / (file_name(course)[:MAX_FETCHED_NAME].strip(". ") or "course")

    def groups(self, key: str, course: str = "") -> dict:
        """The groups a connected place keeps its things in (a lecture site's folders), for the user to say which are a course's:
        the ones named for it first (`course`), where the place can be asked by name, then those of what the user has seen there."""
        def ask(place, way, reach):
            found: list[dict] = []
            with self._lock:
                mine = next((one for one in self._studied() if course_key(one["name"]) == course_key(course)), {"name": " ".join(str(course or "").split())[:MAX_COURSE], "full": "", "term": ""}) if course else None
            for words in finding.words_for(mine) if mine and place.search else []:
                try:
                    found += [group for group in place.search(way.key, words, reach) if group["id"] not in {each["id"] for each in found} and finding.fit(mine, group)]
                except NothingThere:
                    break
            seen = place.groups(way.key, reach) if place.groups else []
            count = {group["id"]: group["count"] for group in seen}
            return {"ok": True, "groups": [{**group, "count": count.get(group["id"], 0)} for group in found] + [group for group in seen if group["id"] not in {each["id"] for each in found}]}

        return self._handed(key, ask)

    def follow(self, key: str, course: str, groups, now: bool = True) -> dict:
        """Keep up with what a place hands over for one course: everything in the groups the user chose is fetched into a
        folder of that course's in the app's own folder, and what is new there each time the places are read again. Only
        on the user's own yes, for these groups alone; nothing at the place is changed. Hands back the folder's place, for
        the window to give to an agent. `now`: start fetching at once, behind the window."""
        place = CATALOG.get(str(key))
        course = " ".join(str(course or "").split())[:MAX_COURSE]
        picks: list[dict] = []
        for group in groups if isinstance(groups, list) else []:
            if isinstance(group, dict) and isinstance(group.get("id"), str) and group["id"] and group["id"] not in {one["id"] for one in picks}:
                picks.append({"id": group["id"], "name": " ".join(str(group.get("name") or "").split())[:MAX_TITLE]})
        with self._lock:
            one = self._state.get(place.key) if place else None
            if not one:
                return {"ok": False, "why": NOT_CONNECTED.format(name=place.name) if place else NOT_KNOWN}
            way = place.way(one["way"])
            if not (place.within and place.fetch and place.gives and place.gives.grouped and way and way.gives):
                return {"ok": False, "why": CANT_FOLLOW.format(name=place.name)}
            if not course:
                return {"ok": False, "why": WHICH_COURSE}
            if not picks:
                return {"ok": False, "why": PICK_A_GROUP.format(grouped=place.gives.grouped)}
            follows = one.setdefault("follows", {})
            before = follows.get(course_key(course)) or {}
            if not before and len(follows) >= MAX_FOLLOWS:
                return {"ok": False, "why": CANT_FOLLOW.format(name=place.name)}
            folder = self._course_dir(place.key, course) if self._path else None
            try:
                if folder:
                    folder.mkdir(parents=True, exist_ok=True)
            except OSError:
                return {"ok": False, "why": NOT_KEPT.format(name=place.name)}
            # What was fetched for it before stays fetched: chosen again with other groups, nothing is fetched twice.
            follows[course_key(course)] = {"course": course, "groups": picks[:MAX_GROUPS], "since": moment(self._now()), "got": before.get("got", {}), "none": {},
                                           "checked": "", "error": "", "partly": False, "left": 0, "rows": {}}
            self._chosen(one, course_key(course))
            self._write_file()
        if self.practice:
            self.gather(place.key, course)
        elif now:
            threading.Thread(target=self.gather, args=(place.key, course), name="noir-gather", daemon=True).start()
        return {"ok": True, "folder": str(folder) if folder else "", "listing": self.listing()}

    @staticmethod
    def _chosen(one: dict, ckey: str) -> None:
        """The user chose a course's group by hand: it is no longer one that is asked about."""
        (one.get("looked") or {}).pop(ckey, None)
        if not one.get("looked"):
            one.pop("looked", None)

    def unfollow(self, key: str, course: str) -> dict:
        """Stop keeping up with a course at a place. What was fetched stays where it is: it is the user's material."""
        place = CATALOG.get(str(key))
        with self._lock:
            one = self._state.get(place.key) if place else None
            follows = (one or {}).get("follows") or {}
            if course_key(course) not in follows:
                return {"ok": False, "why": NOT_FOLLOWED.format(name=place.name) if place else NOT_KNOWN, "listing": self.listing()}
            del follows[course_key(course)]
            if not follows:
                one.pop("follows", None)
            if one.get("finds"):  # stopped by the user: it is not found again by itself
                one["skip"] = [*[name for name in one.get("skip") or [] if name != course_key(course)], course_key(course)][-MAX_RULES:]
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    # ------------------------------------------------------------ each course's own, found

    def find(self, key: str, on: bool = True) -> dict:
        """The user's one yes to every course at a place, or the end of it: each course's own group is found by its name and
        kept up with. Ended, the ones Noir found are kept up with no more; what was fetched stays, and so does one the user chose."""
        place = CATALOG.get(str(key))
        with self._lock:
            one = self._state.get(place.key) if place else None
            way = place.way(one["way"]) if one else None
            if not one or not place.search or not way or not way.gives:
                return {"ok": False, "why": CANT_FOLLOW.format(name=place.name) if one else NOT_CONNECTED.format(name=place.name) if place else NOT_KNOWN}
            if on:
                one["finds"] = True
                one.pop("skip", None)
            else:
                for name in ("finds", "looked", "skip", "find_error"):
                    one.pop(name, None)
                one["follows"] = {ckey: told for ckey, told in (one.get("follows") or {}).items() if not told.get("auto")}
                if not one["follows"]:
                    one.pop("follows")
            self._write_file()
        if on and self.practice:
            self.gather(place.key)
        elif on:
            threading.Thread(target=self.gather, args=(place.key,), name="noir-gather", daemon=True).start()
        return {"ok": True, "listing": self.listing()}

    def _studied(self) -> list[dict]:
        """The courses of the term that is now, and of any to come, as the course sites name them: each its short name, its
        whole one, its term and when that begins. Never one of a term that is over."""
        due, known = self._due(), self._terms()
        gone, starts = terms.past_keys(known, self._now()), {term["key"]: term["start"] for term in known}
        found: dict[str, dict] = {}

        def add(name, term, full="") -> None:
            if not isinstance(name, str) or not course_key(name) or (term and terms.key_of(term) in gone):
                return
            one = found.setdefault(course_key(name), {"name": " ".join(name.split()), "full": "", "term": "", "start": ""})
            one["full"] = one["full"] or full
            if term and not one["term"]:
                first = terms.begins(term, starts.get(terms.key_of(term), ""), known)  # with the other terms there are: a school on quarters begins its spring in March
                one["term"], one["start"] = term, moment(first) if first else ""
                if first and not terms.believed(term, starts.get(terms.key_of(term), "")):
                    one["guessed"] = True

        for key, one in self._state.items():
            if not CATALOG[key].beside:
                for line in one.get("named") or []:
                    add(line["course"], line["term"], line["full"])
        for row in [*due["items"], *due["undated"], *due["rest"], *due["standing"]]:
            if not row.get("past"):
                add(row.get("course"), row.get("term") or "")
        return [one for one in found.values() if not self._apart(one["name"], one["term"])]

    def _over(self, told: dict, gone: set) -> bool:
        """Whether a course Noir found is of a term that is over: its things stay listed, and nothing new is looked for."""
        return bool(told.get("auto") and told.get("term")) and terms.key_of(told["term"]) in gone

    def _unfound(self, key: str) -> list[dict]:
        """The courses whose own group at a place is still to be found: none chosen or found for them, or one found with nothing
        in it yet, which may be last year's while this term's has yet to be made. Not one the user stopped."""
        one = self._state.get(key) or {}
        follows, skip = one.get("follows") or {}, set(one.get("skip") or [])
        settled = lambda told, course: bool(told) and (not told.get("auto") or (bool(told["got"] or told.get("rows")) and not self._of_another_term(told, course)))  # noqa: E731
        return [course for course in self._studied() if course_key(course["name"]) not in skip and not settled(follows.get(course_key(course["name"])), course)]

    @staticmethod
    def _of_another_term(told: dict, course: dict) -> bool:
        """Whether a folder Noir found was found for this course as it was taken in another term: last quarter's lectures are not this one's."""
        mine, theirs = terms.said(told.get("term") or ""), terms.said(course.get("term") or "")
        return bool(mine and theirs) and mine != theirs

    def _find(self, key: str) -> None:
        """Ask a place which of its groups is each course's own, by the course's name (finding.py). One that is found is kept up
        with from then on; where several fit equally well the user is asked, and where none does it is looked for again next time."""
        place = CATALOG[key]
        with self._lock:
            courses, since = self._unfound(key), (self._state.get(key) or {}).get("since")
        if not courses or not place.search:
            return
        seen: list | None = None  # the groups of what the user has seen there: asked for once, and only where a search finds nothing
        self._finding.add(key)
        self._say()
        problem = ""
        try:
            for course in courses:
                def ask(place, way, reach, course=course):
                    nonlocal seen
                    groups: list[dict] = []
                    try:
                        for words in finding.words_for(course):
                            groups += [group for group in place.search(way.key, words, reach) if group["id"] not in {each["id"] for each in groups}]
                            if any(finding.fit(course, group) for group in groups):
                                break
                    except NothingThere:
                        pass  # this account isn't shown the search: what it has seen is still told
                    if not any(finding.fit(course, group) for group in groups):
                        if seen is None:
                            try:
                                seen = place.groups(way.key, reach) if place.groups else []
                            except NothingThere:
                                seen = []
                        groups += [group for group in seen if group["id"] not in {each["id"] for each in groups}]
                    begins = finding.since(course, reach.now)
                    return {"ok": True, "since": begins, **finding.pick(course, groups, lambda group: any(one["when"] >= begins for one in place.within(way.key, group["id"], reach)["items"]))}

                got = self._handed(key, ask)
                if not got.get("ok"):
                    problem = got.get("why") or ""
                    break
                with self._lock:
                    one, ckey = self._state.get(key), course_key(course["name"])
                    if not one or one.get("since") != since or not one.get("finds") or ckey in (one.get("skip") or []):
                        return  # disconnected, signed in again, or stopped, while it was looked for
                    follows = one.setdefault("follows", {})
                    if follows.get(ckey, {}).get("auto") and self._of_another_term(follows[ckey], course):
                        follows.pop(ckey)  # its files stay in their folder; what is listed for the course is this term's from now on
                    before, group = follows.get(ckey), got.get("found")
                    if before and not before.get("auto"):
                        continue  # chosen by hand meanwhile
                    if group:
                        (one.get("looked") or {}).pop(ckey, None)
                        if not before or [each["id"] for each in before["groups"]] != [group["id"]]:
                            gone = terms.past_keys(self._terms(), self._now())
                            if not before and sum(1 for told in follows.values() if not self._over(told, gone)) >= MAX_FOLLOWS:
                                continue
                            follows[ckey] = {"course": course["name"][:MAX_COURSE], "groups": [{"id": group["id"], "name": group["name"][:MAX_TITLE]}], "since": moment(self._now()), "got": {}, "none": {}, "rows": {},
                                             "checked": "", "error": "", "partly": False, "left": 0, "auto": True, "from": got["since"], "term": course["term"]}
                    elif not before:
                        one.setdefault("looked", {})[ckey] = {"course": course["name"][:MAX_COURSE], "when": moment(self._now()), "choices": [{"id": each["id"], "name": each["name"][:MAX_TITLE]} for each in got.get("choices", [])][:MAX_GROUPS]}
                    if not follows:
                        one.pop("follows")
                    self._write_file()
        finally:
            with self._lock:
                one = self._state.get(key)
                if one and one.get("since") == since:
                    # A course no longer studied, or one that has its own by now, is not one that was looked for in vain.
                    left = {course_key(course["name"]) for course in self._unfound(key)}
                    one["looked"] = {ckey: told for ckey, told in (one.get("looked") or {}).items() if ckey in left}
                    one["find_error"] = problem
                    for name in ("looked", "find_error"):
                        if not one[name]:
                            one.pop(name)
                    self._write_file()
            self._finding.discard(key)
            self._say()

    # ------------------------------------------------------------ what a followed course has

    def lectures(self, course: str) -> dict:
        """Everything the places list for one course that is kept up with, the newest first: each its name, when it was, how
        long it is, and whether Noir has its words. Read from what is kept here: no place is asked."""
        told = []
        with self._lock:
            for key, one in self._state.items():
                held = (one.get("follows") or {}).get(course_key(course))
                if not held:
                    continue
                rows = {**{ident: {"name": line["name"], "at": line["file"][:10] if re.match(r"\d{4}-\d{2}-\d{2} ", line["file"]) else "", "minutes": 0} for ident, line in held["got"].items()}, **held.get("rows", {})}
                lines = [{"id": ident, "name": line["name"], "at": own_day(line["name"], line["at"]), "minutes": line["minutes"], "seen": line.get("seen", ""), "state": "read" if ident in held["got"] else "none" if ident in held["none"] else "waiting",
                          "why": held["none"].get(ident, {}).get("why", "")} for ident, line in rows.items()]
                told.append({"key": key, "name": CATALOG[key].name, "items": sorted(lines, key=lambda line: (line["at"], line["name"]), reverse=True)[:MAX_LISTED]})
        return {"ok": True, "places": told}

    def lecture(self, key: str, course: str, ident: str) -> dict:
        """One of those for a task to work from: the file its words are kept in, or, in a practice run, the words."""
        with self._lock:
            held = ((self._state.get(str(key)) or {}).get("follows") or {}).get(course_key(course)) or {}
            line, row = (held.get("got") or {}).get(str(ident)), (held.get("rows") or {}).get(str(ident), {})
        if not line:
            return {"ok": False, "why": NOT_FETCHED}
        told = {"ok": True, "name": line["name"], "words": line["words"], "at": row.get("at", ""), "minutes": row.get("minutes", 0), "from": CATALOG[key].name, "what": CATALOG[key].gives.what}
        if self._path is None:
            text = self._texts.get((key, str(ident)))
            return dict(told, kind="note", text=text) if text else {"ok": False, "why": NOT_FETCHED}
        path = self._course_dir(key, held["course"]) / line["file"]
        return dict(told, kind="file", path=str(path)) if path.is_file() else {"ok": False, "why": FILE_GONE.format(name=line["name"])}

    def gather(self, key: str = "", course: str = "") -> dict:
        """Fetch what is new for every course that is kept up with (or one): each of its groups is listed once, then each
        new thing fetched, one question to the place at a time. One with nothing to fetch yet (a lecture with no captions)
        is noted, and tried again a day later. One gathering at a time: one asked for while another runs waits its turn, and
        is done by the one that runs. Dropped instead, a second course chosen while the first was still being fetched (its
        first look takes minutes) was never looked at, and "Look now" did nothing. Asked for every course, a place where each
        course's own is found on the user's one yes is first asked for those of the courses that have none yet."""
        with self._lock:
            self._wanted.append((str(key or ""), course_key(course) if course else ""))
            self._waiting |= set(self._todo(self._wanted[-1:]))
        began = False
        while self._one_gather.acquire(blocking=False):
            began = True
            try:
                with self._lock:
                    wanted, self._wanted = self._wanted, []
                    finds = [name for name, one in self._state.items() if one.get("finds") and any(not ckey and (not each or each == name) for each, ckey in wanted)]
                for name in finds:
                    self._find(name)
                with self._lock:
                    todo = self._todo(wanted)
                    self._waiting = set(todo)
                for name, ckey in todo:
                    self._gather(name, ckey)
            finally:
                self._one_gather.release()
            with self._lock:
                if not self._wanted:  # nothing was asked for while those were done
                    break
        if not began:
            self._say()  # the window hears that this one waits its turn
        return self.listing()

    def _todo(self, wanted: list) -> list:
        """The (place, course) pairs a list of gatherings asked for comes to, each once, in the order asked. Not a course Noir
        found itself whose term is over: nothing more is recorded for it."""
        todo, gone = [], terms.past_keys(self._terms(), self._now())
        for key, ckey in wanted:
            for name, one in self._state.items():
                if (not key or name == key) and CATALOG[name].within:
                    todo += [(name, each) for each, told in (one.get("follows") or {}).items() if (not ckey or each == ckey) and (name, each) not in todo and not self._over(told, gone) and not self._apart(told["course"], told.get("term") or "")]
        return todo

    def _still(self, key: str, ckey: str, since, told: dict) -> bool:
        """Whether a course is still kept up with as it was when its gathering began: not stopped, disconnected, signed in
        another way, or chosen again with other groups."""
        with self._lock:
            now = self._state.get(key)
            held = ((now or {}).get("follows") or {}).get(ckey)
            return now is not None and now.get("since") == since and held is not None and held.get("since") == told["since"] and held.get("groups") == told["groups"]

    def _keep_follow(self, key: str, ckey: str, since, told: dict) -> None:
        with self._lock:
            if self._still(key, ckey, since, told):  # else what was found is dropped
                self._state[key]["follows"][ckey] = {**told, "got": dict(told["got"]), "none": dict(told["none"]), "rows": dict(told["rows"])}
                self._write_file()

    def _gather(self, key: str, ckey: str) -> None:
        with self._lock:
            self._waiting.discard((key, ckey))
            one = self._state.get(key)
            held = ((one or {}).get("follows") or {}).get(ckey)
            if not held:
                return
            since = one.get("since")
            told = {**held, "groups": list(held["groups"]), "got": dict(held["got"]), "none": dict(held["none"]), "rows": dict(held.get("rows") or {})}
        self._gathering.add((key, ckey))
        self._say()
        found, partly, problem, new, settled, troubled = [], False, "", [], 0, 0
        try:
            for group in told["groups"]:
                if not self._still(key, ckey, since, told):
                    return
                got = self._handed(key, lambda place, way, reach, group=group: {"ok": True, **place.within(way.key, group["id"], reach)})
                if not got.get("ok"):
                    problem = got.get("why") or ""
                    break
                partly = partly or bool(got.get("partly"))
                seen = {each["id"] for each in found}
                found += [each for each in got.get("items") or [] if isinstance(each, dict) and isinstance(each.get("id"), str) and each["id"] and each["id"] not in seen]

            if told.get("from"):  # a folder used again year after year: only what is of this term, or has no day to go by
                found = [each for each in found if not each.get("when") or each["when"] >= told["from"]]
            if not problem:
                # Everything listed there, for a page to show; and what was not there at the look before is marked with when it was
                # first seen, which is the news. Never at the first look, where everything is, nor for a build that kept no list, nor
                # where only what the user has watched is listed: one they watched since is not one just posted.
                first = not told["checked"] or partly or (bool(told["got"]) and not told["rows"])
                told["rows"] = {**{ident: line for ident, line in told["rows"].items() if ident in told["got"]},
                                **{each["id"]: {"name": str(each.get("name") or "")[:MAX_TITLE], "at": str(each.get("when") or ""), "minutes": each["minutes"] if isinstance(each.get("minutes"), int) else 0,
                                                "seen": told["rows"][each["id"]]["seen"] if each["id"] in told["rows"] else "" if first or each["id"] in told["got"] else moment(self._now())} for each in found}}

            def waits(ident: str) -> bool:  # it had nothing to fetch less than a day ago
                try:
                    return 0 <= (self._now() - datetime.fromisoformat(told["none"][ident]["when"].replace("Z", "+00:00"))).total_seconds() < RETRY_NONE_SECONDS  # (a time still to come is a clock that was wrong)
                except (KeyError, ValueError, TypeError):
                    return False

            new = [each for each in found if each["id"] not in told["got"] and not waits(each["id"])] if not problem else []

            def fetch(place, way, reach, each):
                try:
                    return self._fetched(place, way, reach, told["course"], each)
                except NothingThere as nothing:  # the place's own answer for this one, and no trouble
                    return {"ok": True, "nothing": str(nothing)}

            for each in new[:GATHER_MOST]:
                if not self._still(key, ckey, since, told):
                    break  # stopped, or chosen again, while it was fetched: nothing more is asked for (it asked for every one left)
                got = self._handed(key, lambda place, way, reach, each=each: fetch(place, way, reach, each))
                if got.get("ok"):
                    if "nothing" in got:
                        told["none"][each["id"]] = {"name": str(each.get("name") or "")[:MAX_TITLE], "when": moment(self._now()), "why": got["nothing"][:400]}
                    else:
                        told["got"][each["id"]] = {"name": got["name"], "file": got["file"], "words": got["words"], "when": moment(self._now())}
                        told["none"].pop(each["id"], None)
                    settled, troubled = settled + 1, 0
                    self._keep_follow(key, ckey, since, told)  # as each comes: a window closed part-way loses nothing
                    continue
                # Trouble: the place didn't answer, or answered badly, or the file couldn't be kept. It is said, and this one
                # is asked for again at the next look. Written down as one with nothing to fetch, it waited a day, and
                # "Look now" passed it by.
                problem, troubled = problem or got.get("why") or "", troubled + 1
                with self._lock:
                    out = bool((self._state.get(key) or {}).get("error"))
                if out or troubled >= GIVE_UP_AFTER:  # the sign-in ended (its card says so), or the place is in trouble: no more is asked
                    break
        finally:
            if found or not problem:
                told["partly"], told["left"] = partly, max(0, len(new) - settled)
            told["error"] = problem
            if told["rows"] or not problem:  # a first look that failed is not the look everything is there at: the next would tell the whole term as new
                told["checked"] = moment(self._now())
            self._gathering.discard((key, ckey))
            self._keep_follow(key, ckey, since, told)
            self._say()

    def _fetched(self, place: Connection, way, reach: Reach, course: str, one: dict) -> dict:
        """One thing of a followed course, fetched and kept in that course's folder, under its day and its name. A practice run
        keeps no file: its words are held in memory."""
        got = place.fetch(way.key, one["id"], reach)
        if self._path is None:
            from ..agents.files import CAPTIONS, captions_text

            self._texts[(place.key, one["id"])] = captions_text(got["text"]) if got["ext"] in CAPTIONS else got["text"]
            return {"ok": True, "name": got["name"], "file": "", "words": got["words"]}
        day = str(one.get("when") or "")[:10]
        try:  # the day it was on this computer's clock: a lecture at five in the evening is not the next day's, as its moment in UTC says west of it
            day = datetime.fromisoformat(str(one.get("when")).replace("Z", "+00:00")).astimezone().date().isoformat()
        except (ValueError, OverflowError, OSError):
            pass
        path = self._put_away(place.key, {**got, "name": f"{day} {got['name']}".strip()}, sub=self._course_dir(place.key, course).name)
        return {"ok": True, "name": got["name"], "file": path.name, "words": got["words"]}

    def check(self, key: str = "", asked: bool = False) -> dict:
        """Read every connected place again (or one). A place that can't be read keeps what
        was read before, with why this read failed. `asked`: the user asked for this place now, so
        one that is passed by on the timer (signed out, or one that turned Noir away) is tried once.
        Only for the place named: every place read again is nobody asking about that one."""
        with self._one_check:
            for name in [key] if key else list(self._state):
                self._read(name, asked and bool(key))
        self._look_for_new()
        if websites.KEY in self._state:
            self._sites_soon(asked and key == websites.KEY)  # those whose day it is, and the sheets of work put up since
        return self.listing()

    def _look_for_new(self) -> None:
        """A course first seen just now (a term's first reading, a course just joined) is looked for at once where each
        course's own is found, not hours later. One looked for already waits for the next look."""
        with self._lock:
            new = [key for key, one in self._state.items() if one.get("finds") and not one.get("error")
                   and any(course_key(course["name"]) not in (one.get("looked") or {}) and course_key(course["name"]) not in (one.get("follows") or {}) for course in self._unfound(key))]
        for key in new:
            if self.practice:
                self.gather(key)
            elif key not in self._finding and not any(name == key and not ckey for name, ckey in self._wanted):
                threading.Thread(target=self.gather, args=(key,), name="noir-gather", daemon=True).start()

    def _read(self, key: str, asked: bool = False) -> None:
        place = CATALOG.get(key)
        with self._lock:
            one = self._state.get(key)
            if not place or not one:
                return
            way = place.way(one["way"])
            if not way.due or not place.read or way.pasted:
                return  # a place with no dates is asked only when the user asks, and a pasted list reaches nothing: never on a timer
            if not asked and (one.get("out") or one.get("stopped")):
                return  # it wants a sign-in, or turned Noir away: nothing is tried again by itself
            if asked and way.own and not self.practice:
                self._own.want(read=True)  # the user asked about this place: Noir's own browser reads it now, and what it reads is picked up when it is in
            values = dict(one["values"])
            for setting in way.settings:
                if setting.kind == SECRET:
                    values[setting.slot] = self._keys.get(f"{key}:{setting.slot}")
            # A place the user signed in to on its own page is asked with the sign-in kept for it, which it may change as it answers.
            reach = self._reach(place, one) if way.holds else None
        gone = any(not values.get(setting.slot) for setting in way.settings) or (bool(way.holds) and reach is None)
        items, problem, out, stopped, courses, loose, standing = None, SECRET_GONE.format(name=place.name) if gone else "", False, False, None, None, None
        mark, read_when, told_terms, made, papers, named, hosts = None, "", None, None, [], None, None
        if not gone:
            try:  # the place is asked with nothing held, so a window is never kept waiting on it
                if reach is not None:
                    with self._asking:
                        items = place.read(way.key, reach.values, reach.now, reach.door, reach)
                else:
                    items = place.read(way.key, values, self._now(), self._stand_in(place))
                if isinstance(items, dict):  # a place read course by course says its own courses too, and what it lists with no date
                    # `mark`: what the reading is made of (which courses it holds). When that changes, this read is where it starts:
                    # a course read whole for the first time brings a term's work at once, which is no news. `read`: when the
                    # helper read it, which is what the user is told, not when Noir picked it up.
                    mark = items.get("mark") if isinstance(items.get("mark"), str) else None
                    read_when = items.get("read") if isinstance(items.get("read"), str) else ""
                    loose = [item for item in items.get("loose") or [] if _loose_ok(item, key)] if "loose" in items else None
                    # Where the user stands in each course, from a place that says so; a place that only adds that to its list is not read course by course.
                    standing = standing_lines(items.get("standing")) if "standing" in items else None
                    told_terms = _term_lines(items.get("terms")) if "terms" in items else None
                    made = makeup_lines(items.get("makeup")) if "makeup" in items else None
                    named = _named_lines(items.get("named")) if "named" in items else None
                    hosts = _host_lines(items.get("hosts")) if "hosts" in items else None
                    papers = [one for one in items.get("papers") or [] if isinstance(one, dict)] if place.paper else []  # each PDF by its address, which is asked now and kept nowhere
                    items, courses = list(items.get("items") or []), _course_lines(items.get("courses")) if "courses" in items or standing is None else None
                items = [item for item in items if not isinstance(item, dict) or _readable(item, key)]  # one thing no date can be made of (the year 26) stopped every list there is
            except SignedOut as trouble:
                items, problem, out = None, str(trouble), True
            except TurnedAway as trouble:
                items, problem, stopped = None, str(trouble), True
            except ConnectionProblem as trouble:
                items, problem = None, str(trouble)
            except Exception:
                items, problem = None, NOT_UNDERSTOOD.format(name=place.name)
        with self._lock:
            now = self._state.get(key)
            if now is None or now.get("way") != way.key or now.get("since") != one.get("since") or (reach is not None and self._held.get(key) is not reach.held):
                return  # disconnected, connected again another way, or signed in again, while it was read
            now["error"] = problem
            # Left alone until the user asks, and then until a read works: an asked try that failed some other way
            # (Gradescope busy) took the mark off, and the timer went back to asking a place that had turned Noir away.
            if out:
                now["out"] = True
                now.pop("stopped", None)
            elif stopped:
                now["stopped"] = True
            elif items is not None:
                now.pop("out", None), now.pop("stopped", None)
            if items is not None:
                known = None
                aside = [item for item in now["was"] if isinstance(item, dict) and _readable(item, key)] if isinstance(now.get("was"), list) else []
                if courses is not None:
                    # A course whose page couldn't be read this time keeps what was read of it before.
                    unread = {course["id"] for course in courses if course["unread"]}
                    items = items + [item for item in now.get("items", []) if item.get("own") in unread]
                    if loose is not None:
                        loose = loose + [item for item in now.get("loose", []) if item.get("own") in unread]
                    # The courses read at least once before: one read for the first time is where that course starts.
                    known = {course["id"] for course in now.get("courses") or [] if not course.get("unread")} | {item.get("own") for item in now.get("items", [])}
                    now["courses"] = courses
                    now["goes"] = {ident: told for ident, told in (now.get("goes") or {}).items() if ident in {course["id"] for course in courses}}
                # The same thing under another id is the same thing: its tick goes with it, and it is not new. What was kept
                # aside from a pasted list waits for a check that read every course: used at the first check whatever it read,
                # a tick went with its course unread, or went to another course's thing of that name and hour.
                whole = not any(course["unread"] for course in courses or [])
                moved = _followed([*now.get("items", []), *(aside if whole else [])], items)
                if loose is not None:
                    moved.update(_refound([*now.get("items", []), *now.get("loose", [])], [*items, *loose], moved))
                for ident, old in moved.items():
                    self._hand_on(old["id"], ident, SAID)  # its tick, whether it was put away, what the user said it is, and which part of the grade they put it in
                aside = [] if whole else aside
                now.pop("was", None)
                if aside:
                    now["was"] = aside
                before = {**{ident: old for ident, old in moved.items()}, **{item["id"]: item for item in [*now.get("items", []), *now.get("loose", [])]}}
                stamp, had = moment(self._now()) if now.get("checked") else "", now.get("mark")
                if mark is not None and mark != had:
                    now["mark"] = mark
                # A course read whole for the first time is where that course starts, and the others' news is news all the same: when a
                # course joined, what the others had just posted was never told (review, 26 December 2026).
                began = lambda item: mark is None or mark == had or (isinstance(had, str) and had.startswith("whole:") and f",{item.get('course', '')}," in f",{had[len('whole:'):]},")  # noqa: E731
                if way.news:
                    # What it lists for the first time is marked with when: new to the user. Not at the first read, where
                    # everything is: that is where it starts. And so for a course first read later (one just joined, or
                    # one whose page couldn't be read until now): a whole course's list at once is no news.
                    for item in items:
                        fresh = stamp if began(item) and (known is None or item.get("own") in known) else ""
                        first = before[item["id"]].get("first", "") if item["id"] in before else fresh
                        item["first"] = first if isinstance(first, str) else ""
                # A grade a place says was posted is marked with when Noir first saw it so: that is the news. Never at the
                # first read that looked for grades (`grades`): a term's old grades all at once are no news, and neither
                # are the things with no date a build that never listed them now lists for the first time.
                looked = bool(now.get("grades"))
                for item in [*items, *(loose or [])]:
                    old = before.get(item["id"])
                    fresh = stamp if looked and way.news and began(item) and (known is None or item.get("own") in known) else ""
                    if not item.get("due") and way.news:
                        first = old.get("first", "") if old else fresh
                        item["first"] = first if isinstance(first, str) else ""
                    if item.get("graded"):
                        posted = (old.get("posted", "") if old.get("graded") else stamp if looked and began(item) else "") if old else fresh
                        item["posted"] = posted if isinstance(posted, str) else ""
                # Things of one name and no date are told apart only by their order on the page, which can change: among
                # those of one course and name, a grade is news only when more of them are graded than were.
                namesakes: dict[tuple, list] = {}
                for item in loose or []:
                    namesakes.setdefault((item.get("own"), _same_name(item["title"])), []).append(item)
                for (own, name), same in namesakes.items():
                    marked = [item for item in same if item.get("graded")]
                    if len(same) > 1 and marked:
                        had = sorted(old.get("posted", "") for old in now.get("loose", []) if old.get("graded") and (old.get("own"), _same_name(old.get("title"))) == (own, name))[:len(marked)]
                        news = sorted((item.get("posted", "") for item in marked), reverse=True)[:len(marked) - len(had)]
                        for item, posted in zip(marked, [*had, *news]):
                            item["posted"] = posted
                if self.practice:  # a practice run shows what a grade just posted looks like: its made-up grades were seen now
                    for item in [*items, *(loose or [])]:
                        if item.get("graded"):
                            item["posted"] = moment(self._now())
                if way.states:
                    now["grades"] = True
                if loose is not None:
                    now["loose"] = loose
                if standing is not None:
                    now["standing"] = standing  # as the place worked it out, at this read
                if told_terms is not None:
                    now["terms"] = told_terms  # the terms its courses are of, with their dates
                if made is not None:
                    now["makeup"] = made  # how each course makes up its grade: the site's parts and weights, and the syllabus's shares
                if named is not None:
                    now["named"] = named  # its courses by both their names and their terms: how each one's own is told at another place
                if hosts is not None:
                    now["hosts"] = hosts  # the other sites its courses link to, by host alone
                self._spread()  # before anything is forgotten: a row about to come apart keeps its tick on both
                had = {item["id"]: item.get("due", "") for item in [*one.get("items", []), *one.get("loose", [])] if isinstance(item, dict) and isinstance(item.get("id"), str)}
                now["items"], now["checked"] = items, read_when or moment(self._now())
                if place.same:  # a thing another way in knew by another id: what the user said of it is this one's too
                    for item in items:
                        other = place.same(item["id"])
                        for name in SAID if other else ():
                            if other in self._marks[name]:  # moved, not copied: left there too, one the user took off came back at every read
                                said = self._marks[name].pop(other)
                                self._marks[name].setdefault(item["id"], said)
                self._keep_marks(key, had, {item["id"]: item.get("due", "") for item in [*items, *aside, *now.get("loose", [])]})
                self._spread()  # a thing the place now lists beside a ticked pasted one: the tick is the row's
            self._write_file()
        if papers and items is not None:
            self._bring_papers(place, papers)
        if way.whole and items is not None and place.wants and reach is not None and not self.practice:
            try:  # the files the work that is coming links to: asked of the helper, which fetches them in the user's browser, or of Noir's own
                self._reader(way).want(files=place.wants(way.key, reach))
            except Exception:
                pass

    # ------------------------------------------------------------ an assignment's own PDF

    def _bring_papers(self, place: Connection, papers: list[dict]) -> None:
        """Fetch the PDFs that go with work still to hand in, each once, and again when its instructor put up another. Only after the
        user's yes to it. One that can't be fetched is said on its assignment and asked for again at the next check."""
        with self._lock:
            one = self._state.get(place.key)
            way = place.way(one["way"]) if one else None
            if not one or not way or not way.consent or self._grew(way, one):
                return
            since, had = one.get("since"), dict(one.get("papers") or {})
            due = {item["paper"]: item for item in self._listed(place.key, one) if item.get("paper") and item.get("due") and not self._apart(item["course"], item.get("term") or "")}
        first = (self._now().astimezone() - timedelta(days=PAPER_BACK_DAYS)).date().isoformat()
        wanted = [told for told in papers if (item := due.get(told["key"])) and item["state"] not in (HANDED_IN, EXCUSED, DONE) and _day(item) >= first
                  and not (had.get(told["key"], {}).get("file") and had[told["key"]].get("mark") == told["mark"] and Path(had[told["key"]]["file"]).is_file())]
        wanted.sort(key=lambda told: _by(due[told["key"]]))  # what is due soonest first
        for told in wanted[:PAPERS_MOST]:
            line = {"name": told["name"], "mark": told["mark"], "course": told["course"], "when": moment(self._now())}
            try:
                if self.practice:
                    made = place.practice_paper(told["url"]) if place.practice_paper else None
                    if made is None:
                        continue
                    line["file"] = str(made)
                else:
                    raw = place.paper(told["url"], self._stand_in(place))
                    stem = told["title"] if told["title"] and told["title"] != "(no title)" else Path(told["name"]).stem
                    line["file"] = str(self._put_away(place.key, {"raw": raw, "name": stem, "ext": ".pdf"}, sub=self._course_dir(place.key, told["course"]).name))
            except ConnectionProblem as trouble:
                line["why"] = str(trouble)
            except OSError:
                line["why"] = NOT_KEPT.format(name=place.name)
            except Exception:
                line["why"] = NOT_UNDERSTOOD.format(name=place.name)
            if line.get("why") and had.get(told["key"], {}).get("file"):
                continue  # the one brought in before stays until the new one is here
            with self._lock:
                now = self._state.get(place.key)
                if now is None or now.get("since") != since:
                    return  # disconnected, or signed in again, while it was fetched
                kept = now.setdefault("papers", {})
                kept.pop(told["key"], None)
                kept[told["key"]] = line
                for old in list(kept)[: max(0, len(kept) - MAX_PAPERS)]:
                    del kept[old]
                self._write_file()

    def _paper_of(self, ident: str) -> tuple | None:
        """The PDF brought in for one listed thing: (its place, the thing, the PDF's line)."""
        with self._lock:
            for key, one in self._state.items():
                item = next((item for item in [*one.get("items", []), *(one.get("loose") or [])] if item["id"] == ident and item.get("paper")), None) if ident.startswith(f"{key}:") else None
                line = (one.get("papers") or {}).get(item["paper"]) if item else None
                if line:
                    return CATALOG[key], dict(item), dict(line)
        return None

    # ------------------------------------------------------------ what one thing asks, and one course whole

    def _reading_of(self, key: str):
        """A connected place that was read whole, with what reaches it. None for any other."""
        place = CATALOG.get(str(key))
        with self._lock:
            one = self._state.get(place.key) if place else None
            way = place.way(one["way"]) if one else None
            if not way or not way.whole:
                return None
            reach = self._reach(place, one)
        return (place, way, reach) if reach is not None else None

    def asks(self, idents, added=None) -> dict:
        """What one thing asks, as its place shows it and question by question (`idents`: every id its row stands for). Where
        no place read it, what the user added for it is read the same way (`added`: each {"name", "text"}). Nothing is asked
        of any place: this reads what is on this computer."""
        told = self._asked(idents, added)
        if not told:
            return {"ok": False, "why": NOTHING_ASKED}
        lines = ai_lines.found(ai_lines.pieces(asked.body(told)), ai_lines.TOLD, course=False)
        return {**told, "ai": {"lines": lines, "mark": ai_lines.mark_of(lines)}}  # its own words on using AI, which come before its course's

    def _asked(self, idents, added=None) -> dict | None:
        """What one thing asks, from every place that tells it and from what the user added: see `asked.together`."""
        idents = [str(ident) for ident in (idents if isinstance(idents, list) else [idents]) if isinstance(ident, str) and ident][:8]
        added = [one for one in added if isinstance(one, dict)][:6] if isinstance(added, list) else []
        with self._lock:
            whole = any(ident in self._marks["whole"] for ident in idents)
        from_places, late, tried = [], "", None
        for ident in idents:
            found = self._reading_of(ident.split(":", 1)[0])
            if not found or not found[0].asks:
                continue
            try:
                told = found[0].asks(found[1].key, ident, found[2], whole)
            except Exception:
                told = {"ok": False}
            if told.get("ok"):
                from_places.append({**told, "id": ident, "place": found[0].name, "whole": whole})
                break
        for ident in idents:  # the PDF its instructor attached there, brought in at a check
            found = self._paper_of(ident)
            if not found:
                continue
            place, item, line = found
            one = asked.from_paper(line["name"], line["file"], whole, title=item["title"], link=item.get("link", ""), read=line.get("when", ""), id=ident, from_place=place.name) if line.get("file") else None
            if one:
                from_places.append({**one, "place": place.name, "whole": whole})
            elif line.get("why") and not late:
                late, tried = line["why"], (place, item, line)
        sited, at_site = self._site_asks(idents, whole)  # the page or sheet it leads to on its course's own website
        if sited:
            from_places.append({**sited, "id": idents[0], "whole": whole})
        # A PDF the user added is shown as it looks too; and where the places tell of a thing and none has its questions, it may.
        sheets = [one for one in (asked.from_paper(str(each.get("name") or "")[:200], each["path"], whole) for each in added if isinstance(each.get("path"), str) and each["path"]) if one]
        if from_places:
            told = asked.together([*from_places, *sheets])
            return {**told, "id": from_places[0]["id"], "place": from_places[0]["place"], "whole": whole, **({"late": late} if late else {}), **({"at_site": at_site} if at_site else {}),
                    # What it asks is on its course's own website: where that is, for a page to say, and that it goes with it from there.
                    **({"brings": True, "at_url": sited["link"], "at_host": sited["place"]} if sited else {})}
        paths = {one["papers"][0]["path"] for one in sheets}
        texts = [one for one in added if isinstance(one.get("text"), str) and one["text"].strip() and str(one.get("path") or "") not in paths]
        if sheets and not texts:
            return {**asked.together(sheets), "id": idents[0] if idents else "", "place": "", "whole": whole}
        if not texts and tried:  # its PDF couldn't be fetched, and nothing else tells of it: that much is known, and said
            place, item, line = tried
            return asked.nothing(id=item["id"], place=place.name, whole=whole, title=item["title"], link=item.get("link", ""), read=line.get("when", ""), late=late)
        if not texts:
            return None
        blocks = [block for one in texts for block in markup.from_text(one["text"][:MAX_ADDED_CHARS])]
        parts = questions.split(blocks) if not whole else {"intro": [], "questions": [{"label": "", "blocks": blocks}], "after": [], "found": ""}
        told = {"ok": True, "id": idents[0] if idents else "", "place": "", "whole": whole, "title": "", "intro": parts["intro"], "questions": parts["questions"], "after": parts["after"],
                "found": parts["found"], "from": str(texts[0].get("name") or "")[:200], "files": [], "papers": [], "hidden": [], "cant": [], "how": [], "points": "", "attempts": 0,
                "group": {"name": "", "weight": ""}, "worth": "", "rubric": [], "link": "", "read": ""}
        return asked.together([told, *sheets])

    def pictures(self, idents, which, added=None) -> dict:
        """The pieces of papers `asks` named ("0/q2"), as pictures: {"ok", "pics": by that name, a page of the PDF each, as {"src", "width",
        "height"}}; a piece that can't be drawn has none. Only of a PDF that belongs to this very thing: a page can ask for no other file by it."""
        told = self._asked(idents, added)
        papers, pics = told.get("papers", []) if told else [], {}
        for name in [name for name in (which if isinstance(which, list) else [which]) if isinstance(name, str)][:questions.MAX_QUESTIONS + 4]:
            at, _, piece = name.partition("/")
            pics[name] = paper.shown(papers[int(at)]["path"], piece) if at.isdigit() and int(at) < len(papers) else []
        return {"ok": bool(papers), "pics": pics}

    def brought(self, idents) -> dict:
        """One thing for a task to work from, from every place that tells it: its words, kept as a file, and its PDFs as the files they are:
        {"ok", "things": each {"key", "name", "words", and "path" or, in a practice run, "text"}}. Nothing is asked of any place."""
        idents = [str(ident) for ident in (idents if isinstance(idents, list) else [idents]) if isinstance(ident, str) and ident][:8]
        things: list[dict] = []
        for ident in idents:
            found = self._reading_of(ident.split(":", 1)[0])
            if not found or not found[0].hand:
                continue
            try:
                got = found[0].hand(found[1].key, ident, found[2])
            except Exception:
                continue  # not one of that place's: a calendar entry, say
            if got.get("text"):
                line = {"key": found[0].key, "name": got["text"]["name"], "words": got["text"]["words"]}
                if self._path is None:
                    things.append({**line, "text": got["text"]["text"]})
                else:
                    try:
                        things.append({**line, "path": str(self._put_away(found[0].key, got["text"]))})
                    except OSError:
                        return {"ok": False, "why": NOT_KEPT.format(name=found[0].name)}
            things += [{"key": found[0].key, "name": each["name"], "path": each["path"], "words": 0} for each in got.get("papers", [])]
            break
        for ident in idents:
            found = self._paper_of(ident)
            if found and found[2].get("file") and paper.read(found[2]["file"]):
                things.append({"key": found[0].key, "name": found[2]["name"], "path": found[2]["file"], "words": 0})
        try:
            things += self._site_brought(idents)
        except ConnectionProblem as trouble:
            return {"ok": False, "why": str(trouble)}
        return {"ok": True, "things": things} if things else {"ok": False, "why": NOTHING_ASKED}

    # ------------------------------------------------------------ handing in (concierge/hand_in.py)

    def handing(self, idents) -> dict:
        """Where one listed thing can be handed in, and how it stands at each such place, of what was read already: {"ok", "title", "course",
        "due", "day", "places"}, a place each {"key", "name", "link", "open", "ways", "sure" (read whole, so what it takes is known), "tells"
        (whether it can say what was handed in), "in", "at", "seen", ...}. Never a quiz, an exam or a course of a term that is over."""
        idents = [str(ident) for ident in (idents if isinstance(idents, list) else [idents]) if isinstance(ident, str) and ident][:8]
        with self._lock:
            due = self._due()
            row = next((one for one in [*due["items"], *due["undated"], *due["rest"]] if any(ident in (one["id"], *one.get("merged", [])) for ident in idents)), None)
            if not row or row.get("sort") != sorts.TO_HAND_IN or row.get("past") or row.get("nothing") or row.get("no_draft"):
                return {"ok": False, "why": NOT_LISTED}
            mine = {}
            for ident in [row["id"], *row.get("merged", [])]:
                mine.setdefault(ident.split(":", 1)[0], ident)
            lines = []
            for key, ident in mine.items():
                place, one = CATALOG.get(key), self._state.get(key)
                way = place.way(one.get("way")) if place and one else None
                item = next((each for each in [*one.get("items", []), *(one.get("loose") or [])] if each["id"] == ident), None) if way else None
                if item and place.hands:
                    link = item.get("link") or next((each["link"] for each in row.get("links", []) if each["source"] == key), "") or (row.get("link", "") if row["source"] == key else "")
                    lines.append({"key": key, "id": ident, "name": place.name, "link": link, "open": link, "ways": list(place.hands), "by_page": place.by_page, "sure": False, "tells": bool(way.states and not way.pasted),
                                  "in": item.get("state") == HANDED_IN, "at": "", "seen": one.get("checked") if isinstance(one.get("checked"), str) else ""})
        for line in lines:
            found = self._reading_of(line["key"])
            try:
                more = found[0].hand_in(found[1].key, line["id"], found[2]) if found and found[0].hand_in else None
            except Exception:
                more = None  # what is listed of it is still true
            if more:
                line.update(more, sure=True, link=more["link"] or line["link"], open=more["open"] or line["open"])
        # A place that takes this one nowhere on its own pages gives way to another that does (an assignment that opens another site);
        # where none does, the place is still said, with what it takes instead.
        lines.sort(key=lambda line: not line["ways"])
        return {"ok": True, "title": row["title"], "course": row.get("course", ""), "due": row["due"], "day": bool(row.get("day")), "places": lines}

    def look_at(self, idents) -> None:
        """Look at one thing again, where it is handed in: one course's list at a place read whole, and the usual look at any other. The
        window is told when that is in; nothing is waited for here."""
        told = self.handing(idents)
        for line in told.get("places", []):
            found = self._reading_of(line["key"])
            if found and line.get("site") and not self.practice:
                self._reader(found[1]).look(line["site"], line["course"])
            elif line["tells"]:
                threading.Thread(target=self._look_again, args=(line["key"],), name="noir-look-again", daemon=True).start()

    def _look_again(self, key: str) -> None:
        try:
            self.check(key)
        finally:
            self._say()

    def filler(self):
        """The helper in the user's own browser, which can put an answer in a hand-in page."""
        return self._helper

    def let_fill(self, on: bool) -> dict:
        """The user switched on, or off, that the helper puts answers in hand-in pages. Where Noir reads the course site another way, that
        is all the helper is there for, and it reads nothing."""
        self._fills = on is True
        if on:
            done = self._helper.set_up()
            if done.get("ok"):
                self._let_read()
            return done
        self._let_read()
        if not self._by_helper():
            self._helper.remove()  # the browsers are no longer told of its program
        return {"ok": True}

    def _by_helper(self) -> bool:
        with self._lock:
            return any(way.helper for way in (CATALOG[key].way(one.get("way")) for key, one in self._state.items()) if way)

    def _let_read(self) -> None:
        self._helper.let_read(self._by_helper())

    def split_as(self, idents, whole: bool) -> dict:
        """The user's word on one thing: shown as one question (`whole`), or by the page's own numbering again. Kept with
        their other choices, and nothing at the place knows of it."""
        idents = [str(ident) for ident in (idents if isinstance(idents, list) else [idents]) if isinstance(ident, str) and ident][:8]
        with self._lock:
            kept = [ident for ident in self._marks["whole"] if ident not in idents]
            self._marks["whole"] = (kept + idents if whole else kept)[-MAX_MARKS:]
            self._write_file()
        return {"ok": True}

    def course(self, source: str, name: str, past: str = "") -> dict:
        """What was read of one course, by the place that names it: its syllabus, how the grade is made up, its work and materials.
        `past`: the term that is over whose course it is; with none, the one of a term that isn't, where a course was taken twice."""
        found = self._reading_of(source)
        if not found or not found[0].course:
            return {"ok": False, "why": NO_COURSE_READ}
        with self._lock:
            gone = terms.past_keys(self._terms(), self._now())
        fits = lambda term: terms.key_of(term) == past if past else terms.key_of(term) not in gone  # noqa: E731
        try:
            told = found[0].course(found[1].key, str(name or ""), found[2], lambda one, other: course_key(one) == course_key(other), fits)
        except Exception:
            return {"ok": False, "why": NOT_UNDERSTOOD.format(name=found[0].name)}
        if not told.get("ok"):
            return {"ok": False, "why": NO_COURSE_READ}
        with self._lock:
            due = self._due()
            told["grade"] = self._detail.get((found[0].key, course_key(told["name"]), terms.key_of(told.get("term"))))  # how the grade is made up, with every place's scores
            told["standing"] = next((line for line in due["standing"] if line["source"] == found[0].key and course_key(line["course"]) == course_key(told["name"]) and terms.key_of(line.get("term")) == terms.key_of(told.get("term"))), told.get("standing"))
            # Which of the places Noir knows each line of the course's menu and each tool its work is handed in through is,
            # and whether that place is connected and has things under this course: said by the engine, since a page names no place.
            under = Counter(row["source"] if not row.get("merged") else "" for row in [*due["items"], *due["undated"], *due["rest"]] if course_key(row.get("course", "")) == course_key(told["name"]))
            also = Counter(name for row in [*due["items"], *due["undated"], *due["rest"]] if course_key(row.get("course", "")) == course_key(told["name"]) for name in row.get("also", []))
            for line in [*told.get("menu", []), *told.get("handed_in", [])]:
                words = f"{line.get('label', '')} {line.get('host', '')}".lower()
                known = next((place for place in CATALOG.values() if place.key != found[0].key and (place.name.lower() in words or place.key in words)), None)
                if known and (line.get("outside") or line.get("host")):
                    kept = ((self._state.get(known.key) or {}).get("follows") or {}).get(course_key(told["name"])) or {}  # a place that hands over lectures lists no work: they are what it has here
                    line["place"] = {"key": known.key, "name": known.name, "connected": known.key in self._state, "count": under.get(known.key, 0) + also.get(known.name, 0) + len(kept.get("rows") or kept.get("got") or {})}
        return {**told, "place": found[0].name, "source": found[0].key}

    def course_pictures(self, source: str, name: str, which, past: str = "") -> dict:
        """Pages of a course's syllabus, where it is a PDF, as pictures: {"ok", "pics"} by the names `course` gave ("0/p2"). Only of a
        file that is that course's own syllabus: a page can ask for no other by it."""
        told = self.course(source, name, past)
        papers, pics = told.get("papers") or [], {}
        for piece in [piece for piece in (which if isinstance(which, list) else [which]) if isinstance(piece, str)][:paper.MAX_PAGES]:
            at, _, page = piece.partition("/")
            pics[piece] = paper.shown(papers[int(at)]["path"], page) if at.isdigit() and int(at) < len(papers) else []
        return {"ok": bool(papers), "pics": pics}

    def read_now(self, key: str) -> dict:
        """Ask the browser's helper to read a place again now, and say how things stand."""
        found = self._reading_of(key)
        if found:
            self._reader(found[1]).want(read=True)
        return self.check(key, asked=True)

    def fetch_again(self, ident: str, course: str, file: str) -> dict:
        """Ask the helper once more for a file an assignment links to that couldn't be fetched."""
        found = self._reading_of(str(ident).split(":", 1)[0])
        handed = found[2].handed[0] if found and found[2].handed else None
        if not isinstance(handed, dict) or not str(course).isdigit() or not str(file).isdigit():
            return {"ok": False, "why": NOTHING_ASKED}
        self._reader(found[1]).again(str(handed.get("site", "")), str(course), str(file))
        return {"ok": True}

    # ------------------------------------------------------------ while a window is open

    def watch(self, tell, every: float = CHECK_SECONDS) -> threading.Thread:
        """Read the places again every so often and tell the window what there is now."""
        self.hear(tell)

        def gather():
            try:
                if any(one.get("follows") or one.get("finds") for one in list(self._state.values())):
                    self.gather()  # the courses kept up with: what is new at each place, fetched; the window is told as it comes
            except Exception:
                pass

        def loop():
            gather()  # as the window opens, and then with each reading of the places
            while not self._stop.wait(every):
                try:
                    if self._state:
                        tell(self.check())
                        gather()
                except Exception:
                    pass  # one bad turn (a window that is closing) mustn't end the watching

        def helped():
            # What the browser's helper wrote is on this computer: it is looked at every few seconds, and a place read through
            # it is read again the moment something there changed (a reading, a file, the helper come or gone).
            # The same holds for what Noir's own browser wrote, and for how it stands (reading now, needs a sign-in).
            def seen(own: bool):
                if own:
                    return self._own.changed()
                told = self._helper.status()
                return (self._helper.changed(), told.get("there"), told.get("old"), told.get("set_up"), json.dumps(told.get("sites"), sort_keys=True))

            last = {False: None, True: None}
            try:  # a reader left behind by a way in that was changed for another before this was put right, or whose files were held just then
                for key, place in CATALOG.items():
                    way = place.way((self._state.get(key) or {}).get("way"))
                    if any(each.own for each in place.ways) and not (way and way.own) and key not in self._signing and not self._held_shut:
                        self._own.remove()
                    if any(each.helper for each in place.ways) and not (way and way.helper) and self._helper.is_set_up() and not self._held_shut:
                        self._helper.let_read(False)
            except Exception:
                pass
            first = True  # how things stand is seen at once: a reading that landed before a first look taken later was never noticed as new
            while first or not self._stop.wait(HELPER_LOOK_SECONDS):
                first = False
                try:
                    told = None
                    for own in (False, True):
                        ways = {key: CATALOG[key].way(one.get("way")) for key, one in list(self._state.items())}
                        keys = [key for key, way in ways.items() if way and (way.own if own else way.helper)]
                        now, before = seen(own) if keys else None, last[own]
                        last[own] = now  # noted before it is read: a reading that can't be made sense of is not read again every three seconds
                        if keys and before is not None and now != before:
                            for key in keys:
                                told = self.check(key)
                    if told is not None:
                        tell(told)
                except Exception:
                    pass

        thread = threading.Thread(target=loop, name="noir-connections", daemon=True)
        thread.start()
        if not self.practice:
            threading.Thread(target=helped, name="noir-helper-look", daemon=True).start()
            self._own.start()  # Noir's own browser reads by itself about every half hour, only while a window is open
        return thread

    def hear(self, tell) -> None:
        """Who is told what the connections hold when it changed with nobody asking: a sign-in that came back, or one that ran out."""
        self._tell = tell

    def stop(self) -> None:
        self._stop.set()
        for key in list(self._signing):
            threading.Thread(target=self._end_wait, args=(key,), name="noir-sign-in-over", daemon=True).start()  # a place slow to answer doesn't keep the window from closing
        self._own.stop()  # its sign-in window is closed with Noir's own; a reading under way ends by itself
