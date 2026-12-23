"""A first draft of one assignment (the plan of 22 December 2026, step 3).

Code collects what the assignment asks and chooses the course files it rests on, one call to
the model its agent runs on writes the whole draft as parts, and code then checks what code
can decide. A check flags and never rewrites. The user chose this line of work over four
agents in a row after both were tried (evals/school/plan-compare/, 22 Dec 2026), and the
Writer's words here are the ones measured there, kept word for word.

It is a run of `execution.Runtime` like any other: the same start, yes, Stop, turn at the
model and events. Only its stages, what it reads and its one answering call are here, reached
where a brief carries `draft`. Nothing here knows a course, a site or an assignment.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import coverage, execution
from .agents import files
from .ollama import OllamaError
from .plans import Plans

COLLECT, CHOOSE, DRAFT, CHECK = "collect", "choose", "draft", "check"
STAGES = {COLLECT: "Collect what it asks", CHOOSE: "Choose what it rests on", DRAFT: "Plan and draft", CHECK: "Check what code can"}
BY_CODE = (COLLECT, CHOOSE, CHECK)  # done by this code, on this computer, with no model: the window shows no face there

# Whose a part is. A part the student wrote or changed is theirs: it is given back word for word, by code.
NOIRS, YOURS, CHANGED = "noir", "you", "changed"

ASKS_SHARE = 0.5      # of the model's room, the most that what the assignment asks may take: the rest is for what it rests on
MOST_FILES = 6        # course files sent with one draft, at most
MAX_PARTS = 40
LABEL_CHARS = 40
LINE_CHARS = 600      # of what a part rests on, still needs, or why it is unsure
MAX_FLAGS = 24
QUOTED = 160          # of a line of the instructions quoted in a flag

# The Writer's words, as measured on 22 December 2026 on both plans (WRITER_ONE and FORM_HOW in
# evals/school/plan-compare/compare.py). Changing a word means measuring again.
HOW = ("You prepare the first draft of a student's assignment, for the student to check and finish before they hand it in themselves.\n"
       "You are given the assignment's instructions and the course material it rests on. Work only from those.\n"
       """Fill the form. One entry for each question of the assignment, in order:
- part: the question's number.
- answer: the answer as it could be handed in, with the working where the instructions ask for it. Follow every rule of the instructions (limits on length, units, rounding, form).
- rests_on: where the answer comes from, with a few of the source's own words quoted. Empty if it rests on nothing you were given.
- needs_from_you: what only the student has and the answer still needs (their own data, their own experience), in one sentence. Empty if nothing. Never make such a thing up: write the answer as far as it goes without it.
- unsure: true when what you were given does not hold what the question asks for, or you cannot tell whether the answer is right.
- why_unsure: one sentence when unsure, else empty.
Never state as given something you were not given. If a question points at material you were not given, say so.
note: one or two sentences the student should read before anything else, or empty.""")
# Sent back with what the student wants changed. These words were not in the measurement: they are held by tests and one real play.
AGAIN = ("\nYou are also given your earlier draft and what the student wants changed. Give the whole draft again with that change made, "
         "and change nothing else without need.\nA part marked as the student's own is their writing: give it back exactly as it stands.")

_TEXT = {"type": "string"}
PART = {"type": "object", "properties": {"part": _TEXT, "answer": _TEXT, "rests_on": _TEXT, "needs_from_you": _TEXT, "unsure": {"type": "boolean"}, "why_unsure": _TEXT},
        "required": ["part", "answer", "rests_on", "needs_from_you", "unsure", "why_unsure"]}
SCHEMA = {"type": "object", "properties": {"parts": {"type": "array", "items": PART}, "note": _TEXT}, "required": ["parts", "note"]}

FITS = "It writes a first draft from what the assignment asks and the course files chosen for it, in one call."
NEEDS_A_PLAN = ("A draft is written by a model that can read the whole assignment and its lectures at once, and the model on this computer can't. "
                "Set {name}'s \u201cRuns on\u201d to a model of one of your plans, then draft it again.")
NOT_A_WRITER = "{name} doesn't work on text, so it can't write a draft. Give the draft to an agent that does."
NOTHING_ASKED = "Nothing here says what the assignment asks. Add its instructions (paste them, or attach the file), then draft it again."
NO_ACCESS = "{name} goes with this draft, and {agent} has no access to it in this Space. Give {agent} access to it, or take it off the draft."
NO_FILE = "{name} goes with this draft, and there is no file there. Point it at the file, or take it off the draft."
NO_FOLDER = "{name} goes with this draft, and there is no folder there. Point it at the folder, or take it off the draft."
A_LINK = "{name} is a link, and links aren't opened for a draft yet. Take it off the draft."
NO_WORDS = "{name} has no words Noir can read (a scan, a picture, or an empty file), so the draft can't be written from it. Paste what it asks instead."
NOT_READ = "{name} couldn't be read ({why}). Paste what it asks instead."
NO_DRAFT = "The built-in model gave back a draft with nothing in it. Try again."

# Code's own sentences on a draft: what it was written from, and what was left for want of room.
WRITTEN_FROM = "A first draft, written from {asks} and {count} from {where}: {names}."
WRITTEN_ALONE = "A first draft, written from {asks} alone: no course file went with it."
NO_ROOM = "Not sent, for want of room: {names}."
PUT_BACK = "Put your own {parts} back word for word: {labels}"

# Why a course file was chosen, or left.
NAMED = "the instructions name it"
IN_ITS_DATES = "dated {day}, within the assignment's dates"
NEWEST = "one of the newest: none is named in the instructions or dated for it"
WHY_LEFT = {"before": "it is from before {since}", "after": "it is from after the assignment is due", "room": "there was no room left for it",
            "undated": "it has no date in its name and the instructions don't name it", "many": f"only {MOST_FILES} course files go with one draft",
            "older": "newer files were taken first", "unread": "it couldn't be read"}

A_DAY = re.compile(r"^(\d{4}-\d{2}-\d{2})\b[ _-]*")
NAME_PAIR = re.compile(r"([^\W\d_]{3,})[ _#.-]{0,2}0*(\d{1,3})(?!\d)")


def _draft(brief: dict) -> dict:
    asked = brief.get("draft")
    return asked if isinstance(asked, dict) else {}


def stages(brief: dict) -> list[dict]:
    """The stages a draft goes through, as the engine tells them. The ones this code does say so."""
    folders = any(one.get("kind") == "folder" for one in brief.get("resources") or [])
    keys = [COLLECT, *([CHOOSE] if folders else []), DRAFT, CHECK]
    return [{"key": key, "label": STAGES[key], **({"by": "code"} if key in BY_CODE else {})} for key in keys]


def fit(brief: dict) -> dict:
    """Whether this agent can write this draft, in the shape of `execution.fit`. The engine asks it
    while the window prepares a draft and again at the start, so a draft is refused by one rule."""
    agent = execution._agent(brief)
    name = agent.get("name") or "the agent"
    no = lambda why, needs="": {"fit": execution.NO, "way": "", "why": why, "line": why, "needs": needs, "said": ""}  # noqa: E731
    if execution.TEXT not in (agent.get("capabilities") or []):
        return no(NOT_A_WRITER.format(name=name), execution.TEXT)
    asks = False
    for one in brief.get("resources") or []:
        told, kind, where = one.get("name") or "A resource", one.get("kind"), (one.get("where") or "").strip()
        if not one.get("allowed"):
            return no(NO_ACCESS.format(name=told, agent=name))
        if kind == "file" and not Path(where).is_file():
            return no(NO_FILE.format(name=told))
        if kind == "folder" and not Path(where).is_dir():
            return no(NO_FOLDER.format(name=told))
        if kind == "link":
            return no(A_LINK.format(name=told))
        asks = asks or kind == "file" or (kind == "note" and bool(where))
    if not asks:
        return no(NOTHING_ASKED)
    # The model on this computer reads about a fifth of one lecture, and a draft made from that would read as whole.
    if not Plans.is_plan(agent.get("model")):
        return no(NEEDS_A_PLAN.format(name=name))
    return {"fit": execution.YES, "way": execution.TEXT, "why": FITS, "line": FITS, "needs": "", "said": ""}


# ---------------------------------------------------------------- collect and choose

def _whole(path: Path) -> str:
    return "\n".join(text for _, text in files.read_pages(path)).strip()


def _stem(path: Path) -> tuple[str, str]:
    """A course file's day, where its name begins with one, and the rest of its name."""
    found = A_DAY.match(path.stem)
    return (found.group(1), path.stem[found.end():].strip() or path.stem) if found else ("", path.stem)


def named_in(title: str, asks: str) -> bool:
    """Whether what the assignment asks names this file: its whole title, or a word and number
    of its title ("Lecture 9") said of that word in the instructions, alone or in a list
    ("lectures 8, 9 and 10")."""
    plain = " ".join(asks.lower().split())
    words = " ".join(re.sub(r"[_-]+", " ", title.lower()).split())
    if len(words.split()) >= 2 and words in plain:
        return True
    for word, number in NAME_PAIR.findall(title.lower()):
        for listed in re.findall(rf"\b{re.escape(word)}s?\b[ #.:]{{0,2}}(\d{{1,3}}(?:\s*(?:,|&|and)\s*\d{{1,3}})*)", plain):
            if int(number) in {int(one) for one in re.findall(r"\d+", listed)}:
                return True
    return False


def choose(found: list[dict], asks: str, since: str = "", until: str = "") -> list[dict]:
    """Which course files a draft rests on, decided here: each of `found` (`title`, `day`) comes
    back with `why` it is chosen or `left` (a key of WHY_LEFT), the chosen in the order they
    are taken. Those the instructions name come first, then those dated within the
    assignment's dates (from `since`, the day the one before it of its kind was due, to
    `until`, the day it is due), newest first. Where neither picks anything, the two newest
    dated ones from before it is due."""
    out = [dict(one) for one in found]
    for one in out:
        day = one.get("day") or ""
        if named_in(one.get("title") or "", asks):
            one["why"] = NAMED
        elif not day:
            one["left"] = "undated"
        elif until and day > until:
            one["left"] = "after"
        elif since and day < since:
            one["left"] = "before"
        else:
            one["why"] = IN_ITS_DATES.format(day=day)
    if not any(one.get("why") for one in out):
        # Nothing names a file and nothing is dated for it: the newest dated ones from before it is due are the likeliest,
        # and the draft says that is all they are. A file with no date in its name is taken only when the instructions
        # name it: a folder also holds what Noir kept there, and an old result is no course material.
        dated = [one for one in out if one.get("day") and one.get("left") != "after"]
        for one in sorted(dated, key=lambda one: one["day"], reverse=True)[:2]:
            one.pop("left", None)
            one["why"] = NEWEST
    chosen = sorted((one for one in out if one.get("why")), key=lambda one: (one["why"] != NAMED, [-ord(letter) for letter in one.get("day") or ""], one.get("title") or ""))
    for one in chosen[MOST_FILES:]:
        one.pop("why")
        one["left"] = "many"
    return chosen[:MOST_FILES] + [one for one in out if not one.get("why")]


def gather(runtime, run) -> None:
    """Read what the assignment asks, whole, and choose and read the course files it rests on,
    before any model is asked. What became of each is written on the run's ledger."""
    has = execution._room(run.writer)
    asked = _draft(run.brief)
    count = lambda text: len(text.split())  # noqa: E731
    run.stage = COLLECT
    asks, used = [], 0.0
    for one in execution._given(run.brief):
        name, kind, where = one.get("name") or "a resource", one.get("kind"), (one.get("where") or "").strip()
        if kind not in ("note", "file"):
            continue
        if kind == "file":
            try:
                whole = _whole(Path(where))
            except Exception as error:
                raise execution._Cant(NOT_READ.format(name=name, why=type(error).__name__)) from error
            if not whole:
                raise execution._Cant(NO_WORDS.format(name=name))
        else:
            whole = where
        if not whole.strip():
            continue
        shown = execution._fitting(whole[:has.given_chars], max(0.0, has.given_tokens * ASKS_SHARE - used))
        used += execution._tokens(shown)
        part = len(shown) < len(whole)
        run.ledger.add(name, kind, coverage.PART if part else coverage.WHOLE, shown=shown, words=count(shown), of=count(whole),
                       why="it is longer than the room a draft has for what the assignment asks" if part else "", **({"where": where} if kind == "file" else {}))
        run.material.append({"name": name, "kind": kind, "text": whole[:execution.MATERIAL_CHARS], **({"open": where} if kind == "file" else {})})
        asks.append((name, shown))
        runtime._step(run, f"Collected {name}: {count(shown):,} words", COLLECT, {"kind": "read", "items": [{"name": name, "what": kind, "words": count(shown)}]})
    asks_text = "\n\n".join(text for _, text in asks)
    rests, left = [], []
    for folder in execution._given(run.brief, "folder"):
        told, where = folder.get("name") or "a folder", Path((folder.get("where") or "").strip())
        found = []
        for path in files.scan(where).files:
            day, title = _stem(path)
            try:
                changed = path.stat().st_mtime
            except OSError:
                changed = 0
            found.append({"path": path, "name": path.name, "title": title, "day": day, "changed": changed})
        if not found:
            runtime._step(run, f"{told} has no file Noir can read", CHOOSE)
            continue
        taken = []
        for one in choose(found, asks_text, str(asked.get("since") or ""), str(asked.get("until") or "")):
            if one.get("why"):
                try:
                    whole = _whole(one["path"])
                except Exception:
                    whole = ""
                if not whole:
                    one["left"] = "unread"
                elif used + execution._tokens(whole) > has.given_tokens and (rests or taken or used + execution._tokens(whole[:2000]) > has.given_tokens):
                    one["left"] = "room"  # whole or not at all, once something is in: half a lecture reads as the lecture
                else:
                    shown = execution._fitting(whole[:has.given_chars], has.given_tokens - used)
                    used += execution._tokens(shown)
                    part = len(shown) < len(whole)
                    run.ledger.add(one["name"], coverage.FILE, coverage.PART if part else coverage.WHOLE, shown=shown, words=count(shown), of=count(whole),
                                   why="it is longer than the room a draft has" if part else "", within=told, where=str(one["path"]))
                    run.material.append({"name": one["name"], "kind": "file", "text": whole[:execution.MATERIAL_CHARS], "open": str(one["path"])})
                    taken.append({"name": one["name"], "text": shown, "why": one["why"], "words": count(shown), "within": told})
                    continue
            why = WHY_LEFT[one["left"]].format(since=asked.get("since") or "its dates")
            # On the record, and said in the result only where it was wanted and didn't fit: a folder's other lectures are no loss to say.
            run.ledger.add(one["name"], coverage.FILE, coverage.NONE, why=why, within=told, where=str(one["path"]), quiet=True)
            if one["left"] == "room":
                left.append(one["name"])
        rests += taken
        names = [one["name"] for one in taken]
        because = "; ".join(dict.fromkeys(one["why"] for one in taken))
        runtime._step(run, f"Chose {len(taken)} of {len(found)} in {told}" + (f": {', '.join(names)} ({because})" if taken else ": none is named in the instructions or dated for it"),
                      CHOOSE, {"kind": "files", "items": names[:execution.MAX_TOLD], "more": max(0, len(names) - execution.MAX_TOLD)})
    run.given = asks_text
    run.collected = {"asks": asks, "rests": rests, "left": left}


# ---------------------------------------------------------------- the one call

def _before(brief: dict) -> list[dict]:
    """The earlier draft, when this one was sent back: its parts as they stood, each with whose it is."""
    parts = _draft(brief).get("before")
    return [part for part in parts if isinstance(part, dict) and str(part.get("answer") or "").strip()][:MAX_PARTS] if isinstance(parts, list) else []


QUESTIONS_ARE = ("The assignment numbers its questions: {labels}. Give one part for each of them, in that order, and name each part by its "
                 "question's own number, like \"Question {first}\". Anything more you have to say goes in the note, not in a part of its own.")


def labels_of(brief: dict) -> list[str]:
    """The page's own question labels, where Noir's code found them and the window handed them over: short words, nothing else."""
    asked = brief.get("draft") if isinstance(brief.get("draft"), dict) else {}
    told = asked.get("questions") if isinstance(asked.get("questions"), list) else []
    return [label for label in (" ".join(str(one).split())[:LABEL_CHARS] for one in told if isinstance(one, (str, int)) and not isinstance(one, bool)) if re.fullmatch(r"[\w .()-]{1,24}", label)][:MAX_PARTS]


def said(asks: list[tuple[str, str]], rests: list[dict], before: list[dict], note: str, labels: list[str] | None = None) -> str:
    """What the Writer is shown, piece by piece under plain headings, as it was measured. `labels`: the page's own question
    numbers, where code found them (23 December 2026), said after the instructions so each answer can be put under its question;
    with none, the words are what they were."""
    pieces = [("THE ASSIGNMENT'S INSTRUCTIONS" + (f". {name}" if len(asks) > 1 else ""), text) for name, text in asks]
    if labels:
        pieces.append(("ITS QUESTIONS", QUESTIONS_ARE.format(labels=", ".join(labels), first=labels[0])))
    pieces += [(f"COURSE MATERIAL. {one['name']}", one["text"]) for one in rests]
    if note and before:
        earlier = [{"part": str(part.get("part") or ""), "answer": str(part.get("answer") or ""),
                    "whose": "the student's own" if part.get("by") in (YOURS, CHANGED) else "yours"} for part in before]
        pieces.append(("YOUR EARLIER DRAFT", json.dumps(earlier, indent=1, ensure_ascii=False)))
    if note:
        pieces.append(("WHAT THE STUDENT WANTS CHANGED", note))
    return "\n\n".join(f"=== {heading} ===\n{text}" for heading, text in pieces)


def _clean(value, most: int) -> str:
    return str(value or "").strip()[:most] if isinstance(value, (str, int, float)) else ""


def parts_of(filled: dict) -> list[dict]:
    """A filled form as the draft's parts, without what is empty. Nothing is reworded."""
    out = []
    for at, part in enumerate(filled.get("parts") if isinstance(filled.get("parts"), list) else [], 1):
        if not isinstance(part, dict):
            continue
        one = {"part": _clean(part.get("part"), LABEL_CHARS) or str(at), "answer": str(part.get("answer") or "").strip() if isinstance(part.get("answer"), str) else "",
               "rests_on": _clean(part.get("rests_on"), LINE_CHARS), "needs": _clean(part.get("needs_from_you"), LINE_CHARS),
               "unsure": part.get("unsure") is True, "why": _clean(part.get("why_unsure"), LINE_CHARS), "by": NOIRS}
        if one["answer"] or one["needs"] or one["why"]:
            out.append(one)
    return out[:MAX_PARTS]


def _key(label) -> str:
    return re.sub(r"[\W_]+", "", str(label or "").lower())


def put_back(parts: list[dict], before: list[dict]) -> list[str]:
    """Give the student's own parts back word for word, here in code: whatever the model made
    of one, its answer is theirs again, and one the model dropped is put where it stood. The
    labels of the ones put back."""
    back = []
    for at, old in enumerate(before):
        if old.get("by") not in (YOURS, CHANGED):
            continue
        theirs = {"part": _clean(old.get("part"), LABEL_CHARS) or str(at + 1), "answer": str(old.get("answer") or "").strip(), "rests_on": "", "needs": "",
                  "unsure": False, "why": "", "by": old["by"]}
        same = [part for part in parts if _key(part["part"]) == _key(theirs["part"])]
        if same:
            same[0].update(theirs)
        else:
            parts.insert(min(at, len(parts)), theirs)
        back.append(theirs["part"])
    return back


def write(runtime, run) -> tuple[str, list[dict]]:
    """The one call that writes the draft, then code's checks. The result as text, for every
    place that reads a result as text; the draft itself goes on the run as `draft`."""
    got = run.collected
    note = (run.brief.get("note") or "").strip()
    before = _before(run.brief) if note else []
    again = bool(note and before)
    if run.writer is not None:
        run.sent_what += ["what the assignment asks", *[one["name"] for one in got["rests"]], *(["your earlier draft"] if again else []),
                          *([execution.SENT_WANTED] if note else [])]
    runtime._step(run, runtime._writing(run, "Writing the whole draft in one call"), DRAFT, {"kind": "model", "note": runtime._writes(run)})
    messages = [{"role": "system", "content": HOW + (AGAIN if again else "")}, {"role": "user", "content": said(got["asks"], got["rests"], before, note, labels_of(run.brief))}]
    try:
        filled = runtime._ask_form(run, messages, SCHEMA, answering=True)
    except OllamaError as error:
        if not runtime._cut_form(run, error):
            raise
        filled = execution._partial(error.content, SCHEMA)  # the draft as far as it got: kept, and never called finished
    else:
        runtime._ran_out(run, "form", run.writer)
    parts = parts_of(filled)
    if not parts:
        if run.stopped.is_set():
            raise execution._Stop
        if not run.ledger.cut_off:
            raise execution._Cant(execution._by(NO_DRAFT, run.writer), execution.NOTHING_WRITTEN)
    back = put_back(parts, before)
    if back:
        runtime._step(run, PUT_BACK.format(parts="part" if len(back) == 1 else "parts", labels=", ".join(back)), CHECK)
    flags = check(parts, got["asks"], [(one["name"], one["text"]) for one in got["rests"]])
    runtime._step(run, f"Checked the sums, the figures, the length and the questions: {len(flags)} to look at" if flags else
                  "Checked the sums, the figures, the length and the questions: nothing flagged", CHECK,
                  {"kind": "flags", "items": [flag["says"] for flag in flags]})
    asks = " and ".join(name for name, _ in got["asks"][:3]) + (" and more" if len(got["asks"]) > 3 else "")
    rests = got["rests"]
    says = [WRITTEN_FROM.format(asks=asks, count=f"{len(rests)} course file{'s' if len(rests) != 1 else ''}",
                                where=" and ".join(dict.fromkeys(one["within"] for one in rests)), names=", ".join(one["name"] for one in rests))
            if rests else WRITTEN_ALONE.format(asks=asks)]
    if got["left"]:
        says.append(NO_ROOM.format(names=", ".join(got["left"])))
        run.limits.append(says[-1])
    run.draft = {"parts": parts, "note": _clean(filled.get("note"), LINE_CHARS), "flags": flags,
                 "rests": [{"name": one["name"], "why": one["why"], "words": one["words"]} for one in rests], "left": list(got["left"])}
    run.lead = "\n".join(says)
    run.answer = run.own = "\n\n".join(part["answer"] for part in parts if part["answer"])
    return run.lead + "\n\n" + as_text(run.draft), []


def heading(label: str) -> str:
    return f"Part {label}" if re.fullmatch(r"[\divxlc]{1,6}[.)]?|[a-z][.)]?", str(label).strip(), re.I) else str(label).strip()


def as_text(draft: dict) -> str:
    """A draft as plain text: what a block, a kept file or an older page shows."""
    out = [draft["note"]] if draft.get("note") else []
    for part in draft.get("parts") or []:
        lines = [f"## {heading(part['part'])}" + (" (yours)" if part.get("by") in (YOURS, CHANGED) else ""), part["answer"] or "(nothing written yet)"]
        lines += [f"Rests on: {part['rests_on']}"] if part.get("rests_on") else []
        lines += [f"Needs from you: {part['needs']}"] if part.get("needs") else []
        lines += [f"Unsure: {part['why'] or 'the model could not tell whether this is right'}"] if part.get("unsure") else []
        lines += [f"Flagged: {flag['says']}" for flag in draft.get("flags") or [] if flag.get("part") == part["part"]]
        out.append("\n\n".join(lines))
    loose = [flag["says"] for flag in draft.get("flags") or [] if not flag.get("part")]
    if loose:
        out.append("## To look at\n\n" + "\n".join(f"- {says}" for says in loose))
    return "\n\n".join(out)


# ---------------------------------------------------------------- code's checks: they flag, and never rewrite

A_VALUE = r"\d[\d,]*(?:\.\d+)?"
TOKEN = re.compile(rf"{A_VALUE}\s?%?|[^\W\d_]+|\S")
CLOSE = 0.005         # a sum off by less than this share is rounding, and says nothing
CONVERSIONS = (10, 12, 24, 60, 100, 1000, 3600)  # a figure that is one the sources hold, times or over one of these, was worked out, not made up
LIMIT = re.compile(r"(?P<low>\d{2,5})\s*(?:-|–|—|to)\s*(?P<high>\d{2,5})\s+words"
                   r"|(?:at most|no more than|not more than|maximum(?: of)?|max\.?|up to|under|fewer than|less than|within|≤|<=)\s*(?P<most>\d{2,5})\s+words"
                   r"|(?:at least|minimum(?: of)?|min\.?|no fewer than|not less than|≥|>=)\s*(?P<least>\d{2,5})\s+words", re.I)
ASKED_OF = re.compile(r"\b(?:question|q|part|problem|task|item|exercise)\s*\.?\s*(\d{1,2})\b", re.I)
NUMBERED = re.compile(r"^\s*(?:(?:question|q|problem|part|task|exercise)\s*)?(\d{1,2})\s*[.):]\s+\S", re.I | re.M)


def _number(text: str) -> float:
    return float(text.replace(",", "").replace("%", "").strip())


def _tail(segment: str) -> list | None:
    """The sum a stretch of text ends in, as numbers and operators, or None when it ends in
    none that can be read surely. A word after a number is its unit and is passed over, a
    slash tight between two words belongs to a unit ("L/s"), "of" after a percentage
    multiplies, and a number written onto a word ("Q2") is a label. A sum that begins with
    something that can't be read ("V × 8 / 24") is no sum here: read from its middle, it
    would be called wrong."""
    found = list(TOKEN.finditer(segment))
    word = lambda text: bool(re.fullmatch(r"[^\W\d_]+", text))  # noqa: E731
    tight = lambda at: at > 0 and found[at - 1].end() == found[at].start()  # noqa: E731
    kinds: list[tuple[str, object]] = []
    for at, match in enumerate(found):
        token = match.group().strip()
        before = kinds[-1] if kinds else ("", None)
        after = found[at + 1].group().strip() if at + 1 < len(found) else ""
        number_next = bool(re.match(r"\d|\(", after))
        if re.fullmatch(rf"{A_VALUE}\s?%?", token):
            if tight(at) and word(found[at - 1].group().strip()):
                kinds.append(("other", None))  # Q2, Lab3: a label
            else:
                kinds.append(("percent" if token.endswith("%") else "number", _number(token) / 100 if token.endswith("%") else _number(token)))
        elif token in "()":
            kinds.append(("paren", token))
        elif token == "/":
            spaced = not tight(at) or (at + 1 < len(found) and found[at].end() != found[at + 1].start())
            if not spaced and word(after) and before[0] == "unit":
                kinds.append(("unit", None))  # the slash of a unit
            else:
                kinds.append(("op", "/"))
        elif len(token) == 1 and token in "×*·÷+−–-":
            kinds.append(("op", "*" if token in "×*·" else "/" if token == "÷" else "+" if token == "+" else "-"))
        elif token in ("x", "X") and number_next and before[0] in ("number", "percent", "unit", "paren"):
            kinds.append(("op", "*"))
        elif token.lower() == "of" and before[0] == "percent":
            kinds.append(("op", "*"))
        elif token in ("%", "³", "²", "°") or (word(token) and len(token) <= 8 and (before[0] in ("number", "percent") or (before[0] == "unit" and found[at - 1].group().strip() == "/"))):
            kinds.append(("unit", None))
        else:
            kinds.append(("other", None))
    out: list = []
    for kind, value in reversed(kinds):
        if kind == "other":
            break
        if kind != "unit":
            out.insert(0, value)
    while out and out[0] == "-":
        out.pop(0)  # a dash before a sum is punctuation
    if not out or (isinstance(out[0], str) and out[0] != "("):
        return None
    numbers = [one for one in out if not isinstance(one, str)]
    operators = [one for one in out if isinstance(one, str) and one not in "()"]
    return out if len(numbers) >= 2 and operators else None


def _value(tokens: list) -> float | None:
    """What a sum comes to, by the usual order, or None when it isn't well formed."""
    place = [0]

    def atom():
        if place[0] >= len(tokens):
            raise ValueError
        token = tokens[place[0]]
        place[0] += 1
        if token == "(":
            value = lower()
            if place[0] >= len(tokens) or tokens[place[0]] != ")":
                raise ValueError
            place[0] += 1
            return value
        if isinstance(token, str):
            raise ValueError
        return token

    def higher():
        value = atom()
        while place[0] < len(tokens) and tokens[place[0]] in ("*", "/"):
            operator = tokens[place[0]]
            place[0] += 1
            other = atom()
            value = value * other if operator == "*" else value / other
        return value

    def lower():
        value = higher()
        while place[0] < len(tokens) and tokens[place[0]] in ("+", "-"):
            operator = tokens[place[0]]
            place[0] += 1
            other = higher()
            value = value + other if operator == "+" else value - other
        return value

    try:
        value = lower()
        return value if place[0] == len(tokens) else None
    except (ValueError, ZeroDivisionError, IndexError):
        return None


def _shown(value: float) -> str:
    return f"{value:,.4f}".rstrip("0").rstrip(".") if abs(value) < 1000 else f"{value:,.2f}".rstrip("0").rstrip(".")


def sums(text: str) -> list[dict]:
    """Every written-out sum of a text that can be read surely: what stands before an equals
    sign, what it comes to, what the text says it comes to, and whether the two agree but for
    rounding."""
    out = []
    for line in str(text or "").split("\n"):
        pieces = line.split("=")
        for left, right in zip(pieces, pieces[1:]):
            tokens = _tail(left)
            stated = re.match(rf"\s*(?:about|approximately|roughly|≈|~)?\s*({A_VALUE})\s?(%?)", right, re.I)
            if not tokens or not stated:
                continue
            value = _value(tokens)
            if value is None:
                continue
            says = _number(stated.group(1))
            decimals = len(stated.group(1).split(".")[1]) if "." in stated.group(1) else 0
            near = lambda claimed: abs(value - claimed) <= 0.5 * 10 ** -decimals + 1e-9 or abs(value - claimed) <= CLOSE * max(abs(value), abs(claimed))  # noqa: E731
            holds = near(says) or (bool(stated.group(2)) and near(says / 100)) or (bool(stated.group(2)) and abs(value * 100 - says) <= 0.5 * 10 ** -decimals + 1e-9)
            out.append({"sum": " ".join(left.split())[-80:].strip(), "comes_to": value, "says": says, "written": stated.group(1) + stated.group(2), "holds": holds})
    return out


def _held(number: str, basis: str, values: set[float]) -> bool:
    """Whether a figure of the draft is one its sources hold: as written, as the percentage of
    a fraction or the fraction of a percentage, or as a source's figure times or over a
    conversion (two hours as 7,200 seconds)."""
    plain = number.replace(",", "").rstrip(".")
    if plain in basis:
        return True
    try:
        value = float(plain)
    except ValueError:
        return True
    near = lambda a, b: abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))  # noqa: E731
    return any(near(value, held * by) or near(value * by, held) for held in values for by in (1, *CONVERSIONS))


def _comes_of(plain: str, others: list[float]) -> bool:
    """Whether a figure is what two other figures of its part come to: their sum, their difference,
    their product or one over the other, to the figure's own rounding. Such a figure was worked
    out where it stands, whether or not an equals sign says so ("too big by 990": the real plan's
    words, 22 December 2026, of 5,940 and 4,950 in the same part). Only figures of two digits or
    more count as the others: with a single digit, nearly any figure is two others' doing. The
    caller keeps this from a figure that a written-out sum starts from."""
    try:
        value = float(plain)
    except ValueError:
        return False
    slack = 0.5 * 10 ** -(len(plain.split(".")[1]) if "." in plain else 0) + 1e-9
    for at, one in enumerate(others):
        for other in others[at + 1:]:
            made = [one + other, abs(one - other), one * other, *([one / other] if other else []), *([other / one] if one else [])]
            if any(abs(each - value) <= slack for each in made):
                return True
    return False


def check(parts: list[dict], asks: list[tuple[str, str]], rests: list[tuple[str, str]]) -> list[dict]:
    """What code can decide about a draft, each as a flag for the person to look at: `part`
    (its label, or "" for the whole draft), `kind` and `says`. Nothing in the draft is changed.
    A sum off by less than half a percent is taken for rounding and not flagged, a figure is
    checked only where it has two digits or more, one that two others of its part come to was
    worked out there, and a part the student wrote is theirs and is not checked."""
    flags: list[dict] = []
    flag = lambda part, kind, says: flags.append({"part": part, "kind": kind, "says": says})  # noqa: E731
    asked = "\n\n".join(text for _, text in asks)
    basis = execution._digits("\n".join([asked, *[text for _, text in rests]]))
    values = set()
    for found in re.findall(A_VALUE, basis):
        try:
            values.add(float(found))
        except ValueError:
            pass
    worked: set[str] = set()
    for part in parts:
        if part.get("by") in (YOURS, CHANGED):
            worked |= {execution._digits(number).rstrip(".") for number in execution.A_NUMBER.findall(part["answer"])}
            continue
        found = sums(part["answer"])
        for one in found:
            if not one["holds"]:
                flag(part["part"], "sum", f"{heading(part['part'])} writes {one['sum']} = {one['written']}. By the numbers written there it comes to {_shown(one['comes_to'])}.")
        # What follows an equals sign was worked out in the draft, and the sums above judge it where they can: only a
        # figure stated as given is held against the sources.
        derived = {execution._digits(number).rstrip(".") for piece in part["answer"].split("=")[1:] for number in execution.A_NUMBER.findall(piece[:40])[:1]}
        worked |= derived
        loose, own = [], {}
        operands = {token for line in part["answer"].split("\n") for left in line.split("=")[:-1] for token in (_tail(left) or []) if not isinstance(token, str)}
        for number in execution.A_NUMBER.findall(part["answer"]):
            try:
                own[execution._digits(number).rstrip(".")] = float(execution._digits(number).rstrip("."))
            except ValueError:
                pass
        for number in dict.fromkeys(execution.A_NUMBER.findall(part["answer"])):
            plain = execution._digits(number).rstrip(".")
            if plain in derived or plain in worked or _held(number, basis, values):
                continue
            # A figure a written-out sum starts from is not excused this way: any such figure is what the sum's result and
            # its other figure come to, and a made-up one would pass.
            if own.get(plain) not in operands and _comes_of(plain, [value for other, value in own.items() if other != plain]):
                continue
            loose.append(number.rstrip("."))
        if loose:
            flag(part["part"], "figure", f"{heading(part['part'])} gives {', '.join(loose[:6])}{' and more' if len(loose) > 6 else ''}, which nothing it was written from holds. "
                 "If it was worked out, check how; if it was taken as given, it was not given.")
    # The length the instructions set, quoted with the line that sets it: of one question where the line names one, else of the whole draft.
    by_number = {}
    for part in parts:
        found = re.search(r"\d{1,2}", part["part"])
        if found:
            by_number.setdefault(int(found.group()), part)
    for line in asked.split("\n"):
        limit = LIMIT.search(line)
        if not limit:
            continue
        names = ASKED_OF.search(line) or re.match(r"\s*(\d{1,2})\s*[.):]", line)
        one = by_number.get(int(names.group(1))) if names else None
        if names and not one:
            continue
        if one is not None and one.get("by") in (YOURS, CHANGED):
            continue
        words = len(one["answer"].split()) if one else sum(len(part["answer"].split()) for part in parts)
        low = int(limit.group("low") or limit.group("least") or 0)
        high = int(limit.group("high") or limit.group("most") or 0)
        if (low and words < low) or (high and words > high):
            what = heading(one["part"]) if one else "The draft"
            flag(one["part"] if one else "", "length", f"{what} is {words} words, and the instructions say: \u201c{' '.join(line.split())[:QUOTED]}\u201d")
    # A question of the instructions with no part, where they number their questions plainly from 1.
    numbers = [int(number) for number in NUMBERED.findall(asked)]
    if len(numbers) >= 2 and numbers == list(range(1, len(numbers) + 1)) and by_number:
        for number in numbers:
            if number not in by_number:
                flag("", "missing", f"The instructions have a question {number}, and the draft has no part for it.")
    # Lines that read like orders to whoever reads them, in anything the draft was written from. They were read as they
    # stand: nothing is taken out, and this can't stop a line from bending the draft. It says where to look.
    from .orchestration import suspicious
    for name, text in [*asks, *rests]:
        lines = suspicious(text)
        if lines:
            flag("", "orders", f"{name} has {'a line that reads' if len(lines) == 1 else 'lines that read'} like an order to whoever reads it: "
                 + " ".join(f"\u201c{line[:QUOTED]}\u201d" for line in lines[:3]) + ". It was read as it stands, so look at what the draft made of it.")
    return flags[:MAX_FLAGS]
