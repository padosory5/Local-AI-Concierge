"""A plan's model where a task's answer is written (concierge/plans.py), with the companies'
apps played by a stand-in: no test starts one, and conftest sees to it that none can."""

import base64
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from concierge import cloud, plans, usage
from concierge.accounts import CLAUDE_CODE, CODEX
from concierge.cloud import CloudError
from concierge.ollama import MALFORMED, OllamaError

GPT, SONNET = "gpt-made-up", "claude-made-up"
ASKED = [{"role": "system", "content": "You are Writer.\n\nReply with the result only."},
         {"role": "user", "content": "TASK: Tighten this.\n\nWHAT YOU WERE GIVEN:\nA made-up note."}]
FORM = {"type": "object", "required": ["answer", "used"],
        "properties": {"answer": {"type": "string"}, "used": {"type": "array", "items": {"enum": [1, 2]}}}}


class Process:
    def __init__(self, app, lines, hangs, exit_code, errors):
        self.app, self.exit_code, self.returncode = app, exit_code, None
        self.killed = threading.Event()
        self.stdin, self.stderr = self, iter(errors)
        self.stdout = self._said(lines, hangs)

    def _said(self, lines, hangs):
        yield from lines
        if hangs:  # an app that never finishes: it says no more until it is ended
            self.killed.wait(5)

    def write(self, text):
        self.app.given.append(text)

    def close(self):
        pass

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        self.returncode = self.exit_code
        return self.exit_code

    def kill(self):
        self.killed.set()
        self.returncode = -9


class App:
    """A company's app, played: what it was started with, what it was handed, and what it says back,
    one list of lines for each time it is started."""

    def __init__(self, *replies, hangs=False, exit_code=0, errors=(), missing=False):
        self.replies, self.hangs, self.exit_code, self.errors, self.missing = list(replies), hangs, exit_code, errors, missing
        self.started, self.given, self.processes = [], [], []

    def __call__(self, command, **more):
        if self.missing:
            raise OSError("no such program")
        form = None
        if "--output-schema" in command:
            form = json.loads(Path(command[command.index("--output-schema") + 1]).read_text(encoding="utf-8"))
        self.started.append({"command": list(command), "folder": more.get("cwd"), "there": sorted(os.listdir(more["cwd"])), "form": form, "more": more})
        lines = [line if isinstance(line, str) else json.dumps(line) + "\n" for line in (self.replies.pop(0) if self.replies else [])]
        self.processes.append(Process(self, lines, self.hangs, self.exit_code, self.errors))
        return self.processes[-1]


class Apps:
    """accounts.Accounts, played: where each app is and whether it is signed in."""

    def __init__(self, installed=(CODEX, CLAUDE_CODE), signed_in=(CODEX, CLAUDE_CODE), program=None):
        self.installed, self.signed, self.program = set(installed), set(signed_in), program or {}
        self.asked, self.refuses = [], False

    def find(self, app):
        return self.program.get(app, f"C:/made-up/{app}.exe") if app in self.installed else ""

    def status(self, app, fresh=False):
        on = app in self.installed and app in self.signed
        models = [{"id": GPT, "name": "GPT Made-up"}] if app == CODEX else [{"id": SONNET, "name": "Claude Made-up"}]
        return {"id": app, "installed": app in self.installed, "signed_in": on, "models": models if on else []}

    def sign_in(self, app):
        if self.refuses:
            raise CloudError("Codex isn't installed yet.")
        self.asked.append(("sign in", app))

    def install(self, app):
        self.asked.append(("get", app))


def codex(text="Done.", read=13000, written=40):
    return [{"type": "thread.started"}, {"type": "turn.started"}, {"type": "item.completed", "item": {"type": "agent_message", "text": text}},
            {"type": "turn.completed", "usage": {"input_tokens": read, "output_tokens": written}}]


def claude(pieces=("Do", "ne."), read=29000, written=12, stop="end_turn", **result):
    said = [{"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": piece}}} for piece in pieces]
    return [{"type": "system"}, *said,
            {"type": "stream_event", "event": {"type": "message_delta", "delta": {"stop_reason": stop}}},
            {"type": "rate_limit_event", "rate_limit_info": {"rateLimitType": "five_hour", "utilization": 0.25, "resetsAt": 4102444800}},
            {"type": "result", "is_error": False, "result": "".join(pieces), "usage": {"input_tokens": read, "output_tokens": written}, **result}]


def model(app, played, apps=None, **more):
    return plans.PlanModel(apps or Apps(), app, GPT if app == CODEX else SONNET, "Made-up model", popen=played, **more)


# ------------------------------------------------------------ the text that is sent


def test_who_the_agent_is_goes_at_the_top_of_the_one_question():
    one = plans.as_one(ASKED)
    assert one.startswith(plans.AS_ASSISTANT + "\nYou are Writer.")
    assert one.endswith("TASK: Tighten this.\n\nWHAT YOU WERE GIVEN:\nA made-up note.")


def test_material_in_a_turn_of_its_own_stays_before_the_task():
    turns = [{"role": "system", "content": "You are Writer."}, {"role": "user", "content": "HANDED OVER: a result"},
             {"role": "assistant", "content": "Understood."}, {"role": "user", "content": "TASK: Sum it up."}]
    one = plans.as_one(turns)
    assert one.index("User: HANDED OVER: a result") < one.index("You: Understood.") < one.index("The user now says:\nTASK: Sum it up.")
    assert plans.as_one([{"role": "user", "content": "Only this."}]) == "Only this."


def test_a_form_is_made_strict_for_the_app_that_wants_that():
    made = plans.strict({"type": "object", "required": ["points"], "properties": {
        "points": {"type": "array", "items": {"type": "object", "properties": {"says": {"type": "string"}, "from": {"type": "array", "items": {"enum": [1, 2]}}}}},
        "kind": {"enum": ["a", "b"]}}})
    assert made["additionalProperties"] is False and made["required"] == ["points", "kind"]
    point = made["properties"]["points"]["items"]
    assert point["additionalProperties"] is False and point["required"] == ["says", "from"]
    assert point["properties"]["from"]["items"] == {"enum": [1, 2], "type": "integer"}
    assert made["properties"]["kind"] == {"enum": ["a", "b"], "type": "string"}


def test_the_app_is_started_without_another_sessions_way_in(monkeypatch):
    for name in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "ANTHROPIC_BASE_URL", "ANTHROPIC_API_KEY"):
        monkeypatch.setenv(name, "made-up")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", "C:/made-up/settings")
    monkeypatch.setenv("NOIR_MADE_UP", "kept")
    env = plans.clean_env()
    assert not any(name.startswith(("CLAUDECODE", "CLAUDE_CODE", "ANTHROPIC")) for name in env)
    assert env["CLAUDE_CONFIG_DIR"] == "C:/made-up/settings" and env["NOIR_MADE_UP"] == "kept"


# ------------------------------------------------------------ through Codex


def test_an_answer_through_codex():
    played = App(codex("Tighter now."))
    writer = model(CODEX, played)
    assert "".join(writer.chat("ignored", ASKED, think=False, options={"temperature": 0.3}, keep_alive="5m")) == "Tighter now."
    command, started = played.started[0]["command"], played.started[0]
    assert command[1:5] == ["exec", "--json", "-m", GPT] and command[-1] == "-"
    assert ["-s", "read-only"] == command[5:7] and "--ephemeral" in command
    assert started["there"] == [] and not Path(started["folder"]).exists()  # an empty folder, gone afterwards
    assert played.given == [plans.as_one(ASKED)]  # the task goes in by the pipe, never on the command line
    assert not any("Tighten" in part for part in command)
    assert writer.last_tokens == (13000, 40) and writer.last_reason == "stop" and writer.last_content == "Tighter now."
    assert usage.summary()[CODEX]["today"]["read"] == 13000
    assert cloud.sent_recently()[-1]["model"] == GPT


def test_a_form_through_codex_goes_by_its_own_flag():
    played = App(codex(json.dumps({"answer": "Both.", "used": [1, 2]})))
    writer = model(CODEX, played)
    assert writer.chat_json("ignored", ASKED, FORM, think=False) == {"answer": "Both.", "used": [1, 2]}
    assert played.started[0]["form"] == plans.strict(FORM) and len(played.started) == 1
    assert plans.IN_WORDS not in played.given[0]


def test_an_app_that_refuses_the_form_is_asked_once_more_in_words():
    refused = [{"type": "turn.failed", "error": {"message": json.dumps({"error": {"message": "Invalid schema for response_format"}})}}]
    played = App(refused, codex('Here it is:\n```json\n{"answer": "One.", "used": [1]}\n```'))
    writer = model(CODEX, played)
    assert writer.chat_json("ignored", ASKED, FORM) == {"answer": "One.", "used": [1]}
    assert played.started[0]["form"] and played.started[1]["form"] is None
    assert played.given[1].endswith(f"{plans.IN_WORDS}\n{json.dumps(FORM)}")


def test_a_reply_that_is_no_form_is_a_broken_form_kept_whole():
    played = App(codex("I would rather just talk."))
    with pytest.raises(OllamaError) as caught:
        model(CODEX, played).chat_json("ignored", ASKED, FORM)
    assert caught.value.kind == MALFORMED and caught.value.content == "I would rather just talk." and caught.value.tokens == (13000, 40)
    assert not isinstance(caught.value, plans.PlanTrouble) and len(played.started) == 1


def test_what_the_app_says_went_wrong_is_passed_on_in_a_sentence():
    failed = [{"type": "turn.failed", "error": {"message": json.dumps({"error": {"message": "You've hit your usage limit"}})}}]
    with pytest.raises(plans.PlanTrouble) as caught:
        "".join(model(CODEX, App(failed)).chat("ignored", ASKED))
    assert str(caught.value) == "Made-up model couldn't answer through Codex: You've hit your usage limit. Nothing was run on another model instead."
    assert caught.value.refused


def test_an_app_that_ends_badly_with_nothing_said():
    with pytest.raises(plans.PlanTrouble) as caught:
        "".join(model(CODEX, App([], exit_code=1, errors=["warming up\n", "error: not logged in\n"])).chat("ignored", ASKED))
    assert "error: not logged in." in str(caught.value)


# ------------------------------------------------------------ through Claude Code


def test_an_answer_through_claude_code_comes_in_pieces():
    played = App(claude(("Tigh", "ter ", "now.")))
    writer = model(CLAUDE_CODE, played)
    assert list(writer.chat("ignored", ASKED)) == ["Tigh", "ter ", "now."]
    command = played.started[0]["command"]
    assert command[1] == "-p" and command[command.index("--model") + 1] == SONNET
    assert command[command.index("--system-prompt") + 1] == plans.WRITER  # the coding agent's own instructions give way to this
    assert command[command.index("--disallowedTools") + 1].startswith("Bash,Edit,Write") and "--no-session-persistence" in command  # no copy of the question is left on this computer
    assert not any("You are Writer" in part for part in command) and "You are Writer." in played.given[0]
    assert writer.last_tokens == (29000, 12) and writer.last_reason == "stop"
    assert usage.summary()[CLAUDE_CODE]["limits"][0]["used"] == 0.25


def test_claude_code_that_sends_no_pieces_gives_its_result_whole():
    played = App([{"type": "result", "is_error": False, "result": "Whole.", "usage": {"input_tokens": 5, "output_tokens": 1}}])
    assert list(model(CLAUDE_CODE, played).chat("ignored", ASKED)) == ["Whole."]


def test_an_answer_that_ran_out_of_room_is_said_by_the_models_own_word():
    writer = model(CLAUDE_CODE, App(claude(stop="max_tokens")))
    "".join(writer.chat("ignored", ASKED))
    assert writer.last_reason == "length"


def test_a_form_through_claude_code():
    played = App(claude(("{}",), structured_output={"answer": "Both.", "used": [1, 2]}))
    writer = model(CLAUDE_CODE, played)
    assert writer.chat_json("ignored", ASKED, FORM) == {"answer": "Both.", "used": [1, 2]}
    command = played.started[0]["command"]
    assert json.loads(command[command.index("--json-schema") + 1]) == FORM  # as the engine wrote it
    played = App(claude(('{"answer": "One.", ', '"used": [1]}')))
    assert model(CLAUDE_CODE, played).chat_json("ignored", ASKED, FORM) == {"answer": "One.", "used": [1]}


def test_claude_code_started_through_a_cmd_file_is_asked_for_a_form_in_words():
    played = App(claude(('{"answer": "One.", "used": [1]}',)))
    writer = model(CLAUDE_CODE, played, apps=Apps(program={CLAUDE_CODE: "C:/made-up/npm/claude.cmd"}))
    assert writer.chat_json("ignored", ASKED, FORM) == {"answer": "One.", "used": [1]}
    assert "--json-schema" not in played.started[0]["command"] and plans.IN_WORDS in played.given[0]


def test_claude_code_saying_it_failed():
    failed = [{"type": "result", "is_error": True, "result": "Invalid API key · Please run /login", "usage": {}}]
    with pytest.raises(plans.PlanTrouble) as caught:
        "".join(model(CLAUDE_CODE, App(failed)).chat("ignored", ASKED))
    assert "couldn't answer through Claude Code: Invalid API key · Please run /login." in str(caught.value)


# ------------------------------------------------------------ pictures that go with a question (24 December 2026)

PAGES = [base64.b64encode(b"\x89PNG page one").decode(), base64.b64encode(b"\x89PNG page two").decode()]
WITH_PAGES = [ASKED[0], {**ASKED[1], "images": PAGES}]


def test_codex_is_given_each_picture_as_a_file_that_is_gone_afterwards():
    seen = {}

    class Looking(App):
        def __call__(self, command, **more):
            seen.update({Path(command[at + 1]).name: Path(command[at + 1]).read_bytes() for at, one in enumerate(command) if one == "-i"})
            return super().__call__(command, **more)

    played = Looking(codex(json.dumps({"answer": "Both.", "used": [1, 2]})))
    assert model(CODEX, played).chat_json("ignored", WITH_PAGES, FORM) == {"answer": "Both.", "used": [1, 2]}
    assert seen == {"page-1.png": b"\x89PNG page one", "page-2.png": b"\x89PNG page two"}
    started = played.started[0]
    assert started["form"] == plans.strict(FORM) and not Path(started["folder"]).exists() and started["command"][-1] == "-"
    assert played.given == [plans.as_one(ASKED)] and not any(PAGES[0] in part for part in started["command"])  # the question itself is as it was


def test_claude_code_is_given_the_question_and_its_pictures_as_one_message():
    played = App(claude(("{}",), structured_output={"answer": "Both.", "used": [1, 2]}))
    assert model(CLAUDE_CODE, played).chat_json("ignored", WITH_PAGES, FORM) == {"answer": "Both.", "used": [1, 2]}
    command = played.started[0]["command"]
    assert command[command.index("--input-format") + 1] == "stream-json" and "--json-schema" in command and not any(PAGES[0] in part for part in command)
    (line,) = played.given[0].splitlines()
    told = json.loads(line)
    assert told["type"] == "user" and told["message"]["role"] == "user"
    words, *shown = told["message"]["content"]
    assert words == {"type": "text", "text": plans.as_one(ASKED)}
    assert shown == [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": one}} for one in PAGES]


def test_an_app_asked_again_in_words_is_shown_the_pictures_again():
    refused = [{"type": "turn.failed", "error": {"message": json.dumps({"error": {"message": "Invalid schema for response_format"}})}}]
    played = App(refused, codex('{"answer": "One.", "used": [1]}'))
    model(CODEX, played).chat_json("ignored", WITH_PAGES, FORM)
    assert [one["command"].count("-i") for one in played.started] == [2, 2]


def test_a_question_with_no_pictures_is_asked_as_it_always_was():
    for app, reply in ((CODEX, codex()), (CLAUDE_CODE, claude())):
        played = App(reply)
        "".join(model(app, played).chat("ignored", ASKED))
        assert "-i" not in played.started[0]["command"] and "--input-format" not in played.started[0]["command"] and played.given == [plans.as_one(ASKED)]
    assert plans.pictures_in(ASKED) == [] and plans.pictures_in([{"role": "user", "content": "x", "images": [None, "", 3, "ok"]}]) == ["ok"]
    assert len(plans.pictures_in([{"images": ["x"] * 90}])) == plans.MOST_PICTURES


# ------------------------------------------------------------ what can go wrong around the app


def test_an_app_that_is_gone_starts_nothing():
    played = App(codex())
    with pytest.raises(plans.PlanTrouble) as caught:
        "".join(model(CODEX, played, apps=Apps(installed=())).chat("ignored", ASKED))
    assert "Codex isn't installed on this computer" in str(caught.value) and not played.started and not caught.value.refused
    assert cloud.sent_recently() == []  # nothing left, so nothing is written down as sent


def test_an_app_that_will_not_start():
    with pytest.raises(plans.PlanTrouble) as caught:
        "".join(model(CODEX, App(missing=True)).chat("ignored", ASKED))
    assert "Codex couldn't be started" in str(caught.value)
    with pytest.raises(plans.PlanTrouble):
        model(CODEX, App(missing=True)).chat_json("ignored", ASKED, FORM)  # and it is not tried a second time


def test_stop_ends_the_app_at_once():
    stopped = threading.Event()
    played = App(codex("Half")[:3], hangs=True)
    writer = model(CODEX, played, stopped=stopped)
    pieces = writer.chat("ignored", ASKED)
    assert next(pieces) == "Half" and any(one is played.processes[0] for one in plans._going)  # known as going, for the program's end
    stopped.set()
    assert list(pieces) == [] and played.processes[0].killed.is_set()  # it ends, with what came before the stop
    assert not any(one is played.processes[0] for one in plans._going)
    played = App([], hangs=True)
    with pytest.raises(plans.Stopped):
        model(CODEX, played, stopped=stopped).chat_json("ignored", ASKED, FORM)
    assert played.processes[0].killed.is_set() and len(played.started) == 1


@pytest.mark.skipif(sys.platform != "win32", reason="an app installed as a command file is Windows'")
def test_an_app_that_was_started_by_a_small_program_is_ended_with_it(tmp_path):
    # As npm installs them: claude.cmd starts the real one. Ended by itself, the real one went on, and went on using the plan.
    marks = tmp_path / "alive.txt"
    (tmp_path / "real.py").write_text(f"import time, pathlib\np = pathlib.Path(r'{marks}')\nfor n in range(200):\n    p.write_text(str(n)); time.sleep(0.05)\n", encoding="utf-8")
    process = subprocess.Popen(["cmd.exe", "/d", "/c", sys.executable, str(tmp_path / "real.py")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    until = time.monotonic() + 20
    while not marks.exists() and time.monotonic() < until:
        time.sleep(0.05)
    assert marks.exists()
    plans.PlanModel._end(process)
    process.wait(10)
    time.sleep(0.3)
    last = marks.read_text(encoding="utf-8")
    time.sleep(0.5)
    assert marks.read_text(encoding="utf-8") == last and int(last or 0) < 199


def test_stop_ends_what_the_app_started_too_and_not_only_the_app(monkeypatch):
    ended = []
    monkeypatch.setattr(plans.PlanModel, "_end", staticmethod(lambda process: (ended.append(process), process.kill())))
    stopped = threading.Event()
    played = App(codex("Half")[:3], hangs=True)
    pieces = model(CODEX, played, stopped=stopped).chat("ignored", ASKED)
    next(pieces)
    stopped.set()
    list(pieces)
    assert len(ended) == 1 and ended[0] is played.processes[0]


def test_an_app_still_answering_as_noir_closes_is_ended_there_and_then():
    # The run that asked is on a thread that goes with the program: waiting for it to see the stop, the app was left running.
    class Going:
        pid, killed = None, False

        def poll(self):
            return 1 if self.killed else None

        def kill(self):
            self.killed = True

    one, over = Going(), Going()
    over.poll = lambda: 0
    plans._going[:] = [one, over]
    try:
        plans.end_started()
    finally:
        plans._going.clear()
    assert one.killed and not over.killed


def test_an_answer_nobody_reads_to_the_end_ends_the_app():
    played = App(claude(("One ", "two ", "three")), hangs=True)
    pieces = model(CLAUDE_CODE, played).chat("ignored", ASKED)
    assert next(pieces) == "One "
    pieces.close()
    assert played.processes[0].killed.is_set()


def test_an_app_that_takes_too_long_is_ended_and_not_asked_again():
    ticks = iter([0, 0, plans.ANSWER_SECONDS + 1, plans.ANSWER_SECONDS + 2])
    played = App([], hangs=True)
    with pytest.raises(plans.PlanTrouble) as caught:
        model(CODEX, played, clock=lambda: next(ticks)).chat_json("ignored", ASKED, FORM)
    assert f"took more than {plans.ANSWER_SECONDS} seconds to answer through Codex" in str(caught.value)
    assert played.processes[0].killed.is_set() and len(played.started) == 1


# ------------------------------------------------------------ the plans the window shows


def made(tmp_path, apps=None, **more):
    return plans.Plans(apps or Apps(), tmp_path / "plans.json", **more)


def test_a_plan_is_off_until_it_is_switched_on(tmp_path):
    here = made(tmp_path)
    listing = here.listing()
    assert [(one["id"], one["name"], one["company"], one["installed"], one["signed_in"], one["used"]) for one in listing["plans"]] == [
        (CODEX, "Your ChatGPT plan", "OpenAI", True, True, False), (CLAUDE_CODE, "Your Claude plan", "Anthropic", True, True, False)]
    assert listing["plans"][0]["models"] == [{"key": f"{CODEX}:{GPT}", "name": "GPT Made-up"}]
    assert "sent to OpenAI, through Codex" in listing["plans"][0]["leaves"]
    assert here.state(f"{CODEX}:{GPT}") == {"ok": False, "why": "Your ChatGPT plan is switched off in Noir. Switch it on under Connections, or set the agent to run on this computer."}
    assert here.use(CODEX, True)["plans"][0]["used"] is True
    assert json.loads((tmp_path / "plans.json").read_text(encoding="utf-8")) == {"used": [CODEX]}
    assert made(tmp_path).state(f"{CODEX}:{GPT}") == {"ok": True, "why": "", "name": "GPT Made-up", "plan": "your ChatGPT plan", "company": "OpenAI", "app": "Codex"}
    assert here.use(CODEX, False)["plans"][0]["used"] is False and not made(tmp_path).state(f"{CODEX}:{GPT}")["ok"]


def test_why_a_plan_cannot_write_a_task(tmp_path):
    key = f"{CLAUDE_CODE}:{SONNET}"
    gone = made(tmp_path, Apps(installed=(CODEX,)))
    gone.use(CLAUDE_CODE, True)
    assert gone.state(key)["why"].startswith("Claude Code isn't installed on this computer, so Your Claude plan can't be used.")
    assert made(tmp_path, Apps(signed_in=(CODEX,))).state(key)["why"].startswith("Claude Code isn't signed in, so Your Claude plan can't be used. Sign in on Connections")
    assert made(tmp_path).state(f"{CLAUDE_CODE}:another-model")["why"].startswith("Your Claude plan doesn't offer another-model any more.")
    for unknown in ("somewhere:model", "codex:", "auto", ""):
        assert "doesn't know" in made(tmp_path).state(unknown)["why"]
    assert plans.Plans.is_plan(key) and not plans.Plans.is_plan("local") and not plans.Plans.is_plan("auto") and not plans.Plans.is_plan(None)


def test_the_model_for_a_run_has_its_name_and_its_stop(tmp_path):
    here = made(tmp_path)
    here.use(CODEX, True)
    stopped = threading.Event()
    writer = here.writer(f"{CODEX}:{GPT}", stopped)
    assert writer.name == "GPT Made-up" and writer.stopped is stopped
    assert writer.about() == {"model": "GPT Made-up", "plan": "your ChatGPT plan", "company": "OpenAI", "app": "Codex", "key": f"{CODEX}:{GPT}"}


def test_signing_in_is_the_apps_own_and_what_is_used_is_counted(tmp_path):
    apps = Apps(signed_in=())
    here = made(tmp_path, apps)
    assert here.sign_in(CODEX) == {"ok": True, "why": ""} and here.get(CLAUDE_CODE) == {"ok": True, "why": ""}
    assert apps.asked == [("sign in", CODEX), ("get", CLAUDE_CODE)]
    apps.refuses = True
    assert here.sign_in(CODEX) == {"ok": False, "why": "Codex isn't installed yet."}
    assert not here.sign_in("somewhere")["ok"]
    usage.record_tokens(CODEX, GPT, 13000, 400)
    assert here.listing()["plans"][0]["today"] == 13400
    assert "token" not in json.dumps(here.listing()).lower().replace("tokens", "")  # no sign-in is in what a page is told


def test_a_practice_run_looks_for_nothing_and_sends_nothing(tmp_path):
    apps = Apps()
    here = made(tmp_path, apps, practice=True)
    listing = here.listing()
    assert listing["practice"] and listing["note"] == plans.PRACTICE
    assert [(one["id"], one["signed_in"], one["used"], [model["name"] for model in one["models"]]) for one in listing["plans"]] == [
        (CODEX, True, True, ["A made-up model"]), (CLAUDE_CODE, False, False, [])]
    assert here.state(f"{CODEX}:practice-model") == {"ok": False, "why": plans.PRACTICE}
    assert here.sign_in(CLAUDE_CODE) == {"ok": False, "why": plans.PRACTICE} and here.get(CODEX)["why"] == plans.PRACTICE
    assert here.use(CODEX, False)["plans"][0]["used"] is False and not (tmp_path / "plans.json").exists() and apps.asked == []


def test_no_test_can_start_a_companys_app():
    """What conftest sees to: the apps are real programs on the developer's computer, signed in to a real plan."""
    assert not plans.accounts().status(CODEX, fresh=True)["signed_in"]
    with pytest.raises(plans.PlanTrouble):
        "".join(plans.PlanModel(Apps(), CODEX, GPT).chat("ignored", ASKED))
