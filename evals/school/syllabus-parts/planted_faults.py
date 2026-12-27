"""Faults planted one at a time in what a thing is called by its course's syllabus, and in a syllabus that is a file (26 December 2026). A
fault no test catches is a gap in the tests.

    python evals/school/syllabus-parts/planted_faults.py [log]        # from the repository's top; prints what was caught

It runs as evals/school/syllabus-kinds/planted_faults.py does: in copies in a temporary folder, never in the repository itself."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("kinds", Path(__file__).resolve().parents[1] / "syllabus-kinds" / "planted_faults.py")
kinds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kinds)
faults = kinds.faults
TAKEN, ALL, WHOLE, PAGE, DUE = kinds.TAKEN, kinds.ALL, kinds.WHOLE, kinds.PAGE, kinds.DUE
LABELS, GRADING, SHAPE, OWN = "concierge/connections/labels.py", "concierge/connections/grading.py", "concierge/connections/shape.py", "concierge/browser/own.py"
HELPER, BRIDGE, CARDS = "concierge/browser/extension/background.js", "concierge/ui/workspace/__init__.py", "concierge/ui/workspace/web/connections.js"
ENGINE, GRADES, DRAWN, WEEK = "tests/test_labels.py", ["tests/test_grades.py", "tests/test_schemes.py", "tests/test_terms.py"], "tests/test_workspace_reader.py", "tests/test_workspace_due.py"
faults.TESTS = {LABELS: [ENGINE], GRADING: [ENGINE, *GRADES], SHAPE: [ENGINE, "tests/test_grades.py"], TAKEN: [ENGINE, "tests/test_taken.py"], ALL: [ENGINE, "tests/test_grades.py", "tests/test_taken.py"], WHOLE: [ENGINE, "tests/test_course_reader.py"],
                OWN: ["tests/test_own_browser.py"], HELPER: ["tests/test_browser_helper.py"], BRIDGE: [ENGINE], PAGE: [DRAWN, "tests/test_workspace_coursework.py"], CARDS: [DRAWN], DUE: [WEEK, DRAWN]}
faults.FAULTS = [
    # ---- a syllabus's list, as it is written
    ("second shares in brackets make a line nothing", GRADING, "        if len(A_SHARE.findall(outside)) == 1:", "        if False:"),
    ("a line's second sentence spoils it", GRADING, "    if first and len(A_SHARE.findall(first.group(1))) == 1:", "    if False:"),
    ("a way to work a part out is a part", GRADING, "    if A_SCHEME.match(label):\n        return None", "    if False:\n        return None"),
    ("two parts that differ by a common word are one", GRADING, "        exact = [part for part in exact if _whole(_known_as(part)) == whole]", "        exact = exact[:1]"),
    ("the vaguer of two parts is the one", GRADING, "all(_whole(_known_as(other)) < _whole(_known_as(part))", "all(_whole(_known_as(other)) > _whole(_known_as(part))"),
    ("a practice exam is an exam by its name", GRADING, "             and (BESIDE.search(_known_as(part)) or not BESIDE.search(name))]", "             ]"),
    ("a mock exam is an exam by its sort", GRADING, "    if BESIDE.search(title if isinstance(title, str) else \"\"):", "    if False:"),
    ("a quiz goes where the exams go", LABELS, "    exam = True if sort == sorts.EXAM else", "    exam = True if sort in (sorts.EXAM, sorts.QUIZ) else"),
    ("Labs are no Lab reports", GRADING, "said and _base(part) - A_SHEET == said and", "False and"),
    ("a lab quiz is a lab report", GRADING, "said and _base(part) - A_SHEET == said and", "said and _base(part) - A_SHEET <= said and"),
    ("Labs are the lab reports beside a lab exam", GRADING, " and not any(said & _base(part) for part in _targets(parts) if part is not short[0]) else None", " else None"),
    ("what follows a colon is in the name", GRADING, "_words(re.split(r\"[:(\\u2013\\u2014]|\\s-\\s\", name)[0])", "_words(name)"),
    ("a practice lab is a lab report", GRADING, "== said and not BESIDE.search(name)]", "== said]"),
    ("Warm-ups are not a warm-up's", GRADING, ", \"ups\": \"up\"", ""),
    ("a laboratory is not a lab", GRADING, "\"laboratory\": \"lab\", ", ""),
    # ---- which part each of the site's own is
    ("the site's shares say nothing", GRADING, "        if len(alike) == 1 and sum(1 for other in left", "        if False and sum(1 for other in left"),
    ("one of two parts with a share is taken", GRADING, "        if len(alike) == 1 and sum(", "        if alike and sum("),
    ("two of the site's with one share are both it", GRADING, " and sum(1 for other in left if abs(float(other[\"weight\"]) - float(group[\"weight\"])) < 0.01) == 1:", ":"),
    ("a part named already is taken again", GRADING, "if part[\"name\"] not in taken and abs(", "if abs("),
    ("optional work is told by its share", GRADING, " and not BESIDE.search(group[\"name\"])]\n    for group in left", "]\n    for group in left"),
    ("what the site's part is, is not used", GRADING, "    if group and (known or {}).get(group) in {part[\"name\"] for part in parts}:\n        return known[group], BY_NAME\n", ""),
    # ---- the parts a thing is called by
    ("the syllabus comes before the user's own parts", LABELS, "    parts = said or first\n", "    parts = first or said\n"),
    ("the last way is the one", LABELS, "(made.get(\"schemes\") or [{}])[0]", "(made.get(\"schemes\") or [{}])[-1]"),
    ("weights a site doesn't use are told", LABELS, "group[\"weight\"] if made.get(\"weighted\") else 0", "group[\"weight\"]"),
    ("Assignments is a part of the grade", LABELS, " if weighed(group) > 0 or not taken.SAYS_NOTHING.match(group[\"name\"])]", "]"),
    ("a list with nothing in it is a list", LABELS, " if parts else None\n\n\ndef listed", "\n\n\ndef listed"),
    ("two that pick the same scores are two places", LABELS, "    for part in grading._targets(told[\"parts\"]):", "    for part in told[\"parts\"]:"),
    ("their shares are not added", LABELS, "f\"{sum(shares):g}\"", "f\"{shares[0]:g}\""),
    ("a label is in the syllabus's small letters", LABELS, "    return name[:1].upper() + name[1:]", "    return name"),
    ("another place's copy needs the very name", LABELS, "len(words) > 1 and words <= whole or words == whole", "words == whole"),
    ("one word in common is a copy", LABELS, "len(words) > 1 and words <= whole or", "words <= whole or"),
    ("work about an exam is a copy of it", LABELS, "for one in theirs if one[\"sort\"] == sort]", "for one in theirs]"),
    ("a thing kept in two parts is in one", LABELS, "    return groups.pop() if len(groups) == 1 else \"\"", "    return sorted(groups)[0] if groups else \"\""),
    ("the user's word is not heard", LABELS, "    if chosen:\n", "    if False:\n"),
    ("a part the course no longer has is lost", LABELS, "else {\"name\": chosen, \"label\": chosen, \"weight\": \"\", \"how\": YOU}", "else None"),
    ("a thing with no part at its site is guessed at", LABELS, "        return {**lines[group], \"how\": grading.BY_NAME} if group in lines else None", "        return {**lines[group], \"how\": grading.BY_NAME} if group in lines else next(({**one, \"how\": \"\"} for one in lines.values()), None)"),
    ("work goes to the one part of a site's that is no exam", LABELS, " and told[\"by\"] != SITE else None", " else None"),
    # ---- the listing
    ("a part from another term's list", ALL, "[]) if _same_term(one, each)), None)\n            if one[\"sort\"] == sorts.EVENT", "[])), None)\n            if one[\"sort\"] == sorts.EVENT"),
    ("one not listed says nothing", ALL, "                one[\"unlisted\"] = True", "                pass"),
    ("one not graded is only not listed", ALL, "                one[\"ungraded\"] = True\n                continue", "                one[\"unlisted\"] = True\n                continue"),
    ("the user's part says nothing of how it is taken", ALL, " if part in (\"\", labels.NOT_GRADED) else self._taken({**one,", " if True else self._taken({**one,"),
    ("a file's own label is believed", ALL, "\"part\", \"unlisted\", \"ungraded\"", "\"nothing_at_all\""),
    ("the lists are not told", ALL, "\"parts\": lists,", "\"parts\": [],"),
    ("a score taken out of the grade counts", ALL, "        sat = {sorts.EXAM: True, sorts.TO_HAND_IN: False}", "        sat = {sorts.EXAM: True, sorts.QUIZ: True, sorts.TO_HAND_IN: False}"),
    ("a course with no grade yet has no parts", ALL, "                if (key, course_key(made[\"course\"])) not in self._detail:", "                if False:"),
    ("the site's names stand where the syllabus has its own", ALL, "        if len(set(called.values())) < len(called):", "        if called:"),
    ("a part of another share is called by the syllabus", ALL, " and abs(float(theirs[named[part[\"name\"]]][\"weight\"] or 0) - float(part[\"weight\"])) < 0.01}", "}"),
    ("the user's word on several is on the first", ALL, "            for ident in idents:\n                for one in [ident, *rows", "            for ident in idents[:1]:\n                for one in [ident, *rows"),
    ("a part no course lists is taken", ALL, "                if not told or part not in {one[\"name\"] for one in told[\"parts\"]}:\n                    return {\"ok\": False, \"why\": NOT_A_PART, \"listing\": self.listing()}\n            for ident in idents:", "                if False:\n                    return {}\n            for ident in idents:"),
    ("one of several that isn't listed is passed over", ALL, "            if not idents or any(ident not in rows for ident in idents):", "            idents = [ident for ident in idents if ident in rows]\n            if not idents:"),
    ("an older word for its sort outlives the part", ALL, "                        self._marks[\"sorts\"].pop(one, None)  # the part says", "                        pass  # the part says"),
    ("the user's word is not written down", ALL, "- MAX_MARKS)]:\n                self._marks[\"placed\"].pop(old, None)\n            self._write_file()", "- MAX_MARKS)]:\n                self._marks[\"placed\"].pop(old, None)"),
    ("any course's syllabus is drawn", ALL, "paper.shown(papers[int(at)][\"path\"], page) if at.isdigit() and int(at) < len(papers) else []", "paper.shown(papers[0][\"path\"], page) if papers else []"),
    ("a course's term is not kept", SHAPE, "**({\"term\": words(one.get(\"term\"), 60)} if words(one.get(\"term\"), 60) else {}),", ""),
    ("a part of quizzes says exam of itself", TAKEN, "    return {\"as\": said, \"by\": PART, \"words\": part} if said else read(", "    return {\"as\": HOMEWORK, \"by\": PART, \"words\": part} if said else read("),
    # ---- a syllabus that is a file
    ("only the syllabus page is looked at", WHOLE, "    for page in _pages(course):\n        links +=", "    for page in []:\n        links +="),
    ("its materials are not looked among", WHOLE, "    for module in course.get(\"modules\") if isinstance(course.get(\"modules\"), list) else []:\n        for one in (module", "    for module in []:\n        for one in (module"),
    ("every file of its materials may be one", WHOLE, "_id(one.get(\"file\")) and A_SYLLABUS_FILE.search(_text(one.get(\"title\"))):", "_id(one.get(\"file\")):"),
    ("every file its pages link to may be one", WHOLE, "for link in markup.files_in(markup.without_hidden(markup.blocks_of(page[\"body\"], base)), base) if A_SYLLABUS_FILE.search(link[\"name\"])]", "for link in markup.files_in(markup.without_hidden(markup.blocks_of(page[\"body\"], base)), base)]"),
    ("a file looked in is shown as the syllabus", WHOLE, " and line[\"file\"] in is_it else None\n        if sheet", " else None\n        if sheet"),
    ("its words are shown where it is no syllabus", WHOLE, "        elif line[\"state\"] == \"read\" and line[\"file\"] in is_it:", "        elif line[\"state\"] == \"read\":"),
    ("a file never asked for is on its way", WHOLE, "            line[\"state\"] = \"left\"", "            pass"),
    ("its pages are not told", WHOLE, "            papers.append({\"name\": line[\"name\"], \"path\": line[\"path\"]})\n        elif line[\"state\"] == \"read\" and line[\"file\"] in is_it:", "        elif line[\"state\"] == \"read\" and line[\"file\"] in is_it:"),
    ("the helper drops which file it is", HELPER, "file: item && item.type === \"File\" ? ident(item.content_id) : \"\"", "file: \"\""),
    ("the helper calls a page a file", HELPER, "file: item && item.type === \"File\" ? ident(item.content_id) : \"\"", "file: item ? ident(item.content_id) : \"\""),
    ("Noir's browser drops which file it is", OWN, "\"file\": _ident(item.get(\"content_id\")) if item.get(\"type\") == \"File\" else \"\"", "\"file\": \"\""),
    ("the window's call reads one thing for several", BRIDGE, "self._places().part_as(idents if isinstance(idents, list) else [idents], str(part or \"\"))", "self._places().part_as(idents[:1] if isinstance(idents, list) else [idents], str(part or \"\"))"),
    # ---- what a thing is called, on the page
    ("a label is Noir's guess", DUE, "item.part ? item.part.name : item.sorted && [", "item.part ? item.part.name : ["),
    ("a label is said beside a name that says it", DUE, "    return said && stems(said).every((word) => name.includes(word)) ? \"\" : said;", "    return said;"),
    ("a label is dropped for one word in common", DUE, "stems(said).every((word)", "stems(said).some((word)"),
    ("a share is not said", DUE, "? `, ${item.part.weight}% of the grade` : \"\";", "? \"\" : \"\";"),
    ("the user's word is said as the syllabus's", DUE, "    if (item.part && item.part.by === \"you\") return", "    if (false) return"),
    ("the site's part is said to be on the syllabus", DUE, "item.part.by === \"syllabus\" || !list ? \"on the syllabus\"", "true ? \"on the syllabus\""),
    ("what settled how it is counted is said twice", DUE, "    if (!item.sort_by || item.sorted) return null;", "    if (!item.sort_by || item.sorted) return null;\n    item = { ...item, part: null };"),
    ("done is one heap again", PAGE, "    const part = item.part ? `part:${item.part.name}` : item.unlisted", "    const part = item.unlisted"),
    ("what is to do is under its part", PAGE, "    return over || item.rest || item.past ? \"late\" : \"todo\";", "    return over || item.rest || item.past ? \"late\" : part || \"todo\";"),
    ("the parts are in no order", PAGE, "[...FIRST, ...parts.map((one) => [`part:${one.label}`, one.label, one.weight])", "[...FIRST, ...parts.slice().reverse().map((one) => [`part:${one.label}`, one.label, one.weight])"),
    ("things listed nowhere stop the page", PAGE, "item.part || item.unlisted || item.ungraded", "item.part || item.ungraded"),
    ("a site's own list is called the syllabus", PAGE, "list && list.by === \"site\" ? \"In no part\"", "false ? \"In no part\""),
    ("a part is said again under itself", PAGE, "    const tag = [\"todo\", \"late\", \"done\", \"loose\"].includes(group) ? due.tagOf(item)", "    const tag = true ? due.label(item)"),
    ("one not listed is not told in the list", PAGE, " || (item.unlisted ? unlisted : \"\") : \"\";", " : \"\";"),
    ("a course with no syllabus list is said to have one", PAGE, "one[0] === \"unlisted\" && one[1] === UNLISTED)", "one[0] === \"unlisted\")"),
    ("one with no label looks like one with one", PAGE, "labelled ? \"\" : \" ask\"", "\"\""),
    ("the user is not asked for a part", PAGE, "list ? \"Choose its part\" : \"Choose what it is\"", "\"Choose what it is\""),
    ("whose word it is, is not said", PAGE, "        asked ? el(\"p\", \"part-quiet cw-placed\", due.placed(item, list)) : null, ", "        "),
    ("the menu has no way out of the grade", PAGE, "{ label: \"Not part of the grade\", on: Boolean(item.ungraded),", "{ label: \"Nothing\", on: Boolean(item.ungraded),"),
    ("the user's word can't be taken back", PAGE, "      chose ? { label: \"-\" } : null, chose ? {", "      chose ? { label: \"-\" } : null, false ? {"),
    ("nobody is asked about the others", PAGE, "    if (!(await places().partAs([item], part.name)) || !alike.length) return;", "    if (!(await places().partAs([item], part.name)) || alike.length) return;"),
    ("a refused word asks about the others", PAGE, "    if (!(await places().partAs([item], part.name)) || !alike.length) return;", "    await places().partAs([item], part.name);\n    if (!alike.length) return;"),
    ("the others are every one not listed", PAGE, "one.unlisted && one.group === item.group && ", ""),
    ("the others are moved with no yes", PAGE, "actions: [{ label: \"Just this one\" },", "actions: [{ label: \"Just this one\", run: places().partAs(alike, part.name) },"),
    ("the part is said twice", PAGE, "read.group && read.group.name && !item.part ?", "read.group && read.group.name ?"),
    ("a refusal is swallowed", CARDS, "    if (done && !done.ok && done.why) toast(done.why);\n    return Boolean(done && done.ok);\n  }\n\n  // Done is", "    return Boolean(done && done.ok);\n  }\n\n  // Done is"),
    # ---- the syllabus on the page
    ("the whole PDF is drawn at once", PAGE, "(all ? pics : pics.slice(0, 1))", "pics"),
    ("the rest can't be shown", PAGE, "        pics.length > 1 || (file.blocks || []).length > 40 ? button(", "        false ? button("),
    ("the bare way to the file is shown as the syllabus", PAGE, "(words.length || !shown.length) ?", "true ?"),
    ("the site's own page goes once there is a file", PAGE, "(words.length || !shown.length) ?", "!shown.length ?"),
    ("a scan is said to be read", PAGE, "file.state === \"pictured\" ? \"a scan: Noir's own code can't read its words\" : \"\"", "\"\""),
    ("one never opened is on its way", PAGE, "file.state === \"left\" ? \"not opened: the page above says how the grade is made up\"", "file.state === \"left\" ? \"being fetched\""),
    ("why one couldn't be fetched is not said", PAGE, "couldn't be fetched${file.why ? `: ${file.why}` : \"\"}", "couldn't be fetched"),
    ("no syllabus is said with nothing", PAGE, "    return [page, ...rows, page || rows.length ? null :", "    return [page, ...rows, true ? null :"),
    ("the parts keep the site's names", PAGE, "el(\"span\", \"cw-gpart-name\", one.label || one.name)", "el(\"span\", \"cw-gpart-name\", one.name)"),
]

if __name__ == "__main__":
    faults.main()
