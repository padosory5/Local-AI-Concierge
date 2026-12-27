"""A course's lectures as the workspace shows them (24 December 2026): on the course's own page, with notes of one made
only on the user's press; new ones on Home; the place's card and form; and the folder that joins the course's Space.

The page's own scripts are played with Node by tests/workspace_lectures.js. What they are told was made by a real
Connections, a made-up course site read whole and the stand-in for Panopto of tests/test_lectures.py, and the events of
the notes by the real Runtime with a stand-in model. No window, no model and nothing outside this computer is used.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import threading
from datetime import timedelta
from pathlib import Path

import pytest

from concierge import skills
from concierge.connections import CATALOG, panopto
from concierge.connections.shape import moment
from concierge.execution import FAILED, INCOMPLETE
from concierge.ui import workspace
from tests.test_execution import Model
from tests.test_lectures import BIO, MATH, MATH_TOO, TERM, School, Student
from tests.test_panopto import free_port
from tests.test_r1_ends import broken
from tests.test_read_whole import FIELD, note, noting, part_of, whole
from tests.test_terms import NOW, read_whole

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_lectures.js")
WEB = Path(workspace.__file__).parent / "web"
PLACE = CATALOG["panopto"]
NOTES = "Noir uses them when it answers your questions and writes your drafts."
SAMPLE = "Lecture 19: Membrane transport I"


class RunsOut(Model):
    """Notes whose second part fills the model's room before it is written out."""

    def chat_json(self, model, messages, schema, think=None, keep_alive=None, options=None):
        if part_of(messages)[0] == 2:
            raise broken('{"' + FIELD + '": [], "heading": "Cut short", "points": ["The tank holds', reason="length", tokens=(2296, 1800))
        return super().chat_json(model, messages, schema, think=think, keep_alive=keep_alive, options=options)


def strip(events):
    return [{key: value for key, value in event.items() if key != "run"} for event in events]


def listings(root, port) -> dict:
    """What the page is told at each point of a term, by the app's own side."""
    door = School().folder(BIO, f"BIO 201 {TERM}").folder(MATH, f"MATH 240 {TERM}: Section videos").folder(MATH_TOO, f"MATH 240 {TERM}: Class recordings")
    names = ["Osmosis", "Diffusion", "Cell walls", "Lipids", "Proteins", "The cell", SAMPLE.split(": ")[1]]
    for at, name in enumerate(names):
        door.record(BIO, f"Lecture {13 + at}: {name}", 3 + 2 * (len(names) - 1 - at), 50 + at)
    door.record(BIO, "Lecture 20: Membrane transport II", 0.6, 48, captions=False)  # the evening before: yesterday, and less than a day ago
    door.record(MATH, "Section 6", 3), door.record(MATH_TOO, "Class 14", 2)
    mine = Student(root / "a", door, port)
    told = {"now": moment(NOW)}
    mine.sign_in(look=False)
    told["signedIn"] = mine.here.listing()
    mine.look()
    told["found"], told["lectures"] = mine.here.listing(), {"BIO 201": mine.here.lectures("BIO 201")}
    told["sheet"] = mine.here.course("canvas", "BIO 201")
    told["groups"], told["groupsMath"] = mine.here.groups("panopto", "ENGL 110"), mine.here.groups("panopto", "MATH 240")
    ident = next(one["id"] for one in mine.rows() if one["name"] == SAMPLE)
    told["material"] = mine.here.lecture("panopto", "BIO 201", ident)
    told["folders"] = {"MATH 240": str(root / "a" / "fetched" / "panopto" / "MATH 240"), "BIO 201": mine.follows()["BIO 201"]["folder"]}
    # A day on, another is up, with no captions yet; and it is one Noir has not fetched, while it is being fetched.
    mine.now += timedelta(hours=26)
    told["newsAt"] = moment(mine.now)
    new = door.record(BIO, "Lecture 21: Signals", -1, 49, captions=False)
    mine.look()
    told["news"], told["lecturesNews"] = mine.here.listing(), {"BIO 201": mine.here.lectures("BIO 201")}
    waiting = json.loads(json.dumps(told["lecturesNews"]))
    next(one for one in waiting["BIO 201"]["places"][0]["items"] if one["id"] == new).update({"state": "waiting", "why": ""})
    told["lecturesWaiting"] = waiting
    mine.now -= timedelta(hours=26)
    # The sign-in is over: the place says so at the next look.
    out = json.loads(json.dumps(told["found"]))
    next(one for one in out["connections"] if one["key"] == "panopto")["state"].update({"out": True, "error": panopto.SIGN_IN_AGAIN})
    told["signedOut"] = out
    assert mine.here.find("panopto", False)["ok"] is True
    told["stopped"] = mine.here.listing()
    mine.here.stop()

    told["linked"] = read_whole(root / "b").listing()  # the made-up courses' own menus lead to the school's
    return told


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    root = tmp_path_factory.mktemp("lectures-page")
    for name in ("a", "b"):
        (root / name).mkdir()
    patch = pytest.MonkeyPatch()
    patch.setattr(panopto, "PORT", free_port())
    begin = threading.Thread.start  # what Noir would look for behind the window is asked for by the play, so each listing is of a known moment
    patch.setattr(threading.Thread, "start", lambda self: None if self.name == "noir-gather" else begin(self))
    try:
        told = listings(root, panopto.PORT)
    finally:
        patch.undo()
    _, noted = whole()
    _, short = whole(Model(pieces=("Notes ", "in one go.")), resources=[note("Lecture 9", "A short lecture about pumps.")])
    _, cut = whole(RunsOut(form=noting()), end=INCOMPLETE)
    _, failed = whole(Model(form=lambda messages, schema: (_ for _ in ()).throw(broken("{"))), end=FAILED)
    play = root / "play.json"
    play.write_text(json.dumps({**told, "skills": skills.listing(shipped_only=True)["skills"], "find": PLACE.gives.find, "noted": strip(noted), "short": strip(short), "cut": strip(cut), "failed": strip(failed)}), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    for name, part in out.items():
        assert "error" not in part, f"{name}: {part.get('error')}"
    return {**out, "told": told}


# ---------------------------------------------------------------- a course's own page


def test_a_courses_page_lists_its_lectures_newest_first_with_what_can_be_done_about_each(played):
    page = played["coursePage"]
    assert page["went"] == ["coursework"] and page["heads"][:2] == ["Lectures", "How the grade is made up"]  # what is read of the course comes after
    assert page["on"] == 0  # with the course's own page open, no assignment beside it looks chosen
    assert page["top"] == [[f"8 lectures from Panopto. {NOTES}", ["Stop reading them"]]]
    assert page["rows"] == [["Yesterday", "Lecture 20: Membrane transport II", "48 min", "No captions yet"], ["Sun 20 Dec", SAMPLE, "56 min", "Make notes"], ["Fri 18 Dec", "Lecture 18: The cell", "55 min", "Make notes"],
                            ["Wed 16 Dec", "Lecture 17: Proteins", "54 min", "Make notes"], ["Mon 14 Dec", "Lecture 16: Lipids", "53 min", "Make notes"]]
    assert page["why"] == [panopto.NO_CAPTIONS.format(name="Lecture 20: Membrane transport II")]  # why, to whoever points at it
    assert page["more"] == ["3 earlier lectures"] and page["unfolded"] == {"rows": 8, "open": "true"} and page["foldedAgain"] == 5


def test_they_are_asked_for_once_and_again_only_when_the_apps_side_has_looked_again(played):
    page = played["coursePage"]
    assert page["listed"] == 1 and page["askedAgain"] == 0 and page["news"]["asked"] == 1
    assert page["news"]["rows"][0] == ["Thu 24 Dec", "Lecture 21: Signals", "49 min", "No captions yet"] and page["news"]["top"].startswith("9 lectures from Panopto.")
    # While they are fetched, one with no words here yet says so, and looking again waits.
    assert page["busy"] == {"rows": [["Thu 24 Dec", "Lecture 21: Signals", "49 min", "Fetching\u2026"], ["Yesterday", "Lecture 20: Membrane transport II", "48 min", "No captions yet"]],
                            "top": f"9 lectures from Panopto. {NOTES} Fetching their captions now.", "off": True}


def test_looking_now_and_stopping_are_for_this_course_alone_and_stopping_is_asked_about_first(played):
    page = played["coursePage"]
    assert page["looked"] == [["panopto", "BIO 201"]]
    assert page["stop"] == {"first": 1, "confirm": "Stop reading BIO 201's lectures?", "unfollows": [["panopto", "BIO 201"]]}  # a no stopped nothing


def test_a_course_with_no_folder_yet_says_so_and_one_that_several_fit_asks_which(played):
    said = played["unfound"]
    assert said["none"] == [["Panopto has no folder named for ENGL 110 with its term's lectures yet. Noir looks again each time it checks.", ["Choose a folder"]]] and said["heads"] == ["Lectures"]
    assert said["several"] == [[f"Panopto has 2 folders that could be MATH 240's: MATH 240 {TERM}: Section videos and MATH 240 {TERM}: Class recordings. Which is it?", ["Choose"]]]
    assert said["finding"] == ["Looking for ENGL 110's folder at Panopto\u2026"]


def test_choosing_asks_the_place_for_that_course_and_ticks_none_of_the_folders_it_could_not_tell_apart(played):
    said = played["unfound"]
    assert said["sheet"]["asked"][0] == ["panopto", "MATH 240"] and said["sheet"]["title"] == "MATH 240's lectures, from Panopto" and said["sheet"]["ticked"] == [False, False, False]
    assert [row.split("1 lecture")[0] for row in said["sheet"]["rows"][:2]] == [f"MATH 240 {TERM}: Section videos", f"MATH 240 {TERM}: Class recordings"]
    assert said["sheet"]["who"] == ["Research Analyst may read them in MATH 240, and nowhere else. It runs on this computer."]
    assert said["chosen"]["follows"] == [["panopto", "MATH 240", [{"id": MATH_TOO, "name": f"MATH 240 {TERM}: Class recordings"}]]]
    (kept,) = said["chosen"]["space"]
    assert kept[0] == "Lectures \u00b7 Panopto" and Path(kept[2]).name == "MATH 240" and kept[3] == ["Research Analyst"]
    assert said["nothing"] == {"toast": ["Tick at least one."], "follows": 1}


def test_lectures_chosen_for_a_course_with_no_space_go_in_as_its_space_is_made(played):
    said = played["unfound"]
    assert said["noSpace"]["who"] == ["ENGL 110 has no Space yet. Once it has one, its lectures go there."]
    assert said["later"] == [["Lectures \u00b7 Panopto", "folder", "C:\\data\\ENGL 110", ["Research Analyst"]]]


def test_with_the_finding_ended_the_one_yes_is_there_again_and_so_is_one_course_alone(played):
    said = played["unfound"]
    assert said["stopped"]["offer"] == [[PLACE.gives.finds, [PLACE.gives.find, "Only this course"]]]
    assert said["again"] == {"finds": [["panopto", True]], "toast": ["Noir is looking for each course's folder. It can take a few minutes."]}


def test_an_assignments_own_tab_has_one_line_of_them_that_leads_to_the_courses_page(played):
    said = played["unfound"]
    assert len(said["line"]) == 1 and re.fullmatch(r"Panopto: 8 lectures \u00b7 1 with no captions yet\. Looked \d\d:\d\d\.", said["line"][0][0]) and said["line"][0][1] == ["See the lectures"]
    assert said["toPage"] == {"went": ["coursework"], "heads": ["Lectures"]}


# ---------------------------------------------------------------- into the course's Space


def test_a_course_found_by_itself_has_its_folder_put_in_its_space_once_for_its_reader_of_documents_alone(played):
    folder, kept = played["folder"], played["told"]["folders"]["BIO 201"]
    row = ["Lectures \u00b7 Panopto", "folder", kept, ["Research Analyst"]]
    assert folder["before"] == [] and folder["found"] == [row] and folder["again"] == 1 and folder["others"] == 1  # that course's Space, and no other
    assert folder["takenOut"] == [] and folder["reopened"] == {"space": [], "fed": ["panopto"]}  # the user took it out: it stays out, after a restart too
    assert folder["late"] == {"before": None, "after": [row]}  # a Space made later has it from the start
    assert folder["noSpace"] == [[f"8 lectures from Panopto. BIO 201 has no Space yet: with one, {NOTES}", ["Make a Space for it", "Stop reading them"]]]


# ---------------------------------------------------------------- notes of one lecture


def test_notes_are_made_only_on_the_press_from_that_lecture_alone_and_read_whole(played):
    notes, mine = played["notes"], next(one for one in skills.load(shipped_only=True) if one.starts == skills.STARTS_LECTURE)
    assert notes["briefsBefore"] == 0 and notes["noAI"] == 0  # and none are offered in a course they said allows no AI at all
    begun = notes["started"]
    assert begun["briefs"] == 1 and len(begun["handed"]) == 1 and begun["who"] == "Writer" and begun["confirms"] == 0  # pressed twice in one breath, started once
    assert begun["task"]["title"] == f"Notes on {SAMPLE}" and begun["task"]["space"] is True and begun["task"]["status"] == "running" and begun["task"]["lecture"]["name"] == SAMPLE and begun["task"]["lecture"]["key"] == "panopto"
    assert begun["task"]["skill"]["id"] == mine.id == "lecture-notes" and begun["task"]["skill"]["keeps"] == "file"
    assert begun["brief"]["task"] == mine.ask and begun["brief"]["reads"] == "all" and begun["brief"]["gather"] == [{"heading": heading, "what": what} for heading, what in mine.gather]
    assert begun["brief"]["resources"] == [[SAMPLE, "file", played["told"]["material"]["path"], True]]
    # The one who writes is given that lecture and no more; the reader of documents keeps the folder it had.
    assert begun["may"] == [SAMPLE] and begun["analyst"] == ["Lectures \u00b7 Panopto"]
    assert begun["toast"] == [f"Writer is making notes of {SAMPLE}."]


def test_a_lecture_says_how_its_notes_stand_and_leads_to_them(played):
    notes = played["notes"]
    assert notes["making"][3] == "Making notes\u2026" and notes["toWorkflow"] == ["operations"]
    assert notes["short"] == {"compared": False, "approve": True}
    assert notes["ready"] == {"row": ["Sun 20 Dec", SAMPLE, "56 min", "Read the notes"], "lilac": 1, "status": "review"}  # in the colour of what needs the user
    assert notes["review"][0] == "review" and notes["review"][2] is True  # the review page, on that version
    assert notes["approved"]["row"][3] == "Read the notes" and notes["approved"]["lilac"] == 0
    assert notes["cut"][3] == "Read what it got" and notes["failed"][3] == "Make notes"
    assert notes["triedAgain"] == {"tasks": 0, "briefs": 4, "files": 3}  # the same task tried again, with the file it had


def test_a_start_that_is_refused_leaves_nothing_behind_and_says_why(played):
    assert played["notes"]["refused"] == {"toasts": ["Ollama isn't running.", "That file is gone."], "left": [0, 0], "may": 0, "loose": 0}


def test_the_version_that_waits_for_the_user_is_the_one_opened_and_a_free_writer_comes_before_a_busy_one(played):
    assert played["notes"]["sentBack"] == {"says": "Read the notes", "waits": True}  # its rewrite ran out of room: the one it was made from waits again
    assert played["notes"]["free"] == ["Writer", "Second writer"]


def test_an_agent_on_a_plan_is_asked_about_first_by_the_companys_name(played):
    plan = played["notes"]["plan"]
    assert plan["asked"]["title"] == f"Make notes of {SAMPLE}?" and "are sent to Anthropic" in plan["asked"]["text"]
    assert plan["briefs"] == 1 and plan["handed"] == 2 and plan["after"] == 2  # a no asked the place for nothing and started nothing


def test_a_course_with_no_space_gets_one_and_the_users_own_skill_comes_first(played):
    notes = played["notes"]
    assert notes["noSpace"] == {"space": True, "toast": [f"Writer is making notes of {SAMPLE}. They go in BIO 201, a Space made for this course."], "started": 1}
    assert notes["noSkill"] == {"toast": ["There is no skill for making notes of a lecture. Set one on the Skills page."], "handed": 0}
    assert notes["own"] == "My way"


# ---------------------------------------------------------------- Home


def test_a_lecture_put_up_since_yesterday_is_news_on_home_and_leads_to_its_course(played):
    home = played["home"]
    assert home["before"] == []  # everything found at the first look is no news
    ((what, sub),) = home["news"]
    assert what == "Lecture 21: Signals was recorded" and re.fullmatch(r"BIO 201 \u00b7 Panopto \u00b7 no captions yet \u00b7 seen today \d\d:\d\d", sub)
    assert home["leads"] == {"went": ["coursework"], "heads": ["Lectures"]}
    assert home["many"] == {"rows": 4, "fine": ["and 2 more new lectures"]} and home["old"] == []


def test_a_sign_in_that_is_over_needs_the_user_on_home_and_in_no_courses_own_list(played):
    home = played["home"]
    assert home["out"]["wants"] == [0, 1] and home["out"]["line"] == [f"{panopto.SIGN_IN_AGAIN}Sign in again"] and home["out"]["say"].startswith("1 thing needs you.")
    assert home["signIns"] == ["panopto"] and home["inCourse"] == 0


# ---------------------------------------------------------------- the place's card, and its form


def test_the_card_lists_each_course_with_its_folder_and_what_is_still_to_choose(played):
    card = played["card"]
    lines = {name: (value, buttons) for name, value, buttons in card["found"]["lines"]}
    assert list(lines) == ["BIO 201", "CHEM 238", "ENGL 110", "MATH 240"] and lines["BIO 201"][0].startswith(f"BIO 201 {TERM} \u00b7 8 lectures \u00b7 1 with no captions yet \u00b7 looked ")
    assert lines["ENGL 110"] == ("no folder named for it with its term's lectures yet", ["Choose a folder"])
    assert lines["MATH 240"] == (f"could be MATH 240 {TERM}: Section videos and MATH 240 {TERM}: Class recordings", ["Choose"]) and card["found"]["need"] == 1
    assert card["found"]["buttons"][-4:] == ["Look now", "Stop reading lectures", "Change", "Disconnect"]
    assert card["see"] == ["coursework"] and card["look"] == [["panopto", ""]]


def test_ending_it_for_every_course_is_asked_about_and_can_be_begun_again(played):
    card = played["card"]
    assert card["no"]["confirm"]["title"] == "Stop reading lectures from Panopto?" and card["no"]["finds"] == 0
    assert card["stopped"] == {"finds": [["panopto", False]], "lines": [], "buttons": [PLACE.gives.find, "Change", "Disconnect"], "offer": [PLACE.gives.finds]}
    assert card["out"] == ["See them", "Sign in again", "Change", "Disconnect"]  # signed out, that is the one thing to press


def test_the_form_has_the_address_its_courses_links_tell_and_numbers_the_steps(played):
    form = played["card"]["form"]
    assert form["title"] == "Read my lectures from Panopto" and form["finds"] == [PLACE.gives.finds] and form["make"] == ["1. "]
    address, ident, secret = form["fields"]
    assert address[:2] == ["Your school's Panopto", "practice.hosted.panopto.com"] and address[2].startswith("Found in your Canvas courses.")
    assert ident[:2] == ["2. Paste the Client ID", ""] and secret[:2] == ["3. Paste the Client Secret", ""]


# ---------------------------------------------------------------- what the script may know


def test_the_script_knows_no_place_by_name_and_keeps_nothing_of_its_own():
    text = (WEB / "lectures.js").read_text(encoding="utf-8")
    assert not re.search(r"canvas|panopto|instructure|gradescope", text, re.I)
    assert not re.search(r"localStorage|sessionStorage|document\.cookie|indexedDB|fetch\(|XMLHttpRequest|setInterval", text)
    assert not re.search(r"\.status\s*=[^=]", text) and "insert(" not in text  # a task moves only in the store
    page = (WEB / "index.html").read_text(encoding="utf-8")
    assert page.index("connections.js") < page.index("lectures.js") < page.index("coursework.js")
