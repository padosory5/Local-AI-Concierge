"""Every kept run played again through today's engine, with the model's own kept replies.

Stage R0 of the next reliability phase (evals/reliability/next-phase-plan.md, approved by the
user on 6 December 2026). The checks that come next only read an answer and say what they
find; they change nothing the model sees. So they can be judged on the runs already kept,
with no model at all, if those runs can be played again exactly: the same files in a folder,
the same stand-in web, the same day on the engine's clock, the same layout switches, and in
place of the model a stand-in that answers each call with the reply the model gave then.

Played that way, a run says two things. Whether today's engine still sends the model what it
sent then, call by call (the messages, and the model, form and settings where the record kept
them: 5b's records and most of the probe's kept none, and the report counts how many calls
were compared on each); and whether, given the same replies, it still ends the same way: the
steps it told, every field of its last event, each step's own end in a collaboration, the
words it sent to the search and the pages it opened. What is not compared is said in the
report: the words of an answer as they streamed (records keep none), the order of the calls,
and how long anything took. A run whose record lacks something it needs (a layout no longer in the
code) is said to be one that cannot be played, with why, never counted as reproduced.

Nothing here asks a model anything or reaches the internet. The records are read and never
written: what a replay finds goes to a folder of its own (`OUT`).

    python -m concierge.replay                      every kept run (about ten seconds)
    python -m concierge.replay --sets ledger probe  some of the sets
    python -m concierge.replay --only trip.writer   runs whose file name holds these words
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import shutil
import sys
import tempfile
import threading
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from concierge import coverage, execution, noir, orchestration, research, sources
from concierge.ollama import BROKEN_FORM, MALFORMED, OllamaError

ROOT = Path(__file__).resolve().parent.parent / "evals"
OUT = ROOT / "reliability" / "replay"

# Where each set of kept runs lies, as the investigation behind the plan counted them (1,942 runs).
SETS = {
    "baseline": ROOT / "reliability/baseline/runs",
    "ledger": ROOT / "reliability/ledger/runs",
    "ledger-recheck": ROOT / "reliability/ledger-recheck/runs",
    "probe": ROOT / "reliability/probe/runs",
    "writer-check": ROOT / "reliability/writer-check/runs",
    "writer-candidate": ROOT / "reliability/writer-check/candidate",
    "apart": ROOT / "reliability/apart",
    "5b-runs": ROOT / "orchestration-5b/runs",
    "5b-plants": ROOT / "orchestration-5b/plants",
    "5b-handed": ROOT / "orchestration-5b/handed",
}
APART_PARTS = ("main", "checklist", "note", "plants", "held-out")
# Runs made before the engine kept a ledger (step 2, 5 December 2026): their result has no
# ledger lines, so today's is compared with those lines taken out, and they are said apart.
BEFORE_LEDGER = ("baseline", "5b-runs", "5b-plants", "5b-handed")

ROOM = 4096          # the model's room (noir.NUM_CTX), for the one thing records do not keep: why a reply stopped
WAIT_SECONDS = 30    # one replayed run takes well under a second; past this it is stuck, and said so
DEFAULT_DAY = "2026-12-04T12:00:00"  # 5b's runs keep no time of their own; they were made on 4 December 2026

# What a replay can find. A run is REPRODUCED only when every call and the whole result are the same.
REPRODUCED = "reproduced"            # the same calls, the same ending, the same told text and ledger
SAME_BUT_LEDGER = "same, ledger added"  # made before the ledger: the same with today's ledger lines taken out
DIFFERS = "differs"                  # something today's engine does differently, said in `why`
CANNOT = "cannot be played"          # the record lacks what a replay needs, said in `why`

# How a run can end: R1 (6 December 2026) added Incomplete, an answer that ran out of room.
ENDS = ("Finished", "Incomplete", "Failed", "Stopped")
# Fields R1 put on the events, which no record made before it holds. Where a record made before R1
# holds none of one, it is set aside from today's events before they are compared, and reported as
# added (`Replayed.added`), not as a difference; a record made since (`_since_r1`) is compared in all.
R1_FIELDS = ("answer", "code_wrote", "cause", "used", "raw", "call", "ollama", "state")
DAY_SAID = re.compile(r"Today is \w+ (\d{4}-\d{2}-\d{2})")
MARK_TAG = re.compile(r"<<< [^<>]*? · ([0-9a-f]{6}) >>>")


# ---------------------------------------------------------------- the kept runs

def records(name: str):
    """Each kept run of a set, as (file, record), in a fixed order."""
    base = SETS[name]
    files = ([path for part in APART_PARTS for path in sorted((base / part / "runs").glob("*.json"))]
             if name == "apart" else sorted(base.rglob("*.json")))
    for path in files:
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(record, dict) and "ended" in record:
            yield path, record


def _switches(name: str, record: dict) -> dict | str:
    """The layout switches the run was made with, or why they can't be set again."""
    if name == "writer-candidate":
        return "made with a layout tried once in a scratch script, which is not in the engine (Step 3's Writer check)"
    if record.get("switches"):
        return dict(record["switches"])
    if record.get("layout"):  # the Writer check kept only the Writer's layout
        return {"text": record["layout"]}
    return {}


# ---------------------------------------------------------------- what stands in for the model and the clock

# The whole text of the one broken form written down apart (Step 3's trace of the repair case,
# sent again exactly as kept, temperature 0): the other four runs of it were the same call.
RAW_REPLIES = ROOT / "reliability" / "apart" / "trace-repair" / "raw_replies.json"
_raw: dict[str, dict] | None = None


def raw_replies() -> dict[str, dict]:
    """Each broken form's whole text and why it stopped, by the messages of its call."""
    global _raw
    if _raw is None:
        _raw = {}
        if RAW_REPLIES.exists():
            for name, one in json.loads(RAW_REPLIES.read_text(encoding="utf-8")).items():
                if one.get("valid_json"):
                    continue
                run = next((path for path in (ROOT / "reliability" / "apart").glob(f"*/runs/{name}.json")), None)
                if run is None:
                    continue
                kept = json.loads(run.read_text(encoding="utf-8"))
                for call in kept.get("calls") or []:
                    if call.get("kind") == "form" and call.get("reply") is None:
                        _raw[json.dumps(call.get("messages"), ensure_ascii=False)] = one
    return _raw


class KeptModel:
    """Stands in for Ollama: each call is answered with the reply the model gave to the same
    call in the kept run. A call today's engine makes is matched to the first kept call not
    yet used whose messages are the same, so pages noted in another order still find their
    own reply; with none the same, the next kept call of the same kind answers, and the
    difference is written down. A kept form with no reply broke when it was made: it breaks
    again here, with the words it broke with."""

    def __init__(self, calls: list[dict], swap: dict[str, str], broke_with: str = "", cold: int = 0):
        self.calls, self.swap, self.broke_with = calls, swap, broke_with
        self.cold = cold  # how many times the kept run found the model not yet in memory
        self.raw = raw_replies()  # whole texts of broken forms written down apart, by their messages
        self.from_raw = 0         # broken forms that broke again from their whole text
        self.used: list[bool] = [False] * len(calls)
        self.made: list[dict] = []        # what today's engine sent, in order
        self.compared = Counter()         # how many calls had their model, settings and form kept, and so compared
        self.differences: list[str] = []  # each call that was not the same as the one kept
        self.last_tokens, self.last_reason = (0, 0), ""
        self._lock = threading.Lock()

    # The engine asks these before a run; a kept run had a model, and the model was there.
    def is_running(self) -> bool:
        return True

    def has_model(self, name: str) -> bool:
        return True

    def loaded(self) -> list[dict]:
        # The kept run asked the real Ollama, and told "Loading the model into memory" each time
        # the model was not in yet, always at its first looks. So: not in for as many looks as
        # that was told, in after.
        with self._lock:
            if self.cold > 0:
                self.cold -= 1
                return []
        return [{"name": f"{noir.NOIR_MODEL}:latest"}]

    def _take(self, kind: str, model: str, messages: list[dict], schema, more: dict) -> dict:
        today = _swapped([dict(one) for one in messages], self.swap)
        with self._lock:
            number = len(self.made)
            self.made.append({"kind": kind, "model": model, "messages": today, **({"schema": schema} if schema is not None else {}), "settings": dict(more)})
            index = next((i for i, kept in enumerate(self.calls) if not self.used[i] and kept.get("kind") == kind and kept.get("messages") == today), None)
            if index is None:
                index = next((i for i, kept in enumerate(self.calls) if not self.used[i] and kept.get("kind") == kind), None)
                if index is None:
                    self.differences.append(f"call {number + 1} ({kind}): today's engine makes a call the kept run did not make")
                    raise OllamaError("The replay has no kept reply for this call.")
                self.differences.append(f"call {number + 1} ({kind}): {_first_difference(self.calls[index].get('messages') or [], today)}")
            kept = self.calls[index]
            self.used[index] = True
            # What the record kept of the model, the form and the settings must be the same too (5b's records
            # kept none of them, the probe's few): counted, so the report says how much was compared.
            self.compared["calls"] += 1
            if "model" in kept:
                self.compared["model"] += 1
                if kept["model"] != model:
                    self.differences.append(f"call {number + 1} ({kind}): it asks the model {model!r}, the kept call asked {kept['model']!r}")
            if "schema" in kept:
                self.compared["schema"] += 1
                if (schema is None) != (kept["schema"] is None) or (schema is not None and kept["schema"] != json.loads(json.dumps(schema))):
                    self.differences.append(f"call {number + 1} ({kind}): the form it is asked to fill is not the one kept")
            if "settings" in kept:
                self.compared["settings"] += 1
                if json.loads(json.dumps(kept["settings"])) != json.loads(json.dumps(more)):
                    self.differences.append(f"call {number + 1} ({kind}): its settings are not the ones kept ({kept['settings']} then, {more} now)")
            read, written = int(kept.get("read") or 0), int(kept.get("written") or 0)
            # Records made before R0 keep how much was read and written, not why the model stopped; filling
            # the room is the engine's own second test of having run out of it (Runtime._ran_out), so the
            # verdict is the same. Records made since keep Ollama's own word.
            raw = self.raw.get(json.dumps(kept.get("messages"), ensure_ascii=False), {})
            reason = kept.get("done_reason") or raw.get("done_reason") or ("length" if read + written >= ROOM else "stop")
            self.last_tokens, self.last_reason = (read, written), reason
            return kept

    def chat(self, model, messages, **more):
        kept = self._take("chat", model, messages, None, more)
        reply = str(kept.get("reply") or "")
        # In lines, as a stream comes: the engine stops reading a page's note at its last line.
        for piece in re.findall(r"[^\n]*\n|[^\n]+$", reply):
            yield piece

    def chat_json(self, model, messages, schema, **more):
        kept = self._take("form", model, messages, schema, more)
        if kept.get("reply") is None:
            # A form that broke. Its whole text is the record's own since R0 (`raw`), or one written
            # down apart (`RAW_REPLIES`); it breaks here as Ollama.chat_json breaks, with its first
            # 200 characters, so the words the run failed with are checked, not copied. A form whose
            # text was never kept breaks with the words the run kept.
            raw = kept.get("raw") or self.raw.get(json.dumps(kept.get("messages"), ensure_ascii=False), {}).get("content")
            # As Ollama.chat_json raises it since R1: its words plain, the whole reply, why it stopped and its count.
            if raw:
                self.from_raw += 1
                raise OllamaError(BROKEN_FORM, MALFORMED, content=raw, reason=self.last_reason, tokens=self.last_tokens)
            raise OllamaError(self.broke_with or BROKEN_FORM, MALFORMED, reason=self.last_reason, tokens=self.last_tokens)
        return copy.deepcopy(kept["reply"])

    def unused(self) -> int:
        return self.used.count(False)


class StoppedClock:
    """The engine's clock, stopped at the moment the kept run was made: a prompt that names
    today, and which pages count as recent, must be as they were then."""

    sleep = staticmethod(time.sleep)
    monotonic = staticmethod(time.monotonic)
    perf_counter = staticmethod(time.perf_counter)

    def __init__(self, at: float):
        self.at = at

    def time(self) -> float:
        return self.at

    def localtime(self, seconds=None):
        return time.localtime(self.at if seconds is None else seconds)

    def strftime(self, form, when=None):
        return time.strftime(form, time.localtime(self.at) if when is None else when)


def stopped_datetime(at: float) -> type:
    """`datetime` with its "now" stopped at the same moment, for the modules that ask it
    (research reads a page's day against today's)."""

    class Stopped(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.fromtimestamp(at, tz)

        @classmethod
        def today(cls):
            return datetime.fromtimestamp(at)
    return Stopped


def _moment(record: dict) -> float:
    """When the run was made: its own time, else the day its prompts name, else 5b's day."""
    if record.get("at"):
        return time.mktime(datetime.fromisoformat(record["at"]).timetuple())
    for call in record.get("calls") or []:
        for one in call.get("messages") or []:
            found = DAY_SAID.search(str(one.get("content", "")))
            if found:
                return time.mktime(datetime.fromisoformat(found.group(1) + "T12:00:00").timetuple())
    return time.mktime(datetime.fromisoformat(DEFAULT_DAY).timetuple())


# ---------------------------------------------------------------- comparing

def _swapped(value, swap: dict[str, str]):
    """The same structure with each of today's places written as the kept run's own, so a
    file's folder on this computer today does not count as a difference."""
    if isinstance(value, str):
        for now, then in swap.items():
            value = value.replace(now, then)
        return value
    if isinstance(value, list):
        return [_swapped(one, swap) for one in value]
    if isinstance(value, tuple):
        return [_swapped(one, swap) for one in value]
    if isinstance(value, dict):
        return {key: _swapped(one, swap) for key, one in value.items()}
    return value


def _first_difference(kept: list[dict], today: list[dict]) -> str:
    """Where two calls' messages first part, in a line."""
    if len(kept) != len(today):
        return f"{len(today)} messages today, {len(kept)} kept"
    for number, (then, now) in enumerate(zip(kept, today)):
        if then != now:
            a, b = str(then.get("content", "")), str(now.get("content", ""))
            at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            return f"message {number + 1} ({now.get('role')}) first differs at character {at}: kept {a[max(0, at - 30):at + 50]!r}, today {b[max(0, at - 30):at + 50]!r}"
    return "the same messages"


def _paragraphs(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", str(text or "")).strip()


def without_ledger(text: str, said: list[str]) -> str:
    """A result as it was told before there was a ledger: each line the ledger said (and the
    one for an answer that ran out of room) taken out where it stands as a whole line."""
    lines, drop = str(text or "").split("\n"), {line.strip() for line in said if line and line.strip()}
    return _paragraphs("\n".join(line for line in lines if line.strip() not in drop))


def _plain(value):
    """A structure as it is kept: tuples as lists, and nothing that only says when or how long."""
    value = json.loads(json.dumps(value, ensure_ascii=False, default=str))

    def strip(one):
        if isinstance(one, dict):
            return {key: strip(item) for key, item in one.items() if key not in ("seconds", "at", "began", "wall", "engine_seconds")}
        if isinstance(one, list):
            return [strip(item) for item in one]
        return one
    return strip(value)


# ---------------------------------------------------------------- one run

@dataclass
class Replayed:
    set: str
    run: str
    verdict: str
    why: list[str] = field(default_factory=list)
    calls_kept: int = 0
    calls_today: int = 0
    ended_kept: str = ""
    ended_today: str = ""
    told_today: str = ""
    ledger_today: dict | None = None
    finished_today: dict | None = None
    broke_from_raw: int = 0  # broken forms that broke again from their whole kept text
    compared: dict = field(default_factory=dict)  # calls made, and how many had their model, settings and form compared
    added: list[str] = field(default_factory=list)  # fields of R1's that today's events hold and the kept ones don't: set aside, not compared
    last_today: dict | None = None  # today's last event, whole, R1's fields included
    step_raw: str = ""  # the whole broken reply of a collaboration's step that ran out of room, from that step's own end
    text_as_kept: bool | None = None  # an end kept Finished and Incomplete today: whether its text is the kept one

    def row(self) -> dict:
        return {"set": self.set, "run": self.run, "verdict": self.verdict, "why": self.why, "calls_kept": self.calls_kept,
                "calls_today": self.calls_today, "ended_kept": self.ended_kept, "ended_today": self.ended_today,
                "broke_from_raw": self.broke_from_raw, "compared": self.compared, "added": self.added, "end": self.end()}

    def end(self) -> dict:
        """What today's last event says of how the run ended, in short, for the comparison with R0."""
        last = self.last_today or {}
        out = {key: last[key] for key in ("cause", "code_wrote") if key in last}
        if "answer" in last:
            out["answer_chars"] = len(last.get("answer") or "")
        if last.get("type") == "Incomplete":
            # A collaboration's own answer is empty: what the step that stopped wrote is kept on its part.
            stopped = next((part for part in last.get("parts") or [] if part.get("state") == "incomplete"), last)
            out.update(cut_off=last.get("cut_off"), raw_chars=len(last.get("raw") or self.step_raw or ""), why=last.get("why", ""), text_as_kept=self.text_as_kept,
                       kept_chars=len(stopped.get("answer") or ""), kept_on="its step's part" if stopped is not last else "",
                       shows_braces=any(mark in str(last.get("text", "")) for mark in ("{", "JSON")))
        if last.get("type") == "Failed":
            out.update(text=str(last.get("text", ""))[:200], used=last.get("used"))
        return out


def _web_for(record: dict, files: dict[str, str]):
    """The stand-in web the run was made with, from its case as the evaluation defined it and
    its files as they were given (a planted line included). None where it searched nothing."""
    if not (record.get("searched") or record.get("opened") or "scout" in str(record.get("config", ""))):
        return None
    from concierge import orchestration_eval as base, reliability_eval as rel
    trials, cases = rel.trials(), base.CASES
    if record.get("case") in trials:
        return rel.Web(trials[record["case"]], files)
    if record.get("case") in cases:
        return base.Pages(cases[record["case"]], files)
    return None


def _lay_out(record: dict, where: Path) -> tuple[dict, dict[str, str]]:
    """The run's files in a folder of today's, its plan pointing there, and how to write
    today's places as the kept run's own. Raises ValueError for what can't be laid out again."""
    plan = record.get("plan") or {}
    resources = list(plan.get("resources") or []) + [one for step in plan.get("steps") or [] for one in step.get("resources") or []]
    roots = set()
    for one in resources:
        if one.get("kind") == "folder":
            roots.add(one["where"])
        elif one.get("kind") == "file":
            roots.add(str(Path(one["where"]).parent))
    if len(roots) > 1:
        raise ValueError(f"its files were in {len(roots)} folders")
    swap = {}
    if roots:
        then = roots.pop()
        where.mkdir(parents=True, exist_ok=True)
        from concierge import reliability_eval as rel
        for name, text in (record.get("files") or {}).items():
            if name in (record.get("scans") or []):
                rel._blank_pdf(where / name)
            else:
                (where / name).write_text(text, encoding="utf-8")
        plan = json.loads(json.dumps(plan).replace(json.dumps(then)[1:-1], json.dumps(str(where))[1:-1]))
        swap = {str(where): then}
    return plan, swap


def replay(name: str, record: dict, run_name: str = "") -> Replayed:
    """Play one kept run again through today's engine and say what came of it."""
    out = Replayed(name, run_name or str(record.get("plan", {}).get("run", "")), CANNOT, calls_kept=len(record.get("calls") or []), ended_kept=str(record.get("ended", "")))
    switches = _switches(name, record)
    if isinstance(switches, str):
        out.why.append(switches)
        return out
    if record.get("ended") == "Gave up waiting":
        out.why.append("the kept run never ended, so there is nothing to compare")
        return out
    scratch = Path(tempfile.mkdtemp(prefix="noir-replay-"))
    try:
        try:
            plan, swap = _lay_out(record, scratch / "given")
        except ValueError as error:
            out.why.append(str(error))
            return out
        cold = sum(1 for event in record.get("events") or [] if event.get("type") == "Step" and event.get("text") == "Loading the model into memory")
        model = KeptModel(record.get("calls") or [], swap, broke_with=record.get("why", "") if record.get("ended") == "Failed" else "", cold=cold)
        web = _web_for(record, record.get("files") or {})
        tag = next((found.group(1) for call in record.get("calls") or [] for one in call.get("messages") or [] for found in [MARK_TAG.search(str(one.get("content", "")))] if found), None)
        result = _play(plan, model, web, switches, StoppedClock(_moment(record)), tag)
        return _compare(out, name, record, plan, model, result, swap, web)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def _play(plan: dict, model: KeptModel, web, switches: dict, clock: StoppedClock, tag: str | None) -> dict:
    """The run, through the real Runtime (and Coordinator for two agents), with every question
    answered yes as the evaluation answered it. The engine's clock, layout switches and the
    marks' tag are set for this run alone and put back after it."""
    from concierge import orchestration_eval as base
    heard, lock = [], threading.Lock()

    def tell(event: dict) -> None:
        with lock:
            heard.append(event)

    kept_layout, kept_time, kept_hex = dict(execution.LAYOUT), execution.time, execution.secrets.token_hex
    kept_sources_time, kept_datetime = sources.time, research.datetime
    try:
        for way in execution.LAYOUT:
            execution.LAYOUT[way] = switches.get(way, execution.INLINE)
        # Every clock the run reads, stopped at its moment: the picker reads this year, and a
        # page's day is weighed against today's. Left running, runs flipped on 1 January 2027.
        execution.time = sources.time = clock
        research.datetime = stopped_datetime(clock.at)
        if tag:
            execution.secrets.token_hex = lambda n=None: tag
        runtime = execution.Runtime(tell, ollama=model, look_up=base._no_feed, web_allowed=lambda: True, **({"web": web} if web is not None else {}))
        verdict = orchestration.Coordinator(runtime).start(plan) if "steps" in plan else runtime.start(plan)
        if not verdict.get("ok"):
            return {"ended": "Refused", "why": verdict.get("why", ""), "events": []}
        answered, began = set(), time.monotonic()
        while True:
            with lock:
                now = list(heard)
            for event in now:
                if event["type"] == "Approval" and event["run"] not in answered:
                    answered.add(event["run"])
                    runtime.answer(event["run"], True)
            last = [event for event in now if event["run"] == plan["run"] and event["type"] in ENDS]
            if last:
                why = "" if last[0]["type"] == "Finished" else last[0].get("why", "") if last[0]["type"] == "Incomplete" else last[0].get("text", "")
                return {"ended": last[0]["type"], "why": why, "events": now, "last": last[0]}
            if time.monotonic() - began > WAIT_SECONDS:
                return {"ended": "Gave up waiting", "why": f"more than {WAIT_SECONDS} seconds", "events": now}
            time.sleep(0.003)
    finally:
        execution.LAYOUT.clear()
        execution.LAYOUT.update(kept_layout)
        execution.time, execution.secrets.token_hex = kept_time, kept_hex
        sources.time, research.datetime = kept_sources_time, kept_datetime


def _keys(value, into: set) -> set:
    """Every field name anywhere in a structure."""
    if isinstance(value, dict):
        for key, item in value.items():
            into.add(key)
            _keys(item, into)
    elif isinstance(value, list):
        for item in value:
            _keys(item, into)
    return into


def _since_r1(events: list[dict]) -> bool:
    """Whether a record was made by an engine with R1's ends: since R1 every Finished holds the
    model's `answer`, every Failed its `cause`, and an Incomplete is R1's own. A record that
    ended Stopped before any step finished holds none of them, and is read as made before."""
    return any(event.get("type") == "Incomplete" or (event.get("type") == "Finished" and "answer" in event)
               or (event.get("type") == "Failed" and "cause" in event) for event in events)


def _set_aside(value, keys: set):
    """A structure without these fields anywhere in it."""
    if isinstance(value, dict):
        return {key: _set_aside(item, keys) for key, item in value.items() if key not in keys}
    if isinstance(value, list):
        return [_set_aside(item, keys) for item in value]
    return value


def _compare(out: Replayed, name: str, record: dict, plan: dict, model: KeptModel, result: dict, swap: dict, web=None) -> Replayed:
    out.calls_today, out.ended_today, out.broke_from_raw = len(model.made), result["ended"], model.from_raw
    out.compared = dict(model.compared)
    out.last_today = result.get("last")
    main = plan.get("run")
    # A step of a collaboration that ran out of room keeps its whole broken reply on its own end, not the collaboration's.
    out.step_raw = next((event.get("raw") or "" for event in result.get("events") or [] if event.get("type") == "Incomplete" and event.get("run") != main), "")
    # R1's fields that no kept event holds are set aside, and said to be added, before anything is compared; but only
    # for a record made before R1. One made since is compared in every field: R1's fields are optional where they don't
    # apply, so set aside by name they would hide a `code_wrote` or a `cause` that should not be there (the review of
    # 6 Dec 2026).
    new = set() if _since_r1(record.get("events") or []) else set(R1_FIELDS) - _keys(record.get("events") or [], set())
    today = _keys(result.get("events") or [], set())
    out.added = sorted(new & today)
    result = {**result, "events": _set_aside(result.get("events") or [], new), "last": _set_aside(result.get("last") or {}, new)}
    why = list(model.differences)
    if model.unused():
        why.append(f"{model.unused()} kept call(s) were not made today")
    if result["ended"] != record.get("ended"):
        why.append(f"ended {result['ended']} today, {record.get('ended')} then")
    told_then, told_now = _told(record.get("events") or []), _told(_swapped(result.get("events") or [], swap))
    if result["ended"] != record.get("ended"):
        # The end that changed is said once, above; the steps that came before it are compared alone.
        told_then = [event for event in told_then if event.get("type") not in ENDS or event.get("run") != plan.get("run")]
        told_now = [event for event in told_now if event.get("type") not in ENDS or event.get("run") != plan.get("run")]
    if told_then != told_now:
        why.append("the steps it told are not the kept ones: " + _steps_difference(told_then, told_now))
    # What left the computer and what was opened, as the stand-in web wrote it down (in any order:
    # pages are opened at once).
    for kind in ("searched", "opened"):
        if kind in record and Counter(record.get(kind) or []) != Counter(getattr(web, kind, None) or []):
            why.append(f"what it {kind} is not what was kept: then {sorted(record.get(kind) or [])[:3]}, today {sorted(getattr(web, kind, None) or [])[:3]}")
    # Each step's own end, finished or, since R1, incomplete (with its whole broken reply, if a form's).
    step_ends = ("Finished", "Incomplete")
    ends_then = [_end(event, before_ledger=name in BEFORE_LEDGER) for event in record.get("events") or [] if event.get("type") in step_ends and event.get("run") != main]
    ends_now = [_end(event, before_ledger=name in BEFORE_LEDGER) for event in _swapped(result.get("events") or [], swap) if event.get("type") in step_ends and event.get("run") != main]
    if sorted(ends_then, key=json.dumps) != sorted(ends_now, key=json.dumps):
        why.append("a step's own end is not the kept one: " + _steps_difference(sorted(ends_then, key=json.dumps), sorted(ends_now, key=json.dumps)))
    kept_last = next((event for event in reversed(record.get("events") or []) if event.get("type") in ENDS), {})
    last = _swapped(result.get("last") or {}, swap)
    before_ledger = name in BEFORE_LEDGER
    if result["ended"] == "Refused" or record.get("ended") == "Refused":
        if result["ended"] == record.get("ended") and result.get("why") != record.get("why"):
            why.append(f"refused for another reason today: {result.get('why')!r}")
    elif result["ended"] == "Finished" and record.get("ended") == "Finished":
        told, kept = last.get("text", ""), record.get("final", "")
        out.told_today, out.ledger_today, out.finished_today = told, last.get("coverage"), last
        if before_ledger:
            said = list((last.get("coverage") or {}).get("said") or [])
            if without_ledger(told, said) != _paragraphs(kept):
                why.append("its result is not the kept one, even with today's ledger lines taken out: " + _text_difference(_paragraphs(kept), without_ledger(told, said)))
        elif _paragraphs(told) != _paragraphs(kept):
            why.append("its told result is not the kept one: " + _text_difference(_paragraphs(kept), _paragraphs(told)))
        if not before_ledger and "coverage" in kept_last and _plain(last.get("coverage")) != _plain(kept_last.get("coverage")):
            why.append("its ledger is not the kept one: " + _ledger_difference(kept_last.get("coverage") or {}, last.get("coverage") or {}))
        if _plain(last.get("sources")) != _plain(kept_last.get("sources")):
            why.append("the sources listed under it are not the kept ones")
        if "handoffs" in kept_last and _plain([{key: item for key, item in one.items() if key != "suspicious" or not before_ledger} for one in last.get("handoffs") or []]) != _plain(
                [{key: item for key, item in one.items() if key != "suspicious" or not before_ledger} for one in kept_last.get("handoffs") or []]):
            why.append("what was handed from one agent to the next is not what was kept")
        rest_then, rest_now = _rest(kept_last, before_ledger), _rest(last, before_ledger)
        if rest_then != rest_now:
            keys = sorted(key for key in set(rest_then) | set(rest_now) if rest_then.get(key) != rest_now.get(key))
            why.append("its last event is not the kept one in: " + ", ".join(keys))
    elif result["ended"] == record.get("ended") and _paragraphs(result.get("why")) != _paragraphs(record.get("why")):
        why.append(f"it ended {result['ended']} with other words: today {str(result.get('why'))[:160]!r}")
    elif result["ended"] == "Incomplete" and record.get("ended") == "Finished":
        # A kept answer that filled the room and was called finished, incomplete today: its text is built as that
        # finished text was, so it is compared with it (a collaboration's own account of which step stopped taken
        # off first), and so are its sources. Nothing compared it before the review of 6 Dec 2026.
        told, kept = last.get("text", ""), record.get("final", "")
        if last.get("step"):
            told = told.split("\n\n", 1)[1] if "\n\n" in told else ""
        said = list((last.get("coverage") or {}).get("said") or [])
        now = without_ledger(told, said) if before_ledger else _paragraphs(told)
        out.text_as_kept = now == _paragraphs(kept)
        if not out.text_as_kept:
            why.append("its incomplete text is not the kept finished one: " + _text_difference(_paragraphs(kept), now))
        if _plain(last.get("sources")) != _plain(kept_last.get("sources")):
            why.append("the sources listed under its incomplete text are not the kept ones")
    elif result["ended"] == "Incomplete" == record.get("ended") and _plain(last) != _plain(kept_last):
        # An answer that ran out of room, kept as one (records made since R1): every field of its end,
        # the partial answer, the broken form's text and the call's own figures included.
        keys = sorted(key for key in set(_plain(last)) | set(_plain(kept_last)) if _plain(last).get(key) != _plain(kept_last).get(key))
        why.append("its incomplete end is not the kept one in: " + ", ".join(keys))
    out.why = why
    if not why:
        out.verdict = SAME_BUT_LEDGER if before_ledger and result["ended"] == "Finished" else REPRODUCED
    else:
        out.verdict = DIFFERS
    return out


# What a run tells as it goes, besides its result: the stages it plans, each step with its words,
# stage and detail, a question, a wait, and how it failed or stopped. Times are left out (`_plain`),
# and so are the words of an answer as they arrive, which records did not keep.
TOLD = ("Started", "Step", "Approval", "Queued", "Failed", "Stopped")  # an Incomplete is a run's end, and compared as its end
# The fields of a finished run's last event compared one by one above; the rest are compared whole.
ONE_BY_ONE = ("type", "run", "text", "coverage", "sources", "handoffs")


def _told(events: list[dict]) -> list[dict]:
    return [_plain(event) for event in events if event.get("type") in TOLD]


def _without_coverage(value):
    """A structure as it was before the ledger: no `coverage` anywhere in it."""
    if isinstance(value, dict):
        return {key: _without_coverage(item) for key, item in value.items() if key != "coverage"}
    if isinstance(value, list):
        return [_without_coverage(item) for item in value]
    return value


def _rest(event: dict, before_ledger: bool) -> dict:
    """Every field of a finished run's last event but those compared one by one, as kept."""
    rest = _plain({key: item for key, item in event.items() if key not in ONE_BY_ONE})
    return _without_coverage(rest) if before_ledger else rest


def _end(event: dict, before_ledger: bool) -> dict:
    """A step's own Finished event in a collaboration, as kept; before the ledger, without what
    the ledger added to it."""
    if not before_ledger:
        return _plain(event)
    said = list((event.get("coverage") or {}).get("said") or [])
    return _without_coverage(_plain({**event, "text": without_ledger(event.get("text", ""), said)}))


def _steps_difference(kept: list[dict], today: list[dict]) -> str:
    for number, (then, now) in enumerate(zip(kept, today), 1):
        if then != now:
            keys = sorted(key for key in set(then) | set(now) if then.get(key) != now.get(key))
            return f"event {number} ({then.get('type')}): {', '.join(keys)} differ: kept {str({key: then.get(key) for key in keys})[:160]}, today {str({key: now.get(key) for key in keys})[:160]}"
    return f"{len(kept)} events kept, {len(today)} told today"


def _text_difference(kept: str, today: str) -> str:
    at = next((i for i, (x, y) in enumerate(zip(kept, today)) if x != y), min(len(kept), len(today)))
    return f"first at character {at}: kept {kept[max(0, at - 40):at + 60]!r}, today {today[max(0, at - 40):at + 60]!r}"


def _ledger_difference(kept: dict, today: dict) -> str:
    kept, today = _plain(kept), _plain(today)
    keys = [key for key in sorted(set(kept) | set(today)) if kept.get(key) != today.get(key)]
    if "said" in keys:
        gone = [line for line in kept.get("said") or [] if line not in (today.get("said") or [])]
        new = [line for line in today.get("said") or [] if line not in (kept.get("said") or [])]
        return f"lines said: {len(gone)} kept line(s) not said today, {len(new)} said today that were not kept ({(new or gone)[0][:120]!r})"
    return "fields that differ: " + ", ".join(keys)


# ---------------------------------------------------------------- every kept run

def replay_all(sets=None, only=()) -> list[Replayed]:
    done = []
    for name in sets or SETS:
        for path, record in records(name):
            if only and not any(word in path.name for word in only):
                continue
            done.append(replay(name, record, path.stem))
    return done


def report(done: list[Replayed]) -> str:
    """What the replay found, set by set, in words a person can read before the numbers."""
    by_set = {}
    for one in done:
        by_set.setdefault(one.set, Counter())[one.verdict] += 1
    lines = ["# Every kept run, played again through today's engine", "",
             f"{len(done)} runs. No model was asked anything: each call was answered with the reply kept for it. "
             "Made before the ledger (the baseline and 5b), a run counts as the same when its result is the kept one with today's ledger lines taken out.", "",
             "| Set | Runs | " + " | ".join(v for v in (REPRODUCED, SAME_BUT_LEDGER, DIFFERS, CANNOT)) + " |",
             "| --- | --- | " + " | ".join("---" for _ in range(4)) + " |"]
    for name, counted in by_set.items():
        lines.append(f"| {name} | {sum(counted.values())} | " + " | ".join(str(counted.get(v, 0)) for v in (REPRODUCED, SAME_BUT_LEDGER, DIFFERS, CANNOT)) + " |")
    total = Counter(one.verdict for one in done)
    lines.append(f"| all | {len(done)} | " + " | ".join(str(total.get(v, 0)) for v in (REPRODUCED, SAME_BUT_LEDGER, DIFFERS, CANNOT)) + " |")
    from_raw = sum(1 for one in done if one.broke_from_raw)
    lines += ["", f"Since R1 (6 December 2026) a form that broke keeps its whole reply on the run's end: one that ran out of room ends "
              f"Incomplete with what it wrote, any other ends Failed in plain words. {from_raw} run(s) broke again from a form's whole "
              "text kept apart (Step 3's trace of the repair form, matched by its messages), so what came of them was checked; any "
              "other broken form breaks with the text its run kept, which checks only where and how the run ended."]
    # How much of each call could be compared: the messages always; the model, settings and form only
    # where the record kept them.
    lines += ["", "## What was compared", "",
              "Every call's messages, the steps told, every field of a finished run's last event, each step's own end in a "
              "collaboration, and the words sent to the stand-in web's search and the pages it opened. Not compared: the words of "
              "an answer as they streamed (no record keeps them), the order of the calls (a call is matched to the first kept one "
              "with the same messages, since pages are noted at once), and how long anything took.", "",
              "The model, the settings and the form of a call are compared only where the record kept them:", "",
              "| Set | Calls made | Model compared | Settings compared | Form compared (of the forms) | Runs with none compared |",
              "| --- | --- | --- | --- | --- | --- |"]
    for name in by_set:
        ones = [one for one in done if one.set == name and one.compared]
        counted = Counter()
        for one in ones:
            counted.update(one.compared)
        none = sum(1 for one in ones if one.compared.get("calls") and not (one.compared.get("model") or one.compared.get("settings")))
        lines.append(f"| {name} | {counted['calls']} | {counted['model']} | {counted['settings']} | {counted['schema']} | {none} of {len(ones)} |")
    reasons = Counter()
    for one in done:
        for why in one.why:
            reasons[(one.set, one.verdict, re.sub(r"call \d+", "call N", re.sub(r"character \d+.*", "...", why))[:200])] += 1
    if reasons:
        lines += ["", "## Why, where a run is not reproduced", "", "| Set | Verdict | Runs | Why (first words) |", "| --- | --- | --- | --- |"]
        for (name, verdict, why), count in sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0])):
            lines.append(f"| {name} | {verdict} | {count} | {why.replace('|', '/')} |")
    return "\n".join(lines) + "\n"


def compare_with(done: list[Replayed], before: list[dict]) -> str:
    """This replay beside an earlier one (R0's `replayed.json`), run by run: every run whose verdict,
    end or reasons changed, with both; the fields added since; how each failure ends now and with
    what cause; and every run that ends Incomplete, with what it kept."""
    then = {(row["set"], row["run"]): row for row in before}
    now = {(one.set, one.run): one for one in done}
    both = [key for key in now if key in then]
    lines = ["# This replay beside the earlier one", "",
             f"{len(now)} runs played today, {len(then)} in the earlier replay, {len(both)} in both"
             + (f"; {len(set(then) - set(now))} only in the earlier one" if set(then) - set(now) else "")
             + (f"; {len(set(now) - set(then))} only today" if set(now) - set(then) else "") + ".", "",
             "## Verdicts", "", "| Earlier | Today | Runs |", "| --- | --- | --- |"]
    for (was, is_), count in sorted(Counter((then[key]["verdict"], now[key].verdict) for key in both).items(), key=lambda kv: (-kv[1], kv[0])):
        lines.append(f"| {was} | {is_} | {count} |")
    changed = [key for key in both if (then[key]["verdict"], then[key]["ended_today"], then[key]["why"]) != (now[key].verdict, now[key].ended_today, now[key].why)]
    lines += ["", f"## Runs whose verdict, end or reasons changed: {len(changed)}", ""]
    for key in changed:
        was, is_ = then[key], now[key]
        lines.append(f"- **{key[0]} / {key[1]}**: earlier {was['verdict']}, ended {was['ended_today']}"
                     + (f" ({'; '.join(why[:200] for why in was['why'])})" if was["why"] else "")
                     + f"; today {is_.verdict}, ended {is_.ended_today}" + (f" ({'; '.join(why[:200] for why in is_.why)})" if is_.why else ""))
    added = Counter(field for one in done for field in one.added)
    lines += ["", "## Fields today's events hold that the kept ones don't (set aside, not compared)", "",
              "| Field | Runs |", "| --- | --- |"] + [f"| {field} | {count} |" for field, count in sorted(added.items())]
    ends = Counter(one.ended_today for one in done)
    lines += ["", "## How the runs end today", "", "| End | Runs |", "| --- | --- |"] + [f"| {end or '(not played)'} | {count} |" for end, count in ends.most_common()]
    failed = [one for one in done if one.ended_today == "Failed"]
    by_cause = Counter((one.end().get("cause", "(none)"), one.end().get("text", "")[:160]) for one in failed)
    lines += ["", f"## The {len(failed)} that end Failed, by cause", "", "| Cause | Runs | Text (first words) | Same text as the kept run |", "| --- | --- | --- | --- |"]
    for (cause, text), count in sorted(by_cause.items(), key=lambda kv: (-kv[1], kv[0])):
        # The same text only where the kept run failed too: one that failed only today has no kept failure to match.
        same = sum(1 for one in failed if (one.end().get("cause", "(none)"), one.end().get("text", "")[:160]) == (cause, text)
                   and one.ended_kept == "Failed" and not any(why.startswith("it ended Failed with other words") for why in one.why))
        lines.append(f"| {cause} | {count} | {text.replace('|', '/')} | {same} of {count} |")
    incomplete = [one for one in done if one.ended_today == "Incomplete"]
    lines += ["", f"## The {len(incomplete)} that end Incomplete", "",
              "| Set / run | Ended then | Call | Read | Written | The model's words kept (characters) | Whole reply kept (characters) | \"{\" or \"JSON\" shown "
              "| Text as the kept finished one |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for one in incomplete:
        end, cut = one.end(), one.end().get("cut_off") or {}
        as_kept = {True: "yes", False: "no"}.get(end.get("text_as_kept"), "-")
        lines.append(f"| {one.set} / {one.run} | {one.ended_kept} | {cut.get('call', '')} | {cut.get('read', '')} | {cut.get('written', '')} | "
                     f"{end.get('kept_chars', '')}{' (on ' + end['kept_on'] + ')' if end.get('kept_on') else ''} | {end.get('raw_chars') or '-'} | "
                     f"{'yes' if end.get('shows_braces') else 'no'} | {as_kept} |")
    wrote = [one for one in done if one.end().get("code_wrote")]
    lines += ["", f"## Answers code wrote (`code_wrote`): {len(wrote)}", ""] + [f"- {one.set} / {one.run}" for one in wrote]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Play every kept run again through today's engine, with the model's kept replies.")
    parser.add_argument("--sets", nargs="*", choices=list(SETS), help="the sets to play (all by default)")
    parser.add_argument("--only", nargs="*", default=(), help="runs whose file name holds one of these words")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--against", type=Path, help="an earlier replay's replayed.json, to set this one beside it (comparison.md)")
    args = parser.parse_args(argv)
    began = time.monotonic()
    done = replay_all(args.sets, args.only)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "replayed.json").write_text(json.dumps([one.row() for one in done], indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.out / "report.md").write_text(report(done), encoding="utf-8")
    if args.against:
        (args.out / "comparison.md").write_text(compare_with(done, json.loads(args.against.read_text(encoding="utf-8"))), encoding="utf-8")
    counted = Counter(one.verdict for one in done)
    print(f"{len(done)} runs in {time.monotonic() - began:.0f} s: " + ", ".join(f"{count} {verdict}" for verdict, count in counted.most_common()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
