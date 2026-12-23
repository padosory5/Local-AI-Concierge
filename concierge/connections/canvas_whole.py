"""Canvas read whole, from what the helper in the user's own browser handed over.

The plan of 22 December 2026, step 2. A school that signs in through Google and keeps access tokens
from students leaves one way to read more than dates: the user's own browser, where they are signed in
already. A small helper there (concierge/browser) asks Canvas for the same lists Canvas's own pages ask
for and hands them to Noir on this computer. This module is what Noir makes of them, and it reaches
nothing: it is handed plain data, already on this computer, and reads it.

From those lists, by code: what is due and where each thing stands, its score, where the user stands in
each course (Canvas's own sum, never Noir's), each assignment's instructions in the shape the site
shows them and split into its questions, what an assignment is worth, the syllabus, how the grade is
made up, and the course's materials by name. What couldn't be read is said, not guessed.

Only lists are ever read. Canvas counts one assignment asked for by itself as the student viewing it,
and the lists hold every assignment's instructions already. A file an assignment's instructions link to
is another matter: fetching it shows at Canvas as opened by the student, so it is asked for only for
work still to hand in (`wanted_files`), and the user is told so before they choose this way.

Nothing a list says is trusted to be well made: every field is looked at before it is used, and one that
is not what it should be is passed over.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from . import markup, questions
from .shape import DONE, EXCUSED, HANDED_IN, MAX_COURSE, MAX_TITLE, MISSING, NOT_HANDED_IN, NOTHING, ConnectionProblem, item, standing_lines

KEY = "canvas"
BROWSER = "browser"
AHEAD_DAYS = 150  # how far ahead a thing is listed: a term
FILE_DAYS = 21  # how far ahead an assignment's linked files are fetched: the work that is coming, not a whole term's
FILE_BACK_DAYS = 14  # and how far back, for work that is overdue and still to hand in
MAX_WANTED = 6  # files asked for after one reading
MAX_FILE_CHARS = 60_000  # of one fetched file's words that go with its assignment
MAX_SHEET = 400  # lines of one list on a course's page
READABLE = (".pdf", ".docx", ".txt", ".md", ".rtf", ".html", ".htm", ".csv")
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

NOT_READ_YET = "Your browser's helper hasn't read Canvas yet. Open Canvas in the browser where the helper is, and press the helper's button once."
NOT_THERE = "That isn't among what Noir read from Canvas."
NO_INSTRUCTIONS = "“{name}” has no instructions in Canvas: only its title and date."
A_QUIZ = "Canvas shows a quiz's questions only while you take it, so Noir can't read them."
LOCKED = "Canvas keeps this one locked for now, so its instructions can't be read yet."
ELSEWHERE = "This one is done at {site}, not in Canvas."
HOW = {"online_upload": "a file", "online_text_entry": "text typed into Canvas", "online_url": "a web address", "media_recording": "a recording", "on_paper": "on paper",
       "external_tool": "at another site", "discussion_topic": "a discussion post", "online_quiz": "a quiz in Canvas", "student_annotation": "notes on a file"}
NOTHING_OWED = {"none", "not_graded", "wiki_page"}
ITEM_ID = re.compile(r"^canvas:assignment:(\d+)$")
REF = re.compile(r"^(\d+)/assignments/(\d+)$")


def _text(value, most: int = MAX_TITLE) -> str:
    return " ".join(value.split())[:most] if isinstance(value, str) else ""


def _number(value) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and -1e9 < value < 1e9 else None


def _id(value) -> str:
    text = str(value) if isinstance(value, (str, int)) and not isinstance(value, bool) else ""
    return text if text.isdigit() and len(text) <= 24 else ""


def _when(text) -> datetime | None:
    try:
        when = datetime.fromisoformat(str(text or "").strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def usable(handed) -> bool:
    """Whether what was handed over is a reading of Canvas at all."""
    return isinstance(handed, dict) and handed.get("kind") == KEY and isinstance(handed.get("courses"), list) and isinstance(handed.get("site"), str)


def site_of(handed) -> str:
    """The school's own address, only when it is one: what links are held to."""
    parts = urlsplit(handed.get("site", "")) if usable(handed) else None
    return f"{parts.scheme}://{parts.netloc}" if parts and parts.scheme in ("https", "http") and parts.netloc else ""


def _courses(handed) -> list[dict]:
    return [course for course in handed["courses"] if isinstance(course, dict) and _id(course.get("id"))] if usable(handed) else []


def course_name(course: dict) -> str:
    """A course by the short name Canvas shows for it, as every other way in names it."""
    return _text(course.get("code"), MAX_COURSE) or _text(course.get("name"), MAX_COURSE)


def _assignments(course: dict):
    """Every assignment of a course with the part of the grade it is in."""
    for group in course.get("groups") if isinstance(course.get("groups"), list) else []:
        if not isinstance(group, dict):
            continue
        for one in group.get("assignments") if isinstance(group.get("assignments"), list) else []:
            if isinstance(one, dict) and _id(one.get("id")):
                yield group, one


def _types(one: dict) -> list[str]:
    return [kind for kind in one.get("submission_types") if isinstance(kind, str)] if isinstance(one.get("submission_types"), list) else []


def _kind(one: dict) -> str:
    types = _types(one)
    return "quiz" if one.get("quiz") is True or "online_quiz" in types else "discussion" if "discussion_topic" in types else "assignment"


def _handed_in(one: dict) -> dict:
    return one["submission"] if isinstance(one.get("submission"), dict) else {}


def _state(one: dict) -> str:
    """Where a thing stands, from what Canvas says of the user's own work on it. A zero given for work never handed
    in is graded and missing at once: that is missing, as the token way has it."""
    mine = _handed_in(one)
    types = _types(one)
    if mine.get("excused") is True:
        return EXCUSED
    if mine.get("submitted_at") or mine.get("workflow_state") in ("submitted", "pending_review"):
        return HANDED_IN
    if types and set(types) <= NOTHING_OWED:
        return NOTHING  # a line in the gradebook with nothing to hand in: an exam's score, a roll call
    if mine.get("missing") is True:
        return MISSING
    if mine.get("workflow_state") == "graded" and _number(mine.get("score")) is not None:
        return HANDED_IN if "on_paper" in types or _number(mine.get("score")) else MISSING if mine.get("late") is True else DONE
    return NOT_HANDED_IN


def _score(one: dict) -> tuple[bool, str]:
    """Whether a grade was posted, and the score Canvas shows the student beside it."""
    mine, points = _handed_in(one), _number(one.get("points_possible"))
    score = _number(mine.get("score"))
    if mine.get("workflow_state") != "graded" or score is None:
        return False, ""  # Canvas shows a student no score until the grade is posted
    return True, f"{score:g} / {points:g}" if points else ""


def _link(address, base: str) -> str:
    address = str(address or "")
    return address if base and address.startswith(f"{base}/") else ""


def read_at(handed) -> str:
    """When the helper finished the reading that was handed over."""
    when = _when(handed.get("read")) if usable(handed) else None
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if when else ""


def items_of(handed, now: datetime) -> dict:
    """Everything the reading lists as items: what has a date, what has none (`loose`), and where the user stands."""
    if not usable(handed):
        raise ConnectionProblem(NOT_READ_YET)
    base, last = site_of(handed), now + timedelta(days=AHEAD_DAYS)
    items, loose = [], []
    for course in _courses(handed):
        name = course_name(course)
        for _, one in _assignments(course):
            due = _when(one.get("due_at"))
            if due is not None and due > last:
                continue
            graded, score = _score(one)
            made = item(KEY, f"assignment:{_id(one['id'])}", _text(one.get("name")), due, course=name, kind=_kind(one), link=_link(one.get("html_url"), base),
                        state=_state(one), ref=f"{_id(course['id'])}/assignments/{_id(one['id'])}", graded=graded, score=score)
            (items if due is not None else loose).append(made)
    rows = [{"id": course["id"], "course_code": course_name(course), "enrollments": course.get("enrollments") if isinstance(course.get("enrollments"), list) else []} for course in _courses(handed)]
    return {"items": sorted(items, key=lambda one: (one["due"][:10], one["due"], one["title"])), "loose": loose, "standing": _standing(rows)}


def _standing(rows: list[dict]) -> list[dict]:
    told = []
    for row in rows:
        mine = next((one for one in row["enrollments"] if isinstance(one, dict) and str(one.get("type") or "").lower().startswith("student")), None)
        if mine is None or not row["course_code"]:
            continue
        score, grade = _number(mine.get("computed_current_score")), mine.get("computed_current_grade")
        told.append({"course": row["course_code"], "score": f"{score:.1f}" if score is not None and 0 <= score < 1000 else "", "grade": grade.strip() if isinstance(grade, str) else ""})
    return standing_lines(told)


def _find(handed, ident: str):
    """One assignment by its item's id or its `ref`, with its course and the part of the grade it is in."""
    found = ITEM_ID.match(str(ident or "")) or None
    wanted = found.group(1) if found else (REF.match(str(ident or "")) or [None, None, ""])[2]
    if not wanted:
        return None
    for course in _courses(handed):
        for group, one in _assignments(course):
            if _id(one["id"]) == wanted:
                return course, group, one
    return None


def _worth(course: dict, group: dict, one: dict) -> str:
    """What an assignment is worth, as "about 4% of the grade so far": it moves while the instructor adds work, and
    rules a course keeps (a dropped lowest score) are not worked in, so it is never said as exact."""
    points = _number(one.get("points_possible"))
    if not points or points <= 0:
        return ""
    of_group = sum(_number(other.get("points_possible")) or 0 for _, other in _assignments({"groups": [group]}))
    if course.get("weighted") is True:
        weight = _number(group.get("weight"))
        share = weight * points / of_group if weight and of_group > 0 else 0
    else:
        whole = sum(_number(other.get("points_possible")) or 0 for _, other in _assignments(course))
        share = 100 * points / whole if whole > 0 else 0
    if share <= 0 or share > 100:
        return ""
    return f"about {share:.0f}% of the grade so far" if share >= 1 else "under 1% of the grade so far"


def _file_words(entry) -> str:
    """The words of a file the helper fetched: as the practice run made them up, or read from the file itself."""
    if not isinstance(entry, dict):
        return ""
    if isinstance(entry.get("text"), str):
        return entry["text"][:MAX_FILE_CHARS]
    path = entry.get("path")
    if not isinstance(path, str) or not path:
        return ""
    try:
        from pathlib import Path

        from ..agents.files import read_pages

        return "\n\n".join(text for _, text in read_pages(Path(path)) if text)[:MAX_FILE_CHARS]
    except Exception:
        return ""  # a scan with no words, a file that is gone, a kind Noir can't read: said as not readable, never guessed


def _files(course: dict, blocks: list[dict], got: dict, site: str = "") -> list[dict]:
    """The files what an assignment asks links to, each with how it stands: read, on its way, or why it couldn't be."""
    out = []
    for one in markup.files_in(blocks, site):
        entry = got.get(f"{one['course'] or _id(course['id'])}/{one['file']}") if isinstance(got, dict) else None
        line = {"course": one["course"] or _id(course["id"]), "file": one["file"], "name": one["name"], "href": one["href"]}
        if isinstance(entry, dict) and entry.get("failed"):
            line.update(state="failed", why=_text(entry.get("failed"), 300))
        elif isinstance(entry, dict):
            words = _file_words(entry)
            line.update(state="read" if words.strip() else "unreadable", name=_text(entry.get("name"), 200) or one["name"], path=entry.get("path") if isinstance(entry.get("path"), str) else "", words=len(words.split()))
            line["_text"] = words
        else:
            line.update(state="waiting")
        out.append(line)
    return out


def asks(handed, ident: str, got: dict | None = None, whole: bool = False) -> dict:
    """What one assignment asks, as the site shows it and question by question: {"ok", "title", "intro", "questions",
    "after", "found", "from", "files", "hidden", "cant", "how", "points", "attempts", "group", "worth", "rubric", "link"}.
    The questions come from the page where it has them; else from the first file it links to that has them. `whole`:
    the user said this one is not a list of questions, so it is shown as one."""
    found = _find(handed, ident)
    if not found:
        return {"ok": False, "why": NOT_THERE}
    course, group, one = found
    base = site_of(handed)
    read = markup.blocks_of(one.get("description") if isinstance(one.get("description"), str) else "", base)
    shown = markup.without_hidden(read)
    files = _files(course, shown, got or {}, base)
    parts = questions.split(shown) if not whole else {"intro": [], "questions": [{"label": "", "blocks": shown}] if shown else [], "after": [], "found": ""}
    source = "page" if shown else ""
    if not parts["found"] and not whole:
        # The page asks nothing by number: the questions may be in the file it hands out.
        for line in files:
            inside = questions.split(markup.from_text(line.get("_text", ""))) if line["state"] == "read" else None
            if inside and inside["found"]:
                parts = {"intro": shown + inside["intro"], "questions": inside["questions"], "after": inside["after"], "found": inside["found"]}
                source = line["name"]
                break
    types = _types(one)
    tool = one.get("tool") if isinstance(one.get("tool"), str) else ""
    cant = []
    if _kind(one) == "quiz":
        cant.append(A_QUIZ)
    if one.get("locked_for_user") is True and not shown:
        cant.append(_text(markup.text_of(markup.blocks_of(one.get("lock_explanation") or "")), 300) or LOCKED)
    if "external_tool" in types and urlsplit(tool).hostname:
        cant.append(ELSEWHERE.format(site=urlsplit(tool).hostname))
    pictures = sum(1 for block in shown for run in block.get("runs", []) if run.get("img"))
    if pictures:
        cant.append(f"{pictures} picture{'s' if pictures != 1 else ''} in the instructions can't be read here: open it in Canvas to see {'them' if pictures != 1 else 'it'}.")
    points, attempts = _number(one.get("points_possible")), _number(one.get("allowed_attempts"))
    rubric = [{"what": _text(row.get("description"), 300), "points": _number(row.get("points"))} for row in one.get("rubric") if isinstance(row, dict) and _text(row.get("description"))][:40] \
        if isinstance(one.get("rubric"), list) else []
    return {"ok": True, "title": _text(one.get("name")) or "(no title)", "course": course_name(course), "intro": parts["intro"], "questions": parts["questions"], "after": parts["after"],
            "found": parts["found"], "from": source, "files": [{name: value for name, value in line.items() if not name.startswith("_")} for line in files],
            "hidden": markup.hidden_in(read), "cant": cant, "how": [HOW[kind] for kind in types if kind in HOW], "nothing_owed": bool(types) and set(types) <= NOTHING_OWED,
            "points": f"{points:g}" if points is not None else "", "attempts": int(attempts) if attempts and attempts > 0 else 0,
            "group": {"name": _text(group.get("name"), 120), "weight": f"{_number(group.get('weight')):g}" if course.get("weighted") is True and _number(group.get("weight")) else ""},
            "worth": _worth(course, group, one), "rubric": rubric, "link": _link(one.get("html_url"), base), "read": read_at(handed)}


def _said(when: datetime) -> str:
    """A moment as the instructions say it to a model: the plain date, then the time apart from it (canvas._said)."""
    local = when.astimezone()
    return f"{local:%Y-%m-%d} at {local:%H:%M} (a {WEEKDAYS[local.weekday()]})"


def instructions(handed, ref: str, got: dict | None = None) -> dict:
    """One assignment's instructions as a file of words for a task: its name, when it is due, its points, what its
    page says and what the files it hands out say. What the page hides is left out: it is shown to the user instead."""
    found = _find(handed, ref)
    if not found:
        raise ConnectionProblem(NOT_THERE)
    course, _, one = found
    name = _text(one.get("name")) or "(no title)"
    shown = markup.without_hidden(markup.blocks_of(one.get("description") if isinstance(one.get("description"), str) else "", site_of(handed)))
    words = markup.text_of(shown)
    more = [f"From the file {line['name']}:\n\n{line['_text'].strip()}" for line in _files(course, shown, got or {}, site_of(handed)) if line["state"] == "read"]
    if not words and not more:
        raise ConnectionProblem(NO_INSTRUCTIONS.format(name=name))
    due, points = _when(one.get("due_at")), _number(one.get("points_possible"))
    head = [name] + ([f"Due {_said(due)}"] if due else []) + ([f"Points: {points:g}"] if points is not None else [])
    text = "\n\n".join(part for part in ["\n".join(head), words, *more] if part)
    return {"name": f"{name} instructions", "text": text, "ext": ".txt", "words": len(text.split()), "minutes": 0}


def listed(handed, now: datetime, most: int = 12) -> list[dict]:
    """What is still to hand in with instructions to read, soonest first: what a task form offers to pick from."""
    found = [one for one in items_of(handed, now)["items"] if one["state"] not in (HANDED_IN, EXCUSED, DONE, NOTHING)]
    return [{"id": one["ref"], "name": one["title"], "when": one["due"], "minutes": 0, "folder": one["course"]} for one in found][:most]


def wanted_files(handed, now: datetime, got: dict | None = None) -> list[dict]:
    """The files Noir asks the helper for after a reading: those the instructions of work still to hand in link to, due
    from two weeks back to three weeks on, of a kind Noir reads, not asked for before. Never a course's files as such: fetching
    one shows at Canvas as opened by the student."""
    if not usable(handed):
        return []
    site, wanted, got = site_of(handed), [], got if isinstance(got, dict) else {}
    first, last = now - timedelta(days=FILE_BACK_DAYS), now + timedelta(days=FILE_DAYS)
    for course in _courses(handed):
        for _, one in _assignments(course):
            due = _when(one.get("due_at"))
            if due is None or not first <= due <= last or _state(one) in (HANDED_IN, EXCUSED, DONE, NOTHING):
                continue
            shown = markup.without_hidden(markup.blocks_of(one.get("description") if isinstance(one.get("description"), str) else "", site))
            for link in markup.files_in(shown, site):
                where = urlsplit(link["href"])
                key = f"{link['course'] or _id(course['id'])}/{link['file']}"
                named = link["name"].lower()
                # Only a file at the school's own address, and by its name one Noir can read; a name that says nothing is tried.
                if f"{where.scheme}://{where.netloc}" != site or key in got or ("." in named[-6:] and not named.endswith(READABLE)):
                    continue
                if key not in {f"{w['course']}/{w['file']}" for w in wanted}:
                    wanted.append({"site": site, "course": link["course"] or _id(course["id"]), "file": link["file"]})
    return wanted[:MAX_WANTED]


def course_sheet(handed, name: str, same=None) -> dict:
    """What Noir read of one course: its syllabus as the site shows it, how the grade is made up, every piece of work,
    its materials by name, the other sites it sends students to, and what couldn't be read."""
    same = same or (lambda one, other: one.strip().lower() == other.strip().lower())
    course = next((one for one in _courses(handed) if same(course_name(one), str(name or "")) or same(_text(one.get("name"), MAX_COURSE), str(name or ""))), None) if usable(handed) else None
    if course is None:
        return {"ok": False, "why": NOT_THERE}
    base = site_of(handed)
    read = markup.blocks_of(course.get("syllabus") if isinstance(course.get("syllabus"), str) else "", base)
    stands = _standing([{"id": course["id"], "course_code": course_name(course), "enrollments": course.get("enrollments") if isinstance(course.get("enrollments"), list) else []}])
    groups, work = [], []
    for group in course.get("groups") if isinstance(course.get("groups"), list) else []:
        if not isinstance(group, dict):
            continue
        mine = [one for _, one in _assignments({"groups": [group]})]
        weight = _number(group.get("weight"))
        groups.append({"name": _text(group.get("name"), 120) or "Assignments", "weight": f"{weight:g}" if course.get("weighted") is True and weight is not None else "", "count": len(mine)})
        for one in mine:
            due = _when(one.get("due_at"))
            graded, score = _score(one)
            work.append({"id": f"{KEY}:assignment:{_id(one['id'])}", "title": _text(one.get("name")) or "(no title)", "due": due.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if due else "",
                         "state": _state(one), "graded": graded, "score": score, "group": groups[-1]["name"], "kind": _kind(one)})
    work.sort(key=lambda one: (one["due"] == "", one["due"], one["title"]))
    modules, links, seen = [], [], set()

    def outside(title: str, address: str) -> None:
        host = urlsplit(address).hostname or ""
        if host and f"https://{host}" != base and host not in seen and len(links) < 40:
            seen.add(host)
            links.append({"name": title, "host": host, "href": address})

    for module in course.get("modules") if isinstance(course.get("modules"), list) else []:
        if not isinstance(module, dict):
            continue
        rows = []
        for one in module.get("items") if isinstance(module.get("items"), list) else []:
            if not isinstance(one, dict) or not _text(one.get("title")):
                continue
            away = markup._link(one.get("external_url") if isinstance(one.get("external_url"), str) else "", "").get("href", "")
            rows.append({"title": _text(one.get("title")), "type": _text(one.get("type"), 40), "href": away or _link(one.get("html_url"), base)})
            if away:
                outside(_text(one.get("title")), away)
        if rows or _text(module.get("name")):
            modules.append({"name": _text(module.get("name"), 160) or "Module", "items": rows[:MAX_SHEET]})
    for block in markup.without_hidden(read):
        for run in block.get("runs", []):
            if run.get("href") and not run.get("img"):
                outside(_text(run["t"], 120) or "a link", run["href"])
    trouble = [{"list": _text(what, 40), "why": _text(str(why), 120)} for what, why in course["trouble"].items()] if isinstance(course.get("trouble"), dict) else []
    return {"ok": True, "name": course_name(course), "full": _text(course.get("name"), 200), "term": _text(course.get("term"), 80), "standing": stands[0] if stands else None,
            "syllabus": markup.without_hidden(read), "hidden": markup.hidden_in(read), "weighted": course.get("weighted") is True, "groups": groups, "work": work[:MAX_SHEET],
            "modules": modules[:MAX_SHEET], "links": links, "trouble": trouble, "read": _text(course.get("read"), 40) or read_at(handed), "link": f"{base}/courses/{_id(course['id'])}" if base else ""}


def courses_of(handed) -> list[str]:
    return [course_name(course) for course in _courses(handed) if course_name(course)]


def found_in(handed) -> str:
    """What a reading held, in a few words, for the card."""
    courses = _courses(handed)
    work = sum(1 for course in courses for _ in _assignments(course))
    return f"{len(courses)} course{'' if len(courses) == 1 else 's'}, {work} assignment{'' if work == 1 else 's'}"


# ---------------------------------------------------------------- a practice run


def practice(now: datetime) -> tuple[dict, dict]:
    """A made-up reading of a made-up Canvas, and the made-up files that go with it: nothing is fetched."""
    def at(days: float, hour: int = 23, minute: int = 59) -> str:
        local = (now.astimezone() + timedelta(days=days)).replace(hour=hour, minute=minute, second=0, microsecond=0)
        return local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    site = "https://canvas.practice.example"

    def work(ident, course, name, when, description, points=10, types=("online_upload",), handed=None, **more):
        return {"id": str(ident), "name": name, "description": description, "due_at": when, "points_possible": points, "submission_types": list(types),
                "html_url": f"{site}/courses/{course}/assignments/{ident}", "allowed_attempts": -1, "locked_for_user": False, "submission": handed or {"workflow_state": "unsubmitted"}, **more}

    set_9 = ("<p>Answer <strong>every</strong> question and show your working. Hand in one PDF.</p><ol>"
             "<li>Find the derivative of <img class=\"equation_image\" alt=\"LaTeX: f(x) = x^3 \\sin x\" data-equation-content=\"f(x) = x^3 \\sin x\">.</li>"
             "<li>A tank holds 500 m<sup>3</sup> of water and drains at 12 m<sup>3</sup> an hour. How long until it holds 140 m<sup>3</sup>?</li>"
             "<li>Explain, in two or three sentences, why the chain rule is needed for <em>composite</em> functions.<ol type=\"a\"><li>Give one example.</li><li>Say what goes wrong without it.</li></ol></li>"
             "<li>Use the table to estimate the rate of change at t = 2.<table><tr><th>t (s)</th><th>height (m)</th></tr><tr><td>1</td><td>4.9</td></tr><tr><td>2</td><td>19.6</td></tr><tr><td>3</td><td>44.1</td></tr></table></li>"
             "</ol><p>Late work loses 10% a day.</p>")
    lab_3 = ("<p>Write up the osmosis lab from week 8. The questions are in the handout: "
             f"<a class=\"instructure_file_link\" href=\"{site}/courses/1/files/71/download\">Lab 3 handout.pdf</a></p>"
             "<p>Hand in as a PDF on the course site.</p>")
    essay = ("<p>Write a first draft of 600 to 800 words on one of the two prompts.</p><p><strong>Prompt 1.</strong> Does the narrator of the story change, or only our view of her?</p>"
             "<p><strong>Prompt 2.</strong> What does the house stand for by the end?</p><p>Bring a printed copy to class as well.</p>")
    reading = "<p>In about 200 words, say what surprised you in this week's reading and why.</p>"
    courses = [
        {"id": "1", "name": "Introductory Biology", "code": "BIO 201", "term": "Winter 2027", "weighted": True,
         "syllabus": "<h3>BIO 201: Introductory Biology</h3><p>Lectures Monday, Wednesday and Friday at 10:00. Labs on Thursday.</p><h4>Grading</h4>"
                     "<table><tr><th>Part</th><th>Share</th></tr><tr><td>Labs</td><td>30%</td></tr><tr><td>Quizzes</td><td>20%</td></tr><tr><td>Exams</td><td>50%</td></tr></table>"
                     "<h4>Late work</h4><p>Labs lose 10% a day for up to three days. <strong>No late quizzes.</strong></p><h4>Working together</h4>"
                     "<p>Talk through the labs with your partner, and write your own report. Ask before using an AI tool for anything you hand in.</p>",
         "enrollments": [{"type": "student", "computed_current_score": 91.4, "computed_current_grade": "A-"}],
         "groups": [{"id": "11", "name": "Labs", "weight": 30, "assignments": [
                         work(1, 1, "Lab report 3", at(-2), lab_3, 20, handed={"workflow_state": "unsubmitted", "missing": True}),
                         work(7, 1, "Lab report 2", at(-12), "<p>Write up the enzyme lab.</p>", 20, handed={"workflow_state": "graded", "score": 18, "submitted_at": at(-13)})]},
                    {"id": "12", "name": "Quizzes", "weight": 20, "assignments": [
                         work(4, 1, "Quiz 6", at(3, 14, 0), "<p>Covers lectures 14 to 16. Twenty minutes, one attempt.</p>", 10, ("online_quiz",), quiz=True, allowed_attempts=1)]},
                    {"id": "13", "name": "Exams", "weight": 50, "assignments": []}],
         "modules": [{"name": "Week 8: Membranes", "items": [{"title": "Lecture 15 slides", "type": "File", "html_url": f"{site}/courses/1/modules/items/1"},
                                                              {"title": "Lab 3 handout", "type": "File", "html_url": f"{site}/courses/1/modules/items/2"},
                                                              {"title": "Lecture recordings", "type": "ExternalTool", "external_url": "https://practice.hosted.panopto.com/Panopto"}]}]},
        {"id": "2", "name": "Calculus II", "code": "MATH 240", "term": "Winter 2027", "weighted": False,
         "syllabus": "<p>Problem sets are due on Tuesdays and are handed in on Gradescope.</p><ol><li>Ten problem sets, 20 points each.</li><li>Two midterms and a final.</li></ol>",
         "enrollments": [{"type": "student", "computed_current_score": 93.5, "computed_current_grade": "A"}],
         "groups": [{"id": "21", "name": "Problem sets", "weight": 0, "assignments": [
                         work(2, 2, "Problem set 9", at(0), set_9, 20),
                         work(8, 2, "Problem set 8", at(-7), "<ol><li>Integrate by parts.</li><li>Find the area between the curves.</li></ol>", 20, handed={"workflow_state": "graded", "score": 19, "submitted_at": at(-8)})]}],
         "modules": [{"name": "Problem sets", "items": [{"title": "Gradescope", "type": "ExternalTool", "external_url": "https://www.gradescope.com/"}]}]},
        {"id": "3", "name": "College Writing", "code": "ENGL 110", "term": "Winter 2027", "weighted": True,
         "syllabus": "<p>Three essays, each drafted, discussed and revised. Reading responses every week.</p>",
         "enrollments": [{"type": "student", "computed_current_score": 88.0, "computed_current_grade": "B+"}],
         "groups": [{"id": "31", "name": "Essays", "weight": 60, "assignments": [work(5, 3, "Essay draft", at(4), essay, 50, ("online_upload", "online_text_entry"))]},
                    {"id": "32", "name": "Responses", "weight": 40, "assignments": [
                         work(3, 3, "Reading response", at(2, 9, 0), reading, 5, ("online_text_entry",), handed={"workflow_state": "submitted", "submitted_at": at(-1)})]}],
         "modules": []},
    ]
    handout = ("Lab 3: Osmosis in potato cores\n\nBefore you start, read section 7.3.\n\n1. State your hypothesis for how the mass of a core changes with the sugar concentration.\n"
               "2. Plot the percentage change in mass against concentration. Label both axes.\n3. From your plot, estimate the concentration at which the mass does not change. What does it tell you about the cells?\n"
               "4. Name two sources of error and how each would change your result.\n")
    return ({"version": 1, "site": site, "kind": KEY, "read": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "helper": "practice", "courses": courses},
            {"1/71": {"name": "Lab 3 handout.pdf", "text": handout}})
