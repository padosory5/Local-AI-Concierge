"""What a connection is made of, and the one shape everything due comes in.

A connection is how Noir reaches a place outside itself that holds the user's work: a
school's course site first. It is declared as data, the way an agent's parts are
(agents/parts.py): its ways in, each with the settings it must be told, where the user
finds each one, what that way lets Noir read and what leaves the computer for it. The page
draws its set-up from the declaration, so nothing about any one place is written into a
screen, and a place is added by adding a declaration and the code that reads it.

Whatever the place, what is due comes out in one shape (`item`), so the code that sorts
and shows it knows nothing of where it came from.

A place can also hand a task something to work from, one thing at a time and only when the
user picks it (`Gives`): a lecture's captions, from the site a school keeps its recordings
on. And a way in may end at the place's own sign-in, in the user's browser (`signs_in`):
Noir is then told only that it worked, and never sees a password. And a place Noir has no
allowed way to reach can still be read from what the user copies off its page and pastes
(`pasted`, `Pastes`): nothing is reached, and the list is as it was when it was copied.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any, Callable

# The kinds of setting a way in can ask for. A secret is never kept in a file and never
# handed back to a page: it goes to the computer's password store and stays there. Plain
# text is what the place gave the user that is no secret and no address (the name it knows
# an app by): kept with the settings, and shown again as it was typed.
ADDRESS = "address"
SECRET = "secret"
TEXT = "text"
SETTING_KINDS = (ADDRESS, SECRET, TEXT)

# Where a thing to hand in stands, as the place itself reports it.
HANDED_IN = "handed_in"
NOT_HANDED_IN = "not_handed_in"
MISSING = "missing"
EXCUSED = "excused"
DONE = "done"  # ticked off by the user at the place, with nothing to hand in
NOTHING = ""  # nothing to hand in (a date in the calendar), or a way in that can't tell
STATES = (HANDED_IN, NOT_HANDED_IN, MISSING, EXCUSED, DONE, NOTHING)

MAX_TITLE = 200
MAX_COURSE = 80


class ConnectionProblem(Exception):
    """A connection that could not be made or read, with words for the user. The words
    never hold a secret: a token, or a link that is one."""


class SignedOut(ConnectionProblem):
    """The place no longer takes the sign-in it was given: the user must sign in there again."""


@dataclass(frozen=True)
class Setting:
    slot: str
    label: str
    kind: str  # ADDRESS, SECRET or TEXT
    where: str = ""  # where the user finds it, in plain words
    placeholder: str = ""
    before: str = ""  # what must be made at the place before this can be filled in, in plain words
    copy: tuple[tuple[str, str], ...] = ()  # what to type there while making it: what the place calls each value, and the value


@dataclass(frozen=True)
class Way:
    """One way in to a place: what it must be told, and what it then lets Noir read."""

    key: str
    label: str
    about: str
    reads: str  # true to the code that reads this way: nothing it doesn't fetch
    settings: tuple[Setting, ...]
    states: bool = False  # whether it can tell what was handed in
    note: str = ""  # a limit of this way, said before it is chosen
    due: bool = True  # whether it reads things with a date; a way that doesn't is never read on a timer
    signs_in: bool = False  # after the settings, the user signs in at the place itself, in their own browser
    holds: tuple[str, ...] = ()  # secrets Noir keeps for this way that nobody types: what the sign-in gave it
    gives: bool = True  # whether, connected this way, the place can hand a task what its declaration `gives`
    pasted: bool = False  # nothing is reached: the user pastes a list copied from the place's own page, one course at a time


@dataclass(frozen=True)
class Gives:
    """What a place can hand a task to work from: one thing, when the user picks it."""

    what: str  # what one thing is, as it is said of something that was added
    listed: str  # what stands over the place's own list of them
    paste: str  # what stands over the box for one's link
    placeholder: str = ""


@dataclass(frozen=True)
class Pastes:
    """What a place read from a pasted list asks the user for, in plain words."""

    what: str  # what one pasted list is
    how: str  # where on the place's own page to copy it from
    placeholder: str = ""
    stale: str = ""  # that a pasted list doesn't change by itself


@dataclass
class Reach:
    """What a place's code is handed to reach it once the user has signed in there."""

    values: dict  # the settings as kept, with the secrets from the password store
    now: datetime
    door: Any = None  # a stand-in for the internet; None is the internet itself
    held: dict = field(default_factory=dict)  # in memory only, while the app runs: a pass that runs out within the hour
    keep: Callable = lambda slot, value: None  # a secret the place changed, to the password store


@dataclass(frozen=True)
class Connection:
    key: str
    name: str
    about: str
    leaves: str  # what leaves this computer, and to where
    ways: tuple[Way, ...]
    # check(way, values, now, get) -> {"found": words, "values": what to keep}; read(way, values, now, get) -> items.
    # Both raise ConnectionProblem with words for the user.
    check: Callable = field(compare=False, repr=False, default=None)
    read: Callable = field(compare=False, repr=False, default=None)
    # practice(now) -> a stand-in for the internet that answers like the place, for a practice run.
    practice: Callable = field(compare=False, repr=False, default=None)
    # For a way that signs in: begin(way, values, state) -> {"values": what to keep, "open": the sign-in's
    # address, "port", "path": where on this computer the browser comes back to}, and
    # finish(way, code, reach) -> {"found": words, "secrets": what to keep for `holds`}.
    begin: Callable = field(compare=False, repr=False, default=None)
    finish: Callable = field(compare=False, repr=False, default=None)
    # What it can hand a task: listed(way, reach) -> [{"id", "name", "when", "minutes"}], and
    # fetch(way, what, reach) -> {"name", "text", "ext", "words", "minutes"}, `what` being an id from that list or a link.
    gives: Gives | None = None
    listed: Callable = field(compare=False, repr=False, default=None)
    fetch: Callable = field(compare=False, repr=False, default=None)
    # For a way that is pasted: paste(text, course, now, of) -> {"items", "left": names with no date}, raising
    # ConnectionProblem with words for the user. `of` is the place whose course it is, when another place names it.
    pastes: Pastes | None = None
    paste: Callable = field(compare=False, repr=False, default=None)

    def way(self, key: str) -> Way | None:
        return next((one for one in self.ways if one.key == key), None)


def moment(when: datetime) -> str:
    """A moment as every item keeps it: in UTC, to the second."""
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def item(source: str, ident: str, title: str, due: datetime | date, *, course: str = "", kind: str = "", link: str = "", state: str = NOTHING, ref: str = "") -> dict:
    """One thing with a date. `due` is a moment, or a day when the place gave no time
    (`day` is then true and the day is the user's own, whatever the time zone). `ref`, only
    where the place can hand a task more of this thing, is what its `fetch` is asked with."""
    whole_day = not isinstance(due, datetime)
    return {
        "id": f"{source}:{ident}", "source": source,
        "title": " ".join(str(title or "").split())[:MAX_TITLE] or "(no title)",
        "course": " ".join(str(course or "").split())[:MAX_COURSE],
        "due": due.isoformat() if whole_day else moment(due), "day": whole_day,
        "kind": str(kind or ""), "link": str(link or ""), "state": state if state in STATES else NOTHING,
        **({"ref": str(ref)} if ref else {}),
    }
