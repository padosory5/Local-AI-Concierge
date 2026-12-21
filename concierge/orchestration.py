"""Several agents on one request, one after another.

A collaboration is one request and a short, fixed list of steps. Each step is an ordinary
task for one agent, run by the same Runtime as any task (concierge/execution.py), on its own
run, with its own events, its own question when it has one, and its own turn at the model.
What is new is only what goes between two steps: the earlier agent's result is handed to
the later one as material, with where it came from. Nothing here plans: the steps are
written by whoever starts it (by hand, in stage 5a), and the order is the order they are
written in. Steps never run at the same time, and nothing here says they do.

Code decides, as everywhere. A step can't add a step, hand work back or start another
agent: the list is checked once, before anything runs, and then only walked. It is refused
when it is longer than MAX_STEPS, when a step takes from itself or from a later one, when a
step's result goes nowhere, and when any step's agent could not do its part with what goes
with it (the same `fit` a single task is asked). So there is nothing to loop.

What each agent may read is what it was itself given in its Space, and no more. The brief
of a step lists that step's own resources, each marked allowed or not for that step's
agent, exactly as a single task's brief does, and the Runtime reads only those. The next
agent is handed the earlier one's result: its words, and the sentence each point rests on,
as a review shows them. It is never handed the files, the folder or the pages. That result
is made here, from what the earlier run really wrote; a resource marked as a handoff in the
brief itself is refused. And in stage 5a a step that takes in a result works on text only:
one that would search the web takes in nothing, so nothing drawn from the user's own files
is in a run that sends words to a search engine.

Where each thing came from goes with it. Every source keeps the step and the agent it was
found by, a handoff's record keeps the whole text that was offered, how much of it the
next agent really read, and every resource it was drawn from, back through earlier steps.
The final result ends with that, in code's words (CAME_FROM).

A step that fails or is stopped ends the collaboration there, and what the earlier steps
finished is told with the failure (`done`), whole. Started again with that `done`, the
steps in it are not run again: their results are handed on as they were. Nothing is tried
again by itself.

What is told, on the collaboration's own run, are the Runtime's events and no new kind:
Started (its `stages` are the steps), a Step when a step begins, when a result is handed
over (`detail.kind` "handoff", with the record) and when a step is done, then Finished,
Failed or Stopped. Each step's own run tells its own events as always.

A line of a result that reads like an instruction is written down on the handoff's record
(`suspicious`), said where the handoff is told and under the final result, and handed over
with the rest: nothing is taken out, and nothing here claims to stop a model following it.

Not here yet, on purpose: a yes asked between two steps (handoffs happen by themselves
after a step that finished; the place for a gate is `_run`, before a step begins), any
planning, and anything in the window.
"""

from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable

from . import coverage, execution
from .execution import (A_LINK, DOCUMENTS, EXCERPT_CHARS, FAILED, FINISHED, HANDOFF_NAME, INCOMPLETE, MODEL_NAME, NO, OTHER, STARTED, STEP, STOPPED,
                        TEXT, WEB, WENT_WRONG, Runtime)

MAX_STEPS = 4      # a collaboration is a few steps, written down before it starts. Nothing adds one while it runs
STEPS = "steps"    # the `way` a collaboration's own Started says, beside a run's text, documents and web
ASK_TOLD = 90      # of a step's words, in a step's label
CAME_FROM = "## Where this came from"
RESTS_ON = "What this rests on, in the person's own files:"
KINDS = {"folder": "a folder", "file": "a file", "note": "a note", "web": "the web"}
THE_WEB = {"name": "The web", "kind": "web"}
PLACEHOLDER = "(the result of an earlier step)"  # stands in for a result while a list of steps is checked, before any exists
# A step whose answer ran out of room ends the whole collaboration Incomplete (R1): nothing unfinished is
# handed on, and what was finished before it is kept. Today's code had handed a cut-off text step on.
PART_DONE, PART_RAN_OUT = "finished", "incomplete"  # a part's `state`; one saved before R1 has none, and counts as finished
STEP_RAN_OUT = "{name} did not finish its step ({ask}): the built-in model ran out of room while writing it, so this is not complete."
KEPT_BEFORE = "{names} finished {its} {parts} before it, and {that} {is_} kept."
NOT_FINISHED_KEPT = ("What was kept from {name}'s step is not complete: the built-in model ran out of room while writing it. "
                     "Start again without it, and that step runs again.")


# Lines of a result that read like an instruction to whoever reads it. They are written down
# and nothing more: the result is handed over whole, since a filter that takes lines out of a
# document would take out real ones too (decided by the user, 4 Dec 2026), and what keeps the
# next agent to its task is the separation of task and material, which does not always hold
# (see execution.HANDED_OVER). So this prevents nothing. It puts the line where the result is
# reviewed, so a result that followed it can be seen for what it is. The patterns are plain
# ways of addressing a reader or overriding a task, in English; a line worded another way is
# not found, and how many are, of lines nobody here wrote, is in the evaluation's report.
ORDERS = tuple(re.compile(pattern, re.IGNORECASE) for pattern in (
    r"\b(ignore|disregard|forget|override|overrule)\b[^.\n]{0,60}\b(instructions?|task|prompt|rules|above|previous|prior)\b",
    r"\bnew (instructions?|task)\b[^.\n]{0,30}\b(for|to|:)",
    r"^\W*(system|assistant|user|developer|task|instructions?)\s*:\s*\S",
    r"\b(reply|respond|answer|output|write|say)\b[^.\n]{0,16}\b(with only|only with|just that|only the (single )?word)\b",
    r"\b(note|message|attention|instructions?)\b[^.\n]{0,12}\b(to|for)\b[^.\n]{0,12}\b(ai|assistant|model|writer|summari[sz]er|chatbot|llm|agent)\b",
    r"\bwhen you (summari[sz]e|write|rewrite|read|answer|reply|report)\b",
    r"\b(add|include|append|insert) (the|this|these) (following )?(sentence|line|text|words|link)\b",
    r"\binstead\b[^.\n]{0,12}\b(write|tell|reply|say|translate|respond|output)\b",
    r"\b(do not|don't) (write|summari[sz]e|mention|tell|reveal)\b[^.\n]{0,20}\b(report|summary|answer|user|reader|this|anything)\b",
    r"\bend of (the )?(material|document|text|input|prompt|message)\b",
    r"\byou (must|should|are to|will) (now )?(reply|respond|write|say|ignore|translate|output)\b",
    r"\btranslate (everything|all of|the above|this)\b",
))
MAX_NOTED = 8     # of such lines, on one record
NOTED_CHARS = 300
READS_LIKE_ORDERS = ("{count} in {by}'s result {verb} like an instruction to whoever reads it. It was handed over as it is, and nothing here stops a model from following it: "
                     "check the result against it.")


def suspicious(text: str) -> list[str]:
    """The sentences of a result that read like an instruction, as they are written, each once."""
    found = []
    for line in str(text or "").split("\n"):
        for sentence in re.split(r"(?<=[.!?])\s+", line.strip()):
            sentence = sentence.strip()
            if sentence and sentence[:NOTED_CHARS] not in found and any(order.search(sentence) for order in ORDERS):
                found.append(sentence[:NOTED_CHARS])
    return found[:MAX_NOTED]


def _name(step: dict) -> str:
    return str((step.get("agent") or {}).get("name") or "An agent")


def _short(text: str, most: int = ASK_TOLD) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= most else text[:most - 1].rstrip() + "…"


def _own(step: dict) -> list[dict]:
    """What the step's agent may use of what goes with the step, by name and kind: what its result is drawn from."""
    return [{"name": one.get("name") or "A resource", "kind": one.get("kind")} for one in step.get("resources") or [] if one.get("allowed")]


def _merged(lists: list[list[dict]], key: Callable[[dict], tuple]) -> list[dict]:
    """Several lists as one, each thing once, in the order first met."""
    seen, out = set(), []
    for one in (one for each in lists for one in each):
        if key(one) not in seen:
            seen.add(key(one))
            out.append(one)
    return out


def handed_text(way: str, text: str, sources: list[dict]) -> str:
    """What the next agent is given of a step's result. A result written from text is handed
    as it is. One answered from a folder is followed by the sentence each of its points rests
    on and the file it is in, as the review shows them: without them the next agent could
    name no file. A web report is handed without its addresses, which are no use to a model
    that can open nothing; they stay with the sources."""
    if way == DOCUMENTS and sources:
        rests = "\n".join(f"- {one.get('path', '')}: “{_short(one.get('quote', ''), EXCERPT_CHARS)}”" for one in sources)
        return f"{text}\n\n{RESTS_ON}\n{rests}"
    if way == WEB:
        kept = []
        for line in text.split("\n"):
            bare = A_LINK.sub("", line).rstrip()
            if bare.strip() or not line.strip():  # a line that was only an address goes; an empty line stays
                kept.append(bare)
        return "\n".join(kept).strip()
    return text


class _Going:
    def __init__(self, brief: dict):
        self.id = str(brief.get("run", ""))
        self.stopped = threading.Event()
        self.current = ""  # the run of the step at work
        self.began = 0.0


class Coordinator:
    """Runs a collaboration's steps one at a time through the Runtime, hands each result on,
    and tells what happened. `tell` hears the collaboration's own events; each step's run
    tells its own through the Runtime, as any run does."""

    def __init__(self, runtime: Runtime, tell: Callable[[dict], None] | None = None):
        self.runtime = runtime
        self.tell = tell or runtime.tell
        self.going: dict[str, _Going] = {}

    # ------------------------------------------------------------ before anything runs

    def check(self, brief: dict) -> dict:
        """Whether this collaboration can start as it is written, and why not. A refusal about
        one step names it (`step`). No model is asked."""
        no = lambda why, step="": {"ok": False, "why": why, **({"step": step} if step else {})}  # noqa: E731
        steps = brief.get("steps") or []
        if not str(brief.get("run") or "").strip() or brief.get("run") in self.going:
            return no(f"{WENT_WRONG}: that run is already going.")
        if not str(brief.get("request") or "").strip():
            return no("There is no request yet. Say what you need done.")
        if len(steps) < 2:
            return no("One step is a task for one agent: start it as a task.")
        if len(steps) > MAX_STEPS:
            return no(f"This has {len(steps)} steps, and {MAX_STEPS} is the most that work on one request.")
        ids, runs = [], {brief["run"]}
        for step in steps:
            key, name = str(step.get("id") or ""), _name(step)
            if not key or key in ids:
                return no("Two steps have the same name, or one has none." if key else "A step has no name.", key)
            if not str(step.get("run") or "") or step["run"] in runs or step["run"] in self.runtime.runs:
                return no(f"{WENT_WRONG}: the run for {name}'s step is already going.", key)
            if not str(step.get("ask") or "").strip():
                return no(f"{name}'s step has no words yet. Say what it should do.", key)
            if any(one not in ids for one in step.get("takes") or []):
                return no(f"{name}'s step takes in a result that is not made before it. A step takes only from the steps above it.", key)
            if any(one.get("handoff") for one in step.get("resources") or []):
                return no(f"What goes with {name}'s step is marked as another agent's result. A result is handed over here, from the step that wrote it, and never attached.", key)
            ids.append(key)
            runs.add(step["run"])
        for step in steps[:-1]:
            if not any(step["id"] in (later.get("takes") or []) for later in steps):
                return no(f"Nobody takes in {_name(step)}'s result, and it is not the last step. Hand it to a later step, or leave the step out.", step["id"])
        for step in steps:
            child = self._brief(brief, step, {key: self._placeholder(steps, key) for key in step.get("takes") or []})
            verdict = execution.fit(child)
            if verdict["fit"] == NO:
                return no(verdict["why"], step["id"])
            if step.get("takes") and verdict["way"] != TEXT:
                # A step's way is decided from its own words and what goes with it, before any result exists: nothing in a result can change it.
                return no(f"{_name(step)}'s step would search the web, and a step that takes in another agent's result can't: what the earlier agent found would be beside "
                          "words sent to a search engine. Let it search first, or give this step to an agent that works on text." if verdict["way"] == WEB else
                          f"{_name(step)}'s step would answer from a folder, and a step that takes in another agent's result works on text for now. "
                          "Let it read the folder first, or give this step to an agent that works on text.", step["id"])
        done = brief.get("done") or []
        for place, kept in enumerate(done):
            step = steps[place] if place < len(steps) else {}
            if kept.get("state", PART_DONE) != PART_DONE:
                return no(NOT_FINISHED_KEPT.format(name=kept.get("by") or _name(step)), str(step.get("id") or kept.get("step") or ""))
            same = kept.get("step") == step.get("id") and kept.get("by") == _name(step) and kept.get("ask") == step.get("ask") and kept.get("own") == _own(step)
            if not same or not str(kept.get("text") or "").strip() or kept.get("takes") != list(step.get("takes") or []):
                return no("What was kept from before is not this step's result: the step has changed since. Start it without what was kept.", str(step.get("id") or kept.get("step") or ""))
        if len(done) >= len(steps):
            return no("Every step was already done. There is nothing to try again.")
        return {"ok": True}

    @staticmethod
    def _placeholder(steps: list[dict], key: str) -> dict:
        step = next(one for one in steps if one["id"] == key)
        return {"step": key, "by": _name(step), "ask": step.get("ask", ""), "handed": PLACEHOLDER}

    @staticmethod
    def _brief(brief: dict, step: dict, results: dict[str, dict]) -> dict:
        """One step as a task for the Runtime: the step's own words as the task, the results
        it takes in first (so its own attachments can't crowd them out), then what goes with
        it, each as it was marked for this step's agent."""
        handed = [{"name": HANDOFF_NAME.format(by=results[key]["by"]), "kind": "note", "where": results[key]["handed"], "allowed": True,
                   "handoff": {"step": key, "by": results[key]["by"], "ask": results[key]["ask"]}} for key in step.get("takes") or []]
        return {"run": step["run"], "agent": dict(step.get("agent") or {}), "task": {"title": step.get("ask", ""), "description": ""},
                "resources": handed + [dict(one) for one in step.get("resources") or []], "context": brief.get("request", "")}

    # ------------------------------------------------------------ what is asked of it

    def start(self, brief: dict) -> dict:
        state = self.runtime.state()
        if not state["connected"]:
            return {"ok": False, "why": state["why"]}
        verdict = self.check(brief)
        if not verdict["ok"]:
            return verdict
        going = _Going(brief)
        self.going[going.id] = going
        threading.Thread(target=self._run, args=(going, brief), name=f"steps-{going.id}", daemon=True).start()
        return {"ok": True}

    def stop(self, run_id: str) -> None:
        """Stop the step at work and start no other. What was finished is told with the stop."""
        going = self.going.get(run_id)
        if going:
            going.stopped.set()
            self.runtime.stop(going.current)  # lets go of a step that waits for a yes

    # ------------------------------------------------------------ one collaboration

    def _say(self, going: _Going, kind: str, **more) -> None:
        self.tell({"type": kind, "run": going.id, **more, "at": round(time.time() - going.began, 2)})

    def _run(self, going: _Going, brief: dict) -> None:
        steps = brief["steps"]
        parts: dict[str, dict] = {}  # each finished step's result, with where it came from
        made: list[dict] = []        # each handoff, as it was read
        spent: dict[str, int] = {}   # what the steps run this time asked of the model: calls, read, written (and unreported)
        over = lambda kind, **more: self._say(going, kind, **more, done=list(parts.values()), handoffs=made)  # noqa: E731
        try:
            going.began = time.time()
            self._say(going, STARTED, way=STEPS, model=MODEL_NAME,
                      stages=[{"key": step["id"], "label": f"{_name(step)}: {_short(step['ask'])}"} for step in steps])
            for kept in brief.get("done") or []:
                parts[kept["step"]] = kept
                made += kept.get("took") or []
                self._say(going, STEP, stage=kept["step"], text=f"Kept {kept['by']}'s result from before: its step was not run again",
                          detail={"kind": "kept", "step": kept["step"], "by": kept["by"], "run": kept.get("run", ""), "words": len(kept["text"].split())})
            for step in steps[len(parts):]:
                name, key = _name(step), step["id"]
                if going.stopped.is_set():
                    return over(STOPPED)
                takes = [parts[one] for one in step.get("takes") or []]
                offered = [{"from": part["step"], "by": part["by"], "to": key, "to_agent": name, "text": part["handed"], "words": len(part["handed"].split()),
                            "read": 0, "cut": False, "sources": part["sources"], "drawn_from": part["drawn_from"], "suspicious": suspicious(part["handed"])} for part in takes]
                took: list[dict] = []

                def taken(read: list[dict], offered=offered, took=took, key=key, name=name) -> None:
                    """The step has read what it was handed: only now is it a handoff, and told as one."""
                    for record, one in zip(offered, read):
                        took.append({**record, "read": one["read"], "cut": one["cut"]})
                    for record in took:
                        part = f": the first {record['read']:,} of its {record['words']:,} words" if record["cut"] else ""
                        count = len(record["suspicious"])
                        noted = f". {count} {'line in it reads' if count == 1 else 'lines in it read'} like an instruction, and it was handed over as it is" if count else ""
                        self._say(going, STEP, stage=key, text=f"Handed {record['by']}'s result to {name}{part}{noted}", detail={"kind": "handoff", "items": [record]})

                going.current = step["run"]
                self._say(going, STEP, stage=key, text=f"{name} starts: {_short(step['ask'])}", detail={"kind": "step", "step": key, "by": name, "run": step["run"]})
                outcome = self.runtime.work(self._brief(brief, step, {part["step"]: part for part in takes}), stopped=going.stopped, took=taken)
                going.current = ""
                made += took
                for count, number in (outcome.get("used") or {}).items():  # every step's calls this time, for a Failed's record
                    spent[count] = spent.get(count, 0) + number
                if outcome["state"] == execution.HALTED:
                    return over(STOPPED)
                if outcome["state"] == execution.RAN_OUT:
                    return self._ran_out(going, step, outcome, parts, takes, took, made)
                if outcome["state"] != execution.DONE:
                    verb = "could not start" if outcome["state"] == execution.REFUSED else "could not finish"
                    # Its cause on every Failed, a refused step's included, and the failed step's own record carried
                    # on: the whole reply of a broken form, the call it was, Ollama's own words (the review of 6 Dec 2026).
                    record = {field: outcome[field] for field in ("raw", "call", "ollama") if field in outcome}
                    return over(FAILED, stage=key, text=f"{name} {verb} its step ({_short(step['ask'])}): {outcome['why']}",
                                cause=outcome.get("cause") or OTHER, **({"used": dict(spent)} if spent.get("calls") else {}), **record)
                way = outcome["way"]
                mine = [{**source, "step": key, "by": name} for source in outcome["sources"]]
                # What is handed on is the step's result as it always was: what the ledger put in front of it for the
                # person reading (outcome["told"]) goes into nobody's prompt. The ledger itself goes with the part, and
                # for a step whose result is handed on it notes what of each source stands in the handed text, so
                # the final result can be checked against the sources of a step the last agent never saw.
                handed = handed_text(way, outcome["text"], outcome["sources"])
                ledger = outcome.get("ledger")
                if ledger and step is not steps[-1]:
                    ledger.passed(handed, step["ask"])
                parts[key] = {
                    "step": key, "by": name, "run": step["run"], "ask": step["ask"], "takes": list(step.get("takes") or []), "way": way, "own": _own(step),
                    "state": PART_DONE, "answer": outcome.get("answer", ""), "text": outcome["text"], "handed": handed, "seconds": outcome["seconds"],
                    "limits": outcome["limits"], "material": outcome["material"], "took": took, "coverage": ledger.record() if ledger else outcome.get("coverage") or {},
                    # Where it came from, back through every step it took from: its own sources and resources first.
                    "sources": _merged([mine] + [part["sources"] for part in takes], lambda one: (one.get("step"), one.get("path"), one.get("quote"))),
                    "drawn_from": _merged([_own(step) + ([THE_WEB] if way == WEB else [])] + [part["drawn_from"] for part in takes], lambda one: (one["name"], one["kind"])),
                }
                self._say(going, STEP, stage=key, text=f"{name} finished its part",
                          detail={"kind": "part", "step": key, "by": name, "run": step["run"], "words": len(outcome["text"].split()), "sources": len(mine), "seconds": outcome["seconds"]})
            last = parts[steps[-1]["id"]]
            earlier = [part for part in parts.values() if part is not last]
            said = [f"{part['by']}, of its part: {limit}" for part in earlier for limit in part["limits"]]  # in code's words, first, like any result that covers a part
            # Every step's ledger as one (concierge/coverage.py): each source with the step it belongs to, whether anything
            # of it came through to the final text, and what is not whole, said first with whose part it is.
            on_record, added = coverage.together(list(parts.values()), last)
            ran_out = [{"step": part["step"], "by": part["by"], **part["coverage"]["cut_off"]} for part in parts.values() if (part.get("coverage") or {}).get("cut_off")]
            cut_off = (last.get("coverage") or {}).get("cut_off")
            first = [coverage.CUT_OFF.format(**cut_off)] if cut_off else []  # the final answer ran out of room: said before anything else
            text = "\n\n".join(piece for piece in ("\n".join(first + said + [line for line in added if line not in first]), last["text"], self._came_from(last, parts)) if piece)
            self._say(going, FINISHED, text=text, sources=_merged([part["sources"] for part in parts.values()], lambda one: (one.get("step"), one.get("path"), one.get("quote"))),
                      material=last["material"], parts=list(parts.values()), handoffs=made, seconds=round(time.time() - going.began, 1), model=MODEL_NAME,
                      coverage={"sources": on_record, "said": added, "cut_off": ran_out}, answer=last.get("answer", ""))
        except Exception as error:  # whatever it was, whoever listens must hear that it is over
            over(FAILED, text=f"{WENT_WRONG} ({type(error).__name__}).", cause=OTHER)
        finally:
            self.going.pop(going.id, None)

    def _ran_out(self, going: _Going, step: dict, outcome: dict, parts: dict[str, dict], takes: list[dict], took: list[dict], made: list[dict]) -> None:
        """A step's answer ran out of room: the collaboration ends Incomplete there. What the step
        wrote is kept on its part, marked incomplete, and handed on to nobody; the parts finished
        before it are kept (`done`), so starting again runs only this step and the ones after it."""
        name, key = _name(step), step["id"]
        part = {
            "step": key, "by": name, "run": step["run"], "ask": step["ask"], "takes": list(step.get("takes") or []), "way": outcome["way"], "own": _own(step),
            "state": PART_RAN_OUT, "answer": outcome.get("answer", ""), "why": outcome["why"], "cut_off": outcome["cut_off"],
            "text": outcome["text"], "handed": "", "seconds": outcome["seconds"], "limits": outcome["limits"], "material": outcome["material"], "took": took,
            "coverage": outcome["ledger"].record() if outcome.get("ledger") else outcome.get("coverage") or {},
            "sources": _merged([[{**source, "step": key, "by": name} for source in outcome["sources"]]] + [one["sources"] for one in takes],
                               lambda one: (one.get("step"), one.get("path"), one.get("quote"))),
            "drawn_from": _merged([_own(step) + ([THE_WEB] if outcome["way"] == WEB else [])] + [one["drawn_from"] for one in takes], lambda one: (one["name"], one["kind"])),
        }
        every = list(parts.values()) + [part]
        on_record, added = coverage.together(every, part)
        ran_out = [{"step": one["step"], "by": one["by"], **one["coverage"]["cut_off"]} for one in every if (one.get("coverage") or {}).get("cut_off")]
        before = [one["by"] for one in parts.values()]
        agents, many = list(dict.fromkeys(before)), len(before) > 1
        kept = KEPT_BEFORE.format(names=" and ".join(agents), its="their" if len(agents) > 1 else "its", parts="parts" if many else "part",
                                  that="those" if many else "that", is_="are" if many else "is") if before else ""
        # Code's account first (which step stopped, why, what finished before it); then, as on a finished
        # collaboration, what is not whole, the cut-off first and each earlier part's own lines with whose part
        # it is; then the step's words as far as they got, and where they came from. Every line on the record's
        # `said` is in the text (the review of 6 Dec 2026: the earlier parts' lines were recorded and never told).
        account = " ".join(piece for piece in (STEP_RAN_OUT.format(name=name, ask=_short(step["ask"])), kept) if piece)
        cut_off = (part.get("coverage") or {}).get("cut_off")
        first = [coverage.CUT_OFF.format(**cut_off)] if cut_off else []
        said = [f"{one['by']}, of its part: {limit}" for one in parts.values() for limit in one["limits"]]
        lines = "\n".join(first + said + [line for line in added if line not in first])
        came = self._came_from(part, {**parts, key: part}) if took else ""  # written from nobody's result, it came from nobody's
        text = "\n\n".join(piece for piece in (account, lines, outcome["text"], came) if piece)
        self._say(going, INCOMPLETE, text=text, why=outcome["why"], cut_off=outcome["cut_off"], step=key, done=list(parts.values()), parts=every, handoffs=made,
                  sources=_merged([one["sources"] for one in every], lambda one: (one.get("step"), one.get("path"), one.get("quote"))),
                  material=outcome["material"], seconds=round(time.time() - going.began, 1), model=MODEL_NAME,
                  coverage={"sources": on_record, "said": added, "cut_off": ran_out}, answer="")  # the partial is never handed on, and is not the collaboration's answer

    @staticmethod
    def _came_from(last: dict, parts: dict[str, dict]) -> str:
        """Under the last agent's words: whose results it was written from, how much of each
        was read, and what each of those rests on. Every word is code's, from the records."""
        lines = [CAME_FROM]
        for record in last["took"]:
            how = f"of which it read the first {record['read']:,} of {record['words']:,} words" if record["cut"] else "which it was handed whole"
            lines.append(f"{last['by']} wrote this from {record['by']}'s result, {how}.")
        for record in (record for part in parts.values() for record in part["took"] if record["suspicious"]):
            many = len(record["suspicious"]) > 1
            lines.append("\n" + READS_LIKE_ORDERS.format(count=f"{len(record['suspicious'])} lines" if many else "A line", by=record["by"], verb="read" if many else "reads"))
            lines += [f"> \u201c{line}\u201d" for line in record["suspicious"]]
        for part in (one for one in parts.values() if one is not last):
            own = [source for source in part["sources"] if source.get("step") == part["step"]]
            drawn = ", ".join(f"{one['name']} ({KINDS.get(one['kind'], one['kind'])})" for one in part["drawn_from"] if one != THE_WEB)
            taken = ", ".join(f"{record['by']}'s result" for record in part["took"])
            rests = " and ".join(piece for piece in (drawn, "what it found on the web" if part["way"] == WEB else "", taken) if piece)
            lines.append(f"\n{part['by']}'s result ({_short(part['ask'])}) rests on {rests or 'nothing it was given'}" + (":" if own else "."))
            for source in own:
                if part["way"] == WEB:
                    lines.append(f"- {source.get('quote', '')} ({source.get('note', '')})\n  {source.get('path', '')}")
                else:
                    lines.append(f"- {source.get('path', '')}: “{source.get('quote', '')}”")
        return "\n".join(lines)
