"""Which of a place's groups is one course's own: a lecture site's folders, told by their names.

The user, 24 December 2026, chose to have their lectures read Panopto's own way, with one yes for the term: Noir
finds each course's folder itself and asks only where no one folder fits. Code decides, from names alone, and no
model is asked:

- A folder is a course's when it says the course's code as whole words ("BIO 201 A" in "BIO-201-A Au 26:
  Introductory Biology"), or its code without the section where the folder names no other section, or, last, its
  whole title.
- One that says another quarter is another quarter's, and is never taken.
- One that says this quarter comes before one that says none. One that says none is taken only once a lecture of
  this quarter is seen in it: a folder is often used again year after year.
- Where two fit equally well, nothing is taken and the user is asked: another course's lectures in this one's
  folder would be read as this one's.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from . import terms

MAX_LOOKED = 4  # folders looked into to tell one that is used now from one that isn't
RECENT_DAYS = 150  # how far back a course's lectures go where no place says which quarter it is of
BEFORE_DAYS = 14  # a quarter's first lecture can be put up a little before the quarter begins
A_SECTION = re.compile(r"(?!(?:by|of|in|on|at|to|is|as|an|or|if|no|my|we|vs|dr|ta|hw|ch|wk)$)[a-z]{1,2}\d{0,2}|\d{1,3}")
A_TITLE = 10  # letters: a title shorter than this names nothing by itself
SAYS_SECTION = {"section", "sections", "sec", "sect", "lecture", "lectures", "lec", "class"}  # what may stand between a course's code and its section


def _runs(text) -> list[str]:
    """A name as its runs of letters and digits, however it is punctuated: "BIO-201-A" is bio, 201, a."""
    return re.findall(r"[^\W_]+", str(text or "").casefold())


def _at(runs: list[str], wanted: str) -> tuple[int, int] | None:
    """Where in a name something stands as whole runs: "bio201a" in bio, 201, a; never inside a longer run ("BIO 20" in "BIO 205")."""
    for start in range(len(runs)):
        said = ""
        for end in range(start, len(runs)):
            said += runs[end]
            if said == wanted:
                return start, end + 1
            if not wanted.startswith(said):
                break
    return None


def without_section(code: str) -> str:
    """A course's code without the section at its end: "BIO 201 A" is a section of "BIO 201". "" where it names none."""
    parts = terms.without(str(code or "")).split()
    if len(parts) > 2 and A_SECTION.fullmatch(parts[-1].casefold()) and any(ch.isdigit() for ch in parts[-2]):
        return " ".join(parts[:-1])
    return ""


def title_of(course: dict) -> str:
    """What a course is called beside its code and its quarter: "BIO 201 A Au 26: Introductory Biology" is "introductory biology"."""
    runs = _runs(terms.without(course.get("full", "")))
    for code in (terms.without(course.get("name", "")), without_section(course.get("name", ""))):
        found = _at(runs, "".join(_runs(code))) if code else None
        if found:
            runs = runs[:found[0]] + runs[found[1]:]
            break
    return " ".join(runs)


def words_for(course: dict) -> list[str]:
    """What a place is asked for, in turn, until something fits: the course's code, the code without its section, its title."""
    title = title_of(course)
    asked = [terms.without(course.get("name", "")) or course.get("name", ""), without_section(course.get("name", "")), title if len(title) >= A_TITLE and " " in title else ""]
    return [one for at, one in enumerate(asked) if one and one not in asked[:at]]


def _section_in(runs: list[str], found: tuple[int, int]) -> str:
    """The section a folder's name says beside a course's code: after it, past a word that only says so ("BIO 201 Section B", "BIO-201-LEC-002"),
    or a letter by itself before it ("B: BIO 201")."""
    at = found[1]
    while at < len(runs) and runs[at] in SAYS_SECTION:
        at += 1
    if at < len(runs) and A_SECTION.fullmatch(runs[at]):
        return runs[at]
    return runs[found[0] - 1] if found[0] == 1 and re.fullmatch(r"[a-z]", runs[0]) else ""


def _names_another(runs: list[str], name: str = "") -> bool:
    """Whether what is left of a folder's name says another course's code ("CHEM 142 and BIO 201 study group"). `name`: the whole of it as it
    is written, where a word with one capital and a number after it is a room ("BIO 201 Kane 120") unless something joins the two."""
    if re.search(r"[A-Z]{2}", name) and not re.search(r"(?i)\band\b|[&/+,]", name):
        runs = [one for one in runs if not re.search(rf"\b{re.escape(one.capitalize())}\b", name) or one.isdigit()]
    return any(re.fullmatch(r"[a-z]{2,8}", one) and one not in SAYS_SECTION and re.fullmatch(r"\d{3,4}[a-z]?", other) for one, other in zip(runs, runs[1:]))


def fit(course: dict, group: dict) -> tuple[bool, int] | None:
    """How well one group's name fits a course: (whether it says the course's quarter, how closely it names the course).
    None for a group that is not the course's, or that says another quarter."""
    name = str(group.get("name") or "")
    says = terms.said(name) or terms.said(group.get("parent") or "")
    mine = terms.said(course.get("term") or "")
    if says and mine and says != mine:
        return None
    runs = _runs(terms.without(name))
    code, base, title = "".join(_runs(terms.without(course.get("name", "")))), "".join(_runs(without_section(course.get("name", "")))), title_of(course)
    known = set(title.split())
    found = _at(runs, code) if code else None
    if found:
        # Nothing said beside the course's own names is the closest: "BIO 201 A Au 26" before "BIO 201 A Lab videos".
        others = [run for run in runs[:found[0]] + runs[found[1]:] if run not in known]
        section = _section_in(runs, found)
        if _names_another(runs[:found[0]], name) or _names_another(runs[found[1]:], name) or (not base and section and section not in known):
            return bool(says and mine), 1  # the course names no section and the folder does ("BIO 201 B"), or it names two courses: it may be this one's
        return bool(says and mine), 3 if others else 4
    found = _at(runs, base) if base else None
    if found:
        section, own = _section_in(runs, found), "".join(_runs(terms.without(course.get("name", ""))))[len(base):]
        if section and section.lstrip("0") == own.lstrip("0"):
            return bool(says and mine), 3  # its own, said with a word between ("BIO 201 Section A")
        # A number beside a course whose sections are letters is no section of it: "BIO 201 Lecture 01" is a lecture, or its room's hour.
        if section and section not in known and not (section.isdigit() and re.fullmatch(r"[a-z]\w?", own)):
            return None  # another section's
        return bool(says and mine), 1 if _names_another(runs[:found[0]], name) or _names_another(runs[found[1]:], name) else 2
    if len(title) >= A_TITLE and " " in title and " ".join(runs) == title:
        return bool(says and mine), 0
    return None


def since(course: dict, now: datetime) -> str:
    """The day from which a course's lectures are this quarter's: a little before the quarter begins, or some months back
    where no place says which quarter the course is of."""
    begins = terms.begins(course.get("term") or "", course.get("start") or "")
    day = begins - timedelta(days=BEFORE_DAYS) if begins else now - timedelta(days=RECENT_DAYS)
    return day.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pick(course: dict, groups: list[dict], alive) -> dict:
    """The group that is a course's own: {"found": it}; {"choices": those that fit equally well}, for the user to say; or
    {} where none is it yet. `alive(group)` looks into one: whether it holds anything of this quarter."""
    fitting = [(fitted, group) for group in groups for fitted in [fit(course, group)] if fitted]
    said = [(close, group) for (says, close), group in fitting if says]
    among = said or [(close, group) for (says, close), group in fitting if not says]
    for close in sorted({each for each, _ in among}, reverse=True):
        mine = [group for each, group in among if each == close][:MAX_LOOKED]
        if said and len(mine) == 1 and close >= 2:
            return {"found": mine[0]}  # it names the course and the quarter: the course's, with or without a lecture in it yet
        used = [group for group in mine if alive(group)]
        if len(used) == 1:
            # By a name that may be another section's, one is not taken by itself; nor is one that says no quarter where the day this quarter
            # began is only worked out from its name: a spring counted from January took winter's lectures.
            return {"found": used[0]} if close != 1 and (said or not course.get("guessed")) else {"choices": used}
        if used:
            return {"choices": used}
    return {}
