"""Faults planted one at a time in step 5's code, each of which the tests must catch (20 December 2026; more added
on 21 December for what the review of step 5 found, and the lines it rewrote planted where they are now; more again
the same day for what the second review found, and the faults whose lines it rewrote restated; and again for the third review's).

The repository's code and tests are copied to a temporary folder, and the faults are planted
in the copy: the working files are never touched. For each fault the tests of the connections
and the window's pages are run in the copy, and the file is put back as it was. A fault no
test fails on is a gap. What the first play found is in CLAUDE.md, with the count. Run from
the repository's root:

    python evals/school/step-5/planted_faults.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GS, CN, CV, SH, B = "concierge/connections/gradescope.py", "concierge/connections/__init__.py", "concierge/connections/canvas.py", "concierge/connections/shape.py", "concierge/ui/workspace/__init__.py"
W = "concierge/ui/workspace/web/"
TESTS = ["tests/test_due_together.py", "tests/test_workspace_due.py", "tests/test_connections.py", "tests/test_canvas_instructions.py", "tests/test_panopto.py",
         "tests/test_workspace_school.py", "tests/test_workspace_panopto.py", "tests/test_workspace_models.py", "tests/test_workspace.py"]
FAULTS = [
    # The paste, read by code
    ("a late due date is taken for the due date", GS, '    return "late" if "late" in label else "release" if "releas" in label else "due" if "due" in label else ""', '    return "release" if "releas" in label else "due" if "due" in label else ""'),
    ("of two unlabelled dates the first is the due date", GS, "(plain[1] if len(plain) >= 2 else plain[0] if plain else None)", "(plain[0] if plain else None)"),
    ("a labelled release is not passed over", GS, '        if "due" not in named and "release" in named and plain:\n            due = plain[0]', '        if False:\n            due = plain[0]'),
    ("a score is not read as handed in", GS, "    if low in SUBMITTED or SCORE.match(low):", "    if low in SUBMITTED:"),
    ("no submission is not read", GS, "    if low in NOT_SUBMITTED:\n        return NOT_HANDED_IN\n", ""),
    ("a column's heading is taken for a name", GS, '        heading = re.sub(r"\\s*\\([^()]*\\)$", "", rest.lower()).rstrip(":")', '        heading = rest.lower()'),
    ("a date's cell starts a new assignment", GS, '        if not rest or heading in NOT_NAMES or re.fullmatch(r"[\\d\\s.,:/()-]*", rest):', '        if not rest or heading in NOT_NAMES:'),
    ("dates run together are not read", GS, '    r"(?=[^a-z0-9]|$|(?:" + _MONTH + r"|late|due|release))",', '    r"\\b",'),
    ("a year-less date takes this year whatever the month", GS, "            day = date(int(year), month, number) if year else _nearest(month, number, now)", "            day = date(int(year or now.year), month, number)"),
    ("12 AM is noon", GS, '    if half == "am" and hour == 12:\n        return 0\n', ""),
    ("two assignments of one name are one", GS, "        if seen[ident] > 1:", "        if False:"),
    ("a name with no date is dropped unsaid", GS, "            left.append(title)", "            pass"),
    ("a long list is not cut", GS, "        if len(items) >= MAX_ITEMS:\n            break\n", ""),
    ("a far too long paste is read", GS, "    if len(text) > MAX_PASTE_CHARS:\n        raise ConnectionProblem(TOO_LONG)\n", ""),
    ("a paste with nothing dated is kept as nothing", GS, "    if not items:\n        raise ConnectionProblem(NOTHING_DATED)\n", ""),
    ("the course another place names is not kept", GS, '**({"of": of} if of else {})', ""),
    # A thing two places list
    ("a thing is paired by name alone", CN, "        match = next((other for other in same_as(one) if _day(other) == _day(one)), None)", "        match = next(iter(same_as(one)), None)"),
    ("a calendar event is paired", CN, '        if other.get("kind") != "event":\n            by_key', '        if True:\n            by_key'),
    ("a thing is paired twice", CN, '        match["merged_with"] = True\n', ""),
    ("a date with no time counts from midnight", CN, '"T23:59:59"', '"T00:00:00"'),
    ("the later time is kept", CN, "        if _by(one) < _by(match):", "        if _by(one) > _by(match):"),
    ("the place's word stands over a paste's settled one", CN, '(one.get("state") in SETTLED or not match.get("state"))', '(not match.get("state"))'),
    ("a thing on another day is not said twice", CN, '            one["twin"] = {"name": names.get(same[0]["source"], ""), "due": same[0]["due"], "day": same[0]["day"]}\n', ""),
    ("the row both list says only one place", CN, '        match["also"] = [*match.get("also", []), names.get(one["source"], "")]\n', ""),
    # Done, in Noir
    ("anything can be ticked", CN, "                if ident not in listed:\n                    return {\"ok\": False, \"why\": NOT_LISTED, \"listing\": self.listing()}\n", ""),
    ("a tick on a row both list is not found by the other id", CN, 'for ident in [one["id"], *one.get("merged", [])]', 'for ident in [one["id"]]'),
    ("the newest ticks go first", CN, "sorted(self._marks[\"done\"], key=self._marks[\"done\"].get)[: len", "sorted(self._marks[\"done\"], key=self._marks[\"done\"].get, reverse=True)[: len"),
    ("ticks stay after their place is disconnected", CN, '            self._marks["done"] = {ident: when for ident, when in self._marks["done"].items() if not ident.startswith(f"{key}:")}\n', ""),
    ("a tick stays for what is no longer listed", CN, 'if not ident.startswith(f"{key}:") or ident in idents}', "}"),
    ("marks are written when there are none", CN, "            if any(self._marks.values()):  # only once", "            if True:  # only once"),
    ("marks changed by hand stop the window", CN, " and isinstance(when, str)}", "}"),
    # A class that repeats
    ("assignments are offered for hiding", CN, 'repeats = Counter(_rule(one) for one in items if one.get("kind") == "event" and', 'repeats = Counter(_rule(one) for one in items if'),
    ("fewer than enough are offered", CN, "if n >= REPEATS]", "if n >= 1]"),
    ("a hidden series is offered again", CN, ' and _rule(one) not in hidden and _rule(one) not in kept)', ' and _rule(one) not in kept)'),
    ("a series kept on purpose is offered again", CN, ' and _rule(one) not in kept)', ')'),
    ("shown again is not kept", CN, '            self._marks["hidden" if choice == "hide" else "kept"].append(rule)', '            self._marks["hidden"].append(rule) if choice == "hide" else None'),
    ("an assignment is hidden with its series", CN, '            if one.get("kind") == "event" and _rule(one) in hidden:', '            if _rule(one) in hidden:'),
    ("a series of another place is hidden by a name", CN, "    if rule[0] not in CATALOG or not rule[2] or choice not in", "    if not rule[2] or choice not in"),
    # A pasted list, kept or not
    ("a preview is kept", CN, "            if not keep:\n                return told", "            if False:\n                return told"),
    ("a paste is added to the course's list, not put in its place", CN, '            one["items"] = [item for item in one["items"] if not _same_course(item, {"course": course})] + [', '            one["items"] = one["items"] + ['),
    ("a pasted place can be connected with a form", CN, "        if chosen.pasted:\n            return {\"ok\": False, \"why\": PASTE_IT.format(name=place.name)}\n", ""),
    ("a paste for no course is taken", CN, "        if not course:\n            return {\"ok\": False, \"why\": NO_COURSE}\n", ""),
    ("a place is its own other place", CN, ' and str(of or "") != place.key else ""', ' else ""'),
    ("the last list taken away leaves the place connected", CN, "                if not one[\"lists\"]:\n                    self._state.pop(place.key)", "                if False:\n                    self._state.pop(place.key)"),
    ("a practice run writes what was chosen", CN, "        if self._path is None:\n            return\n        try:", "        if self._path is None:\n            self._path = Path(\"connections.json\")\n        try:"),
    # Canvas's calendar link
    ("a calendar thing is known by its date, not its id", CV, 'f"feed:{uid}" if uid else f"feed:{summary}:{due.isoformat()}"', 'f"feed:{summary}:{due.isoformat()}"'),
    # The window
    ("a ticked thing is still to do", W + "due.js", "  const settled = (item) => SETTLED.includes(item.state) || Boolean(item.ticked);", "  const settled = (item) => SETTLED.includes(item.state);"),
    ("calendar events are counted to hand in", W + "due.js", "    out.toHand = coming.filter((item) => !isEvent(item) && !settled(item)).length;", "    out.toHand = coming.filter((item) => !settled(item)).length;"),
    ("the summary names everything", W + "due.js", "    const named = coming.slice(0, SHOWN_IN_SUMMARY)", "    const named = coming"),
    ("the summary forgets the calendar link can't tell", W + "due.js", "    if (cantTell.length) text +=", "    if (false) text +="),
    ("the summary leaves out what is overdue", W + "due.js", "    if (all.overdue.length) text +=", "    if (false) text +="),
    ("a hidden series shows on Home", W + "connections.js", "  const forHome = () => (told ? told.due.items.filter((item) => !item.hidden) : []);", "  const forHome = () => (told ? told.due.items : []);"),
    ("calendar events are not folded", W + "connections.js", "      const rest = items.filter((item) => !due.isEvent(item));", "      const rest = items;"),
    ("a calendar event can be ticked", W + "connections.js", "    const tickable = !due.isEvent(item) && (", "    const tickable = ("),
    ("what was handed in as pasted can be ticked", W + "connections.js", "(Boolean(item.pasted) && !due.settled(item))", "Boolean(item.pasted)"),
    ("a thing on another day says nothing of it", W + "connections.js", "    const sub = [course, due.when(item, now), twin, copied].filter(Boolean);", "    const sub = [course, due.when(item, now), copied].filter(Boolean);"),
    ("the offer shows in a course's Space too", W + "connections.js", "      ...(course ? [] : offers()),", "      ...offers(),"),
    ("an answer to an earlier paste is drawn", W + "connections.js", "      if (mine !== asked) return;\n      found", "      found"),
    ("Add them is pressed with the preview's word", W + "connections.js", "          const done = await api().paste_list(one.key, name, box.value, of, true);", "          const done = await api().paste_list(one.key, name, box.value, of, false);"),
    ("a refusal closes the sheet", W + "connections.js", 'why.hidden = false; return false; }\n          take(done.listing);', 'why.hidden = false; return; }\n          take(done.listing);'),
    ("a list is removed with no question", W + "connections.js", "          if (await confirm({ title: `Remove ${list.course}'s list?`", "          if (true || await confirm({ title: `Remove ${list.course}'s list?`"),
    # Added after the first play, for what changed while it ran
    ("a pasted thing is said to have been given only a title", W + "brief.js", "    if (pasted) {", "    if (false) {"),
    ("a pasted thing is not told as pasted", W + "courses.js", ", pasted: Boolean(place.pastes) } : null });", " } : null });"),
    ("two rows of one name don't say their place", W + "connections.js", ": pastedFrom.has(item.source) || item.twin ? placeName(item.source)", ": pastedFrom.has(item.source) ? placeName(item.source)"),
    ("taking a tick off a joined row leaves the other id's", CN, 'for one in [ident, *rows.get(ident, {}).get("merged", [])]:', "for one in [ident]:"),
    ("a tick is not handed to the app's side", B, "        return self._places().mark(ident, bool(done))", "        return {\"ok\": True, \"listing\": self._places().listing()}"),
    # Added after the review of 21 December, for each fix it led to
    ("a date in a name's own cell is read as its due date", GS, '        if one["dates"] or not one["own"]:', '        if not one["own"]:'),
    ("a course written two ways keeps both lists' things", CN, 'if not _same_course(item, {"course": course})] + [{**item', 'if item.get("course") != course] + [{**item'),
    ("the preview says nothing of what is too long past", W + "connections.js", "    if (found.old) lines.push(", "    if (false) lines.push("),
    ("a tick on a joined row is kept under one id", CN, '                for one in [ident, *rows[ident].get("merged", [])]:', '                for one in [ident]:'),
    ("a kept thing of another place is listed", CN, '    if item.get("source") != key or not all(', '    if not all('),
    ("a kept thing whose date can't be read stops the listing", CN, '        _by(item), _day(item)', '        pass'),
    ("Paste again's own course goes in a hidden box", W + "connections.js", '    const named = input(start === other ? course : "", "The course\'s name");', '    const named = input("", "The course\'s name");'),
    ("the offer says a Space lists it where there is none", W + "connections.js", "${rule.course && store.spaceFor(rule.source, rule.course) ? ", "${rule.course ? "),
    ("a course's panel speaks of every place", W + "connections.js", "    const sources = told.due.sources.filter((one) => !its || its.has(one.key));", "    const sources = told.due.sources;"),
    ("with pasted lists only the panel says nothing was read", W + "connections.js", 'readFrom.length ? "Nothing has been read yet." : "Nothing on the lists you pasted is still to come."', '"Nothing has been read yet."'),
    ("more overdue than are named are not counted", W + "due.js", "    if (all.overdue.length > late.length) late.push(", "    if (false) late.push("),
    ("names in the summary have no and", W + "due.js", "(names.length === 1 ? names[0] : `${names.slice(0, -1).join(\", \")} and ${names[names.length - 1]}`)", 'names.join(", ")'),
    ("the summary counts only events still to come", W + "due.js", "    out.events = [...out.today, ...out.week].filter(isEvent).length;", "    out.events = coming.filter(isEvent).length;"),
    # The gaps in the tests the review found, each planted as it planted them
    ("pressing a ticked box ticks it again", W + "connections.js", "mark_done(item.id, !item.ticked)", "mark_done(item.id, true)"),
    ("a ticked pasted row loses its box", W + "connections.js", "(item.ticked || !item.state", "(!item.state"),
    ("Keep it hides it", W + "connections.js", 'button("btn small", "Keep it", series(rule, "keep"))', 'button("btn small", "Keep it", series(rule, "hide"))'),
    ("a ticked thing stays overdue", W + "due.js", "  const owed = (item) => OWED.includes(item.state) && !item.ticked;", "  const owed = (item) => OWED.includes(item.state);"),
    ("one thing to hand in is said as a list", W + "due.js", "${named.length === 1 ? named[0] : ", "${false ? named[0] : "),
    ("nothing this week is said otherwise", W + "due.js", "`Nothing to hand in in the next ${WEEK_DAYS} days.`", '"All clear."'),
    ("one overdue is said as many", W + "due.js", '${all.overdue.length === 1 ? "is" : "are"} overdue', "are overdue"),
    ("a whole day is said with a time", W + "due.js", "    const time = item.day ? \"\" : ` at ${clock(at)}`;", "    const time = ` at ${clock(at)}`;"),
    ("a whole day is dated with a time", W + "due.js", '${item.day ? "" : `, ${clock(at)}`}', ", ${clock(at)}"),
    ("a practice run writes", CN, "        self._path = None if practice else (path or connections_path())", "        self._path = path or connections_path()"),
    ("a pasted place is read on a timer", CN, "            if not way.due or not place.read:", "            if not way.due:"),
    ("ticks of a removed course's list stay", CN, '                else:\n                    self._forget_marks(place.key, {item["id"] for item in one["items"]})', '                else:\n                    pass'),
    ("hidden lines show in a course panel", W + "connections.js", "      ...(course ? [] : hiddenLines()),", "      ...hiddenLines(),"),
    ("a fault in reading a paste escapes", CN, '        except Exception:\n            return {"ok": False, "why": NOT_READ_PASTE}\n', ""),
    ("the summary names a thing passed today", W + "due.js", ".filter((item) => !isEvent(item) && !settled(item) && !passed(item, now));", ".filter((item) => !isEvent(item) && !settled(item));"),
    ("graded is not read as handed in", GS, 'SUBMITTED = ("submitted", "graded", "late submission", "submission received")', 'SUBMITTED = ("submitted",)'),
    ("the … for more lines left is dropped", W + "connections.js", '${found.unread > found.left.length ? ", …" : ""}', ""),
    ("many already listed are said as one", W + "connections.js", '${found.matched.length === 1 ? "1 is" : `${found.matched.length} are`}', '1 is'),
    ("every line with no date is named", CN, '"left": left[: gradescope.MAX_LEFT]', '"left": left'),
    ("series are kept without end", CN, "                self._marks[name] = self._marks[name][-MAX_RULES:]", "                pass"),
    ("a course with odd spaces is two lists", CN, '        course = " ".join(str(course or "").split())[:MAX_COURSE]\n        of =', '        course = str(course or "").strip()\n        of ='),
    # Restated where the second review's fixes rewrote their lines (21 December 2026)
    ("a status is taken for a name", GS, '        if state is not None and not (named and SCORE.match(" ".join(rest.lower().split()))):', "        if False:"),
    ("a thing is paired across courses", CN, '    key = lambda one: (course_key(one.get("course", "")), _same_name(one["title"]))', '    key = lambda one: ("", _same_name(one["title"]))'),
    ("a list for another place's course is paired", CN, ' if not one.get("of") or other["source"] == one["of"]]', "]"),
    ("names that differ only in spacing are not paired", CN, '            gap = True\n    return "".join(out)', "            gap = True\n    return title.casefold()"),
    ("ticks are kept without end", CN, '        if len(self._marks["done"]) > MAX_MARKS:', "        if False:"),
    ("a tick is not kept", CN, '                    self._marks["done"][one] = moment(self._now())\n                self._trim()', '                    self._marks["done"][one] = moment(self._now())\n                self._marks["done"].clear()\n                self._trim()'),
    ("a course's Space misses its pasted list", W + "connections.js", "    const mine = (item) => store.courseKey(item.course) === store.courseKey(course.name);", "    const mine = (item) => store.courseKey(item.course) === store.courseKey(course.name) && (!course.source || item.source === course.source);"),
    ("a month is read inside a word", GS, r"(?:(?:(?<![a-z])|(?<=\d[ap]m)|(?<=\d\s[ap]m)|(?-i:(?<=[a-z])(?=[A-Z])))(?P<mon>", "(?:(?P<mon>"),
    ("a month straight after a time is not read", GS, r"|(?<=\d[ap]m)|(?<=\d\s[ap]m)|", "|"),
    ("a name in another script is untitled", GS, '    return " ".join("".join(kept).split()) or "untitled"', '    return re.sub(r"[^0-9a-z]+", " ", title.lower()).strip() or "untitled"'),
    ("two of one name are known by their order", GS, "        if names[_ident(title)] > 1:", "        if False:"),
    ("numbers whose separator differs are one", CN, '                out.append(".")', "                pass"),
    ("a course written two ways keeps both lists", CN, 'one["lists"].items() if course_key(name) != course_key(course)}, course:', 'one["lists"].items() if name != course}, course:'),
    ("a course typed by hand doesn't pair with the place's spelling", CN, '    key = lambda one: (course_key(one.get("course", "")), _same_name(one["title"]))', '    key = lambda one: (one.get("course", ""), _same_name(one["title"]))'),
    ("where else a thing is is said between many", CN, '        if len(same) == 1 and mates[key(one)] == 1 and not same[0].get("merged_with"):', "        if same:"),
    ("a pasted thing long past is listed", CN, '        every = [dict(item) for one in self._state.values() for item in one.get("items", []) if _day(item) >= since]', '        every = [dict(item) for one in self._state.values() for item in one.get("items", []) if one.get("lists") or _day(item) >= since]'),
    ("Paste again opens on another place's course", W + "connections.js", "    const start = list ? (same(course) ? same(course)[0] : other) :", "    const start = list ? (known.length ? known[0][0] : other) :"),
    ("the paste is kept as it came", CN, 'course: {"when": now, "count": len(recent), "of": of}}', 'course: {"when": now, "count": len(recent), "of": of, "text": text}}'),
    ("ticks of what a re-pasted list dropped stay", CN, '            self._forget_marks(place.key, {item["id"] for item in one["items"]})\n            self._spread()', "            self._spread()"),
    ("Paste again forgets its course", W + "connections.js", "pasteSheet(one, list)", "pasteSheet(one)"),
    ("another course is filed under the first place's course", W + "connections.js", "{ course: named.value.trim(), of: kept() }", '{ course: named.value.trim(), of: known.length ? known[0][1] : "" }'),
    ("a list of no place never pairs", CN, 'by_key.get(key(one), []) if not one.get("of") or other["source"] == one["of"]]', 'by_key.get(key(one), []) if bool(one.get("of")) and other["source"] == one["of"]]'),
    # What the second review of step 5 found (21 December 2026)
    ("the preview pairs what isn't listed", CN, "pairs, alone = _pair([dict(item) for item in recent], others, names)", "pairs, alone = _pair([dict(item) for item in found], others, names)"),
    ("the preview counts what isn't listed", CN, '"found": len(recent), "items": [{"title": one["title"], "due": one["due"], "day": one["day"], "state": one["state"]} for one in recent]', '"found": len(found), "items": [{"title": one["title"], "due": one["due"], "day": one["day"], "state": one["state"]} for one in found]'),
    ("the card counts what isn't listed", CN, 'course: {"when": now, "count": len(recent),', 'course: {"when": now, "count": len(found),'),
    ("a course typed without its space is another course", CN, '    return "".join(unicodedata.normalize("NFC", course if isinstance(course, str) else "").lower().split())', '    return " ".join(unicodedata.normalize("NFC", course if isinstance(course, str) else "").lower().split())'),
    ("courses that differ by punctuation are one", CN, '    return "".join(unicodedata.normalize("NFC", course if isinstance(course, str) else "").lower().split())', '    return "".join(re.sub(r"[^\\w\\s]", "", unicodedata.normalize("NFC", course if isinstance(course, str) else "")).lower().split())'),
    ("a tick isn't spread to a row's other ids", CN, "            if when and len(ids) > 1:", "            if False:"),
    ("a tick is put under the ticked id alone", CN, '                for one in [ident, *rows[ident].get("merged", [])]:', "                for one in [ident]:"),
    ("a place read again doesn't spread its ticks", CN, "                self._spread()  # a thing the place now lists beside a ticked pasted one: the tick is the row's", "                pass"),
    ("Canvas is asked from the day in UTC", CV, "        here = now.astimezone().date()", "        here = now.date()"),
    ("Canvas is asked only the days kept", CV, '        asked = {"start_date": (here - timedelta(days=BACK_DAYS + 1)).isoformat(), "end_date": (here + timedelta(days=AHEAD_DAYS + 1)).isoformat()}', '        asked = {"start_date": (here - timedelta(days=BACK_DAYS)).isoformat(), "end_date": (here + timedelta(days=AHEAD_DAYS)).isoformat()}'),
    ("a year the clock can't place stops the window", CN, "        _by(item), _day(item)  # a year", "        pass  # a year"),
    ("what a listing worked out is kept in the file", CN, "if name not in WORKED_OUT} for item", "if name not in ()} for item"),
    ("a list's line keeps whatever a file holds", CN, '            "of": told.get("of") if isinstance(told.get("of"), str) else ""}', '            "of": told.get("of", "")}'),
    ("a list's place isn't told", CN, '            "of": told.get("of") if isinstance(told.get("of"), str) else ""}', "            }"),
    ("a date years away is a date", GS, "        if day is None or abs(day.year - now.astimezone().year) > MAX_YEARS:", "        if day is None:"),
    ("a month run into a word before it isn't read", GS, "|(?-i:(?<=[a-z])(?=[A-Z]))", ""),
    ("a date-only name is folded into the one before", GS, "            if heading in NOT_NAMES or not named:", "            if True:"),
    ("a score-like name is taken for a score", GS, '        if state is not None and not (named and SCORE.match(" ".join(rest.lower().split()))):', "        if state is not None:"),
    ("a name before a status is taken for a status", GS, "        return at < len(read) and read[at][3] is not None and not (", "        return at < len(read) and read[at][3] is not None or not ("),
    ("two of one name on one day are known by their order", GS, "            if days[(_ident(title), _day_of(due))] > 1 and isinstance(due, datetime):", "            if False:"),
    ("ticks under earlier names are lost when pasted again", CN, '                    if len(same) == 1:\n                        self._marks["done"].setdefault(', '                    if False:\n                        self._marks["done"].setdefault('),
    ("a tick carries to a thing of another name", CN, ' and _related(_same_name(item["title"]), _same_name(gone["title"]))]', "]"),
    ("names whose numbers differ are related", CN, " and not (short[-1].isdigit() and long[len(short):len(short) + 1].isdigit())", ""),
    ("twins are counted by what is left over", CN, "    mates = Counter(key(one) for one in pasted)", "    mates = Counter(key(one) for one in alone)"),
    ("a merged row is told it has a twin", CN, ' and not same[0].get("merged_with"):', ":"),
    # Each of the two guards above alone is enough (a match already paired means a pasted thing of that name was paired), so each
    # planted alone changes nothing; planted together, they must be caught.
    ("twins are told between leftovers and merged rows", CN, '    mates = Counter(key(one) for one in pasted)\n    for one in alone:\n        same = theirs(one)\n        if len(same) == 1 and mates[key(one)] == 1 and not same[0].get("merged_with"):', '    mates = Counter(key(one) for one in alone)\n    for one in alone:\n        same = theirs(one)\n        if len(same) == 1 and mates[key(one)] == 1:'),
    ("what a paste replaces isn't said", CN, '"replaces": {"course": was[0], "when": was[1].get("when", ""), "count": was[1].get("count", 0)} if was else None}', '"replaces": None}'),
    ("a course's list removed by another spelling stays", CN, "            if one and any(course_key(name) == course_key(course) for name in one.get(\"lists\", {})):", "            if one and any(name == course for name in one.get(\"lists\", {})):"),
    # The window, for the second review
    ("a new list opens on a course that has one", W + "connections.js", "(known.find(([name]) => !has.has(store.courseKey(name))) || [other])[0];", "(known.length ? known[0][0] : other);"),
    ("what a paste replaces isn't drawn", W + "connections.js", "    if (was) lines.push(", "    if (false) lines.push("),
    ("the empty line forgets the place never read", W + "connections.js", "      : readFrom.length && pastedHere ?", "      : false ?"),
    ("a list pasted again forgets the place it joined", W + "connections.js", '    const kept = () => (list && store.courseKey(named.value) === store.courseKey(list.course) ? list.of || "" : "");', '    const kept = () => "";'),
    ("a course chosen twice is offered twice", W + "connections.js", "      const key = store.courseKey(item.course);", "      const key = item.course;"),
    ("a course's Space is found only by its exact name", W + "store.js", "courseKey(one.course.name) === courseKey(name));", "one.course.name === name);"),
    ("a course's Space at another place is never found", W + "store.js", "    return all.find((one) => !one.course.source || !source || one.course.source === source) || all[0] || null;", "    return all.find((one) => !one.course.source || !source || one.course.source === source) || null;"),
    ("a Space at the very place doesn't come first", W + "store.js", "    return all.find((one) => !one.course.source || !source || one.course.source === source) || all[0] || null;", "    return all[0] || null;"),
    ("a course is listed once a place", W + "courses.js", "      const key = store.courseKey(name);", "      const key = `${source}\\u0000${name}`;"),
    ("a course is named as the pasted list writes it", W + "courses.js", "(!was || (pasted.has(was.source) && !pasted.has(source)))", "!was"),
    ("Edit Space offers a course twice", W + "forms.js", "    const keyOf = (one) => store.courseKey(one.name);", "    const keyOf = (one) => `${one.source}\\u0000${one.name}`;"),
    ("two windows open on one data folder", B, "    if not args.practice and not first_workspace(saved_path().parent):", "    if False:"),
    ("the guard never sees another window", B, "    if handle and ctypes.get_last_error() == 183:", "    if False:"),
    # Restated where the third review's fixes rewrote their lines, and faults for those fixes (21 December 2026). The year kept
    # from the list before was taken out, so its two faults are gone: the test of a year-long course's project holds the rule.
    ("the course sheet keys a pasted list by its own place", W + "courses.js", "      const source = connections().courseOf(item);", "      const source = item.source;"),
    ("start on it looks for a pasted list's Space by its own place", W + "courses.js", "    const where = store.spaceFor(connections().courseOf(item), item.course);", "    const where = store.spaceFor(item.source, item.course);"),
    ("an id's course part loses its punctuation", GS, '    return "".join(unicodedata.normalize("NFC", str(course or "")).lower().split()) or "untitled"', '    return "".join(re.sub(r"[^\\w\\s]", "", unicodedata.normalize("NFC", str(course or ""))).lower().split()) or "untitled"'),
    ("an id's course part keeps its spaces", GS, '    return "".join(unicodedata.normalize("NFC", str(course or "")).lower().split()) or "untitled"', '    return " ".join(unicodedata.normalize("NFC", str(course or "")).lower().split()) or "untitled"'),
    ("an odd field in a kept thing is listed", CN, '        if not all(isinstance(item.get(name, ""), str) for name in ("course", "kind", "link", "of", "pasted", "ref")) or not isinstance(item.get("day"), bool):\n            return False\n', ""),
    ("a kept thing with no day is listed", CN, 'or not isinstance(item.get("day"), bool):', 'or not isinstance(item.get("day", False), bool):'),
    ("a setting kept as anything is kept", CN, '        one["values"] = {slot: value for slot, value in one["values"].items() if isinstance(slot, str) and isinstance(value, str)} if isinstance(one.get("values"), dict) else {}', '        one["values"] = one["values"] if isinstance(one.get("values"), dict) else {}'),
    ("an earlier build's tick isn't spread when the file is opened", CN, "        try:\n            self._spread()\n        except Exception:\n            pass  # a file this can't", "        try:\n            pass\n        except Exception:\n            pass  # a file this can't"),
    ("a read forgets before it spreads", CN, "                self._spread()  # before anything is forgotten: a row about to come apart keeps its tick on both\n", ""),
    ("a second window un-maximizes the first", B, "            if user32.IsIconic(ctypes.c_void_p(hwnd)):\n                user32.PostMessageW(", "            if True:\n                user32.PostMessageW("),
    ("a course's panel says the place's last paste", W + "connections.js", "      return newest || source.checked;", "      return source.checked;"),
    ("Home says the time of a list since removed", W + "connections.js", "store.courseKey(course.name)) : lists;", "store.courseKey(course.name)) : [];"),
    ("a course keeps a place since disconnected", W + "connections.js", "    return of && of.state && of.state.connected ? item.of : item.source;", "    return item.of || item.source;"),
]

copy = Path(tempfile.mkdtemp(prefix="noir-planted-"))
for name in ("concierge", "tests"):
    shutil.copytree(ROOT / name, copy / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
for name in ("pyproject.toml", "pytest.ini", "conftest.py"):
    if (ROOT / name).exists():
        shutil.copy2(ROOT / name, copy / name)
env = dict(os.environ, LOCALAPPDATA=tempfile.mkdtemp(prefix="noir-planted-data-"), PYTHONIOENCODING="utf-8", PYTHONPATH=str(copy))
only = sys.argv[1:]
missed, caught, absent = [], 0, []


def run() -> bool:
    done = subprocess.run([sys.executable, "-m", "pytest", *TESTS, "-q", "-x", "-p", "no:cacheprovider"], cwd=copy, env=env, capture_output=True, text=True, encoding="utf-8", timeout=900)
    return done.returncode == 0


if not only:
    assert run(), "the tests must pass in the copy before anything is planted"
    print("the tests pass in the copy with nothing planted", flush=True)
for what, name, old, new in FAULTS:
    if only and not any(word in what for word in only):
        continue
    path = copy / name
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    ending = "\r\n" if "\r\n" in text else "\n"
    old, new = old.replace("\n", ending), new.replace("\n", ending)
    if text.count(old) != 1:
        absent.append(f"{what} ({text.count(old)} places)")
        print("NOT PLANTED  " + what, flush=True)
        continue
    try:
        path.write_bytes(text.replace(old, new).encode("utf-8"))
        passed = run()
    finally:
        path.write_bytes(raw)
    if passed:
        missed.append(what)
    else:
        caught += 1
    print(("MISSED  " if passed else "caught  ") + what, flush=True)
shutil.rmtree(copy, ignore_errors=True)
print(f"\n{caught} of {len(FAULTS) if not only else caught + len(missed)} caught; missed: {missed or 'none'}; not planted: {absent or 'none'}")
