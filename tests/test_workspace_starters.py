"""Starter agents and the introduction: a new workspace is given them once, a workspace
that was there before is left alone, the introduction follows real tasks and can be
skipped, and every first task is one the engine can really do, under its own rules.

The page's data scripts (store.js and starter.js) are played with Node by
workspace_starters.js; where Node isn't installed those tests are skipped, and the ones
about this side still run."""

import json
import shutil
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from concierge import execution, research
from concierge.execution import APPROVAL, FINISHED, STEP
from concierge.ui import workspace
from concierge.ui.workspace import SAMPLES, Bridge
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_execution import Model, Web, ended, filling, kinds, page, row, started, until

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_starters.js")
STARTERS = ["Writer", "Research Analyst", "Web Scout"]
FIRST_TASKS = ["Tighten this introduction while keeping my original tone.", "Find the key findings from these two documents.",
               "Find three recent reviews of standing desks."]


@pytest.fixture(scope="module")
def played():
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    done = subprocess.run([NODE, str(PLAY), str(SAMPLES)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def names(picture, kind="agents"):
    return [one["name"] for one in picture[kind]]


# ------------------------------------------------------------ what comes with the app


def test_the_sample_documents_come_with_the_app_and_say_they_are_made_up(tmp_path):
    studies = sorted((SAMPLES / "studies").glob("*.txt"))
    assert [one.name for one in studies] == ["study-a.txt", "study-b.txt"]
    for one in studies:
        assert "made-up" in one.read_text(encoding="utf-8").splitlines()[1].lower()  # sample content says that it is
    assert Bridge(SavedWorkspace(tmp_path / "workspace.json")).samples() == str(SAMPLES)
    assert workspace.missing() == []  # the page isn't whole without them


def test_the_page_loads_the_starters_before_anything_that_draws_them():
    page = (workspace.PAGES / "index.html").read_text(encoding="utf-8")
    order = [page.index(f'src="{name}.js"') for name in ("store", "starter", "kit", "inspector", "guide", "pages", "app")]
    assert order == sorted(order) and "sample.js" not in page


# ------------------------------------------------------------ provisioning


def test_a_new_workspace_is_given_one_space_three_agents_and_a_real_task_for_each(played):
    new = played["fresh"]
    assert [(one["name"], one["home"], one["members"]) for one in new["spaces"]] == [("Personal Workspace", True, STARTERS)]
    assert new["spaces"][0]["description"] == "Your personal space to organize agents, manage tasks, and explore what Noir can do."
    assert names(new) == STARTERS
    assert [(one["starter"], one["template"], one["capabilities"]) for one in new["agents"]] == [
        ("writer", "writer", ["text"]), ("analyst", "analyst", ["documents"]), ("scout", "scout", ["web"])]
    # Each has a face of its own that is kept with it, and none is the same as another's.
    looks = [(one["look"]["style"], one["look"]["hair"]) for one in new["agents"]]
    assert len(set(looks)) == 3 and len({style for style, _ in looks}) == 3
    assert [(one["title"], one["status"], one["who"]) for one in new["tasks"]] == list(zip(FIRST_TASKS, ["assigned"] * 3, STARTERS))
    # Nothing has run: a starter is idle until its task is started by the user.
    assert new["runs"] == 0 and new["outputs"] == 0 and {one["status"] for one in new["agents"]} == {"idle"}
    # What goes with a task is marked as a sample, and only its own agent may use it.
    assert [(one["name"], one["kind"], one["sample"], one["may"]) for one in new["resources"]] == [
        ("Sample introduction", "note", True, ["Writer"]), ("Sample studies", "folder", True, ["Research Analyst"])]
    assert Path(new["resources"][1]["where"]) == SAMPLES / "studies"
    assert new["events"] == ["Set up your Personal Workspace with three starter agents"]  # one line, not thirty
    assert new["starter"]["keys"] == played["order"] == ["writer", "analyst", "scout"]
    # They are real, saved records like any other.
    kept = played["freshSaved"]
    assert [one["name"] for one in kept["agents"]] == STARTERS and len(kept["tasks"]) == 3 and kept["starter"] and kept["intro"]["step"] == 0
    assert played["welcome"][0] == "Welcome to Noir. Your AI workspace is ready." and played["welcome"][2] == "Let's start with your first agent."


def test_opening_it_again_makes_nothing_more(played):
    first, again = played["fresh"], played["again"]
    for kind in ("spaces", "agents", "tasks", "resources"):
        assert [one["id"] for one in again[kind]] == [one["id"] for one in first[kind]]
    assert again["events"] == first["events"]
    # Asked outright a second time, provisioning still does nothing, and nothing is "missing".
    assert played["provisionedAgain"] is False and played["addedWhenNoneMissing"] == 0
    assert names(played["afterAskingAgain"]) == STARTERS and len(played["afterAskingAgain"]["tasks"]) == 3


def test_a_starter_that_was_deleted_or_changed_stays_so_until_it_is_asked_for(played):
    gone = played["removed"]
    assert names(gone) == ["Research Analyst", "Finder"] and gone["missing"] == ["writer"]  # deleted stays deleted, renamed stays renamed
    assert played["added"] == 1
    after = played["afterAdding"]
    assert names(after) == ["Research Analyst", "Finder", "Writer"]
    finder = next(one for one in after["agents"] if one["name"] == "Finder")
    assert finder["role"] == "Mine now." and finder["execution"] == "ask" and finder["starter"] == "scout"  # what the user changed is not put back
    assert len(after["spaces"]) == 1
    assert played["addedAgain"] == 0 and names(played["afterAddingAgain"]) == names(after)
    assert [one["title"] for one in played["afterAddingAgain"]["tasks"]] == [one["title"] for one in after["tasks"]]


def test_a_workspace_from_before_is_left_exactly_as_it_is(played):
    old = played["existing"]
    assert names(old) == ["Helper"] and names(old, "spaces") == ["Mine"] and [one["title"] for one in old["tasks"]] == ["A task of mine"]
    assert old["starter"] is None and old["intro"] is None and old["step"] == "" and old["events"] == []
    kept = played["existingSaved"]
    assert [one["id"] for one in kept["agents"]] == ["a1"] and [one["id"] for one in kept["spaces"]] == ["s1"] and kept["starter"] is None
    assert kept["agents"][0]["capabilities"] == ["text", "sort_files"]  # one that can't be used for a task yet is kept, not dropped
    empty = played["empty"]
    assert empty["agents"] == [] and empty["spaces"] == [] and empty["starter"] is None  # saved empty is the user's too
    # Only when the user takes the offer are they added, beside what is theirs.
    assert played["existingAdded"] == 3
    after = played["existingAfter"]
    assert names(after) == ["Helper", *STARTERS] and names(after, "spaces") == ["Mine", "Personal Workspace"] and after["step"] == "writer"
    assert next(one for one in after["spaces"] if one["name"] == "Mine")["members"] == ["Helper"]


def test_deleting_everything_does_not_bring_the_starters_back(played):
    wiped = played["wiped"]
    assert wiped["agents"] == [] and wiped["spaces"] == [] and wiped["intro"] is None
    assert wiped["starter"]["keys"] == ["writer", "analyst", "scout"]  # it was given them once, and that is remembered


# ------------------------------------------------------------ the introduction


def test_the_introduction_follows_the_real_task_and_never_runs_ahead_of_it(played):
    steps = played["intro"]
    assert steps["start"]["step"] == "writer" and steps["start"]["writer"] == "ready"
    # Pressing Run hands the task to the engine; the step says running only then, and done only when the engine said Finished.
    assert steps["handedOver"]["writer"] == "running" and steps["working"]["writer"] == "running"
    assert steps["finished"]["writer"] == "done" and steps["finished"]["step"] == "writer"  # it waits for the user to go on
    assert steps["result"] == "Are standing desks worth the hype?"
    assert steps["next"]["step"] == "analyst" and steps["next"]["intro"]["done"] == ["writer"]
    # A step can be skipped: its agent and task stay, untouched.
    assert steps["skipped"]["step"] == "scout" and steps["skipped"]["intro"]["skipped"] == ["analyst"] and steps["skipped"]["analyst"] == "ready"
    # A web search waits for the user's yes; a no leaves the task as it was, and going on counts it as skipped.
    assert steps["asking"]["scout"] == "asking" and played["introAnswers"] == [False]
    assert steps["answered"]["scout"] == "running"  # the question is answered: it is not asked twice while the engine winds the run up
    assert steps["saidNo"]["scout"] == "ready"
    assert steps["end"]["step"] == "" and steps["end"]["intro"]["finished"] is True
    assert steps["end"]["intro"]["done"] == ["writer"] and steps["end"]["intro"]["skipped"] == ["analyst", "scout"]
    after = played["introAfter"]
    assert names(after) == STARTERS and [one["status"] for one in after["tasks"]] == ["review", "assigned", "assigned"] and after["outputs"] == 1


def test_once_finished_it_stays_away_and_comes_back_only_when_asked(played):
    assert played["introReopened"] == {"step": "", "intro": {"step": 3, "done": ["writer"], "skipped": ["analyst", "scout"], "finished": True, "closed": True}, "agents": 3}
    again = played["introRestarted"]  # "Show the introduction again": nothing new is made
    assert again == {"step": "writer", "agents": 3, "tasks": 3, "spaces": 1, "writer": "done", "analyst": "ready"}


def test_the_whole_introduction_can_be_skipped_and_everything_is_still_there(played):
    left = played["left"]
    assert left["step"] == "" and left["intro"]["finished"] is True and left["intro"]["left"] is True
    assert left["agents"] == 3 and left["tasks"] == ["assigned"] * 3  # nothing was run by skipping
    assert played["leftReopened"]["step"] == "" and played["leftReopened"]["agents"] == 3


def test_a_step_whose_agent_task_or_sample_is_gone_says_so_and_puts_it_back_only_when_asked(played):
    gone = played["gone"]
    assert {key: one["state"] for key, one in gone.items()} == {"writer": "gone", "analyst": "gone", "scout": "gone"}
    assert "removed" in gone["writer"]["why"] and "no longer in this workspace" in gone["analyst"]["why"] and "first task" in gone["scout"]["why"]
    back = played["putBack"]
    assert back["states"] == {"writer": "ready", "analyst": "ready", "scout": "ready"}
    assert sorted(names(back)) == sorted(STARTERS) and len(back["spaces"]) == 1
    assert sorted((one["name"], tuple(one["may"])) for one in back["resources"]) == [("Sample introduction", ("Writer",)), ("Sample studies", ("Research Analyst",))]


# ------------------------------------------------------------ real work, under the engine's own rules


def test_only_what_a_task_can_be_started_with_is_offered(played):
    works = {key for key, yes in played["capabilities"].items() if yes}
    assert works == {execution.TEXT, execution.DOCUMENTS, execution.WEB}
    assert set(played["capabilities"]) - works == set(execution.NOT_YET)  # the page's list and the engine's are one list
    for template in played["templates"].values():
        assert set(template["capabilities"]) <= works and template["suggests"]
    assert [played["templates"][key]["name"] for key in played["order"]] == STARTERS
    # A starter with nothing to do suggests something it has not been given yet, never its first task again.
    assert [one["suggestion"] for one in played["fresh"]["agents"]] == [played["templates"][key]["suggests"][1] for key in played["order"]]


def test_each_first_task_is_one_the_engine_takes_as_it_is(played):
    runtime, _ = started()
    ways = {key: runtime.way(brief) for key, brief in played["briefs"].items()}
    assert ways == {"writer": (execution.TEXT, ""), "analyst": (execution.DOCUMENTS, ""), "scout": (execution.WEB, "")}
    for key, brief in played["briefs"].items():
        assert execution._unreadable(brief, ways[key][0]) == "", key  # everything that goes with it is there and may be used
    assert [one["allowed"] for one in played["briefs"]["writer"]["resources"]] == [True]
    assert "standing desks" in played["briefs"]["writer"]["resources"][0]["where"]


def test_writers_first_task_is_done_from_the_sample_text_it_was_given(played):
    model = Model(pieces=("Are standing desks worth the hype?",))
    runtime, heard = started(model)
    assert runtime.start(played["briefs"]["writer"]) == {"ok": True, "way": "text"}
    assert ended(heard) and APPROVAL not in kinds(heard)  # it works on its own: text never leaves the computer
    assert heard[-1]["type"] == FINISHED and heard[-1]["text"] == "Are standing desks worth the hype?"
    assert "Have you ever stopped to wonder" in model.asked[0][1]["content"] and "TASK: Tighten this introduction" in model.asked[0][1]["content"]


def test_research_analysts_first_task_reads_both_sample_studies_and_names_them(played):
    model = Model(form={"answer": "A: 64 minutes less sitting a day. B: 38 minutes less.", "used": [1, 2]})
    runtime, heard = started(model)
    assert runtime.start(played["briefs"]["analyst"]) == {"ok": True, "way": "documents"}
    assert ended(heard)
    steps = [event["text"] for event in heard if event["type"] == STEP]
    assert steps[0] == "Reading the 2 files in Sample studies" and "study-a.txt" in steps[1] and "study-b.txt" in steps[1]
    assert heard[-1]["type"] == FINISHED and sorted(source["path"] for source in heard[-1]["sources"]) == ["Sample studies: study-a.txt", "Sample studies: study-b.txt"]
    read = model.forms[0][0][0]["content"]
    assert "64 minutes" in read and "38 minutes" in read


def test_web_scouts_first_task_searches_nothing_until_the_user_says_yes(played):
    web = Web(rows=[row(1)], pages={row(1)["href"]: page(1, "One review found the desks help a little.")})
    # Even with web lookups already allowed in Noir, this agent asks: it is set to check first.
    model = Model(pieces=("- One review found the desks help a little.",), form=filling())
    runtime, heard = started(model, web=web, web_allowed=lambda: True)
    brief = played["briefs"]["scout"]
    assert brief["agent"]["execution"] == "unsure" and runtime.start(brief) == {"ok": True, "way": "web"}
    assert until(lambda: kinds(heard) == [APPROVAL])
    time.sleep(0.05)
    assert web.searched == web.opened == [] and model.forms == []
    runtime.answer(brief["run"], True)
    assert ended(heard) and web.searched == ["standing desk reviews"] and web.opened == [row(1)["href"]]
    # The first words the model is asked about are the task's own, to make a search of.
    assert model.forms[0][0][1]["content"].startswith("Find three recent reviews of standing desks.")
    only = heard[-1]["sources"][0]
    assert (only["path"], only["quote"], only["read"]) == ("https://example1.org/desks", "Standing desk review 1", True)


def test_a_folder_of_the_users_own_takes_the_samples_place_and_is_not_called_a_sample(played):
    assert played["ownFolderTaken"] is True
    assert played["ownFolder"]["brief"]["resources"] == [{"name": "Papers", "kind": "folder", "where": "C:\\Users\\me\\Papers", "allowed": True}]
    mine = next(one for one in played["ownFolder"]["resources"] if one["name"] == "Papers")
    assert mine["sample"] is False and mine["may"] == ["Research Analyst"]
