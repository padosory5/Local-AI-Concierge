"""A course's grade from what the course site shows the student: Noir's own sum, and the breakdown a syllabus gives.

The user, 23 December 2026: "I can't see my overall score still", and Noir should "read the syllabus -> find
assignments how much they weight for this class". Two things here, both plain arithmetic and reading by code,
with no model:

- `own_sum`: where a course site shows a student each score and no total of its own (many courses hide it),
  the score so far worked out the way the site works its own out: each part of the grade is the points earned
  over the points possible of what was graded, and the parts are put together by their weights where the
  course has them, else every point counts alike. It is said as Noir's sum wherever it shows, with how many
  graded things it is made of, and never as the course's own. What it can't know (a rule only the instructor
  keeps, a grade not posted yet) is not in it.
- `weights_in`: the parts of the grade a syllabus lists with their shares ("Homework 20%"), found only where
  they come to a hundred. A grading scale ("A: 93-100%") is not one, and neither is a penalty ("10% a day").
- `schemes_in` (25 December 2026): a syllabus that lists more than one way to work the grade out ("Grading scheme 1",
  "Grading scheme 2", "your grade will be based on the higher"), each a list of its own that comes to a hundred. The
  user's own course did, Noir read the first list alone, and they asked whether it had used the best one: "I shouldn't
  mention these kind of stuffs". A part may say which of its scores count ("Highest essays 35%", "Best 2 of 3
  quizzes") or that the lowest is dropped; code works every scheme out and says which one is the higher.
- `place` (26 December 2026): which part of the grade a thing is in is also what it is called. The user: "if Noir understand
  that this assignment is one of these assignments on syllabus it organizes into that listed category", and where it is not
  listed, "thats when the user gets to choose". So a part is found by its name, by the part of the grade the course site keeps
  the thing in, or by that one's share where the names differ (`groups_to`), and a thing the syllabus lists nothing for is in
  none: a quiz is not an exam for want of a better part.
"""

from __future__ import annotations

import re

MAX_PARTS = 16
A_SHARE = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d{1,2})?)\s*(?:%|percent\b|퍼센트)", re.I)
# A grading scale's line ("93-100%", "at least 90%"), which is no part of the grade. "Midterm 1 - 20%" is one: a scale's two numbers are both two digits or more.
A_RANGE = re.compile(r"\d{2,3}(?:\.\d+)?\s*%?\s*(?:-|–|—|to)\s*\d{2,3}(?:\.\d+)?\s*%|[<>≥≤]|\bat least\b|\bor (?:above|below|higher|lower)\b|\bbelow\b|\babove\b", re.I)
OF_THE_GRADE = re.compile(r"(?i)\bof (?:your |the )?(?:final |course |total |overall )?grade\b")
SAYS_SO = re.compile(r"(?i)(?:\s+(?:is|are|will|will be|counts?|for|worth|makes? up|accounts?))+$")
A_LETTER = re.compile(r"^\s*(?:[A-F][+-]?|\d\.\d)\s*$")
NOT_A_PART = re.compile(r"\b(?:per|a|each|every)\s+(?:day|hour|week|class)\b|\bpenalt|\bdeduct|\blate\b|\bbonus\b|\bextra credit\b|\bcurve\b|\bdrop", re.I)
# Something beside the graded work of its name: the practice midterm is no midterm, the solutions to a homework no homework.
BESIDE = re.compile(r"(?i)\b(?:samples?|practice|mock|optional|ungraded|solutions?)\b|모의|선택")
MAX_LABEL = 80
MAX_SCHEMES = 6
NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
A_COUNT = r"\d{1,2}|one|two|three|four|five"
# What a part's own line says is dropped ("Quizzes 15%, lowest quiz dropped", "drop the two lowest"): a rule of that part, not a penalty.
A_DROP = re.compile(rf"(?i)\b(?:(?:the\s+|your\s+)?(?:({A_COUNT})\s+)?(?:lowest|worst)(?:\s+({A_COUNT}))?(?:\s+[\w-]+){{0,3}}?\s+(?:(?:is|are|will be|gets?)\s+)?dropped|drop(?:s|ped|ping)?\s+(?:the\s+|your\s+)?(?:({A_COUNT})\s+)?(?:lowest|worst)(?:\s+({A_COUNT}))?(?:\s+(?!and\b|or\b)[\w-]+){{0,2}})")
# A part that says which of its scores count: "Highest essays", "Best 2 of 3 quizzes", "Lower midterm". "Top" only with
# a number: "Top Hat participation" is a clicker's name.
A_PICK = re.compile(rf"(?i)^(?:(highest|best|higher|better|lowest|lower|worst)\s+(?:({A_COUNT})\s+)?|top\s+({A_COUNT})\s+)(?:(?:out\s+)?of\s+(?:the\s+|your\s+)?(?:{A_COUNT})\s+)?(?:of\s+(?:the\s+|your\s+)?)?(\S.*)$")
# The same said after the name, in brackets or behind a comma: "Quizzes (best 2 of 3) 20%", "Midterms, higher of the two counts". Read as nothing
# until 26 December 2026: every score counted, and nothing said that a rule was passed over.
A_PICK_BESIDE = re.compile(rf"(?i)(?:\(|,|\s[-–—])\s*(?:only\s+)?(?:the\s+|your\s+)?(highest|best|higher|better|top)\s+(?:({A_COUNT})\b)?(?:\s*(?:out\s+)?of\s+(?:the\s+|your\s+)?(?:{A_COUNT})\b)?(?:\s+(?!and\b|or\b)[^\W\d_][\w-]*){{0,4}}\s*(?:\)|(?=[:%,]|\d+(?:\.\d+)?\s*%|$))")
MOST_COUNTED = 60  # "best 24 of 26 clicker days"
# What names one way of several to work the grade out, and what says the higher of them counts.
A_SCHEME = re.compile(r"(?i)\b(?:scheme|option|method|plan|formula|alternative|version)\s*#?\s*(?:\d{1,2}|[A-D]|[ivx]{1,4}|one|two|three|four)\b")
# (Of the ways, not of a part's own scores: "The higher midterm counts more." And never where the student is the one who picks.)
THE_HIGHER = re.compile(r"(?i)\bwhichever\b|\b(?:higher|highest|best|better|greater|larger|maximum)\b(?!\s+(?:\w+\s+)?(?:mid-?terms?|exams?|quiz(?:zes)?|tests?|homeworks?|labs?|essays?|papers?|projects?|assignments?|scores? (?:on|of|for)))")
THEY_CHOOSE = re.compile(r"(?i)\b(?:you|students?|your)\b[^.]*\b(?:choose|choice|pick|select|elect|opt)\b|\b(?:choose|pick|select)\s+(?:one|either|which|between)\b")


def _number(value) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and -1e9 < value < 1e9 else None


def _graded(group: dict) -> list[tuple[float, float, str]]:
    """What counts in one part of the grade: (score, points possible, id) of each thing with a grade posted."""
    rows = []
    for one in group.get("assignments") if isinstance(group.get("assignments"), list) else []:
        if not isinstance(one, dict) or one.get("omit") is True or one.get("grading_type") == "not_graded":
            continue
        mine = one.get("submission") if isinstance(one.get("submission"), dict) else {}
        score, points = _number(mine.get("score")), _number(one.get("points_possible"))
        if mine.get("excused") is True or mine.get("workflow_state") != "graded" or score is None or points is None or points < 0:
            continue
        rows.append((score, points, str(one.get("id"))))
    return rows


def _dropped(rows: list, rules, best: bool = False) -> list:
    """The rows left once a part's own rules dropped its lowest or highest scores: never the last one, never one the rule says is
    kept. By share of the points; or, for a course site's own rule (`best`), the ones whose going leaves the highest score (for its
    highest, the lowest), which is how the site does it: of 80 of 100, 1 of 5 and 40 of 100 the 40 goes, not the 1 of 5 that weighs
    nothing (review, 26 December 2026)."""
    if not isinstance(rules, dict):
        return rows
    kept = {str(ident) for ident in rules.get("never_drop")} if isinstance(rules.get("never_drop"), list) else set()
    share = lambda row: row[0] / row[1] if row[1] > 0 else float("inf")  # noqa: E731
    for name, lowest in (("drop_lowest", True), ("drop_highest", False)):
        count = rules.get(name)
        count = count if isinstance(count, int) and not isinstance(count, bool) and 0 < count < 50 else 0
        if best and count:
            rows = _best_kept(rows, count, kept, lowest)
            continue
        for _ in range(count):
            free = [row for row in rows if row[2] not in kept and row[1] > 0]
            if len(rows) <= 1 or not free:
                break
            rows = [row for row in rows if row is not (min if lowest else max)(free, key=share)]
    return rows


def _best_kept(rows: list, count: int, held: set, lowest: bool) -> list:
    """The rows left when `count` of those that may go are dropped so the rest come to the most (`lowest`), or to the least."""
    always, free = [row for row in rows if row[2] in held], [row for row in rows if row[2] not in held]
    most = max(0 if always else 1, len(free) - count)
    if most >= len(free) or sum(row[1] for row in rows) <= 0:
        return rows
    ratio = lambda some: sum(row[0] for row in some) / sum(row[1] for row in some) if sum(row[1] for row in some) > 0 else 0.0  # noqa: E731
    left, at = rows, ratio(rows)
    for _ in range(40):  # what a row adds over the ratio so far; a few rounds settle it
        chosen = always + sorted(free, key=lambda row: row[0] - at * row[1], reverse=lowest)[:most]
        now = ratio(chosen)
        if left is not rows and abs(now - at) < 1e-12:
            break
        left, at = chosen, now
    return [row for row in rows if any(row is one for one in left)]


def own_sum(course: dict) -> dict | None:
    """The score so far in a course, from the scores the site shows: {"score": "87.3", "graded": 14}. None where nothing
    graded counts, or where it can't be put together (weights that come to nothing)."""
    parts, graded = [], 0
    for group in course.get("groups") if isinstance(course.get("groups"), list) else []:
        if not isinstance(group, dict):
            continue
        rows = _dropped(_graded(group), group.get("rules"), best=True)
        earned, possible = sum(row[0] for row in rows), sum(row[1] for row in rows)
        # A part whose things are worth no points holds bonuses: they count where every point counts alike, and weigh nothing by weights.
        if rows and (possible > 0 or course.get("weighted") is not True):
            parts.append((earned, possible, _number(group.get("weight")) or 0.0))
            graded += len(rows)
    if not parts or sum(part[1] for part in parts) <= 0:
        return None
    if course.get("weighted") is True:
        weights = sum(weight for _, _, weight in parts if weight > 0)
        if weights <= 0:
            return None
        # Weights that come to less than a hundred stand for the whole; ones that come to more (extra credit) are what they are.
        score = sum(weight * earned / possible for earned, possible, weight in parts if weight > 0) / min(weights, 100) * 100
    else:
        score = sum(earned for earned, _, _ in parts) / sum(possible for _, possible, _ in parts) * 100
    return {"score": f"{score:.1f}", "graded": graded} if 0 <= score < 1000 else None


def _line(block: dict) -> list[str]:
    """One block's words as the cells a share can be read from: a table's rows each, else the block's own line."""
    if block.get("kind") == "table":
        return [" | ".join(" ".join(run.get("t", "") for run in cell if not run.get("hidden")).strip() for cell in row) for row in block.get("rows", []) if isinstance(row, list)]
    return ["".join(run.get("t", "") for run in block.get("runs", []) if not run.get("hidden")).strip()]


def _number_said(*words) -> int:
    said = next((word for word in words if word), "")
    return NUMBERS.get(said.lower(), int(said) if said.isdigit() else 1) if said else 1


def _label(line: str) -> str:
    """A part's name from its line: no share, nothing in brackets, no "of the grade", no words that only say so."""
    label = A_SHARE.sub(" ", line)
    label = re.sub(r"\((?:[^()]*)\)", " ", label)  # what a line adds in brackets ("(lowest dropped)") is not the part's name
    # A dash between two parts of a line goes; one inside a word is the course's own spelling ("In-class quizzes").
    label = " ".join(re.sub(r"[|:=•·*–—]+|(?<!\w)-+|-+(?!\w)", " ", OF_THE_GRADE.sub(" ", label)).split()).strip(" .,;")
    return re.sub(r"(?i)^(?:the|your|each)\s+", "", SAYS_SO.sub("", label)).strip(" .,;")


def _extras(line: str, label: str) -> dict:
    """What a part's own line says of which of its scores count: the lowest dropped, or only the best (or worst) of them."""
    extras: dict = {}
    dropped = A_DROP.search(line)
    if dropped:
        extras["drop"] = min(_number_said(*dropped.groups()), 20)
    beside = None if dropped else A_PICK_BESIDE.search(line)
    if beside and label:
        return {"pick": "best", "count": min(_number_said(beside.group(2)), MOST_COUNTED), "of": label}
    picked = A_PICK.match(label)
    if picked and re.search(r"[^\W\d_]", picked.group(4)):
        which = (picked.group(1) or "top").lower()
        extras.update(pick="worst" if which in ("lowest", "lower", "worst") else "best", count=min(_number_said(picked.group(2), picked.group(3)), MOST_COUNTED), of=picked.group(4).strip(" .,;"))
    return extras


def _share(line: str) -> tuple[str, float, dict] | None:
    """A part of the grade and its share, from a line that names one of each and nothing else that reads like a share;
    with what the line says of which of the part's scores count."""
    # A line that says it in its first sentence and goes on ("Exams count for 60% of your grade. The rest of this page ...").
    first = re.match(r"(.{4,120}?%[^.%]{0,40}\bgrade)\.\s+\S", line)
    if first and len(A_SHARE.findall(first.group(1))) == 1:
        line = first.group(1)
    found = A_SHARE.findall(line)
    if len(found) > 1:
        # What each of several is worth, in brackets after the part's own share ("Field exams 40% (2 of them, 20% each)").
        outside = re.sub(r"\([^()]*\)", " ", line)
        if len(A_SHARE.findall(outside)) == 1:
            line, found = " ".join([outside, *(inside for inside in re.findall(r"\([^()]*\)", line) if not A_SHARE.search(inside))]), A_SHARE.findall(outside)
    if len(found) != 1 or A_RANGE.search(line) or NOT_A_PART.search(A_DROP.sub(" ", line)):
        return None
    label = _label(A_PICK_BESIDE.sub(" ", A_DROP.sub(" ", line)) if not A_DROP.search(line) else A_DROP.sub(" ", line))
    share = float(found[0])
    if A_SCHEME.match(label):
        return None  # "Method 2: 40% from ...": one way to work a part out, and no part of the grade
    if not label or len(label) > MAX_LABEL or A_LETTER.match(label) or not 0 < share <= 100 or not re.search(r"[^\W\d_]", label):
        return None
    return label, share, _extras(line, label)


def _lines(blocks) -> list[str]:
    """Every line a share could be read from, in the page's order."""
    return [line for block in (blocks if isinstance(blocks, list) else []) if isinstance(block, dict) for line in _line(block)]


def _found(lines: list[str]) -> list[tuple]:
    """Each line that names one part and one share: (name, share, where it stands among the lines, what it says of its scores)."""
    found = []
    for at, line in enumerate(lines, 1):
        one = _share(line) if line else None
        if one:
            found.append((one[0], one[1], at, one[2]))
    return found


_as_part = lambda one: {"name": one[0], "weight": f"{one[1]:g}", **one[3]}  # noqa: E731
# Which of a page's lists that come to a hundred is the grade's own. A rubric's lines do too ("Thesis 25%, Evidence 25%"), and so do the
# parts of one project: the longest list was taken for the course's, whatever it was of (review, 26 December 2026).
A_RUBRIC = re.compile(r"(?i)\brubric|(?<!grading )(?<!evaluation )(?<!assessment )\bcriteri(?:a|on)\b|\b(?:essays?|papers?|projects?|reports?|presentations?|posts?|labs?|assignments?|homework)\b[^.]{0,40}\b(?:is|are|will be)\s+(?:graded|marked|scored|assessed)\b"
                      r"(?!\s+(?:in|through|via|by the|on (?:gradescope|canvas|completion|time|effort|a curve)))|\byour (?:essay|paper|project|report|presentation|lab)s? grade\b|\b(?:project|paper|essay|presentation|report|lab section)\s+(?:grad\w+|breakdown|guidelines?|requirements?)|\bgrading (?:of|for) (?:the |your |each )?(?:essay|paper|project|report|presentation|lab)")
THE_GRADE = re.compile(r"(?i)\bgrad(?:e|es|ing)\b|\bbreakdown\b|\bevaluation\b|\bassessment\b|\bweight(?:s|ing|ed)?\b|성적|평가")
COURSEWORK = re.compile(r"(?i)\b(?:homeworks?|hw|assignments?|problem sets?|psets?|exams?|midterms?|finals?|quiz(?:zes)?|tests?|labs?|laborator\w+|participation|attendance|discussions?|projects?|papers?|essays?|readings?|worksheets?|sections?|clickers?|pre-?labs?|warm-?ups?|studio|recitations?)\b|과제|숙제|중간|기말|시험|출석|퀴즈|발표|참여")


AN_EXAM = re.compile(r"(?i)\b(?:exams?|mid-?terms?|quiz(?:zes)?|tests?|finals?(?!\s+(?:papers?|projects?|drafts?|reports?|presentations?|versions?)))\b|중간|기말|시험|퀴즈")


def _of_the_grade(lines: list[str], run: list[tuple]) -> tuple[int, int]:
    """How much a list that comes to a hundred looks like the whole grade's: what the lines over it say it is, nearest first, and
    whether its parts are what a course is made of. Below nothing: it is some one thing's rubric."""
    said, looked = 0, 0
    for at in range(run[0][2] - 1, 0, -1):
        line = lines[at - 1].strip()
        if not line:
            continue
        said = -1 if A_RUBRIC.search(line) else 1 if THE_GRADE.search(line) else 0
        looked += 1
        if said or looked == 3:
            break
    # Exams beside other work are no one thing's pieces, whatever a line over them says of how the homework is marked.
    exams = [bool(AN_EXAM.search(one[0])) for one in run]
    if said < 0 and any(exams) and any(COURSEWORK.search(one[0]) for one, sat in zip(run, exams) if not sat):
        said = 0
    return said, int(of_coursework([{"name": one[0]} for one in run]))


def of_coursework(parts: list[dict]) -> bool:
    """Whether the parts of a list are what a course's grade is made of (homework, exams, labs), and not the pieces of one thing."""
    known = sum(1 for part in parts if COURSEWORK.search(part["name"]))
    return known >= 2 or known == len(parts)


def _without_inner(found: list[tuple]) -> list[tuple]:
    """Lines standing together, less a part whose own pieces follow it and come to its share ("Exams 60%, Midterm 1 20%, Midterm 2 20%,
    Final 20%"): the pieces are what each counts for. As they were where that doesn't make the whole come to a hundred."""
    if abs(sum(one[1] for one in found) - 100) < 0.51:
        return found
    left, at = [], 0
    while at < len(found):
        total, upto = 0.0, at + 1
        while upto < len(found) and total < found[at][1] - 0.01:
            total, upto = total + found[upto][1], upto + 1
        if upto - at > 2 and abs(total - found[at][1]) < 0.01:
            left += found[at + 1:upto]
            at = upto
        else:
            left.append(found[at])
            at += 1
    return left if len(left) >= 2 and abs(sum(one[1] for one in left) - 100) < 0.51 else found


def weights_in(blocks: list[dict]) -> list[dict]:
    """The parts of the grade a syllabus lists with their shares, in its own order: [{"name", "weight"}], a part that says
    which of its scores count with that too ("pick", "count", "of"; "drop"). Only a run of lines that comes to a hundred
    is one, and never one that is some single thing's rubric: of several, the one the page says is the grade's, else the one
    made of what a course is made of, else the longest. Else every such line on the page, when those come to it."""
    lines = _lines(blocks)
    found = _found(lines)
    together: list[list] = []
    for one in found:  # the parts stand together: a line or two of other words between them at most
        if together and one[2] - together[-1][-1][2] <= 2:
            together[-1].append(one)
        else:
            together.append([one])
    runs = []
    for group in together:
        whole = _without_inner(group)
        if whole is not group and len(whole) <= MAX_PARTS:
            runs.append(whole)
            continue
        for first in range(len(group)):
            total = 0.0
            for upto in range(first, min(len(group), first + MAX_PARTS)):
                total += group[upto][1]
                if abs(total - 100) < 0.51 and upto > first:
                    runs.append(group[first:upto + 1])
    if not runs and 2 <= len(found) <= MAX_PARTS and abs(sum(one[1] for one in found) - 100) < 0.51:
        runs = [found]
    told = [(_of_the_grade(lines, run), run) for run in runs]
    told = [(how, run) for how, run in told if how[0] >= 0]
    best = max(told, key=lambda one: (one[0], len(one[1])), default=((0, 0), []))[1]
    return [_as_part(one) for one in best]


def _text_blocks(text) -> list[dict]:
    lines = [line.strip() for line in text.splitlines()] if isinstance(text, str) else []
    return [{"kind": "p", "runs": [{"t": line}]} for line in lines if line][:4000]


def weights_in_text(text) -> list[dict]:
    """The same, from a file's words (a syllabus kept as a PDF): each of its lines is read as a line of its own, since a
    file's table comes out as one row a line."""
    return weights_in(_text_blocks(text))


def _heading(lines: list[str], at: int, taken: set[int]) -> tuple[str, int]:
    """What names the list that begins at line `at`: the line or two before it, where one names a scheme; and which line that is."""
    for before in (at - 1, at - 2):
        line = lines[before - 1].strip() if 1 <= before <= len(lines) and before not in taken else ""
        if line and A_SCHEME.search(line) and len(line) <= MAX_LABEL + 20 and not A_SHARE.search(line):
            return line.strip(" :.-–—")[:MAX_LABEL], before
    return "", 0


def _columns(lines: list[str]) -> tuple[list[list[dict]], list[str], set[int]] | None:
    """Schemes set side by side: lines that each name one part and a share for every scheme ("Homework 10% 10%"), where each
    column comes to a hundred. Hands back each column's parts, their names where the line before gives them, and the lines taken."""
    rows = []  # (label, shares, at)
    for at, line in enumerate(lines, 1):
        shares = [float(one) for one in A_SHARE.findall(line)] if line else []
        label = _label(line) if len(shares) >= 2 and not A_RANGE.search(line) and not NOT_A_PART.search(line) else ""
        if label and len(label) <= MAX_LABEL and re.search(r"[^\W\d_]", label) and all(0 <= share <= 100 for share in shares):
            rows.append((label, shares, at))
    for first in range(len(rows)):
        wide = len(rows[first][1])
        if wide > MAX_SCHEMES:
            continue  # (a table that wide is more likely a grid of something else)
        for upto in range(first + 1, min(len(rows), first + MAX_PARTS)):
            if len(rows[upto][1]) != wide or rows[upto][2] - rows[upto - 1][2] > 1:
                break
            run = rows[first:upto + 1]
            if all(abs(sum(row[1][column] for row in run) - 100) < 0.51 for column in range(wide)):
                head = lines[run[0][2] - 2] if run[0][2] >= 2 else ""
                names = [found.group(0) for found in A_SCHEME.finditer(head)]
                parts = [[{"name": row[0], "weight": f"{row[1][column]:g}", **_extras("", row[0])} for row in run if row[1][column] > 0] for column in range(wide)]
                return parts, names if len(names) == wide else [], {row[2] for row in run} | ({run[0][2] - 1} if len(names) == wide else set())
    return None


def schemes_in(blocks: list[dict]) -> dict | None:
    """Every way a syllabus lists to work the grade out, where it lists more than one: {"schemes": [{"name", "parts"}],
    "rule"}. Each is a list of its own that comes to a hundred, one after another or side by side. They are taken for
    ways of working out the same grade only where the page says so: each list is headed as a scheme ("Grading scheme
    2", "Option B"), or a line beside them says the higher counts. `rule` is "best" where one does, else "": the page
    never said which counts, and the first is the one used. None where the page lists one way, or none."""
    lines = _lines(blocks)
    side = _columns(lines)
    if side:
        runs, names, taken = side[0], side[1], side[2]
        spans = (min(taken), max(taken))
    else:
        found, groups, first = _found(lines), [], 0
        while first < len(found):  # lists one after another, each coming to a hundred by itself
            total, hit = 0.0, None
            for upto in range(first, min(len(found), first + MAX_PARTS)):
                if upto > first and found[upto][2] - found[upto - 1][2] > 2:
                    break
                total += found[upto][1]
                if upto > first and abs(total - 100) < 0.51:
                    hit = upto
                    break
                if total > 100.51:
                    break
            if hit is None:
                first += 1
            else:
                groups.append(found[first:hit + 1])
                first = hit + 1
        if len(groups) < 2:
            return None
        taken = {one[2] for group in groups for one in group}
        heads = [_heading(lines, group[0][2], taken) for group in groups]
        names = [name for name, _ in heads]
        runs = [[_as_part(one) for one in group] for group in groups]
        # Which of the lists are ways to the same grade. Where two or more are headed as schemes, those, and no list beside
        # them (a lab section's own breakdown under two grading schemes is no third scheme). Where none is, the ones that
        # share a part with the first: two lists with nothing in common are two things, whatever a line near them says.
        headed = [at for at, name in enumerate(names) if name]
        if len(headed) >= 2:
            keep = headed
        else:
            words = lambda parts: [_base(one) for one in parts]  # noqa: E731
            keep = [at for at, parts in enumerate(runs) if at == 0 or any(one & other for one in words(parts) for other in words(runs[0]))]
            names = [""] * len(names)
        groups, names, runs, heads = [groups[at] for at in keep], [names[at] for at in keep], [runs[at] for at in keep], [heads[at] for at in keep]
        if len(runs) < 2:
            return None
        taken = {one[2] for group in groups for one in group}
        spans = (groups[0][0][2], groups[-1][-1][2])
        # Only the line that is the heading is set aside: "Your grade is the higher of these two:" may stand right over the first of them.
        taken |= {at for (_, at), name in zip(heads, names) if name}
    if len(runs) < 2 or len(runs) > MAX_SCHEMES:
        return None  # more ways than Noir will weigh against each other: none is picked, and the first list stands as the syllabus's shares
    beside = [lines[at - 1] for at in range(max(1, spans[0] - 4), min(len(lines), spans[1] + 3) + 1) if at not in taken]
    higher = any(THE_HIGHER.search(line) for line in beside) and not any(THEY_CHOOSE.search(line) for line in beside)
    if not higher and not (names and all(names)):
        return None  # two lists that come to a hundred, and nothing says they are two ways to the same grade
    return {"schemes": [{"name": name or f"Scheme {at}", "parts": parts} for at, (name, parts) in enumerate(zip(names or [""] * len(runs), runs), 1)], "rule": "best" if higher else ""}


def schemes_in_text(text) -> dict | None:
    return schemes_in(_text_blocks(text))


# How a course's own names are shortened: "MT1" is a midterm, "HW 4" homework. Only short forms that are not words of their own.
SHORT = {"mt": "midterm", "hw": "homework", "hwk": "homework", "pset": "problem set", "ps": "problem set", "proj": "project", "wksht": "worksheet", "tut": "tutorial", "lec": "lecture"}
A_WORD = re.compile(r"[^\W\d_]+|\d+")
# Words for the sheet something is handed in on: a syllabus's "Lab reports" are what its site calls "Labs", and a list "Lab 3".
A_SHEET = {"report", "notebook", "writeup", "exercise", "sheet", "worksheet", "handout", "post", "response", "submission", "entry", "problem", "set"}
# Two words for one thing, by the shorter; and the plural of a hyphened name ("Warm-ups", "Check-ins"), whose last word is too short to be told as one.
SAME = {"laboratory": "lab", "examination": "exam", "ups": "up", "ins": "in", "outs": "out", "offs": "off"}


def _one(word: str) -> str:
    """A word as one of the thing it names. "Quizzes" came out as "quizz" until 24 December 2026, so no "Quiz 3" was ever of
    the part "Quizzes"."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 5 and word.endswith("zzes"):
        return word[:-3]
    if len(word) > 4 and word.endswith(("sses", "xes", "ches", "shes", "zes")):
        return word[:-2]
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def _words(name: str) -> set[str]:
    """A part's name as the words that tell it from another: no capitals, no plural, no filler, a short form as the word it stands for."""
    words = [word for found in A_WORD.findall(name.lower()) for word in SHORT.get(found, found).split()]
    plain = {SAME.get(_one(word), _one(word)) for word in words}
    return plain - {"and", "the", "of", "in", "a", "an", "for", "total", "all", "assignment", "other", "grade", "work", "score", "cumulative", "comprehensive"}


def _whole(name: str) -> set[str]:
    """Every word of a name that says anything, the ones too common to go by alone among them ("Assignments", "In class")."""
    words = [word for found in A_WORD.findall(name.lower()) for word in SHORT.get(found, found).split()]
    return {SAME.get(_one(word), _one(word)) for word in words} - {"and", "the", "of", "a", "an", "for"}


def _known_as(part: dict) -> str:
    return part["of"] if part.get("pick") and isinstance(part.get("of"), str) else part["name"]


def _base(part: dict) -> set[str]:
    """The words a part's scores are known by: its name, or for one that picks among scores ("Highest essays") what it picks from."""
    return _words(_known_as(part))


def _targets(parts: list[dict]) -> list[dict]:
    """The parts a score may be put in: two that pick among the same scores ("Higher midterm", "Lower midterm") are one place to put them."""
    seen, told = [], []
    for part in parts:
        if part.get("pick") and _base(part) in seen:
            continue
        if part.get("pick"):
            seen.append(_base(part))
        told.append(part)
    return told


def siblings(part: dict, parts: list[dict]) -> list[str]:
    """The names of the parts that draw on the same scores as this one: itself, and for one that picks, the others that pick from them."""
    return [one["name"] for one in parts if one.get("pick") and _base(one) == _base(part)] if part.get("pick") else [part["name"]]


def part_for(name: str, parts: list[dict]) -> dict | None:
    """The one part of a syllabus's breakdown that a part of the grade at the course site is, by its name; none when
    two could be, or none is."""
    name = name if isinstance(name, str) else ""
    mine, whole = _words(name), _whole(name)
    # A part the site names more closely than the syllabus ("Final exam" for its "Final") is that part; one it names more
    # loosely ("Exams" for the syllabus's "Final exam") may hold more than it, and is none. A part named only by a common
    # word ("Assignments") is known by that word.
    close = [part for part in _targets(parts) if (_base(part) <= mine if _base(part) else bool(_whole(_known_as(part))) and _whole(_known_as(part)) <= whole)
             and (BESIDE.search(_known_as(part)) or not BESIDE.search(name))]
    exact = [part for part in close if mine and _base(part) == mine]
    if len(exact) > 1:  # "Studio, in studio" and "Studio assignments": the one with every word the same
        exact = [part for part in exact if _whole(_known_as(part)) == whole]
    if len(exact) == 1 or len(close) == 1:
        return (exact or close)[0]
    # Several it could be, one of which says all that the others say and more: a "Reading quiz 4" is of the reading quizzes, not of the quizzes.
    closest = [part for part in close if all(_whole(_known_as(other)) < _whole(_known_as(part)) for other in close if other is not part)]
    if closest or close:
        return closest[0] if len(closest) == 1 else None
    # Named without the word for what is handed in ("Labs", "Lab 3: rust" for the "Lab reports"), where no other part says that name
    # too. Nothing else may be in the name: a "Lab quiz" is no lab report.
    said = {word for word in _words(re.split(r"[:(\u2013\u2014]|\s-\s", name)[0]) if not word.isdigit()}
    short = [part for part in _targets(parts) if said and _base(part) - A_SHEET == said and not BESIDE.search(name)]
    return short[0] if len(short) == 1 and not any(said & _base(part) for part in _targets(parts) if part is not short[0]) else None


def groups_to(parts: list[dict], groups: list[dict]) -> dict:
    """Which part of a syllabus's breakdown each part of the grade at the course site is: {its name there: the part's name}. By
    its name; else by its share, where the site weighs a part under a name of its own ("Assignments", 15%) and one part of the
    syllabus alone has that share with no weighed part of the site named for it."""
    told = {}
    for group in groups:
        part = part_for(group["name"], parts)
        if part:
            told[group["name"]] = part["name"]
    weighed = [group for group in groups if (_number(group.get("weight")) or 0) > 0]
    taken = {told[group["name"]] for group in weighed if group["name"] in told}
    left = [group for group in weighed if group["name"] not in told and not BESIDE.search(group["name"])]
    for group in left:
        alike = [part for part in _targets(parts) if part["name"] not in taken and abs(float(part["weight"]) - float(group["weight"])) < 0.01]
        if len(alike) == 1 and sum(1 for other in left if abs(float(other["weight"]) - float(group["weight"])) < 0.01) == 1:
            told[group["name"]] = alike[0]["name"]
    return told


# ---------------------------------------------------------------- a grade from every place's scores (24 December 2026)

A_SCORE = re.compile(r"^\s*(-?\d{1,6}(?:\.\d{1,8})?)\s*/\s*(\d{1,6}(?:\.\d{1,8})?)\s*$")
MAX_SHARES = 12
BY_NAME, BY_SORT, BY_YOU, BY_SITE = "name", "sort", "you", "site"


def points_of(score) -> tuple[float, float] | None:
    """A score a place shows as two numbers ("41.5 / 50"), as points earned and points possible; nothing where there are none to be had."""
    found = A_SCORE.match(score) if isinstance(score, str) else None
    return (float(found.group(1)), float(found.group(2))) if found and float(found.group(2)) > 0 else None


def shares_of(told) -> list[dict]:
    """The parts of a grade as somebody typed them, or as they were kept: each a name and a share above nothing, no name twice,
    coming to a hundred. Anything else is no breakdown, and is none at all: half of one would work out a wrong grade."""
    parts, seen = [], set()
    for one in told if isinstance(told, list) else []:
        name = " ".join(one["name"].split())[:MAX_LABEL] if isinstance(one, dict) and isinstance(one.get("name"), str) else ""
        try:
            weight = float(one.get("weight")) if isinstance(one, dict) and not isinstance(one.get("weight"), bool) else 0.0
        except (TypeError, ValueError):
            return []
        if not name or name.lower() in seen or not 0 < weight <= 100:
            return []
        seen.add(name.lower())
        extras: dict = {}
        count = lambda value: value if isinstance(value, int) and not isinstance(value, bool) and 0 < value <= MOST_COUNTED else 0  # noqa: E731
        if one.get("pick") in ("best", "worst") and count(one.get("count")) and isinstance(one.get("of"), str) and _words(one["of"]):
            extras.update(pick=one["pick"], count=one["count"], of=" ".join(one["of"].split())[:MAX_LABEL])
        if count(one.get("drop")):
            extras["drop"] = one["drop"]
        parts.append({"name": name, "weight": f"{weight:g}", **extras})
    return parts if 1 <= len(parts) <= MAX_SHARES and abs(sum(float(one["weight"]) for one in parts) - 100) < 0.51 else []


def place(title, exam: bool | None, parts: list[dict], group: str = "", exams_part=lambda name: False, known: dict | None = None) -> tuple[str, str]:
    """Which part of the grade one thing is in, and how that was told: by its own name or the name of the part it is in at
    its place (`BY_NAME`; `known`: which part each of those is, from `groups_to`); else, for an exam, the one part that is the
    exams', and for work the one part that is not (`BY_SORT`). `exam`: None for what is neither (a quiz, a survey), which is in a
    part only by name. ("", "") where two could be, or none is: never a guess between two."""
    if group and (known or {}).get(group) in {part["name"] for part in parts}:
        return known[group], BY_NAME
    for name in (group, title):
        found = part_for(name, parts) if isinstance(name, str) and name.strip() else None
        if found:
            return found["name"], BY_NAME
    # A thing its course names more shortly than the part it is in ("Final", of a "Final exam"). A number in its name is a
    # word of it too, so "Exam 3" is not the final exam for sharing a word with it: it may be the third of the midterms.
    mine = _words(title) if isinstance(title, str) else set()
    sat = lambda part: bool(exams_part(part.get("of") or part["name"]))  # noqa: E731
    # A final is in no part that is the midterms' alone, nor a midterm in the final's.
    other = lambda part: any(one in mine and one not in _base(part) and two in _base(part) for one, two in (("final", "midterm"), ("midterm", "final")))  # noqa: E731
    within = [part for part in _targets(parts) if mine and mine <= _base(part)]
    if exam and any(sat(part) and not other(part) for part in parts):
        within = [part for part in within if sat(part)]  # an exam called "Final" is not the "Final project", where the exams have a part it can be in
    if len(within) == 1:
        return within[0]["name"], BY_NAME
    if BESIDE.search(title if isinstance(title, str) else ""):
        return "", ""
    alike = [part for part in _targets(parts) if sat(part) == exam and not other(part)]  # none, for what is neither (None)
    if exam and len(alike) > 1:
        alike = [part for part in alike if "quiz" not in _base(part)]  # a quiz would have gone to the quizzes' part by its name: this is a midterm, a final, a test
    return (alike[0]["name"], BY_SORT) if len(alike) == 1 and len(parts) > 1 else ("", "")


def estimate(parts: list[dict], rows: list[dict], rules: dict | None = None) -> dict | None:
    """A grade so far from scores and the shares of the grade's parts. `rows`: each a score with the part it is in
    ({"id", "part", "earned", "possible"}, and "group" for one a rule of its own part at the site may drop). A part with
    no score yet is left out and the others stand for the whole, as a course site does it. None where nothing counts.
    A part of a syllabus's that says which of its scores count is worked out so: the lowest dropped ("drop", where the
    site's own rule dropped nothing), or only the best or worst of them ("pick", "count"), by each score's share of its
    points. Each part says which scores counted (`kept`, their ids)."""
    told, counted, weights, total = [], 0, 0.0, 0.0
    share = lambda row: row[0] / row[1] if row[1] > 0 else 0.0  # noqa: E731
    for part in parts:
        names = siblings(part, parts)
        mine = [row for row in rows if row.get("part") in names]
        kept = []
        for group in sorted({row.get("group", "") for row in mine}):  # what a part's own rule drops, it drops among its own scores
            own = [(row["earned"], row["possible"], str(row["id"])) for row in mine if row.get("group", "") == group]
            kept += _dropped(own, (rules or {}).get(group), best=True) if group else own
        if part.get("drop") and len(kept) == len(mine):
            kept = _dropped(kept, {"drop_lowest": part["drop"]})
        if part.get("pick"):
            kept = sorted(kept, key=share, reverse=part["pick"] == "best")[:part.get("count") or 1]
        earned, possible = sum(row[0] for row in kept), sum(row[1] for row in kept)
        weight = float(part["weight"])
        line = {"name": part["name"], "weight": part["weight"], "count": len(kept), "dropped": len(mine) - len(kept), "kept": [row[2] for row in kept],
                **{name: part[name] for name in ("pick", "of", "drop") if part.get(name)}, **({"take": part.get("count") or 1} if part.get("pick") else {})}
        if kept and possible > 0:
            line.update(earned=f"{earned:g}", possible=f"{possible:g}", score=f"{earned / possible * 100:.1f}")
            weights, total, counted = weights + weight, total + weight * earned / possible, counted + len(kept)
        told.append(line)
    if weights <= 0:
        return None
    score = total / min(weights, 100) * 100  # a site's weights that come to more than a hundred (extra credit) are what they are
    return {"score": f"{score:.1f}", "counted": counted, "parts": told, "of": f"{weights:g}"} if 0 <= score < 1000 else None
