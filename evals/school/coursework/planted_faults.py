"""Faults planted one at a time in the code of the Assignments page and what it rests on (what sort a thing is, grades
posted, things with no date, questions about one thing, a course's lectures kept up with), each of which the tests must
catch (21 December 2026).

The repository's code and tests are copied to a temporary folder, and the faults are planted in the copy: the working
files are never touched. For each fault the tests of the connections and the window's pages are run in the copy, and
the file is put back as it was. A fault no test fails on is a gap. Run from the repository's root:

    python evals/school/coursework/planted_faults.py            # every fault
    python evals/school/coursework/planted_faults.py grade      # only the ones whose name holds a word
    python evals/school/coursework/planted_faults.py @60        # from the 60th on (a run that was cut short is carried on)
    python evals/school/coursework/planted_faults.py @60-110    # the 60th up to the 110th
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SO, CN, GS, CV, PN, B = ("concierge/connections/sorts.py", "concierge/connections/__init__.py", "concierge/connections/gradescope.py", "concierge/connections/canvas.py",
                         "concierge/connections/panopto.py", "concierge/ui/workspace/__init__.py")
CW, DJ, CJ, ST, AS = ("concierge/ui/workspace/web/coursework.js", "concierge/ui/workspace/web/due.js", "concierge/ui/workspace/web/connections.js", "concierge/ui/workspace/web/store.js",
                      "concierge/ui/workspace/web/asking.js")
# The new tests first: most faults fail there in a second or two.
TESTS = ["tests/test_coursework.py", "tests/test_workspace_coursework.py", "tests/test_workspace_due.py", "tests/test_gradescope_check.py", "tests/test_workspace_gradescope.py",
         "tests/test_workspace_school.py", "tests/test_due_together.py", "tests/test_connections.py", "tests/test_panopto.py", "tests/test_workspace_panopto.py", "tests/test_workspace.py"]
FAULTS = [
    # What sort of thing it is, from its name
    ("a roll call is work to hand in", SO, "    if OTHER_WORDS.search(name):\n        return OTHER\n", ""),
    ("a worksheet about an exam is an exam", SO, "exam = bool(EXAM_WORDS.search(name)) and not NOT_AN_EXAM.search(name)", "exam = bool(EXAM_WORDS.search(name))"),
    ("nothing is an exam by its name", SO, "exam = bool(EXAM_WORDS.search(name)) and not NOT_AN_EXAM.search(name)", "exam = False"),
    ("a place's own word for a quiz is passed over", SO, 'PLACE_SAYS = {"quiz": EXAM}', "PLACE_SAYS = {}"),
    ("a class meeting about an exam is an exam", SO, "return EXAM if exam and not MEETS.search(name) and not OTHER_WORDS.search(name) else EVENT", "return EXAM if exam else EVENT"),
    ("no calendar event is an exam", SO, "return EXAM if exam and not MEETS.search(name) and not OTHER_WORDS.search(name) else EVENT", "return EVENT"),
    ("a calendar event is sorted like an assignment", SO, '    if kind == "event":', '    if kind == "never":'),
    ("Korean exam words are not read", SO, 'r"중간 ?고사|기말 ?고사|시험|퀴즈|고사", re.I)', 'r"zzzz", re.I)'),
    ("a name written with its marks apart is not read", SO, 'name = unicodedata.normalize("NFC", title if isinstance(title, str) else "")', 'name = title if isinstance(title, str) else ""'),
    ("a regrade request is work to hand in", SO, 'r"regrade|re-grade|attendance|', 'r"attendance|'),
    # The user's own word for it
    ("the user's word for a sort is not used", CN, '            one["sort"] = mine or sorts.sort_of(one["title"], one.get("kind", ""))', '            one["sort"] = sorts.sort_of(one["title"], one.get("kind", ""))'),
    ("a thing the user sorted is not said to be", CN, '            if mine:\n                one["sorted"] = True\n', ""),
    ("an assignment can be said to be a calendar event", CN, '            if mine == sorts.EVENT and one.get("kind") != "event":\n                mine = ""  # only a calendar event can be said to be one\n', ""),
    ("any word is taken for a sort", CN, '            if sort and sort not in sorts.CHOICES and not (sort == sorts.EVENT and rows[ident].get("kind") == "event"):\n                return {"ok": False, "why": NOT_A_SORT, "listing": self.listing()}\n', ""),
    ("a thing not listed can be sorted", CN, '            if ident not in rows:\n                return {"ok": False, "why": NOT_LISTED, "listing": self.listing()}\n            if sort and', '            if sort and'),
    ("a sort is kept under one id of a row of two", CN, '            for one in [ident, *rows[ident].get("merged", [])]:  # under every id the row stands for, as a tick is\n                self._marks["sorts"].pop(one, None)',
     '            for one in [ident]:\n                self._marks["sorts"].pop(one, None)'),
    ("a sort taken back stays", CN, '                self._marks["sorts"].pop(one, None)\n                if sort:', '                if sort:'),
    ("a sort is not written to the file", CN, '                self._marks["sorts"].pop(old, None)  # the oldest go first\n            self._write_file()', '                self._marks["sorts"].pop(old, None)  # the oldest go first'),
    ("an undated thing can't be sorted", CN, '            rows = {one["id"]: one for one in [*due["items"], *due["undated"]]}', '            rows = {one["id"]: one for one in due["items"]}'),
    ("a sort is read back from a file whatever it says", CN, 'self._marks["sorts"] = {key: sort for key, sort in chosen.items() if isinstance(key, str) and sort in (*sorts.CHOICES, sorts.EVENT)}', 'self._marks["sorts"] = dict(chosen)'),
    ("a place's sorts stay when it is disconnected", CN, '            self._marks["sorts"] = {ident: sort for ident, sort in self._marks["sorts"].items() if not ident.startswith(f"{key}:")}\n', ""),
    ("a sort does not follow a thing whose id moved", CN, '                    if old["id"] in self._marks["sorts"]:\n                        self._marks["sorts"].setdefault(ident, self._marks["sorts"][old["id"]])\n', ""),
    ("an empty sorts list is written to the file", CN, 'kept["marks"] = {name: value for name, value in self._marks.items() if name != "sorts" or value}', 'kept["marks"] = dict(self._marks)'),
    # Grades posted
    ("a score in the status is no grade", GS, '    return bool(SCORE_IN.search(low)) or low.startswith("graded")', '    return low.startswith("graded")'),
    ("the word graded is no grade", GS, '    return bool(SCORE_IN.search(low)) or low.startswith("graded")', '    return bool(SCORE_IN.search(low))'),
    ("every dated thing is graded", GS, "        scored.append(_graded(others[0].text()))", "        scored.append(True)"),
    ("no dated thing is graded", GS, "        scored.append(_graded(others[0].text()))", "        scored.append(False)"),
    ("an undated thing's grade is not read", GS, "                loose.append((title, standing, _graded(others[0].text())))", "                loose.append((title, standing, False))"),
    ("things with no date are dropped", GS, "            if len(loose) < MAX_ITEMS:\n                loose.append((title, standing, _graded(others[0].text())))\n", ""),
    ("the undated things of a check are not handed on", GS, '"courses": courses, "older": found["older"], "loose": loose}', '"courses": courses, "older": found["older"]}'),
    ("a row's grade goes to the wrong row", GS, "        graded = bool(scored and at < len(scored) and scored[at])", "        graded = bool(scored and scored[0])"),
    ("Canvas's graded is not read", CV, 'graded=isinstance(row.get("submissions"), dict) and row["submissions"].get("graded") is True))', "graded=False))"),
    ("a grade is news at the first read that looks for one", CN, '                looked = bool(now.get("grades"))', "                looked = True"),
    ("a grade posted later is never stamped", CN, '                        posted = (old.get("posted", "") if old.get("graded") else stamp if looked else "") if old else fresh', '                        posted = (old.get("posted", "") if old.get("graded") else "") if old else fresh'),
    ("a grade is stamped again at every read", CN, '                        posted = (old.get("posted", "") if old.get("graded") else stamp if looked else "") if old else fresh', '                        posted = stamp'),
    ("that a place was looked at for grades is not kept", CN, '                if way.states:\n                    now["grades"] = True\n', ""),
    ("a practice run shows no grade as posted", CN, '                        if item.get("graded"):\n                            item["posted"] = moment(self._now())\n', '                        pass\n'),
    ("a real run stamps every grade as just posted", CN, "                if self.practice:  # a practice run shows what a grade just posted looks like", "                if True:  # a practice run shows what a grade just posted looks like"),
    ("a merged row loses the pasted side's grade", CN, '        if one.get("graded"):\n            if not match.get("graded"):\n', '        if False:\n            if not match.get("graded"):\n'),
    ("the undated things are not kept at a check", CN, '                if loose is not None:\n                    now["loose"] = loose\n', ""),
    ("an unread course's undated things are dropped", CN, '                        loose = loose + [item for item in now.get("loose", []) if item.get("own") in unread]', "                        pass"),
    ("the undated things are put on the due list", CN, '        return {"items": items, "undated": undated,', '        return {"items": [*items, *undated], "undated": [],'),
    ("an undated thing with a date in the file is listed", CN, 'item.get("source") == key and item.get("due") == "" and all(', 'item.get("source") == key and all('),
    ("a sign-in again forgets the undated things and that grades were looked for", CN, '("items", "courses", "goes", "checked", "agreed", "was", "loose", "grades")', '("items", "courses", "goes", "checked", "agreed", "was")'),
    # Keeping up with a course's lectures
    ("a course is followed in a practice run", CN, "            if self.practice or self._path is None:\n                return {\"ok\": False, \"why\": PRACTICE_FOLLOW}\n", ""),
    ("a course is followed with no course named", CN, '            if not course:\n                return {"ok": False, "why": WHICH_COURSE}\n', ""),
    ("a course is followed with no group chosen", CN, '            if not picks:\n                return {"ok": False, "why": PICK_A_GROUP.format(grouped=place.gives.grouped)}\n', ""),
    ("a place that is not connected is followed", CN, '            if not one:\n                return {"ok": False, "why": NOT_CONNECTED.format(name=place.name) if place else NOT_KNOWN}\n            way = place.way(one["way"])\n            if not (place.within',
     '            way = place.way(one["way"])\n            if not (place.within'),
    ("chosen again, everything is fetched again", CN, '"since": moment(self._now()), "got": before.get("got", {}), "none": {},', '"since": moment(self._now()), "got": {}, "none": {},'),
    ("following is not written to the file", CN, '                                           "checked": "", "error": "", "partly": False, "left": 0}\n            self._write_file()', '                                           "checked": "", "error": "", "partly": False, "left": 0}'),
    ("a group is chosen twice", CN, 'and group["id"] and group["id"] not in {one["id"] for one in picks}:', 'and group["id"]:'),
    ("unfollowing a course not followed is taken", CN, '            if course_key(course) not in follows:\n                return {"ok": False, "why": NOT_FOLLOWED.format(name=place.name) if place else NOT_KNOWN, "listing": self.listing()}\n            del follows[course_key(course)]',
     '            follows.pop(course_key(course), None)'),
    ("unfollowing is not written to the file", CN, '            if not follows:\n                one.pop("follows", None)\n            self._write_file()', '            if not follows:\n                one.pop("follows", None)'),
    ("a lecture is fetched again at every look", CN, 'new = [each for each in found if each["id"] not in told["got"] and not waits(each["id"])] if not problem else []', 'new = [each for each in found if not waits(each["id"])] if not problem else []'),
    ("a lecture with no captions is asked for at every look", CN, 'new = [each for each in found if each["id"] not in told["got"] and not waits(each["id"])] if not problem else []', 'new = [each for each in found if each["id"] not in told["got"]] if not problem else []'),
    ("a lecture with no captions is never tried again", CN, ".total_seconds() < RETRY_NONE_SECONDS", ".total_seconds() < 10 ** 12"),
    ("every lecture is fetched at one look", CN, "            for each in new[:GATHER_MOST]:", "            for each in new:"),
    ("what is left to fetch is not said", CN, 'told["partly"], told["left"] = partly, max(0, len(new) - settled)', 'told["partly"], told["left"] = partly, 0'),
    ("that only watched lectures were found is not said", CN, 'told["partly"], told["left"] = partly, max(0, len(new) - settled)', 'told["partly"], told["left"] = False, max(0, len(new) - settled)'),
    ("a fetched lecture is not written down", CN, '                    told["got"][each["id"]] = {"name": got["name"], "file": got["file"], "words": got["words"], "when": moment(self._now())}\n', ""),
    ("a lecture with nothing to fetch is not noted", CN, '                        told["none"][each["id"]] = {"name": str(each.get("name") or "")[:MAX_TITLE], "when": moment(self._now()), "why": got["nothing"][:400]}', "                        pass"),
    ("a signed-out place is asked for every lecture", CN, "                if out or troubled >= GIVE_UP_AFTER:  # the sign-in ended", "                if False:  # the sign-in ended"),
    ("a lecture's file has no day in its name", CN, '{**got, "name": f"{day} {got[\'name\']}".strip()}', '{**got, "name": got["name"]}'),
    ("a lecture's file is named by the day in UTC", CN, "            day = datetime.fromisoformat(str(one.get(\"when\")).replace(\"Z\", \"+00:00\")).astimezone().date().isoformat()", "            pass"),
    ("lectures are kept in the place's folder, not the course's", CN, "sub=self._course_dir(place.key, course).name)", 'sub="")'),
    ("only one course is gathered when all are asked for", CN, "                for name, ckey in todo:\n                    self._gather(name, ckey)", "                for name, ckey in todo[:1]:\n                    self._gather(name, ckey)"),
    ("one course asked for gathers every course", CN, "for each in (one.get(\"follows\") or {}) if (not ckey or each == ckey) and (name, each) not in todo]", "for each in (one.get(\"follows\") or {}) if (name, each) not in todo]"),
    ("nothing is gathered when the window opens", CN, "            gather()  # as the window opens, and then with each reading of the places", "            pass"),
    ("a listing says nothing of the courses followed", CN, "for ckey, told in sorted(one[\"follows\"].items())]} if one and one.get(\"follows\") else {}),", "for ckey, told in sorted(one[\"follows\"].items())]} if False else {}),"),
    ("a place that can't be followed says it can", CN, "if gives.grouped and place.within else {})} if gives else None,", "if True else {})} if gives else None,"),
    ("following survives signing in another way", CN, "for ckey, told in before[\"follows\"].items()}} if before.get(\"way\") == way.key and before.get(\"follows\") else {})}", "for ckey, told in before[\"follows\"].items()}} if before.get(\"follows\") else {})}"),
    ("Panopto's folders count nothing", PN, '"count": 0})["count"] += 1', '"count": 0})["count"] += 0'),
    ("a lecture with no folder is a folder", PN, '        if one.get("group"):\n            found.setdefault', "        if True:\n            found.setdefault"),
    ("what is no folder's id is asked of Panopto", PN, "    if not GUID.fullmatch(str(group or \"\")):\n        raise ConnectionProblem(NOT_A_FOLDER)\n", ""),
    ("a folder Panopto won't list gives nothing", PN, '        found, partly = [one for one in _watched(reach, WATCHED_PAGES) if one.get("group") == group], True', "        found, partly = [], True"),
    ("a folder Panopto won't list is not said to be partly read", PN, '        found, partly = [one for one in _watched(reach, WATCHED_PAGES) if one.get("group") == group], True', '        found, partly = [one for one in _watched(reach, WATCHED_PAGES) if one.get("group") == group], False'),
    ("any trouble listing a folder, a sign-in that ended included, is taken for a folder Panopto won't list", PN, "    except NothingThere:\n        # The folder itself", "    except ConnectionProblem:\n        # The folder itself"),
    # The Bridge
    ("the Bridge sorts nothing", B, "        return self._places().sort_as(ident, sort)", '        return self._places().sort_as(ident, "")'),
    ("the Bridge follows with no groups", B, "        return self._places().follow(key, course, groups)", "        return self._places().follow(key, course, [])"),
    ("the Bridge gathers every course when asked for one", B, "        return self._places().gather(key, course)", "        return self._places().gather()"),
    # Home: exams apart, grades said
    ("an exam is counted as to hand in", DJ, "    out.toHand = coming.filter((item) => !isEvent(item) && !isExam(item) && !isOther(item) && !settled(item)).length;", "    out.toHand = coming.filter((item) => !isEvent(item) && !isOther(item) && !settled(item)).length;"),
    ("exams coming are not to do", DJ, "    out.todo = out.overdue.length + out.toHand + out.exams + out.others;", "    out.todo = out.overdue.length + out.toHand + out.others;"),
    ("an exam is named among the work due", DJ, "    const coming = unsettled.filter((item) => !isExam(item) && !isOther(item));", "    const coming = unsettled.filter((item) => !isOther(item));"),
    ("an old grade is news", DJ, ".filter((item) => item && item.graded && Date.parse(item.posted || \"\") >= yesterday.getTime())", ".filter((item) => item && item.graded)"),
    ("a grade with no stamp is news", DJ, "Date.parse(item.posted || \"\") >= yesterday.getTime())", "!(Date.parse(item.posted || \"\") < yesterday.getTime()))"),
    ("undated grades are not news", DJ, "    return [...(items || []), ...(undated || [])].filter((item) => item && item.graded", "    return [...(items || [])].filter((item) => item && item.graded"),
    ("the day is said with every grade", DJ, "    const one = posted.every((item) => day(item) === day(posted[0])) ? day(posted[0]) : \"\";", "    const one = \"\";"),
    ("one course's grades name the course each time", DJ, "    const course = posted.length > 1 && posted[0].course && posted.every((item) => item.course === posted[0].course) ? posted[0].course : \"\";", "    const course = \"\";"),
    ("two courses' grades are said to be one course's", DJ, "posted.every((item) => item.course === posted[0].course) ? posted[0].course : \"\";", "true ? posted[0].course : \"\";"),
    ("every row wears its sort", DJ, '  const sortWord = (item) => (item.sort === "exam" || item.sort === "other" ? SORTS[item.sort] : "");', '  const sortWord = (item) => SORTS[item.sort] || "";'),
    ("zero counts are said under the tiles", DJ, '    const rest = [all.others ? count(all.others, "other thing", "other things") : "", all.events ? count(all.events, "calendar event", "calendar events") : "", all.done ? `${all.done} done` : ""].filter(Boolean);',
     '    const rest = [count(all.events, "calendar event", "calendar events"), `${all.done} done`];'),
    ("the grades tile counts nothing", DJ, '{ label: "Grades posted", n: posted ? posted.items.length : 0 }', '{ label: "Grades posted", n: 0 }'),
    ("a toast for every grade", CJ, "    if (fresh.length) toast(due.gradeNews(fresh, [], Date.now()).text);", "    for (const one of fresh) toast(due.gradeNews([one], [], Date.now()).text);"),
    ("grades there when the window opened are announced", CJ, "    const fresh = gradesTold ? posted.filter((one) => !known(one).some((key) => gradesTold.has(key))) : [];", "    const fresh = posted.filter((one) => !known(one).some((key) => (gradesTold || new Set()).has(key)));"),
    ("a grade is announced at every listing", CJ, "    gradesTold = new Set([...(gradesTold || []), ...posted.flatMap(known)]);", "    gradesTold = new Set();"),
    ("grades on two pages open the first", CJ, "      const there = links.length === 1 && links[0] ? button(", "      const there = links[0] ? button("),
    ("a refused sort says nothing", CJ, "    if (done && !done.ok && done.why) toast(done.why);", ""),
    ("an undated thing can be ticked Done", CJ, "  const tickable = (item) => Boolean(item.due) && !due.isEvent(item) && (", "  const tickable = (item) => !due.isEvent(item) && ("),
    # The Assignments page
    ("class meetings are listed as assignments", CW, "(told.due.items || []).filter((item) => !due.isEvent(item) && !item.hidden)", "(told.due.items || []).filter((item) => !item.hidden)"),
    ("things with no date are not on the page", CW, ", ...(told.due.undated || [])];", "];"),
    ("the Grades filter shows everything", CW, 'filter === "all" || (filter === "grades" ? Boolean(item.graded) : item.sort === filter);', 'filter === "all" || (filter === "grades" ? true : item.sort === filter);'),
    ("what is overdue is not first", CW, "    return [...late, ...ahead, ...behind, ...items.filter((item) => !item.due)];", "    return [...ahead, ...late, ...behind, ...items.filter((item) => !item.due)];"),
    ("what has passed is listed oldest first", CW, "due.passed(item, now) && !overdue(item, now)).reverse();", "due.passed(item, now) && !overdue(item, now));"),
    ("handed in is said beside a grade", CW, 'mark && !(item.graded && mark.key === "ok") ? mark.words : ""', 'mark ? mark.words : ""'),
    ("missing gives way to a grade", CW, 'mark && !(item.graded && mark.key === "ok") ? mark.words : ""', 'mark && !item.graded ? mark.words : ""'),
    ("an old grade is said with its time", CW, "    const graded = item.graded ? `Grade posted${freshGrade(item, now) ? ` ${due.seen(item.posted, now)}` : \"\"}` : \"\";", "    const graded = item.graded ? `Grade posted ${due.seen(item.posted, now)}` : \"\";"),
    ("Home's Grades button opens the page unfiltered", CW, "    if (FILTERS.some(([key]) => key === which)) filter = which;", "    if (false) filter = which;"),
    ("a calendar exam can be called work to hand in", CW, '    const choices = item.kind === "event" ? ["exam", "event"] : ["hand_in", "exam", "other"];', '    const choices = ["hand_in", "exam", "other"];'),
    ("going by its name again is always offered", CW, 'item.sorted ? { label: "Go by its name again", run: () => places().sortAs(item, "") } : null]);', '{ label: "Go by its name again", run: () => places().sortAs(item, "") }]);'),
    ("an exam is asked for its instructions", CW, "  const asks = (item) => (due.isExam(item)", "  const asks = (item) => (false"),
    ("empty pasted words are kept", CW, "        if (!words) { box.focus(); return false; }\n        store.createResource({ space: space.id, name: `${item.title} · ${asks(item).name}`", "        store.createResource({ space: space.id, name: `${item.title} · ${asks(item).name}`"),
    ("what is pasted is not kept with its thing", CW, '.slice(0, 80), kind: "note", where: words, about: item });', '.slice(0, 80), kind: "note", where: words });'),
    ("an attached file is not kept with its thing", CW, 'kind: "file", where: one.path, about: item }); });', 'kind: "file", where: one.path }); });'),
    ("the question goes the first way whatever was chosen", CW, '      const done = await store.ask(space.id, words, "", item, way);', '      const done = await store.ask(space.id, words, "", item);'),
    ("the way chosen is forgotten at the next draw", CW, '    const way = ways.includes(wayOf[item.id]) ? wayOf[item.id] : ways[0] || "";', '    const way = ways[0] || "";'),
    ("the choice of way is drawn with one way", CW, '    const chips = ways.length > 1 ? el("div", "cw-from",', '    const chips = ways.length > 0 ? el("div", "cw-from",'),
    ("a question that was refused empties the box", CW, '      if (!done.ok) why[item.id] = done.why || "That couldn\'t be asked.";\n      else typed[item.id] = "";', '      if (!done.ok) why[item.id] = done.why || "That couldn\'t be asked.";\n      typed[item.id] = "";'),
    ("why a question was refused is not said", CW, '      why[item.id] ? el("p", "part-quiet bad", why[item.id]) : null,', ""),
    ("every question is shown, however many", CW, "    const shown = open[item.id] ? asked : asked.slice(0, SHOWN);", "    const shown = asked;"),
    ("another Space's questions are shown", CW, "    const asked = store.questionsAbout(item).filter((task) => task.space === space.id);", "    const asked = store.questionsAbout(item);"),
    ("pasted words are said to show a sentence", CW, '${one.from === "added" ? "" : ", with the sentence each rests on"}', '${", with the sentence each rests on"}'),
    ("a plan's answers are said to stay on this computer", CW, "    const where = runs.plan ? `${one.agent.name} runs on ${runs.label || runs.name}:", "    const where = false ? `${one.agent.name} runs on ${runs.label || runs.name}:"),
    ("lectures are offered where no place hands them over", CW, "one.state.connected && one.state.gives && one.gives && one.gives.grouped);", "one.state.connected);"),
    ("the lecture folders are asked for before the sheet", CW, '          button("btn small", `Read them from ${place.name}`, () => followSheet(place, space, course), "Choose which of its folders are this course\'s"));', '          (api().place_groups(place.key), button("btn small", `Read them from ${place.name}`, () => followSheet(place, space, course), "Choose which of its folders are this course\'s")));'),
    ("every folder is ticked at first", CW, "const picked = new Map(groups.map((group) => [group.id, Boolean(key) && named(group.name)]));", "const picked = new Map(groups.map((group) => [group.id, true]));"),
    ("following starts with nothing ticked", CW, '        if (!picks.length) { toast("Tick at least one."); return false; }\n', ""),
    ("a follow the app refuses still makes the folder", CW, '        if (!done || !done.ok) { toast((done && done.why) || "That couldn\'t be started."); return false; }\n', ""),
    ("the lectures folder is made again at every yes", CW, 'const held = store.resourcesIn(space.id).find((one) => one.kind === "folder" && one.where === done.folder)\n            || store.createResource(', "const held = store.createResource("),
    ("nobody is given the lectures folder", CW, "          if (reader && !store.access(space.id, reader.id).some((one) => one.id === held.id)) store.grant(held.id, reader.id);\n", ""),
    ("stopping the lectures asks nothing first", CW, "    if (!(await confirm({ title: `Stop reading ${course}'s lectures?`", "    if (false && !(await confirm({ title: `Stop reading ${course}'s lectures?`"),
    ("a thing chosen by its other id is not found", CW, "item.id === chosen || (item.merged || []).includes(chosen))", "item.id === chosen)"),
    ("nothing is open at first", CW, "|| ordered(shown, now)[0] || null;", "|| null;"),
    ("Start on it is offered for what is settled", CW, "    const over = !item.due || due.settled(item) || (due.passed(item, now) && !mark);", "    const over = !item.due;"),
    ("a thing with no course gets a Space's parts", CW, '    if (!item.course) return el("div", "panel cw-detail", head, acts,', '    if (false) return el("div", "panel cw-detail", head, acts,'),
    # The store: what is kept with a thing, and who answers
    ("a thing is known only by its first id", ST, "([thing.id, ...(thing.merged || [])].includes(about.id)", "([thing.id].includes(about.id)"),
    ("a thing is never known by its name", ST, "    || (Boolean(nameKey(about.title)) && nameKey(about.title) === nameKey(thing.title) && courseKey(about.course) === courseKey(thing.course)\n      && (!about.day || !dayOfThing(thing) || about.day === dayOfThing(thing))));", "    );"),
    ("a namesake in another course is the same thing", ST, "nameKey(about.title) === nameKey(thing.title) && courseKey(about.course) === courseKey(thing.course)\n", "nameKey(about.title) === nameKey(thing.title)\n"),
    ("a name differs by its capitals", ST, '    for (const ch of String(title || "").normalize("NFC").toLowerCase()) {', '    for (const ch of String(title || "").normalize("NFC")) {'),
    ("another Space's material is this thing's", ST, "state.resources.filter((one) => one.space === spaceId && isAbout(one.about, thing));", "state.resources.filter((one) => isAbout(one.about, thing));"),
    ("tasks started on a thing are its questions", ST, "state.tasks.filter((one) => one.question && isAbout(one.about, thing)).reverse();", "state.tasks.filter((one) => isAbout(one.about, thing)).reverse();"),
    ("the folder's reader is handed the pasted words too", ST, '    return [...added, ...askers(spaceId).map((one) => ({ ...one, from: "folders", material: [] }))];', '    return [...added, ...askers(spaceId).map((one) => ({ ...one, from: "folders", material }))];'),
    ("the writer answers with nothing added", ST, '    const added = material.length ? members(spaceId)', "    const added = true ? members(spaceId)"),
    ("an agent that can't work on text answers from pasted words", ST, 'members(spaceId).filter((one) => one.capabilities.includes("text")).map((one) => ({ from: "added",', 'members(spaceId).map((one) => ({ from: "added",'),
    ("the folders are asked first", ST, '    return [...added, ...askers(spaceId).map((one) => ({ ...one, from: "folders", material: [] }))];', '    return [...askers(spaceId).map((one) => ({ ...one, from: "folders", material: [] })), ...added];'),
    ("the way asked for is passed over", ST, "    const way = thing && every.some((one) => one.from === from) ? from : thing && every[0] ? every[0].from : \"\";", "    const way = thing && every[0] ? every[0].from : \"\";"),
    ("the answerer is not given what was added", ST, "      for (const piece of one.material || []) if (tie && !tie.resources.includes(piece.id)) { tie.resources.push(piece.id); given.push(piece.id); }  // may read it, here only\n", ""),
    ("what was added does not go with the question", ST, '      for (const given of [...one.folders, ...(one.material || [])]) insert("attachments",', '      for (const given of [...one.folders]) insert("attachments",'),
    ("a question is not kept with its thing", ST, "brief: words, question: true, about: thing });", "brief: words, question: true });"),
    ("a refused question about a thing is left behind", ST, " state.tasks = state.tasks.filter((item) => item !== made);\n        if (tie)", "\n        if (tie)"),
    # An answer's sources
    ("the same sentence of a file is shown twice", AS, "      const once = reading.sourcesOf(result).filter((one) => !said.has(`${one.where}\\n${one.title}`) && said.add(`${one.where}\\n${one.title}`));", "      const once = reading.sourcesOf(result);"),
    ("another sentence of the same file is dropped", AS, "!said.has(`${one.where}\\n${one.title}`) && said.add(`${one.where}\\n${one.title}`));", "!said.has(one.where) && said.add(one.where));"),
    # What an independent review found (21 December 2026): each fix taken out again, one piece at a time
    ("a grade on work due long ago is not listed", CN, "if _day(item) >= since or _lately_graded(item, self._now())]", "if _day(item) >= since]"),
    ("a thing graded once stays listed for good", CN, "< timedelta(days=GRADE_DAYS)", "< timedelta(days=99999)"),
    ("a gathering asked for while one runs is dropped", CN, "        with self._lock:\n            self._wanted.append((str(key or \"\"), course_key(course) if course else \"\"))",
     "        with self._lock:\n            if self._one_gather.locked():\n                return self.listing()\n            self._wanted.append((str(key or \"\"), course_key(course) if course else \"\"))"),
    ("a course waiting its turn does not say so", CN, " or (place.key, ckey) in self._waiting}", "}"),
    ("Stop does not stop the fetching", CN, "                if not self._still(key, ckey, since, told):\n                    break  # stopped,", "                if False:\n                    break  # stopped,"),
    ("trouble for one lecture is written down as one with no captions", CN, "                except NothingThere as nothing:", "                except ConnectionProblem as nothing:"),
    ("a place in trouble is asked for every lecture", CN, "if out or troubled >= GIVE_UP_AFTER:", "if out:"),
    ("a lecture with no captions is trouble", PN, 'raise NothingThere(NO_CAPTIONS.format(name=one["name"]))', 'raise ConnectionProblem(NO_CAPTIONS.format(name=one["name"]))'),
    ("a row of both places loses the way to the other", CN, '            match["links"] = [*match.get("links", []), {"source": one["source"], "link": one["link"]}]\n', "            pass\n"),
    ("which place told of a grade is not said", CN, '                match["graded_at"] = one["source"]  # which place told of the grade\n', "                pass\n"),
    ("the way to the other place is kept in the file", CN, '"sort", "sorted", "links", "graded_at")', '"sort", "sorted")'),
    ("a thing with no date is not found again under another id", CN, '                    moved.update(_refound([*now.get("items", []), *now.get("loose", [])], [*items, *loose], moved))', "                    pass"),
    ("two namesakes with no date changing places tell a grade again", CN, "                    if len(same) > 1 and marked:", "                    if False:"),
    ("signed in again, the course's line still says to", CN, '{ckey: {**told, "error": ""} for ckey, told in before["follows"].items()}', 'dict(before["follows"])'),
    ("signed in again, nothing is looked for", CN, "        if stored and again:  # and what they missed", "        if False:  # and what they missed"),
    ("only the folders of the newest lectures watched are offered", PN, '    for one in _watched(reach, WATCHED_PAGES):\n        if one.get("group"):', '    for one in listed(way, reach):\n        if one.get("group"):'),
    ("the line under the question box names the first agent whatever it is at", CW, "from(store.answererFor(space.id, item, way) || who[0])", "from(who[0])"),
    ("a refused question leaves what it gave to read", ST, "        if (tie) tie.resources = tie.resources.filter((id) => !given.includes(id));\n", ""),
    ("namesakes on other days share what was added", ST, "      && (!about.day || !dayOfThing(thing) || about.day === dayOfThing(thing))));", "      ));"),
    ("the day a thing was due is not kept with what is added", ST, ': dayOfThing(thing) ? { day: dayOfThing(thing) } : {}) });', ': {}) });'),
    ("a name is known by its capitals and spacing only", ST, "      if (/[\\p{L}\\p{N}\\p{M}]/u.test(ch)) {", "      if (/\\S/u.test(ch)) {"),
    ("digits either side of punctuation run together", ST, '        if (gap && /\\p{Nd}$/u.test(out) && /\\p{Nd}/u.test(ch)) out += ".";\n', ""),
    ("a thing sorted Other is counted as work to hand in", DJ, "!isEvent(item) && !isExam(item) && !isOther(item) && !settled(item)).length;", "!isEvent(item) && !isExam(item) && !settled(item)).length;"),
    ("an other thing is no longer to do", DJ, "out.todo = out.overdue.length + out.toHand + out.exams + out.others;", "out.todo = out.overdue.length + out.toHand + out.exams;"),
    ("an other thing is named among the work to hand in", DJ, "const coming = unsettled.filter((item) => !isExam(item) && !isOther(item));", "const coming = unsettled.filter((item) => !isExam(item));"),
    ("other things are not said under the tiles", DJ, 'all.others ? count(all.others, "other thing", "other things") : "", all.events ?', 'all.events ?'),
    ("a grade is said again when its row's id changes", CJ, "const known = (one) => [one.id, ...(one.merged || []), `${one.title}@${one.posted}`];", "const known = (one) => [one.id];"),
    ("a grade on a row of two places is opened at the place that knows of none", CJ, "(item.graded_at && (item.links || []).find((one) => one.source === item.graded_at)) || { source: item.source, link: item.link || \"\" }", "{ source: item.source, link: item.link || \"\" }"),
    ("Home's way to every assignment keeps the last filter", CJ, '() => { window.noir.coursework.show("all"); app().go("coursework"); }));', '() => app().go("coursework")));'),
    ("the other place of a row has no button on the page", CW, "const opens = [item.link ? { source: item.source, link: item.link } : null, ...(item.links || [])].filter(Boolean);", "const opens = [item.link ? { source: item.source, link: item.link } : null].filter(Boolean);"),
    ("the no-score word is on every place's button", CW, 'one.source === gradedAt ? "Look at it there', 'item.graded ? "Look at it there'),
    ("a row of two places on Home opens only at its own place", CJ, "const way = item.link ? { source: item.source, link: item.link } : (item.links || [])[0] || null;", "const way = item.link ? { source: item.source, link: item.link } : null;"),
    ("folders are ticked by any letters shared", CW, "const picked = new Map(groups.map((group) => [group.id, Boolean(key) && named(group.name)]));",
     "const picked = new Map(groups.map((group) => [group.id, Boolean(key) && (store.courseKey(group.name).includes(key) || key.includes(store.courseKey(group.name)))]));"),
    ("the watched lectures are asked for page after page without end", PN, "        if not fresh:\n            break\n    return found", "    return found"),
]

copy = Path(tempfile.mkdtemp(prefix="noir-planted-"))
for name in ("concierge", "tests"):
    shutil.copytree(ROOT / name, copy / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
for name in ("pyproject.toml", "pytest.ini", "conftest.py"):
    if (ROOT / name).exists():
        shutil.copy2(ROOT / name, copy / name)
env = dict(os.environ, LOCALAPPDATA=tempfile.mkdtemp(prefix="noir-planted-data-"), PYTHONIOENCODING="utf-8", PYTHONPATH=str(copy))
span = next((word[1:].split("-") for word in sys.argv[1:] if word.startswith("@")), ["0"])
start, end = int(span[0]), int(span[1]) if len(span) > 1 else len(FAULTS)
only = [word for word in sys.argv[1:] if not word.startswith("@")]
missed, caught, absent = [], 0, []


def run() -> bool:
    done = subprocess.run([sys.executable, "-m", "pytest", *TESTS, "-q", "-x", "-p", "no:cacheprovider"], cwd=copy, env=env, capture_output=True, text=True, encoding="utf-8", timeout=900)
    return done.returncode == 0


if not only and not start:
    assert run(), "the tests must pass in the copy before anything is planted"
    print("the tests pass in the copy with nothing planted", flush=True)
for at, (what, name, old, new) in enumerate(FAULTS):
    if not start <= at < end or (only and not any(word in what for word in only)):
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
print(f"\n{caught} of {caught + len(missed)} caught; missed: {missed or 'none'}; not planted: {absent or 'none'}")
