"""How one kind of a course's work is taken, by its syllabus: in the student's own time, or sat, as a quiz or as an exam (26 December 2026).

A course site files a tutorial's pretest as a "quiz", because it is answered in the site's quiz tool, and Noir took that word
for an exam. The user: "count as homework but Noir should know this by reading the syllabus that pre test and exams are
different". So, for a thing whose name leaves it in doubt (a quiz, a test, a pretest, whatever a site files as a quiz):

1. What the syllabus's sentences say of that kind: "Pretests are due before each tutorial", "a quiz at the start of section".
2. Else which part of the grade it is in: "Pretests 5%", beside "Midterms 45%".
3. Only where the syllabus says neither, its name: a pretest is work, a quiz or a test is sat.

What is sat is not all exams. The short quizzes a course writes in lecture stood among the user's midterms and their final, and
they said: "Not as exams". So a quiz is a quiz, and is an exam only where the grade makes it one (`_sat_as`): the quizzes count for as
much as all the course's exams together, or the grade holds them in one part with the exams. A test is an exam.

A midterm or a final is an exam whatever a syllabus says of its quizzes, and a problem set is work whatever tool it is answered in.

Code reads all of it. The built-in model was tried and is not asked: on 20 made-up syllabuses written by somebody who had not
seen this file, it was silent on 20 of the 39 things in doubt and wrong on two of the seven it did answer
(evals/school/syllabus-kinds). Nothing is asked of any place: a syllabus is read from what Noir read of the course already.
"""

from __future__ import annotations

import re
import unicodedata

from . import ai_lines, grading, sorts

HOMEWORK, QUIZ, EXAM = "homework", "quiz", "exam"
SAYS, PART, NAME = "says", "part", "name"  # how it was told: a sentence of the syllabus, a part of the grade, or its name alone

AS_EXAMS = 25        # percent of the grade: with no exam beside them, what a course's quizzes count for before they are its exams
MAX_LINES = 10       # of a syllabus, about one kind of work
MAX_LINE = 400       # characters of one of them
AFTER = 1            # sentences more after one that names it, in the same paragraph ("They are due before class.")
UNDER = 5            # sentences taken from the paragraph under a heading that names it

PRE = r"pre[- ]?(?:tests?|quiz(?:zes)?|exams?|labs?|class|lectures?|tutorials?|assessments?)"
# What a thing is called where its name leaves in doubt whether it is sat.
DOUBT = re.compile(rf"\b{PRE}\b|\bquiz(?:zes)?\b|\btests?\b|\bself[- ]?(?:checks?|tests?|assessments?)\b|\bcheck[- ]?(?:points?|ups?)\b|\bwarm[- ]?ups?\b|\bassessments?\b|퀴즈|테스트|시험|평가", re.I)
# What is sat by its name alone: no syllabus is asked about a midterm.
SAT = re.compile(r"\b(?:mid[- ]?terms?|exams?|examination|prelims?|practical|finals?|mt ?\d+)\b|\bbubble\b|\bscantron\b|중간\s?(?:고사|시험)|기말\s?(?:고사|시험)", re.I)
# What a name says is done beforehand.
BEFOREHAND = re.compile(rf"\b{PRE}\b|\bself[- ]?(?:check|test|assessment)|\bwarm[- ]?up|\bcheck[- ]?(?:point|up)|\breading (?:quiz|check)|\bsyllabus quiz|사전\s?(?:테스트|평가|시험|퀴즈)|예습", re.I)
# Work by its name, whatever tool a site has it answered in: a problem set filed as a quiz is a problem set.
WORK = re.compile(r"\b(?:home ?works?|hw|p ?sets?|problem sets?|assignments?|exercises?|worksheets?|essays?|papers?|projects?|reports?|responses?|journals?|discussions?|posts?|drafts?|readings?|labs?)\b|과제|숙제|연습|보고서", re.I)
# What is a quiz or a test by its name, however it is taken.
A_QUIZ = re.compile(r"quiz|\btests?\b|\bpre[- ]?tests?\b|퀴즈|테스트|시험", re.I)
# What is an exam once it is sat, by what a course calls it: a test, and never a quiz or a check.
A_TEST = re.compile(r"^(?:tests?|assessments?|시험|평가|테스트)$", re.I)
# A part of the grade that says nothing of what is in it: a course site's own first name for one, or a word for both.
SAYS_NOTHING = re.compile(r"^\W*(?:imported\s+)?(?:assignments?|assessments?|evaluations?|points?|online|other|misc\w*|graded (?:work|items)|course ?work|activities|canvas|과제|평가)\W*$", re.I)
# What sets two kinds of one name apart, where it stands right before the name: the reading quizzes from the quizzes in section.
APART = re.compile(r"(?i)\b(?:pre(?:lab|class|lecture|tutorial)|reading|practice|homework|syllabus|video|vocab(?:ulary)?|grammar|listening|section|tutorial|lab|lecture|concept|online|safety|pop|in[- ]class|take[- ]home)(?=[\s-]+$)")

# What a sentence says of when and how a thing is done. `OWN_TIME` and `IN_THE_ROOM` settle it; the other two only lean, and
# count where neither of those is there: an open-book quiz given in class is still sat, and homework may have no make-ups.
_MEETS = r"(?:class|lecture|lab|section|tutorial|discussion|recitation|seminar|session|meeting)"
OWN_TIME = re.compile(
    rf"\btake[- ]?homes?\b|\bat home\b|\bown (?:time|pace)\b|\bbefore (?:you (?:come|arrive|enter|get)\b|coming\b|we meet\b|the day\b|(?:each |every |the |your |our )?(?:next |first |start of |weekly )*{_MEETS}\b)|\boutside (?:of )?{_MEETS}\b|"
    r"\bunlimited\b|\bas (?:many|often)\b|\b(?:two|three|four|five|multiple|several|many|more than one|\d) (?:attempts|tries)\b|\bdue\b(?! to\b)|\bdeadline\b|\bby (?:sun|mon|tues|wednes|thurs|fri|satur)day\b|\bby (?:midnight|noon|\d{1,2}(?::\d\d)?\b(?!\.\d|%| ?percent| points?\b))|\bbefore (?:midnight|noon|\d{1,2}(?::\d\d)? ?[ap]\.?m)\b|"
    r"\bopens? (?:on|each|every)\b|\bcloses?\b|\bwhenever\b|\bfrom anywhere\b|\brepeat (?:it|them)\b|수업 전|까지 제출|집에서|여러 번", re.I)
LEANS_OWN = re.compile(r"\bopen[- ](?:book|notes?|resource|everything)\b|\b(?:for|on|by) (?:completion|completing|effort|participation)\b|\bcredit for (?:completing|trying|finishing)\b|\bonline\b|\bon (?:canvas|the course (?:web)?site)\b|\bretake\b|온라인|책을 봐도|오픈 ?북", re.I)
IN_THE_ROOM = re.compile(
    rf"(?<!not )\bin[- ]class\b|(?<!not )\bin (?:the |your |our )?(?:\w+ )?(?:{_MEETS}|classroom|room|testing (?:cent\w+|room))\b|\bin person\b|\bduring (?:the |your |our )?(?:\w+ )?(?:{_MEETS}|exam week|finals week)\b|\bon paper\b|"
    rf"\bat the (?:start|beginning|end) of (?:the |each |every |your |a |our )?(?:\w+ )?{_MEETS}\b|\b(?:first|last) (?:\w+ )?(?:\d+|five|ten|fifteen|twenty|thirty) minutes\b|\bclosed[- ](?:book|notes?)\b|\bproctor\w*|\blockdown\b|\bphoto id\b|\bstudent id\b|"
    r"\bblue ?books?\b|\bpencil\b|\bunannounced\b|\bdevices? away\b|\bscheduled individually\b|\bsat (?:in|at|on|during)\b|교실|강의실|수업 시작|감독", re.I)
LEANS_ROOM = re.compile(r"\bno make[- ]?ups?\b|\b(?:cannot|can't|not) (?:be )?ma(?:de|ke) (?:it |them |one )?up\b|\bno (?:notes|calculators?|phones?)\b|\bwithout (?:notes|calculators?|phones?)\b|\bhandwritten notes\b|볼 수 없", re.I)
# A line that labels what stands under it in the same paragraph ("Section warm-up (2% of grade):").
LABEL = re.compile(r"^.{2,90}:$")
# Work handed in where a class begins is not sat there: "Pretests are due at the start of tutorial".
HANDED = re.compile(rf"(?i)\b(?:due|submit\w*|clos\w+|finish\w*|complet\w+|(?:turn|hand)(?:ed)? (?:it |them )?in)\b[^.;,]{{0,20}}?\b(?:at|by|before|in) (?:the )?(?:(?:start|beginning|end) of )?(?:the |each |every |your )?(?:\w+ )?{_MEETS}\b")


def _plain(text) -> str:
    return unicodedata.normalize("NFC", text if isinstance(text, str) else "")


def _flat(text) -> str:
    """Two words that are one, as one, however they were typed ("pre-test", "pre test", "Pretest"), and a short form as its word ("Tut 12")."""
    joined = re.sub(r"(?i)\b(pre|self|warm|check)[\s-]+(?=(?:test|quiz|exam|lab|class|lecture|tutorial|assessment|check|up|point)s?\b|quizzes\b)", r"\1", _plain(text))
    return re.sub(r"(?i)\btut\b", "tutorial", joined)


def _stem(word: str) -> str:
    word = re.sub(r"[\s-]+", " ", word.lower()).strip()
    return word[:-3] if word.endswith("zzes") else word[:-1] if re.search(r"[a-z]s$", word) and not word.endswith("ss") else word


def called(title, kind: str = "", group: str = "") -> list[str]:
    """The words a syllabus may know this kind of work by, the likeliest first ("pretest"), where its name leaves in doubt how it
    is taken. Nothing where the name settles it: a midterm, a problem set, a roll call. `group`: the part of the grade it is in at
    its place, which may be the only thing that calls it a quiz ("Chapter 3", among the "Quizzes")."""
    name = _flat(title)
    if sorts.OTHER_WORDS.search(name) or sorts.NOT_AN_EXAM.search(name) or (SAT.search(name) and not BEFOREHAND.search(name)):
        return []
    found = [hit.group() for hit in DOUBT.finditer(name)]
    if found:
        return [_stem(found[-1])]
    among = DOUBT.findall(_flat(group)) if not SAYS_NOTHING.match(_plain(group)) and not SAT.search(_flat(group)) else []
    if among:
        return [_stem(among[-1])]
    if kind != "quiz" or WORK.search(name):
        return []
    # Filed as a quiz under a name of the course's own: by that name ("Ready Check 5"), else by the site's word ("Week 6").
    own = _stem(" ".join(re.findall(r"[^\W\d_]+", name)))
    return ([own] if 1 < len(own.split()) < 5 else []) + ["quiz"]


def _before(line: str, word: str) -> list[str]:
    """For each time a line names that kind of work: what sets it apart from another of the name, or "" where nothing does."""
    if not re.match(r"[a-z]", word):
        return [""] * line.count(word)
    return [(APART.search(line[max(0, hit.start() - 30):hit.start()]) or [""])[0].strip().lower().replace("-", " ") for hit in re.finditer(rf"(?i)\b{re.escape(word)}(?:zes|s)?\b", line)]


def which(title, word: str) -> str:
    """What sets this kind apart: "prelab" of a "Pre-lab quiz 3", "tutorial" of a "Tut 12 Pretest". "" where nothing in its name does."""
    return (_before(re.sub(r"\b[\d.#]+\b[:\s]*", "", _flat(title)), word) or [""])[0]


def about(told: list[tuple[bool, str]], word: str, apart: str = "", under_it: bool = False) -> list[str]:
    """The sentences of a syllabus that speak of one kind of work, as they stand: each that names it with the one after it, and
    what stands under a heading that names it, or under a line that labels a part of a paragraph with it. `told`: its paragraphs, each (whether it is a heading, its words). `apart`: what
    sets the kind apart (`which`): a syllabus with reading quizzes at home and quizzes in section speaks of two, and only the
    sentences of this one are handed back, else those of the name by itself; and for one with nothing to set it apart, whatever there is. `under_it`: only what stands
    under its own heading or label, which describes it, where a sentence elsewhere may name it only in passing."""
    kinds: dict[str, list[str]] = {}
    under = None  # the kind the heading above names, while its paragraph is still to come
    for head, text in told if word else []:
        if head:
            text = " ".join(text.split())
            named = _before(_flat(text), word)
            under = named[0] if named and not grading.A_SHARE.search(text) else None
            continue
        held, left, own = "", 0, None  # the kind the last sentence named, and how many more sentences are taken as being about it
        first = under is not None  # the first line under what names it is about it, whatever else it speaks of ("After the reading, answer ...")
        if under is not None:
            held, left, own, under = under, UNDER, under, None
        for line in ai_lines.sentences("\n".join(" ".join(one.split()) for one in text.split("\n"))):
            named = _before(_flat(line), word)
            if LABEL.match(line) and (named or grading.A_SHARE.search(line)):
                held, left, first = (apart if apart in named else named[0], UNDER, True) if named else ("", 0, False)
                own = held if named else None
                continue
            if named:
                held, left = apart if apart in named else named[0], max(left, AFTER + 1)
            elif left and not first and (SAT.search(line) or DOUBT.search(line) or WORK.search(line)):
                left = 0  # on to its exams, or to another kind of work ("Reports are due at the start of lab")
            first = False
            if left:
                left -= 1
                if (not under_it or held == own) and line[:MAX_LINE] not in kinds.setdefault(held, []):
                    kinds[held].append(line[:MAX_LINE])
    return (kinds.get(apart) or kinds.get("") or ([] if apart else [line for lines in kinds.values() for line in lines]))[:MAX_LINES]


def _of_it(line: str, word: str) -> str:
    """A sentence without what it says of the exams beside: "a pretest you complete online, while the midterms are sat in person"."""
    if not SAT.search(line):
        return line
    parts = re.split(r"[,;:—–]\s*(?=(?:while|whereas|but|and|unlike)\b)|;|\s(?=(?:while|whereas)\s)", line)
    mine = [part for part in parts if not SAT.search(part) or _before(_flat(part), word)]
    return " ".join(mine) if len(parts) > 1 else line


def _without_others(line: str, word: str, apart: str) -> str:
    """A sentence without the names of the other kinds: "in-class quizzes or reading quizzes" says nothing of a reading quiz by "in-class"."""
    if not apart or not re.match(r"[a-z]", word):
        return line
    named = lambda hit: "" if (_before(hit.group(), word) or [apart])[0] not in ("", apart) else hit.group()  # noqa: E731
    return re.sub(rf"(?i)[\w-]+(?:[ -][\w-]+)?[ -]{re.escape(word)}(?:zes|s)?\b", named, line)


def said_in(lines: list[str], word: str = "", apart: str = "") -> tuple[str, str]:
    """What the sentences about a kind of work say of how it is taken, with the first of them that says it: ("homework",
    "Pretests are due before class."). ("", "") where they say neither, or both."""
    read = [(line, HANDED.sub("due", _without_others(_of_it(line, word), word, apart))) for line in lines]
    for own, room in ((OWN_TIME, IN_THE_ROOM), (LEANS_OWN, LEANS_ROOM)):
        mine, theirs = [line for line, text in read if own.search(text)], [line for line, text in read if room.search(text)]
        if mine or theirs:
            return ("", "") if mine and theirs else (HOMEWORK, mine[0]) if mine else (EXAM, theirs[0])
    return "", ""


def _of_part(name: str) -> str:
    name = _plain(name)
    if not name.strip() or SAYS_NOTHING.match(name):
        return ""
    if BEFOREHAND.search(name):
        return HOMEWORK
    if SAT.search(name) and not sorts.NOT_AN_EXAM.search(name):
        return EXAM if sorts.exams_part(name) else ""
    return "" if DOUBT.search(name) else HOMEWORK


def part_says(title, group, parts: list[dict]) -> tuple[str, str]:
    """What the parts of the grade say of a thing: ("homework", "Pretests") where it is in one that has no exam in its name,
    ("exam", "Exams") where it is in the exams' own. By the syllabus's parts first, then the part it is in at the course site.
    ("", "") where neither says: a part that is the quizzes' or the tests' own says only what they are called."""
    flat = [{**part, "name": _flat(part["name"]), "said": part["name"], **({"of": _flat(part["of"])} if part.get("of") else {})} for part in parts]
    for name in (title, group):
        part = grading.part_for(_flat(name), flat) if isinstance(name, str) and name.strip() else None
        said = _of_part(part.get("of") or part["name"]) if part else ""
        if said:
            return said, part["said"]
    said = _of_part(group) if isinstance(group, str) and grading._words(_flat(group)) & grading._words(_flat(title)) else ""
    return (said, group) if said else ("", "")


def of_part(part: str, told: list[tuple[bool, str]] = (), parts: list[dict] = ()) -> dict:
    """How everything in one part of the grade is taken, for a thing the user put there: {"as", "by", "words"}. By the part's own name
    ("Final exam", "Problem sets"), and for one that is the quizzes' or the tests', by what the syllabus says of those."""
    said = _of_part(part)
    return {"as": said, "by": PART, "words": part} if said else read(part, "", part, told, parts) or {"as": HOMEWORK, "by": PART, "words": part}


def by_name(title) -> str:
    """What a name says where the syllabus says nothing: work done beforehand is work, a quiz or a test is sat."""
    name = _plain(title)
    return HOMEWORK if BEFOREHAND.search(name) else EXAM if re.search(r"\bquiz(?:zes)?\b|\btests?\b|퀴즈|테스트|시험", name, re.I) else HOMEWORK


def _sat_as(found: dict, word: str, title, group: str, parts: list[dict]) -> dict:
    """A thing that is sat, as the quiz or the exam it is, with what of the grade says which. A quiz, unless the course calls it a
    test, the grade holds it in one part with the exams, or its quizzes count for as much as all the exams beside them."""
    if A_TEST.match(word):
        return found
    exams = lambda name: bool(SAT.search(name)) and not sorts.NOT_AN_EXAM.search(name)  # noqa: E731
    if exams(_plain(group)):
        return {"as": EXAM, "by": PART, "words": group}
    named = [(part, _before(_flat(part.get("of") or part["name"]), word)) for part in parts]
    named = [(part, kinds[0]) for part, kinds in named if kinds]
    together = next((part["name"] for part, _ in named if exams(part.get("of") or part["name"])), "")
    if together:
        return {"as": EXAM, "by": PART, "words": together}
    if not named:
        return {**found, "as": QUIZ}
    # The part of its own kind of quiz where the grade names that kind, else all its quizzes together.
    apart = which(title, word) or which(group, word)
    mine = [part for part, kind in named if apart and kind == apart] or [part for part, _ in named]
    share = sum(float(part["weight"]) for part in mine)
    beside = sum(float(part["weight"]) for part in parts if exams(part.get("of") or part["name"]))
    names = [part["name"] for part in mine]
    words = f"{' and '.join([', '.join(names[:-1]), names[-1]] if len(names) > 1 else names)}, {share:g}% of the grade"
    return {"as": EXAM if share >= max(beside, AS_EXAMS) else QUIZ, "by": PART, "words": words}


def read(title, kind: str = "", group: str = "", told: list[tuple[bool, str]] = (), parts: list[dict] = ()) -> dict | None:
    """How a thing in doubt is taken, and how that was told: {"as": "homework", "quiz" or "exam", "by": "says", "part" or "name",
    "words": the sentence, or the part of the grade}. None where its name leaves nothing in doubt."""
    found = _read(title, kind, group, list(told), list(parts))
    return _sat_as(found[0], found[1], title, group if isinstance(group, str) else "", list(parts)) if found and found[0]["as"] == EXAM else found[0] if found else None


def _read(title, kind: str, group: str, told: list[tuple[bool, str]], parts: list[dict]) -> tuple[dict, str] | None:
    """Whether a thing in doubt is work done in the student's own time or is sat ("exam"), with the word it was known by."""
    words = called(title, kind, group)
    if not words:
        return None
    for word in words:
        apart = which(title, word) or which(group, word)  # "R-12" is a reading quiz by the part it is in
        for described in (True, False):  # what stands under its own label first
            how, line = said_in(about(told, word, apart, described), word, apart)
            if how:
                return {"as": how, "by": SAYS, "words": line}, word
    how, part = part_says(title, group, parts)
    return ({"as": how, "by": PART, "words": part} if how else {"as": by_name(title if DOUBT.search(_flat(title)) or WORK.search(_flat(title)) else f"{title} {words[-1] if kind != 'quiz' else ''}"), "by": NAME, "words": ""}), words[0]
