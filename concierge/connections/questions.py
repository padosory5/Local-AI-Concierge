"""An assignment's questions, found in what it asks.

The user asked (23 December 2026) for an assignment shown the way its site shows it, question by
question, with Noir's answer under each. Which lines are the questions is decided here, in code, from
the page's own numbering: lines the page itself calls "Question 2" or "Problem 3", else its numbered
list or lines typed "1." "2." "3.". No model is asked: a wrong split would put an answer under the
wrong question, and a page's numbering is something code can read exactly.

What code can't tell is what a numbered list is for. A list of things to answer and a list of steps
for handing in look the same, so a list most of whose lines begin like a step ("Upload", "Submit",
"Name your file") and none of which asks anything is left as it is. Where nothing is found, the whole
assignment is one question. The user can put either right (`Connections.split_as`), and nothing is
ever left out: every block is in the introduction, in one question, or in what follows them.
"""

from __future__ import annotations

import re

from .markup import ITEM, TABLE, line_of

MAX_QUESTIONS = 60
MAX_LABEL = 24
# A line the page itself names: "Question 2", "Problem 3:", "Q4.", "Exercise 1", "Part B".
NAMED = re.compile(r"^\s*(question|problem|exercise|task|prompt|part|q)\s*\.?\s*#?\s*(\d{1,2}|[A-Z])\b\s*[.:)\-–—]?\s*", re.I)
# A line typed with its own number: "1.", "2)", "(3)".
TYPED = re.compile(r"^\s*\(?(\d{1,2})[.)]\s+(?=\S)")
ASKS = re.compile(r"^\W*(?:explain|describe|calculate|compute|find|show|prove|derive|what|why|how|which|who|when|where|discuss|compare|contrast|define|determine|solve|"
                  r"evaluate|estimate|identify|state|give|sketch|draw|plot|analy[sz]e|summari[sz]e|justify|argue|consider|suppose|let|using|use|given|if|is|are|does|do|can|"
                  r"write|list|outline|interpret|predict|suggest|propose|design|simplify|factor|differentiate|integrate|translate|answer)\b", re.I)
STEP = re.compile(r"^\W*(?:upload|submit|turn in|hand in|name|save|attach|click|open|download|log in|sign in|go to|visit|read|watch|bring|print|scan|export|"
                  r"convert|install|register|join|check|make sure|ensure|remember|note|late|email|post|reply|respond to (?:two|2|at least)|complete the (?:form|survey|worksheet))\b", re.I)


def _starts(blocks: list[dict]) -> tuple[list[tuple[int, str]], str]:
    """Where the questions start, as (which block, its label), and how they were found: "named", "list" or "typed"."""
    said = [line_of(block) if block.get("kind") != TABLE else "" for block in blocks]
    named = [(at, found) for at, found in ((at, NAMED.match(text)) for at, text in enumerate(said)) if found and blocks[at].get("level", 0) <= 1]
    if len(named) >= 2 or (len(named) == 1 and named[0][1].group(1).lower() in ("question", "problem", "exercise", "q")):
        words = {found.group(1).lower() for _, found in named}
        # One kind of name only: "Part A" under "Question 1" is a piece of that question, not a question beside it.
        first = "part" if words == {"part"} else next(found.group(1).lower() for _, found in named if found.group(1).lower() != "part")
        kept = [(at, found.group(2).upper() if found.group(2).isalpha() else found.group(2)) for at, found in named if found.group(1).lower() == first]
        if len(kept) >= 2 or first != "part":
            return kept, "named"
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
    best, best_how, best_score = [], "", None
    for run, how in chains:
        asked = sum(1 for at, _ in run if "?" in said[at] or ASKS.match(TYPED.sub("", said[at])))
        steps = sum(1 for at, _ in run if STEP.match(TYPED.sub("", said[at])) and "?" not in said[at])
        if steps > asked:
            continue  # a list of steps for handing in, not of things to answer
        score = (asked - steps, len(run))
        if best_score is None or score > best_score:
            best, best_how, best_score = run, how, score
    return best[:MAX_QUESTIONS], best_how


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


def label_of(part) -> str:
    """The label a drafted part answers to, from what its writer called it: "Question 2" and "2." are "2", "Part B" is "B"."""
    text = " ".join(str(part or "").split())
    found = NAMED.match(text) or re.match(r"^\(?(?P<n>\d{1,2})\)?[.):]?(?:\s|$)", text) or re.search(r"\b(?P<n>\d{1,2})\b", text)
    if not found:
        return text.upper()[:MAX_LABEL]
    value = found.group(2) if found.re is NAMED else found.group("n")
    return value.upper() if value.isalpha() else str(int(value))


def called(label: str) -> str:
    """What a question is called when it is spoken of: "Question 2"."""
    return f"Question {label}" if label else "The whole assignment"
