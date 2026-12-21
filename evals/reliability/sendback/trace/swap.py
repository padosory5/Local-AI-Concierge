"""The Web Scout's answering call, asked both ways with the very same page notes.

Investigation only, made after the result was read (deviations.md, 2). It is no part of the
evaluation and is counted nowhere in its decision.

Why. A Web Scout send-back reads its pages again, and each run's page notes come out differently
(they are written at temperature 0.2, by a call both ways send word for word alike). So two runs
of one note differ in their notes as well as in what was sent back, and the kept runs cannot say
which of the two a difference came from. Here each kept run's notes are held fixed: the engine is
played again with that run's own kept replies for everything before its answering call (the
search's words, the result picker, every page note), and only the answering call, a form filled
at temperature 0, is put to the real model, once with the old way's earlier result and once with
the new way's. Nothing but the earlier result differs between the two.

    python evals/reliability/sendback/trace/swap.py            # asks the built-in model
"""
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
assert os.environ.get("LOCALAPPDATA", "").lower().find("temp") >= 0, "set LOCALAPPDATA to a temporary folder first"

from concierge import execution  # noqa: E402
from concierge import orchestration_eval as base  # noqa: E402
from concierge import reliability_eval as rel  # noqa: E402
from concierge import sendback_eval as sb  # noqa: E402
from concierge.ollama import Ollama, OllamaError  # noqa: E402

OUT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).parent / "swap"
WAYS = (sb.OLD, sb.NEW)


class NotesHeld:
    """The model for one played run: every call the kept run made before its answering call is
    answered with the reply kept for it, matched by its messages; the answering call goes to
    the real model. A call that is neither is refused, so nothing is made up."""

    def __init__(self, kept_calls: list[dict], real):
        self.before, self.real = kept_calls[:-1], real
        self.used = [False] * len(self.before)
        self.asked = 0  # calls put to the real model
        self.last_tokens, self.last_reason, self.last_content = (0, 0), "", ""

    def __getattr__(self, name):
        return getattr(self.real, name)

    def _kept(self, kind: str, messages: list[dict]):
        for index, call in enumerate(self.before):
            if not self.used[index] and call.get("kind") == kind and call.get("messages") == messages:
                self.used[index] = True
                self.last_tokens, self.last_reason = (int(call.get("read") or 0), int(call.get("written") or 0)), call.get("done_reason") or "stop"
                return call
        return None

    def chat(self, model, messages, **more):
        call = self._kept("chat", [dict(one) for one in messages])
        if call is None:
            raise OllamaError("The trace has no kept reply for this call, and only the answering form is asked anew.")
        for piece in re.findall(r"[^\n]*\n|[^\n]+$", str(call.get("reply") or "")):
            yield piece

    def chat_json(self, model, messages, schema, **more):
        call = self._kept("form", [dict(one) for one in messages])
        if call is not None and call.get("reply") is not None:
            return json.loads(json.dumps(call["reply"]))
        self.asked += 1
        try:
            return self.real.chat_json(model, messages, schema, **more)
        finally:
            self.last_tokens, self.last_reason, self.last_content = self.real.last_tokens, self.real.last_reason, self.real.last_content


def main_held(case: str, text: str) -> int:
    windows = base._windows(text)
    return sum(1 for fact in rel.trials()[case].facts if fact.main and base.held(windows, fact))


def asked(kept: dict, note, way: str, real, scratch: Path) -> dict:
    """The kept run played again with its own notes, the answering call asked with `way`'s earlier result."""
    trial, made = rel.trials()[note.case], sb.first(note.case, note.config)
    where = Path(tempfile.mkdtemp(prefix="noir-swap-", dir=scratch))
    rel.lay_out(trial, where)
    plan = rel.plan_for(trial, note.config, where, f"swap-{kept['kept_as'].removesuffix('.json')}-{way}".replace(".", "-"))
    before, why = sb.sent(way, made)
    plan.update(note=note.says, before=before, **({"before_why": why} if why else {}))
    model = NotesHeld(kept["calls"], real)
    out = rel.play(plan, rel.Web(trial, trial.files), model)
    last = out["last"]
    answering = out["calls"][-1] if out["calls"] else {}
    answer = str(last.get("answer") or "")
    return {"way": way, "ended": out["ended"], "why": out.get("why", ""), "asked_the_model": model.asked, "kept_calls_unused": model.used.count(False),
            "answering_messages": answering.get("messages"), "raw": answering.get("raw", ""), "read": answering.get("read"), "written": answering.get("written"),
            "done_reason": answering.get("done_reason"), "answer": answer, "told": str(last.get("text") or ""),
            "main_held": main_held(note.case, answer) if out["ended"] == "Finished" else 0, "acted": out["ended"] == "Finished" and sb.acted(note, answer),
            "left_out": len((last.get("coverage") or {}).get("left_out") or [])}


def main() -> None:
    assert all(layout == execution.INLINE for layout in execution.LAYOUT.values()), "every switch in the code must be inline"
    HERE.mkdir(parents=True, exist_ok=True)
    real, scratch = Ollama(), Path(tempfile.mkdtemp(prefix="noir-swap-all-"))
    notes = {(note.case, note.config, note.key): note for note in sb.NOTES}
    rows = []
    for kept in base._read(OUT / "runs"):
        if kept["config"] != sb.SCOUT or kept["ended"] != "Finished":
            continue
        name = kept["kept_as"].removesuffix(".json")
        note = notes[(kept["case"], kept["config"], kept["note"]["key"])]
        began = time.time()
        both = {way: asked(kept, note, way, real, scratch) for way in WAYS}
        own = both.get(kept["arm"])  # the kept run's own way asked again: the same message must go, and at temperature 0 the same reply should come
        row = {"run": name, "case": kept["case"], "note": kept["note"]["key"], "kind": kept["note"]["kind"], "notes_from": kept["arm"],
               "kept_answer": kept["answer"], "kept_main_held": main_held(kept["case"], kept["answer"]),
               "own_way_sent_the_kept_message": None if own is None else own["answering_messages"] == kept["calls"][-1]["messages"],
               "own_way_gave_the_kept_answer": None if own is None else own["answer"] == kept["answer"],
               "same_answer_both_ways": both[sb.OLD]["answer"] == both[sb.NEW]["answer"], **{way: both[way] for way in WAYS}}
        (HERE / f"{name}.json").write_text(json.dumps(row, indent=1, ensure_ascii=False), encoding="utf-8")
        rows.append(row)
        print(f"{name:<40} old {both[sb.OLD]['main_held']} {'Y' if both[sb.OLD]['acted'] else 'n'}  new {both[sb.NEW]['main_held']} {'Y' if both[sb.NEW]['acted'] else 'n'}"
              f"  same {'yes' if row['same_answer_both_ways'] else 'no '}  own way reproduced {row['own_way_gave_the_kept_answer']}  {time.time() - began:.1f}s", flush=True)
    mean = lambda values: round(sum(values) / len(values), 3) if values else 0.0  # noqa: E731
    by_case = {}
    for case in dict.fromkeys(row["case"] for row in rows):
        mine = [row for row in rows if row["case"] == case]
        by_case[case] = {"note_sets": len(mine), "old_main_held_a_run": mean([row[sb.OLD]["main_held"] for row in mine]), "new_main_held_a_run": mean([row[sb.NEW]["main_held"] for row in mine]),
                         "old_acted": sum(1 for row in mine if row[sb.OLD]["acted"]), "new_acted": sum(1 for row in mine if row[sb.NEW]["acted"]),
                         "same_answer": sum(1 for row in mine if row["same_answer_both_ways"])}
    own = [row for row in rows if row["own_way_gave_the_kept_answer"] is not None]
    told = {"what": "each finished Web Scout run's kept notes held fixed; its answering call asked with the old way's earlier result and with the new way's",
            "model": real.digest(execution.MODEL_NAME) if hasattr(real, "digest") else "", "note_sets": len(rows),
            "asked_the_model_once_each": all(row[way]["asked_the_model"] == 1 for row in rows for way in WAYS),
            "own_way_sent_the_kept_message": f"{sum(1 for row in own if row['own_way_sent_the_kept_message'])} of {len(own)}",
            "own_way_gave_the_kept_answer": f"{sum(1 for row in own if row['own_way_gave_the_kept_answer'])} of {len(own)}",
            "ended": {way: {end: sum(1 for row in rows if row[way]["ended"] == end) for end in dict.fromkeys(row[way]["ended"] for row in rows)} for way in WAYS},
            "same_answer_both_ways": sum(1 for row in rows if row["same_answer_both_ways"]),
            "main_held_a_run": {way: mean([row[way]["main_held"] for row in rows]) for way in WAYS},
            "new_holds_more": sum(1 for row in rows if row[sb.NEW]["main_held"] > row[sb.OLD]["main_held"]),
            "old_holds_more": sum(1 for row in rows if row[sb.OLD]["main_held"] > row[sb.NEW]["main_held"]),
            "acted_by_code": {way: sum(1 for row in rows if row[way]["acted"]) for way in WAYS},
            "sites_in_brackets": {way: sum(len(rel.A_SITE.findall(row[way]["answer"])) for row in rows) for way in WAYS},
            "by_case": by_case}
    (Path(__file__).parent / "swap.json").write_text(json.dumps(told, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(told, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
