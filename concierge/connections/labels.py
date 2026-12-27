"""What each thing on a course's list is called: the part of the grade it is, as the course's own syllabus lists the parts.

The user, 26 December 2026: "in the syllabus it has everything written like pre test is 1% worth of the grade and reading quiz
is worth 10% of your grade and if Noir understand that this assignment is one of these assignments on syllabus it organizes into
that listed categoray on the syllabus. If the assignment is not listed or has nothing on it then thats when the user gets to
choose what part of assignment it is. We shouldn't make every assignment if its a quiz or exam or something."

So a label is one of the course's own words and never one of Noir's: "Rehearsal journals", "Lab notebooks". The parts
are, in order: the ones the user typed for the course; the ones its syllabus lists with their shares; else the ones the
course site itself keeps the work in, which are the instructor's words too. Which part a thing is in is told as the grade tells
it (`grading.place`), so what a thing is called and where its score counts are never two answers. A thing none of them is for has no
label, and is the user's to place. What a thing is besides (work to hand in, or something sat) is still told, by sorts.py and
taken.py, since Noir drafts the one and not the other: it is no longer what a list calls a thing.

Code reads all of it, and no model is asked.
"""

from __future__ import annotations

from . import grading, sorts, taken

NOT_GRADED = "-"  # kept in place of a part's name: the user's word that a thing is in no part of the grade
YOU, SYLLABUS, SITE = grading.BY_YOU, "syllabus", grading.BY_SITE  # whose list of the parts it is


def name_of(part: dict) -> str:
    """A part as a label says it: its own name, or, for one that says which of its scores count ("Highest essays"), what it picks from."""
    name = grading._known_as(part)
    return name[:1].upper() + name[1:]


def parts_of(made: dict, said: list[dict] | None = None) -> dict | None:
    """The parts of the grade one course's things are told by: {"by", "from", "parts", "known": which part each of the course site's
    own is}. `made`: how the course makes up its grade, as `shape.makeup_lines` keeps it; `said`: the user's own parts. A syllabus
    that lists several ways to work the grade out is read by its first, so a label doesn't change with the scores. None where
    nothing lists any part: the site's own first name for a part ("Assignments") says nothing of what is in it."""
    groups = made.get("groups") or []
    first = (made.get("schemes") or [{}])[0].get("parts") or made.get("shares") or []
    parts = said or first
    if parts:
        return {"by": YOU if said else SYLLABUS, "from": "" if said else made.get("from", ""), "parts": parts, "known": grading.groups_to(parts, groups)}
    weighed = lambda group: group["weight"] if made.get("weighted") else 0  # noqa: E731
    parts = [{"name": group["name"], "weight": f"{weighed(group):g}" if weighed(group) > 0 else ""} for group in groups if weighed(group) > 0 or not taken.SAYS_NOTHING.match(group["name"])]
    return {"by": SITE, "from": "", "parts": parts, "known": {part["name"]: part["name"] for part in parts}} if parts else None


def listed(told: dict) -> list[dict]:
    """The parts a thing may be put in, each {"name", "label", "weight"}: two that pick among the same scores are one place to put them."""
    lines = []
    for part in grading._targets(told["parts"]):
        names = grading.siblings(part, told["parts"])
        shares = [float(one["weight"]) for one in told["parts"] if one["name"] in names and one["weight"]]
        lines.append({"name": part["name"], "label": name_of(part), "weight": f"{sum(shares):g}" if shares else ""})
    return lines


def kin(title, sort: str, theirs: list[dict]) -> str:
    """The part of the grade the course site keeps another place's thing in, told by the site's own thing it is named after: the one
    of the same name, else the one whose every word it says with more around it ("Field report 2: river (Fall)" for "Field report 2").
    `theirs`: the site's things, each {"title", "sort", "group"}. "" where there is none, or where they are kept in two parts."""
    whole = grading._whole(title)
    near = [(grading._whole(one["title"]), one["group"]) for one in theirs if one["sort"] == sort]
    near = [(words, group) for words, group in near if len(words) > 1 and words <= whole or words == whole]
    most = max((len(words) for words, _ in near), default=0)
    groups = {group for words, group in near if len(words) == most}
    return groups.pop() if len(groups) == 1 else ""


def find(title, sort: str, group: str, told: dict, chosen: str = "") -> dict | None:
    """The part of the grade one thing is, {"name", "label", "weight", "how"}: where the user put it (`chosen`), else as the grade
    puts it. `group`: the part it is in at the course site, or "" for another place's thing. None where the course lists no part for it."""
    lines = {one["name"]: one for one in listed(told)}
    if chosen:
        part = next((part["name"] for part in told["parts"] if part["name"] == chosen and chosen in lines), "") or (grading.part_for(chosen, told["parts"]) or {}).get("name", "")
        return {**lines[part], "how": YOU} if part in lines else {"name": chosen, "label": chosen, "weight": "", "how": YOU}
    if told["by"] == SITE and group:  # the site keeps it in one of its own parts, and in no other
        return {**lines[group], "how": grading.BY_NAME} if group in lines else None
    # An exam may be in the one part that is the exams', and work in the one part that is not, only by a list of the whole grade.
    exam = True if sort == sorts.EXAM else False if sort == sorts.TO_HAND_IN and told["by"] != SITE else None
    part, how = grading.place(title, exam, told["parts"], group, sorts.exams_part, told["known"])
    return {**lines[part], "how": how} if part in lines else None
