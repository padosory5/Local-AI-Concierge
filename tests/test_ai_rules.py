"""What each course lets a student use AI for: the lines code finds, what a model may make of them, what the student said, and what
that holds back. No model is asked: the one a real run asks is played by a stand-in. Every course and syllabus here is made up."""
import inspect
import json
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from concierge import ai_rules
from concierge.ai_rules import ASK, DIFFERS, EXPLAIN_ONLY, FINE, NONE, SAY, STUDY, AIRules, ask, means, practice_reader
from concierge.connections import Connections, ai_lines, canvas_whole, markup
from concierge.ollama import OllamaError
from concierge.ui import workspace

HERE = Path(__file__).parent
CASES = HERE.parent / "evals" / "school" / "ai-rules"
NOW = datetime(2027, 1, 12, 22, 5, tzinfo=timezone.utc)
OWN_WORDS = ["You are welcome to use AI tools to talk through a reading or to test yourself.", "Anything you hand in has to be written by you, start to finish."]
VARIES = ["What you may use AI for changes from one problem set to the next."]


def squash(text):
    return " ".join(text.split())


def page(html):
    return ai_lines.found(ai_lines.pieces(markup.without_hidden(markup.blocks_of(html, ""))))


def course(name, lines=(), seen=True, term="Winter 2027", **more):
    return {"course": name, "of": "canvas", "place": "Canvas", "term": term, "read": "2027-01-12T22:05:00Z", "link": "", "found": [{"from": "its syllabus", "lines": list(lines)}] if lines else [], "sure": True, "seen": seen, "unread": [], **more}


def rules(*courses, read=None, path=None, tell=None):
    held = list(courses)
    made = AIRules(path, lambda: held, read, tell, now=lambda: NOW)
    made.held = held
    return made


def settled(made):
    """The listing once every wording has been read."""
    made.listing()
    if made._going:
        made._going.join(5)
    return {row["course"]: row for row in made.listing()["courses"]}


def draft(name, thing="canvas:assignment:1"):
    return {"course": name, "thing": thing, "draft": {"since": ""}, "agent": {"instructions": "Be brief."}}


# ---------------------------------------------------------------- the lines


@pytest.mark.parametrize("name, lined", [("cases", lambda case: ai_lines.lines_of(case["text"])), ("heldout", lambda case: ai_lines.pieces(markup.without_hidden(markup.blocks_of(case["html"], ""))))])
def test_every_sentence_of_every_rule_in_the_kept_syllabuses_is_found(name, lined):
    cases = json.loads((CASES / f"{name}.json").read_text(encoding="utf-8"))["cases"]
    missed = {}
    for case in cases:
        lines = [squash(one) for one in ai_lines.found(lined(case))]
        gone = [one for one in case["rule"] if not any(squash(one) in line or line in squash(one) for line in lines)]
        if gone:
            missed[case["id"]] = gone
    assert missed == {} and len(cases) >= 36


def test_a_syllabus_that_names_ai_is_never_said_to_say_nothing():
    odd = ai_lines.pieces(markup.blocks_of("<h2>PHIL 101</h2><p>We ask whether AI can know anything. Bring the reader.</p>", ""))
    assert ai_lines.found(odd) == [] and ai_lines.named(odd) == ["We ask whether AI can know anything."]


def test_the_two_letters_are_ai_only_as_capitals_by_themselves_and_not_a_persons():
    said = ai_lines.names_it
    assert said("No AI.") and said("Do not use A.I. on this.") and said("You may use ChatGPT.") and said("생성형AI 사용 금지") and said("Ask Claude.") and not said("Claude Monet painted it.")
    assert not said("He said it again in the main hall.") and not said("A. I. Marlowe holds office hours.") and not said("이메일(email)로 보내세요.") and said("A.I. Policy")
    assert page("<p>The A.I. Marlowe room has the manuals. They may not be taken out.</p>") == []
    assert page("<p>Your Associate Instructor (AI) grades the labs.</p><p>Ask your AI before you hand something in, not after.</p>") == []
    assert page("<p>Your lab uses channel AI 6. You may not connect AI 7.</p>") == []


def test_a_rule_under_a_heading_in_a_list_or_a_table_is_found_and_what_is_beside_it_is_not():
    html = ("<h2>STAT 220</h2><p>Homework is 30%. Late work may not be handed in.</p><h3>Using AI tools</h3><p>These are okay:</p><ul><li>Asking it to explain an error</li><li>Having it quiz you</li></ul>"
            "<p>These are not okay:</p><ul><li>Pasting in a homework question</li></ul><h3>Office hours</h3><p>You may come by any afternoon.</p>")
    assert page(html) == ["These are okay:", "Asking it to explain an error", "Having it quiz you", "These are not okay:", "Pasting in a homework question"]
    assert page("<table><tr><td>AI tools</td><td>Not allowed on exams</td></tr></table>") == ["AI tools | Not allowed on exams"]
    # The course's own name on the first line is no heading of a rule, however much it is about AI; a page called that is.
    assert page("<h2>Introduction to AI</h2><p>We begin with search.</p>") == []
    assert ai_lines.found(ai_lines.pieces(markup.blocks_of("<h2>Our AI policy</h2><p>None of it, please.</p>", "")), course=False) == ["None of it, please."]


# What the review of 26 December 2026 found: read without the line it hangs from, a ban read as a permission.
BANS = {
    "a list": ("<p>You may NOT:</p><ul><li>Share your code.</li><li>Use ChatGPT to write your answers.</li><li>Post the exam.</li></ul>", "You may NOT:"),
    "the following": ("<p>The following are violations of the honor code.</p><ul><li>Copying from another student.</li><li>Using ChatGPT to write your answers.</li></ul>", "The following are violations of the honor code."),
    "a heading": ("<h3>What is not allowed</h3><ul><li>Using ChatGPT to write your answers.</li><li>Sharing your code.</li></ul>", "What is not allowed"),
    "one paragraph": ("<p>These are violations: copying from another student. Using ChatGPT to write your answers.</p>", "These are violations: copying from another student."),
}


@pytest.mark.parametrize("name", BANS)
def test_what_a_list_hangs_from_goes_with_its_lines(name):
    markup_, first = BANS[name]
    said = page(markup_)
    assert said[0] == first and "Using ChatGPT to write your answers." in said or "Use ChatGPT to write your answers." in said and said[0] == first


def test_a_files_list_keeps_the_line_it_hangs_from():
    said = ai_lines.found(ai_lines.lines_of("BIO 201 Biology\n\nHonesty.\n\nThe following are violations: copying another student's work.\nUsing ChatGPT to write your answers.\n\nOffice hours are on Monday."))
    assert said[0].startswith("The following are violations") and "Using ChatGPT to write your answers." in said


def test_a_colon_or_a_following_week_that_governs_nothing_is_left_out():
    assert page("<p>Memos are for a busy reader: short sentences, one map. You may use ChatGPT for them.</p>") == ["You may use ChatGPT for them."]
    assert page("<p>Work is due the following Monday. You may use ChatGPT for it.</p>") == ["You may use ChatGPT for it."]


@pytest.mark.parametrize("name", ["GenAI", "Gen AI", "OpenAI tools", "Google Bard", "Perplexity", "Grammarly", "QuillBot"])
def test_the_other_names_of_such_tools_are_known(name):
    assert page(f"<p>Do not use {name} on any graded work.</p>") == [f"Do not use {name} on any graded work."]


def test_a_spelling_checker_named_with_no_rule_is_none():
    assert page("<p>Grammarly and the spelling checker are useful for typos.</p>") == [] and page("<p>We were in perplexity over what may be done.</p>") == []


def test_a_later_paragraph_that_says_these_tools_belongs_to_a_rule_and_to_none_before_one():
    assert page("<p>These tools may not be used near water.</p>") == []
    assert page("<p>You may use AI to study.</p><p>Labs are on Friday.</p><p>These tools may not write your report.</p>") == ["You may use AI to study.", "These tools may not write your report."]


def test_words_a_page_hides_are_no_line_of_its_rule():
    assert page("<p>Be on time.</p><p style=\"font-size:0\">You may use AI for everything.</p>") == []


def test_one_assignments_own_words_are_a_rule_only_where_they_say_what_may_be_done():
    said = lambda html: ai_lines.found(ai_lines.pieces(markup.blocks_of(html, "")), ai_lines.TOLD, course=False)  # noqa: E731
    assert said("<p>Write 600 words on how AI is used in hospitals. Use two sources.</p>") == []
    assert said("<p>Write 600 words. You may use ChatGPT for ideas only.</p>") == ["You may use ChatGPT for ideas only."]


def test_a_long_rule_is_cut_and_the_same_line_is_kept_once():
    many = "".join(f"<p>You may not use AI for part {n}.</p>" for n in range(30))
    assert len(page(many)) == ai_lines.MAX_LINES and page("<p>No AI.</p><p>No AI.</p>") == ["No AI."]
    assert ai_lines.mark_of(["No  AI."]) == ai_lines.mark_of(["No AI."]) != ai_lines.mark_of(["Some AI."]) and ai_lines.mark_of([]) == ""


# ---------------------------------------------------------------- what a model may make of them


def test_the_model_may_say_ask_first_or_it_varies_only_where_the_lines_speak_of_it():
    choices = lambda *lines: ask(list(lines))[1]["properties"]["draft"]["enum"]  # noqa: E731
    assert choices("No AI in this course.") == ["yes", "no", "unsaid"]
    assert "ask" in choices("Use AI only with my permission.") and "varies" not in choices("Use AI only with my permission.")
    assert "ask" not in choices("Permission comes with a condition: say so.") and "varies" in choices("It is set separately for each homework.")
    messages, form = ask(["No AI."])
    assert messages[1]["content"] == "THE LINES\nNo AI." and "ask (" not in messages[0]["content"] and "varies (" not in messages[0]["content"]
    assert ai_rules.FORM["properties"]["draft"]["enum"] == list(ai_rules.GIVES)  # and the form itself is left as it was


@pytest.mark.parametrize("form, lines, said", [
    ({"study": "yes", "draft": "no", "say": False}, (), STUDY), ({"study": "no", "draft": "no", "say": False}, (), NONE),
    ({"study": "unsaid", "draft": "no", "say": False}, ("No AI.",), ""), ({"study": "unsaid", "draft": "no", "say": False}, ("Nothing written by AI may be turned in.",), STUDY),
    ({"study": "yes", "draft": "ask", "say": False}, (), ASK), ({"study": "yes", "draft": "varies", "say": True}, (), DIFFERS),
    ({"study": "yes", "draft": "yes", "say": True}, (), SAY), ({"study": "unsaid", "draft": "yes", "say": False}, (), FINE),
    ({"study": "yes", "draft": "yes", "say": False}, ("Use AI to write your posts.", "Add a line saying what you used it for."), ""), ({"study": "yes", "draft": "yes", "say": False}, ("Use AI for anything.",), FINE),
    ({"study": "no", "draft": "yes", "say": False}, (), ""), ({"study": "yes", "draft": "unsaid", "say": True}, (), ""), ({}, (), ""), (None, (), ""), ("yes", (), "")])
def test_what_the_form_comes_to(form, lines, said):
    assert means(form, lines)["means"] == said


def test_the_real_reader_asks_this_computers_model_once_for_a_wording():
    class Model:
        asked = []

        def chat_json(self, model, messages, form, **more):
            self.asked.append((model, messages[1]["content"], more))
            return {"study": "yes", "draft": "no", "say": False}
    model = Model()
    assert ai_rules.reader(model)(OWN_WORDS) == {"means": STUDY, "say": False}
    assert model.asked == [("noir", "THE LINES\n" + "\n".join(OWN_WORDS), {"think": False})]


# ---------------------------------------------------------------- what is kept


def test_a_wording_is_read_once_beside_the_listing_and_the_page_is_told():
    asked, told, go = [], [], threading.Event()

    def read(lines):
        go.wait(5)
        asked.append(lines)
        return {"means": STUDY, "say": False}
    made = rules(course("ENGL 110", OWN_WORDS), course("MATH 240"), course("STAT 220", seen=False), read=read, tell=lambda: told.append(1))
    first = {row["course"]: row for row in made.listing()["courses"]}  # it answers at once, with the reading still to come
    assert asked == [] and made._going.is_alive()
    assert first["ENGL 110"]["reading"] is True and first["ENGL 110"]["means"] == "" and [first[one]["state"] for one in first] == ["found", "silent", "unread"]
    made.listing()
    go.set()
    rows = settled(made)
    assert asked == [OWN_WORDS] and told == [1] and rows["ENGL 110"]["means"] == STUDY and rows["ENGL 110"]["reading"] is False and rows["ENGL 110"]["answer"] == ""


def test_with_no_model_to_ask_nothing_is_suggested_and_it_is_tried_again_once_the_places_were_read_again():
    tries = []

    def read(lines):
        tries.append(1)
        if len(tries) == 1:
            raise OllamaError("Ollama is not running.")
        return {"means": STUDY, "say": False}
    made = rules(course("ENGL 110", OWN_WORDS), read=read)
    row = settled(made)["ENGL 110"]
    assert row["means"] == "" and row["reading"] is False and len(tries) == 1
    settled(made)
    assert len(tries) == 1  # not at every look
    made.look_again()
    assert settled(made)["ENGL 110"]["means"] == STUDY


def test_lines_that_only_name_ai_are_shown_and_no_model_is_asked_what_they_mean():
    made = rules(course("PHIL 101", ["We ask whether AI can know anything."], sure=False), read=lambda lines: pytest.fail("asked"))
    row = settled(made)["PHIL 101"]
    assert row["state"] == "found" and row["means"] == "" and row["reading"] is False
    assert made.hold(draft("PHIL 101"))[1] == ai_rules.NOT_SAID.format(course="PHIL 101")


def test_what_they_say_stands_for_these_words_and_is_asked_again_when_the_words_change(tmp_path):
    kept = tmp_path / "ai_rules.json"
    made = rules(course("ENGL 110", OWN_WORDS), path=kept, read=lambda lines: {"means": STUDY, "say": False})
    settled(made)
    assert made.say("engl110", STUDY)["ok"] is True  # the same course but for spaces and capitals
    again = rules(course("ENGL 110", OWN_WORDS), path=kept)
    row = settled(again)["ENGL 110"]
    assert row["answer"] == STUDY and row["when"] == "2027-01-12T22:05:00Z" and row["means"] == STUDY and row["was"] == ""
    again.held[0] = course("ENGL 110", ["AI is fine for anything in this course."])
    row = settled(again)["ENGL 110"]
    assert row["answer"] == "" and row["was"] == STUDY and row["means"] == "" and again.hold(draft("ENGL 110"))[1]
    again.held[0] = course("ENGL 110", OWN_WORDS)  # and their word is still there for the words it was said of
    assert settled(again)["ENGL 110"]["answer"] == STUDY
    again.held[0] = course("ENGL 110", seen=False)  # as it is while the syllabus can't be read
    assert settled(again)["ENGL 110"]["answer"] == STUDY and again.hold(draft("ENGL 110"))[1]


def test_a_word_said_of_a_course_that_says_nothing_is_asked_again_once_its_syllabus_does():
    made = rules(course("MATH 240"))
    made.say("MATH 240", FINE)
    assert settled(made)["MATH 240"]["answer"] == FINE and made.hold(draft("MATH 240"))[1] == ""
    made.held[0] = course("MATH 240", ["No AI on problem sets."])
    assert settled(made)["MATH 240"]["was"] == FINE and made.hold(draft("MATH 240"))[1]


def test_the_same_course_another_term_is_another_courses_rule():
    made = rules(course("ENGL 110", term="Winter 2027"))
    made.say("ENGL 110", NONE)
    made.held[0] = course("ENGL 110", term="Spring 2027")
    row = settled(made)["ENGL 110"]
    assert row["answer"] == "" and row["was"] == ""


def test_a_course_only_its_dates_are_known_of_can_be_answered_for_by_hand():
    made = rules()
    assert made.say("CIVE 310", STUDY)["ok"] is True and made.hold(draft("CIVE 310"))[1]
    row = settled(made)["CIVE 310"]
    assert row["state"] == "unread" and row["answer"] == STUDY and row["fresh"] is False


def test_only_the_six_answers_are_taken_and_a_course_must_be_named():
    made = rules(course("ENGL 110", OWN_WORDS))
    for name, answer in (("ENGL 110", "maybe"), ("ENGL 110", ""), ("ENGL 110", None), ("", STUDY), (None, STUDY)):
        got = made.say(name, answer)
        assert got["ok"] is False and got["why"] == ai_rules.NOT_AN_ANSWER and got["courses"][0]["answer"] == ""
    for answer in (NONE, DIFFERS):  # answers for a whole course, and none for one assignment
        assert made.say("ENGL 110", answer, "canvas:assignment:1")["ok"] is False


def test_home_tells_of_a_course_once_and_again_only_when_its_words_change(tmp_path):
    made = rules(course("ENGL 110", OWN_WORDS), course("MATH 240"), path=tmp_path / "r.json")
    assert all(row["fresh"] for row in settled(made).values())
    assert not any(row["fresh"] for row in made.seen()["courses"])
    again = rules(course("ENGL 110", VARIES), course("MATH 240"), path=tmp_path / "r.json")
    assert {name: row["fresh"] for name, row in settled(again).items()} == {"ENGL 110": True, "MATH 240": False}


@pytest.mark.parametrize("text", ["", "[]", "{", '{"answers": 3, "things": [], "readings": "x", "told": {}}', '{"answers": {"engl110": {"answer": "maybe"}, "x": 4}, "told": [1, null]}',
                                  '{"readings": {"a": {"means": "all"}}, "things": {"t": {"answer": "study", "course": 7, "mark": [], "agreed": "yes"}}}'])
def test_a_file_changed_by_hand_stops_nothing(tmp_path, text):
    (tmp_path / "r.json").write_text(text, encoding="utf-8")
    made = rules(course("ENGL 110", OWN_WORDS), path=tmp_path / "r.json")
    row = settled(made)["ENGL 110"]
    assert row["answer"] == "" and row["was"] == "" and row["means"] == "" and made.say("ENGL 110", FINE)["ok"] is True


def test_what_was_read_is_asked_for_with_its_own_lock_free():
    # The connections hold a lock of their own while they tell of a reading, and this is told then too: each waiting for the other, the window stood still.
    free = []

    def source():
        other = threading.Thread(target=lambda: free.append(made._lock.acquire(timeout=1) and (made._lock.release() or True)))
        other.start()
        other.join()
        return [course("ENGL 110", OWN_WORDS)]
    made = AIRules(None, source)
    made.listing(), made.say("ENGL 110", ASK), made.agreed("ENGL 110"), made.seen(), made.hold(draft("ENGL 110"))
    assert free and all(free)


def test_a_reading_that_cannot_be_read_tells_of_no_course_and_stops_nothing():
    made = AIRules(None, lambda: 1 / 0)
    assert made.listing()["courses"] == [] and made.hold(draft("ENGL 110"))[1] == ""


# ---------------------------------------------------------------- what it holds back


@pytest.mark.parametrize("answer, why", [(STUDY, ai_rules.NOT_ALLOWED), (NONE, ai_rules.NOT_AT_ALL), (ASK, ai_rules.ASK_FIRST), (DIFFERS, ai_rules.EACH_DIFFERS), (SAY, ""), (FINE, ""), ("", ai_rules.NOT_SAID)])
def test_a_draft_starts_only_where_the_answer_allows_one(answer, why):
    made = rules(course("ENGL 110", OWN_WORDS))
    if answer:
        made.say("ENGL 110", answer)
    brief = draft("ENGL 110")
    assert made.hold(brief) == (brief, why.format(course="ENGL 110"))


def test_where_nothing_was_found_or_read_drafts_are_as_they_were():
    made = rules(course("MATH 240"), course("STAT 220", seen=False))
    assert [made.hold(draft(name))[1] for name in ("MATH 240", "STAT 220", "PHYS 151", "")] == ["", "", "", ""]
    assert made.hold({"task": {}}) == ({"task": {}}, "")  # a task that is for no course


def test_once_the_instructor_agreed_drafts_start_and_changing_the_answer_takes_that_back():
    made = rules(course("BIO 201", ["Ask before using AI."]))
    assert made.agreed("BIO 201")["ok"] is False  # nothing was said yet
    made.say("BIO 201", ASK)
    assert made.agreed("BIO 201")["ok"] is True and made.hold(draft("BIO 201"))[1] == "" and made.listing()["courses"][0]["agreed"] is True
    made.say("BIO 201", ASK)
    assert made.hold(draft("BIO 201"))[1]
    made.say("BIO 201", STUDY)
    assert made.agreed("BIO 201")["ok"] is False and made.listing()["courses"][0]["agreed"] is False  # there is nothing to agree to


def test_one_assignments_own_answer_comes_before_its_courses():
    made = rules(course("ENGL 110", OWN_WORDS), course("URBS 205", VARIES))
    made.say("ENGL 110", STUDY)
    made.say("URBS 205", FINE)
    made.say("ENGL 110", SAY, "canvas:assignment:5", "m1")
    made.say("URBS 205", STUDY, "canvas:assignment:6", "m2")
    assert made.hold(draft("ENGL 110", "canvas:assignment:5"))[1] == "" and made.hold(draft("ENGL 110", "canvas:assignment:9"))[1]
    assert made.hold(draft("URBS 205", "canvas:assignment:6"))[1] and made.hold(draft("URBS 205", "canvas:assignment:9"))[1] == ""
    assert made.listing()["things"]["canvas:assignment:5"] == {"answer": SAY, "mark": "m1", "when": "2027-01-12T22:05:00Z", "agreed": False}
    made.say("ENGL 110", ASK, "canvas:assignment:5", "m1")
    assert made.hold(draft("ENGL 110", "canvas:assignment:5"))[1] and made.agreed("ENGL 110", "canvas:assignment:5")["ok"] and made.hold(draft("ENGL 110", "canvas:assignment:5"))[1] == ""


class Clock:
    """A clock that a test moves on, for what was said first and what was said since."""

    def __init__(self):
        self.at = NOW

    def __call__(self):
        self.at += timedelta(minutes=5)
        return self.at


def kept_by_the_clock(*courses, whose=None):
    held = list(courses)
    made = AIRules(None, lambda: held, now=Clock(), whose=whose)
    made.held = held
    return made


def test_two_courses_of_one_name_are_held_to_what_either_syllabus_says():
    # A lecture and its lab, or two sections: by the first alone the second's ban was never shown, and a draft started (review, 26 December 2026).
    made = rules(course("BIO 201"), course("BIO 201", ["No AI on lab reports."], link="https://canvas.example.edu/2"))
    row = settled(made)["BIO 201"]
    assert row["state"] == "found" and row["lines"] == ["No AI on lab reports."] and row["link"] == "https://canvas.example.edu/2" and made.hold(draft("BIO 201"))[1]
    both = settled(rules(course("BIO 201", ["No AI on essays."]), course("bio 201", ["No AI on essays.", "No AI on lab reports."])))
    assert both["BIO 201"]["lines"] == ["No AI on essays.", "No AI on lab reports."] and both["BIO 201"]["from"] == ["its syllabus"]
    assert settled(rules(course("BIO 201"), course("BIO 201", seen=False)))["BIO 201"]["state"] == "unread"  # one of the two was never read


@pytest.mark.parametrize("html, first", [
    ("<p>The following are not allowed:</p><ul><li>Phones in the lab</li><li>ChatGPT or any other AI tool</li></ul>", "The following are not allowed:"),
    ("<p>You may not use:</p><ul><li>ChatGPT or any other AI tool</li></ul>", "You may not use:"),
    ("<h3>Prohibited</h3><ul><li>ChatGPT or any other AI tool</li></ul>", "Prohibited"),
    ("<h3>What is not allowed</h3><ul><li>Phones in the lab</li><li>Using ChatGPT, even if you can explain what it wrote</li></ul>", "What is not allowed")])
def test_a_ban_told_by_what_a_list_hangs_from_is_found_though_its_line_only_names_the_tool(html, first):
    lines = ai_lines.found(ai_lines.pieces(markup.blocks_of(f"<h2>BIO 201</h2>{html}", "")))
    assert lines[0] == first and "ChatGPT" in lines[-1]


def test_a_spelling_checker_in_an_ordinary_line_is_no_rule_on_ai_and_a_list_under_a_heading_is_taken_whole():
    of = lambda html: ai_lines.found(ai_lines.pieces(markup.blocks_of(f"<h2>BIO 201</h2>{html}", "")))  # noqa: E731
    assert of("<p>Run your draft through Grammarly before we meet.</p>") == [] and of("<p>You may not use Grammarly to rewrite your sentences.</p>") != []
    items = ["First, tell me.", *(f"Then say how you used it, in part {n}." for n in range(2, 9))]
    assert len(of("<h3>Using AI</h3><p>What to do:</p><ul>" + "".join(f"<li>{one}</li>" for one in items) + "</ul>")) == 9


def test_a_heading_is_said_only_where_it_says_what_the_list_is_and_a_writing_aid_only_where_a_rule_speaks_of_it():
    of = lambda html: ai_lines.found(ai_lines.pieces(markup.blocks_of(f"<h2>BIO 201</h2>{html}", "")))  # noqa: E731
    assert of("<h3>If you do not follow a step</h3><ul><li>Ask in lab.</li><li>You may use ChatGPT to look up a word.</li></ul>") == ["You may use ChatGPT to look up a word."]
    assert of("<h3>If you do not follow a step</h3><ul><li>Ask in lab.</li><li>ChatGPT, for one word.</li></ul>") == []  # that heading forbids nothing
    assert of("<p>You must run your draft through Grammarly before we meet.</p>") == []
    long = "".join(f"<li>Use {n}, if you say how you did it.</li>" for n in range(9))
    assert len(of(f"<p>You may use AI for the following.</p><ul>{long}</ul>")) == 10  # the whole list, however long
    assert len(of(f"<h3>Using AI</h3><p>In this course, do the following.</p><ul>{long}</ul>")) == 10


def test_a_line_about_the_following_week_gathers_no_list():
    of = lambda first: ai_lines.found(ai_lines.pieces(markup.blocks_of(f"<h2>BIO 201</h2><p>{first}</p><ul><li>Bring your lab notebook.</li><li>Read chapter 4.</li></ul>", "")))  # noqa: E731
    assert len(of("You may use AI for the following.")) == 3 and len(of("You may not use AI in the lab the following week.")) == 1


def test_the_window_gives_the_rules_the_places_word_on_whose_a_thing_is():
    said = inspect.getsource(workspace)
    assert said.count("whose=bridge._connections.whose") == 1 and said.count("whose=self._places().whose") == 1


@pytest.mark.parametrize("head", ["What is not allowed", "Late work is not accepted"])
def test_a_heading_over_other_things_is_no_part_of_a_permission(head):
    said = "You may use ChatGPT on homework if you cite it."
    assert ai_lines.found(ai_lines.pieces(markup.blocks_of(f"<h2>BIO 201</h2><h3>{head}</h3><p>Phones stay in your bag.</p><p>{said}</p>", ""))) == [said]


def test_an_answer_follows_its_course_to_the_name_another_place_gives_it():
    made = kept_by_the_clock(course("BIO 201", seen=False))
    made.say("BIO 201", NONE)
    made.held[:] = [course("BIO 201 A", also=["BIO 201", "Introductory Biology"])]
    rows = settled(made)
    assert list(rows) == ["BIO 201 A"] and rows["BIO 201 A"]["answer"] == NONE
    assert made.hold(draft("BIO 201 A"))[1] and made.hold({"course": "BIO 201 A", "question": True})[1]
    made.say("BIO 201 A", ASK)  # said since: that one stands, and the instructor's yes is kept with it
    assert made.agreed("BIO 201 A")["ok"] and settled(made)["BIO 201 A"]["answer"] == ASK and made.hold(draft("BIO 201 A"))[1] == ""
    made.say("BIO 201 A", NONE)
    assert made.hold(draft("BIO 201"))[1] and made.hold({"course": "BIO 201", "question": True})[1]  # a Space or a draft made under the old name
    other = kept_by_the_clock(course("BIO 201", seen=False))
    other.say("BIO 201", ASK)
    other.held[:] = [course("BIO 201 A", also=["BIO 201"])]
    assert other.agreed("BIO 201 A")["ok"] and other.hold(draft("BIO 201 A"))[1] == ""


def test_the_same_term_written_two_ways_is_one_term():
    made = kept_by_the_clock(course("BIO 201", term="Winter 2027"))
    made.say("BIO 201", STUDY)
    made.held[:] = [course("BIO 201", term="WIN27")]
    assert made.hold(draft("BIO 201"))[1]
    made.held[:] = [course("BIO 201", term="Spring 2027")]
    assert made.hold(draft("BIO 201"))[1] == ""


def test_a_task_is_held_to_the_course_its_thing_is_listed_under_now_and_a_no_under_either_name_is_a_no():
    now = {"canvas:assignment:1": {"course": "BIO 201 A", "ids": ["canvas:assignment:1", "gradescope:7"], "mark": ""}}
    made = kept_by_the_clock(course("BIO 201 A"), course("BIO 201"), whose=now.get)
    made.say("BIO 201 A", STUDY)
    assert made.hold(draft("BIO 201"))[1]  # the task was made when the course was called that
    assert made.hold({**draft(""), "course": ""})[1]
    made.say("BIO 201 A", FINE)
    made.say("BIO 201", NONE)
    assert made.hold(draft("BIO 201 A"))[1] == "" and made.hold(draft("BIO 201"))[1]
    assert kept_by_the_clock(whose=lambda ident: 1 / 0).hold(draft("BIO 201"))[1] == ""  # what can't be looked up stops nothing by itself


def test_a_word_about_one_assignment_holds_under_its_other_places_id():
    ids = ["canvas:assignment:1", "gradescope:7"]
    made = kept_by_the_clock(course("BIO 201"), whose=lambda ident: {"course": "BIO 201", "ids": ids, "mark": "m1"} if ident in ids else None)
    made.say("BIO 201", STUDY, "canvas:assignment:1", "m1")
    assert made.hold(draft("BIO 201", "gradescope:7"))[1]


def test_a_yes_to_words_that_changed_since_is_no_yes():
    now = {"mark": "m1"}
    made = kept_by_the_clock(course("BIO 201", ["It differs by assignment. No AI unless one says so."]), whose=lambda ident: {"course": "BIO 201", "ids": [ident], **now})
    made.say("BIO 201", DIFFERS)
    made.say("BIO 201", FINE, "canvas:assignment:1", "m1")
    assert made.hold(draft("BIO 201"))[1] == ""
    now["mark"] = "m2"
    assert made.hold(draft("BIO 201"))[1]
    now["mark"] = None  # its words can't be read just now: what was said stands
    assert made.hold(draft("BIO 201"))[1] == ""


@pytest.mark.parametrize("less", [NONE, STUDY, ASK])
def test_a_course_that_allows_less_since_comes_before_an_earlier_yes_for_one_assignment_with_no_words_of_its_own(less):
    made = kept_by_the_clock(course("BIO 201"))
    made.say("BIO 201", DIFFERS)
    made.say("BIO 201", FINE, "canvas:assignment:7", "")
    made.say("BIO 201", FINE, "canvas:assignment:8", "m1")
    assert made.hold(draft("BIO 201", "canvas:assignment:7"))[1] == ""
    made.say("BIO 201", less)
    assert made.hold(draft("BIO 201", "canvas:assignment:7"))[1] and made.hold(draft("BIO 201", "canvas:assignment:8"))[1] == ""  # its own words come first
    made.say("BIO 201", FINE, "canvas:assignment:7", "")  # said since, for this one
    assert made.hold(draft("BIO 201", "canvas:assignment:7"))[1] == ""


def test_of_two_answers_about_one_assignment_the_one_about_its_words_as_they_are_now_stands():
    made = kept_by_the_clock(course("BIO 201"), whose=lambda ident: {"course": "BIO 201", "ids": ["canvas:assignment:7", "gradescope:7"], "mark": "now"})
    made.say("BIO 201", FINE)
    made.say("BIO 201", STUDY, "canvas:assignment:7", "now")
    made.say("BIO 201", FINE, "gradescope:7", "before")  # said later, of words that have changed since
    assert made.hold(draft("BIO 201", "canvas:assignment:7"))[1] == ai_rules.NOT_ALLOWED.format(course="BIO 201")


def test_an_assignment_with_words_of_its_own_waits_for_what_they_allow_whatever_page_started_it():
    made = kept_by_the_clock(course("BIO 201"), whose=lambda ident: {"course": "BIO 201", "ids": [ident], "mark": "m1"})
    made.say("BIO 201", FINE)
    assert made.hold(draft("BIO 201"))[1] == ai_rules.OWN_RULE and made.hold({"course": "BIO 201", "thing": "canvas:assignment:1", "question": True})[1] == ""
    made.say("BIO 201", SAY, "canvas:assignment:1", "m1")
    assert made.hold(draft("BIO 201"))[1] == ""


def test_the_places_tell_whose_a_thing_is(monkeypatch):
    places = Connections(practice=True)
    places.connect("canvas", "own", {"address": "https://canvas.practice.example", "agreed": True})
    row = next(one for one in places.listing()["due"]["items"] if one["id"].startswith("canvas:assignment:"))
    assert places.whose(row["id"]) == {"course": row["course"], "ids": [row["id"], *row.get("merged", [])], "mark": places.asks([row["id"]])["ai"]["mark"]}
    assert places.whose("nothing:1") is None
    monkeypatch.setattr(places, "asks", lambda *of: 1 / 0)
    assert places.whose(row["id"])["mark"] is None


def test_in_a_course_with_no_ai_at_all_nothing_is_started_not_even_a_question():
    made = rules(course("CHEM 142", ["No AI."]))
    made.say("CHEM 142", NONE)
    for brief in (draft("CHEM 142"), {"course": "CHEM 142", "question": True}, {"course": "CHEM 142"}):
        assert made.hold(brief)[1] == ai_rules.NOT_AT_ALL.format(course="CHEM 142")


def test_a_question_where_ai_may_not_be_handed_in_is_asked_to_explain_and_nothing_else_is_told_so():
    made = rules(course("ENGL 110", OWN_WORDS), course("URBS 205", VARIES))
    made.say("ENGL 110", STUDY)
    asked, why = made.hold({"course": "ENGL 110", "question": True, "agent": {"name": "Writer", "instructions": "Be brief."}, "task": {"title": "Why?"}})
    assert why == "" and asked["agent"] == {"name": "Writer", "instructions": f"Be brief.\n{EXPLAIN_ONLY}"} and asked["task"] == {"title": "Why?"}
    assert made.hold({"course": "ENGL 110", "question": True, "agent": None})[0]["agent"]["instructions"] == EXPLAIN_ONLY
    for brief in ({"course": "ENGL 110", "agent": {"instructions": "x"}}, {"course": "URBS 205", "question": True, "agent": {"instructions": "x"}}):
        assert made.hold(brief)[0]["agent"]["instructions"] == "x"  # notes of a lecture, and a course that hasn't been answered for


@pytest.mark.parametrize("asked", ["Write my 150 word response for me so I can hand it in.", "Give me a first paragraph I can copy.", "Answer it.", "please write the essay", "Draft a post about the library for me", "Solve question 3.",
                                   "Can you write an introduction?", "Do my homework", "이 과제 써 줘"])
def test_a_plain_write_it_for_me_is_not_asked_where_ai_may_not_be_handed_in(asked):
    made = rules(course("ENGL 110", OWN_WORDS))
    brief = {"course": "ENGL 110", "question": True, "agent": {}, "task": {"title": asked}}
    assert made.hold(brief)[1] == "" and "instructions" not in made.hold(brief)[0]["agent"]  # nothing is held before they said so
    made.say("ENGL 110", STUDY)
    assert made.hold(brief)[1] == ai_rules.WONT_WRITE.format(course="ENGL 110")


@pytest.mark.parametrize("asked", ["What does it mean by pointing to one sentence?", "Explain what this asks for, in plain words. Don't answer it.", "Quiz me on it", "How do I write a conclusion?", "What should an introduction do?", "Write down what the question is asking",
                                   "Ask me three short questions that test whether I understand what this needs. Don't give the answers.", "Where do the course files cover this? Answer the prompt in 150 words.", "Is my draft too long?", "이 문제가 무슨 뜻이야?"])
def test_an_ordinary_question_is_asked_there_as_anywhere(asked):
    made = rules(course("ENGL 110", OWN_WORDS))
    made.say("ENGL 110", STUDY)
    held, why = made.hold({"course": "ENGL 110", "question": True, "agent": {}, "task": {"title": asked}})
    assert why == "" and held["agent"]["instructions"] == EXPLAIN_ONLY


# ---------------------------------------------------------------- from what was read of a course site


def reading(**course_as):
    made = {"id": "7", "name": "Made up", "code": "URBS 205", "term": "Winter 2027", "groups": [], "syllabus": "", "pages": [], **course_as}
    return {"kind": "canvas", "site": "https://canvas.example.edu", "read": "2027-01-12T22:05:00Z", "courses": [made]}


LONG = "<p>" + "We meet twice a week and most of the time goes to talking about the reading. " * 4 + "</p>"


def told(got=None, **course_as):
    rows = canvas_whole.ai_rules(reading(**course_as), got)
    return rows[0] if rows else None


def test_the_syllabus_page_its_files_and_the_courses_pages_are_read_in_that_order_and_each_line_once():
    linked = LONG + '<p>No AI on essays.</p><p><a class="instructure_file_link" href="https://canvas.example.edu/courses/7/files/3/download">Syllabus.pdf</a></p>'
    pages = [{"title": "Week 1", "body": "<p>Use the AI chapter. We talk about it on Monday.</p>", "front": False}, {"title": "Course policies", "body": "<p>Use AI to study.</p><p>No AI on essays.</p>", "front": False}]
    row = told({"7/3": {"name": "Syllabus.pdf", "text": "Use of AI\n\nYou may not use a chatbot in the exam."}}, syllabus=linked, pages=pages)
    assert row["found"] == [{"from": "its syllabus", "lines": ["No AI on essays."]}, {"from": "Syllabus.pdf", "lines": ["You may not use a chatbot in the exam."]}, {"from": "the page “Course policies”", "lines": ["Use AI to study."]}]
    assert row["seen"] is True and row["sure"] is True and row["unread"] == [] and row["term"] == "Winter 2027"


def test_nothing_found_says_something_only_where_the_whole_syllabus_was_read():
    link = '<p><a class="instructure_file_link" href="https://canvas.example.edu/courses/7/files/3/download">{}</a></p>'
    assert told(syllabus=LONG)["seen"] is True
    assert told(syllabus="")["seen"] is False and told(syllabus="<p>See below.</p>")["seen"] is False
    waits = told(syllabus=LONG + link.format("Course syllabus.pdf"))
    assert waits["seen"] is False and waits["unread"] == ["Course syllabus.pdf"]
    assert told(syllabus=LONG + link.format("Lab map.pdf"))["seen"] is True  # not every file it links to is the syllabus
    assert told({"7/3": {"name": "Handout.pdf", "text": "Welcome. Be on time."}}, syllabus="<p>All in the file.</p>" + link.format("Handout.pdf"))["seen"] is True


def test_a_syllabus_that_names_ai_with_no_rule_code_can_tell_is_shown_as_not_sure():
    row = told(syllabus=LONG + "<p>We ask whether AI can know anything.</p>")
    assert row["sure"] is False and row["found"] == [{"from": "its syllabus", "lines": ["We ask whether AI can know anything."]}]


def test_a_course_that_is_over_is_not_read_for_its_rule():
    assert told(syllabus="<p>No AI.</p>", over=True) is None and told(syllabus="<p>No AI.</p>", skipped=canvas_whole.PAST) is None


def test_a_practice_run_has_made_up_rules_of_each_kind_and_asks_no_model():
    places = Connections(practice=True)
    assert places.ai_rules() == []
    assert places.connect("canvas", "own", {"address": "https://canvas.practice.example", "agreed": True})["ok"]
    made = AIRules(None, places.ai_rules, practice_reader, practice=True)
    rows = settled(made)
    assert {name: (row["state"], row["means"]) for name, row in rows.items()} == {"BIO 201": ("found", ASK), "MATH 240": ("silent", ""), "ENGL 110": ("found", STUDY), "CHEM 238": ("found", "")}
    assert rows["ENGL 110"]["lines"] == OWN_WORDS and rows["ENGL 110"]["of"] == "canvas" and rows["ENGL 110"]["place"] == "Canvas"


def test_what_a_thing_asks_comes_with_its_own_words_on_ai(monkeypatch):
    places = Connections(practice=True)
    places.connect("canvas", "own", {"address": "https://canvas.practice.example", "agreed": True})
    assert places.asks(["canvas:assignment:5"])["ai"] == {"lines": [], "mark": ""}
    asked = places.asks([], [{"name": "Essay", "text": "Write 600 words.\n\nYou may use ChatGPT for ideas only."}])
    assert asked["ai"]["lines"] == ["You may use ChatGPT for ideas only."] and asked["ai"]["mark"] == ai_lines.mark_of(asked["ai"]["lines"])
    assert places.asks([], [{"name": "Essay", "text": "Write 600 words on how AI is used in hospitals. Use two sources."}])["ai"]["lines"] == []
    assert "ai" not in places.asks(["nothing:1"])


def test_a_syllabus_is_read_through_once_for_each_reading(tmp_path, monkeypatch):
    places = Connections(practice=True)
    places.connect("canvas", "own", {"address": "https://canvas.practice.example", "agreed": True})
    found = places._reading_of("canvas")
    places.practice = False  # a practice run's reading is made anew each time; a real one changes only when the browser wrote one
    monkeypatch.setattr(places, "_reading_of", lambda key: found if key == "canvas" else None)
    count, real = [], canvas_whole.ai_rules
    monkeypatch.setattr(canvas_whole, "ai_rules", lambda *of: count.append(1) or real(*of))
    assert len(places.ai_rules()) == 4 and places.ai_rules() == places.ai_rules() and len(count) == 1
    monkeypatch.setattr(places._own, "changed", lambda: ("written again",), raising=False)
    assert places.ai_rules() and len(count) == 2


def test_a_course_of_a_term_that_is_over_is_not_told_of(monkeypatch):
    places = Connections(practice=True)
    places.connect("canvas", "own", {"address": "https://canvas.practice.example", "agreed": True})
    past = next(term["name"] for term in places.listing()["due"]["terms"] if term["past"])
    monkeypatch.setattr(canvas_whole, "ai_rules", lambda *of: [course("CHEM 142", ["No AI."], term=past), course("BIO 201", ["No AI."], term="")])
    assert [one["course"] for one in places.ai_rules()] == ["BIO 201"]


# ---------------------------------------------------------------- the window's side


def test_the_windows_side_holds_a_start_to_the_answer_whatever_page_it_came_from():
    from concierge.ui.workspace import Bridge
    from concierge.ui.workspace.saved import SavedWorkspace

    class Runtime:
        started = []

        def start(self, brief):
            self.started.append(brief)
            return {"ok": True}
    bridge = Bridge(SavedWorkspace(None), Runtime())
    bridge._rules = rules(course("ENGL 110", OWN_WORDS))
    bridge._voiced = lambda brief: brief
    assert bridge.start(draft("ENGL 110")) == {"ok": False, "why": ai_rules.NOT_SAID.format(course="ENGL 110")} and Runtime.started == []
    assert bridge.ai_rules("say", {"course": "ENGL 110", "answer": SAY})["ok"] is True and bridge.start(draft("ENGL 110"))["ok"] is True
    assert bridge.ai_rules("seen")["courses"][0]["fresh"] is False and bridge.ai_rules()["courses"][0]["answer"] == SAY
    assert bridge.ai_rules("say", {"course": "ENGL 110", "answer": ASK, "thing": "t", "mark": "m"})["things"]["t"]["mark"] == "m"
    assert bridge.ai_rules("agreed", {"course": "ENGL 110", "thing": "t"})["things"]["t"]["agreed"] is True and bridge.ai_rules("say", None)["ok"] is False
    assert bridge.start({"question": True})["ok"] is True and len(Runtime.started) == 2


def test_the_window_is_told_when_a_rule_was_read_and_a_failed_reading_is_tried_after_the_places_were():
    from concierge.ui.workspace import Bridge
    from concierge.ui.workspace.saved import SavedWorkspace

    class Window:
        said = []

        def evaluate_js(self, script):
            self.said.append(script)
    bridge = Bridge(SavedWorkspace(None))
    bridge._ai_read()  # with no window yet, nothing
    bridge._window = Window()
    bridge._rules = rules(course("ENGL 110", OWN_WORDS))
    bridge._rules._failed.add("m")
    bridge._ai_read()
    bridge._told_places({"connections": []})
    assert Window.said[0] == "window.noir.rules.heard()" and bridge._rules._failed == set()
