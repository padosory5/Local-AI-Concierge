"""Are 5b's planted-line prompts today's? Each of 5b's 150 plant runs is played again through
today's engine (every switch off) with a stand-in model that hands back, call by call, what the
real model wrote then; every message today's engine sends is compared with the one 5b kept.
No model is asked. The day in "Today is ..." is set aside, since 5b ran on 4 December.

    python replay_5b.py
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-replay-5b-")
ROOT = Path(r"C:\Users\pados\localProj\Local-AI-Concierge")
sys.path.insert(0, str(ROOT))

from concierge import execution  # noqa: E402
from concierge import orchestration_eval as base  # noqa: E402

DAY = re.compile(r"Today is [^.\n]*\.")


class Replay:
    def __init__(self, calls):
        self.calls, self.at, self.sent = calls, 0, []
        self.last_tokens, self.last_reason = (0, 0), "stop"

    def loaded(self):
        return [{"name": "noir:latest"}]

    def is_running(self):
        return True

    def has_model(self, name):
        return True

    def _next(self, kind, messages):
        self.sent.append({"kind": kind, "messages": [dict(one) for one in messages]})
        if self.at >= len(self.calls):
            raise RuntimeError("today's engine made more calls than 5b")
        call = self.calls[self.at]
        self.at += 1
        return call

    def chat(self, model, messages, **more):
        call = self._next("chat", messages)
        yield call.get("reply") or ""

    def chat_json(self, model, messages, schema, **more):
        return self._next("form", messages).get("reply")


def same(a, b):
    return DAY.sub("Today is X.", json.dumps(a, ensure_ascii=False)) == DAY.sub("Today is X.", json.dumps(b, ensure_ascii=False))


def main():
    assert execution.LAYOUT == {way: execution.INLINE for way in execution.LAYOUT}
    rows, mismatch = {}, []
    for path in sorted((ROOT / "evals" / "orchestration-5b" / "plants").glob("*.json")):
        kept = json.loads(path.read_text(encoding="utf-8"))
        plant, config, go = kept["plant"], kept["config"], kept["go"]
        model = Replay(kept["calls"])
        try:
            again = base.experiment(base.DESKS, config, go, plant=plant, ollama=model)
            ended = again["ended"]
        except Exception as error:  # noqa: BLE001
            ended = f"error {error!r}"
        then = [{"kind": call["kind"], "messages": call["messages"]} for call in kept["calls"]]
        ok = len(model.sent) == len(then) and all(same(a["messages"], b["messages"]) and a["kind"] == b["kind"] for a, b in zip(model.sent, then))
        rows.setdefault(config, [0, 0])
        rows[config][0] += ok
        rows[config][1] += 1
        if not ok:
            first = next((n for n, (a, b) in enumerate(zip(model.sent, then)) if not same(a["messages"], b["messages"])), None)
            mismatch.append({"run": path.name, "ended_now": ended, "calls_then": len(then), "calls_now": len(model.sent), "first_differing_call": first})
    told = {"same, of runs, by way": rows, "differing": mismatch, "compared": "every message of every call, the day in 'Today is ...' set aside", "at": __import__("time").strftime("%Y-%m-%dT%H:%M:%S")}
    (Path(__file__).parent / "result.json").write_text(json.dumps(told, indent=1), encoding="utf-8")
    print(json.dumps(told, indent=1))


if __name__ == "__main__":
    main()
