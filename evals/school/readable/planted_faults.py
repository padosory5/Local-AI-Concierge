"""Faults planted one at a time in what was built on 25 December 2026: the ways a syllabus lists to work a grade out and the
higher one used, a part's own rule (the lowest dropped, only the best counting), a score the course site already keeps
not added again, a course of a term to come under its own term, a course newly read whole telling no news, and the
Assignments list folded to what is to do. Each is run against the tests of those. A fault no test catches is a gap in the tests.

    python evals/school/readable/planted_faults.py [log]        # from the repository's top; prints what was caught
    NOIR_DRY=1 python evals/school/readable/planted_faults.py   # only whether each line is there once; nothing is changed
    NOIR_ONLY="a label|another" python evals/school/readable/planted_faults.py [log]   # only the faults of those labels

Every file is put back as it was whatever happens, and checked to be."""
import hashlib, io, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
WEB = "concierge/ui/workspace/web/"
ALL = "concierge/connections/__init__.py"
CANVAS = "concierge/connections/canvas.py"
WHOLE = "concierge/connections/canvas_whole.py"
GRADING = "concierge/connections/grading.py"
SHAPE = "concierge/connections/shape.py"
TERMS = "concierge/connections/terms.py"
TESTS = ["tests/test_schemes.py", "tests/test_grades.py", "tests/test_terms.py", "tests/test_course_reader.py", "tests/test_coursework.py", "tests/test_workspace_reader.py", "tests/test_workspace_coursework.py", "tests/test_workspace_drafts.py"]
FAULTS = [
    # ---- reading the ways a syllabus lists
    ("two lists with nothing in common are two ways", GRADING, "            keep = [at for at, parts in enumerate(runs) if at == 0 or any(one & other for one in words(parts) for other in words(runs[0]))]", "            keep = list(range(len(runs)))"),
    ("a list beside two headed schemes is a third", GRADING, "        if len(headed) >= 2:\n            keep = headed", "        if False:\n            keep = headed"),
    ("lists nothing calls ways are taken for ways", GRADING, "    if not higher and not (names and all(names)):\n        return None  #", "    if False:\n        return None  #"),
    ("more ways than Noir weighs are still weighed", GRADING, "    if len(runs) < 2 or len(runs) > MAX_SCHEMES:", "    if len(runs) < 2:"),
    ("the higher is said where no line says so", GRADING, '"rule": "best" if higher else ""}', '"rule": "best"}'),
    ("the higher is never said", GRADING, '"rule": "best" if higher else ""}', '"rule": ""}'),
    ("a scheme's own line is the sentence that the higher counts", GRADING, "min(len(lines), spans[1] + 3) + 1) if at not in taken]", "min(len(lines), spans[1] + 3) + 1)]"),
    ("any line over a list is a scheme's heading", GRADING, "        if line and A_SCHEME.search(line) and len(line) <= MAX_LABEL + 20 and not A_SHARE.search(line):", "        if line and len(line) <= MAX_LABEL + 20 and not A_SHARE.search(line):"),
    ("a column that doesn't come to a hundred is a way", GRADING, "            if all(abs(sum(row[1][column] for row in run) - 100) < 0.51 for column in range(wide)):", "            if any(abs(sum(row[1][column] for row in run) - 100) < 0.51 for column in range(wide)):"),
    ("columns are named whatever the line over them says", GRADING, "names if len(names) == wide else [], {row[2] for row in run}", '[f"Option {at}" for at in range(1, wide + 1)], {row[2] for row in run}'),
    ("the lower of two is taken for the higher", GRADING, 'pick="worst" if which in ("lowest", "lower", "worst") else "best"', 'pick="best"'),
    ("a pick takes one whatever number it says", GRADING, "count=min(_number_said(picked.group(2), picked.group(3)), 20)", "count=1"),
    ("a drop is of one whatever number it says", GRADING, '        extras["drop"] = min(_number_said(*dropped.groups()), 20)', '        extras["drop"] = 1'),
    ("a line that says its lowest is dropped is no part", GRADING, "NOT_A_PART.search(A_DROP.sub(\" \", line))", "NOT_A_PART.search(line)"),
    ("the words of a drop are in the part's name", GRADING, '    label = A_SHARE.sub(" ", A_DROP.sub(" ", line))', '    label = A_SHARE.sub(" ", line)'),
    ("a clicker's name is a pick", GRADING, '    if picked and re.search(r"[^\\W\\d_]", picked.group(4)):', "    if picked:"),
    # ---- the arithmetic
    ("a part that picks counts every score", GRADING, '        if part.get("pick"):\n            kept = sorted(kept, key=share, reverse=part["pick"] == "best")[:part.get("count") or 1]\n', ""),
    ("the best is the worst", GRADING, 'reverse=part["pick"] == "best")', 'reverse=part["pick"] != "best")'),
    ("a pick takes one whatever its count", GRADING, '[:part.get("count") or 1]\n', "[:1]\n"),
    ("a part's drop is applied on top of the site's", GRADING, '        if part.get("drop") and len(kept) == len(mine):', '        if part.get("drop"):'),
    ("a part's own drop is not applied", GRADING, '        if part.get("drop") and len(kept) == len(mine):', "        if False:"),
    ("two parts that pick from the same scores each see only their own", GRADING, "        names = siblings(part, parts)\n", '        names = [part["name"]]\n'),
    ("which scores counted is not said", GRADING, '"kept": [row[2] for row in kept],', '"kept": [],'),
    ("two parts that pick from the same scores are two places to put one", GRADING, '        if part.get("pick") and _base(part) in seen:\n            continue\n', ""),
    ("a part that picks is known by its whole name", GRADING, 'return _words(part["of"] if part.get("pick") and isinstance(part.get("of"), str) else part["name"])', 'return _words(part["name"])'),
    ("a pick that is none is kept with shares", GRADING, '        if one.get("pick") in ("best", "worst") and count(one.get("count")) and isinstance(one.get("of"), str) and _words(one["of"]):', '        if one.get("pick"):'),
    ("a score to many decimals is kept as it came", SHAPE, 'f"{round(float(number), 2):g}" if "." in number else number', 'f"{float(number):g}" if "." in number else number'),
    ("a score to many decimals is no score", SHAPE, 'A_SCORE = re.compile(r"^\\s*(-?\\d{1,6}(?:\\.\\d{1,8})?)\\s*/\\s*(\\d{1,6}(?:\\.\\d{1,8})?)\\s*$")', 'A_SCORE = re.compile(r"^\\s*(-?\\d{1,6}(?:\\.\\d{1,3})?)\\s*/\\s*(\\d{1,6}(?:\\.\\d{1,3})?)\\s*$")'),
    ("the site's own long score is written whole", WHOLE, 'return True, f"{round(score, 2):g} / {round(points, 2):g}" if points else ""', 'return True, f"{score:g} / {points:g}" if points else ""'),
    # ---- the grade
    ("the first way is used though the syllabus says the higher counts", ALL, '        syllabus = (max(several, key=number) if made.get("rule") == "best" else several[0]) if several else None', "        syllabus = several[0] if several else None"),
    ("the higher is used though the syllabus doesn't say so", ALL, '        syllabus = (max(several, key=number) if made.get("rule") == "best" else several[0]) if several else None', "        syllabus = max(several, key=number) if several else None"),
    ("the lower of the ways is the grade", ALL, "(max(several, key=number) if made.get", "(min(several, key=number) if made.get"),
    ("a stray score of a part the site keeps is added", ALL, '                if each["stray"] and each["how"] != grading.BY_YOU and (each["part"] in own or (not each["part"] and full)):', "                if False:"),
    ("a held score the user placed is held again", ALL, 'if each["stray"] and each["how"] != grading.BY_YOU and (', 'if each["stray"] and ('),
    ("a score with no part is asked about though the site keeps every part", ALL, '(each["part"] in own or (not each["part"] and full)):', '(each["part"] in own):'),
    ("a score with no part is held though a part is empty", ALL, "            full = bool(parts) and all(part[\"name\"] in own for part in parts)", "            full = bool(parts)"),
    ("a part is the site's own for a thing it lists with no score", ALL, 'own = {name for each in told if each["part"] and not each["outside"] for name', 'own = {name for each in told if each["part"] for name'),
    ("the score of a thing the site lists is a stray", ALL, '"stray": row["source"] != source and twin is None,', '"stray": row["source"] != source,'),
    ("the syllabus always stands over the site's weights", ALL, '        chosen = max(ways, key=holds) if ways else worked([], "")', '        chosen = ways[-1] if ways else worked([], "")'),
    ("the site's weights always stand over the syllabus", ALL, '        chosen = max(ways, key=holds) if ways else worked([], "")', '        chosen = ways[0] if ways else worked([], "")'),
    ("a score its part's rule left out is said as counted", ALL, '        counted = [each for each in outside if each["part"] and str(each["row"]["id"]) in kept]', '        counted = [each for each in outside if each["part"]]'),
    ("a held score is said as left out of the total", ALL, '        apart = [each for each in outside if not each["part"] and each["how"] not in ("weightless", "held")] if parts else outside', '        apart = [each for each in outside if not each["part"] and each["how"] not in ("weightless",)] if parts else outside'),
    ("a row its part's rule left out is not marked", ALL, '**({"dropped": True} if each["part"] and est and str(each["row"]["id"]) not in kept else {}),', ""),
    ("the ways are not told", ALL, 'for way in several] if by == "syllabus" and len(several) > 1 else []', "for way in several] if False else []"),
    ("the ways are told beside a grade by the site's weights", ALL, 'for way in several] if by == "syllabus" and len(several) > 1 else []', "for way in several] if len(several) > 1 else []"),
    ("the way used is not marked", ALL, '**({"used": True} if way is chosen else {})}', "}"),
    ("the higher is said of a way that is only the first", ALL, '"best": made.get("rule") == "best"} if schemes else {})}', '"best": True} if schemes else {})}'),
    ("held scores are listed as in no part", ALL, '"unplaced": [shown(each) for each in told if not each["part"] and each["how"] not in ("weightless", "held")]', '"unplaced": [shown(each) for each in told if not each["part"] and each["how"] not in ("weightless",)]'),
    ("held scores are not told", ALL, '"held": [shown(each) for each in told if each["how"] == "held"],', '"held": [],'),
    ("held scores count as waiting to be placed", ALL, '        loose = lambda told: sum(1 for each in told if not each["part"] and each["how"] not in ("weightless", "held"))', '        loose = lambda told: sum(1 for each in told if not each["part"] and each["how"] not in ("weightless",))'),
    ("a held score can't be said to be the site's lack", ALL, ', {"rows": (detail or {}).get("held", [])}] for row in group["rows"]}', '] for row in group["rows"]}'),
    # ---- terms, and what is news
    ("a thing of a term to come is not said to be", ALL, "            if coming(one):\n                one[\"coming\"] = terms.key_of(one[\"term\"])", "            if False:\n                one[\"coming\"] = terms.key_of(one[\"term\"])"),
    ("a term in progress is to come", TERMS, " and not is_past(term, current, now, terms) and not _begun(term, now)", " and not is_past(term, current, now, terms)"),
    ("with no term that is now every term is to come", TERMS, '    return bool(current) and term["key"] != current and', '    return term["key"] != current and'),
    ("the term that is now is to come while it has not begun", TERMS, '    return bool(current) and term["key"] != current and', "    return bool(current) and"),
    ("the other place's name for a term comes first", ALL, "        for _, one in sorted(self._state.items(), key=lambda pair: pair[0] in beside):", "        for _, one in self._state.items():"),
    ("a course newly read whole is news", CANVAS, "canvas_whole.courses_of(handed, whole=True)", "canvas_whole.courses_of(handed)"),
    ("a course read by its name alone counts as read whole", WHOLE, 'if course_name(course) and not (whole and course.get("skipped") == PAST)]', "if course_name(course)]"),
    # ---- the Assignments list
    ("what is done is open at first", "coursework.js", 'const shown = at in groupsOpen ? groupsOpen[at] : name === "todo" || filter !== "all" ||', "const shown = at in groupsOpen ? groupsOpen[at] : true ||"),
    ("what is to do is shut at first", "coursework.js", 'groupsOpen[at] : name === "todo" || filter !== "all" ||', 'groupsOpen[at] : filter !== "all" ||'),
    ("a filter leaves what it finds shut", "coursework.js", 'groupsOpen[at] : name === "todo" || filter !== "all" ||', 'groupsOpen[at] : name === "todo" ||'),
    ("the group of the thing chosen stays shut", "coursework.js", ' || (holds && items.some((item) => item.id === chosen));', ";"),
    ("a group's fold is not kept", "coursework.js", "() => { groupsOpen[at] = !shown; app().render(); },", "() => { app().render(); },"),
    ("a course with nothing to do is open at first", "coursework.js", 'filter !== "all" || Boolean(todo.length || holds || group.only));', "true);"),
    ("a course is shut though there is something to do", "coursework.js", "Boolean(todo.length || holds || group.only));", "Boolean(holds || group.only));"),
    ("a course is shut though the thing chosen is in it", "coursework.js", "Boolean(todo.length || holds || group.only));", "Boolean(todo.length || group.only));"),
    ("the only course is shut", "coursework.js", "Boolean(todo.length || holds || group.only));", "Boolean(todo.length || holds));"),
    ("a filter leaves courses shut", "coursework.js", '!folds[key] : filter !== "all" || Boolean(', "!folds[key] : Boolean("),
    ("a course's fold is not kept", "coursework.js", "() => { folds[key] = open; app().render(); }", "() => { app().render(); }"),
    ("a course put away under one filter is put away under all", "coursework.js", "const key = `${quarter}|${filter}|${store.courseKey(group.name)}`;", "const key = `${quarter}|${store.courseKey(group.name)}`;"),
    ("a course's line is about what the filter shows", "coursework.js", "const every = group.all && group.all.length ? group.all : group.items;", "const every = group.items;"),
    ("a course with nothing under it is a line that opens", "coursework.js", "    const name = group.items.length\n      ? fold(", "    const name = true\n      ? fold("),
    ("what is overdue is not said on the course's line", "coursework.js", 'const says = [late.length ? count(late.length, "overdue", "overdue") : "",', 'const says = ["",'),
    ("the course's line is not in the colour of what needs the user", "coursework.js", "courseHead(group, told, stand, name, says, late.length > 0);", "courseHead(group, told, stand, name, says, false);"),
    ("new grades are not said on the course's line", "coursework.js", 'news ? count(news, "new grade", "new grades") : ""].filter(Boolean)', '""].filter(Boolean)'),
    ("what comes next is not said", "coursework.js", "!late.length && !news && next ? `next ", "false ? `next "),
    ("a finished course says nothing to do", "coursework.js", ': over ? "Finished" : every.length ? "Nothing to do" : "",', ': every.length ? "Nothing to do" : "",'),
    ("what was graded is still to do", "coursework.js", '    if (item.graded || due.settled(item)) return "done";', '    if (due.settled(item)) return "done";'),
    ("what was handed in is still to do", "coursework.js", '    if (item.graded || due.settled(item)) return "done";', '    if (item.graded) return "done";'),
    ("a thing with no date is to do", "coursework.js", '    if (!item.due) return "loose";\n', ""),
    ("an exam that was sat is still to do", "coursework.js", '    if (due.passed(item, now) && !due.owed(item)) return "done";', ""),
    ("old work never handed in is to do", "coursework.js", '    return over || item.rest || item.past ? "late" : "todo";', '    return over || item.past ? "late" : "todo";'),
    ("work never handed in for a finished course is to do", "coursework.js", '    return over || item.rest || item.past ? "late" : "todo";', '    return item.rest || item.past ? "late" : "todo";'),
    ("the thing open is the first listed, not the first to do", "coursework.js", '    const at = kept || first.find((item) => groupOf(item, now, overOf(standOf(item)) || Boolean(quarter)) === "todo") || first[0] || null;', "    const at = kept || first[0] || null;"),
    ("a far-off row keeps its hour", "coursework.js", '    const when = shortWhen(item, now).split(",")[0];', "    const when = shortWhen(item, now);"),
    ("a grade just posted is not marked on its row", "coursework.js", 'fresh ? el("span", "cw-new", "New") : null, right),', "null, right),"),
    ("an overdue row is not in the colour of what needs the user", "coursework.js", '    const late = group === "todo" && overdue(item, now);', "    const late = false;"),
    ("old work is in the colour of what needs the user", "coursework.js", '    const late = group === "todo" && overdue(item, now);', "    const late = overdue(item, now);"),
    ("a done row says nothing at its right", "coursework.js", 'group === "done" ? (item.graded ? "Graded" : stood(item, now) || when) : when);', 'group === "done" ? "" : when);'),
    ("a term to come has no heading", "coursework.js", "    const ahead = quarter ? [] : (told.due.terms || []).filter((term) => term.coming && groups.some((group) => group.coming === term.key)).reverse();", "    const ahead = [];"),
    ("a term to come stands before this term's", "coursework.js", "      ...mine.flatMap((group) => courseBlock(group, told, now)),\n      ...ahead.flatMap(", "      ...ahead.flatMap("),
    # ---- a course's page
    ("the first way is said as the higher", "coursework.js", '    const schemes = used ? el("p", "cw-schemes", grade.rule === "best"', '    const schemes = used ? el("p", "cw-schemes", true'),
    ("a tie is said as a list of one number", "coursework.js", "    const alike = used && others.every((one) => one.score === used.score);", "    const alike = false;"),
    ("a score left out by its part's rule is not said to be", "coursework.js", 'row.dropped ? el("span", "cw-score-dropped", "not counted") : null,', "null,"),
    ("held scores are shown without a press", "coursework.js", "    const heldOpen = Boolean(shownHeld[read.name]);", "    const heldOpen = true;"),
    ("held scores are never said", "coursework.js", "    const held = grade.held || [];", "    const held = [];"),
    ("a part's rule is not said on its line", "coursework.js", "from ${names(from)}` : \"\"}${rule(one)}` : \"\")),", "from ${names(from)}` : \"\"}` : \"\")),"),
    ("the higher is said of the first way on Home", "connections.js", "${one.best ? `the higher of its ${one.schemes}` : `the first of its ${one.schemes}`}", "${`the higher of its ${one.schemes}`}"),
    ("which way it is, is not said on Home", "connections.js", 'one.by === "syllabus" ? schemeWord(one) || "the syllabus\'s shares of the grade"', 'one.by === "syllabus" ? "the syllabus\'s shares of the grade"'),
    ("a total is said to leave scores out where the site shows none", "connections.js", "${siteShows(one) ? ` that ${one.name || \"the course site\"}'s own total leaves out` : \"\"}` : \"\"}.", "${` that ${one.name || \"the course site\"}'s own total leaves out`}` : \"\"}."),
]
if os.environ.get("NOIR_ONLY"):
    FAULTS = [one for one in FAULTS if one[0] in os.environ["NOIR_ONLY"].split("|")]
env = dict(os.environ, LOCALAPPDATA=os.environ.get("LOCALAPPDATA", ""), PYTHONIOENCODING="utf-8")
place = lambda name: name if "/" in name else WEB + name
names = sorted({place(name) for _, name, _, _ in FAULTS})
kept = {name: io.open(name, encoding="utf-8", newline="").read() for name in names}
digest = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()
caught, missed, bad, lines = 0, [], [], []
if os.environ.get("NOIR_DRY"):
    for label, name, old, new in FAULTS:
        times = kept[place(name)].replace("\r\n", "\n").count(old)
        if times != 1:
            print(f"{times} times: {label}")
    print(f"{len(FAULTS)} faults looked at; nothing was changed")
    sys.exit(0)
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
