"""Faults planted one at a time in what was built on 23 December 2026 for the user's four problems: which term a course is
of and which is now, a course's whole work beside what is due, what is an exam, a grade summed from the scores a site
shows, a syllabus's own shares, the helper's courses that are over, and the pages that show all of it. Each is run against
the tests of those. A fault no test catches is a gap in the tests.

    python evals/school/terms/planted_faults.py [log]        # from the repository's top; prints what was caught

Every file is put back as it was whatever happens, and checked to be."""
import hashlib, io, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
WEB = "concierge/ui/workspace/web/"
HELPER = "concierge/browser/extension/background.js"
TERMS = "concierge/connections/terms.py"
GRADING = "concierge/connections/grading.py"
SORTS = "concierge/connections/sorts.py"
WHOLE = "concierge/connections/canvas_whole.py"
GRADESCOPE = "concierge/connections/gradescope.py"
ALL = "concierge/connections/__init__.py"
FAULTS = [
    # ---- which term a course is of, and which is now
    ("autumn and fall are two terms", TERMS, '"autumn": ("fall", 0.7, 8), "aut": ("fall", 0.7, 8), "au": ("fall", 0.7, 8),', '"autumn": ("autumn", 0.7, 8), "aut": ("autumn", 0.7, 8), "au": ("autumn", 0.7, 8),'),
    ("a year of two digits is not read", TERMS, "return SEASONS[found.group(1).lower()], year + 2000 if year < 100 else year", "return SEASONS[found.group(1).lower()], year"),
    ("a year before its season is not read", TERMS, "    found = YEAR_SEASON.search(name)\n    if found:", "    found = None\n    if found:"),
    ("a numbered semester is not read", TERMS, "    found = SEMESTER.search(name)\n    if found:", "    found = None\n    if found:"),
    ("between two terms the one to come is now", TERMS, "for among, pick in ((going, max), (begun, max), (placed, min)):", "for among, pick in ((going, max), (placed, max), (placed, min)):"),
    ("the term in progress is not preferred", TERMS, "for among, pick in ((going, max), (begun, max), (placed, min)):", "for among, pick in ((begun, max), (placed, min)):"),
    ("with nothing begun the last to come is now", TERMS, "for among, pick in ((going, max), (begun, max), (placed, min)):", "for among, pick in ((going, max), (begun, max), (placed, max)):"),
    ("the term that is now can be past", TERMS, '    if not current or term["key"] == current:\n        return False', "    if not current:\n        return False"),
    ("a term whose dates are over is past only by its place", TERMS, "    if end:\n        return end < now\n", ""),
    ("a term still to begin is past", TERMS, "    if start and start > now:\n        return False\n", ""),
    ("a term nothing can place is past", TERMS, "return mine is not None and theirs is not None and mine < theirs", "return mine is None or (theirs is not None and mine < theirs)"),
    ("an older term told by name alone is not past", TERMS, "return mine is not None and theirs is not None and mine < theirs", "return False"),
    ("a name-only term has begun whenever its year has", TERMS, "return bool(said) and (said[1], said[0][2]) <= (now.year, now.month)", "return bool(said) and said[1] <= now.year"),
    ("two places' dates for a term are not put together", TERMS, '            if term["end"] and (not kept["end"] or term["end"] > kept["end"]):\n                kept["end"] = term["end"]\n', ""),
    ("dates that can't be a term's are kept", TERMS, "    if first and last and last < first:\n        first, last = None, None  # dates that can't be a term's are no dates\n", ""),
    ("terms are listed oldest first", TERMS, "-(placed[row[\"key\"]] or 0), row[\"name\"]))", "(placed[row[\"key\"]] or 0), row[\"name\"]))"),
    # ---- a grade from the scores a site shows
    ("an excused score counts", GRADING, 'if mine.get("excused") is True or mine.get("workflow_state") != "graded" or', 'if mine.get("workflow_state") != "graded" or'),
    ("a score not yet graded counts", GRADING, 'if mine.get("excused") is True or mine.get("workflow_state") != "graded" or', 'if mine.get("excused") is True or'),
    ("work left out of the grade counts", GRADING, 'or one.get("omit") is True or one.get("grading_type") == "not_graded":', 'or one.get("grading_type") == "not_graded":'),
    ("work that is not graded counts", GRADING, 'or one.get("omit") is True or one.get("grading_type") == "not_graded":', 'or one.get("omit") is True:'),
    ("the lowest is not dropped", GRADING, 'for name, lowest in (("drop_lowest", True), ("drop_highest", False)):', 'for name, lowest in (("drop_highest", False),):'),
    ("the highest is not dropped", GRADING, 'for name, lowest in (("drop_lowest", True), ("drop_highest", False)):', 'for name, lowest in (("drop_lowest", True),):'),
    ("the last score left is dropped", GRADING, "            if len(rows) <= 1 or not free:", "            if not free:"),
    ("a score the rule keeps is dropped", GRADING, "free = [row for row in rows if row[2] not in kept and row[1] > 0]", "free = [row for row in rows if row[1] > 0]"),
    ("the lowest is dropped by points, not by share", GRADING, "share = lambda row: row[0] / row[1] if row[1] > 0 else float(\"inf\")  # noqa: E731", "share = lambda row: row[0]  # noqa: E731"),
    ("weights are ignored", GRADING, '    if course.get("weighted") is True:\n        weights =', "    if False:\n        weights ="),
    ("every course is weighted", GRADING, '    if course.get("weighted") is True:\n        weights =', "    if True:\n        weights ="),
    ("a part with nothing graded takes its share", GRADING, "weights = sum(weight for _, _, weight in parts if weight > 0)", "weights = 100.0"),
    ("a sum of nothing is a score", GRADING, "    if not parts:\n        return None\n", "    if not parts:\n        return {\"score\": \"0.0\", \"graded\": 0}\n"),
    ("how many were graded is not said", GRADING, "            graded += len(rows)\n", ""),
    # ---- a syllabus's own shares
    ("a range or a threshold is a part", GRADING, "if len(found) != 1 or A_RANGE.search(line) or NOT_A_PART.search(line):", "if len(found) != 1 or NOT_A_PART.search(line):"),
    ("a penalty is a part", GRADING, "if len(found) != 1 or A_RANGE.search(line) or NOT_A_PART.search(line):", "if len(found) != 1 or A_RANGE.search(line):"),
    ("a line with two shares is a part", GRADING, "if len(found) != 1 or A_RANGE.search(line) or NOT_A_PART.search(line):", "if not found or A_RANGE.search(line) or NOT_A_PART.search(line):"),
    ("a letter with a share is a part", GRADING, "or A_LETTER.match(label) or not 0 < share <= 100", "or not 0 < share <= 100"),
    ("parts that don't come to a hundred are a breakdown", GRADING, "if abs(total - 100) < 0.51 and upto - first + 1 > max(len(best), 1):", "if upto - first + 1 > max(len(best), 1):"),
    ("parts far apart on the page are one breakdown", GRADING, "            if found[upto][2] - last > 2:  # the parts stand together: a line or two of other words between them at most\n                break\n", ""),
    ("hidden words count in a share", GRADING, 'return ["".join(run.get("t", "") for run in block.get("runs", []) if not run.get("hidden")).strip()]', 'return ["".join(run.get("t", "") for run in block.get("runs", [])).strip()]'),
    ("what a line says in brackets is the part's name", GRADING, '    label = re.sub(r"\\((?:[^()]*)\\)", " ", label)  # what a line adds in brackets ("(lowest dropped)") is not the part\'s name\n', ""),
    ("a file's lines are read as one", GRADING, "lines = [line.strip() for line in text.splitlines()] if isinstance(text, str) else []", "lines = [\" \".join(text.split())] if isinstance(text, str) else []"),
    ("a looser part at the site takes a syllabus part", GRADING, 'if mine and _words(part["name"]) and _words(part["name"]) <= mine]', 'if mine and _words(part["name"]) and _words(part["name"]) & mine]'),
    ("of two parts it could be, the first is taken", GRADING, "return exact[0] if len(exact) == 1 else close[0] if len(close) == 1 else None", "return exact[0] if len(exact) == 1 else close[0] if close else None"),
    ("a plural is another part", GRADING, 'else word[:-1] if word.endswith("s") and len(word) > 3 and not word.endswith("ss") else word for word in words}', "else word for word in words}"),
    # ---- what is an exam
    ("a bubble sheet is work to hand in", SORTS, '    r"\\bbubble(?:[- ]?sheets?)?\\b(?![- ]*sort)|\\bscantron\\b|"\n', '    r"\\bscantron\\b|"\n'),
    ("bubble sort is an exam", SORTS, "(?![- ]*sort)", ""),
    ("a final project is an exam", SORTS, 'r"make[- ]?up|conflict|alternate|\\d{1,2}|[a-d])\\b|"', 'r"make[- ]?up|conflict|alternate|\\d{1,2}|[a-z]+)\\b|"'),
    ("the part of the grade never decides", SORTS, "    if exams_part(group) and not NOT_AN_EXAM.search(name):\n        return EXAM", "    if False:\n        return EXAM"),
    ("work about an exam, in the exams' part, is an exam", SORTS, "    if exams_part(group) and not NOT_AN_EXAM.search(name):", "    if exams_part(group):"),
    ("a part exams share with work is the exams' own", SORTS, ' and not FILLER.sub("", EXAM_WORDS.sub(" ", name))', ""),
    # (The first play planted "a part named for work about exams is the exams' own" and no test caught it: the guard it took out
    # did nothing, since such a name has words left over, and the guard is gone from the code.)
    ("a part of the grade is the exams' own whatever else it holds", SORTS, 'return bool(EXAM_WORDS.search(name)) and not FILLER.sub("", EXAM_WORDS.sub(" ", name))', "return bool(EXAM_WORDS.search(name))"),
    ("nothing handed in is still work to hand in", SORTS, "    return OTHER if nothing else TO_HAND_IN", "    return TO_HAND_IN"),
    ("nothing handed in is always other", SORTS, "    if OTHER_WORDS.search(name):\n        return OTHER\n", "    if OTHER_WORDS.search(name) or nothing:\n        return OTHER\n"),
    # ---- the reading of a course site
    ("a course's own dates never stand in for its term's", WHOLE, 'start = course.get("term_start") or course.get("start")', 'start = course.get("term_start")'),
    ("a course with no term name has a term", WHOLE, 'if isinstance(end, str) else ""} if name else None', 'if isinstance(end, str) else ""}'),
    ("a course that is over shows its running grade", WHOLE, "    if over and (said(_number(mine.get(\"computed_final_score\")))", "    if False and (said(_number(mine.get(\"computed_final_score\")))"),
    ("a course in progress shows its final grade", WHOLE, "    if over and (said(_number(mine.get(\"computed_final_score\")))", "    if (said(_number(mine.get(\"computed_final_score\")))"),
    ("a course that is over is summed", WHOLE, "    if not score and not grade and not over:", "    if not score and not grade:"),
    ("the site's own total gives way to Noir's sum", WHOLE, "    if not score and not grade and not over:", "    if not over:"),
    ("Noir's sum is not said as Noir's", WHOLE, 'line.update(score=summed["score"], sum=True, graded=summed["graded"])', 'line.update(score=summed["score"])'),
    ("a final grade is not said as final", WHOLE, '**({"final": True} if over else {})}', "**({})}"),
    ("a standing says no term", WHOLE, '"term": (term_of(course) or {}).get("name", ""), **(', '"term": "", **('),
    ("an exam taken on paper is work to hand in", WHOLE, 'NOT_HANDED_IN_THERE = NOTHING_OWED | {"on_paper"}', "NOT_HANDED_IN_THERE = NOTHING_OWED"),
    ("one way among several that hands nothing in is nothing", WHOLE, "nothing=bool(types) and set(types) <= NOT_HANDED_IN_THERE)", "nothing=bool(types) and bool(set(types) & NOT_HANDED_IN_THERE))"),
    ("no word on how it is handed in is nothing", WHOLE, "nothing=bool(types) and set(types) <= NOT_HANDED_IN_THERE)", "nothing=set(types) <= NOT_HANDED_IN_THERE)"),
    ("a thing says no part of the grade", WHOLE, "group=_text(group.get(\"name\"), MAX_COURSE), nothing=", "group=\"\", nothing="),
    ("a past course's syllabus file is fetched", WHOLE, "        if course.get(\"skipped\") == PAST:\n            continue\n        shown = markup.without_hidden", "        shown = markup.without_hidden"),
    ("a syllabus file is fetched though its page lists the parts", WHOLE, "        if grading.weights_in(shown):\n            continue\n", ""),
    ("every file a syllabus links to is fetched", WHOLE, "if readable(link)][:SYLLABUS_FILES]:", "if readable(link)]:"),
    ("a syllabus file of a kind Noir can't read is fetched", WHOLE, "for link in [link for link in markup.files_in(shown, site) if readable(link)][:SYLLABUS_FILES]:", "for link in markup.files_in(shown, site)[:SYLLABUS_FILES]:"),
    ("a syllabus file is asked for again", WHOLE, "            if key not in got and key not in {f\"{w['course']}/{w['file']}\" for w in wanted}:", "            if key not in {f\"{w['course']}/{w['file']}\" for w in wanted}:"),
    ("the syllabus's shares take the place of the site's weights", WHOLE, '    if course.get("weighted") is True:\n        return _number(group.get("weight")), ""', '    if False:\n        return _number(group.get("weight")), ""'),
    ("a syllabus's share is not said as the syllabus's", WHOLE, 'return (float(part["weight"]), "syllabus") if part else (None, "")', 'return (float(part["weight"]), "") if part else (None, "")'),
    ("a syllabus file's shares are not read", WHOLE, 'inside = grading.weights_in_text(line.get("_text", "")) if line["state"] == "read" else []', "inside = []"),
    ("a course that is over is not said to be", WHOLE, '**({"past": True, "why": PAST_COURSE} if course.get("skipped") == PAST else {}),', "**({}),"),
    ("a course that hides its total is not said to", WHOLE, '"hides": course.get("hides_total") is True,', '"hides": False,'),
    # ---- Gradescope's check
    ("what Gradescope lists with no date may be work to hand in", GRADESCOPE, 'more={"own": course["id"]}, nothing=True)', 'more={"own": course["id"]})'),
    # ---- the listing
    ("a thing says no term of its course", ALL, "                item[\"term\"] = term_of[item[\"own\"]]", "                pass"),
    ("the places' own terms are not used", ALL, '            told += [term for term in one.get("terms") or [] if isinstance(term, dict)]\n', ""),
    ("a course's term name is not used", ALL, '            told += [{"name": course.get("term")} for course in one.get("courses") or [] if course.get("term")]\n', ""),
    ("a reading's terms are not kept", ALL, '                    now["terms"] = told_terms  # the terms its courses are of, with their dates', "                    pass"),
    ("a term that is over is on this term's lists", ALL, "on = lambda item: not over(item) and (", "on = lambda item: ("),
    ("a past term's things with no date stay on this term's", ALL, "undated = [one for one in loose if not over(one)]", "undated = list(loose)"),
    ("a past term's things with no date are lost", ALL, ' + [one for one in loose if over(one)]', ""),
    ("this term's older work is listed nowhere", ALL, 'rest = [one for one in older if one.get("kind") != "event"]', "rest = [one for one in older if over(one)]"),
    ("an old calendar event is a course's work", ALL, 'rest = [one for one in older if one.get("kind") != "event"]', "rest = list(older)"),
    ("the rest is not said to be the rest", ALL, '            one["rest"] = True\n', '            one["rest"] = False\n'),
    ("a past thing does not say its term", ALL, '                one["past"] = terms.key_of(one["term"])  # the term it is of', '                one["past"] = ""  # the term it is of'),
    ("a tick does not reach a course's older work", ALL, '        for one in [*items, *rest]:\n            if any(ident in self._marks["done"]', '        for one in items:\n            if any(ident in self._marks["done"]'),
    ("the part of the grade and what is handed in don't sort a thing", ALL, 'one.get("group", ""), one.get("nothing") is True)', '"", False)'),
    ("a standing of a past term is not said to be", ALL, '**({"past": terms.key_of(line["term"])} if over(line) else {})}', "**({})}"),
    ("a term with nothing in it is offered", ALL, ' for term in terms.listed(known, now) if in_term.get(term["key"]) or term["current"]]', " for term in terms.listed(known, now)]"),
    ("the term that is now is not offered when it is empty", ALL, 'if in_term.get(term["key"]) or term["current"]]', 'if in_term.get(term["key"])]'),
    ("a term does not say how much it holds", ALL, '"count": in_term.get(term["key"], 0)}', '"count": 0}'),
    ("a thing of a term that is over can be ticked", ALL, "[*due[\"items\"], *due[\"rest\"]] if not one.get(\"past\")}", "[*due[\"items\"], *due[\"rest\"]]}"),
    ("a course's older work can't be ticked", ALL, "[*due[\"items\"], *due[\"rest\"]] if not one.get(\"past\")}", "due[\"items\"]}"),
    # ---- the helper in the browser
    ("the courses that are over are not asked for", HELPER, "const finished = await listed(origin, LISTS.finished());", 'const finished = { how: "ok", rows: [] };'),
    ("the list of finished courses asks for their syllabus", HELPER, "courses?enrollment_state=completed&include[]=term&include[]=total_scores&per_page", "courses?enrollment_state=completed&include[]=term&include[]=total_scores&include[]=syllabus_body&per_page"),
    ("the work of a course long over is asked for", HELPER, "const mine = open.filter((row, index) => whole[index]).slice(0, MOST_COURSES);", "const mine = open.slice(0, MOST_COURSES);"),
    ("a course long over that is still listed is dropped", HELPER, "const over = open.filter((row, index) => !whole[index]);", "const over = [];"),
    ("a past course's syllabus is handed on", HELPER, 'syllabus: skipped ? "" : text(row.syllabus_body, MOST_TEXT),', "syllabus: text(row.syllabus_body, MOST_TEXT),"),
    ("a past course is not said to be", HELPER, "{ ...courseOf(row, \"past\"), groups: [], modules: [], trouble: {} }", "{ ...courseOf(row), groups: [], modules: [], trouble: {} }"),
    ("between two terms nothing is read whole", HELPER, "|| (newest !== null && spans[index].start === newest));", ");"),
    ("every course that has begun is read whole", HELPER, "(newest !== null && spans[index].start === newest)", "(spans[index].start !== null)"),
    ("a course with no dates is taken for over", HELPER, "spans[index].end === null || spans[index].end >= at ||", "spans[index].end >= at ||"),
    ("a finished course already listed is handed on twice", HELPER, " && !known.has(ident(row.id))) { known.add(ident(row.id)); over.push(row); }", ") { over.push(row); }"),
    ("the finished list refused ends the reading as not Canvas", HELPER, '  report.push({ list: "finished", how: finished.how, count: finished.rows.length });', '  if (finished.how !== "ok") return end("not_it");\n  report.push({ list: "finished", how: finished.how, count: finished.rows.length });'),
    ("a check for a person at the finished list is passed by", HELPER, "  if (STOPS.includes(finished.how)) return stops(finished.how, finished.why);\n", ""),
    ("the past courses are not said to have been read", HELPER, "listed: [...mine, ...past].map((row) => ident(row.id))", "listed: mine.map((row) => ident(row.id))"),
    ("a part's drop rules are not handed on", HELPER, "rules: rulesOf(one.rules),", "rules: {},"),
    ("work left out of the grade is not said to be", HELPER, "omit: row.omit_from_final_grade === true,", "omit: false,"),
    ("a course that hides its total is not said to", HELPER, "hides_total: row.hide_final_grades === true,", "hides_total: false,"),
    # ---- the pages
    ("past terms' things stand among this term's", "coursework.js", "...rest.filter((item) => !item.past)];", "...rest];"),
    ("a course's older work is not on the page", "coursework.js", "...(told.due.undated || []), ...rest.filter((item) => !item.past)];", "...(told.due.undated || [])];"),
    ("a past term lists every term's older work", "coursework.js", "if (quarter) return rest.filter((item) => item.past === quarter);", "if (quarter) return rest;"),
    ("a past term's thing is to hand in", "coursework.js", "&& !due.settled(item) && !item.graded && !item.past : item.sort === filter);", "&& !due.settled(item) && !item.graded : item.sort === filter);"),
    ("an exam with its grade posted is to hand in", "coursework.js", '? item.sort === "hand_in" && !due.settled(item)', "? !due.settled(item)"),
    ("older work is drawn as needing the user", "coursework.js", "const overdue = (item, now) => !item.rest && Boolean(item.due)", "const overdue = (item, now) => Boolean(item.due)"),
    ("a grade of a term that is over is news", "coursework.js", "const freshGrade = (item, now) => !item.past && ", "const freshGrade = (item, now) => "),
    ("the chooser is drawn with no past term", "coursework.js", "    if (!past.length) return null;\n    const current = nowTerm(told);", "    const current = nowTerm(told);"),
    ("choosing a past term keeps To hand in", "coursework.js", 'filter = filter === "hand_in" ? "all" : filter; app().render(); } })),', "app().render(); } })),"),
    ("a past course's grade stands under this term", "coursework.js", 'if ((line.past || "") === quarter && key && !by.has(key))', "if (key && !by.has(key))"),
    ("a course with a grade and nothing listed has no head", "coursework.js", 'if ((line.past || "") === quarter && key && !by.has(key)) by.set(key, { name: line.course, items: [], stand: line });', ""),
    ("a past thing asked for stays on this term's list", "coursework.js", "    if (asked && !things(told).some((item) => item.id === chosen)) quarter = asked.past;\n", ""),
    ("a term no longer listed stays chosen", "coursework.js", '    if (quarter && !pastTerms(told).some((term) => term.key === quarter)) quarter = "";\n', ""),
    ("a past thing can be started on", "coursework.js", " || Boolean(item.past);  // nothing of a term that is over is started on", ";  // nothing of a term that is over is started on"),
    ("a Space is offered for a course that is over", "coursework.js", "    if (item.past && !space) return el(", "    if (false && item.past && !space) return el("),
    ("a past course's grade is on Home", "connections.js", "(told.due.standing || []).filter((one) => !one.past).sort(", "(told.due.standing || []).sort("),
    ("a thing of a term that is over can be ticked on the page", "connections.js", "const tickable = (item) => !item.past && Boolean(item.due)", "const tickable = (item) => Boolean(item.due)"),
    ("Noir's sum is not said as Noir's on the page", "connections.js", '(one.sum ? "Noir\\u2019s sum" : one.final ? "final" : "")', '(one.final ? "final" : "")'),
    ("a final grade is not said as final on the page", "connections.js", '(one.sum ? "Noir\\u2019s sum" : one.final ? "final" : "")', '(one.sum ? "Noir\\u2019s sum" : "")'),
    ("the fuller way is offered where the way already gives", "connections.js", "filter((one) => one.state.connected && !one.state.gives)", "filter((one) => one.state.connected)"),
    # (The first play planted "the fuller way is offered to a place already read that way": the guard it took out did nothing, and is gone.)
    ("the fuller way is offered for a place not connected", "connections.js", "filter((one) => one.state.connected && !one.state.gives)", "filter((one) => !one.state.gives)"),
    ("the way a place is already read is offered to it again", "connections.js", "find((way) => way.helper && way.key !== one.state.way)", "find((way) => way.helper)"),
]
TESTS = ["tests/test_terms.py", "tests/test_workspace_reader.py", "tests/test_browser_helper.py", "tests/test_course_reader.py", "tests/test_coursework.py", "tests/test_workspace_coursework.py", "tests/test_workspace_shell.py",
         "tests/test_gradescope_check.py", "tests/test_workspace_due.py", "tests/test_due_together.py", "tests/test_connections.py", "tests/test_workspace_gradescope.py", "tests/test_workspace_school.py"]
if os.environ.get("NOIR_ONLY"):  # only these, by their labels: to plant again the ones a first play missed
    FAULTS = [fault for fault in FAULTS if fault[0] in os.environ["NOIR_ONLY"].split("|")]
env = dict(os.environ, LOCALAPPDATA=os.environ.get("LOCALAPPDATA", ""), PYTHONIOENCODING="utf-8")
place = lambda name: name if "/" in name else WEB + name
names = sorted({place(name) for _, name, _, _ in FAULTS})
kept = {name: io.open(name, encoding="utf-8", newline="").read() for name in names}
digest = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()
caught, missed, bad, lines = 0, [], [], []
try:
    for label, name, old, new in FAULTS:
        name = place(name)
        text = kept[name]
        unix = text.replace("\r\n", "\n")
        if unix.count(old) != 1:
            bad.append((label, unix.count(old)))
            continue
        planted = unix.replace(old, new)
        io.open(name, "w", encoding="utf-8", newline="").write(planted.replace("\n", "\r\n") if "\r\n" in text else planted)
        try:
            done = subprocess.run([sys.executable, "-m", "pytest", *TESTS, "-p", "no:cacheprovider", "-q", "-x"], capture_output=True, text=True, encoding="utf-8", env=env)
        finally:
            io.open(name, "w", encoding="utf-8", newline="").write(text)
        if done.returncode != 0:
            caught += 1
            lines.append(f"caught  {label}")
        else:
            missed.append(label)
            lines.append(f"MISSED  {label}")
        print(lines[-1], flush=True)
finally:
    for name, text in kept.items():
        io.open(name, "w", encoding="utf-8", newline="").write(text)
    same = all(digest(io.open(name, encoding="utf-8", newline="").read()) == digest(text) for name, text in kept.items())
tail = [f"{caught} of {len(FAULTS) - len(bad)} caught", f"missed: {missed}", f"not planted (the line isn't there once): {bad}", f"every file as it was: {same}"]
print("\n".join(tail))
if len(sys.argv) > 1:
    io.open(sys.argv[1], "w", encoding="utf-8").write("\n".join(lines + tail) + "\n")
