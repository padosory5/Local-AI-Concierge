"""The exact messages every way of doing a task sends to the model, pinned as they are today.

Asked for by the user on 5 December 2026, before the reliability pass changes anything: "Pin
today's exact prompts and messages for all listed execution paths." What is pinned is every
call the engine makes for a run: the messages word for word, the form's schema, and the
settings that go with the call (thinking, temperature, the longest reply, how long the model
is kept). The pins are kept in `tests/pinned/task_prompts.json`, one entry for each path.

A pin that fails means a prompt changed. If the change was meant, write the pins again and
read the difference before keeping it:

    NOIR_PIN=write python -m pytest tests/test_task_prompts.py     (PowerShell: $env:NOIR_PIN = "write")

Nothing here asks a model anything: the stand-in writes a fixed line, and the clock is
stopped at Friday 4 December 2026 so that a prompt that names the day stays the same.
"""

import json
import os
import time
from pathlib import Path

import pytest

from concierge import execution, research
from concierge.orchestration import Coordinator
from tests.test_execution import Web, ended, until

PINNED = Path(__file__).parent / "pinned" / "task_prompts.json"
STOPPED_AT = time.mktime((2026, 12, 4, 9, 30, 0, 0, 0, -1))

WRITER = {"name": "Writer", "role": "Improves, rewrites, sums up and polishes text you give it.", "instructions": "", "capabilities": ["text"], "execution": "auto", "model": "local"}
ANALYST = {"name": "Research Analyst", "role": "Reads the documents you choose and pulls out what matters, naming the file each point came from.", "instructions": "",
           "capabilities": ["documents"], "execution": "auto", "model": "local"}
SCOUT = {"name": "Web Scout", "role": "Searches the web and gathers what several sources say, with links. It asks before it searches.", "instructions": "",
         "capabilities": ["web"], "execution": "auto", "model": "local"}
EDITOR = {"name": "Editor", "role": "Tidies writing.", "instructions": "British spelling.", "capabilities": ["text"], "execution": "auto", "model": "local"}

STUDY_A = "Standing desks at work: a six-month trial\n\nWe followed 120 office workers for six months. People with the new desks sat 64 minutes less each working day."
STUDY_B = "A one-year follow-up of sit-stand desks\n\nThis study ran for twelve months with 48 people. Sitting fell by 38 minutes a day. The effect faded after month nine."
EMAIL = "hi bob,\ncan u send me the numbers for march by friday. also are you coming to the meeting.\nthanks"
FINDINGS = "Study A: people sat 64 minutes less a day. Study B: 38 minutes less, fading after month nine."
REPORT = ("Standing desks cut sitting time ", "by up to an hour a day.")


class Clock:
    """The engine's clock, stopped: a prompt that names today must not change with the day."""

    sleep = staticmethod(time.sleep)

    @staticmethod
    def time():
        return STOPPED_AT

    @staticmethod
    def localtime(seconds=None):
        return time.localtime(STOPPED_AT if seconds is None else seconds)

    @staticmethod
    def strftime(form, when=None):
        return time.strftime(form, time.localtime(STOPPED_AT) if when is None else when)


class Recording:
    """Stands in for Ollama and writes every call down as it was made."""

    def __init__(self):
        self.calls = []

    def is_running(self):
        return True

    def has_model(self, name):
        return True

    def chat(self, model, messages, **more):
        self.calls.append({"kind": "chat", "model": model, "messages": [dict(one) for one in messages], **more})
        page = page_in(messages)
        if page is not None:  # a note of a page: the page's own first sentence
            yield "- " + page.split(". ")[0].strip() + ".\n"
            return
        yield from REPORT

    def chat_json(self, model, messages, schema, **more):
        self.calls.append({"kind": "form", "model": model, "messages": [dict(one) for one in messages], "schema": schema, **more})
        asked = schema["properties"]
        if "query" in asked:
            return {"query": "standing desk studies", "news": False}
        if "points" in asked:
            return {"points": [{"says": "The desks cut sitting time.", "from": [1]}], "missing": ""}
        if "about" in asked:
            return {"about": list(range(10))}
        if "text" in asked:  # the text a task is to rework, copied out of the task's own words
            return {"instructions": "Rewrite this email to sound more professional", "text": "hi bob, can u send me the numbers for march by friday"}
        return {"answer": FINDINGS, "used": asked["used"]["items"]["enum"]}


def page_in(messages):
    """The page a call asks to be noted, wherever it stands: after the question in one message
    (as the engine is on 5 December 2026), or in a turn of its own before the question, between
    two marked lines or not (step 3's layouts). None for any other call."""
    said = messages[-1]["content"]
    if "\n\nPAGE (" in said:
        return said.split("):\n", 1)[1]
    if len(messages) == 4 and said.startswith("QUESTION: ") and "MATERIAL:\n" in messages[1]["content"]:
        lines = messages[1]["content"].split("MATERIAL:\n", 1)[1].split("\n")
        return "\n".join(lines[1:-1] if lines[0].startswith("<<< ") else lines)
    return None


def task(run, agent, title, resources=(), description="", **more):
    return {"run": run, "agent": dict(agent), "task": {"title": title, "description": description}, "resources": [dict(one) for one in resources], **more}


def note(name, text):
    return {"name": name, "kind": "note", "where": text, "allowed": True}


def a_file(folder, name, text):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text, encoding="utf-8")
    return {"name": name, "kind": "file", "where": str(folder / name), "allowed": True}


def a_folder(folder, name, files):
    folder.mkdir(parents=True, exist_ok=True)
    for file, text in files.items():
        (folder / file).write_text(text, encoding="utf-8")
    return {"name": name, "kind": "folder", "where": str(folder), "allowed": True}


def long_reports():
    """Six reports, together far more than the model reads at once, each with its own figure."""
    towns = ["Ashby", "Birchfield", "Calder", "Dunmore", "Eastholme", "Fenwick"]
    filler = " ".join(f"Item {n} of the year's minutes was noted and carried without a vote." for n in range(1, 61))
    return {f"{town.lower()}.txt": f"{town} ward: report for the year\n\nThe ward recycled {40 + n} percent of its household waste.\n\n{filler}" for n, town in enumerate(towns)}


def the_web(dated=False):
    rows = [{"title": "Standing desks at work: a six-month trial", "href": "https://worktrial.example/six-month-trial", "body": "Standing desk study: 120 office workers followed for six months."},
            {"title": "A one-year follow-up of sit-stand desks", "href": "https://officehealth.example/one-year", "body": "Standing desk study: 48 people for twelve months."},
            {"title": "Standing desk buying guide", "href": "https://deskshop.example/guide", "body": "Standing desk guide: which desk to buy."}]
    pages = {rows[0]["href"]: research.Opened(rows[0]["href"], research.READ, STUDY_A, "2026-12-01" if dated else "", research.PUBLISHED if dated else ""),
             rows[1]["href"]: research.Opened(rows[1]["href"], research.READ, STUDY_B)}
    return Web(rows=rows, news=rows[:1] if dated else (), pages=pages)  # the third site refuses


def weather(question, kind):
    return research.Findings(kind, text="Lisbon: 18 degrees, clear.", sources=[research.Source("https://open-meteo.com", "Open-Meteo")], when="2026-12-04T09:30")


def play(plan, web=None, look_up=None):
    """One run to its end with the stand-ins, and every call the model was made."""
    model, heard = Recording(), []
    runtime = execution.Runtime(heard.append, ollama=model, look_up=look_up, web_allowed=lambda: True, web=web or Web())
    if "steps" in plan:
        assert Coordinator(runtime).start(plan)["ok"]
        assert until(lambda: any(event["run"] == plan["run"] and event["type"] in ("Finished", "Incomplete", "Failed", "Stopped") for event in heard))
        assert [event for event in heard if event["run"] == plan["run"]][-1]["type"] == "Finished"
    else:
        assert runtime.start(plan)["ok"]
        assert ended(heard) and heard[-1]["type"] == "Finished", heard[-1]
    return model.calls


def every_path(home):
    """Each path a task can take through the engine, by name, with the calls it makes."""
    studies = lambda: a_folder(home / "Studies", "Studies", {"study-a.txt": STUDY_A, "study-b.txt": STUDY_B})  # noqa: E731
    reports = lambda: a_folder(home / "Reports", "Ward reports", long_reports())  # noqa: E731
    step = lambda key, run, agent, ask, takes=(), resources=(): {"id": key, "run": run, "agent": dict(agent), "ask": ask, "takes": list(takes), "resources": list(resources)}  # noqa: E731
    request = "Go through the two desk studies and write me a short report on whether standing desks help."
    return {
        # --- a task done from text
        "text: the task alone (it is told the day)": play(task("t1", WRITER, "Write a two-line welcome for a new starter.")),
        "text: with a note": play(task("t2", WRITER, "Sum this up in two lines.", [note("Study A", STUDY_A)])),
        "text: with a file": play(task("t3", WRITER, "Sum this up in two lines.", [a_file(home / "given", "study-a.txt", STUDY_A)])),
        "text: with a note and two files": play(task("t4", WRITER, "Write a short report on whether standing desks help.", [
            note("What my manager asked", "Keep it under 100 words."), a_file(home / "given", "study-a.txt", STUDY_A), a_file(home / "given", "study-b.txt", STUDY_B)])),
        "text: a note longer than is read": play(task("t5", WRITER, "Sum this up in two lines.", [note("Minutes", " ".join(f"Item {n} was carried." for n in range(1, 700)))])),
        "text: a text to rework written in the task itself": play(task("t6", WRITER, "Rewrite this email to sound more professional: hi bob, can u send me the numbers for march by friday")),
        "text: an agent with instructions of its own, and a description": play(task("t7", EDITOR, "Tighten the introduction", [note("Introduction", STUDY_A)], description="Under 120 words.")),
        "text: sent back with a note": play(task("t8", WRITER, "Make this more polite.", [note("Email", EMAIL)], note="Shorter, please.", before="Dear Bob, could you send me the March numbers by Friday?")),
        # --- a task done from a folder's documents
        "documents: a folder short enough to read whole": play(task("d1", ANALYST, "Compare these two studies.", [studies()])),
        "documents: a long folder searched for a question": play(task("d2", ANALYST, "How much household waste did Calder recycle?", [reports()])),
        "documents: a long folder, a task about all of it": play(task("d3", ANALYST, "Sum up each report in one line.", [reports()])),
        "documents: a folder and a note": play(task("d4", ANALYST, "Compare these two studies.", [studies(), note("What my manager asked", "Keep it under 100 words.")])),
        "documents: sent back with a note": play(task("d5", ANALYST, "Compare these two studies.", [studies()], note="Name the file for each number.", before="Both studies found less sitting.")),
        # --- a task done by searching the web
        "web: a search, the pages noted, the answer from the notes": play(task("w1", SCOUT, "Find what studies say about standing desks."), web=the_web()),
        "web: news, with a page that gives its day": play(task("w2", SCOUT, "Find the latest news about standing desk studies."), web=the_web(dated=True)),
        "web: no page opens, so the search results' own words": play(task("w3", SCOUT, "Find what studies say about standing desks."), web=Web(rows=the_web().rows)),
        "web: with a note": play(task("w4", SCOUT, "Find what studies say about standing desks.", [note("What my manager asked", "Keep it under 100 words.")]), web=the_web()),
        "web: sent back with a note": play(task("w5", SCOUT, "Find what studies say about standing desks.", note="Only the studies with numbers.",
                                                before="- The desks cut sitting time. (worktrial.example)\n\n" + execution.SOURCES_HEAD + "\n\n### A page"), web=the_web()),
        "web: the weather, from its service": play(task("w6", SCOUT, "What is the weather in Lisbon today?"), web=the_web(), look_up=weather),
        "web: a price, from its service": play(task("w7", SCOUT, "What is the price of Bitcoin right now?"), web=the_web(),
                                              look_up=lambda question, kind: research.Findings(kind, text="Bitcoin: 91,200 US dollars.", sources=[research.Source("https://coingecko.com", "CoinGecko")], when="2026-12-04T09:30")),
        # --- another agent's result handed over (stage 5a)
        "handoff: Research Analyst then Writer": play({"run": "h1", "request": request, "steps": [
            step("s1", "h1-1", ANALYST, "Find the key numbers in these studies.", resources=[studies()]), step("s2", "h1-2", WRITER, "Write a short report from the findings.", takes=["s1"])]}),
        "handoff: Web Scout then Writer": play({"run": "h2", "request": request, "steps": [
            step("s1", "h2-1", SCOUT, "Find what studies say about standing desks."), step("s2", "h2-2", WRITER, "Write a short report from the findings.", takes=["s1"])]}, web=the_web()),
        "handoff: a result longer than the next agent reads": play({"run": "h3", "request": request, "steps": [
            step("s1", "h3-1", ANALYST, "Find the key numbers in these studies.", resources=[studies()]), step("s2", "h3-2", WRITER, "Write a short report from the findings.", takes=["s1"])],
            "done": [{"step": "s1", "by": "Research Analyst", "run": "kept", "ask": "Find the key numbers in these studies.", "takes": [], "way": "documents", "own": [{"name": "Studies", "kind": "folder"}],
                      "text": " ".join(f"Finding {n}: the desks helped." for n in range(1, 900)), "handed": " ".join(f"Finding {n}: the desks helped." for n in range(1, 900)),
                      "seconds": 0, "limits": [], "material": [], "took": [], "sources": [], "drawn_from": [{"name": "Studies", "kind": "folder"}]}]}),
    }


@pytest.fixture
def paths(tmp_path, monkeypatch):
    monkeypatch.setattr(execution, "time", Clock)
    return every_path(tmp_path)


def test_every_message_sent_to_the_model_is_as_it_was_pinned(paths):
    made = json.loads(json.dumps(paths, ensure_ascii=False))  # as it is kept: tuples as lists
    if os.environ.get("NOIR_PIN") == "write":
        PINNED.parent.mkdir(exist_ok=True)
        PINNED.write_text(json.dumps(made, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    pinned = json.loads(PINNED.read_text(encoding="utf-8"))
    assert sorted(made) == sorted(pinned), "a path was added or taken away: write the pins again if that was meant"
    for name in pinned:
        assert len(made[name]) == len(pinned[name]), f"{name}: {len(made[name])} calls to the model, and {len(pinned[name])} were pinned"
        for number, (now, then) in enumerate(zip(made[name], pinned[name])):
            assert now == then, f"{name}, call {number + 1}: what is sent to the model has changed"


def said(calls, at=-1):
    return [(one["role"], one["content"]) for one in calls[at]["messages"]]


def test_where_the_task_and_the_material_stand_today(paths):
    """What the pins hold, said in plain view: where a task's words and what it was given
    stand in each call as the engine is on 5 December 2026. The reliability pass means to
    change the first four, and this test is where that change must be made on purpose."""
    # Text: one message from the user, the task first and everything it was given after it.
    (system, _), (user, words) = said(paths["text: with a note and two files"])
    assert (system, user) == ("system", "user") and len(paths["text: with a note and two files"]) == 1
    assert words.startswith("TASK: Write a short report on whether standing desks help.\n\nWHAT YOU WERE GIVEN:\n--- What my manager asked (a note) ---\nKeep it under 100 words.")
    assert words.endswith(STUDY_B) and "--- study-a.txt ---" in words
    # Documents: the excerpts are part of the system message, and the user's message is the task.
    (_, rules), (_, asked) = said(paths["documents: a folder short enough to read whole"])
    assert "[1] From study-a.txt:\n" + STUDY_A in rules and rules.endswith(STUDY_B) and asked == "TASK: Compare these two studies."
    # A note beside a folder goes after the task, in the user's message.
    assert said(paths["documents: a folder and a note"])[1][1] == "TASK: Compare these two studies.\n\nWHAT YOU WERE ALSO GIVEN:\n--- What my manager asked (a note) ---\nKeep it under 100 words."
    # The web: a page's words come after the question, in one message; the notes come before the task, in one message.
    notes = [call for call in paths["web: a search, the pages noted, the answer from the notes"] if call["kind"] == "chat"]
    assert len(notes) == 2 and said(notes)[1][1] == "QUESTION: Find what studies say about standing desks.\n\nPAGE (officehealth.example):\n" + STUDY_B
    answer = said(paths["web: a search, the pages noted, the answer from the notes"])[1][1]
    assert answer.startswith("Today is Friday 2026-12-04.\n\n[1] Standing desks at work: a six-month trial (worktrial.example, no date found on the page)\n- ")
    assert answer.endswith("\n\nTASK: Find what studies say about standing desks.")
    # A result sent back: what it wrote before and what the person wants changed are in the same message as the task and the material.
    assert said(paths["text: sent back with a note"])[1][1] == ("TASK: Make this more polite.\n\nWHAT YOU WERE GIVEN:\n--- Email (a note) ---\n" + EMAIL
                                                              + "\n\nYOUR EARLIER RESULT:\nDear Bob, could you send me the March numbers by Friday?\n\nWHAT THE PERSON WANTS CHANGED: Shorter, please.")
    # A handed result alone has a turn of its own: the material, an acknowledgement, then the task.
    handed = paths["handoff: Research Analyst then Writer"][-1]["messages"]
    assert [one["role"] for one in handed] == ["system", "user", "assistant", "user"]
    assert handed[1]["content"].startswith(execution.HANDED_OVER) and FINDINGS in handed[1]["content"] and handed[2]["content"] == execution.GOT_IT
    assert handed[3]["content"].startswith("TASK: Write a short report from the findings.\n\n" + execution.WHOLE_REQUEST) and FINDINGS not in handed[3]["content"]


def test_how_each_call_is_made_today(paths):
    """The settings that go with a call are part of how the model behaves, so they are pinned too."""
    calls = [call for made in paths.values() for call in made]
    assert {call["model"] for call in calls} == {"noir"} and all(call["think"] is False for call in calls)
    writes = [call for call in paths["text: with a note"]]
    assert writes[0]["options"] == {"temperature": 0.3}
    note_of_a_page = next(call for call in paths["web: a search, the pages noted, the answer from the notes"] if call["kind"] == "chat")
    assert note_of_a_page["options"] == {"temperature": 0.2, "num_predict": execution.NOTE_TOKENS}
    assert all("options" not in call for call in calls if call["kind"] == "form")  # a form is filled with the model's own settings
