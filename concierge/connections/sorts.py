"""What sort of thing a course site lists, told from its name: work to hand in, an exam, or something else.

Code decides, from words, and the user can put any one right (`Connections.sort_as`). No model is asked: on
60 made-up names (21 December 2026) the built-in model called eight pieces of real work "other", and a name
is read at every listing. The words are only English and Korean, and a name none of them places is work to
hand in, since a thing with a date on a course site is nearly always that.

A calendar event is an exam only when its name says so and nothing in it says it is a class meeting about
one ("Midterm review session"): otherwise it stays an event, which is nothing to do by its date.

On the user's own school work (23 December 2026) a final's bubble sheet ("... FINAL BUBBLE") stood under
To hand in: "final" with something after it was no exam word, since a final project is work. Two things settle
such a thing now. Its name: a bubble sheet is an exam's, and so is a final or a midterm named by its part
("Final FR", "Final Part 2"). And the place's own word, where it has one: the part of the grade it is in
("Exams"), and whether anything is handed in for it there at all. A thing nothing is handed in for is never
work to hand in: an exam where a name says so, else something else.

Since 26 December 2026 a place's word "quiz" settles nothing by itself: a course site files a pretest, a warm-up and a problem
set as a quiz when they are answered in its quiz tool, and the user's pretests stood among their exams. How such a thing is taken
is read from the course's syllabus (taken.py) and handed over as `taken`; with no syllabus, its name decides. A quiz that is sat is a
quiz and no exam (the user, the same day: "Not as exams"), and is one of those only where the grade makes it one.
"""

from __future__ import annotations

import re
import unicodedata

from . import terms

TO_HAND_IN, EXAM, QUIZ, OTHER, EVENT = "hand_in", "exam", "quiz", "other", "event"
CHOICES = (TO_HAND_IN, EXAM, QUIZ, OTHER)  # what the user may say a thing is

# Nothing to hand in and no exam: a roll call, a form, a request.
OTHER_WORDS = re.compile(
    r"regrade|re-grade|attendance|\bsurvey\b|\bparticipation\b|acknowledg|sign[- ]?up|check[- ]?in|\bpoll\b|team formation|integrity form|"
    r"course evaluation|\bfeedback form\b|출석|설문|강의 ?평가", re.I)
# A roll call by its name that some courses hand in and grade ("Group Check-in 3"): which it is, the grade says (`Connections._due`).
CHECK_IN = re.compile(r"check[- ]?in", re.I)
# What a course itself says nobody owes: said on the thing, or on the part of the course site it is kept in ("Practice problems (optional)").
OPTIONAL = re.compile(r"\boptional\b|\bnot required\b|선택 ?(?:과제|사항)", re.I)
# An exam, a test or a quiz the student sits. Never a pre-test, whose name has the word in it.
EXAM_WORDS = re.compile(
    # (A digit may follow at once: "Midterm1".)
    r"(?<![^\W\d_])(?<!\bpre-)(?<!\bpre )(?:mid[- ]?terms?|final exam|exams?|examination|quiz(?:zes)?|tests?|prelims?|practical|finals|mt ?\d+)(?![^\W\d_])|^\s*final\s*(?:\(.*\))?\s*$|"
    # A final by a name with nothing beside it but the course, the term or what kind of final it is ("MATH 240 Final", "Final - Fall 2026",
    # "Cumulative Final"). Taken for work to hand in, one was offered a draft and left out of the grade (review, 26 December 2026).
    r"^\s*(?:(?:the|a|your|cumulative|comprehensive|in[- ]class|take[- ]home|[a-z&]{2,8}[ -]?\d{3,4}[a-z]?|(?:winter|spring|summer|fall|autumn)(?: (?:quarter|semester|term))?(?: \d{2,4})?|(?:19|20)\d{2})[\s:,–-]+)+final\s*(?:\(.*\))?\s*$|"
    r"^\s*(?:(?:the|a|your|cumulative|comprehensive|[a-z&]{2,8}[ -]?\d{3,4}[a-z]?)[\s:,–-]+)*final[\s:,(–-]+(?:v(?:ersion)? ?\w|(?:winter|spring|summer|fall|autumn)(?: (?:quarter|semester|term))?(?: \d{2,4})?|(?:19|20)\d{2})\s*\)?\s*$|"
    r"\bbubble(?:[- ]?sheets?)?\b(?![- ]*sort)|\bscantron\b|"
    # A final named by its part: the sheet, the written half, a page or a problem of it. Never "final project" or "final draft".
    r"\bfinal\s*[-:–(]?\s*(?:written|part|section|mc|fr|multiple[- ]choice|free[- ]response|short[- ]answer|pages?|problems?|questions?|q\d|in[- ]class|take[- ]home|"
    r"make[- ]?up|conflict|alternate|\d{1,2}|[a-d])\b|"
    r"중간 ?고사|기말 ?고사|시험|퀴즈|고사", re.I)
# Of those, what is only a quiz.
QUIZ_WORDS = re.compile(r"(?<![^\W\d_])quiz(?:zes)?(?![^\W\d_])|퀴즈", re.I)
# What is left of a part of the grade's name once its exam words are out: nothing, when the part is the exams' own.
FILLER = re.compile(r"\b(?:and|the|of|final|finals|in[- ]class|written|percent|total|scores?|grades?)\b|[\d\W_]+", re.I)
# Work about an exam is still work: a worksheet to review for one, corrections after one, a project called final.
NOT_AN_EXAM = re.compile(
    r"\bpractice\b|\bmock\b|\bprep\b|\bsample\b|모의|worksheet|corrections?|wrapper|\breview\b|reflection|\bproject\b|\bpaper\b|\breport\b|\bessay\b|\bdraft\b|unit tests?|test (?:cases?|plan|suite)|\btesting\b|"
    r"study guide|보고서|과제|숙제", re.I)
# A class meeting about an exam, on a calendar, is no exam.
MEETS = re.compile(r"\bsessions?\b|\bsection\b|\blecture\b|office hours?|\bprep\b|\bq ?& ?a\b|\bdiscussion\b|study group|복습|강의", re.I)


def bare(title, course="") -> str:
    """A thing's name less its course's own and the term's ("MATH 240 Final", "Final - Fall 2026"): what is left says which thing it is."""
    name = terms.without(title if isinstance(title, str) else "")
    code = [re.escape(word) for word in str(course or "").split()[:2]]
    if len(code) == 2 and any(ch.isdigit() for ch in code[1]):
        name = re.sub(rf"(?i)(?<!\w){code[0]}[\s_-]*{code[1]}(?!\w)", " ", name)
    left = " ".join(name.split()).strip(" -–—:,_|")
    return left if re.search(r"[^\W\d_]", left) else str(title or "")


def exams_part(group) -> bool:
    """Whether a part of the grade is the exams' own by its name ("Exams", "Midterms and final", "Quizzes"), and not one
    exams share with work ("Labs and quizzes")."""
    name = unicodedata.normalize("NFC", group if isinstance(group, str) else "")
    return bool(EXAM_WORDS.search(name)) and not FILLER.sub("", EXAM_WORDS.sub(" ", name))  # a part named for work about exams ("Exam corrections") has words left over


def _sat(name: str) -> str:
    """What a name or a part of the grade with an exam's word in it is: a quiz where that is its only one ("Quiz 3", never "Midterm quiz")."""
    return EXAM if EXAM_WORDS.search(QUIZ_WORDS.sub(" ", name)) else QUIZ


def sort_of(title, kind: str = "", group: str = "", nothing: bool = False, taken: str = "") -> str:
    """What sort of thing this is, from its name and the place's own words for it: its kind, the part of the grade
    it is in (`group`), and whether nothing is handed in for it there (`nothing`). `taken`: for one whose name leaves it in
    doubt, how its course's syllabus says it is taken, "homework", "quiz" or "exam" (taken.read)."""
    name = unicodedata.normalize("NFC", title if isinstance(title, str) else "").replace("_", " ")  # "HW3_test_cases" is no test
    exam = bool(EXAM_WORDS.search(name)) and not NOT_AN_EXAM.search(name)
    if kind == "event":
        return _sat(name) if exam and not MEETS.search(name) and not OTHER_WORDS.search(name) else EVENT
    if OTHER_WORDS.search(name):
        return OTHER
    if taken:
        return taken if taken in (EXAM, QUIZ) else OTHER if nothing else TO_HAND_IN
    if exam:
        return _sat(name)
    if exams_part(group) and not NOT_AN_EXAM.search(name):
        return _sat(unicodedata.normalize("NFC", group))
    return OTHER if nothing else TO_HAND_IN
