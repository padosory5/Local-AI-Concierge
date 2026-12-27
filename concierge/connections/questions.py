"""An assignment's questions, found in what it asks.

The user asked (23 December 2026) for an assignment shown the way its site shows it, question by
question, with Noir's answer under each. Which lines are the questions is decided here, in code, from
the page's own numbering: lines the page itself calls "Question 2" or "Problem 3", else its numbered
list or lines typed "1." "2." "3.". No model is asked: a wrong split would put an answer under the
wrong question, and a page's numbering is something code can read exactly.

How real papers number their questions was looked at on 24 December 2026, on four published university
homeworks and exams (evals/school/papers). They write "Exercise 1-1" and "Problem 1-1" on one sheet,
start at 4, or number twice under "Part I" and "Part II". So a number may have pieces ("1-1", "2.7"),
a question named by its line is told by its whole name where two share a number, and a line that only
begins with "Problem 3" because the sentence wrapped there starts no question: a number is taken when it
follows the one before it, or when the line marks it as a heading does ("Problem 5:", "Problem 5 (10
points)") and the one that should have come next never does.

What code can't tell is what a numbered list is for. A list of things to answer and a list of steps
for handing in look the same, so a list most of whose lines begin like a step ("Upload", "Submit",
"Name your file") and none of which asks anything is left as it is. Where nothing is found, the whole
assignment is one question. The user can put either right (`Connections.split_as`), and nothing is
ever left out: every block is in the introduction, in one question, or in what follows them.
"""

from __future__ import annotations

import re

from .markup import HEAD, ITEM, TABLE, line_of

MAX_QUESTIONS = 60
MAX_LABEL = 24
# A question's number: "3", "2.7", "1-1", "4a".
NUMBER = r"\d{1,2}(?:[.\-–]\d{1,3}){0,2}[a-z]?"
# A line the page itself names: "Question 2", "Problem 3:", "Q4.", "Exercise 1-1", "Part B".
# ("Part IV" is a part as "Part D" is. A dash after a space and tight to what follows is a minus: "Problem 1 -3x + 4 = 0".)
NAMED = re.compile(rf"^\s*(question|problem|exercise|task|prompt|part|q)\s*\.?\s*#?\s*({NUMBER}|[IVX]{{1,5}}|[A-Z])\b(?:\s*[.:)]|[\-–—]|\s+[\-–—](?=\s))?\s*", re.I)
# What marks a named line as a question's own heading and no sentence that wrapped there: its number is followed by a stop,
# a colon, a bracket, a dash, its points, or nothing.
MARKED = re.compile(r"^\s*(?:[.:)\]([\-–—]|\d+\s*(?:points?|pts?|marks?)\b|$)", re.I)
# A line typed with its own number: "1.", "2)", "(3)".
TYPED = re.compile(r"^\s*\(?(\d{1,2})[.)]\s+(?=\S)")
ASKS = re.compile(r"^\W*(?:explain|describe|calculate|compute|find|show|prove|derive|what|why|how|which|who|when|where|discuss|compare|contrast|define|determine|solve|"
                  r"evaluate|estimate|identify|state|give|sketch|draw|plot|analy[sz]e|summari[sz]e|justify|argue|consider|suppose|let|using|use|given|if|is|are|does|do|can|"
                  r"write|list|outline|interpret|predict|suggest|propose|design|simplify|factor|differentiate|integrate|translate|answer)\b", re.I)
STEP = re.compile(r"^\W*(?:upload|submit|turn in|hand in|name|save|attach|click|open|download|log in|sign in|go to|visit|read|watch|bring|print|scan|export|"
                  r"convert|install|register|join|check|make sure|ensure|remember|note|late|email|post|reply|respond to (?:two|2|at least)|complete the (?:form|survey|worksheet))\b", re.I)


def parts_of(number: str) -> tuple:
    """A question's number as pieces that can be compared: "2.7" is (2, 7), "4a" is (4, 1)."""
    pieces = [int(one) for one in re.findall(r"\d+", number)]
    letter = re.search(r"[a-z]$", number, re.I)
    return tuple(pieces + ([ord(letter.group().lower()) - 96] if letter and pieces else []))


def follows(last: tuple, now: tuple) -> bool:
    """Whether `now` is the number that comes right after `last`: 3 after 2, 1-2 after 1-1, 2.1 after 1.4, 2 after 1b, 1a after nothing of 1."""
    if len(now) == len(last):
        for at, (one, other) in enumerate(zip(last, now)):
            if other != one:
                return other == one + 1 and all(piece <= 1 for piece in now[at + 1:])
        return False
    short = min(len(last), len(now))
    if len(now) > len(last):  # 2 then 2a, or 1 then 2a
        return (now[:short] == last or (now[:short - 1] == last[:-1] and now[short - 1] == last[-1] + 1)) and all(piece <= 1 for piece in now[short:])
    return now[:-1] == last[:short - 1] and now[-1] == last[short - 1] + 1  # 1b then 2


def in_order(found: list[tuple[int, str, str, bool]]) -> list[tuple[int, str, str]]:
    """Of the lines that begin with a question's name, those that start one: (which line, its kind, its number as written,
    whether the line marks it as a heading) in the order they stand. The rest are sentences that wrapped there, or that speak of a question."""
    kept, last = [], {}
    for at, (line, kind, number, marked) in enumerate(found):
        now, before = parts_of(number), last.get(kind)
        later = [parts_of(other) for _, k, other, _ in found[at + 1:] if k == kind]
        if before is None:
            taken = marked or any(follows(now, other) for other in later)
        elif follows(before, now):
            taken = True
        else:  # a number passed over ("2.7", "2.9"), where the one that should come next never does
            taken = marked and now > before and not any(follows(before, other) for other in later)
        if taken:
            kept.append((line, kind, number))
            last[kind] = now
    return kept


def told_apart(starts: list[tuple[int, str, str]]) -> list[tuple[int, str]]:
    """Each question's label: its number, or its whole name on a sheet where two kinds share a number ("Exercise 1-1", "Problem 1-1")."""
    numbers = [number.replace("–", "-") for _, _, number in starts]
    same = len(set(numbers)) < len(numbers)
    return [(line, (f"{'Question' if kind == 'q' else kind.capitalize()} {number}" if same else number)[:MAX_LABEL]) for (line, kind, _), number in zip(starts, numbers)]


def _starts(blocks: list[dict]) -> tuple[list[tuple[int, str]], str]:
    """Where the questions start, as (which block, its label), and how they were found: "named", "list" or "typed"."""
    said = [line_of(block) if block.get("kind") != TABLE else "" for block in blocks]
    named = [(at, found) for at, found in ((at, NAMED.match(text)) for at, text in enumerate(said)) if found and blocks[at].get("level", 0) <= 1]
    if len(named) >= 2 or (len(named) == 1 and named[0][1].group(1).lower() in ("question", "problem", "exercise", "q")):
        words = {found.group(1).lower() for _, found in named}
        lettered = [(at, found) for at, found in named if found.group(2).isalpha()]
        numbered = [(at, found.group(1).lower(), found.group(2), bool(MARKED.match(said[at][found.end(2):]))) for at, found in named if not found.group(2).isalpha() and found.group(1).lower() != "part"]
        kept = told_apart(in_order(numbered))
        if kept:  # "Part A" under "Question 1" is a piece of that question, not a question beside it
            return kept[:MAX_QUESTIONS], "named"
        first = "part" if words == {"part"} else next(found.group(1).lower() for _, found in named if found.group(1).lower() != "part")
        parts = [(at, found.group(2).upper() if found.group(2).isalpha() else found.group(2)) for at, found in (lettered if first != "part" else named) if found.group(1).lower() == first]
        if len(parts) >= 2:
            return parts[:MAX_QUESTIONS], "named"
    # The page's own numbered lists, outermost only, each run of 1, 2, 3 ... taken as one list.
    chains: list[tuple[list[tuple[int, str]], str]] = []
    for how, numbers in (("list", [(at, block.get("n", "")) for at, block in enumerate(blocks) if block.get("kind") == ITEM and block.get("level", 1) == 1 and str(block.get("n", "")).isdigit()]),
                         ("typed", [(at, found.group(1)) for at, found in ((at, TYPED.match(text)) for at, text in enumerate(said)) if found and blocks[at].get("kind") != ITEM and blocks[at].get("level", 0) == 0])):
        run: list[tuple[int, str]] = []
        for at, n in numbers:
            if run and int(n) == int(run[-1][1]) + 1:
                run.append((at, n))
            else:
                if len(run) >= 2:
                    chains.append((run, how))
                run = [(at, n)] if n == "1" else []
        if len(run) >= 2:
            chains.append((run, how))
    best, best_how, best_score, asking = [], "", None, []
    for run, how in chains:
        asked = sum(1 for at, _ in run if "?" in said[at] or ASKS.match(TYPED.sub("", said[at])))
        steps = sum(1 for at, _ in run if STEP.match(TYPED.sub("", said[at])) and "?" not in said[at])
        if steps > asked:
            continue  # a list of steps for handing in, not of things to answer
        lead = next((said[at] for at in range(run[0][0] - 1, -1, -1) if said[at].strip()), "")
        if BEFORE_HANDING_IN.search(lead) and len(lead) <= 160:
            continue  # what to look over before it is handed in asks nothing
        if asked * 2 >= len(run):
            asking.append((run, how))
        score = (asked - steps, len(run))
        if best_score is None or score > best_score:
            best, best_how, best_score = run, how, score
    if len(asking) >= 2 and len({how for _, how in asking}) == 1:
        # Two lists that both ask, each from 1: a page in sections. Taken for one of them, the other's questions went into the introduction and
        # an answer to its "1" stood under the wrong question (review, 26 December 2026). Each is told by its section's own name, or none is split.
        labels = _by_section(blocks, said, sorted(run for run, _ in asking))
        return (labels[:MAX_QUESTIONS], asking[0][1]) if labels else ([], "")
    return best[:MAX_QUESTIONS], best_how


BEFORE_HANDING_IN = re.compile(r"(?i)\bbefore (?:you (?:hand|turn|submit|finish)|handing|turning|submitting)\b|\bchecklist\b|\bself[- ]check\b|\bdouble[- ]check\b")


def _by_section(blocks: list[dict], said: list[str], runs: list[list[tuple[int, str]]]) -> list[tuple[int, str]]:
    """Each question of several lists, labelled by the heading over its list and its number ("Section A, 1"); nothing where a list has no
    heading of its own, or two have the same."""
    names, last = [], -1
    for run in runs:
        name = ""
        for at in range(run[0][0] - 1, last, -1):
            words = " ".join(said[at].split()).strip(" :.")
            if blocks[at].get("kind") == HEAD or (words and len(words) <= 60 and (said[at].rstrip().endswith(":") or all(piece.get("b") for piece in blocks[at].get("runs", []) if piece["t"].strip()))):
                name = re.split(r"\s*[:(–—]|\s-\s", words)[0][:MAX_LABEL - 4].strip()
                break
        names.append(name)
        last = run[-1][0]
    if not all(names) or len({name.lower() for name in names}) < len(names) or any(not re.match(r"[A-Za-z]{2,}", name) for name in names):
        return []
    return [(at, f"{name}, {number}") for name, run in zip(names, runs) for at, number in run]


def split(blocks: list[dict]) -> dict:
    """The blocks of what an assignment asks, as {"intro", "questions": [{"label", "blocks"}], "after", "found"}.
    `found` says how: "named", "list", "typed", or "" when the whole thing is one question (then `questions` is
    one, with no label, holding every block). No block is dropped or changed but one: a question's first block
    loses the number or name it began with, which is its label now."""
    blocks = [block for block in blocks if isinstance(block, dict)] if isinstance(blocks, list) else []
    starts, how = _starts(blocks)
    if not starts:
        return {"intro": [], "questions": [{"label": "", "blocks": blocks}] if blocks else [], "after": [], "found": ""}
    questions, after = [], []
    for nth, (at, label) in enumerate(starts):
        end = starts[nth + 1][0] if nth + 1 < len(starts) else len(blocks)
        body = blocks[at:end]
        if nth + 1 == len(starts) and how == "list":
            # After the list's last item, what is no longer inside the list is the page going on, not the last question.
            inside = 1 + next((offset for offset, block in enumerate(body[1:]) if block.get("level", 0) == 0), len(body) - 1)
            body, after = body[:inside], body[inside:]
        questions.append({"label": str(label)[:MAX_LABEL], "blocks": [_unlabelled(body[0], how)] + body[1:]})
    return {"intro": blocks[:starts[0][0]], "questions": questions, "after": after, "found": how}


def _unlabelled(block: dict, how: str) -> dict:
    """A question's first block without the number or name it began with."""
    if how == "list":
        return {**block, "kind": "p", "n": "", "level": 0}
    pattern, runs, cut = NAMED if how == "named" else TYPED, [dict(run) for run in block.get("runs", [])], False
    for run in runs:  # the label may be bold and the words after it not: it is taken from the front, across runs
        if run.get("hidden") or run.get("img") or run.get("math"):
            continue
        found = pattern.match(run["t"])
        if found:
            run["t"], cut = run["t"][found.end():], True
            break
        if run["t"].strip():
            break
    if not cut:  # split over several runs ("<b>Question</b> 1."): take it from the words as a whole
        whole = "".join(run["t"] for run in runs if not run.get("hidden"))
        found = pattern.match(whole)
        left = found.end() if found else 0
        for run in runs:
            if run.get("hidden") or left <= 0:
                continue
            take = min(left, len(run["t"]))
            run["t"], left = run["t"][take:], left - take
    kept = [run for run in runs if run["t"]]
    if kept and not kept[0].get("math") and not kept[0].get("img"):
        kept[0]["t"] = kept[0]["t"].lstrip()
    return {**block, "runs": [run for run in kept if run["t"]], "level": 0, **({"kind": "p", "n": ""} if block.get("kind") == ITEM else {})}


def _plain(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text or "").replace("–", "-").lower()).strip()


# A number further on in a part's name is its question's only where it is said to be one ("Answer to question 2", "#5"): "Reply to 2
# classmates" and "Introduction (50 words)" are no questions 2 and 50.
HOLDS = re.compile(rf"(?:^\s*#\s*|\b(?:question|problem|exercise|task|prompt|part|q|answer|number|no)\b\.?\s*(?:to\s+)?#?\s*)(?P<n>{NUMBER})\b", re.I)
KIND = re.compile(r"^\s*(question|problem|exercise|task|prompt|part|q)(?![a-z])\s*\.?\s*#?\s*", re.I)


def is_under(part, label: str) -> bool:
    """Whether a drafted part is a piece of one question: "1a", "1 (b)", "Q1(ii)" and "Question 1, part c" of "1"."""
    text, name = (" ".join(str(one or "").split()).replace("–", "-").lower() for one in (part, label))
    said, kind = KIND.match(text), KIND.match(name)
    if said and kind and said.group(1) != kind.group(1):
        return False  # "Problem 1a" is no piece of "Exercise 1"
    text, name = KIND.sub("", text), KIND.sub("", name)
    piece = "(?:[a-z]|[ivx]{2,4})"
    return bool(name and re.match(rf"{re.escape(name)}(?:{piece}|[.\s]*\({piece}\)|\.{piece}|[,.\s]+part\s+\(?{piece}\)?)(?![a-z0-9])", text))


def label_of(part, labels: list[str] | tuple = ()) -> str:
    """The label a drafted part answers to, from what its writer called it: "Question 2" and "2." are "2", "Part B" is "B".
    `labels`: the paper's own, where they are known. One the part says whole is that one ("Problem 1-1" beside "Exercise 1-1")."""
    text = " ".join(str(part or "").split()).replace("–", "-")
    for label in labels:
        if _plain(text) in (_plain(label), _plain(called(label))):
            return label
    found = NAMED.match(text) or re.match(rf"^\(?(?P<n>{NUMBER})\)?[.):]?(?:\s|$)", text, re.I) or HOLDS.search(text)
    if not found:
        return text.upper()[:MAX_LABEL]
    value = found.group(2) if found.re is NAMED else found.group("n")
    if value.isalpha():
        return value.upper()
    return str(int(value)) if value.isdigit() else value.lower()


def called(label: str) -> str:
    """What a question is called when it is spoken of: "Question 2", or its own name where that is its label ("Exercise 1-1", "Part II, 4")."""
    if not label:
        return "The whole assignment"
    return label if re.match(r"[A-Za-z]{2,}", label) else f"Question {label}"
