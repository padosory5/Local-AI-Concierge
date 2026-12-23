"""What sort of thing a course site lists, told from its name: work to hand in, an exam, or something else.

Code decides, from words, and the user can put any one right (`Connections.sort_as`). No model is asked: on
60 made-up names (21 December 2026) the built-in model called eight pieces of real work "other", and a name
is read at every listing. The words are only English and Korean, and a name none of them places is work to
hand in, since a thing with a date on a course site is nearly always that.

A calendar event is an exam only when its name says so and nothing in it says it is a class meeting about
one ("Midterm review session"): otherwise it stays an event, which is nothing to do by its date.
"""

from __future__ import annotations

import re
import unicodedata

TO_HAND_IN, EXAM, OTHER, EVENT = "hand_in", "exam", "other", "event"
CHOICES = (TO_HAND_IN, EXAM, OTHER)  # what the user may say a thing is

# A place's own word for a kind that settles it, whatever the name says.
PLACE_SAYS = {"quiz": EXAM}

# Nothing to hand in and no exam: a roll call, a form, a request.
OTHER_WORDS = re.compile(
    r"regrade|re-grade|attendance|\bsurvey\b|\bparticipation\b|acknowledg|sign[- ]?up|check[- ]?in|\bpoll\b|team formation|integrity form|"
    r"course evaluation|\bfeedback form\b|출석|설문|강의 ?평가", re.I)
# An exam, a test or a quiz the student sits.
EXAM_WORDS = re.compile(
    r"\b(?:mid[- ]?terms?|final exam|exams?|examination|quiz(?:zes)?|tests?|prelims?|practical|finals|mt ?\d+)\b|^\s*final\s*(?:\(.*\))?\s*$|"
    r"중간 ?고사|기말 ?고사|시험|퀴즈|고사", re.I)
# Work about an exam is still work: a worksheet to review for one, corrections after one, a project called final.
NOT_AN_EXAM = re.compile(
    r"worksheet|corrections?|wrapper|\breview\b|reflection|\bproject\b|\bpaper\b|\breport\b|\bessay\b|\bdraft\b|unit tests?|test (?:cases?|plan|suite)|\btesting\b|"
    r"study guide|보고서|과제|숙제", re.I)
# A class meeting about an exam, on a calendar, is no exam.
MEETS = re.compile(r"\bsessions?\b|\bsection\b|\blecture\b|office hours?|\bprep\b|\bq ?& ?a\b|\bdiscussion\b|study group|복습|강의", re.I)


def sort_of(title, kind: str = "") -> str:
    """What sort of thing this is, from its name and the place's own word for its kind."""
    name = unicodedata.normalize("NFC", title if isinstance(title, str) else "")
    exam = bool(EXAM_WORDS.search(name)) and not NOT_AN_EXAM.search(name)
    if kind == "event":
        return EXAM if exam and not MEETS.search(name) and not OTHER_WORDS.search(name) else EVENT
    if OTHER_WORDS.search(name):
        return OTHER
    if kind in PLACE_SAYS or exam:
        return PLACE_SAYS.get(kind, EXAM)
    return TO_HAND_IN
