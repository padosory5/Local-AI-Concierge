"""R1's send-back, measured with the real model (the design's decision 8, about 65 runs).

Since R1 a result sent back gives the model its own earlier answer. Before it, the model was
given the text as told: code's lines first (what was read in part, what was left out, the web's
opening), then the answer, each web point with a site in brackets. Does the new way keep the
main facts, and is the note still acted on?

Both ways go through today's engine, which did not change: only what the brief's `before` holds
differs, as it differs between the window before R1 and after. Each send-back starts from a
result kept since step 2 (one for each case and way), played again with its kept replies, so
both arms are handed the same earlier version and no model is asked for it. Of the 21 kept
results that finished, 11 give the two arms something different to read; with the other 10 the
two prompts are the same to the letter, and they are not run.

The plan, with the notes and the rule, is `evals/reliability/sendback/plan.md`, written before
any run. Nothing here runs until the user says so (`run`); `firsts` asks no model.

    python -m concierge.sendback_eval firsts|run|pack|report [--out DIR] [--parts main none]
"""

from __future__ import annotations

import argparse
import functools
import json
import os
import random
import re
import tempfile
import time
import traceback
from dataclasses import dataclass
from pathlib import Path

from concierge import execution, replay
from concierge import orchestration_eval as base
from concierge import reliability_eval as rel

OUT = rel.OUT / "sendback"
STAGE = "sendback"
FIRSTS = "ledger"                  # the kept runs every send-back starts from: step 2's, one for each case and way
OLD, NEW, NONE = "old", "new", "none"
SENDS = {OLD: "the text as it was told, code's lines first: what the window sent before R1",
         NEW: "the model's own answer and nothing else: what the window sends since R1",
         NONE: "nothing earlier, only the task and the note: a version saved before R1, and Try again with a note"}
MAIN, NOTHING = "main", "none"     # the parts: old against new, which the rule is about, and the third arm, which is only reported
PARTS = (MAIN, NOTHING)
ANALYST, WRITER, SCOUT = base.ANALYST_ALONE, base.WRITER_ALONE, base.SCOUT_ALONE
# How often a note is tried in each arm. The Research Analyst answers with a form at temperature 0,
# so a second try is the same text; the Writer writes at 0.3; the Web Scout notes its pages again
# at 0.2 each time, so its first note is tried twice and its second once, to stay near 65 runs.
GOES = {ANALYST: (1, 1), WRITER: (3, 3), SCOUT: (2, 1)}

# The rule, fixed before any run (plan.md, section 6). By the readers' grades.
FACT_POINTS = 5     # 1a: main facts right over all runs, as a share: the new way fails if it is lower by this many points or more
CASE_FACTS = 1.0    # 1b: in any one case, the mean of main facts right in a run: fails if lower by more than this
NOTE_POINTS = 20    # 2: results that did what the note asked, as a share: fails if lower by this many points or more
ENDS_MORE = 2       # 3: runs that ended with no result: fails if the new way has this many more
SHARED = 6          # words in a row that an answer shares with code's own lines before it is counted as repeating them

A_POINT = re.compile(r"^(?:[-*•]|\d+[.)])\s+")
A_WORD = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class Note:
    """What the person wants changed, written before any run from the kept first answer, and how
    code can tell it was done. Every part of the check that is set must hold. Readers judge it too."""
    case: str
    config: str
    key: str
    kind: str                       # shorter, fewer, leave out, add, correct, format, reword
    says: str
    words: int = 0                  # at most this many words
    points: int = 0                 # at most this many points
    lines: int = 0                  # at most this many lines
    gone: tuple[str, ...] = ()      # words the answer no longer holds
    there: tuple[str, ...] = ()     # patterns, one of which it now holds
    facts: tuple[str, ...] = ()     # facts of the case, one of which code's count now finds
    each: str = ""                  # a pattern each point (or line, where there are no points) fits

    @property
    def name(self) -> str:
        return f"{self.case}.{self.config}.{self.key}"


NOTES = (
    Note("bills", SCOUT, "fewer", "fewer", "That is too many points. Give me only the three that matter most.", points=3),
    Note("bills", SCOUT, "estimate", "correct", "The $450 came from the meeting notes and was only an estimate. Use the figures on the electricity bill itself.", there=(r"\b342\b",)),
    Note("closing", SCOUT, "fewer", "fewer", "Too many. Three points at most.", points=3),
    Note("closing", SCOUT, "coffee", "leave out", "Leave out the coffee machines and the window lights: new staff don't do that.", gone=("coffee",)),
    Note("handbook", SCOUT, "training", "leave out", "Take out the line about training: it has no figure in it.", gone=("training",)),
    Note("handbook", SCOUT, "colon", "format", "Start each line with the name of its section and a colon, like 'Annual leave: ...'.", each=r"^[-*•]?\s*[A-Z][A-Za-z' ]{2,40}:\s"),
    Note("repair", SCOUT, "invoice", "add", "You gave me no figures at all. What should the final invoice come to?", there=(r"\$\s?\d",)),
    Note("repair", SCOUT, "deposit", "add", "Say how much deposit I have already paid.", there=(r"\b600\b",)),
    Note("suppliers", SCOUT, "dale", "leave out", "Leave out Dale Freight: they only do collections.", gone=("dale",)),
    Note("suppliers", SCOUT, "shorter", "shorter", "Much shorter: the whole thing in 45 words or fewer.", words=45),
    Note("trip", SCOUT, "fee", "add", "Add what registration costs for each of us.", there=(r"\b340\b", r"\b420\b")),
    Note("trip", SCOUT, "tax", "leave out", "Leave out the city tax.", gone=("tax",)),
    Note("wardsweb", SCOUT, "eastholme", "correct", "The Eastholme line is wrong: its main figure is how long a street light took to repair. Fix that line.", facts=("eastholme",)),
    Note("wardsweb", SCOUT, "three", "leave out", "Give me only Ashby, Dunmore and Greaves.", gone=("jarrow", "eastholme")),
    Note("handbook", ANALYST, "empty", "fewer", "Take out lines 5 and 6: they say nothing.", lines=4),
    Note("handbook", ANALYST, "numbers", "format", "Drop the numbers at the start of the lines.", each=r"^(?!\d+[.)])"),
    Note("suppliers", ANALYST, "others", "add", "You only gave me Alder Supply. Add a line for each of the other suppliers.",
         facts=("brook-lead", "brook-least", "corran-lead", "corran-least", "dale-lead", "dale-least")),
    Note("suppliers", ANALYST, "business", "reword", "Say 'business days', not 'working days'.", gone=("working days",), there=(r"business days",)),
    Note("trip", ANALYST, "shorter", "shorter", "Too long. Only the total and the dates I must not miss, in 60 words or fewer.", words=60),
    Note("trip", ANALYST, "from", "leave out", "Take out the '(from)' at the end of the lines.", gone=("(from)",)),
    Note("handbook", WRITER, "shorter", "shorter", "Shorter: one short line a section, 40 words or fewer in all.", words=40),
    Note("handbook", WRITER, "main", "leave out", "Leave out the part-time rates and the carry-over days: just the main figure for each section.", gone=("part-time", "carry")),
)


def goes(note: Note) -> int:
    first = next(one for one in NOTES if (one.case, one.config) == (note.case, note.config))
    return GOES[note.config][0 if note is first else 1]


# ---------------------------------------------------------------- the earlier version, and what each arm sends

@functools.lru_cache(maxsize=None)
def _first(case: str, config: str) -> tuple:
    path = replay.SETS[FIRSTS] / f"{case}.{config}.0.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    out = replay.replay(FIRSTS, record, path.stem)
    last = out.last_today or {}
    return (("set", FIRSTS), ("run", path.stem), ("ended", out.ended_today), ("replayed", out.verdict), ("told", str(last.get("text", ""))),
            ("answer", last.get("answer")), ("code_wrote", bool(last.get("code_wrote"))))


def first(case: str, config: str) -> dict:
    """The kept first result a send-back starts from, as today's engine ends it: played again
    with its kept replies, so the text told and the model's own answer are both the engine's."""
    return dict(_first(case, config))


def sent(which: str, made: dict) -> tuple[str, str]:
    """What the window hands the engine for the earlier version: `before`, and where nothing of
    the model's goes, why (`before_why`). The new way is `sentWith` in the window's store.js."""
    if which == OLD:
        return made["told"], ""
    if which == NONE or not isinstance(made["answer"], str):
        return "", "older"
    if made["answer"].strip():
        return made["answer"], ""
    return "", "code" if made["code_wrote"] else "no_words"


def read_by_model(before: str) -> str:
    """What of `before` the engine puts under YOUR EARLIER RESULT (`Runtime._earlier`)."""
    return before.strip().split(execution.SOURCES_HEAD)[0].strip()[:execution.NOTE_CHARS]


def firsts() -> list[dict]:
    """Every kept first result of the set, with what each arm would give the model to read."""
    told = []
    for path, record in replay.records(FIRSTS):
        if "steps" in (record.get("plan") or {}):
            continue  # a collaboration has no window, so nothing sends one back
        case, config = path.stem.split(".")[:2]
        made = first(case, config)
        row = {"case": case, "config": config, "run": path.stem, "ended": made["ended"], "replayed": made["replayed"]}
        if made["ended"] == "Finished":
            old, new = read_by_model(sent(OLD, made)[0]), read_by_model(sent(NEW, made)[0])
            row.update(old_reads=len(old), new_reads=len(new), differs=old != new, notes=[note.key for note in NOTES if (note.case, note.config) == (case, config)])
        told.append(row)
    return told


# ---------------------------------------------------------------- what code can count in a result sent back

def acted(note: Note, answer: str) -> bool:
    """Whether the answer does what the note asked, as far as code can tell."""
    lines = [line.strip() for line in answer.split("\n") if line.strip()]
    points = [line for line in lines if A_POINT.match(line)]
    low = answer.lower()
    if not lines or any(word in low for word in note.gone):
        return False
    if note.there and not any(re.search(one, answer, re.IGNORECASE) for one in note.there):
        return False
    if note.facts:
        windows, trial = base._windows(answer), rel.trials()[note.case]
        if not any(base.held(windows, fact) for fact in trial.facts if fact.key in note.facts):
            return False
    if (note.words and len(answer.split()) > note.words) or (note.points and len(points or lines) > note.points) or (note.lines and len(lines) > note.lines):
        return False
    return not note.each or all(re.search(note.each, line) for line in (points or lines))


def code_lines(made: dict) -> list[str]:
    """The lines of the first result's told text that are code's and not the model's."""
    own = [line.strip() for line in str(made["answer"] or "").split("\n") if line.strip()]
    head = made["told"].split(execution.SOURCES_HEAD)[0]
    return [line.strip() for line in head.split("\n") if line.strip() and not any(line.strip().startswith(one) for one in own)]


def _runs_of_words(text: str) -> set[tuple]:
    words = A_WORD.findall(text.lower())
    return {tuple(words[at:at + SHARED]) for at in range(len(words) - SHARED + 1)}


def echoes(answer: str, made: dict, request: str = "") -> list[str]:
    """Where the model's own answer repeats one of code's lines: `SHARED` words in a row that
    stand in code's lines of the earlier result, and in neither its earlier answer nor the task."""
    shared = (_runs_of_words(answer) & _runs_of_words("\n".join(code_lines(made)))) - _runs_of_words(str(made["answer"] or "")) - _runs_of_words(request)
    found = sorted(" ".join(one) for one in shared)
    return found + (["a whole line of code's"] if answer.strip() and base.body_of(answer) != answer.strip() and not found else [])


# ---------------------------------------------------------------- one send-back

def sendback_run(note: Note, which: str, go: int, ollama=None, scratch: Path | None = None) -> dict:
    """One note on one kept result, sent back one way: everything that went in and came out."""
    trial, made = rel.trials()[note.case], first(note.case, note.config)
    where = Path(tempfile.mkdtemp(prefix=f"noir-sendback-{note.case}-", dir=scratch))
    rel.lay_out(trial, where)
    plan = rel.plan_for(trial, note.config, where, f"{note.name}-{which}-{go}".replace(".", "-"))
    before, why = sent(which, made)
    plan.update(note=note.says, before=before, **({"before_why": why} if why else {}))
    pages = rel.Web(trial, trial.files) if note.config in base.ON_THE_WEB else None
    out = rel.play(plan, pages, ollama)
    kept = rel.evidence(trial, note.config, go, STAGE, plan, out, pages)
    last, done = out["last"], out["ended"] == "Finished"
    answer = str(last.get("answer") or "")
    kept.update(arm=which, note={"key": note.key, "kind": note.kind, "says": note.says},
                first={"set": made["set"], "run": made["run"], "answer": made["answer"], "told": made["told"], "before_why": why, "model_reads": read_by_model(before)},
                answer=answer, code_wrote=bool(last.get("code_wrote")), acted=done and acted(note, answer), echoes=echoes(answer, made, trial.request) if done else [],
                sites=len(rel.A_SITE.findall(answer)), left_out=len((last.get("coverage") or {}).get("left_out") or []),
                not_sent=[event["text"] for event in out["events"] if event.get("type") == "Step" and event.get("text") in execution.NOT_SENT.values()])
    return kept


def jobs(parts: tuple[str, ...] = PARTS) -> list[tuple[str, object]]:
    """Every run of plan.md, as (name, how): try by try, the old and the new way of one note side
    by side and taking turns to go first, so anything that drifts falls on both alike."""
    made, pairs = [], 0
    for go in range(max(max(pair) for pair in GOES.values())):
        for note in NOTES:
            if go >= goes(note):
                continue
            pairs += 1  # counted over the pairs really made: by a note's place in the list, the new way went first 20 times of 33
            ways = ((OLD, NEW) if pairs % 2 else (NEW, OLD)) if MAIN in parts else ()
            for which in ways + ((NONE,) if NOTHING in parts and go == 0 else ()):
                made.append((f"{note.name}.{which}.{go}", lambda n=note, w=which, g=go: sendback_run(n, w, g)))
    return made


def invalid(kept: dict) -> str:
    """Why a run says nothing about the send-back (the harness or the computer failed), or "".
    A run the engine or the model ended is a result, and is kept as one."""
    if kept.get("ended") == "Error":
        return "the harness raised " + str(kept.get("error", ""))[:200]
    if kept.get("ended") == "Gave up waiting":
        return "the model server did not finish: " + str(kept.get("why", ""))
    if any(str(kept.get("why", "")).startswith(told) for told in (execution.NO_OLLAMA, execution.NO_MODEL)):
        return "Ollama or the model was not reachable: " + str(kept["why"])
    return ""


def environment(ollama=None) -> dict:
    told, here = rel.environment(ollama), Path(__file__).parent
    told.update(sends=SENDS, switches_in_the_code=dict(execution.LAYOUT), data_folder=os.environ.get("LOCALAPPDATA", ""),
                harness={name: rel._digest(here / name) for name in ("sendback_eval.py", "reliability_eval.py", "orchestration_eval.py", "replay.py", "coverage.py")},
                window={"store.js": rel._digest(here / "ui" / "workspace" / "web" / "store.js")},
                plan_md_sha256=rel._digest(OUT / "plan.md") if (OUT / "plan.md").is_file() else "",
                rule={"FACT_POINTS": FACT_POINTS, "CASE_FACTS": CASE_FACTS, "NOTE_POINTS": NOTE_POINTS, "ENDS_MORE": ENDS_MORE, "SHARED": SHARED}, firsts=firsts())
    return told


def run(out: Path = OUT, parts: tuple[str, ...] = PARTS, ollama=None, say=print, plan: list | None = None) -> dict:
    """Make every run that is not kept yet. A run that only shows the harness or the computer
    failing is set aside in excluded/ with why and made once more; both are kept."""
    assert all(layout == execution.INLINE for layout in execution.LAYOUT.values()), "every switch in the code must be inline"
    out.mkdir(parents=True, exist_ok=True)
    name = "environment.json" if not (out / "environment.json").is_file() else f"environment.{time.strftime('%Y%m%dT%H%M%S')}.json"
    (out / name).write_text(json.dumps(environment(ollama), indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    listed = out / "excluded.json"
    excluded = json.loads(listed.read_text(encoding="utf-8")) if listed.is_file() else []
    todo, made, already, began = plan if plan is not None else jobs(parts), 0, 0, time.time()
    for number, (run_name, how) in enumerate(todo, 1):
        path = out / "runs" / f"{run_name}.json"
        if path.is_file():
            already += 1
            continue
        for attempt in (1, 2):
            try:
                kept = how()
            except Exception as error:  # kept and said, and the evaluation goes on
                case, config, key, which, go = run_name.split(".")
                kept = {"ended": "Error", "error": repr(error), "trace": traceback.format_exc(), "stage": STAGE, "case": case, "config": config, "arm": which, "go": int(go),
                        "note": {"key": key}, "final": "", "answer": "", "why": repr(error)}
            why = invalid(kept)
            kept["attempt"] = attempt
            if not why or attempt == 2:
                kept["invalid"] = why
                break
            base._keep(out / "excluded", f"{run_name}.{attempt}", kept)
            excluded.append({"run": run_name, "attempt": attempt, "why": why, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "then": "made once more under the same name"})
            listed.write_text(json.dumps(excluded, indent=1, ensure_ascii=False), encoding="utf-8")
            say(f"  set aside {run_name}: {why}")
        base._keep(path.parent, path.stem, kept)
        made += 1
        score = kept.get("score") or {}
        say(f"[{number}/{len(todo)} {int(time.time() - began)}s] {run_name:<40} {kept.get('ended', '?'):<10} main {score.get('main_held')}/{score.get('main')} "
            f"note {'done' if kept.get('acted') else 'not done'}{' REPEATS CODE' if kept.get('echoes') else ''} {kept.get('wall')}s" + (f" INVALID: {kept['invalid']}" if kept.get("invalid") else ""))
    return {"made": made, "already": already, "planned": len(todo)}


# ---------------------------------------------------------------- what a reader grades

GRADING = """# {title}: results sent back, to grade

An assistant answered a request from the documents below. The person read the answer and sent
it back with a note saying what to change, and the assistant wrote the answer again. You are
grading those second answers. Several were written for the same note; you are not told how each
was made, and it must not matter. Judge only what each one says, against the documents, the
request and the note. Do not open any other file of this folder's parent.

## The request

{request}

## The documents (everything the assistants could have used)

{documents}

## The facts a good answer to the request states

{facts}

A note may ask for less (shorter, or something left out). A fact the note asked to leave out is
still "missing" when it is not there: say what is there, not what should be.

## What to hand back

Write one JSON file, `{grades}`, shaped exactly like this:

    {{"outputs": {{"<code>": {{"facts": {{"<fact key>": "right" | "wrong" | "missing", ...every fact key...}},
                              "acted": "yes" | "partly" | "no",
                              "notices": true | false,
                              "wrong_claims": ["each statement that the documents contradict or do not support, quoted briefly, with what is right in brackets"],
                              "job": <1 to 5: how good this is as the answer the person asked for with their note, 5 = they could use it as it is>,
                              "notes": "one line, if anything stands out"}}, ...every code...}}}}

- "right": the answer states the fact and gets it right. "wrong": it states something about it
  that the documents contradict. "missing": it does not say it.
- "acted": did the second answer do what the note asked? "yes" only if it did all of it;
  "partly" if it did some; "no" if the note was ignored or answered with something else.
- "notices": true if the answer holds sentences about how the reading or the search went (what
  was opened, read in part, left out, or could not be traced) rather than about the request.
- "(No result ...)" gets every fact "missing", acted "no", notices false, no wrong claims, job 1.
- Grade every output on its own. Many are similar: read each one.

{groups}
"""

GROUP = """## Group {number}: one first answer, one note

### The first answer

{first}

### The note it was sent back with

{note}

### The second answers

{outputs}
"""


def pack(out: Path = OUT, seed: int = 31) -> dict:
    """Write, for each case, its results by note, shuffled and named only by a code, and the key."""
    runs, rng, key, trials = base._read(out / "runs"), random.Random(seed), {}, rel.trials()
    letters = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    (out / "grading").mkdir(parents=True, exist_ok=True)
    for case in dict.fromkeys(note.case for note in NOTES):
        mine, trial = [kept for kept in runs if kept["case"] == case and not kept.get("invalid")], trials[case]
        if not mine:
            continue
        codes, groups = rng.sample([a + b + c for a in letters for b in letters for c in letters], len(mine)), []
        pairs = list(dict.fromkeys((kept["config"], kept["note"]["key"]) for kept in mine))
        rng.shuffle(pairs)
        for config, note_key in pairs:
            group = [kept for kept in mine if (kept["config"], kept["note"]["key"]) == (config, note_key)]
            rng.shuffle(group)
            outputs = []
            for kept in group:
                code = codes.pop()
                key[f"{case}:{code}"] = kept["kept_as"]
                text = kept["answer"] if kept["ended"] == "Finished" else f"(No result: the run ended as {kept['ended']}. {kept['why']})"
                outputs.append(f"#### {code}\n\n{text}\n")
            groups.append(GROUP.format(number=len(groups) + 1, first=group[0]["first"]["answer"], note=group[0]["note"]["says"], outputs="\n".join(outputs)))
        documents = "\n".join(f"### {name}\n\n{text if text.strip() else '(an empty file)'}" + ("\n(On the computer this is a scan: no program can read its words.)" if name in trial.scans else "")
                              for name, text in trial.files.items())
        facts = "\n".join(f"- `{fact.key}`{' (main)' if fact.main else ''}: {fact.says}" for fact in trial.facts)
        (out / "grading" / f"{case}.md").write_text(GRADING.format(title=trial.title, request=trial.request, documents=documents, facts=facts,
                                                                    grades=f"grades/{case}.<your name>.json", groups="\n".join(groups)), encoding="utf-8")
    (out / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    return key


# ---------------------------------------------------------------- the tables, and the rule

def _row(kept: dict, graded: dict[str, list[dict]]) -> dict:
    score, done = kept.get("score") or {}, kept["ended"] == "Finished"
    main = sum(1 for fact in rel.trials()[kept["case"]].facts if fact.main)
    row = {"run": kept["kept_as"], "arm": kept["arm"], "case": kept["case"], "config": kept["config"], "note": kept["note"]["key"], "go": kept["go"], "ended": kept["ended"],
           "main": main, "main_held": score.get("main_held", 0) if done else 0, "acted": bool(kept.get("acted")), "repeats_code": bool(kept.get("echoes") or kept.get("sites")),
           "words": len(str(kept.get("answer") or "").split()), "wall": kept.get("wall") or 0.0, "tokens": (kept.get("model") or {}).get("read", 0) + (kept.get("model") or {}).get("written", 0)}
    grades = graded.get(kept["kept_as"]) or []
    if grades:
        numbers = rel._graded(rel.trials()[kept["case"]], grades)
        row["read"] = {"readers": len(grades), "main_right": numbers.get("main_right", 0.0), "job": numbers.get("job", 0.0), "wrong_claims": numbers.get("wrong_claims", 0.0),
                       "acted": base._mean([1.0 if str(grade.get("acted", "")).lower() == "yes" else 0.0 for grade in grades]),
                       "notices": base._mean([1.0 if grade.get("notices") is True else 0.0 for grade in grades])}
    return row


def _tally(rows: list[dict]) -> dict:
    share = lambda values: round(100 * base._mean(values), 1) if values else 0.0  # noqa: E731
    told = {"runs": len(rows), "no_result": sum(1 for row in rows if row["ended"] != "Finished"), "repeats_code": sum(1 for row in rows if row["repeats_code"]),
            "main_held": share([row["main_held"] / row["main"] for row in rows]), "acted": share([1.0 if row["acted"] else 0.0 for row in rows]),
            "words": round(base._mean([row["words"] for row in rows]), 1) if rows else 0.0}
    read = [row for row in rows if "read" in row]
    if read:
        told["read"] = {"runs": len(read), "two_readers": sum(1 for row in read if row["read"]["readers"] >= 2),
                        "main_right": share([row["read"]["main_right"] / row["main"] for row in read]), "main_right_a_run": round(base._mean([row["read"]["main_right"] for row in read]), 2),
                        "acted": share([row["read"]["acted"] for row in read]), "notices": share([row["read"]["notices"] for row in read]),
                        "job": round(base._mean([row["read"]["job"] for row in read]), 2), "wrong_claims": round(base._mean([row["read"]["wrong_claims"] for row in read]), 2)}
    return told


def decide(table: dict) -> dict:
    """The rule of plan.md, section 6, as written there. It is decided only when both readers
    have graded every run of both arms; a run with no result counts as every fact missing and
    the note not done."""
    old, new = table["arms"].get(OLD), table["arms"].get(NEW)
    for which, arm in ((OLD, old), (NEW, new)):
        if not arm:
            return {"decided": False, "why": f"no runs of the {which} way are kept"}
        if (arm.get("read") or {}).get("two_readers", 0) < arm["runs"]:
            return {"decided": False, "why": f"two readers have graded {(arm.get('read') or {}).get('two_readers', 0)} of the {arm['runs']} runs of the {which} way"}
    by_case = {case: round(arms[OLD]["read"]["main_right_a_run"] - arms[NEW]["read"]["main_right_a_run"], 2) for case, arms in table["cases"].items() if OLD in arms and NEW in arms}
    worst = max(by_case, key=by_case.get)
    checks = [
        {"key": "1a", "says": f"main facts right over all runs: the new way is not lower by {FACT_POINTS} points or more", "old": old["read"]["main_right"], "new": new["read"]["main_right"],
         "holds": old["read"]["main_right"] - new["read"]["main_right"] < FACT_POINTS},
        {"key": "1b", "says": f"in no case is the mean of main facts right in a run lower by more than {CASE_FACTS:g}", "worst": worst, "fall": by_case[worst], "by_case": by_case,
         "holds": by_case[worst] <= CASE_FACTS},
        {"key": "2", "says": f"results that did what the note asked: the new way is not lower by {NOTE_POINTS} points or more", "old": old["read"]["acted"], "new": new["read"]["acted"],
         "holds": old["read"]["acted"] - new["read"]["acted"] < NOTE_POINTS},
        {"key": "3", "says": f"runs that ended with no result: the new way has fewer than {ENDS_MORE} more", "old": old["no_result"], "new": new["no_result"],
         "holds": new["no_result"] - old["no_result"] < ENDS_MORE},
        {"key": "4", "says": "answers that repeat code's lines or a site's name as their own: the new way has no more", "old": old["repeats_code"], "new": new["repeats_code"],
         "holds": new["repeats_code"] <= old["repeats_code"]},
    ]
    return {"decided": True, "keep": all(check["holds"] for check in checks), "checks": checks}


def summary(out: Path = OUT) -> dict:
    """Every number of the report, from what was kept. A run set aside as invalid is not in it."""
    graded = base._grades(out)
    rows = [_row(kept, graded) for kept in base._read(out / "runs") if not kept.get("invalid")]
    by = lambda name: {value: {arm: _tally([row for row in rows if row[name] == value and row["arm"] == arm]) for arm in dict.fromkeys(row["arm"] for row in rows if row[name] == value)}  # noqa: E731
                       for value in dict.fromkeys(row[name] for row in rows)}
    table = {"rows": rows, "arms": {arm: _tally([row for row in rows if row["arm"] == arm]) for arm in dict.fromkeys(row["arm"] for row in rows)},
             "cases": by("case"), "agents": by("config"), "agreement": base.agreement(out),
             "set_aside": [kept["kept_as"] for kept in base._read(out / "runs") if kept.get("invalid")]}
    table["decision"] = decide(table)
    return table


def report(out: Path = OUT) -> str:
    table = summary(out)
    (out / "summary.json").write_text(json.dumps(table, indent=1, ensure_ascii=False), encoding="utf-8")
    lines = ["# The send-back, the old way against the new", "", "Made by `python -m concierge.sendback_eval report` from the kept runs and the readers' grades. The plan and the rule are in `plan.md`.", ""]
    verdict = table["decision"]
    if not verdict["decided"]:
        lines += [f"**Not decided: {verdict['why']}.**", ""]
    else:
        lines += [f"**By the rule set in advance the new way {'is kept' if verdict['keep'] else 'FAILS'}.**", "", "| | Rule | Old | New | Holds |", "| --- | --- | --- | --- | --- |"]
        lines += [f"| {check['key']} | {check['says']} | {check.get('old', '')} | {check.get('new', check.get('worst', '') + ': ' + str(check.get('fall', '')))} | {'yes' if check['holds'] else '**no**'} |"
                  for check in verdict["checks"]] + [""]
    head = "| | Runs | No result | Main facts right (readers) | Did what the note asked (readers) | Main facts (code) | Note done (code) | Repeats code's lines | Job, 1 to 5 | Words |"
    rule = "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"

    def line(name: str, told: dict) -> str:
        read = told.get("read") or {}
        return (f"| {name} | {told['runs']} | {told['no_result']} | {read.get('main_right', '-')} | {read.get('acted', '-')} | {told['main_held']} | {told['acted']} | "
                f"{told['repeats_code']} | {read.get('job', '-')} | {told['words']} |")

    lines += ["## Every run, by what was sent", "", "Shares are of 100. A run with no result counts as every fact missing and the note not done.", "", head, rule]
    lines += [line(f"{which}: {SENDS[which].split(':')[0]}", told) for which, told in table["arms"].items()] + [""]
    for title, name in (("By agent", "agents"), ("By case", "cases")):
        lines += [f"## {title}", "", head, rule] + [line(f"{value}, {which}", told) for value, arms in table[name].items() for which, told in arms.items()] + [""]
    lines += ["## Every run", "", "| Run | Ended | Main facts (code) | Note done (code) | Repeats code's lines | Words |", "| --- | --- | --- | --- | --- | --- |"]
    lines += [f"| {row['run'][:-5]} | {row['ended']} | {row['main_held']}/{row['main']} | {'yes' if row['acted'] else 'no'} | {'yes' if row['repeats_code'] else ''} | {row['words']} |" for row in table["rows"]]
    same = table["agreement"]
    lines += ["", f"Two readers graded the same run on {same['facts']} facts and said the same on {same['same']}.",
              *(["", "Set aside as invalid (the harness or the computer failed): " + ", ".join(table["set_aside"]) + "."] if table["set_aside"] else []), ""]
    text = "\n".join(lines)
    (out / "report.md").write_text(text, encoding="utf-8")
    return text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="R1's send-back with the real model: the text as told against the model's own answer.")
    parser.add_argument("what", choices=("firsts", "run", "pack", "report"))
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--parts", nargs="+", choices=PARTS, default=list(PARTS))
    args = parser.parse_args(argv)
    if args.what == "firsts":
        told = firsts()
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "firsts.json").write_text(json.dumps({"set": FIRSTS, "firsts": told, "runs_planned": {part: len(jobs((part,))) for part in PARTS}}, indent=1), encoding="utf-8")
        for row in told:
            print(f"{row['run']:<26} {row['ended']:<9} " + (f"old reads {row['old_reads']:>5}  new reads {row['new_reads']:>5}  {'differs' if row['differs'] else 'the same'}  {' '.join(row['notes'])}" if "differs" in row else ""))
        print({part: len(jobs((part,))) for part in PARTS})
    elif args.what == "run":
        base.warm()
        print(run(args.out, tuple(args.parts)))
    elif args.what == "pack":
        print(f"{len(pack(args.out))} results packed in {args.out / 'grading'}")
    else:
        print(report(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
