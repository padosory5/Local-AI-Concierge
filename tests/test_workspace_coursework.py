"""The Assignments page in the window: what the connected places list, course by course, with what sort each thing is;
Home's line for grades just posted; what was added for one thing and the questions asked about it; and a course's
lectures kept up with at a place that hands them over.

The page's own scripts are played with Node by workspace_coursework.js on listings the engine's own Connections made at
each point of a made-up term (Canvas by its calendar link, Gradescope and Panopto by the stand-ins of their own tests,
all behind one Connections), and on the engine's real events for an answer and for a failure; where Node isn't
installed those tests are skipped."""

import json
import re
import shutil
import subprocess
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from concierge import skills
from concierge.connections import NOT_A_SORT, PICK_A_GROUP, Connections, MemoryKeys, panopto
from concierge.connections.shape import moment
from concierge.execution import FAILED
from tests.test_coursework import FOLDER, Folders
from tests.test_gradescope_check import BASE, BIO, COOKIES, NOW, Home, Site, Window, canvas_state, course_page, on_canvas, row, stamp
from tests.test_panopto import CODE, TYPED, browser, free_port, listening, until
from tests.test_r1_ends import Breaks, broken, lease
from tests.test_sendback import documents_way, text_way

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_coursework.js")
WEB = Path(__file__).parents[1] / "concierge" / "ui" / "workspace" / "web"
LECTURES = "BIO 201 Fall 2026"  # the lecture site's own name for the course's folder
NOTE = "Write up the enzyme assay: methods, a results table, a one page discussion. Hand in a PDF."
NOTHING = "There is nothing here to answer from yet. Add this assignment's instructions, or give an agent that reads folders a folder of this Space."


class Door:
    """Every place's stand-in behind the one way out a Connections has: the lecture site is asked with a method first."""

    def __init__(self, site, lectures):
        self.site, self.lectures = site, lectures

    def __call__(self, *asked, **more):
        return self.lectures(*asked, **more) if asked and asked[0] in ("GET", "POST") else self.site.get(*asked, **more)


def clock(when) -> str:
    """A moment as the page writes it: the hour and minute on this computer's own clock."""
    return when.astimezone().strftime("%H:%M")


# Everything is due at 15:30 in a zone eight hours behind UTC, which is 23:30 UTC: the same day on this computer's own clock
# from Hawaii to London, so what is "today" and what is "this week" is the same wherever these tests run in between.
def when(days: float):
    day = (NOW + timedelta(days=days)).date()
    return datetime(day.year, day.month, day.day, 15, 30, tzinfo=timezone(timedelta(hours=-8))).astimezone()


def due(days: float) -> str:
    return stamp(days, 15, 30)


def at(days: float) -> str:
    return clock(when(days))


def weekday(days: float) -> str:
    return when(days).strftime("%A")


LAB, PRELAB, NOTES, QUIZ, READING = (row("Lab report 3", due(-2), "No Submission"), row("Pre-lab questions 4", due(1), "No Submission", button=True),
                                    row("Field notes", due(6), "Submitted", link="/courses/101/assignments/5/submissions/900"),
                                    row("Quiz 5", due(3), "8.0 / 10.0", link="/courses/101/assignments/6/submissions/901"), row("Reading for week 9", None, "No Submission"))
SET_9, SET_10 = row("Problem set 9", due(0), "No Submission", button=True), row("Problem set 10", due(7), "No Submission")


def strip(events):
    return [{key: value for key, value in event.items() if key != "run"} for event in events]


def listings(tmp_path, port) -> dict:
    """What a page is told at each point of a term, by the engine itself: three places behind one Connections."""
    site, lectures, windows, now = Site(), Folders(), [], [NOW]
    site.pages = {"/courses/101": course_page(LAB, PRELAB, NOTES, QUIZ, READING), "/courses/102": course_page(SET_9, SET_10)}
    for one in lectures.lectures.values():
        one["FolderDetails"]["Name"] = LECTURES
    path = tmp_path / "connections.json"
    exam = {**on_canvas("Midterm 2", 5, 15, 30, ident="feed:event-calendar-event-9"), "kind": "event"}
    path.write_text(json.dumps({"version": 1, "connections": canvas_state(on_canvas("Lab report 3", -2, 15, 30), on_canvas("Problem set 9", 0, 15, 30, course="MATH 240"),
                                                                          on_canvas("Essay draft", 2, 15, 30, course="ENGL 110"), exam)}), encoding="utf-8")

    def opener(name, address, on_page, on_closed):
        windows.append(Window(name, address, on_page, on_closed))
        return windows[-1]

    told = {"nothing": Connections(tmp_path / "none.json", MemoryKeys(), site.get, lambda: NOW).listing()}
    here = Connections(path, MemoryKeys(), Door(site, lectures), lambda: now[0], opener=opener)
    assert here.connect("gradescope", "check", {"agreed": True})["ok"] is True
    windows[-1].reaches(f"{BASE}/account", COOKIES)
    began = here.connect("panopto", "client", dict(TYPED))
    browser(f"http://127.0.0.1:{port}/redirect?code={CODE}&state={parse_qs(urlsplit(began['open']).query)['state'][0]}")
    assert until(lambda: not listening(port))
    told["first"] = here.listing()
    told["groups"] = here.groups("panopto")
    told["refusedFollow"] = here.follow("panopto", "BIO 201", [], now=False)
    told["followed"] = here.follow("panopto", "BIO 201", [{"id": FOLDER, "name": LECTURES}], now=False)
    here.gather()
    told["gathered"], told["gatheredAt"], told["lectures"] = here.listing(), moment(now[0]), here.lectures("BIO 201")
    # Three hours on, Gradescope has grades: on something handed in, on an exam whose scores go up with no date, and on
    # something Canvas lists too.
    now[0] = NOW + timedelta(hours=3)
    site.pages["/courses/101"] = course_page(LAB, PRELAB, row("Field notes", due(6), "Graded", link="/courses/101/assignments/5/submissions/900"), QUIZ, READING,
                                             row("Midterm 1", None, "41.5 / 50.0", link="/courses/101/assignments/8/submissions/3"))
    site.pages["/courses/102"] = course_page(row("Problem set 9", due(0), "9.5 / 10.0", link="/courses/102/assignments/1/submissions/4"), SET_10)
    here.check("gradescope")
    told["graded"], told["gradedAt"] = here.listing(), moment(now[0])
    prelab = next(one["id"] for one in told["graded"]["due"]["items"] if one["title"] == "Pre-lab questions 4")
    told["sorted"] = here.sort_as(prelab, "exam")
    told["refusedSort"] = here.sort_as(prelab, "nonsense")
    here.sort_as(prelab, "")
    told["unfollowed"] = here.unfollow("panopto", "BIO 201")
    here.stop()
    # Gradescope alone, with one course's grades: all on one page of it.
    (tmp_path / "only").mkdir()
    only = Home(tmp_path / "only")
    only.sign_in()
    told["onlyBefore"] = only.here.listing()
    only.site.pages["/courses/101"] = course_page(*BIO, row("Midterm 1", None, "41.5 / 50.0", link="/courses/101/assignments/8/submissions/3"))
    only.later(3)
    only.here.check("gradescope")
    told["onlyBio"] = only.here.listing()
    # Canvas by its access token, which can hand over a thing's own instructions.
    told["token"] = Connections(practice=True).connect("canvas", "token", {"address": "canvas.school.test", "token": "made-up"})["listing"]
    return told


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    root = tmp_path_factory.mktemp("coursework-page")
    for name in ("a", "b", "c"):
        (root / name).mkdir()
    patch = pytest.MonkeyPatch()
    patch.setattr(panopto, "PORT", free_port())  # the sign-in comes back to a port of this test's own, never the real one
    begin = threading.Thread.start  # what Noir would look for behind the window is asked for by the play, so each listing is of a known moment
    patch.setattr(threading.Thread, "start", lambda self: None if self.name == "noir-gather" else begin(self))
    try:
        told = listings(root, panopto.PORT)
    finally:
        patch.undo()
    _, answered, _ = documents_way(root / "a")  # the real engine, with a stand-in model, answering from a folder
    _, failed = lease(root / "b", Breaks(lambda schema: True, broken("{")), FAILED)
    _, texted, _ = text_way(root / "c")  # and answering from words alone
    play = root / "play.json"
    play.write_text(json.dumps({**told, "skills": skills.listing(shipped_only=True)["skills"], "answered": strip(answered), "failed": strip(failed), "texted": strip(texted),
                                "textedSays": "The fare is 88 dollars"}), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    for name, part in out.items():
        assert "error" not in part, f"{name}: {part.get('error')}"
    return {**out, "told": told}


CANT_TELL = "Nothing is shown as overdue from Canvas's calendar link: it can't tell what you've handed in, so tick Done when you have."
GRADES = "Field notes in BIO 201, Midterm 1 in BIO 201 and Problem set 9 in MATH 240."
POSTED = f"Grade posted today {clock(NOW + timedelta(hours=3))}"
LAB_ID, PRELAB_ID = "canvas:feed:Lab report 3", "gradescope:bio201:pre lab questions 4"
LAB_DAY = f"{when(-2):%Y-%m-%d}"  # the day it was due on this computer's clock, kept with what is added for it


# ---------------------------------------------------------------- Home: exams apart, and grades as they are posted


def test_home_counts_exams_apart_from_work_to_hand_in_and_says_when_each_is(played):
    home = played["home"]
    head, text = home["first"]  # Home's headline says the first, and the sentence under it the rest (connections.week)
    assert head == "This week: 4 to hand in, 1 exam, 1 overdue"
    assert text == (f"Problem set 9 is due today at {at(0)}, Pre-lab questions 4 tomorrow at {at(1)}, Essay draft on {weekday(2)} at {at(2)}, and 1 more this week. "
                    f"Midterm 2 is on {weekday(5)} at {at(5)}. Lab report 3 is overdue. {CANT_TELL}")
    assert home["toastsFirst"] == []  # what was graded before Noir ever looked is no news
    rows = dict(home["firstRows"])
    # A row wears only the part of the grade it is, in its syllabus's own words (26 December 2026), and these courses are known by their dates
    # alone: no row has a label, and none is called an exam by Noir's guess. A calendar event named as an exam is listed as one all the same.
    # A graded thing shows the score its row showed (the user's answer of 22 December 2026: Noir may read their scores).
    assert rows["Quiz 5"] == ["Grade posted", "8 / 10", "Gradescope"] and rows["Midterm 2"] == []
    assert rows["Pre-lab questions 4"] == ["Not handed in", "Gradescope"] and rows["Essay draft"] == []
    assert home["sortWord"] == ["", "", "", "", ""]
    # The four tiles of numbers, the grades line and the summary block went with the second pass at the look: nothing draws them.
    assert home["drawn"] == {"tiles": 0, "line": 0, "summary": 0}


def test_a_grade_posted_while_the_window_is_open_is_said_once_and_is_what_is_new_on_home(played):
    home = played["home"]
    assert home["toasts"] == [f"Grades posted today: {GRADES}"] and home["toastsAgain"] == 1  # one sentence for the three, and not again when told again
    head, text = home["graded"]
    assert head == "This week: 3 to hand in, 1 exam, 1 overdue" and text.startswith(f"Pre-lab questions 4 is due tomorrow at {at(1)}, ") and text.endswith(CANT_TELL)
    assert home["badge"] == "5 to do"  # exams coming count as to do
    # Beside the list, "New since yesterday": each grade with its course, the score its place shows, and when Noir first saw it.
    seen = f"seen today {clock(NOW + timedelta(hours=3))}"
    side = home["side"]
    assert side["labels"] == ["New since yesterday", "Where you stand", "Scores so far"]
    assert side["news"] == [["Grade posted: Field notes", f"BIO 201 · {seen}"],  # its place said only that it was graded: no score is made up
                            ["Grade posted: Midterm 1", f"BIO 201 · 41.5 / 50 · {seen}"], ["Grade posted: Problem set 9", f"MATH 240 · 9.5 / 10 · {seen}"]]
    rows = {name: tags for name, tags in home["rows"]}
    # News where the grade is new, quiet where it was there from the start; "Handed in" gives way to it, "Not handed in" never does.
    assert rows["Problem set 9"] == [["due-tag new", "Grade posted"], ["due-tag score", "9.5 / 10"], ["due-tag from", "Canvas · Gradescope"]]
    assert rows["Field notes"] == [["due-tag new", "Grade posted"], ["due-tag from", "Gradescope"]]
    assert rows["Quiz 5"] == [["due-tag from", "Grade posted"], ["due-tag score", "8 / 10"], ["due-tag from", "Gradescope"]]
    assert rows["Lab report 3"] == [["due-tag need", "Not handed in"], ["due-tag from", "Canvas · Gradescope"]]
    # The page is handed a score only as the row's own two numbers, and only on a graded thing.
    told = played["told"]["graded"]["due"]
    scored = {one["title"]: one.get("score") for one in [*told["items"], *told["undated"]] if one.get("score")}
    assert scored == {"Midterm 1": "41.5 / 50", "Problem set 9": "9.5 / 10", "Quiz 5": "8 / 10"}
    assert all(one.get("graded") for one in [*told["items"], *told["undated"]] if one.get("score"))


def test_home_says_where_the_user_stands_only_as_a_place_tells_it(played):
    home = played["home"]
    # The user, 22 December 2026: "I want to see my standing grade". A course's own sum comes only from a place that tells it: the
    # calendar link tells none, and Home says so rather than drawing an empty table or working one out from the scores.
    for side in (home["sideFirst"], home["side"]):
        # And the way in that does tell it is offered there, where its lack shows (23 December 2026).
        assert side["stands"] == [] and side["fine"] == ["Canvas's calendar link doesn't tell Noir your grade in a course.", "Read in Noir's own browser, after you sign in once, Canvas shows Noir your grade in each course, every assignment and what each one asks."]
    # What it can show is each score a place shows, the newest first.
    assert home["sideFirst"]["labels"] == ["Where you stand", "Scores so far"] and home["sideFirst"]["scores"] == [["Quiz 5BIO 201", "8 / 10"]]
    assert home["side"]["scores"] == [["Problem set 9MATH 240", "9.5 / 10"], ["Midterm 1BIO 201", "41.5 / 50"], ["Quiz 5BIO 201", "8 / 10"]]


def test_a_line_of_what_is_new_leads_to_the_thing_and_goes_when_it_is_no_longer_news(played):
    home = played["home"]
    # A line opens the thing itself on the Assignments page, on every filter's "All".
    assert home["went"] == ["coursework"] and home["opened"] == {"title": "Field notes", "on": ["Field notes"], "tip": "Open it on the Assignments page"}
    assert home["chips"] == ["All (on)", "To hand in", "Exams", "Grades"]
    assert home["all"] == ["All assignments, and your questions about each"]
    assert [sub.rsplit(" · ", 1)[1] for _, sub in home["yesterday"]] == [f"seen yesterday {clock(NOW + timedelta(hours=3))}"] * 3
    assert home["later"] == {"news": [], "labels": ["Where you stand", "Scores so far"]}  # two days on: no news, and the scores stay
    # What was there when the window opened is on Home, and is no toast.
    assert home["openedOn"] == {"news": 3, "toasts": [], "again": 0}
    seen = f"seen today {clock(NOW + timedelta(hours=3))}"
    assert home["only"] == {"news": [["Grade posted: Midterm 1", f"BIO 201 · 41.5 / 50 · {seen}"]], "scores": [["Midterm 1BIO 201", "41.5 / 50"], ["Quiz 5BIO 201", "8 / 10"]],
                            "toasts": ["Grade posted today: Midterm 1 in BIO 201."]}
    assert home["mixed"] == "Grades posted: Quiz 5 in BIO 201 today and Essay 1 in ENGL 110 yesterday." and home["single"] == "Grade posted today: Quiz 5 in BIO 201."
    assert home["many"] == "Grades posted today in BIO 201: A, B, C and 2 more." and home["none"] == [None, None, None]  # one course's: the course said once


# ---------------------------------------------------------------- the Assignments page


def test_the_page_lists_every_course_with_what_is_overdue_first_and_what_has_no_date_last(played):
    page = played["listed"]
    assert page["head"] == "Assignments" and page["source"] == f"Canvas, Gradescope · read {clock(NOW)}" and page["chips"] == ["All (on)", "To hand in", "Exams", "Grades"]
    assert page["courses"] == ["BIO 201", "ENGL 110", "MATH 240"]
    # With every fold opened (25 December 2026): a course's things stand by what they are to the user, "To do" first, then
    # what is done, then what has no date. A row is one line: its name, and at its right when it is (its date once it has
    # passed, which no coming weekday can be taken for) or its score once a place shows one. Where it stands is said by the
    # group it is in, not again on every row.
    past = f"{when(-2):%a} {when(-2).day} {when(-2):%b}"
    row = {"tag": "", "at": "", "score": "", "group": "To do", "need": False, "fresh": False, "on": False}
    done = {**row, "group": "Done"}
    assert page["rows"] == [
        {**row, "title": "Lab report 3", "at": past, "need": True, "on": True},  # what was forgotten is first, in the colour of what needs the user, and open
        {**row, "title": "Pre-lab questions 4", "at": f"Tomorrow {at(1)}"},
        {**row, "title": "Midterm 2", "at": f"{when(5):%a} {at(5)}"},  # an exam that is coming is something to do
        {**done, "title": "Quiz 5", "score": "8 / 10"},
        {**done, "title": "Field notes", "at": "Graded", "fresh": True},  # graded by the word alone: no score is shown, and a grade just posted is marked New
        {**done, "title": "Midterm 1", "score": "41.5 / 50", "fresh": True},
        {**row, "title": "Reading for week 9", "group": "No date"},  # Gradescope lists it with no date: nothing is handed in for it
        {**row, "title": "Essay draft", "at": f"{when(2):%a} {at(2)}"},
        {**row, "title": "Problem set 10", "at": f"{when(7):%a} {when(7).day} {when(7):%b}"},  # a week off and more: its date, without the hour
        {**done, "title": "Problem set 9", "score": "9.5 / 10", "fresh": True}]
    assert page["open"] == {"title": "Lab report 3", "sub": f"BIO 201 · Canvas · Gradescope · Was due {when(-2):%a} {at(-2)} · Not handed in", "sort": "Choose what it is", "acts": ["Open in Gradescope", "Start on it", "Mark done", "Ignore"]}  # the row is Canvas's, which gave no link: the way to it at the other place is kept
    assert page["things"] == ["b", "d", "e"]  # no class meeting and nothing hidden from Home; an exam on the calendar and a thing with no date are


def test_the_list_first_stands_folded_to_what_is_to_do_with_a_line_for_each_course(played):
    """The user: "the assignments on the side tab is too long make it so that it can be folded ... Its kind of confusing to see
    right now." Of ten things, the five to do are what is seen; the rest are a line with a count."""
    folded = played["listed"]["folded"]
    assert folded["rows"] == 5 and folded["open"] == "Lab report 3"  # the thing open is the first that is to do
    assert folded["courses"] == [
        {"course": "BIO 201", "open": True, "says": "1 overdue \u00b7 3 to do \u00b7 2 new grades", "need": True, "groups": ["To do 3 (open)", "Done 3", "No date 1"],
         "rows": ["Lab report 3", "Pre-lab questions 4", "Midterm 2"]},
        {"course": "ENGL 110", "open": True, "says": f"1 to do \u00b7 next {when(2):%a} {at(2)}", "need": False, "groups": ["To do 1 (open)"], "rows": ["Essay draft"]},
        {"course": "MATH 240", "open": True, "says": "1 to do \u00b7 1 new grade", "need": False, "groups": ["To do 1 (open)", "Done 1"], "rows": ["Problem set 10"]}]


def test_the_filters_show_work_exams_and_what_was_graded(played):
    page = played["listed"]
    # "To hand in" is what is still to hand in (23 December 2026): not what was handed in or graded, and not a thing nothing is handed in for.
    # A thing whose place can't say where it stands (the calendar's essay) is still to hand in until it is ticked Done.
    assert page["hand"] == ["Lab report 3", "Pre-lab questions 4", "Essay draft", "Problem set 10"]
    assert page["exams"] == ["Midterm 2", "Midterm 1"] and page["grades"] == ["Quiz 5", "Field notes", "Midterm 1", "Problem set 9"]  # the one still to come first
    assert len(page["all"]) == 10 and page["chipsAfter"] == ["All (on)", "To hand in", "Exams", "Grades"]


def test_one_thing_open_says_where_it_stands_and_what_can_be_done(played):
    page = played["listed"]
    assert page["chosen"] == {"head": {"title": "Pre-lab questions 4", "sub": f"BIO 201 · Gradescope · Due tomorrow at {at(1)} · Not handed in", "sort": "Choose what it is",
                                       "acts": ["Open in Gradescope", "Start on it", "Mark done", "Ignore"]}, "on": ["Pre-lab questions 4"]}
    assert page["marked"] == [[PRELAB_ID, True]]
    # A graded exam with no date: nothing to start on or to tick, and its place is where the score is looked at.
    assert page["exam"] == {"title": "Midterm 1", "sub": f"BIO 201 · Gradescope · No date · {POSTED}", "sort": "Choose what it is", "acts": ["Open in Gradescope"]}
    # One with no date that was never handed in: no Start on it and no Done to tick, since it is on no list of what is due.
    assert page["loose"] == {"title": "Reading for week 9", "sub": "BIO 201 · Gradescope · No date", "sort": "Choose what it is", "acts": ["Open in Gradescope", "Ignore"]}
    assert page["settled"] == ["Open in Gradescope"]  # handed in and graded: nothing to start on, and no Done to tick
    assert page["followed"] == {"head": "Problem set 10", "on": ["Problem set 10"]}  # still the one open when its row became another place's
    assert page["tickable"] == [False, True]  # with no date there is no Done to tick, whatever its place says of it
    assert page["order"] == ["late", "soon", "far", "recent", "old", "none"]  # overdue, then coming, then passed with the newest first, then no date
    assert page["stands"] == [["Missing", "Grade posted"], ["Not handed in", "Grade posted"], ["Grade posted"]]  # only "handed in" gives way to a grade
    assert page["links"] == ["https://www.gradescope.com/courses/101"] and page["examTitle"] == "Look at the grade there, in your browser"
    assert page["checks"] == 1  # the places read again from here


def test_the_users_own_word_for_what_a_thing_is_is_asked_of_the_app_and_can_be_taken_back(played):
    page = played["listed"]
    assert page["menu"] == [["To hand in", True], ["Exam", False], ["Quiz", False], ["Other", False]]
    assert page["sortAsked"] == [[PRELAB_ID, "exam"]]
    assert page["sorted"]["head"]["sort"] == "Exam" and page["sorted"]["row"]["tag"] == "Exam" and page["sorted"]["title"] == "You said what this is. Change it here."
    assert page["sorted"]["head"]["sub"] == f"BIO 201 · Gradescope · Tomorrow at {at(1)} · Not handed in"  # an exam is on a day, not due
    assert page["menuSorted"] == [["To hand in", False], ["Exam", True], ["Quiz", False], ["Other", False], ["-", False], ["Let Noir tell again", False]]
    assert page["sortAskedAgain"] == [[PRELAB_ID, ""]] and page["refused"] == [NOT_A_SORT]  # a refusal is said in the app's own words
    # With no list of the parts of these courses' grades, a thing has no label and that is said, with the way to give it one (26 December 2026).
    assert page["placed"] == ["Noir found no list of the parts of this course's grade, so this has no label. You can say what it is."]
    # Something on the calendar is an exam, a quiz or a calendar event, never work to hand in.
    assert page["event"] == {"title": "Midterm 2", "sub": f"BIO 201 · Canvas · On {weekday(5)} at {at(5)}", "sort": "Choose what it is", "acts": ["Start on it", "Mark done", "Ignore"]}
    assert page["eventMenu"] == ["Exam", "Quiz", "Calendar event"]


def test_with_no_space_no_course_or_nothing_connected_the_page_says_so_and_offers_the_way_on(played):
    page = played["listed"]
    assert page["noSpace"] == {"quiet": ["BIO 201 has no Space yet. A Space keeps this assignment's instructions and the questions you ask about it, and says which agent may read what."],
                               "buttons": ["Make a Space for it"]}
    assert page["noCourse"] == {"courses": ["BIO 201", "MATH 240", "Zoology", "No course"],  # what has no course comes last, whatever the courses are called
                                "quiet": ["Its place names no course for it, so there is no Space to keep its instructions and questions in."], "heads": []}
    assert page["nothing"] == {"words": ["Nothing is connected that knows what is due.Open Connections"], "buttons": ["Open Connections"], "went": ["connections"]}


# ---------------------------------------------------------------- what was added for one thing


def test_what_is_added_for_a_thing_is_kept_with_it_in_the_courses_space_and_given_to_nobody(played):
    made = played["material"]
    assert made["heads"] == ["What it asks", "The draft", "What the course has covered", "Your questions"]
    # The draft has a tab of its own beside "What it asks" (tests/test_workspace_drafts.py plays it): its line is not drawn under this one.
    assert made["empty"]["quiet"] == ["Nothing added yet. Noir knows only its name and date. Add its instructions, and questions about it are answered from them.",
                                      "Read in Noir's own browser, after you sign in once, Canvas shows Noir your grade in each course, every assignment and what each one asks.", "Noir isn't reading BIO 201's lectures from Panopto.", NOTHING]
    assert made["empty"]["box"] is True and made["empty"]["placeholder"] == "" and "Ask (off)" in made["empty"]["buttons"]  # nothing to answer from: nothing can be asked
    assert made["sheet"] == {"title": "Instructions for Lab report 3", "placeholder": "Paste the assignment's instructions here",
                             "quiet": ["Kept in this Space, with this assignment. Nothing is sent anywhere by adding it."], "actions": ["Cancel", "Add them"]}
    assert made["emptyPaste"] == {"back": False, "resources": 0}
    assert made["note"] == {"name": "Lab report 3 · instructions", "kind": "note", "where": NOTE, "about": {"id": LAB_ID, "title": "Lab report 3", "course": "BIO 201", "day": LAB_DAY}, "may": []}
    assert made["withNote"]["files"] == ["Lab report 3 · instructions17 words"] and made["withNote"]["box"] is False and made["withNote"]["placeholder"] == "Ask about Lab report 3"
    # The draft has its own tab, so its line is not under this one; the questions beside it say what an answer comes from.
    assert not any(line.startswith("A draft is written") for line in made["withNote"]["quiet"])
    assert made["withNote"]["quiet"][-1] == "Answers come from what you added here. Writer runs on this computer."  # pasted words have no file to point at


def test_a_things_material_is_found_under_its_other_places_id_and_by_its_name_in_its_course_only(played):
    assert played["material"]["same"] == {"merged": 1, "name": 1, "elsewhere": 0, "another": 0, "otherName": 0}


def test_a_file_can_be_attached_and_taken_off_and_one_that_cant_be_read_is_said(played):
    made = played["material"]
    assert made["attached"] == {"files": ["Lab report 3 · instructions17 words", "lab3.pdfa file you addedOpen"], "toast": ["photo.png is a picture: a task can't read one yet."],
                                "about": [["note", "Lab report 3"], ["file", "Lab report 3"]]}
    assert made["opened"] == ["C:\\Users\\me\\Downloads\\lab3.pdf"]
    # Another Space's material is that Space's, and a task started on the thing is no question about it.
    assert made["apart"] == {"files": 2, "here": 2, "there": 1, "questions": 0, "works": 1, "asked": 0}
    # An agent that only reads folders is never handed pasted words: it answers from a folder it was given, or not at all.
    assert made["readerAlone"] == [[], [["folders", "Research Analyst"]]]
    assert made["kept"] == {"asked": ["Take Lab report 3 · instructions off?"], "left": 2} and made["takenOff"] == ["lab3.pdf"]  # asked first; a no takes nothing off


def test_an_exam_or_a_quiz_has_what_it_covers_and_a_task_started_from_here_is_kept_with_its_thing(played):
    made = played["material"]
    assert made["exam"] == {"heads": ["What it covers", "What the course has covered", "Your questions"],
                            "quiet": "Nothing added yet. Noir knows only its name and date. Add what it covers (a study guide, a list of topics), and questions about it are answered from that.",
                            "sheet": ["What Quiz 5 covers", "Paste what it covers here: a study guide, a list of topics"], "note": ["Quiz 5 · what it covers"]}
    assert made["started"] == {"tasks": [["Pre-lab questions 4", False]], "drawn": True, "elsewhere": 0}


def test_where_its_own_place_hands_over_a_things_instructions_that_is_offered_and_a_refusal_adds_nothing(played):
    gives = played["material"]["gives"]
    assert gives["quiet"] == "Nothing added yet. Canvas can hand over its instructions, or add them yourself." and gives["buttons"] == ["Get them from Canvas"]
    ref = next(one["ref"] for one in played["told"]["token"]["due"]["items"] if one.get("ref") and one["course"] == "BIO 201")
    assert gives["refused"] == {"asked": [["canvas", ref]], "toast": ["Canvas has no such assignment any more."], "resources": 0}
    assert gives["fetched"] == [["file", "C:\\data\\fetched\\canvas\\Instructions.txt", True]]


# ---------------------------------------------------------------- questions about one thing


def test_a_question_about_a_thing_goes_to_an_agent_of_its_space_with_what_was_added_and_is_kept_with_it(played):
    asked = played["questions"]
    assert asked["nothing"] == {"ask": "off", "store": {"ok": False, "why": NOTHING}, "briefs": 0}
    assert asked["empty"] == {"briefs": 0, "tasks": 0} and asked["typed"] == "What does it ask me to hand in?"  # what is half written stays through a redraw
    assert asked["sent"] == {"agent": "Writer", "task": {"title": "What does it ask me to hand in?", "description": ""},
                             "resources": [{"name": "Lab report 3 · instructions", "kind": "note", "allowed": True}]}
    assert asked["task"] == {"question": True, "about": {"id": LAB_ID, "title": "Lab report 3", "course": "BIO 201", "day": LAB_DAY}, "space": True, "brief": "What does it ask me to hand in?"}
    assert asked["cleared"] == "" and asked["may"] == ["Lab report 3 · instructions"]  # given to the one that answers, in this Space, when it is first asked
    assert asked["answer"] == [{"q": "What does it ask me to hand in?Writer", "text": True, "buttons": []}] and asked["count"] == ["1"]
    assert asked["after"] == {"tasks": True, "attention": True, "status": "assigned"}  # a question is no task to review
    assert asked["elsewhere"] == {"other": 0, "twin": 1, "space": [1, 1, 2]}  # one asked in another Space is that Space's, and is not drawn here


def test_with_a_folder_too_a_question_is_answered_from_what_was_added_or_from_the_folders_never_both_at_once(played):
    # One agent given both at once answered from neither well (the real engine, 21 Dec 2026): each way is asked alone.
    both, reader = played["questions"]["both"], played["questions"]["reader"]
    assert both["chips"] == ["Instructions (on)", "BIO 201"]  # what was added for the thing is asked first
    assert both["line"] == "Answers come from what you added here. Writer runs on this computer."
    assert both["sent"] == {"agent": "Writer", "resources": [{"name": "Lab report 3 · instructions", "kind": "note", "allowed": True}]}
    assert reader["chips"] == ["Instructions", "BIO 201 (on)"]
    assert reader["from"] == "Answers come from BIO 201, with the sentence each rests on. Research Analyst runs on this computer."
    assert reader["sent"] == {"agent": "Research Analyst", "resources": [{"name": "BIO 201", "kind": "folder", "allowed": True}]}
    assert reader["answer"] == {"sources": 1, "buttons": ["Open"]}
    # Each was given only what it is asked from: the folder's reader not the note, the writer not the folder.
    assert reader["may"] == {"analyst": ["BIO 201"], "writer": ["Lab report 3 · instructions"]}
    assert played["questions"]["foldersOnly"] == {"chips": [], "line": "Answers come from BIO 201, with the sentence each rests on. Research Analyst runs on this computer."}
    assert played["questions"]["plan"] == ("Answers come from BIO 201, with the sentence each rests on. Research Analyst runs on GPT-5.6-Luna · your ChatGPT plan: "
                                           "the question, and what it reads for the answer, go to OpenAI.")


def test_a_question_that_fails_can_be_asked_again_one_refused_is_not_kept_and_the_older_ones_fold_away(played):
    asked = played["questions"]
    assert asked["failed"]["buttons"] == ["Ask again"] and len(asked["failed"]["bad"]) == 1 and asked["failed"]["bad"][0].startswith("The built-in model's answer came back broken")
    # What was typed is still there to send again, and the way chosen is still the way.
    assert asked["refused"] == {"why": ["Ollama isn't running."], "kept": 3, "typed": "A third question", "way": ["Instructions", "BIO 201 (on)"]}
    assert asked["once"] == {"told": 3, "rows": 2}  # the same sentence of the same file is drawn once
    assert asked["folded"] == {"asked": 10, "shown": 6, "more": ["and 4 more"], "newest": "Question 5Research Analyst"}
    assert asked["unfolded"] == {"shown": 10, "less": ["Show less"]}


# ---------------------------------------------------------------- a course's lectures


def test_the_lecture_site_is_asked_only_which_folders_it_has_and_only_on_the_users_press_and_nothing_is_followed_until_one_is_ticked(played):
    told, lectures = played["told"], played["lectures"]
    assert lectures["heads"] == ["What it asks", "The draft", "What the course has covered", "Your questions"]
    assert lectures["before"] == {"line": ["Noir isn't reading BIO 201's lectures from Panopto.Read them from Panopto"], "asked": 0}  # not even its folders are asked for
    follows = next(one for one in told["first"]["connections"] if one["key"] == "panopto")["gives"]["follows"]
    assert lectures["sheet"] == {"asked": ["panopto"], "title": "BIO 201's lectures, from Panopto",
                                 "body": ["Tick each Panopto folder that is BIO 201's.", f"{LECTURES}3 lectures you've watched", follows, "Research Analyst may read them in BIO 201, and nowhere else. It runs on this computer."],
                                 "rows": [f"{LECTURES}3 lectures you've watched"], "ticked": [True], "actions": ["Cancel", "Read them"]}  # a folder named for the course is ticked to begin with
    assert lectures["unticked"] == {"back": False, "toast": ["Tick at least one."], "follows": 0}
    assert lectures["refused"] == {"back": False, "toast": [PICK_A_GROUP.format(grouped="Panopto folder")], "resources": ["BIO 201"]}  # refused by the app: said, and nothing made


def test_the_folder_the_lectures_are_kept_in_joins_the_space_once_and_only_its_reader_may_read_it(played):
    told, lectures = played["told"], played["lectures"]
    assert told["followed"]["ok"] is True and Path(told["followed"]["folder"]).parts[-3:] == ("fetched", "panopto", "BIO 201")
    assert lectures["followed"] == {"asked": ["panopto", "BIO 201", [{"id": FOLDER, "name": LECTURES}]], "toast": ["Noir is fetching BIO 201's lectures. It can take a few minutes."],
                                    "resources": [{"name": "BIO 201", "kind": "folder", "where": "C:\\Users\\me\\Documents\\BIO 201", "from": None, "may": ["Research Analyst"]},
                                                  {"name": "Lectures · Panopto", "kind": "folder", "where": True, "from": {"key": "panopto", "course": "BIO 201"}, "may": ["Research Analyst"]}]}
    assert lectures["asked"] == [["BIO 201", "folder", True], ["Lectures · Panopto", "folder", True]]  # a question about the thing is answered from the lectures too
    assert lectures["again"] == {"resources": ["BIO 201", "Lectures · Panopto"], "may": ["BIO 201", "Lectures · Panopto"]}  # chosen again, it is not a second folder
    assert lectures["nobody"] == {"who": ["Nobody in this Space reads folders yet, so nothing can be asked about them until an agent that reads documents is added."], "may": [0]}


def test_the_page_says_how_many_lectures_it_has_when_it_last_looked_and_what_is_wrong(played):
    lectures = played["lectures"]
    assert lectures["waiting"] == [{"text": "Panopto: 0 lectures. Not looked yet.", "buttons": ["See the lectures"]}]
    assert lectures["gathered"] == [{"text": f"Panopto: 4 lectures · 1 with no captions yet. Looked {clock(NOW)}.", "buttons": ["See the lectures"]}]
    assert lectures["onPage"] == {"heads": ["Lectures"], "says": "4 lectures from Panopto. Noir uses them when it answers your questions and writes your drafts.", "buttons": ["Stop reading them"], "rows": 4}
    assert lectures["looked"] == [["panopto", "BIO 201"]]
    assert lectures["troubled"] == ["Panopto: 6 lectures · 1 with no captions yet · 2 still to fetch · only the ones you've watched. Fetching now. Panopto needs your sign-in again."]
    assert lectures["noGroups"] == ["Panopto needs your sign-in again.", "Panopto lists nothing to choose from yet."]
    # Of several folders, only those named like the course are ticked to begin with; the rest are there to tick.
    assert lectures["several"] == {"ticked": [True, False, True], "rows": ["BIO 201 Fall 20263 lectures you've watched", "CHEM 110 lectures1 lecture you've watched", "bio201 (last year)"]}
    assert lectures["noPlace"] == {"heads": ["What it asks", "The draft", "Your questions"], "lectures": 0}  # with no such place connected, there is no such part


def test_stopping_is_asked_about_first_and_what_was_fetched_stays_in_the_space(played):
    lectures = played["lectures"]
    assert lectures["stopAsked"] == {"confirm": ["Stop reading BIO 201's lectures?"], "unfollows": 0}  # a no stops nothing
    assert lectures["stopped"] == {"asked": [["panopto", "BIO 201"]], "line": ["Noir isn't reading BIO 201's lectures from Panopto.Read them from Panopto"], "resources": ["BIO 201", "Lectures · Panopto"]}


# ---------------------------------------------------------------- what the page's scripts may know


def test_the_assignments_page_knows_no_place_course_or_sort_by_name_and_reads_no_date_itself():
    script = (WEB / "coursework.js").read_text(encoding="utf-8")
    code = "\n".join(line.split("  // ")[0] for line in script.splitlines() if not line.lstrip().startswith("//"))
    for name in ("canvas", "gradescope", "panopto", "midterm", "quiz", "homework"):
        assert not re.search(name, code, re.I), name
    assert "Date.parse" not in code and "getDay" not in code  # when a thing is, is the listing's and due.js's to say
    assert "innerHTML" not in code and "fetch(" not in code  # nothing is drawn from a place's words as markup, and the page reaches nothing itself
    # What sort a thing is, is the app's word: the page asks for a change and draws what it is told.
    assert "sort_thing" in (WEB / "connections.js").read_text(encoding="utf-8") and "sort_thing" not in script


def test_the_page_is_in_the_side_list_and_the_pages_file_list():
    # One of the four tabs since 22 December 2026. The command list that also named it left the window with Ctrl K.
    assert '["coursework", "Assignments"]' in (WEB / "app.js").read_text(encoding="utf-8")
    assert "coursework.js" in (WEB / "index.html").read_text(encoding="utf-8") and "coursework" in (WEB / "pages.js").read_text(encoding="utf-8")


# ---------------------------------------------------------------- what an independent review found (21 December 2026)

def test_a_grade_on_a_row_of_both_places_is_opened_where_it_was_posted_and_is_said_once_whatever_its_id(played):
    found = played["reviewed"]
    there = next(one for one in [*played["told"]["onlyBio"]["due"]["items"], *played["told"]["onlyBio"]["due"]["undated"]] if one["title"] == "Midterm 1")["link"]
    # The row is the course site's, whose link is its calendar's. Home's line of what is new opens the thing on the Assignments page,
    # and there the way to the grade is the place that told of it.
    assert found["gradeLink"]["news"] == ["Grade posted: Midterm 1"] and found["gradeLink"]["went"] == ["coursework"] and found["gradeLink"]["title"] == "Midterm 1"
    assert found["gradeLink"]["acts"][:2] == ["Open in Canvas", "Open in Gradescope"] and found["gradeLink"]["tips"][:2] == [False, True] and found["gradeLink"]["opened"] == [there]
    assert found["toasts"] == 1  # under Gradescope's id, then Canvas's, then another: one grade, said once
    # And a row of both on Home, whose own place gave no link, opens at the other.
    assert found["rowOpen"] == {"buttons": ["Start on it", "Open", "Ignore"], "tip": ["Open it in Gradescope, in your browser"], "opened": ["https://www.gradescope.com/courses/101"]}


def test_homes_way_to_every_assignment_opens_on_all_of_them_after_the_grades_were_looked_for(played):
    # And a thing opened from one of Home's rows is shown whatever was last looked for on the page: on another filter it would be on no list.
    assert played["reviewed"]["filters"] == [["Grades"], ["All"], ["coursework"], ["All"], ["Lab report 3", "coursework"]]


def test_a_thing_that_is_neither_work_nor_an_exam_is_not_counted_as_work_to_hand_in_on_home(played):
    other = played["reviewed"]["other"]
    assert other["after"] == [other["before"][0] - 1, 1, other["before"][1]]  # one fewer to hand in, one other thing, as much to do
    assert other["named"] is False and other["heads"] == ["This week: 4 to hand in, 1 exam, 1 overdue", "This week: 3 to hand in, 1 exam, 1 overdue"]


def test_the_line_under_the_question_box_names_the_agent_that_would_be_asked(played):
    first, asked, then, again = played["reviewed"]["who"]
    assert first == "Answers come from what you added here. Writer runs on this computer." and asked == "Writer"
    assert then == "Answers come from what you added here. Editor runs on this computer." and again == "Editor"  # Writer is at work on the first: the next is said, and asked


def test_a_question_the_engine_refuses_gives_nobody_anything_to_read(played):
    assert played["reviewed"]["refusedGrant"] == {"ok": False, "may": [], "tasks": 0, "then": [True, ["Lab report 3 \u00b7 instructions"]]}


def test_things_of_one_name_in_a_course_on_different_days_keep_their_own_instructions_and_questions(played):
    found = played["reviewed"]
    # Its own; next week's of the same name; itself under the other place's id; itself with its date moved; one with no date.
    assert found["namesakes"] == {"its": [1, 1], "nextWeeks": [0, 0], "otherId": [1, 1], "moved": [1, 1], "noDate": [1, 1]}
    assert found["punctuation"] == [1, 0, 1]  # punctuation set aside as the app's side sets it aside: "HW 1.2" is "HW 1-2", and is not "HW 12"


def test_only_folders_named_for_the_course_as_whole_words_are_ticked_to_begin_with(played):
    assert played["reviewed"]["ticks"] == [["BIO 201", [False, False, False, True, True, True, False]], ["BIO 20", [False, False, True]]]
