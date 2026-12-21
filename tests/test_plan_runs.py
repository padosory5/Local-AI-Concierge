"""A task whose agent runs on a plan's model (the school pilot, step 2): only the call that
writes the answer goes to the plan, what that call is given follows the model, a plan that
can't be used refuses the task and nothing is run on another model instead, and a task on the
built-in model is to the letter what it was. The plan is a stand-in: no app is started."""

import threading

from concierge import coverage, execution, plans
from concierge.execution import (APPROVAL, FAILED, FINISHED, INCOMPLETE, MALFORMED, PLAN, PLAN_SENDS, QUEUED, REFUSED, STARTED, STEP, STOPPED,
                                 WORDS, Runtime)
from concierge.ollama import BROKEN_FORM, OllamaError
from tests.test_execution import Model, Web, brief, ended, filling, page, row, until
from tests.test_task_material import folder_of, long_folder, note, read_from

KEY = "codex:made-up"
ABOUT = {"model": "Made-up model", "plan": "your ChatGPT plan", "company": "OpenAI", "app": "Codex", "key": KEY}


class Writer:
    """Stands in for plans.PlanModel: answers in pieces or fills a form, remembers what it
    was asked, and counts as a plan's app does (thousands read before the task's first word)."""

    def __init__(self, pieces=("Tighter ", "now."), form=None, tokens=(13000, 40), reason="stop", fail=None):
        self.pieces, self.form, self.tokens, self.reason, self.fail = pieces, form or {"answer": "", "used": []}, tokens, reason, fail
        self.name, self.model = ABOUT["model"], "made-up"
        self.asked, self.forms = [], []
        self.stopped, self.hold = threading.Event(), None
        self.last_tokens, self.last_reason = (0, 0), ""

    def about(self):
        return dict(ABOUT)

    def chat(self, model, messages, think=None, options=None, keep_alive=None):
        self.asked.append(messages)
        self.last_tokens, self.last_reason = (0, 0), ""
        if self.fail:
            raise self.fail
        for piece in self.pieces:
            if self.hold:
                self.hold.wait(3)
            if self.stopped.is_set():
                return
            yield piece
        self.last_tokens, self.last_reason = self.tokens, self.reason

    def chat_json(self, model, messages, schema, think=None, **more):
        self.forms.append((messages, schema))
        self.last_tokens, self.last_reason = (0, 0), ""
        if self.fail:
            raise self.fail
        self.last_tokens, self.last_reason = self.tokens, self.reason
        return self.form(messages, schema) if callable(self.form) else self.form


class Plans:
    """Stands in for plans.Plans: whether the plan can be used, and its model for a run."""

    def __init__(self, writer=None, why=""):
        self.made, self.why, self.asked = writer or Writer(), why, []

    def state(self, key):
        self.asked.append(key)
        return {"ok": False, "why": self.why} if self.why else {"ok": True, "why": "", "name": ABOUT["model"], "plan": ABOUT["plan"], "company": "OpenAI", "app": "Codex"}

    def writer(self, key, stopped=None):
        self.made.stopped = stopped or self.made.stopped
        return self.made


def on_plan(run="r1", model=KEY, **asked):
    told = brief(run=run, **asked)
    told["agent"]["model"] = model
    return told


def go(writer=None, model=None, plans_=True, web=None, end=None, **asked):
    """One task of an agent that runs on the plan: the built-in model, the plan's, and what was told."""
    model, writer, heard = model or Model(), writer or Writer(), []
    there = Plans(writer) if plans_ is True else plans_
    runtime = Runtime(heard.append, ollama=model, look_up=None, web_allowed=lambda: True, web=web or Web(), plans=there)
    began = runtime.start(on_plan(**asked))
    assert began["ok"], began
    assert ended(heard)
    assert end is None or heard[-1]["type"] == end, heard[-1]
    return model, writer, heard


def steps(heard):
    return [event["text"] for event in heard if event["type"] == STEP]


def said(heard):
    """Every word a run told, for what must never be in it."""
    return " ".join(str(event.get(key) or "") for event in heard for key in ("text", "why", "detail"))


class Cold(Model):
    """The built-in model, not in memory: says so when asked, and counts the asking."""

    looked = 0

    def loaded(self):
        self.looked += 1
        return []


# ------------------------------------------------------------ who writes


def test_only_the_answer_is_the_plans_and_it_is_sent_what_the_built_in_model_would_be():
    draft = note("Draft", "The introduction is far too long and says the same thing twice.")
    model, writer, heard = go(resources=[draft], end=FINISHED)
    local = Model()
    Runtime([].append, ollama=local, look_up=None, web_allowed=lambda: True, web=Web()).work(brief(run="r2", resources=[draft]))
    assert model.asked == [] and model.forms == []  # the built-in model was asked nothing
    assert writer.asked == local.asked  # the same messages, to the letter, where what goes with the task is short
    begun, done = heard[0], heard[-1]
    assert begun["type"] == STARTED and begun["model"] == "Made-up model" and begun["plan"] == ABOUT
    assert ("Writing the answer at OpenAI: Made-up model, through your ChatGPT plan", {"kind": "model", "note": "Made-up model, through your ChatGPT plan"}) in [
        (e["text"], e.get("detail")) for e in heard if e["type"] == STEP]
    assert "Loading the model into memory" not in steps(heard)  # nothing is loaded here: the plan's app is started
    # Not even with the built-in model out of memory: it is not looked for, and is never said to be loading for an answer it does not write.
    cold, _, told = go(model=Cold(), resources=[draft], end=FINISHED)
    assert cold.looked == 0 and cold.asked == [] and "Loading the model into memory" not in steps(told)
    there = Cold()
    Runtime(told.append, ollama=there, look_up=None, web_allowed=lambda: True, web=Web()).work(brief(run="r3", resources=[draft]))
    assert there.looked == 1 and "Loading the model into memory" in steps(told)  # as it is said where the built-in model writes
    assert "".join(event["text"] for event in heard if event["type"] == WORDS) == done["text"] == done["answer"] == "Tighter now."
    assert done["model"] == "Made-up model"
    assert done["plan"] == {**ABOUT, "calls": 1, "read": 13000, "written": 40, "sent": ["the task, and who the agent is", "Draft"]}
    assert "built-in model" not in said(heard)


def test_a_task_on_this_computer_is_told_as_it_always_was_with_plans_there_or_not():
    def told(**more):
        heard = []
        Runtime(heard.append, ollama=Model(), look_up=None, web_allowed=lambda: True, web=Web(), **more).work(brief(resources=[note("Draft", "Too long.")]))
        return [{key: value for key, value in event.items() if key not in ("at", "seconds")} for event in heard]

    there = Plans()
    assert told(plans=there) == told() and there.asked == []
    assert not any("plan" in event for event in told(plans=there))
    # "auto" was offered on the form until step 2 and never ran anywhere but here: an agent saved with it still does.
    heard, writer = [], Writer()
    runtime = Runtime(heard.append, ollama=Model(), look_up=None, web_allowed=lambda: True, web=Web(), plans=Plans(writer))
    assert runtime.work(on_plan(model="auto"))["state"] == execution.DONE and writer.asked == [] and "plan" not in heard[-1]


def test_who_would_write_is_said_before_anything_starts():
    runtime = Runtime([].append, ollama=Model(), plans=Plans())
    assert runtime.writes(brief()) == {"plan": False, "ok": True, "why": ""}
    assert runtime.writes(on_plan()) == {"ok": True, "why": "", "name": "Made-up model", "plan": "your ChatGPT plan", "company": "OpenAI", "app": "Codex"}
    assert Runtime([].append, ollama=Model()).writes(on_plan()) == {"plan": True, "ok": False, "why": plans.NO_PLANS}


def test_a_plan_that_cant_be_used_refuses_the_task_and_nothing_else_writes_it():
    why = "Codex isn't signed in, so Your ChatGPT plan can't be used. Sign in on Connections, or set the agent to run on this computer."
    for there, said_ in ((Plans(why=why), why), (None, plans.NO_PLANS)):
        model, heard = Model(), []
        runtime = Runtime(heard.append, ollama=model, look_up=None, web_allowed=lambda: True, web=Web(), plans=there)
        assert runtime.start(on_plan()) == {"ok": False, "why": said_}
        assert runtime.work(on_plan(run="r2")) == {"state": REFUSED, "why": said_, "cause": PLAN}
        assert heard == [] and model.asked == [] and model.forms == []
    assert PLAN in execution.CAUSES


def test_an_agent_that_asks_first_says_where_the_answer_is_written():
    heard = []
    runtime = Runtime(heard.append, ollama=Model(), look_up=None, web_allowed=lambda: True, web=Web(), plans=Plans())
    runtime.start(on_plan(execution="ask"))
    assert until(lambda: heard and heard[-1]["type"] == APPROVAL)
    assert heard[-1]["detail"] == PLAN_SENDS["text"].format(company="OpenAI", name="Made-up model", plan="your ChatGPT plan")
    assert "go to OpenAI" in heard[-1]["detail"] and "on this computer" not in heard[-1]["detail"]
    runtime.answer("r1", False)
    assert ended(heard) and heard[-1]["type"] == STOPPED


# ------------------------------------------------------------ what it is given follows the model


def test_a_long_file_is_read_whole_by_a_plans_model_and_in_part_by_the_built_in_one(tmp_path):
    report = tmp_path / "report.txt"
    words = " ".join(f"word{n}" for n in range(2500))
    report.write_text(words, encoding="utf-8")
    given = dict(resources=[{"name": "report.txt", "kind": "file", "where": str(report), "allowed": True}], title="Summarize this document.", description="")
    _, writer, heard = go(**given, end=FINISHED)
    assert writer.asked[0][1]["content"].endswith(f"--- report.txt ---\n{words}")
    assert steps(heard)[0] == "Read report.txt" and heard[-1]["text"] == "Tighter now."  # nothing was cut, so nothing is said
    assert heard[-1]["coverage"]["sources"][0]["read"] == coverage.WHOLE and heard[-1]["coverage"]["sources"][0]["words"] == 2500
    local, heard = Model(), []
    Runtime(heard.append, ollama=local, look_up=None, web_allowed=lambda: True, web=Web(), plans=Plans()).work(brief(**given))
    assert len(local.asked[0][1]["content"]) < 6000 and heard[-1]["text"].startswith("Only the first part of report.txt was read")


def test_what_is_longer_than_a_plans_room_is_cut_and_said_by_the_models_name(monkeypatch):
    monkeypatch.setattr(execution, "PLAN_TOKENS", 600)
    words = " ".join(f"word{n}" for n in range(3000))
    _, writer, heard = go(resources=[note("Long notes", words), note("More", "x" * 300)], title="Summarize these notes.", description="", end=FINISHED)
    read = writer.asked[0][1]["content"].split("--- Long notes (a note) ---\n")[1]
    count = len(read.split())
    assert 0 < count < 3000 and words.startswith(read)
    assert steps(heard)[:2] == [f"Read the first {count:,} words of Long notes, of 3,000: that is what Made-up model has room for",
                                "Left More unread: what came before it filled the room Made-up model has"]
    first, second = heard[-1]["text"].split("\n")[:2]
    assert first == f"Only the first part of Long notes was read: about {count:,} of its 3,000 words. The rest is more than Made-up model can take in at once, so what follows covers that part only."
    assert second == "More was not read: what came before it filled the room Made-up model has."
    assert "built-in model" not in said(heard) and "built-in model" not in str(heard[-1]["coverage"])


def test_a_folder_too_long_for_the_built_in_model_is_read_whole_by_a_plans(tmp_path):
    papers = long_folder(tmp_path, 12)
    given = dict(capabilities=["documents"], resources=[papers], title="Sum up each document in one line.", description="")
    writer = Writer(form={"answer": "They are about bread.", "used": [1]})
    model, _, heard = go(writer, **given, end=FINISHED)
    assert model.forms == [] and len(writer.forms) == 1
    read = read_from(writer)
    assert list(read) == [f"paper{n:02}.txt" for n in range(12)]
    assert all("filler0 " in " ".join(parts) and "filler399" in " ".join(parts) for parts in read.values())  # each file to its last word
    assert steps(heard)[1].startswith("Took all of paper00.txt") and steps(heard)[1].endswith("together they are short enough to read whole")
    assert heard[-1]["text"].endswith("They are about bread.") and "Only a part of each" not in heard[-1]["text"]
    assert all(one["read"] == coverage.WHOLE for one in heard[-1]["coverage"]["sources"])
    assert heard[-1]["plan"]["sent"] == ["the task, and who the agent is", "the passages it answers from, of " + ", ".join(f"paper{n:02}.txt" for n in range(12))]
    assert "Writing the answer from them at OpenAI: Made-up model, through your ChatGPT plan" in steps(heard)
    # The built-in model, given the same task, still gets a part of each and says so.
    local, heard = Model(form={"answer": "They are about bread.", "used": [1]}), []
    Runtime(heard.append, ollama=local, look_up=None, web_allowed=lambda: True, web=Web(), plans=Plans()).work(brief(**given))
    assert heard[-1]["text"].startswith("Only a part of each of the 12 files in Papers was read")


def test_a_folder_longer_than_a_plans_room_says_so_by_the_models_name(tmp_path, monkeypatch):
    monkeypatch.setattr(execution, "PLAN_TOKENS", 2200)
    writer = Writer(form={"answer": "They are about bread.", "used": [1]})
    _, _, heard = go(writer, capabilities=["documents"], resources=[long_folder(tmp_path, 12)], title="Sum up each document in one line.", description="", end=FINISHED)
    first = heard[-1]["text"].split("\n\n")[0]
    assert first.startswith("Only a part of each of the 12 files in Papers was read") and first.endswith("together they are more than Made-up model can read at once.")
    assert list(read_from(writer)) == [f"paper{n:02}.txt" for n in range(12)]  # every file has a share, however big the room
    monkeypatch.setattr(execution, "PLAN_TOKENS", 9000)
    writer = Writer(form={"answer": "They are about bread.", "used": [1]})
    _, _, heard = go(writer, capabilities=["documents"], resources=[long_folder(tmp_path, 12)], title="Sum up each document in one line.", description="", end=FINISHED)
    assert list(read_from(writer)) == [f"paper{n:02}.txt" for n in range(12)] and "were not read" not in heard[-1]["text"]
    assert "built-in model" not in said(heard) and "built-in model" not in str(heard[-1]["coverage"])


def test_a_result_sent_back_gives_a_plans_model_more_of_what_it_wrote_before():
    before = " ".join(f"earlier{n}" for n in range(900))
    assert len(before) > execution.NOTE_CHARS
    _, writer, heard = go(before=before, note="Shorter, please.", end=FINISHED)
    assert f"YOUR EARLIER RESULT:\n{before}\n\nWHAT THE PERSON WANTS CHANGED: Shorter, please." in writer.asked[0][1]["content"]
    assert heard[-1]["plan"]["sent"] == ["the task, and who the agent is", "its earlier result", "what you want changed"]
    local = Model()
    Runtime([].append, ollama=local, look_up=None, web_allowed=lambda: True, web=Web()).work(brief(before=before, note="Shorter, please."))
    assert before[:execution.NOTE_CHARS] in local.asked[0][1]["content"] and before not in local.asked[0][1]["content"]


# ------------------------------------------------------------ the web


def test_a_web_task_searches_and_notes_here_and_only_its_answer_is_the_plans():
    rows = [row(1), row(2)]
    web = Web(rows, pages={rows[0]["href"]: page(1, "The desk helps a little after a year."), rows[1]["href"]: page(2, "The desk wobbles at full height.")})
    model = Model(pieces=("- The desk is fine.",), form=filling())
    writer = Writer(form={"points": [{"says": "The desks help a little.", "from": [1]}], "missing": ""})
    heard = []
    runtime = Runtime(heard.append, ollama=model, look_up=None, web_allowed=lambda: False, web=web, plans=Plans(writer))
    runtime.start(on_plan(capabilities=["web"], title="Find reviews of standing desks.", description=""))
    assert until(lambda: heard and heard[-1]["type"] == APPROVAL)
    asked = heard[-1]
    assert asked["text"] == "Search the web for this?" and asked["detail"] == PLAN_SENDS["web"].format(company="OpenAI", name="Made-up model", plan="your ChatGPT plan")
    assert "Nothing else leaves this computer" not in asked["detail"] and web.searched == []
    runtime.answer("r1", True)
    assert ended(heard) and heard[-1]["type"] == FINISHED
    assert model.forms and all("points" not in schema["properties"] for _, schema in model.forms)  # the search's words and the choice of results: here
    assert len(model.asked) == 2  # each page's notes are the built-in model's
    assert len(writer.forms) == 1 and "points" in writer.forms[0][1]["properties"] and writer.asked == []
    assert "The desk is fine." in writer.forms[0][0][1]["content"]  # the notes, never the pages
    assert "wobbles at full height" not in writer.forms[0][0][1]["content"]
    assert heard[-1]["plan"]["sent"] == ["the task, and who the agent is", "its notes from 2 pages"] and heard[-1]["plan"]["calls"] == 1
    assert heard[-1]["text"].split("\n")[0] == "- The desks help a little. (example1.org)"
    assert "Writing the answer from the notes at OpenAI: Made-up model, through your ChatGPT plan" in steps(heard)


# ------------------------------------------------------------ how it can end


def test_a_plans_answer_is_not_cut_off_for_what_its_app_reads():
    # Read plus written is past 4,096 for every answer through a plan: the app reads about 13,000 tokens of its own first.
    _, _, heard = go(Writer(tokens=(13000, 400)), end=FINISHED)
    assert "not complete" not in heard[-1]["text"] and heard[-1]["coverage"]["cut_off"] in (None, {}, [])


def test_an_answer_the_plans_model_stopped_part_way_is_incomplete_and_says_whose_it_was():
    _, _, heard = go(Writer(pieces=("Half an ans",), tokens=(15000, 8000), reason="length"), end=INCOMPLETE)
    done = heard[-1]
    assert done["cut_off"] == {"read": 15000, "written": 8000, "room": 0, "by": "Made-up model", "call": "text"}
    assert done["why"] == "This answer is not complete: Made-up model stopped part-way, at the most it writes in one answer. It had read 15,000 tokens and written 8,000."
    assert done["text"].startswith(done["why"]) and done["answer"] == "Half an ans" and done["plan"]["written"] == 8000
    assert "built-in model" not in said(heard) and "4,096" not in said(heard)


def test_a_form_the_plans_model_stopped_part_way_is_kept_as_far_as_it_got(tmp_path):
    cut = OllamaError(BROKEN_FORM, MALFORMED, content='{"answer": "The lease ends on 31 Aug', reason="length", tokens=(14000, 9000))
    papers = folder_of(tmp_path, {"lease.txt": "The lease ends on 31 August 2027."})
    _, _, heard = go(Writer(fail=cut), capabilities=["documents"], resources=[papers], title="When does the lease end?", description="", end=INCOMPLETE)
    assert heard[-1]["answer"] == "The lease ends on 31 Aug" and heard[-1]["cut_off"]["by"] == "Made-up model" and heard[-1]["cut_off"]["call"] == "form"
    assert heard[-1]["raw"] == '{"answer": "The lease ends on 31 Aug'


def test_trouble_at_the_plan_fails_the_task_with_its_reason_and_the_built_in_model_does_not_step_in():
    trouble = plans.PlanTrouble("Made-up model couldn't answer through Codex: You've hit your usage limit. Nothing was run on another model instead.", said="You've hit your usage limit")
    model, writer, heard = go(Writer(fail=trouble), end=FAILED)
    assert heard[-1]["text"] == str(trouble) and heard[-1]["cause"] == PLAN and heard[-1]["said"] == "You've hit your usage limit"
    assert model.asked == [] and model.forms == [] and len(writer.asked) == 1


def test_a_broken_form_from_the_plan_is_said_of_the_plans_model(tmp_path):
    broken = OllamaError(BROKEN_FORM, MALFORMED, content="I would rather talk.", reason="stop", tokens=(13500, 12))
    papers = folder_of(tmp_path, {"lease.txt": "The lease ends on 31 August 2027."})
    model, _, heard = go(Writer(fail=broken), capabilities=["documents"], resources=[papers], title="When does the lease end?", description="", end=FAILED)
    done = heard[-1]
    assert done["text"] == "Made-up model's answer came back broken, not in the form it was asked for, so it could not be used. It had read 13,500 tokens and written 12. Try again."
    assert done["cause"] == MALFORMED and done["raw"] == "I would rather talk." and done["call"] == {"read": 13500, "written": 12, "room": 0, "reason": "stop"}
    assert model.forms == []


def test_a_plans_model_that_writes_nothing():
    _, _, heard = go(Writer(pieces=()), end=FAILED)
    assert heard[-1]["text"] == "Made-up model wrote nothing. Try again." and heard[-1]["cause"] == execution.NOTHING_WRITTEN


def test_stop_reaches_the_plans_app_through_the_runs_own_stop():
    writer, heard = Writer(pieces=("One ", "two ", "three")), []
    writer.hold = threading.Event()
    runtime = Runtime(heard.append, ollama=Model(), look_up=None, web_allowed=lambda: True, web=Web(), plans=Plans(writer))
    runtime.start(on_plan())
    assert until(lambda: len(writer.asked) == 1)
    run = runtime.runs["r1"]
    assert writer.stopped is run.stopped  # what ends the app at once is this run's Stop
    runtime.stop("r1")
    writer.hold.set()
    assert ended(heard) and heard[-1]["type"] == STOPPED
    # A step of a collaboration brings a stop of its own: that is the one the plan's model is given.
    mine, writer = threading.Event(), Writer()
    Runtime([].append, ollama=Model(), look_up=None, web_allowed=lambda: True, web=Web(), plans=Plans(writer)).work(on_plan(run="r2"), stopped=mine)
    assert writer.stopped is mine


def test_a_stop_from_inside_the_plans_model_is_a_stop(tmp_path):
    papers = folder_of(tmp_path, {"lease.txt": "The lease ends on 31 August 2027."})
    _, _, heard = go(Writer(fail=plans.Stopped()), capabilities=["documents"], resources=[papers], title="When does the lease end?", description="", end=STOPPED)
    assert not any(event["type"] == FAILED for event in heard)


def test_tasks_still_take_turns_whoever_writes():
    first, heard = Writer(pieces=("One.",)), []
    first.hold = threading.Event()
    runtime = Runtime(heard.append, ollama=Model(), look_up=None, web_allowed=lambda: True, web=Web(), plans=Plans(first))
    runtime.start(on_plan(run="a"))
    assert until(lambda: len(first.asked) == 1)
    runtime.start(brief(run="b"))
    assert until(lambda: any(event["type"] == QUEUED and event["run"] == "b" for event in heard))
    first.hold.set()
    assert until(lambda: sum(event["type"] == FINISHED for event in heard) == 2)
