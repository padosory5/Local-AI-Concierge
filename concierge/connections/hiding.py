"""A course the user doesn't want listed (27 December 2026).

A course site lists what is no class at all as one of its courses: an advising page, with a grade of its own, stood among the user's
courses of an old quarter. Nothing a site says tells such a thing from a class, so it is the user's to say, once, with one press.

A hidden course leaves everything Noir shows by itself: the Assignments page, Home with its counts and grades, what is new, and the
notices. It stays with the user's other choices on this computer, nothing at the place changes, and one press shows it again. It is said
of a course in the terms it is listed under then, so one taken again in another term is listed as any other."""

MAX_HIDDEN = 100  # the oldest go first
NOT_THERE = "That course isn't listed any more."


def _key(course) -> str:
    from . import course_key

    return course_key(course)


def _term(row: dict) -> str:
    from . import terms

    return row.get("past") or (terms.key_of(row["term"]) if row.get("term") else "")


def sound(told) -> list[dict]:
    """The user's hidden courses as a file kept them: each {"course", "terms", "when"}. Anything else in one changed by hand is passed over."""
    words = lambda value: isinstance(value, str)  # noqa: E731
    return [{"course": one["course"], "terms": [key for key in one["terms"] if words(key) and key], "when": one["when"] if words(one.get("when")) else ""}
            for one in (told if isinstance(told, list) else []) if isinstance(one, dict) and words(one.get("course")) and isinstance(one.get("terms"), list)][-MAX_HIDDEN:]


def hides(rules: list[dict], row: dict, gone: set) -> dict | None:
    """The user's word that hides the course a row is of, or None. `gone`: the keys of the terms that are over. A row whose place names no term
    is of the term that is now, so a course hidden in a term that is over doesn't hide it."""
    key = _key(row.get("course")) if rules else ""
    if not key:
        return None
    term = _term(row)
    return next((rule for rule in rules if _key(rule["course"]) == key and (not rule["terms"] or term in rule["terms"] or (not term and any(each not in gone for each in rule["terms"])))), None)


def rows_of(due: dict) -> list[dict]:
    return [*due["items"], *due["undated"], *due["rest"], *due["standing"]]


def named(due: dict, course: str, past: str = "") -> dict | None:
    """What to keep when a course is hidden: its name as it is listed and the terms it is listed under. `past`: the term that is over whose list
    the press came from. None where it isn't listed there."""
    mine = [row for row in rows_of(due) if _key(row.get("course")) == _key(course) and (row.get("past") or "") == past] if _key(course) else []
    return {"course": mine[0]["course"], "terms": sorted({_term(row) for row in mine} - {""})} if mine else None


def without(due: dict, rules: list[dict], gone: set) -> dict:
    """What is due without the hidden courses, and `away`: the ones that are at the places all the same, each {"course", "past"}, for the page
    to show again. The terms a page may choose among stay as they were: one with nothing left but hidden courses is where they are found."""
    if not rules:
        return due
    away = {}
    for row in rows_of(due):
        if hides(rules, row, gone):
            away.setdefault((row.get("past") or "", _key(row["course"])), {"course": row["course"], "past": row.get("past") or ""})
    kept = {name: [row for row in due[name] if not hides(rules, row, gone)] for name in ("items", "undated", "rest", "standing", "repeats", "hidden")}
    return {**due, **kept, **({"away": [away[at] for at in sorted(away)]} if away else {})}


def sites_without(told: dict, rules: list[dict], gone: set) -> dict:
    """Courses' own websites without the hidden courses' ones: none of theirs is offered, and nothing one lists waits to be looked over. One the
    user let Noir read stays listed where it can be stopped."""
    if not rules:
        return told
    mine = lambda one: hides(rules, {"course": one["course"]}, gone) is None  # noqa: E731
    return {**told, "offered": [one for one in told["offered"] if mine(one)], "shut": [one for one in told["shut"] if mine(one)],
            "sites": [one if mine(one) else {**one, "things": [], "differs": []} for one in told["sites"]]}
