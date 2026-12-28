"""Due dates read off a page a course keeps itself.

A course site hands Noir its dates as dates. A course's own website only says them, in whatever way its instructor
wrote them, so here they are read out of the page's words, by code alone: no model is asked, since a model asked for a
date gives one whether the page says it or not (evals/school/step-4).

The rule is strict on purpose, since a wrong date is worse than a missing one. A thing is read only where one cell of a
table, or one sentence, names a piece of work and says it is due (or names an exam), and one date alone is there for it.
Tried on ten public course pages before anything was built (26 December 2026, evals/school/course-sites): 44 dates read,
every one the right day, and off some pages nothing at all. So what is read is offered as what was found, with the page's
own words beside it, and never said to be everything.

What keeps a wrong one out:
- a line with two dates, or one thing said to be due on two days anywhere on the site, is passed over;
- a weekday beside a date must be that date's own weekday, which is how last year's schedule is told from this one's;
- "3/4" is a date only where the page shows which way round it writes them;
- a date outside the course's own term is not this term's, and a page most of whose dates are is last year's: none of it is read;
- a date with no year under a heading that names a term ("Winter 2026") is of that term's year;
- a line about a week, a range, another weekday than its date's, or a day "after" something gives no day of its own;
- a line about work handed out, or about signing up, is not about when it is due; and a due date said to be moved is the day it was moved to.
(The last four, and more besides, since a review of 26 December 2026 read forty made-up lines wrong with the rule as first built.)
"""

from __future__ import annotations

import functools
import re
from datetime import date, datetime, timedelta

from . import markup, terms
from .grading import SHORT

MAX_LINE = 160  # characters of the page's own words kept beside a thing
MAX_NAME = 90
MAX_THINGS = 120
AROUND_DAYS = 200  # with no term to go by, how far from today a date may be

MONTHS = {name: at for at, name in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)(?![a-z])\.?"
WEEKDAY = r"(?:mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?|sun)(?:day)?(?![a-z])\.?"
DATE = re.compile(
    rf"(?i)(?:\b(?P<before>{WEEKDAY}),?\s+)?"
    # "Mon Oct, 19" is how some pages write it. Only after a weekday, which the day must then be: "due in October, 10 problems" has none.
    rf"(?:\b(?P<y0>20\d\d)-(?P<m0>\d\d)-(?P<d0>\d\d)\b|\b(?P<n1>{MONTH})(?(before),?)\s*(?P<d1>\d{{1,2}})(?:st|nd|rd|th)?(?!\d)(?!\s*(?:[ap]\.?m\b|:\d))|"
    # "2 March" is no date where a day follows the month: "Exam 2 March 17" is the 17th.
    rf"\b(?P<d2>\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<n2>{MONTH})(?!\s+\d{{1,2}}(?!\d)(?!\s*(?:[ap]\.?m\b|:\d)))|"
    rf"(?<![\d/.])(?P<a>\d{{1,2}})/(?P<b>\d{{1,2}})(?:/(?P<y3>\d{{4}}|\d\d))?(?![\d/]))(?:,?\s+(?P<y1>20\d\d)\b)?(?:,?\s*\(?(?P<after>{WEEKDAY})\)?)?")
TIME = re.compile(r"(?i)\b(?:(?P<h>\d{1,2})(?::(?P<m>\d\d))?\s*(?P<half>[ap])\.?m\b|(?P<h2>[01]?\d|2[0-3]):(?P<m2>[0-5]\d)\b|(?P<word>midnight|noon)\b)")

# "HW3" and "PS3", written as one word, are how many courses write them.
WORK_WORDS = r"(?:(?:homework|hwk?|lab|ps|pset|proj|project)\d{1,2}(?!\d)|homework|home work|hwk?|assignment|problem set|problem sheet|pset|proj(?:ect)?|lab(?: report| write-?up)?|essay|(?:\w+ )?paper|task|worksheet|reading response|response|discussion(?: post)?|report|proposal|milestone|draft|portfolio|write-?up|exercise|checkpoint)"
WORK = re.compile(rf"(?i)\b{WORK_WORDS}(?:s\b|\b)")
A_KIND = r"(?:\d{1,2}(?:st|nd|rd|th)|written|programming|coding|team|group|individual|final|weekly|online|take-home|midterm|reading|lab|class|extra credit|optional|first|second|third)"
NAMED_WORK = rf"(?:{A_KIND} ){{0,2}}{WORK_WORDS}s?"
# "Homework 3 due", "Essay 1 (rough draft) is due": the thing first. And "Due: Homework 3", the thing after.
DUE = re.compile(rf"(?i)\b(?P<what>{NAMED_WORK}\b[^|.;\n]{{0,40}}?)[\s,:–—-]*(?:[(\[]\s*|\b(?:is|are|will be)\s+)?\s*\bdue\b")
DUE_THEN = re.compile(rf"(?i)\bdue(?:\s+(?:today|in class|at the start of class))?\s*[:–—-]\s*(?P<what>{NAMED_WORK}\b[^|.;,\n(]{{0,30}})")
# A number that is part of a name, before a month: "Quiz 3 Jan" says no day.
NAMES_IT = re.compile(rf"(?i)(?:\b(?:{WORK_WORDS}s?|exam|midterm|quiz|test|final|prelim|weeks?|wk|lectures?|lec|class|chapter|ch|unit|part|section|module|day|no|number)\.?\s*|#\s*)$")
# A line with no day of its own: a week, a span of days, or a day told from another.
A_RANGE = re.compile(rf"(?i)^\s*(?:-|–|—|\bto\b|\bthrough\b|\bthru\b|\buntil\b)\s*(?:{WEEKDAY},?\s*)?(?:{MONTH}\s*)?\d{{1,2}}(?!\d|\s*(?:[ap]\.?m\b|:\d))")
# (Looked for with each date in the line written as "@": "next Tuesday, October 6" says its day, and "next Tuesday" doesn't.)
LOOSE = re.compile(rf"(?i)\b(?:next|following)\s+(?:class|week|lecture|meeting|time|day|month|session|section|lab|{WEEKDAY})(?![a-z])|\b(?:class|week|lecture|meeting|day|section)s? (?:after|before|from|following|later)\b|\bweek of\b|\b(?:after|before|since|until|from)\s+(?:the\s+)?@")
A_WEEKDAY = re.compile(rf"(?i)\b(?:{WEEKDAY}|(?:mon|tues|wednes|thurs|fri|satur|sun)days)")
WEEKS = re.compile(r"(?i)^\W*(?:weeks?|wks?)\b")
# Work being given out, or a day to do something else about it by: that line's day is not when it is due.
GIVEN_OUT = re.compile(r"(?i)\b(?:out|posted|releas(?:ed?|es)|assigned|distributed|available|opens?|sign-?\s?ups?|last day|returned|handed back|starts?|begins?)\b")
CALLED_OFF = re.compile(r"(?i)\b(?:cancel(?:l?ed|s)?|no longer|dropped|withdrawn|waived|not (?:required|graded))\b")
# "The lowest homework score is dropped" calls no homework off.
LOWEST_GOES = re.compile(r"(?i)\b(?:lowest|worst|scores?|grades?)\b[^.;|]{0,40}\bdropped\b|\bdropp?(?:ed|s|ing)?\s+(?:the\s+|your\s+)?(?:lowest|worst)\b")
MOVED = re.compile(r"(?i)\b(?:postponed|extended|extension|moved|pushed|rescheduled|delayed|changed|originally|previously|formerly|instead)\b|\bwas\b")
MOVED_TO = re.compile(r"(?i)\b(?:postponed|extended|moved|pushed(?: back)?|rescheduled|delayed|changed|now due)\s*(?:to|until|till|for|on|by)?\s*(?:the\s+)?$")
# What a bracket right after a day says of it: that it is the one that holds now ("Jan 22 (changed!)", "Jan 22 (was Jan 19)").
STANDS = re.compile(r"(?i)^\s*[(\[]\s*(?:(?:(?:due )?date |deadline )?(?:changed|extended|updated|revised)(?!\s+(?:to|until|till|from)\b)|new(?: (?:due )?date| deadline)?|(?:moved|pushed(?: back)?|changed|extended|postponed|rescheduled) from|was|originally|previously|formerly|instead of)\b[^)\]]*[)\]]")
# A sentence that goes on about the thing the one before it named.
GOES_ON = re.compile(r"(?i)^\W*(?:(?:the|this|that|its|new)\s+(?:new\s+)?(?:deadline|due\s+date|date|homework|hw|assignment|one|problem set|essay|lab|project|quiz|exam|midterm)\b|it\b|(?:now\s+)?(?:due|extended|postponed|cancell?ed|moved|withdrawn|rescheduled|delayed|changed)\b)")
# Several things said in one line, of which some are given out and some are due.
APART = re.compile(r"\s*[,;]\s+|\s+/\s+")
SAYS_DUE = re.compile(r"(?i)\bdue\b")
# Words about another time than this page's own: old exams, when the notes were written, when it was last changed.
ANOTHER_TIME = re.compile(r"(?i)\b(?:past|previous(?:ly)?|prior|old(?:er)?|earlier|former(?:ly)?|last|archives?d?|updated|revised|written|taken|taught|offered|offerings?|from|since|first|copyright|modified|created|thanks|adapted|based|sample|practice|solutions?)\b|©")
NOT_DUE = re.compile(r"(?i)\b(?:no|not|nothing|isn.t|never|without|was|were)\b(?:\s+\S+){0,4}\s*\bdue\b|\bno (?:homework|hw|assignment|lab|class)\b")
SAT = re.compile(r"(?i)^\W*(?:(?:the|our|your) )?(?P<what>(?:in-class |take-home |final |first |second |third )?(?:mid-?term|final|exam(?:ination)?|quiz|test|prelim)(?: exam(?:ination)?)?(?:\s*#?\s*\d{1,2}|\s+[IVX]{1,3})?)(?![\w-])")
# About an exam, or called final and no exam at all: a project, a talk, the week it is all in.
NOT_SAT = re.compile(r"(?i)\b(?:reviews?|solutions?|practice|sample|mock|covers?|topics?|overview|prep|no|projects?|presentations?|posters?|papers?|reports?|essays?|drafts?|demos?|portfolios?|grades?|weeks?|stud(?:y|ies)|sessions?|make-?ups?|format|info(?:rmation)?|conflicts?|regrades?|returned|discuss(?:ion)?|begins?|period|drop|withdraw|posted|released|out|sign-?\s?ups?|last|request|accommodations?|regist(?:er|ration)|closes?|opens?|deadlines?|available|assigned|cancel(?:l?ed|s)?|postponed|moved|rescheduled|was|no longer|weights?|worth|percent)\b")
# What sort of thing a row is, in a column of its own beside the one that names it: "Exam", then "Final Exam".
ONLY_SORT = re.compile(r"(?i)^\W*(?:exam(?:ination)?|quiz|test|midterm|final)\W*$")
ONLY_WORK = re.compile(rf"(?i)^\W*{WORK_WORDS}s?\W*$")
# "Due Tue, Oct 6" in a cell of its own, and what is due in the ones beside it, with no heads over the columns to say so.
CELL_DUE = re.compile(r"(?i)^\W*due\b")
A_PIECE = re.compile(r"(?i)^\W*(?:part|phase|stage|step|milestone|checkpoint)\s*#?\d")
# An exam with nothing in its name but which one it is: "Final", "Final Exam" and "The final examination" are one, sat on one day.
WHICH_EXAM = {"exam", "examination", "midterm", "final", "the", "course"}
HEAD_DUE = re.compile(r"(?i)^\W*(?:date\s+)?(?:due(?:\s+(?:dates?|by|on|today|in class|this week))?|deadlines?|(?:homework|hw|assignments?|work|problem sets?|labs?)\s+due)\W*$")
HEAD_NAME = re.compile(r"(?i)^\W*(?:assignments?|homeworks?|hw|names?|titles?|what|work|items?|tasks?|deliverables?|problem sets?|psets?|labs?|projects?|essays?|exams?)\s*(?:#|no\.?|number)?\W*$")
# A sentence ends at a stop before a capital, and not after "Jan." or "Fri.".
SENTENCE = re.compile(r"(?<!\bjan)(?<!\bfeb)(?<!\bmar)(?<!\bapr)(?<!\bjun)(?<!\bjul)(?<!\baug)(?<!\bsep)(?<!sept)(?<!\boct)(?<!\bnov)(?<!\bdec)(?<!\bmon)(?<!\btue)(?<!tues)(?<!\bwed)(?<!\bthu)(?<!thur)(?<!hurs)(?<!\bfri)(?<!\bsat)(?<!\bsun)(?<!\bno)[.;!]\s+(?=[A-Z(])", re.IGNORECASE)
# One family of names for the same weekly work: a course calls it by one of them, and its site by another.
WEEKLY = {"homework", "problem set", "assignment", "problem sheet"}
FAMILIES = ("lab", "reading response", "problem set", "problem sheet", "homework", "assignment", "worksheet", "discussion", "milestone", "checkpoint", "portfolio", "proposal", "response", "exercise", "project", "midterm", "essay", "paper", "draft",
            "report", "task", "quiz", "exam", "test", "final", "prelim")


def _weekday(word: str) -> int:
    return DAYS.index(word[:3].lower())


def _hits(text: str) -> list:
    """The dates a text writes, less a number that belongs to a name ("Quiz 3 Jan") and what only looks like one ("24/7", "10/15 points")."""
    return [hit for hit in DATE.finditer(text) if not (hit.group("d2") and NAMES_IT.search(text[:hit.start("d2")])) and hit.group(0).strip() != "24/7"
            and not (hit.group("a") and re.match(r"(?i)\s*(?:points?|pts?|marks?|%|of\b)", text[hit.end():]))]


def _order(text: str, fits=lambda month, day: True) -> str:
    """Which way round a page writes "3/4": "md" or "dm" where some date on it can only be read one way and is one of the course's days, else ""."""
    ways = set()
    for hit in _hits(text):
        if hit.group("a"):
            one, other = int(hit.group("a")), int(hit.group("b"))
            if one > 12 >= other > 0 and fits(other, one):
                ways.add("dm")
            elif other > 12 >= one > 0 and fits(one, other):
                ways.add("md")
    return ways.pop() if len(ways) == 1 else ""


class _Calendar:
    """What a date on one page can mean: the way round it writes them, the course's term, and today."""

    def __init__(self, text: str, now: datetime, span: tuple[date, date] | None):
        self.today, self.span = now.astimezone().date(), span
        self.order = _order(text, lambda month, day: any(self._fits(when) for year in (self.today.year - 1, self.today.year, self.today.year + 1) for when in [self._day(year, month, day)] if when))
        self.heading: tuple[int, str] | None = None  # the year and season of the term the nearest heading names
        self.others: set[str] = set()  # the dates that are another term's, or whose weekday is another year's, each once however often it is read

    def _day(self, year: int, month: int, day: int) -> date | None:
        try:
            return date(year, month, day)
        except ValueError:
            return None

    def _fits(self, day: date) -> bool:
        first, last = self.span or (self.today - timedelta(days=AROUND_DAYS), self.today + timedelta(days=AROUND_DAYS))
        return first <= day <= last

    def read(self, hit) -> date | None:
        told = hit.groupdict()
        ways: list[tuple[int, int]] = []
        year = 0
        if told["y0"]:
            year, ways = int(told["y0"]), [(int(told["m0"]), int(told["d0"]))]
        elif told["a"]:
            one, other = int(told["a"]), int(told["b"])
            year = int(told["y3"]) + (2000 if len(told["y3"]) == 2 else 0) if told["y3"] else 0
            ways = [(one, other)] if self.order == "md" else [(other, one)] if self.order == "dm" else [(one, other), (other, one)]
        else:
            ways = [(MONTHS[(told["n1"] or told["n2"])[:3].lower()], int(told["d1"] or told["d2"]))]
        year = int(told["y1"]) if told["y1"] else year
        word = told["before"] or told["after"]
        near = [self.today.year - 1, self.today.year, self.today.year + 1]
        if self.heading:  # under "Winter 2026", "Jan 15" is of 2026: read by today's year alone, last year's page was this year's
            near = [self.heading[0], *([self.heading[0] - 1] if self.heading[1] in ("winter", "spring") else [self.heading[0] + 1] if self.heading[1] in ("fall", "autumn") else [])]
        days = [day for month, on in dict.fromkeys(ways) for y in ([year] if year else near) for day in [self._day(y, month, on)] if day]
        if self.heading and not year:  # of those years, the one the season falls in
            days = [day for day in days if (day.year == self.heading[0]) or (day.month == 12 and self.heading[1] == "winter") or (day.month == 1 and self.heading[1] in ("fall", "autumn"))]
        fits = [day for day in days if self._fits(day)]
        right = [day for day in fits if not word or day.weekday() == _weekday(word)]
        if len(right) == 1:
            return right[0]
        if len(right) > 1:  # with no term to go by, the nearest year's; with the two ways round a "3/4" can be read, neither
            return min(right, key=lambda day: abs((day - self.today).days)) if len(ways) == 1 or len({(day.month, day.day) for day in right}) == 1 else None
        self.others.add(hit.group(0).casefold())
        return None


def _time(text: str) -> str:
    """The one time of day a line gives, as "23:59", or nothing where it gives none or two."""
    found = set()
    for hit in TIME.finditer(text):
        if hit.group("word"):
            found.add("23:59" if hit.group("word").lower() == "midnight" else "12:00")
            continue
        hour, minute = int(hit.group("h") or hit.group("h2")), int(hit.group("m") or hit.group("m2") or 0)
        if hit.group("h2") and hour < 13 and not hit.group("h2").startswith("0"):
            return ""  # "at 11:59", "by 5:00": of the morning or the evening isn't said
        if hit.group("half"):
            if not 1 <= hour <= 12:
                continue
            hour = hour % 12 + (12 if hit.group("half").lower() == "p" else 0)
        if hour < 24 and minute < 60:
            found.add(f"{hour:02d}:{minute:02d}")
    return found.pop() if len(found) == 1 else ""


def _title(words: str) -> str:
    """What a thing is called, from the words the page names it by."""
    said = " ".join(re.sub(r"[\[\](){}*]", " ", words).split()).strip(" ,:;–—-#")
    for hit in reversed(_hits(said)):  # "HW 2 Jan 26": its day is no part of its name
        if hit.start() and hit.end() == len(said):
            said = said[:hit.start()].rstrip(" ,:;–—-(")
    said = re.sub(r"(?i)\s+(?:is|are|will be|and|on|to be|which|that)$", "", said)
    return (said[:1].upper() + said[1:])[:MAX_NAME].strip()


def _called_off(words: str) -> bool:
    return bool(CALLED_OFF.search(LOWEST_GOES.sub(" ", words)))


def _named(words: str) -> bool:
    return bool(WORK.search(words))


def _cells(row: list) -> list[tuple[str, list[tuple[str, str]]]]:
    """A row's cells as their words, line by line, and the links in each."""
    out = []
    for cell in row:
        out.append((markup._shown(cell), [(" ".join(run["t"].split()), run["href"]) for run in cell if run.get("href") and not run.get("img")]))
    return out


def _link(title: str, words: str, links: list[tuple[str, str]]) -> str:
    """Where a thing's own page or sheet is: the link that names it, else the only one its words hold."""
    mine = kindred(title)
    for text, href in links:
        if mine and kindred(text) == mine or (len(text) > 3 and text.lower() in title.lower()):
            return href
    inside = [href for text, href in links if text and text in words]
    return inside[0] if len(set(inside)) == 1 else ""


class _Page:
    def __init__(self, blocks: list[dict], now: datetime, span, title: str = ""):
        self.title, self.blocks = title, markup.without_hidden(blocks)
        self.calendar = _Calendar(markup.text_of(self.blocks), now, span)
        self.things: list[dict] = []
        self.passed = 0
        self._own_term = None  # the term the page's own headings name, held while an "Old exams, Winter 2026" is gone through
        self._elsewhere = False

    def _dates(self, text: str) -> list[date | None]:
        """The days a text writes, each once; None for one that can't be told, and for a span of days."""
        found = []
        for hit in _hits(text):
            day = None if A_RANGE.match(text[hit.end():]) else self.calendar.read(hit)
            if day not in found:
                found.append(day)
        return found

    def _moved_to(self, words: str) -> date | None:
        """The day a line says its thing was moved to, where it says one."""
        days = [day for hit in _hits(words) if MOVED_TO.search(words[:hit.start()]) for day in [None if A_RANGE.match(words[hit.end():]) else self.calendar.read(hit)]]
        if not days:
            days = [self.calendar.read(hit) for hit in _hits(words) if STANDS.match(words[hit.end():])]
        return days[0] if len(days) == 1 else None

    def _days_for(self, words: str, row_dates: list) -> list:
        """The day that is for what these words name: one they write themselves, else their row's. Nothing where the words speak of another day."""
        moved = MOVED.search(words)
        if moved:
            day = self._moved_to(words)
            return [day] if day else []
        own = self._dates(words)
        days = own or row_dates
        bare = words
        for hit in reversed(_hits(words)):
            bare = f"{bare[:hit.start()]} @ {bare[hit.end():]}"
        if len(days) != 1 or days[0] is None or LOOSE.search(re.sub(r"\s+", " ", bare)):
            return []
        # A weekday said apart from the date is that date's own, or it is another day of that week: "HW 1 due Friday" in Monday's row.
        if any(_weekday(hit.group(0)) != days[0].weekday() for hit in A_WEEKDAY.finditer(bare)):
            return []
        out = GIVEN_OUT.search(words)
        if out:  # handed out and due in one line: only a day that follows "due" itself is the due day
            said = re.search(r"(?i)\bdue\b", words)
            first = next((hit.start() for hit in _hits(words)), -1)
            if not own or not said or not 0 <= first - said.end() <= 25 or GIVEN_OUT.search(words[said.end():first]):
                return []
        return days

    def _add(self, title: str, day: date, how: str, words: str, line: str, links) -> None:
        parts = [part for part in re.split(r"(?i)\s*(?:[,&+;]|\band\b)\s*", title) if part]
        if len(parts) > 1 and all(_named(part) or SAT.match(part) for part in parts):  # "Homework 2 and Lab 1 due Friday" is two things
            for part in parts:
                self._add(part, day, how, words, line, links)
            return
        name = _title(title)
        if name and len(self.things) < MAX_THINGS:
            self.things.append({"title": name, "due": day.isoformat(), "time": _time(words) if how == "due" else "", "how": how, "line": " ".join(line.split())[:MAX_LINE], "link": _link(name, words, links)})

    def _say(self, words: str, row_dates: list, line: str, links, cell: bool) -> None:
        """One sentence, or one line of a cell: what it says is due or sat, and the one day that is for it."""
        parts = [part for part in APART.split(words) if part.strip()]
        if len(parts) > 1 and any(_named(part) and GIVEN_OUT.search(part) and not SAYS_DUE.search(part) for part in parts) and any(_named(part) and SAYS_DUE.search(part) for part in parts):
            first = next(iter(_hits(words)), None)  # "Jan 26: HW 3 out, HW 2 due": a day the line begins with is for all of it
            lead = [self.calendar.read(first)] if first and not re.search(r"\w", words[:first.start()]) and not A_RANGE.match(words[first.end():]) else []
            for part in parts:
                if SAYS_DUE.search(part):
                    self._say(part, row_dates or [day for day in lead if day], line, links, cell)
            return
        if _called_off(words) or (NOT_DUE.search(words) and not self._moved_to(words)):
            return
        due = [hit.group("what") for hit in DUE.finditer(words)] or [hit.group("what") for hit in DUE_THEN.finditer(words)]
        sat = None
        if not due:
            hit = SAT.match(words)
            rest = words[hit.end():] if hit else ""
            when = next(iter(_hits(rest)), None)
            # In a cell of its own an exam is named and no more; in a sentence, its day follows close behind it.
            if hit and not NOT_SAT.search(words) and (len(rest) <= 60 if cell and not when else bool(when) and when.start() <= 40):
                sat = hit.group("what")
        if not due and sat is None:
            return
        days = self._days_for(words, row_dates)
        if not days or len(due) > 1:
            self.passed += 1
            return
        self._add(due[0] if due else sat, days[0], "due" if due else "on", words, line, links)

    @staticmethod
    def _called(row: list, due: int) -> tuple[str, list] | None:
        """What a row's thing is called, in the cells beside its day: by the one that names it, before one that only says what sort it is.
        "Project", then "Part 1 - Outline", is the project's part."""
        beside = [(text, links) for nth, (text, links) in enumerate(row) if nth != due and text]
        named = [one for one in beside if _named(one[0]) or SAT.match(one[0])]
        whole = [one for one in named if not ONLY_SORT.match(one[0]) and not ONLY_WORK.match(one[0])]
        piece = next((one for one in beside if A_PIECE.match(one[0])), None)
        sort = next((one for one in named if ONLY_WORK.match(one[0])), None)
        if piece and sort and whole in ([], [piece]):
            return f"{sort[0].strip()} {piece[0]}", piece[1]
        return (whole or named or [None])[0]

    def _table(self, rows: list) -> None:
        cells = [_cells(row) for row in rows]
        head = next((at for at, row in enumerate(cells[:3]) if any(HEAD_DUE.match(text) for text, _ in row)), None)
        due_at = [at for at, (text, _) in enumerate(cells[head]) if HEAD_DUE.match(text)] if head is not None else []
        name_at = next((at for at, (text, _) in enumerate(cells[head]) if at not in due_at and HEAD_NAME.match(text)), None) if head is not None else None
        # A table laid out by weeks says which week a thing is of, and not which day: a row's date there is its Monday.
        named_days = any(sum(1 for text, _ in row if re.fullmatch(rf"(?i)\W*{WEEKDAY}\W*", text)) >= 2 for row in cells[:3])
        starts = [days[0] for row in cells for days in [self._dates(" | ".join(text for text, _ in row[:3]))] if len(days) == 1 and days[0]]
        # A class that meets once a week has its days a week apart too, and they are the class's: a week begins on a Monday, or a Sunday.
        weeks = len(starts) >= 2 and starts[0].weekday() in (0, 6) and all((later - one).days % 7 == 0 for one, later in zip(starts, starts[1:]))
        weekly = weeks and any(WEEKS.match(text) for row in cells[:2] for text, _ in row[:2])
        for at, row in enumerate(cells):
            if head is not None and at <= head:
                continue
            line = " | ".join(text for text, _ in row if text)
            handled = set()
            of_a_week = named_days or weekly or any(_hits(text) and (WEEKS.match(text) or (weeks and re.match(r"^\W*\d{1,2}\W*\(", text))) for text, _ in row) or \
                any(_hits(text) and nth < len(cells[0]) and WEEKS.match(cells[0][nth][0]) for nth, (text, _) in enumerate(row))
            own_due = [nth for nth, (text, _) in enumerate(row) if CELL_DUE.match(text) and _hits(text) and not _named(text)] if head is None and len(row) > 1 else []
            due = due_at[0] if len(due_at) == 1 and due_at[0] < len(row) else own_due[0] if len(own_due) == 1 else None
            if due is not None:
                text, links = row[due]
                handled.add(due)
                if _hits(text):  # a column of due dates: the thing is named in another
                    named = row[name_at] if name_at is not None and name_at < len(row) else self._called(row, due)
                    title = named[0].split("\n")[0].strip() if named else ""
                    if title and re.fullmatch(r"#?\d{1,2}", title):  # "3", under a column called Homework
                        title = f"{cells[head][name_at][0].strip(' #:').rstrip('s')} {title.strip('#')}"
                    days = self._days_for(text, [])
                    if title and (_named(title) or SAT.match(title) or (name_at is not None and _named(cells[head][name_at][0]))) and not _hits(title) and not _called_off(title + " " + text):
                        if days:
                            self._add(title, days[0], "due", text, line, named[1])
                        else:
                            self.passed += 1
                    handled |= set(range(len(row)))
                elif text and _named(text):  # a column of what is due that day
                    dates = [] if of_a_week else self._dates(line)
                    for words in [each for each in text.split("\n") if _named(each)]:
                        days = [] if NOT_DUE.search(words) or _called_off(words) else self._days_for(words, dates)
                        if days:
                            self._add(re.sub(r"(?i)\s*\bdue\b\s*$", "", words), days[0], "due", words, line, links)
                        else:
                            self.passed += 1
            row_dates = self._dates(line) if len(handled) < len(row) and not of_a_week else []
            if any(SAT.match(text) and not ONLY_SORT.match(text) and not NOT_SAT.search(text) for text, _ in row):
                handled |= {nth for nth, (text, _) in enumerate(row) if ONLY_SORT.match(text)}
            for nth, (text, links) in enumerate(row):
                if nth not in handled:
                    # A line without a day of its own goes by its cell's, as in a page laid out like a calendar, and then by its row's.
                    own = self._dates(text) if "\n" in text else []
                    for words in text.split("\n"):
                        self._say(words, own or row_dates, text if own or len(row_dates) > 1 else line, links, cell=len(row) > 1)

    def _term_of(self, words: str, heads: bool) -> None:
        """A heading, a title or a short line of its own that names a term: what follows is of that term's year. A line that only speaks of
        one ("Past offerings: Winter 2026", "The notes were written in Spring 2025.") says nothing of the page: one of them took every
        date off a course's list. Under a heading of old things ("Old exams, Winter 2026") that term holds until the next heading."""
        told = terms.said(words) if len(words) <= 120 else ""
        found = re.match(r"^(\d{4})-(\w+)$", told or "")
        aside = bool(ANOTHER_TIME.search(words)) or len(set(re.findall(r"20\d\d", words))) > 1
        if heads and self._elsewhere:
            self._elsewhere, self.calendar.heading = False, self._own_term
        if not found or (aside and not heads) or (not heads and (re.search(r"[.!?]\s*$", words) or len(words.split()) > 10)):
            return
        self.calendar.heading = (int(found.group(1)), found.group(2))
        if aside:
            self._elsewhere = True
        else:
            self._own_term = self.calendar.heading

    def read(self) -> None:
        if not ANOTHER_TIME.search(self.title):
            self._term_of(self.title, True)
        for block in self.blocks:
            if block.get("kind") == markup.HEAD or (block.get("kind") == markup.P and not _hits(markup.line_of(block))):
                self._term_of(markup.line_of(block), block.get("kind") == markup.HEAD)
            if block.get("kind") == markup.TABLE:
                self._table(block.get("rows", []))
                continue
            links = [(" ".join(run["t"].split()), run["href"]) for run in block.get("runs", []) if run.get("href") and not run.get("img")]
            for part in markup.line_of(block).split("\n"):
                said = [words for words in SENTENCE.split(part) if words and words.strip()]
                for nth, words in enumerate(said):
                    # "Homework 1 is due Jan 19. The deadline has been extended to Jan 22." is one thing said in two sentences.
                    after = said[nth + 1] if nth + 1 < len(said) else ""
                    if after and not _named(after) and not SAT.match(after) and (GOES_ON.match(after) or _hits(after)) and (MOVED.search(after) or _called_off(after)):
                        words = f"{words.rstrip(' .')} {after}"
                    self._say(words, [], words, links, cell=False)


def slug(title: str) -> str:
    """A thing's name as its id holds it."""
    return "-".join(re.findall(r"[^\W_]+", title.casefold()))[:80]


def read(pages: list[dict], now: datetime, span: tuple[date, date] | None = None) -> dict:
    """What a course's own pages say is due, or sat: {"things": each {"title", "due" (a day), "time", "how" ("due", "on"), "line", "link",
    "page"}, "passed": lines passed over, "stale": whether the pages are another term's}. `pages`: each {"url", "blocks"}."""
    things, passed, other = [], 0, 0
    for page in pages:
        one = _Page(page["blocks"], now, span, page.get("title", ""))
        one.read()
        other, passed = other + len(one.calendar.others), passed + one.passed
        things += [{**thing, "page": page["url"]} for thing in one.things]
    if other > len(things) and other >= 3:
        return {"things": [], "passed": passed + len(things), "stale": True}
    by_name: dict = {}
    for thing in things:  # "HW 3" on one page and "Homework 3: Series" on another are one
        by_name.setdefault(kindred(thing["title"]) or slug(thing["title"]), []).append(thing)
    kept = []
    for same in by_name.values():
        if len({thing["due"] for thing in same}) > 1:
            passed += len(same)  # two days for one name: which of them holds can't be told, or it is a thing of every week
            continue
        # Said more than once: by its fuller name, with the time and the link of whichever line gives one.
        best = dict(max(same, key=lambda thing: len(thing["title"])))
        for name in ("time", "link"):
            told = {thing[name] for thing in same if thing[name]}
            best[name] = told.pop() if len(told) == 1 else best[name] if name == "link" else ""
        kept.append(best)
    return {"things": sorted(kept, key=lambda thing: (thing["due"], thing["title"])), "passed": passed, "stale": False}


def _words(title: str) -> list[str]:
    said = re.findall(r"\d+[a-z](?![^\W_])|\d+|[^\W\d_]+", title.casefold())  # "1b" is one word: "Task 1b" and "Task 1c" are two
    out: list[str] = []
    for word in said:
        out += SHORT.get(word, word).split()
    return out


# A piece of a thing, or something done about it, that has a day of its own: "Essay 1 outline" is no "Essay 1".
A_STAGE = re.compile(r"\b(?:outline|proposal|peer|self|assessment|evaluation|revision|revised?|rewrite|correction|reflection|survey|feedback|presentation|slide|solution|bibliography|abstract|plan|bonus|retake|make ?up|optional|"
                     r"topic|thesis|part|rough|resubmission|resubmit|signup|check|extra|pre|post)\b(?: \w\b)?")


def named_on(pages: list[dict], title: str) -> bool:
    """Whether a course's pages still name a thing, whatever they say of it but that it is called off."""
    mine, whole = kindred(title), " ".join(title.casefold().split())
    for page in pages:
        for part in markup.text_of(markup.without_hidden(page["blocks"])).split("\n"):
            for said in SENTENCE.split(part):
                text = " ".join((said or "").casefold().split())
                if _called_off(text):
                    continue
                if whole in text or (mine and any(kindred(hit.group(0)) == mine for hit in re.finditer(rf"(?i)\b(?:{WORK_WORDS}|exam|midterm|quiz|test)s?\s*#?\s*\d{{1,2}}[a-z]?\b", text))):
                    return True
    return False


def kindred(title: str) -> tuple[str, str] | None:
    """A numbered thing by what it is and its number, however its number is written: "HW 3", "Homework #3: Integrals" and "Homework 03"
    are ("homework", "3"). None for one with no number, or with a second kind in its name ("Lab 2 quiz" is no "Lab 2"). A piece of it
    says which ("Essay 1 outline" is ("essay", "1 outline")), so it is never taken for the whole."""
    return _kindred(str(title or ""))


@functools.lru_cache(maxsize=8192)  # the same names, at every listing
def _kindred(title: str) -> tuple[str, str] | None:
    words = [word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word for word in _words(title)]
    text = " ".join(words)
    found = None
    for family in FAMILIES:
        hit = re.search(rf"\b{family}(?: (?:report|post|exam|number|no|sheet))? (\d+[a-z]?)\b", text)
        if hit:
            found = (family, hit.group(1).lstrip("0") or "0", hit)
            break
    if not found:
        return None
    rest = text[:found[2].start()] + " " + text[found[2].end():]
    if any(re.search(rf"\b{family}\b", rest) for family in FAMILIES if family not in found[2].group(0)):
        return None
    pieces = sorted({hit.group(0) for hit in A_STAGE.finditer(rest)})
    return found[0], " ".join([found[1], *pieces])


def _which_exam(title: str) -> set | None:
    words = set(_words(title))
    return words - {"exam", "examination", "the", "course"} if words and words <= WHICH_EXAM else None


def same(one: str, other: str, same_day: bool) -> bool:
    """Whether a thing a course's website names is one its course site lists: the same kind and number; or, on the same day, both the
    course's weekly work with one number, whichever of its names each uses ("Homework 3", "Problem set 3"), or an exam one of them only
    calls an exam ("Final" and "Final exam")."""
    if same_day:
        this, that = _which_exam(one), _which_exam(other)
        if this is not None and that is not None:
            return this <= that or that <= this
    mine, theirs = kindred(one), kindred(other)
    if not mine or not theirs or mine[1] != theirs[1]:
        return False
    return mine[0] == theirs[0] or (same_day and mine[0] in WEEKLY and theirs[0] in WEEKLY)
