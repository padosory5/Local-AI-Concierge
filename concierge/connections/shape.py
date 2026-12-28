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

A way in can also end at the place's own sign-in page in a window Noir opens and watches
(`window`), for a place with no sign-in made for other programs: the password is typed on the
place's own page, and what Noir keeps is the sign-in that page then holds, never the
password. Such a way says first what it reads, what it never does and what the user should
know before choosing it (`Consent`), and nothing opens until they have agreed.
"""

from __future__ import annotations

import re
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

FIRST_YEAR, LAST_YEAR = 1990, 2100  # a date outside these was typed wrong: this computer can't even place most of them
MAX_TITLE = 200
MAX_COURSE = 80


class ConnectionProblem(Exception):
    """A connection that could not be made or read, with words for the user. The words
    never hold a secret: a token, or a link that is one."""


class SignedOut(ConnectionProblem):
    """The place no longer takes the sign-in it was given: the user must sign in there again."""


class NothingThere(ConnectionProblem):
    """The place answered, and has nothing to hand over for this one thing: a lecture with no captions
    yet, one that is gone, a folder this account isn't shown. Not trouble of the place's: asking again
    at once would hear the same."""


class TurnedAway(ConnectionProblem):
    """The place turned Noir away, or asked whether the visitor is a person. Nothing tries to get
    past that, and the place is not asked again until the user asks."""


@dataclass(frozen=True)
class Setting:
    slot: str
    label: str
    kind: str  # ADDRESS, SECRET or TEXT
    where: str = ""  # where the user finds it, in plain words
    placeholder: str = ""
    before: str = ""  # what must be made at the place before this can be filled in, in plain words
    copy: tuple[tuple[str, str], ...] = ()  # what to type there while making it: what the place calls each value, and the value
    usual: str = ""  # what it is for nearly everyone: filled in already, and used when nothing is typed


@dataclass(frozen=True)
class Consent:
    """What a way in says before anything opens, and what the user ticks to go on."""

    title: str
    told: tuple[tuple[str, str], ...]  # what stands before each line, and the line: true to the code that runs this way
    warning: str  # what the user should weigh before choosing it
    agree: str  # beside the box they tick
    go: str  # the button that then opens the place's own sign-in
    waiting: str  # said on the card while that window is open
    # What the yes covers can grow. `terms` is counted up when it does; a place agreed to before goes on as it was agreed, and its
    # card says what Noir can now also do (`grew`) beside one button (`grow`) that is the yes to that.
    terms: int = 1
    grew: str = ""
    grow: str = ""
    # `typed`: the wording from which on the yes covers what the user typed there as their own answers. 0 where it never does.
    # `quiet`: what grew is offered where it is about (the place's card, the page on how they write), and not on Home.
    typed: int = 0
    quiet: bool = False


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
    window: bool = False  # with `signs_in`: the place's own sign-in page is shown in a window Noir opens, not in the browser
    consent: Consent | None = None  # what is said, and agreed to, before this way opens anything
    news: bool = False  # whether what it lists for the first time is told as new
    # Nothing is typed and Noir reaches nothing: a helper in the user's own browser reads the place with the sign-in that browser has,
    # and hands what it read to Noir on this computer (concierge/browser). The way's `read` is handed that, as `Reach.handed`.
    helper: bool = False
    # The user signs in once, in a window of a browser that is Noir's own, and Noir then reads the place with that browser
    # by itself (concierge/browser/own.py). What it read is handed to the way's `read` as the helper's is.
    own: bool = False
    offer: str = ""  # how a page offers this way where another is connected: the start of one sentence, in the place's words
    title: str = ""  # what its form is called, where "Connect" and the place's name say too little

    @property
    def whole(self) -> bool:
        """Whether this way reads the place whole, through a browser: the user's with a helper in it, or one of Noir's own."""
        return self.helper or self.own


@dataclass(frozen=True)
class Gives:
    """What a place can hand a task to work from: one thing, when the user picks it."""

    what: str  # what one thing is, as it is said of something that was added
    listed: str  # what stands over the place's own list of them
    paste: str  # what stands over the box for one's link
    placeholder: str = ""
    # Where the place keeps its things in groups (a lecture site's folders), a course's can be kept up with: every one
    # in the groups the user chose is fetched, and the new ones as they come. `grouped`: what a group is called;
    # `follows`: what keeping up reads, said before the user agrees.
    grouped: str = ""
    follows: str = ""
    # Where a course's own group can be told by its name (`Connection.search`), every course of the term is kept up with on one
    # yes: `finds` is what that does, said before it, and `find` the button that is the yes for a place connected before it was asked.
    finds: str = ""
    find: str = ""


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
    handed: Any = None  # for a way read by the browser's helper: (what it last read of this place, the files it fetched), already on this computer
    apart: Callable = lambda course, term="": False  # whether a course, by its name and its term, is one the user hid: no file of it is asked for


@dataclass(frozen=True)
class Connection:
    key: str
    name: str
    about: str
    leaves: str  # what leaves this computer, and to where
    ways: tuple[Way, ...]
    beside: bool = False  # its things are also another place's: shown on that place's row when both list them
    # check(way, values, now, get) -> {"found": words, "values": what to keep}; read(way, values, now, get) -> items.
    # Both raise ConnectionProblem with words for the user.
    check: Callable = field(compare=False, repr=False, default=None)
    read: Callable = field(compare=False, repr=False, default=None)
    # practice(now) -> a stand-in for the internet that answers like the place, for a practice run.
    practice: Callable = field(compare=False, repr=False, default=None)
    # practice_holds(address) -> what a window signed in to the made-up place would hold (its cookies), for a practice run
    # of a way whose sign-in is on the place's own page. Only the place knows what its sign-in is called.
    practice_holds: Callable = field(compare=False, repr=False, default=None)
    # For a way that signs in: begin(way, values, state) -> {"values": what to keep, "open": the sign-in's
    # address, "port", "path": where on this computer the browser comes back to}, and
    # finish(way, code, reach) -> {"found": words, "secrets": what to keep for `holds`}.
    # For a way whose sign-in is in a window Noir opens: begin hands back "values" and "open" alone;
    # arrived(way, values, url) -> whether a page that window reached may be a signed-in one; and finish is
    # handed, in place of a code, the cookies the window holds for that page ([{"name", "value", "domain"}]),
    # raising SignedOut while they are no sign-in yet. Such a way's read(way, values, now, get, reach) is handed
    # the reach as well, and may hand back {"items", "courses"}: the place's own courses, each {"id", "name",
    # "full", "term"}.
    begin: Callable = field(compare=False, repr=False, default=None)
    finish: Callable = field(compare=False, repr=False, default=None)
    arrived: Callable = field(compare=False, repr=False, default=None)
    # What to put right at the place when a sign-in in the browser comes to nothing: said with every such trouble, as a place tells an app little of why.
    puts_right: str = ""
    # What it can hand a task: listed(way, reach) -> [{"id", "name", "when", "minutes"}], and
    # fetch(way, what, reach) -> {"name", "text", "ext", "words", "minutes"}, `what` being an id from that list or a link.
    gives: Gives | None = None
    listed: Callable = field(compare=False, repr=False, default=None)
    fetch: Callable = field(compare=False, repr=False, default=None)
    # groups(way, reach) -> the groups its things are kept in, as [{"id", "name", "count"}]
    # within(way, group id, reach) -> {"items": everything in one group, as `listed` gives them, "partly": True when only some could be listed}
    groups: Callable = field(compare=False, repr=False, default=None)
    within: Callable = field(compare=False, repr=False, default=None)
    # search(way, words, reach) -> the groups whose names hold those words, as [{"id", "name", "parent": the group it is in, "count": 0}]: how a course's own is found (finding.py)
    search: Callable = field(compare=False, repr=False, default=None)
    # How this place's own address is told among the links a school's courses hold, as a pattern a whole host must match, and the
    # hosts of that kind that are no school's: so a user is not asked for an address Noir has already read.
    site: str = ""
    not_site: str = ""
    # For a way that is pasted: paste(text, course, now, of) -> {"items", "left": names with no date}, raising
    # ConnectionProblem with words for the user. `of` is the place whose course it is, when another place names it.
    pastes: Pastes | None = None
    paste: Callable = field(compare=False, repr=False, default=None)
    # What one thing asks, as the place shows it and question by question: asks(way, ident, reach, whole) -> {"ok", "intro", "questions", ...},
    # and what was read of one course: course(way, name, reach, same, fits) -> {"ok", "syllabus", "groups", "work", ...}. Both read what is on this
    # computer already and ask the place nothing.
    asks: Callable = field(compare=False, repr=False, default=None)
    course: Callable = field(compare=False, repr=False, default=None)
    # What the user typed there as their own answers, of what was read already: typed(way, reach) -> [{"id", "title", "course", "when", "text", "asks"}].
    typed: Callable = field(compare=False, repr=False, default=None)
    # What each course says of using AI, of what was read already: rules(way, reach) -> what `canvas_whole.ai_rules` gives.
    rules: Callable = field(compare=False, repr=False, default=None)
    # What each course's syllabus says, paragraph by paragraph, of what was read already: syllabus(way, reach) -> what `canvas_whole.syllabus` gives.
    syllabus: Callable = field(compare=False, repr=False, default=None)
    # One thing for a task to work from, of what was read already: hand(way, ident, reach) -> {"text": as `fetch` gives it or nothing, "papers": its PDFs, each {"name", "path"}}.
    hand: Callable = field(compare=False, repr=False, default=None)
    # Handing in: how its pages take work ("typed" in a box, "file"), and for a place read whole, how one thing stands there, of what was read
    # already: hand_in(way, ident, reach) -> what `canvas_whole.hand_in` gives. Nothing is handed in by Noir, anywhere.
    hands: tuple[str, ...] = ()
    by_page: bool = False  # its hand-in asks which page of the file each question is on
    hand_in: Callable = field(compare=False, repr=False, default=None)
    # For a way read by the browser's helper: wants(way, reach) -> the files to ask the helper for after a reading, each {"site", "course", "file"};
    # same(ident) -> the id this way knows a thing by that another way in knew as `ident` ("" when it is no such thing);
    # practice_handed(now) -> a made-up reading and its files, for a practice run.
    wants: Callable = field(compare=False, repr=False, default=None)
    same: Callable = field(compare=False, repr=False, default=None)
    practice_handed: Callable = field(compare=False, repr=False, default=None)
    # For a place that hands out an assignment's own PDF with its list: paper(address, door) -> the file's bytes, raising ConnectionProblem.
    # The address comes from what the place's `read` hands back as "papers" ({"key", "mark", "name", "course", "url"}), is asked once and kept nowhere.
    # practice_paper(address) -> the place on this computer of a made-up one that ships with the app, for a practice run.
    paper: Callable = field(compare=False, repr=False, default=None)
    practice_paper: Callable = field(compare=False, repr=False, default=None)

    def way(self, key: str) -> Way | None:
        return next((one for one in self.ways if one.key == key), None)


def moment(when: datetime) -> str:
    """A moment as every item keeps it: in UTC, to the second."""
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


A_SCORE = re.compile(r"^\s*(-?\d{1,6}(?:\.\d{1,8})?)\s*/\s*(\d{1,6}(?:\.\d{1,8})?)\s*$")
A_STANDING = re.compile(r"^\d{1,3}(?:\.\d)?$")
MAX_GRADE = 12       # a letter grade as a course site writes one ("A-", "Pass", "Complete")
MAX_STANDINGS = 40
MAX_SCHEMES = 6  # the ways a syllabus lists to work one grade out


def score_text(text) -> str:
    """A score as a place shows it ("41.5 / 50.0"), tidied to "41.5 / 50". Nothing for anything that is not one,
    so what is kept as a score is only ever two numbers."""
    found = A_SCORE.match(str(text or ""))
    if not found:
        return ""
    plain = lambda number: f"{round(float(number), 2):g}" if "." in number else number  # noqa: E731  (to two decimals: a score a site worked out itself has many)
    return f"{plain(found.group(1))} / {plain(found.group(2))}"


# What a school writes on a course of a term that is over: "ARCHIVED: BIO 201 C", "[Archived] Stagecraft". Never a course whose own name begins
# with the word ("Archived Voices"): it is taken for a stamp only where the name sets it apart.
STAMPED = re.compile(r"^(?:\s*(?:\[\s*archived\s*\]|\(\s*archived\s*\)|archived\s*(?::|[-\u2013\u2014]\s))\s*)+|(?:\s*(?:\[\s*archived\s*\]|\(\s*archived\s*\)))+\s*$", re.IGNORECASE)


def own_name(name: str) -> str:
    """A course's name without the school's word that it is archived. Its term says that it is over, and under a new name a course the user
    had set something for would be another course here."""
    return STAMPED.sub("", name).strip() or name.strip()


def standing_lines(told) -> list[dict]:
    """Where the user stands in each course, as a place told it or as it was kept: [{"course", "score", "grade"}].
    `score` is a percentage to one decimal ("91.4"), `grade` the course's own letter; one of the two may be missing.
    Anything else, from a place or from a file changed by hand, is passed over."""
    lines = []
    for one in told if isinstance(told, list) else []:
        if not isinstance(one, dict) or not isinstance(one.get("course"), str) or not one["course"].strip():
            continue
        score = one.get("score") if isinstance(one.get("score"), str) and A_STANDING.match(one["score"]) else ""
        grade = " ".join(one["grade"].split())[:MAX_GRADE] if isinstance(one.get("grade"), str) else ""
        if score or grade:
            # `term`: the quarter the course is of, where the place says it. `sum`: the score is Noir's own sum of the scores the
            # place shows, because the place shows no total of its own, over `graded` things. `final`: the course is over.
            term = " ".join(one["term"].split())[:60] if isinstance(one.get("term"), str) else ""
            graded = one.get("graded") if isinstance(one.get("graded"), int) and not isinstance(one.get("graded"), bool) and 0 < one["graded"] < 10_000 else 0
            lines.append({"course": " ".join(one["course"].split())[:MAX_COURSE], "score": score, "grade": grade, **({"term": term} if term else {}),
                          **({"sum": True, "graded": graded} if one.get("sum") is True and score and graded else {}), **({"final": True} if one.get("final") is True else {})})
    return lines[:MAX_STANDINGS]


MAX_MAKEUP = 60      # courses
MAX_GROUPS = 40


def makeup_lines(told) -> list[dict]:
    """How each course makes up its grade, as a place told it or as it was kept: whether the site weighs its parts, each
    part with its weight, its drop rules and the work it leaves out, and the parts a syllabus lists with their shares.
    Anything else, from a place or from a file changed by hand, is passed over: it mustn't stop a listing."""
    words = lambda value, most=MAX_COURSE: " ".join(value.split())[:most] if isinstance(value, str) else ""  # noqa: E731
    number = lambda value: float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1000 else 0.0  # noqa: E731
    count = lambda value: value if isinstance(value, int) and not isinstance(value, bool) and 0 < value < 50 else 0  # noqa: E731
    ids = lambda value: [one for one in value if isinstance(one, str) and len(one) < 80][:400] if isinstance(value, list) else []  # noqa: E731
    lines = []
    for one in told if isinstance(told, list) else []:
        if not isinstance(one, dict) or not words(one.get("course")):
            continue
        groups = []
        for group in one.get("groups") if isinstance(one.get("groups"), list) else []:
            if isinstance(group, dict) and words(group.get("name")):
                rules = group.get("rules") if isinstance(group.get("rules"), dict) else {}
                groups.append({"name": words(group["name"]), "weight": number(group.get("weight")),
                               "rules": {"drop_lowest": count(rules.get("drop_lowest")), "drop_highest": count(rules.get("drop_highest")), "never_drop": ids(rules.get("never_drop"))}, "out": ids(group.get("out"))})
        def parts_of(told) -> list[dict]:
            parts = []
            for part in told if isinstance(told, list) else []:
                if isinstance(part, dict) and words(part.get("name"), 80) and isinstance(part.get("weight"), str) and re.fullmatch(r"\d{1,3}(?:\.\d{1,2})?", part["weight"]):
                    # What a part says of which of its scores count: the lowest dropped, or only the best or worst of them.
                    extras = {}
                    if part.get("pick") in ("best", "worst") and count(part.get("count")) and words(part.get("of"), 80):
                        extras.update(pick=part["pick"], count=min(part["count"], 60), of=words(part["of"], 80))
                    if count(part.get("drop")):
                        extras["drop"] = min(part["drop"], 20)
                    parts.append({"name": words(part["name"], 80), "weight": part["weight"], **extras})
            return parts[:16]

        # Every way the syllabus lists to work the grade out, where it lists more than one, and whether the higher counts.
        schemes = [{"name": words(scheme.get("name"), 80) or f"Scheme {at}", "parts": parts_of(scheme.get("parts"))}
                   for at, scheme in enumerate(one.get("schemes") if isinstance(one.get("schemes"), list) else [], 1) if isinstance(scheme, dict) and parts_of(scheme.get("parts"))][:MAX_SCHEMES]
        lines.append({"course": words(one["course"]), "weighted": one.get("weighted") is True, "groups": groups[:MAX_GROUPS], "shares": parts_of(one.get("shares")), "from": words(one.get("from"), 200),
                      **({"term": words(one.get("term"), 60)} if words(one.get("term"), 60) else {}),
                      **({"schemes": schemes, "rule": "best" if one.get("rule") == "best" else ""} if len(schemes) > 1 else {})})
    return lines[:MAX_MAKEUP]


A_DAY_IN = re.compile(r"(?<!\d)(20\d{2})[-_.](\d{1,2})[-_.](\d{1,2})(?!\d)")


def own_day(name: str, at: str) -> str:
    """When a recording was, by the day in its own name where that is within a few days of what its place says ("BIO 201 - 2026-12-11").
    One real place gave every lecture of a course the day after it was held, and gives its own clock's hour as if it were another zone's
    (27 December 2026). `at`: a moment, or a day, or ""; handed back as the same kind of thing."""
    found = A_DAY_IN.search(name if isinstance(name, str) else "")
    if not found or not at:
        return at
    try:
        said = date(int(found[1]), int(found[2]), int(found[3]))
        if len(at) == 10:
            return said.isoformat() if abs((date.fromisoformat(at) - said).days) <= 3 else at
        then = datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone()
        if then.date() == said or abs((then.date() - said).days) > 3:
            return at
        return moment(datetime(said.year, said.month, said.day, then.hour, then.minute, then.second).astimezone())
    except (ValueError, OverflowError, OSError):
        return at


def item(source: str, ident: str, title: str, due: datetime | date | None, *, course: str = "", kind: str = "", link: str = "", state: str = NOTHING, ref: str = "", graded: bool = False,
         score: str = "", term: str = "", group: str = "", nothing: bool = False, bare: bool = False) -> dict:
    """One thing a place lists. `due` is a moment, or a day when the place gave no time
    (`day` is then true and the day is the user's own, whatever the time zone), or nothing
    for a thing the place lists with no date (`due` is then ""): such a thing is kept apart
    from what is due and never put on that list. `ref`, only where the place can hand a task
    more of this thing, is what its `fetch` is asked with. `graded`: the place says a grade
    was posted for it, and `score` the score it shows beside it, as two numbers ("18 / 20").
    Until 22 December 2026 no score was kept; the user then said Noir may read their scores.
    `term`: the quarter or semester its course is of, by the place's own name for it. `group`: the place's own name
    for the part of the grade it is in ("Exams"). `nothing`: the place says nothing is handed in for it there (an
    exam's score, a line in the gradebook), which is how an exam's grade is told from work to hand in. `bare`: its place
    says nothing of what it asks, only its name and date, so there is nothing there to draft from."""
    score = score_text(score) if graded else ""
    whole_day = due is not None and not isinstance(due, datetime)
    return {
        "id": f"{source}:{ident}", "source": source,
        "title": " ".join(str(title or "").split())[:MAX_TITLE] or "(no title)",
        "course": " ".join(str(course or "").split())[:MAX_COURSE],
        "due": "" if due is None else due.isoformat() if whole_day else moment(due), "day": whole_day,
        "kind": str(kind or ""), "link": str(link or ""), "state": state if state in STATES else NOTHING,
        **({"ref": str(ref)} if ref else {}), **({"graded": True} if graded else {}), **({"score": score} if score else {}),
        **({"term": " ".join(str(term).split())[:60]} if term else {}), **({"group": " ".join(str(group).split())[:MAX_COURSE]} if group else {}), **({"nothing": True} if nothing else {}), **({"bare": True} if bare else {}),
    }
