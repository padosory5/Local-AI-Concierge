"""Faults planted one at a time in how Noir tells homework from exams by the syllabus (26 December 2026). A fault no test catches is a gap
in the tests.

    python evals/school/syllabus-kinds/planted_faults.py [log]        # from the repository's top; prints what was caught

It runs the way evals/school/lectures/planted_faults.py does: in copies in a temporary folder, never in the repository itself."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("faults", Path(__file__).resolve().parents[1] / "lectures" / "planted_faults.py")
faults = importlib.util.module_from_spec(spec)
spec.loader.exec_module(faults)
HERE, copytree = "evals/school/syllabus-kinds", faults.shutil.copytree


def with_the_syllabuses(name, to, *rest, **more):
    """Each copy is given the made-up syllabuses too: a test reads them, and without them every copy failed by itself (the first play)."""
    done = copytree(name, to, *rest, **more)  # it copies each folder inside by its own name, so this is called for those too
    if name == "evals/school/plan-compare":
        copytree(HERE, Path(to).parent / "syllabus-kinds", **more)
    return done


faults.shutil.copytree = with_the_syllabuses
TAKEN, SORTS, ALL, WHOLE = "concierge/connections/taken.py", "concierge/connections/sorts.py", "concierge/connections/__init__.py", "concierge/connections/canvas_whole.py"
PAGE, DUE, HAND = "concierge/ui/workspace/web/coursework.js", "concierge/ui/workspace/web/due.js", "concierge/ui/workspace/web/handing.js"
ENGINE, DRAWN = "tests/test_taken.py", "tests/test_workspace_reader.py"
faults.TESTS = {TAKEN: [ENGINE], SORTS: [ENGINE, "tests/test_coursework.py"], ALL: [ENGINE], WHOLE: [ENGINE], PAGE: [DRAWN], DUE: [DRAWN], HAND: ["tests/test_workspace_handing.py"]}
faults.FAULTS = [
    # ---- the sentences
    ("the part of the grade comes before the sentences", TAKEN, "            if how:\n                return {\"as\": how, \"by\": SAYS, \"words\": line}\n", "            if how and not part_says(title, group, list(parts))[0]:\n                return {\"as\": how, \"by\": SAYS, \"words\": line}\n"),
    ("the sentences are not asked", TAKEN, "    for word in words:\n        apart = ", "    for word in []:\n        apart = "),
    ("what only leans counts as much as what settles", TAKEN, "    for own, room in ((OWN_TIME, IN_THE_ROOM), (LEANS_OWN, LEANS_ROOM)):", "    for own, room in ((re.compile(OWN_TIME.pattern + \"|\" + LEANS_OWN.pattern, re.I), re.compile(IN_THE_ROOM.pattern + \"|\" + LEANS_ROOM.pattern, re.I)),):"),
    ("what only leans never counts", TAKEN, "((OWN_TIME, IN_THE_ROOM), (LEANS_OWN, LEANS_ROOM))", "((OWN_TIME, IN_THE_ROOM),)"),
    ("two that disagree are homework", TAKEN, "return (\"\", \"\") if mine and theirs else", "return (HOMEWORK, mine[0]) if mine and theirs else"),
    ("handed in where a class begins is sat there", TAKEN, "HANDED.sub(\"due\", _without_others(_of_it(line, word), word, apart))", "_without_others(_of_it(line, word), word, apart)"),
    ("what a sentence says of the exams is taken for this one's", TAKEN, "    if not SAT.search(line):\n        return line\n", "    return line\n"),
    ("two kinds of one name are one", TAKEN, "    return (kinds.get(apart) or kinds.get(\"\") or ([] if apart else", "    return (([] if False else"),
    ("a kind with no sentence of its own is asked of none", TAKEN, "    return (kinds.get(apart) or kinds.get(\"\") or ([] if apart else [line for lines in kinds.values() for line in lines]))[:MAX_LINES]", "    return kinds.get(apart, [])[:MAX_LINES]"),
    ("a sentence after it about its exams is about it", TAKEN, "            elif left and not first and (SAT.search(line) or DOUBT.search(line) or WORK.search(line)):", "            elif left and not first and (DOUBT.search(line) or WORK.search(line)):"),
    ("a sentence after it about other work is about it", TAKEN, "(SAT.search(line) or DOUBT.search(line) or WORK.search(line)):", "(SAT.search(line) or DOUBT.search(line)):"),
    ("the sentence after it is left out", TAKEN, "AFTER = 1 ", "AFTER = 0 "),
    ("every sentence after it is about it", TAKEN, "AFTER = 1 ", "AFTER = 9 "),
    ("what stands under its heading is left out", TAKEN, "            held, left, own, under = under, UNDER, under, None", "            under = None"),
    ("a line of the grade's table is a heading", TAKEN, " if named and not grading.A_SHARE.search(text) else None", " if named else None"),
    ("a pre-test is a test", TAKEN, "    joined = re.sub(r\"(?i)\\b(pre|self|warm|check)", "    joined = re.sub(r\"(?i)\\b(self|warm|check)"),
    ("a short form is not its word", TAKEN, "    return re.sub(r\"(?i)\\btut\\b\", \"tutorial\", joined)", "    return joined"),
    # ---- what a real syllabus showed: labels inside a paragraph, and two kinds in one sentence
    ("a label in a paragraph is no heading", TAKEN, "            if LABEL.match(line) and (", "            if False and ("),
    ("another part's label is passed over", TAKEN, "(named or grading.A_SHARE.search(line))", "named"),
    ("a paragraph's lines run together", TAKEN, "\"\\n\".join(\" \".join(one.split()) for one in text.split(\"\\n\"))", "\" \".join(text.split())"),
    ("the first line under a label may be about other work", TAKEN, "            elif left and not first and (", "            elif left and ("),
    ("a passing mention counts as much as its own label's lines", TAKEN, "        for described in (True, False):", "        for described in (False,):"),
    ("only what stands under its label is read", TAKEN, "        for described in (True, False):", "        for described in (True,):"),
    ("what a label's lines say of another kind is its own", TAKEN, "(not under_it or held == own)", "(not under_it or own is not None)"),
    ("the part it is in doesn't set it apart", TAKEN, " or which(group, word)", ""),
    ("another kind's name is a sign", TAKEN, "_without_others(_of_it(line, word), word, apart)", "_of_it(line, word)"),
    ("a kind borrows another's line", TAKEN, "([] if apart else [", "([] if False else ["),
    ("due to is a deadline", TAKEN, "\\bdue\\b(?! to\\b)", "\\bdue\\b"),
    ("a number is a time", TAKEN, "\\d{1,2}(?::\\d\\d)?\\b(?!\\.\\d|%| ?percent| points?\\b)", "\\d"),
    ("before a time is no deadline", TAKEN, "\\bbefore (?:midnight|noon|\\d{1,2}(?::\\d\\d)? ?[ap]\\.?m)\\b|", ""),
    # ---- the part of the grade, and the name
    ("the part of the grade is not asked", TAKEN, "    return {\"as\": how, \"by\": PART, \"words\": part} if how else", "    return"),
    ("a part that says nothing is homework's", TAKEN, "    if not name.strip() or SAYS_NOTHING.match(name):", "    if not name.strip():"),
    ("the quizzes' own part is homework's", TAKEN, "    return \"\" if DOUBT.search(name) else HOMEWORK", "    return HOMEWORK"),
    ("the exams' own part says nothing", TAKEN, "        return EXAM if sorts.exams_part(name) else \"\"", "        return \"\""),
    ("a pretest is an exam by its name", TAKEN, "    return HOMEWORK if BEFOREHAND.search(name) else EXAM if", "    return EXAM if"),
    ("a quiz is homework by its name", TAKEN, "    return HOMEWORK if BEFOREHAND.search(name) else EXAM if", "    return HOMEWORK if BEFOREHAND.search(name) else HOMEWORK if"),
    ("a midterm is asked about", TAKEN, " or (SAT.search(name) and not BEFOREHAND.search(name)):", ":"),
    ("a problem set filed as a quiz is asked about", TAKEN, "    if kind != \"quiz\" or WORK.search(name):", "    if kind != \"quiz\":"),
    ("a thing among the quizzes is not in doubt", TAKEN, "    if among:\n", "    if False:\n"),
    ("a course's own name for its quizzes is not looked for", TAKEN, "    return ([own] if 1 < len(own.split()) < 5 else []) + [\"quiz\"]", "    return [\"quiz\"]"),
    # ---- the sort of a thing
    ("the syllabus's word is not heard", SORTS, "    if taken:\n", "    if False:\n"),
    ("a pretest nothing is handed in for is work to hand in", SORTS, "        return EXAM if taken == \"exam\" else OTHER if nothing else TO_HAND_IN", "        return EXAM if taken == \"exam\" else TO_HAND_IN"),
    ("a pre-test is a test by its name", SORTS, "(?<!\\bpre-)(?<!\\bpre )", ""),
    ("a practice midterm is a midterm", SORTS, "\\bpractice\\b|", ""),
    # ---- in the listing
    ("the syllabus comes before the user's own word", ALL, "            how = None if mine else self._taken(one, syllabuses)\n            one[\"sort\"] = mine or", "            how = self._taken(one, syllabuses)\n            one[\"sort\"] = (how and sorts.sort_of(one[\"title\"], one.get(\"kind\", \"\"), taken=how[\"as\"])) or mine or"),
    ("what its name told is said as the syllabus's", ALL, "how[\"by\"] != taken.NAME and ", ""),
    ("a draft is offered of what is answered in a quiz tool", ALL, "(one.get(\"kind\") == \"quiz\" or (not mine", "(False or (not mine"),
    ("a draft is offered of a pretest at the other place", ALL, " or (not mine and taken.A_QUIZ.search(one[\"title\"]))", ""),
    ("the user's own word doesn't stand for a draft", ALL, "(not mine and taken.A_QUIZ", "(taken.A_QUIZ"),
    ("a quiz tool's work can be handed in from here", ALL, " or row.get(\"no_draft\"):", ":"),
    ("a course of the same name in another term is asked", ALL, " if _same_term(item, one)), None)\n        if mine is None:\n            return taken.read", "), None)\n        if mine is None:\n            return taken.read"),
    ("a syllabus is read again at every listing", ALL, "self._told_of.get(key, (\"\", []))[0] != mark or self.practice", "True"),
    ("a new reading is not read", ALL, "self._told_of.get(key, (\"\", []))[0] != mark or self.practice", "key not in self._told_of"),
    ("each pretest is asked about by itself", ALL, "        asked = (re.sub(r\"\\d+\", \"#\", title), kind, group)", "        asked = (title, kind, group)"),
    ("a reading that can't be read stops the listing", ALL, "            except Exception:  # noqa: BLE001 - a reading that can't be read tells nothing of its courses, and stops no listing\n                continue", "            except KeyError:\n                continue"),
    ("what was worked out is kept", ALL, ", \"sort_by\", \"no_draft\")", ")"),
    ("a calendar event is asked about", ALL, "        if item.get(\"kind\") == \"event\":\n            return None\n        title, kind", "        title, kind"),
    # ---- the reading of a course
    ("a page about something else is a syllabus", WHOLE, "            if page[\"front\"] or ABOUT_THE_GRADE.search(page[\"title\"]):\n                rows +=", "            if True:\n                rows +="),
    ("no page is a syllabus", WHOLE, "            if page[\"front\"] or ABOUT_THE_GRADE.search(page[\"title\"]):\n                rows +=", "            if False:\n                rows +="),
    # ---- on the page
    ("a draft is offered on Home of a pretest", PAGE, " || item.no_draft || !item.course ||", " || !item.course ||"),
    ("a pretest has a tab for a draft", PAGE, "item.sort === \"hand_in\" && !item.no_draft;", "item.sort === \"hand_in\";"),
    ("the line that says why is not drawn", PAGE, "        countedAs(item),\n", ""),
    ("the menu says it is from its name", PAGE, "item.sort_by ? \"syllabus\" : \"name\"", "\"name\""),
    ("an exam is said to be homework", DUE, "    const what = isExam(item) ? \"Counted as an exam\"", "    const what = false ? \"Counted as an exam\""),
    ("the syllabus's words are not set apart", DUE, "Its syllabus says: `, words: item.sort_by.words }", "Its syllabus says: ${item.sort_by.words}`, words: \"\" }"),
]

if __name__ == "__main__":
    faults.main()
