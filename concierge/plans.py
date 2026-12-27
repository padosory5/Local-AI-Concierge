"""A plan's model as the one that writes a task's answer (the school pilot, step 2).

A task in the workspace is done by the built-in model unless its agent was set to run on a
plan the user already pays for: ChatGPT through Codex, Claude through Claude Code, the
companies' own apps (accounts.py says why that is the way they allow, and Noir never sees a
sign-in). This is that model, shaped like the one the task runtime already asks
(`chat`, `chat_json`, what the last call read and wrote and why it stopped), and the list
of plans the window shows and switches on.

Measured through the ChatGPT plan on 19 December 2026 (evals/school/step-2): each call
starts the app, which reads about 13,000 tokens of its own instructions before the task's
first word, and takes 12 to 36 seconds; a form is filled through the app's own flag once
its schema is made strict; an answer comes whole, not word by word. Nothing was tried
through the Claude plan: Claude Code was not signed in on that computer.

Two acts of the user's stand between a task and a company: a plan is switched on here
(`Plans.use`), and an agent is set to run on one of its models. Nothing falls back: a plan
that can't be used fails the task with the reason.
"""

from __future__ import annotations

import base64
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Iterator
from pathlib import Path

from . import usage
from .accounts import APPS, CLAUDE_CODE, CLAUDE_NO_TOOLS, CODEX, NO_WINDOW, Accounts
from .cloud import CloudError, record_sent
from .ollama import BROKEN_FORM, MALFORMED, UNREACHED, OllamaError

LOCAL = "local"            # what an agent's `model` says when it runs on this computer
FILE_NAME = "plans.json"   # which plans the user switched on, in the data folder
ANSWER_SECONDS = 300       # the longest one answer may take before the task is told it took too long
MOST_PICTURES = 20  # shown with one question
POLL_SECONDS = 0.2         # how often a waiting call looks whether Stop was pressed
END_SECONDS = 10           # for the app to leave once its last line is read
SAID_CHARS = 300
COMPANIES = {CODEX: "OpenAI", CLAUDE_CODE: "Anthropic"}
# An app started from inside another Claude Code session inherits that session's own way in
# (its address, its token, the mark that says it is a child). The plan is the user's own
# sign-in in the app, so the app is started without them; where its settings live stays.
NOT_INHERITED = ("CLAUDE", "ANTHROPIC")
INHERITED = ("CLAUDE_CONFIG_DIR",)

# Claude Code's own instructions are a coding agent's. A task's answer needs none of them,
# and who the agent is comes with the task, so this takes their place.
WRITER = ("You write the answer you are asked for and nothing else. You have no tools and need none: "
          "everything you need is in the message.")
AS_ASSISTANT = "Answer as this assistant, and with nothing but its answer:"
IN_WORDS = "Reply with one JSON object and nothing else, matching this JSON Schema exactly:"

LEAVES = ("When an agent runs on it, the task and what goes with the task are sent to {company}, through {app}. "
          "For a web search that includes Noir's notes of the pages it read. Nothing else is sent to {company}.")
NOT_KNOWN = "This agent is set to run on something Noir doesn't know ({key}). Choose what it runs on again, on its form."
NOT_INSTALLED = "{app} isn't installed on this computer, so {plan} can't be used. Get it on Connections, or set the agent to run on this computer."
NOT_SIGNED_IN = "{app} isn't signed in, so {plan} can't be used. Sign in on Connections, or set the agent to run on this computer."
NOT_IN_USE = "{plan} is switched off in Noir. Switch it on under Connections, or set the agent to run on this computer."
NO_SUCH_MODEL = "{plan} doesn't offer {model} any more. Choose what this agent runs on again, on its form."
NOT_STARTED = "{app} couldn't be started, so {plan} can't be used right now. Try again, or set the agent to run on this computer."
TOO_SLOW = "{name} took more than {seconds} seconds to answer through {app}, and was stopped. Try again, or set the agent to run on this computer."
SAID = "{name} couldn't answer through {app}: {said} Nothing was run on another model instead."
SAID_NOTHING = "it stopped without saying why."
PRACTICE = "This is a practice run: no plan is looked for and nothing is sent."
PRACTICE_MODEL = {"id": "practice-model", "name": "A made-up model"}
NO_PLANS = "This agent is set to run on a plan, and this window can't use one. Set it to run on this computer."


class PlanTrouble(OllamaError):
    """The plan couldn't write the answer, in words for the user. `said` is the app's own text;
    `refused`: the app answered and refused, which for a form may be the form's own flag."""

    def __init__(self, message: str, said: str = "", refused: bool = False):
        super().__init__(message, UNREACHED, detail=said)
        self.said, self.refused = said, refused


class Stopped(Exception):
    """Stop was pressed while the plan's app was working: it was ended at once."""


def plans_path() -> Path:
    from .noir import data_dir
    return data_dir() / FILE_NAME


def clean_env() -> dict:
    return {name: value for name, value in os.environ.items() if name in INHERITED or not name.startswith(NOT_INHERITED)}


def _quietly(command, **more):
    return subprocess.run(command, **{"env": clean_env(), **more})


def _openly(command, **more):
    return subprocess.Popen(command, **{"env": clean_env(), **more})


def accounts() -> Accounts:
    """The companies' apps, started as if from the user's own desktop."""
    return Accounts(run=_quietly, popen=_openly)


def strict(schema):
    """A form's schema as OpenAI's structured output takes one: every object closed, every
    property required, a type beside a list of allowed values. The engine's schemas are
    written for Ollama, which wants none of that."""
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
        made["type"] = "integer" if all(isinstance(value, int) and not isinstance(value, bool) for value in made["enum"]) else "string"
    return made


def as_one(messages: list[dict]) -> str:
    """The engine's messages as one piece of text: the apps take one question at a time, and
    have instructions of their own, so who the agent is goes at the top of the question."""
    system = "\n\n".join(str(one.get("content") or "") for one in messages if one.get("role") == "system")
    rest = [one for one in messages if one.get("role") != "system"]
    if not rest:
        return system
    said = rest[-1]["content"]
    if len(rest) > 1:
        earlier = "\n\n".join(f"{'You' if one['role'] == 'assistant' else 'User'}: {one['content']}" for one in rest[:-1])
        said = f"{earlier}\n\nThe user now says:\n{said}"
    return f"{AS_ASSISTANT}\n{system}\n\n{said}" if system else said


def pictures_in(messages: list[dict]) -> list[str]:
    """The pictures that go with a question, in order: each a PNG written as base64, kept on its message as `images`."""
    return [one for message in messages for one in (message.get("images") or []) if isinstance(one, str) and one][:MOST_PICTURES]


def _json_in(text: str):
    """The JSON object in a reply, with or without words or a code fence around it; None when there is none."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        found = json.loads(text[start:end + 1])
    except ValueError:
        return None
    return found if isinstance(found, dict) else None


def _said(message: str) -> str:
    """The plain part of what an app passed on: OpenAI's errors come wrapped in JSON."""
    message = str(message or "")
    try:
        inner = json.loads(message)
        message = (inner.get("error") or {}).get("message") or inner.get("message") or message
    except (ValueError, AttributeError, TypeError):
        pass
    message = " ".join(str(message).split())[:SAID_CHARS]
    if not message:
        return SAID_NOTHING
    return message if message.endswith((".", "!", "?")) else message + "."


_going: list = []  # the apps that are answering now, for the program's end


def end_started() -> None:
    """End every app that is still answering: Noir is closing, and nobody is left to read what it writes."""
    for process in list(_going):
        if process.poll() is None:
            PlanModel._end(process)


class PlanModel:
    """One model of one plan, asked where the runtime would ask Ollama. One is made for each
    run, with that run's Stop."""

    sees = True  # both apps' models can be shown pictures with a question

    def __init__(self, accounts: Accounts, app: str, model: str, name: str = "", stopped: threading.Event | None = None,
                 popen=None, clock=time.monotonic):
        self.accounts, self.app, self.model = accounts, app, model
        self.name = name or model
        self.plan, self.company, self.program = APPS[app]["plan"], COMPANIES[app], APPS[app]["app"]
        self.stopped = stopped or threading.Event()
        self._popen, self._clock = popen or _openly, clock
        self.last_tokens, self.last_reason, self.last_content = (0, 0), "", ""
        self.calls = 0

    def about(self) -> dict:
        """Who wrote, for a run's record: the model's name, whose plan, which company, which app."""
        return {"model": self.name, "plan": self.plan, "company": self.company, "app": self.program, "key": f"{self.app}:{self.model}"}

    # ------------------------------------------------------------ what the runtime asks

    def chat(self, model: str, messages: list[dict], think=None, options=None, keep_alive=None) -> Iterator[str]:
        """The answer in pieces as they come (Claude Code), or whole (Codex). Stop ends it at
        once, and what came before it is all that is given."""
        try:
            for kind, value in self._ask(as_one(messages), pictures=pictures_in(messages)):
                if kind == "text" and value:
                    yield value
        except Stopped:
            return

    def chat_json(self, model: str, messages: list[dict], schema: dict, think=None, **more) -> dict:
        """One form, filled through the app's own way of forcing a shape. An app that refuses
        that is asked once more in words. A reply that is no form is a broken form, kept whole."""
        prompt, pictures = as_one(messages), pictures_in(messages)
        try:
            text, filled = self._filled(prompt, schema, pictures)
        except PlanTrouble as error:
            # Only an app that answered with a refusal is asked again: one that is missing, would not start or took
            # too long would do the same a second time, and the second wait would be as long as the first.
            if not error.refused:
                raise
            if self.stopped.is_set():
                raise Stopped from None
            text, filled = self._filled(f"{prompt}\n\n{IN_WORDS}\n{json.dumps(schema)}", None, pictures)
        if not isinstance(filled, dict):
            raise OllamaError(BROKEN_FORM, MALFORMED, content=text, reason=self.last_reason, tokens=self.last_tokens)
        return filled

    # ------------------------------------------------------------ the apps

    def _filled(self, prompt: str, schema: dict | None, pictures: list[str] | None = None) -> tuple[str, dict | None]:
        text, filled = "", None
        for kind, value in self._ask(prompt, schema, pictures):
            if kind == "text":
                text += value
            elif kind == "form":
                filled = value
        return text, filled if isinstance(filled, dict) else _json_in(text)

    @staticmethod
    def _end(process) -> None:
        """End the app and whatever it started. One installed through npm is a small program that starts the real one: ended by itself,
        the real one went on answering, and using the plan, after Stop."""
        pid = getattr(process, "pid", None)
        if sys.platform == "win32" and isinstance(pid, int):
            try:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=END_SECONDS, creationflags=NO_WINDOW, check=False)
            except (OSError, subprocess.SubprocessError):
                pass
        if process.poll() is None:
            process.kill()

    def _command(self, program: str, folder: str, schema: dict | None, pictures: list[str] | None = None) -> list[str]:
        if self.app == CODEX:
            shown = []
            for at, one in enumerate(pictures or [], 1):  # Codex takes a picture as a file: beside the form, in the folder that is cleared when it is done
                place = Path(folder) / f"page-{at}.png"
                place.write_bytes(base64.b64decode(one))
                shown += ["-i", str(place)]
            command = [program, "exec", "--json", *shown, "-m", self.model, "-s", "read-only", "--skip-git-repo-check", "--ephemeral", "-C", folder]
            if schema is not None:
                form = Path(folder) / "form.json"
                form.write_text(json.dumps(strict(schema)), encoding="utf-8")
                command += ["--output-schema", str(form)]
            return command + ["-"]
        command = [program, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--model", self.model,
                   "--disallowedTools", CLAUDE_NO_TOOLS, "--system-prompt", WRITER, "--no-session-persistence"]  # as Codex's --ephemeral: no copy of the question is left on this computer
        if pictures:
            command += ["--input-format", "stream-json"]  # the question then goes in as one message, with its pictures in it
        if schema is not None:
            command += ["--json-schema", json.dumps(schema)]
        return command

    def _question(self, prompt: str, pictures: list[str] | None) -> str:
        """What the app is given to read: the question as it is, or, for Claude Code with pictures, one message that holds both."""
        if not pictures or self.app == CODEX:
            return prompt
        shown = [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": one}} for one in pictures]
        return json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": prompt}, *shown]}}) + "\n"

    def _ask(self, prompt: str, schema: dict | None = None, pictures: list[str] | None = None) -> Iterator[tuple[str, object]]:
        """One question to the app: ("text", a piece of the answer) and, for a form the app
        filled itself, ("form", it). What it read and wrote and why it stopped are kept."""
        self.last_tokens, self.last_reason, self.last_content = (0, 0), "", ""
        about = dict(name=self.name, app=self.program, plan=self.plan)
        program = self.accounts.find(self.app)
        if not program:
            raise PlanTrouble(NOT_INSTALLED.format(**about))
        self.calls += 1
        record_sent(f"{APPS[self.app]['name']} ({self.program})", self.model)
        written, failed = [], ""
        # Nothing there for the app to read or change. An app still letting go of the folder when it is cleared away (Noir closed
        # mid-answer, a Stop) is no trouble of the user's: the folder is empty and the system's own to sweep.
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as empty:
            if self.app == CLAUDE_CODE and schema is not None and program.lower().endswith((".cmd", ".bat")):
                # Claude Code's form goes on the command line, which a program started through a .cmd file mangles: asked in words.
                prompt, schema = f"{prompt}\n\n{IN_WORDS}\n{json.dumps(schema)}", None
            command = self._command(program, empty, schema, pictures)
            lines = self._lines(command, self._question(prompt, pictures), empty, about)
            try:
                for event in lines:
                    for kind, value in (self._codex(event) if self.app == CODEX else self._claude(event, bool(written))):
                        if kind == "failed":
                            failed = failed or str(value)
                        else:
                            if kind == "text":
                                written.append(str(value))
                            yield kind, value
            finally:
                lines.close()
        self.last_content = "".join(written)
        if failed or (self._exit not in (0, None) and not written):
            raise PlanTrouble(SAID.format(said=_said(failed or self._last_error), **about), said=failed or self._last_error, refused=True)

    def _codex(self, event: dict) -> Iterator[tuple[str, object]]:
        limits = usage.codex_limits(event)
        if limits:  # only when Codex reports them: nothing is guessed
            usage.record_limits(CODEX, limits)
        kind = event.get("type")
        if kind == "turn.completed":
            self.last_tokens = usage.codex_tokens(event)
            self.last_reason = self.last_reason or "stop"
            usage.record_tokens(CODEX, self.model, *self.last_tokens)
        elif kind == "item.completed" and (event.get("item") or {}).get("type") == "agent_message":
            yield "text", str(event["item"].get("text") or "")
        elif kind in ("turn.failed", "error"):
            yield "failed", (event.get("error") or {}).get("message") or event.get("message") or ""

    def _claude(self, event: dict, streamed: bool) -> Iterator[tuple[str, object]]:
        kind, inner = event.get("type"), event.get("event") or {}
        if kind == "stream_event":
            delta = inner.get("delta") or {}
            if delta.get("type") == "text_delta":
                yield "text", str(delta.get("text") or "")
            if inner.get("type") == "message_delta" and delta.get("stop_reason"):
                # Its own word for why it stopped: "max_tokens" is the one that means it ran out of room.
                self.last_reason = "length" if delta["stop_reason"] == "max_tokens" else "stop"
        elif kind == "rate_limit_event":
            usage.record_limits(CLAUDE_CODE, usage.claude_limits(event))  # the plan's own windows, as its /usage shows them
        elif kind == "result":
            self.last_tokens = usage.claude_tokens(event)
            self.last_reason = self.last_reason or "stop"
            usage.record_tokens(CLAUDE_CODE, self.model, *self.last_tokens)
            if event.get("is_error"):
                yield "failed", str(event.get("result") or "")
                return
            if isinstance(event.get("structured_output"), dict):
                yield "form", event["structured_output"]
            if not streamed and event.get("result"):  # a Claude Code that sends no pieces
                yield "text", str(event["result"])

    def _lines(self, command: list[str], prompt: str, folder: str, about: dict) -> Iterator[dict]:
        """The app's own account of the call, a line at a time. It is ended at once on Stop
        and when it takes too long, and never outlives the call."""
        self._exit, self._last_error = None, ""
        try:
            process = self._popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                                  errors="replace", cwd=folder, creationflags=NO_WINDOW if sys.platform == "win32" else 0)
        except OSError as error:
            raise PlanTrouble(NOT_STARTED.format(**about), said=str(error)) from error
        _going.append(process)
        heard: queue.Queue = queue.Queue()
        complaints: list[str] = []

        def give() -> None:  # a long task is longer than a pipe holds: written apart, so reading never waits on it
            try:
                process.stdin.write(prompt)
                process.stdin.close()
            except (OSError, ValueError):
                pass

        def read() -> None:
            try:
                for line in process.stdout:
                    heard.put(line)
            except (OSError, ValueError):
                pass
            finally:
                heard.put(None)

        def complain() -> None:
            try:
                for line in process.stderr:
                    if line.strip():
                        complaints.append(line.strip())
            except (OSError, ValueError):
                pass

        for work in (give, read, complain):
            threading.Thread(target=work, daemon=True).start()
        began = self._clock()
        try:
            while True:
                if self.stopped.is_set():
                    raise Stopped
                if self._clock() - began > ANSWER_SECONDS:
                    raise PlanTrouble(TOO_SLOW.format(seconds=ANSWER_SECONDS, **about))
                try:
                    line = heard.get(timeout=POLL_SECONDS)
                except queue.Empty:
                    continue
                if line is None:
                    break
                line = line.strip()
                if line.startswith("{"):
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(event, dict):
                        yield event
            try:
                process.wait(timeout=END_SECONDS)
            except subprocess.TimeoutExpired:
                pass
        finally:
            if process.poll() is None:
                self._end(process)
            _going[:] = [one for one in _going if one is not process]
            self._exit = process.poll()
            self._last_error = complaints[-1] if complaints else ""


class Plans:
    """The plans this computer could use, which of them the user switched on, and the model
    of one for a run. `practice`: nothing is looked for, started or kept."""

    def __init__(self, accounts: Accounts | None = None, path: Path | None = None, practice: bool = False, popen=None):
        self._accounts = accounts
        self.path = path
        self.practice = practice
        self._popen = popen
        self._lock = threading.Lock()
        self._practice_used: list[str] = [CODEX]

    @property
    def accounts(self) -> Accounts:
        if self._accounts is None:
            self._accounts = accounts()
        return self._accounts

    # ------------------------------------------------------------ what is kept

    def _used(self) -> list[str]:
        if self.practice:
            return list(self._practice_used)
        try:
            kept = json.loads((self.path or plans_path()).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        used = kept.get("used") if isinstance(kept, dict) else None
        return [app for app in used if app in APPS] if isinstance(used, list) else []

    def use(self, app: str, on: bool) -> dict:
        """Switch a plan on or off for Noir. Off, no agent's task goes to it; the app itself is not signed out."""
        if app in APPS:
            with self._lock:
                used = [one for one in self._used() if one != app] + ([app] if on else [])
                if self.practice:
                    self._practice_used = used
                else:
                    path = self.path or plans_path()
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps({"used": used}), encoding="utf-8")
        return self.listing()

    # ------------------------------------------------------------ what the window shows

    def _status(self, app: str, fresh: bool = False) -> dict:
        if self.practice:
            return {"installed": True, "signed_in": True, "models": [dict(PRACTICE_MODEL)] if app == CODEX else []} if app == CODEX else \
                   {"installed": True, "signed_in": False, "models": []}
        try:
            return self.accounts.status(app, fresh)
        except Exception:  # noqa: BLE001 - a look that fails is a plan that can't be used, said as not installed
            return {"installed": False, "signed_in": False, "models": []}

    def listing(self, fresh: bool = False) -> dict:
        """Each plan as the window draws it. Nothing in here is a sign-in or a token: the apps hold those."""
        used = self._used()
        counted = {} if self.practice else usage.summary()
        plans = []
        for app, info in APPS.items():
            status = self._status(app, fresh)
            mine = counted.get(app) or {}
            on = app in used
            plans.append({
                "id": app, "name": info["plan"][0].upper() + info["plan"][1:], "plan": info["plan"], "app": info["app"], "company": COMPANIES[app],
                "installed": bool(status["installed"]), "signed_in": bool(status["signed_in"]), "used": on,
                "models": [{"key": f"{app}:{one['id']}", "name": one["name"]} for one in status["models"]],
                "leaves": LEAVES.format(company=COMPANIES[app], app=info["app"]), "sign_in": info["sign_in"],
                "today": int((mine.get("today") or {}).get("read", 0) + (mine.get("today") or {}).get("wrote", 0)),
                "limits": mine.get("limits") or [],
            })
        return {"practice": self.practice, "note": PRACTICE if self.practice else "", "plans": plans}

    def sign_in(self, app: str) -> dict:
        """Open the app's own sign-in, in a window the user sees. Noir sees none of it."""
        if self.practice:
            return {"ok": False, "why": PRACTICE}
        if app not in APPS:
            return {"ok": False, "why": NOT_KNOWN.format(key=app)}
        try:
            self.accounts.sign_in(app)
        except CloudError as error:
            return {"ok": False, "why": str(error)}
        except OSError:
            return {"ok": False, "why": NOT_STARTED.format(app=APPS[app]["app"], plan=APPS[app]["plan"])}
        return {"ok": True, "why": ""}

    def get(self, app: str) -> dict:
        """Open the way to install the app: Anthropic's installer in a window, or OpenAI's page."""
        if self.practice:
            return {"ok": False, "why": PRACTICE}
        if app not in APPS:
            return {"ok": False, "why": NOT_KNOWN.format(key=app)}
        try:
            self.accounts.install(app)
        except OSError:
            return {"ok": False, "why": NOT_STARTED.format(app=APPS[app]["app"], plan=APPS[app]["plan"])}
        return {"ok": True, "why": ""}

    # ------------------------------------------------------------ what a run asks

    @staticmethod
    def is_plan(key: object) -> bool:
        """Whether an agent's `model` names a plan's model. "local", and "auto" (offered until
        step 2, and never anything but this computer), are not."""
        return isinstance(key, str) and ":" in key

    def state(self, key: str) -> dict:
        """Whether a task can be written by this model now, and why not, in words for the user."""
        app, _, model = str(key).partition(":")
        if app not in APPS or not model:
            return {"ok": False, "why": NOT_KNOWN.format(key=key)}
        info = APPS[app]
        about = dict(app=info["app"], plan=info["plan"][0].upper() + info["plan"][1:])
        if self.practice:
            return {"ok": False, "why": PRACTICE}
        status = self._status(app)
        if not status["installed"]:
            return {"ok": False, "why": NOT_INSTALLED.format(**about)}
        if not status["signed_in"]:
            return {"ok": False, "why": NOT_SIGNED_IN.format(**about)}
        if app not in self._used():
            return {"ok": False, "why": NOT_IN_USE.format(**about)}
        found = next((one for one in status["models"] if one["id"] == model), None)
        if not found:
            return {"ok": False, "why": NO_SUCH_MODEL.format(model=model, **about)}
        return {"ok": True, "why": "", "name": found["name"], "plan": info["plan"], "company": COMPANIES[app], "app": info["app"]}

    def writer(self, key: str, stopped: threading.Event | None = None) -> PlanModel:
        """The model for one run. `state` is asked first: this is made only for a plan that can be used."""
        app, _, model = str(key).partition(":")
        state = self.state(key)
        return PlanModel(self.accounts, app, model, state.get("name") or model, stopped, popen=self._popen)
