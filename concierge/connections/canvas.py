"""Canvas, a school's course site: what is due there, read one of two ways.

With an access token Canvas made for the user, its planner list is read: everything with
a date in the user's courses, and for each thing to hand in whether it was handed in, is
missing or was excused; and, since 22 December 2026 (the user's word that Noir may read
their scores), where they stand in each course as Canvas itself works it out and shows it
to them. With the user's private calendar link, the calendar file is read:
dates only. Both come out as the same items (shape.item).

Code reads and decides everything here. No model sees a date, and nothing is written to
Canvas: every request is a GET. The token goes only to the address the user gave, never to
an address a reply names (a next page is asked for at the user's address whatever host the
reply names, and a redirect is refused and said), and no message for the user ever holds
the token or the calendar link.

Canvas's own rule, read on 19 December 2026 (developerdocs.instructure.com, OAuth2, Manual
Token Generation): a token made by hand is for one's own use, and an app used by other
people must get its tokens through Canvas's sign-in, with a key each school's admin gives.
So the token way is for the person trying Noir on their own account; the calendar link is
the way that is anyone's to use.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlsplit

from . import canvas_whole
from .canvas_whole import BROWSER
from .shape import (ADDRESS, DONE, EXCUSED, FIRST_YEAR, HANDED_IN, LAST_YEAR, MAX_TITLE, MISSING, NOT_HANDED_IN, NOTHING, SECRET, Connection, ConnectionProblem, Consent, Gives, Reach,
                    Setting, Way, item, own_name, standing_lines)

KEY = "canvas"
TOKEN = "token"
FEED = "feed"
TIMEOUT = 20  # seconds for one request
BACK_DAYS = 14  # how far back is asked for, so what is overdue is found
AHEAD_DAYS = 28
PER_PAGE = 100
MAX_PAGES = 10  # of one list: a thousand things with a date in six weeks is no student's term
GUARD = "while(1);"  # what Canvas puts before JSON it sends a signed-in browser
MAX_ITEMS = 500
MAX_FEED_CHARS = 4_000_000
LOOPBACK = "127.0.0.1"  # a stand-in on this computer, the one address taken without https
NOT_DUE = ("announcement",)  # in the planner list, and nothing to do by a date
# What a task can be handed the instructions of, by where Canvas keeps each kind's own record.
INSTRUCTED = {"assignment": "assignments", "quiz": "quizzes", "discussion_topic": "discussion_topics"}
REF = re.compile(r"(\d+)/(assignments|quizzes|discussion_topics)/(\d+)")  # an item's `ref`: course, kind, id
IN_A_LINK = re.compile(r"/courses/(\d+)/(assignments|quizzes|discussion_topics)/(\d+)(?:/|$)")
LISTED = 12  # things listed to pick from
MAX_INSTRUCTIONS = 200_000  # characters of one thing's instructions
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

# What Canvas calls each kind of thing, in a plain word.
KINDS = {"assignment": "assignment", "sub_assignment": "assignment", "quiz": "quiz", "discussion_topic": "discussion", "discussion_topic_checkpoint": "discussion",
         "wiki_page": "page", "planner_note": "note", "calendar_event": "event", "assessment_request": "peer review"}

NOT_AN_ADDRESS = "That doesn't look like a web address. It is what the address bar shows when you are in Canvas, like canvas.yourschool.edu."
NOT_SECURE = "Noir only connects to an address that starts with https, so nobody on the way can read what is sent."
NO_TOKEN = "Paste the access token Canvas made for you."
UNREACHED = "Couldn't reach {host}. Check the address, and that this computer is online."
TOO_SLOW = "{host} took too long to answer. Try again in a moment."
REFUSED = "Canvas didn't accept that token. It may have been deleted or have run out: make a new one in Canvas, under Account, Settings, New access token."
NOT_ALLOWED = "Canvas says this token may not read that. Your school may have switched it off for students. The calendar link still works."
BUSY = "Canvas is answering too many requests right now. Noir will try again later."
TROUBLED = "Canvas at {host} is having trouble right now. Noir will try again later."
MOVED = "That address sends Noir on to {to}. If that is your school's Canvas, use that address instead."
NOT_CANVAS = "{host} answered, but not the way Canvas does. Check the address."
NOT_A_LINK = "That doesn't look like a calendar link. In Canvas, open Calendar and choose Calendar Feed: the link starts with https and ends with .ics."
NOT_A_FEED = "That link answered, but not with a calendar. Copy it again from Calendar, Calendar Feed in Canvas."
FEED_GONE = "Canvas no longer answers at that calendar link. Copy it again from Calendar, Calendar Feed."
NOT_BY_ITS_NUMBER = "Noir reads assignments by their own address. Open this one from your course's Assignments page in Canvas and copy that address."
NOT_A_THING = "That isn't an assignment, quiz or discussion of your Canvas. Copy its address from the address bar while it is open in Canvas."
ANOTHER_SITE = "That link is for another site, not your school's Canvas at {host}."
THING_GONE = "Canvas has no such assignment, quiz or discussion any more, or this token may not read it."
NO_INSTRUCTIONS = "“{name}” has no instructions in Canvas: only its title and date."
GIVES = Gives(what="Instructions", listed="Due soon, with instructions to read", paste="Or paste the address of an assignment, quiz or discussion",
              placeholder="https://canvas.yourschool.edu/courses/…/assignments/…")

DECLARATION_ABOUT = "What is due in your courses, from your school's Canvas."
LEAVES = "Requests go to your school's Canvas and nowhere else. Nothing of yours is sent to it, and nothing there is changed. Putting an answer in a hand-in page is a switch of its own, in Settings."


# ---------------------------------------------------------------- the address


def _web(text: str) -> tuple[str, str, str]:
    """An address as typed, taken apart: how it is reached, the host with its port, the path."""
    text = str(text or "").strip()
    if not text or re.search(r"\s", text):
        return "", "", ""
    if text.lower().startswith("webcal://"):  # how some calendars hand the same link over
        text = "https://" + text[9:]
    parts = urlsplit(text if "://" in text else f"https://{text}")
    if parts.username or parts.password or not parts.hostname:
        return "", "", ""
    return parts.scheme.lower(), parts.netloc.lower(), parts.path + (f"?{parts.query}" if parts.query else "")


def _checked(scheme: str, host: str, problem: str) -> None:
    name = host.split(":")[0]
    if scheme not in ("http", "https") or not name or ("." not in name):
        raise ConnectionProblem(problem)
    if scheme != "https" and name != LOOPBACK:
        raise ConnectionProblem(NOT_SECURE)


def address_of(text: str) -> str:
    """Where a school's Canvas is, from what the user typed: https and the host, nothing after it."""
    scheme, host, _ = _web(text)
    _checked(scheme, host, NOT_AN_ADDRESS)
    return f"{scheme}://{host}"


def feed_link(text: str) -> str:
    """A calendar feed's link, as Canvas gives it: a file ending in .ics."""
    scheme, host, path = _web(text)
    _checked(scheme, host, NOT_A_LINK)
    if not path.split("?")[0].lower().endswith(".ics"):
        raise ConnectionProblem(NOT_A_LINK)
    return f"{scheme}://{host}{path}"


def _host(address: str) -> str:
    return urlsplit(address).netloc


# ---------------------------------------------------------------- asking


def _get(url: str, headers: dict | None = None, params: dict | None = None):
    """One request to the internet. A redirect is never followed: where it points is said instead."""
    import requests

    return requests.get(url, headers=headers or {}, params=params or {}, timeout=TIMEOUT, allow_redirects=False)


def _ask(get, url: str, headers: dict | None = None, params: dict | None = None, gone: str = "", missing: str = ""):
    """One request, with every trouble turned into words for the user. The words name the
    host and never the address asked: a calendar link is a secret in itself."""
    import requests

    host = _host(url)
    try:
        reply = (get or _get)(url, headers=headers or {}, params=params or {})
    except requests.Timeout:
        raise ConnectionProblem(TOO_SLOW.format(host=host)) from None
    except requests.RequestException:
        raise ConnectionProblem(UNREACHED.format(host=host)) from None
    code = reply.status_code
    if 300 <= code < 400:
        to = _host(str(reply.headers.get("Location") or ""))
        raise ConnectionProblem(MOVED.format(to=to) if to and to != host else NOT_CANVAS.format(host=host))
    if code == 429 or (code == 403 and "rate limit" in str(reply.text or "")[:300].lower()):
        raise ConnectionProblem(BUSY)
    if code in (401, 404) and gone:
        raise ConnectionProblem(gone)
    if code == 404 and missing:  # only a thing that isn't there: a token refused is still said as one
        raise ConnectionProblem(missing)
    if code == 401:
        raise ConnectionProblem(REFUSED)
    if code == 403:
        raise ConnectionProblem(NOT_ALLOWED)
    if code >= 500:
        raise ConnectionProblem(TROUBLED.format(host=host))
    if code != 200:
        raise ConnectionProblem(NOT_CANVAS.format(host=host))
    return reply


def _rows(reply):
    """A reply's JSON, with or without the guard Canvas sometimes puts before it."""
    try:
        return reply.json()
    except ValueError:
        text = str(reply.text or "").lstrip()
        if not text.startswith(GUARD):
            raise
        return json.loads(text[len(GUARD):])


def _lists(get, base: str, path: str, token: str, params: dict) -> list:
    """Every row of one of Canvas's lists, page after page. A next page is asked for at the
    address the user gave, whatever host the reply names: a school reached by a name of its
    own names another in its replies, and the token goes nowhere but where the user sent it."""
    rows, url, asked = [], f"{base}{path}", dict(params, per_page=PER_PAGE)
    for _ in range(MAX_PAGES):
        reply = _ask(get, url, {"Authorization": f"Bearer {token}"}, asked)
        try:
            page = _rows(reply)
        except ValueError:
            raise ConnectionProblem(NOT_CANVAS.format(host=_host(base))) from None
        if not isinstance(page, list):
            raise ConnectionProblem(NOT_CANVAS.format(host=_host(base)))
        rows += page
        more = re.search(r'<([^>]+)>\s*;\s*rel="next"', str(reply.headers.get("Link") or ""))
        there = urlsplit(more.group(1)) if more else None
        if not there or not there.path.startswith("/"):
            break
        url, asked = f"{base}{there.path}{'?' + there.query if there.query else ''}", {}  # the next page's address carries what was asked
    return rows


def _course_rows(get, base: str, token: str, totals: bool = False) -> list:
    """The user's courses now, as Canvas lists them. With `totals`, each has the user's own totals in it where the
    course shows them to students (`total_scores`): the same one list, asked for a little more."""
    rows = _lists(get, base, "/api/v1/courses", token, {"enrollment_state": "active", **({"include[]": "total_scores"} if totals else {})})
    return [row for row in rows if isinstance(row, dict) and row.get("id") is not None]


def _named(rows: list) -> dict:
    """Each course by the short name Canvas shows for it."""
    return {str(row.get("id")): own_name(str(row.get("course_code") or row.get("name") or "")) for row in rows}


def _courses(get, base: str, token: str) -> dict:
    return _named(_course_rows(get, base, token))


def standing_in(rows: list) -> list[dict]:
    """Where the user stands in each course, by Canvas's own sum: the current score, and the letter where the course
    has one. Nothing is worked out here. A course that hides its totals from students says neither, and is left out."""
    told = []
    for row in rows:
        mine = next((one for one in row.get("enrollments") or [] if isinstance(one, dict) and str(one.get("type") or "").lower().startswith("student")), None)
        name = _named([row])[str(row.get("id"))]
        if mine is None or not name:
            continue
        score, grade = mine.get("computed_current_score"), mine.get("computed_current_grade")
        known = isinstance(score, (int, float)) and not isinstance(score, bool) and 0 <= score < 1000
        told.append({"course": name, "score": f"{score:.1f}" if known else "", "grade": grade.strip() if isinstance(grade, str) else ""})
    return standing_lines(told)  # which leaves out a course that says neither


# ---------------------------------------------------------------- the planner list


def _when(text) -> datetime | date | None:
    """A moment as Canvas writes it, or a day when it gives no time."""
    text = str(text or "").strip()
    try:
        if len(text) == 10:
            day = date.fromisoformat(text)
            return day if FIRST_YEAR <= day.year <= LAST_YEAR else None
        when = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (when if when.tzinfo else when.replace(tzinfo=timezone.utc)) if FIRST_YEAR <= when.year <= LAST_YEAR else None  # a year typed wrong is no date


def _state(handed, ticked: dict) -> str:
    """Where a thing stands, from what Canvas says of the user's own work on it. A zero
    given for work never handed in is graded and missing at once: that is missing."""
    if not isinstance(handed, dict):
        return DONE if ticked.get("marked_complete") else NOTHING
    if handed.get("excused"):
        return EXCUSED
    if handed.get("submitted") or handed.get("needs_grading"):
        return HANDED_IN
    if ticked.get("marked_complete"):
        return DONE
    if handed.get("missing"):
        return MISSING
    return HANDED_IN if handed.get("graded") else NOT_HANDED_IN


def _link(address, base: str) -> str:
    """Where the thing is in Canvas, only when that is at the school's own address."""
    address = str(address or "")
    if address.startswith("/") and not address.startswith("//"):
        return base + address
    return address if address.startswith(f"{base}/") else ""


def _past(due: datetime | date, now: datetime) -> bool:
    return due < now if isinstance(due, datetime) else due < now.astimezone().date()


def from_planner(rows: list, courses: dict, base: str, now: datetime) -> list[dict]:
    """Canvas's planner rows as items. A row with no date, or not a thing to do by one, is left out."""
    items = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        kind = str(row.get("plannable_type") or "").lower()
        thing = row.get("plannable") if isinstance(row.get("plannable"), dict) else {}
        due = _when(row.get("plannable_date") or thing.get("due_at") or thing.get("todo_date") or thing.get("start_at"))
        if kind in NOT_DUE or due is None:
            continue
        ticked = row.get("planner_override") if isinstance(row.get("planner_override"), dict) else {}
        state = _state(row.get("submissions"), ticked)
        if ticked.get("dismissed") and _past(due, now) and state in (MISSING, NOT_HANDED_IN):
            continue  # put away by the user in Canvas itself
        course = courses.get(str(row.get("course_id"))) or row.get("context_name") or ""
        # What a task can be handed more of: the instructions of an assignment, a quiz or a discussion, by its own record.
        ref = f"{row.get('course_id')}/{INSTRUCTED[kind]}/{row.get('plannable_id')}" if kind in INSTRUCTED else ""
        items.append(item(KEY, f"{kind}:{row.get('plannable_id')}", thing.get("title") or thing.get("name") or "", due, course=course,
                          kind=KINDS.get(kind, kind.replace("_", " ")), link=_link(row.get("html_url"), base), state=state,
                          ref=ref if REF.fullmatch(ref) else "",
                          # Canvas says a grade was posted. Only that it was: the planner list holds no score, and none is asked for.
                          graded=isinstance(row.get("submissions"), dict) and row["submissions"].get("graded") is True))
    return items


# ---------------------------------------------------------------- the calendar file


def _unfolded(text: str) -> list[str]:
    """A calendar file's lines, a line carried over onto the next put back together."""
    lines: list[str] = []
    for line in str(text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if line[:1] in (" ", "\t") and lines:
            lines[-1] += line[1:]
        elif line:
            lines.append(line)
    return lines


def _plain(text: str) -> str:
    return re.sub(r"\\([\\,;])", r"\1", str(text or "").replace("\\n", " ").replace("\\N", " "))


def _feed_when(value: str, told: dict) -> datetime | date | None:
    value = str(value or "").strip()
    if not value[:4].isdigit() or not FIRST_YEAR <= int(value[:4]) <= LAST_YEAR:
        return None
    try:
        if told.get("VALUE") == "DATE" or len(value) == 8:
            return datetime.strptime(value[:8], "%Y%m%d").date()
        if value.endswith("Z"):
            return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        when = datetime.strptime(value, "%Y%m%dT%H%M%S")
    except ValueError:
        return None
    if not told.get("TZID"):
        return when.astimezone()  # the calendar's own words for "wherever you are"
    try:
        from zoneinfo import ZoneInfo

        return when.replace(tzinfo=ZoneInfo(told["TZID"]))
    except Exception:  # a zone this computer has no table of (Windows has none for Python): its day is known and its hour is not
        return when.date()


def from_feed(text: str, base: str) -> list[dict]:
    """A calendar file's events as items. It says when, and never whether anything was handed in."""
    items, one = [], None
    for line in _unfolded(text):
        if line.upper() == "BEGIN:VEVENT":
            one = {}
        elif line.upper() == "END:VEVENT" and one is not None:
            summary, told = one.get("SUMMARY", ("", {}))[0], one
            due = _feed_when(*told.get("DTSTART", ("", {})))
            one = None
            if due is None:
                continue
            titled = re.match(r"^(.*\S)\s*\[([^\[\]]+)\]\s*$", _plain(summary))  # Canvas ends a title with its course
            uid = told.get("UID", ("", {}))[0]
            # Known by Canvas's own id for it, so a Done ticked in Noir stays with it when its date moves; by its name and day only where there is none.
            items.append(item(KEY, f"feed:{uid}" if uid else f"feed:{summary}:{due.isoformat()}", titled.group(1) if titled else _plain(summary), due,
                              course=titled.group(2) if titled else "", kind="assignment" if "assignment" in uid.lower() else "event",
                              link=_link(told.get("URL", ("", {}))[0], base)))
        elif one is not None and ":" in line:
            head, value = line.split(":", 1)
            name, *more = head.split(";")
            one[name.upper()] = (value, {part.split("=", 1)[0].upper(): part.split("=", 1)[1].strip('"') for part in more if "=" in part})
    return items


def _calendar(get, link: str) -> str:
    text = str(_ask(get, link, gone=FEED_GONE).text or "")[:MAX_FEED_CHARS]
    if not text.lstrip("\ufeff \r\n\t").upper().startswith("BEGIN:VCALENDAR"):
        raise ConnectionProblem(NOT_A_FEED)
    return text


# ---------------------------------------------------------------- what the connection does


def _within(items: list[dict], now: datetime) -> list[dict]:
    """The items of the weeks asked about, soonest first."""
    first, last = (now - timedelta(days=BACK_DAYS)).astimezone().date().isoformat(), (now + timedelta(days=AHEAD_DAYS)).astimezone().date().isoformat()
    local = lambda one: one["due"] if one["day"] else datetime.fromisoformat(one["due"].replace("Z", "+00:00")).astimezone().date().isoformat()  # noqa: E731
    kept = [one for one in items if first <= local(one) <= last]
    return sorted(kept, key=lambda one: (one["due"][:10], one["due"], one["title"]))[:MAX_ITEMS]


def count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def check(way: str, values: dict, now: datetime, get=None) -> dict:
    """Whether Canvas can be read with what the user gave: what was found, in words, and
    the settings as they are kept (the address tidied)."""
    if way == OWN:  # only the address is looked at, and nothing is reached: the user signs in before anything is asked
        return {"found": "", "values": {"address": address_of(values.get("address"))}}
    if way == TOKEN:
        base, token = address_of(values.get("address")), str(values.get("token") or "").strip()
        if not token:
            raise ConnectionProblem(NO_TOKEN)
        return {"found": count(len(_courses(get, base, token)), "course", "courses"), "values": {"address": base, "token": token}}
    link = feed_link(values.get("link"))
    found = from_feed(_calendar(get, link), address_of(link))
    return {"found": count(len(found), "date in your calendar", "dates in your calendar"), "values": {"link": link}}


OWN = "own"  # read by a browser of Noir's own, which the user signed in to once
WHOLE = (BROWSER, OWN)  # the ways that read Canvas whole: what each read is kept, and read back, the same way
STALE_HOURS = 6  # how old the helper's reading may be before the calendar link's date for a thing is taken over its own
FEED_ASSIGNMENT = re.compile(r"^canvas:feed:event-assignment-(\d+)$")


def _under(get, link: str, now: datetime) -> list[dict] | None:
    """What the calendar link says, kept on underneath the helper's reading: dates keep arriving while the browser is shut.
    An assignment is known by the id the helper's reading knows it by, so the two are one thing. None when the link can't be read."""
    try:
        found = _within(from_feed(_calendar(get, link), address_of(link)), now)
    except ConnectionProblem:
        return None
    for one in found:
        same = FEED_ASSIGNMENT.match(one["id"])
        if same:
            one["id"] = f"{KEY}:assignment:{same.group(1)}"
    return found


def _through_browser(values: dict, now: datetime, get, reach) -> dict:
    """What the helper in the user's browser last read, with the calendar link underneath where one was kept. The reading is
    on this computer already: only the calendar link is fetched here."""
    handed = (reach.handed or (None, {}))[0] if reach is not None else None
    link = str(values.get("link") or "").strip()
    under = _under(get, link, now) if link else None
    if not canvas_whole.usable(handed):
        if under is None:
            raise ConnectionProblem(canvas_whole.NOT_READ_YET)
        return {"items": under, "standing": [], "mark": ""}  # the dates, until the helper has read
    read = canvas_whole.items_of(handed, now)
    when = canvas_whole.read_at(handed)
    old = not when or now - datetime.fromisoformat(when.replace("Z", "+00:00")) > timedelta(hours=STALE_HOURS)
    local = lambda one: one["due"] if one["day"] else datetime.fromisoformat(one["due"].replace("Z", "+00:00")).astimezone().date().isoformat()  # noqa: E731
    known = {one["id"]: one for one in [*read["items"], *read["loose"]]}
    for one in under or []:
        mine = known.get(one["id"])
        if mine is None:
            read["items"].append(one)  # a class meeting, or work in a course the helper couldn't read
        elif old and (not mine["due"] or local(mine) != local(one) or (not mine["day"] and not one["day"] and mine["due"] != one["due"])):
            # The instructor moved it, or gave it a date, while the browser was shut. (A calendar link writes 23:59 as a day with no time: the same day is no move.)
            if not mine["due"]:
                read["loose"].remove(mine)
                read["items"].append(mine)
            mine["due"], mine["day"] = one["due"], one["day"]
    read["items"].sort(key=lambda one: (one["due"][:10], one["due"], one["title"]))
    # Which courses the reading holds the work of: one read for the first time brings a term's work at once, which is no
    # news. A course handed over by its name alone is not one of them: when the user's own courses went from that to read
    # whole (24 December 2026), every grade of the term was told as posted that day, 163 of them.
    return {**read, "read": when, "mark": "whole:" + ",".join(sorted(canvas_whole.courses_of(handed, whole=True))), "makeup": canvas_whole.makeup(handed, (reach.handed or (None, {}))[1]),
            "named": canvas_whole.named_in(handed), "hosts": canvas_whole.hosts_in(handed)}


def read(way: str, values: dict, now: datetime, get=None, reach=None) -> list[dict] | dict:
    """What is due, from two weeks back to four weeks on; with a token, also where the user stands in each course.
    Through the browser, everything the helper read: every piece of work of the term, with its score."""
    if way in WHOLE:
        return _through_browser(values, now, get, reach)
    if way == TOKEN:
        base, token = address_of(values.get("address")), str(values.get("token") or "").strip()
        # A day more each way than is kept, from this computer's own date: asked by the date in UTC, an evening in the Americas left out
        # the first day here, and a pasted thing that day lost the word Canvas would have given it. `_within` keeps the weeks to the day.
        here = now.astimezone().date()
        asked = {"start_date": (here - timedelta(days=BACK_DAYS + 1)).isoformat(), "end_date": (here + timedelta(days=AHEAD_DAYS + 1)).isoformat()}
        rows = _lists(get, base, "/api/v1/planner/items", token, asked)
        courses = _course_rows(get, base, token, totals=True)
        return {"items": _within(from_planner(rows, _named(courses), base, now), now), "standing": standing_in(courses)}
    link = feed_link(values.get("link"))
    return _within(from_feed(_calendar(get, link), address_of(link)), now)


# ---------------------------------------------------------------- what Canvas hands a task


def _thing(what: str, base: str) -> tuple[str, str, str]:
    """The course, kind and id of one thing, from an item's `ref` or a link the user pasted. A link
    is only read: it is never itself fetched, and one for another site is refused."""
    text = str(what or "").strip()
    found = REF.fullmatch(text)
    if found:
        return found.groups()
    if not re.match(r"(?i)https?://", text):
        raise ConnectionProblem(NOT_A_THING)
    parts = urlsplit(text)
    if parts.netloc.lower() != urlsplit(base).netloc.lower():
        raise ConnectionProblem(ANOTHER_SITE.format(host=_host(base)))
    found = IN_A_LINK.search(parts.path)
    if not found:
        raise ConnectionProblem(NOT_A_THING)
    return found.groups()


def _paragraphs(markup) -> str:
    """The words of instructions Canvas keeps as HTML, with their paragraphs and list items kept apart."""
    import html as entities

    text = str(markup or "")[:MAX_INSTRUCTIONS]
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text)
    text = re.sub(r"(?i)<li\b[^>]*>", "\n- ", text)
    text = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h[1-6]|tr|table|ul|ol|blockquote|pre)>", "\n", text)
    text = entities.unescape(re.sub(r"<[^>]+>", " ", text))
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _said(when) -> str:
    """A moment as the instructions file says it, in this computer's time, the same in any language: the day as
    a plain date and the time apart from it. Written "Tue 22 Dec 2026, 23:59", the built-in model named the 23rd
    in 4 of 8 tries, the time's 23 taken for the day; as "2026-12-22 at 23:59 (a Tuesday)", 8 of 8 right
    (evals/school/step-4/date_probe.py, 20 Dec 2026)."""
    moment = _when(when)
    if moment is None:
        return ""
    if not isinstance(moment, datetime):
        return f"{moment:%Y-%m-%d} (a {WEEKDAYS[moment.weekday()]})"
    local = moment.astimezone()
    return f"{local:%Y-%m-%d} at {local:%H:%M} (a {WEEKDAYS[local.weekday()]})"


def _reading(reach: Reach) -> tuple:
    handed, got = reach.handed or (None, {})
    if not canvas_whole.usable(handed):
        raise ConnectionProblem(canvas_whole.NOT_READ_YET)
    return handed, got


def asks(way: str, ident: str, reach: Reach, whole: bool = False) -> dict:
    """What one thing asks, as Canvas shows it and question by question. Only through the browser, where it was read already."""
    if way not in WHOLE or not canvas_whole.usable((reach.handed or (None, {}))[0]):
        return {"ok": False, "why": canvas_whole.NOT_THERE}
    return canvas_whole.asks(reach.handed[0], ident, reach.handed[1], whole)


def hand(way: str, ident: str, reach: Reach) -> dict:
    """One thing for a task to work from: its words, and its PDFs as the files they are. Only through a browser, where it was read already."""
    handed, got = _reading(reach)
    return canvas_whole.hand(handed, ident, got)


def typed(way: str, reach: Reach) -> list[dict]:
    """What the user typed at Canvas as their own answers. Only through a browser, where it was read already."""
    return canvas_whole.typed((reach.handed or (None, {}))[0]) if way in WHOLE else []


def rules(way: str, reach: Reach) -> list[dict]:
    """What each course's syllabus says of using AI. Only through a browser, where it was read already."""
    return canvas_whole.ai_rules(*(reach.handed or (None, {}))) if way in WHOLE else []


def syllabus(way: str, reach: Reach) -> list[dict]:
    """What each course's syllabus says, by its paragraphs. Only through a browser, where it was read already."""
    return canvas_whole.syllabus(*(reach.handed or (None, {}))) if way in WHOLE else []


def course(way: str, name: str, reach: Reach, same=None, fits=None) -> dict:
    """What was read of one course."""
    if way not in WHOLE or not canvas_whole.usable((reach.handed or (None, {}))[0]):
        return {"ok": False, "why": canvas_whole.NOT_THERE}
    return canvas_whole.course_sheet(reach.handed[0], name, same, reach.handed[1], fits)


def wants(way: str, reach: Reach) -> list[dict]:
    """The files to ask the helper for after a reading: those the instructions of work still to hand in link to."""
    handed, got = reach.handed or (None, {})
    return canvas_whole.wanted_files(handed, reach.now, got, reach.apart) if way in WHOLE else []


def same(ident: str) -> str:
    """An assignment the calendar link knew by its own id, as the helper's reading knows it."""
    found = FEED_ASSIGNMENT.match(str(ident or ""))
    return f"{KEY}:assignment:{found.group(1)}" if found else ""


def listed(way: str, reach: Reach) -> list[dict]:
    """What is due with instructions to read: the things not yet handed in, overdue first, then the soonest."""
    if way in WHOLE:
        return canvas_whole.listed(_reading(reach)[0], reach.now, LISTED)
    base, token = address_of(reach.values.get("address")), str(reach.values.get("token") or "").strip()
    found = read(TOKEN, {"address": base, "token": token}, reach.now, reach.door)["items"]
    return [{"id": one["ref"], "name": one["title"], "when": one["due"], "minutes": 0, "folder": one["course"]}
            for one in found if one.get("ref") and one["state"] not in (HANDED_IN, EXCUSED, DONE)][:LISTED]


def fetch(way: str, what: str, reach: Reach) -> dict:
    """One thing's instructions, as Canvas keeps them, with its title, when it is due and its points. One request, a GET.
    Through the browser no request at all: the helper's reading holds them."""
    if way in WHOLE:
        handed, got = _reading(reach)
        thing = _thing(what, canvas_whole.site_of(handed))
        if thing[1] != "assignments":  # a quiz's or a discussion's own number is not its assignment's: 55 of one is another thing's 55
            raise ConnectionProblem(NOT_BY_ITS_NUMBER)
        return canvas_whole.instructions(handed, f"{thing[0]}/assignments/{thing[2]}", got)
    base, token = address_of(reach.values.get("address")), str(reach.values.get("token") or "").strip()
    course, kind, ident = _thing(what, base)
    reply = _ask(reach.door, f"{base}/api/v1/courses/{course}/{kind}/{ident}", {"Authorization": f"Bearer {token}"}, missing=THING_GONE)
    try:
        told = _rows(reply)
    except ValueError:
        raise ConnectionProblem(NOT_CANVAS.format(host=_host(base))) from None
    if not isinstance(told, dict):
        raise ConnectionProblem(NOT_CANVAS.format(host=_host(base)))
    name = " ".join(str(told.get("name") or told.get("title") or "").split())[:MAX_TITLE] or "(no title)"
    words = _paragraphs(told.get("message") if kind == "discussion_topics" else told.get("description"))
    if not words:
        raise ConnectionProblem(NO_INSTRUCTIONS.format(name=name))
    graded = told.get("assignment") if isinstance(told.get("assignment"), dict) else {}  # a graded discussion keeps its date there
    due, points = _said(told.get("due_at") or graded.get("due_at")), told.get("points_possible", graded.get("points_possible"))
    head = [name] + ([f"Due {due}"] if due else []) + ([f"Points: {points:g}"] if isinstance(points, (int, float)) and not isinstance(points, bool) else [])
    text = "\n".join(head) + "\n\n" + words
    return {"name": f"{name} instructions", "text": text, "ext": ".txt", "words": len(text.split()), "minutes": 0}


# ---------------------------------------------------------------- a practice run


class _Made:
    def __init__(self, body, text: str = ""):
        self.status_code, self.headers, self._body, self.text = 200, {}, body, text

    def json(self):
        return self._body


def hand_in(way: str, ident: str, reach) -> dict | None:
    """How one assignment is handed in there and how that stands, of what was read already."""
    return canvas_whole.hand_in(reach.handed[0], ident) if reach.handed else None


def practice(now: datetime):
    """A made-up Canvas for a practice run: it answers like the real one and nothing is fetched."""
    def at(days: float, hour: int = 23, minute: int = 59) -> str:
        local = (now.astimezone() + timedelta(days=days)).replace(hour=hour, minute=minute, second=0, microsecond=0)
        return local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def row(ident, course, title, when, handed=None, kind="assignment"):
        return {"course_id": course, "plannable_id": ident, "plannable_type": kind, "plannable_date": when, "plannable": {"title": title},
                "submissions": handed if handed is not None else False, "html_url": f"/courses/{course}/assignments/{ident}", "planner_override": None}

    rows = [row(1, 1, "Lab report 3", at(-2), {"submitted": False, "missing": True}), row(2, 2, "Problem set 9", at(0), {"submitted": False}),
            row(3, 3, "Reading response", at(2, 9, 0), {"submitted": True}), row(4, 1, "Quiz 6", at(3, 14, 0), {"submitted": False}, "quiz"),
            row(5, 3, "Essay draft", at(4), {"submitted": False}), row(6, 2, "Midterm review session", at(9, 16, 0), None, "calendar_event")]
    stands = lambda score, grade: [{"type": "student", "computed_current_score": score, "computed_current_grade": grade}]  # noqa: E731
    courses = [{"id": 1, "course_code": "BIO 201", "enrollments": stands(91.4, "A-")}, {"id": 2, "course_code": "MATH 240", "enrollments": stands(93.5, "A")},
               {"id": 3, "course_code": "ENGL 110", "enrollments": stands(88.0, "B+")}]
    # Through the calendar link a class that meets three times a week comes too, each meeting its own event of one name, as Canvas writes them.
    meetings = [{"plannable_id": 100 + number, "plannable_type": "calendar_event", "course_id": 1, "plannable_date": at(days, 10, 0), "plannable": {"title": "Lecture"}}
                for number, days in enumerate((1, 3, 5, 8, 10, 12))]
    lines = ["BEGIN:VCALENDAR"] + [part for one in rows + meetings for part in (
             "BEGIN:VEVENT", f"UID:event-{'calendar-event' if one['plannable_type'] == 'calendar_event' else 'assignment'}-{one['plannable_id']}",
             f"DTSTART:{one['plannable_date'].replace('-', '').replace(':', '')}", f"SUMMARY:{one['plannable']['title']} [{courses[one['course_id'] - 1]['course_code']}]", "END:VEVENT")]

    def get(url, headers=None, params=None):
        if url.lower().split("?")[0].endswith(".ics"):
            return _Made(None, "\r\n".join(lines + ["END:VCALENDAR"]))
        asked = IN_A_LINK.search(url)
        if asked:  # one thing's own record, with made-up instructions
            one = next((row for row in rows if str(row["plannable_id"]) == asked.group(3)), None)
            if one is None:
                gone = _Made(None)
                gone.status_code = 404
                return gone
            return _Made({"name": one["plannable"]["title"], "due_at": one["plannable_date"], "points_possible": 10,
                          "description": f"<p>{one['plannable']['title']}, made up for a practice run.</p><ul><li>Answer each part in full sentences.</li>"
                                         "<li>Show your working.</li><li>Hand it in on the course site.</li></ul>"})
        return _Made(courses if url.endswith("/courses") else rows)

    return get


# What the user is told before the helper is set up, each line true to the code that runs this way (concierge/browser).
# What is read of Canvas whole, and what that leaves there: the same whichever browser reads, so said in the same words.
READS_WHOLE = ("Your user number at Canvas, so an answer is only ever put in your own hand-in page. The courses you are taking this term, and for each one: every assignment with its instructions, points and due date, whether you handed it in and your score, "
               "your current grade where Canvas shows it to you, the syllabus, how the grade is made up, the course's own menu and pages, and the names of its materials. "
               "What you typed there as your own answers and discussion posts, so you can pick the ones that show Noir how you write. "
               "A course that ended in the last few weeks is still read this way, since its last grades are posted then. "
               "Of a course from a term long over, only its name, its term and your final grade.")
LEAVES_AT_CANVAS = ("Reading lists leaves nothing. A file is different: where the instructions of work you still have to hand in link to a file, "
                    "Noir fetches it to show you its questions, and where a syllabus is a file and its page doesn't say how the grade is made up, Noir fetches that file once. "
                    "Canvas records each as you opening the file.")
# What the yes covers since 25 December 2026, for a Canvas connected before it: offered where it is about, and done only once it is pressed.
TYPED_TOO = dict(terms=2, typed=2, quiet=True, grow="List them",
                 grew="Noir can also list what you typed at Canvas as your own answers and discussion posts, so you can pick the ones that show how you write. "
                      "Canvas sends them with its lists already, so nothing more is asked of it. They stay on this computer until you pick one.")
NOT_SUPPORTED = "Canvas's rules don't allow reading it with a program outside the ways Canvas supports, and there is no supported way for a student. "

CONSENT = Consent(
    title="Before Noir reads Canvas through your browser",
    told=(("What it reads", READS_WHOLE),
          ("How", "A small helper you add to Chrome, Edge or Brave asks Canvas for the same lists Canvas's own pages ask for, with the sign-in your browser already has: "
                  "one request at a time, a full look about every half hour while the browser is open. Your password and your school's sign-in never reach Noir."),
          ("Where it goes", "To Noir on this computer and nowhere else. The helper keeps nothing of your courses in the browser."),
          ("What it leaves at Canvas", LEAVES_AT_CANVAS),
          ("What it never does", "Hand anything in, change anything, open a quiz, or get past a check that asks whether you are a person. Every request only reads. "
                                 "Putting your answer in a hand-in page is a switch of its own, off until you turn it on.")),
    warning=NOT_SUPPORTED + "Tools that read inside the student's own browser are common, but it is your account, so the choice is yours. Your school may have its own rule on this.",
    agree="I've read this, and I want Noir to read Canvas through my browser.", go="Set up the helper", waiting="", **TYPED_TOO)

# What is said before Noir's own browser is used: each line true to concierge/browser/own.py.
CONSENT_OWN = Consent(
    title="Before Noir reads Canvas in a browser of its own",
    told=(("What you do", "Noir opens a browser window on your school's own Canvas page. You sign in there the way you always do, then close that window."),
          ("Your password", "Typed on your school's own page. Nothing drives that window, so Noir can't see what you type, and it keeps no password."),
          ("The sign-in", "Stays in that browser's own folder inside Noir's, apart from the browser you use every day, which Noir never touches. "
                          "Noir sets that browser to continue where it left off, so the sign-in lasts once the window is closed."),
          ("What it reads", READS_WHOLE),
          ("How", "While Noir is open, that browser starts with no window about every half hour and asks Canvas for the same lists Canvas's own pages ask for, one at a time. "
                  "It says what it is: a browser driven by a program. What it reads goes to Noir on this computer and nowhere else."),
          ("What it leaves at Canvas", LEAVES_AT_CANVAS),
          ("What it never does", "Hand anything in, change anything, open a quiz, or open one assignment by itself. When the sign-in runs out, or Canvas asks whether you are a person, "
                                 "Noir stops and tells you, and you sign in again in the window: it never tries to get past either.")),
    warning=NOT_SUPPORTED + "It is your account, so the choice is yours. Your school may have its own rule on this.",
    agree="I've read this, and I want Noir to read Canvas in a browser of its own.", go="Open the sign-in window",
    waiting="Sign in on your school's own page in the window that opened, then close that window.", **TYPED_TOO)

DECLARATION = Connection(
    key=KEY, name="Canvas", about=DECLARATION_ABOUT, leaves=LEAVES, check=check, read=read, practice=practice, asks=asks, hand=hand, typed=typed, rules=rules, syllabus=syllabus, course=course, wants=wants, same=same,
    practice_handed=canvas_whole.practice, hands=("typed", "file"), hand_in=hand_in,
    ways=(
        Way(OWN, "Noir's own browser", "You sign in once, in a browser window Noir opens on your school's own page. After that Noir reads Canvas by itself while it is open.",
            reads="Every course's assignments with their instructions and questions, whether you handed each in and your score, your grade in each course where Canvas shows it, "
                  "the syllabus, how the grade is made up and the course's materials by name. Read by a browser of Noir's own, about every half hour while Noir is open.",
            states=True, own=True, news=True, holds=("link",), consent=CONSENT_OWN, offer="Read in Noir's own browser, after you sign in once",
            settings=(Setting("address", "Your school's Canvas address", ADDRESS, where="What the address bar shows when you are in Canvas.", placeholder="canvas.yourschool.edu"),),
            note="For schools that sign in through Google or Microsoft and keep access tokens from students. It needs Chrome or Edge on this computer, and reads only while Noir is open; "
                 "a calendar link you connected before stays on underneath, so dates keep arriving."),
        Way(TOKEN, "Access token", "Canvas makes a token for you, and Noir reads with it.",
            reads="What has a date in your courses, from two weeks back to four weeks on, and whether you handed each thing in. Your current grade in each course, where Canvas shows it to you. "
                  "An assignment's instructions, only when you ask for them.", states=True,
            settings=(Setting("address", "Your school's Canvas address", ADDRESS, where="What the address bar shows when you are in Canvas.", placeholder="canvas.yourschool.edu"),
                      Setting("token", "Access token", SECRET, where="In Canvas: Account, Settings, New access token. Kept in this computer's password store, never in a file.")),
            note="For your own account while Noir is being tried out. If Canvas says your administrators limit making tokens, use the Calendar link instead. "
                 "Canvas asks an app made for other people to use its sign-in instead, which isn't built yet."),
        Way(FEED, "Calendar link", "Canvas gives you a private link to your calendar.",
            reads="The dates in your Canvas calendar, from two weeks back to four weeks on.", states=False,
            settings=(Setting("link", "Calendar feed link", SECRET, where="In Canvas: Calendar, then Calendar Feed. Kept in this computer's password store: whoever holds the link can read your calendar.",
                              placeholder="https://canvas.yourschool.edu/feeds/calendars/..."),),
            note="Dates only: a calendar link can't tell Noir what you have handed in or your grades, or read an assignment's instructions.", gives=False),
        Way(BROWSER, "Through your browser", "A small helper in your own browser reads Canvas with the sign-in you already have there. Nothing is typed into Noir.",
            reads="Every course's assignments with their instructions and questions, whether you handed each in and your score, your grade in each course where Canvas shows it, "
                  "the syllabus, how the grade is made up and the course's materials by name. Read by a helper in your browser, about every half hour while the browser is open.",
            states=True, settings=(), helper=True, news=True, holds=("link",), consent=CONSENT, offer="Read through your browser",
            note="For schools that sign in through Google or Microsoft and keep access tokens from students. It reads only while your browser is open and you are signed in to Canvas there; "
                 "a calendar link you connected before stays on underneath, so dates keep arriving."),
    ),
    gives=GIVES, listed=listed, fetch=fetch,
)
