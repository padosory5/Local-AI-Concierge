"""Handing in, in the window (25 December 2026), to the five pictures the user said "Build it" to.

The page's own scripts, app.js included, are played with Node by workspace_handing.js. How a thing stands, the steps and the record of what
was opened are what the real concierge/hand_in.py says of the made-up school (tests/test_hand_in.py); the draft's events are the real
engine's. Where Node isn't installed those tests are skipped."""

import json
import re
import shutil
import subprocess
from datetime import timedelta
from pathlib import Path

import pytest

from concierge import hand_in
from concierge.ai_rules import AIRules, practice_reader
from concierge.connections import Connections
from concierge.hand_in import FILE, TYPED, HandIns
from concierge.execution import INCOMPLETE
from tests.test_course_reader import NOW
from tests.test_drafting import asked as a_draft
from tests.test_drafting import Writer, drafted, lectures, part
from tests.test_hand_in import Clock, Desk, School, due, there, told_for
from tests.test_plan_runs import ABOUT
from tests.test_task_material import note
from tests.test_workspace_drafts import strip

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_handing.js")
WEB = Path(__file__).parent.parent / "concierge" / "ui" / "workspace" / "web"
ONE, TWO, THREE = "The narrator tells us less each time.", "The house stands for what nobody will say.", "It ends on the weather."
PARTS = [part("Question 1", ONE, "Lecture 9"), part("Question 2", TWO), part("Question 3", THREE)]
NEEDS = part("Question 3", "It holds the fire flow for as long as a fire lasts.", needs="the fire's duration, from your own lab notes", unsure=True, why="The lecture doesn't say.")
MATHS = ["So $I = V/R$ and $$\nx^2\n$$ and \\(a_1\\) and \\[b\\].", "It costs $5 and $10, or $5-$10.", "where $a < b$ holds, and $n$ is even", "`$x^2$` and ```\n$y^2$\n``` and $z^2$", "Take $5, or 5$, or $5 each$.", "It comes to $4,950$ in all.",
         "US$5 and A$ x", "\\$3 and $x$y and é$a$ and $a$é", "\ue0000\ue001 $k$", "Price ($/unit) falls while cost ($/unit) rises", "| ($/unit) | $5 a | b$ |", "$n-1$, $f(x)$, $2x$ and $a, b$", "It costs \\$5 and \\$10", "$5/unit, and at 100 that is 500$", "| a | $|x|$ |", "It raised $5M$; $sin x$ and $so on$", "$$1.5 \\times 15{,}000 = 22{,}500$$ and $0.22 \\times 22{,}500$.", "$2x + cost = 11$ and $3 apples$", ""]
TYPED_IN = [["Typed into the page", "true"], ["As a PDF", "false"], ["A file of my own", "false"]]


class Places:
    """One made-up way a thing can stand, for the real `look` and `open` to put in words."""

    def __init__(self, *lines, ok=True):
        self.lines, self.ok = lines, ok

    def handing(self, ids):
        if not self.ok:
            return {"ok": False, "why": "That isn't on the list of what is due any more."}
        return {"ok": True, "title": "Essay draft", "course": "ENGL 110", "due": due(2), "day": False, "places": [dict(one) for one in self.lines]}

    def look_at(self, ids):
        pass

    def filler(self):
        return None


def stands_as(**more):
    return {"key": "canvas", "id": "canvas:assignment:5", "name": "Canvas", "link": "https://canvas.practice.example/x", "open": "https://canvas.practice.example/x", "ways": ["typed", "file"], "by_page": False, "sure": True, "tells": True,
            "in": False, "at": "", "seen": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "pdf": True, "takes": "", **more}


# What a draft may call its parts, with no questions found on the page.
HEADS = {"q": ["Q1", "Q2", "Q3a"], "kinds": ["Ex 1", "Answer 2", "No. 3", "문제 4"], "said": ["3 takeaways", "2 questions for classmates", "5 sources, annotated"], "counted": ["1 Momentum", "2 Energy"]}


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    root = tmp_path_factory.mktemp("handing")
    listing = Connections(practice=True).connect("canvas", "own", {"address": "canvas.school.test", "agreed": True})["listing"]
    essay = next(one for one in listing["due"]["items"] if one["title"] == "Essay draft")
    places = Connections(practice=True)
    places.connect("canvas", "own", {"address": "canvas.school.test", "agreed": True})
    rules = AIRules(None, places.ai_rules, practice_reader)
    rules.listing()
    rules._going.join(5)

    # What the app's side says of the made-up school's essay, and of the ways it can stand elsewhere.
    school = School(root / "school")
    desk = Desk(school, root / "school")
    looks = {"essay": desk.hands.look(told_for(school))}
    looks["file"] = looks["essay"]
    paper = stands_as(key="gradescope", id="g", name="Gradescope", ways=["file"], by_page=True, sure=False)
    for name, lines in {"paper": [paper], "two": [stands_as(sure=False, tells=False), paper], "unsure": [stands_as(sure=False, tells=False)], "shut": [stands_as(until="2026-12-01T00:00:00Z")],
                        "elsewhere": [stands_as(ways=[], why="It is handed in at another site, homework.example.")], "docx": [stands_as(ways=["file"], pdf=False, takes=".docx")], "none": [], "reply": [stands_as(ways=["typed"], reply=True)],
                        "points": [paper, stands_as(ways=[], why="It is handed in at another site, www.gradescope.com.")]}.items():
        looks[name] = HandIns(None, Places(*lines), now=Clock()).look(told_for(school))
    looks["gone"] = HandIns(None, Places(ok=False), now=Clock()).look(told_for(school))
    opens = {"typed": desk.hands.open(told_for(school))}
    rows = {"waiting": desk.hands.listing()["opened"][0]}
    made = desk.hands.pdf(told_for(school))
    opens["file"] = desk.hands.open(told_for(school, way=FILE, path=made["path"], on=made["on"]))
    school.clock.at = NOW + timedelta(minutes=30)
    school.sent()
    rows["not_in"] = desk.hands.listing()["opened"][0]
    school.change("Essay draft", submission={"workflow_state": "submitted", "submitted_at": (NOW + timedelta(minutes=40)).strftime("%Y-%m-%dT%H:%M:%SZ")})
    desk.hands.heard()
    rows["in"] = {**desk.hands.listing()["opened"][0], "in": listing["due"]["sources"][0]["checked"]}  # as long ago as the page's own clock has it
    told = {"opened": [], "fill": {**desk.hands.listing()["fill"], "there": False, "sites": []}}

    other = School(root / "other")
    helped = Desk(other, root / "other")
    there(other)
    helped.hands.switch(True, True)
    looks["helper"] = helped.hands.look(told_for(other))
    opens["helper"] = {**opens["typed"], "how": "helper", "order": "c" * 32}

    asks = lambda name: a_draft([note("Instructions", "1. Say who.\n2. Say what.\n3. Say how it ends."), lectures(tmp_path_factory.mktemp(name))])  # noqa: E731
    events = lambda name, *parts: strip(drafted(asks(name), parts=list(parts))[2])  # noqa: E731
    short = strip(drafted(asks("s"), writer=Writer(form={"parts": PARTS[:2], "note": ""}, tokens=(13000, 900), reason="length"), end=INCOMPLETE)[2])
    block = lambda text: {"kind": "p", "level": 0, "runs": [{"t": text}]}  # noqa: E731
    numbered = {"found": "list", "questions": [{"label": str(n), "blocks": [block(f"What of number {n}?")]} for n in range(1, 5)]}
    play = root / "play.json"
    play.write_text(json.dumps({"listing": listing, "told": rules.listing(), "sheets": {}, "freshId": essay["id"], "about": ABOUT, "here": {"here": True, "why": "", "keep": None, "starts": False},
                                "events": events("a", *PARTS), "needing": events("b", *PARTS[:2], NEEDS), "named": events("c", *(part(f"Problem {n}-1", f"Answer {n}.") for n in (1, 2, 3))),
                                "post": events("d", part("Your post", "At 23:30 the library was full."), part("Closing line", "The bus is why.")), "short": short, "maths": MATHS, "odd": events("f", part("Initial post (week 3)", "At 23:30 it was full."), part("Reply to 2 classmates", "I agree."), part("Introduction (50 words)", "The bus is why.")),
                                "heads": {name: events(name, *(part(one, f"Of {one}.") for one in said)) for name, said in HEADS.items()}, "roman": events("h", part("1(i)", "First piece."), part("1(ii)", "Second piece."), part("Q1(iii)", "Third piece."), part("2", "All of it.")),
                                "subs": events("g", part("1a", "First piece."), part("1 (b)", "Second piece."), part("2", "All of it.")), "formulas": events("e", part("1", "So $x^2$ is 4."), part("2", "And 5.")),
                                "looks": looks, "opens": opens, "pdf": made, "rows": rows, "told_hands": told, "numbered": numbered, "filled": {how: {"how": how, "says": says} for how, says in hand_in.FILLED.items()}}), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


# ---------------------------------------------------------------- where it is offered


def test_only_a_draft_they_checked_is_offered_to_hand_in_and_not_where_drafts_arent_allowed(played):
    assert played["short"] == {"can": False, "done": [], "states": ["incomplete"]}  # one that stopped short was never one to check
    assert played["unread"] == [] and played["checked"]["done"] == [{"says": ["You checked this draft. Handing it in is yours to do: Noir opens the page with it ready."], "buttons": ["Hand it in"]}]
    assert played["checked"]["edits"] == 3 and set(played["checked"]["asked"]) == {""}  # nothing is asked of a place, and nothing made, until the press
    assert played["notAllowed"] == []


def test_the_sheet_shows_all_that_goes_and_none_of_noirs_notes(played):
    sheet, look = played["sheet"], played["look"]
    assert sheet["title"] == "Hand in Essay draft" and sheet["open"] and sheet["bold"] and sheet["bold"][0] in sheet["facts"][0] and sheet["facts"][0].endswith("Nothing is handed in yet.")
    assert look["pieces"] == [{"head": "Question 1", "text": ONE}, {"head": "Question 2", "text": TWO}, {"head": "Question 3", "text": THREE}] and look["ask"] is True and look["title"] == "Essay draft"
    assert sheet["paper"] == ["Question 1" + ONE, "Question 2" + TWO, "Question 3" + THREE] and "Lecture 9" not in json.dumps(sheet)
    assert sheet["goods"] == ["It's version 1, the one you checked. None of Noir's own notes are in it."] and sheet["ways"] == TYPED_IN and sheet["holds"] == []
    assert sheet["says"] == ["Your browser opens on the page, and this is copied, ready to paste. It's handed in only when you press Submit."]
    assert sheet["foot"] == [{"label": "Not now"}, {"label": "Open the hand-in page", "off": False}] and sheet["note"] == "Noir asked Canvas just now."


def test_a_file_of_their_own_goes_with_nothing_of_the_drafts_said_about_it(played):
    own, chosen = played["own"], played["ownChosen"]
    assert own["own"] == ["Handwriting, plots, code, or your own document.Choose a file"] and own["goods"] == [] and own["foot"][1]["off"] is True and own["note"] == "Choose your file first."
    assert chosen["own"] == ["scan of page 2.pdfChoose another"] and chosen["foot"][1]["off"] is False and played["ownStays"] == chosen["own"]
    opened = played["ownOpened"]
    assert opened["ask"]["way"] == "own" and opened["ask"]["path"] == "C:\\Users\\me\\scan of page 2.pdf" and opened["copied"] == ["C:\\Users\\me\\scan of page 2.pdf"] and opened["after"]["title"] == "Your file is ready"


# ---------------------------------------------------------------- the press, and after it


def test_the_press_copies_the_answer_with_its_formatting_then_opens_the_page(played):
    pressed = played["pressed"]
    (copied,) = pressed["copied"]
    assert copied["text/html"].startswith("<p>Question 1|") and copied["text/plain"].startswith("Question 1|") and pressed["order"] == ["open", ""] and pressed["closed"] is True
    ask = pressed["ask"]
    assert (ask["key"], ask["way"], ask["path"], ask["on"], ask["number"], ask["course"]) == ("canvas", TYPED, "", [], 1, "ENGL 110") and ask["ids"][0] == "canvas:assignment:5" and ask["version"]
    after = pressed["after"]
    assert after["title"] == "Your answer is copied" and after["text"] == ["The hand-in page for Essay draft is open in your browser. Three things are left, all of them yours:"]
    assert after["steps"] == ["Press Start Assignment or Text Entry if the page shows it.", "Click in the box and press Ctrl V.", "Read it, then press Submit."] and after["keys"] == ["Ctrl", "V"]
    assert after["note"] == "Noir looks at Canvas again soon, and tells you when it's there." and after["foot"] == [{"label": "Done"}] and after["buttons"] == ["Copy it again", "Open the page again", "Show me how"]
    assert after["offer"] == ["Want step 2 done for you?Noir's helper for your browser can put the answer in the box. You set it up once. It can't press Submit.Show me how"]
    assert played["again"] == {"copied": 2, "opened": 2, "toasts": ["Copied."]}


def test_where_the_formatting_cant_be_copied_the_words_are_and_where_nothing_can_that_is_said(played):
    assert played["plainCopy"]["title"] == "Your answer is copied" and played["plainCopy"]["copied"] == ["\n".join(f"Question {n}|{text}" for n, text in enumerate((ONE, TWO, THREE), 1))]
    assert played["noCopy"]["title"] == "The page is open" and played["noCopy"]["bad"] == ["It couldn't be copied. Select it in the draft and copy it."]


def test_a_page_that_cant_be_opened_leaves_the_sheet_up_with_why(played):
    assert played["refused"]["open"] is True and played["refused"]["bad"] == ["Your browser couldn't be opened."] and played["refused"]["foot"][1]["off"] is False


# ---------------------------------------------------------------- how the course wants it said, first


def test_where_the_course_wants_it_said_the_line_comes_first_and_goes_with_the_answer(played):
    wants = played["wants"]
    assert wants["holds"][0]["says"].startswith("ENGL 110 wants you to say how you used AI") and wants["holds"][0]["buttons"] == ["I say it elsewhere", "Add it"] and wants["foot"][1]["off"] is True and wants["note"] == "The line on AI first."
    added = played["added"]
    assert added["sheet"]["holds"] == [] and added["sheet"]["foot"][1]["off"] is False and "It says how you used AI, as ENGL 110 asks." in added["sheet"]["goods"]
    assert added["pieces"][-1] == {"head": "How I used AI", "text": "I used it for a first draft and rewrote it."} and added["versions"] == [["earlier", "Writer"], ["approved", "You"]]
    assert played["ownSaid"]["holds"] == [] and played["ownSaid"]["foot"][1]["off"] is False  # what a file of their own says is theirs to know
    assert played["elsewhere"]["sheet"]["foot"][1]["off"] is False and played["elsewhere"]["pieces"] == 3 and len(played["elsewhere"]["sheet"]["goods"]) == 1
    assert played["postSaid"] == ["", "", ""]  # in a post with no questions it is one more paragraph, under no heading


# ---------------------------------------------------------------- a question that still needs something


def test_a_question_that_needs_something_holds_it_until_they_write_it_or_leave_it_out(played):
    holds = played["holds"]
    assert holds["holds"][0]["says"].startswith("Question 3needs something from you: the fire's duration") and holds["holds"][0]["buttons"] == ["Leave it out", "It's fine as it is", "Write it"]
    assert holds["foot"][1]["off"] is True and holds["note"] == "Question 3 first."
    assert played["writing"][0]["buttons"] == ["Cancel", "Keep my words"] and played["empty"] == {"holds": 1, "toasts": ["Write it first, or leave it out."]}
    wrote = played["wrote"]
    assert wrote["sheet"]["holds"] == [] and wrote["sheet"]["foot"][1]["off"] is False and wrote["pieces"][2]["text"] == "It burned for two hours in our lab." and "version 2" in wrote["sheet"]["goods"][0]
    assert wrote["versions"][1]["state"] == "approved" and wrote["versions"][1]["by"] == "You" and wrote["versions"][1]["parts"][2][1] == "changed" and wrote["versions"][0]["state"] == "earlier" and wrote["versions"][0]["parts"][2][1] == "noir"
    assert wrote["status"] == "completed"  # checked it stays: nothing waits for a review again


def test_left_out_it_doesnt_go_and_can_be_put_back_and_as_it_is_is_their_word(played):
    left = played["left"]
    assert left["pieces"] == ["Question 1", "Question 2"] and "Question 3 is left out.Put it back" in left["sheet"]["goods"] and left["sheet"]["foot"][1]["off"] is False and left["page"][0].count("Left out: it isn't handed in.") == 1
    assert len(played["back"]) == 1
    as_is = played["asIs"]
    assert as_is["pieces"] == ["Question 1", "Question 2", "Question 3"] and as_is["sheet"]["holds"] == [] and as_is["by"][1] == "noir" and as_is["by"][4] == ""  # its words stay Noir's


def test_a_question_the_draft_never_answered_holds_it_too_and_is_put_in_its_place(played):
    missing = played["missing"]
    assert missing["holds"][0]["says"] == "Question 4has no answer yet.Leave it outWrite it" and missing["holds"][0]["buttons"] == ["Leave it out", "Write it"] and missing["note"] == "Question 4 first."
    assert played["fourth"]["pieces"][3] == {"head": "Question 4", "text": "The fourth, in my own words."} and played["fourth"]["versions"]["parts"][-1][:2] == ["4", "you"]
    assert "Question 4 is left out.Put it back" in played["leftFourth"]["goods"] and played["leftFourth"]["pieces"] == ["Question 1", "Question 2", "Question 3"] and played["leftFourth"]["off"] is False


def test_questions_go_under_the_papers_own_names_and_a_post_goes_as_one_text(played):
    assert played["named"] == ["Problem 1-1", "Problem 2-1", "Problem 3-1"]
    assert played["post"]["pieces"] == [{"head": "", "text": "At 23:30 the library was full."}, {"head": "", "text": "The bus is why."}] and played["post"]["paper"] == ["At 23:30 the library was full.", "The bus is why."]


# ---------------------------------------------------------------- as a file


def test_as_a_pdf_its_pages_are_shown_as_they_are_and_it_is_made_once_for_the_same_words(played):
    pdf = played["pdf"]
    assert pdf["sheet"]["pages"] == ["Page 1", "Page 2"] and pdf["alts"] == ["Page 1, Question 1", "Page 2, Question 2"] and [one["number"] for one in pdf["ask"]] == [1] and played["pdfOnce"] == 1
    assert pdf["sheet"]["says"] == ["Your browser opens on the page, and the folder with your file opens beside it. It's handed in only when you press Submit."] and pdf["sheet"]["foot"][1] == {"label": "Open the hand-in page", "off": False}
    opened = played["pdfOpened"]
    assert played["pdfRead"] == [opened["ask"]["path"]]  # it can be read whole before it goes
    assert opened["ask"]["way"] == "file" and opened["ask"]["path"].endswith("Essay draft.pdf") and len(opened["ask"]["on"]) == 2 and opened["copied"] == [opened["ask"]["path"]] and opened["title"] == "Your file is ready"


def test_at_a_place_that_marks_by_question_the_file_is_the_way_and_what_isnt_written_is_seen(played):
    paper = played["paper"]
    assert paper["ways"] == [["The PDF Noir makes", "true"], ["A file of my own", "false"]] and paper["foot"][1] == {"label": "Open Gradescope", "off": False} and paper["note"] == "Noir asked Gradescope just now."
    assert paper["says"] == ["Gradescope will ask which page each question is on, so each one starts a new page. For handwriting, plots or code, use a file of your own. Your browser opens on the page, and the folder with your file opens beside it. "
                             "It's handed in only when you press Submit."]
    assert played["paperHeld"]["foot"][1]["off"] is True and played["paperHeld"]["note"] == "Question 3 first."
    none = played["noPdf"]
    assert none["bad"] == ["Making a PDF needs a browser on this computer."] and none["foot"][1]["off"] is True and none["note"] == "Choose another way."


def test_an_answer_with_formulas_opens_on_the_pdf_and_pasting_it_says_what_may_happen(played):
    assert played["formulas"]["ways"][1] == ["As a PDF", "true"] and played["formulas"]["says"][-1].startswith("It has formulas, and a PDF keeps them as they are.")
    assert "may not paste as formulas" in played["formulasTyped"]


# ---------------------------------------------------------------- how it stands


def test_each_way_a_place_can_stand_is_said_and_only_what_it_takes_is_offered(played):
    two = played["at_two"]
    assert two["ways"][:2] == [["Canvas", "true"], ["Gradescope", "false"]] and played["at_two_other"]["ways"] == [["Canvas", "false"], ["Gradescope", "true"], ["The PDF Noir makes", "true"], ["A file of my own", "false"]] and played["at_two_opened"] == "gradescope"
    assert played["at_points"]["ways"] == [["The PDF Noir makes", "true"], ["A file of my own", "false"]]  # a course site that only points to the other place is no choice
    assert "Nothing is handed in" not in played["at_unsure"]["facts"][0] and played["at_unsure"]["ways"] == TYPED_IN
    for name, says in {"shut": "Canvas stopped taking it", "gone": "That isn't on the list", "none": "Noir reads no place that takes this one."}.items():
        got = played[f"at_{name}"]
        assert got["facts"][0].startswith(says) and got["ways"] == [] and got["paper"] == [] and got["foot"][1]["off"] is True, name
    assert played["at_elsewhere"]["says"] == ["It is handed in at another site, homework.example."] and played["at_elsewhere"]["foot"][1]["off"] is True
    assert played["at_docx"]["ways"] == [["A file of my own", "true"]] and "Canvas takes .docx for this one." in played["at_docx"]["own"][0]
    assert played["at_reply"]["says"][0].endswith("It's handed in only when you press Post Reply.")
    assert played["at_helper"]["says"] == ["Your browser opens on the page with this in the box. Canvas may keep it there as a draft. It's handed in only when you press Submit."]


def test_a_part_is_headed_by_a_question_only_where_its_name_begins_with_one(played):
    assert played["odd"] == ["", "", ""]


def test_parts_called_by_a_question_are_headed_by_it_however_it_is_written(played):
    assert played["heads"] == {"q": ["Question 1", "Question 2", "Question 3a"], "kinds": ["Ex 1", "Question 2", "Question 3", "문제 4"], "said": ["", "", ""], "counted": ["Question 1 Momentum", "Question 2 Energy"]}


def test_pieces_told_by_small_roman_numbers_stand_under_their_question(played):
    assert played["roman"]["heads"] == [["Question 1(i)", "First piece."], ["Question 1(ii)", "Second piece."], ["Question 1(iii)", "Third piece."], ["Question 2", "All of it."]] and played["roman"]["holds"] == []


def test_a_question_answered_in_pieces_has_them_all_in_their_order_and_is_not_said_to_have_none(played):
    assert played["subs"]["heads"] == [["Question 1a", "First piece."], ["Question 1 (b)", "Second piece."], ["Question 2", "All of it."]] and played["subs"]["holds"] == []
    assert played["subs"]["page"] == [["First piece.", "Second piece."], ["All of it."]]


def test_words_pasted_into_the_sheet_are_known_as_pasted(played):
    assert played["pastedIn"] is True


def test_a_page_opened_again_for_one_handed_in_before_says_so(played):
    assert played["before"][0]["says"] == ["You opened its page today 14:10. Canvas has the one you handed in before, and Noir has seen nothing newer there."] and played["before"][0]["buttons"] == ["Open it again"]


def test_the_open_sheet_follows_what_was_read_since_and_asks_no_place_again(played):
    assert played["heard"]["looks"] == [False]
    assert played["change"] == {"open": False, "route": "coursework"}


# ---------------------------------------------------------------- afterwards


def test_a_page_opened_and_nothing_handed_in_stands_first_on_home(played):
    not_in = played["now_not_in"]
    (row,) = [one for one in not_in["needs"] if "handed in yet" in one[0]]
    assert row[0] == "Essay draft isn't handed in yet" and row[1].startswith("You opened its page ") and "Canvas still has nothing from you" in row[1] and row[2] == ["Leave it", "Open it again"]
    assert not_in["needs"][0] == row and int(not_in["head"].split()[0]) == len(not_in["needs"])
    assert not_in["page"][0]["buttons"] == ["Open it again"] and not_in["page"][0]["says"] == [row[1]]
    assert played["fromHome"] == {"route": "coursework", "title": "Hand in Essay draft"} and played["dropped"]["ask"] == [{"ids": ["canvas:assignment:5"]}] and played["dropped"]["needs"] == len(not_in["needs"]) - 1
    assert played["now_waiting"]["page"][0]["says"] == ["You opened its page. Noir says so here when Canvas has it."] and not [one for one in played["now_waiting"]["needs"] if "handed in yet" in one[0]]
    assert played["ticked"] == [0, 0, 0, 1]  # ticked, put away, or of a term that is over; and brought up when it is none of these


def test_once_the_place_has_it_home_says_so_with_the_version(played):
    got = played["now_in"]
    assert got["news"][0][0] == "Canvas has Essay draft" and re.fullmatch(r"Handed in .+ · version 2 · ENGL 110", got["news"][0][1]) and played["newsLeads"] == "coursework"
    assert got["page"][0]["says"][0].startswith("Canvas has it. Handed in ") and got["page"][0]["says"][0].endswith(", version 2.") and got["page"][0]["buttons"] == ["Hand it in again"]
    assert not [one for one in got["needs"] if "handed in yet" in one[0]]


def test_coming_back_to_the_window_asks_only_where_something_was_opened(played):
    assert played["focusNothing"] == 0 and played["focus"] == 1


# ---------------------------------------------------------------- the helper


def test_the_helper_is_offered_after_a_press_and_says_what_it_is_before_it_is_switched_on(played):
    sheet = played["fillSheet"]
    assert sheet["title"] == hand_in.FILL["title"] and sheet["told"] == hand_in.FILL["told"] and sheet["warning"] == [hand_in.FILL["warning"]] and sheet["foot"][1] == {"label": "Switch it on", "off": True}
    assert played["fillTicked"][1]["off"] is False and played["fillOn"]["ask"] == [{"on": True, "agreed": True}]
    assert played["fillOn"]["title"] == "Add the helper to your browser, once" and len(played["fillOn"]["steps"]) >= 3 and played["fillOn"]["note"] == "Until it is there, your answer is copied as it is now."


def test_with_the_helper_the_sheet_says_how_its_filling_goes_and_stops_asking_once_it_is_over(played):
    helped = played["helped"]
    assert helped["title"] == "Your answer is on its way in" and helped["text"] == [hand_in.FILLED["filled"]] and helped["steps"] == [] and helped["offer"] == [] and helped["polls"] == 3 and helped["order"] == {"order": "c" * 32}
    assert helped["buttons"] == ["Copy it again", "Open the page again"]  # the copy is there whatever the page does
    assert played["person"] == {"text": [hand_in.FILLED["person"]], "polls": 1}


def test_settings_has_one_switch_for_it_off_until_they_agree(played):
    seen = played["set"]
    assert seen["off"]["on"] is False and "you paste it" in seen["off"]["text"][0] and seen["off"]["buttons"] == [] and seen["asks"] == {"title": hand_in.FILL["title"], "sent": 0}
    assert "Waiting for the helper" in seen["waiting"]["text"][0] and seen["waiting"]["buttons"] == ["How to add it"]
    assert "Ready for canvas.practice.example." in seen["ready"]["text"][0] and seen["ready"]["buttons"] == []
    assert seen["offAgain"]["sent"] == [{"on": False}] and seen["offAgain"]["shown"]["on"] is False and seen["onAgain"] == {"sent": 2, "toasts": ["Switched on. Noir's helper is in your browser already."]}
    assert "an older one" in seen["old"]["text"][0] and seen["old"]["buttons"] == ["How to add it"] and seen["notHere"] is None


def test_the_page_names_no_place_and_presses_nothing_for_them():
    script = (WEB / "handing.js").read_text(encoding="utf-8")
    code = "\n".join(line for line in script.splitlines() if not line.strip().startswith("//"))
    for never in ("Canvas", "Gradescope", "Panopto", "Chrome", "Edge", "Claude", "ChatGPT", "innerHTML", "window.open", "fetch("):
        assert never not in code, never
    assert "handing.js" in (WEB / "index.html").read_text(encoding="utf-8")


def test_a_drafts_formulas_are_drawn_and_told_from_money_the_same_way_on_both_sides(played):
    assert played["told"] == [[words, [list(one) for one in held]] for words, held in map(hand_in._hold, MATHS)]
    assert played["drawn"] == [["x^2"], ["x^2"]]  # on the sheet, and on the assignment's own page
    assert played["prose"] == "So x^2 is it, for $5 and $10.y_1one of n"
