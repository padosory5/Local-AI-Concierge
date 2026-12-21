"""Gradescope, where some instructors post their assignments: read from a list the user pastes.

Nothing here reaches Gradescope. Looked into on 20 December 2026 (evals/school/step-5): it
gives students no API, no calendar link and no export, and its Terms of Use forbid
"accessing any content on the Service through any technology or means other than those
provided or authorized by the Service" and scraping. The tools that read it either sign in
with the student's Gradescope password or copy their browser's sign-in cookie, and Noir does
neither. What is left is what the student can already see: they open a course in
Gradescope, select its list of assignments, copy it and paste it into Noir. This file reads
that text, and only that.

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

import re
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta

from .shape import HANDED_IN, NOT_HANDED_IN, NOTHING, Connection, ConnectionProblem, Pastes, Way, item

KEY = "gradescope"
PASTE = "paste"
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

ABOUT = "Assignments your instructors post on Gradescope, from a list you copy from its page."
LEAVES = "Nothing: Noir never reaches Gradescope. It reads only what you paste."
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
        named = {kind: when for kind, when in reversed(dates) if kind}
        plain = [when for kind, when in dates if not kind]
        due = named.get("due") or (plain[1] if len(plain) >= 2 else plain[0] if plain else None)
        if "due" not in named and "release" in named and plain:
            due = plain[0]  # the release was labelled, so the first unlabelled date is the due date
        if due is None:
            left.append(title)
            continue
        dated.append((title, due, one["state"]))
    # An assignment is known by its course and its name; two of one name in one list by their days too, and two on one day by
    # their times; never by which comes first: by the order of the paste, a tick moved to another assignment when the list was pasted again.
    names = Counter(_ident(title) for title, _, _ in dated)
    days = Counter((_ident(title), _day_of(due)) for title, due, _ in dated)
    items, seen = [], Counter()
    for title, due, state in dated:
        ident = f"{course_part(course)}:{_ident(title)}"
        if names[_ident(title)] > 1:
            ident += f":{_day_of(due)}"
            if days[(_ident(title), _day_of(due))] > 1 and isinstance(due, datetime):
                ident += f"T{due.astimezone():%H:%M}"
        seen[ident] += 1
        if seen[ident] > 1:
            ident += f":{seen[ident]}"  # of one name and one day too: both are kept
        items.append({**item(KEY, ident, title, due, course=course, kind="assignment", state=state), **({"of": of} if of else {})})
        if len(items) >= MAX_ITEMS:
            break
    if not items:
        raise ConnectionProblem(NOTHING_DATED)
    return {"items": items, "left": left}



DECLARATION = Connection(
    key=KEY, name="Gradescope", about=ABOUT, leaves=LEAVES,
    ways=(
        Way(PASTE, "Pasted list", "You copy a course's list of assignments in Gradescope and paste it into Noir.",
            reads="The assignments, due dates and where each stood, in what you paste, as they were when you copied them.", settings=(), states=True, pasted=True, gives=False,
            note="Noir can't read Gradescope by itself: it has no student API or calendar link, and its terms forbid reading its pages with a program. "
                 "Work your instructor linked to Canvas with a date already comes through Canvas."),
    ),
    pastes=PASTES, paste=read_list,
)
