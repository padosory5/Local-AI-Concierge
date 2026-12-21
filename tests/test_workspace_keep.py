"""A task started from a skill, and its result kept as a file (the school pilot, step 3), in the
window: the Brief offers the skills the app's side lists and says where a result would be kept,
the engine is handed what the skill asks for, and the review page writes a file only on the
user's own press, after saying the whole place.

The page's own scripts are played with Node by workspace_keep.js on the engine's real events
for a text noted part by part; where Node isn't installed those tests are skipped, and the ones
about the app's side still run."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from concierge import keeping, skills
from concierge.ui.workspace import Bridge
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_read_whole import whole

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_keep.js")
FOLDER = "C:\\Users\\me\\Documents\\Course notes"
LECTURE = "C:\\Users\\me\\Downloads\\Lecture 9 transcript.txt"
NAME = "Lecture 9 transcript - Lecture notes"
PATH = f"{FOLDER}\\{NAME}.md"
BESIDE = [{"name": "Lecture 9 transcript.txt", "kind": "file", "where": LECTURE}]
HEAD = ["Personal Workspace", "Copy"]
TABS = []  # no "Before and after": notes of a long text are not a rewrite of it, so there is nothing to set side by side
SKILL = skills.load(shipped_only=True)[0].told()


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    _, heard = whole()  # the real engine, with a stand-in model, on a text many times its room
    play = tmp_path_factory.mktemp("keep") / "play.json"
    play.write_text(json.dumps({"skills": [SKILL], "events": [{key: value for key, value in event.items() if key != "run"} for event in heard]}), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    return {**json.loads(done.stdout), "told": heard[-1]}


# ------------------------------------------------------------ what is kept, and what the engine is handed

def test_a_task_keeps_the_skill_it_was_started_from_and_the_engine_is_handed_what_it_asks(played):
    data = played["data"]
    kept = {"id": "lecture-notes", "name": "Lecture notes", "reads": "all", "gather": SKILL["gather"], "keeps": "file"}
    assert data["skill"] == kept and data["reopened"]["skill"] == kept
    assert data["sent"] == {"reads": "all", "gather": SKILL["gather"], "title": SKILL["ask"], "keys": ["agent", "before", "gather", "note", "reads", "resources", "run", "task"]}
    assert data["none"] == {**kept, "keeps": ""}  # not keeping a file is the user's choice, and changes nothing else


def test_a_task_with_no_skill_is_made_and_handed_over_exactly_as_it_was(played):
    assert played["data"]["bareSent"] == ["agent", "before", "note", "resources", "run", "task"]
    assert played["data"]["plainTask"] == ["brief", "created", "description", "id", "priority", "space", "status", "title"]


def test_a_version_noted_in_parts_says_so_and_keeps_it_when_the_workspace_is_opened_again(played):
    data = played["data"]
    assert data["parts"] == played["told"]["parts"] > 3 and data["reopened"]["parts"] == data["parts"] and data["status"] == "review"
    assert data["toldText"] == played["told"]["text"]


def test_the_file_is_named_by_what_it_was_made_from_and_holds_the_result_as_it_was_reviewed(played):
    data = played["data"]
    assert data["name"] == NAME and data["beside"] == BESIDE
    assert data["pasted"] == {"name": "Make study notes from this lecture.", "beside": [{"name": "Pasted text", "kind": "note", "where": "Line one.\nLine two."}]}
    text = data["fileText"]
    assert text.startswith(f"# {NAME}\n\n{played['told']['text']}\n\n---\n\n*Written by Writer in Noir on ") and text.endswith(", from Lecture 9 transcript.txt.*\n")
    assert f"was read whole, in {data['parts']} parts." in text  # code's own lines go into the file with the notes


def test_where_a_result_was_kept_is_on_its_version_and_its_folder_joins_the_space_once_with_nobody_given_it(played):
    data = played["data"]
    assert data["spaceKeeps"] == FOLDER and data["reopened"]["spaceKeeps"] == FOLDER
    assert data["reopened"]["kept"] == {"path": f"{FOLDER}\\x.md", "also": [f"{FOLDER}\\Lecture 9 transcript.txt"]}
    assert data["keptIn"] == {"first": {"name": "Course notes", "kind": "folder", "where": FOLDER}, "again": None, "may": []}


# ------------------------------------------------------------ the Brief

def test_the_brief_offers_the_skills_and_a_skill_brings_its_words_and_says_what_it_does(played):
    brief = played["brief"]
    assert brief["offered"] == ["Your own words (on)", "Lecture notes"] and brief["keepBefore"] == []
    chosen = brief["chosen"]
    assert chosen["box"] == SKILL["ask"] and chosen["on"] == ["Your own words", "Lecture notes (on)"]
    assert chosen["about"] == [SKILL["about"] + " What goes with it is read whole: a long text is read a part at a time."]
    assert chosen["keep"] == ["No folder is chosen yet. Choose one now, or when you approve the result.Choose a folderDon’t keep a file"]


def test_keeping_a_file_is_a_choice_in_the_brief_and_nothing_is_written_there(played):
    brief = played["brief"]
    assert brief["notKept"] == {"keep": ["No file will be kept. The result stays in Noir, where it can be read and copied.Keep it as a file"], "keepButtons": ["Keep it as a file"]}
    assert brief["folder"]["keep"] == [f"As a file in {FOLDER}, once you have read the result and pressed Approve and save. Nothing is written before that.ChangeDon’t keep a file"]
    assert brief["folder"]["spaceKeepsYet"] == ""  # chosen in the Brief, it is the Space's only once the task is made
    assert brief["spaceHas"] == brief["folder"]["keep"]  # a Space that has its folder says so at once
    assert brief["cancelled"] == {"tasks": 0, "spaceKeeps": "", "closed": True}
    assert brief["savedNoFile"] == {"keeps": "", "spaceKeeps": ""}  # "Don't keep a file" is kept with the task, and the Space is given no folder


def test_the_users_own_words_are_never_replaced_by_a_skills(played):
    brief = played["brief"]
    assert brief["own"] == {"box": "", "keep": []}  # a skill's untouched words go with it
    assert brief["ownKept"] == {"box": "Notes on lecture 9, but only the parts about pumps.", "keep": 1}
    saved = brief["saved"]
    assert saved["brief"] == "Notes on lecture 9, but only the parts about pumps." and saved["skill"]["id"] == "lecture-notes" and saved["skill"]["keeps"] == "file"
    assert saved["spaceKeeps"] == FOLDER and saved["started"] == 0 and saved["closed"] is True


def test_with_no_skills_to_offer_the_brief_is_as_it_was(played):
    assert played["brief"]["bare"] == {"row": 0, "keep": 0}


# ------------------------------------------------------------ the review page

def test_with_no_folder_the_save_is_off_and_says_why_and_plain_approval_is_there(played):
    review = played["review"]
    assert review["noFolder"] == {"buttons": HEAD + ["Send back", "Approve without saving", "Approve and save (off)", "Choose a folder"] + TABS, "off": "Choose a folder first.",
                                  "line": ["No folder is chosen for what Personal Workspace keeps as files.Choose a folder"], "asked": 0, "wrote": 0}
    assert review["pressedOff"] == "off"


def test_the_whole_place_is_said_before_the_press_and_nothing_is_written_until_it(played):
    chosen = played["review"]["chosen"]
    assert chosen["buttons"] == HEAD + ["Send back", "Approve without saving", "Approve and save", "Change the folder", "Only the result"] + TABS
    assert chosen["line"] == [f"Approve and save writes {PATH}, and Lecture 9 transcript.txt beside it. Nothing is written until you press it.Change the folderOnly the result"]
    assert chosen["spaceKeeps"] == FOLDER and chosen["where"] == [{"folder": FOLDER, "name": NAME}] and chosen["wrote"] == 0
    assert chosen["stands"] == {"task": "review", "version": "review", "kept": None}
    assert played["review"]["askedOnce"] == 1  # the page drawn again asks the app's side nothing more


def test_approve_and_save_writes_once_then_approves_and_says_where(played):
    saved = played["review"]["saved"]
    assert saved["asked"] == 1 and (saved["folder"], saved["name"], saved["beside"]) == (FOLDER, NAME, BESIDE) and saved["text"] == played["data"]["fileText"]
    assert saved["stands"] == {"task": "completed", "version": "approved", "kept": {"path": PATH, "also": [f"{FOLDER}\\Lecture 9 transcript.txt"]}}
    assert saved["toast"] == f"Approved and saved as {PATH}. Course notes is now among this Space’s resources."
    assert saved["buttons"] == HEAD + ["Open it", "Ask about it"] + TABS and saved["line"] == [f"Kept as {PATH}Open itAsk about it"] and saved["resources"] == ["Course notes"]
    assert played["review"]["opened"] == [PATH]


def test_ask_about_it_asks_before_it_gives_the_kept_folder_and_a_no_gives_nothing(played):
    asked = played["review"]["askAbout"]
    assert asked["no"]["asked"] == ["Ask about it?"] and asked["no"]["reads"] == 0 and not any(one.startswith("space/") for one in asked["no"]["went"])
    assert asked["yes"]["asked"] == 2 and asked["yes"]["reads"] == 1 and asked["yes"]["went"][0].startswith("space/")


def test_a_save_that_is_refused_approves_nothing_and_says_the_app_sides_own_sentence(played):
    refused = played["review"]["refused"]
    assert refused["stands"] == {"task": "review", "version": "review", "kept": None}
    assert refused["toast"] == f"It couldn't be written in {FOLDER}. Check that the folder can be written to, or choose another."
    assert "Approve and save" in refused["buttons"] and "Approve without saving" in refused["buttons"]
    gone = played["review"]["gone"]
    assert gone["line"] == [f"{FOLDER} isn't there any more. Choose another folder.Change the folderOnly the result"] and "Approve and save (off)" in gone["buttons"]
    assert (gone["pressed"], gone["wrote"], gone["stands"]) == ("off", 0, {"task": "review", "version": "review", "kept": None})


def test_approving_without_saving_writes_nothing_and_it_can_still_be_kept_afterwards(played):
    review = played["review"]
    assert review["without"]["stands"] == {"task": "completed", "version": "approved", "kept": None} and review["without"]["wrote"] == 0
    assert review["without"]["buttons"] == HEAD + ["Save as a file", "Change the folder", "Only the result"] + TABS
    assert review["without"]["line"] == [f"Save as a file writes {PATH}, and Lecture 9 transcript.txt beside it. Nothing is written until you press it.Change the folderOnly the result"]
    assert review["aloneLine"] == [f"Save as a file writes {PATH}. Nothing is written until you press it.Change the folderPut what it was made from beside it"]
    later = review["savedLater"]
    assert later["stands"] == {"task": "completed", "version": "approved", "kept": {"path": PATH, "also": []}} and later["beside"] == []
    assert later["toast"] == f"Saved as {PATH}. Course notes is now among this Space’s resources." and later["buttons"] == HEAD + ["Open it", "Ask about it"] + TABS


def test_send_back_of_notes_made_in_parts_says_every_part_is_read_again(played):
    assert played["review"]["sendBack"] == ["CancelSend backWriter reads all of it again, part by part, with your note; this version is not sent with it. This version is kept."]
    earlier = played["review"]["earlier"]
    assert earlier["note"] == "Shorter, please." and "reads" in earlier["sent"] and "gather" in earlier["sent"]  # the send-back asks for all of it again
    # The version that was sent back, read again by its id: kept to read, with no file offered and nothing to decide.
    assert earlier["line"] == [] and not {"Approve and save", "Save as a file", "Approve without saving", "Approve"} & set(earlier["buttons"])


def test_a_task_that_keeps_no_file_has_the_review_page_it_always_had(played):
    plain = HEAD + ["Send back", "Approve"] + TABS
    review = played["review"]
    assert review["notKept"] == {"buttons": plain, "line": [], "asked": 0}
    assert review["plain"] == {"buttons": plain, "line": [], "asked": 0} and review["plainApproved"] == {"task": "completed", "version": "approved", "kept": None}
    assert review["bare"] == {"buttons": plain, "line": []}  # a window whose side can't keep a file offers none


# ------------------------------------------------------------ the app's side

def test_the_window_lists_the_skills_and_a_practice_run_reads_none_of_the_users(tmp_path, monkeypatch):
    monkeypatch.setattr(skills, "skills_dir", lambda: tmp_path / "skills")
    mine = tmp_path / "skills" / "my-own"
    mine.mkdir(parents=True)
    (mine / "SKILL.md").write_text("---\nname: my-own\ndescription: Mine.\n---\nDo it my way.\n", encoding="utf-8")
    real = Bridge(SavedWorkspace(tmp_path / "workspace.json")).skills()
    assert [one["id"] for one in real["skills"]] == ["lecture-notes", "what-it-asks", "my-own"] and real["where"] == str(tmp_path / "skills")
    practice = Bridge(SavedWorkspace(None)).skills()
    assert [one["id"] for one in practice["skills"]] == ["lecture-notes", "what-it-asks"] and practice["where"] == ""


def test_the_window_keeps_a_result_only_where_it_is_told_and_a_practice_run_writes_nothing(tmp_path):
    folder = tmp_path / "notes"
    folder.mkdir()
    bridge = Bridge(SavedWorkspace(tmp_path / "workspace.json"))
    assert bridge.keep_where({"folder": str(folder), "name": NAME}) == {"ok": True, "path": str(folder / f"{NAME}.md"), "folder": str(folder)}
    assert list(folder.iterdir()) == []
    told = bridge.keep_result({"folder": str(folder), "name": NAME, "text": "# Notes\n\n- One.", "beside": [{"name": "Pasted text", "kind": "note", "where": "What was pasted."}]})
    assert told["ok"] and sorted(path.name for path in folder.iterdir()) == [f"{NAME} - Pasted text.txt", f"{NAME}.md"]
    assert (folder / f"{NAME}.md").read_text(encoding="utf-8") == "# Notes\n\n- One.\n"
    for wrong in (None, "text", {}, {"folder": str(folder), "name": NAME, "text": "x", "beside": "not a list"}):
        answer = bridge.keep_result(wrong)
        assert answer["ok"] is (wrong is not None and isinstance(wrong, dict) and bool(wrong)), answer
    practice = Bridge(SavedWorkspace(None))
    before = sorted(path.name for path in folder.iterdir())
    assert practice.keep_where({"folder": str(folder), "name": "x"}) == {"ok": False, "why": keeping.PRACTICE}
    assert practice.keep_result({"folder": str(folder), "name": "x", "text": "words"}) == {"ok": False, "why": keeping.PRACTICE}
    assert sorted(path.name for path in folder.iterdir()) == before


def test_the_page_draws_the_words_of_a_text_being_noted_as_it_draws_an_answer_being_written():
    from concierge import execution
    from concierge.ui import workspace

    ops = (workspace.PAGES / "ops.js").read_text(encoding="utf-8")
    assert f'const WRITES = ["write", "{execution.PARTS}"];' in ops and ops.count("WRITES.includes(node.key)") == 2
