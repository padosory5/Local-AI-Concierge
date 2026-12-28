"""Courses' own websites on the page (web/sites.js), played with Node by tests/workspace_sites.js on listings the real Connections made of a made-up
student's courses and websites, one for each stage. The app's side is tested in tests/test_websites.py, whose school and internet these are."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.test_drafting import asked as a_draft
from tests.test_drafting import drafted, lectures, part
from tests.test_plan_runs import ABOUT
from tests.test_task_material import note
from tests.test_websites import CALCULUS, CITY, HYDRO, KEYS, MATH, NOW, PS3, SCHEDULE, WATER, Clock, Reply, agreed, course, home, pdf, site_of, the_web, work, at
from tests.test_workspace_drafts import strip

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_sites.js")
WEB = Path(__file__).resolve().parent.parent / "concierge" / "ui" / "workspace" / "web"
ESSAY = course("5", "ENGL 110", "College Writing", work("51", "Essay 1 outline", at(7)))
COURSES = (CALCULUS, WATER, CITY, ESSAY)


def web(**more):
    return the_web(**{f"https://{HYDRO}/cive310/ps2.pdf": pdf("1. Size the storage.", "2. Find the head lost."), f"https://{HYDRO}/cive310/ps1.html": PS3, **more})


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    stages, asks = {}, {}

    def keep(name, mine):
        stages[name] = {"listing": mine.listing(), "sheets": {one: mine.course("canvas", one) for one in ("MATH 240", "CIVE 310", "URBS 205", "ENGL 110")}}
        return mine

    root = tmp_path_factory.mktemp("sites")
    first = keep("before", home(root / "a", web(), *COURSES))
    unread = first.asks(["canvas:assignment:31"])
    first.sites_agree([], list(KEYS.values()))
    keep("later", first)
    mine = keep("read", agreed(root / "b", web(), *COURSES, which=("MATH 240", "CIVE 310")))
    mine._get = web(**{f"https://{MATH}/schedule.html": SCHEDULE + "<p>Reading response 1 due Thu Jan 14</p>"})  # one in the coming week, so that Home lists it
    mine.read_sites(True)
    mine.sites_dates(KEYS["MATH 240"], [one["id"] for one in site_of(mine)["things"]])
    keep("listed", mine)
    for ident in ("canvas:assignment:31", "websites:math240:problem-set-3"):
        asks[ident] = mine.asks([ident])
    brought = mine.brought(["websites:math240:problem-set-3"])
    mine.site_date("canvas:assignment:21", True)
    keep("used", mine)
    later = web(**{f"https://{MATH}/schedule.html": SCHEDULE.replace("Wed Feb 3", "Fri Feb 5") + "<p>Problem set 5 due Fri Feb 12</p>"})
    clock = Clock()
    moved = agreed(root / "c", web(), *COURSES, clock=clock)
    moved.sites_dates(KEYS["MATH 240"], [one["id"] for one in site_of(moved)["things"]])
    moved._get = later
    moved.read_sites(True)  # the same day, so that what is new and what moved are new by the page's clock
    keep("moved", moved)
    keep("signin", agreed(root / "d", web(**{f"https://{MATH}/": Reply(401, "")}), *COURSES))
    waits = home(root / "g", web(), *COURSES)
    waits._sites_soon = lambda asked=False, only="": None  # two sites were agreed to, and the first is still being read
    waits.sites_agree([KEYS["MATH 240"]], list(KEYS.values()))
    keep("waits", waits)
    keep("gone", agreed(root / "e", web(**{f"https://{MATH}/": Reply(301, "", {"Location": "https://new.college.example/"})}), *COURSES))
    dropped = agreed(root / "f", web(), *COURSES)
    dropped.sites_dates(KEYS["MATH 240"])
    keep("dropped", dropped)
    _, _, events = drafted(a_draft([note("Instructions", "1. Find the sum.\n2. Explain why."), lectures(root)]), parts=[part("1", "Two, less one five-hundredth."), part("2", "Each term is half the one before.")])
    play = root / "play.json"
    play.write_text(json.dumps({"stages": stages, "asks": asks, "unread": unread, "brought": brought, "events": strip(events), "listing": stages["before"]["listing"], "about": ABOUT, "told": None, "here": None, "sheets": {}}), encoding="utf-8")
    # The page's clock is stopped at the made-up day: what is due, new and moved is worked out from it.
    stopped = root / "clock.js"
    stopped.write_text(f"const real = Date; const at = {int(NOW.timestamp() * 1000)}; global.Date = class extends real {{ constructor(...told) {{ super(...(told.length ? told : [at])); }} static now() {{ return at; }} }};", encoding="utf-8")
    done = subprocess.run([NODE, "-r", str(stopped), str(PLAY), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_home_says_which_courses_have_a_website_and_the_yes_is_asked_site_by_site(played):
    assert played["before"]["offers"] == ["MATH 240 and CIVE 310 keep work on websites of their own, which Noir hasn't read.Choose what Noir may read"]
    assert played["space"]["due"] > 0 and played["space"]["offers"] == []
    sheet = played["sheet"]
    assert sheet["title"] == "Let Noir read your courses' own websites?" and sheet["actions"] == ["Not now", "Read them"] and sheet["ticked"] == [True, True]
    assert sheet["rows"] == [f"MATH 240{MATH}its syllabus leads there", f"CIVE 310{HYDRO}2 assignments lead there", "URBS 205www.webassign.netpublisher homework", "URBS 205piazza.coma class discussion board"]
    assert "Two of your courses keep work" in sheet["words"] and "Never your name, and never a sign-in" in sheet["words"] and "leaves them to you" in sheet["words"]


def test_only_the_ticked_ones_are_said_yes_to_and_none_is_no_answer(played):
    assert played["none"]["closed"] is False and played["none"]["calls"] == 0 and "Tick at least one" in played["none"]["toast"]
    assert played["yes"]["calls"] == [["agree", {"keys": [KEYS["MATH 240"]], "shown": list(KEYS.values())}]]
    assert played["notNow"] == [["agree", {"keys": [], "shown": list(KEYS.values())}]]


def test_home_then_says_to_look_once_and_the_press_leads_to_the_courses_page(played):
    after = played["afterYes"]
    assert after["say"].startswith("1 thing needs you") and after["needs"] == ["MATH 240: look over what its website lists3 things Canvas doesn't list. Check them once, and they go on your list.Look"] and after["offers"] == []
    assert "Problem set 3" not in after["rows"]
    assert played["looked"]["route"] == "coursework" and played["looked"]["head"] == "On its website, not on Canvas" and len(played["looked"]["found"]) == 3


def test_an_answer_of_not_now_is_kept_and_the_way_back_is_on_the_courses_page(played):
    assert played["later"] == []
    assert played["laterUses"] == [f"{HYDRO}2 assignments lead there; Noir hasn't read itLet Noir read itOpen"] and played["laterYes"] == [["agree", {"keys": [KEYS["CIVE 310"]], "shown": []}]]
    assert sorted(played["named"]) == ["piazza.com", "www.webassign.net"]
    assert played["shut"] == ["www.webassign.netpublisher homework: it wants a sign-in of its own, so Noir leaves it to youOpen", "piazza.coma class discussion board: it wants a sign-in of its own, so Noir leaves it to youOpen"]


def test_a_course_with_no_known_website_can_be_told_one(played):
    assert len(played["bare"]) == 1
    assert played["ended"] == {"asked": 0, "title": "College Writing"}  # nor is an address asked for of a course that is over
    assert played["added"]["call"] == ["add", {"course": "ENGL 110", "link": "essays.college.example"}] and played["added"]["closed"] is False and "isn't a web address" in played["added"]["toast"]


def test_what_was_found_is_shown_with_the_pages_own_words_and_never_as_everything(played):
    found = played["found"]
    assert found["heads"][0] == "On its website, not on Canvas" and found["rows"] == ["Problem set 3Fri 22 JanProblem set 3 due Fri Jan 22", "Problem set 4Fri 29 JanProblem set 4 due Fri Jan 29 at 11:59 pm", "Midterm 1Wed 3 FebMidterm 1, in class, Wed Feb 3"]
    assert found["said"][0].startswith("3 things Canvas doesn't list.") and "There may be more" in found["said"][0]
    assert found["differs"] == ["Worksheet 2 is due Fri 15 Jan on Canvas and Sat 16 Jan on the website. Noir shows Fri 15 Jan.Use Sat 16 Jan"]
    assert found["parts"] == ["Weekly problems", "Midterms", "Final"] and any(one.startswith(f"Syllabuson {MATH}Open it there") for one in found["syllabus"])
    assert any(one.startswith(f"{MATH}read ") and "4 pages" in one for one in found["sites"])


def test_the_users_answers_go_to_the_apps_side_as_they_gave_them(played):
    assert played["kept"] == [True, False, True]
    assert played["addThem"] == [["dates", {"key": KEYS["MATH 240"], "ids": ["websites:math240:problem-set-3", "websites:math240:midterm-1"]}]]
    calls = played["calls"]
    assert calls["rest"] == [["date", {"id": "canvas:assignment:21", "use": True}], ["dates", {"key": KEYS["MATH 240"]}], ["read", {"key": KEYS["MATH 240"]}], ["stop", {"key": KEYS["MATH 240"]}]]
    assert calls["refused"] == 4 and calls["asked"] == f"Stop reading {MATH}?"


def test_a_listed_thing_says_only_the_website_has_it(played):
    assert played["listed"]["rows"]["Reading response 1"][-1] == "Only on its website" and played["listed"]["needs"] == []
    assert "Nothing is shown as overdue from your courses' own websites: it can't tell what you've handed in, so tick Done when you have." in played["listed"]["week"]
    assert played["own"]["crumb"] == "MATH 240 · Course website" and played["own"]["acts"][0] == "Open the page it's from" and "Mark done" in played["own"]["acts"][-2]
    assert played["own"]["said"] == ["The page says: “Problem set 3 due Fri Jan 22”"]
    assert played["own"]["questions"] == 2 and played["own"]["from"][0].startswith(f"From {MATH}, read") and played["ownLinks"] == [f"https://{MATH}/ps/ps3.html"]


def test_an_assignment_that_leads_there_shows_its_questions_and_where_they_are_from(played):
    told = played["canvas"]
    assert told["questions"] == 2 and "Questions" in told["tabs"] and told["from"][0].startswith(f"Canvas only leads to these questions: they are from {HYDRO}")
    assert played["canDraft"] == {"Problem set 2": True, "Problem set 3": True, "Problem set 4": False, "Midterm 1": False}


def test_a_thing_only_a_website_lists_can_be_drafted_from_its_page_there(played):
    drafted = played["drafted"]
    assert drafted["asked"] == ["websites:math240:problem-set-3"] and drafted["brief"] == [[f"Problem set 3 from {MATH}", "file", True]] and drafted["questions"] == ["1", "2"]
    assert played["handing"] == [False, True]


def test_where_the_two_days_differ_the_thing_says_so_and_can_go_by_either(played):
    assert played["twoDates"] == ["Its course's website says Sat 16 Jan. Use that one"] and played["useSite"] == [["date", {"id": "canvas:assignment:21", "use": True}]]
    assert played["apart"]["heads"][0] == "Two dates for one thing" and len(played["apart"]["differs"]) == 1 and played["apart"]["found"] == []
    assert played["used"] == ["This goes by the course's website. Canvas says Fri 15 Jan, 23:59. Use Canvas's"] and played["usedPage"] == []


def test_what_is_new_there_and_what_moved_are_home_news(played):
    news = played["moved"]["news"]
    assert any(one.startswith("Problem set 5 was posted") for one in news) and "Midterm 1 moved to Fri 5 FebMATH 240 · its website said Wed 3 Feb before" in news
    assert played["moved"]["week"].startswith("New on a course's own website since yesterday: Problem set 5.")


def test_how_a_site_that_isnt_read_stands_is_said_with_the_way_on(played):
    assert played["signin"]["sites"][0].startswith(f"{MATH}It wants a sign-in of its own, so Noir leaves it to you.") and played["signin"]["need"][0] == 1
    assert played["waits"]["sites"][0].startswith(f"{MATH}waiting its turn to be read") and played["waits"]["need"][0] == 0  # it said nothing at all
    assert "It now leads to new.college.example" in played["gone"]["sites"][0] and played["follow"] == [["follow", {"key": KEYS["MATH 240"]}]]
    assert "its dates aren't on your lists" in played["dropped"]["sites"][0] and played["again"] == [["again", {"key": KEYS["MATH 240"]}]] and played["dropped"]["need"][0] == 0


def test_the_connections_page_lists_each_and_ends_all_of_it(played):
    assert played["card"]["heads"].count("Course websites") == 1 and len(played["card"]["sites"]) == 2 and played["stopAll"] == ["disconnect", "websites"]


def test_an_assignment_that_leads_to_a_site_noir_may_not_read_yet_offers_it(played):
    assert any(one == f"Its instructions lead to {HYDRO}, a website Noir hasn't been allowed to read.Let Noir read it" for one in played["beside"]) and played["besideYes"] == [["agree", {"keys": [KEYS["CIVE 310"]], "shown": []}]]


def test_the_page_names_no_site_place_or_course():
    script = re.sub(r"(?m)^\s*//.*$", "", (WEB / "sites.js").read_text(encoding="utf-8")).lower()
    assert not re.search(r"canvas|gradescope|panopto|piazza|webassign|\b(?:math|bio|cive) \d", script)
