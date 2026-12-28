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

import functools
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from . import ai_lines, asked, grading, markup, paper, questions, sorts, terms
from .shape import DONE, EXCUSED, FIRST_YEAR, HANDED_IN, LAST_YEAR, MAX_COURSE, MAX_TITLE, MISSING, NOT_HANDED_IN, NOTHING, ConnectionProblem, item, own_name, standing_lines

KEY = "canvas"
BROWSER = "browser"
AHEAD_DAYS = 150  # how far ahead a thing is listed: a term
FILE_DAYS = 21  # how far ahead an assignment's linked files are fetched: the work that is coming, not a whole term's
FILE_BACK_DAYS = 14  # and how far back, for work that is overdue and still to hand in
MAX_WANTED = 6  # files asked for after one reading
MAX_FILE_CHARS = 60_000  # of one fetched file's words that go with its assignment
MAX_SHEET = 400  # lines of one list on a course's page
SAMPLE_SYLLABUS = Path(__file__).resolve().parent.parent / "ui" / "workspace" / "samples" / "papers" / "chem-238-syllabus.pdf"  # a practice run's made-up one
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
MOST_PERCENT = 200  # a total past this is no percentage anyone could mean: one old course of the user's said 970
STILL_WAITS = 0.08  # of the whole grade: what waits for a mark is worth this much, or the course's final score is its final score
NOT_HANDED_IN_THERE = NOTHING_OWED | {"on_paper"}  # nothing is handed in at the site for it: an exam's score, a line in the gradebook
PAST = "past"  # a course of a term that is over: the helper hands over its name, term and grade, and reads none of its work
PAST_COURSE = "This course is of a term that is over, so Noir doesn't read its work: only its name and your grade in it."
SYLLABUS_FILES = 2  # files a syllabus links to that are fetched for it, when the page itself gives no breakdown of the grade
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
    return (when if when.tzinfo else when.replace(tzinfo=timezone.utc)) if FIRST_YEAR <= when.year <= LAST_YEAR else None  # a year typed wrong ("0026") is no date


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
    """A course by the short name Canvas shows for it, as every other way in names it, without the school's word that it is archived."""
    return own_name(_text(course.get("code"), MAX_COURSE)) or own_name(_text(course.get("name"), MAX_COURSE))


def term_of(course: dict) -> dict | None:
    """The term a course is of, as the site says it: its name, and its dates (the term's own, else the course's)."""
    name = _text(course.get("term"), 60)
    start = course.get("term_start") or course.get("start")
    end = course.get("term_end") or course.get("end")
    return {"name": name, "start": start if isinstance(start, str) else "", "end": end if isinstance(end, str) else ""} if name else None


def terms_of(handed) -> list[dict]:
    """Every term the reading's courses are of, each once; and of each, whether the site says every course of it is over (`closed`)."""
    seen, told, going = set(), [], set()
    for course in _courses(handed):
        term = term_of(course)
        if term and not (course.get("over") is True or course.get("skipped") == PAST):
            going.add(terms.key_of(term["name"]))
        if term and (term["name"], term["start"], term["end"]) not in seen:
            seen.add((term["name"], term["start"], term["end"]))
            told.append(term)
    return [{**term, **({} if terms.key_of(term["name"]) in going else {"closed": True})} for term in told]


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
    # To two decimals: a score the site worked out itself ("62.66666667") was kept as nothing until 25 December 2026, so a
    # gradebook's own "Method 1" column was not there to be the lower of two.
    return True, f"{round(score, 2):g} / {round(points, 2):g}" if points else ""


def _link(address, base: str) -> str:
    address = str(address or "")
    return address if base and address.startswith(f"{base}/") else ""


def read_at(handed) -> str:
    """When the helper finished the reading that was handed over."""
    when = _when(handed.get("read")) if usable(handed) else None
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if when else ""


def _says_nothing(one: dict, base: str) -> bool:
    """Whether the site has only this thing's name and date: no words, no picture and nothing to play, and no rubric."""
    said = one.get("description") if isinstance(one.get("description"), str) else ""
    if one.get("rubric"):
        return False
    return not said.strip() or not markup.text_of(markup.blocks_of(said, base)).strip()


def items_of(handed, now: datetime) -> dict:
    """Everything the reading lists as items: what has a date, what has none (`loose`), and where the user stands."""
    if not usable(handed):
        raise ConnectionProblem(NOT_READ_YET)
    base, last = site_of(handed), now + timedelta(days=AHEAD_DAYS)
    items, loose = [], []
    for course in _courses(handed):
        name, term = course_name(course), (term_of(course) or {}).get("name", "")
        for group, one in _assignments(course):
            due = _when(one.get("due_at"))
            if due is not None and due > last:
                continue
            graded, score = _score(one)
            types = _types(one)
            made = item(KEY, f"assignment:{_id(one['id'])}", _text(one.get("name")), due, course=name, kind=_kind(one), link=_link(one.get("html_url"), base),
                        state=_state(one), ref=f"{_id(course['id'])}/assignments/{_id(one['id'])}", graded=graded, score=score, term=term,
                        group=_text(group.get("name"), MAX_COURSE), nothing=bool(types) and set(types) <= NOT_HANDED_IN_THERE, bare=_says_nothing(one, base))
            (items if due is not None else loose).append(made)
    return {"items": sorted(items, key=lambda one: (one["due"][:10], one["due"], one["title"])), "loose": loose, "standing": _standing(_courses(handed)), "terms": terms_of(handed)}


def _unmarked(course: dict) -> bool:
    """Whether work that counts for something still waits for a mark: handed in and not marked, or never handed in at the site at all (an exam
    on paper). An attendance line nobody ever fills in, or one reading that was never marked, is no such thing: with one of those, a course
    that had ended went on showing the grade so far (91.0 A-) in place of its final one."""
    weighted = course.get("weighted") is True
    points: dict[int, float] = {}
    rows = []
    for group, one in _assignments(course):
        mine, worth = one.get("submission") if isinstance(one.get("submission"), dict) else {}, _number(one.get("points_possible")) or 0
        if _left_out(one) or mine.get("excused") is True or not worth > 0:
            continue
        points[id(group)] = points.get(id(group), 0) + worth
        rows.append((group, one, mine, worth))
    if weighted:
        whole = sum(_number(group.get("weight")) or 0 for group in {id(row[0]): row[0] for row in rows}.values())
        share = lambda group, worth: (_number(group.get("weight")) or 0) / whole * worth / points[id(group)] if whole > 0 else 0.0  # noqa: E731
    else:
        share = lambda group, worth: worth / sum(points.values())  # noqa: E731
    waiting = 0.0
    for group, one, mine, worth in rows:
        types = _types(one)
        if mine.get("workflow_state") in ("submitted", "pending_review") or (mine.get("workflow_state") != "graded" and bool(types) and set(types) <= NOT_HANDED_IN_THERE):
            if not sorts.OTHER_WORDS.search(_text(one.get("name"))):
                waiting += share(group, worth)
    return waiting >= STILL_WAITS


def _stand(course: dict) -> dict | None:
    """Where the user stands in one course: the site's own total where it shows one; for a course that is over, its final
    one; else Noir's own sum of the scores the site shows (grading.own_sum), said as Noir's."""
    held = course.get("enrollments") if isinstance(course.get("enrollments"), list) else []
    mine = next((one for one in held if isinstance(one, dict) and str(one.get("type") or "").lower().startswith("student")), None)
    name = course_name(course)
    if mine is None or not name:
        return None
    over = course.get("skipped") == PAST or course.get("over") is True  # over by the site's own word, whether or not its work was read
    said = lambda score: f"{score:.1f}" if score is not None and 0 <= score <= MOST_PERCENT else ""  # noqa: E731
    word = lambda grade: grade.strip() if isinstance(grade, str) else ""  # noqa: E731
    score, grade = said(_number(mine.get("computed_current_score"))), word(mine.get("computed_current_grade"))
    # A site's final score counts what nobody has marked yet as nothing. While work it holds still waits for a mark, the grade so far
    # is the true one: a course that had just ended with its final exam unmarked was said to be a failed one (review, 26 December 2026).
    if over and _unmarked(course):
        over = False
    if over and (said(_number(mine.get("computed_final_score"))) or word(mine.get("computed_final_grade"))):
        score, grade = said(_number(mine.get("computed_final_score"))), word(mine.get("computed_final_grade"))
    line = {"course": name, "score": score, "grade": grade, "term": (term_of(course) or {}).get("name", ""), **({"final": True} if over else {})}
    if not score and not grade and course.get("skipped") != PAST:
        # The site shows each score and no total: the same sum, made here and said as Noir's. So for a course read whole that is over and
        # tells no final grade: the sum it had went the day its term ended.
        summed = grading.own_sum(course)
        if summed:
            line.pop("final", None)
            line.update(score=summed["score"], sum=True, graded=summed["graded"])
    return line


def _standing(courses: list[dict]) -> list[dict]:
    return standing_lines([line for line in map(_stand, courses) if line])


def hand_in(handed, ident: str) -> dict | None:
    """How one assignment is handed in at the site and how that stands, of what was read already. `ways`: "typed" in its own box or as a
    reply, "file"; none where it takes neither (`why` says what instead). `site`, `course`, `assignment` and `me` (who the site said was
    asking) are for the helper, which opens that page and no other. A quiz is never handed in from here."""
    found = _find(handed, ident)
    if not found:
        return None
    course, _, one = found
    types, mine, kind, tool = _types(one), _handed_in(one), _kind(one), one.get("tool") if isinstance(one.get("tool"), str) else ""
    ways = [way for way, takes in (("typed", ("online_text_entry", "discussion_topic")), ("file", ("online_upload",))) if set(takes) & set(types)] if kind != "quiz" else []
    other = [HOW[each] for each in types if each in ("online_url", "media_recording", "on_paper", "student_annotation")]
    host = urlsplit(tool).hostname if "external_tool" in types else ""
    why = "" if ways else A_QUIZ if kind == "quiz" else f"It is handed in at another site, {host or 'which Canvas opens'}." if "external_tool" in types else f"Canvas takes {' or '.join(other)} for this one." if other else "Nothing is handed in at Canvas for this one."
    number = lambda value: int(value) if _number(value) and value > 0 else 0  # noqa: E731
    lock, kinds = _when(one.get("lock_at")), [each.lower().lstrip(".") for each in one.get("extensions") or [] if isinstance(each, str)] if isinstance(one.get("extensions"), list) else []
    tries, link = number(one.get("allowed_attempts")), _link(one.get("html_url"), site_of(handed))
    closed = ""
    if one.get("locked_for_user") is True and not (lock and lock < datetime.now(timezone.utc)):
        closed = _text(markup.text_of(markup.blocks_of(one.get("lock_explanation") or "")), 200) or LOCKED
    state = _state(one)
    return {"ways": ways, "why": why, "reply": kind == "discussion", "until": lock.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if lock else "", "closed": closed,
            "tries": tries + number(mine.get("extra")) if tries else 0, "used": number(mine.get("attempt")), "group": one.get("group") is True, "pdf": not kinds or "pdf" in kinds, "takes": ", ".join(f".{each}" for each in kinds[:6]),
            "in": state == HANDED_IN, "at": mine["submitted_at"] if state == HANDED_IN and isinstance(mine.get("submitted_at"), str) else "", "seen": course.get("read") if isinstance(course.get("read"), str) else read_at(handed),
            "link": link, "open": f"{link}#submit" if link and kind == "assignment" else link,  # the older page opens its box by itself at that address, and the newer one takes no notice of it
            "site": site_of(handed), "course": _id(course["id"]), "assignment": _id(one["id"]), "me": _id(handed.get("me"))}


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


def _weight(course: dict, group: dict, parts: list[dict]) -> tuple[float | None, str]:
    """The share of the grade one part of it has: the site's own where the course is weighted there, else the syllabus's
    for the part of that name. With whose word it is: "" for the site's, "syllabus" for the syllabus's."""
    if course.get("weighted") is True:
        return _number(group.get("weight")), ""
    part = grading.part_for(_text(group.get("name"), 120), parts)
    return (float(part["weight"]), "syllabus") if part else (None, "")


def _worth(course: dict, group: dict, one: dict, parts: list[dict] | None = None) -> str:
    """What an assignment is worth, as "about 4% of the grade so far": it moves while the instructor adds work, and
    rules a course keeps (a dropped lowest score) are not worked in, so it is never said as exact. Where the syllabus
    names the thing itself with a share ("Midterm 1: 20%"), that is said as the syllabus's."""
    named = [part for part in parts or [] if grading._words(part["name"]) == grading._words(_text(one.get("name")))]
    if len(named) == 1 and course.get("weighted") is not True:
        return f"{named[0]['weight']}% of the grade, by the syllabus"
    points = _number(one.get("points_possible"))
    if not points or points <= 0:
        return ""
    of_group = sum(_number(other.get("points_possible")) or 0 for _, other in _assignments({"groups": [group]}))
    weight, by = _weight(course, group, parts or [])
    if course.get("weighted") is True or by:
        share = weight * points / of_group if weight and of_group > 0 else 0
        if by and 0 < share <= 100:
            return f"about {share:.0f}% of the grade so far, by the syllabus's shares" if share >= 1 else "under 1% of the grade so far, by the syllabus's shares"
    else:
        whole = sum(_number(other.get("points_possible")) or 0 for _, other in _assignments(course))
        share = 100 * points / whole if whole > 0 else 0
    if share <= 0 or share > 100:
        return ""
    return f"about {share:.0f}% of the grade so far" if share >= 1 else "under 1% of the grade so far"


@functools.lru_cache(maxsize=32)
def _words_at(path: str, _changed: float) -> str:
    """The words of a file a course's own website shows, read once for as long as it is the same file."""
    return _file_words({"path": path})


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


A_SYLLABUS_FILE = re.compile(r"(?i)syllab|course[ _-]*(?:info|outline|guide)|강의 ?계획")  # a file that says by its name that it is one


def _syllabus_links(course: dict, base: str) -> list[dict]:
    """The files that may be a course's syllabus, the likeliest first: what its syllabus page links to (one named for a syllabus
    before the rest), then a file named for one on the course's own pages or among its materials. Until 26 December 2026 only the
    first of those was looked at, and a syllabus kept with the week 1 materials was read by nobody."""
    shown = markup.without_hidden(markup.blocks_of(course.get("syllabus") if isinstance(course.get("syllabus"), str) else "", base))
    links = sorted(markup.files_in(shown, base), key=lambda link: not A_SYLLABUS_FILE.search(link["name"]))
    # With hardly a word on it, the page is only the way to the file, whatever the file is called.
    links = [{**link, "is_it": bool(A_SYLLABUS_FILE.search(link["name"])) or len(markup.text_of(shown).split()) < 40} for link in links]
    for page in _pages(course):
        links += [{**link, "is_it": True} for link in markup.files_in(markup.without_hidden(_blocks(page, base)), base) if A_SYLLABUS_FILE.search(link["name"])]
    for module in course.get("modules") if isinstance(course.get("modules"), list) else []:
        for one in (module.get("items") if isinstance(module.get("items"), list) else []) if isinstance(module, dict) else []:
            if isinstance(one, dict) and one.get("type") == "File" and _id(one.get("file")) and A_SYLLABUS_FILE.search(_text(one.get("title"))):
                links.append({"course": _id(course["id"]), "file": _id(one["file"]), "name": _text(one["title"], 200), "href": _link(one.get("html_url"), base), "is_it": True})
    had: set[str] = set()
    return [link for link in links if not (link["file"] in had or had.add(link["file"]))]


def _files(course: dict, blocks: list[dict], got: dict, site: str = "") -> list[dict]:
    """The files what an assignment asks links to, each with how it stands: read, on its way, or why it couldn't be."""
    return _standing_of(course, markup.files_in(blocks, site), got)


def _standing_of(course: dict, links: list[dict], got: dict) -> list[dict]:
    """How each of some linked files stands: read, on its way, or why it couldn't be."""
    out = []
    for one in links:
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


def _ways(blocks=None, text=None) -> tuple[list[dict], dict | None]:
    """What one page or file says of how the grade is made up: its parts with their shares, and every scheme where it lists
    more than one way to work the grade out (the parts are then the first scheme's)."""
    several = grading.schemes_in(blocks) if text is None else grading.schemes_in_text(text)
    if several:
        return several["schemes"][0]["parts"], several
    return (grading.weights_in(blocks) if text is None else grading.weights_in_text(text)), None


def _breakdown(course: dict, base: str, got: dict | None) -> tuple[list[dict], str, list[dict], dict | None]:
    """How the syllabus says the grade is made up: its parts with their shares, where that was read (the syllabus page,
    or a file the page links to), those files with how each stands, and every scheme where the syllabus lists more than
    one ({"schemes", "rule"}, else None)."""
    read = markup.without_hidden(markup.blocks_of(course.get("syllabus") if isinstance(course.get("syllabus"), str) else "", base))
    parts, several = _ways(read)
    files = _standing_of(course, _syllabus_links(course, base)[:SYLLABUS_FILES], got or {}) if not parts else []
    for line in files:
        inside, more = _ways(text=line.get("_text", "")) if line["state"] == "read" else ([], None)
        if inside:
            return inside, line["name"], files, more
    if not parts:
        # Many courses keep the syllabus on a page of their own, not on the Syllabus tab: the front page first, then the
        # pages named for the syllabus or the grade, then the rest in the site's order.
        for page in _pages(course):
            inside, more = _ways(text=page["text"]) if page["text"] else _ways(_blocks(page, base))  # words a page hides are passed over there
            # On a page that isn't about the course or its grade, a list that comes to a hundred is the grade's only when its parts are what
            # a course is made of: the pieces of one project come to a hundred too.
            if inside and not grading.A_RUBRIC.search(page["title"]) and (page["front"] or ABOUT_THE_GRADE.search(page["title"]) or grading.of_coursework(inside)):
                return inside, _called(page), files, more
    return parts, "the syllabus" if parts else "", files, several


ABOUT_THE_GRADE = re.compile(r"(?i)syllabus|grad(?:e|ing)|course info|about this course|policies")


def _pages(course: dict) -> list[dict]:
    """A course's own pages as they were read, the likeliest to say how the grade is made up first. After the course site's own come the
    ones of the website the course keeps outside it (`site`, put there by Connections once the user let Noir read it: websites.about),
    each with its `host`: the course site's word on anything is found before theirs."""
    pages = [{"title": _text(one.get("title"), 160) or "a page", "body": one["body"], "front": one.get("front") is True, "text": "", "host": ""}
             for one in (course.get("pages") if isinstance(course.get("pages"), list) else []) if isinstance(one, dict) and isinstance(one.get("body"), str) and one["body"].strip()]
    sites = []
    for one in course.get("site") if isinstance(course.get("site"), list) else []:
        try:
            words = _words_at(one["path"], Path(one["path"]).stat().st_mtime) if one.get("path") else ""
        except OSError:
            continue  # its file is gone from Noir's folder
        if one.get("body") or words:
            sites.append({"title": _text(one.get("title"), 160) or "a page", "body": one.get("body") or "", "front": False, "text": words, "host": one["host"], "base": one.get("base") or one.get("url", ""), "url": one.get("url", ""), "path": one.get("path", "")})
    return sorted([*pages, *sites], key=lambda page: (bool(page["host"]), not page["front"], not ABOUT_THE_GRADE.search(page["title"])))  # a stable sort: otherwise the site's own order


def _blocks(page: dict, base: str) -> list[dict]:
    return markup.blocks_of(page["body"], page.get("base") or base)


def _called(page: dict) -> str:
    """A page as what was read there is said to be from."""
    return f"“{page['title']}” on its website" if page["host"] else f"the page “{page['title']}”"


def _left_out(one: dict) -> bool:
    """Whether a piece of work is left out of the grade: by the site's own word, or excused for this student."""
    return one.get("omit") is True or one.get("grading_type") == "not_graded" or _handed_in(one).get("excused") is True


def makeup(handed, got: dict | None = None) -> list[dict]:
    """How each course read whole makes up its grade, for a sum of every place's scores (grading.estimate): whether the
    site weighs its parts, each part with its weight, its own drop rules and the work it leaves out of the grade, and the
    parts the syllabus lists with their shares, with where that was read."""
    told, base = [], site_of(handed)
    for course in _courses(handed):
        if course.get("skipped") == PAST or not course_name(course):
            continue
        shares, where, _, several = _breakdown(course, base, got)
        groups = []
        for group in course.get("groups") if isinstance(course.get("groups"), list) else []:
            if not isinstance(group, dict) or not _text(group.get("name"), MAX_COURSE):
                continue
            rules = group.get("rules") if isinstance(group.get("rules"), dict) else {}
            count = lambda name: rules[name] if isinstance(rules.get(name), int) and not isinstance(rules.get(name), bool) and 0 < rules[name] < 50 else 0  # noqa: E731
            kept = [f"{KEY}:assignment:{_id(ident)}" for ident in rules.get("never_drop") if _id(ident)] if isinstance(rules.get("never_drop"), list) else []
            groups.append({"name": _text(group.get("name"), MAX_COURSE), "weight": _number(group.get("weight")) or 0.0,
                           "rules": {"drop_lowest": count("drop_lowest"), "drop_highest": count("drop_highest"), "never_drop": kept[:200]},
                           "out": [f"{KEY}:assignment:{_id(one['id'])}" for _, one in _assignments({"groups": [group]}) if _left_out(one)][:400]})
        term = term_of(course)
        told.append({"course": course_name(course), **({"term": term["name"]} if term else {}), "weighted": course.get("weighted") is True, "groups": groups[:40], "shares": shares, "from": where,
                     **({"schemes": several["schemes"], "rule": several["rule"]} if several else {})})
    return told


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
    files, papers = _files(course, shown, got or {}, base), []
    for line in files:  # a PDF is shown as it looks, a scan too: only its words can't be read then
        sheet = paper.read(line.get("path")) if line["state"] in ("read", "unreadable") else None
        if sheet:
            line.update({name: value for name, value in asked.line(line["name"], line["path"], sheet, len(papers)).items() if name not in ("name", "path")}, _sheet=sheet, _at=len(papers))
            papers.append({"name": line["name"], "path": line["path"]})
    parts = questions.split(shown) if not whole else {"intro": [], "questions": [{"label": "", "blocks": shown}] if shown else [], "after": [], "found": ""}
    source = "page" if shown else ""
    if not parts["found"] and not whole:
        # The page asks nothing by number: the questions may be in the file it hands out.
        for line in files:
            if line.get("_sheet") and line["_sheet"]["found"]:
                inside = asked.split(line["_sheet"], line["_at"])
            else:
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
    if markup.was_cut(one.get("description")):
        cant.append("These instructions are longer than Noir reads. Open them in Canvas for the rest.")
    points, attempts = _number(one.get("points_possible")), _number(one.get("allowed_attempts"))
    rubric = [{"what": _text(row.get("description"), 300), "points": _number(row.get("points"))} for row in one.get("rubric") if isinstance(row, dict) and _text(row.get("description"))][:40] \
        if isinstance(one.get("rubric"), list) else []
    shares, _, _, _ = _breakdown(course, base, got)
    weight, by = _weight(course, group, shares)
    return {"ok": True, "title": _text(one.get("name")) or "(no title)", "course": course_name(course), "intro": parts["intro"], "questions": parts["questions"], "after": parts["after"],
            "found": parts["found"], "from": source, "files": [{name: value for name, value in line.items() if not name.startswith("_")} for line in files], "papers": papers,
            "hidden": [*markup.hidden_in(read), *[line for each in files if each.get("_sheet") for line in each["_sheet"]["hidden"]]], "cant": cant, "how": [HOW[kind] for kind in types if kind in HOW], "nothing_owed": bool(types) and set(types) <= NOT_HANDED_IN_THERE,
            "points": f"{points:g}" if points is not None else "", "attempts": int(attempts) if attempts and attempts > 0 else 0,
            "group": {"name": _text(group.get("name"), 120), "weight": f"{weight:g}" if weight else "", **({"by": by} if by and weight else {})},
            "worth": _worth(course, group, one, shares), "rubric": rubric, "link": _link(one.get("html_url"), base), "read": read_at(handed)}


def _said(when: datetime) -> str:
    """A moment as the instructions say it to a model: the plain date, then the time apart from it (canvas._said)."""
    local = when.astimezone()
    return f"{local:%Y-%m-%d} at {local:%H:%M} (a {WEEKDAYS[local.weekday()]})"


def hand(handed, ref: str, got: dict | None = None) -> dict:
    """One assignment for a task to work from, its PDFs as the files they are and the rest as words: {"text": as `instructions`
    gives it, or nothing where the page has no words, "papers": each {"name", "path"}}."""
    found = _find(handed, ref)
    if not found:
        raise ConnectionProblem(NOT_THERE)
    course, _, one = found
    shown = markup.without_hidden(markup.blocks_of(one.get("description") if isinstance(one.get("description"), str) else "", site_of(handed)))
    papers = [{"name": line["name"], "path": line["path"]} for line in _files(course, shown, got or {}, site_of(handed)) if line["state"] in ("read", "unreadable") and paper.read(line.get("path"))]
    try:
        text = instructions(handed, ref, got, {each["path"] for each in papers})
    except ConnectionProblem:
        text = None
    return {"text": text, "papers": papers}


def instructions(handed, ref: str, got: dict | None = None, apart: set | tuple = ()) -> dict:
    """One assignment's instructions as a file of words for a task: its name, when it is due, its points, what its
    page says and what the files it hands out say. What the page hides is left out: it is shown to the user instead.
    `apart`: files that go with the task by themselves, by their places, whose words are not said again here."""
    found = _find(handed, ref)
    if not found:
        raise ConnectionProblem(NOT_THERE)
    course, _, one = found
    name = _text(one.get("name")) or "(no title)"
    shown = markup.without_hidden(markup.blocks_of(one.get("description") if isinstance(one.get("description"), str) else "", site_of(handed)))
    words = markup.text_of(shown)
    more = [f"From the file {line['name']}:\n\n{line['_text'].strip()}" for line in _files(course, shown, got or {}, site_of(handed)) if line["state"] == "read" and line.get("path") not in apart]
    if not words and not more:
        raise ConnectionProblem(NO_INSTRUCTIONS.format(name=name))
    due, points = _when(one.get("due_at")), _number(one.get("points_possible"))
    head = [name] + ([f"Due {_said(due)}"] if due else []) + ([f"Points: {points:g}"] if points is not None else [])
    text = "\n\n".join(part for part in ["\n".join(head), words, *more] if part)
    return {"name": f"{name} instructions", "text": text, "ext": ".txt", "words": len(text.split()), "minutes": 0}


A_SYLLABUS = re.compile(r"(?i)syllab|course (?:info|outline|guide|policies)|policies")
ON_AI = re.compile(r"(?i)integrity|honesty|\bAI\b|chatgpt|syllab|polic|course info|about this course")


def ai_rules(handed, got: dict | None = None) -> list[dict]:
    """What each course read whole that isn't over says of using AI, for concierge/ai_rules.py: {"course", "term", "link", "read", "found":
    [{"from", "lines"}], "sure", "seen", "unread"}. Its syllabus page first, then the files that links to, then the course's own pages. `seen`:
    whether there was a syllabus to read at all, so that finding nothing says something. `sure` false: no rule was found, and these are the
    sentences of a syllabus that names AI all the same, for the student to read."""
    told, base = [], site_of(handed)
    for course in _courses(handed):
        if course.get("skipped") == PAST or course.get("over") is True or not course_name(course):
            continue
        read = markup.without_hidden(markup.blocks_of(course.get("syllabus") if isinstance(course.get("syllabus"), str) else "", base))
        parts = [("its syllabus", ai_lines.found(ai_lines.pieces(read)))]
        files = _standing_of(course, [link for link in _syllabus_links(course, base) if link["is_it"] or A_SYLLABUS.search(link["name"])], got or {})
        parts += [(line["name"], ai_lines.found(ai_lines.lines_of(line["_text"]))) for line in files if line["state"] == "read"]
        pages = _pages(course)
        for page in pages:
            # A page that is about the rules is read as the syllabus is. On any other, "use" is no sign of one: a reading may be about AI.
            blocks = markup.without_hidden(_blocks(page, base))
            rows = ai_lines.lines_of(page["text"]) if page["text"] else ai_lines.pieces([{"kind": markup.HEAD, "level": 2, "runs": [{"t": page["title"]}]}, *blocks])
            lines = ai_lines.found(rows, ai_lines.RULE if page["front"] or ON_AI.search(page["title"]) else ai_lines.TOLD, course=False)
            parts.append((_called(page), lines))
        had: list[str] = []
        found = []
        for where, lines in parts:
            new = [line for line in lines if line not in had]
            had += new
            found += [{"from": where, "lines": new}] if new else []
        sure = bool(found)
        if not sure:
            named = [("its syllabus", ai_lines.named(ai_lines.pieces(read)))] + [(line["name"], ai_lines.named(ai_lines.lines_of(line["_text"]))) for line in files if line["state"] == "read"]
            found = [{"from": where, "lines": lines} for where, lines in named if lines][:1]
        unread = [line["name"] for line in files if line["state"] != "read"]
        term = term_of(course)
        # Read on the course's own website, the words are opened there.
        away = next((page["url"] for page in pages if page["host"] and found and found[0]["from"] == _called(page)), "")
        told.append({"course": course_name(course), "term": term["name"] if term else "", "read": read_at(handed), "link": away or f"{base}/courses/{_id(course['id'])}/assignments/syllabus", **({"at": urlsplit(away).netloc} if away else {}), "found": found, "sure": sure,
                     "seen": not unread and (len(markup.text_of(read).split()) >= 40 or any(line["state"] == "read" for line in files) or any(A_SYLLABUS.search(page["title"]) for page in pages)), "unread": unread})
    return told


def _weighed(course: dict) -> list[dict]:
    """The parts of the grade the site itself weighs, for a course whose syllabus lists none."""
    groups = course.get("groups") if course.get("weighted") is True and isinstance(course.get("groups"), list) else []
    return [{"name": _text(group["name"], MAX_COURSE), "weight": f"{_number(group['weight']):g}"} for group in groups
            if isinstance(group, dict) and _text(group.get("name"), MAX_COURSE) and (_number(group.get("weight")) or 0) > 0]


def syllabus(handed, got: dict | None = None) -> list[dict]:
    """What each course read whole says of itself, for taken.py: {"course", "term", "told": its paragraphs, each (whether it is a heading,
    its words), "parts": the parts of the grade it lists, else the ones the site weighs}. Its syllabus page, then the files that links to, then its own pages that are about
    the course or its grade. A course that ended lately is one too: its last grades are still coming in."""
    told, base = [], site_of(handed)
    for course in _courses(handed):
        if course.get("skipped") == PAST or not course_name(course):
            continue
        read = markup.blocks_of(course.get("syllabus") if isinstance(course.get("syllabus"), str) else "", base)
        rows = ai_lines.pieces(read)  # what a page hides is in none of its lines
        for line in _standing_of(course, [link for link in _syllabus_links(course, base) if link["is_it"] or A_SYLLABUS.search(link["name"])], got or {}):
            if line["state"] == "read":
                rows += ai_lines.lines_of(line["_text"])
        for page in _pages(course):
            if page["front"] or ABOUT_THE_GRADE.search(page["title"]):
                rows += [(True, page["title"]), *(ai_lines.lines_of(page["text"]) if page["text"] else ai_lines.pieces(_blocks(page, base)))]
        term = term_of(course)
        told.append({"course": course_name(course), "term": term["name"] if term else "", "told": rows, "parts": _breakdown(course, base, got)[0] or _weighed(course)})
    return told


def typed(handed) -> list[dict]:
    """What the user typed there as their own answers, newest first: of each piece of work the longest thing they typed, with what it had
    asked. Only of a reading the user let hold it, and never of a quiz or a course that is over by a term."""
    out = []
    for course in _courses(handed):
        for _, one in _assignments(course):
            made = one.get("submission") if isinstance(one.get("submission"), dict) else {}
            texts = [markup.text_of(markup.blocks_of(each, site_of(handed))) for each in made.get("typed") or [] if isinstance(each, str)] if isinstance(made.get("typed"), list) else []
            if not any(texts) or one.get("quiz") is True or course.get("skipped"):
                continue
            asked = markup.text_of(markup.blocks_of(one.get("description") if isinstance(one.get("description"), str) else "", site_of(handed)))  # without what the page hides
            out.append({"id": f"{KEY}:assignment:{_id(one['id'])}", "title": _text(one.get("name")) or "(no title)", "course": course_name(course), "when": _text(made.get("submitted_at"), 40),
                        "text": max(texts, key=len), "asks": asked})
    return sorted(out, key=lambda one: one["when"], reverse=True)


def listed(handed, now: datetime, most: int = 12) -> list[dict]:
    """What is still to hand in with instructions to read, soonest first: what a task form offers to pick from."""
    found = [one for one in items_of(handed, now)["items"] if one["state"] not in (HANDED_IN, EXCUSED, DONE, NOTHING)]
    return [{"id": one["ref"], "name": one["title"], "when": one["due"], "minutes": 0, "folder": one["course"]} for one in found][:most]


def wanted_files(handed, now: datetime, got: dict | None = None, apart=None) -> list[dict]:
    """The files Noir asks the helper for after a reading: those the instructions of work still to hand in link to, due
    from two weeks back to three weeks on, of a kind Noir reads, not asked for before. Never a course's files as such: fetching
    one shows at Canvas as opened by the student. `apart`: whether a course, by its name and term, is one the student hid: none of its is asked for."""
    if not usable(handed):
        return []
    site, wanted, got = site_of(handed), [], got if isinstance(got, dict) else {}
    first, last = now - timedelta(days=FILE_BACK_DAYS), now + timedelta(days=FILE_DAYS)

    def readable(link: dict) -> bool:
        where, named = urlsplit(link["href"]), link["name"].lower()
        # Only a file at the school's own address, and by its name one Noir can read; a name that says nothing is tried.
        return f"{where.scheme}://{where.netloc}" == site and not ("." in named[-6:] and not named.endswith(READABLE))

    courses = [course for course in _courses(handed) if apart is None or not apart(course_name(course), _text(course.get("term"), 60))]
    # A syllabus that is a file: where its page gives no breakdown of the grade, the file it links to is read for one.
    for course in courses:
        if course.get("skipped") == PAST:
            continue
        shown = markup.without_hidden(markup.blocks_of(course.get("syllabus") if isinstance(course.get("syllabus"), str) else "", site))
        if grading.weights_in(shown):
            continue
        for link in [link for link in _syllabus_links(course, site) if readable(link)][:SYLLABUS_FILES]:
            key = f"{link['course'] or _id(course['id'])}/{link['file']}"
            if key not in got and key not in {f"{w['course']}/{w['file']}" for w in wanted}:
                wanted.append({"site": site, "course": link["course"] or _id(course["id"]), "file": link["file"]})
    for course in courses:
        for _, one in _assignments(course):
            due = _when(one.get("due_at"))
            if due is None or not first <= due <= last or _state(one) in (HANDED_IN, EXCUSED, DONE, NOTHING):
                continue
            shown = markup.without_hidden(markup.blocks_of(one.get("description") if isinstance(one.get("description"), str) else "", site))
            for link in markup.files_in(shown, site):
                key = f"{link['course'] or _id(course['id'])}/{link['file']}"
                if key in got or not readable(link):
                    continue
                if key not in {f"{w['course']}/{w['file']}" for w in wanted}:
                    wanted.append({"site": site, "course": link["course"] or _id(course["id"]), "file": link["file"]})
    return wanted[:MAX_WANTED]


def course_sheet(handed, name: str, same=None, got: dict | None = None, fits=None) -> dict:
    """What Noir read of one course: its syllabus as the site shows it, how the grade is made up (by the site, and by
    the syllabus where it lists the parts with their shares), every piece of work, its materials by name, the other
    sites it sends students to, and what couldn't be read. `fits(term)`: whether a term is the one asked about, for a course that
    was taken in two."""
    same = same or (lambda one, other: one.strip().lower() == other.strip().lower())
    named = [one for one in _courses(handed) if same(course_name(one), str(name or "")) or same(_text(one.get("name"), MAX_COURSE), str(name or ""))] if usable(handed) else []
    course = next((one for one in named if fits and fits((term_of(one) or {}).get("name", ""))), named[0] if named else None)
    if course is None:
        return {"ok": False, "why": NOT_THERE}
    base = site_of(handed)
    read = markup.blocks_of(course.get("syllabus") if isinstance(course.get("syllabus"), str) else "", base)
    stands = _standing([course])
    shares, shares_from, looked_in, several = _breakdown(course, base, got)
    # The syllabus itself, where it is a file: shown as it looks where that can be drawn, else by its words; and any other
    # file Noir looked in for how the grade is made up, by its name alone.
    syllabus_files, papers = [], []
    links = _syllabus_links(course, base)
    is_it = {link["file"] for link in links if link["is_it"]}
    for line in _standing_of(course, [link for link in links if link["file"] in is_it | {one["file"] for one in looked_in}][:SYLLABUS_FILES], got or {}):
        sheet = paper.read(line.get("path")) if line["state"] in ("read", "unreadable") and line["file"] in is_it else None
        if sheet:
            line.update(state="read" if line["state"] == "read" else asked.SCANNED, pages=sheet["pages"], more=sheet["more"], pics=[f"{len(papers)}/p{at}" for at in range(sheet["pages"])])
            papers.append({"name": line["name"], "path": line["path"]})
        elif line["state"] == "read" and line["file"] in is_it:
            line["blocks"] = markup.from_text(line["_text"])
        elif line["state"] == "waiting" and shares_from == "the syllabus":
            line["state"] = "left"  # its page says how the grade is made up, so the file was never asked for
        syllabus_files.append(line)
    # A syllabus the course keeps on its own website: shown beside those, a PDF as it looks and a page by its words.
    for page in [page for page in _pages(course) if page["host"] and A_SYLLABUS_FILE.search(page["title"])][:SYLLABUS_FILES]:
        sheet = paper.read(page["path"]) if page["path"] else None
        line = {"course": "", "file": "", "name": page["title"], "href": page["url"], "host": page["host"], "state": "read"}
        if sheet:
            line.update(pages=sheet["pages"], more=sheet["more"], pics=[f"{len(papers)}/p{at}" for at in range(sheet["pages"])])
            papers.append({"name": page["title"], "path": page["path"]})
        else:
            line["blocks"] = markup.from_text(page["text"]) if page["text"] else markup.without_hidden(_blocks(page, base))
        syllabus_files.append(line)
    groups, work = [], []
    for group in course.get("groups") if isinstance(course.get("groups"), list) else []:
        if not isinstance(group, dict):
            continue
        mine = [one for _, one in _assignments({"groups": [group]})]
        weight, by = _weight(course, group, shares)
        groups.append({"name": _text(group.get("name"), 120) or "Assignments", "weight": f"{weight:g}" if weight is not None and (by or course.get("weighted") is True) else "", "count": len(mine),
                       **({"by": by} if by else {})})
        for one in mine:
            due = _when(one.get("due_at"))
            graded, score = _score(one)
            work.append({"id": f"{KEY}:assignment:{_id(one['id'])}", "title": _text(one.get("name")) or "(no title)", "due": due.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if due else "",
                         "state": _state(one), "graded": graded, "score": score, "group": groups[-1]["name"], "kind": _kind(one),
                         **({"nothing": True} if _types(one) and set(_types(one)) <= NOT_HANDED_IN_THERE else {})})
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
    for page in [page for page in _pages(course) if not page["host"]]:  # a link on one of the course's own pages is somewhere the course sends its students too
        for block in markup.without_hidden(markup.blocks_of(page["body"], base)):
            for run in block.get("runs", []):
                if run.get("href") and not run.get("img"):
                    outside(_text(run["t"], 120) or "a link", run["href"])
    # The course's own menu, as the site lists it: its own sections, and the other sites it opens (a line the student is not shown is left out).
    menu = [{"label": _text(tab.get("label"), 80), "outside": tab.get("type") == "external"} for tab in (course.get("tabs") if isinstance(course.get("tabs"), list) else [])
            if isinstance(tab, dict) and _text(tab.get("label"), 80) and tab.get("hidden") is not True][:60]
    # Where its work is handed in, by the site's own word for each piece: at the site, through another site's tool, or nowhere (on paper, in class).
    where: dict[tuple, int] = {}
    for _, one in _assignments(course):
        types, tool = _types(one), urlsplit(one["tool"]).hostname if isinstance(one.get("tool"), str) and one["tool"] else ""
        at = ("tool", tool or "") if "external_tool" in types or tool else ("nothing", "") if types and set(types) <= NOT_HANDED_IN_THERE else ("site", "")
        where[at] = where.get(at, 0) + 1
    handed_in = [{"at": at, "host": host, "count": count} for (at, host), count in sorted(where.items(), key=lambda pair: -pair[1])]
    trouble = [{"list": _text(what, 40), "why": _text(str(why), 120)} for what, why in course["trouble"].items()] if isinstance(course.get("trouble"), dict) else []
    return {"ok": True, "name": course_name(course), "full": own_name(_text(course.get("name"), 200)), "term": _text(course.get("term"), 80), "standing": stands[0] if stands else None,
            "syllabus": markup.without_hidden(read), "hidden": markup.hidden_in(read), "weighted": course.get("weighted") is True, "groups": groups, "work": work[:MAX_SHEET],
            # What the syllabus itself says of the grade's parts, where code found them coming to a hundred, and where that was read.
            "shares": shares, "shares_from": shares_from, **({"schemes": several["schemes"], "rule": several["rule"]} if several else {}), "syllabus_files": [{name: value for name, value in line.items() if not name.startswith("_")} for line in syllabus_files], "papers": papers,
            "hides": course.get("hides_total") is True, **({"past": True, "why": PAST_COURSE} if course.get("skipped") == PAST else {}), **({"over": True} if course.get("over") is True else {}),
            "menu": menu, "handed_in": handed_in, "pages": [page["title"] for page in _pages(course) if not page["host"]][:60],
            "modules": modules[:MAX_SHEET], "links": links, "trouble": trouble, "read": _text(course.get("read"), 40) or read_at(handed), "link": f"{base}/courses/{_id(course['id'])}" if base else ""}


def courses_of(handed, whole: bool = False) -> list[str]:
    """The courses a reading holds, by name. `whole`: only those whose work was read, not one handed over by its name and grade alone."""
    return [course_name(course) for course in _courses(handed) if course_name(course) and not (whole and course.get("skipped") == PAST)]


def named_in(handed) -> list[dict]:
    """The courses a reading holds the work of, each with the name the site gives it whole and its term: what a course's
    own folder at another place is told by."""
    return [{"course": course_name(course), "full": own_name(_text(course.get("name"), MAX_TITLE)), "term": _text(course.get("term"), 60)} for course in _courses(handed) if course_name(course) and course.get("skipped") != PAST]


A_HOST = re.compile(r"https?://([a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+)", re.IGNORECASE)
MAX_HOSTS = 80


def hosts_in(handed) -> dict:
    """The other sites a reading's courses link to anywhere (a module, a page, a syllabus, a tool), each by its host alone
    with how many courses do: how Noir already knows where a school keeps its recordings."""
    mine, found = urlsplit(site_of(handed)).hostname or "", Counter()
    for course in _courses(handed):
        if course.get("skipped") != PAST:
            found.update({host.lower() for host in A_HOST.findall(json.dumps(course, ensure_ascii=False))} - {mine})
    return dict(found.most_common(MAX_HOSTS))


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
    # What a student typed there as their own answers, made up like the rest.
    surprised = ("<p>What surprised me is that nobody in the story says what happened to the brother. I kept waiting for it. The narrator talks around it for six pages, and then the last line is about the weather.</p>"
                 "<p>I don't think that's an accident. She's telling us she can't say it yet. I'd have cut the scene at the station though, it slows everything down right when I wanted an answer.</p>")
    enzymes = ("<p>We ran the enzyme at five temperatures and timed how long the starch took to go. It was fastest at 40 degrees, which is what we'd guessed. At 60 it barely moved.</p>"
               "<p>I think our 20 degree run is off. The bath hadn't settled when we started, so that one's probably too fast. If I did it again I'd wait ten minutes and run each one twice.</p>")
    term, before = terms.practice_names(now)
    spans = {"term": term, "term_start": at(-60, 8, 0), "term_end": at(25)}
    # A course's own menu: the site's own sections, and the other sites it opens.
    menu = lambda course, *outside: [{"id": name.lower(), "label": name, "type": "internal", "html_url": f"/courses/{course}/{name.lower()}", "hidden": False} for name in ("Home", "Syllabus", "Assignments", "Grades", "Modules")] + [  # noqa: E731
        {"id": f"context_external_tool_{at}", "label": name, "type": "external", "html_url": f"/courses/{course}/external_tools/{at}", "hidden": False} for at, name in enumerate(outside, 1)]
    courses = [
        {"id": "1", "name": "Introductory Biology", "code": "BIO 201", **spans, "weighted": True,
         "syllabus": "<h3>BIO 201: Introductory Biology</h3><p>Lectures Monday, Wednesday and Friday at 10:00. Labs on Thursday.</p><h4>Grading</h4>"
                     "<table><tr><th>Part</th><th>Share</th></tr><tr><td>Labs</td><td>30%</td></tr><tr><td>Quizzes</td><td>20%</td></tr><tr><td>Exams</td><td>50%</td></tr></table>"
                     "<h4>Late work</h4><p>Labs lose 10% a day for up to three days. <strong>No late quizzes.</strong></p><h4>Working together</h4>"
                     "<p>Talk through the labs with your partner, and write your own report. Ask before using an AI tool for anything you hand in.</p>",
         "enrollments": [{"type": "student", "computed_current_score": 91.4, "computed_current_grade": "A-"}],
         "groups": [{"id": "11", "name": "Labs", "weight": 30, "assignments": [
                         work(1, 1, "Lab report 3", at(-2), lab_3, 20, handed={"workflow_state": "unsubmitted", "missing": True}),
                         work(7, 1, "Lab report 2", at(-12), "<p>Write up the enzyme lab.</p>", 20, handed={"workflow_state": "graded", "score": 18, "submitted_at": at(-13), "typed": [enzymes]})]},
                    {"id": "12", "name": "Quizzes", "weight": 20, "assignments": [
                         work(4, 1, "Quiz 6", at(3, 14, 0), "<p>Covers lectures 14 to 16. Twenty minutes, one attempt.</p>", 10, ("online_quiz",), quiz=True, allowed_attempts=1)]},
                    # A line in the gradebook for an exam sat on paper: nothing is handed in for it, and it is no work to hand in.
                    {"id": "13", "name": "Exams", "weight": 50, "assignments": [
                         work(9, 1, "Midterm bubble", at(-20, 11, 0), "", 50, ("none",), handed={"workflow_state": "graded", "score": 44})]}],
         "modules": [{"name": "Week 8: Membranes", "items": [{"title": "Lecture 15 slides", "type": "File", "html_url": f"{site}/courses/1/modules/items/1"},
                                                              {"title": "Lab 3 handout", "type": "File", "html_url": f"{site}/courses/1/modules/items/2"},
                                                              {"title": "Lecture recordings", "type": "ExternalTool", "external_url": "https://practice.hosted.panopto.com/Panopto"}]}],
         "tabs": menu(1, "Gradescope", "Panopto Recordings")},
        # A course that shows each score and hides its total, and keeps no weights at the site: the syllabus has them, as
        # two schemes of which the higher counts. Its midterms are marked at the other place.
        {"id": "2", "name": "Calculus II", "code": "MATH 240", **spans, "weighted": False, "hides_total": True,
         "syllabus": "<p>Problem sets are due on Tuesdays and are handed in on Gradescope. The midterms are marked there too. The schedule is on the <a href=\"https://math240.practice.example/\">course website</a>.</p>"
                     "<p><strong>Grading scheme 1</strong></p><ul><li>Problem sets: 40%</li><li>Midterm 1: 15%</li><li>Midterm 2: 15%</li><li>Final: 30%</li></ul>"
                     "<p><strong>Grading scheme 2</strong></p><ul><li>Problem sets: 40%</li><li>Best midterm: 20%</li><li>Final: 40%</li></ul>"
                     "<p>Your grade is the higher of the two. Office hours are after lecture on Mondays, and the help room is open every afternoon.</p>",
         "enrollments": [{"type": "student", "computed_current_score": None, "computed_current_grade": None}],
         "groups": [{"id": "21", "name": "Problem sets", "weight": 0, "assignments": [
                         work(2, 2, "Problem set 9", at(0), set_9, 20),
                         work(8, 2, "Problem set 8", at(-7), "<ol><li>Integrate by parts.</li><li>Find the area between the curves.</li></ol>", 20, handed={"workflow_state": "graded", "score": 19, "submitted_at": at(-8)})]}],
         "modules": [{"name": "Problem sets", "items": [{"title": "Gradescope", "type": "ExternalTool", "external_url": "https://www.gradescope.com/"}]}], "tabs": menu(2, "Gradescope")},
        {"id": "3", "name": "College Writing", "code": "ENGL 110", **spans, "weighted": True,
         "syllabus": "<p>Three essays, each drafted, discussed and revised. Reading responses every week. We meet twice a week and most of our time goes to talking about what you wrote.</p>"
                     "<h4>Using AI</h4><p>You are welcome to use AI tools to talk through a reading or to test yourself. Anything you hand in has to be written by you, start to finish.</p>",
         "enrollments": [{"type": "student", "computed_current_score": 88.0, "computed_current_grade": "B+"}],
         "groups": [{"id": "31", "name": "Essays", "weight": 60, "assignments": [work(5, 3, "Essay draft", at(4), essay, 50, ("online_upload", "online_text_entry"))]},
                    {"id": "32", "name": "Responses", "weight": 40, "assignments": [
                         work(3, 3, "Reading response", at(2, 9, 0), reading, 5, ("online_text_entry",), handed={"workflow_state": "submitted", "submitted_at": at(-1), "typed": [surprised]})]}],
         "modules": []},
        # A course of the term before: the helper hands over its name, its term and the final grade, and reads none of its work.
        {"id": "4", "name": "General Chemistry", "code": "CHEM 142", "term": before, "term_start": at(-170, 8, 0), "term_end": at(-75), "skipped": PAST, "weighted": False,
         "syllabus": "", "enrollments": [{"type": "student", "computed_current_score": 86.2, "computed_final_score": 86.2, "computed_final_grade": "B"}], "groups": [], "modules": []},
        # A course of the term that has yet to begin, with its first piece of work up already: it stands under its own term.
        {"id": "5", "name": "Organic Chemistry", "code": "CHEM 238", "term": terms.practice_next(now), "term_start": at(20, 8, 0), "term_end": at(110), "weighted": True,
         "syllabus": f"<p>The whole syllabus is here: <a class=\"instructure_file_link\" href=\"{site}/courses/5/files/81/download\">CHEM 238 syllabus.pdf</a></p><p>We begin in the first week of term. Bring the lab manual.</p><h4>AI</h4><p>What you may use AI for changes from one problem set to the next. The top of each sheet says what is allowed that week. "
                     "If it says nothing, ask me before you assume it is fine.</p>", "enrollments": [{"type": "student", "computed_current_score": None, "computed_current_grade": None}],
         "groups": [{"id": "51", "name": "Problem sets", "weight": 40, "assignments": [
                         work(11, 5, "Introduction survey", at(22), "<p>Tell us which lab section you are in, and one thing you hope to learn.</p>", 5, ("online_text_entry",))]},
                    {"id": "52", "name": "Exams", "weight": 60, "assignments": []}],
         "modules": [], "tabs": menu(5)},
    ]
    handout = ("Lab 3: Osmosis in potato cores\n\nBefore you start, read section 7.3.\n\n1. State your hypothesis for how the mass of a core changes with the sugar concentration.\n"
               "2. Plot the percentage change in mass against concentration. Label both axes.\n3. From your plot, estimate the concentration at which the mass does not change. What does it tell you about the cells?\n"
               "4. Name two sources of error and how each would change your result.\n")
    return ({"version": 1, "site": site, "kind": KEY, "read": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "helper": "practice", "courses": courses},
            {"1/71": {"name": "Lab 3 handout.pdf", "text": handout}, "5/81": {"name": "CHEM 238 syllabus.pdf", "path": str(SAMPLE_SYLLABUS)}})
