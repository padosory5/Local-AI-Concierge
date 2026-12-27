"""Which quarter or semester a course is of, and which one is now.

The user, 23 December 2026, on their own school work: courses of quarters long over stood among this
quarter's on the Assignments page and under Grades. Gradescope's check reads the two newest terms it
lists, and a thing with no date never leaves a list. They asked for this quarter only, with the others
to be chosen by name ("Spring 2024, Winter 2024").

A place says a term by its name ("Fall 2026", "Autumn 2026", "AUT26") and sometimes by its dates. Code
decides, and no model is asked:

- Two names are one term when they say the same season and year, whichever word a place uses for it.
- The term that is now is the one in progress by its dates; else the newest that has begun; else the
  first to come.
- A term is past when its dates say it is over, or, with no dates, when it is older than the one that
  is now. One still to come is never past, and neither is one nothing can place.
- The newest term that has begun is past too once it is over (`ended`), though the next has yet to begin:
  that is a break (`lull`), and nothing is now. Until 27 December 2026 it stayed the one that is now until
  the next began. The user, that day: "Since the quarter is over it should'nt display the older courses
  anymore ... During breaks it shouldn't display any assignments on it."

A name with no season and no dates (a school's "Default Term") can't be placed: its courses count as
now, as the course site itself shows them.

A school's dates for a term are not always the days it is taught. The user's own school (24 December
2026) gives each quarter the days its courses can be opened, from a year before it begins: by those
dates the winter quarter had been "in progress" for a year, the autumn quarter was "over" the morning
its grades began to be posted, and the term that was "now" was a year-long training's. So where a
term's name says a season and a year, its dates are believed only when its first day falls near that
season (`_dates`); otherwise the name decides. And a term named for a season is the one that is now
before one that is not.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

MAX_NAME = 60
MAX_TERMS = 40

# A season by the words schools write it with: what it is called here, how far into its year it falls, and the
# earliest month one of that name begins anywhere (a semester's "Spring" begins in January).
SEASONS = {
    "winter": ("winter", 0.0, 1), "win": ("winter", 0.0, 1), "wi": ("winter", 0.0, 1), "wtr": ("winter", 0.0, 1),
    "spring": ("spring", 0.2, 1), "spr": ("spring", 0.2, 1), "sp": ("spring", 0.2, 1),
    "summer": ("summer", 0.45, 5), "sum": ("summer", 0.45, 5), "su": ("summer", 0.45, 5),
    "fall": ("fall", 0.7, 8), "fa": ("fall", 0.7, 8), "autumn": ("fall", 0.7, 8), "aut": ("fall", 0.7, 8), "au": ("fall", 0.7, 8),
}
_WORD = "|".join(sorted(SEASONS, key=len, reverse=True))
# What schools write between a season and its year ("Fall Semester 2026", "Summer Session II 2026"). Read as no term at all, such a
# course never met the other place's "Fall 2026", and its exams there were left out of its grade with nothing said (review, 26 December 2026).
_BETWEEN = r"(?:[\s'’_-]*(?:semester|quarter|trimester|term|session|sem|qtr|full|half|first|second|[ivx]{1,3}|[a-d]|[1-3])(?![a-z\d]))*"
SEASON_YEAR = re.compile(rf"(?i)(?<![a-z])({_WORD})\.?{_BETWEEN}[\s'’_-]*(\d{{4}}|\d{{2}})(?!\d)")
YEAR_SEASON = re.compile(rf"(?i)(?<!\d)(\d{{4}})[\s_-]*({_WORD})(?![a-z])")
SEMESTER = re.compile(r"(?<!\d)(\d{4})\D{0,4}([12])\s*학기")  # "2026년 2학기"


def _named(name: str):
    """The season and year a term's name says, or nothing."""
    found = SEASON_YEAR.search(name)
    if found:
        year = int(found.group(2))
        return SEASONS[found.group(1).lower()], year + 2000 if year < 100 else year
    found = YEAR_SEASON.search(name)
    if found:
        return SEASONS[found.group(2).lower()], int(found.group(1))
    found = SEMESTER.search(name)
    if found:
        return (("spring", 0.15, 2) if found.group(2) == "1" else ("fall", 0.65, 8)), int(found.group(1))
    return None


def _when(text) -> datetime | None:
    try:
        when = datetime.fromisoformat(str(text or "").strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def _stamp(when: datetime | None) -> str:
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if when else ""


def key_of(name) -> str:
    """What a term goes by here: its season and year ("2026-fall") where its name says them, else the name itself."""
    name = " ".join(name.split())[:MAX_NAME] if isinstance(name, str) else ""
    said = _named(name)
    return f"{said[1]}-{said[0][0]}" if said else name.lower()


def said(name) -> str:
    """The key of the season and year said anywhere in a name ("BIO 201 A Au 26" says "2026-fall"), or "" where none is."""
    found = _named(" ".join(name.split())[:MAX_NAME * 4]) if isinstance(name, str) else None
    return f"{found[1]}-{found[0][0]}" if found else ""


def without(name) -> str:
    """A name less the season and year it says, so "Au 26" is not read for a section of a course."""
    text = name if isinstance(name, str) else ""
    for words in (YEAR_SEASON, SEASON_YEAR, SEMESTER):
        text = words.sub(" ", text)
    return " ".join(text.split())


def believed(name, start="") -> bool:
    """Whether a term's first day, as its place gives it, can be gone by."""
    return _dates({"name": name if isinstance(name, str) else "", "start": start, "end": ""})[0] is not None


def _on_quarters(year: int, among) -> bool:
    """Whether a school is on quarters, as its terms about that year tell: it has a winter one, that is no two weeks of January
    beside a semester. One winter term of years ago says nothing: by it a school on semesters had its spring begin in March."""
    for one in among or ():
        named = _named(one.get("name", ""))
        if named and named[0][0] == "winter" and abs(named[1] - year) <= 1:
            start, end = _dates(one)
            if not (end and (end.year, end.month) <= (named[1], 1)) and not (start and end and (end - start).days < 45):
                return True
    return False


def begins(name, start="", terms=()) -> datetime | None:
    """The day a term begins, or may: its first day where that can be believed, else the first of the earliest month a season
    of that name begins, or, among `terms` with a winter one (a school on quarters), the day its spring or summer can begin.
    None for a term nothing places."""
    first = _dates({"name": name if isinstance(name, str) else "", "start": start, "end": ""})[0]
    if first:
        return first
    found = _named(name) if isinstance(name, str) else None
    if found and found[0][0] in ("spring", "summer") and _on_quarters(found[1], terms):
        return datetime(found[1], *BEGINS_ON_QUARTERS[found[0][0]], tzinfo=timezone.utc)
    return datetime(found[1], found[0][2], 1, tzinfo=timezone.utc) if found else None


def made(name, start="", end="", closed=False) -> dict | None:
    """One term as a place told it: its name, its key, its dates where the place gave them, and whether the place itself
    says that every course of it is over (`closed`)."""
    name = " ".join(name.split())[:MAX_NAME] if isinstance(name, str) else ""
    first, last = _when(start), _when(end)
    if first and last and last < first:
        first, last = None, None  # dates that can't be a term's are no dates
    return {"name": name, "key": key_of(name), "start": _stamp(first), "end": _stamp(last), **({"closed": True} if closed is True else {})} if name else None


def gather(told) -> list[dict]:
    """Every term the places told of, each once: the first name given, the earliest start and the latest end, and closed where one says so."""
    terms: dict[str, dict] = {}
    for one in told if isinstance(told, list) else []:
        term = made(one.get("name"), one.get("start"), one.get("end"), one.get("closed")) if isinstance(one, dict) else None
        if term is None:
            continue
        kept = terms.setdefault(term["key"], term)
        if kept is not term:
            if term["start"] and (not kept["start"] or term["start"] < kept["start"]):
                kept["start"] = term["start"]
            if term["end"] and (not kept["end"] or term["end"] > kept["end"]):
                kept["end"] = term["end"]
            if term.get("closed"):
                kept["closed"] = True
        if len(terms) >= MAX_TERMS:
            break
    return list(terms.values())


NEAR_BEFORE, NEAR_AFTER = 3, 5  # months: how far from the season its name says a term's first day may fall and still be believed
LASTS = 6  # months: and how long after that season's first month a term's last day may fall and still be believed by itself
# The day a term may be taken to have begun by its name alone, (month, day). A school with a winter term of its own is on quarters:
# its spring begins as winter ends, and its summer in June. By "Spring begins in January", the user's own winter work left the
# list the day a spring course appeared, with its finals still to come (review, 26 December 2026).
BEGINS = {"winter": (1, 1), "spring": (1, 1), "summer": (5, 15), "fall": (8, 15)}
BEGINS_ON_QUARTERS = {**BEGINS, "spring": (3, 20), "summer": (6, 15)}


# The day after which a term told by its name alone may be taken to be over, (month, day): late, since schools differ (a winter term
# runs to April at some), and only with nothing due in it for a week and nothing to come (`ended`).
ENDS = {"winter": (4, 30), "spring": (6, 20), "summer": (9, 5), "fall": (12, 24)}


def _dates(term: dict) -> tuple[datetime | None, datetime | None]:
    """A term's first and last day, where they can be believed. One whose name says a season and a year is believed only
    when its first day falls near that season: dates far from it are the days its courses can be opened, not the days it
    is taught, and are passed over. Its last day is believed by itself, where it falls within the months a term of that season lasts:
    such a school opens a course early and closes it when it is over."""
    start, end = _when(term.get("start")), _when(term.get("end"))
    said = _named(term.get("name", ""))
    if said and (start or end):
        months = lambda day: day.year * 12 + day.month - 1  # noqa: E731
        begins = said[1] * 12 + said[0][2] - 1  # the earliest month a season of that name begins, counted in months
        # (A winter term named by the December it begins in: "Winter 2026", 14 December to 15 January.)
        december = bool(start) and said[0][0] == "winter" and start.year == said[1] and start.month >= 11
        if start and not december and not begins - NEAR_BEFORE <= months(start) <= begins + NEAR_AFTER:
            start = None
        if end and not start and not begins <= months(end) <= begins + LASTS:
            end = None
    return start, end


def order(term: dict) -> float | None:
    """Where a term falls among the others: by the day it begins, else by what its name says. None for one nothing places."""
    start, end = _dates(term)
    if start:
        return start.year + (start.timetuple().tm_yday - 1) / 366
    said = _named(term.get("name", ""))
    if said:
        return said[1] + said[0][1]
    return end.year + (end.timetuple().tm_yday - 1) / 366 - 0.25 if end else None


def _begun(term: dict, now: datetime, terms: list[dict] | tuple = ()) -> bool:
    """Whether a term has begun: by its first day, else by what its name says among the other terms there are."""
    start, end = _dates(term)
    if start:
        return start <= now
    said = _named(term.get("name", ""))
    if not said:
        return bool(end)
    month, day = (BEGINS_ON_QUARTERS if _on_quarters(said[1], terms) else BEGINS)[said[0][0]]
    if (now.year, now.month, now.day) < (said[1], max(month, said[0][2] if said[0][0] == "spring" else 1), day):
        return False
    # Not while an earlier term is still going by its own last day.
    mine = order(term)
    return not any(one.get("key") != term.get("key") and _named(one.get("name", "")) and (_dates(one)[1] or now) > now and order(one) < mine for one in terms)


def now_of(terms: list[dict], now: datetime) -> str:
    """The key of the term that is now, or "" where no term can be placed."""
    placed = [term for term in terms if order(term) is not None]
    seasonal = [term for term in placed if _named(term.get("name", ""))]
    for among in (seasonal, placed):  # a quarter or a semester before a term that is neither (a year-long training's)
        going = [term for term in among if all(_dates(term)) and _dates(term)[0] <= now <= _dates(term)[1]]
        begun = [term for term in among if _begun(term, now, terms)]
        for pool in (going, begun):
            if pool:
                return max(pool, key=order)["key"]
    return min(placed, key=order)["key"] if placed else ""


def ended(term: dict, now: datetime) -> bool:
    """Whether the newest term that has begun is over, with the next still to begin. By its last day, or by its course site's own word
    that every course of it is over (`closed`); and by its name alone only once it is late for a term of that season and nothing has
    been due in it for a week (`lately`). Not while work of it is still to come (`soon`), since some schools end a term with its last
    class and its finals come after; unless its last day and its site both say it is over, when a thing dated wrongly is no work."""
    end = _dates(term)[1]
    over, closed = bool(end) and end < now, term.get("closed") is True
    if over and closed:
        return True
    if term.get("soon"):
        return False
    if over or closed:
        return True
    said = _named(term.get("name", ""))
    return bool(said) and not end and not term.get("lately") and (now.year, now.month, now.day) > (said[1], *ENDS[said[0][0]])


def is_past(term: dict, current: str, now: datetime, terms: list[dict] | None = None) -> bool:
    """Whether a term is over. Told by its name alone, never one with work still to come (`busy`, as the places list it), unless it
    is of a year long gone. `current`: the newest that has begun, which is over in a break (`ended`)."""
    if not current:
        return False
    if term["key"] == current:
        return _begun(term, now, terms or ()) and ended(term, now)
    start, end = _dates(term)
    if end:
        return end < now
    if start and start > now:
        return False
    here, mine = next((order(one) for one in terms or [] if one["key"] == current), None), order(term)
    if term.get("busy") and here is not None and mine is not None and here - mine < 1:
        return False
    return mine is not None and here is not None and mine < here


def is_coming(term: dict, current: str, now: datetime, terms: list[dict] | None = None) -> bool:
    """Whether a term has yet to begin: not the one that is now, not over, and not begun by its dates or by what its name
    says. The user's winter course stood among autumn's on 24 December 2026: "Idk why its in Autumn 2026". One nothing can place
    ("Default Term") is never said to be coming: it stands with this term's."""
    return bool(current) and term["key"] != current and order(term) is not None and not is_past(term, current, now, terms) and not _begun(term, now, terms or ())


def listed(terms: list[dict], now: datetime) -> list[dict]:
    """The terms for a page to choose among, newest first: [{"key", "name", "current", "past", "coming"}]. In a break none is current."""
    current = now_of(terms, now)
    rows = [{"key": term["key"], "name": term["name"], "current": term["key"] == current, "past": is_past(term, current, now, terms), "coming": is_coming(term, current, now, terms)} for term in terms]
    for row in rows:
        row["current"] = row["current"] and not row["past"]
    placed = {term["key"]: order(term) for term in terms}
    return sorted(rows, key=lambda row: (placed[row["key"]] is None, -(placed[row["key"]] or 0), row["name"]))


def lull(terms: list[dict], now: datetime) -> dict | None:
    """The break there is, or None while a term is going: {"over": {"key", "name"}, "next": {"key", "name", "begins"}}. `next` is the first
    term to come that a place tells of, or None; and `begins` its first day where that can be believed, or ""."""
    current = now_of(terms, now)
    over = next((term for term in terms if term["key"] == current and is_past(term, current, now, terms)), None)
    if over is None:
        return None
    after = min((term for term in terms if is_coming(term, current, now, terms)), key=order, default=None)
    named = lambda term: {"key": term["key"], "name": term["name"]}  # noqa: E731
    return {"over": named(over), "next": {**named(after), "begins": _stamp(_dates(after)[0])} if after else None}


def practice_names(now: datetime) -> tuple[str, str]:
    """Made-up names for a practice run: the term that is now, and the one before it."""
    here = now.astimezone()
    return (f"Fall {here.year}", f"Spring {here.year}") if here.month >= 8 else (f"Spring {here.year}", f"Fall {here.year - 1}")


def practice_next(now: datetime) -> str:
    """A made-up name for the term after the one that is now."""
    here = now.astimezone()
    return f"Spring {here.year + 1}" if here.month >= 8 else f"Fall {here.year}"


def past_keys(terms: list[dict], now: datetime) -> set[str]:
    return {row["key"] for row in listed(terms, now) if row["past"]}


def coming_keys(terms: list[dict], now: datetime) -> set[str]:
    return {row["key"] for row in listed(terms, now) if row["coming"]}
