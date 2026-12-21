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

from . import canvas, gradescope, panopto
from .shape import DONE, EXCUSED, HANDED_IN, MAX_COURSE, MAX_TITLE, SECRET, Connection, ConnectionProblem, Reach, SignedOut, moment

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
WORKED_OUT = ("merged", "also", "twin", "ticked", "hidden", "merged_with")  # put on a thing at each listing, never kept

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
PASTE_IT = "{name} is added by pasting a course's list, not with a form."
NO_COURSE = "Choose which course this list is for."
NOTHING_PASTED = "Paste the course's list first."
NOT_READ_PASTE = "Noir couldn't make sense of what was pasted. Nothing was added."
NOT_LISTED = "That isn't on the list of what is due any more."
# What the browser is shown when it comes back from a sign-in. Nothing of what it brought is ever written into the page.
CAME_BACK = "{name} is connected to Noir. You can close this tab."
CAME_BACK_BADLY = "That didn't work. Go back to Noir: it says why."
NOT_THIS_ONE = "This isn't the sign-in Noir is waiting for. Go back to Noir and start it again."
PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Noir</title></head>'
        '<body style="font-family: system-ui, sans-serif; background: #111315; color: #e8e8e8; padding: 3rem;"><p>{words}</p></body></html>')


class PasswordStore:
    """The computer's own password store, where the model keys are kept too (cloud.py)."""

    def get(self, name: str) -> str:
        import keyring

        try:
            return keyring.get_password(KEY_STORE, name) or ""
        except keyring.errors.KeyringError:
            return ""

    def set(self, name: str, value: str) -> None:
        import keyring

        keyring.set_password(KEY_STORE, name, value)

    def forget(self, name: str) -> None:
        import keyring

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
        if not all(isinstance(item.get(name, ""), str) for name in ("course", "kind", "link", "of", "pasted", "ref")) or not isinstance(item.get("day"), bool):
            return False
        _by(item), _day(item)  # a year Windows' clock can't place (1900, 9999) raises its own kind of error, and is passed over too
    except Exception:
        return False
    return True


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


class Connections:
    def __init__(self, path: Path | None = None, keys=None, get=None, now=None, practice: bool = False):
        self.practice = practice
        self._path = None if practice else (path or connections_path())
        self._keys = keys or (MemoryKeys() if practice else PasswordStore())
        self._get = get  # a stand-in for the internet; None is the internet itself
        self._now = now or _utc
        self._lock = threading.RLock()  # what is kept
        self._one_check = threading.Lock()  # one read of the places at a time
        self._stop = threading.Event()
        self._asking = threading.Lock()  # one question at a time to a place the user signed in to: its pass may change with each
        self._signing: dict[str, dict] = {}  # a sign-in being waited for, or how the last one failed, by place
        self._held: dict[str, dict] = {}  # in memory only: each signed-in place's pass for the hour
        self._waits: list[Wait] = []  # the waits that still have a port
        self._tell = None  # who is told when something changed with nobody asking
        self._state = self._read_file()
        # A tick an earlier build kept under one id of a row both places list goes under each at once: spread only at a read, it
        # came too late when that read was the one in which the other place moved or dropped the thing (the third review).
        try:
            self._spread()
        except Exception:
            pass  # a file this can't make sense of is read as it is; nothing is written until something changes

    # ------------------------------------------------------------ what is kept

    def _read_file(self) -> dict:
        self._marks = {"done": {}, "hidden": [], "kept": []}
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
                if "lists" in one:
                    one["lists"] = {course: _list_line(told) for course, told in one["lists"].items() if isinstance(course, str) and isinstance(told, dict)} if isinstance(one["lists"], dict) else {}
            marks = kept.get("marks") if isinstance(kept.get("marks"), dict) else {}
            done = marks.get("done") if isinstance(marks.get("done"), dict) else {}
            self._marks["done"] = {key: when for key, when in done.items() if isinstance(key, str) and isinstance(when, str)}
            for name in ("hidden", "kept"):
                rules = marks.get(name) if isinstance(marks.get(name), list) else []
                self._marks[name] = [list(rule) for rule in rules if isinstance(rule, list) and len(rule) == 3 and all(isinstance(part, str) for part in rule)]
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
                kept["marks"] = self._marks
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
        shown = {setting.slot: urlsplit(one["values"].get(setting.slot, "")).netloc or one["values"].get(setting.slot, "")
                 for setting in (way.settings if way else ()) if setting.kind != SECRET} if one else {}
        signing = self._signing.get(place.key)
        gives = place.gives
        return {
            "key": place.key, "name": place.name, "about": place.about, "leaves": place.leaves,
            "gives": {"what": gives.what, "listed": gives.listed, "paste": gives.paste, "placeholder": gives.placeholder} if gives else None,
            "pastes": {"what": place.pastes.what, "how": place.pastes.how, "placeholder": place.pastes.placeholder, "stale": place.pastes.stale} if place.pastes else None,
            "ways": [{"key": each.key, "label": each.label, "about": each.about, "reads": each.reads, "states": each.states, "note": each.note,
                      "due": each.due, "signs_in": each.signs_in, "pasted": each.pasted,
                      "settings": [{"slot": s.slot, "label": s.label, "kind": s.kind, "where": s.where, "placeholder": s.placeholder,
                                    "before": s.before, "copy": [list(pair) for pair in s.copy]} for s in each.settings]}
                     for each in place.ways],
            "state": {"connected": bool(one), "way": one["way"] if one else "", "label": way.label if way else "", "reads": way.reads if way else "", "states": bool(way and way.states),
                      "due": bool(way and way.due), "signs_in": bool(way and way.signs_in), "gives": bool(one and gives and place.fetch and way and way.gives),
                      "shown": shown, "since": one.get("since", "") if one else "", "checked": one.get("checked", "") if one else "",
                      "found": one.get("found", "") if one else "", "error": one.get("error", "") if one else "", "count": len(one.get("items", [])) if one else 0,
                      "pasted": bool(way and way.pasted),
                      # Each course's pasted list: when it was pasted and how many it held. Never what it said.
                      "lists": [{"course": course, **_list_line(told)} for course, told in sorted((one or {}).get("lists", {}).items())],
                      # A sign-in being waited for, or why the last one came to nothing. Never its address, its code or what was typed.
                      "signing": {"way": signing["way"], "waiting": not signing.get("failed"), "why": signing.get("why", "")} if signing else None},
        }

    def listing(self) -> dict:
        """Every connection there is, as declared and as it stands, and everything due that was read:
        a thing two places list shown once, what the user ticked Done, the calendar events Home
        leaves out, and the ones that repeat enough to be offered."""
        with self._lock:
            told = [self._told(place) for place in CATALOG.values()]
            sources = [{"key": one["key"], "name": one["name"], "way": one["state"]["label"], "states": one["state"]["states"], "checked": one["state"]["checked"], "error": one["state"]["error"],
                        "pasted": one["state"]["pasted"]}
                       for one in told if one["state"]["connected"] and one["state"]["due"]]  # a place with no dates is no source of what is due
            return {"practice": self.practice, "note": PRACTICE if self.practice else "", "connections": told, "due": {**self._due(), "sources": sources}}

    # ------------------------------------------------------------ what is due, put together

    def _pasted(self) -> set:
        return {key for key, one in self._state.items() if CATALOG[key].way(one["way"]) and CATALOG[key].way(one["way"]).pasted}

    def _due(self) -> dict:
        names = {key: place.name for key, place in CATALOG.items()}
        since = _since(self._now())
        every = [dict(item) for one in self._state.values() for item in one.get("items", []) if _day(item) >= since]
        pasted = self._pasted()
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
        # Calendar events of one name in one course, enough of them to be a class that repeats. Never what is to be handed in:
        # numbered assignments ("Lab 1", "Lab 2") would look the same to a count.
        repeats = Counter(_rule(one) for one in items if one.get("kind") == "event" and _rule(one) not in hidden and _rule(one) not in kept)
        counted = Counter(_rule(one) for one in items if one.get("hidden"))
        rule_of = lambda rule, n: {"source": rule[0], "name": names.get(rule[0], ""), "course": rule[1], "title": rule[2], "count": n}  # noqa: E731
        return {"items": items, "repeats": [rule_of(rule, n) for rule, n in sorted(repeats.items(), key=lambda pair: (-pair[1], pair[0])) if n >= REPEATS],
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
            for name in ("hidden", "kept"):
                self._marks[name] = [rule for rule in self._marks[name] if rule[0] != key]
        else:
            self._marks["done"] = {ident: when for ident, when in self._marks["done"].items() if not ident.startswith(f"{key}:") or ident in idents}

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
            others = [dict(item) for name, one in self._state.items() if name not in self._pasted() for item in one.get("items", []) if _day(item) >= since]
            pairs, alone = _pair([dict(item) for item in recent], others, names)
            held = self._state.get(place.key) or {}
            was = next(((name, line) for name, line in held.get("lists", {}).items() if course_key(name) == course_key(course)), None)
            told = {"ok": True, "found": len(recent), "items": [{"title": one["title"], "due": one["due"], "day": one["day"], "state": one["state"]} for one in recent],
                    "matched": [{"title": one["title"], "name": names.get(other["source"], "")} for one, other in pairs],
                    "differ": [{"title": one["title"], "name": one["twin"]["name"], "due": one["twin"]["due"], "day": one["twin"]["day"]} for one in alone if one.get("twin")],
                    "left": left[: gradescope.MAX_LEFT], "unread": len(left), "old": len(found) - len(recent), "back": canvas.BACK_DAYS,
                    # Add them takes the place of the course's list before: said first, since a second course's list pasted under the
                    # first course's name took its place, its ticks with it.
                    "replaces": {"course": was[0], "when": was[1].get("when", ""), "count": was[1].get("count", 0)} if was else None}
            if not keep:
                return told
            now = moment(self._now())
            one = self._state.get(place.key) or {"way": next(way.key for way in place.ways if way.pasted), "values": {}, "since": now, "found": "", "checked": "", "error": "", "items": [], "lists": {}}
            one.setdefault("lists", {})
            # A course is one course however its spaces and capitals are written: its old list goes, by either spelling, and each
            # tick on it goes to the same thing on the new one, matched by its day and time and its name. Ids were made one way
            # by an earlier Noir and another now, and every tick went at the first paste after.
            old = [item for item in one["items"] if _same_course(item, {"course": course})]
            for gone in old:
                if gone["id"] in self._marks["done"] and gone["id"] not in {item["id"] for item in found}:
                    same = [item for item in found if item["due"] == gone["due"] and item["day"] == gone.get("day") and _related(_same_name(item["title"]), _same_name(gone["title"]))]
                    if len(same) == 1:
                        self._marks["done"].setdefault(same[0]["id"], self._marks["done"][gone["id"]])
            one["items"] = [item for item in one["items"] if not _same_course(item, {"course": course})] + [{**item, "pasted": now} for item in found]
            one["lists"] = {**{name: line for name, line in one["lists"].items() if course_key(name) != course_key(course)}, course: {"when": now, "count": len(recent), "of": of}}
            one["checked"], one["found"], one["error"] = now, canvas.count(len(one["items"]), "assignment", "assignments"), ""
            self._state[place.key] = one
            self._forget_marks(place.key, {item["id"] for item in one["items"]})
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
                    self._forget_marks(place.key, {item["id"] for item in one["items"]})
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
        given = {setting.slot: str((values or {}).get(setting.slot) or "").strip() for setting in chosen.settings}
        for setting in chosen.settings:
            if not given[setting.slot]:
                return {"ok": False, "why": NEEDED.format(label=setting.label)}
        if chosen.signs_in:
            return self._begin(place, chosen, given)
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
        if signing and signing.get("wait"):
            signing["wait"].close()

    def _begin(self, place: Connection, way, given: dict) -> dict:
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
            signing["wait"].close()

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
                self._state[key] = {"way": way.key, "values": {s.slot: signing["values"][s.slot] for s in way.settings if s.kind != SECRET},
                                    "since": moment(self._now()), "found": done["found"], "checked": "", "error": "", "items": []}
                self._held[key] = held
                self._signing.pop(key)
                self._write_file()
        self._say()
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
                return {"ok": True, "waiting": True, "open": signing["open"], "listing": self.listing()}
            one = self._state.get(place.key)
            way = place.way(one["way"]) if one else None
            if not way or not way.signs_in:
                return {"ok": False, "why": NOT_CONNECTED.format(name=place.name)}
            given = dict(one["values"])
            for setting in way.settings:
                if setting.kind == SECRET:
                    given[setting.slot] = self._keys.get(f"{place.key}:{setting.slot}")
        if any(not given.get(setting.slot) for setting in way.settings):
            return {"ok": False, "why": SECRET_GONE.format(name=place.name)}
        return self._begin(place, way, given)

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
            held.setdefault("kept", {})[slot] = value
            try:
                self._keys.set(f"{place.key}:{slot}", value)
            except Exception:
                pass

        return Reach(values=values, now=self._now(), door=self._stand_in(place), held=held, keep=keep)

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

    def _put_away(self, key: str, got: dict) -> Path:
        """What was fetched, as a file beside the settings. The same thing fetched again is the
        same file; nothing is ever written over."""
        from ..keeping import file_name

        folder = self._path.parent / FETCHED / key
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

    def check(self, key: str = "") -> dict:
        """Read every connected place again (or one). A place that can't be read keeps what
        was read before, with why this read failed."""
        with self._one_check:
            for name in [key] if key else list(self._state):
                self._read(name)
        return self.listing()

    def _read(self, key: str) -> None:
        place = CATALOG.get(key)
        with self._lock:
            one = self._state.get(key)
            if not place or not one:
                return
            way = place.way(one["way"])
            if not way.due or not place.read:
                return  # a place with no dates is asked only when the user asks: never on a timer
            values = dict(one["values"])
            for setting in way.settings:
                if setting.kind == SECRET:
                    values[setting.slot] = self._keys.get(f"{key}:{setting.slot}")
        gone = any(not values.get(setting.slot) for setting in way.settings)
        items, problem = None, SECRET_GONE.format(name=place.name) if gone else ""
        if not gone:
            try:  # the place is asked with nothing held, so a window is never kept waiting on it
                items = place.read(way.key, values, self._now(), self._stand_in(place))
            except ConnectionProblem as trouble:
                problem = str(trouble)
            except Exception:
                problem = NOT_UNDERSTOOD.format(name=place.name)
        with self._lock:
            now = self._state.get(key)
            if now is None or now.get("way") != way.key or now.get("since") != one.get("since"):
                return  # disconnected, or connected again another way, while it was read
            now["error"] = problem
            if items is not None:
                self._spread()  # before anything is forgotten: a row about to come apart keeps its tick on both
                now["items"], now["checked"] = items, moment(self._now())
                self._forget_marks(key, {item["id"] for item in items})  # a tick on something no longer listed has nothing to say
                self._spread()  # a thing the place now lists beside a ticked pasted one: the tick is the row's
            self._write_file()

    # ------------------------------------------------------------ while a window is open

    def watch(self, tell, every: float = CHECK_SECONDS) -> threading.Thread:
        """Read the places again every so often and tell the window what there is now."""
        self.hear(tell)

        def loop():
            while not self._stop.wait(every):
                try:
                    if self._state:
                        tell(self.check())
                except Exception:
                    pass  # one bad turn (a window that is closing) mustn't end the watching

        thread = threading.Thread(target=loop, name="noir-connections", daemon=True)
        thread.start()
        return thread

    def hear(self, tell) -> None:
        """Who is told what the connections hold when it changed with nobody asking: a sign-in that came back, or one that ran out."""
        self._tell = tell

    def stop(self) -> None:
        self._stop.set()
        for key in list(self._signing):
            self._end_wait(key)
