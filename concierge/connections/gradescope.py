"""Gradescope, where some instructors post their assignments: checked for the user once they
have signed in there, or read from a list they paste. The choice is theirs.

Looked into on 20 December 2026 (evals/school/step-5): Gradescope gives students no API, no
calendar link and no export, and its Terms of Use forbid "accessing any content on the
Service through any technology or means other than those provided or authorized by the
Service" and scraping. So neither way in is one Gradescope offers.

Pasted (`PASTE`) reaches nothing: the student opens a course in Gradescope, selects its list
of assignments, copies it and pastes it into Noir, and `read_list` reads that text. It was
the only way until 21 December 2026, when the user found it too much work for what it is
for: "the purpose of it is to make people check the stuffs that they forgot".

Checked for them (`CHECK`) is what they then chose, shown the terms first. They sign in on
Gradescope's own page, in a window Noir opens: the password is typed there and never
reaches Noir, which keeps only the sign-in that page then holds (its cookies, Gradescope's
own and no tracker's), in the computer's password store. With it, code asks for the list of
courses and each course's own page, and reads each assignment's name, its due date and
whether it was handed in, and the score its row shows once it is graded (kept since
22 December 2026, when the user said Noir may read their scores). No assignment and no
submission is opened, every request is a GET, and the sign-in goes to Gradescope's own
address and nowhere else. The check says what it is (`USER_AGENT`) and never passes for a
browser. A page that turns it away, or asks whether the visitor is a person, ends the check
and is said; nothing tries to get past it. The terms are said before anything opens
(`CONSENT`), and nothing opens until the user has agreed.

An assignment's own questions come from the PDF its instructor attached (24 December 2026; the
user, the day before: "it will click into those assignments and download pdf file of questions
... and display it on Noir"). Nothing is clicked into for it. The course's page Noir reads
already carries that PDF's address, on the button a student hands the work in with
(`data-template-url`, seen in the open source of bruglet/gradescope-mcp), and older pages in the
dialog that button opens. Opening an assignment instead would leave marks: a timed one starts
its clock, and a graded one shows the instructor that it was viewed (Gradescope's own guide, the
"Viewed" column). The address is in Gradescope's file store, holds its own pass and runs out
within hours, so the file is fetched in the same check, with no sign-in sent along, and the
address is kept nowhere (`paper`). Many instructors attach none, and then there is nothing here to
bring; work done in Gradescope's own online form has its questions inside the assignment, which
Noir doesn't open. All of this only after the user's yes to it (`CONSENT.terms`).

How Gradescope's pages are built was never seen with an account. It is taken from the open
source of a library that reads them (nyuoss/gradescope-api, read 21 December 2026): the
courses are links to /courses/<number> under a term's heading, each with its short name and
its full name; a course's page has a row for each assignment, the name in the row's
heading, then its status ("No Submission", "Submitted", a score), then its release and due
dates as moments in the markup. Where a row has no such moment its words are read as a
pasted row's are. A page that is none of this is said to be so, and nothing is guessed.

What follows is about the pasted list.

What a copied list looks like was never seen (Gradescope's help pages refused every
automated read), so the reader asks little of it. Each assignment's page row shows its name,
its status ("No Submission", "Submitted", a score), and its release, due and late due dates,
the dates written like "Jan 17 at 11:59PM". The text is taken a line and a cell at a time: a
date belongs to the name before it, a status word or a score says where it stands, and
anything else starts a new assignment. A date labelled "Released" or "Late" is that one; of
dates with no label, one is the due date, two are the release and the due date, three add
the late due date. A date written in a name ("Reading quiz - Dec 21", "Midterm 1 (Oct 15)")
is part of the name when the cells after it give its dates: read as one, it made the release
the due date. A cell that is only a date or a number ("Dec 17", "12/15") is a name when a
status follows it and the assignment before it has its own: daily quizzes are named so, and
each was read as a date of the one before, which took its status. A name with no due date is
left out and counted. Code reads everything: no model sees the paste.

A pasted list is as it was when it was copied: it doesn't change by itself, and where each
assignment stood is where it stood then. The user pastes it again when work is added.
Times are read as this computer's own, Gradescope's being the school's.
"""

from __future__ import annotations

import json
import re
import time
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

from . import terms
from .shape import ADDRESS, HANDED_IN, MAX_COURSE, MAX_TITLE, NOT_HANDED_IN, NOTHING, Connection, ConnectionProblem, Consent, Pastes, Reach, Setting, SignedOut, TurnedAway, Way, item, score_text

KEY = "gradescope"
PASTE = "paste"
CHECK = "check"
SITE = "https://www.gradescope.com"
SITES = ("gradescope.com", "gradescope.ca", "gradescope.com.au", "gradescope.eu")  # Gradescope's own, by region; no other site is signed in to
LOOPBACK = "127.0.0.1"  # a stand-in on this computer, the one address taken without https
TIMEOUT = 20  # seconds for one page
HOPS = 3  # redirects followed for one page, all of them at Gradescope's own address
TERMS_READ = 2  # the newest terms whose courses are read: at a term's end, the one finishing and the one starting
MAX_COURSES = 12  # read at one check: each is one page
MAX_PAGE_CHARS = 3_000_000
MAX_SESSION_CHARS = 12_000  # the sign-in as kept; a real one is a fraction of this
PAUSE_SECONDS = 0.5  # between two pages, so a check is never a burst
USER_AGENT = "NoirAgents (a student's own assignment check)"  # what it is: never a browser's name
SIGN_IN_PATHS = ("/login", "/logout", "/auth", "/saml", "/sso", "/users", "/reset_password", "/password")
HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*")  # a site's name as every reader of an address takes it: letters, digits, hyphens and dots
# The sign-in, as Gradescope's own pages set it. Only these are ever tried, kept or sent: never a tracker's cookie, and
# never one that says a check for a person was passed, which would be getting past that check. By its name nobody can
# tell such a cookie from a part of the sign-in (a "session", a "token"), so no other name is tried at all: a try with
# every cookie named like one sent trackers' along, and one more that a web firewall sets once its check is passed.
SIGN_IN_COOKIES = ("_gradescope_session", "signed_token", "remember_me")
COOKIE_VALUE = re.compile(r"[\x21\x23-\x2b\x2d-\x3a\x3c-\x5b\x5d-\x7e]{1,8000}")  # what a header can carry: no space, quote, comma, semicolon or backslash
TERM = re.compile(r"\b(winter|spring|summer|fall|autumn)\b\D*(\d{4})", re.IGNORECASE)
SEASONS = {"winter": 0, "spring": 1, "summer": 2, "fall": 3, "autumn": 3}
COURSE_LINK = re.compile(r"(?:https?://[^/]+)?/courses/(\d{1,12})/?")
COUNTED = re.compile(r"(\d{1,4})\b")
LIST_ID = "assignments-student-table"  # the course's own list of assignments, as its page names it
SUBMISSION_LINK = re.compile(r"/courses/\d+/assignments/\d+/submissions/\d+")
STAMP = re.compile(r"\s*(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?\s*(Z|UTC|GMT|[+-]\d{2}:?\d{2})?\s*", re.IGNORECASE)
SCORE_IN = re.compile(r"(?<![\d.])-?\d+(?:\.\d+)?\s*/\s*\d+(?:\.\d+)?(?![\d.])")
# A PDF an instructor attached, in Gradescope's own file store: only there, and only the kind of address it keeps uploads at.
STORE_HOST = re.compile(r"[a-z0-9-]*gradescope[a-z0-9-]*\.s3(?:[.-][a-z0-9-]+)*\.amazonaws\.com")
UPLOAD = re.compile(r"/uploads/[A-Za-z0-9_-]+/file/(\d{1,18})/([^/]{1,300}\.pdf)", re.IGNORECASE)
MAX_PAPER_BYTES = 40_000_000
PAPER_TIMEOUT = 60  # seconds for one file
PERSON_CHECKS = ("captcha", "verify you are human", "verify you are a human", "are you a robot", "just a moment", "cf-challenge", "challenge-platform", "unusual traffic")
MAX_PASTE_CHARS = 200_000  # one course's list is a few thousand at most
MAX_ITEMS = 200  # of one course
MAX_LEFT = 5  # names with no due date, said by name in the preview
MAX_YEARS = 5  # a date further than this from today is no due date: 1969 or 9999 is a typing slip, and can't be put on a calendar

MONTHS = {name: number for number, names in enumerate((("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"), ("may",),
                                                       ("jun", "june"), ("jul", "july"), ("aug", "august"), ("sep", "sept", "september"),
                                                       ("oct", "october"), ("nov", "november"), ("dec", "december")), start=1) for name in names}
_MONTH = "|".join(sorted(MONTHS, key=len, reverse=True))
# "Jan 17 at 11:59PM", "January 17, 2027 at 11:59 PM", "Jan 17 23:59", "Jan 17"; "17 Jan 2027 11:59 PM"; "2027-01-17 23:59:00 -0800".
_TIME = r"(?:\s*(?:,|at|@)?\s*(?P<h>\d{1,2}):(?P<m>\d{2})(?::\d{2})?\s*(?P<ap>[ap]\.?m\.?)?)?"
DATES = re.compile(
    r"(?P<label>(?:late\s+due(?:\s+date)?|released?|release\s+date|due(?:\s+date)?)\s*:?\s*)?"
    # A month begins a word; or comes straight after a time ("12:00AMJan 8", "9:00 AMDec 22"); or, written with a capital, straight
    # after a small letter, where cells ran together ("No SubmissionDec 15", "DueJan 8"): "Grammar 3" holds no March, and nor does "GRAMMAR 3".
    r"(?:(?:(?<![a-z])|(?<=\d[ap]m)|(?<=\d\s[ap]m)|(?-i:(?<=[a-z])(?=[A-Z])))(?P<mon>" + _MONTH + r")\.?\s+(?P<day>\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(?P<year>\d{4}))?"
    r"|(?P<day2>\d{1,2})\s+(?P<mon2>" + _MONTH + r")\.?(?:,?\s+(?P<year2>\d{4}))?"
    r"|(?P<iy>\d{4})-(?P<im>\d{2})-(?P<id>\d{2}))" + _TIME + r"(?:\s*[+-]\d{4})?"
    # Where it ends: anything but a letter or a digit, or the next date or label run straight on, as a page's cells can be
    # copied with nothing between them ("11:59PMLate Due Date: ...").
    r"(?=[^a-z0-9]|$|(?:" + _MONTH + r"|late|due|release))",
    re.IGNORECASE)
SCORE = re.compile(r"^-?\d+(?:\.\d+)?\s*/\s*\d+(?:\.\d+)?$")
NOT_SUBMITTED = ("no submission", "not submitted")
SUBMITTED = ("submitted", "graded", "late submission", "submission received")
NOT_NAMES = {"name", "status", "released", "release date", "due", "due date", "late due date", "submit", "resubmit", "view", "late",
             "assignments", "assignment", "your assignments", "date", "dates", "points", "score"}

ABOUT = "Assignments your instructors post on Gradescope: checked for you once you sign in there, or read from a list you paste."
LEAVES = "Checked for you: Noir asks Gradescope for your course pages, with the sign-in you made on its own page. A pasted list: nothing, Noir reads only what you paste."
NOT_AN_ADDRESS = "That isn't one of Gradescope's addresses. It is https://www.gradescope.com for most schools; some use another, such as https://www.gradescope.ca."
NOT_SECURE = "Noir only signs in to Gradescope over https."
UNREACHED = "Noir couldn't reach {host}. Check the internet connection. Noir will try again later."
TOO_SLOW = "{host} took too long to answer. Noir will try again later."
SIGN_IN_AGAIN = "Gradescope no longer takes the sign-in Noir kept, so it needs you to sign in again."
TURNED_AWAY = ("Gradescope turned Noir's check away. It may be asking to prove you're human, and Noir doesn't try to get past that, so it has stopped checking. "
               "Look at Gradescope yourself for now. Check now tries once more, and pasting a list still works.")
BUSY = "Gradescope is answering too many requests right now. Noir will try again later."
TROUBLED = "Gradescope is having trouble right now ({code}). Noir will try again later."
MOVED = "Gradescope sent Noir's check to another site ({to}), and Noir didn't follow it there."
NOT_AS_EXPECTED = ("Gradescope's page didn't look the way Noir reads it, so nothing was read from it. Gradescope may have changed its pages: "
                   "look at it yourself for now, or paste a list instead.")
TOO_BIG = "Gradescope's sign-in was larger than Noir can keep. Nothing was kept."
NO_COURSES = ("Gradescope's page listed no course you are a student in, so nothing was read. If you are in one, the page may have changed, "
              "or Gradescope may be asking you something first: look at it yourself for now.")
NO_PAPER = "Gradescope's file store didn't hand over the PDF ({why})."
NOTHING_DATED = "Noir couldn't find an assignment with a due date in that. Open the course in Gradescope, select its list of assignments from the first name to the last date, copy it, and paste it here."
TOO_LONG = "That is far longer than one course's list. Paste one course's list at a time."
PASTES = Pastes(
    what="a course's list",
    how="Open the course in Gradescope, select its list of assignments from the first name to the last date, copy it, and paste it here.",
    placeholder="Paste the course's assignment list",
    stale="A pasted list doesn't update itself. Paste it again when your instructor adds work.",
)


def _hour(hour: int, half: str) -> int:
    half = (half or "").lower().replace(".", "")
    if half == "pm" and hour < 12:
        return hour + 12
    if half == "am" and hour == 12:
        return 0
    return hour


def _nearest(month: int, day: int, now: datetime) -> date | None:
    """A day written with no year: the one nearest today, so a list copied in December finds January's work in the new year."""
    here = now.astimezone().date()
    best = None
    for year in (here.year - 1, here.year, here.year + 1):
        try:
            one = date(year, month, day)
        except ValueError:
            continue
        if best is None or abs((one - here).days) < abs((best - here).days):
            best = one
    return best


def _date(found: re.Match, now: datetime) -> datetime | date | None:
    try:
        if found.group("iy"):
            day = date(int(found.group("iy")), int(found.group("im")), int(found.group("id")))
        else:
            month = MONTHS[(found.group("mon") or found.group("mon2")).lower().rstrip(".")]
            number, year = int(found.group("day") or found.group("day2")), found.group("year") or found.group("year2")
            day = date(int(year), month, number) if year else _nearest(month, number, now)
        if day is None or abs(day.year - now.astimezone().year) > MAX_YEARS:
            return None
        if found.group("h") is None:
            return day
        hour, minute = _hour(int(found.group("h")), found.group("ap")), int(found.group("m"))
        if hour > 23 or minute > 59:
            return None
        return datetime(day.year, day.month, day.day, hour, minute).astimezone()  # this computer's own time
    except (ValueError, KeyError):
        return None


def _kind_of(label: str) -> str:
    label = (label or "").lower()
    return "late" if "late" in label else "release" if "releas" in label else "due" if "due" in label else ""


def _cells(text: str) -> list[str]:
    """The paste a line and a cell at a time, as a browser copies a table: cells by tabs, rows by lines."""
    return [cell for line in str(text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n") for cell in (part.strip() for part in line.split("\t")) if cell]


def _state(cell: str) -> str | None:
    low = " ".join(cell.lower().split())
    if low in NOT_SUBMITTED:
        return NOT_HANDED_IN
    if low in SUBMITTED or SCORE.match(low):
        return HANDED_IN
    return None


def _ident(title: str) -> str:
    """A name as an id, in any script: kept only to ASCII, two Korean courses were both "untitled" and shared their ticks.
    A letter's marks stay with it (Hindi's vowel signs, an accent typed apart), so "कि" and "का" are two names."""
    kept = (ch if ch.isalnum() or unicodedata.category(ch).startswith("M") else " " for ch in unicodedata.normalize("NFC", title).casefold())
    return " ".join("".join(kept).split()) or "untitled"


def course_part(course: str) -> str:
    """A course as the first part of an id, by the rule that says when two names are one course (`course_key`): its spaces and
    capitals set aside, so Paste again under another place's "BIO201" keeps the ids, and the ticks, of "BIO 201"; its
    punctuation kept, so "Intro to C" and "Intro to C++" are two courses' things."""
    return "".join(unicodedata.normalize("NFC", str(course or "")).lower().split()) or "untitled"


def _day_of(due: datetime | date) -> str:
    return due.astimezone().date().isoformat() if isinstance(due, datetime) else due.isoformat()


def read_list(text: str, course: str, now: datetime, of: str = "") -> dict:
    """A pasted list as items of one course: {"items", "left": names with no due date}. `of` is
    the place whose course this is, when the user chose one another place already names.
    A date with no year is the nearest one's at every paste. Kept from the list pasted before, a
    wrong first guess stayed for good: a year-long course's April project, first read as last
    April's, was never listed (the third review of step 5, 21 December 2026)."""
    text = str(text or "")
    if len(text) > MAX_PASTE_CHARS:
        raise ConnectionProblem(TOO_LONG)
    rows: list[dict] = []
    read = []
    for cell in _cells(text):
        dates = [(_kind_of(found.group("label")), when) for found in DATES.finditer(cell) if (when := _date(found, now)) is not None]
        rest = " ".join(DATES.sub(" ", cell).split()).strip(" ,;:-·|")
        read.append((cell, dates, rest, _state(rest) if rest else None))

    def status(at: int) -> bool:  # a status, and not a name like "12/15" that looks like a score and has its own status after it
        return at < len(read) and read[at][3] is not None and not (SCORE.match(" ".join(read[at][2].lower().split())) and at + 1 < len(read) and read[at + 1][3] is not None)
    for at, (cell, dates, rest, state) in enumerate(read):
        # Only a date or a number ("Dec 17", "12/15", "1.2") is a name when a status follows it and the assignment before has its
        # own: daily quizzes are named so. Before, each was a date of the one before, or "12/15" its score, and it took that status.
        named = status(at + 1) and (not rows or rows[-1]["state"] != NOTHING)
        if state is not None and not (named and SCORE.match(" ".join(rest.lower().split()))):  # where the assignment before it stands
            if rows:
                rows[-1]["state"] = state
                rows[-1]["dates"] += dates
            continue
        heading = re.sub(r"\s*\([^()]*\)$", "", rest.lower()).rstrip(":")  # "Due (PST)" is the due column's heading
        if not rest or heading in NOT_NAMES or re.fullmatch(r"[\d\s.,:/()-]*", rest):
            if heading in NOT_NAMES or not named:  # a date, a heading or a number: the assignment before it goes on
                if rows:
                    rows[-1]["dates"] += dates
                continue
            rest = rest or " ".join(cell.split())
        rows.append({"title": rest, "cell": cell, "own": dates, "dates": [], "state": NOTHING})  # a name: a new assignment
    dated, left = [], []
    for one in rows:
        # The dates in a name's own cell are its name's, unless nothing after it gave any: then the cells ran together.
        if one["dates"] or not one["own"]:
            title, dates = " ".join(one["cell"].split()) if one["own"] else one["title"], one["dates"]
        else:
            title, dates = " ".join(re.sub(r"\(\s*\)|\[\s*\]", " ", one["title"]).split()).strip(" ,;:-·|") or one["title"], one["own"]
        due = _due_of(dates)
        if due is None:
            left.append(title)
            continue
        dated.append((title, due, one["state"]))
    items = _as_items(course, dated, of)
    if not items:
        raise ConnectionProblem(NOTHING_DATED)
    return {"items": items, "left": left}


def _due_of(dates: list) -> datetime | date | None:
    """Which of a row's dates is the due date: the one labelled so; else of two or more the second, the first being the release."""
    named = {kind: when for kind, when in reversed(dates) if kind}
    plain = [when for kind, when in dates if not kind]
    due = named.get("due") or (plain[1] if len(plain) >= 2 else plain[0] if plain else None)
    if "due" not in named and "release" in named and plain:
        due = plain[0]  # the release was labelled, so the first unlabelled date is the due date
    return due


def _as_loose(course: str, undated: list, link: str = "", more: dict | None = None, nothing: bool = False) -> list[dict]:
    """One course's things with no date, as things kept apart from what is due: [(name, state, whether graded)], the
    last being the score where the row shows one. Each is known by its course and its name, and a second of one name by
    its place among them."""
    items, seen = [], Counter()
    for title, state, graded in undated:
        ident = f"{course_part(course)}:{_ident(title)}:nodate"
        seen[ident] += 1
        if seen[ident] > 1:
            ident += f":{seen[ident]}"
        # `nothing`: a thing its place lists with no date is one the instructor put up (an exam's scans, a roll call): nothing is handed in for it.
        items.append({**item(KEY, ident, title, None, course=course, kind="assignment", state=state, link=link, graded=bool(graded), score=graded if isinstance(graded, str) else "", nothing=nothing),
                      **(more or {})})
    return items


def _as_items(course: str, dated: list, of: str = "", link: str = "", more: dict | None = None, scored: list | None = None) -> list[dict]:
    """One course's assignments as items, whichever way they were read: [(name, due, state)].
    An assignment is known by its course and its name; two of one name in one list by their days too, and two on one day by
    their times; never by which comes first: by the order of the paste, a tick moved to another assignment when the list was pasted again."""
    names = Counter(_ident(title) for title, _, _ in dated)
    days = Counter((_ident(title), _day_of(due)) for title, due, _ in dated)
    items, seen = [], Counter()
    for at, (title, due, state) in enumerate(dated):
        ident = f"{course_part(course)}:{_ident(title)}"
        if names[_ident(title)] > 1:
            ident += f":{_day_of(due)}"
            if days[(_ident(title), _day_of(due))] > 1 and isinstance(due, datetime):
                ident += f"T{due.astimezone():%H:%M}"
        seen[ident] += 1
        if seen[ident] > 1:
            ident += f":{seen[ident]}"  # of one name and one day too: both are kept
        mark = scored[at] if scored and at < len(scored) else False  # the score its row shows, or only that a grade was posted
        items.append({**item(KEY, ident, title, due, course=course, kind="assignment", state=state, link=link, graded=bool(mark), score=mark if isinstance(mark, str) else ""),
                      **({"of": of} if of else {}), **(more or {})})
        if len(items) >= MAX_ITEMS:
            break
    return items


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


# ---------------------------------------------------------------- checked for the user: the address and the sign-in


def _host(address: str) -> str:
    return urlsplit(str(address or "")).netloc.lower()


def address_of(text: object) -> str:
    """Which Gradescope: https and the host, nothing after it, and only an address that is Gradescope's own."""
    text = str(text or "").strip() or SITE
    try:
        parts = urlsplit(text if "://" in text else f"https://{text}")
        name, port = (parts.hostname or "").lower(), parts.port
    except ValueError:
        raise ConnectionProblem(NOT_AN_ADDRESS) from None
    # A name with anything else in it (a backslash, which a browser reads as a slash and this reads as part of the name)
    # could be one site to Noir and another to the window that opens it.
    if not name or not HOST.fullmatch(name) or parts.username or parts.password or parts.scheme not in ("http", "https"):
        raise ConnectionProblem(NOT_AN_ADDRESS)
    if name != LOOPBACK and not any(name == site or name.endswith(f".{site}") for site in SITES):
        raise ConnectionProblem(NOT_AN_ADDRESS)
    if parts.scheme != "https" and name != LOOPBACK:
        raise ConnectionProblem(NOT_SECURE)
    if name != LOOPBACK:
        # Kept with a port, the address never matched the pages the sign-in window reached, and a sign-in was never noticed.
        if port not in (None, 443):
            raise ConnectionProblem(NOT_AN_ADDRESS)
        port = None
    return f"{parts.scheme}://{name}{f':{port}' if port else ''}"


def _there(base: str, url: str) -> bool:
    """Whether an address is at Gradescope's own: its scheme and host, and a path after them. Looked at as text,
    so no two readers of an address can disagree about where it leads."""
    return url.lower() == base.lower() or url[:len(base) + 1].lower() == f"{base}/".lower()


def _sign_in_path(path: str) -> bool:
    path = path.lower()
    return any(path == one or path.startswith(f"{one}/") for one in SIGN_IN_PATHS)


def _kept(name: object, value: object) -> bool:
    """Whether a cookie is one to keep: the sign-in's own by its name, with a value a header can carry."""
    return isinstance(name, str) and name in SIGN_IN_COOKIES and isinstance(value, str) and bool(COOKIE_VALUE.fullmatch(value))


def _ours(base: str, domain: object) -> bool:
    """Whether a cookie the window holds is Gradescope's: for its host, or for the site that host is part of."""
    host, domain = (urlsplit(base).hostname or "").lower(), str(domain or "").lower().lstrip(".")
    return bool(domain) and (host == domain or (host.endswith(f".{domain}") and "." in domain))


def _packed(jar: dict) -> str:
    text = json.dumps(jar, separators=(",", ":"), sort_keys=True)
    if len(text) > MAX_SESSION_CHARS:
        raise ConnectionProblem(TOO_BIG)
    return text


def _unpacked(text: object) -> dict:
    try:
        jar = json.loads(str(text or ""))
    except ValueError:
        return {}
    return {name: value for name, value in jar.items() if _kept(name, value)} if isinstance(jar, dict) else {}


class _Gone(Exception):
    """A page that isn't there (a course the user has left), or that Gradescope sends on to another of its pages."""


def _get(url: str, headers: dict | None = None, params: dict | None = None):
    """One request to the internet. A redirect is never followed by itself: where it points is looked at first."""
    import requests

    return requests.get(url, headers=headers or {}, params=params or {}, timeout=TIMEOUT, allow_redirects=False)


def _asks_for_a_person(page: str) -> bool:
    low = page[:20_000].lower()
    return any(sign in low for sign in PERSON_CHECKS)


class _Session:
    """The sign-in as Noir holds it for one check: the cookies Gradescope's own page was given, sent back to
    Gradescope's address and nowhere else, with each one Gradescope changes taken in its place."""

    def __init__(self, base: str, jar: dict, get=None):
        self.base, self.jar, self._get, self.changed = base, dict(jar), get, False

    def _take(self, reply) -> None:
        try:
            fresh = dict(reply.cookies.items())
        except Exception:  # an answer with none, or a stand-in's
            return
        for name, value in fresh.items():
            # Only the sign-in itself is taken as changed: nothing else a page sets is ever added to what is kept.
            if _kept(name, value) and self.jar.get(name) != value:
                self.jar[name], self.changed = value, True

    def page(self, path: str, also: tuple = ()) -> str:
        """One page, read: every request a GET, with what it is said to be in its own words. A redirect is followed
        only to that same page written another way, or to one of `also`: no other page is ever asked for."""
        import requests

        url, host = f"{self.base}{path}", _host(self.base)
        for _ in range(HOPS + 1):
            headers = {"Cookie": "; ".join(f"{name}={value}" for name, value in self.jar.items()), "User-Agent": USER_AGENT, "Accept": "text/html"}
            try:
                reply = (self._get or _get)(url, headers=headers)
            except requests.Timeout:
                raise ConnectionProblem(TOO_SLOW.format(host=host)) from None
            except requests.RequestException:
                raise ConnectionProblem(UNREACHED.format(host=host)) from None
            self._take(reply)
            code = reply.status_code
            if 300 <= code < 400:
                to = urljoin(url, str(reply.headers.get("Location") or "")).split("#")[0]
                if not _there(self.base, to):  # the sign-in is never carried to another site
                    raise ConnectionProblem(MOVED.format(to=_host(to) or "an address Noir couldn't read"))
                if _sign_in_path(urlsplit(to).path):
                    raise SignedOut(SIGN_IN_AGAIN)
                if (urlsplit(to).path.rstrip("/") or "/") not in (path.rstrip("/") or "/", *also):
                    raise _Gone()  # sent on to another page: only the page asked for is ever read, and no other is asked for
                url = to
                continue
            text = str(reply.text or "")[:MAX_PAGE_CHARS]
            if code == 401:
                raise SignedOut(SIGN_IN_AGAIN)
            if code == 429:
                raise ConnectionProblem(BUSY)
            if code == 403 or (code >= 500 and _asks_for_a_person(text)):
                raise TurnedAway(TURNED_AWAY)
            if code == 404:
                raise _Gone()
            if code != 200:
                raise ConnectionProblem(TROUBLED.format(code=code))
            return text
        raise ConnectionProblem(NOT_AS_EXPECTED)


# ---------------------------------------------------------------- checked for the user: reading a page


class _Node:
    __slots__ = ("tag", "attrs", "kids", "parent")

    def __init__(self, tag: str, attrs: dict | None = None, parent: "_Node | None" = None):
        self.tag, self.attrs, self.kids, self.parent = tag, attrs or {}, [], parent

    def has(self, name: str) -> bool:
        return name in str(self.attrs.get("class") or "").split()

    def walk(self):
        """Every element under this one, in the order the page has them."""
        for kid in self.kids:
            if isinstance(kid, _Node):
                yield kid
                yield from kid.walk()

    def first(self, test) -> "_Node | None":
        return next((node for node in self.walk() if test(node)), None)

    def text(self, without=None) -> str:
        """Its words, with a gap where one block ends and the next begins; less those of the elements `without` picks."""
        out: list[str] = []

        def gather(node: "_Node") -> None:
            for kid in node.kids:
                if not isinstance(kid, _Node):
                    out.append(kid)
                elif without is not None and without(kid):
                    out.append(" ")
                elif kid.tag in _INLINE:
                    gather(kid)
                else:
                    out.append(" ")
                    gather(kid)
                    out.append(" ")

        gather(self)
        return " ".join("".join(out).split())


_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
_INLINE = {"a", "abbr", "b", "code", "em", "i", "mark", "small", "span", "strong", "sub", "sup", "u"}
_ENDS = {"tr": ("tr", "td", "th"), "td": ("td", "th"), "th": ("td", "th"), "li": ("li",), "option": ("option",), "p": ("p",)}  # what a tag ends by coming
_MAX_DEPTH = 150


class _Reader(HTMLParser):
    """A page as a tree of its elements: only what the standard library gives, no model and nothing run."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.at = _Node("")
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        while tag in _ENDS and self.at.tag in _ENDS[tag] and self.at.parent is not None:
            self.at, self.depth = self.at.parent, self.depth - 1
        node = _Node(tag, {name: value or "" for name, value in attrs}, self.at)
        self.at.kids.append(node)
        if tag not in _VOID and self.depth < _MAX_DEPTH:
            self.at, self.depth = node, self.depth + 1

    def handle_startendtag(self, tag, attrs):
        self.at.kids.append(_Node(tag, {name: value or "" for name, value in attrs}, self.at))

    def handle_endtag(self, tag):
        node, up = self.at, 1
        while node.parent is not None and node.tag != tag:
            node, up = node.parent, up + 1
        if node.parent is not None:  # an end with no start is passed over
            self.at, self.depth = node.parent, self.depth - up

    def handle_data(self, data):
        if self.at.tag not in ("script", "style"):
            self.at.kids.append(data)


def _tree(page: str) -> _Node:
    reader = _Reader()
    reader.feed(str(page or ""))
    reader.close()
    return reader.root


def _signs(node: _Node, told: dict) -> None:
    """What any page says of the sign-in: a way to sign out is there only once signed in, a box for a password only when not."""
    if node.tag == "a" and str(node.attrs.get("href") or "").split("?")[0].rstrip("/").endswith("/logout"):
        told["signed"] = True
    elif node.tag == "input" and str(node.attrs.get("type") or "").lower() == "password":
        told["login"] = True


def _term_key(term: str) -> tuple | None:
    found = TERM.search(term or "")
    return (int(found.group(2)), SEASONS[found.group(1).lower()]) if found else None


def courses_in(page: str) -> dict:
    """The courses on the page that lists them: each one's number, short name, full name and term, the ones the
    user is a student in, of the newest terms only. {"courses", "older", "staff", "signed", "login"}."""
    told = {"signed": False, "login": False}
    every, seen, section, term = [], set(), "", ""
    for node in _tree(page).walk():
        _signs(node, told)
        if node.tag in ("h1", "h2", "h3") and "course" in node.text().lower():
            section = node.text().lower()
        elif node.has("courseList--term"):
            term = node.text()
        elif node.has("courseList") or node.has("courseBox") or node.attrs.get("id") == "account-show":
            told["signed"] = True
        found = COURSE_LINK.fullmatch(str(node.attrs.get("href") or "").strip()) if node.tag == "a" else None
        if not found or found.group(1) in seen:
            continue
        short, full = node.first(lambda one: one.has("courseBox--shortname")), node.first(lambda one: one.has("courseBox--name"))
        if short is None and full is None:
            continue  # a link to a course from somewhere else on the page (a menu), not its box in the list
        seen.add(found.group(1))
        names = " ".join((short.text() if short else "").split())[:MAX_COURSE], " ".join((full.text() if full else "").split())[:MAX_TITLE]
        count = node.first(lambda one: one.has("courseBox--assignments"))  # "3 assignments": how many the course has, as its box says
        said = COUNTED.match(count.text().strip()) if count is not None else None
        every.append({"id": found.group(1), "short": names[0] or names[1][:MAX_COURSE], "full": names[1], "term": " ".join(term.split())[:MAX_COURSE], "staff": "instructor" in section,
                      "said": int(said.group(1)) if said else None})
    mine = [one for one in every if not one["staff"] and one["short"]]
    terms = list(dict.fromkeys(one["term"] for one in mine))  # as the page orders them: newest first
    if all(_term_key(one) for one in terms):
        terms.sort(key=_term_key, reverse=True)
    chosen = [one for one in mine if one["term"] in terms[:TERMS_READ]][:MAX_COURSES]
    return {**told, "courses": [{name: one[name] for name in ("id", "short", "full", "term", "said")} for one in chosen], "older": len(mine) - len(chosen), "staff": len(every) - len(mine)}


def _stamp(text: object, now: datetime) -> datetime | None:
    """A moment as a page's own markup writes it ("2026-12-22 23:59:00 -0800"). With no zone, this computer's own time."""
    found = STAMP.fullmatch(str(text or ""))
    if not found:
        return None
    year, month, day, hour, minute, second, zone = found.groups()
    try:
        when = datetime(int(year), int(month), int(day), int(hour), int(minute), int(second or 0))
        if abs(when.year - now.astimezone().year) > MAX_YEARS:
            return None  # before any clock is asked: one such row (1969, 9999) stopped a whole check
        if zone and zone.upper() in ("Z", "UTC", "GMT"):
            when = when.replace(tzinfo=timezone.utc)
        elif zone:
            sign, digits = (-1 if zone[0] == "-" else 1), zone[1:].replace(":", "")
            when = when.replace(tzinfo=timezone(sign * timedelta(hours=int(digits[:2]), minutes=int(digits[2:]))))
        else:
            when = when.astimezone()
    except (ValueError, OverflowError, OSError):
        return None
    return when


def _worded(text: str, now: datetime) -> datetime | date | None:
    """A due date from a row's words, by the rule a pasted row is read by."""
    return _due_of([(_kind_of(found.group("label")), when) for found in DATES.finditer(text) if (when := _date(found, now)) is not None])


def _graded(text: str) -> bool | str:
    """Whether a grade was posted, from an assignment's status: the score shown there ("18 / 20"), or true where the
    status only has the word. The score is the row's own and nothing is worked out from it."""
    low = " ".join(text.lower().split())
    shown = SCORE_IN.search(low)
    return (score_text(shown.group(0)) or True) if shown else low.startswith("graded")


def _standing(text: str, href: str) -> str:
    """Where an assignment stands, from its status and nothing more: a score says it was handed in."""
    low = " ".join(text.lower().split())
    if low.startswith(NOT_SUBMITTED):
        return NOT_HANDED_IN
    if SCORE_IN.search(low) or low.startswith(SUBMITTED) or SUBMISSION_LINK.search(href):
        return HANDED_IN
    return NOTHING


def template_of(address: object, base: str = "") -> tuple[str, str, str] | None:
    """The PDF an instructor attached, from its address on the course's page: (the address, the file's own number in the store,
    its name); or nothing when it is no address of Gradescope's file store. A stand-in on this computer is its own store."""
    text = str(address or "").strip()
    if not text or len(text) > 4000 or any(ord(one) <= 32 for one in text):
        return None
    try:
        parts = urlsplit(urljoin(base, text) if base and _host(base) == LOOPBACK else text)
        port, host = parts.port, (parts.hostname or "").lower()
    except ValueError:
        return None
    stand_in = bool(base) and host == _host(base) == LOOPBACK and parts.netloc == urlsplit(base).netloc
    if "@" in parts.netloc or parts.fragment or not (stand_in or (parts.scheme == "https" and port is None and STORE_HOST.fullmatch(host))):
        return None
    found = UPLOAD.fullmatch(parts.path)
    if not found:
        return None
    return parts.geturl(), found.group(1), " ".join(re.sub(r"[_+]+", " ", unquote(found.group(2))).split())[:MAX_TITLE]


def _work_of(node: "_Node", link: "_Node | None", press: "_Node | None") -> str:
    """An assignment's own number at Gradescope, from its button or its link."""
    if press is not None and str(press.attrs.get("data-assignment-id") or "").strip().isdigit():
        return str(press.attrs["data-assignment-id"]).strip()[:18]
    found = re.search(r"/assignments/(\d{1,18})", str(link.attrs.get("href") or "")) if link is not None else None
    return found.group(1) if found else ""


def _dialogs(tree: "_Node") -> dict:
    """The PDFs named in the dialogs a course's page holds for handing work in, by the assignment each dialog is for: how older
    pages say what the button now says itself."""
    out = {}
    for form in tree.walk():
        found = re.search(r"/assignments/(\d{1,18})/submissions", str(form.attrs.get("action") or "")) if form.tag == "form" else None
        if not found:
            continue
        box = form
        for _ in range(4):  # the form, or the dialog around it: the words about the PDF stand beside the form
            link = box.first(lambda one: one.tag == "a" and (one.has("js-downloadPDFTemplate") or UPLOAD.search(str(one.attrs.get("href") or ""))))
            if link is not None:
                out.setdefault(found.group(1), str(link.attrs.get("href") or ""))
                break
            if box.parent is None or box.tag == "dialog":
                break
            box = box.parent
            if len([one for one in box.walk() if one.tag == "form"]) > 1:
                break  # it holds another assignment's form too: whose PDF it is can't be told
    return out


def assignments_in(page: str, now: datetime) -> dict:
    """A course's list of assignments, from its own page: each one's name, due date and where it stands.
    {"rows": [(name, due, state)], "scored": for each row, the score it shows or whether a grade was posted, "left": how many had no due date,
    "loose": those, as [(name, state, the score or whether a grade was posted)], "signed", "login", "table": whether the page has
    the course's own list, "odd": how many of that list's rows were no assignment Noir could read, "papers": for each row, its
    number at Gradescope and the address of the PDF its instructor attached, either of them "" where the page has none}.
    Where the page has that list, only its rows are read: a course's page holds another table (the dialog a file is
    handed in through), whose rows were read as assignments with no due date, or as rows Noir couldn't read. Where it
    has none of that name, rows are read wherever they are, each only if it is marked as an assignment's (its due
    date, a link to it, or its button): the page may have changed its names."""
    told = {"signed": False, "login": False}
    tree, own = _tree(page), None
    for node in tree.walk():
        _signs(node, told)
        if own is None and node.tag == "table" and str(node.attrs.get("id") or "") == LIST_ID:
            own = node
    rows, scored, papers, loose, left, table, odd = [], [], [], [], 0, own is not None, 0
    dialogs = _dialogs(tree)
    for node in (own or tree).walk():
        if node.tag != "tr":
            continue
        cells = [kid for kid in node.kids if isinstance(kid, _Node) and kid.tag in ("th", "td")]
        others = [cell for cell in cells if cell.tag == "td"]
        if not others:
            continue  # the headings' row
        if not cells or cells[0].tag != "th":
            odd += table  # a row of the course's own list that isn't built as an assignment's is: the page may have changed
            continue
        link = cells[0].first(lambda one: one.tag == "a" and "/assignments/" in str(one.attrs.get("href") or ""))
        press = cells[0].first(lambda one: one.tag == "button" and one.has("js-submitAssignment"))
        title = ((link or press or cells[0]).text() or cells[0].text())[:MAX_TITLE]
        if not title:
            odd += table
            continue
        chart = node.first(lambda one: one.has("submissionTimeChart--dueDate"))  # the first is the due date; a second is the late one
        if not table and chart is None and link is None and press is None:
            continue  # with no list of that name, only a row marked as an assignment's is one: any other table's row with a name in it is not
        # With no due date marked, what else the row says is read, but never the day it was released: a thing with no due date was listed as due then.
        due = (_stamp(chart.attrs.get("datetime"), now) or _worded(chart.text(), now)) if chart is not None \
            else _worded(" ".join(cell.text(lambda one: one.has("submissionTimeChart--releaseDate")) for cell in others), now)
        standing = _standing(others[0].text(), str(link.attrs.get("href") or "") if link is not None else "")
        if due is None:
            # Listed with no date: an exam whose scores were posted, a roll call. Kept apart from what is due.
            left += 1
            if len(loose) < MAX_ITEMS:
                loose.append((title, standing, _graded(others[0].text())))
            continue
        rows.append((title, due, standing))
        scored.append(_graded(others[0].text()))
        work = _work_of(node, link, press)
        papers.append((work, str((press.attrs.get("data-template-url") if press is not None else "") or dialogs.get(work) or "")))
        if len(rows) >= MAX_ITEMS:
            break
    # A page with the course's list, or one an assignment was read from, is a course's page: any table at all used to
    # count, and a sign-in page with a table in it, at a course's address, was read as an empty course.
    told["signed"] = told["signed"] or table or bool(rows or left)
    return {**told, "rows": rows, "scored": scored, "papers": papers, "left": left, "loose": loose, "table": table, "odd": odd}


# ---------------------------------------------------------------- checked for the user: the questions asked


def _account(session: _Session) -> dict:
    """The page that lists the courses, read; with why not when it isn't that page."""
    try:
        page = session.page("/account", also=("/",))  # the list of courses, which Gradescope may show at its front page
    except _Gone:
        raise ConnectionProblem(NOT_AS_EXPECTED) from None
    found = courses_in(page)
    if found["signed"]:
        return found
    if found["login"]:
        raise SignedOut(SIGN_IN_AGAIN)
    raise TurnedAway(TURNED_AWAY) if _asks_for_a_person(page) else ConnectionProblem(NOT_AS_EXPECTED)


def begin(way: str, values: dict, state: str) -> dict:
    """Where Gradescope's own sign-in is. Nothing is asked of Gradescope here: the window Noir opens asks."""
    base = address_of(values.get("address"))
    return {"values": {"address": base}, "open": f"{base}/login"}


def arrived(way: str, values: dict, url: str) -> str:
    """Whether a page the sign-in window reached may be a signed-in one: "sure" for a page only someone signed in is
    shown, "maybe" for another of Gradescope's own, and nothing for its sign-in pages and for any other site
    (a school's own sign-in, on the way)."""
    try:
        base = address_of(values.get("address"))
    except ConnectionProblem:
        return ""
    url = str(url or "").split("#")[0]
    path = urlsplit(url).path.lower()
    if not _there(base, url) or _sign_in_path(path):
        return ""
    return "sure" if path.startswith(("/account", "/courses")) else "maybe"


def finish(way: str, cookies: list, reach: Reach) -> dict:
    """The sign-in the window holds, tried: Gradescope's own cookies and no others, asked for the list of courses.
    SignedOut while they are no sign-in yet. What is handed back to keep is the sign-in, never a password:
    none was ever here."""
    base = address_of(reach.values.get("address"))
    jar = {one.get("name"): one.get("value") for one in cookies or [] if isinstance(one, dict) and _ours(base, one.get("domain")) and _kept(one.get("name"), one.get("value"))}
    if not jar:
        raise SignedOut(SIGN_IN_AGAIN)
    session = _Session(base, jar, reach.door)
    found = _account(session)  # asked once: what Gradescope doesn't take as it is, is not tried with anything more
    return {"found": _count(len(found["courses"]), "course", "courses"), "secrets": {"session": _packed(session.jar)}}


def practice_holds(address: str) -> list:
    """What a window signed in to the made-up Gradescope would hold, for a practice run: a made-up sign-in."""
    return [{"name": SIGN_IN_COOKIES[0], "value": "practice", "domain": urlsplit(address).hostname or ""}]


def paper(address: str, get=None) -> bytes:
    """A PDF an instructor attached, fetched from Gradescope's file store by the address its course's page gave. The address holds its
    own pass, so no sign-in goes along, and one the store sends on to anywhere else is not followed."""
    import requests

    headers = {"User-Agent": USER_AGENT, "Accept": "application/pdf"}
    try:
        if get is not None:
            reply = get(address, headers=headers)
            code, held = reply.status_code, reply.content
        else:
            with requests.get(address, headers=headers, timeout=PAPER_TIMEOUT, allow_redirects=False, stream=True) as reply:
                code, held = reply.status_code, b""
                if code == 200:
                    for piece in reply.iter_content(65536):
                        held += piece
                        if len(held) > MAX_PAPER_BYTES:
                            break
    except requests.RequestException:
        raise ConnectionProblem(NO_PAPER.format(why="it couldn't be reached")) from None
    if code != 200:
        raise ConnectionProblem(NO_PAPER.format(why=f"it answered {code}"))
    if len(held) > MAX_PAPER_BYTES:
        raise ConnectionProblem(NO_PAPER.format(why="it is too large"))
    if b"%PDF-" not in held[:1024]:
        raise ConnectionProblem(NO_PAPER.format(why="what came back is no PDF"))
    return held


def _papers(base: str, course: dict, name: str, listed: dict, items: list[dict]) -> list[dict]:
    """The PDFs that go with one course's assignments, and on each item which is its own."""
    out = []
    for (work, address), item in zip(listed["papers"], items):
        found = template_of(address, base) if address and work else None
        if work:
            item["paper"] = f"{course['id']}/{work}"  # the PDF brought in for it at an earlier check is still its own when its page no longer names one (once it is handed in)
        if found:
            out.append({"key": item["paper"], "mark": found[1], "name": found[2], "course": name, "title": item["title"], "url": found[0]})
    return out


def read(way: str, values: dict, now: datetime, get=None, reach: Reach | None = None) -> dict:
    """Everything due, read again: the list of courses, then each course's own page. {"items", "courses", "loose", "papers"}: `papers` is
    each PDF an instructor attached, by its address, for the caller to fetch now if the user has said yes to it, and to keep nowhere.
    A course whose page can't be read is said (`unread`) and the rest are still read; being signed out, turned
    away or unreachable ends the check there, and what was read before stays."""
    base = address_of(values.get("address"))
    jar = _unpacked(values.get("session"))
    if not jar:
        raise SignedOut(SIGN_IN_AGAIN)
    session, signed = _Session(base, jar, get), False
    try:
        found = _account(session)
        signed = True
        if not found["courses"]:
            raise ConnectionProblem(NO_COURSES)  # never "nothing is due": a page with none on it is one Noir can't read, or one asking the user something first
        twice = Counter(course_part(one["short"]) for one in found["courses"])
        courses, items, loose, papers = [], [], [], []
        for at, course in enumerate(found["courses"]):
            if at and get is None:
                time.sleep(PAUSE_SECONDS)
            # Two courses of one short name (the same course in two terms) are told apart, or their things would share ids.
            name = course["short"] if twice[course_part(course["short"])] == 1 else f"{course['short']} · {course['term'] or course['id']}"[:MAX_COURSE]
            told = {"id": course["id"], "name": name, "full": course["full"], "term": course["term"]}
            try:
                page = session.page(f"/courses/{course['id']}")
            except _Gone:
                courses.append({**told, "unread": True})
                continue
            listed = assignments_in(page, now)
            if not listed["signed"]:
                if listed["login"]:
                    raise SignedOut(SIGN_IN_AGAIN)
                if _asks_for_a_person(page):
                    raise TurnedAway(TURNED_AWAY)
                courses.append({**told, "unread": True})
                continue
            said = course.get("said")
            if not listed["rows"] and not listed["left"] and (listed["odd"] or not (said == 0 or (said is None and listed["table"]))):
                # Nothing was read from it, and that is an empty course only where Gradescope says so: the course's box
                # says it has no assignments, or says nothing and the course's own list is there with no row in it.
                # A box that says it has some, a list with rows Noir can't read, a page with no list on it: each is a page
                # that couldn't be read. Gradescope showing something else in the page's place, or filling the list in
                # by a script, read as "nothing is due", and the course's things went.
                courses.append({**told, "unread": True})
                continue
            courses.append({**told, "left": listed["left"]})
            made = _as_items(name, listed["rows"], link=f"{base}/courses/{course['id']}", more={"own": course["id"]}, scored=listed["scored"])
            papers += _papers(base, course, name, listed, made)
            items += made
            loose += _as_loose(name, listed["loose"], link=f"{base}/courses/{course['id']}", more={"own": course["id"]}, nothing=True)
        if courses and all(one.get("unread") for one in courses):
            raise ConnectionProblem(NOT_AS_EXPECTED)
        return {"items": sorted(items, key=lambda one: (one["due"][:10], one["due"], one["title"])), "courses": courses, "older": found["older"], "loose": loose, "papers": papers}
    except SignedOut:
        signed = False  # a course's page sent Noir to the sign-in: what it handed out on the way is nobody's sign-in either
        raise
    finally:
        # Gradescope changed the sign-in while it answered: the new one is the one to keep. Not from an answer that never
        # showed a signed-in page: what a sign-in page hands out is nobody's sign-in.
        if session.changed and signed and reach is not None:
            try:
                reach.keep("session", _packed(session.jar))
            except ConnectionProblem:
                pass


class _Made:
    """A made-up answer, for a practice run."""

    def __init__(self, text: str, code: int = 200):
        self.status_code, self.text, self.headers, self.cookies = code, text, {}, {}


def practice(now: datetime):
    """A made-up Gradescope for a practice run: its pages are built the way the real ones are, and nothing is fetched."""
    def at(days: float, hour: int = 23, minute: int = 59) -> str:
        local = (now.astimezone() + timedelta(days=days)).replace(hour=hour, minute=minute, second=0, microsecond=0)
        return f"{local:%Y-%m-%d %H:%M:%S %z}"

    term, before = terms.practice_names(now)
    # One with a score in its status (a grade was posted), and one with no date at all: an exam whose scores were put up.
    courses = {"101": ("BIO 201", "Introductory Biology (made up)", (("Lab report 3", at(-2), "No Submission"), ("Pre-lab questions 4", at(1, 17, 0), "No Submission"), ("Field notes", at(6), "Submitted"),
                                                                      ("Midterm 1", "", "41.5 / 50.0"))),
               "102": ("MATH 240", "Linear Algebra (made up)", (("Problem set 8", at(-6), "9.0 / 10.0"), ("Problem set 9", at(0), "No Submission"), ("Problem set 10", at(7), "No Submission"),
                                                                ("Midterm 1", "", "78.0 / 100.0"), ("Midterm 2", "", "88.0 / 100.0")))}
    # A course of the term before, as Gradescope goes on listing it: its things are kept under that term, off this one's lists.
    older = {"90": ("CHEM 142", "General Chemistry (made up)", (("Problem set 6", at(-150), "9.0 / 10.0"), ("Lab safety quiz", at(-160, 12, 0), "10.0 / 10.0"), ("Extra credit reflection", at(-140), "No Submission"),
                                                                 ("Final", "", "172.0 / 200.0")))}
    box = lambda held: "".join(f'<a class="courseBox" href="/courses/{ident}"><h3 class="courseBox--shortname">{short}</h3><div class="courseBox--name">{full}</div>'  # noqa: E731
                               f'<div class="courseBox--assignments">{len(rows)} assignments</div></a>' for ident, (short, full, rows) in held.items())
    account = (f'<html><body><a href="/logout">Log Out</a><div id="account-show"><h1 class="pageHeading">Your Courses</h1><div class="courseList">'
               f'<div class="courseList--term">{term}</div><div class="courseList--coursesForTerm">{box(courses)}</div>'
               f'<div class="courseList--term">{before}</div><div class="courseList--coursesForTerm">{box(older)}</div></div></div></body></html>')
    courses = {**courses, **older}

    # The PDF an instructor attached to one of them, as the page names it on the button work is handed in with: the made-up paper that ships with the app.
    attached = {"Problem set 10": "https://production-gradescope-uploads.s3-us-west-2.amazonaws.com/uploads/pdf_attachment/file/900010/problem-set-10.pdf"}

    def named(name: str) -> str:
        return f'<button class="js-submitAssignment" data-assignment-id="9010" data-template-url="{attached[name]}">{name}</button>' if name in attached else name

    def course(rows) -> str:
        lines = "".join(f'<tr role="row"><th scope="row" class="table--primaryLink">{named(name)}</th><td class="submissionStatus"><div class="submissionStatus--text">{status}</div></td>'
                        f'<td><div class="submissionTimeChart"><time class="submissionTimeChart--releaseDate" datetime="{at(-9, 9, 0)}">Released</time>'
                        + (f'<time class="submissionTimeChart--dueDate" datetime="{due}">Due</time>' if due else "") + '</div></td></tr>' for name, due, status in rows)
        return (f'<html><body><a href="/logout">Log Out</a><table id="assignments-student-table"><thead><tr><th>Name</th><th>Status</th><th>Released</th><th>Due</th></tr></thead>'
                f'<tbody>{lines}</tbody></table></body></html>')

    def get(url, headers=None, params=None):
        path = urlsplit(url).path.rstrip("/")
        if path == "/account":
            return _Made(account)
        found = COURSE_LINK.fullmatch(path)
        return _Made(course(courses[found.group(1)][2])) if found and found.group(1) in courses else _Made("", 404)

    return get


CONSENT = Consent(
    title="Check Gradescope for me",
    told=(("Noir reads", "Your list of courses, and each assignment's name, due date, whether it's handed in, and its score once a grade is posted. "
                         "It also brings in the PDF an instructor attached to work you haven't handed in, so its questions show here. Nothing else."),
          ("Signing in", "You type your password on Gradescope's own page, in a window whose title shows the address it is on. Noir keeps the sign-in that page is given, "
                         "in this computer's password store, and never the password."),
          ("How often", "When Noir opens, about every 3 hours while it is open, and a few times after you open a hand-in page from here. Never while it is closed."),
          ("Never", "It never opens an assignment or a submission, or changes anything at Gradescope: the PDF comes from the course's own page. What it reads stays on this computer."),
          ("If it's stopped", "If Gradescope asks to prove you're human, Noir stops and tells you. It doesn't try to get past it.")),
    warning="Gradescope's terms don't allow reading its pages with a program. Other student tools do it, but it's your account, so the choice is yours.",
    agree="I understand, and I want Noir to check for me",
    go="Open Gradescope's sign-in",
    waiting="Sign in on Gradescope's own page, in the window that opened: its title shows the address it is on. Noir is waiting, and the window closes by itself once you're signed in.",
    terms=2,
    grew="Noir can now bring in the PDFs your instructors attach to assignments, so their questions show here. It downloads each one from the link on the course's own page, and still opens no assignment or submission.",
    grow="Bring them in",
)


def practice_paper(address: str):
    """Where a made-up assignment's PDF is: one that ships with the app, or nothing."""
    from pathlib import Path

    found = template_of(address)
    path = Path(__file__).resolve().parent.parent / "ui" / "workspace" / "samples" / "papers" / (urlsplit(found[0]).path.rsplit("/", 1)[-1] if found else "")
    return path if found and path.is_file() else None


DECLARATION = Connection(
    key=KEY, name="Gradescope", about=ABOUT, leaves=LEAVES, beside=True, read=read, practice=practice, practice_holds=practice_holds, begin=begin, finish=finish, arrived=arrived,
    paper=paper, practice_paper=practice_paper, hands=("file",), by_page=True,
    ways=(
        Way(CHECK, "Check it for me", "You sign in once on Gradescope's own page. Noir then looks at your courses when it opens and every few hours, and tells you what is new and what is due.",
            reads="Your list of courses, and each assignment's name, due date, whether it's handed in, its score once a grade is posted, and the PDF your instructor attached to it. Never a submission.",
            settings=(Setting("address", "Which Gradescope", ADDRESS, where="Leave it as it is unless your school uses another one, such as gradescope.ca.", usual=SITE),),
            states=True, signs_in=True, window=True, holds=("session",), gives=False, news=True, consent=CONSENT,
            note="Gradescope's terms don't allow reading its pages with a program, so this is yours to choose. Pasting a list needs no sign-in."),
        Way(PASTE, "Pasted list", "You copy a course's list of assignments in Gradescope and paste it into Noir. No sign-in, and it doesn't update by itself.",
            reads="The assignments, due dates and where each stood, in what you paste, as they were when you copied them.", settings=(), states=True, pasted=True, gives=False,
            note="Nothing is reached and no sign-in is kept: Noir reads only what you paste. "
                 "Work your instructor linked to Canvas with a date already comes through Canvas."),
    ),
    pastes=PASTES, paste=read_list,
)
