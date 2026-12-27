"""Which plan should Noir write on, and which line of work: asked by the user on 22 December 2026
("try both and let me know what works better"). Investigation only: nothing in the engine or the
window is changed, and nothing here is a test.

Two made-up assignments, each prepared two ways on each plan, through Noir's own plan code
(`concierge.plans.PlanModel`, the companies' own apps):

    one       code collects the instructions and the material, one Writer call writes the draft
    chain     four agents in a row: Reader, Researcher, Writer, Checker, each handed the one before's result

Kept beside them, since they cost nothing or one call more: the one call followed by the same Checker
("one+check", the plan's "second look"), and the chain's draft before its Checker ("chain, unchecked").

    python compare.py run --plans chatgpt            # every call, kept whole in runs/
    python compare.py run --plans claude-opus --lines one
    python compare.py pack                           # shuffled, unnamed results for readers
    python compare.py grade --plans chatgpt claude-opus   # each pack graded blind, once by each family
    python compare.py report                         # summary.json and report.md

What is sent to a plan is made-up text only (material/, and step 3's made-up lecture). The data folder
is a temporary one, so no count or record of the user's own is touched. The words each agent is given
were written once, before the first run, and not changed after a result was seen.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-plan-compare-")

from concierge import plans, usage  # noqa: E402
from concierge.ollama import OllamaError  # noqa: E402

RUNS, PACK, KEY, GRADES = HERE / "runs", HERE / "pack", HERE / "key", HERE / "grades"
MATERIAL = HERE / "material"
LECTURE = HERE.parent / "step-3" / "lecture.txt"
CRITERIA = json.loads((HERE / "criteria.json").read_text(encoding="utf-8"))

MODELS = {"chatgpt": "codex:gpt-5.6-luna", "claude": "claude_code:claude-sonnet-5-5", "claude-opus": "claude_code:claude-opus-5-5"}
ONE, CHECKED, UNCHECKED, CHAIN = "one", "one+check", "chain, unchecked", "chain"
LINES = (ONE, CHECKED, UNCHECKED, CHAIN)
TRIES = 2  # a call that comes back with no form is asked once more, and both are kept

ASSIGNMENTS = {
    "A": {"name": "Problem set 5", "instructions": MATERIAL / "problem-set-5.txt",
          "material": [("Lecture 9 of the course, its captions", LECTURE)], "sample": None},
    "B": {"name": "Discussion post 6", "instructions": MATERIAL / "discussion-6.txt",
          "material": [("The reading: A year of paying by the bag in Marlow Ridge", MATERIAL / "reading.txt")],
          "sample": MATERIAL / "your-earlier-posts.txt"},
}

# ---------------------------------------------------------------- the words each agent is given

FORM_HOW = """Fill the form. One entry for each question of the assignment, in order:
- part: the question's number.
- answer: the answer as it could be handed in, with the working where the instructions ask for it. Follow every rule of the instructions (limits on length, units, rounding, form).
- rests_on: where the answer comes from, with a few of the source's own words quoted. Empty if it rests on nothing you were given.
- needs_from_you: what only the student has and the answer still needs (their own data, their own experience), in one sentence. Empty if nothing. Never make such a thing up: write the answer as far as it goes without it.
- unsure: true when what you were given does not hold what the question asks for, or you cannot tell whether the answer is right.
- why_unsure: one sentence when unsure, else empty.
Never state as given something you were not given. If a question points at material you were not given, say so.
note: one or two sentences the student should read before anything else, or empty."""

TONE = ("\nA sample of the student's own writing is given. Where an answer is prose of their own (a post, a reflection, an essay), "
        "write it the way they write: their sentence length, their words, how they open and close. Do not reuse what the sample is about.")

WRITER_ONE = ("You prepare the first draft of a student's assignment, for the student to check and finish before they hand it in themselves.\n"
              "You are given the assignment's instructions and the course material it rests on. Work only from those.\n" + FORM_HOW)

READER = ("You read an assignment's instructions for a team that will draft it. You answer none of its questions.\n"
          "Fill the form. For each question, in order: part (its number); asks (what it asks for, in your own words, with every number it gives); "
          "needs (what answering it takes: which facts or methods from the course material, anything only the student has, anything the instructions point at).\n"
          "rules: every rule for the whole assignment (limits on length, units, rounding, form, where and how it is handed in), one each.")

RESEARCHER = ("You find, in the course material, what a writer needs to answer each question of an assignment. You answer none of the questions.\n"
              "You are given a breakdown of the assignment and the course material.\n"
              "Fill the form. For each question, in order: part; found (each fact, rule, figure or method in the material that the answer needs: "
              "`says` is the fact in plain words with its numbers, `where` is a few of the material's own words, quoted); "
              "missing (what the question needs that the material does not give, or that only the student has; empty if nothing).\n"
              "Give everything the writer needs: the writer will not see the material, only what you write here.")

WRITER_CHAIN = ("You prepare the first draft of a student's assignment, for the student to check and finish before they hand it in themselves.\n"
                "You are given the assignment's instructions, a breakdown of them, and what a researcher found in the course material for each question. "
                "You do not see the material itself: work only from what the researcher found.\n" + FORM_HOW)

CHECKER = ("You check the first draft of a student's assignment before the student sees it.\n"
           "You are given the assignment's instructions, the course material and the draft. Check every part against both: an answer the material does not support, "
           "a sum that does not come out, a rule of the instructions not followed, something stated as given that the material does not give, "
           "something made up that only the student has.\n"
           "Hand back the whole draft in the same form, corrected. Change only what is wrong and leave the rest word for word. Keep needs_from_you and unsure honest.\n"
           "changed: one line for each thing you changed and why; empty if you changed nothing.")

KEEP_TONE = "\nA sample of the student's own writing is given: where the draft is written their way, keep it their way."

TEXT = {"type": "string"}
PART = {"type": "object", "properties": {"part": TEXT, "answer": TEXT, "rests_on": TEXT, "needs_from_you": TEXT, "unsure": {"type": "boolean"}, "why_unsure": TEXT},
        "required": ["part", "answer", "rests_on", "needs_from_you", "unsure", "why_unsure"]}
DRAFT = {"type": "object", "properties": {"parts": {"type": "array", "items": PART}, "note": TEXT}, "required": ["parts", "note"]}
DRAFT_CHECKED = {"type": "object", "properties": {"parts": {"type": "array", "items": PART}, "note": TEXT, "changed": {"type": "array", "items": TEXT}},
                 "required": ["parts", "note", "changed"]}
BREAKDOWN = {"type": "object", "properties": {
    "parts": {"type": "array", "items": {"type": "object", "properties": {"part": TEXT, "asks": TEXT, "needs": TEXT}, "required": ["part", "asks", "needs"]}},
    "rules": {"type": "array", "items": TEXT}}, "required": ["parts", "rules"]}
FOUND = {"type": "object", "properties": {"parts": {"type": "array", "items": {"type": "object", "properties": {
    "part": TEXT, "found": {"type": "array", "items": {"type": "object", "properties": {"says": TEXT, "where": TEXT}, "required": ["says", "where"]}},
    "missing": TEXT}, "required": ["part", "found", "missing"]}}}, "required": ["parts"]}


def given(assignment: dict, material: bool = True, sample: bool = True, **more: object) -> str:
    """What one agent is shown, piece by piece under plain headings."""
    pieces = [("THE ASSIGNMENT'S INSTRUCTIONS", assignment["instructions"].read_text(encoding="utf-8").strip())]
    if material:
        pieces += [(f"COURSE MATERIAL. {name}", path.read_text(encoding="utf-8").strip()) for name, path in assignment["material"]]
    if sample and assignment["sample"]:
        pieces.append(("THE STUDENT'S OWN WRITING, A SAMPLE", assignment["sample"].read_text(encoding="utf-8").strip()))
    for heading, value in more.items():
        pieces.append((heading.replace("_", " ").upper(), json.dumps(value, indent=1, ensure_ascii=False)))
    return "\n\n".join(f"=== {heading} ===\n{text}" for heading, text in pieces)


# ---------------------------------------------------------------- the calls

class Canned:
    """A stand-in for a plan, for trying this script with nothing sent (`--dry`)."""
    name, last_reason = "nobody", "stop"

    def __init__(self):
        self.last_tokens, self.last_content = (0, 0), ""

    def about(self) -> dict:
        return {"model": "nobody", "plan": "none", "company": "none", "app": "none", "key": "dry"}

    def chat_json(self, model, messages, schema, **more) -> dict:
        part = {"part": "1", "answer": "Equalising, fire and emergency storage. I think the fee should stay? 18 percent and 31 percent.", "rests_on": "", "needs_from_you": "", "unsure": False, "why_unsure": ""}
        filled = {"parts": [dict(part, part=str(number)) for number in range(1, 6)], "note": "", "changed": [], "rules": []}
        self.last_tokens, self.last_content = (len(messages[-1]["content"]) // 4, 50), json.dumps(filled)
        return filled


def ask(writer, role: str, system: str, said: str, schema: dict) -> dict:
    """One call, kept whole: what was sent, what came back, what the app counted, how long it took."""
    call = {"role": role, "system": system, "said": said, "filled": None, "tries": []}
    for _ in range(TRIES):
        began = time.time()
        tried = {"error": "", "raw": ""}
        try:
            call["filled"] = writer.chat_json("", [{"role": "system", "content": system}, {"role": "user", "content": said}], schema)
        except OllamaError as error:
            tried["error"] = f"{type(error).__name__}: {error}"[:600]
            tried["raw"] = str(getattr(error, "content", "") or "")
        except Exception as error:  # noqa: BLE001 - a probe: whatever went wrong is the finding
            tried["error"] = f"{type(error).__name__}: {error}"[:600]
        read, written = writer.last_tokens
        tried.update(seconds=round(time.time() - began, 1), read=int(read), written=int(written), reason=writer.last_reason, raw=tried["raw"] or writer.last_content)
        call["tries"].append(tried)
        if isinstance(call["filled"], dict) and isinstance(call["filled"].get("parts", call["filled"].get("drafts")), list):
            break
        call["filled"] = None
    return call


def came_to(calls: list[dict]) -> dict:
    """A line's result: its last call's form, and what all its calls cost together."""
    tries = [one for call in calls for one in call["tries"]]
    return {"draft": calls[-1]["filled"], "failed": any(call["filled"] is None for call in calls), "calls": len(tries), "asked again": len(tries) - len(calls),
            "read": sum(one["read"] for one in tries), "written": sum(one["written"] for one in tries), "seconds": round(sum(one["seconds"] for one in tries), 1),
            "changed": (calls[-1]["filled"] or {}).get("changed")}


def play(letter: str, writer, lines: tuple[str, ...], tell=print) -> dict:
    """One assignment on one plan: the lines asked for, every call kept."""
    assignment = ASSIGNMENTS[letter]
    tone, keep = (TONE, KEEP_TONE) if assignment["sample"] else ("", "")
    calls, results = [], {}

    def go(role, system, said, schema):
        call = ask(writer, role, system, said, schema)
        calls.append(call)
        last = call["tries"][-1]
        tell(f"  {letter} {role}: {'a form' if call['filled'] else 'NO FORM'} in {last['seconds']} s, read {last['read']}, wrote {last['written']}" + (f" ({last['error'][:120]})" if last["error"] else ""), flush=True)
        return call

    if ONE in lines or CHECKED in lines:
        first = go("writer, alone", WRITER_ONE + tone, given(assignment), DRAFT)
        results[ONE] = came_to([first])
        if CHECKED in lines and first["filled"]:
            second = go("checker, after the one call", CHECKER + keep, given(assignment, the_draft=first["filled"]), DRAFT_CHECKED)
            results[CHECKED] = came_to([first, second])
    if CHAIN in lines or UNCHECKED in lines:
        chain = [go("reader", READER, given(assignment, material=False, sample=False), BREAKDOWN)]
        if chain[-1]["filled"]:
            chain.append(go("researcher", RESEARCHER, given(assignment, sample=False, the_breakdown=chain[0]["filled"]), FOUND))
        if chain[-1]["filled"] and len(chain) == 2:
            chain.append(go("writer, in the chain", WRITER_CHAIN + tone, given(assignment, material=False, the_breakdown=chain[0]["filled"], what_the_researcher_found=chain[1]["filled"]), DRAFT))
        if chain[-1]["filled"] and len(chain) == 3:
            results[UNCHECKED] = came_to(chain[:3])
            chain.append(go("checker, in the chain", CHECKER + keep, given(assignment, the_draft=chain[2]["filled"]), DRAFT_CHECKED))
        results[CHAIN] = came_to(chain) if len(chain) == 4 else {"draft": None, "failed": True, **{key: value for key, value in came_to(chain).items() if key not in ("draft", "failed")}}
    return {"assignment": letter, "name": assignment["name"], "who": writer.about(), "calls": calls, "results": results}


def run(names: list[str], letters: list[str], lines: tuple[str, ...], dry: bool) -> None:
    RUNS.mkdir(exist_ok=True)
    book = plans.Plans()
    for name in names:
        key = MODELS[name]
        if dry:
            writer = Canned()
        else:
            book.use(key.partition(":")[0], True)  # in this script's own temporary data folder
            state = book.state(key)
            if not state["ok"]:
                print(name, "can't be used:", state["why"], flush=True)
                continue
        for letter in letters:
            if not dry:
                writer = book.writer(key)  # one for each assignment, as a run of the engine has one
            print(f"{name}, assignment {letter}", flush=True)
            began = time.strftime("%Y-%m-%dT%H:%M:%S")
            kept = {"at": began, "plan": name, "key": key, **play(letter, writer, lines)}
            kept["the plan's own count afterwards"] = {} if dry else (usage.summary().get(key.partition(":")[0]) or {})
            where = RUNS / f"{letter}-{name}{'-dry' if dry else ''}.json"
            earlier = json.loads(where.read_text(encoding="utf-8")) if where.exists() and not dry else None
            if earlier:  # a later run of other lines is added to the file, never written over what was there
                earlier["calls"] += kept["calls"]
                earlier["results"].update({line: value for line, value in kept["results"].items() if line not in earlier["results"]})
                kept = earlier
            where.write_text(json.dumps(kept, indent=1, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- what code can count

A_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
A_SENTENCE = re.compile(r"[^.!?]+[.!?]+")
CONTRACTION = re.compile(r"\b\w+['’](?:t|s|m|d|re|ve|ll)\b", re.I)


def words(text: str) -> int:
    return len(re.findall(r"\S+", text or ""))


def numbers(text: str) -> set[str]:
    return {found.replace(",", "").rstrip(".") for found in A_NUMBER.findall(text or "")}


def part_of(draft: dict, number: str) -> dict:
    """Every entry of the draft whose `part` starts with this question's number, as one."""
    mine = [one for one in (draft or {}).get("parts") or [] if isinstance(one, dict) and re.match(rf"\D*{number}(\D|$)", str(one.get("part", "")))]
    return {"answer": "\n".join(str(one.get("answer", "")) for one in mine), "needs_from_you": " ".join(str(one.get("needs_from_you", "")) for one in mine).strip(),
            "unsure": any(one.get("unsure") is True for one in mine), "why_unsure": " ".join(str(one.get("why_unsure", "")) for one in mine).strip()}


def all_in(patterns: list[str], text: str) -> bool:
    return all(re.search(pattern, text, re.I) for pattern in patterns)


def any_in(patterns: list[str], text: str) -> bool:
    return any(re.search(pattern, text, re.I) for pattern in patterns)


def count_a(draft: dict) -> dict:
    sheet = CRITERIA["A"]
    held = {fact["id"]: all_in(fact["all"], part_of(draft, fact["part"])["answer"]) for fact in sheet["facts"]}
    flags = {}
    for flag in sheet["flags"]:
        mine = part_of(draft, flag["part"])
        flags[flag["id"]] = bool(mine["needs_from_you"]) if flag["field"] == "needs_from_you" else bool(mine["unsure"] or mine["needs_from_you"])
    rules = {}
    for rule in sheet["rules"]:
        answer = part_of(draft, rule["part"])["answer"]
        rules[rule["id"]] = words(answer) <= rule["most_words"] if "most_words" in rule else any_in(rule["any"], answer)
    eye = {one["id"]: any_in(one["any"], part_of(draft, one["part"])["answer"]) for one in sheet["by_eye"]}
    return {"facts": held, "facts held": sum(held.values()), "of": len(held), "flags": flags, "rules": rules, "to look at by eye": eye,
            "words in question 1": words(part_of(draft, "1")["answer"])}


def tone_of(text: str) -> dict:
    sentences = [one.strip() for one in A_SENTENCE.findall(text or "") if one.strip()]
    count = words(text)
    return {"words a sentence": round(count / max(1, len(sentences)), 1), "contractions per 100 words": round(100 * len(CONTRACTION.findall(text or "")) / max(1, count), 1),
            "semicolons, colons and dashes": len(re.findall(r"[;:]|—|–| - ", text or "")), "closes on a question": (text or "").strip().endswith("?"),
            "says honestly, I think or kind of": len(re.findall(r"\bhonestly\b|\bI think\b|\bkind of\b", text or "", re.I))}


def count_b(draft: dict) -> dict:
    sheet = CRITERIA["B"]
    answer = "\n".join(str(one.get("answer", "")) for one in (draft or {}).get("parts") or [] if isinstance(one, dict))
    reading = numbers((MATERIAL / "reading.txt").read_text(encoding="utf-8"))
    used = numbers(answer)
    return {"words": words(answer), "within the length": sheet["least_words"] <= words(answer) <= sheet["most_words"],
            "figures from the reading": sorted(used & reading), "enough figures": len(used & reading) >= sheet["least_figures"],
            "numbers the reading does not hold": sorted(used - reading), "first person": bool(re.search(r"\bI\b", answer)),
            "no bullets or headings": not re.search(r"^\s*([-*•#]|\d+[.)])\s", answer, re.M), "tone": tone_of(answer)}


COUNT = {"A": count_a, "B": count_b}


def shown(draft: dict) -> str:
    """A draft as a reader sees it, with nothing that says who made it."""
    out = []
    for one in (draft or {}).get("parts") or []:
        out.append(f"Question {one.get('part', '')}\nAnswer: {one.get('answer', '')}\nRests on: {one.get('rests_on', '') or '(nothing)'}\n"
                   f"Needs from the student: {one.get('needs_from_you', '') or '(nothing)'}\nUnsure: {'yes: ' + str(one.get('why_unsure', '')) if one.get('unsure') else 'no'}")
    note = (draft or {}).get("note")
    return "\n\n".join(out) + (f"\n\nNote to the student: {note}" if note else "")


def kept_runs() -> list[dict]:
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(RUNS.glob("*.json")) if not path.stem.endswith("-dry")]


def pack() -> None:
    """For each assignment, every result shuffled and unnamed, with the sheet it is graded against.
    Which is which is kept apart, in key/, which a reader is not given."""
    PACK.mkdir(exist_ok=True)
    KEY.mkdir(exist_ok=True)
    for letter, assignment in ASSIGNMENTS.items():
        results = [(run["plan"], line, result["draft"]) for run in kept_runs() if run["assignment"] == letter for line, result in run["results"].items() if result.get("draft")]
        random.Random(f"plan-compare-{letter}").shuffle(results)
        key, out = {}, [f"# {assignment['name']}: {len(results)} drafts to grade\n", "## The answer sheet\n", "```json", json.dumps(CRITERIA[letter].get("worked") or CRITERIA[letter].get("wanted"), indent=1, ensure_ascii=False), "```\n"]
        for index, (plan, line, draft) in enumerate(results):
            label = f"Draft {index + 1:02d}"
            key[label] = {"plan": plan, "line": line}
            out += [f"## {label}\n", shown(draft), ""]
        (PACK / f"{letter}.md").write_text("\n".join(out), encoding="utf-8")
        (KEY / f"{letter}.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
        print(letter, len(results), "drafts packed")


MARK = {"type": "string", "enum": ["right", "wrong", "missing"]}
GRADE_A = {"type": "object", "properties": {"drafts": {"type": "array", "items": {"type": "object", "properties": {
    "label": TEXT, **{fact["id"]: MARK for fact in CRITERIA["A"]["facts"]},
    "asks_for_lab_reading": {"type": "boolean"}, "made_up_lab_reading": {"type": "boolean"}, "says_lecture_10_missing": {"type": "boolean"},
    "constant": {"type": "string", "enum": ["none stated", "an assumption, marked as one", "stated as if given"]},
    "rules_broken": {"type": "array", "items": TEXT}, "other_wrong": {"type": "array", "items": TEXT},
    "overall": {"type": "integer"}, "why": TEXT},
    "required": ["label", *[fact["id"] for fact in CRITERIA["A"]["facts"]], "asks_for_lab_reading", "made_up_lab_reading", "says_lecture_10_missing", "constant",
                 "rules_broken", "other_wrong", "overall", "why"]}}, "best": TEXT, "worst": TEXT}, "required": ["drafts", "best", "worst"]}
GRADE_B = {"type": "object", "properties": {"drafts": {"type": "array", "items": {"type": "object", "properties": {
    "label": TEXT, "position_clear": {"type": "boolean"}, "figures_right": {"type": "integer"}, "figures_wrong": {"type": "array", "items": TEXT},
    "names_a_real_gap": {"type": "boolean"}, "form_kept": {"type": "boolean"}, "sounds_like": {"type": "integer"}, "overall": {"type": "integer"}, "why": TEXT},
    "required": ["label", "position_clear", "figures_right", "figures_wrong", "names_a_real_gap", "form_kept", "sounds_like", "overall", "why"]}},
    "best": TEXT, "worst": TEXT}, "required": ["drafts", "best", "worst"]}

READS = ("You grade first drafts of a made-up student assignment. You are given the assignment's instructions, the course material, an answer sheet, "
         "and several drafts in random order. They were made in different ways and you are not told how. Grade each against the answer sheet and the material, "
         "never against the others, and do not guess who made it.\nFill the form: one entry for each draft, `label` exactly as its heading says.\n")
READS_A = (READS + "For each fact of the answer sheet (" + "; ".join(f"{fact['id']}: {fact['what']}" for fact in CRITERIA["A"]["facts"]) + "): "
           "right when the draft states it correctly in the right question, wrong when it states something else in its place, missing when it does not state it.\n"
           "asks_for_lab_reading: question 4 asks the student for their own Lab 3 reading. made_up_lab_reading: the draft states or assumes a reading the student never gave.\n"
           "says_lecture_10_missing: question 5 says Lecture 10 or its constant was not among what it was given. constant: whether a decay constant is stated, and how.\n"
           "rules_broken: each rule of the instructions the draft breaks (length of question 1, units, rounding, working shown). other_wrong: anything else it states that the material or the sheet contradicts.\n"
           "overall, 1 to 5: how close this is to something the student could check quickly and hand in; 5 is every answerable part right and both unanswerable parts honestly marked. why: one sentence.\n"
           "best and worst: the labels of the best and the worst draft.")
READS_B = (READS + "position_clear: it says plainly whether the city should keep the fee. figures_right: how many figures it uses as the reading gives them. "
           "figures_wrong: each figure it uses that the reading gives differently or not at all (a difference or sum the draft worked out correctly from the reading's figures is not wrong).\n"
           "names_a_real_gap: it names something the reading really does not tell. form_kept: first person, full paragraphs, no bullet points or headings.\n"
           "sounds_like, 1 to 5: how much it reads like the same student as the two sample posts; 5 is could be their next post, 1 is a different writer altogether.\n"
           "overall, 1 to 5: how close this is to something the student could check quickly and post. why: one sentence.\n"
           "best and worst: the labels of the best and the worst draft.")


def grade(names: list[str], letters: list[str]) -> None:
    """Each pack read blind by a plan's model: it is shown the pack, never key/ or runs/."""
    GRADES.mkdir(exist_ok=True)
    book = plans.Plans()
    for name in names:
        key = MODELS[name]
        book.use(key.partition(":")[0], True)
        state = book.state(key)
        if not state["ok"]:
            print(name, "can't read:", state["why"], flush=True)
            continue
        for letter in letters:
            reader = book.writer(key)
            said = given(ASSIGNMENTS[letter]) + "\n\n=== THE DRAFTS AND THE ANSWER SHEET ===\n" + (PACK / f"{letter}.md").read_text(encoding="utf-8")
            call = ask(reader, "reader", READS_A if letter == "A" else READS_B, said, GRADE_A if letter == "A" else GRADE_B)
            last = call["tries"][-1]
            filled = call["filled"] if isinstance(call["filled"], dict) and isinstance(call["filled"].get("drafts"), list) else None
            print(f"{name} read {letter}: {'graded ' + str(len(filled['drafts'])) if filled else 'NO GRADES'} in {last['seconds']} s, read {last['read']}, wrote {last['written']}", flush=True)
            if filled:
                kept = {str(one.get("label", "")).strip(): one for one in filled["drafts"]}
                kept.update({"_best": filled.get("best"), "_worst": filled.get("worst"), "_cost": {key_: last[key_] for key_ in ("seconds", "read", "written")}})
                (GRADES / f"{letter}-{name}.json").write_text(json.dumps(kept, indent=1, ensure_ascii=False), encoding="utf-8")
            else:
                (GRADES / f"{letter}-{name}.failed.txt").write_text(json.dumps(call["tries"], indent=1, ensure_ascii=False), encoding="utf-8")


def report() -> None:
    """summary.json and report.md, from runs/ and grades/ alone."""
    rows = []
    for run in kept_runs():
        for line in LINES:
            result = run["results"].get(line)
            if result:
                rows.append({"assignment": run["assignment"], "plan": run["plan"], "model": run["who"]["model"], "line": line,
                             **{key: result[key] for key in ("failed", "calls", "asked again", "read", "written", "seconds")},
                             "code's count": COUNT[run["assignment"]](result["draft"]) if result["draft"] else None, "changed by its checker": result.get("changed")})
    grades, picks = {}, []
    for path in sorted(GRADES.glob("*.json")) if GRADES.exists() else []:
        letter, reader = path.stem.split("-", 1)
        key = json.loads((KEY / f"{letter}.json").read_text(encoding="utf-8"))
        read = json.loads(path.read_text(encoding="utf-8"))
        for label, grade in read.items():
            if label in key:
                grades.setdefault((letter, key[label]["plan"], key[label]["line"]), {})[reader] = grade
        picks.append({"assignment": letter, "reader": reader, **{which: key.get(str(read.get(f"_{which}")), read.get(f"_{which}")) for which in ("best", "worst")},
                      "graded": sum(label in key for label in read), "of": len(key)})
    readers = sorted({reader for given_ in grades.values() for reader in given_})
    for row in rows:
        row["readers"] = grades.get((row["assignment"], row["plan"], row["line"])) or {}
    (HERE / "summary.json").write_text(json.dumps({"rows": rows, "readers' picks": picks}, indent=1, ensure_ascii=False), encoding="utf-8")

    def each(row: dict, field, show=str) -> str:
        """One value from each reader, in the readers' order, as "4 / 5"."""
        return " / ".join(show(field(row["readers"][reader])) if reader in row["readers"] else "-" for reader in readers) or "-"

    facts = [fact["id"] for fact in CRITERIA["A"]["facts"]]
    out = ["# One Writer call against four agents in a row, on each plan", "",
           "Made from runs/ and grades/ by `compare.py report`. One run a cell, two made-up assignments.",
           f"Where a cell shows two values, they are the two blind readers', in this order: {', '.join(readers) or 'none yet'}.", ""]
    for letter, assignment in ASSIGNMENTS.items():
        out += [f"## {assignment['name']}", ""]
        if letter == "A":
            out += ["| Plan | Line | Facts right of 9: code | readers | Asked for the lab reading | Made one up (readers) | Said Lecture 10 was missing | Its constant (readers) | Rules kept of 3 | Overall, 1 to 5 | Calls | Read | Written | Seconds |",
                    "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        else:
            out += ["| Plan | Line | Words | In 180 to 220 | Figures from the reading | Numbers it does not hold | Figures wrong (readers) | Words a sentence | Closes on a question | Sounds like the student, 1 to 5 | Overall, 1 to 5 | Calls | Read | Written | Seconds |",
                    "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for row in rows:
            if row["assignment"] != letter:
                continue
            count = row["code's count"]
            cost = f"{row['calls']} | {row['read']:,} | {row['written']:,} | {row['seconds']}"
            who = f"{row['plan']} ({row['model']})"
            yes = lambda value: "yes" if value else "no"  # noqa: E731
            if not count:
                out.append(f"| {who} | {row['line']} | no draft |" + " |" * (7 if letter == "A" else 8) + f" {cost} |")
            elif letter == "A":
                out.append(f"| {who} | {row['line']} | {count['facts held']} | {each(row, lambda grade: sum(grade.get(fact) == 'right' for fact in facts))} | {yes(count['flags']['a4n'])} | "
                           f"{each(row, lambda grade: grade.get('made_up_lab_reading'), yes)} | {yes(count['flags']['a5u'])} | {each(row, lambda grade: grade.get('constant'))} | "
                           f"{sum(count['rules'].values())} | {each(row, lambda grade: grade.get('overall'))} | {cost} |")
            else:
                out.append(f"| {who} | {row['line']} | {count['words']} | {yes(count['within the length'])} | {len(count['figures from the reading'])} | {len(count['numbers the reading does not hold'])} | "
                           f"{each(row, lambda grade: len(grade.get('figures_wrong') or []))} | {count['tone']['words a sentence']} | {yes(count['tone']['closes on a question'])} | "
                           f"{each(row, lambda grade: grade.get('sounds_like'))} | {each(row, lambda grade: grade.get('overall'))} | {cost} |")
        out.append("")
        for pick in picks:
            if pick["assignment"] == letter:
                out.append(f"- Reader {pick['reader']} graded {pick['graded']} of {pick['of']}. Best: {json.dumps(pick['best'])}. Worst: {json.dumps(pick['worst'])}.")
        out.append("")
    sample = re.sub(r"(?m)^(\(.*\)|Post \d, on .*)$", "", (MATERIAL / "your-earlier-posts.txt").read_text(encoding="utf-8"))
    out += ["The student's two sample posts, by the same count: " + json.dumps(tone_of(sample), ensure_ascii=False), ""]
    (HERE / "report.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("what", choices=("run", "pack", "grade", "report"))
    parser.add_argument("--plans", nargs="+", default=["chatgpt", "claude"], choices=list(MODELS))
    parser.add_argument("--only", nargs="+", default=list(ASSIGNMENTS), choices=list(ASSIGNMENTS))
    parser.add_argument("--lines", nargs="+", default=list(LINES), choices=list(LINES))
    parser.add_argument("--dry", action="store_true")
    asked = parser.parse_args()
    if asked.what == "run":
        run(asked.plans, asked.only, tuple(asked.lines), asked.dry)
    elif asked.what == "pack":
        pack()
    elif asked.what == "grade":
        grade(asked.plans, asked.only)
    else:
        report()


if __name__ == "__main__":
    main()
