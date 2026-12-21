"""Running a task for an agent of the workspace: code decides what is done, read and
asked about, and the window hears only what really happened."""

import shutil
import threading
import time
from types import SimpleNamespace

from concierge import execution, research
from concierge.execution import (APPROVAL, FAILED, FINISHED, INCOMPLETE, NO_MODEL, NO_OLLAMA, QUEUED, STARTED, STEP, STOPPED, WORDS,
                                 Runtime)
from concierge.ollama import UNREACHABLE, OllamaError


class Model:
    """Stands in for Ollama: answers in pieces, remembers what it was asked, and can be
    held part-way through an answer."""

    def __init__(self, pieces=("He and I ", "went to school."), running=True, has=True, fail=None, form=None):
        self.pieces, self.running, self.has, self.fail = pieces, running, has, fail
        self.form = form or {"answer": "", "used": []}
        self.asked, self.forms, self.thinks = [], [], []
        self.hold = None

    def is_running(self):
        return self.running

    def has_model(self, name):
        return self.has

    def chat(self, model, messages, think=None, options=None, keep_alive=None):
        self.asked.append(messages)
        self.thinks.append(think)
        if self.fail:
            raise self.fail
        for piece in (self.pieces(messages) if callable(self.pieces) else self.pieces):  # callable: what it writes depends on what it was given
            if self.hold:
                self.hold.wait(3)
            yield piece

    def chat_json(self, model, messages, schema, think=None, keep_alive=None, options=None):
        self.forms.append((messages, schema))
        return self.form(messages, schema) if callable(self.form) else self.form


class Web:
    """Stands in for the web: the rows a search gives and the page behind each address, and
    it remembers what it was asked. An address with no page is one the site refused."""

    def __init__(self, rows=(), news=(), pages=None, fail=None):
        self.rows, self.news_rows, self.pages, self.fail = list(rows), list(news), dict(pages or {}), fail
        self.searched, self.newsed, self.opened, self.counted = [], [], [], 0

    def searching(self):
        self.counted += 1

    def search(self, query, results=10):
        self.searched.append(query)
        if self.fail:
            raise self.fail
        return [dict(row) for row in self.rows]

    def news(self, query):
        self.newsed.append(query)
        return [dict(row) for row in self.news_rows]

    def open_page(self, url):
        self.opened.append(url)
        return self.pages.get(url) or research.Opened(url, research.BLOCKED)


def row(n, title="", body="", site="example"):
    return {"title": title or f"Standing desk review {n}", "href": f"https://{site}{n}.org/desks", "body": body or f"Standing desk review {n}: what the desk is like after a year."}


def page(n, words, date="", dated="", site="example"):
    """A page that opened, with its own words and the day it says it is from."""
    text = (words + " ") * (1 + research.ARTICLE_CHARS // max(1, len(words)))
    return research.Opened(f"https://{site}{n}.org/desks", research.READ, text.strip(), date, dated)


def filling(query="standing desk reviews", points=None, missing="", about=None):
    """The model's forms for a web task, told apart by what each asks for."""
    def form(messages, schema):
        asked = schema["properties"]
        if "query" in asked:
            return {"query": query, "news": False}
        if "points" in asked:
            last = len(asked["points"]["items"]["properties"]["from"]["items"]["enum"])
            return {"points": points if points is not None else [{"says": "The desks help a little.", "from": [1]}] + ([{"says": "They wobble at full height.", "from": [2]}] if last > 1 else []), "missing": missing}
        return {"about": about if about is not None else list(range(10))}
    return form


def until(happened, seconds=3.0):
    end = time.time() + seconds
    while time.time() < end:
        if happened():
            return True
        time.sleep(0.01)
    return False


def brief(run="r1", capabilities=("text",), execution="auto", resources=(), title="Tighten the introduction",
          description="Under 120 words.", **more):
    return {"run": run, "agent": {"name": "Editor", "role": "Tidies writing.", "instructions": "British spelling.",
                                  "capabilities": list(capabilities), "execution": execution, "model": "local"},
            "task": {"title": title, "description": description}, "resources": list(resources), **more}


def started(model=None, **given):
    heard = []
    # Every runtime of a test has a stand-in web: with none handed over, one that finds nothing.
    runtime = Runtime(heard.append, ollama=model or Model(), look_up=given.pop("look_up", None), web_allowed=given.pop("web_allowed", lambda: None),
                      web=given.pop("web", None) or Web())
    return runtime, heard


def kinds(heard):
    return [event["type"] for event in heard]


def ended(heard):
    return until(lambda: any(event["type"] in (FINISHED, INCOMPLETE, FAILED, STOPPED) for event in heard))


def test_a_task_cant_start_without_the_model_and_says_why():
    for model, why in ((Model(running=False), NO_OLLAMA), (Model(has=False), NO_MODEL)):
        runtime, heard = started(model)
        assert runtime.state() == {"connected": False, "why": why, "model": ""}
        assert runtime.start(brief()) == {"ok": False, "why": why}
        assert heard == [] and model.asked == []
    assert started()[0].state()["connected"] is True


def test_which_capability_does_a_task_is_decided_from_what_it_can_do_and_was_given():
    runtime, _ = started()
    folder = {"name": "Studies", "kind": "folder", "where": "C:/nowhere", "allowed": True}
    assert runtime.way(brief(capabilities=["text"])) == ("text", "")
    assert runtime.way(brief(capabilities=["documents", "text"], resources=[folder])) == ("documents", "")
    assert runtime.way(brief(capabilities=["documents", "text"])) == ("text", "")  # nothing to read: it works on the text
    assert runtime.way(brief(capabilities=["web"])) == ("web", "")
    # An agent that can do both looks something up only when the task's own words ask for the web.
    assert runtime.way(brief(capabilities=["web", "text"], title="What is the weather in Lisbon today?", description=""))[0] == "web"
    assert runtime.way(brief(capabilities=["web", "text"]))[0] == "text"
    # A folder it has no access to is as good as no folder.
    way, why = runtime.way(brief(capabilities=["documents"], resources=[{**folder, "allowed": False}]))
    assert way == "" and "Attach a folder" in why and "access" in why
    for can, said in ((["sort_files"], "Sorting files"), (["note_files", "sort_files"], "notes about files"), (["highlight"], "highlight"),
                      (["research"], "several steps"), ([], "no capabilities"), (["text"], "no words")):
        way, why = runtime.way(brief(capabilities=can, **({"title": " ", "description": ""} if said == "no words" else {})))
        assert way == "" and said in why
    assert runtime.start(brief(capabilities=["highlight"]))["ok"] is False


def test_a_text_task_is_done_by_the_model_and_every_step_is_told():
    model = Model()
    runtime, heard = started(model)
    note = {"name": "Style notes", "kind": "note", "where": "Short sentences.", "allowed": True}
    assert runtime.start(brief(resources=[note])) == {"ok": True, "way": "text"}
    assert ended(heard)
    assert kinds(heard) == [STARTED, STEP, STEP, WORDS, WORDS, FINISHED]
    assert [event["text"] for event in heard if event["type"] == STEP] == ["Read the note Style notes", "Writing the answer"]
    done = heard[-1]
    assert done["run"] == "r1" and done["text"] == "He and I went to school." and done["sources"] == []
    system, asked = model.asked[0][0]["content"], model.asked[0][1]["content"]
    assert system.startswith("You are Editor.\nTidies writing.\nBritish spelling.") and "result only" in system
    assert "TASK: Tighten the introduction\nUnder 120 words." in asked and "--- Style notes (a note) ---\nShort sentences." in asked
    assert model.thinks == [False]  # a task wants the answer, not a long think first
    assert runtime.runs == {}


def test_a_task_whose_attached_material_cant_be_read_does_not_start_and_says_what_to_do(tmp_path):
    model = Model()
    runtime, heard = started(model)
    cases = (
        ({"name": "Secret", "kind": "note", "where": "the salary list", "allowed": False}, "Editor has no access to it in this Space. Give Editor access"),
        ({"name": "Gone", "kind": "file", "where": str(tmp_path / "gone.txt"), "allowed": True}, "there is no file there. Point it at the file"),
        ({"name": "Studies", "kind": "folder", "where": str(tmp_path), "allowed": True}, "Answer from a folder of documents"),
        ({"name": "A page", "kind": "link", "where": "https://example.com", "allowed": True}, "links aren't opened from a task yet"),
    )
    for resource, said in cases:
        answer = runtime.start(brief(resources=[resource]))
        assert answer["ok"] is False and answer["why"].startswith(resource["name"]) and said in answer["why"]
        assert "detach it" in answer["why"].lower()
    missing = {"name": "Studies", "kind": "folder", "where": str(tmp_path / "none"), "allowed": True}
    answer = runtime.start(brief(capabilities=["documents"], resources=[missing]))
    assert answer["ok"] is False and "there is no folder there" in answer["why"]
    both = runtime.start(brief(resources=[cases[0][0], cases[1][0]]))
    assert both["why"].endswith("(1 more of what goes with it can't be read either.)")
    # Nothing ran: the model was never asked, and the window heard nothing.
    assert heard == [] and model.asked == [] and runtime.runs == {}


def test_what_it_was_given_is_read_before_the_model_is_asked(tmp_path):
    paper = tmp_path / "intro.txt"
    paper.write_text("Standing desks are everywhere.", encoding="utf-8")
    model = Model()
    runtime, heard = started(model)
    given = [{"name": "Draft", "kind": "file", "where": str(paper), "allowed": True},
             {"name": "Style notes", "kind": "note", "where": "Short sentences.", "allowed": True}]
    assert runtime.start(brief(resources=given))["ok"] is True
    assert ended(heard)
    assert [event["text"] for event in heard if event["type"] == STEP] == ["Read Draft", "Read the note Style notes", "Writing the answer"]
    asked = model.asked[0][1]["content"]
    assert "WHAT YOU WERE GIVEN:" in asked and "--- intro.txt ---\nStanding desks are everywhere." in asked and "Short sentences." in asked


def test_a_file_with_no_words_ends_the_run_with_the_reason(tmp_path):
    scan = tmp_path / "scan.png"
    scan.write_bytes(b"\x89PNG\r\n\x1a\n")
    model = Model()
    runtime, heard = started(model)
    assert runtime.start(brief(resources=[{"name": "Scan", "kind": "file", "where": str(scan), "allowed": True}]))["ok"] is True
    assert ended(heard)
    assert heard[-1]["type"] == FAILED and heard[-1]["text"].startswith("Scan has no words that can be read")
    assert model.asked == []


def test_it_says_so_when_the_model_has_to_come_into_memory_first():
    for there, said in (([], True), ([{"name": "noir:latest"}], False), ([{"name": "gemma4:latest"}], True)):
        model = Model()
        model.loaded = lambda there=there: there
        runtime, heard = started(model)
        runtime.start(brief())
        assert ended(heard)
        assert ("Loading the model into memory" in [event.get("text") for event in heard if event["type"] == STEP]) is said


def test_an_agent_that_asks_first_does_nothing_until_it_hears_yes():
    model = Model()
    runtime, heard = started(model)
    runtime.start(brief(execution="ask"))
    assert until(lambda: kinds(heard) == [APPROVAL])
    assert heard[0]["text"] == "Start this task?" and heard[0]["yes"] == "Go ahead" and "on this computer" in heard[0]["detail"]
    time.sleep(0.05)
    assert model.asked == []
    runtime.answer("r1", True)
    assert ended(heard) and kinds(heard)[-1] == FINISHED and len(model.asked) == 1


def test_a_no_ends_it_with_nothing_done():
    model = Model()
    runtime, heard = started(model)
    runtime.start(brief(execution="ask"))
    assert until(lambda: kinds(heard) == [APPROVAL])
    runtime.answer("r1", False)
    assert ended(heard)
    assert kinds(heard) == [APPROVAL, STOPPED] and model.asked == [] and runtime.runs == {}


def desks():
    """Three results of a search, two of whose pages open."""
    return Web(rows=[row(1), row(2), row(3)],
               pages={row(1)["href"]: page(1, "The desk held up well and helped a little."), row(2)["href"]: page(2, "At full height the desk wobbles.")})


def test_nothing_goes_to_the_web_before_a_yes():
    web = desks()
    model = Model(pieces=("- The desk held up well.\n",), form=filling())
    runtime, heard = started(model, web=web, web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="unsure", title="Search the web for reviews of standing desks", description=""))
    assert until(lambda: kinds(heard) == [APPROVAL])
    # What it asks says everything that will leave: the search's words, and that the pages found are opened.
    assert heard[0]["text"] == "Search the web for this?" and heard[0]["yes"] == "Search"
    assert "search engine" in heard[0]["detail"] and "pages it finds are opened" in heard[0]["detail"]
    time.sleep(0.05)
    assert web.searched == web.newsed == web.opened == [] and web.counted == 0 and model.asked == model.forms == []
    runtime.answer("r1", True)
    assert ended(heard) and heard[-1]["type"] == FINISHED
    assert web.searched == ["standing desk reviews"] and web.counted == 1  # written down once as a search that left
    assert sorted(web.opened) == [row(n)["href"] for n in (1, 2, 3)]
    assert [event["text"] for event in heard if event["type"] == STEP] == [
        "Searching the web", "Got 3 results", "Opening 3 pages: example1.org, example2.org, example3.org",
        "Not opened: example3.org (the site refused)", "Reading example1.org", "Noted 1 line from example1.org",
        "Reading example2.org", "Noted 1 line from example2.org", "Read 2 of 3 pages", "Writing the answer from the notes"]


def test_a_no_to_the_search_searches_nothing():
    web = desks()
    runtime, heard = started(Model(form=filling()), web=web, web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="unsure", title="Search the web for reviews of standing desks", description=""))
    assert until(lambda: kinds(heard) == [APPROVAL])
    runtime.answer("r1", False)
    assert ended(heard) and heard[-1]["type"] == STOPPED
    assert web.searched == web.opened == [] and web.counted == 0


def test_an_agent_that_works_on_its_own_searches_unasked_only_once_the_user_has_said_yes_to_the_web():
    for allowed, asks in ((True, False), (None, True), (False, True)):
        web = desks()
        runtime, heard = started(Model(form=filling()), web=web, web_allowed=lambda: allowed)
        runtime.start(brief(capabilities=["web"], execution="auto"))
        assert until(lambda: len(heard) > 0)
        assert (kinds(heard)[0] == APPROVAL) is asks
        if asks:
            assert web.searched == []
        runtime.stop("r1")
        assert ended(heard)


def test_it_answers_from_a_folders_documents_and_names_where(tmp_path):
    (tmp_path / "first.txt").write_text("The first study followed 120 office workers for six months.", encoding="utf-8")
    (tmp_path / "second.txt").write_text("The second study ran for a year with 48 people.", encoding="utf-8")
    model = Model(form={"answer": "120 workers for six months, and 48 people for a year. [1]", "used": [1, 2, 9]})
    runtime, heard = started(model)
    folder = {"name": "Studies", "kind": "folder", "where": str(tmp_path), "allowed": True}
    asked = dict(capabilities=["documents"], resources=[folder], title="How many people were in each study?", description="")
    assert runtime.start(brief(**asked)) == {"ok": True, "way": "documents"}
    assert ended(heard)
    steps = [event["text"] for event in heard if event["type"] == STEP]
    # A folder this short is read whole: nothing then rests on which words the task happened to use.
    assert steps[0] == "Reading the 2 files in Studies" and steps[1] == "Took all of first.txt, second.txt: together they are short enough to read whole" and steps[2] == "Writing the answer from them"
    done = heard[-1]
    assert done["type"] == FINISHED and done["text"] == "120 workers for six months, and 48 people for a year."
    assert sorted(source["path"] for source in done["sources"]) == ["Studies: first.txt", "Studies: second.txt"]
    system, schema = model.forms[0][0][0]["content"], model.forms[0][1]
    assert "only the numbered excerpts" in system and "120 office workers" in system and schema["properties"]["used"]["items"]["enum"] == [1, 2]
    assert model.asked == []  # the form is the answer: nothing else was asked
    # The folder is read once and kept until a file in it changes.
    heard.clear()
    runtime.start(brief(run="r2", **asked))
    assert ended(heard) and not any("Reading the" in event.get("text", "") for event in heard if event["type"] == STEP)


def test_nothing_found_is_said_and_no_model_is_asked(tmp_path):
    (tmp_path / "a.txt").write_text("Bread recipes.", encoding="utf-8")
    model = Model()
    runtime, heard = started(model)
    runtime.start(brief(capabilities=["documents"], resources=[{"name": "Studies", "kind": "folder", "where": str(tmp_path), "allowed": True}],
                        title="Quantum chromodynamics", description=""))
    assert ended(heard)
    assert heard[-1]["text"] == "I couldn't find anything about that in the folders I was given." and model.forms == []


def test_stop_ends_it_part_way_and_nothing_is_called_finished():
    model = Model(pieces=("one ", "two ", "three"))
    model.hold = threading.Event()
    runtime, heard = started(model)
    runtime.start(brief())
    assert until(lambda: STEP in kinds(heard))
    runtime.stop("r1")
    model.hold.set()
    assert ended(heard)
    assert kinds(heard)[-1] == STOPPED and FINISHED not in kinds(heard)


def test_trouble_is_told_in_plain_words_and_the_run_is_over():
    cases = ((Model(fail=OllamaError(UNREACHABLE)), {}, UNREACHABLE),
             (Model(fail=RuntimeError("boom")), {}, f"{execution.WENT_WRONG} (RuntimeError)."),
             (Model(form=filling()), {"capabilities": ["web"]}, "The search found nothing to read."),  # a search that gave no rows, tried twice
             (Model(form=filling()), {"capabilities": ["web"], "web": Web(fail=RuntimeError("no network"))}, "The search found nothing to read."))
    for model, more, said in cases:
        web = more.pop("web", None)
        runtime, heard = started(model, web=web, web_allowed=lambda: True)
        runtime.start(brief(**more))
        assert ended(heard)
        assert heard[-1]["type"] == FAILED and heard[-1]["text"].startswith(said) and runtime.runs == {}
        if "capabilities" in more:
            assert len(runtime.web.searched) == 2  # once more, since the free search now and then answers nothing


def test_a_run_that_fails_says_which_stage_it_was_in(tmp_path):
    # A run can give up before it has told one step of the stage it was in. It still says where:
    # the window drew such a run with every step "not reached" and none failed (4 Dec 2026).
    blank = tmp_path / "notes.txt"
    blank.write_text("  \n\n ", encoding="utf-8")
    runtime, heard = started(Model())
    runtime.start(brief(resources=[{"name": "Notes", "kind": "file", "where": str(blank), "allowed": True}]))
    assert ended(heard)
    assert heard[-1]["type"] == FAILED and heard[-1]["stage"] == execution.GIVEN and not any(event["type"] == STEP for event in heard)
    # Where a step was told, it is that step's stage: the model going away while it writes, a search that finds nothing.
    runtime, heard = started(Model(fail=OllamaError(UNREACHABLE)))
    runtime.start(brief())
    assert ended(heard) and heard[-1]["type"] == FAILED and heard[-1]["stage"] == execution.WRITE
    runtime, heard = started(Model(form=filling()), web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"]))
    assert ended(heard) and heard[-1]["type"] == FAILED and heard[-1]["stage"] == execution.SEARCH
    # The model going away before the search's words were made: no step of the search was told, and it is the search that failed.
    gone = Model()
    gone.chat_json = lambda *a, **k: (_ for _ in ()).throw(OllamaError(UNREACHABLE))
    runtime, heard = started(gone, web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"]))
    assert ended(heard) and heard[-1]["type"] == FAILED and heard[-1]["stage"] == execution.SEARCH


def test_what_went_away_after_the_start_is_said_and_never_answered_as_nothing_found(tmp_path):
    # A folder that was there at the start and is removed while its task waits its turn. It came
    # back as a result, "I couldn't find anything about that in the folders I was given" (4 Dec 2026).
    folder = tmp_path / "Studies"
    folder.mkdir()
    (folder / "a.txt").write_text("The study followed 120 office workers for six months.", encoding="utf-8")
    model = Model()
    model.hold = threading.Event()
    runtime, heard = started(model)
    runtime.start(brief(run="first"))
    assert until(lambda: any(event["type"] == STEP for event in heard))
    runtime.start(brief(run="second", capabilities=["documents"], resources=[{"name": "Studies", "kind": "folder", "where": str(folder), "allowed": True}],
                        title="How many workers were followed?", description=""))
    assert until(lambda: any(event["type"] == QUEUED and event["run"] == "second" for event in heard))
    shutil.rmtree(folder)
    model.hold.set()
    assert until(lambda: any(event["type"] in (FINISHED, FAILED) and event["run"] == "second" for event in heard))
    last = [event for event in heard if event["run"] == "second"][-1]
    assert last["type"] == FAILED and last["text"].startswith("Studies is no longer where it was") and last["stage"] == execution.FOLDER
    assert model.forms == []  # and no model was asked about a folder that isn't there
    # A file removed while the agent waits for its yes: said as gone, not as a file with no words.
    note = tmp_path / "note.txt"
    note.write_text("Nine of twelve people mentioned an afternoon slump.", encoding="utf-8")
    model = Model()
    runtime, heard = started(model)
    runtime.start(brief(execution="ask", resources=[{"name": "Note", "kind": "file", "where": str(note), "allowed": True}]))
    assert until(lambda: kinds(heard) == [APPROVAL])
    note.unlink()
    runtime.answer("r1", True)
    assert ended(heard)
    assert heard[-1]["type"] == FAILED and heard[-1]["text"].startswith("Note is no longer where it was") and heard[-1]["stage"] == execution.GIVEN and model.asked == []


def test_tasks_take_the_model_in_turn_and_the_one_waiting_says_so():
    model = Model()
    model.hold = threading.Event()
    runtime, heard = started(model)
    runtime.start(brief(run="first"))
    assert until(lambda: any(event["type"] == STEP for event in heard))
    runtime.start(brief(run="second"))
    assert until(lambda: any(event["type"] == QUEUED and event["run"] == "second" for event in heard))
    assert not any(event["type"] == WORDS and event["run"] == "second" for event in heard) and len(model.asked) == 1
    assert runtime.start(brief(run="second"))["ok"] is False  # the same run can't be started twice
    model.hold.set()
    assert until(lambda: [event["run"] for event in heard if event["type"] == FINISHED] == ["first", "second"])


def test_sent_back_it_is_given_what_it_wrote_and_what_to_change():
    model = Model()
    runtime, heard = started(model)
    runtime.start(brief(note="Make it warmer.", before="Standing desks are common."))
    assert ended(heard)
    asked = model.asked[0][1]["content"]
    assert asked.endswith("YOUR EARLIER RESULT:\nStanding desks are common.\n\nWHAT THE PERSON WANTS CHANGED: Make it warmer.")
