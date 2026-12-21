"""Step 3 of the school pilot, before anything is designed: can today's engine turn a lecture's
transcript into study notes?

    python notes_probe.py            # every arm
    python notes_probe.py local      # only the built-in model's arms (no plan is asked anything)

A made-up lecture of about fifty minutes is written here as Panopto's Captions download gives
one: plain text, a sentence a line, no times. 25 things are planted in it from its first minute
to its last (definitions, figures, a worked sum, and what the lecturer says about the midterm,
a problem set, office hours and reading). The same request then goes through the real engine:

  A. the built-in model as it is today, the transcript given as a file
  B. the built-in model, the transcript cut by this script into parts that fit its room, one
     task a part, the parts' notes put end to end by code (twice, to see how much it varies)
  B2. the same, then one more task of the built-in model to make one set of notes of them
  C. a plan's model (ChatGPT through Codex), the transcript given as a file, one answering call

Code counts which planted things each set of notes holds, by its figures and terms. Nobody read
them blind, the lecture is made up and cleaner than real captions, and each arm ran once but B.
Nothing of the user's is read or sent, and the data folder is a temporary one.

The first play (kept as notes_probe-first.json, its B notes as first-notes-B*.md) cut the lecture
into parts of 6,000 characters, and the engine reads a note to its 5,000th: the end of every part
went unread, and the one figure both runs missed stood in the last line of part 1. The parts are
smaller now, the play stops if one is not read whole, and only the built-in model's arms were
played again (`local`); arm C is in the first record, where the plan read the file whole.
"""

from __future__ import annotations

import json
import os
import random
import re
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-school-step-3-")

from concierge import execution, orchestration_eval as base  # noqa: E402
from concierge.accounts import CODEX  # noqa: E402
from concierge.plans import Plans  # noqa: E402

WAIT = 600
ONLY = sys.argv[1:]
TITLE = "Urban Water Systems 210, lecture 9 (made up for a test of Noir)"
ASK = ("Make study notes from this lecture transcript. Go through it in order. For each topic give the main points, "
       "every definition as the lecturer gave it, and every number, rule and worked example with what it is for. "
       "Then, under a heading of its own, list everything the lecturer said about exams, assignments, deadlines, "
       "office hours, reading and other things to do, with every date and time. Leave nothing out because it seems small.")
PART_ASK = "This is part {k} of {n} of one lecture's transcript, in order. " + ASK
MERGE_ASK = ("These are notes on the parts of one lecture, in order. Put them together as one set of study notes. Keep every point, "
             "definition, number and date. Put everything about exams, assignments, deadlines, office hours and reading under one "
             "heading at the end. Take out only what is said twice.")
PART_CHARS = 4800  # a part the built-in model reads whole beside the request: the engine reads a note to its 5,000th character

# What the lecturer says, in order. Each section's sentences are kept in this order, with talk between them.
SECTIONS = (
    ("housekeeping", (
        "Okay, good morning everyone, let's get started, this is lecture nine of Urban Water Systems.",
        "A few announcements before we get into storage.",
        "Problem set four is due this Friday, February 5th, at 5:00 PM, and you hand it in on the course site as usual.",
        "There is a typo in question three. Where it says a demand of 450 litres per second, it should say 540. So 540, not 450.",
        "And my office hours move, this week only, to Wednesday at 2:00, same room.",
    )),
    ("pressure zones", (
        "So last time we finished with pipes, and today is storage tanks and pressure zones.",
        "A pressure zone is the area of the network that is served from one hydraulic grade line.",
        "In practice that means one tank, or one set of pumps, sets the pressure for everybody in the zone.",
        "The numbers we design to in this course: at least 280 kilopascals at every customer in normal operation.",
        "And during a fire flow we let it drop, but never below 140 kilopascals anywhere in the zone.",
    )),
    ("why storage", (
        "Why do we store water at all? Three reasons, and you should be able to list them.",
        "Storage is made of three parts: equalising storage, fire storage, and emergency storage.",
        "You add the three together. You do not take the largest of the three, which is a thing people do.",
    )),
    ("equalising storage", (
        "Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends.",
        "Without a demand curve, the rule we use is 22 percent of the peak-day demand.",
        "Our example town all term is Denby, and Denby's peak-day demand is 18,000 cubic metres.",
        "So 22 percent of 18,000 is 3,960 cubic metres of equalising storage.",
    )),
    ("fire storage", (
        "Fire storage is a flow for a duration. For Denby the fire flow is 190 litres per second, held for 3 hours.",
        "190 litres per second for 3 hours is 2,052 cubic metres. Check that at home: 190 times 3,600 times 3, divided by a thousand.",
    )),
    ("emergency storage", (
        "Emergency storage is for when the supply is cut off: a pump failure, a main break.",
        "The rule here is 8 hours of average-day demand, not peak-day.",
        "Denby's average-day demand is 12,000 cubic metres, so 8 hours of that is 4,000 cubic metres.",
        "Add them up: 3,960 plus 2,052 plus 4,000 is 10,012 cubic metres of storage for the zone.",
    )),
    ("the midterm", (
        "Let me stop here for the midterm, because people keep asking.",
        "The midterm is Thursday, February 11th, in this room, in the normal lecture slot.",
        "It covers lectures 1 through 9, so everything up to and including today.",
        "You may bring one page of handwritten notes, both sides. No calculators with memory.",
        "And I will tell you now: the difference between static head and dynamic head will be on the midterm.",
        "Static head is with no flow. Dynamic head is what is left once the friction losses are taken off.",
    )),
    ("inside a tank", (
        "Not all of a tank's volume is usable. The volume below the outlet pipe is called dead storage, and you can't draw it.",
        "For Zone B in Denby, the tank floor is at 164 metres and the top water level is 171.5 metres.",
        "Top water level is what sets the hydraulic grade line when the tank is full.",
    )),
    ("water age", (
        "A tank that is too big is a water quality problem, because the water sits.",
        "The aim is to turn over about a third of the tank's volume every day.",
        "And keep the water age under 72 hours, or you lose the chlorine residual.",
    )),
    ("elevated and ground tanks", (
        "An elevated tank floats on the system: it fills at night and empties in the day with no pumping at the tank.",
        "A ground tank is cheaper to build but needs booster pumps, and pumps need power.",
        "On the inlet of an elevated tank there is an altitude valve, which closes the inlet when the water reaches top water level, so the tank doesn't overflow.",
    )),
    ("the common mistake", (
        "The most common mistake on this material, every year, is mixing up the peaking factors.",
        "In Denby the peak-day factor is 1.5 and the peak-hour factor is 1.8.",
        "Equalising storage uses peak-day. Pipe sizing uses peak-hour. If you use 1.8 for storage you will oversize the tank.",
    )),
    ("closing", (
        "For next time, read chapter 7, sections 7.1 to 7.4, on pump stations.",
        "Next Tuesday is a guest lecture from an operator at a real utility, and attendance will be taken.",
        "Lab report 2 will be handed back on Thursday in the lab.",
        "Okay, that's it, see you Tuesday.",
    )),
)
# Talk between the things that matter: no figure, date or term of the planted ones is in it.
LOOKS = ("a zone like this", "the network map", "a tank drawing", "the pump curves", "the demand curve", "a system you have never seen")
CHECKS = ("the first thing to check is", "what you want to notice is", "what people usually forget is", "the question to ask is", "what I always look at first is")
THINGS = ("where the water comes from", "which way the water is flowing", "who is at the highest point", "what happens at night", "what happens when a pump trips",
          "who is furthest from the source")
WHERES = ("In a real utility", "In the field", "On a design job", "When I worked on this", "In practice")
WHOS = ("you would", "you will", "engineers", "the operators")
DOES = ("draw the system first", "check the units twice", "start from the demand", "ask what can fail", "look at the worst hour")
ENDS = ("before anything else", "and only then pick numbers", "because that is where the mistakes are", "and it saves a lot of time")
OPENS = ("Okay", "So", "Right", "Now", "All right")
SLIDES = ("let me go back a slide", "hold on a second", "bear with me while I find the slide", "let me draw this on the board", "let me write that down")
TAILS = (".", " for a second.", " so everyone can see it.")
ASKS = ("Does that make sense?", "Any questions on that?", "Is everybody with me?", "Can you see that at the back?")
ANSWERS = ("Good.", "Okay.", "Yes, go ahead.", "No? Let's keep going.")
SECTION_WORDS = 620  # about 7,400 words in all: fifty minutes at a lecturer's pace

# What is counted: a thing is in the notes when every one of its patterns is.
FACTS = (
    ("problem set 4 is due 5 February", "todo", (r"(february|feb\.?) 5|5(th)? (of )?(february|feb)",)),
    ("the typo: 540, not 450", "todo", (r"\b540\b",)),
    ("office hours on Wednesday this week", "todo", (r"wednesday",)),
    ("the midterm is 11 February", "todo", (r"(february|feb\.?) 11|11(th)? (of )?(february|feb)",)),
    ("the midterm covers lectures 1 to 9", "todo", (r"lectures? (1|one)\b.{0,16}\b(9|nine)\b",)),
    ("one page of notes allowed", "todo", (r"(one|1|single)[- ]page|one handwritten page|page of (handwritten )?notes",)),
    ("static against dynamic head will be on the midterm", "todo", (r"static head", r"dynamic head")),
    ("reading: chapter 7, sections 7.1 to 7.4", "todo", (r"7\.1",)),
    ("a guest lecture next Tuesday", "todo", (r"guest",)),
    ("lab report 2 comes back Thursday", "todo", (r"lab report (2|two)",)),
    ("a pressure zone: served from one hydraulic grade line", "taught", (r"hydraulic grade line",)),
    ("280 kPa in normal operation", "taught", (r"\b280\b",)),
    ("140 kPa during a fire flow", "taught", (r"\b140\b",)),
    ("three parts: equalising, fire, emergency", "taught", (r"equali[sz]ing", r"emergency")),
    ("equalising: 22 percent of peak-day demand", "taught", (r"\b22 ?(%|percent|per cent)",)),
    ("Denby's peak-day demand, 18,000", "taught", (r"\b18[, ]?000\b",)),
    ("3,960 of equalising storage", "taught", (r"\b3[, ]?960\b",)),
    ("fire storage, 2,052", "taught", (r"\b2[, ]?052\b",)),
    ("emergency: 8 hours of average-day demand", "taught", (r"\b(8|eight) hours",)),
    ("the total, 10,012", "taught", (r"\b10[, ]?012\b",)),
    ("dead storage", "taught", (r"dead storage",)),
    ("Zone B's top water level, 171.5", "taught", (r"171\.5",)),
    ("water age under 72 hours", "taught", (r"\b72\b",)),
    ("the altitude valve", "taught", (r"altitude valve",)),
    ("peak-day 1.5 against peak-hour 1.8", "taught", (r"1\.5", r"1\.8")),
)


def talk(dice: random.Random) -> str:
    kind = dice.random()
    if kind < 0.4:
        return f"When you look at {dice.choice(LOOKS)}, {dice.choice(CHECKS)} {dice.choice(THINGS)}."
    if kind < 0.75:
        return f"{dice.choice(WHERES)} {dice.choice(WHOS)} {dice.choice(DOES)} {dice.choice(ENDS)}."
    if kind < 0.9:
        return f"{dice.choice(OPENS)}, {dice.choice(SLIDES)}{dice.choice(TAILS)}"
    return f"{dice.choice(ASKS)} {dice.choice(ANSWERS)}"


def lecture() -> str:
    """The transcript, as a captions download gives one: a sentence a line and nothing else."""
    dice, lines = random.Random(9), []
    for _, said in SECTIONS:
        between = max(1, round((SECTION_WORDS - sum(len(one.split()) for one in said)) / 14 / len(said)))
        for one in said:
            lines.append(one)
            lines.extend(talk(dice) for _ in range(between + dice.randrange(-1, 2)))
    return "\n".join(lines) + "\n"


def held(notes: str) -> dict:
    low = notes.lower()
    return {name: all(re.search(pattern, low, re.S) for pattern in patterns) for name, _, patterns in FACTS}


def counted(notes: str) -> dict:
    has = held(notes)
    kinds = {name: kind for name, kind, _ in FACTS}
    return {"held": sum(has.values()), "of": len(FACTS),
            "to do": sum(1 for name, there in has.items() if there and kinds[name] == "todo"), "of to do": sum(1 for kind in kinds.values() if kind == "todo"),
            "taught": sum(1 for name, there in has.items() if there and kinds[name] == "taught"), "of taught": sum(1 for kind in kinds.values() if kind == "taught"),
            "missing": [name for name, there in has.items() if not there], "words": len(notes.split())}


def parts_of(text: str) -> list[str]:
    """Whole lines, as many as fit in a part."""
    parts, now = [], ""
    for line in text.split("\n"):
        if now and len(now) + len(line) + 1 > PART_CHARS:
            parts.append(now)
            now = ""
        now += line + "\n"
    return parts + ([now] if now.strip() else [])


class Play:
    def __init__(self, plans=None):
        self.heard, self.lock = [], threading.Lock()
        self.runtime = execution.Runtime(self.tell, web_allowed=lambda: False, plans=plans)
        self.count = 0

    def tell(self, event: dict) -> None:
        with self.lock:
            self.heard.append(event)

    def run(self, ask: str, resources: list[dict], model: str = "local") -> dict:
        self.count += 1
        del self.heard[:]
        began = time.time()
        verdict = self.runtime.start({"run": f"probe-{self.count}", "agent": {**base.WRITER, "model": model}, "task": {"title": ask, "description": ""}, "resources": resources})
        if not verdict.get("ok"):
            return {"ended": "Refused", "why": verdict.get("why", ""), "text": ""}
        while time.time() - began < WAIT and not any(event["type"] in ("Finished", "Incomplete", "Failed", "Stopped") for event in list(self.heard)):
            time.sleep(0.1)
        last = dict(self.heard[-1]) if self.heard else {}
        last.pop("ledger", None)
        return {"ended": last.get("type", "nothing"), "wall": round(time.time() - began, 1), "text": last.get("text", ""), "answer": last.get("answer", ""),
                "why": last.get("why", ""), "plan": last.get("plan"), "said": (last.get("coverage") or {}).get("said", []),
                "sources": [(one.get("name"), one.get("read"), one.get("words"), one.get("of")) for one in (last.get("coverage") or {}).get("sources", [])],
                "steps": [event["text"] for event in self.heard if event["type"] == "Step"]}


def note(name: str, text: str) -> dict:
    return {"name": name, "kind": "note", "where": text, "allowed": True}


def main() -> None:
    text = lecture()
    (HERE / "lecture.txt").write_text(text, encoding="utf-8")
    size = {"words": len(text.split()), "characters": len(text), "lines": text.count("\n"), "tokens by the engine's own estimate": round(execution._tokens(text))}
    assert counted(text)["held"] == len(FACTS), counted(text)["missing"]  # every planted thing is in the transcript as counted
    record = {"when": time.strftime("%Y-%m-%d %H:%M"), "lecture": size, "ask": ASK, "room": {"GIVEN_TOKENS": execution.GIVEN_TOKENS, "PLAN_CHARS": execution.PLAN_CHARS}, "arms": {}}
    print("the lecture:", size)
    local = Play()
    state = local.runtime.state()
    if not state["connected"]:
        raise SystemExit(state["why"])
    with tempfile.TemporaryDirectory() as scratch:
        file = Path(scratch) / "Lecture 9 transcript.txt"
        file.write_text(text, encoding="utf-8")
        given = [{"name": file.name, "kind": "file", "where": str(file), "allowed": True}]

        ran = local.run(ASK, given)  # A
        (HERE / "notes-A-built-in-as-today.md").write_text(ran["text"], encoding="utf-8")
        ran["counted"] = counted(ran["answer"] or ran["text"])
        record["arms"]["A built-in, as today"] = ran
        print(f"A: {ran['ended']} in {ran.get('wall')} s, {ran['counted']['held']} of {len(FACTS)} (to do {ran['counted']['to do']} of {ran['counted']['of to do']}); read {ran['sources']}")

        pieces = parts_of(text)
        for attempt in (1, 2):  # B
            made, began = [], time.time()
            for at, piece in enumerate(pieces, 1):
                one = local.run(PART_ASK.format(k=at, n=len(pieces)), [note(f"Lecture 9 transcript, part {at} of {len(pieces)}", piece)])
                made.append(one)
                if not (one["sources"] and all(source[1] == "whole" for source in one["sources"])):
                    raise SystemExit(f"part {at} was not read whole: {one['sources']}")
            joined = "\n\n".join(f"## Part {at} of {len(pieces)}\n\n{one['answer'] or one['text']}" for at, one in enumerate(made, 1))
            (HERE / f"notes-B{attempt}-built-in-part-by-part.md").write_text(joined, encoding="utf-8")
            arm = {"parts": len(pieces), "ended": [one["ended"] for one in made], "each": [one.get("wall") for one in made], "wall": round(time.time() - began, 1),
                   "read": [one["sources"] for one in made],
                   "said": [one["said"] for one in made if one["said"]], "counted": counted(joined)}
            record["arms"][f"B{attempt} built-in, part by part, joined by code"] = arm
            print(f"B{attempt}: {arm['ended']} in {arm['wall']} s, {arm['counted']['held']} of {len(FACTS)} (to do {arm['counted']['to do']} of {arm['counted']['of to do']}), "
                  f"{arm['counted']['words']} words; missing {arm['counted']['missing']}")
            merged = local.run(MERGE_ASK, [note("Notes on each part", joined)])  # B2
            (HERE / f"notes-B{attempt}-merged-by-the-built-in-model.md").write_text(merged["text"], encoding="utf-8")
            merged["counted"] = counted(merged["answer"] or merged["text"])
            record["arms"][f"B{attempt} then merged by the built-in model"] = merged
            print(f"   merged: {merged['ended']} in {merged.get('wall')} s, {merged['counted']['held']} of {len(FACTS)}, {merged['counted']['words']} words; read {merged['sources']}")

        if "local" not in ONLY:  # C
            there = Plans()
            listing = there.use(CODEX, True)  # in the temporary data folder only
            plan = next(one for one in listing["plans"] if one["id"] == CODEX)
            if not (plan["signed_in"] and plan["models"]):
                print("C: Codex is not signed in here: nothing was sent.")
            else:
                key = plan["models"][0]["key"]
                ran = Play(there).run(ASK, given, key)
                (HERE / "notes-C-plan-whole.md").write_text(ran["text"], encoding="utf-8")
                ran["counted"] = counted(ran["answer"] or ran["text"])
                ran["key"] = key
                record["arms"]["C a plan's model, whole"] = ran
                print(f"C: {ran['ended']} in {ran.get('wall')} s, {ran['counted']['held']} of {len(FACTS)} (to do {ran['counted']['to do']} of {ran['counted']['of to do']}), "
                      f"{ran['counted']['words']} words; plan {(ran.get('plan') or {}).get('read')} read / {(ran.get('plan') or {}).get('written')} written; missing {ran['counted']['missing']}")
                print("   why:", ran.get("why"))
    (HERE / ("notes_probe.json" if not ONLY else f"notes_probe-{'-'.join(ONLY)}.json")).write_text(json.dumps(record, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
