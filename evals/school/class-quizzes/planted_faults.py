"""Faults planted one at a time in how Noir tells a quiz that is sat from an exam (26 December 2026). A fault no test catches is a gap in
the tests.

    python evals/school/class-quizzes/planted_faults.py [log]        # from the repository's top; prints what was caught

It runs as evals/school/syllabus-kinds/planted_faults.py does, whose copies hold the made-up syllabuses a test reads."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("kinds", Path(__file__).resolve().parents[1] / "syllabus-kinds" / "planted_faults.py")
kinds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kinds)
faults = kinds.faults
TAKEN, SORTS, ALL, WHOLE, PAGE, DUE = kinds.TAKEN, kinds.SORTS, kinds.ALL, kinds.WHOLE, kinds.PAGE, kinds.DUE
NOTICES = "concierge/notices.py"
ENGINE, WEEK, DRAWN = "tests/test_taken.py", "tests/test_workspace_due.py", "tests/test_workspace_coursework.py"
faults.TESTS = {TAKEN: [ENGINE], SORTS: [ENGINE, "tests/test_coursework.py"], ALL: [ENGINE], WHOLE: [ENGINE], PAGE: [DRAWN], DUE: [WEEK], NOTICES: ["tests/test_notices.py"]}
faults.FAULTS = [
    # ---- a quiz or an exam
    ("a quiz that is sat is an exam", TAKEN, "    return _sat_as(found[0], found[1], title, group if isinstance(group, str) else \"\", list(parts)) if found and found[0][\"as\"] == EXAM else found[0] if found else None", "    return found[0] if found else None"),
    ("a test is a quiz", TAKEN, "    if A_TEST.match(word):", "    if False:"),
    ("the exams' part at its place says nothing", TAKEN, "    if exams(_plain(group)):", "    if False:"),
    ("quizzes in one part with the exams are apart from them", TAKEN, "    if together:", "    if False:"),
    ("quizzes that count as much as the exams are quizzes", TAKEN, "EXAM if share >= max(beside, AS_EXAMS) else QUIZ", "QUIZ"),
    ("they must count for more than the exams", TAKEN, "share >= max(beside, AS_EXAMS)", "share > max(beside, AS_EXAMS)"),
    ("a tenth of a grade is the exams where there are no others", TAKEN, "share >= max(beside, AS_EXAMS)", "share >= beside"),
    ("a quarter of a grade is an exam beside larger ones", TAKEN, "share >= max(beside, AS_EXAMS)", "share >= AS_EXAMS"),
    ("only one of the exams beside them counts", TAKEN, "    beside = sum(", "    beside = max("),
    ("the quarter is a third", TAKEN, "AS_EXAMS = 25 ", "AS_EXAMS = 33 "),
    ("every kind of quiz is one part", TAKEN, "    mine = [part for part, kind in named if apart and kind == apart] or [part for part, _ in named]", "    mine = [part for part, _ in named]"),
    ("a kind the grade doesn't name has no part", TAKEN, " or [part for part, _ in named]\n    share", " or named[0][:1]\n    share"),
    ("in-class and in class are two kinds", TAKEN, ".strip().lower().replace(\"-\", \" \") for hit in", ".strip().lower() for hit in"),
    ("its share is not said", TAKEN, ", {share:g}% of the grade\"", "\""),
    ("with no parts the sentence is lost", TAKEN, "        return {**found, \"as\": QUIZ}", "        return {\"as\": QUIZ, \"by\": NAME, \"words\": \"\"}"),
    # ---- its name, and the listing
    ("a name with quiz in it is an exam", SORTS, "    return EXAM if EXAM_WORDS.search(QUIZ_WORDS.sub(\" \", name)) else QUIZ", "    return EXAM"),
    ("a midterm quiz is a quiz", SORTS, "    return EXAM if EXAM_WORDS.search(QUIZ_WORDS.sub(\" \", name)) else QUIZ", "    return QUIZ if QUIZ_WORDS.search(name) else EXAM"),
    ("a calendar's quiz is an exam", SORTS, "        return _sat(name) if exam and not MEETS", "        return EXAM if exam and not MEETS"),
    ("a thing among the quizzes is an exam", SORTS, "        return _sat(unicodedata.normalize(\"NFC\", group))", "        return EXAM"),
    ("a quiz nothing is handed in for is something else", SORTS, "        return taken if taken in (EXAM, QUIZ) else", "        return taken if taken == EXAM else"),
    ("the user can't say a thing is a quiz", SORTS, "CHOICES = (TO_HAND_IN, EXAM, QUIZ, OTHER)", "CHOICES = (TO_HAND_IN, EXAM, OTHER)"),
    ("what settled a quiz is not said", ALL, "in (sorts.TO_HAND_IN, sorts.QUIZ, sorts.EXAM):", "in (sorts.TO_HAND_IN, sorts.EXAM):"),
    ("a quiz's score moves to the homework", ALL, "each[\"row\"].get(\"sort\") in (sorts.EXAM, sorts.QUIZ), parts", "each[\"row\"].get(\"sort\") == sorts.EXAM, parts"),
    ("the site's weights are not read", WHOLE, "_breakdown(course, base, got)[0] or _weighed(course)", "_breakdown(course, base, got)[0]"),
    ("the site's weights come before the syllabus", WHOLE, "_breakdown(course, base, got)[0] or _weighed(course)", "_weighed(course) or _breakdown(course, base, got)[0]"),
    ("weights a site doesn't use are read", WHOLE, "    groups = course.get(\"groups\") if course.get(\"weighted\") is True and isinstance", "    groups = course.get(\"groups\") if isinstance"),
    # ---- the page
    ("a quiz is work to hand in", DUE, "!isEvent(item) && !isSat(item) && !isOther(item) && !settled(item)).length;", "!isEvent(item) && !isExam(item) && !isOther(item) && !settled(item)).length;"),
    ("a quiz is nothing to do", DUE, "out.toHand + out.exams + out.quizzes + out.others", "out.toHand + out.exams + out.others"),
    ("a quiz ticked done is still coming", DUE, "coming.filter((item) => isQuiz(item) && !settled(item))", "coming.filter((item) => isQuiz(item))"),
    ("quizzes push the exam out of the sentence", DUE, "[...unsettled.filter(isExam), ...unsettled.filter(isQuiz)]", "unsettled.filter(isSat)"),
    ("quizzes are counted with the exams", DUE, "all.exams ? count(all.exams, \"exam\", \"exams\") : \"\", all.quizzes ?", "sits.length ? count(sits.length, \"exam\", \"exams\") : \"\", false ?"),
    ("quiz is said twice", DUE, " && !(isQuiz(item) && /quiz/i.test(item.title))", ""),
    ("a quiz wears no word where its name has none", DUE, "[\"exam\", \"quiz\", \"other\"].includes(item.sort)", "[\"exam\", \"other\"].includes(item.sort)"),
    ("a quiz told by a sentence is said to be no exam", DUE, "not ${says ? \"homework\" : \"an exam\"}", "not an exam"),
    ("the menu has no quiz", DUE, "[\"hand_in\", \"exam\", \"quiz\", \"other\"]);", "[\"hand_in\", \"exam\", \"other\"]);"),
    ("a quiz is asked for its instructions", PAGE, "  const asks = (item) => (due.isSat(item)", "  const asks = (item) => (due.isExam(item)"),
    ("a quiz posted is told to nobody", NOTICES, ", \"quiz\": EXAM}", "}"),
]

if __name__ == "__main__":
    faults.main()
