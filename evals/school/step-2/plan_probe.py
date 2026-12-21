"""Step 2 of the school pilot, before anything is built: what happens when a plan's model takes the
place of the built-in one in the real engine. Investigation only. Nothing in the engine is changed:
this script stands a plan's app where the engine expects Ollama, and for one case makes the room
bigger in this process alone.

    python plan_probe.py            # four made-up cases through the ChatGPT plan (Codex), one call each

What is sent to the plan is made-up text only: cases written for the evaluations of 4 and 5 December
(a shop's closing procedure, a repair's bills, ten ward reports). Nothing of the user's is in them.
The data folder is a temporary one, so no count or record of the user's own is touched.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-school-step-2-")

from concierge import execution, orchestration_eval as base, reliability_eval  # noqa: E402
from concierge.accounts import CODEX, NO_WINDOW, Accounts  # noqa: E402
from concierge.agents.designer import JSON_ONLY, read_form  # noqa: E402

MODEL = sys.argv[1] if len(sys.argv) > 1 else ""
WAIT = 300


def strict(schema):
    """The engine's schema as OpenAI's structured output wants one: every object closed, every
    property required, and a type on a list of allowed values."""
    if isinstance(schema, list):
        return [strict(one) for one in schema]
    if not isinstance(schema, dict):
        return schema
    made = {key: strict(value) for key, value in schema.items()}
    if made.get("type") == "object" or "properties" in made:
        made["type"] = "object"
        made["additionalProperties"] = False
        made["required"] = list((made.get("properties") or {}).keys())
    if "enum" in made and "type" not in made:
        kinds = {type(value) for value in made["enum"]}
        made["type"] = "integer" if kinds == {int} else "string"
    return made


class Plan:
    """A plan's app, answering where the engine would ask Ollama. Every call is written down."""

    def __init__(self, model: str):
        self.accounts = Accounts()
        self.program = self.accounts.find(CODEX)
        self.model = model
        self.calls: list[dict] = []
        self.last_tokens, self.last_reason, self.last_content = (0, 0), "", ""

    # what the engine asks of Ollama besides answers
    def is_running(self) -> bool:
        return True

    def has_model(self, name: str) -> bool:
        return True

    def loaded(self) -> list[dict]:
        return [{"name": execution.NOIR_MODEL}]  # nothing to load: the model lives at the company

    def capabilities(self, name: str) -> list[str]:
        return ["completion"]

    def _prompt(self, messages: list[dict]) -> str:
        """The engine's messages as one piece of text: the app takes one question at a time, and
        has instructions of its own, so who the agent is goes at the top."""
        system = "\n\n".join(one["content"] for one in messages if one["role"] == "system")
        rest = [one for one in messages if one["role"] != "system"]
        if len(rest) == 1:
            said = rest[0]["content"]
        else:
            said = "\n\n".join(f"{'You' if one['role'] == 'assistant' else 'User'}: {one['content']}" for one in rest[:-1]) + f"\n\nThe user now says:\n{rest[-1]['content']}"
        return f"Answer as this assistant, and with nothing but its answer:\n{system}\n\n{said}" if system else said

    def _ask(self, prompt: str, schema: dict | None = None) -> tuple[str, dict]:
        with tempfile.TemporaryDirectory() as empty:
            command = [self.program, "exec", "--json", "-m", self.model, "-s", "read-only", "--skip-git-repo-check", "--ephemeral", "-C", empty]
            if schema is not None:
                form = Path(empty) / "form.json"
                form.write_text(json.dumps(schema), encoding="utf-8")
                command += ["--output-schema", str(form)]
            clean = {key: value for key, value in os.environ.items() if not key.startswith(("CLAUDE", "ANTHROPIC"))}
            began = time.time()
            done = subprocess.run(command + ["-"], input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=WAIT,
                                  cwd=empty, env=clean, creationflags=NO_WINDOW if sys.platform == "win32" else 0)
        said, usage, kinds, failed, limits = [], {}, [], "", False
        for line in done.stdout.splitlines():
            if not line.strip().startswith("{"):
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            kinds.append(event.get("type"))
            limits = limits or bool(event.get("rate_limits") or (event.get("info") or {}).get("rate_limits"))
            if event.get("type") == "item.completed" and (event.get("item") or {}).get("type") == "agent_message":
                said.append(event["item"].get("text", ""))
            elif event.get("type") == "turn.completed":
                usage = event.get("usage") or {}
            elif event.get("type") in ("turn.failed", "error"):
                failed = json.dumps(event)[:600]
        about = {"seconds": round(time.time() - began, 1), "usage": usage, "events": sorted(set(kinds)), "pieces": len(said), "failed": failed,
                 "limits reported": limits, "exit": done.returncode, "stderr": done.stderr.strip().splitlines()[-1][:300] if done.returncode and done.stderr.strip() else ""}
        return "\n".join(said), about

    def _note(self, kind: str, messages: list[dict], text: str, about: dict, **more) -> None:
        self.calls.append({"kind": kind, "prompt characters": sum(len(one["content"]) for one in messages), "answer characters": len(text), **about, **more})
        # The engine's test for an answer that ran out of room is the built-in model's (read plus written against 4,096).
        # The app's own instructions are in what it read, so only what it wrote is handed on here; the true counts are in the record.
        self.last_tokens, self.last_reason, self.last_content = (0, int((about.get("usage") or {}).get("output_tokens") or 0)), "stop", text

    def chat(self, model, messages, think=None, options=None, keep_alive=None):
        text, about = self._ask(self._prompt(messages))
        self._note("chat", messages, text, about)
        if about["failed"] or not text:
            raise execution.OllamaError(f"the plan's app gave no answer: {about['failed'] or about['stderr']}")
        yield text

    def chat_json(self, model, messages, schema, think=None, **more):
        prompt = self._prompt(messages)
        text, about = self._ask(prompt, strict(schema))
        how = "the app's own form (--output-schema)"
        if about["failed"] or not text:
            first = about
            text, about = self._ask(f"{prompt}\n\n{JSON_ONLY}\n{json.dumps(schema)}")
            how, about = "the form asked for in words", {**about, "first try": first}
        self._note("form", messages, text, about, how=how)
        return read_form(text)


def brief(run: dict) -> dict:
    """What one played case came to, without its events."""
    score = run["score"]
    last = next((event for event in reversed(run["events"]) if event.get("type") in ("Finished", "Incomplete", "Failed")), {})
    return {"ended": run["ended"], "why": run["why"], "main facts held (code's count)": f"{score['main_held']} of {score['main']}", "all facts held": f"{score['held']} of {score['all']}",
            "numbers no source holds": score["unfounded"], "words": score["words"], "sources": len(run["sources"]),
            "said of its coverage": (last.get("coverage") or {}).get("said") or [], "final": run["final"]}


def main() -> None:
    accounts = Accounts()
    status = accounts.status(CODEX, fresh=True)
    model = MODEL or (status["models"][0]["id"] if status["models"] else "")
    report = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "app": "Codex", "installed": status["installed"], "signed in": status["signed_in"],
              "models it lists": [one["id"] for one in status["models"]], "model": model, "runs": {}}
    if not (status["signed_in"] and model):
        print(json.dumps(report, indent=1))
        return
    trials = reliability_eval.trials()
    plays = [
        ("closing, Writer (an answer in words)", lambda plan: reliability_eval.experiment(trials["closing"], base.WRITER_ALONE, stage="probe", ollama=plan), {}),
        ("repair, Research Analyst (sums and dates, a form)", lambda plan: reliability_eval.experiment(trials["repair"], base.ANALYST_ALONE, stage="probe", ollama=plan), {}),
        ("ten ward reports, Research Analyst, the built-in model's room", lambda plan: base.experiment(base.WARDS, base.ANALYST_ALONE, ollama=plan), {}),
        ("ten ward reports, Research Analyst, room for all of it", lambda plan: base.experiment(base.WARDS, base.ANALYST_ALONE, ollama=plan), {"DOCS_TOKENS": 60000}),
    ]
    for name, play, room in plays:
        plan = Plan(model)
        kept = {key: getattr(execution, key) for key in room}
        for key, value in room.items():
            setattr(execution, key, value)
        try:
            run = play(plan)
            report["runs"][name] = {**brief(run), "room changed here": room, "calls": plan.calls}
        except Exception as error:  # noqa: BLE001 - a probe: whatever went wrong is the finding
            report["runs"][name] = {"error": f"{type(error).__name__}: {error}"[:600], "calls": plan.calls}
        finally:
            for key, value in kept.items():
                setattr(execution, key, value)
        said = report["runs"][name]
        print(name, "|", said.get("ended") or said.get("error"), "|", said.get("main facts held (code's count)"), "|", [(call["kind"], call["seconds"], call.get("usage")) for call in plan.calls], flush=True)
    (HERE / "plan_probe.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
