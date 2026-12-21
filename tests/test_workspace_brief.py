"""Giving an agent work: what was asked is kept whole, what goes with it becomes resources
of the Space, access is given only to the agent chosen and only to what goes with its
task, and whether an agent can do a task is the engine's answer, asked before anything
starts and again when it does.

The page's data scripts are played with Node by workspace_brief.js; where Node isn't
installed those tests are skipped, and the ones about the engine still run."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from concierge import execution
from concierge.execution import CAUTION, DOCUMENTS, FAILED, FINISHED, NO, STARTED, STEP, TEXT, WEB, YES, fit
from concierge.ui import workspace
from concierge.ui.workspace import Bridge
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_execution import Model, brief, ended, started

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_brief.js")
WEB_DIR = workspace.PAGES
LONG = ("Pull out the key numbers from these two studies and tell me where they disagree.\n\nKeep it to five points. Say which file each number comes from, "
        "and flag anything my interview notes contradict.\n\n  - no guessing\n  - plain words")
UNCHANGED = {"writer": ["Sample introduction"], "analyst": ["Sample studies"], "scout": []}


@pytest.fixture(scope="module")
def played():
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    done = subprocess.run([NODE, str(PLAY)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def script(name):
    return (WEB_DIR / name).read_text(encoding="utf-8")


# ------------------------------------------------------------ the words


def test_a_task_goes_by_its_first_sentence_and_what_was_asked_is_kept_whole(played):
    titles = played["titles"]
    assert titles["short"] == {"title": "Tighten this paragraph.", "description": ""}
    assert titles["two"] == {"title": "Tighten this paragraph.", "description": "Keep my tone, and stay under 60 words."}
    assert titles["noStop"] == {"title": "make this friendlier", "description": ""}
    assert titles["long"]["title"] == "Pull out the key numbers from these two studies and tell me where they disagree."
    assert titles["long"]["description"].startswith("Keep it to five points.") and titles["long"]["description"].endswith("- plain words")
    # A first sentence too long for a block is cut at a word, and nothing of it is lost: all of it is the description.
    run = titles["run"]
    assert len(run["title"]) <= titles["max"] and run["title"].endswith("…") and not run["title"][:-1].endswith(" ")
    assert run["description"].endswith("whether they agree")
    assert played["long"] == {"paste": True, "lines": True, "short": False}


def test_a_long_request_reaches_the_engine_exactly_as_it_was_written(played):
    saved, later = played["saved"]["task"], played["startedLater"]
    assert saved["brief"] == LONG  # every line, the blank ones and the list's spaces too
    assert later["task"] == {"title": LONG, "description": ""}
    assert played["reopened"]["task"] == saved and played["reopened"]["canStart"] is True
    # Changed later, it is still kept whole, and still goes by its first sentence.
    assert played["edited"]["brief"] == "Make it warmer. And shorter." and played["edited"]["title"] == "Make it warmer."


# ------------------------------------------------------------ create and start, or save for later


def test_create_and_start_makes_the_task_gives_it_and_hands_it_to_the_engine(played):
    one = played["started"]
    assert one["result"] == {"started": True, "why": ""}
    task = one["task"]
    assert task["status"] == "running" and task["who"] == "Writer" and task["brief"] == "Rewrite this so it sounds friendlier."
    assert task["goesWith"] == [{"name": "Pasted text", "kind": "note", "where": "Your order is delayed. We will tell you when it ships.", "may": ["Writer"]}]
    sent = one["sent"]
    assert sent["task"] == {"title": "Rewrite this so it sounds friendlier.", "description": ""} and sent["agent"]["name"] == "Writer"
    assert sent["resources"] == [{"name": "Pasted text", "kind": "note", "where": "Your order is delayed. We will tell you when it ships.", "allowed": True}]
    # One line in the record for the giving, however many things it took, then the start.
    assert one["lines"] == ["Writer started “Rewrite this so it sounds friendlier.”", "Gave Writer “Rewrite this so it sounds friendlier.”"]
    assert played["secondPaste"] == "Pasted text 2"


def test_a_task_given_this_way_runs_and_is_reviewed_like_any_other(played):
    after = played["afterRun"]
    assert after["status"] == "review" and after["can"] == {"approve": True, "sendBack": True}
    assert after["brief"] == {"title": "", "description": "Rewrite this so it sounds friendlier."}
    assert after["compare"] == ["original"] and after["trail"] == ["given:done"]


def test_save_for_later_keeps_everything_and_starts_nothing(played):
    one = played["saved"]
    assert one["result"] == {"started": False, "why": ""} and one["handedToEngine"] == 0
    assert one["task"]["status"] == "assigned" and one["task"]["who"] == "Research Analyst"
    # The folder already in the Space is used as it is; the file and folder from the computer become resources of the Space.
    assert one["was"] == {"tasks": 3, "resources": 2, "runs": 0} and one["now"] == {"tasks": 4, "resources": 4, "runs": 0}
    assert [(piece["name"], piece["kind"]) for piece in one["task"]["goesWith"]] == [("Sample studies", "folder"), ("interview-notes.txt", "file"), ("Older studies", "folder")]
    assert one["task"]["goesWith"][1]["where"] == "C:\\Users\\me\\Documents\\interview-notes.txt"
    # Opened again, it is all there, and starting it from its block hands over the same things.
    again = played["reopened"]
    assert again["task"] == one["task"] and again["access"] == one["access"]
    assert [piece["name"] for piece in played["startedLater"]["resources"]] == ["Sample studies", "interview-notes.txt", "Older studies"]
    assert all(piece["allowed"] for piece in played["startedLater"]["resources"])


def test_a_task_saved_with_nobody_chosen_gives_nobody_anything(played):
    one = played["unassigned"]
    assert one["result"] == {"started": False} and one["handedToEngine"] == 0  # Start now means nothing without an agent
    assert one["task"]["status"] == "created" and one["task"]["who"] == ""
    assert one["task"]["goesWith"] == [{"name": "Pasted text", "kind": "note", "where": "Notes.", "may": []}]
    assert one["access"] == UNCHANGED


def test_a_task_the_engine_will_not_start_is_still_saved_with_the_reason(played):
    one = played["refused"]
    assert one["result"] == {"started": False, "why": "Web Scout is not able to do that."}
    assert one["task"]["status"] == "assigned" and one["task"]["who"] == "Web Scout" and one["runs"] == 0


# ------------------------------------------------------------ what an agent is given


def test_only_the_agent_chosen_is_given_access_and_only_to_what_goes_with_its_task(played):
    one = played["started"]
    assert one["before"] == UNCHANGED
    assert one["access"] == {"writer": ["Pasted text", "Sample introduction"], "analyst": ["Sample studies"], "scout": []}
    saved = played["saved"]
    assert saved["access"] == {"writer": ["Sample introduction"], "analyst": ["Older studies", "Sample studies", "interview-notes.txt"], "scout": []}
    assert all(piece["may"] == ["Research Analyst"] for piece in saved["task"]["goesWith"])


def test_the_brief_can_say_beforehand_what_the_agent_will_be_given(played):
    # Research Analyst already holds the samples: only the new things are given. Writer holds none of it.
    assert played["willBeGiven"] == {"has": ["Sample studies"], "given": ["interview-notes.txt", "Older studies"], "added": ["interview-notes.txt", "Older studies"]}
    assert played["willBeGivenWriter"] == {"has": [], "given": ["Sample studies", "interview-notes.txt", "Older studies"], "added": ["interview-notes.txt", "Older studies"]}
    assert played["once"] == 2  # the same thing added twice goes with the task once


def test_nothing_gets_round_the_space(played):
    none = played["notGiven"]
    assert none["empty"] is None and none["outsider"] is None  # no words; an agent that isn't in this Space
    assert none["made"] == 1 and none["handedToEngine"] == 0
    # Something from another Space never goes with a task here, and nobody here is given it.
    assert none["crossed"]["goesWith"] == [] and none["writerMayUse"] == ["Sample introduction"]


def test_the_question_put_to_the_engine_is_the_task_as_it_would_stand(played):
    asked = played["asked"]
    assert set(asked) == {"agent", "task", "resources"} and asked["task"] == {"title": LONG, "description": ""}
    assert all(set(piece) == {"name", "kind", "where", "allowed"} for piece in asked["resources"])


# ------------------------------------------------------------ whom to suggest


def test_the_suggestion_is_one_who_can_do_it_and_nobody_when_nobody_can(played):
    rank = played["rank"]
    assert rank["yesFirst"] == "Research Analyst" and rank["cautionOverNo"] == "Web Scout"
    assert rank["nobody"] == "" and rank["unanswered"] == ""  # no answer from the engine, no suggestion
    assert rank["order"] == "Writer" and rank["freeFirst"] == "Research Analyst"  # a paused agent comes after a free one


def with_real_folders(briefs, folder):
    for one in briefs.values():
        for piece in one["resources"]:
            if piece["kind"] == "folder":
                piece["where"] = str(folder)
    return briefs


def test_the_real_engine_answers_for_each_starter(played, tmp_path):
    (tmp_path / "study-a.txt").write_text("Forty people took part.", encoding="utf-8")
    answers = {name: {who: fit(one) for who, one in with_real_folders(briefs, tmp_path).items()} for name, briefs in played["requests"].items()}
    short = {name: {who: (one["fit"], one["way"], one["needs"]) for who, one in by.items()} for name, by in answers.items()}
    assert short["rewrite"] == {"writer": (YES, TEXT, ""), "analyst": (NO, "", TEXT), "scout": (CAUTION, WEB, TEXT)}
    assert short["studies"] == {"writer": (NO, "", DOCUMENTS), "analyst": (YES, DOCUMENTS, ""), "scout": (NO, "", DOCUMENTS)}
    assert short["search"] == {"writer": (NO, "", WEB), "analyst": (NO, "", WEB), "scout": (YES, WEB, "")}
    # A pasted email about today's meeting, to shorten: the text is the work. The agent that
    # rewrites fits with nothing to warn about, and the one that only searches is not the one.
    assert short["today"]["writer"] == (YES, TEXT, "")
    assert short["today"]["scout"] == (CAUTION, WEB, TEXT)
    assert answers["studies"]["writer"]["line"] == "It can't read a folder of documents."
    assert answers["rewrite"]["analyst"]["line"] == "It answers from a folder of documents, and no folder goes with this."
    assert "Writer can't search" in answers["search"]["writer"]["why"]


# ------------------------------------------------------------ the engine's answer


def test_an_agent_fits_a_task_it_can_do_and_the_reason_is_what_it_really_does(tmp_path):
    assert fit(brief()) == {"fit": YES, "way": TEXT, "why": execution.WHY_FITS[TEXT], "line": execution.WHY_FITS[TEXT], "needs": "", "said": ""}
    folder = {"name": "Studies", "kind": "folder", "where": str(tmp_path), "allowed": True}
    assert fit(brief(capabilities=("documents",), resources=[folder]))["way"] == DOCUMENTS
    assert fit(brief(capabilities=("web",), title="Search the web for standing desk reviews", description=""))["fit"] == YES
    # The reasons promise only what the three ways really do.
    assert set(execution.WHY_FITS) == {TEXT, DOCUMENTS, WEB}


def test_a_folder_stops_an_agent_that_cant_read_one_and_names_what_it_takes(tmp_path):
    folder = {"name": "Studies", "kind": "folder", "where": str(tmp_path), "allowed": True}
    said = fit(brief(capabilities=("text",), resources=[folder]))
    assert said["fit"] == NO and said["needs"] == DOCUMENTS and said["way"] == ""
    assert "Studies is a folder" in said["why"] and said["line"] == "It can't read a folder of documents."
    said = fit(brief(capabilities=("documents",)))
    assert said["fit"] == NO and "Attach a folder" in said["why"] and said["needs"] == TEXT


def test_only_words_that_ask_for_the_web_stop_an_agent_that_cant_search():
    for words in ("Search the web for reviews of this desk", "Do a web search on standing desks", "Look this company up and sum it up", "Find the cheapest one online",
                  "What do people say on the internet about it?", "Google it and tell me"):
        said = fit(brief(title=words, description=""))
        assert (said["fit"], said["needs"]) == (NO, WEB), words
        assert "can't search" in said["why"]
    # A task about something current, asking for no search, starts: what it won't do is said and written into its record.
    said = fit(brief(title="Write a short note about today's news on standing desks.", description=""))
    assert said["fit"] == CAUTION and said["way"] == TEXT and said["needs"] == WEB and "can't search the web" in said["said"]
    # Not about words that are in the task itself to be reworked: their "tomorrow" asks for nothing current.
    assert fit(brief(title="Make this more polite: I can't come to the meeting tomorrow.", description=""))["fit"] == YES
    assert fit(brief(title="\uc774 \ubb38\uc7a5\uc744 \ub354 \uc815\uc911\ud558\uac8c \uace0\uccd0 \uc8fc\uc138\uc694.", description="\ub0b4\uc77c \ud68c\uc758 \ubabb \uac00\uc694."))["fit"] == YES
    # With the email itself attached there is nothing to warn about: working from what it was given is the task.
    email = {"name": "Pasted text", "kind": "note", "where": "Today's meeting has moved to 3 pm.", "allowed": True}
    assert fit(brief(title="Rewrite this email about today's meeting so it is shorter.", description="", resources=[email]))["fit"] == YES
    # Asked for the web in so many words, what is attached changes nothing.
    assert fit(brief(title="Look up today's prices and add them to this email", description="", resources=[email]))["fit"] == NO
    # Plain work on text is neither.
    for words in ("Tighten the introduction", "Rewrite this so it sounds friendlier.", "Look at my draft and fix the grammar", "Sum up the meeting in three lines"):
        assert fit(brief(title=words, description=""))["fit"] == YES, words


def test_a_task_to_rework_a_text_that_did_not_come_with_it_is_not_started():
    # "Rewrite this email to sound more professional." with no email came back as an email the model made up.
    for words, what in (("Rewrite this email to sound more professional.", "this email"), ("Summarize these notes.", "these notes"), ("Please proofread my cover letter.", "my cover letter"),
                        ("Make this message shorter", "this message"), ("Rewrite this email about today's meeting so it is shorter.", "this email")):
        said = fit(brief(title=words, description=""))
        assert said["fit"] == NO and said["needs"] == "" and said["why"] == execution.NO_TEXT_GIVEN.format(what=what), words
        assert "Paste the text into the task, or attach it" in said["why"]  # what to do about it
        runtime, heard = started()
        assert runtime.start(brief(title=words, description="")) == {"ok": False, "why": said["why"]} and heard == []
    # Nor is it one for an agent that only searches, which would search for those words: the Brief offered "Give it to Web Scout".
    scout = dict(capabilities=["web"], title="Rewrite this email to sound more professional.", description="")
    assert fit(brief(**scout))["fit"] == NO and fit(brief(**scout))["why"] == execution.NO_TEXT_GIVEN.format(what="this email")
    assert fit(brief(capabilities=["web"], title="Summarize this paper, look it up online", description=""))["fit"] == YES  # the web is where it says the text is
    assert fit(brief(capabilities=["web"], title="Rewrite the introduction.", description=""))["fit"] == CAUTION  # as it was: it says what it would do
    # With the text attached, or written after the request, there is something to work on.
    email = {"name": "Pasted text", "kind": "note", "where": "hey bob, cant make it tmrw", "allowed": True}
    assert fit(brief(title="Rewrite this email to sound more professional.", description="", resources=[email]))["fit"] == YES
    for words in ("Fix this sentence: me and him goes to school", "Rewrite this email to sound more professional.\nhey bob, cant make it tmrw", 'Translate this message into French "see you at nine"'):
        assert fit(brief(title=words, description=""))["fit"] == YES, words
    # A task that asks for something to be written, or asks a question, is no rework of a text.
    for words in ("Write a poem about this weekend", "Reply to this email saying I can't come", "Make my resume", "What should go in my cover letter?", "Draft an email to my landlord"):
        assert fit(brief(title=words, description=""))["fit"] == YES, words
    # A result sent back is itself the text.
    assert fit(brief(title="Rewrite this email to sound more professional.", description="", note="Shorter.", before="Dear Bob, ..."))["fit"] == YES


def test_where_the_text_might_be_in_the_task_the_model_copies_it_out_and_code_looks_for_it():
    def copying(text):
        return lambda messages, schema: {"instructions": "x", "text": text} if "text" in schema["properties"] else {"answer": "", "used": []}

    asked = dict(title="Rewrite this email to sound more professional.", description="Under 80 words.")
    for copied in ("", "Dear team, I hope this finds you well."):  # nothing, or words that are not in the task: there is no text
        model = Model(form=copying(copied))
        runtime, heard = started(model)
        assert runtime.start(brief(**asked)) == {"ok": True, "way": TEXT}
        assert ended(heard)
        assert heard[-1]["type"] == FAILED and heard[-1]["text"] == execution.NO_TEXT_GIVEN.format(what="this email")
        assert model.asked == []  # nothing was written from nothing
        assert model.forms[0][0][1]["content"] == "THE TASK:\nRewrite this email to sound more professional.\nUnder 80 words."
    # Copied from the task, the text is there, and the task is done as it always was.
    model = Model(form=copying("hey bob,  cant make it TMRW"))
    runtime, heard = started(model)
    runtime.start(brief(title="Rewrite this email to sound more professional.", description="hey bob, cant make it tmrw"))
    assert ended(heard) and heard[-1]["type"] == FINISHED and len(model.asked) == 1
    # Nobody is asked when something goes with the task, when it reworks nothing, or when it is long enough to plainly hold its text.
    email = {"name": "Pasted text", "kind": "note", "where": "hey bob, cant make it tmrw", "allowed": True}
    for more in (dict(asked, resources=[email]), dict(title="Write a note to Bob.", description="Friendly."), dict(asked, description="word " * (execution.THERE_WORDS + 1))):
        model = Model(form=copying(""))
        runtime, heard = started(model)
        runtime.start(brief(**more))
        assert ended(heard) and heard[-1]["type"] == FINISHED and model.forms == [], more
    # A model that gives no answer to the form stops nothing.

    def broken(messages, schema):
        raise ValueError("no form")

    runtime, heard = started(Model(form=broken))
    runtime.start(brief(**asked))
    assert ended(heard) and heard[-1]["type"] == FINISHED


def test_an_agent_that_can_search_does_when_asked_in_so_many_words():
    # Both capabilities: asked for the web outright, it searches. It used to answer from memory,
    # the words holding nothing that marks a question whose answer changes.
    both = brief(capabilities=("text", "web"), title="Search the web for reviews of the Uplift V3 desk and sum up the complaints.", description="")
    assert fit(both)["way"] == WEB and fit(both)["fit"] == YES
    assert fit(brief(capabilities=("text", "web"), title="Tighten the introduction"))["way"] == TEXT


def test_an_agent_that_only_searches_is_said_to_be_the_wrong_one_for_text():
    said = fit(brief(capabilities=("web",), title="Tighten the introduction", description=""))
    assert said["fit"] == CAUTION and said["way"] == WEB and said["needs"] == TEXT
    assert "only searches the web" in said["why"] and said["said"].startswith("Searching the web for the task's words")
    # A question about something current, with nothing attached, is its work.
    current = "What is the latest price of the Uplift V3 desk?"
    assert fit(brief(capabilities=("web",), title=current, description=""))["fit"] == YES
    # The same words with a text of the user's to work on are not: the text is the work.
    note = {"name": "Draft", "kind": "note", "where": "The desk costs a lot.", "allowed": True}
    assert fit(brief(capabilities=("web",), title=current, description="", resources=[note]))["fit"] == CAUTION


def test_what_cant_be_started_from_a_task_is_never_said_to_fit():
    for key, why in execution.NOT_YET.items():
        assert fit(brief(capabilities=(key,))) == {"fit": NO, "way": "", "why": why, "line": why, "needs": TEXT, "said": ""}
    assert fit(brief(capabilities=()))["fit"] == NO and "no capabilities" in fit(brief(capabilities=()))["why"]
    assert fit(brief(title="", description=""))["fit"] == NO


def test_what_the_agent_may_not_use_in_this_space_stops_the_task(tmp_path):
    # The Brief only ever asks with access given, but a task can be started from anywhere:
    # the engine's answer is the same one, and it reads nothing the agent was not given.
    note = {"name": "Private notes", "kind": "note", "where": "Not for this agent.", "allowed": False}
    said = fit(brief(resources=[note]))
    assert said["fit"] == NO and "has no access to it in this Space" in said["why"]
    gone = {"name": "Old draft", "kind": "file", "where": str(tmp_path / "gone.txt"), "allowed": True}
    assert fit(brief(resources=[gone]))["fit"] == NO and "there is no file there" in fit(brief(resources=[gone]))["why"]


def test_start_gives_the_same_answer_and_runs_nothing_it_refused(tmp_path):
    model = Model()
    runtime, heard = started(model)
    note = {"name": "Private notes", "kind": "note", "where": "Not for this agent.", "allowed": False}
    for refused in (brief(title="Search the web for reviews of this desk", description=""), brief(resources=[note]),
                    brief(resources=[{"name": "Studies", "kind": "folder", "where": str(tmp_path), "allowed": True}])):
        assert runtime.start(refused) == {"ok": False, "why": fit(refused)["why"]}
    assert heard == [] and model.asked == [] and runtime.runs == {}


def test_a_task_started_under_a_caution_says_so_as_its_first_step():
    runtime, heard = started()
    asked = brief(title="Write a short note about today's news on standing desks.", description="")
    assert runtime.start(asked) == {"ok": True, "way": TEXT}
    assert ended(heard)
    first = [event for event in heard if event["type"] in (STARTED, STEP)][:2]
    assert first[0]["type"] == STARTED and first[1]["text"] == "Working only from what it was given: it can't search the web"
    # A task with nothing to say about starts as it always did.
    runtime, heard = started()
    runtime.start(brief())
    assert ended(heard)
    assert not any("can't search" in event.get("text", "") for event in heard if event["type"] == STEP)


# ------------------------------------------------------------ the app's side


def test_the_window_is_given_the_engines_answer_even_in_a_practice_run():
    bridge = Bridge(SavedWorkspace(None))  # no runtime: the answer needs no model
    asked = [brief(), brief(title="Search the web for reviews of this desk", description=""), "not a brief", None]
    assert bridge.fit(asked) == [fit(asked[0]), fit(asked[1])]
    assert bridge.fit(None) == []


def test_a_place_is_said_to_be_a_folder_a_file_noir_reads_or_neither(tmp_path):
    (tmp_path / "Studies").mkdir()
    (tmp_path / "notes.txt").write_text("Nine of twelve.", encoding="utf-8")
    (tmp_path / "config.unknownkind").write_text("plain words in a file of no known kind", encoding="utf-8")
    (tmp_path / "photo.png").write_bytes(b"\x89PNG\r\n\x1a\n\0\0")
    (tmp_path / "program.bin").write_bytes(b"MZ\0\0\x03\0")
    names = ["Studies", "notes.txt", "config.unknownkind", "photo.png", "program.bin", "gone.txt"]
    told = Bridge(SavedWorkspace(None)).describe([str(tmp_path / name) for name in names] )
    assert [(one["name"], one["kind"], one["ok"]) for one in told] == [
        ("Studies", "folder", True), ("notes.txt", "file", True), ("config.unknownkind", "file", True),
        ("photo.png", "file", False), ("program.bin", "file", False), ("gone.txt", "", False)]
    assert [one["why"] for one in told[3:]] == ["It is a picture, and agents can't read pictures from a task yet.", "It is a kind of file Noir can't read words from.", "It isn't there any more."]
    assert told[1]["path"] == str(tmp_path / "notes.txt") and set(told[1]) == {"path", "name", "kind", "ok", "why"}  # a place, never what is in it
    assert Bridge(SavedWorkspace(None)).describe(None) == []


def test_files_dropped_on_the_window_are_only_shown_to_the_page(tmp_path):
    class Page:
        def __init__(self):
            self.ran = []

        def evaluate_js(self, script):
            self.ran.append(script)

    (tmp_path / "notes.txt").write_text("Nine of twelve.", encoding="utf-8")
    bridge = Bridge(SavedWorkspace(None))
    drop = {"dataTransfer": {"files": [{"name": "notes.txt", "pywebviewFullPath": str(tmp_path / "notes.txt")}, {"name": "no-place.txt"}]}}
    bridge._dropped(drop)  # no window yet: dropped, not an error
    assert bridge.pick_files() == []
    bridge._window = page = Page()
    bridge._dropped(drop)
    bridge._dropped({"dataTransfer": {"files": []}})
    bridge._dropped({})
    assert len(page.ran) == 1 and page.ran[0].startswith("window.noir.brief.dropped([")
    told = json.loads(page.ran[0][len("window.noir.brief.dropped("):-1])
    assert told == [{"path": str(tmp_path / "notes.txt"), "name": "notes.txt", "kind": "file", "ok": True, "why": ""}]


def test_the_window_listens_for_drops_and_does_without_them_on_an_older_library():
    class Hook:
        def __init__(self):
            self.added = []

        def __iadd__(self, handler):
            self.added.append(handler)
            return self

    class Events:
        def __init__(self):
            self.dragenter, self.dragover, self.drop = Hook(), Hook(), Hook()

    class Window:
        def __init__(self):
            self.dom = type("Dom", (), {})()
            self.dom.document = type("Document", (), {})()
            self.dom.document.events = Events()

    window, bridge = Window(), Bridge(SavedWorkspace(None))
    workspace._take_drops(window, bridge)
    events = window.dom.document.events
    assert len(events.drop.added) == 1 and len(events.dragenter.added) == 1 and len(events.dragover.added) == 1
    workspace._take_drops(object(), bridge)  # nothing to listen on: choosing files still works


# ------------------------------------------------------------ the page


def test_the_brief_decides_nothing_the_engine_or_the_store_decides():
    brief_js, giving = script("brief.js"), script("giving.js")
    for name, text in (("brief.js", brief_js), ("giving.js", giving)):
        assert not re.search(r"\.status\s*=[^=]", text) and "heard(" not in text and "innerHTML" not in text, name
        assert "api.start" not in text and "api().start" not in text, name
    # Who fits is asked of the engine; the page holds no rule of its own about capabilities.
    assert "api.fit(" in brief_js and "wants_lookup" not in brief_js and not re.search(r'includes\("(web|documents|text)"\)', brief_js + giving)
    # A task is made, given and started in one place, through the store like any other.
    assert "giving.give(" in brief_js and not re.search(r"store\.(createTask|createResource|grant|attach|assign|startTask)\(", brief_js)
    assert all(f"store.{call}(" in giving for call in ("createTask", "attach", "assign", "grant", "startTask"))
    # Starting and saving are two wishes, said apart.
    assert "Start now" in brief_js and "Save for later" in brief_js


def test_every_way_to_make_a_task_opens_the_brief():
    order = re.findall(r'<script src="(\w+\.js)">', (WEB_DIR / "index.html").read_text(encoding="utf-8"))
    assert order.index("store.js") < order.index("giving.js") < order.index("brief.js") < order.index("pages.js")
    pages = script("pages.js")
    # The one line to give work from is drawn in one place, for a Space and for the operations screen.
    assert "askbar" in script("blocks.js") and "blocks.askBar(" in pages and "blocks.askBar(" in script("ops.js") and "brief.open(" in pages
    for name in ("app.js", "command.js", "blocks.js", "inspector.js", "forms.js"):
        assert "brief.open(" in script(name), name
    # The old form is left only for changing a task that is already there.
    forms = script("forms.js")
    assert "window.noir.brief.open(given)" in forms
    # The engine is handed what was asked, whole, when a task has it.
    store = script("store.js")
    assert "what.brief ? { title: what.brief, description: \"\" }" in store
