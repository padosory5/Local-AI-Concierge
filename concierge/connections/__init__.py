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
import unicodedata
from collections import Counter
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from ..browser import FOLDER as SCHOOL, Helper, PracticeHelper
from . import canvas, gradescope, markup, panopto, questions, sorts
from .shape import DONE, EXCUSED, HANDED_IN, MAX_COURSE, MAX_TITLE, SECRET, Connection, ConnectionProblem, NothingThere, Reach, SignedOut, TurnedAway, moment, standing_lines

# Every place Noir can be connected to. A place is added by its declaration and the code that reads it.
CATALOG: dict[str, Connection] = {one.key: one for one in (canvas.DECLARATION, panopto.DECLARATION, gradescope.DECLARATION)}

FILE_NAME = "connections.json"
VERSION = 1
KEY_STORE = "NoirAgents connections"  # the name its secrets go under in the computer's password store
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
WORKED_OUT = ("merged", "also", "twin", "ticked", "hidden", "merged_with", "ticks", "sort", "sorted", "links", "graded_at")  # put on a thing at each listing, never kept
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
PRACTICE_FOLLOW = "A practice run keeps nothing, so it can't keep up with a course."
WHICH_COURSE = "Say which course this is for."
PICK_A_GROUP = "Choose at least one {grouped} first."
NOT_FOLLOWED = "Noir isn't keeping up with that course at {name}."
CANT_FOLLOW = "{name} can't be kept up with by itself."
PASTE_IT = "{name} is added by pasting a course's list, not with a form."
NO_COURSE = "Choose which course this list is for."
NOTHING_PASTED = "Paste the course's list first."
NOT_READ_PASTE = "Noir couldn't make sense of what was pasted. Nothing was added."
NOT_LISTED = "That isn't on the list of what is due any more."
NOT_A_SORT = "Noir doesn't know that kind of thing."
AGREE_FIRST = "Tick the box first: nothing opens until you have."
HELPER_LOOK_SECONDS = 3  # how often what the browser's helper wrote is looked at while a window is open: it is on this computer, so looking costs nothing
NOTHING_ASKED = "Noir hasn't read what this one asks."
NO_COURSE_READ = "Noir hasn't read that course whole."
MAX_ADDED_CHARS = 200_000  # of what the user added for a thing, read for its questions
NO_WINDOW = "Noir couldn't open {name}'s sign-in page in a window here. Nothing was kept."
NOT_TAKEN = "You are signed in on {name}'s page, but {name} didn't take that sign-in from Noir, so Noir can't read it for you. Nothing was kept."
# What the browser is shown when it comes back from a sign-in. Nothing of what it brought is ever written into the page.
CAME_BACK = "{name} is connected to Noir. You can close this tab."
CAME_BACK_BADLY = "That didn't work. Go back to Noir: it says why."
NOT_THIS_ONE = "This isn't the sign-in Noir is waiting for. Go back to Noir and start it again."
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
        self._timer = threading.Timer(self._seconds, self._late)
        self._timer.daemon = True
        self._timer.start()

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
        match["also"] = [*match.get("also", []), names.get(one["source"], "")]
        match["merged"] = [*match.get("merged", []), one["id"]]
        if _by(one) < _by(match):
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
                match["score"] = one["score"]  # the score is shown where the grade is: on the one row both places make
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


def _readable(item: dict, key: str) -> bool:
    """Whether a kept thing can be listed: a file changed by hand may say anything, and mustn't stop the window."""
    try:
        if item.get("source") != key or not all(isinstance(item.get(name), str) for name in ("id", "title", "due", "state")):
            return False
        if not all(isinstance(item.get(name, ""), str) for name in ("course", "kind", "link", "of", "pasted", "ref", "own", "first", "posted", "score")) or not isinstance(item.get("day"), bool):
            return False
        if not isinstance(item.get("graded", False), bool):
            return False
        _by(item), _day(item)  # a year Windows' clock can't place (1900, 9999) raises its own kind of error, and is passed over too
    except Exception:
        return False
    return True


def _loose_ok(item, key: str) -> bool:
    """Whether a kept thing with no date can be listed: as `_readable`, for a thing that has no day to be placed by."""
    return (isinstance(item, dict) and item.get("source") == key and item.get("due") == "" and all(isinstance(item.get(name), str) for name in ("id", "title", "state"))
            and all(isinstance(item.get(name, ""), str) for name in ("course", "kind", "link", "own", "first", "posted", "score")) and isinstance(item.get("graded", False), bool))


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
                     "left": left if isinstance(left, int) and not isinstance(left, bool) else 0}
    return kept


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


def _course_lines(told) -> list[dict]:
    return [_course_line(one) for one in told if isinstance(one, dict) and isinstance(one.get("id"), str) and isinstance(one.get("name"), str) and one["name"]] if isinstance(told, list) else []


class Connections:
    def __init__(self, path: Path | None = None, keys=None, get=None, now=None, practice: bool = False, opener=None, helper=None):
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
        self._lock = threading.RLock()  # what is kept
        self._one_check = threading.Lock()  # one read of the places at a time
        self._stop = threading.Event()
        self._asking = threading.Lock()  # one question at a time to a place the user signed in to: its pass may change with each
        self._signing: dict[str, dict] = {}  # a sign-in being waited for, or how the last one failed, by place
        self._held: dict[str, dict] = {}  # in memory only: each signed-in place's pass for the hour
        self._waits: list[Wait] = []  # the waits that still have a port
        self._tell = None  # who is told when something changed with nobody asking
        self._one_gather = threading.Lock()  # one gathering at a time of what the followed courses have that is new
        self._gathering: set = set()  # the (place, course) being gathered now, for a page to say so
        self._wanted: list = []  # the gatherings asked for (place, course; "" for every one), taken in turn by the one that runs
        self._waiting: set = set()  # the (place, course) waiting their turn, which a page says are being fetched too
        self._state = self._read_file()
        # A tick an earlier build kept under one id of a row both places list goes under each at once: spread only at a read, it
        # came too late when that read was the one in which the other place moved or dropped the thing (the third review).
        try:
            self._spread()
        except Exception:
            pass  # a file this can't make sense of is read as it is; nothing is written until something changes

    # ------------------------------------------------------------ what is kept

    def _read_file(self) -> dict:
        self._marks = {"done": {}, "hidden": [], "kept": [], "sorts": {}, "whole": []}
        if self._path is None:
            return {}
        try:
            kept = json.loads(self._path.read_text(encoding="utf-8"))
        except OSError:
            return {}
        except ValueError:
            kept = None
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
                if "lists" in one:
                    one["lists"] = {course: _list_line(told) for course, told in one["lists"].items() if isinstance(course, str) and isinstance(told, dict)} if isinstance(one["lists"], dict) else {}
                if "courses" in one:
                    one["courses"] = _course_lines(one["courses"])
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
            chosen = marks.get("sorts") if isinstance(marks.get("sorts"), dict) else {}
            self._marks["sorts"] = {key: sort for key, sort in chosen.items() if isinstance(key, str) and sort in (*sorts.CHOICES, sorts.EVENT)}
            for name in ("hidden", "kept"):
                rules = marks.get(name) if isinstance(marks.get(name), list) else []
                self._marks[name] = [list(rule) for rule in rules if isinstance(rule, list) and len(rule) == 3 and all(isinstance(part, str) for part in rule)]
            self._marks["whole"] = [ident for ident in marks.get("whole") if isinstance(ident, str)][-MAX_MARKS:] if isinstance(marks.get("whole"), list) else []
            return state
        try:  # not ours to throw away: set aside under another name
            self._path.replace(self._path.with_name(self._path.name + ".unreadable"))
        except OSError:
            pass
        return {}

    def _write_file(self) -> None:
        if self._path is None:
            return
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            draft = self._path.with_name(self._path.name + ".writing")
            kept = {"version": VERSION, "connections": self._state}
            if any(self._marks.values()):  # only once the user has chosen something: a file with none is as it always was
                kept["marks"] = {name: value for name, value in self._marks.items() if name not in ("sorts", "whole") or value}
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
        signing = self._signing.get(place.key)
        gives = place.gives
        return {
            "key": place.key, "name": place.name, "about": place.about, "leaves": place.leaves,
            "gives": {"what": gives.what, "listed": gives.listed, "paste": gives.paste, "placeholder": gives.placeholder,
                      # Whether a course can be kept up with here, what a group is called, and what keeping up reads.
                      **({"grouped": gives.grouped, "follows": gives.follows} if gives.grouped and place.within else {})} if gives else None,
            "pastes": {"what": place.pastes.what, "how": place.pastes.how, "placeholder": place.pastes.placeholder, "stale": place.pastes.stale} if place.pastes else None,
            "ways": [{"key": each.key, "label": each.label, "about": each.about, "reads": each.reads, "states": each.states, "note": each.note,
                      "due": each.due, "signs_in": each.signs_in, "pasted": each.pasted, "window": each.window, "helper": each.helper,
                      # What a way says of itself before it opens anything, for the page to say and the user to agree to.
                      "consent": {"title": each.consent.title, "told": [list(pair) for pair in each.consent.told], "warning": each.consent.warning,
                                  "agree": each.consent.agree, "go": each.consent.go, "waiting": each.consent.waiting} if each.consent else None,
                      "settings": [{"slot": s.slot, "label": s.label, "kind": s.kind, "where": s.where, "placeholder": s.placeholder,
                                    "before": s.before, "copy": [list(pair) for pair in s.copy], "usual": s.usual} for s in each.settings]}
                     for each in place.ways],
            "state": {"connected": bool(one), "way": one["way"] if one else "", "label": way.label if way else "", "reads": way.reads if way else "", "states": bool(way and way.states),
                      "due": bool(way and way.due), "signs_in": bool(way and way.signs_in), "gives": bool(one and gives and place.fetch and way and way.gives),
                      "shown": shown, "since": one.get("since", "") if one else "", "checked": one.get("checked", "") if one else "",
                      "found": one.get("found", "") if one else "", "error": one.get("error", "") if one else "", "count": len(one.get("items", [])) if one else 0,
                      "pasted": bool(way and way.pasted), "window": bool(way and way.window),
                      # Read by the helper in the user's browser: whether it is there, how each site it reads stands, and the steps to add it.
                      # `mark` differs whenever the helper wrote a reading or a file, so a page knows to ask again what a thing asks.
                      **({"helper": {**self._helper.status(), "mark": str(hash(self._helper.changed()))}} if one and way and way.helper else {}),
                      # The trouble is that the place no longer takes the sign-in: for a place read on a timer, only when it said so.
                      "out": bool(one and one.get("error") and way and way.signs_in and (one.get("out") or not way.due)),
                      "stopped": bool(one and one.get("stopped")),  # it turned Noir away: not asked again until the user asks
                      "every": CHECK_SECONDS if way and way.due and not way.pasted else 0,  # how often it is read again while a window is open
                      # Each course's pasted list: when it was pasted and how many it held. Never what it said.
                      "lists": [{"course": course, **_list_line(told)} for course, told in sorted((one or {}).get("lists", {}).items())],
                      # The place's own courses, for one read course by course: how many things each has, and which of the user's courses it is.
                      "courses": self._courses(place.key, one) if one else [],
                      # The courses kept up with here: which groups, how much was fetched, and the folder it is kept in. Never what it says.
                      **({"follows": [{"course": told["course"], "groups": [group["name"] for group in told["groups"]], "count": len(told["got"]), "none": len(told["none"]),
                                       "checked": told["checked"], "error": told["error"], "partly": told["partly"], "left": told["left"],
                                       "folder": str(self._course_dir(place.key, told["course"])) if self._path else "", "busy": (place.key, ckey) in self._gathering or (place.key, ckey) in self._waiting}
                                      for ckey, told in sorted(one["follows"].items())]} if one and one.get("follows") else {}),
                      # A sign-in being waited for, or why the last one came to nothing. Never its address, its code or what was typed.
                      # `window`, only for one in a window Noir opened: there is no browser to look in, and a window to bring forward.
                      "signing": {"way": signing["way"], "waiting": not signing.get("failed"), "why": signing.get("why", ""),
                                  **({"window": True} if place.way(signing["way"]) and place.way(signing["way"]).window else {})} if signing else None},
        }

    # ------------------------------------------------------------ a place's own courses

    def _named_elsewhere(self, key: str) -> dict:
        """The courses the other places name, by the rule that says when two names are one course."""
        named = {}
        for name, one in self._state.items():
            if name != key and not CATALOG[name].beside:
                for item in one.get("items", []):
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
        listed = []
        for item in one.get(held, []):
            item, to = dict(item), goes.get(item.get("own") or "")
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
            told = [self._told(place) for place in CATALOG.values()]
            sources = [{"key": one["key"], "name": one["name"], "way": one["state"]["label"], "states": one["state"]["states"], "checked": one["state"]["checked"], "error": one["state"]["error"],
                        "pasted": one["state"]["pasted"], "beside": CATALOG[one["key"]].beside, **({"out": True} if one["state"]["out"] else {}), **({"stopped": True} if one["state"]["stopped"] else {})}
                       for one in told if one["state"]["connected"] and one["state"]["due"]]  # a place with no dates is no source of what is due
            return {"practice": self.practice, "note": PRACTICE if self.practice else "", "connections": told, "due": {**self._due(), "sources": sources}}

    # ------------------------------------------------------------ what is due, put together

    def _beside(self) -> set:
        """The connected places whose things are also another place's: shown on that place's row when both list them."""
        return {key for key in self._state if CATALOG[key].beside}

    def _due(self) -> dict:
        names = {key: place.name for key, place in CATALOG.items()}
        since = _since(self._now())
        every = [item for key, one in self._state.items() for item in self._listed(key, one) if _day(item) >= since or _lately_graded(item, self._now())]
        pasted = self._beside()
        others = [one for one in every if one["source"] not in pasted]
        _, left = _pair([one for one in every if one["source"] in pasted], others, names)
        items = sorted(others + left, key=lambda item: (item["due"][:10], item["due"], item["title"]))
        hidden = {tuple(rule) for rule in self._marks["hidden"]}
        kept = {tuple(rule) for rule in self._marks["kept"]}
        for one in items:
            if any(ident in self._marks["done"] for ident in [one["id"], *one.get("merged", [])]):
                one["ticked"] = True  # the user's own word, in Noir: nothing at the place knows of it
            if one.get("kind") == "event" and _rule(one) in hidden:
                one["hidden"] = True
        # What a place lists with no date (an exam whose scores were posted, a roll call): kept apart, never on the list of what is due.
        undated = sorted((item for key, one in self._state.items() for item in self._listed(key, one, "loose")), key=lambda item: (item.get("course", ""), item["title"], item["id"]))
        # What sort of thing each is: the user's own word for it, else what its name says (sorts.py).
        chosen = self._marks["sorts"]
        for one in [*items, *undated]:
            mine = next((chosen[ident] for ident in [one["id"], *one.get("merged", [])] if ident in chosen), "")
            if mine == sorts.EVENT and one.get("kind") != "event":
                mine = ""  # only a calendar event can be said to be one
            one["sort"] = mine or sorts.sort_of(one["title"], one.get("kind", ""))
            if mine:
                one["sorted"] = True
        # Calendar events of one name in one course, enough of them to be a class that repeats. Never what is to be handed in:
        # numbered assignments ("Lab 1", "Lab 2") would look the same to a count.
        repeats = Counter(_rule(one) for one in items if one.get("kind") == "event" and _rule(one) not in hidden and _rule(one) not in kept)
        counted = Counter(_rule(one) for one in items if one.get("hidden"))
        rule_of = lambda rule, n: {"source": rule[0], "name": names.get(rule[0], ""), "course": rule[1], "title": rule[2], "count": n}  # noqa: E731
        # Where the user stands in each course, from each place that says so, with when it was read.
        standing = [{**line, "source": key, "name": names.get(key, ""), "checked": one.get("checked") if isinstance(one.get("checked"), str) else ""}
                    for key, one in self._state.items() for line in standing_lines(one.get("standing"))]
        return {"items": items, "undated": undated, "standing": standing, "repeats": [rule_of(rule, n) for rule, n in sorted(repeats.items(), key=lambda pair: (-pair[1], pair[0])) if n >= REPEATS],
                "hidden": [rule_of(tuple(rule), counted.get(tuple(rule), 0)) for rule in self._marks["hidden"]]}

    def mark(self, ident: str, done: bool) -> dict:
        """Tick a thing Done in Noir, or take the tick off. Only for a thing that is listed; nothing at the place changes."""
        ident = str(ident or "")
        with self._lock:
            rows = {one["id"]: one for one in self._due()["items"]}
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

    def sort_as(self, ident: str, sort: str = "") -> dict:
        """Say what sort of thing one is (work to hand in, an exam, something else; a calendar event, for one that is on a
        calendar), or with no word, leave it to its name again. Kept in Noir only: nothing at the place knows of it."""
        ident, sort = str(ident or ""), str(sort or "")
        with self._lock:
            due = self._due()
            rows = {one["id"]: one for one in [*due["items"], *due["undated"]]}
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
        if len(self._marks["done"]) > MAX_MARKS:
            for old in sorted(self._marks["done"], key=self._marks["done"].get)[: len(self._marks["done"]) - MAX_MARKS]:
                self._marks["done"].pop(old, None)

    def _spread(self) -> None:
        """A tick on a row two places list, put under each one's id, whichever place's row was ticked and whenever the two
        became one: kept under one alone, it went when that place stopped listing the thing, and the other came back not done."""
        done = self._marks["done"]
        for one in self._due()["items"]:
            ids = [one["id"], *one.get("merged", [])]
            when = next((done[ident] for ident in ids if ident in done), None)
            if when and len(ids) > 1:
                for ident in ids:
                    done.setdefault(ident, when)
        self._trim()

    def _forget_marks(self, key: str, idents=None) -> None:
        """A place's choices go with it; or only those for things it no longer lists."""
        if idents is None:
            self._marks["done"] = {ident: when for ident, when in self._marks["done"].items() if not ident.startswith(f"{key}:")}
            self._marks["sorts"] = {ident: sort for ident, sort in self._marks["sorts"].items() if not ident.startswith(f"{key}:")}
            self._marks["whole"] = [ident for ident in self._marks["whole"] if not ident.startswith(f"{key}:")]
            for name in ("hidden", "kept"):
                self._marks[name] = [rule for rule in self._marks[name] if rule[0] != key]
        else:
            self._marks["done"] = {ident: when for ident, when in self._marks["done"].items() if not ident.startswith(f"{key}:") or ident in idents}
            self._marks["sorts"] = {ident: sort for ident, sort in self._marks["sorts"].items() if not ident.startswith(f"{key}:") or ident in idents}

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
                checked = [{**{name: value for name, value in item.items() if name not in WORKED_OUT}, "alone": alone(item)} for item in listed if item["id"] in self._marks["done"] and _day(item) >= since]
                checked = (checked + [item for item in earlier if item.get("id") in self._marks["done"] and item["id"] not in {one["id"] for one in checked}])[:MAX_MARKS]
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
                if gone["id"] in self._marks["done"] and gone["id"] not in {item["id"] for item in found}:
                    same = fits(gone)
                    if len(same) == 1:
                        self._marks["done"].setdefault(same[0]["id"], self._marks["done"][gone["id"]])
            # A course the check listed under its own name, never matched with one of the user's, and now pasted under
            # another name: its ticked things are found by name and hour alone, each only if it was the only one of its
            # name and hour among everything the check listed, and only onto the one pasted thing that answers to it.
            for gone in [item for item in aside if item not in checked and item.get("alone") is True and item["id"] in self._marks["done"]]:
                same = fits(gone)
                if len(same) == 1:
                    self._marks["done"].setdefault(same[0]["id"], self._marks["done"][gone["id"]])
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
        if chosen.signs_in:
            return self._begin(place, chosen, given, agreed=moment(self._now()) if chosen.consent else "")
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
        self.check(place.key)
        return {"ok": True, "found": checked["found"], "listing": self.listing()}

    def _connect_helper(self, place: Connection, chosen) -> dict:
        """Connect a place by the helper in the user's own browser. Nothing is typed and nothing is asked of the place: the
        small program the helper talks to is named to the browsers, and from then on what the helper hands over is read.
        A secret this way keeps on underneath (a calendar link connected before) stays where it is."""
        done = self._helper.set_up()
        if not done.get("ok"):
            return {"ok": False, "why": done.get("why") or NOT_UNDERSTOOD.format(name=place.name)}
        self._end_wait(place.key)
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
                for name in ("done", "sorts"):
                    for ident, value in list(self._marks[name].items()):
                        now = place.same(ident)
                        if now and now != ident:
                            self._marks[name].setdefault(now, value)
            # What was listed stays listed until the helper's first reading is in: a list never goes blank for a change of way.
            self._state[place.key] = {"way": chosen.key, "values": {}, "since": moment(self._now()), "agreed": moment(self._now()), "found": "", "checked": "", "error": "",
                                      "items": [item for item in before.get("items", []) if isinstance(item, dict)], **({"standing": before["standing"]} if before.get("standing") else {})}
            self._write_file()
        self.check(place.key)
        return {"ok": True, "found": "", "listing": self.listing()}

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
        if place:
            self._end_wait(place.key)
            with self._lock:
                self._forget_secrets(place)
                self._held.pop(place.key, None)
                was = self._state.get(place.key)
                if was and place.way(was.get("way")) and place.way(was["way"]).helper:
                    self._helper.remove()  # the browsers are no longer told of the helper's program, and what it read goes
                gone = self._state.pop(place.key, None) is not None
                if any(self._marks.values()):
                    self._forget_marks(place.key)
                    gone = True
                if gone:
                    self._write_file()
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

    def _begin(self, place: Connection, way, given: dict, agreed: str = "") -> dict:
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
        self._end_wait(place.key)
        if way.window:
            return self._open(place, way, begun, agreed)
        signing = {"way": way.key, "values": begun["values"], "state": state, "open": begun["open"], "why": "", "wait": None}
        with self._lock:
            self._signing[place.key] = signing
        if self.practice:  # no browser and no listening: the made-up place says yes at once
            self._answered(place.key, {"state": state, "code": "practice"})
            with self._lock:
                failed = self._signing.pop(place.key, None)
                found = "" if failed else self._state[place.key]["found"]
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
            self._fail(key, signing, NOBODY_CAME.format(name=CATALOG[key].name))
            self._let_go(signing)

    # ------------------------------------------------------------ a sign-in on the place's own page, in a window Noir opens

    def _open(self, place: Connection, way, begun: dict, agreed: str) -> dict:
        """Open the place's own sign-in page in a window and watch where it goes. The password is
        typed on that page and never comes here. Nothing is kept until a page of the place's own
        holds a sign-in the place takes; a place connected before stays as it was until then."""
        signing = {"way": way.key, "values": begun["values"], "open": begun["open"], "why": "", "wait": None, "window": None, "timer": None, "agreed": agreed}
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
                    kept = {name: before[name] for name in ("items", "courses", "goes", "checked", "agreed", "was", "loose", "grades") if name in before}
                else:
                    # It takes another way's place (a pasted list's), and nothing of that list is passed off as what the check
                    # read. What was ticked there is kept aside, unlisted, so the first check that can be read puts each tick
                    # on the same thing: a list is often filed under the course site's name for the course, and by its id
                    # alone every tick on it went.
                    earlier = [item for item in before["was"] if isinstance(item, dict) and _readable(item, key)] if isinstance(before.get("was"), list) else []
                    aside = [dict(item) for item in [*before.get("items", []), *earlier] if item.get("id") in self._marks["done"]][:MAX_MARKS]
                    kept = {"was": aside} if aside else {}
                now = moment(self._now())
                self._state[key] = {"way": way.key, "values": {s.slot: signing["values"][s.slot] for s in way.settings if s.kind != SECRET},
                                    "since": now, "found": done["found"], "checked": "", "error": "", "items": [], **kept,
                                    "agreed": signing.get("agreed") or kept.get("agreed") or now}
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
            return NOT_THIS_ONE, False
        code = str(query.get("code") or "")
        if query.get("error") or not code:
            self._fail(key, signing, DECLINED.format(name=place.name))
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
                return NOT_THIS_ONE, True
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
                                    **({"follows": {ckey: {**told, "error": ""} for ckey, told in before["follows"].items()}} if before.get("way") == way.key and before.get("follows") else {})}
                again = bool(self._state[key].get("follows"))
                self._held[key] = held
                self._signing.pop(key)
                self._write_file()
        self._say()
        if stored and again:  # and what they missed while signed out is looked for now, with nobody asking
            threading.Thread(target=self.gather, args=(key,), name="noir-gather", daemon=True).start()
        return (CAME_BACK.format(name=place.name) if stored else CAME_BACK_BADLY), True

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
            if signing and not signing.get("failed"):
                if place.way(signing["way"]).window:  # the window is brought forward; its address is never a page's to have
                    try:
                        signing["window"].show()
                    except Exception:
                        pass
                    return {"ok": True, "waiting": True, "window": True, "listing": self.listing()}
                return {"ok": True, "waiting": True, "open": signing["open"], "listing": self.listing()}
            one = self._state.get(place.key)
            way = place.way(one["way"]) if one else None
            if not way or not way.signs_in:
                return {"ok": False, "why": NOT_CONNECTED.format(name=place.name)}
            agreed = one.get("agreed", "") if isinstance(one.get("agreed", ""), str) else ""
            given = dict(one["values"])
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
        if way.helper:  # what the browser's helper last read of this place: on this computer already
            handed = place.practice_handed(self._now()) if self.practice and place.practice_handed else self._helper.handed(place.key)
        return Reach(values=values, now=self._now(), door=self._stand_in(place), held=held, keep=keep, handed=handed)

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
        raw = got["text"].encode("utf-8")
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

    def groups(self, key: str) -> dict:
        """The groups a connected place keeps its things in (a lecture site's folders), for the user to say which are a course's."""
        return self._handed(key, lambda place, way, reach: {"ok": True, "groups": place.groups(way.key, reach) if place.groups else []})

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
            if self.practice or self._path is None:
                return {"ok": False, "why": PRACTICE_FOLLOW}
            if not course:
                return {"ok": False, "why": WHICH_COURSE}
            if not picks:
                return {"ok": False, "why": PICK_A_GROUP.format(grouped=place.gives.grouped)}
            follows = one.setdefault("follows", {})
            before = follows.get(course_key(course)) or {}
            if not before and len(follows) >= MAX_FOLLOWS:
                return {"ok": False, "why": CANT_FOLLOW.format(name=place.name)}
            folder = self._course_dir(place.key, course)
            try:
                folder.mkdir(parents=True, exist_ok=True)
            except OSError:
                return {"ok": False, "why": NOT_KEPT.format(name=place.name)}
            # What was fetched for it before stays fetched: chosen again with other groups, nothing is fetched twice.
            follows[course_key(course)] = {"course": course, "groups": picks[:MAX_GROUPS], "since": moment(self._now()), "got": before.get("got", {}), "none": {},
                                           "checked": "", "error": "", "partly": False, "left": 0}
            self._write_file()
        if now:
            threading.Thread(target=self.gather, args=(place.key, course), name="noir-gather", daemon=True).start()
        return {"ok": True, "folder": str(folder), "listing": self.listing()}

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
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def gather(self, key: str = "", course: str = "") -> dict:
        """Fetch what is new for every course that is kept up with (or one): each of its groups is listed once, then each
        new thing fetched, one question to the place at a time. One with nothing to fetch yet (a lecture with no captions)
        is noted, and tried again a day later. One gathering at a time: one asked for while another runs waits its turn, and
        is done by the one that runs. Dropped instead, a second course chosen while the first was still being fetched (its
        first look takes minutes) was never looked at, and "Look now" did nothing."""
        if self._path is None:
            return self.listing()
        with self._lock:
            self._wanted.append((str(key or ""), course_key(course) if course else ""))
            self._waiting |= set(self._todo(self._wanted[-1:]))
        began = False
        while self._one_gather.acquire(blocking=False):
            began = True
            try:
                with self._lock:
                    wanted, self._wanted = self._wanted, []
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
        """The (place, course) pairs a list of gatherings asked for comes to, each once, in the order asked."""
        todo = []
        for key, ckey in wanted:
            for name, one in self._state.items():
                if (not key or name == key) and CATALOG[name].within:
                    todo += [(name, each) for each in (one.get("follows") or {}) if (not ckey or each == ckey) and (name, each) not in todo]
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
                self._state[key]["follows"][ckey] = {**told, "got": dict(told["got"]), "none": dict(told["none"])}
                self._write_file()

    def _gather(self, key: str, ckey: str) -> None:
        with self._lock:
            self._waiting.discard((key, ckey))
            one = self._state.get(key)
            held = ((one or {}).get("follows") or {}).get(ckey)
            if not held:
                return
            since = one.get("since")
            told = {**held, "groups": list(held["groups"]), "got": dict(held["got"]), "none": dict(held["none"])}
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

            def waits(ident: str) -> bool:  # it had nothing to fetch less than a day ago
                try:
                    return (self._now() - datetime.fromisoformat(told["none"][ident]["when"].replace("Z", "+00:00"))).total_seconds() < RETRY_NONE_SECONDS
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
            told["checked"], told["error"] = moment(self._now()), problem
            self._gathering.discard((key, ckey))
            self._keep_follow(key, ckey, since, told)
            self._say()

    def _fetched(self, place: Connection, way, reach: Reach, course: str, one: dict) -> dict:
        """One thing of a followed course, fetched and kept in that course's folder, under its day and its name."""
        got = place.fetch(way.key, one["id"], reach)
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
        return self.listing()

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
            values = dict(one["values"])
            for setting in way.settings:
                if setting.kind == SECRET:
                    values[setting.slot] = self._keys.get(f"{key}:{setting.slot}")
            # A place the user signed in to on its own page is asked with the sign-in kept for it, which it may change as it answers.
            reach = self._reach(place, one) if way.holds else None
        gone = any(not values.get(setting.slot) for setting in way.settings) or (bool(way.holds) and reach is None)
        items, problem, out, stopped, courses, loose, standing = None, SECRET_GONE.format(name=place.name) if gone else "", False, False, None, None, None
        mark, read_when = None, ""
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
                    items, courses = list(items.get("items") or []), _course_lines(items.get("courses")) if "courses" in items or standing is None else None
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
                    if old["id"] in self._marks["done"]:
                        self._marks["done"].setdefault(ident, self._marks["done"][old["id"]])
                    if old["id"] in self._marks["sorts"]:
                        self._marks["sorts"].setdefault(ident, self._marks["sorts"][old["id"]])
                aside = [] if whole else aside
                now.pop("was", None)
                if aside:
                    now["was"] = aside
                before = {**{ident: old for ident, old in moved.items()}, **{item["id"]: item for item in [*now.get("items", []), *now.get("loose", [])]}}
                stamp = moment(self._now()) if now.get("checked") else ""
                if mark is not None and mark != now.get("mark"):
                    stamp, now["mark"] = "", mark
                if way.news:
                    # What it lists for the first time is marked with when: new to the user. Not at the first read, where
                    # everything is: that is where it starts. And so for a course first read later (one just joined, or
                    # one whose page couldn't be read until now): a whole course's list at once is no news.
                    for item in items:
                        fresh = stamp if known is None or item.get("own") in known else ""
                        first = before[item["id"]].get("first", "") if item["id"] in before else fresh
                        item["first"] = first if isinstance(first, str) else ""
                # A grade a place says was posted is marked with when Noir first saw it so: that is the news. Never at the
                # first read that looked for grades (`grades`): a term's old grades all at once are no news, and neither
                # are the things with no date a build that never listed them now lists for the first time.
                looked = bool(now.get("grades"))
                for item in [*items, *(loose or [])]:
                    old = before.get(item["id"])
                    fresh = stamp if looked and way.news and (known is None or item.get("own") in known) else ""
                    if not item.get("due") and way.news:
                        first = old.get("first", "") if old else fresh
                        item["first"] = first if isinstance(first, str) else ""
                    if item.get("graded"):
                        posted = (old.get("posted", "") if old.get("graded") else stamp if looked else "") if old else fresh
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
                self._spread()  # before anything is forgotten: a row about to come apart keeps its tick on both
                now["items"], now["checked"] = items, read_when or moment(self._now())
                self._forget_marks(key, {item["id"] for item in [*items, *aside, *now.get("loose", [])]})  # a tick on something no longer listed has nothing to say
                self._spread()  # a thing the place now lists beside a ticked pasted one: the tick is the row's
            self._write_file()
        if way.helper and items is not None and place.wants and reach is not None and not self.practice:
            try:  # the files the work that is coming links to: asked of the helper, which fetches them in the user's browser
                self._helper.want(files=place.wants(way.key, reach))
            except Exception:
                pass

    # ------------------------------------------------------------ what one thing asks, and one course whole

    def _reading_of(self, key: str):
        """A connected place that was read whole, with what reaches it. None for any other."""
        place = CATALOG.get(str(key))
        with self._lock:
            one = self._state.get(place.key) if place else None
            way = place.way(one["way"]) if one else None
            if not way or not way.helper:
                return None
            reach = self._reach(place, one)
        return (place, way, reach) if reach is not None else None

    def asks(self, idents, added=None) -> dict:
        """What one thing asks, as its place shows it and question by question (`idents`: every id its row stands for). Where
        no place read it, what the user added for it is read the same way (`added`: each {"name", "text"}). Nothing is asked
        of any place: this reads what is on this computer."""
        idents = [str(ident) for ident in (idents if isinstance(idents, list) else [idents]) if isinstance(ident, str) and ident][:8]
        with self._lock:
            whole = any(ident in self._marks["whole"] for ident in idents)
        for ident in idents:
            found = self._reading_of(ident.split(":", 1)[0])
            if not found or not found[0].asks:
                continue
            try:
                told = found[0].asks(found[1].key, ident, found[2], whole)
            except Exception:
                told = {"ok": False}
            if told.get("ok"):
                return {**told, "id": ident, "place": found[0].name, "whole": whole}
        texts = [one for one in added if isinstance(one, dict) and isinstance(one.get("text"), str) and one["text"].strip()][:6] if isinstance(added, list) else []
        if not texts:
            return {"ok": False, "why": NOTHING_ASKED}
        blocks = [block for one in texts for block in markup.from_text(one["text"][:MAX_ADDED_CHARS])]
        parts = questions.split(blocks) if not whole else {"intro": [], "questions": [{"label": "", "blocks": blocks}], "after": [], "found": ""}
        return {"ok": True, "id": idents[0] if idents else "", "place": "", "whole": whole, "title": "", "intro": parts["intro"], "questions": parts["questions"], "after": parts["after"],
                "found": parts["found"], "from": str(texts[0].get("name") or "")[:200], "files": [], "hidden": [], "cant": [], "how": [], "points": "", "attempts": 0,
                "group": {"name": "", "weight": ""}, "worth": "", "rubric": [], "link": "", "read": ""}

    def split_as(self, idents, whole: bool) -> dict:
        """The user's word on one thing: shown as one question (`whole`), or by the page's own numbering again. Kept with
        their other choices, and nothing at the place knows of it."""
        idents = [str(ident) for ident in (idents if isinstance(idents, list) else [idents]) if isinstance(ident, str) and ident][:8]
        with self._lock:
            kept = [ident for ident in self._marks["whole"] if ident not in idents]
            self._marks["whole"] = (kept + idents if whole else kept)[-MAX_MARKS:]
            self._write_file()
        return {"ok": True}

    def course(self, source: str, name: str) -> dict:
        """What was read of one course, by the place that names it: its syllabus, how the grade is made up, its work and materials."""
        found = self._reading_of(source)
        if not found or not found[0].course:
            return {"ok": False, "why": NO_COURSE_READ}
        try:
            told = found[0].course(found[1].key, str(name or ""), found[2], lambda one, other: course_key(one) == course_key(other))
        except Exception:
            return {"ok": False, "why": NOT_UNDERSTOOD.format(name=found[0].name)}
        return {**told, "place": found[0].name} if told.get("ok") else {"ok": False, "why": NO_COURSE_READ}

    def read_now(self, key: str) -> dict:
        """Ask the browser's helper to read a place again now, and say how things stand."""
        if self._reading_of(key):
            self._helper.want(read=True)
        return self.check(key, asked=True)

    def fetch_again(self, ident: str, course: str, file: str) -> dict:
        """Ask the helper once more for a file an assignment links to that couldn't be fetched."""
        found = self._reading_of(str(ident).split(":", 1)[0])
        handed = found[2].handed[0] if found and found[2].handed else None
        if not isinstance(handed, dict) or not str(course).isdigit() or not str(file).isdigit():
            return {"ok": False, "why": NOTHING_ASKED}
        self._helper.again(str(handed.get("site", "")), str(course), str(file))
        return {"ok": True}

    # ------------------------------------------------------------ while a window is open

    def watch(self, tell, every: float = CHECK_SECONDS) -> threading.Thread:
        """Read the places again every so often and tell the window what there is now."""
        self.hear(tell)

        def gather():
            try:
                if any(one.get("follows") for one in list(self._state.values())):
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
            def seen():
                told = self._helper.status()
                return (self._helper.changed(), told.get("there"), told.get("old"), told.get("set_up"), json.dumps(told.get("sites"), sort_keys=True))

            last = None
            while not self._stop.wait(HELPER_LOOK_SECONDS):
                try:
                    keys = [key for key, one in list(self._state.items()) if CATALOG[key].way(one.get("way")) and CATALOG[key].way(one["way"]).helper]
                    now = seen() if keys else None
                    if keys and last is not None and now != last:
                        for key in keys:
                            told = self.check(key)
                        tell(told)
                    last = now
                except Exception:
                    pass

        thread = threading.Thread(target=loop, name="noir-connections", daemon=True)
        thread.start()
        if not self.practice:
            threading.Thread(target=helped, name="noir-helper-look", daemon=True).start()
        return thread

    def hear(self, tell) -> None:
        """Who is told what the connections hold when it changed with nobody asking: a sign-in that came back, or one that ran out."""
        self._tell = tell

    def stop(self) -> None:
        self._stop.set()
        for key in list(self._signing):
            self._end_wait(key)
