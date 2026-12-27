"""Faults planted one at a time in what was built on 24 December 2026: a course's grade with every place's scores in it,
a thing both places list made one row, which term is now where a school's dates are not the days it is taught, and what
the readers now read of a course (its own menu, its pages, a course that ended lately). Each is run against the tests of
those. A fault no test catches is a gap in the tests.

    python evals/school/grades/planted_faults.py [log]        # from the repository's top; prints what was caught
    NOIR_DRY=1 python evals/school/grades/planted_faults.py   # only whether each line is there once; nothing is changed

Every file is put back as it was whatever happens, and checked to be."""
import hashlib, io, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
WEB = "concierge/ui/workspace/web/"
OWN = "concierge/browser/own.py"
HELPER = "concierge/browser/extension/background.js"
ALL = "concierge/connections/__init__.py"
CANVAS = "concierge/connections/canvas.py"
WHOLE = "concierge/connections/canvas_whole.py"
GRADING = "concierge/connections/grading.py"
TERMS = "concierge/connections/terms.py"
FAULTS = [
    # ---- the arithmetic
    ("quizzes is no quiz", GRADING, '    if len(word) > 5 and word.endswith("zzes"):\n        return word[:-3]\n', ""),
    ("a short form is not the word it stands for", GRADING, "for word in SHORT.get(found, found).split()]", "for word in found.split()]"),
    ("a score out of nothing counts", GRADING, "if found and float(found.group(2)) > 0 else None", "if found else None"),
    ("shares that don't come to a hundred are a breakdown", GRADING, 'return parts if 1 <= len(parts) <= MAX_SHARES and abs(sum(float(one["weight"]) for one in parts) - 100) < 0.51 else []', "return parts if 1 <= len(parts) <= MAX_SHARES else []"),
    ("a part named twice is a breakdown", GRADING, "if not name or name.lower() in seen or not 0 < weight <= 100:", "if not name or not 0 < weight <= 100:"),
    ("the part a thing is in at its place is not looked at", GRADING, "    for name in (group, title):\n        found = part_for(name, parts)", "    for name in (title,):\n        found = part_for(name, parts)"),
    ("a thing named more shortly than its part is in none", GRADING, '    if len(within) == 1:\n        return within[0]["name"], BY_NAME\n', ""),
    ("a midterm may be a quiz", GRADING, '        alike = [part for part in alike if "quiz" not in _words(part["name"])]', "        pass"),
    ("by its sort, the first of two parts is taken", GRADING, 'return (alike[0]["name"], BY_SORT) if len(alike) == 1 and len(parts) > 1 else ("", "")', 'return (alike[0]["name"], BY_SORT) if alike and len(parts) > 1 else ("", "")'),
    ("one part alone takes everything", GRADING, 'return (alike[0]["name"], BY_SORT) if len(alike) == 1 and len(parts) > 1 else ("", "")', 'return (alike[0]["name"], BY_SORT) if len(alike) == 1 else ("", "")'),
    ("a part with no score yet counts as nothing earned", GRADING, "    score = total / weights * 100\n    return {\"score\": f\"{score:.1f}\", \"counted\": counted", "    score = total / sum(float(part[\"weight\"]) for part in parts) * 100\n    return {\"score\": f\"{score:.1f}\", \"counted\": counted"),
    ("a part's own rule is not applied", GRADING, "kept += _dropped(own, (rules or {}).get(group)) if group else own", "kept += own"),
    ("a part's rule drops among another place's scores too", GRADING, '            own = [(row["earned"], row["possible"], str(row["id"])) for row in mine if row.get("group", "") == group]', '            own = [(row["earned"], row["possible"], str(row["id"])) for row in mine]'),
    # ---- which term is now
    ("a term's dates far from its season are believed", TERMS, "        if start and not begins - NEAR_BEFORE <= start.year * 12 + start.month - 1 <= begins + NEAR_AFTER:\n            return None, None\n", ""),
    ("a term's end far from its season is believed", TERMS, "        if not start and not begins <= end.year * 12 + end.month - 1 <= begins + LASTS:\n            return None, None\n", ""),
    ("a term that is no quarter is the one that is now", TERMS, "    for among in (seasonal, placed):", "    for among in (placed,):"),
    ("a term is past by dates that are not believed", TERMS, "    start, end = _dates(term)\n    if end:\n        return end < now", '    start, end = _when(term.get("start")), _when(term.get("end"))\n    if end:\n        return end < now'),
    ("a term opened two months early loses its dates", TERMS, "NEAR_BEFORE, NEAR_AFTER = 3, 5", "NEAR_BEFORE, NEAR_AFTER = 1, 5"),
    # ---- what was read of a course
    ("a course over and read whole shows its running score", WHOLE, 'over = course.get("skipped") == PAST or course.get("over") is True', 'over = course.get("skipped") == PAST'),
    ("the course's pages are not read for the shares", WHOLE, '        for page in _pages(course):\n            inside = grading.weights_in(', '        for page in []:\n            inside = grading.weights_in('),
    ("words a page hides are read as its shares", GRADING, '" ".join(run.get("t", "") for run in cell if not run.get("hidden"))', '" ".join(run.get("t", "") for run in cell)'),
    ("words a line hides are read as its shares", GRADING, 'return ["".join(run.get("t", "") for run in block.get("runs", []) if not run.get("hidden")).strip()]', 'return ["".join(run.get("t", "") for run in block.get("runs", [])).strip()]'),
    ("the front page is not looked at first", WHOLE, 'key=lambda page: (not page["front"], not ABOUT_THE_GRADE.search(page["title"])))', 'key=lambda page: (not ABOUT_THE_GRADE.search(page["title"]),))'),
    ("a page named for the syllabus is not before the others", WHOLE, 'key=lambda page: (not page["front"], not ABOUT_THE_GRADE.search(page["title"])))', 'key=lambda page: (not page["front"],))'),
    ("work left out of the grade is not said to be", WHOLE, 'return one.get("omit") is True or one.get("grading_type") == "not_graded" or _handed_in(one).get("excused") is True', "return False"),
    ("a course whose work was never read is in the make-up", WHOLE, "        if course.get(\"skipped\") == PAST or not course_name(course):\n            continue\n        shares, where, _ = _breakdown(course, base, got)", "        if not course_name(course):\n            continue\n        shares, where, _ = _breakdown(course, base, got)"),
    ("a menu line the student is not shown is listed", WHOLE, 'and tab.get("hidden") is not True][:60]', "][:60]"),
    ("work on paper is said to be handed in at the site", WHOLE, '("nothing", "") if types and set(types) <= NOT_HANDED_IN_THERE else ("site", "")', '("site", "")'),
    ("a course over is not said as over on its sheet", WHOLE, '**({"over": True} if course.get("over") is True else {}),', ""),
    ("the work a rule never drops is kept by another name", WHOLE, 'kept = [f"{KEY}:assignment:{_id(ident)}" for ident in rules.get("never_drop") if _id(ident)]', 'kept = [_id(ident) for ident in rules.get("never_drop") if _id(ident)]'),
    ("a link on a course's own page is no site it uses", WHOLE, "    for page in _pages(course):  # a link on one of the course's own pages", "    for page in []:  # a link on one of the course's own pages"),
    ("how the grade is made up is not handed over with a reading", CANVAS, ', "makeup": canvas_whole.makeup(handed, (reach.handed or (None, {}))[1])}', "}"),
    # ---- kept, and a file changed by hand
    ("the make-up is not kept at a read", ALL, '                if made is not None:\n                    now["makeup"] = made', "                if False:\n                    pass"),
    ("a file's make-up is taken as it is", ALL, '                if "makeup" in one:\n                    one["makeup"] = makeup_lines(one["makeup"])\n', ""),
    ("shares in a file changed by hand are taken", ALL, "if isinstance(course, str) and grading.shares_of(parts)}", "if isinstance(course, str)}"),
    ("a placed score in a file may be anything", ALL, "if isinstance(ident, str) and isinstance(part, str) and part}", "if isinstance(ident, str)}"),
    ("a place's placed scores stay when it goes", ALL, '            self._marks["placed"] = {ident: part for ident, part in self._marks["placed"].items() if not ident.startswith(f"{key}:")}\n', ""),
    ("the new choices are written with nothing chosen", ALL, 'if name not in ("sorts", "whole", "shares", "placed") or value}', 'if name not in ("sorts", "whole") or value}'),
    # ---- which course is which
    ("a course with nothing dated is not named", ALL, 'for item in [*one.get("items", []), *one.get("loose", []), *standing_lines(one.get("standing"))]:', 'for item in one.get("items", []):'),
    ("two sections are guessed between", ALL, "same = sections[0] if len(sections) == 1 else None", "same = sections[0] if sections else None"),
    ("a section is not looked for", ALL, '                sections = [told for told in named.values() if _section_of(told[0], course["name"])]', "                sections = []"),
    ("a name with no number is a course with one", ALL, 'return len(words) > 1 and bool(re.search(r"\\d", short)) and bool(A_SECTION.fullmatch(words[-1]))', "return len(words) > 1 and bool(A_SECTION.fullmatch(words[-1]))"),
    ("any last word is a section", ALL, 'and bool(A_SECTION.fullmatch(words[-1])) and course_key(" ".join(words[:-1])) == course_key(short)', 'and course_key(" ".join(words[:-1])) == course_key(short)'),
    # ---- a thing both places list, on the lists
    ("an undated thing takes no date from its other half", ALL, '    if one.get("due") and (not match.get("due") or _by(one) < _by(match)):', '    if one.get("due") and match.get("due") and _by(one) < _by(match):'),
    ("which place the score is from is not said", ALL, 'match["score"], match["score_at"] = one["score"], one["source"]', 'match["score"] = one["score"]'),
    ("two places' differing scores are not said on the row", ALL, '        elif one.get("score") and not _same_score(one["score"], match["score"]):', "        elif False:"),
    ("the same score written two ways is said to differ", ALL, "    return bool(mine and theirs) and abs(mine[0] / mine[1] - theirs[0] / theirs[1]) < 0.001 if mine and theirs else one == other", "    return one == other"),
    ("things of two terms are made one", ALL, '    return not one.get("term") or not other.get("term") or terms.key_of(one["term"]) == terms.key_of(other["term"])', "    return True"),
    ("two of a name are made one with no date to go by", ALL, 'if match is None and len(found) == 1 and mates[(one["source"], key(one))] == 1 and not (one.get("due") and found[0].get("due")):', 'if match is None and found and not (one.get("due") and found[0].get("due")):'),
    ("two dated things of a name on other days are made one", ALL, 'and mates[(one["source"], key(one))] == 1 and not (one.get("due") and found[0].get("due")):', 'and mates[(one["source"], key(one))] == 1:'),
    ("the row both make stays among the older work", ALL, '        to = ("items" if on(match) else "older") if match.get("due") else "loose"', "        to = at"),
    ("nothing is put together across the lists", ALL, '        _across({"items": items, "older": older, "loose": loose}, pasted, names, on)', "        pass"),
    # ---- the grade
    ("a thing both places list counts twice in the grade", ALL, '            if twin is not None and twin.get("graded") and grading.points_of(twin.get("score")):', "            if False:"),
    ("the other place's differing score is not said in the grade", ALL, '                if not _same_score(row["score"], twin["score"]):\n                    others[twin["id"]]', '                if False:\n                    others[twin["id"]]'),
    ("the part the site keeps a thing in is not used for the other place's score", ALL, 'if row["source"] == source else twin.get("group", "") if twin is not None else ""})', 'if row["source"] == source else ""})'),
    ("work the site leaves out of the grade counts", ALL, "            if points is None or any(ident in out for ident in ids):", "            if points is None:"),
    ("work the site leaves out counts by the other place's score", ALL, '            if twin is not None:\n                ids += [twin["id"], *twin.get("merged", [])]\n', ""),
    ("another term's scores count", ALL, 'mine = [row for row in rows if row.get("kind") != "event" and course_key(row.get("course", "")) == key and _same_term(row, line)]', 'mine = [row for row in rows if row.get("kind") != "event" and course_key(row.get("course", "")) == key]'),
    ("another term's scores are said as ones that can't be checked", ALL, 'and course_key(row.get("course", "")) == key and _same_term(row, line)]\n            return {"line": {"unchecked"', 'and course_key(row.get("course", "")) == key]\n            return {"line": {"unchecked"'),
    ("another course's scores count", ALL, 'mine = [row for row in rows if row.get("kind") != "event" and course_key(row.get("course", "")) == key and _same_term(row, line)]', 'mine = [row for row in rows if row.get("kind") != "event" and _same_term(row, line)]'),
    ("with two of a name at a place one is taken for the other place's", ALL, 'if row["source"] != source and named[(row["source"], _same_name(row["title"]))] == 1 and named[(source, _same_name(row["title"]))] == 1 else None', 'if row["source"] != source else None'),
    ("the user's own shares do not come first", ALL, "ways = [(said, grading.BY_YOU)] if said else sorted(", "ways = sorted("),
    ("the site's weights are used whatever they leave in no part", ALL, "key=lambda way: loose(put(*way)))", "key=lambda way: 0)"),
    ("a score in a part the site gives no weight is said to be in no part", ALL, 'else ("", "weightless")', 'else ("", "")'),
    ("a score the user placed is not where they put it", ALL, "                if chosen:\n                    part, how = chosen, grading.BY_YOU", "                if False:\n                    part, how = chosen, grading.BY_YOU"),
    ("a part the course has not is taken from an old choice", ALL, 'if self._marks["placed"].get(ident) in known), "")', 'if self._marks["placed"].get(ident)), "")'),
    ("an estimate is said where every score is the site's own", ALL, "        if est and (by == grading.BY_YOU or counted):", "        if est:"),
    ("the user's own shares work nothing out", ALL, "        if est and (by == grading.BY_YOU or counted):", "        if est and counted:"),
    ("nothing is said of what the site's total leaves out", ALL, '        elif outside:\n            gains = {"leaves_out"', '        elif False:\n            gains = {"leaves_out"'),
    ("an estimate keeps the site's letter", ALL, 'gains = {"score": est["score"], "grade": "", "estimate": True', 'gains = {"score": est["score"], "estimate": True'),
    ("the site's own number is not kept beside the estimate", ALL, '"site_score": "" if line.get("sum") else line.get("score", ""), "site_grade": "" if line.get("sum") else line.get("grade", "")', '"site_score": "", "site_grade": ""'),
    ("Noir's own sum is said as the site's number", ALL, '"site_score": "" if line.get("sum") else line.get("score", "")', '"site_score": line.get("score", "")'),
    ("the sum's word stays on an estimate", ALL, '                    line.pop("sum", None), line.pop("graded", None)  # the estimate takes', "                    pass  # the estimate takes"),
    ("a part's scores are in no order", ALL, 'told = sorted(put(parts, by), key=lambda each: (not each["row"].get("due"), each["row"].get("due") or "", each["row"]["title"]))', "told = put(parts, by)"),
    ("a past course's estimate is not worked out", ALL, "            told = self._grade(line, [*items, *undated, *rest], names)  # a course of a term", '            told = self._grade(line, [*items, *undated, *rest], names) if not line.get("past") else None  # a course of a term'),
    ("the detail of a grade is not kept for the course's page", ALL, '                self._detail[(line["source"], course_key(line["course"]))] = told["detail"]', "                pass"),
    ("nothing is said of scores that can't be checked against a total", ALL, '"detail": None} if held else None', '"detail": None} if False else None'),
    ("a score with no grade posted is counted as one that can't be checked", ALL, 'and row.get("graded") and grading.points_of(row.get("score"))\n                    and course_key', 'and course_key'),
    ("another course's scores are said as this one's", ALL, 'and course_key(row.get("course", "")) == key and _same_term(row, line)]\n            return {"line": {"unchecked"', 'and _same_term(row, line)]\n            return {"line": {"unchecked"'),
    ("scores that can't be checked are not said on Home", "connections.js", ': one.unchecked ? `${one.final ? "final \\u00b7 " : ""}${count(one.unchecked, "score", "scores")} elsewhere` : one.final ? "final" : "");', ': one.final ? "final" : "");'),
    # ---- the user's own word
    ("shares that don't come to a hundred are kept as none", ALL, '            if parts and not said:\n                return {"ok": False, "why": NOT_A_BREAKDOWN, "listing": self.listing()}\n', ""),
    ("shares are kept for a place that is not connected", ALL, "            if not key or str(source) not in self._state:", "            if not key:"),
    ("a score is placed in a part the course has not", ALL, '            if part and part not in detail["choices"]:\n                return {"ok": False, "why": NOT_A_PART, "listing": self.listing()}\n', ""),
    ("a score nobody lists is placed", ALL, "            if not detail or ident not in rows:", "            if not detail:"),
    ("taking a placed score back keeps it", ALL, '            self._marks["placed"].pop(ident, None)\n            if part:', "            if part:"),
    ("taking the shares back keeps them", ALL, '            self._marks["shares"].pop(key, None)\n            if said:', "            if said:"),
    # ---- the course's page, on the app's side
    ("the course's page has no grade", ALL, '            told["grade"] = self._detail.get((found[0].key, course_key(told["name"])))', '            told["grade"] = None'),
    ("the course's page keeps the site's own number as the standing", ALL, 'and course_key(line["course"]) == course_key(told["name"])), told.get("standing"))', 'and False), told.get("standing"))'),
    ("a menu line is no place Noir knows", ALL, "(place.name.lower() in words or place.key in words)), None)", "False), None)"),
    ("a place is said to be connected whether it is or not", ALL, '"connected": known.key in self._state,', '"connected": True,'),
    ("the course site's own sections are said to be places", ALL, '                if known and (line.get("outside") or line.get("host")):', "                if known:"),
    # ---- the readers
    ("a course's own menu is not asked for (Noir's own browser)", OWN, '        if tabs["how"] == "ok":\n            course["tabs"] = _tabs(tabs["rows"])', '        if False:\n            course["tabs"] = _tabs(tabs["rows"])'),
    ("a course's own pages are not kept (Noir's own browser)", OWN, '        if pages["how"] == "ok":\n            course["pages"] = _wiki(pages["rows"])', '        if False:\n            course["pages"] = _wiki(pages["rows"])'),
    ("a stop at a course's menu goes on (Noir's own browser)", OWN, '        if tabs["how"] in STOPS:\n            return tabs["how"], tabs["why"]\n', ""),
    ("a stop at a course's pages goes on (Noir's own browser)", OWN, '        if pages["how"] in STOPS:\n            return pages["how"], pages["why"]\n', ""),
    ("a course that ended lately is not read whole (Noir's own browser)", OWN, "        return end is not None and at - LATELY_MS <= end < at", "        return False"),
    ("a course long over is read whole (Noir's own browser)", OWN, "        return end is not None and at - LATELY_MS <= end < at", "        return end is not None and end < at"),
    ("a course read whole from the finished list is not said as over (Noir's own browser)", OWN, '            **({"over": True} if over else {})}', "            }"),
    ("a hidden menu line is not said as hidden (Noir's own browser)", OWN, '"hidden": one.get("hidden") is True}', '"hidden": False}'),
    ("the front page is not first (Noir's own browser)", OWN, '    for one in [*[one for one in pages if one.get("front_page") is True], *[one for one in pages if one.get("front_page") is not True]][:MOST_WIKI]:', "    for one in pages[:MOST_WIKI]:"),
    ("a course restricted by its dates is read though it ended lately (Noir's own browser)", OWN, '            if lately(row) and not row.get("access_restricted_by_date"):', "            if lately(row):"),
    ("a course's own menu is not kept (the helper)", HELPER, 'if (tabs.how === "ok") course.tabs = tabsOf(tabs.rows); else course.trouble.tabs = tabs.how;', 'if (false) course.tabs = tabsOf(tabs.rows); else course.trouble.tabs = tabs.how;'),
    ("a course's own pages are not kept (the helper)", HELPER, 'if (pages.how === "ok") course.pages = wikiOf(pages.rows); else course.trouble.pages = pages.how;', 'if (false) course.pages = wikiOf(pages.rows); else course.trouble.pages = pages.how;'),
    ("a stop at a course's menu goes on (the helper)", HELPER, "    if (STOPS.includes(tabs.how)) return stops(tabs.how, tabs.why);\n", ""),
    ("a stop at a course's pages goes on (the helper)", HELPER, "    if (STOPS.includes(pages.how)) return stops(pages.how, pages.why);\n", ""),
    ("a course restricted by its dates is read though it ended lately (the helper)", HELPER, "    if (lately(row) && !row.access_restricted_by_date) mine.push([row, true]); else over.push(row);", "    if (lately(row)) mine.push([row, true]); else over.push(row);"),
    ("a course that ended lately is not read whole (the helper)", HELPER, "return end !== null && end < at && end >= at - LATELY_MS; };", "return false; };"),
    ("a course long over is read whole (the helper)", HELPER, "return end !== null && end < at && end >= at - LATELY_MS; };", "return end !== null && end < at; };"),
    ("a hidden menu line is not said as hidden (the helper)", HELPER, "hidden: one.hidden === true }));", "hidden: false }));"),
    ("the front page is not first (the helper)", HELPER, "return [...pages.filter((one) => one.front_page === true), ...pages.filter((one) => one.front_page !== true)].slice(0, MOST_WIKI).map((one) => {", "return pages.slice(0, MOST_WIKI).map((one) => {"),
    ("the finished courses are asked for with no syllabus (the helper)", HELPER, "  finished: () => `/api/v1/courses?enrollment_state=completed&include[]=term&include[]=total_scores&include[]=syllabus_body&per_page=${PER_PAGE}`,", "  finished: () => `/api/v1/courses?enrollment_state=completed&include[]=term&include[]=total_scores&per_page=${PER_PAGE}`,"),
    # ---- the pages
    ("an estimate is not said as Noir's on Home", "connections.js", '(one.estimate ? "Noir\\u2019s estimate" : one.sum ?', "(one.sum ?"),
    ("a total that leaves scores out is not said to", "connections.js", ': one.leaves_out ? `leaves out ${count(one.leaves_out, "score", "scores")}` : one.unchecked ?', ': one.unchecked ?'),
    ("what a total leaves out is not in the colour of what needs the user", "connections.js", 'el("i", one.leaves_out ? "need" : "", standWord(one))', 'el("i", "", standWord(one))'),
    ("the line of a grade Noir worked out opens nothing", "connections.js", "const row = one.estimate || one.leaves_out ? button(", "const row = one.leaves_out ? button("),
    ("every course's line is a button", "connections.js", "const row = one.estimate || one.leaves_out ? button(", "const row = true ? button("),
    ("the site's own number is not said beside the estimate", "connections.js", "${siteShows(one) ? ` ${one.name || \"The course site\"} shows ${siteShows(one)}.` : \"\"}", ""),
    ("Home has no word of what an estimate is", "connections.js", 'at.stands.some((one) => one.estimate) ? el("p", "side-fine", "Noir\\u2019s estimate:', 'false ? el("p", "side-fine", "Noir\\u2019s estimate:'),
    ("a score is moved under no id", "coursework.js", "if (pick.value) said(api().place_score(source, read.name, row.id, pick.value));", 'if (pick.value) said(api().place_score(source, read.name, "", pick.value));'),
    ("by its name again hands over a part", "coursework.js", 'said(api().place_score(source, read.name, row.id, "")), "Take your word back', 'said(api().place_score(source, read.name, row.id, row.title)), "Take your word back'),
    ("an empty row of the sheet is handed over", "coursework.js", "rows.filter((row) => row.name.trim() || row.weight).map((row) =>", "rows.map((row) =>"),
    ("a share is handed over as it was typed", "coursework.js", "weight: Number(row.weight) }))))) },", "weight: row.weight }))))) },"),
    ("a share keeps what is no number", "coursework.js", 'row.weight = share.value.replace(/[^0-9.]/g, ""); tally();', "row.weight = share.value; tally();"),
    ("the sheet's total is not said as it is typed", "coursework.js", 'row.weight = share.value.replace(/[^0-9.]/g, ""); tally();', 'row.weight = share.value.replace(/[^0-9.]/g, "");'),
    ("the site's own scores are listed under each part", "coursework.js", "...one.rows.filter((row) => row.outside || row.how === \"you\" || row.other).map((row) => line(row, true)));", "...one.rows.map((row) => line(row, true)));"),
    ("with no parts every score is listed with nowhere to go", "coursework.js", "const loose = grade.unplaced.length && grade.parts.length ?", "const loose = grade.unplaced.length ?"),
    ("shares the app's side refuses close the sheet", "coursework.js", "    return Boolean(done && done.ok);\n  }\n\n  function sharesSheet(read) {", "    return true;\n  }\n\n  function sharesSheet(read) {"),
    ("a refusal is not said", "coursework.js", "    if (done && !done.ok && done.why) toast(done.why);\n    for (const key of Object.keys(sheets))", "    for (const key of Object.keys(sheets))"),
    ("the course is not read again after the user's word", "coursework.js", '    for (const key of Object.keys(sheets)) sheets[key].mark = "";\n', ""),
    ("Home does not hear of the user's word", "coursework.js", "    if (done && done.listing) places().heard(done.listing);  // the listing changed", "    // the listing changed"),
    ("the estimate's words are not on the course's page", "coursework.js", "      estimated, leftOut,\n", "      leftOut,\n"),
    ("what the site's total leaves out is not on the course's page", "coursework.js", "      estimated, leftOut,\n", "      estimated,\n"),
    ("their own shares can't be taken back", "coursework.js", "...(grade.yours ? [{ label: \"Use the course's own again\"", "...(false ? [{ label: \"Use the course's own again\""),
    ("a place that is not connected has no way to Connections", "coursework.js", 'one.place && !one.place.connected ? button("btn small", "Open Connections"', 'false ? button("btn small", "Open Connections"'),
    ("the syllabus's own list is not said beside other shares", "coursework.js", 'const listed = grade.parts.length && grade.by !== "syllabus" && grade.syllabus.length', "const listed = false"),
    ("the site's own parts are drawn twice", "coursework.js", "        ...(parted ? [] : [weights.length ?", "        ...(false ? [] : [weights.length ?"),
    ("a part with no score yet says a score", "coursework.js", 'el("b", "cw-gpart-score", one.score ? `${one.score}%` : "no score yet")', 'el("b", "cw-gpart-score", `${one.score}%`)'),
    ("a mover is offered with nowhere to move to", "coursework.js", '      !placed || row.outside ? move(row, placed) : null);', "      move(row, placed));"),
]
TESTS = ["tests/test_grades.py", "tests/test_terms.py", "tests/test_course_reader.py", "tests/test_workspace_reader.py", "tests/test_browser_helper.py", "tests/test_own_browser.py", "tests/test_due_together.py",
         "tests/test_coursework.py", "tests/test_connections.py", "tests/test_workspace_coursework.py", "tests/test_workspace_due.py", "tests/test_workspace_gradescope.py", "tests/test_workspace_shell.py", "tests/test_gradescope_check.py"]
if os.environ.get("NOIR_ONLY"):  # only these, by their labels: to plant again the ones a first play missed
    FAULTS = [fault for fault in FAULTS if fault[0] in os.environ["NOIR_ONLY"].split("|")]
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
