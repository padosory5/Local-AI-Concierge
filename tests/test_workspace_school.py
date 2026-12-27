"""Step 4 of the school pilot in the window: a Space for each course a connected place names, "Start
on it" on a thing that is due, questions asked of a Space's documents, skills made and changed in the
app, and a Space tied to a course in Edit Space.

The page's own scripts are played with Node by workspace_school.js on a listing the engine's own
practice Connections made, the skills as the app lists them, and the engine's real events for a
documents answer and for a failure; where Node isn't installed those tests are skipped."""

import json
import re
import shutil
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from concierge import skills
from concierge.connections import Connections
from concierge.execution import FAILED
from tests.test_r1_ends import Breaks, broken, lease
from tests.test_sendback import documents_way

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_school.js")
WEB = Path(__file__).parent.parent / "concierge" / "ui" / "workspace" / "web"
FOLDER = "C:\\Users\\me\\Documents\\BIO 201"
ASKS = next(one for one in skills.load(shipped_only=True) if one.starts == "due")


def strip(events):
    return [{key: value for key, value in event.items() if key != "run"} for event in events]


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    root = tmp_path_factory.mktemp("school")
    (root / "a").mkdir()
    (root / "b").mkdir()
    practice = Connections(practice=True)
    listing = practice.connect("canvas", "token", {"address": "canvas.school.test", "token": "made-up"})["listing"]
    # A list pasted for a course, due a few weeks from today: a fixed date was listed until it was two weeks gone, and the test failed after.
    soon = datetime.now().astimezone() + timedelta(days=18)
    together = practice.paste("gradescope", "BIO 201", f"Problem set 5\t{soon:%b} {soon.day} at 5:00PM", "canvas", keep=True)["listing"]
    pasted = next(one for one in together["due"]["items"] if one["source"] == "gradescope")
    # The same course pasted first, joined to nobody and written another way, as a student might before connecting the calendar.
    first = Connections(practice=True)
    near = datetime.now().astimezone() + timedelta(days=3)  # in the next seven days, so its row is drawn and not folded
    # And one due before anything the calendar lists for the course, so the pasted list's spelling is the first one met.
    early = datetime.now().astimezone() - timedelta(days=10)
    first.paste("gradescope", "bio  201", f"Problem set 5\t{near:%b} {near.day} at 5:00PM\nProblem set 4\t{early:%b} {early.day} at 5:00PM", keep=True)
    apart = first.connect("canvas", "token", {"address": "canvas.school.test", "token": "made-up"})["listing"]
    # A list joined to the calendar's course, and the calendar then disconnected.
    joined = Connections(practice=True)
    joined.connect("canvas", "token", {"address": "canvas.school.test", "token": "made-up"})
    joined.paste("gradescope", "BIO 201", f"Problem set 5\t{near:%b} {near.day} at 5:00PM", "canvas", keep=True)
    gone = joined.disconnect("canvas")
    _, answered, _ = documents_way(root / "a")  # the real engine, with a stand-in model, answering from a folder
    _, failed = lease(root / "b", Breaks(lambda schema: True, broken("{")), FAILED)
    play = root / "play.json"
    play.write_text(json.dumps({"listing": listing, "pasted": pasted, "together": together, "apart": apart, "gone": gone, "skills": skills.listing(shipped_only=True)["skills"], "answered": strip(answered), "failed": strip(failed)}), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    for name, part in out.items():
        assert "error" not in part, f"{name}: {part.get('error')}"
    return {**out, "answered": answered, "listing": listing}


# ---------------------------------------------------------------- a Space for each course


def test_the_courses_are_the_ones_the_place_names_and_none_is_made_until_asked(played):
    made = played["courseSpaces"]
    assert made["asked"] == 1 and made["spacesBefore"] == 1  # what is connected is asked once; nothing is made by itself
    assert made["listed"] == [{"name": name, "from": "Canvas", "space": False} for name in ("BIO 201", "ENGL 110", "MATH 240")]
    assert made["line"] == "3 courses have no Space yet.Make a Space for each course" and made["lineButtons"] == ["Make a Space for each course"]


def test_the_sheet_says_who_goes_in_and_what_they_may_read_and_makes_only_what_is_ticked(played):
    made = played["courseSpaces"]
    assert made["title"] == "A Space for each course" and made["rows"] == ["BIO 201", "ENGL 110", "MATH 240"] and made["crew"] == ["Writer", "Research Analyst"]
    assert made["body"][2] == "Each Space gets Writer and Research Analyst. Research Analyst may read the course's folder there, and nowhere else."
    assert made["folderShown"] == f"BIO 201{FOLDER}ChangeNo folder" and made["offRow"] == ["Choose a folder (off)"]
    assert made["toast"] == "Made 2 Spaces." and made["missingAfter"] == ["MATH 240"] and made["lineAfter"] == "MATH 240 has no Space yet.Make a Space for each course"
    bio, engl = made["made"]
    assert bio == {"name": "BIO 201", "course": {"source": "canvas", "name": "BIO 201"}, "keeps": FOLDER, "members": ["Writer", "Research Analyst"],
                   "resources": [{"name": "BIO 201", "kind": "folder", "where": FOLDER, "may": ["Research Analyst"]}], "tasks": 0}
    assert engl["resources"] == [] and engl["keeps"] == "" and engl["members"] == ["Writer", "Research Analyst"]  # no folder chosen: nothing to read
    assert made["reopened"] == [{key: one[key] for key in ("name", "course", "keeps")} for one in made["made"]]


def test_a_course_space_shows_what_is_due_in_it_and_home_leads_there(played):
    made = played["courseSpaces"]
    panel = made["coursePanel"]
    # A row's name with what sort of thing it is, and where it stands as a cell of its own (a column, in a wide window).
    assert panel["head"] == "Due in BIO 201" and panel["rows"] == ["Lab report 3", "Quiz 6"] and panel["stands"] == ["Missing", "Not handed in"]
    assert not any("BIO 201" in sub for sub in panel["subs"])  # in its own Space the course is not said again
    assert [label for label in panel["buttons"] if label] == ["Start on it", "Open", "Ignore"] * 2
    assert made["homeRow"] == ["BIO 201", "Start on it", "Open", "Ignore"] and made["went"][-1].startswith("space/") and made["noPanel"] is True


# ---------------------------------------------------------------- Start on it


def test_start_on_it_is_offered_only_on_what_is_still_to_do(played):
    rows = played["courseSpaces"]["homeRows"]
    states = {one["title"]: one["state"] for one in played["listing"]["due"]["items"]}
    settled = [row for row in rows if any(row["text"].startswith(title) and state in ("handed_in", "excused", "done") for title, state in states.items())]
    assert settled and all("Start on it" not in row["buttons"] for row in settled)
    assert any("Start on it" in row["buttons"] for row in rows)


def test_a_course_is_one_course_whichever_place_lists_it_and_a_space_tied_to_the_very_place_comes_first(played):
    # Step 4 held the opposite. A course whose list was pasted first had its Space tied to the pasted place, and once the calendar
    # listed the same things too, they left that Space and the course was offered for a second one (the second review of step 5).
    assert played["courseSpaces"]["otherPlace"] == {"canvas": True, "own": True, "other": None, "both": {"canvas": True, "elsewhere": True}}


def test_start_on_it_takes_the_users_own_skill_made_for_it_over_noirs(played):
    own = played["startOn"]["ownSkill"]
    assert own["on"] == ["My assignment steps (on)"] and own["text"].startswith("My own way of setting out an assignment.\n\nLab report 3, for BIO 201. Due ")


def test_start_on_it_opens_in_the_courses_space_with_the_skill_for_it_and_the_thing_written_in(played):
    went = played["startOn"]
    # The practice Canvas is made from today's clock, so the weekday is worked out from its own date: written in, it held only on Sundays.
    lab = next(one for one in played["listing"]["due"]["items"] if one["title"] == "Lab report 3")
    at = datetime.fromisoformat(lab["due"].replace("Z", "+00:00")).astimezone()
    written = f"Lab report 3, for BIO 201. Due {('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')[at.weekday()]} {at:%H:%M}, which has passed."
    assert went["space"] is True and went["skill"] == [f"{ASKS.name} (on)"] and went["text"] == f"{ASKS.ask}\n\n{written}"
    assert went["ownWords"] == written and went["backToSkill"] is True  # the person's choice of skill moves only the skill's words


def test_its_instructions_are_fetched_once_on_that_press_and_go_with_it_as_any_file(played):
    went = played["startOn"]
    assert went["fetched"] == [["canvas", "1/assignments/1"]]
    assert went["materials"] == ["Lab report 3 instructionsInstructions from Canvas · 40 words. Read just now and kept on this computer. It will be added to this Space."]
    assert went["start"] == "pressed" and went["sent"]["agent"] == "Writer" and went["sent"]["resources"] == [{"name": "Lab report 3 instructions", "kind": "file", "allowed": True}]
    assert went["sent"]["keys"] == ["agent", "before", "course", "note", "resources", "run", "task", "thing"]  # which course it is for goes along, and a skill that reads nothing whole asks nothing more
    assert went["taskSkill"] == {"id": ASKS.id, "name": ASKS.name, "reads": "", "gather": [], "keeps": ""}


def test_a_thing_with_no_instructions_to_fetch_or_refused_says_so_and_adds_nothing(played):
    went = played["startOn"]
    assert went["noRef"] == {"fetched": 0, "lines": ["Canvas gave only its title and when it is due. Paste its instructions, or add them as a file."]}
    assert went["homeSpace"] is True  # a course with no Space: Home's
    # A list pasted for a course Canvas names is that course, not a second one.
    assert went["together"] == [["canvas", "BIO 201"], ["canvas", "ENGL 110"], ["canvas", "MATH 240"]]
    # A thing from a pasted list: nothing to fetch, nothing asked of anyone, and where its instructions are; in the course's own Space.
    assert went["pasted"] == {"fetched": 0, "space": True, "lines": ["Its instructions are in Gradescope: Noir has only its title and when it is due, from the list you pasted. "
                                                                     "Paste them here, or add them as a file."]}
    assert went["refused"] == {"lines": ["Its instructions weren't read. Canvas has no such assignment, quiz or discussion any more, or this token may not read it."], "materials": 0}


# ---------------------------------------------------------------- asking a Space's documents


def test_a_question_goes_to_the_agent_that_may_read_the_folder_with_that_folder_only(played):
    asked = played["asking"]
    assert asked["askers"] == [{"agent": "Research Analyst", "folders": ["BIO 201"]}] and asked["head"] == "Ask BIO 201" and asked["placeholder"] == "Ask about BIO 201"
    assert asked["empty"] == {"briefs": 0, "tasks": 3} and asked["emptySays"] == []  # an empty question asks nothing, makes nothing and says nothing
    assert asked["sent"] == {"agent": "Research Analyst", "task": {"title": "What does the lab report need?", "description": ""},
                             "resources": [{"name": "BIO 201", "kind": "folder", "where": FOLDER, "allowed": True}]}
    assert asked["question"] == {"status": "running", "title": "What does the lab report need?", "inTasks": 0, "statsSame": True, "attention": 0}
    assert "Stop" in asked["working"]


def test_an_answer_is_kept_under_the_box_with_its_sentence_and_file_and_nothing_to_approve(played):
    asked = played["asking"]
    told = played["answered"][-1]
    answered = asked["answered"]
    # The answer as told, as a review shows it: code's lines first (a file it could not read), then the model's own words.
    assert len(answered["prose"]) == 1 and answered["prose"][0].endswith(told["answer"]) and "scan.png" in answered["prose"][0] and told["answer"]
    assert answered["sources"] == ["“The lease ends on 31 August 2027.”Papers: lease.txtOpen"]
    assert answered["versions"] == ["answer"] and answered["inReview"] is False and answered["outputs"] == 0 and answered["stats"] is True
    assert answered["status"] == "assigned" and answered["run"] == "done"  # not completed: that is approving's word
    assert asked["opened"] == [told["sources"][0]["open"]]


def test_a_question_that_failed_says_why_in_the_engines_words_and_can_be_asked_again(played):
    asked = played["asking"]
    assert asked["againStarted"] is True and asked["failed"]["bad"] and "came back broken" in asked["failed"]["bad"][0]
    assert asked["failed"]["buttons"][-1] == "Ask again" and asked["askedAgain"] == 1


def test_a_question_is_none_of_its_agents_tasks_its_current_one_or_its_failure(played):
    # Found by the real window (20 Dec 2026): after one question the side list said "2 tasks not started"
    # and the agent's block showed the question as its task. What became of a question is said under its box.
    asked = played["asking"]
    for says in (asked["agentAnswered"], asked["agentFailed"]):
        assert "What does the lab report need?" not in says["tasks"] and says["current"] == "" and says["status"] == "idle"
    assert asked["attentionFailed"] == 0  # its failure is said under the box, not as something to attend to


def test_where_nobody_may_read_documents_there_is_no_box_and_nothing_is_left_behind(played):
    asked = played["asking"]
    assert asked["noAsker"] is True and asked["refusedLeft"] == 0
    assert asked["noFolder"] == {"panel": True, "ask": "Nobody here can answer from documents yet. Give an agent that reads folders a folder of this Space first.", "left": 0}
    assert asked["twice"] == {"asked": 1, "box": "And when"}
    assert asked["refusedStart"] == {"same": True, "says": True}  # refused by the engine: nothing left behind, and why is said
    assert asked["refusedAsk"] == {"ok": False, "why": "Nobody here can answer from documents yet. Give an agent that reads folders a folder of this Space first."}
    assert asked["deleted"] == {"confirms": ["Delete this question?"], "questions": 0, "artifacts": 0}  # its answer goes with it


# ---------------------------------------------------------------- skills in the app


def test_the_skills_page_lists_noirs_own_to_copy_and_the_users_own_to_change(played):
    page = played["skillsPage"]
    assert page["buttons"] == ["Add a skill file", "New skill", "Copy", "Copy"] and page["rows"] == ["Lecture notesNoir's own", f"{ASKS.name}Noir's own"]
    assert page["where"] == ["Kept as SKILL.md files in C:\\data\\skills"]
    assert page["copyTitle"] == "A new skill" and page["copyName"] == f"{ASKS.name} (my copy)"
    assert page["saved"] == {"id": "", "name": f"{ASKS.name} (my copy)", "about": ASKS.about, "ask": ASKS.ask, "reads": False, "keeps": False, "starts": "due", "gather": []}
    assert page["after"][0] == f"{ASKS.name} (my copy)" and page["mineButtons"] == ["Edit", "Delete"]
    assert page["deleted"] == {"asked": [f"Delete {ASKS.name} (my copy)?"], "sent": ["my-skill"], "rows": page["rows"]}


def test_a_new_skill_gathers_lists_only_when_it_reads_everything_and_a_file_from_elsewhere_is_only_its_words(played):
    page = played["skillsPage"]
    assert page["checkboxes"] == 2
    assert page["made"] == {"id": "", "name": "Weekly reading summary", "about": "", "ask": "Sum up these readings.", "reads": True, "keeps": False, "starts": "",
                            "gather": [{"heading": "To read next", "what": "Every reading the text says is next."}]}
    assert page["added"]["sent"] == ["C:\\Users\\me\\Downloads\\other-app-skill"] and "Only its SKILL.md was added." in page["added"]["toast"]
    assert page["fromTask"] == {"title": "A new skill", "ask": "Make flash cards from this chapter."}
    assert page["practice"] == {"buttons": [], "notices": ["This is a practice run, which keeps nothing: no skill can be made or changed."]}


# ---------------------------------------------------------------- Edit Space


def test_edit_space_ties_a_space_to_a_course_the_place_names_and_unties_it(played):
    edit = played["editSpace"]
    assert edit["options"] == ["No course", "BIO 201 · Canvas", "ENGL 110 · Canvas", "MATH 240 · Canvas"]
    assert edit["tied"] == {"source": "canvas", "name": "MATH 240"} and edit["spaceFor"] is True and edit["missing"] == ["BIO 201", "ENGL 110"]
    assert edit["chosen"] == "MATH 240 · Canvas" and edit["stillTied"] is False


# ---------------------------------------------------------------- what the new scripts may know


def test_edit_space_offers_a_course_that_has_a_space_only_to_that_space(played):
    taken = played["editSpace"]["taken"]
    assert "BIO 201 · Canvas" not in taken["home"] and "ENGL 110 · Canvas" in taken["home"]
    assert "BIO 201 · Canvas" in taken["own"]


@pytest.mark.parametrize("name", ["courses.js", "asking.js", "skills.js"])
def test_the_new_scripts_know_no_place_or_subject_by_name_and_keep_nothing_of_their_own(name):
    text = (WEB / name).read_text(encoding="utf-8")
    assert not re.search(r"canvas|panopto|instructure|gradescope|caption|lecture|assignment", text, re.I)
    assert not re.search(r"localStorage|sessionStorage|document\.cookie|indexedDB|fetch\(|XMLHttpRequest|setInterval", text)
    assert not re.search(r"\.status\s*=[^=]", text) and "heard(" not in text and "insert(" not in text  # a task moves only in the store


def test_the_window_loads_the_new_scripts_after_what_they_use():
    page = (WEB / "index.html").read_text(encoding="utf-8")
    order = [found.group(1) for found in re.finditer(r'<script src="([^"]+)"', page)]
    assert order.index("connections.js") < order.index("courses.js") < order.index("asking.js") < order.index("skills.js") < order.index("pages.js")


def test_only_approving_makes_a_task_completed_and_questions_never_reach_review():
    store = (WEB / "store.js").read_text(encoding="utf-8")
    assert store.count('status = "completed"') == 1
    assert 'what && what.question ? "answer" : "review"' in store


def test_a_courses_space_made_from_a_pasted_list_stays_its_space_once_another_place_lists_the_course(played):
    first = played["pastedFirst"]
    assert first["before"] == [["gradescope", "bio 201"]] and first["tied"] == {"source": "gradescope", "name": "bio 201"}  # its spaces closed up
    # One course, named as the calendar writes it, with the Space it had; not offered for a second Space, nor in Edit Space.
    assert [one for one in first["after"] if "201" in one[1]] == [["canvas", "BIO 201", True]] and "BIO 201" not in first["missing"]
    assert any(row.startswith("Problem set 5") for row in first["rows"]) and any(row.startswith("Lab report 3") for row in first["rows"]), first["rows"]  # both places', in that one Space
    assert not any(option.startswith("BIO 201") for option in first["options"])
    assert len([option for option in first["ownOptions"] if "201" in option]) == 1  # in its own Space's form, its course once
    # With two Spaces for the course (made by an earlier build), a list joined to the calendar's course opens in that course's.
    assert first["twoSpaces"] == {"startOn": "canvas", "row": "canvas"}



def test_a_course_named_only_by_a_list_joined_to_another_places_course_is_that_places_course(played):
    assert played["pastedFirst"]["joinedOnly"] == [["canvas", "Canvas", "BIO 201"]]



def test_a_course_whose_joined_place_was_disconnected_is_the_lists_own(played):
    assert played["pastedFirst"]["gone"] == [["gradescope", "Gradescope", "BIO 201"]]
    assert "Canvas" not in played["pastedFirst"]["goneSheet"]
