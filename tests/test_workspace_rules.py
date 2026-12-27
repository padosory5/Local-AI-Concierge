"""AI in your courses, in the window (25 December 2026), to the five pictures the user said "Build it" to.

The page's own scripts, app.js included, are played with Node by workspace_rules.js, starting from what the real concierge/ai_rules.py
said of the practice run's made-up syllabuses. The listing is the practice Connections' and the draft's events the real engine's. Where
Node isn't installed those tests are skipped."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from concierge.ai_rules import AIRules, practice_reader
from concierge.connections import Connections
from tests.test_drafting import asked as a_draft
from tests.test_drafting import drafted, lectures, part
from tests.test_plan_runs import ABOUT
from tests.test_task_material import note
from tests.test_workspace_drafts import strip

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_rules.js")
WEB = Path(__file__).parent.parent / "concierge" / "ui" / "workspace" / "web"
SIX = ["Not in what I hand in", "It differs by assignment", "Only if I ask first", "Fine, if I say how I used it", "Fine", "No AI at all"]
OWN = {"lines": ["You may use ChatGPT for ideas only."], "mark": "m1"}
PARTS = [part("Question 1", "The narrator tells us less each time she comes back to the station."), part("Question 2", "The house stands for what nobody will say."), part("Question 3", "It ends on the weather.")]
LIGHT = "The narrator tells us less each time she comes back to the train station."
MODEL = ABOUT["model"]


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    root = tmp_path_factory.mktemp("rules")
    places = Connections(practice=True)
    listing = places.connect("canvas", "own", {"address": "canvas.school.test", "agreed": True})["listing"]
    rules = AIRules(None, places.ai_rules, practice_reader)
    rules.listing()
    rules._going.join(5)
    essay = next(one for one in listing["due"]["items"] if one["title"] == "Essay draft")
    _, _, events = drafted(a_draft([note("Instructions", "1. Say who.\n2. Say what.\n3. Say how it ends."), lectures(root)]), parts=PARTS)
    line = f"I used {MODEL}, through Noir, for a first draft of this. I kept its wording."
    before = [{"part": one["part"], "answer": one["answer"], "by": "noir"} for one in PARTS] + [{"part": "How I used AI", "answer": line, "by": "you"}]
    _, _, again = drafted(a_draft([note("Instructions", "1. Say who.\n2. Say what.\n3. Say how it ends."), lectures(tmp_path_factory.mktemp("again"))], before="x", note="Shorter", draft={"before": before}),
                          parts=[*PARTS, part("How I used AI", "I used nothing.")])
    block = lambda text: {"kind": "p", "level": 0, "runs": [{"t": text}]}  # noqa: E731
    numbered = {"found": "list", "questions": [{"label": "1", "blocks": [block("Does the narrator change?")]}, {"label": "2", "blocks": [block("What does the house stand for?")]}]}
    play = root / "play.json"
    play.write_text(json.dumps({"listing": listing, "told": rules.listing(), "sheets": {name: places.course("canvas", name) for name in ("BIO 201", "MATH 240", "ENGL 110")}, "events": strip(events), "again": strip(again), "freshId": essay["id"], "own": OWN, "numbered": numbered, "light": LIGHT, "about": ABOUT,
                                "here": {"here": True, "why": "", "keep": None, "starts": False}}), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


# ---------------------------------------------------------------- Home


def test_home_tells_each_courses_rule_once_and_what_only_the_user_can_say(played):
    home = played["home"]
    assert home["lines"] == [["BIO 201", "Only if you ask first", False], ["MATH 240", "Its syllabus doesn't say", False], ["ENGL 110", "Not in what you hand in", False], ["CHEM 238", "Read it with Noir", True]]
    assert re.fullmatch(r"Read from your syllabuses today \d\d:\d\d\. Say whether Noir read them right on each course's page\.", home["fine"][0])
    assert home["head"].startswith("1 thing needs you.") and home["count"] == ["Needs you1"]
    assert home["needs"] == [["CHEM 238: read its rule on AI with Noir", "Noir found the lines and isn't sure what they mean. It won't draft there until you say.", ["Read it"]]]
    after = played["gotIt"]
    assert after["lines"] == [] and after["fine"] == [] and after["seen"] == 1 and len(after["needs"]) == 1  # what needs them stays


def test_a_rule_whose_words_changed_comes_back_and_needs_them_again(played):
    changed = played["changed"]
    assert changed["lines"] == [["ENGL 110", "Not in what you hand in", False]] and changed["head"].startswith("2 things need you.")
    assert changed["needs"][0] == ["BIO 201: its rule on AI changed", "It won't draft there until you say what the new words allow.", ["Read it"]]
    assert played["changedSheet"]["text"] == ["These words changed since you said “Fine”. Read them and say again."]


def test_a_course_whose_rule_is_still_being_read_or_was_never_read_says_so(played):
    assert played["homeOdd"] == [["BIO 201", "No AI at all", False], ["MATH 240", "No syllabus read", False], ["ENGL 110", "Noir is reading it", False]] and played["homeOddNeeds"] == []


# ---------------------------------------------------------------- the question


def test_the_question_shows_the_words_and_six_answers_with_none_picked(played):
    sheet = played["sheet"]
    assert sheet["title"] == "What does CHEM 238 let you use AI for?" and sheet["quote"][0].startswith("What you may use AI for changes") and sheet["from"][0].startswith("From its syllabus at Canvas, read today ")
    assert sheet["text"] == ["Noir isn't sure what this means for drafts. You read it and say."] and [one[0] for one in sheet["picks"]] == SIX
    assert {one[2] for one in sheet["picks"]} == {"false"} and sheet["foot"] == [{"label": "Not now"}, {"label": "Save", "off": True}] and sheet["note"].startswith("Only you can say this.")
    assert played["nothingPicked"] == {"said": 0, "open": True}
    assert [one[0] for one in played["picked"]["picks"] if one[2] == "true"] == ["It differs by assignment"] and played["picked"]["foot"][1]["off"] is False  # the last pick stands alone


def test_not_now_says_nothing_a_refusal_stays_open_and_an_answer_is_kept(played):
    assert played["notNow"] == {"said": 0, "needs": 1} and played["refused"] == {"open": True, "off": False, "toasts": ["Pick one of the answers first."]}
    saved = played["saved"]
    assert saved["said"] == {"course": "CHEM 238", "answer": "differs"} and saved["open"] is False and saved["home"]["needs"] == [] and ["CHEM 238", "It differs by assignment", False] in saved["home"]["lines"]


# ---------------------------------------------------------------- a course's page


def test_a_courses_page_leads_with_its_rule_in_the_instructors_words_and_what_it_means(played):
    page = played["pages"]["read"]
    assert page["heads"][0] == "AI in this course" and page["air"]["quote"][0].endswith("Anything you hand in has to be written by you, start to finish.")
    assert page["air"]["rows"] == [["Ask Noir about a reading, or have it quiz you", "Fine", False], ["Have Noir draft what you hand in", "Not allowed, so Noir won't", True]]
    assert page["air"]["says"] == ["Did Noir read that right?"] and page["air"]["buttons"][-2:] == ["It says something else", "That's right"]
    right = played["right"]
    assert right["said"] == {"course": "ENGL 110", "answer": "study"} and right["page"]["air"]["says"] == ["You said Noir read it right on 12 Jan."] and right["page"]["air"]["buttons"][-1] == "Change it"
    assert played["changing"]["text"] == ["You said “Not in what I hand in”. Say what it is now."] and {one[2] for one in played["changing"]["picks"]} == {"false"}


def test_each_way_a_course_can_stand_is_said_as_it_is(played):
    pages = {name: one["air"] for name, one in played["pages"].items()}
    assert pages["silent"]["says"] == ["Noir found nothing about AI in its syllabus.", "If your instructor told you something, say it here."] and pages["silent"]["buttons"] == ["Say what it allows"]
    assert pages["unread"]["says"][0] == "Its syllabus links to Syllabus.pdf and Policies.pdf, which Noir hasn't read." and pages["unknown"]["says"][0] == "Noir hasn't read a syllabus for this course."
    assert pages["unsure"]["rows"] == [] and pages["unsure"]["says"] == ["Noir isn't sure what this means for drafts. It won't draft here until you say."] and pages["reading"]["says"] == ["Noir is reading what it means."]
    assert pages["say"]["rows"][1][1] == "Fine, and you say how you used it" and pages["say"]["says"] == ["You said “Fine, if you say how” on 12 Jan."]
    assert [one[2] for one in pages["none"]["rows"]] == [True, True] and pages["none"]["from"][0].startswith("From its syllabus and the page “Policies” at Canvas")
    assert pages["none"]["quote"] == [" ".join(f"Sentence {n} on AI." for n in range(1, 6))] and played["wholeRule"] == [" ".join(f"Sentence {n} on AI." for n in range(1, 10))]


def test_a_course_that_wants_to_be_asked_first_waits_for_their_word_that_the_instructor_agreed(played):
    before, after = played["pages"]["asked"]["air"], played["pages"]["agreed"]["air"]
    assert before["rows"][1][1] == "Not until your instructor agreed" and "My instructor agreed" in before["buttons"]
    assert played["agreed"] == [{"course": "BIO 201"}] and after["rows"][1][1] == "Fine, your instructor agreed" and "My instructor agreed" not in after["buttons"]


# ---------------------------------------------------------------- Draft it


def test_draft_it_puts_the_question_first_and_goes_on_only_with_an_answer_that_allows_it(played):
    assert played["offered"] == ["Draft it", "Open", "Ignore"] and played["firstAsked"]["confirms"] == 0
    assert played["firstAsked"]["sheet"]["text"] == ["Noir takes this to mean “Not in what I hand in”. You read it and say."]
    assert played["leftOpen"] == {"asked": 1, "briefs": 0, "confirms": 0, "spaces": 0, "route": "home"}
    went = played["goesOn"]
    assert [one["title"] for one in went["confirms"]] == ["Make a Space for ENGL 110?", "Draft Essay draft?"] and "You said AI is fine here. Nothing is handed in." in went["confirms"][1]["text"]
    assert went["brief"] == [["ENGL 110", "canvas:assignment:5", True]]  # the app's side is told which course and which thing, and holds it to the same
    assert played["saidNo"] == {"briefs": 0, "confirms": 0, "row": ["Start on it", "Open", "Ignore"]}


def test_where_nothing_was_found_or_read_a_draft_starts_as_before_and_the_question_says_so(played):
    assert played["silent"]["dialogs"] == 0 and "Noir found nothing about AI in ENGL 110's syllabus." in played["silent"]["text"] and played["silent"]["briefs"] == 1
    assert played["unread"]["dialogs"] == 0 and "Noir hasn't read a syllabus for ENGL 110, so it can't say what it allows." in played["unread"]["text"]


def test_where_drafts_are_not_allowed_the_assignment_says_so_and_offers_what_noir_can_do(played):
    assert "Draft it" not in played["rowNo"] and played["tabNo"] == "Your answer"
    no = played["no"]
    assert no["air"][0]["from"] == ["ENGL 110's rule, from its syllabus · you said Noir read it right on 12 Jan"] and no["air"][0]["says"] == ["So Noir doesn't draft this one. It can still help you get ready to write it:"]
    assert no["buttons"] == ["Explain what it wants", "Quiz me on it", "change it for ENGL 110"]  # and no way to draft it anyway
    assert no["ask"][0]["off"] == [False] and no["ask"][0]["quiet"][-1].endswith("Asking is fine in this course.")
    assert played["chip"] == [{"course": "ENGL 110", "thing": "canvas:assignment:5", "question": True, "asks": "Explain what this asks for, in plain words. Don't answer it.", "draft": False}]
    assert played["changeFrom"]["title"] == "What does ENGL 110 let you use AI for?" and "Draft it" in played["allowedNow"]["buttons"] and played["allowedNow"]["air"] == []


def test_with_numbered_questions_each_is_shown_with_no_box_waiting_for_an_answer(played):
    assert played["numbered"]["tabs"] == ["What it asks", "Questions (on)"] and played["numbered"]["questions"] == 2 and played["numbered"]["waiting"] == 0
    assert played["numbered"]["buttons"][0] == "Explain what question 1 wants"


def test_ask_first_holds_the_draft_until_they_say_the_instructor_agreed(played):
    assert "Draft it" not in played["rowAsk"] and "Draft it" not in played["askFirst"]["buttons"] and "My instructor agreed" in played["askFirst"]["buttons"]
    assert played["askThen"]["agreed"] == [{"course": "ENGL 110"}] and "Draft it" in played["askThen"]["page"]["buttons"] and "You said AI is fine here now that your instructor agreed." in played["askText"]


def test_with_no_ai_at_all_there_is_no_draft_no_start_and_the_ask_box_is_off(played):
    assert played["rowNone"] == ["Open", "Ignore"] and played["none"]["acts"] == ["Open in Canvas", "Ignore"] and played["none"]["buttons"] == ["change it for ENGL 110"]
    assert played["none"]["air"][0]["says"] == ["So Noir doesn't draft this one, and answers no questions about it."]
    assert played["none"]["ask"] == [{"quiet": ["You said ENGL 110 allows no AI at all, so Noir answers nothing here. If that changed, change it on the course's page."], "off": [True], "go": [True]}]


def test_a_spaces_own_box_goes_off_too_and_what_was_asked_stays(played):
    assert played["space"]["before"][0]["off"] == [False] and played["space"]["before"][0]["go"] == [False]
    assert played["space"]["none"] == [{"off": [True], "go": [True], "quiet": "You said BIO 201 allows no AI at all, so Noir answers nothing here. If that changed, change it on the course's page."}]


def test_where_it_differs_each_assignment_is_asked_about_by_itself(played):
    assert "Draft it" in played["rowDiffers"] and played["differs"]["buttons"] == ["Say what it allows"]
    assert [one[0] for one in played["differsSheet"]["picks"]] == ["Not in what I hand in", "Only if I ask first", "Fine, if I say how I used it", "Fine"]
    said = played["differsSaid"]
    assert said["said"] == {"course": "ENGL 110", "answer": "fine", "thing": "canvas:assignment:5", "mark": ""} and said["page"]["buttons"] == ["Draft it", "Change it"]


def test_an_assignments_own_words_come_before_what_its_course_allows(played):
    own = played["own"]
    assert own["air"][0]["quote"] == OWN["lines"] and own["buttons"] == ["Say what it allows"] and played["ownSheet"]["quote"] == OWN["lines"]
    assert played["ownNo"]["tabs"][1] == "Your answer (on)" and played["ownNo"]["buttons"][-1] == "change it for this one" and "Draft it" not in played["ownAsk"]["buttons"]
    assert played["ownAgreed"]["agreed"] == [{"course": "ENGL 110", "thing": "canvas:assignment:5"}] and "Draft it" in played["ownAgreed"]["page"]["buttons"]
    assert played["ownChanged"]["air"][0]["quote"] == ["No AI on this one."] and "Draft it" not in played["ownChanged"]["buttons"]  # its words changed: what was said no longer stands
    home = played["ownFromHome"]
    assert home["briefs"] == 0 and home["sheet"]["title"] == "What does Essay draft let you use AI for?" and home["then"]["briefs"] == 1 and "how you used it, for this one." in home["then"]["text"]


def test_a_course_that_allows_less_since_comes_before_an_earlier_yes_for_one_with_no_words_of_its_own(played):
    # As the app's side holds it (AIRules.hold): the later of the two, unless the assignment says something itself.
    assert played["since"] == {"later": "none", "study": "no", "earlier": "", "ownWords": "", "more": ""}


def test_two_things_a_place_numbers_apart_are_never_one_by_their_name(played):
    # Two "Peer review"s of one course: the checked draft of the first was ready to go into the second's page.
    assert played["same"] == {"itself": True, "another": False, "place": True, "both": False, "through": True}


# ---------------------------------------------------------------- saying how it was used


def test_the_line_that_says_how_ai_was_used_is_true_to_the_drafts_own_record(played):
    credit = played["credit"]
    begins = f"I used {MODEL}, through Noir, for a first draft of this."
    assert played["whileWritten"] == 0 and credit["first"]["head"] == "ENGL 110 wants you to say how you used AI" and credit["first"]["line"] == f"{begins} I kept its wording."
    assert credit["edited"]["line"] == f"{begins} I edited Question 1, and kept Question 2 and Question 3 as drafted."
    assert credit["rewrote"]["line"] == f"{begins} I rewrote Question 2, edited Question 1 and kept Question 3 as drafted." and credit["copied"] == credit["rewrote"]["line"]
    assert credit["fine"] is None  # and only where the course wants it said
    assert credit["questions"] == f"{begins} I kept its wording. I also asked Noir questions about it."


def test_it_is_added_as_a_part_of_their_own_and_offered_again_only_when_the_draft_moved_on(played):
    credit = played["credit"]
    added = credit["added"]
    assert credit["typed"].endswith("I checked it with a friend.") and added["last"] == credit["typed"] and added["card"] is None and added["state"] == "review"
    assert added["parts"][-1] == ["How I used AI", "you"] and "## How I used AI (yours)" in added["text"] and added["learned"] == 2  # and teaches nothing of how they write
    assert credit["moved"]["head"] == "Your draft changed since you said how you used AI" and credit["moved"]["buttons"] == ["Copy it", "Put it in place"]
    assert credit["moved"]["line"].endswith("I rewrote Question 2 and Question 3, and edited Question 1.")
    assert credit["replaced"]["card"] is None and [one[0] for one in credit["replaced"]["parts"]].count("How I used AI") == 1 and credit["replaced"]["state"] == "approved" and credit["replaced"]["task"] == "completed"


def test_added_to_a_checked_draft_it_makes_their_own_checked_version_and_keeps_noirs(played):
    checked = played["credit"]["checked"]
    assert checked["states"] == [["earlier", 3], ["approved", 4]] and checked["state"] == "approved" and checked["edited"] is True


def test_sent_back_the_line_is_theirs_word_for_word_and_a_second_call_is_said(played):
    credit = played["credit"]
    assert credit["same"] is None and credit["sent"][-1] == {"part": "How I used AI", "answer": credit["first"]["line"], "by": "you"}
    again = credit["again"]
    assert again["parts"][-1] == ["How I used AI", "you"] and again["last"] == credit["first"]["line"]
    assert again["head"] == "Your draft changed since you said how you used AI" and again["line"] == f"I used {MODEL}, through Noir, for a first draft of this and to write it again with changes I asked for. I kept its wording."


def test_a_draft_made_before_they_said_no_is_kept_and_no_more_is_written_of_it(played):
    page = played["draftNotAllowed"]
    assert page["tabs"][1] == "The draft (on)" and page["air"][0]["says"] == ["This draft was written before you said so. Noir writes no more of it."] and page["air"][0]["buttons"] == []


# ---------------------------------------------------------------- the page itself


def test_with_an_apps_side_that_cannot_say_everything_is_as_it_was(played):
    bare = played["bare"]
    assert bare["home"]["lines"] == [] and bare["home"]["needs"] == [] and bare["row"] == ["Draft it", "Open", "Ignore"] and "AI in this course" not in bare["page"]


def test_the_page_names_no_place_plan_or_company_of_its_own():
    script = (WEB / "rules.js").read_text(encoding="utf-8")
    assert not re.search(r"canvas|gradescope|panopto|claude|chatgpt|openai|anthropic", script, re.IGNORECASE)
    assert "innerHTML" not in script and "setInterval" not in script
    assert '<script src="rules.js"></script>' in (WEB / "index.html").read_text(encoding="utf-8")


def test_the_rules_are_asked_for_once_there_is_a_program_to_ask_and_not_before():
    if not NODE:
        pytest.skip("Node is not installed")
    done = subprocess.run([NODE, "-e", """
      const vm = require("vm"), fs = require("fs");
      let inside = false, asked = 0;
      const store = { inApp: () => inside, api: () => ({ ai_rules: async () => { asked += 1; return { courses: [], things: {} }; } }), on() {} };
      const window = { noir: { store, kit: {}, due: {}, app: { render() {} }, connections: {}, giving: {}, reading: {}, blocks: {}, review: {} } };
      vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), vm.createContext({ window, console, Date, setTimeout }));
      (async () => { await window.noir.rules.ensure(); const before = asked; inside = true; await window.noir.rules.ensure(); await window.noir.rules.ensure(); process.stdout.write(JSON.stringify([before, asked])); })();
    """, str(WEB / "rules.js")], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == [0, 1]


def test_what_was_made_under_a_courses_old_name_is_held_to_its_rule(played):
    assert played["renamed"] == {"off": True, "other": False}
