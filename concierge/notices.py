"""What is worth a word when nobody is looking at Noir's window (24 December 2026).

The user, asked how a draft should start, chose "Always ask me first". So what Noir does by itself when
work is posted is to say so, and this decides what to say, from the listing the connections hand every
window (`Connections.listing`). Code only, and no model: a thing a checked place listed for the first
time that is to hand in or an exam, and a grade first seen posted. And a place that can't be read until
the user sees to it (its sign-in ran out, or it turned Noir away): said nowhere, that reads as nothing new.

The rules are the page's own (due.js: `isNew`, `grades`): since the start of yesterday, still to do, and
hidden from Home, or put away by the user (`ignored`), means not told here. A grade of the term that has just ended is told
all the same: that is when the last ones are posted. Each is said once: what was said is kept by id in `notices.json` in
the data folder, so neither a restart nor a row that changes hands between two places says it again. A
score is never in a notice: it may be on a screen others can see, and the window shows it.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta
from pathlib import Path

from .browser.host import read_json, write_whole
from .connections.shape import DONE, EXCUSED, HANDED_IN

FILE_NAME = "notices.json"
WORK, EXAM, GRADE, NEEDS = "work", "exam", "grade", "needs"
SORTS = {"hand_in": WORK, "exam": EXAM, "quiz": EXAM}  # what a listing calls a thing, and what a notice of it is; anything else is told on Home alone
SETTLED = (HANDED_IN, EXCUSED, DONE)
MOST_TOLD = 600  # ids kept: a term's work and grades, with room
MOST_NAMED = 3
MAX_TITLE = 60  # Windows shows 63 letters of a notice's title and 255 of its words
MAX_TEXT = 240


def _moment(text) -> datetime | None:
    try:
        when = datetime.fromisoformat(str(text or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else None


def _known(item: dict, stamp: str) -> list[str]:
    """Every name a thing goes by: its id, the ids of the rows put together with it, and its title with
    the moment it was first seen, for a row whose id has moved."""
    merged = item.get("merged") if isinstance(item.get("merged"), list) else []
    return [str(one) for one in (item.get("id"), *merged) if one] + [f"{item.get('title', '')}@{stamp}"]


def news(listing: dict, now: datetime) -> list[dict]:
    """What a listing holds that is new, whatever was said before: each {"kind", "id", "title", "course",
    "due", "day", "known"}, work and exams soonest due first, then grades."""
    due = listing.get("due") if isinstance(listing, dict) else None
    if not isinstance(due, dict):
        return []
    local = now.astimezone()
    since = local.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)  # the start of yesterday, on this computer's clock
    posted, graded = [], []
    items = [one for one in due.get("items") or [] if isinstance(one, dict) and not one.get("hidden")]
    for item in items:
        first = _moment(item.get("first"))
        kind = SORTS.get(item.get("sort"))
        if kind and first and first >= since and item.get("state") not in SETTLED and not item.get("ticked") and not item.get("ignored") and not item.get("graded"):
            posted.append(_told(item, kind, item["first"]))
    between = due.get("between") if isinstance(due.get("between"), dict) else {}
    just_over = (between.get("over") or {}).get("key") if isinstance(between.get("over"), dict) else None
    ended = [one for one in due.get("rest") or [] if just_over and isinstance(one, dict) and one.get("past") == just_over]
    for item in [*items, *(one for one in due.get("undated") or [] if isinstance(one, dict)), *ended]:
        seen = _moment(item.get("posted"))
        if item.get("graded") and seen and seen >= since:
            graded.append(_told(item, GRADE, item["posted"]))
    return [*sorted(posted, key=lambda one: (one["due"] or "9", one["title"])), *sorted(graded, key=lambda one: one["title"])]


def _told(item: dict, kind: str, stamp: str) -> dict:
    return {"kind": kind, "id": str(item.get("id") or ""), "title": " ".join(str(item.get("title") or "").split()), "course": str(item.get("course") or ""),
            "due": str(item.get("due") or ""), "day": bool(item.get("day")), "known": [f"{kind}:{one}" for one in _known(item, stamp)]}


def wanting(listing: dict) -> list[dict]:
    """The places that can't be read until the user sees to them, as the listing says they stand now."""
    found = []
    for place in (listing.get("connections") if isinstance(listing, dict) else None) or []:
        state = place.get("state") if isinstance(place, dict) else None
        if isinstance(state, dict) and state.get("connected") and (state.get("out") or state.get("stopped")):
            found.append({"kind": NEEDS, "id": str(place.get("key") or ""), "title": str(place.get("name") or ""), "out": bool(state.get("out")), "known": [f"{NEEDS}:{place.get('key')}"]})
    return found


def when(due: str, day: bool, now: datetime) -> str:
    """"due today at 23:59", "due Thu 14 Jan at 17:00", "due Thu 14 Jan" for a day with no time; nothing for no date."""
    at = _moment(due)
    if at is None:
        return ""
    at, local = at.astimezone(), now.astimezone()
    days = (at.date() - local.date()).days
    named = {0: "today", 1: "tomorrow"}.get(days, f"{at:%a} {at.day} {at:%b}")
    return f"due {named}" if day else f"due {named} at {at:%H:%M}"


def _cut(text: str, most: int) -> str:
    return text if len(text) <= most else f"{text[:most - 1].rstrip()}…"


def _listed(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def _titled(words: str, name: str) -> str:
    """A sentence about a thing, `{}` where its name goes: a long name is cut, never the word of what happened to it."""
    return words.format(_cut(name, MAX_TITLE - len(words) + 2))


def words(told: list[dict], now: datetime) -> dict | None:
    """One notice for however many came at once: {"title", "text", "open"}, `open` being the thing it leads
    to, or nothing for Home. Three at a time were three bubbles, each taking the place of the one before."""
    needs = [one for one in told if one["kind"] == NEEDS]
    told = [one for one in told if one["kind"] != NEEDS]
    if needs and told:  # beside other news it is said after it, and never cut off
        more = f" {_listed([one['title'] for one in needs])} need{'s' if len(needs) == 1 else ''} you too."
        said = words(told, now)
        return {**said, "text": _cut(said["text"], MAX_TEXT - len(more)) + more}
    if len(needs) > 1:
        return {"title": "Noir needs you", "text": f"It can't read {_listed([one['title'] for one in needs])} until you open Noir and see to it.", "open": ""}
    if needs:
        name = needs[0]["title"]
        return {"title": _titled("{} needs your sign-in", name), "text": "Noir can't read it until you sign in again. Open Noir to do it.", "open": ""} if needs[0]["out"] else \
            {"title": _titled("Noir stopped reading {}", name), "text": "Open Noir to see why.", "open": ""}
    if not told:
        return None
    if len(told) == 1:
        one = told[0]
        title = _titled("Grade posted: {}" if one["kind"] == GRADE else "{} was posted", one["title"])
        parts = [one["course"], "" if one["kind"] == GRADE else when(one["due"], one["day"], now)]
        text = ", ".join(part for part in parts if part)
        text = f"{text}. " if text else ""
        text += "Open Noir to read it and start on it." if one["kind"] == WORK else "Open Noir to see it."
        return {"title": title, "text": _cut(text, MAX_TEXT), "open": one["id"]}
    work = [one for one in told if one["kind"] != GRADE]
    grades = [one for one in told if one["kind"] == GRADE]
    said = [f"{len(work)} new" if grades and work else f"{len(work)} new things were posted" if work else "",
            (f"{len(grades)} grade{'s' if len(grades) > 1 else ''}" if work else f"{len(grades)} grades were posted") if grades else ""]
    title = " and ".join(part for part in said if part) + (" posted" if work and grades else "")
    named = [f"{one['title']} ({one['course']})" if one["course"] else one["title"] for one in told[:MOST_NAMED]]
    if len(told) > len(named):
        named.append(f"{len(told) - len(named)} more")
    return {"title": _cut(title, MAX_TITLE), "text": _cut(f"{_listed(named)}.", MAX_TEXT), "open": ""}


def of_draft(title: str, ended: str, thing: str) -> dict:
    """A draft the user started has ended while they were elsewhere. Never said to be done: it is a first
    draft, and theirs to check. It leads to the thing it is a draft of, and doesn't name it: like a score,
    that is nobody's who happens to look at a shared screen."""
    head, text = {"Finished": ("A draft is waiting for you", "Open Noir to check it. Nothing was handed in."),
                  "Incomplete": ("A draft stopped early", "What it wrote is kept. Open Noir to see it."),
                  "Failed": ("A draft didn't work", "Open Noir to see why.")}[ended]
    return {"title": head, "text": text, "open": thing}


class Notices:
    """What was said already. With no path (a test, a practice run) it is remembered in memory only."""

    def __init__(self, path: Path | None = None):
        self._path = path
        self._lock = threading.Lock()
        told = read_json(path, {}).get("told") if path else []
        self._told = [one for one in told if isinstance(one, str)] if isinstance(told, list) else []

    def fresh(self, listing: dict, now: datetime) -> list[dict]:
        """What is new and was not said before. It counts as said from here on, shown or not: a window in
        front shows it itself."""
        with self._lock:  # two readings that end together would each say the same thing
            return self._fresh(listing, now)

    def _fresh(self, listing: dict, now: datetime) -> list[dict]:
        wants = wanting(listing)
        still = {one["known"][0] for one in wants}
        kept = [one for one in self._told if not one.startswith(f"{NEEDS}:") or one in still]  # seen to since: needing the user once more is new
        said = set(kept)
        found = [one for one in [*news(listing, now), *wants] if not said.intersection(one["known"])]
        if found or kept != self._told:
            self._told = [*kept, *(name for one in found for name in one["known"] if name not in said)][-MOST_TOLD:]
            if self._path:
                try:
                    write_whole(self._path, json.dumps({"told": self._told}, ensure_ascii=False).encode("utf-8"))
                except OSError:
                    pass  # said again after a restart, at worst
        return found
